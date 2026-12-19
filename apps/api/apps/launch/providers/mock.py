"""Development-only provider used by tests and local UI work.

It never touches a chain. It is opt-in with ``LAUNCH_PROVIDER=mock`` and must
never be used for a real launch.
"""

from __future__ import annotations

import base64

from .base import BuildResult, LaunchProvider, LaunchProviderError, SubmitResult

MOCK_UNSIGNED = base64.b64encode(b"trystsol-mock-unsigned-transaction").decode("ascii")
MOCK_SIGNATURE = "mock-signature"


class MockLaunchProvider(LaunchProvider):
    name = "mock"

    def capabilities(self) -> dict:
        return {
            "provider": "mock",
            "clusters": ["devnet", "localnet"],
            "flow": ["build-pool", "client-signs", "send"],
            "notice": "Development only. No transaction is sent.",
        }

    def build(self, launch) -> BuildResult:
        if not launch.base_mint:
            raise LaunchProviderError(
                "base_mint is required for the mock provider.",
                "base_mint_required",
            )
        return BuildResult(
            provider=self.name,
            cluster=launch.cluster,
            config_address=launch.config_address or "mock-config",
            base_mint=launch.base_mint,
            pool_address=f"mock-pool-{launch.id.hex[:16]}",
            unsigned_transaction=MOCK_UNSIGNED,
            blockhash="mock-blockhash",
            last_valid_block_height=1,
            required_signers=[launch.creator_wallet, launch.base_mint],
            raw={
                "provider": "mock",
                "notice": "No chain transaction was built.",
                "quoteMint": "So11111111111111111111111111111111111111112",
                "tokenDecimal": 6,
                "preMigrationTokenSupply": "1000000000000000",
                "postMigrationTokenSupply": "1000000000000000",
            },
        )

    def submit(self, launch, signed_transactions: list[str]) -> SubmitResult:
        if not signed_transactions:
            raise LaunchProviderError(
                "At least one signed transaction is required.",
                "signed_transaction_required",
            )
        return SubmitResult(
            signatures=[MOCK_SIGNATURE],
            slot=1,
            raw={"provider": "mock", "signed": len(signed_transactions)},
        )

    def status(self, launch) -> dict:
        return {
            "found": bool(launch.pool_address),
            "provider": "mock",
            "pool": launch.pool_address,
            "baseMint": launch.base_mint,
        }
