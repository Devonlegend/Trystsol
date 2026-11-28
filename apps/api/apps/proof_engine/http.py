"""SSRF-guarded HTTP fetch used by the deterministic validators.

Threat model: evidence URIs are user-supplied. The fetcher only allows HTTP(S),
only public IP addresses, only ports 80/443, does not follow redirects, caps the
response size, and applies a timeout. DNS is resolved before the request, so a
rebinding race remains possible and is documented as a limitation.
"""

from __future__ import annotations

import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx

DEFAULT_MAX_BYTES = 5 * 1024 * 1024
ALLOWED_PORTS = {80, 443}
USER_AGENT = "TrystSol-ProofEngine/0.1 (+https://trystsol.local)"


class FetchError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass
class FetchResponse:
    url: str
    status_code: int
    content_type: str
    content: bytes
    headers: dict

    @property
    def body_sha256(self) -> str:
        import hashlib

        return hashlib.sha256(self.content).hexdigest()


def _public_ip(value: str) -> bool:
    ip = ipaddress.ip_address(value)
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def _assert_public_host(hostname: str, port: int) -> None:
    try:
        literal = ipaddress.ip_address(hostname)
    except ValueError:
        literal = None
    if literal is not None:
        if not _public_ip(str(literal)):
            raise FetchError("private_address", "Evidence host resolves to a private address.")
        return
    try:
        records = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise FetchError("dns_failure", "Evidence host could not be resolved.") from exc
    if not records:
        raise FetchError("dns_failure", "Evidence host has no addresses.")
    for record in records:
        address = record[4][0]
        if not _public_ip(address):
            raise FetchError(
                "private_address", "Evidence host resolves to a private address."
            )


def safe_get(
    url: str,
    *,
    max_bytes: int = DEFAULT_MAX_BYTES,
    timeout_seconds: float = 10.0,
    allowed_content_types: set[str] | None = None,
) -> FetchResponse:
    parsed = urlparse(url or "")
    if parsed.scheme not in ("http", "https"):
        raise FetchError("invalid_scheme", "Evidence URI must be http or https.")
    if not parsed.hostname:
        raise FetchError("invalid_url", "Evidence URI has no host.")
    if parsed.username or parsed.password:
        raise FetchError("credentials", "Evidence URI must not contain credentials.")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    if port not in ALLOWED_PORTS:
        raise FetchError("port", "Evidence URI must use port 80 or 443.")
    _assert_public_host(parsed.hostname, port)

    try:
        with httpx.Client(
            follow_redirects=False,
            timeout=httpx.Timeout(timeout_seconds),
            headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
        ) as client:
            with client.stream("GET", url) as response:
                if 300 <= response.status_code < 400:
                    raise FetchError(
                        "redirect", "Evidence URI redirected; redirects are not followed."
                    )
                content_type = (
                    response.headers.get("content-type", "").split(";")[0].strip().lower()
                )
                if allowed_content_types and content_type not in allowed_content_types:
                    raise FetchError(
                        "content_type",
                        f"Unexpected content type: {content_type or 'unknown'}.",
                    )
                chunks: list[bytes] = []
                total = 0
                for chunk in response.iter_bytes():
                    if not chunk:
                        continue
                    total += len(chunk)
                    if total > max_bytes:
                        raise FetchError(
                            "too_large", f"Evidence exceeds {max_bytes} bytes."
                        )
                    chunks.append(chunk)
                return FetchResponse(
                    url=url,
                    status_code=response.status_code,
                    content_type=content_type,
                    content=b"".join(chunks),
                    headers={
                        "server": response.headers.get("server", ""),
                        "content-length": response.headers.get("content-length", ""),
                    },
                )
    except httpx.HTTPError as exc:
        raise FetchError("transport", "Evidence request failed.") from exc
