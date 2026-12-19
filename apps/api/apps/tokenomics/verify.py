"""Verify a declared tokenomics plan against token accounts on the chosen chain.

Verification means the declared amount is observed at the declared address. It
does not prove ownership, control or intent. Vesting is computed from the declared
linear cliff schedule, not from a provider's exact contract.
"""

from __future__ import annotations

import datetime as dt

from apps.integrations import solana_rpc

from . import escrows

MATCH = "observed_match"
SHORTFALL = "observed_shortfall"
EXCESS = "observed_excess"
UNKNOWN = "unknown"
DECLARED_ONLY = "declared_only"

LOCKED_BUCKETS = {"team", "insider", "advisor"}
TREASURY_BUCKETS = {"treasury"}


def _token_account(address: str, chain: str) -> dict:
    result = solana_rpc.call(
        chain,
        "getAccountInfo",
        [address, {"encoding": "jsonParsed", "commitment": "confirmed"}],
    )
    value = (result or {}).get("value")
    if not value:
        return {"found": False, "amount": 0, "owner": None}
    info = (((value.get("data") or {}).get("parsed") or {}).get("info") or {})
    token_amount = info.get("tokenAmount") or {}
    try:
        amount = int(token_amount.get("amount") or 0)
    except (TypeError, ValueError):
        amount = 0
    owner = info.get("owner")
    return {
        "found": True,
        "amount": amount,
        "owner": owner if isinstance(owner, str) else None,
    }


def _owner_balance(owner: str, mint: str, chain: str) -> int:
    result = solana_rpc.call(
        chain,
        "getTokenAccountsByOwner",
        [
            owner,
            {"mint": mint},
            {"encoding": "jsonParsed", "commitment": "confirmed"},
        ],
    )
    total = 0
    for item in (result or {}).get("value") or []:
        if not isinstance(item, dict):
            continue
        info = (
            (((item.get("account") or {}).get("data") or {}).get("parsed") or {}).get(
                "info"
            )
            or {}
        )
        try:
            total += int((info.get("tokenAmount") or {}).get("amount") or 0)
        except (TypeError, ValueError):
            continue
    return total


def vesting_state(
    amount: int, vesting: dict | None, now: dt.datetime
) -> tuple[int, int]:
    if not vesting:
        return amount, 0
    try:
        start = dt.date.fromisoformat(str(vesting.get("start")))
        cliff_days = int(vesting.get("cliff_days", 0))
        duration_days = int(vesting.get("duration_days"))
    except (TypeError, ValueError):
        return 0, amount
    start_at = dt.datetime.combine(start, dt.time.min, tzinfo=dt.timezone.utc)
    cliff_at = start_at + dt.timedelta(days=cliff_days)
    end_at = start_at + dt.timedelta(days=duration_days)
    if now <= cliff_at:
        return 0, amount
    if now >= end_at:
        return amount, 0
    span = (end_at - cliff_at).total_seconds()
    if span <= 0:
        return amount, 0
    fraction = (now - cliff_at).total_seconds() / span
    vested = int(amount * fraction)
    return vested, amount - vested


