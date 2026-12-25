"""Read-only checks for a Solana launch pre-flight report.

Each check is an observed fact with a source and a caveat. The status values are
deliberately not a score: ``attention`` means "look at this", ``unknown`` means
"not established", and neither is a verdict on the token.
"""

from __future__ import annotations

import base64
import datetime as dt
from typing import Any

from django.conf import settings
from django.utils import timezone
from solders.pubkey import Pubkey
from solders.transaction import Transaction, VersionedTransaction

from apps.integrations import jupiter, solana_rpc

OK = "no_issue_observed"
ATTENTION = "attention"
UNKNOWN = "unknown"
NA = "not_applicable"

STATUS_VALUES = (OK, ATTENTION, UNKNOWN, NA)

METAPLEX_PROGRAM_ID = Pubkey.from_string("metaqbxxUerdq28cj1RbAWkYQm3ybzjb6a8bt518x1s")

TOKEN_PROGRAM_ID = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
TOKEN_2022_PROGRAM_ID = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
ASSOCIATED_TOKEN_PROGRAM_ID = "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"
SYSTEM_PROGRAM_ID = "11111111111111111111111111111111"
COMPUTE_BUDGET_PROGRAM_ID = "ComputeBudget111111111111111111111111111111"
MEMO_PROGRAM_IDS = {
    "Memo1UhkJRfHyvLMcVucJwxXeuD728EqVDDwQDxFMNo",
    "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr",
}

RISKY_EXTENSIONS = {
    "permanentDelegate": "A permanent delegate can move or burn tokens from any holder.",
    "transferHook": "Every transfer executes a third-party program.",
    "defaultAccountState": "New token accounts can be created frozen by default.",
    "nonTransferable": "The token cannot be transferred.",
    "transferFeeConfig": "Transfers can be charged a fee set by the fee authority.",
    "confidentialTransferMint": "Transfer amounts are confidential.",
    "confidentialTransferFeeConfig": "Confidential transfer fees apply.",
    "mintCloseAuthority": "The mint account can be closed by an authority.",
    "interestBearingConfig": "A displayed interest rate is applied to balances.",
    "pausable": "Transfers can be paused by an authority.",
    "pausableConfig": "Transfers can be paused by an authority.",
    "permissionedBurn": "Burning tokens requires an authority.",
}

ALLOWED_PROGRAMS = {
    SYSTEM_PROGRAM_ID,
    TOKEN_PROGRAM_ID,
    TOKEN_2022_PROGRAM_ID,
    ASSOCIATED_TOKEN_PROGRAM_ID,
    COMPUTE_BUDGET_PROGRAM_ID,
    str(METAPLEX_PROGRAM_ID),
    settings.PROGRAM_ID,
} | MEMO_PROGRAM_IDS

TOP1_ATTENTION_PCT = 20.0
TOP10_ATTENTION_PCT = 50.0
HOLDER_SAMPLE = 10
LIQUIDITY_ATTENTION_USD = 10_000.0


def check(
    *,
    key: str,
    label: str,
    status: str,
    observed: Any,
    source: str,
    source_url: str,
    caveat: str,
    fetched_at: dt.datetime,
) -> dict:
    if status not in STATUS_VALUES:
        raise ValueError(f"Unknown check status: {status}")
    return {
        "id": key,
        "label": label,
        "status": status,
        "observed": observed,
        "source": source,
        "source_url": source_url,
        "caveat": caveat,
        "fetched_at": fetched_at,
    }


def unknown_check(
    *,
    key: str,
    label: str,
    chain: str,
    address: str,
    error: str,
    fetched_at: dt.datetime,
    kind: str = "address",
) -> dict:
    return check(
        key=key,
        label=label,
        status=UNKNOWN,
        observed={"error": error},
        source=solana_rpc.source_label(chain),
        source_url=solana_rpc.explorer_url(chain, kind, address),
        caveat="This check could not be completed. Missing data is not a clean result.",
        fetched_at=fetched_at,
    )


def address_kind_check(
    *,
    address: str,
    address_kind: str,
    chain: str,
    fetched_at: dt.datetime,
) -> dict:
    if address_kind == "token_account":
        caveat = (
            "This is a token account, not a wallet or mint. Mint and wallet checks "
            "were not run."
        )
        status = NA
    elif address_kind == "program":
        caveat = (
            "This is an executable Solana program, not a wallet or mint. Mint and "
            "wallet checks were not run."
        )
        status = NA
    else:
        caveat = (
            "This address is empty or its account type could not be identified. It was "
            "not treated as a wallet or mint."
        )
        status = UNKNOWN
    return check(
        key="address.kind",
        label="Address type",
        status=status,
        observed={"address": address, "address_kind": address_kind},
        source=solana_rpc.source_label(chain),
        source_url=solana_rpc.explorer_url(chain, "address", address),
        caveat=caveat,
        fetched_at=fetched_at,
    )


# --- Contract ---------------------------------------------------------------


