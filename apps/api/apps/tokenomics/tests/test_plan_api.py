from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.projects.models import Project
from apps.tokenomics.models import PlanStatus, TokenomicsPlan
from apps.tokenomics.services import active_plan, decide_plan

MINT = "So11111111111111111111111111111111111111112"
WALLET = "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin"
OTHER = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"


def plan_payload(total="1000"):
    return {
        "mint": MINT,
        "total_supply": total,
        "source": "founder_declared",
        "buckets": [
            {
                "bucket": "team",
                "label": "Core team",
                "wallet": WALLET,
                "amount": "600",
                "vesting": {
                    "start": "2026-01-01",
                    "cliff_days": 90,
                    "duration_days": 730,
                },
            },
            {
                "bucket": "treasury",
                "label": "Treasury",
                "wallet": OTHER,
                "amount": "400",
            },
        ],
    }


class TokenomicsPlanApiTests(TestCase):
    def setUp(self):
        self.founder = User.objects.create_user(
            role=UserRole.FOUNDER, display_name="Orbit"
        )
        self.admin = User.objects.create_user(role=UserRole.ADMIN, display_name="Admin")
        self.outsider = User.objects.create_user(
            role=UserRole.FOUNDER, display_name="Outsider"
        )
        self.project = Project.objects.create(
            founder=self.founder,
            name="Orbit",
            slug="orbit",
            description="A project.",
        )
        self.client = APIClient()

    def auth(self, user):
        self.client.force_authenticate(user=user)

    def submit(self, payload=None):
        return self.client.post(
            f"/api/preflight/projects/{self.project.id}/tokenomics/",
            payload or plan_payload(),
            format="json",
        )

    def test_founder_submits_a_pending_plan(self):
        self.auth(self.founder)
        response = self.submit()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["plan"]["status"], "pending")
        self.assertIsNone(active_plan(self.project))

    def test_admin_can_list_pending_plans(self):
        self.auth(self.founder)
        self.assertEqual(self.submit().status_code, 201)
        self.auth(self.admin)
        response = self.client.get("/api/preflight/admin/tokenomics-plans/")
        self.assertEqual(response.status_code, 200)
        results = response.json()["results"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["project"]["slug"], "orbit")
        self.assertEqual(results[0]["mint"], MINT)
        self.assertEqual(results[0]["buckets"][0]["label"], "Core team")
        self.assertEqual(
            self.client.get(
                "/api/preflight/admin/tokenomics-plans/?status=all"
            ).json()["results"][0]["status"],
            "pending",
        )

    def test_non_admin_cannot_list_plans(self):
        self.auth(self.founder)
        self.assertEqual(
            self.client.get("/api/preflight/admin/tokenomics-plans/").status_code,
            403,
        )

    def test_mismatched_bucket_total_is_rejected(self):
        self.auth(self.founder)
        payload = plan_payload()
        payload["buckets"][0]["amount"] = "500"
        response = self.submit(payload)
        self.assertEqual(response.status_code, 400)

    def test_outsider_cannot_submit(self):
        self.auth(self.outsider)
        self.assertEqual(self.submit().status_code, 404)

    def test_only_one_pending_plan(self):
        self.auth(self.founder)
        self.assertEqual(self.submit().status_code, 201)
        self.assertEqual(self.submit().status_code, 400)

    def test_admin_approval_makes_plan_active(self):
        self.auth(self.founder)
        plan_id = self.submit().json()["plan"]["id"]
        self.auth(self.admin)
        response = self.client.post(
            f"/api/preflight/tokenomics/{plan_id}/decision/",
            {"decision": "approve", "note": "Reviewed."},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["plan"]["status"], "approved")
        self.assertEqual(active_plan(self.project).id, TokenomicsPlan.objects.get(pk=plan_id).id)

    def test_second_approval_supersedes_the_first(self):
        self.auth(self.founder)
        first_id = self.submit().json()["plan"]["id"]
        self.auth(self.admin)
        self.client.post(
            f"/api/preflight/tokenomics/{first_id}/decision/",
            {"decision": "approve"},
            format="json",
        )

        self.auth(self.founder)
        second_payload = plan_payload()
        second_payload["buckets"][0]["amount"] = "700"
        second_payload["buckets"][1]["amount"] = "300"
        second_id = self.submit(second_payload).json()["plan"]["id"]
        self.auth(self.admin)
        self.client.post(
            f"/api/preflight/tokenomics/{second_id}/decision/",
            {"decision": "approve"},
            format="json",
        )

        active = active_plan(self.project)
        self.assertEqual(str(active.id), second_id)
        self.assertEqual(str(active.supersedes_id), first_id)

    def test_non_admin_cannot_decide(self):
        self.auth(self.founder)
        plan_id = self.submit().json()["plan"]["id"]
        self.auth(self.founder)
        response = self.client.post(
            f"/api/preflight/tokenomics/{plan_id}/decision/",
            {"decision": "approve"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_decided_plan_is_immutable(self):
        self.auth(self.founder)
        plan_id = self.submit().json()["plan"]["id"]
        self.auth(self.admin)
        self.client.post(
            f"/api/preflight/tokenomics/{plan_id}/decision/",
            {"decision": "reject"},
            format="json",
        )
        plan = TokenomicsPlan.objects.get(pk=plan_id)
        plan.notes = "changed"
        with self.assertRaises(ValidationError):
            plan.save()

    def test_founder_can_read_plan_and_pending(self):
        self.auth(self.founder)
        self.submit()
        response = self.client.get(
            f"/api/preflight/projects/{self.project.id}/tokenomics/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["plan"])
        self.assertEqual(len(response.json()["pending"]), 1)

    def test_rejected_plan_never_becomes_active(self):
        self.auth(self.founder)
        plan_id = self.submit().json()["plan"]["id"]
        plan = TokenomicsPlan.objects.get(pk=plan_id)
        decide_plan(plan=plan, admin=self.admin, decision="reject", note="No evidence.")
        self.assertIsNone(active_plan(self.project))
        self.assertEqual(plan.status, PlanStatus.REJECTED)
