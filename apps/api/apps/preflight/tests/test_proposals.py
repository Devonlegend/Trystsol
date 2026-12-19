from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.preflight.models import (
    ProposalStatus,
    WalletLabel,
    WalletLabelProposal,
    WalletRole,
)
from apps.preflight.services import active_labels
from apps.projects.models import Project

WALLET = "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin"
OTHER_WALLET = "So11111111111111111111111111111111111111112"


class WalletLabelProposalTests(TestCase):
    def setUp(self):
        self.founder = User.objects.create_user(
            role=UserRole.FOUNDER, display_name="Orbit"
        )
        self.admin = User.objects.create_user(
            role=UserRole.ADMIN, display_name="Admin"
        )
        self.outsider = User.objects.create_user(
            role=UserRole.FOUNDER, display_name="Outsider"
        )
        self.project = Project.objects.create(
            founder=self.founder,
            name="Orbit",
            slug="orbit",
            description="A project with declared wallets.",
        )
        self.client = APIClient()

    def auth(self, user):
        self.client.force_authenticate(user=user)

    def propose(self, wallet=WALLET, role="team"):
        return self.client.post(
            f"/api/preflight/projects/{self.project.id}/wallet-labels/",
            {"wallet": wallet, "role": role, "note": "Declared by the founder."},
            format="json",
        )

    def test_founder_can_propose_but_it_is_not_public_yet(self):
        self.auth(self.founder)
        response = self.propose()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["proposal"]["status"], "pending")
        self.assertEqual(active_labels(self.project), [])

    def test_outsider_cannot_propose(self):
        self.auth(self.outsider)
        response = self.propose()
        self.assertEqual(response.status_code, 404)

    def test_invalid_role_is_rejected(self):
        self.auth(self.founder)
        response = self.client.post(
            f"/api/preflight/projects/{self.project.id}/wallet-labels/",
            {"wallet": WALLET, "role": "founder"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_duplicate_pending_proposal_is_rejected(self):
        self.auth(self.founder)
        self.assertEqual(self.propose().status_code, 201)
        self.assertEqual(self.propose().status_code, 400)

    def test_admin_approves_and_label_becomes_active(self):
        self.auth(self.founder)
        proposal_id = self.propose(role="treasury").json()["proposal"]["id"]

        self.auth(self.admin)
        response = self.client.post(
            f"/api/preflight/proposals/{proposal_id}/decision/",
            {"decision": "approve", "note": "Evidence checked."},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["proposal"]["status"], "approved")
        labels = active_labels(self.project)
        self.assertEqual(len(labels), 1)
        self.assertEqual(labels[0].role, WalletRole.TREASURY)
        self.assertEqual(labels[0].declared_by, self.founder)

    def test_admin_rejects_and_no_label_is_created(self):
        self.auth(self.founder)
        proposal_id = self.propose().json()["proposal"]["id"]

        self.auth(self.admin)
        response = self.client.post(
            f"/api/preflight/proposals/{proposal_id}/decision/",
            {"decision": "reject"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(active_labels(self.project), [])
        self.assertEqual(
            WalletLabelProposal.objects.get(pk=proposal_id).status,
            ProposalStatus.REJECTED,
        )

    def test_non_admin_cannot_decide(self):
        self.auth(self.founder)
        proposal_id = self.propose().json()["proposal"]["id"]

        self.auth(self.founder)
        response = self.client.post(
            f"/api/preflight/proposals/{proposal_id}/decision/",
            {"decision": "approve"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_a_decided_proposal_cannot_be_edited(self):
        self.auth(self.founder)
        proposal_id = self.propose().json()["proposal"]["id"]
        self.auth(self.admin)
        self.client.post(
            f"/api/preflight/proposals/{proposal_id}/decision/",
            {"decision": "reject"},
            format="json",
        )
        proposal = WalletLabelProposal.objects.get(pk=proposal_id)
        proposal.note = "changed"
        with self.assertRaises(ValidationError):
            proposal.save()

    def test_approval_supersedes_an_existing_label_with_a_new_role(self):
        self.auth(self.founder)
        proposal_id = self.propose(wallet=WALLET, role="treasury").json()["proposal"][
            "id"
        ]
        first = WalletLabel.objects.create(
            project=self.project,
            wallet=WALLET,
            role=WalletRole.TEAM,
            declared_by=self.founder,
        )
        self.auth(self.admin)
        self.client.post(
            f"/api/preflight/proposals/{proposal_id}/decision/",
            {"decision": "approve"},
            format="json",
        )
        labels = active_labels(self.project)
        self.assertEqual(len(labels), 1)
        self.assertEqual(labels[0].role, WalletRole.TREASURY)
        self.assertEqual(labels[0].supersedes_id, first.id)

    def test_founder_can_list_published_labels_and_proposals(self):
        self.auth(self.founder)
        self.propose(wallet=OTHER_WALLET, role="liquidity")
        response = self.client.get(
            f"/api/preflight/projects/{self.project.id}/wallet-labels/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["proposals"]), 1)
        self.assertEqual(response.json()["labels"], [])

    def test_outsider_cannot_list_labels(self):
        self.auth(self.outsider)
        response = self.client.get(
            f"/api/preflight/projects/{self.project.id}/wallet-labels/"
        )
        self.assertEqual(response.status_code, 404)

    def test_admin_can_list_pending_label_proposals(self):
        self.auth(self.founder)
        self.propose()
        self.auth(self.admin)
        response = self.client.get("/api/preflight/admin/wallet-label-proposals/")
        self.assertEqual(response.status_code, 200)
        results = response.json()["results"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["project"]["slug"], "orbit")
        self.assertEqual(results[0]["wallet"], WALLET)

        rejected = self.client.get(
            "/api/preflight/admin/wallet-label-proposals/?status=approved"
        )
        self.assertEqual(rejected.json()["results"], [])

    def test_non_admin_cannot_list_label_proposals(self):
        self.auth(self.founder)
        self.assertEqual(
            self.client.get("/api/preflight/admin/wallet-label-proposals/").status_code,
            403,
        )
