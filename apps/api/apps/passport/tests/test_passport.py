import datetime as dt
import uuid

from django.test import TestCase
from django.utils import timezone
from solders.keypair import Keypair

from apps.accounts.models import User, UserRole
from apps.chain import services as chain_services
from apps.chain.models import SignedIntent
from apps.chain import pdas
from apps.integrations.models import GitHubAccount
from apps.milestones.models import Milestone, MilestoneStatus, MilestoneSubmission
from apps.passport.models import BuilderContribution
from apps.passport.services import builder_passport
from apps.projects.models import ApplicationStatus, Project
from apps.reviews.models import (
    Reviewer,
    ReviewerAssignment,
    ReviewerConflictDeclaration,
)


class PassportTestCase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(role=UserRole.ADMIN, display_name="Admin")
        self.founder = User.objects.create_user(
            role=UserRole.FOUNDER, display_name="Orbit"
        )
        self.project = Project.objects.create(
            founder=self.founder,
            name="Orbit",
            slug="orbit",
            description="A project with verified milestones.",
            application_status=ApplicationStatus.APPROVED,
        )

    def _verified_milestone(self, title="Verified", required_approvals=2, project=None):
        return Milestone.objects.create(
            project=project or self.project,
            title=title,
            description="A verified milestone.",
            deadline=dt.date.today() + dt.timedelta(days=1),
            status=MilestoneStatus.VERIFIED,
            required_approvals=required_approvals,
            created_by=self.founder,
        )

    def _contribution(self, milestone, **kwargs):
        defaults = {
            "builder": self.founder,
            "project": milestone.project,
            "milestone": milestone,
            "verified_at": timezone.now(),
            "chain_signature": "sig-1",
            "chain_slot": 42,
        }
        defaults.update(kwargs)
        return BuilderContribution.objects.create(**defaults)


class BuilderContributionModelTests(PassportTestCase):
    def test_contribution_is_append_only(self):
        milestone = self._verified_milestone()
        contribution = self._contribution(milestone)
        contribution.chain_signature = "changed"
        with self.assertRaises(ValueError):
            contribution.save()
        with self.assertRaises(ValueError):
            contribution.delete()


class PassportServiceTests(PassportTestCase):
    def test_passport_uses_only_multi_review_verified_milestones(self):
        verified = self._verified_milestone("Verified", 2)
        single = self._verified_milestone("Single review", 1)
        self._contribution(verified)
        self._contribution(single)

        passport = builder_passport(self.founder)
        self.assertEqual(passport["verified_milestones"], 1)
        self.assertEqual(passport["entries"][0]["milestone"]["title"], "Verified")
        self.assertIn("No score", passport["notice"])
        self.assertIsNone(passport["entries"][0]["github"])

    def test_passport_includes_github_repo_and_caveat(self):
        milestone = self._verified_milestone()
        self._contribution(milestone, verified_at=timezone.now())
        account = GitHubAccount.objects.create(
            project=self.project,
            linked_by=self.founder,
            repo_url="https://github.com/example/orbit",
            repo_owner="example",
            repo_name="orbit",
            github_login="example",
            verified_at=timezone.now(),
        )

        passport = builder_passport(self.founder)
        entry = passport["entries"][0]
        self.assertEqual(entry["github"]["repo_url"], account.repo_url)
        self.assertEqual(entry["github"]["github_login"], "example")
        self.assertEqual(entry["github"]["proof_method"], "signed_file")
        self.assertIn("commit control", entry["github"]["caveat"])
        self.assertEqual(passport["proven_repositories"], 1)
        self.assertEqual(
            passport["github_repos"][0]["project"]["slug"], self.project.slug
        )
        self.assertIn("commit control", passport["github_caveat"])

    def test_builder_repos_exclude_unapproved_and_deduplicate(self):
        other = Project.objects.create(
            founder=self.founder,
            name="Another",
            slug="another",
            description="Another approved project.",
            application_status=ApplicationStatus.APPROVED,
        )
        draft = Project.objects.create(
            founder=self.founder,
            name="Draft",
            slug="draft",
            description="Not approved.",
            application_status=ApplicationStatus.DRAFT,
        )
        for project in (self.project, other, draft):
            GitHubAccount.objects.create(
                project=project,
                linked_by=self.founder,
                repo_url="https://github.com/example/orbit"
                if project != draft
                else "https://github.com/example/draft",
                repo_owner="example",
                repo_name="orbit" if project != draft else "draft",
                verified_at=timezone.now(),
            )

        passport = builder_passport(self.founder)
        self.assertEqual(passport["proven_repositories"], 1)
        self.assertEqual(passport["github_repos"][0]["repo_url"], "https://github.com/example/orbit")


