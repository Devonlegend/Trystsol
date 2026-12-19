"""Client for the TypeScript launch bridge.

The Meteora DBC SDK is TypeScript-only. The bridge is a small Node service (or
CLI) that builds and sends transactions. This module supports both an HTTP
bridge (``LAUNCH_BRIDGE_URL``) and a local subprocess command
(``LAUNCH_BRIDGE_COMMAND``) so the adapter works on a host or in Compose.
"""

from __future__ import annotations

import json
import shlex
import subprocess
from pathlib import Path

import httpx
from django.conf import settings


class BridgeError(Exception):
    def __init__(self, message: str, code: str = "launch_bridge_error"):
        super().__init__(message)
        self.code = code


def _timeout() -> float:
    return float(getattr(settings, "LAUNCH_BRIDGE_TIMEOUT", 60))


def _parse_error(text: str) -> str:
    try:
        payload = json.loads(text)
        if isinstance(payload, dict) and payload.get("error"):
            return str(payload["error"])
    except (ValueError, TypeError):
        pass
    return (text or "").strip()[:500] or "The launch bridge failed."


def _http(command: str, payload: dict) -> dict:
    base_url = settings.LAUNCH_BRIDGE_URL.rstrip("/")
    try:
        response = httpx.post(
            f"{base_url}/{command}", json=payload, timeout=_timeout()
        )
    except httpx.HTTPError as exc:
        raise BridgeError(
            f"The launch bridge is unreachable: {exc}", "launch_bridge_unreachable"
        ) from exc
    if response.status_code >= 400:
        raise BridgeError(_parse_error(response.text), "launch_bridge_rejected")
    try:
        data = response.json()
    except ValueError as exc:
        raise BridgeError("The launch bridge returned invalid JSON.", "launch_bridge_invalid") from exc
    if not isinstance(data, dict):
        raise BridgeError("The launch bridge returned an unexpected payload.", "launch_bridge_invalid")
    return data


def _command_argv(command: str) -> list[str]:
    configured = getattr(settings, "LAUNCH_BRIDGE_COMMAND", "").strip()
    if configured:
        return [*shlex.split(configured), command]
    cli = Path(settings.ROOT_DIR) / "apps" / "launch-bridge" / "dist" / "cli.js"
    return ["node", str(cli), command]


def _subprocess(command: str, payload: dict) -> dict:
    argv = _command_argv(command)
    if argv[0] == "node" and len(argv) > 1 and not Path(argv[1]).exists():
        raise BridgeError(
            "The launch bridge has not been built. Run `npm run build` in "
            "apps/launch-bridge or set LAUNCH_BRIDGE_URL.",
            "launch_bridge_unavailable",
        )
    try:
        completed = subprocess.run(
            argv,
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            timeout=_timeout(),
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise BridgeError(f"The launch bridge could not run: {exc}", "launch_bridge_unavailable") from exc
    if completed.returncode != 0:
        raise BridgeError(_parse_error(completed.stderr), "launch_bridge_rejected")
    try:
        data = json.loads(completed.stdout)
    except ValueError as exc:
        raise BridgeError("The launch bridge returned invalid JSON.", "launch_bridge_invalid") from exc
    if not isinstance(data, dict):
        raise BridgeError("The launch bridge returned an unexpected payload.", "launch_bridge_invalid")
    return data


def run(command: str, payload: dict | None = None) -> dict:
    """Call a bridge command: capabilities, build-pool, send or status."""
    body = payload or {}
    if getattr(settings, "LAUNCH_BRIDGE_URL", "").strip():
        return _http(command, body)
    return _subprocess(command, body)
