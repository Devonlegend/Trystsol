"""Plan lifecycle: propose, approve, reject, and resolve the active plan."""

from __future__ import annotations

from django.utils import timezone

from .models import PlanStatus, TokenomicsPlan
from .validation import PlanValidationError, validate_plan


class TokenomicsError(Exception):
    pass


def active_plan(project) -> TokenomicsPlan | None:
    if project is None:
        return None
    return (
        TokenomicsPlan.objects.filter(
            project=project,
            status=PlanStatus.APPROVED,
            superseded_by_link__isnull=True,
        )
        .order_by("-created_at")
        .first()
    )


def plan_payload(plan: TokenomicsPlan) -> dict:
    return {
        "id": str(plan.id),
        "mint": plan.mint,
        "total_supply": plan.total_supply,
        "source": plan.source,
        "buckets": plan.buckets,
        "evidence_url": plan.evidence_url,
        "notes": plan.notes,
        "status": plan.status,
        "proposed_by": plan.proposed_by.display_name if plan.proposed_by else None,
        "decided_by": plan.decided_by.display_name if plan.decided_by else None,
        "decided_at": plan.decided_at,
        "decision_note": plan.decision_note,
        "supersedes": str(plan.supersedes_id) if plan.supersedes_id else None,
        "created_at": plan.created_at,
    }


def propose_plan(
    *,
    project,
    user,
    mint: str,
    total_supply: str,
    buckets: list,
    source: str,
    evidence_url: str = "",
    notes: str = "",
) -> TokenomicsPlan:
    if not (user.is_admin or project.founder_id == user.id):
        raise PermissionError("Only the project founder or an admin can submit a plan.")
    if TokenomicsPlan.objects.filter(
        project=project, status=PlanStatus.PENDING
    ).exists():
        raise TokenomicsError("A tokenomics plan is already pending review.")
    try:
        normalized_supply, normalized_buckets = validate_plan(
            total_supply=total_supply, buckets=buckets
        )
    except PlanValidationError as exc:
        raise TokenomicsError(str(exc)) from exc
    return TokenomicsPlan.objects.create(
        project=project,
        mint=mint,
        total_supply=normalized_supply,
        buckets=normalized_buckets,
        source=source,
        evidence_url=evidence_url,
        notes=notes,
        proposed_by=user,
    )


def decide_plan(
    *, plan: TokenomicsPlan, admin, decision: str, note: str = ""
) -> TokenomicsPlan:
    if not getattr(admin, "is_admin", False):
        raise PermissionError("Administrator role required.")
    if plan.status != PlanStatus.PENDING:
        raise TokenomicsError("This plan has already been decided.")
    if decision not in ("approve", "reject"):
        raise TokenomicsError("Decision must be approve or reject.")

    if decision == "approve":
        prior = active_plan(plan.project)
        if prior and prior.id != plan.id:
            plan.supersedes = prior

    plan.status = (
        PlanStatus.APPROVED if decision == "approve" else PlanStatus.REJECTED
    )
    plan.decided_by = admin
    plan.decided_at = timezone.now()
    plan.decision_note = note
    plan.save(
        update_fields=[
            "supersedes",
            "status",
            "decided_by",
            "decided_at",
            "decision_note",
            "updated_at",
        ]
    )
    return plan
