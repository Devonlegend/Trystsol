import datetime as dt

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from solders.keypair import Keypair

from apps.accounts.models import User, UserRole
from apps.chain import pdas
from apps.milestones.models import Milestone, MilestoneStatus, MilestoneSubmission
from apps.projects.models import ApplicationStatus, Project
from apps.reviews import services
from apps.reviews.models import (
    Review,
    Reviewer,
    ReviewerAssignment,
    ReviewerConflictDeclaration,
)


class ConflictDeclarationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(role=UserRole.ADMIN, display_name="Admin")
        self.founder = User.objects.create_user(role=UserRole.FOUNDER, display_name="Founder")
        self.reviewer_user = User.objects.create_user(
            role=UserRole.REVIEWER, display_name="Reviewer"
        )
        self.other_reviewer_user = User.objects.create_user(
            role=UserRole.REVIEWER, display_name="Other reviewer"
        )

        self.project = Project.objects.create(
            founder=self.founder,
            name="Orbit Tools",
            slug="orbit-tools",
            description="A test project for conflict declarations.",
            application_status=ApplicationStatus.APPROVED,
        )
        self.project.onchain_project_pda = pdas.project_pda(self.project.id)
        self.project.save(update_fields=["onchain_project_pda"])

        self.reviewer = Reviewer.objects.create(
            user=self.reviewer_user,
            wallet_address=str(Keypair().pubkey()),
            approved_by=self.admin,
            approved_at=timezone.now(),
        )
        self.other_reviewer = Reviewer.objects.create(
            user=self.other_reviewer_user,
            wallet_address=str(Keypair().pubkey()),
            approved_by=self.admin,
            approved_at=timezone.now(),
        )

        self.milestone = Milestone.objects.create(
            project=self.project,
            title="Devnet deployment",
            description="Deploy the program to Devnet and document it.",
            deadline=dt.date.today() + dt.timedelta(days=7),
            status=MilestoneStatus.SUBMITTED,
            current_round=1,
            required_approvals=2,
            criteria_hash=b"c" * 32,
            criteria_uri="https://example.test/criteria/v1",
            criteria_version=1,
            created_by=self.founder,
        )
        self.milestone.onchain_milestone_pda = pdas.milestone_pda(
            self.project.onchain_project_pda, self.milestone.id
        )
        self.milestone.save(update_fields=["onchain_milestone_pda"])

        self.submission = MilestoneSubmission.objects.create(
            milestone=self.milestone,
            round=1,
            evidence_hash=b"e" * 32,
            evidence_uri="https://example.test/evidence",
            criteria_hash=self.milestone.criteria_hash,
            criteria_uri=self.milestone.criteria_uri,
            submitted_by=self.founder,
        )
        ReviewerAssignment.objects.create(
            milestone=self.milestone,
            reviewer=self.reviewer,
            assigned_by=self.admin,
        )

    def test_verdict_requires_conflict_declaration(self):
        with self.assertRaises(services.ReviewError) as caught:
            services.submit_verdict(self.reviewer_user, self.milestone, decision="verify")
        self.assertEqual(caught.exception.code, "conflict_declaration_required")

    def test_declared_conflict_blocks_verdict(self):
        services.declare_conflict(
            self.reviewer_user,
            self.milestone,
            has_conflict=True,
            details="Advisor to the project.",
        )
        with self.assertRaises(services.ReviewError) as caught:
            services.submit_verdict(self.reviewer_user, self.milestone, decision="verify")
        self.assertEqual(caught.exception.code, "conflict_declared")

    def test_no_conflict_declaration_allows_verdict(self):
        declaration = services.declare_conflict(
            self.reviewer_user,
            self.milestone,
            has_conflict=False,
        )
        intent = services.submit_verdict(
            self.reviewer_user,
            self.milestone,
            decision="verify",
            comment="Evidence matches the criteria.",
        )
        self.assertEqual(
            intent.payload["internal"]["conflict_declaration_id"], str(declaration.id)
        )

    def test_conflict_declaration_requires_details(self):
        with self.assertRaises(services.ReviewError) as caught:
            services.declare_conflict(
                self.reviewer_user, self.milestone, has_conflict=True
            )
        self.assertEqual(caught.exception.code, "details_required")

    def test_duplicate_declaration_for_round_is_rejected(self):
        services.declare_conflict(
            self.reviewer_user, self.milestone, has_conflict=False
        )
        with self.assertRaises(services.ReviewError) as caught:
            services.declare_conflict(
                self.reviewer_user, self.milestone, has_conflict=False
            )
        self.assertEqual(caught.exception.code, "declaration_exists")

    def test_declaration_requires_assignment(self):
        with self.assertRaises(services.ReviewError) as caught:
            services.declare_conflict(
                self.other_reviewer_user, self.milestone, has_conflict=False
            )
        self.assertEqual(caught.exception.code, "not_assigned")

    def test_declaration_requires_an_open_round(self):
        self.milestone.status = MilestoneStatus.DRAFT
        self.milestone.current_round = 0
        self.milestone.save(update_fields=["status", "current_round"])
        with self.assertRaises(services.ReviewError) as caught:
            services.declare_conflict(
                self.reviewer_user, self.milestone, has_conflict=False
            )
        self.assertEqual(caught.exception.code, "invalid_state")

    def test_declaration_is_append_only(self):
        declaration = services.declare_conflict(
            self.reviewer_user, self.milestone, has_conflict=False
        )
        declaration.details = "Changed my mind."
        with self.assertRaises(ValidationError):
            declaration.save()
        with self.assertRaises(ValidationError):
            declaration.delete()

    def test_review_rejects_a_conflicted_declaration(self):
        declaration = ReviewerConflictDeclaration.objects.create(
            milestone=self.milestone,
            reviewer=self.reviewer,
            round=1,
            has_conflict=True,
            details="Conflict",
        )
        with self.assertRaises(ValidationError):
            Review.objects.create(
                milestone=self.milestone,
                submission=self.submission,
                round=1,
                reviewer=self.reviewer,
                conflict_declaration=declaration,
                decision="verify",
                criteria_hash=self.milestone.criteria_hash,
            )

    def test_review_rejects_a_mismatched_declaration(self):
        other_milestone = Milestone.objects.create(
            project=self.project,
            title="Second milestone",
            description="A second milestone for the mismatch test.",
            deadline=dt.date.today() + dt.timedelta(days=14),
            status=MilestoneStatus.SUBMITTED,
            current_round=1,
            required_approvals=2,
            criteria_hash=b"c" * 32,
            criteria_uri="https://example.test/criteria/v1",
            criteria_version=1,
            created_by=self.founder,
        )
        other_milestone.onchain_milestone_pda = pdas.milestone_pda(
            self.project.onchain_project_pda, other_milestone.id
        )
        other_milestone.save(update_fields=["onchain_milestone_pda"])
        declaration = ReviewerConflictDeclaration.objects.create(
            milestone=other_milestone,
            reviewer=self.reviewer,
            round=1,
            has_conflict=False,
        )
        with self.assertRaises(ValidationError):
            Review.objects.create(
                milestone=self.milestone,
                submission=self.submission,
                round=1,
                reviewer=self.reviewer,
                conflict_declaration=declaration,
                decision="verify",
                criteria_hash=self.milestone.criteria_hash,
            )
