from django.conf import settings
from django.db import models

from apps.common.models import DataOrigin, UUIDTimeStampedModel


class CampaignStatus(models.TextChoices):
    DRAFT = "draft", "Draft (awaiting on-chain confirmation)"
    ACTIVE = "active", "Active"
    REFUNDING = "refunding", "Refunding"
    COMPLETED = "completed", "Completed"


class Campaign(UUIDTimeStampedModel):
    """A Devnet-only milestone-gated funding sandbox campaign (ADR-0025).

    Supporters pledge Devnet SOL into an on-chain vault. Tranches can only be
    released once the linked milestone is Verified on-chain, and the goal must be
    met by the deadline (all-or-nothing). No real-value funds are handled.
    """

    project = models.ForeignKey(
        "projects.Project", on_delete=models.CASCADE, related_name="funding_campaigns"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_campaigns"
    )
    founder_wallet = models.CharField(max_length=44)
    fee_recipient = models.CharField(max_length=44, blank=True)
    fee_bps = models.PositiveSmallIntegerField(default=200)
    launch = models.ForeignKey(
        "launch.Launch",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="funding_campaigns",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    goal_lamports = models.PositiveBigIntegerField()
    deadline = models.DateTimeField()
    status = models.CharField(
        max_length=16, choices=CampaignStatus.choices, default=CampaignStatus.DRAFT
    )
    total_raised = models.PositiveBigIntegerField(default=0)
    total_released = models.PositiveBigIntegerField(default=0)
    total_fees = models.PositiveBigIntegerField(default=0)
    refund_votes = models.PositiveBigIntegerField(default=0)
    refund_pool = models.PositiveBigIntegerField(default=0)
    campaign_pda = models.CharField(max_length=44, blank=True)
    vault_pda = models.CharField(max_length=44, blank=True)
    chain_signature = models.CharField(max_length=88, blank=True)
    chain_slot = models.BigIntegerField(null=True, blank=True)
    data_origin = models.CharField(
        max_length=16, choices=DataOrigin.choices, default=DataOrigin.DEVNET
    )

    class Meta:
        db_table = "funding_campaign"
        indexes = [
            models.Index(fields=["project", "status"]),
            models.Index(fields=["status", "deadline"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=[c[0] for c in CampaignStatus.choices]),
                name="campaign_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(data_origin__in=[c[0] for c in DataOrigin.choices]),
                name="campaign_data_origin_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(goal_lamports__gt=0), name="campaign_goal_positive"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.project_id}:{self.title}:{self.status}"


class CampaignTranche(UUIDTimeStampedModel):
    campaign = models.ForeignKey(
        Campaign, on_delete=models.CASCADE, related_name="tranches"
    )
    milestone = models.ForeignKey(
        "milestones.Milestone", on_delete=models.PROTECT, related_name="funding_tranches"
    )
    amount_lamports = models.PositiveBigIntegerField()
    order = models.PositiveSmallIntegerField(default=0)
    released = models.BooleanField(default=False)
    released_at = models.DateTimeField(null=True, blank=True)
    release_approvals = models.PositiveSmallIntegerField(default=0)
    released_amount = models.PositiveBigIntegerField(default=0)
    fee_amount = models.PositiveBigIntegerField(default=0)
    chain_signature = models.CharField(max_length=88, blank=True)

    class Meta:
        db_table = "funding_campaign_tranche"
        ordering = ["order", "created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["campaign", "milestone"], name="unique_campaign_milestone"
            ),
            models.UniqueConstraint(
                fields=["campaign", "order"], name="unique_campaign_tranche_order"
            ),
            models.CheckConstraint(
                condition=models.Q(amount_lamports__gt=0),
                name="tranche_amount_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.campaign_id}:{self.order}:{self.amount_lamports}"


class Contribution(UUIDTimeStampedModel):
    campaign = models.ForeignKey(
        Campaign, on_delete=models.CASCADE, related_name="contributions"
    )
    contributor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="funding_contributions"
    )
    contributor_wallet = models.CharField(max_length=44)
    amount_lamports = models.PositiveBigIntegerField()
    contribution_pda = models.CharField(max_length=44, blank=True)
    voted_refund = models.BooleanField(default=False)
    claimed = models.BooleanField(default=False)
    refunded_at = models.DateTimeField(null=True, blank=True)
    refund_lamports = models.PositiveBigIntegerField(default=0)
    chain_signature = models.CharField(max_length=88, blank=True)
    chain_slot = models.BigIntegerField(null=True, blank=True)
    refund_signature = models.CharField(max_length=88, blank=True)

    class Meta:
        db_table = "funding_contribution"
        indexes = [models.Index(fields=["campaign", "contributor"])]
        constraints = [
            models.UniqueConstraint(
                fields=["campaign", "contributor_wallet"],
                name="unique_campaign_contributor_wallet",
            ),
            models.CheckConstraint(
                condition=models.Q(amount_lamports__gt=0),
                name="contribution_amount_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.campaign_id}:{self.contributor_wallet}:{self.amount_lamports}"
