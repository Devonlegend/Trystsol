"""Project Pulse observation collectors.

Each collector records one append-only metric per project/type/hour. A collector
failure becomes a ``missing`` observation with a caveat; it never raises into the
scheduler. Observations are not endorsements and missing data is not a negative
signal.
"""

from __future__ import annotations

import datetime as dt

from django.utils import timezone

from apps.chain import rpc
from apps.common.models import DataOrigin
from apps.integrations import github, jupiter, rpc_facts, treasury
from apps.integrations.github import GitHubError
from apps.integrations.jupiter import IntegrationError
from apps.integrations.models import GitHubAccount
from apps.integrations.rpc_facts import RpcFactError
from apps.integrations.treasury import TreasuryError
from apps.milestones.models import MilestoneStatus
from apps.projects.models import ApplicationStatus, Project
from apps.proof_engine.http import FetchError, safe_get

from .models import MetricType, ObservationStatus, ProjectMetric

NOTICE = (
    "Project Pulse shows observations, not endorsements. Missing data means the "
    "source was unavailable, not that something is wrong. Founder claims are "
    "labelled unverified. Token data is external and is not a TrystSol verdict."
)

DEFAULT_CAVEATS = {
    MetricType.GITHUB_ACTIVITY: [
        "Repository activity is not proof of meaningful progress.",
        "Commit counts are capped and may not represent the full period.",
    ],
    MetricType.DEPLOYMENT: [
        "Availability does not prove correctness, security or the project's claims.",
    ],
    MetricType.TOKEN: [
        "Token data is Jupiter's and Solana Mainnet RPC data, not a TrystSol rating.",
    ],
    MetricType.ONCHAIN_REGISTRY: [
        "An on-chain registry account records project state; it does not prove delivery.",
    ],
    MetricType.MILESTONE_PROGRESS: [
        "Derived from TrystSol milestones; drafts and unpublished milestones are excluded.",
    ],
}


def _bucket(observed_at: dt.datetime) -> str:
    return observed_at.astimezone(dt.timezone.utc).strftime("%Y%m%d%H")


def record_metric(
    project: Project,
    metric_type: str,
    status: str,
    value: dict,
    *,
    source: str,
    source_url: str = "",
    observed_at: dt.datetime | None = None,
    data_origin: str | None = None,
    caveats: list[str] | None = None,
) -> ProjectMetric:
    observed_at = observed_at or timezone.now()
    key = f"{project.id}:{metric_type}:{_bucket(observed_at)}"
    metric, _created = ProjectMetric.objects.get_or_create(
        dedupe_key=key,
        defaults={
            "project": project,
            "metric_type": metric_type,
            "status": status,
            "value": value,
            "source": source,
            "source_url": source_url,
            "observed_at": observed_at,
            "data_origin": data_origin or project.data_origin,
            "caveats": (caveats if caveats is not None else [])
            + DEFAULT_CAVEATS.get(metric_type, []),
        },
    )
    return metric


def _missing(project, metric_type, reason, *, source="Project Pulse", now=None):
    return record_metric(
        project,
        metric_type,
        ObservationStatus.MISSING,
        {"reason": reason},
        source=source,
        observed_at=now,
        caveats=["Missing data is not a negative signal."],
    )


def _milestone_progress(project, now):
    milestones = list(
        project.milestones.exclude(status=MilestoneStatus.DRAFT).only(
            "status", "deadline"
        )
    )
    total = len(milestones)
    verified = sum(1 for item in milestones if item.status == MilestoneStatus.VERIFIED)
    overdue = sum(1 for item in milestones if item.is_overdue)
    return record_metric(
        project,
        MetricType.MILESTONE_PROGRESS,
        ObservationStatus.OBSERVED,
        {"verified": verified, "total": total, "overdue": overdue},
        source="TrystSol database",
        observed_at=now,
    )


