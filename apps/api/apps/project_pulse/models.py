from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import DataOrigin, UUIDTimeStampedModel


class MetricType(models.TextChoices):
    MILESTONE_PROGRESS = "milestone_progress", "Milestone progress"
    GITHUB_ACTIVITY = "github_activity", "GitHub activity"
    DEPLOYMENT = "deployment", "Deployment availability"
    TREASURY = "treasury", "Declared treasury balance"
    TREASURY_CLAIM = "treasury_claim", "Treasury ownership claim"
    TOKEN = "token", "Token information"
    ONCHAIN_REGISTRY = "onchain_registry", "On-chain registry"


class ObservationStatus(models.TextChoices):
    OBSERVED = "observed", "Observed"
    ESTIMATED = "estimated", "Estimated"
    MISSING = "missing", "Missing"
    UNVERIFIED_CLAIM = "unverified_claim", "Unverified founder claim"


class ProjectMetric(UUIDTimeStampedModel):
    """Append-only observation about a project.

    ``status`` is the important distinction: ``observed`` facts come from a source
    we read, ``unverified_claim`` is a founder declaration, ``estimated`` is derived
    and ``missing`` means the data could not be collected. Missing data is not a
    negative signal.
    """

    project = models.ForeignKey(
        "projects.Project", on_delete=models.CASCADE, related_name="metrics"
    )
    metric_type = models.CharField(max_length=32, choices=MetricType.choices)
    status = models.CharField(max_length=24, choices=ObservationStatus.choices)
    value = models.JSONField(default=dict, blank=True)
    source = models.CharField(max_length=128, blank=True)
    source_url = models.CharField(max_length=2048, blank=True)
    observed_at = models.DateTimeField()
    data_origin = models.CharField(
        max_length=16, choices=DataOrigin.choices, default=DataOrigin.DEVNET
    )
    caveats = models.JSONField(default=list, blank=True)
    dedupe_key = models.CharField(max_length=128, unique=True)

    class Meta:
        db_table = "project_pulse_metric"
        indexes = [
            models.Index(fields=["project", "metric_type", "observed_at"]),
            models.Index(fields=["status"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(metric_type__in=[c[0] for c in MetricType.choices]),
                name="project_metric_type_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=[c[0] for c in ObservationStatus.choices]),
                name="project_metric_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(data_origin__in=[c[0] for c in DataOrigin.choices]),
                name="project_metric_data_origin_valid",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Project metrics are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Project metrics are append-only.")

    def __str__(self) -> str:
        return f"{self.project_id}:{self.metric_type}:{self.status}"
