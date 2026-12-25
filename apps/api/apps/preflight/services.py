"""Build a launch pre-flight report for Devnet or Mainnet.

The report is a list of observed checks. It contains no score, ranking or
recommendation, and every check carries its own source, timestamp and caveat.
Devnet is the default; Mainnet reads are supported with the same facts-only
contract.
"""

from __future__ import annotations

import hashlib
import json

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from apps.integrations import rpc_facts, solana_rpc
from apps.tokenomics import services as tokenomics_services
from apps.tokenomics import verify as tokenomics_verify

from . import checks
from .models import ProposalStatus, WalletLabel, WalletLabelProposal

CACHE_KEY = "trystsol:preflight:"

SECTIONS = [
    ("contract", "Contract and mint"),
    ("tokenomics", "Supply and allocation"),
    ("wallets", "Wallets and holders"),
    ("market", "Market liquidity"),
    ("transaction", "Unsigned transaction"),
    ("address", "Address"),
]

NOTICES = [
    "Information only. This is not investment advice.",
    "A pre-flight report is a set of observed facts, not a score, rating or verdict.",
    "Missing data is shown as unknown. Unknown is not a clean bill of health.",
    "Wallet labels are declared by the project and are not verified by TrystSol.",
    "TrystSol never signs, submits or custodies a transaction.",
]

CHAIN_NOTICES = {
    "devnet": "This report analyses Solana Devnet; Devnet data is test data.",
    "mainnet": (
        "This report analyses Solana Mainnet. Reads come from an RPC endpoint and "
        "can lag the chain; Mainnet assets have real value."
    ),
}


def notices_for(chain: str) -> list[str]:
    chain_notice = CHAIN_NOTICES.get(chain)
    return ([*NOTICES[:3], chain_notice, *NOTICES[3:]] if chain_notice else list(NOTICES))


class PreflightError(Exception):
    pass


def active_labels(project) -> list[WalletLabel]:
    if project is None:
        return []
    return list(
        WalletLabel.objects.filter(
            project=project,
            superseded_by_link__isnull=True,
        ).select_related("declared_by")
    )


def label_payload(label: WalletLabel) -> dict:
    return {
        "id": str(label.id),
        "wallet": label.wallet,
        "role": label.role,
        "evidence_url": label.evidence_url,
        "note": label.note,
        "declared_by": label.declared_by.display_name if label.declared_by else None,
        "created_at": label.created_at,
    }


def proposal_payload(proposal: WalletLabelProposal) -> dict:
    return {
        "id": str(proposal.id),
        "wallet": proposal.wallet,
        "role": proposal.role,
        "evidence_url": proposal.evidence_url,
        "note": proposal.note,
        "status": proposal.status,
        "proposed_by": (
            proposal.proposed_by.display_name if proposal.proposed_by else None
        ),
        "decided_by": proposal.decided_by.display_name if proposal.decided_by else None,
        "decided_at": proposal.decided_at,
        "decision_note": proposal.decision_note,
        "created_at": proposal.created_at,
    }


def propose_label(
    *,
    project,
    user,
    wallet: str,
    role: str,
    evidence_url: str = "",
    note: str = "",
) -> WalletLabelProposal:
    if not (user.is_admin or project.founder_id == user.id):
        raise PermissionError("Only the project founder or an admin can propose a label.")
    if WalletLabel.objects.filter(
        project=project, wallet=wallet, superseded_by_link__isnull=True
    ).exists():
        raise PreflightError("An active label already exists for this wallet.")
    if WalletLabelProposal.objects.filter(
        project=project, wallet=wallet, status=ProposalStatus.PENDING
    ).exists():
        raise PreflightError("A proposal for this wallet is already pending.")
    return WalletLabelProposal.objects.create(
        project=project,
        wallet=wallet,
        role=role,
        proposed_by=user,
        evidence_url=evidence_url,
        note=note,
    )


