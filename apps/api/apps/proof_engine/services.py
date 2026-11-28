"""Proof Engine orchestration and report assembly."""

from __future__ import annotations

import uuid

from django.utils import timezone

from apps.evidence.models import Evidence

from .models import EvidenceValidation, ValidationStatus, ValidatorKind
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
    validator = validator_name_for(evidence.evidence_type)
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
    for evidence in submission.evidence.all().order_by("created_at"):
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
    for evidence in submission.evidence.all().order_by("created_at"):
        validation = latest_validation(evidence)
        status = validation.status if validation else "pending"
        statuses.append(status)
        evidence_payload.append(
            {
                "evidence_id": str(evidence.id),
                "kind": evidence.kind,
                "evidence_type": evidence.evidence_type,
                "uri": evidence.uri,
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
