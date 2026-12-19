"""Create an automated reviewer and prepare its on-chain registration intent.

An automated attestor does not use SIWS. This command creates the system user,
wallet and reviewer rows, then prepares the admin-signed ``add_reviewer`` intent.
The ``attestor_sign`` process can sign that intent when an admin keypair is
configured, or an administrator can sign it through the normal wallet flow.

    python manage.py register_automated_attestor \
      --wallet <attestor-wallet> \
      --name "Attestor 1" \
      --admin-wallet <admin-wallet>
"""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.accounts.models import User, UserRole, Wallet
from apps.reviews.models import Reviewer
from apps.reviews.services import ReviewError, register_reviewer


class Command(BaseCommand):
    help = "Create an automated attestor reviewer and prepare its registration intent."

    def add_arguments(self, parser):
        parser.add_argument("--wallet", required=True, help="Attestor wallet address.")
        parser.add_argument("--name", default="Automated attestor", help="Display name.")
        parser.add_argument(
            "--admin-wallet",
            required=True,
            help="Wallet address of an existing admin user.",
        )

    def handle(self, *args, **options):
        wallet_address = options["wallet"].strip()
        admin_wallet = (
            Wallet.objects.select_related("user")
            .filter(address=options["admin_wallet"].strip())
            .first()
        )
        if admin_wallet is None or not admin_wallet.user.is_admin:
            raise CommandError("--admin-wallet must belong to an admin user.")

        wallet = Wallet.objects.select_related("user").filter(address=wallet_address).first()
        if wallet is None:
            user = User.objects.create_user(
                role=UserRole.REVIEWER, display_name=options["name"]
            )
            wallet = Wallet.objects.create(
                user=user, address=wallet_address, is_primary=True
            )
            self.stdout.write(f"Created system user {user.id} for {wallet_address}.")
        else:
            user = wallet.user
            if user.role != UserRole.REVIEWER:
                user.role = UserRole.REVIEWER
                user.save(update_fields=["role", "updated_at"])
            self.stdout.write(f"Reusing existing user {user.id} for {wallet_address}.")

        existing = Reviewer.objects.filter(wallet_address=wallet_address).first()
        if existing and existing.onchain_reviewer_pda:
            existing.is_automated = True
            existing.active = True
            existing.save(update_fields=["is_automated", "active", "updated_at"])
            self.stdout.write(
                self.style.SUCCESS(
                    f"Attestor {existing.id} already registered on-chain; marked automated."
                )
            )
            return

        try:
            reviewer, intent = register_reviewer(
                admin_wallet.user, wallet_address, is_automated=True
            )
        except ReviewError as exc:
            raise CommandError(f"Could not register attestor: {exc}") from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Attestor {reviewer.id} prepared. Sign the admin intent {intent.id} "
                f"(instruction add_reviewer) with the admin wallet."
            )
        )
        self.stdout.write(
            f"Registered at {timezone.now().isoformat()}; is_automated={reviewer.is_automated}."
        )
