import datetime as dt
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from solders.keypair import Keypair

from apps.accounts.models import User, UserRole
from apps.evidence.models import Evidence
from apps.milestones.models import Milestone, MilestoneStatus, MilestoneSubmission
from apps.milestones.serializers import CriteriaCreateSerializer
from apps.projects.models import ApplicationStatus, Project
from apps.proof_engine import services
from apps.proof_engine.criteria import (
    SpecError,
    normalise_spec,
    spec_hash,
    validate_spec,
)
from apps.proof_engine.http import FetchError
from apps.proof_engine.models import CriteriaEvaluation
from apps.reviews.models import Review, Reviewer, ReviewerAssignment


def _spec(*extra_deliverables):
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
                },
                *extra_deliverables,
            ],
        }
    )


class CriteriaSchemaTests(TestCase):
    def test_hash_is_stable_across_key_order_and_defaults(self):
        first = _spec()
        second = normalise_spec(
            {
                "deliverables": [
                    {
                        "predicates": [
                            {"type": "evidence.present"},
                            {
                                "args": {"pattern": "^https://"},
                                "type": "evidence.uri_regex",
                            },
                        ],
                        "evidence_types": ["technical_documentation"],
                        "label": "Technical documentation",
                        "id": "docs",
                    }
                ]
            }
        )
        self.assertEqual(spec_hash(first), spec_hash(second))

    def test_missing_deliverables_is_rejected(self):
        with self.assertRaises(SpecError):
            validate_spec({"schema": 1, "deliverables": []})

    def test_unknown_predicate_is_rejected(self):
        with self.assertRaises(SpecError):
            validate_spec(
                normalise_spec(
                    {
                        "schema": 1,
                        "deliverables": [
                            {
                                "id": "x",
                                "predicates": [{"type": "not.a.predicate"}],
                            }
                        ],
                    }
                )
            )

    def test_unknown_evidence_type_is_rejected(self):
        with self.assertRaises(SpecError):
            validate_spec(
                normalise_spec(
                    {
                        "schema": 1,
                        "deliverables": [
                            {
                                "id": "x",
                                "predicates": [{"type": "evidence.present"}],
                                "evidence_types": ["made_up"],
                            }
                        ],
                    }
                )
            )

    def test_predicate_evidence_type_must_be_allowed_by_the_deliverable(self):
        with self.assertRaises(SpecError):
            validate_spec(
                normalise_spec(
                    {
                        "schema": 1,
                        "deliverables": [
                            {
                                "id": "x",
                                "predicates": [
                                    {
                                        "type": "evidence.present",
                                        "evidence_type": "solana_transaction",
                                    }
                                ],
                                "evidence_types": ["github_commit"],
                            }
                        ],
                    }
                )
            )


