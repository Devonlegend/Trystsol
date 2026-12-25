"""Resolve the visitor IP used for throttling and nonce binding.

Cloudflare overwrites CF-Connecting-IP at the edge, while the origin proxy chain
may rewrite or omit X-Forwarded-For. Prefer CF-Connecting-IP so visitors behind
the production proxy do not share one throttle bucket, then fall back to the
usual headers for local/other deployments.
"""

from __future__ import annotations

import ipaddress


def _valid_ip(value: str | None) -> str:
    if not value:
        return ""
    candidate = value.split(",")[0].strip()
    try:
        ipaddress.ip_address(candidate)
    except ValueError:
        return ""
    return candidate


def client_ip(request) -> str:
    meta = getattr(request, "META", {}) or {}
    headers = getattr(request, "headers", {}) or {}
    cf_ip = _valid_ip(
        meta.get("HTTP_CF_CONNECTING_IP") or headers.get("CF-Connecting-IP")
    )
    if cf_ip:
        return cf_ip
    forwarded = _valid_ip(
        meta.get("HTTP_X_FORWARDED_FOR") or headers.get("X-Forwarded-For")
    )
    if forwarded:
        return forwarded
    return str(meta.get("REMOTE_ADDR") or "")
