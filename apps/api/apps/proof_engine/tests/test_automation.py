import datetime as dt
import hashlib

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from solders.hash import Hash
from solders.keypair import Keypair

from apps.accounts.models import User, UserRole, Wallet
from apps.chain import tx
from apps.chain.models import SignedIntent
from apps.evidence.models import Evidence
from apps.milestones.models import (
    AutomationMode,
    Milestone,
    MilestoneStatus,
    MilestoneSubmission,
)
from apps.projects.models import ApplicationStatus, Project
from apps.proof_engine import automation, services
from apps.proof_engine.criteria import normalise_spec, spec_hash
from apps.proof_engine.models import CriteriaEvaluation
from apps.reviews.models import Reviewer, ReviewerAssignment


def _spec():
    return normalise_spec(
        {
            "schema": 1,
            "deliverables": [
                {
                    "id": "docs",
                    "label": "Technical documentation",
                    "evidence_types": ["technical_documentation"],
                    "predicates": [
                        {"type": "evidence.present"},
                        {
                            "type": "evidence.uri_regex",
                            "args": {"pattern": "^https://"},
                        },
                    ],
                }
            ],
        }
    )


class AutomationTestBase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(role=UserRole.ADMIN, display_name="Admin")
        self.founder = User.objects.create_user(
            role=UserRole.FOUNDER, display_name="Founder"
        )
        self.project = Project.objects.create(
            founder=self.founder,
            name="Orbit Tools",
            slug="orbit-tools",
            description="A project for automation tests.",
            application_status=ApplicationStatus.APPROVED,
            onchain_project_pda=str(Keypair().pubkey()),
        )
        self.spec = _spec()
        self.milestone = Milestone.objects.create(
            project=self.project,
            title="Devnet deployment",
            description="Deploy and document.",
            deadline=dt.date.today() + dt.timedelta(days=7),
            status=MilestoneStatus.SUBMITTED,
            current_round=1,
            required_approvals=2,
            automation_mode=AutomationMode.AUTO,
            criteria_hash=spec_hash(self.spec),
            criteria_uri="https://example.test/criteria",
            criteria_spec=self.spec,
            created_by=self.founder,
            onchain_milestone_pda=str(Keypair().pubkey()),
        )
        self.submission = MilestoneSubmission.objects.create(
            milestone=self.milestone,
            round=1,
            evidence_hash=b"e" * 32,
            evidence_uri="https://example.test/docs",
            criteria_hash=spec_hash(self.spec),
            criteria_uri="https://example.test/criteria",
            submitted_by=self.founder,
        )
        Evidence.objects.create(
            submission=self.submission,
            kind="document",
            evidence_type="technical_documentation",
            uri="https://example.test/docs",
            sha256=b"h" * 32,
        )
        self.evaluation = services.run_criteria_evaluation(self.submission)

    def _attestor(self, name="Attestor"):
        user = User.objects.create_user(role=UserRole.REVIEWER, display_name=name)
        reviewer = Reviewer.objects.create(
            user=user,
            wallet_address=str(Keypair().pubkey()),
            approved_by=self.admin,
            approved_at=timezone.now(),
            active=True,
            is_automated=True,
            onchain_reviewer_pda=str(Keypair().pubkey()),
        )
        ReviewerAssignment.objects.create(
            milestone=self.milestone, reviewer=reviewer, assigned_by=self.admin
        )
        return reviewer


