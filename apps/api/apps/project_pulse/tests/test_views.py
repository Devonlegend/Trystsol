from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.project_pulse.models import MetricType, ObservationStatus
from apps.project_pulse import services
from apps.projects.models import ApplicationStatus, Project


class PulseViewTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(role=UserRole.ADMIN, display_name="Admin")
        self.founder = User.objects.create_user(role=UserRole.FOUNDER, display_name="Founder")
        self.outsider = User.objects.create_user(role=UserRole.FOUNDER, display_name="Outsider")
        self.project = Project.objects.create(
            founder=self.founder,
            name="Orbit Tools",
            slug="orbit-tools",
            description="A project for pulse view tests.",
            application_status=ApplicationStatus.APPROVED,
        )
        self.draft = Project.objects.create(
            founder=self.founder,
            name="Draft Tools",
            slug="draft-tools",
            description="An unapproved project.",
            application_status=ApplicationStatus.DRAFT,
        )

    def _client(self, user=None):
        client = APIClient()
        if user:
            client.force_authenticate(user=user)
        return client

    def test_public_pulse_is_pending_without_metrics(self):
        response = self._client().get(f"/api/projects/{self.project.slug}/pulse/")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["status"], "pending")
        self.assertEqual(payload["metrics"], [])
        self.assertIn("not endorsements", payload["notice"])

    def test_unapproved_project_is_hidden(self):
        response = self._client().get(f"/api/projects/{self.draft.slug}/pulse/")
        self.assertEqual(response.status_code, 404)

    def test_public_pulse_returns_latest_metrics(self):
        services.record_metric(
            self.project,
            MetricType.DEPLOYMENT,
            ObservationStatus.OBSERVED,
            {"status_code": 200},
            source="test",
            observed_at=timezone.now(),
        )
        response = self._client().get(f"/api/projects/{self.project.slug}/pulse/")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["status"], "observed")
        self.assertEqual(payload["metrics"][0]["metric_type"], "deployment")
        self.assertEqual(payload["metrics"][0]["value"]["status_code"], 200)

    def test_non_admin_cannot_queue_collection(self):
        response = self._client(self.founder).post(
            f"/api/projects/{self.project.slug}/pulse/"
        )
        self.assertEqual(response.status_code, 403)

    def test_admin_can_queue_collection(self):
        with patch(
            "apps.project_pulse.views.collect_project_task.delay"
        ) as delay:
            response = self._client(self.admin).post(
                f"/api/projects/{self.project.slug}/pulse/"
            )
        self.assertEqual(response.status_code, 202)
        delay.assert_called_once()

    def test_founder_can_set_deployment_url(self):
        response = self._client(self.founder).patch(
            f"/api/projects/{self.project.id}/deployment/",
            {"deployment_url": "https://app.example.com"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.project.refresh_from_db()
        self.assertEqual(self.project.deployment_url, "https://app.example.com")

    def test_outsider_cannot_set_deployment_url(self):
        response = self._client(self.outsider).patch(
            f"/api/projects/{self.project.id}/deployment/",
            {"deployment_url": "https://app.example.com"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)