def decide_proposal(
    *,
    proposal: WalletLabelProposal,
    admin,
    decision: str,
    note: str = "",
) -> WalletLabel | None:
    if not getattr(admin, "is_admin", False):
        raise PermissionError("Administrator role required.")
    if proposal.status != ProposalStatus.PENDING:
        raise PreflightError("This proposal has already been decided.")
    if decision not in ("approve", "reject"):
        raise PreflightError("Decision must be approve or reject.")

    label = None
    if decision == "approve":
        prior = (
            WalletLabel.objects.filter(
                project=proposal.project,
                wallet=proposal.wallet,
                superseded_by_link__isnull=True,
            )
            .order_by("-created_at")
            .first()
        )
        if prior and prior.role == proposal.role:
            label = prior
        else:
            label = WalletLabel.objects.create(
                project=proposal.project,
                wallet=proposal.wallet,
                role=proposal.role,
                declared_by=proposal.proposed_by,
                evidence_url=proposal.evidence_url,
                note=proposal.note,
                supersedes=prior,
            )

    proposal.status = (
        ProposalStatus.APPROVED if decision == "approve" else ProposalStatus.REJECTED
    )
    proposal.decided_by = admin
    proposal.decided_at = timezone.now()
    proposal.decision_note = note
    proposal.save(
        update_fields=["status", "decided_by", "decided_at", "decision_note", "updated_at"]
    )
    return label


def _empty_sections() -> dict[str, list[dict]]:
    return {key: [] for key, _ in SECTIONS}


def _collect(
    *, chain, mint, wallet, transaction, project, now, address=None, address_kind=None
):
    sections = _empty_sections()
    facts = None
    labels = active_labels(project)
    label_payloads = [label_payload(label) for label in labels]
    holders: list[dict] = []
    plan = tokenomics_services.active_plan(project)
    tokenomics_payload = None

    if address and address_kind in ("token_account", "program", "unknown"):
        sections["address"].append(
            checks.address_kind_check(
                address=address,
                address_kind=address_kind,
                chain=chain,
                fetched_at=now,
            )
        )

    if mint:
        try:
            facts = rpc_facts.get_mint_facts(mint, chain=chain)
        except rpc_facts.RpcFactError as exc:
            sections["contract"].append(
                checks.unknown_check(
                    key="contract.mint_account",
                    label="Mint account",
                    chain=chain,
                    address=mint,
                    error=str(exc),
                    fetched_at=now,
                )
            )
        else:
            sections["contract"].extend(
                checks.mint_contract_checks(mint=mint, chain=chain, facts=facts, now=now)
            )
            sections["contract"].append(
                checks.metadata_check(mint=mint, chain=chain, now=now)
            )
            sections["tokenomics"].append(
                checks.supply_check(mint=mint, chain=chain, facts=facts, now=now)
            )
            if facts.get("found"):
                concentration, holders = checks.concentration_check(
                    mint=mint, chain=chain, facts=facts, now=now
                )
                sections["wallets"].append(concentration)
        sections["market"].append(
            checks.liquidity_check(mint=mint, chain=chain, now=now)
        )

    if wallet:
        sections["wallets"].append(
            checks.creator_history_check(wallet=wallet, chain=chain, now=now)
        )
        sections["wallets"].append(
            checks.funding_source_check(wallet=wallet, chain=chain, now=now)
        )

    plan_applies = bool(plan and mint and plan.mint == mint)
    if plan_applies:
        try:
            supply = int((facts or {}).get("supply") or 0)
        except (TypeError, ValueError):
            supply = 0
        verification = tokenomics_verify.verify_plan(
            plan,
            chain=chain,
            now=now,
            onchain_supply=supply if supply > 0 else None,
        )
        sections["tokenomics"].extend(
            checks.tokenomics_checks(
                plan=tokenomics_services.plan_payload(plan),
                verification=verification,
                chain=chain,
                now=now,
            )
        )
        tokenomics_payload = {
            "plan": tokenomics_services.plan_payload(plan),
            "verification": verification,
        }
    elif mint:
        try:
            total_supply = int((facts or {}).get("supply") or 0)
        except (TypeError, ValueError):
            total_supply = 0
        sections["tokenomics"].append(
            checks.declared_allocation_check(
                labels=label_payloads,
                holders=holders,
                total_supply=total_supply,
                now=now,
                chain=chain,
            )
        )

    if transaction:
        sections["transaction"].extend(
            checks.transaction_checks(raw_b64=transaction, now=now)
        )

    return sections, label_payloads, tokenomics_payload