def mint_contract_checks(*, mint: str, chain: str, facts: dict, now: dt.datetime) -> list[dict]:
    source = solana_rpc.source_label(chain)
    source_url = solana_rpc.explorer_url(chain, "address", mint)

    if not facts.get("found"):
        return [
            check(
                key="contract.mint_account",
                label="Mint account",
                status=UNKNOWN,
                observed={"found": False},
                source=source,
                source_url=source_url,
                caveat="No mint account was found at this address on this cluster.",
                fetched_at=now,
            )
        ]

    checks = [
        check(
            key="contract.mint_authority",
            label="Mint authority",
            status=ATTENTION if facts.get("mint_authority") else OK,
            observed={"mint_authority": facts.get("mint_authority")},
            source=source,
            source_url=source_url,
            caveat=(
                "A mint authority can create more supply. A null authority can never "
                "mint again, but is not a guarantee of safety."
            ),
            fetched_at=now,
        ),
        check(
            key="contract.freeze_authority",
            label="Freeze authority",
            status=ATTENTION if facts.get("freeze_authority") else OK,
            observed={"freeze_authority": facts.get("freeze_authority")},
            source=source,
            source_url=source_url,
            caveat=(
                "A freeze authority can freeze token accounts. A null authority is not "
                "a guarantee of safety."
            ),
            fetched_at=now,
        ),
        check(
            key="contract.token_program",
            label="Token program",
            status=OK if facts.get("token_program") in ("spl-token", "token-2022") else ATTENTION,
            observed={
                "token_program": facts.get("token_program"),
                "owner_program": facts.get("owner_program"),
            },
            source=source,
            source_url=source_url,
            caveat=(
                "Token-2022 supports extensions that the original token program does not. "
                "The program id is observed, not judged."
            ),
            fetched_at=now,
        ),
    ]

    extensions = facts.get("extensions") or []
    names = [
        item.get("extension")
        for item in extensions
        if isinstance(item, dict) and item.get("extension")
    ]
    risky = [name for name in names if name in RISKY_EXTENSIONS]
    if facts.get("token_program") != "token-2022":
        extension_status = NA
        extension_caveat = "Token-2022 extensions do not apply to this mint."
    elif risky:
        extension_status = ATTENTION
        extension_caveat = " ".join(RISKY_EXTENSIONS[name] for name in risky)
    else:
        extension_status = OK
        extension_caveat = (
            "No known risky Token-2022 extension was observed. This is a list of "
            "observed extensions, not a safety review."
        )
    checks.append(
        check(
            key="contract.extensions",
            label="Token-2022 extensions",
            status=extension_status,
            observed={"extensions": names, "attention": risky},
            source=source,
            source_url=source_url,
            caveat=extension_caveat,
            fetched_at=now,
        )
    )
    return checks


# --- Metaplex metadata ------------------------------------------------------


def metadata_address(mint: str) -> str:
    mint_key = Pubkey.from_string(mint)
    address, _ = Pubkey.find_program_address(
        [b"metadata", bytes(METAPLEX_PROGRAM_ID), bytes(mint_key)],
        METAPLEX_PROGRAM_ID,
    )
    return str(address)


class _Reader:
    def __init__(self, data: bytes):
        self.data = data
        self.offset = 0

    def take(self, size: int) -> bytes:
        if self.offset + size > len(self.data):
            raise ValueError("Metadata account is shorter than expected.")
        chunk = self.data[self.offset : self.offset + size]
        self.offset += size
        return chunk

    def u8(self) -> int:
        return self.take(1)[0]

    def u16(self) -> int:
        return int.from_bytes(self.take(2), "little")

    def u32(self) -> int:
        return int.from_bytes(self.take(4), "little")

    def string(self) -> str:
        return self.take(self.u32()).decode("utf-8", errors="replace")

    def option(self, reader):
        return reader() if self.u8() == 1 else None

    def vector(self, reader):
        return [reader() for _ in range(self.u32())]


def parse_metadata(data: bytes) -> dict | None:
    """Parse the prefix of a Metaplex Metadata account needed for mutability."""
    try:
        reader = _Reader(data)
        reader.u8()  # account key
        update_authority = str(Pubkey.from_bytes(reader.take(32)))
        mint = str(Pubkey.from_bytes(reader.take(32)))
        reader.string()  # name
        reader.string()  # symbol
        reader.string()  # uri
        reader.u16()  # seller fee basis points
        reader.option(
            lambda: reader.vector(
                lambda: (reader.take(32), reader.u8(), reader.u8())
            )
        )
        reader.u8()  # primary sale happened
        is_mutable = bool(reader.u8())
        return {
            "update_authority": update_authority,
            "mint": mint,
            "is_mutable": is_mutable,
        }
    except (ValueError, UnicodeDecodeError):
        return None


