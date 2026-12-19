from __future__ import annotations

from django.conf import settings

from .. import bridge
from .base import BuildResult, LaunchProvider, LaunchProviderError, SubmitResult


class MeteoraDBCProvider(LaunchProvider):
    name = "meteora_dbc"

    def _rpc_url(self) -> str:
        url = (
            getattr(settings, "LAUNCH_RPC_URL", "")
            or getattr(settings, "SERVER_RPC_URL", "")
            or getattr(settings, "SOLANA_RPC_URL", "")
        ).strip()
        if not url:
            raise LaunchProviderError(
                "No RPC URL is configured for launches.",
                "rpc_missing",
                http_status=503,
            )
        return url

    def capabilities(self) -> dict:
        try:
            return bridge.run("capabilities")
        except bridge.BridgeError as exc:
            raise LaunchProviderError(str(exc), exc.code, http_status=502) from exc

    def build(self, launch) -> BuildResult:
        config_address = (launch.config_address or getattr(settings, "DBC_POOL_CONFIG", "")).strip()
        if not config_address:
            raise LaunchProviderError(
                "No Meteora DBC pool config is configured. Set DBC_POOL_CONFIG or "
                "provide config_address.",
                "config_missing",
                http_status=503,
            )
        if not launch.base_mint:
            raise LaunchProviderError(
                "base_mint is required. Generate a mint keypair in the client and "
                "submit its public key.",
                "base_mint_required",
            )
        payload = {
            "rpcUrl": self._rpc_url(),
            "config": config_address,
            "baseMint": launch.base_mint,
            "payer": launch.creator_wallet,
            "poolCreator": launch.creator_wallet,
            "name": launch.name,
            "symbol": launch.symbol,
            "uri": launch.uri,
        }
        try:
            data = bridge.run("build-pool", payload)
        except bridge.BridgeError as exc:
            raise LaunchProviderError(str(exc), exc.code, http_status=502) from exc

        try:
            return BuildResult(
                provider=self.name,
                cluster=str(data.get("cluster") or launch.cluster),
                config_address=str(data.get("config") or config_address),
                base_mint=str(data.get("baseMint") or launch.base_mint),
                pool_address=str(data.get("pool") or ""),
                unsigned_transaction=str(data.get("transaction") or ""),
                blockhash=str(data.get("blockhash") or ""),
                last_valid_block_height=(
                    int(data["lastValidBlockHeight"])
                    if data.get("lastValidBlockHeight") is not None
                    else None
                ),
                required_signers=[str(item) for item in data.get("requiredSigners") or []],
                raw=data,
            )
        except (TypeError, ValueError) as exc:
            raise LaunchProviderError(
                "The launch bridge returned incomplete build data.",
                "launch_bridge_invalid",
                http_status=502,
            ) from exc

    def submit(self, launch, signed_transactions: list[str]) -> SubmitResult:
        if not signed_transactions:
            raise LaunchProviderError(
                "At least one signed transaction is required.", "signed_transaction_required"
            )
        payload_base = {
            "rpcUrl": self._rpc_url(),
            "blockhash": launch.blockhash,
            "lastValidBlockHeight": launch.last_valid_block_height,
        }
        results = []
        try:
            for signed in signed_transactions:
                results.append(
                    bridge.run(
                        "send",
                        {**payload_base, "signedTransaction": signed},
                    )
                )
        except bridge.BridgeError as exc:
            raise LaunchProviderError(str(exc), exc.code, http_status=502) from exc

        signatures = [str(item.get("signature")) for item in results if item.get("signature")]
        slots = [item.get("slot") for item in results if isinstance(item.get("slot"), int)]
        return SubmitResult(
            signatures=signatures,
            slot=slots[-1] if slots else None,
            raw={"results": results},
        )

    def status(self, launch) -> dict:
        if not launch.pool_address and not launch.base_mint:
            raise LaunchProviderError(
                "The launch has no pool or mint to query.", "launch_not_built"
            )
        try:
            return bridge.run(
                "status",
                {
                    "rpcUrl": self._rpc_url(),
                    "pool": launch.pool_address or None,
                    "baseMint": launch.base_mint or None,
                },
            )
        except bridge.BridgeError as exc:
            raise LaunchProviderError(str(exc), exc.code, http_status=502) from exc
