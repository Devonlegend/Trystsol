"""Automated attestor policy for structured criteria.

This module prepares verdict intents for automated reviewers. It never signs or
sends a transaction: a separate signer process holds the keypairs. Automation is
opt-in per milestone (``automation_mode='auto'``) and requires a threshold of
assigned, automated reviewers.

Safety rules:

* only ``verify``/``reject`` recommendations are eligible; ``inconclusive`` always
  falls back to humans;
* every required deliverable and every predicate must be definitively
  ``passed``/``failed`` — no error, skipped or inconclusive result is allowed;
* the evaluation must be for the current round and match the frozen criteria hash;
* the number of assigned automated attestors must meet ``required_approvals``;
* the server prepares intents only; a separate signer process holds the keys.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from django.db import transaction

from apps.chain.models import SignedIntent
from apps.milestones.models import AutomationMode, MilestoneStatus
from apps.reviews.models import (
    Review,
    ReviewerAssignment,
    ReviewerConflictDeclaration,
)
from apps.reviews.services import ReviewError, submit_verdict

from .criteria.predicates import FAILED, PASSED
from .models import CriteriaEvaluation, EvaluationRecommendation

AUTOMATED_COMMENT = (
    "Prepared by the deterministic criteria evaluator. The decision was produced "
    "from the frozen criteria spec and the submitted evidence; the attestor key "
    "signed it without human review. See the criteria evaluation report."
)
SAFE_STATUSES = {PASSED, FAILED}
AUTOMATION_VERSION = "attestor-v1"


@dataclass
class AutomationDecision:
    allowed: bool
    reason: str
    blockers: list[str] = field(default_factory=list)
    intents: list = field(default_factory=list)
    reviewers: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "allowed": self.allowed,
            "reason": self.reason,
            "blockers": self.blockers,
            "intents": [str(intent.id) for intent in self.intents],
            "reviewers": self.reviewers,
            "errors": self.errors,
            "version": AUTOMATION_VERSION,
        }


def automated_attestors(milestone) -> list:
    assignments = (
        ReviewerAssignment.objects.filter(
            milestone=milestone,
            revoked_at__isnull=True,
            reviewer__active=True,
            reviewer__is_automated=True,
        )
        .select_related("reviewer__user", "reviewer")
        .order_by("created_at")
    )
    return [assignment.reviewer for assignment in assignments]


def _existing_pending_intent(milestone, reviewer) -> bool:
    return SignedIntent.objects.filter(
        intent="milestone.verdict",
        object_id=milestone.id,
        consumed_at__isnull=True,
        payload__internal__reviewer_id=str(reviewer.id),
        payload__internal__round=milestone.current_round,
    ).exists()


def automation_blockers(
    milestone, evaluation: CriteriaEvaluation | None
) -> list[str]:
    blockers: list[str] = []
    if milestone.automation_mode != AutomationMode.AUTO:
        blockers.append(f"automation_mode:{milestone.automation_mode}")
    if evaluation is None:
        blockers.append("no_criteria_evaluation")
        return blockers
    if evaluation.submission.round != milestone.current_round:
        blockers.append("evaluation_is_for_a_different_round")
    if milestone.status not in (MilestoneStatus.SUBMITTED, MilestoneStatus.UNDER_REVIEW):
        blockers.append(f"milestone_status:{milestone.status}")
    if not milestone.onchain_milestone_pda or not milestone.project.onchain_project_pda:
        blockers.append("milestone_not_registered_onchain")
    if bytes(evaluation.spec_hash) != bytes(milestone.criteria_hash or b""):
        blockers.append("evaluation_spec_hash_mismatch")
    if evaluation.recommendation not in (
        EvaluationRecommendation.VERIFY,
        EvaluationRecommendation.REJECT,
    ):
        blockers.append(f"recommendation:{evaluation.recommendation}")

    for deliverable in evaluation.deliverables or []:
        if not deliverable.get("required", True):
            continue
        status = deliverable.get("status")
        if status not in SAFE_STATUSES:
            blockers.append(f"deliverable:{deliverable.get('id')}:{status}")
        for predicate in deliverable.get("predicates", []):
            predicate_status = predicate.get("status")
            if predicate_status not in SAFE_STATUSES:
                blockers.append(
                    f"predicate:{deliverable.get('id')}:"
                    f"{predicate.get('type')}:{predicate_status}"
                )

    attestors = automated_attestors(milestone)
    if not attestors:
        blockers.append("no_assigned_automated_attestors")
    elif len(attestors) < int(milestone.required_approvals or 0):
        blockers.append(
            f"insufficient_automated_attestors:{len(attestors)}/"
            f"{milestone.required_approvals}"
        )
    unregistered = [reviewer for reviewer in attestors if not reviewer.onchain_reviewer_pda]
    if unregistered:
        blockers.append(f"attestors_not_registered_onchain:{len(unregistered)}")

    pending = [
        reviewer
        for reviewer in attestors
        if not Review.objects.filter(
            milestone=milestone,
            round=milestone.current_round,
            reviewer=reviewer,
        ).exists()
        and not _existing_pending_intent(milestone, reviewer)
    ]
    if attestors and not pending:
        blockers.append("all_automated_verdicts_submitted")

    return blockers


@transaction.atomic
def prepare_automated_verdicts(
    submission, evaluation: CriteriaEvaluation | None = None
) -> AutomationDecision:
    """Prepare verdict intents for every eligible automated attestor.

    The caller still needs a signer process to sign and send them. We do not hold
    or use a key here.
    """
    milestone = submission.milestone
    if evaluation is None:
        evaluation = (
            CriteriaEvaluation.objects.filter(submission=submission)
            .order_by("-created_at")
            .first()
        )
    blockers = automation_blockers(milestone, evaluation)
    if blockers:
        return AutomationDecision(
            allowed=False,
            reason="blocked",
            blockers=blockers,
        )

    decision = evaluation.recommendation
    intents = []
    prepared_reviewers = []
    errors = []
    for reviewer in automated_attestors(milestone):
        if Review.objects.filter(
            milestone=milestone,
            round=milestone.current_round,
            reviewer=reviewer,
        ).exists():
            continue
        if _existing_pending_intent(milestone, reviewer):
            continue

        declaration, created = ReviewerConflictDeclaration.objects.get_or_create(
            milestone=milestone,
            reviewer=reviewer,
            round=milestone.current_round,
            defaults={
                "has_conflict": False,
                "details": (
                    "Automated attestor. No human interest; the decision is derived "
                    "only from the frozen criteria spec and submitted evidence."
                ),
            },
        )
        if declaration.has_conflict:
            continue

        try:
            intent = submit_verdict(
                reviewer.user,
                milestone,
                decision=decision,
                comment=AUTOMATED_COMMENT,
            )
        except ReviewError as exc:
            errors.append(f"{reviewer.id}:{exc.code}:{exc}")
            continue
        intents.append(intent)
        prepared_reviewers.append(str(reviewer.id))

    return AutomationDecision(
        allowed=bool(intents),
        reason="prepared" if intents else "no_eligible_attestors",
        intents=intents,
        reviewers=prepared_reviewers,
        errors=errors,
    )


def maybe_prepare_automated_verdicts(submission) -> AutomationDecision | None:
    evaluation = (
        CriteriaEvaluation.objects.filter(submission=submission)
        .order_by("-created_at")
        .first()
    )
    if evaluation is None:
        return None
    return prepare_automated_verdicts(submission, evaluation)
