"""Minimal read-only JSON-RPC client for Solana clusters.

Every call is a single HTTPS POST. There is no signing, no transaction submission
and no write method in this module.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx
from django.conf import settings

logger = logging.getLogger(__name__)

SUPPORTED_CHAINS = ("devnet", "mainnet")


class SolanaRpcError(Exception):
    """A read-only RPC call could not be completed."""


def rpc_url(chain: str) -> str:
    if chain == "mainnet":
        return settings.MAINNET_RPC_URL
    if chain == "devnet":
        return settings.SERVER_RPC_URL or settings.SOLANA_RPC_URL
    raise SolanaRpcError("Unsupported chain.")


def source_label(chain: str) -> str:
    return "Solana Mainnet RPC" if chain == "mainnet" else "Solana Devnet RPC"


def explorer_url(chain: str, kind: str, address: str) -> str:
    suffix = "?cluster=devnet" if chain == "devnet" else ""
    return f"https://explorer.solana.com/{kind}/{address}{suffix}"


def call(chain: str, method: str, params: list[Any], *, timeout: float = 10.0) -> Any:
    url = rpc_url(chain)
    if not url:
        raise SolanaRpcError("No RPC configured for this chain.")
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    try:
        response = httpx.post(url, json=body, timeout=timeout)
    except httpx.HTTPError as exc:
        logger.warning("solana_rpc_transport_error", extra={"method": method})
        raise SolanaRpcError("RPC request failed.") from exc
    if response.status_code == 429:
        raise SolanaRpcError(
            "RPC rate limit reached (429). Try again shortly or configure a private RPC."
        )
    if response.status_code != 200:
        raise SolanaRpcError(f"RPC returned HTTP {response.status_code}.")
    payload = response.json()
    if payload.get("error"):
        error = payload["error"]
        code = error.get("code") if isinstance(error, dict) else None
        message = (
            str(error.get("message", "RPC error"))
            if isinstance(error, dict)
            else str(error)
        )
        if code == 429 or "Too many requests" in message:
            raise SolanaRpcError(
                "RPC rate limit reached (429). Try again shortly or configure a private RPC."
            )
        raise SolanaRpcError(message)
    return payload.get("result")
