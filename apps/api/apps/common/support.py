"""Shared test support helpers."""

from __future__ import annotations

import os
from urllib.parse import urlsplit, urlunsplit

from django.conf import settings

TEST_REDIS_DB = 15


def public_base_url(request) -> str:
    """Absolute base URL for links that external clients must reach."""
    base = (getattr(settings, "PUBLIC_API_BASE_URL", "") or "").rstrip("/")
    if base:
        return base
    return request.build_absolute_uri("/").rstrip("/")


def test_redis_url() -> str:
    """Return a Redis URL for tests, isolated on database 15.

    Prefers ``TEST_REDIS_URL``, then the configured ``REDIS_URL``. This lets the
    same suite run against Docker Compose (``redis:6379``), CI
    (``127.0.0.1:6379``) and the userspace fallback (``127.0.0.1:6380``) without
    hard-coded ports. Database 15 keeps tests away from development data.
    """
    raw = os.environ.get("TEST_REDIS_URL") or settings.REDIS_URL
    parts = urlsplit(raw)
    if not parts.scheme or not parts.netloc:
        raise ValueError(f"Invalid Redis URL: {raw!r}")
    return urlunsplit((parts.scheme, parts.netloc, f"/{TEST_REDIS_DB}", "", ""))
