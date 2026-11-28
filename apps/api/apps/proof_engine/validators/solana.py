"""Deterministic Solana evidence checks.

Uses the server-side RPC (Helius) for reads. It verifies objective facts:
transaction existence/success and account existence/executability. It does not
interpret what a successful transaction means for a milestone.
"""

from __future__ import annotations

import base64
import re
from dataclasses import dataclass
from urllib.parse import urlparse

from django.conf import settings
from django.utils import timezone
from solders.pubkey import Pubkey

from apps.chain import rpc

from ..models import ValidatorKind
from .base import ValidationResult, errored, failed, passed

ADDRESS_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")
SIGNATURE_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{64,88}$")
EXPLORER_HOSTS = {"explorer.solana.com", "solscan.io"}


@dataclass(frozen=True)
class SolanaRef:
    kind: str
    value: str


def _explorer_parts(url: str) -> list[str]:
    parsed = urlparse((url or "").strip())
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Solana evidence URI must be http(s).")
    if parsed.netloc.lower() not in EXPLORER_HOSTS:
        raise ValueError("Solana evidence URI must be an explorer URL.")
    return [part for part in parsed.path.split("/") if part]


def parse_solana_ref(uri: str, evidence_type: str) -> SolanaRef:
    value = (uri or "").strip()
    kind = "tx" if evidence_type == "solana_transaction" else "address"
    if kind == "tx" and SIGNATURE_RE.match(value):
        return SolanaRef("tx", value)
    if kind == "address" and ADDRESS_RE.match(value):
        try:
            Pubkey.from_string(value)
        except Exception as exc:  # solders raises ValueError subclasses
            raise ValueError("Invalid Solana address.") from exc
        return SolanaRef("address", value)
    parts = _explorer_parts(value)
    for index, part in enumerate(parts):
        if part == "tx" and index + 1 < len(parts):
            signature = parts[index + 1]
            if SIGNATURE_RE.match(signature):
                return SolanaRef("tx", signature)
            raise ValueError("Explorer transaction signature is invalid.")
        if part in ("address", "account") and index + 1 < len(parts):
            address = parts[index + 1]
            if ADDRESS_RE.match(address):
                return SolanaRef("address", address)
            raise ValueError("Explorer account address is invalid.")
    raise ValueError("Unsupported Solana evidence URL.")


def _explorer_url(kind: str, value: str) -> str:
    cluster = getattr(settings, "SOLANA_CLUSTER", "devnet")
    suffix = "" if cluster == "mainnet" else f"?cluster={cluster}"
    return f"https://explorer.solana.com/{'tx' if kind == 'tx' else 'address'}/{value}{suffix}"


def validate(evidence) -> ValidationResult:
    fetched_at = timezone.now()
    kind = (
        "tx"
        if evidence.evidence_type == "solana_transaction"
        else "address"
    )
    try:
        ref = parse_solana_ref(evidence.uri, evidence.evidence_type)
    except (ValueError, rpc.RpcError) as exc:
        return ValidationResult(
            validator=ValidatorKind.SOLANA,
            checks=[failed("url", "Solana reference is valid", str(exc))],
            summary="The evidence is not a supported Solana transaction or address.",
            source="Solana reference parser",
            fetched_at=fetched_at,
        )

    try:
        if kind == "tx":
            transaction = rpc.get_transaction(ref.value)
            if transaction is None:
                return ValidationResult(
                    validator=ValidatorKind.SOLANA,
                    checks=[
                        failed(
                            "exists",
                            "Transaction exists",
                            "RPC returned no transaction for the signature.",
                        )
                    ],
                    summary="The Solana transaction was not found.",
                    source="Solana RPC",
                    source_url=_explorer_url("tx", ref.value),
                    fetched_at=fetched_at,
                )
            meta = transaction.get("meta") or {}
            message = (transaction.get("transaction") or {}).get("message") or {}
            header = message.get("header") or {}
            signers_required = int(header.get("numRequiredSignatures") or 0)
            account_keys = message.get("accountKeys") or []
            checks = [
                passed("exists", "Transaction exists", ref.value),
                (
                    passed("success", "Transaction succeeded")
                    if meta.get("err") is None
                    else failed("success", "Transaction succeeded", str(meta.get("err")))
                ),
                passed("slot", "Transaction slot", str(transaction.get("slot") or "")),
                passed(
                    "block_time",
                    "Transaction block time",
                    str(transaction.get("blockTime") or ""),
                ),
            ]
            if signers_required and len(account_keys) >= signers_required:
                checks.append(
                    passed(
                        "signers",
                        "Required signers present",
                        ", ".join(str(key) for key in account_keys[:signers_required]),
                    )
                )
            else:
                checks.append(
                    errored(
                        "signers",
                        "Required signers present",
                        "Transaction account keys are incomplete.",
                    )
                )
            checks.append(
                passed("fee", "Network fee paid", str(meta.get("fee") or 0))
            )
            return ValidationResult(
                validator=ValidatorKind.SOLANA,
                checks=checks,
                summary=(
                    "The transaction exists and its success flag is recorded. "
                    "This does not prove what the transaction accomplished."
                ),
                source="Solana RPC",
                source_url=_explorer_url("tx", ref.value),
                fetched_at=fetched_at,
                raw={
                    "signature": ref.value,
                    "slot": transaction.get("slot"),
                    "blockTime": transaction.get("blockTime"),
                    "err": meta.get("err"),
                    "fee": meta.get("fee"),
                },
            )

        account = rpc.get_account_info(ref.value)
        if account is None:
            return ValidationResult(
                validator=ValidatorKind.SOLANA,
                checks=[
                    failed(
                        "exists",
                        "Account exists",
                        "RPC returned no account for the address.",
                    )
                ],
                summary="The Solana account was not found.",
                source="Solana RPC",
                source_url=_explorer_url("address", ref.value),
                fetched_at=fetched_at,
            )
        executable = bool(account.get("executable"))
        data = account.get("data") or []
        try:
            data_length = (
                len(base64.b64decode(data[0]))
                if isinstance(data, list) and data
                else 0
            )
        except (ValueError, TypeError):
            data_length = 0
        checks = [
            passed("exists", "Account exists", ref.value),
            passed("owner", "Account owner", str(account.get("owner") or "")),
            (
                passed("executable", "Account is executable")
                if executable
                else failed("executable", "Account is executable", "Account is not a program.")
            ),
            passed("lamports", "Account lamports", str(account.get("lamports") or 0)),
            passed("data_length", "Account data length", str(data_length)),
        ]
        return ValidationResult(
            validator=ValidatorKind.SOLANA,
            checks=checks,
            summary=(
                "The account exists and its executable flag is recorded. "
                "This does not prove which instructions it implements."
            ),
            source="Solana RPC",
            source_url=_explorer_url("address", ref.value),
            fetched_at=fetched_at,
            raw={
                "address": ref.value,
                "owner": account.get("owner"),
                "executable": executable,
                "lamports": account.get("lamports"),
                "data_length": data_length,
            },
        )
    except rpc.RpcError as exc:
        return ValidationResult(
            validator=ValidatorKind.SOLANA,
            checks=[errored("rpc", "Solana RPC request", str(exc))],
            summary="Solana could not be checked.",
            source="Solana RPC",
            source_url=_explorer_url(kind, ref.value),
            fetched_at=fetched_at,
        )
