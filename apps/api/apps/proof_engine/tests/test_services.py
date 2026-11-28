import datetime as dt
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.accounts.models import User, UserRole
from apps.evidence.models import Evidence
from apps.milestones.models import Milestone, MilestoneStatus, MilestoneSubmission
from apps.projects.models import ApplicationStatus, Project
from apps.proof_engine import services
from apps.proof_engine.models import EvidenceValidation
from apps.proof_engine.validators.base import ValidationResult, passed


class ProofEngineServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(role=UserRole.FOUNDER, display_name="Founder")
        self.project = Project.objects.create(
            founder=self.user,
            name="Orbit Tools",
            slug="orbit-tools",
            description="A project for proof engine tests.",
            application_status=ApplicationStatus.APPROVED,
        )
        self.milestone = Milestone.objects.create(
            project=self.project,
            title="Devnet deployment",
            description="Deploy the program and document it.",
            deadline=dt.date.today() + dt.timedelta(days=7),
            status=MilestoneStatus.SUBMITTED,
            current_round=1,
            required_approvals=2,
            criteria_hash=b"c" * 32,
            criteria_uri="https://example.test/criteria",
            created_by=self.user,
        )
        self.submission = MilestoneSubmission.objects.create(
            milestone=self.milestone,
            round=1,
            evidence_hash=b"e" * 32,
            evidence_uri="https://github.com/example/orbit",
            criteria_hash=b"c" * 32,
            criteria_uri="https://example.test/criteria",
            submitted_by=self.user,
        )
        self.evidence = Evidence.objects.create(
            submission=self.submission,
            kind="repo",
            evidence_type="github_repository",
            uri="https://github.com/example/orbit",
            sha256=b"h" * 32,
        )

    def _result(self, status="passed"):
        return ValidationResult(
            validator="github",
            checks=[passed("exists", "Repository exists")],
            summary="Checked.",
            source="GitHub REST API",
            source_url=self.evidence.uri,
            raw={"full_name": "example/orbit"},
        )

    def test_run_validation_is_idempotent(self):
        with patch.object(services, "validate", return_value=self._result()):
            first = services.run_validation(self.evidence)
            second = services.run_validation(self.evidence)
        self.assertIsNotNone(first)
        self.assertEqual(first.id, second.id)
        self.assertEqual(EvidenceValidation.objects.count(), 1)
        self.assertEqual(first.status, "passed")

    def test_force_creates_a_new_append_only_record(self):
        with patch.object(services, "validate", return_value=self._result()):
            first = services.run_validation(self.evidence)
            second = services.run_validation(self.evidence, force=True)
        self.assertNotEqual(first.id, second.id)
        self.assertEqual(EvidenceValidation.objects.count(), 2)
        second.summary = "changed"
        with self.assertRaises(ValidationError):
            second.save()
        with self.assertRaises(ValidationError):
            second.delete()

    def test_report_is_pending_before_validation(self):
        report = services.submission_report(self.submission)
        self.assertEqual(report["overall"], "pending")
        self.assertEqual(report["evidence"][0]["status"], "pending")
        self.assertIn("not a TrystSol verdict", report["notice"])

    def test_report_uses_latest_validation(self):
        with patch.object(services, "validate", return_value=self._result()):
            services.run_validation(self.evidence)
        report = services.submission_report(self.submission)
        self.assertEqual(report["overall"], "passed")
        self.assertEqual(report["evidence"][0]["validator"], "github")
        self.assertEqual(report["evidence"][0]["summary"], "Checked.")

    def test_milestone_report_groups_rounds(self):
        with patch.object(services, "validate", return_value=self._result()):
            services.validate_submission(self.submission)
        report = services.milestone_report(self.milestone)
        self.assertEqual(len(report["rounds"]), 1)
        self.assertEqual(report["rounds"][0]["round"], 1)
        self.assertEqual(report["overall"], "passed")