class CriteriaSerializerTests(TestCase):
    def test_spec_derives_the_canonical_hash(self):
        spec = _spec()
        serializer = CriteriaCreateSerializer(
            data={
                "version": 1,
                "criteria_uri": "https://example.test/criteria",
                "spec": spec,
            }
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(
            serializer.validated_data["criteria_hash"], spec_hash(spec).hex()
        )

    def test_spec_hash_mismatch_is_rejected(self):
        serializer = CriteriaCreateSerializer(
            data={
                "version": 1,
                "criteria_uri": "https://example.test/criteria",
                "criteria_hash": "a" * 64,
                "spec": _spec(),
            }
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("criteria_hash", serializer.errors)

    def test_criteria_hash_is_still_required_without_a_spec(self):
        serializer = CriteriaCreateSerializer(
            data={"version": 1, "criteria_uri": "https://example.test/criteria"}
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("criteria_hash", serializer.errors)


class CriteriaEvaluationTests(TestCase):
    def setUp(self):
        self.founder = User.objects.create_user(
            role=UserRole.FOUNDER, display_name="Founder"
        )
        self.project = Project.objects.create(
            founder=self.founder,
            name="Orbit Tools",
            slug="orbit-tools",
            description="A project for criteria tests.",
            application_status=ApplicationStatus.APPROVED,
        )
        self.spec = _spec()
        self.milestone = Milestone.objects.create(
            project=self.project,
            title="Devnet deployment",
            description="Deploy the program and document it.",
            deadline=dt.date.today() + dt.timedelta(days=7),
            status=MilestoneStatus.SUBMITTED,
            current_round=1,
            required_approvals=2,
            criteria_hash=spec_hash(self.spec),
            criteria_uri="https://example.test/criteria",
            criteria_spec=self.spec,
            created_by=self.founder,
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

    def test_matching_evidence_produces_a_verify_recommendation(self):
        evaluation = services.run_criteria_evaluation(self.submission)
        self.assertIsNotNone(evaluation)
        self.assertEqual(evaluation.recommendation, "verify")
        self.assertEqual(evaluation.deliverables[0]["status"], "passed")
        self.assertIn("Shadow recommendation: verify", evaluation.summary)

    def test_missing_required_deliverable_produces_a_reject_recommendation(self):
        spec = _spec(
            {
                "id": "contracts",
                "label": "Contracts deployed",
                "evidence_types": ["solana_program_id"],
                "predicates": [{"type": "evidence.present"}],
            }
        )
        self.milestone.criteria_spec = spec
        self.milestone.criteria_hash = spec_hash(spec)
        self.milestone.save(
            update_fields=["criteria_spec", "criteria_hash", "updated_at"]
        )
        evaluation = services.run_criteria_evaluation(self.submission)
        self.assertEqual(evaluation.recommendation, "reject")
        self.assertEqual(evaluation.deliverables[1]["status"], "failed")

    def test_evaluation_is_idempotent_and_append_only(self):
        first = services.run_criteria_evaluation(self.submission)
        second = services.run_criteria_evaluation(self.submission)
        self.assertEqual(first.id, second.id)
        self.assertEqual(CriteriaEvaluation.objects.count(), 1)

        first.summary = "changed"
        with self.assertRaises(ValidationError):
            first.save()
        with self.assertRaises(ValidationError):
            first.delete()

    def test_forced_run_appends_a_new_record(self):
        first = services.run_criteria_evaluation(self.submission)
        second = services.run_criteria_evaluation(self.submission, force=True)
        self.assertNotEqual(first.id, second.id)
        self.assertEqual(CriteriaEvaluation.objects.count(), 2)

    def test_missing_required_evidence_produces_a_reject_recommendation(self):
        self.submission.evidence.all().delete()
        evaluation = services.run_criteria_evaluation(self.submission)
        self.assertEqual(evaluation.recommendation, "reject")
        self.assertEqual(evaluation.deliverables[0]["status"], "failed")

    def test_inconclusive_source_never_becomes_a_pass(self):
        spec = normalise_spec(
            {
                "schema": 1,
                "deliverables": [
                    {
                        "id": "endpoint",
                        "evidence_types": ["api_endpoint"],
                        "predicates": [
                            {
                                "type": "http.status_equals",
                                "args": {"expected": 200},
                            }
                        ],
                    }
                ],
            }
        )
        self.milestone.criteria_spec = spec
        self.milestone.criteria_hash = spec_hash(spec)
        self.milestone.save(update_fields=["criteria_spec", "criteria_hash", "updated_at"])
        self.submission.evidence.all().delete()
        Evidence.objects.create(
            submission=self.submission,
            kind="url",
            evidence_type="api_endpoint",
            uri="https://example.test/health",
            sha256=b"h" * 32,
        )

        with patch(
            "apps.proof_engine.criteria.predicates.safe_get",
            side_effect=FetchError("dns_failure", "unreachable"),
        ):
            evaluation = services.run_criteria_evaluation(self.submission)
        self.assertEqual(evaluation.recommendation, "inconclusive")
        self.assertEqual(evaluation.deliverables[0]["status"], "inconclusive")

    def test_shadow_comparison_is_pending_until_human_verdicts_exist(self):
        evaluation = services.run_criteria_evaluation(self.submission)
        shadow = services.shadow_comparison(self.milestone, evaluation)
        self.assertEqual(shadow["human_outcome"], "pending")
        self.assertIsNone(shadow["agreement"])

    def test_shadow_comparison_agrees_with_two_human_verdicts(self):
        evaluation = services.run_criteria_evaluation(self.submission)
        reviewers = []
        for index in range(2):
            user = User.objects.create_user(
                role=UserRole.REVIEWER, display_name=f"Reviewer {index}"
            )
            reviewer = Reviewer.objects.create(
                user=user,
                wallet_address=str(Keypair().pubkey()),
                approved_by=self.founder,
                approved_at=timezone.now(),
            )
            ReviewerAssignment.objects.create(
                milestone=self.milestone, reviewer=reviewer, assigned_by=self.founder
            )
            Review.objects.create(
                milestone=self.milestone,
                submission=self.submission,
                round=1,
                reviewer=reviewer,
                decision="verify",
                criteria_hash=self.milestone.criteria_hash,
            )
            reviewers.append(reviewer)

        shadow = services.shadow_comparison(self.milestone, evaluation)
        self.assertEqual(shadow["human_outcome"], "verify")
        self.assertTrue(shadow["agreement"])
        self.assertEqual(shadow["detail"]["approvals"], 2)

    def test_report_exposes_rounds_and_shadow_comparison(self):
        services.run_criteria_evaluation(self.submission)
        report = services.criteria_report(self.milestone)
        self.assertTrue(report["has_structured_criteria"])
        self.assertEqual(report["overall"], "verify")
        self.assertEqual(len(report["rounds"]), 1)
        self.assertEqual(report["rounds"][0]["shadow"]["human_outcome"], "pending")
        self.assertEqual(report["automation"]["mode"], "human")
        self.assertFalse(report["automation"]["eligible"])

    def test_validation_task_also_records_a_shadow_evaluation(self):
        from apps.proof_engine.tasks import validate_submission_task

        evaluation = services.run_criteria_evaluation(self.submission)
        with patch.object(services, "validate_submission", return_value=[]), patch.object(
            services, "run_criteria_evaluation", return_value=evaluation
        ) as run:
            result = validate_submission_task(str(self.submission.id))
        run.assert_called_once()
        self.assertEqual(result["criteria_evaluation"], str(evaluation.id))


class CriteriaEvaluationViewTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(role=UserRole.ADMIN, display_name="Admin")
        self.founder = User.objects.create_user(
            role=UserRole.FOUNDER, display_name="Founder"
        )
        self.outsider = User.objects.create_user(
            role=UserRole.FOUNDER, display_name="Outsider"
        )
        self.project = Project.objects.create(
            founder=self.founder,
            name="Orbit Tools",
            slug="orbit-tools",
            description="A project for criteria view tests.",
            application_status=ApplicationStatus.APPROVED,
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
            criteria_hash=spec_hash(self.spec),
            criteria_uri="https://example.test/criteria",
            criteria_spec=self.spec,
            created_by=self.founder,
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

    def _client(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def _url(self):
        return f"/api/milestones/{self.milestone.id}/criteria-evaluation/"

    def test_founder_reads_the_shadow_report(self):
        services.run_criteria_evaluation(self.submission)
        response = self._client(self.founder).get(self._url())
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["has_structured_criteria"])
        self.assertEqual(response.json()["rounds"][0]["recommendation"], "verify")

    def test_outsider_cannot_read_the_report(self):
        response = self._client(self.outsider).get(self._url())
        self.assertEqual(response.status_code, 403)

    def test_admin_can_queue_evaluation(self):
        with patch(
            "apps.proof_engine.views.evaluate_criteria_task.delay"
        ) as delay:
            response = self._client(self.admin).post(self._url())
        self.assertEqual(response.status_code, 202)
        delay.assert_called_once()
        self.assertEqual(response.json()["queued"], 1)

    def test_founder_cannot_queue_evaluation(self):
        response = self._client(self.founder).post(self._url())
        self.assertEqual(response.status_code, 403)

    def test_milestone_without_a_spec_returns_a_clear_error(self):
        self.milestone.criteria_spec = {}
        self.milestone.save(update_fields=["criteria_spec", "updated_at"])
        response = self._client(self.admin).post(self._url())
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "no_structured_criteria")
