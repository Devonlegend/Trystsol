"""Proof Engine orchestration and report assembly."""

from __future__ import annotations

import uuid

from django.utils import timezone

from apps.evidence.models import Evidence
from apps.milestones.models import MilestoneStatus
from apps.reviews.models import Review, ReviewDecision

from .criteria import EVALUATOR_VERSION, evaluate_spec, spec_hash, validate_spec
from .models import (
    CriteriaEvaluation,
    EvidenceValidation,
    ValidationStatus,
    ValidatorKind,
)
from .validators import validate, validator_name_for
from .validators.base import ValidationResult, errored

REPORT_NOTICE = (
    "Automated checks are objective observations about the submitted evidence. "
    "They are not a TrystSol verdict, a safety rating or proof that a milestone "
    "was met. Human reviewers decide the milestone outcome."
)


def _dedupe_key(evidence: Evidence, validator: str, *, force: bool = False) -> str:
    digest = bytes(evidence.sha256).hex() if evidence.sha256 else "nohash"
    key = f"{evidence.id}:{validator}:{digest}"
    if force:
        key = f"{key}:{uuid.uuid4().hex[:8]}"
    return key


def latest_validation(evidence: Evidence) -> EvidenceValidation | None:
    return evidence.validations.order_by("-created_at").first()


def run_validation(evidence: Evidence, *, force: bool = False) -> EvidenceValidation | None:
    validator = validator_name_for(evidence)
    if validator is None:
        return None
    key = _dedupe_key(evidence, validator, force=force)
    existing = EvidenceValidation.objects.filter(dedupe_key=key).first()
    if existing and not force:
        return existing
    try:
        result = validate(evidence)
    except Exception as exc:  # defensive: a validator bug must not break the task
        result = ValidationResult(
            validator=validator,
            checks=[
                errored(
                    "validator",
                    "Validator execution",
                    f"{type(exc).__name__}: {str(exc)[:200]}",
                )
            ],
            summary="The validator could not complete.",
            source="Proof Engine",
            fetched_at=timezone.now(),
        )
    if result is None:
        return None
    return EvidenceValidation.objects.create(
        evidence=evidence,
        validator=result.validator,
        status=result.status,
        checks=[check.as_dict() for check in result.checks],
        summary=result.summary,
        source=result.source,
        source_url=result.source_url,
        fetched_at=result.fetched_at,
        dedupe_key=key,
        raw=result.raw,
    )


def validate_submission(submission, *, force: bool = False) -> list[EvidenceValidation]:
    results = []
    for evidence in submission.evidence.select_related("upload").order_by("created_at"):
        validation = run_validation(evidence, force=force)
        if validation is not None:
            results.append(validation)
    return results


def _overall(statuses: list[str]) -> str:
    if not statuses:
        return "pending"
    if ValidationStatus.FAILED in statuses:
        return ValidationStatus.FAILED
    if ValidationStatus.ERROR in statuses:
        return ValidationStatus.ERROR
    if ValidationStatus.INCONCLUSIVE in statuses:
        return ValidationStatus.INCONCLUSIVE
    if "pending" in statuses:
        return "pending"
    if ValidationStatus.SKIPPED in statuses:
        return ValidationStatus.SKIPPED
    return ValidationStatus.PASSED


def submission_report(submission) -> dict:
    evidence_payload = []
    statuses: list[str] = []
    for evidence in submission.evidence.select_related("upload").order_by("created_at"):
        validation = latest_validation(evidence)
        status = validation.status if validation else "pending"
        statuses.append(status)
        evidence_payload.append(
            {
                "evidence_id": str(evidence.id),
                "kind": evidence.kind,
                "evidence_type": evidence.evidence_type,
                "uri": evidence.uri,
                "filename": (
                    evidence.upload.original_filename
                    if evidence.upload_id and evidence.upload
                    else ""
                ),
                "sha256": bytes(evidence.sha256).hex() if evidence.sha256 else "",
                "status": status,
                "validator": validation.validator if validation else "",
                "summary": validation.summary if validation else "",
                "checks": validation.checks if validation else [],
                "source": validation.source if validation else "",
                "source_url": validation.source_url if validation else "",
                "fetched_at": validation.fetched_at if validation else None,
                "validated_at": validation.created_at if validation else None,
            }
        )
    return {
        "submission_id": str(submission.id),
        "round": submission.round,
        "overall": _overall(statuses),
        "evidence": evidence_payload,
        "generated_at": timezone.now(),
        "notice": REPORT_NOTICE,
    }


def milestone_report(milestone) -> dict:
    submissions = (
        milestone.submissions.prefetch_related("evidence__validations")
        .order_by("round")
    )
    rounds = [submission_report(submission) for submission in submissions]
    statuses = [item["overall"] for item in rounds]
    return {
        "milestone_id": str(milestone.id),
        "rounds": rounds,
        "overall": _overall(statuses),
        "generated_at": timezone.now(),
        "notice": REPORT_NOTICE,
    }


# --- Structured criteria evaluation (shadow mode) -------------------------

CRITERIA_NOTICE = (
    "Structured criteria evaluation is a deterministic shadow recommendation. "
    "It binds each predicate to submitted evidence and records what was observed. "
    "It does not change the milestone outcome and is not a safety rating or a "
    "TrystSol verdict; human review remains authoritative in this version."
)


def _criteria_dedupe_key(submission, spec: dict, *, force: bool = False) -> str:
    key = f"{submission.id}:{EVALUATOR_VERSION}:{spec_hash(spec).hex()}"
    if force:
        key = f"{key}:{uuid.uuid4().hex[:8]}"
    return key


