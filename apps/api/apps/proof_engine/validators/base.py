"""Shared result types for deterministic validators."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from ..models import ValidationStatus


@dataclass(frozen=True)
class Check:
    key: str
    label: str
    status: str
    detail: str = ""

    def as_dict(self) -> dict:
        return {
            "key": self.key,
            "label": self.label,
            "status": self.status,
            "detail": self.detail,
        }


@dataclass
class ValidationResult:
    validator: str
    checks: list[Check] = field(default_factory=list)
    summary: str = ""
    source: str = ""
    source_url: str = ""
    fetched_at: datetime | None = None
    raw: dict = field(default_factory=dict)

    @property
    def status(self) -> str:
        if not self.checks:
            return ValidationStatus.SKIPPED
        statuses = {check.status for check in self.checks}
        if "failed" in statuses:
            return ValidationStatus.FAILED
        if "error" in statuses:
            return ValidationStatus.ERROR
        if "skipped" in statuses:
            return ValidationStatus.INCONCLUSIVE
        return ValidationStatus.PASSED


def passed(key: str, label: str, detail: str = "") -> Check:
    return Check(key=key, label=label, status="passed", detail=detail)


def failed(key: str, label: str, detail: str = "") -> Check:
    return Check(key=key, label=label, status="failed", detail=detail)


def skipped(key: str, label: str, detail: str = "") -> Check:
    return Check(key=key, label=label, status="skipped", detail=detail)


def errored(key: str, label: str, detail: str = "") -> Check:
    return Check(key=key, label=label, status="error", detail=detail)
