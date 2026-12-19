"""Create an approved tokenomics plan for a Devnet demo.

This is a demo helper, not a production approval path. Real plans go through the
founder proposal and admin decision endpoints.
"""

from __future__ import annotations

import datetime as dt

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.projects.models import Project
from apps.tokenomics.models import AllocationSource, PlanStatus, TokenomicsPlan
from apps.tokenomics.services import active_plan
from apps.tokenomics.validation import PlanValidationError, validate_plan


class Command(BaseCommand):
    help = "Seed an approved, fully-vesting team plan for a Devnet pre-flight demo."

    def add_arguments(self, parser):
        parser.add_argument("--project", required=True, help="Project slug")
        parser.add_argument("--mint", required=True, help="Devnet mint address")
        parser.add_argument("--supply", required=True, help="Total supply in base units")
        parser.add_argument("--wallet", required=True, help="Team wallet address")
        parser.add_argument("--label", default="Demo team allocation")
        parser.add_argument("--vesting-days", type=int, default=365)
        parser.add_argument("--cliff-days", type=int, default=0)

    def handle(self, *args, **options):
        project = Project.objects.filter(slug=options["project"]).first()
        if project is None:
            raise CommandError("Project not found.")
        start = timezone.localdate()
        bucket = {
            "bucket": "team",
            "label": options["label"],
            "wallet": options["wallet"],
            "amount": str(options["supply"]),
            "vesting": {
                "start": start.isoformat(),
                "cliff_days": options["cliff_days"],
                "duration_days": options["vesting_days"],
            },
        }
        try:
            supply, buckets = validate_plan(
                total_supply=options["supply"], buckets=[bucket]
            )
        except PlanValidationError as exc:
            raise CommandError(str(exc)) from exc

        prior = active_plan(project)
        admin = User.objects.filter(role=UserRole.ADMIN).first()
        plan = TokenomicsPlan.objects.create(
            project=project,
            mint=options["mint"],
            total_supply=supply,
            source=AllocationSource.FOUNDER_DECLARED,
            buckets=buckets,
            notes="Seeded demo plan. Not a production approval.",
            status=PlanStatus.APPROVED,
            proposed_by=project.founder,
            decided_by=admin,
            decided_at=timezone.now(),
            supersedes=prior,
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Approved demo plan {plan.id} for {project.slug} / {plan.mint}"
            )
        )