def metadata_check(*, mint: str, chain: str, now: dt.datetime) -> dict:
    source = solana_rpc.source_label(chain)
    try:
        address = metadata_address(mint)
    except Exception:
        return unknown_check(
            key="contract.metadata",
            label="Token metadata",
            chain=chain,
            address=mint,
            error="Could not derive the metadata account.",
            fetched_at=now,
        )

    source_url = solana_rpc.explorer_url(chain, "address", address)
    try:
        result = solana_rpc.call(
            chain,
            "getAccountInfo",
            [address, {"encoding": "base64", "commitment": "confirmed"}],
        )
    except solana_rpc.SolanaRpcError as exc:
        return unknown_check(
            key="contract.metadata",
            label="Token metadata",
            chain=chain,
            address=mint,
            error=str(exc),
            fetched_at=now,
        )

    value = (result or {}).get("value")
    if not value:
        return check(
            key="contract.metadata",
            label="Token metadata",
            status=UNKNOWN,
            observed={"metadata_account": address, "found": False},
            source=source,
            source_url=source_url,
            caveat=(
                "No Metaplex metadata account was found. Metadata may be absent or use "
                "a different program; mutability could not be checked."
            ),
            fetched_at=now,
        )

    encoded = (value.get("data") or [""])[0]
    try:
        raw = base64.b64decode(encoded)
    except Exception:
        raw = b""
    parsed = parse_metadata(raw)

    if parsed is None:
        return check(
            key="contract.metadata",
            label="Token metadata",
            status=UNKNOWN,
            observed={"metadata_account": address, "found": True},
            source=source,
            source_url=source_url,
            caveat=(
                "A metadata account exists but its layout could not be decoded. "
                "Mutability is unknown."
            ),
            fetched_at=now,
        )

    return check(
        key="contract.metadata",
        label="Token metadata mutability",
        status=ATTENTION if parsed["is_mutable"] else OK,
        observed={
            "metadata_account": address,
            "is_mutable": parsed["is_mutable"],
            "update_authority": parsed["update_authority"],
        },
        source=source,
        source_url=source_url,
        caveat=(
            "Mutable metadata can be changed by the update authority after launch. "
            "Immutable metadata can no longer be changed, but does not make the token safe."
        ),
        fetched_at=now,
    )


# --- Tokenomics -------------------------------------------------------------


def supply_check(*, mint: str, chain: str, facts: dict, now: dt.datetime) -> dict:
    return check(
        key="tokenomics.supply",
        label="Supply and decimals",
        status=OK if facts.get("found") else UNKNOWN,
        observed={
            "supply": facts.get("supply"),
            "decimals": facts.get("decimals"),
            "is_initialized": facts.get("is_initialized"),
        },
        source=solana_rpc.source_label(chain),
        source_url=solana_rpc.explorer_url(chain, "address", mint),
        caveat=(
            "On-chain supply does not describe circulating supply, allocation or value."
        ),
        fetched_at=now,
    )


def declared_allocation_check(
    *,
    labels: list[dict],
    holders: list[dict],
    total_supply: int,
    now: dt.datetime,
    chain: str,
) -> dict:
    if not labels:
        return check(
            key="tokenomics.declared_allocation",
            label="Declared allocations",
            status=UNKNOWN,
            observed={"declared_labels": 0},
            source="TrystSol wallet labels",
            source_url="",
            caveat=(
                "No wallet labels were declared by the project. Team, insider, vesting "
                "and treasury allocations cannot be established from chain data alone."
            ),
            fetched_at=now,
        )

    by_wallet = {label["wallet"]: label for label in labels}
    matched = []
    for holder in holders:
        label = by_wallet.get(holder.get("owner"))
        if not label:
            continue
        matched.append(
            {
                "wallet": holder["owner"],
                "role": label["role"],
                "amount": holder["amount"],
                "pct": holder["pct"],
            }
        )
    return check(
        key="tokenomics.declared_allocation",
        label="Declared allocations",
        status=OK,
        observed={
            "declared_labels": labels,
            "matched_top_holders": matched,
            "total_supply": total_supply,
        },
        source="TrystSol wallet labels",
        source_url="",
        caveat=(
            "These roles are declared by the project and are not verified by TrystSol. "
            "Only holders inside the top sample are matched; an empty match is not proof "
            "that no such wallet exists."
        ),
        fetched_at=now,
    )


# --- Market liquidity -------------------------------------------------------


def liquidity_check(*, mint: str, chain: str, now: dt.datetime) -> dict:
    source = "Jupiter Price API"
    source_url = f"https://jup.ag/tokens/{mint}"
    if chain != "mainnet":
        return check(
            key="market.liquidity",
            label="Market liquidity",
            status=NA,
            observed={"reason": "Devnet has no real trading market."},
            source=source,
            source_url="",
            caveat=(
                "Market liquidity is only observed for Mainnet mints. Devnet tokens "
                "are test assets and have no real trading market."
            ),
            fetched_at=now,
        )

    try:
        price = jupiter.fetch_price(mint)
    except jupiter.IntegrationError as exc:
        return check(
            key="market.liquidity",
            label="Market liquidity",
            status=UNKNOWN,
            observed={"error": str(exc)},
            source=source,
            source_url=source_url,
            caveat=(
                "Liquidity could not be observed from Jupiter. Missing data is not a "
                "clean result."
            ),
            fetched_at=now,
        )

    raw_liquidity = (price or {}).get("liquidity")
    try:
        liquidity = float(raw_liquidity) if raw_liquidity is not None else None
    except (TypeError, ValueError):
        liquidity = None
    if liquidity is None or liquidity < 0:
        return check(
            key="market.liquidity",
            label="Market liquidity",
            status=UNKNOWN,
            observed={
                "liquidity_usd": raw_liquidity,
                "reason": "Jupiter did not return a numeric liquidity value.",
            },
            source=source,
            source_url=source_url,
            caveat=(
                "Jupiter did not report a usable liquidity value for this mint, so "
                "liquidity is unknown. Missing data is not a clean result."
            ),
            fetched_at=now,
        )

    limited = liquidity < LIQUIDITY_ATTENTION_USD
    return check(
        key="market.liquidity",
        label="Market liquidity",
        status=ATTENTION if limited else OK,
        observed={
            "liquidity_usd": round(liquidity, 2),
            "attention_below_usd": LIQUIDITY_ATTENTION_USD,
            "block_id": (price or {}).get("blockId"),
        },
        source=source,
        source_url=source_url,
        caveat=(
            "Jupiter's reported liquidity across tracked markets at fetch time. This "
            "is not order-book depth, executable price impact or a TrystSol valuation, "
            "and it can change quickly. The threshold is a display convention, not a "
            "safety line or buy/avoid signal."
        ),
        fetched_at=now,
    )


