"""Validator dispatch and shared validator entry point."""

from __future__ import annotations

from . import deployment, document, github, solana
from .base import Check, ValidationResult

VALIDATOR_BY_EVIDENCE_TYPE = {
    "github_repository": github,
    "github_commit": github,
    "pull_request": github,
    "github_release": github,
    "github_actions": github,
    "solana_transaction": solana,
    "solana_program_id": solana,
    "deployment_url": deployment,
    "api_endpoint": deployment,
    "technical_documentation": document,
    "pdf": document,
    "image": document,
    "video": document,
    "audit_report": document,
    "other": deployment,
}

_VALIDATOR_NAMES = {
    "github": "github",
    "solana": "solana",
    "document": "document",
    "deployment": "deployment",
}


def validator_name_for(evidence_type: str) -> str | None:
    module = VALIDATOR_BY_EVIDENCE_TYPE.get(evidence_type)
    if module is None:
        return None
    return _VALIDATOR_NAMES[module.__name__.rsplit(".", 1)[-1]]


def validate(evidence) -> ValidationResult | None:
    module = VALIDATOR_BY_EVIDENCE_TYPE.get(evidence.evidence_type)
    if module is None:
        return None
    return module.validate(evidence)


__all__ = [
    "Check",
    "ValidationResult",
    "validate",
    "validator_name_for",
]
