"""Read-only mint facts over JSON-RPC.

Jupiter token data is Mainnet, so mint facts default to a Mainnet endpoint.
Callers that analyse Devnet tokens pass ``chain="devnet"`` explicitly.
"""

from __future__ import annotations

import logging

import httpx
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

CACHE_KEY = "trystsol:rpc:mint:"

TOKEN_PROGRAM_ID = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
TOKEN_2022_PROGRAM_ID = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"


class RpcFactError(Exception):
    pass


def _rpc_url(chain: str) -> str:
    if chain == "mainnet":
        return settings.MAINNET_RPC_URL
    return settings.SERVER_RPC_URL or settings.SOLANA_RPC_URL


def _source(chain: str) -> str:
    return "Solana Mainnet RPC" if chain == "mainnet" else "Solana Devnet RPC"


def get_mint_facts(mint: str, chain: str = "mainnet") -> dict:
    key = f"{CACHE_KEY}{chain}:{mint}"
    cached = cache.get(key)
    if cached:
        return cached

    url = _rpc_url(chain)
    if not url:
        raise RpcFactError("No RPC configured for this chain.")
    body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getAccountInfo",
        "params": [mint, {"encoding": "jsonParsed", "commitment": "confirmed"}],
    }
    try:
        response = httpx.post(url, json=body, timeout=10.0)
    except httpx.HTTPError as exc:
        logger.warning("solana_rpc_transport_error")
        raise RpcFactError("RPC request failed.") from exc
    if response.status_code == 429:
        raise RpcFactError(
            "RPC rate limit reached (429). Try again shortly or configure a private RPC."
        )
    if response.status_code != 200:
        raise RpcFactError(f"RPC returned HTTP {response.status_code}.")
    payload = response.json()
    if payload.get("error"):
        error = payload["error"]
        message = (
            str(error.get("message", "RPC error"))
            if isinstance(error, dict)
            else str(error)
        )
        if (isinstance(error, dict) and error.get("code") == 429) or "Too many requests" in message:
            raise RpcFactError(
                "RPC rate limit reached (429). Try again shortly or configure a private RPC."
            )
        raise RpcFactError(message)
    value = (payload.get("result") or {}).get("value")
    if not value:
        return {
            "found": False,
            "mint": mint,
            "chain": chain,
            "source": _source(chain),
        }

    data = value.get("data") or {}
    parsed = data.get("parsed") if isinstance(data, dict) else None
    info = (parsed or {}).get("info") if isinstance(parsed, dict) else None
    if not isinstance(info, dict):
        raise RpcFactError("Mint account is not a parsed SPL mint.")

    owner_program = value.get("owner")
    if owner_program == TOKEN_2022_PROGRAM_ID:
        program = "token-2022"
    elif owner_program == TOKEN_PROGRAM_ID:
        program = "spl-token"
    else:
        program = "unknown"

    facts = {
        "found": True,
        "mint": mint,
        "chain": chain,
        "owner_program": owner_program,
        "token_program": program,
        "decimals": info.get("decimals"),
        "supply": info.get("supply"),
        "mint_authority": info.get("mintAuthority"),
        "freeze_authority": info.get("freezeAuthority"),
        "is_initialized": info.get("isInitialized"),
        "extensions": info.get("extensions") or [],
        "source": _source(chain),
    }
    cache.set(key, facts, settings.RPC_FACT_CACHE_TTL)
    return facts