# --- Wallets ----------------------------------------------------------------


def _largest_accounts(mint: str, chain: str) -> list[dict]:
    result = solana_rpc.call(
        chain,
        "getTokenLargestAccounts",
        [mint, {"commitment": "confirmed"}],
    )
    value = (result or {}).get("value") or []
    return [item for item in value if isinstance(item, dict)]


def _token_account_owner(address: str, chain: str) -> str | None:
    try:
        result = solana_rpc.call(
            chain,
            "getAccountInfo",
            [address, {"encoding": "jsonParsed", "commitment": "confirmed"}],
        )
    except solana_rpc.SolanaRpcError:
        return None
    value = (result or {}).get("value") or {}
    info = (((value.get("data") or {}).get("parsed") or {}).get("info") or {})
    owner = info.get("owner")
    return owner if isinstance(owner, str) else None


def _token_account_owners(addresses: list[str], chain: str) -> dict[str, str | None]:
    """Resolve token-account owners in one RPC call, with a per-account fallback."""
    if not addresses:
        return {}
    try:
        result = solana_rpc.call(
            chain,
            "getMultipleAccounts",
            [addresses, {"encoding": "jsonParsed", "commitment": "confirmed"}],
        )
    except solana_rpc.SolanaRpcError:
        return {address: _token_account_owner(address, chain) for address in addresses}

    values = (result or {}).get("value") or []
    owners: dict[str, str | None] = {}
    for address, value in zip(addresses, values):
        if not isinstance(value, dict):
            owners[address] = None
            continue
        info = (((value.get("data") or {}).get("parsed") or {}).get("info") or {})
        owner = info.get("owner")
        owners[address] = owner if isinstance(owner, str) else None
    return owners



def concentration_check(
    *,
    mint: str,
    chain: str,
    facts: dict,
    now: dt.datetime,
) -> tuple[dict, list[dict]]:
    source = solana_rpc.source_label(chain)
    source_url = solana_rpc.explorer_url(chain, "address", mint)

    try:
        supply = int(facts.get("supply") or 0)
    except (TypeError, ValueError):
        supply = 0
    if not facts.get("found") or supply <= 0:
        return (
            check(
                key="wallets.concentration",
                label="Holder concentration",
                status=UNKNOWN,
                observed={"reason": "No supply available."},
                source=source,
                source_url=source_url,
                caveat="Concentration cannot be computed without a supply.",
                fetched_at=now,
            ),
            [],
        )

    try:
        accounts = _largest_accounts(mint, chain)
    except solana_rpc.SolanaRpcError as exc:
        return (
            unknown_check(
                key="wallets.concentration",
                label="Holder concentration",
                chain=chain,
                address=mint,
                error=str(exc),
                fetched_at=now,
            ),
            [],
        )

    if not accounts:
        return (
            check(
                key="wallets.concentration",
                label="Holder concentration",
                status=UNKNOWN,
                observed={"holders_returned": 0},
                source=source,
                source_url=source_url,
                caveat="No token accounts were returned; the token may not be distributed yet.",
                fetched_at=now,
            ),
            [],
        )

    holders = []
    token_accounts = [
        item.get("address") for item in accounts[:HOLDER_SAMPLE] if item.get("address")
    ]
    owners = _token_account_owners(token_accounts, chain)
    for item in accounts[:HOLDER_SAMPLE]:
        try:
            amount = int(item.get("amount") or 0)
        except (TypeError, ValueError):
            amount = 0
        token_account = item.get("address")
        holders.append(
            {
                "token_account": token_account,
                "owner": owners.get(token_account) if token_account else None,
                "amount": amount,
                "pct": round(100 * amount / supply, 2),
            }
        )

    top1 = holders[0]["pct"] if holders else 0.0
    top10 = round(sum(holder["pct"] for holder in holders), 2)
    attention = top1 >= TOP1_ATTENTION_PCT or top10 >= TOP10_ATTENTION_PCT

    return (
        check(
            key="wallets.concentration",
            label="Holder concentration",
            status=ATTENTION if attention else OK,
            observed={
                "top1_pct": top1,
                "top10_pct": top10,
                "holders_sampled": len(holders),
                "holders": holders,
                "thresholds": {
                    "top1_pct": TOP1_ATTENTION_PCT,
                    "top10_pct": TOP10_ATTENTION_PCT,
                },
            },
            source=source,
            source_url=source_url,
            caveat=(
                "Top token accounts, not merged by owner or exchange. The thresholds are "
                "display conventions, not a safety line. A high share is not proof of intent."
            ),
            fetched_at=now,
        ),
        holders,
    )