def verify_plan(
    plan,
    *,
    chain: str,
    now: dt.datetime,
    onchain_supply: int | None,
) -> dict:
    declared_total = 0
    buckets: list[dict] = []
    observed_supply = onchain_supply if onchain_supply and onchain_supply > 0 else None
    supply = observed_supply or int(plan.total_supply)
    now_ts = int(now.timestamp())

    for index, bucket in enumerate(plan.buckets or []):
        try:
            amount = int(bucket.get("amount") or 0)
        except (TypeError, ValueError):
            amount = 0
        declared_total += amount
        vesting = bucket.get("vesting")
        declared_vested, declared_unvested = vesting_state(amount, vesting, now)

        wallet = bucket.get("wallet") or ""
        token_account = bucket.get("token_account") or ""
        observed: int | None = None
        owner: str | None = None
        authority: str | None = None
        error: str | None = None
        escrow: dict | None = None
        escrow_error: str | None = None

        try:
            if token_account:
                account = _token_account(token_account, chain)
                observed = account["amount"]
                owner = account["owner"]
                authority = account["owner"]
            elif wallet:
                observed = _owner_balance(wallet, plan.mint, chain)
                owner = wallet
                authority = wallet
        except solana_rpc.SolanaRpcError as exc:
            error = str(exc)

        if authority:
            try:
                escrow = escrows.detect_escrow(authority, chain, now_ts)
            except solana_rpc.SolanaRpcError as exc:
                escrow_error = str(exc)

        escrow_decoded = bool(escrow and escrow.get("decoded"))
        allocation_total = amount
        if escrow_decoded:
            try:
                allocation_total = int(escrow.get("total") or amount)
            except (TypeError, ValueError):
                allocation_total = amount

        if error:
            status = UNKNOWN
        elif escrow_decoded:
            if allocation_total == amount:
                status = MATCH
            elif allocation_total < amount:
                status = SHORTFALL
            else:
                status = EXCESS
        elif observed is None:
            status = DECLARED_ONLY
        elif observed == amount:
            status = MATCH
        elif observed < amount:
            status = SHORTFALL
        else:
            status = EXCESS

        recipient_matches = None
        if escrow_decoded and wallet:
            recipient_matches = escrow.get("recipient") == wallet

        if escrow_decoded:
            vested = int(escrow.get("unlocked") or 0)
            unvested = int(escrow.get("unvested") or 0)
            vesting_source = "onchain"
        else:
            vested, unvested = declared_vested, declared_unvested
            vesting_source = "declared" if vesting else None

        backing = None
        if vesting or escrow_decoded:
            backing = observed is not None and observed >= unvested

        buckets.append(
            {
                "index": index,
                "bucket": bucket.get("bucket"),
                "label": bucket.get("label"),
                "wallet": wallet or None,
                "token_account": token_account or None,
                "owner": owner,
                "escrow": escrow,
                "escrow_error": escrow_error,
                "recipient_matches": recipient_matches,
                "allocation_total": str(allocation_total) if escrow_decoded else None,
                "declared_amount": str(amount),
                "observed_amount": None if observed is None else str(observed),
                "observed_pct": (
                    round(100 * observed / supply, 4)
                    if observed is not None and supply
                    else None
                ),
                "status": status,
                "error": error,
                "vesting": vesting,
                "vesting_source": vesting_source,
                "vested": str(vested) if (vesting or escrow_decoded) else None,
                "unvested": str(unvested) if (vesting or escrow_decoded) else None,
                "escrow_backed": backing,
            }
        )

    coverage = round(100 * declared_total / supply, 4) if supply else 0.0
    insider_amount = sum(
        int(item["declared_amount"])
        for item in buckets
        if item["bucket"] in LOCKED_BUCKETS
    )
    treasury_observed = sum(
        int(item["observed_amount"] or 0)
        for item in buckets
        if item["bucket"] in TREASURY_BUCKETS
    )
    locked = sum(
        int(item["unvested"] or 0)
        for item in buckets
        if (item["vesting"] or item["escrow"])
        and item["escrow_backed"] is True
        and not (item["escrow"] or {}).get("cancelled")
    )
    partial_circulating = max(0, supply - locked - treasury_observed)

    reasons: list[str] = []
    if observed_supply is None:
        reasons.append("On-chain supply is unavailable; the declared supply is used.")
    elif int(plan.total_supply) != observed_supply:
        reasons.append("Declared total supply does not match the on-chain supply.")
    if declared_total != supply:
        reasons.append(
            f"Declared buckets cover {coverage}% of supply; "
            f"{max(0, supply - declared_total)} base units are unaccounted."
        )
    if any(not (item["wallet"] or item["token_account"]) for item in buckets):
        reasons.append("At least one bucket has no wallet or token account to observe.")
    if any(item["status"] not in (MATCH, EXCESS) for item in buckets):
        reasons.append("At least one bucket balance is not fully observed.")
    if any(
        (item["vesting"] or item["escrow"]) and item["escrow_backed"] is not True
        for item in buckets
    ):
        reasons.append("At least one vesting bucket is not backed by the observed balance.")
    if any(item["recipient_matches"] is False for item in buckets):
        reasons.append("At least one escrow recipient does not match the declared wallet.")
    if any((item["escrow"] or {}).get("cancelled") for item in buckets):
        reasons.append("At least one escrow is cancelled.")
    if any(item["escrow"] and not item["escrow"].get("decoded") for item in buckets):
        reasons.append(
            "At least one escrow is held by a recognised program whose schedule is not decoded."
        )
    if any(item["escrow_error"] for item in buckets):
        reasons.append("At least one escrow account could not be read.")

    complete = not reasons
    return {
        "mint": plan.mint,
        "declared_total_supply": plan.total_supply,
        "onchain_supply": None if observed_supply is None else str(observed_supply),
        "supply_source": "on-chain" if observed_supply else "declared",
        "declared_total": str(declared_total),
        "coverage_pct": coverage,
        "unaccounted": str(max(0, supply - declared_total)),
        "buckets": buckets,
        "aggregates": {
            "insider_amount": str(insider_amount),
            "insider_pct": round(100 * insider_amount / supply, 4) if supply else 0.0,
            "treasury_observed": str(treasury_observed),
            "locked": str(locked),
            "circulating": str(partial_circulating),
            "circulating_complete": complete,
            "circulating_reasons": reasons,
        },
    }
