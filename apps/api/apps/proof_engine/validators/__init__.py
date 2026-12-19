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


def _module_for(evidence):
    # Uploaded files are validated locally by the document/media validator,
    # regardless of the semantic evidence type the founder selected.
    if getattr(evidence, "upload_id", None):
        return document
    return VALIDATOR_BY_EVIDENCE_TYPE.get(evidence.evidence_type)


def validator_name_for(evidence_or_type) -> str | None:
    if isinstance(evidence_or_type, str):
        module = VALIDATOR_BY_EVIDENCE_TYPE.get(evidence_or_type)
    else:
        module = _module_for(evidence_or_type)
    if module is None:
        return None
    return _VALIDATOR_NAMES[module.__name__.rsplit(".", 1)[-1]]


def validate(evidence) -> ValidationResult | None:
    module = _module_for(evidence)
    if module is None:
        return None
    return module.validate(evidence)


__all__ = [
    "Check",
    "ValidationResult",
    "validate",
    "validator_name_for",
]