def creator_history_check(*, wallet: str, chain: str, now: dt.datetime) -> dict:
    source = solana_rpc.source_label(chain)
    source_url = solana_rpc.explorer_url(chain, "address", wallet)
    try:
        balance_result = solana_rpc.call(
            chain, "getBalance", [wallet, {"commitment": "confirmed"}]
        )
        signatures = solana_rpc.call(
            chain,
            "getSignaturesForAddress",
            [wallet, {"limit": 100, "commitment": "confirmed"}],
        )
    except solana_rpc.SolanaRpcError as exc:
        return unknown_check(
            key="wallets.creator_history",
            label="Wallet history",
            chain=chain,
            address=wallet,
            error=str(exc),
            fetched_at=now,
        )

    lamports = int((balance_result or {}).get("value") or 0)
    rows = [row for row in (signatures or []) if isinstance(row, dict)]
    if not rows:
        return check(
            key="wallets.creator_history",
            label="Wallet history",
            status=UNKNOWN,
            observed={"balance_sol": lamports / 1_000_000_000, "signatures_returned": 0},
            source=source,
            source_url=source_url,
            caveat="No transaction history was returned on this cluster.",
            fetched_at=now,
        )

    block_times = [row.get("blockTime") for row in rows if row.get("blockTime")]
    return check(
        key="wallets.creator_history",
        label="Wallet history",
        status=OK,
        observed={
            "balance_sol": lamports / 1_000_000_000,
            "signatures_returned": len(rows),
            "newest_block_time": max(block_times) if block_times else None,
            "oldest_block_time": min(block_times) if block_times else None,
            "capped_at_100": True,
            "failures_in_sample": sum(1 for row in rows if row.get("err") is not None),
        },
        source=source,
        source_url=source_url,
        caveat=(
            "At most the 100 most recent signatures. Devnet history is often test "
            "activity and is not a reputation measure."
        ),
        fetched_at=now,
    )


def _oldest_signature(wallet: str, chain: str, max_pages: int = 3) -> tuple[str | None, bool]:
    before = None
    oldest = None
    capped = False
    for page_number in range(max_pages):
        options: dict[str, Any] = {"limit": 1000, "commitment": "confirmed"}
        if before:
            options["before"] = before
        page = solana_rpc.call(
            chain, "getSignaturesForAddress", [wallet, options]
        ) or []
        page = [row for row in page if isinstance(row, dict)]
        if not page:
            break
        oldest = page[-1].get("signature")
        if len(page) < 1000:
            return oldest, False
        capped = page_number == max_pages - 1
        before = oldest
    return oldest, capped


def _transaction_deltas(transaction: dict) -> tuple[list[str], list[int]]:
    message = (transaction.get("transaction") or {}).get("message") or {}
    keys = []
    for key in message.get("accountKeys") or []:
        keys.append(key.get("pubkey") if isinstance(key, dict) else key)
    meta = transaction.get("meta") or {}
    pre = meta.get("preBalances") or []
    post = meta.get("postBalances") or []
    deltas = [
        int(post[index]) - int(pre[index])
        for index in range(min(len(pre), len(post)))
    ]
    return keys, deltas


def funding_source_check(*, wallet: str, chain: str, now: dt.datetime) -> dict:
    source = solana_rpc.source_label(chain)
    source_url = solana_rpc.explorer_url(chain, "address", wallet)
    try:
        oldest, capped = _oldest_signature(wallet, chain)
        if not oldest:
            return check(
                key="wallets.funding_source",
                label="Funding source",
                status=UNKNOWN,
                observed={"reason": "No signature history."},
                source=source,
                source_url=source_url,
                caveat="No transaction history was available to trace a funder.",
                fetched_at=now,
            )
        transaction = solana_rpc.call(
            chain,
            "getTransaction",
            [
                oldest,
                {
                    "encoding": "jsonParsed",
                    "commitment": "confirmed",
                    "maxSupportedTransactionVersion": 0,
                },
            ],
        )
        if not transaction:
            raise solana_rpc.SolanaRpcError("Oldest transaction was not returned.")
        keys, deltas = _transaction_deltas(transaction)
        candidates = [
            (deltas[index], keys[index])
            for index in range(min(len(keys), len(deltas)))
            if keys[index] != wallet and deltas[index] < 0
        ]
        if not candidates:
            return check(
                key="wallets.funding_source",
                label="Funding source",
                status=UNKNOWN,
                observed={"oldest_signature": oldest, "history_capped": capped},
                source=source,
                source_url=source_url,
                caveat=(
                    "No account lost lamports in the oldest observed transaction, so a "
                    "funder could not be identified."
                ),
                fetched_at=now,
            )
        funder = min(candidates)[1]

        sample_size = max(1, settings.PREFLIGHT_FUNDING_SAMPLE)
        funder_signatures = solana_rpc.call(
            chain,
            "getSignaturesForAddress",
            [funder, {"limit": sample_size, "commitment": "confirmed"}],
        ) or []
        recipients: list[str] = []
        sampled = 0
        for row in funder_signatures:
            if not isinstance(row, dict) or not row.get("signature"):
                continue
            sampled += 1
            try:
                related = solana_rpc.call(
                    chain,
                    "getTransaction",
                    [
                        row["signature"],
                        {
                            "encoding": "jsonParsed",
                            "commitment": "confirmed",
                            "maxSupportedTransactionVersion": 0,
                        },
                    ],
                )
            except solana_rpc.SolanaRpcError:
                continue
            if not related:
                continue
            related_keys, related_deltas = _transaction_deltas(related)
            for index in range(min(len(related_keys), len(related_deltas))):
                key = related_keys[index]
                if key and key != funder and related_deltas[index] > 0 and key not in recipients:
                    recipients.append(key)

        return check(
            key="wallets.funding_source",
            label="Funding source",
            status=ATTENTION if len(recipients) >= 3 else OK,
            observed={
                "oldest_signature": oldest,
                "history_capped": capped,
                "funder": funder,
                "sampled_funder_transactions": sampled,
                "distinct_recipients_in_sample": len(recipients),
                "recipients_sample": recipients[:5],
            },
            source=source,
            source_url=source_url,
            caveat=(
                f"A heuristic sample of at most {sample_size} recent funder transactions. "
                "Common funding does not prove common control, and "
                + (
                    "Mainnet wallets are often funded through exchanges or shared services."
                    if chain == "mainnet"
                    else "the Devnet faucet funds many unrelated wallets."
                )
            ),
            fetched_at=now,
        )
    except solana_rpc.SolanaRpcError as exc:
        return unknown_check(
            key="wallets.funding_source",
            label="Funding source",
            chain=chain,
            address=wallet,
            error=str(exc),
            fetched_at=now,
        )