def _github_activity(project, now):
    try:
        account = project.github_account
    except GitHubAccount.DoesNotExist:
        return _missing(project, MetricType.GITHUB_ACTIVITY, "No GitHub repository linked.", now=now)
    since = (now - dt.timedelta(days=30)).isoformat()
    try:
        data = github.fetch_activity(account.repo_owner, account.repo_name, since)
    except GitHubError as exc:
        return _missing(
            project,
            MetricType.GITHUB_ACTIVITY,
            str(exc),
            source="GitHub REST API",
            now=now,
        )
    return record_metric(
        project,
        MetricType.GITHUB_ACTIVITY,
        ObservationStatus.OBSERVED,
        {
            "full_name": data.get("full_name"),
            "stars": data.get("stargazers_count"),
            "forks": data.get("forks_count"),
            "open_issues": data.get("open_issues_count"),
            "pushed_at": data.get("pushed_at"),
            "commits_since": data.get("commits_since"),
            "commits_since_capped": data.get("commits_since_capped"),
            "commits_since_from": data.get("commits_since_from"),
        },
        source="GitHub REST API",
        source_url=account.repo_url,
        observed_at=now,
    )


def _deployment(project, now):
    if not project.deployment_url:
        return _missing(project, MetricType.DEPLOYMENT, "No deployment URL declared.", now=now)
    try:
        response = safe_get(project.deployment_url, max_bytes=512 * 1024)
    except FetchError as exc:
        return _missing(
            project,
            MetricType.DEPLOYMENT,
            f"{exc.code}: {exc}",
            source="Direct HTTP fetch",
            now=now,
        )
    if not 200 <= response.status_code < 300:
        return _missing(
            project,
            MetricType.DEPLOYMENT,
            f"HTTP {response.status_code}",
            source="Direct HTTP fetch",
            now=now,
        )
    return record_metric(
        project,
        MetricType.DEPLOYMENT,
        ObservationStatus.OBSERVED,
        {
            "status_code": response.status_code,
            "content_type": response.content_type,
            "body_sha256": response.body_sha256,
            "size_bytes": len(response.content),
        },
        source="Direct HTTP fetch",
        source_url=project.deployment_url,
        observed_at=now,
    )


def _treasury(project, now):
    if not project.treasury_wallet:
        return _missing(project, MetricType.TREASURY, "No treasury wallet declared.", now=now)
    try:
        snapshot = treasury.get_treasury_snapshot(
            project.treasury_wallet, project.treasury_chain
        )
    except TreasuryError as exc:
        return _missing(
            project, MetricType.TREASURY, str(exc), source="Solana RPC", now=now
        )
    return record_metric(
        project,
        MetricType.TREASURY,
        ObservationStatus.OBSERVED,
        {
            "wallet": snapshot["wallet"],
            "chain": snapshot["chain"],
            "balance_sol": snapshot["balance_sol"],
            "recent_transactions": len(snapshot.get("recent_transactions") or []),
        },
        source=snapshot["source"],
        source_url=snapshot["source_url"],
        observed_at=now,
        data_origin=DataOrigin.MAINNET
        if project.treasury_chain == "mainnet"
        else DataOrigin.DEVNET,
        caveats=snapshot.get("caveats"),
    )


def _treasury_claim(project, now):
    if not project.treasury_wallet:
        return _missing(
            project, MetricType.TREASURY_CLAIM, "No treasury wallet declared.", now=now
        )
    return record_metric(
        project,
        MetricType.TREASURY_CLAIM,
        ObservationStatus.UNVERIFIED_CLAIM,
        {"wallet": project.treasury_wallet, "chain": project.treasury_chain},
        source="Project declaration",
        observed_at=now,
        caveats=["TrystSol has not proven ownership or control of this wallet."],
    )


def _token(project, now):
    if not project.token_mint:
        return _missing(project, MetricType.TOKEN, "No token mint declared.", now=now)
    try:
        snapshot = jupiter.token_snapshot(project.token_mint)
        facts = rpc_facts.get_mint_facts(project.token_mint)
    except (IntegrationError, RpcFactError) as exc:
        return _missing(
            project, MetricType.TOKEN, str(exc), source="Jupiter / Mainnet RPC", now=now
        )
    token = snapshot.get("token") or {}
    price = snapshot.get("price") or {}
    return record_metric(
        project,
        MetricType.TOKEN,
        ObservationStatus.OBSERVED,
        {
            "mint": project.token_mint,
            "name": token.get("name"),
            "symbol": token.get("symbol"),
            "price_usd": price.get("usdPrice") or token.get("usdPrice"),
            "liquidity": token.get("liquidity"),
            "holder_count": token.get("holderCount"),
            "mint_authority": facts.get("mint_authority"),
            "freeze_authority": facts.get("freeze_authority"),
            "supply": facts.get("supply"),
        },
        source="Jupiter Token/Price API and Solana Mainnet RPC",
        source_url=f"https://jup.ag/token/{project.token_mint}",
        observed_at=now,
        data_origin=DataOrigin.MAINNET,
        caveats=[
            "Price and liquidity are external observations and can change.",
            "Mint/freeze authority facts do not imply safety.",
        ],
    )


