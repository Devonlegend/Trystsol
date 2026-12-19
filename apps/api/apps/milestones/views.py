from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.chain.services import serialize_intent
from apps.common.models import AuditLog
from apps.projects.models import Project

from . import services
from .models import AutomationMode, Milestone, Roadmap, VerificationCriteria
from .serializers import (
    AssignReviewersSerializer,
    AutomationModeSerializer,
    CriteriaCreateSerializer,
    MilestoneCreateSerializer,
    RoadmapCreateSerializer,
    RoadmapUpdateSerializer,
    SubmitMilestoneSerializer,
)


def _milestone_summary(milestone: Milestone) -> dict:
    return {
        "id": milestone.id,
        "project_id": milestone.project_id,
        "title": milestone.title,
        "description": milestone.description,
        "deadline": milestone.deadline,
        "status": milestone.status,
        "is_overdue": milestone.is_overdue,
        "current_round": milestone.current_round,
        "required_approvals": milestone.required_approvals,
        "automation_mode": milestone.automation_mode,
        "chain": {
            "pda": milestone.onchain_milestone_pda,
            "signature": milestone.chain_signature,
            "slot": milestone.chain_slot,
            "status": milestone.chain_status,
        },
    }


class MilestoneCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        serializer = MilestoneCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project = get_object_or_404(Project, pk=project_id)
        try:
            milestone, intent = services.create_milestone(
                project, request.user, serializer.validated_data
            )
        except services.MilestoneError as exc:
            return Response(
                {"error": {"code": exc.code, "message": str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {"milestone": _milestone_summary(milestone), "intent": serialize_intent(intent)},
            status=status.HTTP_201_CREATED,
        )


class AssignReviewersView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, milestone_id):
        serializer = AssignReviewersSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        milestone = get_object_or_404(Milestone, pk=milestone_id)
        try:
            intent = services.assign_reviewers(
                request.user,
                milestone,
                reviewer_ids=serializer.validated_data["reviewer_ids"],
                required_approvals=serializer.validated_data["required_approvals"],
            )
        except services.MilestoneError as exc:
            return Response(
                {"error": {"code": exc.code, "message": str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"intent": serialize_intent(intent)}, status=status.HTTP_201_CREATED)


class SubmitMilestoneView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, milestone_id):
        serializer = SubmitMilestoneSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        milestone = get_object_or_404(Milestone, pk=milestone_id)
        try:
            intent = services.submit_milestone(
                milestone, request.user, serializer.validated_data
            )
        except services.MilestoneError as exc:
            return Response(
                {"error": {"code": exc.code, "message": str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"intent": serialize_intent(intent)}, status=status.HTTP_201_CREATED)


class CriteriaListCreateView(APIView):
    def get_permissions(self):
        return [IsAuthenticated()]

    def get(self, request):
        criteria = VerificationCriteria.objects.filter(active=True).order_by("-version")
        return Response(
            {
                "results": [
                    {
                        "id": item.id,
                        "version": item.version,
                        "criteria_uri": item.criteria_uri,
                        "criteria_hash": bytes(item.criteria_hash).hex(),
                        "spec": item.spec,
                        "spec_schema_version": item.spec_schema_version,
                        "onchain_pda": item.onchain_template_pda,
                        "published_at": item.published_at,
                    }
                    for item in criteria
                ]
            }
        )

    def post(self, request):
        if not request.user.is_admin:
            return Response(
                {"error": {"code": "forbidden", "message": "Administrator role required."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = CriteriaCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            criteria, intent = services.publish_criteria(
                request.user, serializer.validated_data
            )
        except services.MilestoneError as exc:
            return Response(
                {"error": {"code": exc.code, "message": str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "criteria": {
                    "id": criteria.id,
                    "version": criteria.version,
                    "criteria_uri": criteria.criteria_uri,
                    "criteria_hash": bytes(criteria.criteria_hash).hex(),
                    "spec": criteria.spec,
                    "spec_schema_version": criteria.spec_schema_version,
                    "onchain_pda": criteria.onchain_template_pda,
                },
                "intent": serialize_intent(intent),
            },
            status=status.HTTP_201_CREATED,
        )


class MilestoneAutomationView(APIView):
    """Read or change the per-milestone automation policy.

    Only an administrator can switch a milestone to ``auto``; a founder can read
    the current mode but cannot enable automation for their own project.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, milestone_id):
        milestone = get_object_or_404(
            Milestone.objects.select_related("project"), pk=milestone_id
        )
        if not (
            request.user.is_admin or milestone.project.founder_id == request.user.id
        ):
            return Response(
                {"error": {"code": "forbidden", "message": "Not allowed."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response(
            {
                "milestone_id": milestone.id,
                "automation_mode": milestone.automation_mode,
                "available_modes": [choice[0] for choice in AutomationMode.choices],
            }
        )

    def post(self, request, milestone_id):
        if not request.user.is_admin:
            return Response(
                {"error": {"code": "forbidden", "message": "Administrator role required."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = AutomationModeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        milestone = get_object_or_404(Milestone, pk=milestone_id)
        previous = milestone.automation_mode
        milestone.automation_mode = serializer.validated_data["mode"]
        milestone.save(update_fields=["automation_mode", "updated_at"])
        AuditLog.objects.create(
            actor=request.user,
            action="milestone.automation_mode_changed",
            object_type="milestone",
            object_id=str(milestone.id),
            metadata={"from": previous, "to": milestone.automation_mode},
        )
        return Response(
            {
                "milestone_id": milestone.id,
                "automation_mode": milestone.automation_mode,
            }
        )


class MilestoneExpireView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, milestone_id):
        milestone = get_object_or_404(Milestone, pk=milestone_id)
        try:
            intent = services.expire_round(request.user, milestone)
        except services.MilestoneError as exc:
            return Response(
                {"error": {"code": exc.code, "message": str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"intent": serialize_intent(intent)}, status=status.HTTP_201_CREATED)


def _roadmap_summary(roadmap: Roadmap) -> dict:
    return {
        "id": roadmap.id,
        "project_id": roadmap.project_id,
        "title": roadmap.title,
        "description": roadmap.description,
        "order": roadmap.order,
    }


class RoadmapCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        serializer = RoadmapCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project = get_object_or_404(Project, pk=project_id)
        try:
            roadmap = services.create_roadmap(project, request.user, serializer.validated_data)
        except services.MilestoneError as exc:
            return Response(
                {"error": {"code": exc.code, "message": str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(_roadmap_summary(roadmap), status=status.HTTP_201_CREATED)


class RoadmapUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, roadmap_id):
        serializer = RoadmapUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        roadmap = get_object_or_404(Roadmap, pk=roadmap_id)
        try:
            roadmap = services.update_roadmap(roadmap, request.user, serializer.validated_data)
        except services.MilestoneError as exc:
            return Response(
                {"error": {"code": exc.code, "message": str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(_roadmap_summary(roadmap))
