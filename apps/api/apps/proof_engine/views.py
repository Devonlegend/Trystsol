from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.milestones.models import Milestone
from apps.reviews.models import Reviewer, ReviewerAssignment

from . import services
from .tasks import evaluate_criteria_task, validate_submission_task


def _as_reviewer(user):
    try:
        return Reviewer.objects.get(user=user, active=True)
    except Reviewer.DoesNotExist:
        return None


def _can_view(user, milestone: Milestone) -> bool:
    if user.is_admin or milestone.project.founder_id == user.id:
        return True
    reviewer = _as_reviewer(user)
    if reviewer is None:
        return False
    return ReviewerAssignment.objects.filter(
        milestone=milestone, reviewer=reviewer, revoked_at__isnull=True
    ).exists()


def _can_run(user, milestone: Milestone) -> bool:
    if user.is_admin:
        return True
    reviewer = _as_reviewer(user)
    if reviewer is None:
        return False
    return ReviewerAssignment.objects.filter(
        milestone=milestone, reviewer=reviewer, revoked_at__isnull=True
    ).exists()


class MilestoneValidationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, milestone_id):
        milestone = get_object_or_404(
            Milestone.objects.select_related("project"), pk=milestone_id
        )
        if not _can_view(request.user, milestone):
            return Response(
                {"error": {"code": "forbidden", "message": "Not allowed to view this report."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response(services.milestone_report(milestone))

    def post(self, request, milestone_id):
        """Queue a fresh deterministic validation run for every round."""
        milestone = get_object_or_404(
            Milestone.objects.select_related("project"), pk=milestone_id
        )
        if not _can_run(request.user, milestone):
            return Response(
                {"error": {"code": "forbidden", "message": "Not allowed to run validation."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        submission_ids = list(
            milestone.submissions.order_by("round").values_list("id", flat=True)
        )
        if not submission_ids:
            return Response(
                {"error": {"code": "no_submission", "message": "No submission to validate."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        for submission_id in submission_ids:
            validate_submission_task.delay(str(submission_id), True)
        return Response(
            {
                "queued": len(submission_ids),
                "notice": "Validation queued. Refresh the report to see new results.",
            },
            status=status.HTTP_202_ACCEPTED,
        )


class MilestoneCriteriaEvaluationView(APIView):
    """Shadow-mode structured criteria evaluation.

    GET returns the latest evaluation per round and its comparison with human
    review. POST queues a fresh deterministic run. Neither changes the milestone.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, milestone_id):
        milestone = get_object_or_404(
            Milestone.objects.select_related("project"), pk=milestone_id
        )
        if not _can_view(request.user, milestone):
            return Response(
                {
                    "error": {
                        "code": "forbidden",
                        "message": "Not allowed to view this evaluation.",
                    }
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response(services.criteria_report(milestone))

    def post(self, request, milestone_id):
        milestone = get_object_or_404(
            Milestone.objects.select_related("project"), pk=milestone_id
        )
        if not _can_run(request.user, milestone):
            return Response(
                {
                    "error": {
                        "code": "forbidden",
                        "message": "Not allowed to run criteria evaluation.",
                    }
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        if not milestone.criteria_spec:
            return Response(
                {
                    "error": {
                        "code": "no_structured_criteria",
                        "message": "This milestone has no structured criteria spec.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        submission_ids = list(
            milestone.submissions.order_by("round").values_list("id", flat=True)
        )
        if not submission_ids:
            return Response(
                {
                    "error": {
                        "code": "no_submission",
                        "message": "No submission to evaluate.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        for submission_id in submission_ids:
            evaluate_criteria_task.delay(str(submission_id), True)
        return Response(
            {
                "queued": len(submission_ids),
                "notice": (
                    "Shadow criteria evaluation queued. It does not change the "
                    "milestone outcome."
                ),
            },
            status=status.HTTP_202_ACCEPTED,
        )