class AutomationPolicyTests(AutomationTestBase):
    def test_human_mode_blocks_automation(self):
        self.milestone.automation_mode = AutomationMode.HUMAN
        self.milestone.save(update_fields=["automation_mode", "updated_at"])
        blockers = automation.automation_blockers(self.milestone, self.evaluation)
        self.assertIn("automation_mode:human", blockers)

    def test_auto_mode_needs_enough_automated_attestors(self):
        self._attestor("Attestor 1")
        blockers = automation.automation_blockers(self.milestone, self.evaluation)
        self.assertIn("insufficient_automated_attestors:1/2", blockers)

    def test_auto_mode_with_two_attestors_is_eligible(self):
        self._attestor("Attestor 1")
        self._attestor("Attestor 2")
        blockers = automation.automation_blockers(self.milestone, self.evaluation)
        self.assertEqual(blockers, [])

    def test_inconclusive_evaluation_is_blocked(self):
        evaluation = CriteriaEvaluation(
            milestone=self.milestone,
            submission=self.submission,
            spec_hash=spec_hash(self.spec),
            evaluator_version="criteria-v1",
            recommendation="inconclusive",
            deliverables=[
                {
                    "id": "docs",
                    "required": True,
                    "status": "inconclusive",
                    "predicates": [
                        {
                            "type": "evidence.present",
                            "status": "inconclusive",
                        }
                    ],
                }
            ],
            dedupe_key="in-memory",
        )
        self._attestor("Attestor 1")
        self._attestor("Attestor 2")
        blockers = automation.automation_blockers(self.milestone, evaluation)
        self.assertIn("recommendation:inconclusive", blockers)
        self.assertIn("deliverable:docs:inconclusive", blockers)
        self.assertIn("predicate:docs:evidence.present:inconclusive", blockers)

    def test_prepares_one_intent_per_automated_attestor(self):
        first = self._attestor("Attestor 1")
        second = self._attestor("Attestor 2")
        decision = automation.prepare_automated_verdicts(self.submission)
        self.assertTrue(decision.allowed)
        self.assertEqual(len(decision.intents), 2)
        self.assertEqual(set(decision.reviewers), {str(first.id), str(second.id)})
        self.assertEqual(
            SignedIntent.objects.filter(intent="milestone.verdict").count(), 2
        )
        for intent in decision.intents:
            self.assertEqual(intent.payload["instruction"], "verify_milestone")
            self.assertEqual(intent.object_id, self.milestone.id)

    def test_preparation_is_idempotent_while_intents_are_pending(self):
        self._attestor("Attestor 1")
        self._attestor("Attestor 2")
        first = automation.prepare_automated_verdicts(self.submission)
        self.assertTrue(first.allowed)
        second = automation.prepare_automated_verdicts(self.submission)
        self.assertFalse(second.allowed)
        self.assertIn("all_automated_verdicts_submitted", second.blockers)
        self.assertEqual(
            SignedIntent.objects.filter(intent="milestone.verdict").count(), 2
        )

    def test_reject_recommendation_prepares_reject_intents(self):
        self.submission.evidence.all().delete()
        evaluation = services.run_criteria_evaluation(self.submission, force=True)
        self.assertEqual(evaluation.recommendation, "reject")
        self._attestor("Attestor 1")
        self._attestor("Attestor 2")
        decision = automation.prepare_automated_verdicts(self.submission, evaluation)
        self.assertTrue(decision.allowed)
        self.assertTrue(
            all(
                intent.payload["instruction"] == "reject_milestone"
                for intent in decision.intents
            )
        )

    def test_signer_rechecks_policy_and_blocks_human_mode(self):
        from apps.proof_engine.management.commands.attestor_sign import Command

        self.milestone.automation_mode = AutomationMode.HUMAN
        self.milestone.save(update_fields=["automation_mode", "updated_at"])
        intent = SignedIntent.objects.create(
            intent="milestone.verdict",
            object_type="milestone",
            object_id=self.milestone.id,
            payload={"instruction": "verify_milestone"},
            expires_at=timezone.now() + dt.timedelta(minutes=15),
        )
        error = Command()._policy_error(
            intent, {"instruction": "verify_milestone"}
        )
        self.assertIn("automation blocked", error)
        self.assertIn("automation_mode:human", error)

    def test_human_reviewers_are_not_used_by_automation(self):
        user = User.objects.create_user(role=UserRole.REVIEWER, display_name="Human")
        reviewer = Reviewer.objects.create(
            user=user,
            wallet_address=str(Keypair().pubkey()),
            approved_by=self.admin,
            approved_at=timezone.now(),
            active=True,
            is_automated=False,
        )
        ReviewerAssignment.objects.create(
            milestone=self.milestone, reviewer=reviewer, assigned_by=self.admin
        )
        blockers = automation.automation_blockers(self.milestone, self.evaluation)
        self.assertIn("no_assigned_automated_attestors", blockers)


