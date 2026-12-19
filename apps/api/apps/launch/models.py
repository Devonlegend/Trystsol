from django.conf import settings
from django.db import models

from apps.common.models import UUIDTimeStampedModel


class LaunchProviderKind(models.TextChoices):
    METEORA_DBC = "meteora_dbc", "Meteora Dynamic Bonding Curve"
    MOCK = "mock", "Mock (development only)"


class LaunchStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    AWAITING_SIGNATURE = "awaiting_signature", "Awaiting founder signature"
    SUBMITTED = "submitted", "Submitted"
    CONFIRMED = "confirmed", "Confirmed"
    FAILED = "failed", "Failed"


class Launch(UUIDTimeStampedModel):
    """A token launch built by a provider adapter and signed by the founder.

    The server builds an unsigned transaction and records the provider's
    response. It never holds the founder's key or signs the launch.
    """

    project = models.ForeignKey(
        "projects.Project", on_delete=models.CASCADE, related_name="launches"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_launches"
    )
    provider = models.CharField(
        max_length=32, choices=LaunchProviderKind.choices, default=LaunchProviderKind.METEORA_DBC
    )
    cluster = models.CharField(max_length=16, default="devnet")
    status = models.CharField(
        max_length=20, choices=LaunchStatus.choices, default=LaunchStatus.DRAFT
    )

    name = models.CharField(max_length=64)
    symbol = models.CharField(max_length=16)
    uri = models.CharField(max_length=2048)
    description = models.TextField(blank=True)

    creator_wallet = models.CharField(max_length=44)
    base_mint = models.CharField(max_length=44, blank=True)
    config_address = models.CharField(max_length=44, blank=True)
    pool_address = models.CharField(max_length=44, blank=True)

    unsigned_transaction = models.TextField(blank=True)
    blockhash = models.CharField(max_length=88, blank=True)
    last_valid_block_height = models.BigIntegerField(null=True, blank=True)
    required_signers = models.JSONField(default=list, blank=True)
    signatures = models.JSONField(default=list, blank=True)
    provider_payload = models.JSONField(default=dict, blank=True)
    error = models.TextField(blank=True)

    class Meta:
        db_table = "launch_launch"
        indexes = [
            models.Index(fields=["project", "status"]),
            models.Index(fields=["provider", "status"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(provider__in=[c[0] for c in LaunchProviderKind.choices]),
                name="launch_provider_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=[c[0] for c in LaunchStatus.choices]),
                name="launch_status_valid",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.project_id}:{self.symbol}:{self.status}"