# --- Unsigned transaction ---------------------------------------------------


def _decode_transaction(raw_b64: str):
    raw = base64.b64decode(raw_b64, validate=True)
    if len(raw) > 2048:
        raise ValueError("Transaction is larger than 2048 bytes.")
    try:
        parsed = VersionedTransaction.from_bytes(raw)
        version = "v0"
    except Exception:
        parsed = Transaction.from_bytes(raw)
        version = "legacy"
    message = parsed.message
    return parsed, message, version


def transaction_checks(*, raw_b64: str, now: dt.datetime) -> list[dict]:
    source = "Client-supplied transaction"
    try:
        parsed, message, version = _decode_transaction(raw_b64)
    except Exception:
        return [
            check(
                key="transaction.decodable",
                label="Transaction decoding",
                status=UNKNOWN,
                observed={"decoded": False},
                source=source,
                source_url="",
                caveat=(
                    "The transaction could not be decoded. Nothing about its instructions "
                    "or programs was checked."
                ),
                fetched_at=now,
            )
        ]

    keys = list(message.account_keys)
    instructions = list(message.instructions)
    programs: list[str] = []
    rows = []
    for instruction in instructions[:20]:
        try:
            program = str(keys[instruction.program_id_index])
        except (IndexError, AttributeError):
            program = "unknown"
        if program not in programs:
            programs.append(program)
        rows.append(
            {
                "program": program,
                "accounts": len(getattr(instruction, "accounts", []) or []),
                "data_bytes": len(getattr(instruction, "data", b"") or b""),
            }
        )

    unexpected = [program for program in programs if program not in ALLOWED_PROGRAMS]
    signatures = list(getattr(parsed, "signatures", []) or [])

    return [
        check(
            key="transaction.decodable",
            label="Transaction decoding",
            status=OK,
            observed={
                "decoded": True,
                "version": version,
                "instructions": len(instructions),
                "signatures": len(signatures),
            },
            source=source,
            source_url="",
            caveat=(
                "Decoding only lists what the transaction contains. It does not simulate "
                "the transaction or prove the instructions are safe."
            ),
            fetched_at=now,
        ),
        check(
            key="transaction.programs",
            label="Programs invoked",
            status=ATTENTION if unexpected else OK,
            observed={"programs": programs, "outside_allowlist": unexpected},
            source=source,
            source_url="",
            caveat=(
                "The allowlist covers common Solana and token programs only. An "
                "unfamiliar program is not automatically malicious, but must be reviewed."
            ),
            fetched_at=now,
        ),
        check(
            key="transaction.instructions",
            label="Instructions",
            status=OK,
            observed={"sample": rows, "capped_at_20": len(instructions) > 20},
            source=source,
            source_url="",
            caveat="Account and data sizes are shown, not decoded arguments.",
            fetched_at=now,
        ),
    ]


# --- Declared tokenomics plan ----------------------------------------------

LOCKED_BUCKETS = {"team", "insider", "advisor"}
TREASURY_BUCKETS = {"treasury"}

VERIFICATION_STATUS = {
    "observed_match": OK,
    "observed_excess": ATTENTION,
    "observed_shortfall": ATTENTION,
    "unknown": UNKNOWN,
    "declared_only": UNKNOWN,
}


