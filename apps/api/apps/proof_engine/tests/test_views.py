import datetime as dt
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from solders.keypair import Keypair

from apps.accounts.models import User, UserRole
from apps.milestones.models import Milestone, MilestoneStatus, MilestoneSubmission
from apps.projects.models import ApplicationStatus, Project
from apps.reviews.models import Reviewer, ReviewerAssignment


class ValidationViewTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(role=UserRole.ADMIN, display_name="Admin")
        self.founder = User.objects.create_user(role=UserRole.FOUNDER, display_name="Founder")
        self.outsider = User.objects.create_user(role=UserRole.FOUNDER, display_name="Outsider")
        self.reviewer_user = User.objects.create_user(
            role=UserRole.REVIEWER, display_name="Reviewer"
        )
        self.project = Project.objects.create(
            founder=self.founder,
            name="Orbit Tools",
            slug="orbit-tools",
            description="A project for validation view tests.",
            application_status=ApplicationStatus.APPROVED,
        )
        self.milestone = Milestone.objects.create(
            project=self.project,
            title="Devnet deployment",
            description="Deploy and document.",
            deadline=dt.date.today() + dt.timedelta(days=7),
            status=MilestoneStatus.SUBMITTED,
            current_round=1,
            required_approvals=2,
            criteria_hash=b"c" * 32,
            criteria_uri="https://example.test/criteria",
            created_by=self.founder,
        )
        MilestoneSubmission.objects.create(
            milestone=self.milestone,
            round=1,
            evidence_hash=b"e" * 32,
            evidence_uri="https://github.com/example/orbit",
            criteria_hash=b"c" * 32,
            criteria_uri="https://example.test/criteria",
            submitted_by=self.founder,
        )
        self.reviewer = Reviewer.objects.create(
            user=self.reviewer_user,
            wallet_address=str(Keypair().pubkey()),
            approved_by=self.admin,
            approved_at=timezone.now(),
        )
        ReviewerAssignment.objects.create(
            milestone=self.milestone,
            reviewer=self.reviewer,
            assigned_by=self.admin,
        )

    def _client(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def test_founder_can_read_report(self):
        response = self._client(self.founder).get(
            f"/api/milestones/{self.milestone.id}/validation/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["rounds"][0]["overall"], "pending")

    def test_outsider_cannot_read_report(self):
        response = self._client(self.outsider).get(
            f"/api/milestones/{self.milestone.id}/validation/"
        )
        self.assertEqual(response.status_code, 403)

    def test_founder_cannot_queue_validation(self):
        response = self._client(self.founder).post(
            f"/api/milestones/{self.milestone.id}/validation/"
        )
        self.assertEqual(response.status_code, 403)

    def test_admin_can_queue_validation(self):
        with patch(
            "apps.proof_engine.views.validate_submission_task.delay"
        ) as delay:
            response = self._client(self.admin).post(
                f"/api/milestones/{self.milestone.id}/validation/"
            )
        self.assertEqual(response.status_code, 202)
        delay.assert_called_once()
        self.assertEqual(response.json()["queued"], 1)

    def test_assigned_reviewer_can_queue_validation(self):
        with patch(
            "apps.proof_engine.views.validate_submission_task.delay"
        ) as delay:
            response = self._client(self.reviewer_user).post(
                f"/api/milestones/{self.milestone.id}/validation/"
            )
        self.assertEqual(response.status_code, 202)
        delay.assert_called_once()

    def test_unauthenticated_is_rejected(self):
        response = APIClient().get(f"/api/milestones/{self.milestone.id}/validation/")
        self.assertEqual(response.status_code, 401)
