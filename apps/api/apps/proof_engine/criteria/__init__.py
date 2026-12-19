"""Structured criteria evaluation (Proof Engine v2, shadow mode).

Criteria templates can carry a machine-readable ``spec``. This package validates
that spec, binds each predicate to submitted evidence, and produces a
deterministic recommendation. It never changes a milestone outcome in this
version; the result is recorded for comparison against human review.
"""

from .evaluator import EVALUATOR_VERSION, EvaluationResult, evaluate_spec
from .predicates import PREDICATE_TYPES
from .schema import (
    SCHEMA_VERSION,
    SpecError,
    canonical_json,
    normalise_spec,
    spec_hash,
    validate_spec,
)

__all__ = [
    "EVALUATOR_VERSION",
    "PREDICATE_TYPES",
    "SCHEMA_VERSION",
    "EvaluationResult",
    "SpecError",
    "canonical_json",
    "evaluate_spec",
    "normalise_spec",
    "spec_hash",
    "validate_spec",
]
