from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

from apps.common.models import UUIDTimeStampedModel

BASE58_ADDRESS_RE = r"^[1-9A-HJ-NP-Za-km-z]{32,44}$"
address_validator = RegexValidator(
    BASE58_ADDRESS_RE,
    "Enter a base58 Solana address.",
)


class WalletRole(models.TextChoices):
    TEAM = "team", "Team"
    INSIDER = "insider", "Insider"
    TREASURY = "treasury", "Treasury"
    VESTING = "vesting", "Vesting"
    LIQUIDITY = "liquidity", "Liquidity"
    OTHER = "other", "Other"


class WalletLabel(UUIDTimeStampedModel):
    """An append-only, declared link between a wallet and a project role.

    Nothing on Solana records wallet identity. A label is therefore a claim by the
    project, not a TrystSol finding. Labels are never edited or deleted: a
    correction is a new row whose ``supersedes`` points at the previous one.
    """

    project = models.ForeignKey(
        "projects.Project", on_delete=models.CASCADE, related_name="wallet_labels"
    )
    wallet = models.CharField(max_length=44, validators=[address_validator])
    role = models.CharField(max_length=16, choices=WalletRole.choices)
    declared_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="wallet_labels_declared",
    )
    evidence_url = models.URLField(max_length=2048, blank=True)
    note = models.CharField(max_length=280, blank=True)
    supersedes = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="superseded_by_link",
    )

    class Meta:
        db_table = "preflight_wallet_label"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["project", "wallet"]),
            models.Index(fields=["role"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=[choice[0] for choice in WalletRole.choices]),
                name="preflight_wallet_role_valid",
            )
        ]

    def clean(self):
        super().clean()
        if self.supersedes_id:
            if self.supersedes_id == self.id:
                raise ValidationError("A label cannot supersede itself.")
            if self.supersedes.project_id != self.project_id:
                raise ValidationError("A label can only supersede a label in the same project.")
            if self.supersedes.wallet != self.wallet:
                raise ValidationError("A label can only supersede a label for the same wallet.")

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Wallet labels are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Wallet labels are append-only.")

    def __str__(self) -> str:
        return f"{self.project_id}:{self.wallet}:{self.role}"


class ProposalStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


class WalletLabelProposal(UUIDTimeStampedModel):
    """A founder's request to publish a wallet label.

    Founders propose; an admin decides. Only an approved proposal creates a
    ``WalletLabel``. A decided proposal cannot be edited again.
    """

    project = models.ForeignKey(
        "projects.Project",
        on_delete=models.CASCADE,
        related_name="wallet_label_proposals",
    )
    wallet = models.CharField(max_length=44, validators=[address_validator])
    role = models.CharField(max_length=16, choices=WalletRole.choices)
    proposed_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="wallet_label_proposals",
    )
    evidence_url = models.URLField(max_length=2048, blank=True)
    note = models.CharField(max_length=280, blank=True)
    status = models.CharField(
        max_length=16, choices=ProposalStatus.choices, default=ProposalStatus.PENDING
    )
    decided_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="wallet_label_decisions",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_note = models.CharField(max_length=280, blank=True)

    class Meta:
        db_table = "preflight_wallet_label_proposal"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["project", "status"]),
            models.Index(fields=["wallet"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=[choice[0] for choice in WalletRole.choices]),
                name="preflight_proposal_role_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=[choice[0] for choice in ProposalStatus.choices]
                ),
                name="preflight_proposal_status_valid",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            previous = type(self).objects.filter(pk=self.pk).first()
            if previous and previous.status != ProposalStatus.PENDING:
                raise ValidationError("A decided proposal cannot be changed.")
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.project_id}:{self.wallet}:{self.role}:{self.status}"

