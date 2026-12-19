from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import UUIDTimeStampedModel


class ValidatorKind(models.TextChoices):
    GITHUB = "github", "GitHub"
    SOLANA = "solana", "Solana"
    DOCUMENT = "document", "Document"
    DEPLOYMENT = "deployment", "Deployment"


class ValidationStatus(models.TextChoices):
    PASSED = "passed", "Passed"
    FAILED = "failed", "Failed"
    INCONCLUSIVE = "inconclusive", "Inconclusive"
    ERROR = "error", "Error"
    SKIPPED = "skipped", "Skipped"


class EvaluationRecommendation(models.TextChoices):
    VERIFY = "verify", "Verify"
    REJECT = "reject", "Reject"
    INCONCLUSIVE = "inconclusive", "Inconclusive"


class CriteriaEvaluation(UUIDTimeStampedModel):
    """Append-only shadow evaluation of a structured criteria spec.

    This record is a deterministic recommendation, not a milestone outcome. In
    shadow mode it is compared with human review but never applied.
    """

    milestone = models.ForeignKey(
        "milestones.Milestone", on_delete=models.PROTECT, related_name="criteria_evaluations"
    )
    submission = models.ForeignKey(
        "milestones.MilestoneSubmission",
        on_delete=models.PROTECT,
        related_name="criteria_evaluations",
    )
    spec_hash = models.BinaryField(max_length=32)
    schema_version = models.PositiveSmallIntegerField(default=1)
    evaluator_version = models.CharField(max_length=32)
    recommendation = models.CharField(max_length=16, choices=EvaluationRecommendation.choices)
    deliverables = models.JSONField(default=list, blank=True)
    summary = models.TextField(blank=True)
    dedupe_key = models.CharField(max_length=160, unique=True)

    class Meta:
        db_table = "proof_engine_criteria_evaluation"
        indexes = [
            models.Index(fields=["milestone", "created_at"]),
            models.Index(fields=["submission", "created_at"]),
            models.Index(fields=["recommendation"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    recommendation__in=[c[0] for c in EvaluationRecommendation.choices]
                ),
                name="criteria_evaluation_recommendation_valid",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Criteria evaluations are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Criteria evaluations are append-only.")

    def __str__(self) -> str:
        return f"{self.submission_id}:{self.evaluator_version}:{self.recommendation}"


class EvidenceValidation(UUIDTimeStampedModel):
    """Append-only record of one deterministic validation run.

    ``checks`` is a list of ``{key, label, status, detail}`` objects. The record is
    an observation, not a verdict: a passed check does not verify a milestone.
    """

    evidence = models.ForeignKey(
        "evidence.Evidence", on_delete=models.PROTECT, related_name="validations"
    )
    validator = models.CharField(max_length=16, choices=ValidatorKind.choices)
    status = models.CharField(max_length=16, choices=ValidationStatus.choices)
    checks = models.JSONField(default=list, blank=True)
    summary = models.TextField(blank=True)
    source = models.CharField(max_length=128, blank=True)
    source_url = models.CharField(max_length=2048, blank=True)
    fetched_at = models.DateTimeField(null=True, blank=True)
    dedupe_key = models.CharField(max_length=128, unique=True)
    raw = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "proof_engine_validation"
        indexes = [
            models.Index(fields=["evidence", "created_at"]),
            models.Index(fields=["status"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(validator__in=[c[0] for c in ValidatorKind.choices]),
                name="proof_validation_validator_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=[c[0] for c in ValidationStatus.choices]),
                name="proof_validation_status_valid",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Evidence validations are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Evidence validations are append-only.")

    def __str__(self) -> str:
        return f"{self.evidence_id}:{self.validator}:{self.status}"
