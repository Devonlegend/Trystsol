"""Sign and submit pending intents for configured wallets.

This is the only process that touches a private key. It is intentionally a
separate command, not part of the API server. It supports the instructions the
automated attestor and its one-time setup need:

* ``add_reviewer`` / ``assign_reviewers`` (admin bootstrapping)
* ``verify_milestone`` / ``reject_milestone`` (automated verdicts)

Key material is read from files, never from the database:

    ATTESTOR_KEYPAIRS='{"<wallet>": "/path/to/keypair.json"}'
    ATTESTOR_KEYPAIR_PATH=/path/to/keypair.json

or ``--keypair <wallet>=/path`` multiple times.

    python manage.py attestor_sign
    python manage.py attestor_sign --loop --interval 15
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from solders.keypair import Keypair

from apps.accounts.models import Wallet
from apps.chain import rpc, tx
from apps.chain.models import SignedIntent
from apps.chain.services import IntentError, confirm_intent
from apps.milestones.models import Milestone
from apps.proof_engine import automation
from apps.proof_engine.models import CriteriaEvaluation

CONFIRM_ATTEMPTS = 20


def _load_keypair(path: str) -> Keypair:
    raw = Path(path).read_text().strip()
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        try:
            return Keypair.from_base58_string(raw)
        except Exception as exc:
            raise CommandError(f"Keypair {path!r} is not valid JSON or base58.") from exc

    if isinstance(parsed, dict):
        parsed = parsed.get("secret_key") or parsed.get("keypair")
    if isinstance(parsed, str):
        try:
            return Keypair.from_base58_string(parsed)
        except Exception as exc:
            raise CommandError(f"Keypair {path!r} has an invalid base58 secret.") from exc
    if isinstance(parsed, list):
        try:
            return Keypair.from_bytes(bytes(parsed))
        except Exception as exc:
            raise CommandError(f"Keypair {path!r} has an invalid byte array.") from exc
    raise CommandError(f"Keypair {path!r} has an unsupported format.")


class Command(BaseCommand):
    help = "Sign and submit pending automated-attestor intents with local keypairs."

    def add_arguments(self, parser):
        parser.add_argument(
            "--keypair",
            action="append",
            default=[],
            metavar="WALLET=PATH",
            help="Keypair file, optionally prefixed by its wallet address.",
        )
        parser.add_argument(
            "--loop",
            action="store_true",
            help="Keep polling for new pending intents.",
        )
        parser.add_argument(
            "--interval",
            type=int,
            default=15,
            help="Seconds between loops (default 15).",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=20,
            help="Maximum intents to process per pass (default 20).",
        )

    def handle(self, *args, **options):
        keypairs = self._load_keypairs(options["keypair"])
        if not keypairs:
            raise CommandError(
                "No keypairs configured. Use --keypair or ATTESTOR_KEYPAIRS."
            )
        self.stdout.write(
            "Attestor signer loaded: " + ", ".join(sorted(keypairs))
        )
        if options["loop"]:
            self.stdout.write(
                f"Polling every {options['interval']}s. Press Ctrl-C to stop."
            )
            try:
                while True:
                    self._run_once(keypairs, options["limit"])
                    time.sleep(max(options["interval"], 1))
            except KeyboardInterrupt:
                self.stdout.write("Stopped.")
        else:
            self._run_once(keypairs, options["limit"])

    def _load_keypairs(self, entries: list[str]) -> dict[str, Keypair]:
        keypairs: dict[str, Keypair] = {}

        def add(wallet: str | None, path: str) -> None:
            keypair = _load_keypair(path)
            resolved = wallet or str(keypair.pubkey())
            keypairs[resolved] = keypair

        for entry in entries:
            if "=" in entry:
                wallet, path = entry.split("=", 1)
                add(wallet.strip(), path.strip())
            else:
                add(None, entry.strip())

        env_map = os.environ.get("ATTESTOR_KEYPAIRS", "").strip()
        if env_map:
            try:
                mapping = json.loads(env_map)
            except json.JSONDecodeError as exc:
                raise CommandError("ATTESTOR_KEYPAIRS must be a JSON object.") from exc
            if not isinstance(mapping, dict):
                raise CommandError("ATTESTOR_KEYPAIRS must be a JSON object.")
            for wallet, path in mapping.items():
                add(str(wallet), str(path))

        single = os.environ.get("ATTESTOR_KEYPAIR_PATH", "").strip()
        if single:
            add(None, single)

        return keypairs

    def _run_once(self, keypairs: dict[str, Keypair], limit: int) -> None:
        intents = list(
            SignedIntent.objects.filter(
                consumed_at__isnull=True, expires_at__gt=timezone.now()
            ).order_by("created_at")
        )
        processed = 0
        for intent in intents:
            if processed >= limit:
                break
            payload = intent.payload or {}
            signer = payload.get("signer")
            if signer not in keypairs:
                continue
            if payload.get("instruction") not in tx.SUPPORTED_INSTRUCTIONS:
                continue
            processed += 1
            self._submit(intent, payload, keypairs[signer])

    def _policy_error(self, intent: SignedIntent, payload: dict) -> str | None:
        """Re-check automation policy in the signer, not only in the API."""
        instruction = payload.get("instruction")
        if instruction not in ("verify_milestone", "reject_milestone"):
            return None
        if intent.object_type != "milestone":
            return "verdict intent is not for a milestone"
        milestone = (
            Milestone.objects.select_related("project")
            .filter(pk=intent.object_id)
            .first()
        )
        if milestone is None:
            return "milestone not found"
        evaluation = (
            CriteriaEvaluation.objects.filter(milestone=milestone)
            .order_by("-created_at")
            .first()
        )
        blockers = automation.automation_blockers(milestone, evaluation)
        if blockers:
            return "automation blocked: " + ", ".join(blockers)
        expected = "verify" if instruction == "verify_milestone" else "reject"
        if evaluation is not None and evaluation.recommendation != expected:
            return (
                f"intent wants {expected} but evaluation recommends "
                f"{evaluation.recommendation}"
            )
        return None

    def _submit(self, intent: SignedIntent, payload: dict, keypair: Keypair) -> None:
        policy_error = self._policy_error(intent, payload)
        if policy_error:
            self.stderr.write(f"Skipping {intent.id}: {policy_error}.")
            return

        wallet = Wallet.objects.select_related("user").filter(
            address=str(keypair.pubkey())
        ).first()
        if wallet is None:
            self.stderr.write(
                f"Skipping {intent.id}: no Wallet row for {keypair.pubkey()}."
            )
            return

        try:
            blockhash = rpc.get_latest_blockhash()
            recent = blockhash.get("blockhash")
            if not recent:
                self.stderr.write(f"Skipping {intent.id}: no recent blockhash.")
                return
            transaction = tx.build_signed_transaction(payload, keypair, recent)
            signature = rpc.send_transaction(bytes(transaction))
        except Exception as exc:
            self.stderr.write(
                f"Failed to submit {intent.id} ({payload.get('instruction')}): {exc}"
            )
            return

        self.stdout.write(
            f"Sent {payload.get('instruction')} for intent {intent.id}: {signature}"
        )
        for attempt in range(1, CONFIRM_ATTEMPTS + 1):
            try:
                record = confirm_intent(
                    intent_id=intent.id, signature=signature, user=wallet.user
                )
            except IntentError as exc:
                if exc.code in ("tx_not_found", "rpc_error", "tx_missing_meta"):
                    time.sleep(1)
                    continue
                self.stderr.write(
                    f"Confirmation failed for {intent.id}: {exc.code}: {exc}"
                )
                return
            self.stdout.write(
                f"Confirmed {record.intent} at slot {record.slot} "
                f"(attempt {attempt})."
            )
            return
        self.stderr.write(
            f"Sent {intent.id} but confirmation timed out; it will be reconciled later."
        )
