"""Build and sign the small set of Anchor instructions the attestor needs.

Only the deterministic, low-level transaction construction lives here. The
server never imports this module unless a key-holding signer process is running.
Supported instructions:

* ``add_reviewer``          (admin)
* ``assign_reviewers``      (admin)
* ``verify_milestone``      (automated attestor)
* ``reject_milestone``      (automated attestor)
"""

from __future__ import annotations

import hashlib
import struct

from solders.hash import Hash
from solders.instruction import AccountMeta, Instruction
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.transaction import Transaction

SUPPORTED_INSTRUCTIONS = {
    "add_reviewer",
    "assign_reviewers",
    "verify_milestone",
    "reject_milestone",
}


class TransactionBuildError(ValueError):
    pass


def anchor_discriminator(name: str) -> bytes:
    return hashlib.sha256(f"global:{name}".encode("utf-8")).digest()[:8]


def _pubkey(value: str) -> Pubkey:
    try:
        return Pubkey.from_string(value)
    except Exception as exc:  # solders raises ValueError subclasses
        raise TransactionBuildError(f"Invalid public key: {value!r}.") from exc


def _system_program() -> Pubkey:
    return Pubkey.from_string("11111111111111111111111111111111")


def _milestone_id(args: dict) -> bytes:
    try:
        raw = bytes.fromhex(args["milestone_id_hex"])
    except (KeyError, TypeError, ValueError) as exc:
        raise TransactionBuildError("milestone_id_hex is missing or invalid.") from exc
    if len(raw) != 16:
        raise TransactionBuildError("milestone_id_hex must be 16 bytes.")
    return raw


def instruction_for_payload(payload: dict) -> Instruction:
    """Build the Anchor instruction for a server-prepared intent payload."""
    name = payload.get("instruction")
    if name not in SUPPORTED_INSTRUCTIONS:
        raise TransactionBuildError(f"Unsupported instruction: {name!r}.")
    args = payload.get("args") or {}
    accounts = payload.get("accounts") or {}
    program_id = _pubkey(payload.get("program_id") or "")

    if name == "add_reviewer":
        wallet = _pubkey(args.get("wallet") or "")
        data = anchor_discriminator(name) + bytes(wallet)
        metas = [
            AccountMeta(_pubkey(accounts["admin"]), is_signer=True, is_writable=True),
            AccountMeta(_pubkey(accounts["registry"]), is_signer=False, is_writable=True),
            AccountMeta(_pubkey(accounts["reviewer"]), is_signer=False, is_writable=True),
            AccountMeta(_system_program(), is_signer=False, is_writable=False),
        ]
        return Instruction(program_id, data, metas)

    if name == "assign_reviewers":
        reviewer_wallets = args.get("reviewers") or []
        if not reviewer_wallets:
            raise TransactionBuildError("assign_reviewers requires at least one reviewer.")
        data = (
            anchor_discriminator(name)
            + _milestone_id(args)
            + struct.pack("<I", len(reviewer_wallets))
            + b"".join(bytes(_pubkey(wallet)) for wallet in reviewer_wallets)
            + bytes([int(args.get("required_approvals") or 0)])
        )
        metas = [
            AccountMeta(_pubkey(accounts["admin"]), is_signer=True, is_writable=True),
            AccountMeta(_pubkey(accounts["registry"]), is_signer=False, is_writable=False),
            AccountMeta(_pubkey(accounts["project"]), is_signer=False, is_writable=False),
            AccountMeta(_pubkey(accounts["milestone"]), is_signer=False, is_writable=True),
        ]
        metas.extend(
            AccountMeta(_pubkey(wallet), is_signer=False, is_writable=False)
            for wallet in (accounts.get("reviewer_accounts") or [])
        )
        return Instruction(program_id, data, metas)

    # verify_milestone / reject_milestone share the same account layout
    data = anchor_discriminator(name) + _milestone_id(args)
    metas = [
        AccountMeta(_pubkey(accounts["reviewer_wallet"]), is_signer=True, is_writable=True),
        AccountMeta(_pubkey(accounts["registry"]), is_signer=False, is_writable=False),
        AccountMeta(_pubkey(accounts["reviewer"]), is_signer=False, is_writable=False),
        AccountMeta(_pubkey(accounts["project"]), is_signer=False, is_writable=False),
        AccountMeta(_pubkey(accounts["milestone"]), is_signer=False, is_writable=True),
        AccountMeta(_pubkey(accounts["verification"]), is_signer=False, is_writable=True),
        AccountMeta(_system_program(), is_signer=False, is_writable=False),
    ]
    return Instruction(program_id, data, metas)


def build_signed_transaction(
    payload: dict, keypair: Keypair, recent_blockhash: str
) -> Transaction:
    """Build, sign and return a transaction for the configured signer."""
    expected = payload.get("signer")
    actual = str(keypair.pubkey())
    if expected != actual:
        raise TransactionBuildError(
            f"Intent is for signer {expected!r}, not {actual!r}."
        )
    instruction = instruction_for_payload(payload)
    try:
        blockhash = Hash.from_string(recent_blockhash)
    except Exception as exc:
        raise TransactionBuildError("Invalid recent blockhash.") from exc
    return Transaction.new_signed_with_payer(
        [instruction], keypair.pubkey(), [keypair], blockhash
    )
