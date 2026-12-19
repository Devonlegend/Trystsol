"""Deterministic evaluation of a structured criteria spec against a submission.

Binding rules:

* A deliverable is evaluated against the submission's evidence items whose
  ``evidence_type`` is listed in ``deliverable.evidence_types`` (or all evidence
  when the list is absent).
* A predicate may narrow that set with its own ``evidence_type``.
* A predicate passes if at least one bound evidence item satisfies it. If none
  pass, ``error``/``inconclusive`` is preferred over a definitive ``failed`` so
  that transient source failures never become a rejection.
* A deliverable passes only when every predicate passes. Any failed predicate
  makes the deliverable fail (logical AND).
* The recommendation is ``verify`` when every required deliverable passes,
  ``reject`` when any required deliverable fails, and ``inconclusive`` otherwise.

This is intentionally a shadow recommendation. It does not mutate the milestone.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .predicates import (
    ERROR,
    FAILED,
    INCONCLUSIVE,
    PASSED,
    PREDICATE_TYPES,
    Outcome,
    errored,
)
from .schema import spec_hash

EVALUATOR_VERSION = "criteria-v1"

RECOMMEND_VERIFY = "verify"
RECOMMEND_REJECT = "reject"
RECOMMEND_INCONCLUSIVE = "inconclusive"


@dataclass
class PredicateResult:
    key: str
    type: str
    label: str
    status: str
    detail: str
    evidence_id: str | None = None
    evidence_type: str = ""
    evidence_uri: str = ""
    source: str = ""
    source_url: str = ""
    attempts: list[dict] = field(default_factory=list)
    raw: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "key": self.key,
            "type": self.type,
            "label": self.label,
            "status": self.status,
            "detail": self.detail,
            "evidence_id": self.evidence_id,
            "evidence_type": self.evidence_type,
            "evidence_uri": self.evidence_uri,
            "source": self.source,
            "source_url": self.source_url,
            "attempts": self.attempts,
            "raw": self.raw,
        }


@dataclass
class DeliverableResult:
    id: str
    label: str
    required: bool
    status: str
    predicates: list[PredicateResult] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "label": self.label,
            "required": self.required,
            "status": self.status,
            "predicates": [item.as_dict() for item in self.predicates],
        }


@dataclass
class EvaluationResult:
    recommendation: str
    deliverables: list[DeliverableResult]
    summary: str
    spec_hash: bytes
    schema_version: int
    evaluator_version: str = EVALUATOR_VERSION

    def as_dict(self) -> dict:
        return {
            "recommendation": self.recommendation,
            "deliverables": [item.as_dict() for item in self.deliverables],
            "summary": self.summary,
            "spec_hash": self.spec_hash.hex(),
            "schema_version": self.schema_version,
            "evaluator_version": self.evaluator_version,
        }


def _candidate_evidence(submission, evidence_types):
    items = list(submission.evidence.all().order_by("created_at"))
    if not evidence_types:
        return items
    allowed = set(evidence_types)
    return [item for item in items if item.evidence_type in allowed]


def _choose(outcomes: list[tuple[object, Outcome]]) -> tuple[object | None, Outcome]:
    """Pick the best outcome: pass, then error, then inconclusive, then fail."""
    for evidence, outcome in outcomes:
        if outcome.status == PASSED:
            return evidence, outcome
    for status in (ERROR, INCONCLUSIVE, FAILED):
        for evidence, outcome in outcomes:
            if outcome.status == status:
                return evidence, outcome
    return None, errored("The predicate produced no result.")


def _evaluate_predicate(
    predicate: dict, deliverable_candidates, index: int
) -> PredicateResult:
    predicate_type = predicate.get("type")
    label = predicate.get("label") or predicate_type or f"predicate-{index}"
    key = f"p{index}"

    evidence_type = predicate.get("evidence_type")
    if evidence_type:
        candidates = [item for item in deliverable_candidates if item.evidence_type == evidence_type]
    else:
        candidates = list(deliverable_candidates)

    if not candidates:
        detail = (
            f"No evidence of type '{evidence_type}' was submitted."
            if evidence_type
            else "No evidence was submitted for this deliverable."
        )
        return PredicateResult(
            key=key,
            type=predicate_type or "",
            label=label,
            status=FAILED,
            detail=detail,
        )

    function = PREDICATE_TYPES.get(predicate_type)
    outcomes: list[tuple[object, Outcome]] = []
    attempts: list[dict] = []
    for evidence in candidates:
        if function is None:
            outcome = errored(f"Unknown predicate type '{predicate_type}'.")
        else:
            try:
                outcome = function(evidence, predicate.get("args") or {})
            except Exception as exc:  # a predicate bug must not abort the evaluation
                outcome = errored(f"{type(exc).__name__}: {str(exc)[:300]}")
        outcomes.append((evidence, outcome))
        attempts.append(
            {
                "evidence_id": str(evidence.id),
                "status": outcome.status,
                "detail": outcome.detail,
            }
        )

    chosen_evidence, chosen = _choose(outcomes)
    return PredicateResult(
        key=key,
        type=predicate_type or "",
        label=label,
        status=chosen.status,
        detail=chosen.detail,
        evidence_id=str(chosen_evidence.id) if chosen_evidence is not None else None,
        evidence_type=chosen_evidence.evidence_type if chosen_evidence is not None else "",
        evidence_uri=chosen_evidence.uri if chosen_evidence is not None else "",
        source=chosen.source,
        source_url=chosen.source_url,
        attempts=attempts,
        raw=chosen.raw,
    )


def _deliverable_status(predicates: list[PredicateResult]) -> str:
    if not predicates:
        return "skipped"
    statuses = [item.status for item in predicates]
    if FAILED in statuses:
        return FAILED
    if ERROR in statuses:
        return ERROR
    if INCONCLUSIVE in statuses:
        return INCONCLUSIVE
    if all(status == PASSED for status in statuses):
        return PASSED
    return INCONCLUSIVE


def _recommendation(deliverables: list[DeliverableResult]) -> str:
    required = [item for item in deliverables if item.required]
    if not required:
        return RECOMMEND_INCONCLUSIVE
    if any(item.status == FAILED for item in required):
        return RECOMMEND_REJECT
    if all(item.status == PASSED for item in required):
        return RECOMMEND_VERIFY
    return RECOMMEND_INCONCLUSIVE


def _summary(deliverables: list[DeliverableResult], recommendation: str) -> str:
    required = [item for item in deliverables if item.required]
    passed = sum(1 for item in required if item.status == PASSED)
    failed = sum(1 for item in required if item.status == FAILED)
    unresolved = len(required) - passed - failed
    parts = [
        f"{passed}/{len(required)} required deliverables passed",
        f"{failed} failed",
        f"{unresolved} unresolved",
    ]
    return f"{'; '.join(parts)}. Shadow recommendation: {recommendation}."


def evaluate_spec(spec: dict, submission) -> EvaluationResult:
    deliverable_results: list[DeliverableResult] = []
    for deliverable in spec.get("deliverables", []):
        deliverable_candidates = _candidate_evidence(
            submission, deliverable.get("evidence_types")
        )
        predicates = [
            _evaluate_predicate(predicate, deliverable_candidates, index)
            for index, predicate in enumerate(deliverable.get("predicates", []))
        ]
        deliverable_results.append(
            DeliverableResult(
                id=str(deliverable.get("id")),
                label=deliverable.get("label") or str(deliverable.get("id")),
                required=bool(deliverable.get("required", True)),
                status=_deliverable_status(predicates),
                predicates=predicates,
            )
        )

    recommendation = _recommendation(deliverable_results)
    return EvaluationResult(
        recommendation=recommendation,
        deliverables=deliverable_results,
        summary=_summary(deliverable_results, recommendation),
        spec_hash=spec_hash(spec),
        schema_version=int(spec.get("schema") or 1),
    )