class ContributionHookTests(PassportTestCase):
    def _setup_review_round(self):
        self.project.onchain_project_pda = pdas.project_pda(self.project.id)
        self.project.save(update_fields=["onchain_project_pda"])
        milestone = Milestone.objects.create(
            project=self.project,
            title="Mile",
            description="Deliver it.",
            deadline=dt.date.today() + dt.timedelta(days=7),
            status=MilestoneStatus.UNDER_REVIEW,
            current_round=1,
            required_approvals=2,
            criteria_hash=b"c" * 32,
            criteria_uri="https://example.test/criteria/v1",
            criteria_version=1,
            onchain_milestone_pda=pdas.milestone_pda(
                self.project.onchain_project_pda, uuid.uuid4()
            ),
            created_by=self.founder,
        )
        MilestoneSubmission.objects.create(
            milestone=milestone,
            round=1,
            evidence_hash=b"e" * 32,
            evidence_uri="https://example.test/evidence",
            criteria_hash=milestone.criteria_hash,
            criteria_uri=milestone.criteria_uri,
            submitted_by=self.founder,
        )
        reviewers = []
        declarations = []
        for index in range(2):
            user = User.objects.create_user(
                role=UserRole.REVIEWER, display_name=f"Reviewer {index}"
            )
            reviewer = Reviewer.objects.create(
                user=user,
                wallet_address=str(Keypair().pubkey()),
                approved_by=self.admin,
                approved_at=timezone.now(),
            )
            ReviewerAssignment.objects.create(
                milestone=milestone, reviewer=reviewer, assigned_by=self.admin
            )
            declaration = ReviewerConflictDeclaration.objects.create(
                milestone=milestone,
                reviewer=reviewer,
                round=1,
                has_conflict=False,
            )
            reviewers.append(reviewer)
            declarations.append(declaration)
        return milestone, reviewers, declarations

    def _verdict_intent(self, milestone, reviewer, declaration):
        return SignedIntent.objects.create(
            intent="milestone.verdict",
            object_type="milestone",
            object_id=milestone.id,
            payload={
                "internal": {
                    "round": 1,
                    "reviewer_id": str(reviewer.id),
                    "conflict_declaration_id": str(declaration.id),
                    "decision": "verify",
                    "comment": "Looks complete.",
                }
            },
            expires_at=timezone.now() + dt.timedelta(minutes=10),
        )

    def test_verified_milestone_creates_contribution(self):
        milestone, reviewers, declarations = self._setup_review_round()

        chain_services._apply_milestone_verdict(
            self._verdict_intent(milestone, reviewers[0], declarations[0]),
            signature="sig-a",
            slot=7,
        )
        milestone.refresh_from_db()
        self.assertEqual(milestone.status, MilestoneStatus.UNDER_REVIEW)
        self.assertFalse(BuilderContribution.objects.filter(milestone=milestone).exists())

        chain_services._apply_milestone_verdict(
            self._verdict_intent(milestone, reviewers[1], declarations[1]),
            signature="sig-b",
            slot=8,
        )
        milestone.refresh_from_db()
        self.assertEqual(milestone.status, MilestoneStatus.VERIFIED)
        contribution = BuilderContribution.objects.get(milestone=milestone)
        self.assertEqual(contribution.builder_id, self.founder.id)
        self.assertEqual(contribution.project_id, self.project.id)
        self.assertEqual(contribution.chain_signature, "sig-b")
        self.assertEqual(contribution.chain_slot, 8)

        passport = builder_passport(self.founder)
        self.assertEqual(passport["verified_milestones"], 1)
        self.assertEqual(passport["entries"][0]["milestone"]["chain"]["slot"], 8)
