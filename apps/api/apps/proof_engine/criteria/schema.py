"""Validation and canonical hashing for structured criteria specs.

A criteria spec is a versioned JSON document:

    {
      "schema": 1,
      "deliverables": [
        {
          "id": "contracts",
          "label": "Contracts deployed to Devnet",
          "required": true,
          "evidence_types": ["solana_transaction", "solana_program_id"],
          "predicates": [
            {"type": "solana.transaction_success",
             "evidence_type": "solana_transaction"},
            {"type": "solana.account_executable",
             "evidence_type": "solana_program_id"}
          ]
        }
      ]
    }

The spec is normalised before hashing so defaults are part of the commitment.
"""

from __future__ import annotations

import hashlib
import json

from apps.evidence.models import EvidenceType

from .predicates import PREDICATE_TYPES

SCHEMA_VERSION = 1
MAX_DELIVERABLES = 50
MAX_PREDICATES_PER_DELIVERABLE = 25
EVIDENCE_TYPES = {choice[0] for choice in EvidenceType.choices}


class SpecError(ValueError):
    """Raised when a criteria spec is malformed or unsupported."""


def canonical_json(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def spec_hash(spec: dict) -> bytes:
    return hashlib.sha256(canonical_json(spec).encode("utf-8")).digest()


def normalise_spec(spec: dict) -> dict:
    """Return a copy with defaults filled in, without validating the content."""
    if not isinstance(spec, dict):
        raise SpecError("Criteria spec must be a JSON object.")
    normalised = dict(spec)
    normalised["schema"] = spec.get("schema", SCHEMA_VERSION)
    deliverables = []
    for item in spec.get("deliverables", []):
        if not isinstance(item, dict):
            deliverables.append(item)
            continue
        deliverable = dict(item)
        deliverable.setdefault("required", True)
        predicates = []
        for predicate in item.get("predicates", []):
            if not isinstance(predicate, dict):
                predicates.append(predicate)
                continue
            prepared = dict(predicate)
            prepared.setdefault("args", {})
            predicates.append(prepared)
        deliverable["predicates"] = predicates
        deliverables.append(deliverable)
    normalised["deliverables"] = deliverables
    return normalised


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise SpecError(message)


def validate_spec(spec: dict) -> None:
    """Validate a normalised spec. Raises SpecError with a precise message."""
    _require(isinstance(spec, dict), "Criteria spec must be a JSON object.")
    unknown = set(spec) - {"schema", "deliverables"}
    _require(not unknown, f"Unknown criteria spec keys: {sorted(unknown)}.")

    schema = spec.get("schema")
    _require(
        isinstance(schema, int) and schema >= 1,
        "Criteria spec 'schema' must be a positive integer.",
    )
    _require(
        schema <= SCHEMA_VERSION,
        f"Unsupported criteria schema {schema}; this evaluator supports {SCHEMA_VERSION}.",
    )

    deliverables = spec.get("deliverables")
    _require(isinstance(deliverables, list), "Criteria spec 'deliverables' must be a list.")
    _require(
        1 <= len(deliverables) <= MAX_DELIVERABLES,
        f"Criteria spec needs 1-{MAX_DELIVERABLES} deliverables.",
    )

    seen_ids: set[str] = set()
    for index, deliverable in enumerate(deliverables):
        prefix = f"deliverables[{index}]"
        _require(isinstance(deliverable, dict), f"{prefix} must be an object.")
        unknown = set(deliverable) - {
            "id",
            "label",
            "description",
            "required",
            "evidence_types",
            "predicates",
        }
        _require(not unknown, f"{prefix} has unknown keys: {sorted(unknown)}.")

        deliverable_id = deliverable.get("id")
        _require(
            isinstance(deliverable_id, str) and 1 <= len(deliverable_id) <= 64,
            f"{prefix}.id must be a 1-64 character string.",
        )
        _require(deliverable_id not in seen_ids, f"Duplicate deliverable id '{deliverable_id}'.")
        seen_ids.add(deliverable_id)

        label = deliverable.get("label")
        _require(
            label is None or (isinstance(label, str) and len(label) <= 200),
            f"{prefix}.label must be at most 200 characters.",
        )
        description = deliverable.get("description")
        _require(
            description is None or (isinstance(description, str) and len(description) <= 2000),
            f"{prefix}.description must be at most 2000 characters.",
        )
        _require(
            isinstance(deliverable.get("required", True), bool),
            f"{prefix}.required must be a boolean.",
        )

        evidence_types = deliverable.get("evidence_types")
        if evidence_types is not None:
            _require(
                isinstance(evidence_types, list) and evidence_types,
                f"{prefix}.evidence_types must be a non-empty list.",
            )
            for evidence_type in evidence_types:
                _require(
                    evidence_type in EVIDENCE_TYPES,
                    f"{prefix}.evidence_types contains unknown type '{evidence_type}'.",
                )

        predicates = deliverable.get("predicates")
        _require(isinstance(predicates, list), f"{prefix}.predicates must be a list.")
        _require(
            1 <= len(predicates) <= MAX_PREDICATES_PER_DELIVERABLE,
            f"{prefix}.predicates needs 1-{MAX_PREDICATES_PER_DELIVERABLE} items.",
        )
        for p_index, predicate in enumerate(predicates):
            p_prefix = f"{prefix}.predicates[{p_index}]"
            _require(isinstance(predicate, dict), f"{p_prefix} must be an object.")
            unknown = set(predicate) - {"type", "evidence_type", "args", "label"}
            _require(not unknown, f"{p_prefix} has unknown keys: {sorted(unknown)}.")

            predicate_type = predicate.get("type")
            _require(
                isinstance(predicate_type, str) and predicate_type in PREDICATE_TYPES,
                f"{p_prefix}.type must be one of {sorted(PREDICATE_TYPES)}.",
            )

            evidence_type = predicate.get("evidence_type")
            if evidence_type is not None:
                _require(
                    evidence_type in EVIDENCE_TYPES,
                    f"{p_prefix}.evidence_type is unknown: '{evidence_type}'.",
                )
                if evidence_types is not None:
                    _require(
                        evidence_type in evidence_types,
                        f"{p_prefix}.evidence_type '{evidence_type}' is not allowed by "
                        f"{prefix}.evidence_types.",
                    )

            args = predicate.get("args", {})
            _require(isinstance(args, dict), f"{p_prefix}.args must be an object.")

            label = predicate.get("label")
            _require(
                label is None or (isinstance(label, str) and len(label) <= 200),
                f"{p_prefix}.label must be at most 200 characters.",
            )