def latest_criteria_evaluation(submission) -> CriteriaEvaluation | None:
    return submission.criteria_evaluations.order_by("-created_at").first()


def run_criteria_evaluation(
    submission, *, force: bool = False
) -> CriteriaEvaluation | None:
    """Evaluate the milestone's frozen criteria spec against one submission.

    Returns ``None`` when the milestone has no structured spec (legacy criteria
    remain human-only). The result is append-only and idempotent per
    ``(submission, evaluator version, spec hash)``.
    """
    milestone = submission.milestone
    spec = milestone.criteria_spec or {}
    if not spec:
        return None

    validate_spec(spec)
    key = _criteria_dedupe_key(submission, spec, force=force)
    existing = CriteriaEvaluation.objects.filter(dedupe_key=key).first()
    if existing is not None and not force:
        return existing

    result = evaluate_spec(spec, submission)
    return CriteriaEvaluation.objects.create(
        milestone=milestone,
        submission=submission,
        spec_hash=result.spec_hash,
        schema_version=result.schema_version,
        evaluator_version=result.evaluator_version,
        recommendation=result.recommendation,
        deliverables=[item.as_dict() for item in result.deliverables],
        summary=result.summary,
        dedupe_key=key,
    )


def _human_outcome(milestone, submission) -> tuple[str, dict]:
    reviews = list(
        Review.objects.filter(milestone=milestone, round=submission.round).select_related(
            "reviewer"
        )
    )
    approvals = sum(1 for review in reviews if review.decision == ReviewDecision.VERIFY)
    rejections = sum(1 for review in reviews if review.decision == ReviewDecision.REJECT)
    reviewer_count = milestone.reviewer_assignments.filter(revoked_at__isnull=True).count()
    required = max(int(milestone.required_approvals or 0), 1)

    if (
        milestone.current_round == submission.round
        and milestone.status == MilestoneStatus.VERIFIED
    ):
        outcome = "verify"
    elif (
        milestone.current_round == submission.round
        and milestone.status == MilestoneStatus.REJECTED
    ):
        outcome = "reject"
    elif approvals >= required:
        outcome = "verify"
    elif reviewer_count >= required and rejections >= reviewer_count - required + 1:
        outcome = "reject"
    else:
        outcome = "pending"

    return outcome, {
        "approvals": approvals,
        "rejections": rejections,
        "reviewer_count": reviewer_count,
        "required_approvals": required,
        "reviews": [
            {
                "reviewer_id": str(review.reviewer_id),
                "decision": review.decision,
                "comment": review.comment,
                "created_at": review.created_at,
            }
            for review in reviews
        ],
    }


def shadow_comparison(milestone, evaluation: CriteriaEvaluation | None) -> dict:
    """Compare a machine recommendation with the human outcome for its round.

    ``agreement`` is ``None`` until the required human verdicts exist, so a
    pending review is never counted as a mismatch.
    """
    if evaluation is None:
        return {
            "machine_recommendation": None,
            "human_outcome": "pending",
            "agreement": None,
            "detail": {},
        }
    human_outcome, detail = _human_outcome(milestone, evaluation.submission)
    return {
        "machine_recommendation": evaluation.recommendation,
        "human_outcome": human_outcome,
        "agreement": (
            None
            if human_outcome == "pending"
            else evaluation.recommendation == human_outcome
        ),
        "detail": detail,
    }


def criteria_report(milestone) -> dict:
    rounds = []
    submissions = milestone.submissions.order_by("round")
    for submission in submissions:
        evaluation = latest_criteria_evaluation(submission)
        rounds.append(
            {
                "submission_id": str(submission.id),
                "round": submission.round,
                "recommendation": (
                    evaluation.recommendation if evaluation is not None else "pending"
                ),
                "summary": evaluation.summary if evaluation is not None else "",
                "deliverables": evaluation.deliverables if evaluation is not None else [],
                "evaluator_version": (
                    evaluation.evaluator_version if evaluation is not None else ""
                ),
                "spec_hash": (
                    bytes(evaluation.spec_hash).hex() if evaluation is not None else ""
                ),
                "evaluated_at": evaluation.created_at if evaluation is not None else None,
                "shadow": shadow_comparison(milestone, evaluation),
            }
        )
    spec = milestone.criteria_spec or {}
    return {
        "milestone_id": str(milestone.id),
        "has_structured_criteria": bool(spec),
        "schema_version": milestone.criteria_spec_schema_version,
        "evaluator_version": EVALUATOR_VERSION,
        "spec_hash": spec_hash(spec).hex() if spec else "",
        "spec": spec,
        "rounds": rounds,
        "overall": rounds[-1]["recommendation"] if rounds else "pending",
        "automation": _automation_report(milestone, rounds),
        "generated_at": timezone.now(),
        "notice": CRITERIA_NOTICE,
    }


def _automation_report(milestone, rounds: list[dict]) -> dict:
    """Describe whether the latest round is eligible for automated attestors."""
    from apps.chain.models import SignedIntent

    report = {
        "mode": milestone.automation_mode,
        "eligible": False,
        "blockers": [],
        "pending_verdict_intents": 0,
    }
    if not rounds:
        return report
    from . import automation

    latest = (
        CriteriaEvaluation.objects.filter(submission_id=rounds[-1]["submission_id"])
        .order_by("-created_at")
        .first()
    )
    if latest is not None:
        blockers = automation.automation_blockers(milestone, latest)
        report["eligible"] = not blockers
        report["blockers"] = blockers
    report["pending_verdict_intents"] = SignedIntent.objects.filter(
        intent="milestone.verdict",
        object_id=milestone.id,
        consumed_at__isnull=True,
        expires_at__gt=timezone.now(),
    ).count()
    return report