def _onchain_registry(project, now):
    if not project.onchain_project_pda:
        return _missing(
            project, MetricType.ONCHAIN_REGISTRY, "Project is not registered on-chain.", now=now
        )
    try:
        account = rpc.get_account_info(project.onchain_project_pda)
    except rpc.RpcError as exc:
        return _missing(
            project, MetricType.ONCHAIN_REGISTRY, str(exc), source="Solana RPC", now=now
        )
    if account is None:
        return _missing(
            project,
            MetricType.ONCHAIN_REGISTRY,
            "Registry account not found.",
            source="Solana RPC",
            now=now,
        )
    return record_metric(
        project,
        MetricType.ONCHAIN_REGISTRY,
        ObservationStatus.OBSERVED,
        {
            "pda": project.onchain_project_pda,
            "owner": account.get("owner"),
            "executable": bool(account.get("executable")),
        },
        source="Solana RPC",
        source_url=f"https://explorer.solana.com/address/{project.onchain_project_pda}?cluster=devnet",
        observed_at=now,
    )


COLLECTORS = (
    (MetricType.MILESTONE_PROGRESS, _milestone_progress),
    (MetricType.GITHUB_ACTIVITY, _github_activity),
    (MetricType.DEPLOYMENT, _deployment),
    (MetricType.TREASURY, _treasury),
    (MetricType.TREASURY_CLAIM, _treasury_claim),
    (MetricType.TOKEN, _token),
    (MetricType.ONCHAIN_REGISTRY, _onchain_registry),
)


def collect_project(project: Project, *, now: dt.datetime | None = None) -> list[ProjectMetric]:
    now = now or timezone.now()
    metrics = []
    for metric_type, collector in COLLECTORS:
        try:
            metrics.append(collector(project, now))
        except Exception as exc:  # one collector must not stop the rest
            metrics.append(
                _missing(
                    project,
                    metric_type,
                    f"{type(exc).__name__}: {str(exc)[:200]}",
                    now=now,
                )
            )
    return metrics


def collect_all(projects=None, *, limit: int = 100) -> list[ProjectMetric]:
    if projects is None:
        projects = (
            Project.objects.filter(application_status=ApplicationStatus.APPROVED)
            .select_related("category", "founder")
            .order_by("id")[:limit]
        )
    metrics = []
    for project in projects:
        metrics.extend(collect_project(project))
    return metrics


def _serialize(metric: ProjectMetric) -> dict:
    return {
        "metric_type": metric.metric_type,
        "status": metric.status,
        "value": metric.value,
        "source": metric.source,
        "source_url": metric.source_url,
        "observed_at": metric.observed_at,
        "data_origin": metric.data_origin,
        "caveats": metric.caveats,
    }


def pulse_payload(project: Project) -> dict:
    latest = (
        ProjectMetric.objects.filter(project=project)
        .order_by("metric_type", "-observed_at")
        .distinct("metric_type")
    )
    metrics = [_serialize(metric) for metric in latest]
    if not metrics:
        status = "pending"
    else:
        statuses = [metric["status"] for metric in metrics]
        if all(item == ObservationStatus.MISSING for item in statuses):
            status = "missing"
        elif any(item == ObservationStatus.MISSING for item in statuses):
            status = "partial"
        else:
            status = "observed"
    return {
        "project": {"id": project.id, "slug": project.slug, "name": project.name},
        "status": status,
        "metrics": metrics,
        "generated_at": timezone.now(),
        "notice": NOTICE,
    }
