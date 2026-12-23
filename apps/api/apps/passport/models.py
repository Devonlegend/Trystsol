from django.conf import settings
from django.db import models

from apps.common.models import UUIDTimeStampedModel


class ContributionRole(models.TextChoices):
    FOUNDER = "founder", "Founder"
    # Reserved for when team members (ProjectMember) are modelled.
    CONTRIBUTOR = "contributor", "Contributor"


class BuilderContribution(UUIDTimeStampedModel):
    """Append-only record of a builder's verified contribution.

    Created only when a milestone reaches VERIFIED with at least two approvals.
    Rows are never scored or ranked; they back the Builder Passport history.
    """

    builder = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="builder_contributions",
    )
    project = models.ForeignKey(
        "projects.Project",
        on_delete=models.CASCADE,
        related_name="contributions",
    )
    milestone = models.ForeignKey(
        "milestones.Milestone",
        on_delete=models.CASCADE,
        related_name="contributions",
    )
    role = models.CharField(
        max_length=20,
        choices=ContributionRole.choices,
        default=ContributionRole.FOUNDER,
    )
    source = models.CharField(max_length=32, default="verified_milestone")
    verified_at = models.DateTimeField()
    chain_signature = models.CharField(max_length=88, blank=True)
    chain_slot = models.BigIntegerField(null=True, blank=True)

    class Meta:
        db_table = "passport_builder_contribution"
        ordering = ["-verified_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["builder", "milestone", "role"],
                name="builder_contribution_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(role__in=[c[0] for c in ContributionRole.choices]),
                name="builder_contribution_role_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["builder", "verified_at"]),
            models.Index(fields=["project"]),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError("BuilderContribution is append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("BuilderContribution is append-only.")

    def __str__(self) -> str:
        return f"{self.builder_id}:{self.milestone_id}:{self.role}"