def _cache_key(
    *, chain, mint, wallet, transaction, project, labels, plan, address=None, address_kind=None
) -> str:
    fingerprint = [
        {
            "id": str(label.id),
            "wallet": label.wallet,
            "role": label.role,
            "evidence_url": label.evidence_url,
            "note": label.note,
        }
        for label in labels
    ]
    plan_fingerprint = (
        {
            "id": str(plan.id),
            "mint": plan.mint,
            "status": plan.status,
            "total_supply": plan.total_supply,
            "buckets": plan.buckets,
            "decided_at": plan.decided_at.isoformat() if plan.decided_at else None,
        }
        if plan
        else None
    )
    payload = json.dumps(
        {
            "chain": chain,
            "mint": mint,
            "wallet": wallet,
            "address": address,
            "address_kind": address_kind,
            "transaction": transaction,
            "project": str(project.id) if project else None,
            "labels": fingerprint,
            "plan": plan_fingerprint,
        },
        sort_keys=True,
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return f"{CACHE_KEY}{chain}:{digest}"


def _status_counts(items: list[dict]) -> dict[str, int]:
    counts = {status: 0 for status in checks.STATUS_VALUES}
    for item in items:
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    return counts


def _classify_address(
    address: str, chain: str
) -> tuple[str, str | None, str | None]:
    """Return (kind, mint, wallet) for a single pasted address.

    Mints, token accounts, executable program addresses, wallets and unknown/empty
    accounts are kept separate so non-wallets are never run through wallet checks.
    """
    try:
        result = solana_rpc.call(
            chain,
            "getAccountInfo",
            [address, {"encoding": "jsonParsed", "commitment": "confirmed"}],
        )
    except solana_rpc.SolanaRpcError as exc:
        raise PreflightError(str(exc)) from exc
    value = result.get("value") if isinstance(result, dict) else None
    if not isinstance(value, dict):
        return "unknown", None, None
    if value.get("executable") is True:
        return "program", None, None
    owner = value.get("owner")
    data = value.get("data")
    parsed = data.get("parsed") if isinstance(data, dict) else None
    parsed_type = parsed.get("type") if isinstance(parsed, dict) else None
    if owner in (rpc_facts.TOKEN_PROGRAM_ID, rpc_facts.TOKEN_2022_PROGRAM_ID):
        if parsed_type == "mint":
            return "mint", address, None
        if parsed_type == "account":
            return "token_account", None, None
        return "unknown", None, None
    if owner == checks.SYSTEM_PROGRAM_ID:
        return "wallet", None, address
    return "unknown", None, None


def build_report(
    *,
    chain: str = "devnet",
    mint: str | None = None,
    wallet: str | None = None,
    address: str | None = None,
    transaction: str | None = None,
    project=None,
) -> dict:
    if chain not in solana_rpc.SUPPORTED_CHAINS:
        raise PreflightError("Unsupported chain. Use devnet or mainnet.")
    if not solana_rpc.rpc_url(chain):
        raise PreflightError(f"No {chain} RPC is configured.")

    plan = tokenomics_services.active_plan(project)
    if not mint and plan is not None:
        mint = plan.mint
    address_kind: str | None = None
    if address and not mint and not wallet:
        address_kind, mint, wallet = _classify_address(address, chain)
    elif mint:
        address_kind = "mint"
    elif wallet:
        address_kind = "wallet"
    if not any((mint, wallet, transaction)) and address_kind not in (
        "token_account",
        "program",
        "unknown",
    ):
        raise PreflightError("Provide a mint, a wallet or a transaction.")

    now = timezone.now()
    labels = active_labels(project)
    cache_key = _cache_key(
        chain=chain,
        mint=mint,
        wallet=wallet,
        transaction=transaction,
        project=project,
        labels=labels,
        plan=plan,
        address=address,
        address_kind=address_kind,
    )
    cached = cache.get(cache_key)
    if cached:
        sections, label_payloads, tokenomics_payload = cached
    else:
        sections, label_payloads, tokenomics_payload = _collect(
            chain=chain,
            mint=mint,
            wallet=wallet,
            transaction=transaction,
            project=project,
            now=now,
            address=address,
            address_kind=address_kind,
        )
        cache.set(
            cache_key,
            (sections, label_payloads, tokenomics_payload),
            settings.PREFLIGHT_CACHE_TTL,
        )

    all_checks = [item for items in sections.values() for item in items]
    return {
        "chain": chain,
        "generated_at": now,
        "subject": {
            "mint": mint,
            "wallet": wallet,
            "address": address,
            "address_kind": address_kind,
            "transaction_provided": bool(transaction),
            "transaction_bytes": len(transaction) if transaction else 0,
        },
        "sections": [
            {"id": key, "title": title, "checks": sections[key]}
            for key, title in SECTIONS
            if sections[key]
        ],
        "status_counts": _status_counts(all_checks),
        "declared_labels": label_payloads,
        "declared_tokenomics": tokenomics_payload,
        "notices": notices_for(chain),
    }
