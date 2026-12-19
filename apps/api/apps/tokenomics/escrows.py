"""Detect known lock, vesting and multisig programs from on-chain accounts.

Only Jupiter Lock is decoded. Its layout comes from the official IDL
(https://github.com/jup-ag/lock-sdk, `vestingEscrow`). Streamflow and Squads are
identified by program ownership; their schedules are not decoded in this version.
"""

from __future__ import annotations

import base64

from solders.pubkey import Pubkey

from apps.integrations import solana_rpc

JUPITER_LOCK_PROGRAM_ID = "LocpQgucEQHbqNABEYvBvwoxCPsSbG91A1QaQhQQqjn"
JUPITER_LOCK_DISCRIMINATOR = bytes([244, 119, 183, 4, 73, 116, 135, 195])

STREAMFLOW_DEVNET_PROGRAM_ID = "HqDGZjaVRXJ9MGRQEw7qDc2rAr6iH1n1kAQdCZaCMfMZ"
STREAMFLOW_MAINNET_PROGRAM_ID = "strmRqUCoQUgGUan5YhzUZa6KqdzwX5L6FpUxfmKg5m"
SQUADS_V4_PROGRAM_ID = "SQDS4ep65T869zMMBKyuUq6aD6EgTu8psMjkvj52pCf"
SQUADS_V3_PROGRAM_ID = "SMPLecH534NA9acpos4G6x7uf3LWbCAwZQE9e8ZekMu"

PROGRAMS = {
    JUPITER_LOCK_PROGRAM_ID: {
        "name": "Jupiter Lock",
        "kind": "vesting",
        "docs": "https://developers.jup.ag/docs/lock",
    },
    STREAMFLOW_DEVNET_PROGRAM_ID: {
        "name": "Streamflow (Devnet)",
        "kind": "stream",
        "docs": "https://docs.streamflow.finance",
    },
    STREAMFLOW_MAINNET_PROGRAM_ID: {
        "name": "Streamflow",
        "kind": "stream",
        "docs": "https://docs.streamflow.finance",
    },
    SQUADS_V4_PROGRAM_ID: {
        "name": "Squads v4",
        "kind": "multisig_vault",
        "docs": "https://docs.squads.so",
    },
    SQUADS_V3_PROGRAM_ID: {
        "name": "Squads v3",
        "kind": "multisig_vault",
        "docs": "https://docs.squads.so",
    },
}


def _u64(body: bytes, offset: int) -> int:
    return int.from_bytes(body[offset : offset + 8], "little")


def _key(body: bytes, offset: int) -> str:
    return str(Pubkey.from_bytes(body[offset : offset + 32]))


def unlocked_at(
    *,
    now: int,
    cliff_time: int,
    frequency: int,
    cliff_unlock_amount: int,
    amount_per_period: int,
    number_of_period: int,
) -> int:
    total = cliff_unlock_amount + amount_per_period * number_of_period
    if now < cliff_time:
        return 0
    if frequency <= 0:
        return cliff_unlock_amount
    elapsed = (now - cliff_time) // frequency
    unlocked = cliff_unlock_amount + min(elapsed, number_of_period) * amount_per_period
    return min(unlocked, total)


def parse_jupiter_lock(raw: bytes, now: int) -> dict | None:
    if len(raw) < 8 + 208 or raw[:8] != JUPITER_LOCK_DISCRIMINATOR:
        return None
    body = raw[8:]
    try:
        recipient = _key(body, 0)
        token_mint = _key(body, 32)
        creator = _key(body, 64)
        cancel_mode = body[130]
        cliff_time = _u64(body, 136)
        frequency = _u64(body, 144)
        cliff_unlock_amount = _u64(body, 152)
        amount_per_period = _u64(body, 160)
        number_of_period = _u64(body, 168)
        total_claimed = _u64(body, 176)
        vesting_start = _u64(body, 184)
        cancelled_at = _u64(body, 192)
    except (ValueError, IndexError):
        return None

    total = cliff_unlock_amount + amount_per_period * number_of_period
    unlocked = unlocked_at(
        now=now,
        cliff_time=cliff_time,
        frequency=frequency,
        cliff_unlock_amount=cliff_unlock_amount,
        amount_per_period=amount_per_period,
        number_of_period=number_of_period,
    )
    return {
        "program": "Jupiter Lock",
        "kind": "vesting",
        "decoded": True,
        "docs": PROGRAMS[JUPITER_LOCK_PROGRAM_ID]["docs"],
        "token_mint": token_mint,
        "recipient": recipient,
        "creator": creator,
        "cancel_mode": cancel_mode,
        "cliff_time": cliff_time,
        "frequency": frequency,
        "cliff_unlock_amount": str(cliff_unlock_amount),
        "amount_per_period": str(amount_per_period),
        "number_of_period": str(number_of_period),
        "total": str(total),
        "unlocked": str(unlocked),
        "unvested": str(max(0, total - unlocked)),
        "total_claimed": str(total_claimed),
        "vesting_start": vesting_start,
        "cancelled_at": cancelled_at,
        "cancelled": cancelled_at > 0,
    }


def detect_escrow(authority: str, chain: str, now: int) -> dict | None:
    """Return program metadata when ``authority`` is owned by a known program.

    A normal wallet is a system account, so this returns ``None`` after one RPC
    read. RPC failures raise ``SolanaRpcError`` for the caller to record.
    """
    result = solana_rpc.call(
        chain,
        "getAccountInfo",
        [authority, {"encoding": "base64", "commitment": "confirmed"}],
    )
    value = (result or {}).get("value")
    if not value:
        return None
    owner_program = value.get("owner")
    meta = PROGRAMS.get(owner_program)
    if meta is None:
        return None

    encoded = (value.get("data") or [""])[0]
    try:
        raw = base64.b64decode(encoded)
    except Exception:
        raw = b""

    base = {
        "program": meta["name"],
        "kind": meta["kind"],
        "account": authority,
        "owner_program": owner_program,
        "docs": meta["docs"],
        "source_url": solana_rpc.explorer_url(chain, "address", authority),
    }
    if owner_program == JUPITER_LOCK_PROGRAM_ID:
        parsed = parse_jupiter_lock(raw, now)
        if parsed is not None:
            parsed.update(base)
            return parsed
        return {**base, "decoded": False, "reason": "Jupiter Lock layout was not recognised."}
    return {
        **base,
        "decoded": False,
        "reason": f"{meta['name']} schedule is not decoded in this version.",
    }