class AutomationModeViewTests(AutomationTestBase):
    def _client(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def test_admin_can_enable_auto_mode(self):
        response = self._client(self.admin).post(
            f"/api/milestones/{self.milestone.id}/automation/",
            {"mode": "auto"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.milestone.refresh_from_db()
        self.assertEqual(self.milestone.automation_mode, AutomationMode.AUTO)

    def test_founder_cannot_enable_auto_mode(self):
        response = self._client(self.founder).post(
            f"/api/milestones/{self.milestone.id}/automation/",
            {"mode": "auto"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_invalid_mode_is_rejected(self):
        response = self._client(self.admin).post(
            f"/api/milestones/{self.milestone.id}/automation/",
            {"mode": "everything"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_founder_can_read_the_mode(self):
        response = self._client(self.founder).get(
            f"/api/milestones/{self.milestone.id}/automation/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["automation_mode"], "auto")


class TransactionBuilderTests(TestCase):
    def _payload(self, instruction="verify_milestone"):
        keypair = Keypair()
        wallet = str(keypair.pubkey())
        return keypair, {
            "instruction": instruction,
            "program_id": "CThoKseeGQf6wN4jVADhLm549Nw89rsNL8p684iTK8BB",
            "signer": wallet,
            "args": {"milestone_id_hex": "11" * 16},
            "accounts": {
                "reviewer_wallet": wallet,
                "registry": str(Keypair().pubkey()),
                "reviewer": str(Keypair().pubkey()),
                "project": str(Keypair().pubkey()),
                "milestone": str(Keypair().pubkey()),
                "verification": str(Keypair().pubkey()),
                "system_program": "11111111111111111111111111111111",
            },
        }

    def test_verify_instruction_uses_the_anchor_discriminator(self):
        _, payload = self._payload("verify_milestone")
        instruction = tx.instruction_for_payload(payload)
        expected = hashlib.sha256(b"global:verify_milestone").digest()[:8]
        self.assertEqual(bytes(instruction.data)[:8], expected)
        self.assertEqual(len(bytes(instruction.data)), 8 + 16)
        self.assertEqual(len(instruction.accounts), 7)
        self.assertTrue(instruction.accounts[0].is_signer)
        self.assertTrue(instruction.accounts[0].is_writable)

    def test_assign_reviewers_encodes_the_vec_and_remaining_accounts(self):
        keypair = Keypair()
        reviewer_one = str(Keypair().pubkey())
        reviewer_two = str(Keypair().pubkey())
        payload = {
            "instruction": "assign_reviewers",
            "program_id": "CThoKseeGQf6wN4jVADhLm549Nw89rsNL8p684iTK8BB",
            "signer": str(keypair.pubkey()),
            "args": {
                "milestone_id_hex": "22" * 16,
                "reviewers": [reviewer_one, reviewer_two],
                "required_approvals": 2,
            },
            "accounts": {
                "admin": str(keypair.pubkey()),
                "registry": str(Keypair().pubkey()),
                "project": str(Keypair().pubkey()),
                "milestone": str(Keypair().pubkey()),
                "reviewer_accounts": [
                    str(Keypair().pubkey()),
                    str(Keypair().pubkey()),
                ],
            },
        }
        instruction = tx.instruction_for_payload(payload)
        data = bytes(instruction.data)
        self.assertEqual(len(data), 8 + 16 + 4 + 64 + 1)
        self.assertEqual(int.from_bytes(data[24:28], "little"), 2)
        self.assertEqual(data[-1], 2)
        self.assertEqual(len(instruction.accounts), 6)

    def test_build_signed_transaction_checks_the_signer(self):
        keypair, payload = self._payload()
        transaction = tx.build_signed_transaction(
            payload, keypair, str(Hash.new_unique())
        )
        self.assertEqual(len(transaction.signatures), 1)
        self.assertTrue(all(transaction.verify_with_results()))

    def test_wrong_signer_is_rejected(self):
        _, payload = self._payload()
        with self.assertRaises(tx.TransactionBuildError):
            tx.build_signed_transaction(payload, Keypair(), str(Hash.new_unique()))


class SignerCommandTests(TestCase):
    def test_keypair_loader_accepts_solana_cli_json(self):
        import json
        import tempfile

        from apps.proof_engine.management.commands.attestor_sign import _load_keypair

        keypair = Keypair()
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump(list(bytes(keypair)), handle)
            path = handle.name
        try:
            loaded = _load_keypair(path)
        finally:
            import os

            os.unlink(path)
        self.assertEqual(loaded.pubkey(), keypair.pubkey())

    def test_submit_signs_sends_and_confirms(self):
        from unittest.mock import patch

        from apps.proof_engine.management.commands.attestor_sign import Command

        keypair = Keypair()
        wallet = str(keypair.pubkey())
        user = User.objects.create_user(role=UserRole.REVIEWER, display_name="Signer")
        Wallet.objects.create(user=user, address=wallet, is_primary=True)
        payload = {
            "instruction": "verify_milestone",
            "program_id": "CThoKseeGQf6wN4jVADhLm549Nw89rsNL8p684iTK8BB",
            "signer": wallet,
            "args": {"milestone_id_hex": "33" * 16},
            "accounts": {
                "reviewer_wallet": wallet,
                "registry": str(Keypair().pubkey()),
                "reviewer": str(Keypair().pubkey()),
                "project": str(Keypair().pubkey()),
                "milestone": str(Keypair().pubkey()),
                "verification": str(Keypair().pubkey()),
                "system_program": "11111111111111111111111111111111",
            },
        }
        intent = SignedIntent.objects.create(
            intent="milestone.verdict",
            object_type="milestone",
            object_id="00000000-0000-0000-0000-000000000001",
            payload=payload,
            expires_at=timezone.now() + dt.timedelta(minutes=15),
        )

        class Record:
            intent = "milestone.verdict"
            slot = 123

        with patch.object(
            Command, "_policy_error", return_value=None
        ), patch(
            "apps.proof_engine.management.commands.attestor_sign.rpc.get_latest_blockhash",
            return_value={"blockhash": str(Hash.new_unique())},
        ), patch(
            "apps.proof_engine.management.commands.attestor_sign.rpc.send_transaction",
            return_value="signature",
        ) as send, patch(
            "apps.proof_engine.management.commands.attestor_sign.confirm_intent",
            return_value=Record(),
        ) as confirm:
            Command()._submit(intent, payload, keypair)

        send.assert_called_once()
        confirm.assert_called_once()
        self.assertEqual(confirm.call_args.kwargs["signature"], "signature")
        self.assertEqual(confirm.call_args.kwargs["user"].id, user.id)


class AssignAttestorCommandTests(TestCase):
    def test_command_prepares_an_assign_intent(self):
        admin = User.objects.create_user(role=UserRole.ADMIN, display_name="Admin")
        admin_wallet = Keypair()
        Wallet.objects.create(
            user=admin, address=str(admin_wallet.pubkey()), is_primary=True
        )
        founder = User.objects.create_user(role=UserRole.FOUNDER, display_name="Founder")
        project = Project.objects.create(
            founder=founder,
            name="Orbit Tools",
            slug="orbit-tools-assign",
            description="A project for assignment tests.",
            application_status=ApplicationStatus.APPROVED,
            onchain_project_pda=str(Keypair().pubkey()),
        )
        milestone = Milestone.objects.create(
            project=project,
            title="Draft milestone",
            description="A draft milestone.",
            deadline=dt.date.today() + dt.timedelta(days=7),
            status=MilestoneStatus.DRAFT,
            required_approvals=2,
            created_by=founder,
            onchain_milestone_pda=str(Keypair().pubkey()),
        )
        for index in range(2):
            user = User.objects.create_user(
                role=UserRole.REVIEWER, display_name=f"Attestor {index}"
            )
            Reviewer.objects.create(
                user=user,
                wallet_address=str(Keypair().pubkey()),
                approved_by=admin,
                approved_at=timezone.now(),
                active=True,
                is_automated=True,
                onchain_reviewer_pda=str(Keypair().pubkey()),
            )

        call_command(
            "assign_automated_attestors",
            milestone=str(milestone.id),
            admin_wallet=str(admin_wallet.pubkey()),
            verbosity=0,
        )

        intent = SignedIntent.objects.get(intent="milestone.assign")
        self.assertEqual(intent.payload["instruction"], "assign_reviewers")
        self.assertEqual(len(intent.payload["args"]["reviewers"]), 2)
        self.assertEqual(intent.payload["args"]["required_approvals"], 2)


class RegisterAttestorCommandTests(TestCase):
    def test_command_creates_an_automated_reviewer_and_intent(self):
        admin = User.objects.create_user(role=UserRole.ADMIN, display_name="Admin")
        admin_keypair = Keypair()
        Wallet.objects.create(
            user=admin, address=str(admin_keypair.pubkey()), is_primary=True
        )
        attestor_wallet = str(Keypair().pubkey())

        call_command(
            "register_automated_attestor",
            wallet=attestor_wallet,
            name="Attestor One",
            admin_wallet=str(admin_keypair.pubkey()),
            verbosity=0,
        )

        reviewer = Reviewer.objects.get(wallet_address=attestor_wallet)
        self.assertTrue(reviewer.is_automated)
        self.assertEqual(reviewer.user.role, UserRole.REVIEWER)
        self.assertTrue(
            SignedIntent.objects.filter(
                intent="reviewer.add",
                payload__instruction="add_reviewer",
                payload__args__wallet=attestor_wallet,
            ).exists()
        )
