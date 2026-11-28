import datetime as dt
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.common.models import DataOrigin
from apps.integrations.models import GitHubAccount
from apps.milestones.models import Milestone, MilestoneStatus
from apps.project_pulse import services
from apps.project_pulse.models import MetricType, ObservationStatus, ProjectMetric
from apps.projects.models import ApplicationStatus, Project
from apps.proof_engine.http import FetchResponse


class MetricModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(role=UserRole.FOUNDER, display_name="Founder")
        self.project = Project.objects.create(
            founder=self.user,
            name="Orbit Tools",
            slug="orbit-tools",
            description="A project for pulse tests.",
            application_status=ApplicationStatus.APPROVED,
        )

    def test_same_hour_is_idempotent(self):
        now = timezone.now()
        first = services.record_metric(
            self.project,
            MetricType.DEPLOYMENT,
            ObservationStatus.OBSERVED,
            {"status_code": 200},
            source="test",
            observed_at=now,
        )
        second = services.record_metric(
            self.project,
            MetricType.DEPLOYMENT,
            ObservationStatus.OBSERVED,
            {"status_code": 500},
            source="test",
            observed_at=now,
        )
        self.assertEqual(first.id, second.id)
        self.assertEqual(ProjectMetric.objects.count(), 1)

    def test_different_hours_append(self):
        now = timezone.now().replace(minute=0, second=0, microsecond=0)
        services.record_metric(
            self.project, MetricType.DEPLOYMENT, ObservationStatus.OBSERVED, {}, source="test", observed_at=now
        )
        services.record_metric(
            self.project,
            MetricType.DEPLOYMENT,
            ObservationStatus.OBSERVED,
            {},
            source="test",
            observed_at=now + dt.timedelta(hours=1),
        )
        self.assertEqual(ProjectMetric.objects.count(), 2)

    def test_metrics_are_append_only(self):
        metric = services.record_metric(
            self.project, MetricType.DEPLOYMENT, ObservationStatus.OBSERVED, {}, source="test"
        )
        metric.value = {"changed": True}
        with self.assertRaises(ValidationError):
            metric.save()
        with self.assertRaises(ValidationError):
            metric.delete()

    def test_pulse_payload_uses_latest(self):
        now = timezone.now().replace(minute=0, second=0, microsecond=0)
        services.record_metric(
            self.project,
            MetricType.DEPLOYMENT,
            ObservationStatus.MISSING,
            {"reason": "old"},
            source="test",
            observed_at=now,
        )
        services.record_metric(
            self.project,
            MetricType.DEPLOYMENT,
            ObservationStatus.OBSERVED,
            {"status_code": 200},
            source="test",
            observed_at=now + dt.timedelta(hours=1),
        )
        payload = services.pulse_payload(self.project)
        self.assertEqual(payload["status"], "observed")
        self.assertEqual(payload["metrics"][0]["status"], "observed")
        self.assertEqual(payload["metrics"][0]["value"]["status_code"], 200)


class CollectorTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(role=UserRole.FOUNDER, display_name="Founder")
        self.project = Project.objects.create(
            founder=self.user,
            name="Orbit Tools",
            slug="orbit-tools",
            description="A project for pulse tests.",
            application_status=ApplicationStatus.APPROVED,
        )
        self.milestone = Milestone.objects.create(
            project=self.project,
            title="Devnet deployment",
            description="Deploy and document.",
            deadline=dt.date.today() + dt.timedelta(days=7),
            status=MilestoneStatus.VERIFIED,
            current_round=1,
            required_approvals=2,
            criteria_hash=b"c" * 32,
            criteria_uri="https://example.test/criteria",
            created_by=self.user,
        )

    def test_unconfigured_project_records_missing_data(self):
        metrics = services.collect_project(self.project)
        by_type = {metric.metric_type: metric for metric in metrics}
        self.assertEqual(len(metrics), 7)
        self.assertEqual(
            by_type[MetricType.MILESTONE_PROGRESS].status, ObservationStatus.OBSERVED
        )
        for metric_type in (
            MetricType.GITHUB_ACTIVITY,
            MetricType.DEPLOYMENT,
            MetricType.TREASURY,
            MetricType.TREASURY_CLAIM,
            MetricType.TOKEN,
            MetricType.ONCHAIN_REGISTRY,
        ):
            self.assertEqual(by_type[metric_type].status, ObservationStatus.MISSING)

    def test_all_sources_record_observed_metrics(self):
        self.project.deployment_url = "https://app.example.com"
        self.project.treasury_wallet = "4Nd1mBQtrMJVYVfKf2PJy9NZUZdTAsp7D4xWLs4gDB4T"
        self.project.token_mint = "4Nd1mBQtrMJVYVfKf2PJy9NZUZdTAsp7D4xWLs4gDB4T"
        self.project.onchain_project_pda = "4Nd1mBQtrMJVYVfKf2PJy9NZUZdTAsp7D4xWLs4gDB4T"
        self.project.save()
        GitHubAccount.objects.create(
            project=self.project,
            linked_by=self.user,
            repo_url="https://github.com/example/orbit",
            repo_owner="example",
            repo_name="orbit",
            verified_at=timezone.now(),
        )
        with (
            patch.object(
                services.github,
                "fetch_activity",
                return_value={
                    "full_name": "example/orbit",
                    "stargazers_count": 3,
                    "forks_count": 1,
                    "open_issues_count": 2,
                    "pushed_at": "2026-11-28T00:00:00Z",
                    "commits_since": 4,
                    "commits_since_capped": False,
                },
            ),
            patch.object(
                services,
                "safe_get",
                return_value=FetchResponse(
                    url="https://app.example.com",
                    status_code=200,
                    content_type="text/html",
                    content=b"ok",
                    headers={},
                ),
            ),
            patch.object(
                services.treasury,
                "get_treasury_snapshot",
                return_value={
                    "wallet": self.project.treasury_wallet,
                    "chain": "devnet",
                    "balance_sol": 1.5,
                    "recent_transactions": [{"signature": "a"}],
                    "source": "Solana Devnet RPC",
                    "source_url": "https://explorer.solana.com/address/x?cluster=devnet",
                    "caveats": ["declared wallet"],
                },
            ),
            patch.object(
                services.jupiter,
                "token_snapshot",
                return_value={
                    "token": {
                        "name": "Orbit",
                        "symbol": "ORB",
                        "usdPrice": 0.01,
                        "liquidity": 1000,
                        "holderCount": 10,
                    },
                    "price": {"usdPrice": 0.01},
                },
            ),
            patch.object(
                services.rpc_facts,
                "get_mint_facts",
                return_value={
                    "mint_authority": None,
                    "freeze_authority": None,
                    "supply": "1000",
                },
            ),
            patch.object(
                services.rpc,
                "get_account_info",
                return_value={"owner": "program", "executable": False},
            ),
        ):
            metrics = services.collect_project(self.project)
        by_type = {metric.metric_type: metric for metric in metrics}
        self.assertEqual(
            by_type[MetricType.GITHUB_ACTIVITY].status, ObservationStatus.OBSERVED
        )
        self.assertEqual(by_type[MetricType.DEPLOYMENT].status, ObservationStatus.OBSERVED)
        self.assertEqual(by_type[MetricType.TREASURY].status, ObservationStatus.OBSERVED)
        self.assertEqual(
            by_type[MetricType.TREASURY_CLAIM].status,
            ObservationStatus.UNVERIFIED_CLAIM,
        )
        self.assertEqual(by_type[MetricType.TOKEN].status, ObservationStatus.OBSERVED)
        self.assertEqual(
            by_type[MetricType.TOKEN].data_origin, DataOrigin.MAINNET
        )
        self.assertEqual(
            by_type[MetricType.ONCHAIN_REGISTRY].status, ObservationStatus.OBSERVED
        )

    def test_one_failed_collector_does_not_stop_the_rest(self):
        self.project.onchain_project_pda = "4Nd1mBQtrMJVYVfKf2PJy9NZUZdTAsp7D4xWLs4gDB4T"
        self.project.save()
        with patch.object(services.rpc, "get_account_info", side_effect=ValueError("boom")):
            metrics = services.collect_project(self.project)
        by_type = {metric.metric_type: metric for metric in metrics}
        self.assertEqual(
            by_type[MetricType.ONCHAIN_REGISTRY].status, ObservationStatus.MISSING
        )
        self.assertEqual(
            by_type[MetricType.MILESTONE_PROGRESS].status, ObservationStatus.OBSERVED
        )
