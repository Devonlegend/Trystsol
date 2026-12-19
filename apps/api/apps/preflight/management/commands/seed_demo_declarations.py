"""Seed a complete, honest demo dataset for the pre-flight and admin panels.

Idempotent helper. It creates:
- one published (approved) wallet label for the founder wallet;
- one pending wallet label proposal for an example liquidity wallet;
- one pending tokenomics plan for the project's Devnet launch mint.

It does not fabricate verified outcomes or on-chain records. Existing rows are
reused; run it before a workshop demo after the project has a confirmed Devnet
launch mint.
"""

from __future__ import annotations

import datetime as dt

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.preflight import services as label_services
from apps.preflight.models import ProposalStatus, WalletLabel, WalletLabelProposal
from apps.projects.models import Project
from apps.tokenomics import services as tokenomics_services
from apps.tokenomics.models import PlanStatus, TokenomicsPlan

EXAMPLE_LIQUIDITY_WALLET = "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin"


class Command(BaseCommand):
    help = "Seed approved/pending wallet labels and a pending tokenomics plan for a demo."

    def add_arguments(self, parser):
        parser.add_argument(
            "--project",
            default="orbit-tools-devnet-e2e-10",
            help="Project slug (default: orbit-tools-devnet-e2e-10)",
        )
        parser.add_argument("--mint", default="", help="Devnet mint (default: project.devnet_token_mint)")
        parser.add_argument(
            "--supply",
            default="1000000000000000",
            help="Total supply in base units (default: 1e15 = 1B tokens at 6 decimals)",
        )

    def handle(self, *args, **options):
        project = Project.objects.select_related("founder").filter(slug=options["project"]).first()
        if project is None:
            raise CommandError(f"Project not found: {options['project']}")
        admin = User.objects.filter(role=UserRole.ADMIN).first()
        if admin is None:
            raise CommandError("An admin user is required.")
        mint = (options["mint"] or project.devnet_token_mint or "").strip()
        if not mint:
            raise CommandError(
                "No mint supplied and the project has no confirmed devnet_token_mint."
            )
        team_wallet = (
            project.founder.wallets.filter(is_primary=True).first()
            or project.founder.wallets.first()
        )
        if team_wallet is None:
            raise CommandError("The project founder has no linked wallet.")
        admin_wallet = admin.wallets.filter(is_primary=True).first() or admin.wallets.first()
        if admin_wallet is None:
            raise CommandError("The admin has no linked wallet.")

        # 1. Published team label (approved through the normal lifecycle).
        published = WalletLabel.objects.filter(
            project=project,
            wallet=team_wallet.address,
            superseded_by_link__isnull=True,
        ).first()
        if published is None:
            proposal = label_services.propose_label(
                project=project,
                user=admin,
                wallet=team_wallet.address,
                role="team",
                note="Founder wallet declared for the demo. Declared, not verified.",
            )
            label_services.decide_proposal(
                proposal=proposal,
                admin=admin,
                decision="approve",
                note="Seeded demo approval.",
            )
            self.stdout.write(f"Published team label for {team_wallet.address}")
        else:
            self.stdout.write("Team label already exists; skipping.")

        # 2. Pending liquidity label proposal for the admin moderation queue.
        if not WalletLabelProposal.objects.filter(
            project=project,
            wallet=EXAMPLE_LIQUIDITY_WALLET,
            status=ProposalStatus.PENDING,
        ).exists():
            label_services.propose_label(
                project=project,
                user=project.founder,
                wallet=EXAMPLE_LIQUIDITY_WALLET,
                role="liquidity",
                note="Example liquidity wallet for the workshop demo. Declared, not verified.",
            )
            self.stdout.write("Created pending liquidity label proposal.")
        else:
            self.stdout.write("Pending liquidity label proposal already exists.")

        # 3. Pending tokenomics plan for the Devnet launch mint.
        if TokenomicsPlan.objects.filter(project=project, status=PlanStatus.PENDING).exists():
            self.stdout.write("A pending tokenomics plan already exists; skipping.")
        else:
            supply = int(options["supply"])
            team_amount = supply * 60 // 100
            treasury_amount = supply * 20 // 100
            liquidity_amount = supply - team_amount - treasury_amount
            start = timezone.localdate().isoformat()
            plan = tokenomics_services.propose_plan(
                project=project,
                user=project.founder,
                mint=mint,
                total_supply=str(supply),
                source="founder_declared",
                notes="Seeded demo plan. Team allocation vests linearly with a 90-day cliff.",
                buckets=[
                    {
                        "bucket": "team",
                        "label": "Core team (60%, 90d cliff / 730d)",
                        "wallet": team_wallet.address,
                        "amount": str(team_amount),
                        "vesting": {
                            "start": start,
                            "cliff_days": 90,
                            "duration_days": 730,
                        },
                    },
                    {
                        "bucket": "treasury",
                        "label": "Treasury (20%)",
                        "wallet": admin_wallet.address,
                        "amount": str(treasury_amount),
                    },
                    {
                        "bucket": "liquidity",
                        "label": "Liquidity (20%)",
                        "wallet": EXAMPLE_LIQUIDITY_WALLET,
                        "amount": str(liquidity_amount),
                    },
                ],
            )
            self.stdout.write(f"Created pending tokenomics plan {plan.id} for mint {mint}")

        self.stdout.write(self.style.SUCCESS("Demo declarations seeded."))
