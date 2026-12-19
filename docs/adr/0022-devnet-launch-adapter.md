# ADR-0022: Devnet launch adapter with Meteora DBC

- **Status:** Accepted (2026-12-01)
- **Date:** 2026-12-01

## Context

Gate S blocks the Jupiter Studio Launch Engine because Studio is mainnet-only
(`docs/GATE_S_REPORT.md`). The product still needs a way to exercise a real token
launch flow on Devnet without a mainnet exception.

Meteora Dynamic Bonding Curve (DBC) is the launch primitive behind Jupiter Studio
and Believe. Its program ID is the same on mainnet and devnet:
`dbcij3LWUppWqq96dh6gJWwBifmcGfLSB5D4DuSMaqN`. The official TypeScript SDK builds
unsigned transactions and supports Devnet.

## Decision

1. **Add a provider-neutral `LaunchProvider` adapter.** It exposes `capabilities`,
   `build`, `submit` and `status`. Callers do not depend on a specific launchpad.
2. **Implement Meteora DBC as the first provider.** The adapter builds an unsigned
   DBC pool-creation transaction from an existing pool config, records the mint,
   config and pool addresses, and returns the transaction to the founder.
3. **Keep the signing boundary.** The API server never holds a key and never
   signs. The founder signs with their wallet and the generated base-mint keypair;
   the adapter submits the signed transaction and confirms it.
4. **Use a small TypeScript bridge.** The Meteora SDK is TypeScript-only. A
   Node 22 bridge (`apps/launch-bridge`) exposes `capabilities`, `build-pool`,
   `send` and `status` over HTTP (and a CLI for local use). The Django adapter
   supports `LAUNCH_BRIDGE_URL` or `LAUNCH_BRIDGE_COMMAND`.
5. **Devnet only.** The adapter defaults to Devnet. It does not close Gate S, does
   not enable a mainnet launch, and does not make Jupiter Studio Devnet-capable.
6. **Mock provider for development.** `LAUNCH_PROVIDER=mock` builds and accepts a
   fake transaction with no chain access. It must never be used for a real launch.

## Consequences

- A real DBC launch can be built and confirmed on Devnet with an existing pool
  config. The config must allow new pools (not a legacy rate-limiter config) and
  must lock enough migrated liquidity.
- Meteora runs the automatic migration keeper on mainnet only. A Devnet pool that
  graduates needs the manual migrator.
- The bridge is an additional service in Compose and must be built with
  `npm run build` when running the CLI form.
- Gate S remains open for Jupiter Studio and mainnet. This adapter is a Devnet
  pilot of the provider interface, not a production launch path.
- A `/launch` page implements the client-side base-mint generation, two-key
  signing and submit flow. The keypair is memory-only and never sent to the
  server.
- A confirmed launch sets `project.devnet_token_mint`; the project page links to
  pre-flight and pre-fills the tokenomics mint. Mainnet `token_mint` remains
  separate, and proof-of-build is not created by a launch.
