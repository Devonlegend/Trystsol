from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import UUIDTimeStampedModel


class PlanStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


class AllocationSource(models.TextChoices):
    FOUNDER_DECLARED = "founder_declared", "Founder declaration"
    PROVIDER_CONFIG = "provider_config", "Provider configuration (supplied)"
    OTHER = "other", "Other"


class BucketType(models.TextChoices):
    TEAM = "team", "Team"
    INSIDER = "insider", "Insider"
    ADVISOR = "advisor", "Advisor"
    TREASURY = "treasury", "Treasury"
    LIQUIDITY = "liquidity", "Liquidity"
    PUBLIC_SALE = "public_sale", "Public sale"
    COMMUNITY = "community", "Community"
    ECOSYSTEM = "ecosystem", "Ecosystem"
    OTHER = "other", "Other"


class TokenomicsPlan(UUIDTimeStampedModel):
    """A declared allocation plan, versioned and admin-approved.

    The plan is the only source of team, insider, vesting and treasury allocation.
    Chain data can verify holdings and escrow backing, but not intent or ownership.
    """

    project = models.ForeignKey(
        "projects.Project",
        on_delete=models.CASCADE,
        related_name="tokenomics_plans",
    )
    mint = models.CharField(max_length=44)
    total_supply = models.CharField(max_length=32)  # raw base units, decimal string
    source = models.CharField(
        max_length=32,
        choices=AllocationSource.choices,
        default=AllocationSource.FOUNDER_DECLARED,
    )
    buckets = models.JSONField(default=list)
    evidence_url = models.URLField(max_length=2048, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=16, choices=PlanStatus.choices, default=PlanStatus.PENDING
    )
    proposed_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="tokenomics_plans",
    )
    decided_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="tokenomics_decisions",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_note = models.CharField(max_length=280, blank=True)
    supersedes = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="superseded_by_link",
    )

    class Meta:
        db_table = "tokenomics_plan"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["project", "status"]),
            models.Index(fields=["mint"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    status__in=[choice[0] for choice in PlanStatus.choices]
                ),
                name="tokenomics_plan_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    source__in=[choice[0] for choice in AllocationSource.choices]
                ),
                name="tokenomics_plan_source_valid",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            previous = type(self).objects.filter(pk=self.pk).first()
            if previous and previous.status != PlanStatus.PENDING:
                raise ValidationError("A decided tokenomics plan cannot be changed.")
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.project_id}:{self.mint}:{self.status}"