def tokenomics_checks(
    *,
    plan: dict,
    verification: dict,
    chain: str,
    now: dt.datetime,
) -> list[dict]:
    mint = plan["mint"]
    source = "TrystSol approved tokenomics plan"
    source_url = plan.get("evidence_url") or solana_rpc.explorer_url(chain, "address", mint)
    rpc_source = solana_rpc.source_label(chain)
    rpc_url = solana_rpc.explorer_url(chain, "address", mint)
    aggregates = verification["aggregates"]
    plan_supply = int(verification["declared_total_supply"])
    onchain_supply = verification.get("onchain_supply")
    onchain_value = int(onchain_supply) if onchain_supply else None

    checks_list = [
        check(
            key="tokenomics.plan",
            label="Approved allocation plan",
            status=OK,
            observed={
                "mint": mint,
                "source": plan.get("source"),
                "total_supply": plan.get("total_supply"),
                "buckets": len(verification["buckets"]),
                "declared_by": plan.get("proposed_by"),
                "approved_by": plan.get("decided_by"),
                "approved_at": plan.get("decided_at"),
                "evidence_url": plan.get("evidence_url"),
            },
            source=source,
            source_url=source_url,
            caveat=(
                "The allocation is declared by the project and approved by an admin. "
                "Admin approval is a review step, not an audit or an ownership proof."
            ),
            fetched_at=now,
        )
    ]

    if onchain_value is None:
        coverage_status = UNKNOWN
    elif plan_supply != onchain_value:
        coverage_status = ATTENTION
    else:
        coverage_status = OK
    checks_list.append(
        check(
            key="tokenomics.coverage",
            label="Declared supply coverage",
            status=coverage_status,
            observed={
                "declared_total": verification["declared_total"],
                "declared_supply": verification["declared_total_supply"],
                "onchain_supply": verification.get("onchain_supply"),
                "supply_source": verification["supply_source"],
                "coverage_pct": verification["coverage_pct"],
                "unaccounted": verification["unaccounted"],
            },
            source=rpc_source if onchain_value else source,
            source_url=rpc_url if onchain_value else source_url,
            caveat=(
                "Coverage compares the declared buckets with the observed supply. "
                "Unaccounted tokens are not assumed to be circulating or locked."
            ),
            fetched_at=now,
        )
    )

    circulating_status = OK if aggregates["circulating_complete"] else UNKNOWN
    checks_list.append(
        check(
            key="tokenomics.circulating",
            label="Circulating supply (declared basis)",
            status=circulating_status,
            observed={
                "circulating": aggregates["circulating"],
                "locked": aggregates["locked"],
                "treasury_observed": aggregates["treasury_observed"],
                "complete": aggregates["circulating_complete"],
                "reasons": aggregates["circulating_reasons"],
                "basis": "supply - unvested escrow balances - observed treasury balances",
            },
            source=source,
            source_url=source_url,
            caveat=(
                "This is a declared-basis figure, not a market data provider's "
                "circulating supply. It is shown only when every bucket is observed "
                "and the declared buckets cover the supply."
            ),
            fetched_at=now,
        )
    )

    insider_buckets = [
        item for item in verification["buckets"] if item["bucket"] in LOCKED_BUCKETS
    ]
    if not insider_buckets:
        insider_status = NA
        insider_caveat = "No team, insider or advisor bucket was declared."
    elif any(item["status"] not in ("observed_match", "observed_excess") for item in insider_buckets):
        insider_status = UNKNOWN
        insider_caveat = (
            "At least one team, insider or advisor bucket is not fully observed. "
            "The declared figure is not confirmed by holdings."
        )
    else:
        insider_status = OK
        insider_caveat = (
            "Declared team, insider and advisor allocations, matched to observed "
            "balances. This does not prove common control."
        )
    checks_list.append(
        check(
            key="tokenomics.insider",
            label="Insider and team allocation",
            status=insider_status,
            observed={
                "amount": aggregates["insider_amount"],
                "pct": aggregates["insider_pct"],
                "buckets": [
                    {
                        "label": item["label"],
                        "declared_amount": item["declared_amount"],
                        "observed_amount": item["observed_amount"],
                        "status": item["status"],
                    }
                    for item in insider_buckets
                ],
            },
            source=source if insider_buckets else "TrystSol approved tokenomics plan",
            source_url=source_url,
            caveat=insider_caveat,
            fetched_at=now,
        )
    )

    escrow_buckets = [
        item for item in verification["buckets"] if item.get("escrow")
    ]
    if not escrow_buckets:
        checks_list.append(
            check(
                key="tokenomics.escrow",
                label="Program-held escrows",
                status=NA,
                observed={"escrows": 0},
                source=source,
                source_url=source_url,
                caveat=(
                    "No declared bucket is held by a recognised lock, vesting or "
                    "multisig program."
                ),
                fetched_at=now,
            )
        )
    else:
        decoded = [item["escrow"].get("decoded") for item in escrow_buckets]
        if any(item["escrow"].get("cancelled") for item in escrow_buckets) or any(
            item.get("recipient_matches") is False for item in escrow_buckets
        ):
            escrow_status = ATTENTION
        elif all(decoded):
            escrow_status = OK
        else:
            escrow_status = UNKNOWN
        checks_list.append(
            check(
                key="tokenomics.escrow",
                label="Program-held escrows",
                status=escrow_status,
                observed={
                    "escrows": [
                        {
                            "label": item["label"],
                            "program": item["escrow"].get("program"),
                            "kind": item["escrow"].get("kind"),
                            "account": item["escrow"].get("account"),
                            "decoded": item["escrow"].get("decoded"),
                            "recipient": item["escrow"].get("recipient"),
                            "declared_wallet": item["wallet"],
                            "recipient_matches": item.get("recipient_matches"),
                            "total": item["escrow"].get("total"),
                            "unlocked": item["escrow"].get("unlocked"),
                            "unvested": item["escrow"].get("unvested"),
                            "cancelled": item["escrow"].get("cancelled"),
                            "balance": item.get("observed_amount"),
                        }
                        for item in escrow_buckets
                    ]
                },
                source="On-chain escrow program",
                source_url=escrow_buckets[0]["escrow"].get("source_url", ""),
                caveat=(
                    "The escrow account is owned by a known program and its schedule "
                    "is decoded from that program's layout where supported. This is "
                    "not an audit of the program, and Streamflow or Squads schedules "
                    "are not decoded in this version."
                ),
                fetched_at=now,
            )
        )

    vesting_buckets = [
        item
        for item in verification["buckets"]
        if item["vesting"] or item.get("escrow")
    ]
    if not vesting_buckets:
        checks_list.append(
            check(
                key="tokenomics.vesting",
                label="Vesting",
                status=NA,
                observed={"buckets": 0},
                source=source,
                source_url=source_url,
                caveat="No bucket declared a vesting schedule.",
                fetched_at=now,
            )
        )
    else:
        flags = [item["escrow_backed"] for item in vesting_buckets]
        if all(flag is True for flag in flags):
            vesting_status = OK
        elif any(flag is False for flag in flags):
            vesting_status = ATTENTION
        else:
            vesting_status = UNKNOWN
        checks_list.append(
            check(
                key="tokenomics.vesting",
                label="Vesting schedules",
                status=vesting_status,
                observed={
                    "locked": aggregates["locked"],
                    "buckets": [
                        {
                            "label": item["label"],
                            "vested": item["vested"],
                            "unvested": item["unvested"],
                            "escrow_backed": item["escrow_backed"],
                            "status": item["status"],
                        }
                        for item in vesting_buckets
                    ],
                },
                source=source,
                source_url=source_url,
                caveat=(
                    "Vesting is computed from the declared start, cliff and linear "
                    "duration. It is not read from a provider contract. Backing means "
                    "the observed balance is at least the declared unvested amount."
                ),
                fetched_at=now,
            )
        )

    treasury_buckets = [
        item for item in verification["buckets"] if item["bucket"] in TREASURY_BUCKETS
    ]
    if treasury_buckets:
        treasury_bad = any(
            item["status"] not in ("observed_match", "observed_excess")
            for item in treasury_buckets
        )
        checks_list.append(
            check(
                key="tokenomics.treasury",
                label="Declared treasury tokens",
                status=ATTENTION if treasury_bad else OK,
                observed={
                    "observed": aggregates["treasury_observed"],
                    "buckets": [
                        {
                            "label": item["label"],
                            "declared_amount": item["declared_amount"],
                            "observed_amount": item["observed_amount"],
                            "status": item["status"],
                        }
                        for item in treasury_buckets
                    ],
                },
                source=rpc_source,
                source_url=rpc_url,
                caveat=(
                    "Observed token balances at declared treasury addresses. Treasury "
                    "labels are declarations and may change after this report."
                ),
                fetched_at=now,
            )
        )

    for item in verification["buckets"]:
        address = item["wallet"] or item["token_account"] or mint
        checks_list.append(
            check(
                key=f"tokenomics.bucket.{item['index']}",
                label=f"Allocation: {item['label']}",
                status=VERIFICATION_STATUS.get(item["status"], UNKNOWN),
                observed={
                    "bucket": item["bucket"],
                    "wallet": item["wallet"],
                    "token_account": item["token_account"],
                    "owner": item["owner"],
                    "declared_amount": item["declared_amount"],
                    "observed_amount": item["observed_amount"],
                    "observed_pct": item["observed_pct"],
                    "verification": item["status"],
                    "allocation_total": item.get("allocation_total"),
                    "vesting": item["vesting"],
                    "vesting_source": item.get("vesting_source"),
                    "vested": item["vested"],
                    "unvested": item["unvested"],
                    "escrow_backed": item["escrow_backed"],
                    "escrow": item.get("escrow"),
                    "escrow_error": item.get("escrow_error"),
                    "recipient_matches": item.get("recipient_matches"),
                },
                source=(
                    item["escrow"].get("program")
                    if item.get("escrow")
                    else rpc_source
                    if item["observed_amount"] is not None
                    else source
                ),
                source_url=(
                    item["escrow"].get("source_url")
                    if item.get("escrow")
                    else solana_rpc.explorer_url(chain, "address", address)
                    if item["observed_amount"] is not None
                    else source_url
                ),
                caveat=(
                    "The declared amount is compared with the balance observed at "
                    "this address, or with the total held by a recognised escrow "
                    "program. It does not prove ownership, control or that the tokens "
                    "will remain there."
                ),
                fetched_at=now,
            )
        )

    return checks_list
