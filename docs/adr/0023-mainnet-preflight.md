# ADR-0023: Mainnet read-only pre-flight

- **Status:** Accepted (2026-12-19)
- **Date:** 2026-12-19

## Context

ADR-0018 limited launch pre-flight to Devnet because Gate S is open and TrystSol
has no Mainnet write path. The pre-flight code already read chain data through the
chain-aware RPC client and only rejected Mainnet at the request boundary. Regular
users primarily want to inspect Mainnet tokens and wallets, and read-only
observation does not create, launch, trade or custody anything.

## Decision

1. **Allow `chain=mainnet` in pre-flight.** `chain` accepts `devnet` or `mainnet`
   and still defaults to `devnet`. Unsupported chains are rejected.
2. **Facts-only contract is unchanged.** Checks, statuses
   (`no_issue_observed`, `attention`, `unknown`, `not_applicable`), sources,
   fetch times and caveats stay the same. There is no score or verdict, and
   `unknown` is still not clean.
3. **Read-only only.** Mainnet uses `MAINNET_RPC_URL` for server-side reads.
   Nothing is signed, submitted, launched or custodied; Gate S, Jupiter Studio,
   Swap and Phase 6 are unchanged.
4. **Chain-specific caveats.** The report states which chain was analysed.
   Funding-source heuristics distinguish the Devnet faucet from Mainnet exchange
   or shared-service funding. Project labels and declared tokenomics remain
   declarations and apply only to project-owned records.
5. **UI exposes a network toggle** on `/preflight` (Devnet/Mainnet) and preserves
   `chain` in shareable links.

## Consequences

- Users can inspect Mainnet mints and wallets without a wallet.
- Public Mainnet RPC may be rate-limited; configure a private `MAINNET_RPC_URL`
  for reliable reads. Data can lag the chain.
- Devnet remains the default cluster for project records and the launch adapter.
- Mainnet decisions, launches and trading remain out of scope until Gate S, legal
  advice, audit and explicit approval.
