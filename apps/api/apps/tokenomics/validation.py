"""Validation for declared tokenomics plans.

Everything here is arithmetic on founder-supplied values. No value is inferred
from chain data.
"""

from __future__ import annotations

import datetime as dt
import re

ADDRESS_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")
DIGITS_RE = re.compile(r"^[0-9]{1,32}$")
MAX_BUCKETS = 50
BUCKET_TYPES = {
    "team",
    "insider",
    "advisor",
    "treasury",
    "liquidity",
    "public_sale",
    "community",
    "ecosystem",
    "other",
}


class PlanValidationError(Exception):
    pass


def _amount(value, field: str) -> int:
    text = str(value).strip()
    if not DIGITS_RE.match(text):
        raise PlanValidationError(f"{field} must be a whole number of base units.")
    number = int(text)
    if number <= 0:
        raise PlanValidationError(f"{field} must be greater than zero.")
    return number


def _address(value, field: str) -> str:
    text = str(value).strip()
    if not ADDRESS_RE.match(text):
        raise PlanValidationError(f"{field} must be a base58 Solana address.")
    return text


def _vesting(value) -> dict | None:
    if not value:
        return None
    if not isinstance(value, dict):
        raise PlanValidationError("Vesting must be an object.")
    try:
        start = dt.date.fromisoformat(str(value.get("start")))
    except ValueError as exc:
        raise PlanValidationError("Vesting start must be an ISO date.") from exc
    try:
        cliff_days = int(value.get("cliff_days", 0))
        duration_days = int(value.get("duration_days"))
    except (TypeError, ValueError) as exc:
        raise PlanValidationError("Vesting days must be integers.") from exc
    if cliff_days < 0 or duration_days < 1 or duration_days > 3650:
        raise PlanValidationError("Vesting duration must be 1-3650 days.")
    if cliff_days > duration_days:
        raise PlanValidationError("Vesting cliff cannot exceed the duration.")
    return {
        "start": start.isoformat(),
        "cliff_days": cliff_days,
        "duration_days": duration_days,
    }


def validate_plan(*, total_supply, buckets) -> tuple[str, list[dict]]:
    supply = _amount(total_supply, "total_supply")
    if not isinstance(buckets, list) or not buckets:
        raise PlanValidationError("At least one allocation bucket is required.")
    if len(buckets) > MAX_BUCKETS:
        raise PlanValidationError(f"At most {MAX_BUCKETS} buckets are allowed.")

    normalized: list[dict] = []
    seen_addresses: set[str] = set()
    total = 0

    for index, raw in enumerate(buckets, start=1):
        if not isinstance(raw, dict):
            raise PlanValidationError(f"Bucket {index} must be an object.")
        bucket_type = str(raw.get("bucket") or "").strip()
        if bucket_type not in BUCKET_TYPES:
            raise PlanValidationError(f"Bucket {index} has an unknown type.")
        label = str(raw.get("label") or "").strip()
        if not label or len(label) > 80:
            raise PlanValidationError(f"Bucket {index} needs a label of 1-80 characters.")

        wallet = raw.get("wallet") or ""
        token_account = raw.get("token_account") or ""
        wallet = _address(wallet, f"Bucket {index} wallet") if wallet else ""
        token_account = (
            _address(token_account, f"Bucket {index} token account")
            if token_account
            else ""
        )
        for address in (wallet, token_account):
            if address:
                if address in seen_addresses:
                    raise PlanValidationError(
                        f"Address {address} is used by more than one bucket; that would double count."
                    )
                seen_addresses.add(address)

        amount = _amount(raw.get("amount"), f"Bucket {index} amount")
        total += amount
        normalized.append(
            {
                "bucket": bucket_type,
                "label": label,
                "wallet": wallet,
                "token_account": token_account,
                "amount": str(amount),
                "vesting": _vesting(raw.get("vesting")),
            }
        )

    if total != supply:
        raise PlanValidationError(
            f"Bucket amounts total {total}, but total_supply is {supply}. "
            "They must match exactly."
        )
    return str(supply), normalized


def bucket_amounts(buckets: list[dict]) -> int:
    return sum(int(bucket.get("amount") or 0) for bucket in buckets)


def bucket_percentages(buckets: list[dict], supply: int) -> list[float]:
    if supply <= 0:
        return [0.0 for _ in buckets]
    return [round(100 * int(bucket.get("amount") or 0) / supply, 4) for bucket in buckets]
