"""Prepare the admin-signed assignment intent for automated attestors.

Run after the attestors are registered on-chain. The ``attestor_sign`` process
can sign the resulting ``milestone.assign`` intent when the admin keypair is
configured.

    python manage.py assign_automated_attestors \
      --milestone <milestone-id> \
      --admin-wallet <admin-wallet>
"""

from __future__ import annotations

import uuid

from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import Wallet
from apps.milestones.models import Milestone
from apps.milestones.services import MilestoneError, assign_reviewers
from apps.reviews.models import Reviewer


class Command(BaseCommand):
    help = "Prepare an admin intent that assigns all registered automated attestors."

    def add_arguments(self, parser):
        parser.add_argument("--milestone", required=True, help="Milestone UUID.")
        parser.add_argument(
            "--admin-wallet", required=True, help="Wallet address of an admin user."
        )
        parser.add_argument(
            "--required-approvals",
            type=int,
            default=0,
            help="Defaults to the milestone's required_approvals.",
        )

    def handle(self, *args, **options):
        try:
            milestone_id = uuid.UUID(options["milestone"])
        except ValueError as exc:
            raise CommandError("--milestone must be a UUID.") from exc

        admin_wallet = (
            Wallet.objects.select_related("user")
            .filter(address=options["admin_wallet"])
            .first()
        )
        if admin_wallet is None or not admin_wallet.user.is_admin:
            raise CommandError("--admin-wallet must belong to an admin user.")

        milestone = Milestone.objects.select_related("project").filter(pk=milestone_id).first()
        if milestone is None:
            raise CommandError("Unknown milestone.")

        attestors = list(
            Reviewer.objects.filter(
                is_automated=True, active=True, onchain_reviewer_pda__gt=""
            ).order_by("created_at")
        )
        if not attestors:
            raise CommandError("No registered automated attestors are available.")

        required = options["required_approvals"] or milestone.required_approvals
        if required < 2:
            raise CommandError("Automated verdicts require at least two approvals.")
        if len(attestors) < required:
            raise CommandError(
                f"Need {required} automated attestors, found {len(attestors)}."
            )
        attestors = attestors[:required]

        try:
            intent = assign_reviewers(
                admin_wallet.user,
                milestone,
                reviewer_ids=[str(reviewer.id) for reviewer in attestors],
                required_approvals=required,
            )
        except MilestoneError as exc:
            raise CommandError(f"Could not prepare assignment: {exc}") from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Prepared assignment intent {intent.id} with {len(attestors)} "
                f"automated attestors (required_approvals={required})."
            )
        )
