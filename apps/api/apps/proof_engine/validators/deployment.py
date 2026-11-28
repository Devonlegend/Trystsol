"""Deterministic deployment and API-endpoint checks.

Only reachability, status, content type and a body digest are recorded. Expected
content needs a structured acceptance criterion and is not guessed here.
"""

from __future__ import annotations

from django.utils import timezone

from ..http import FetchError, safe_get
from ..models import ValidatorKind
from .base import ValidationResult, failed, passed

MAX_RESPONSE_BYTES = 2 * 1024 * 1024


def validate(evidence) -> ValidationResult:
    fetched_at = timezone.now()
    try:
        response = safe_get(evidence.uri, max_bytes=MAX_RESPONSE_BYTES)
    except FetchError as exc:
        return ValidationResult(
            validator=ValidatorKind.DEPLOYMENT,
            checks=[failed("fetch", "Evidence is reachable", f"{exc.code}: {exc}")],
            summary="The deployment or API endpoint could not be fetched safely.",
            source="Direct HTTP fetch",
            source_url=evidence.uri,
            fetched_at=fetched_at,
        )

    checks = [
        (
            passed("status", "HTTP status", str(response.status_code))
            if 200 <= response.status_code < 300
            else failed("status", "HTTP status", str(response.status_code))
        ),
        passed("content_type", "Response content type", response.content_type or "unknown"),
        passed("size", "Response size", f"{len(response.content)} bytes"),
        (
            passed("non_empty", "Response body is not empty")
            if response.content
            else failed("non_empty", "Response body is not empty")
        ),
    ]
    if evidence.evidence_type == "api_endpoint":
        is_json = response.content_type == "application/json" or response.content_type.endswith(
            "+json"
        )
        checks.append(
            passed("json", "API returns JSON", response.content_type)
            if is_json
            else failed("json", "API returns JSON", response.content_type or "unknown")
        )

    return ValidationResult(
        validator=ValidatorKind.DEPLOYMENT,
        checks=checks,
        summary=(
            "The endpoint is reachable and its status/type/body digest are recorded. "
            "Expected response contents are not verified without structured criteria."
        ),
        source="Direct HTTP fetch",
        source_url=response.url,
        fetched_at=fetched_at,
        raw={
            "status_code": response.status_code,
            "content_type": response.content_type,
            "size_bytes": len(response.content),
            "body_sha256": response.body_sha256,
            "server": response.headers.get("server", ""),
        },
    )
