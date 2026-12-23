# ADR-0018: Launch pre-flight is facts-only and Devnet-only

- **Status:** Accepted (2026-12-01); amended by ADR-0023 (2026-12-19) to allow
  read-only Mainnet pre-flight while keeping Devnet as the default, and by
  ADR-0024 (2026-12-19) to add a sourced Mainnet liquidity observation.
- **Date:** 2026-12-01

## Context

A "Launch Score" was proposed: an automatic pre-launch analysis of a token's
contract, tokenomics and wallets, presented as a single number. That conflicts with
the position recorded in `README.md`, ADR-0015 and D4: TrystSol publishes sourced
facts and review outcomes, not scores, rankings or safety ratings. It would also
imply a safety judgment about a token that TrystSol cannot support with data.

Separately, Gate S is not satisfied, so there is no launch provider, no Mainnet
launch path and no way to observe a token "before it goes live" through a
provider. Devnet is the only environment where the flow can be exercised.

## Decision

1. **Facts, not a score.** The feature is named "Launch pre-flight". It returns a
   list of checks, each with a status of `no_issue_observed`, `attention`,
   `unknown` or `not_applicable`, plus the observed value, source, source URL,
   fetch time and caveat. There is no aggregate, weighting, grade or ranking.
2. **`unknown` is not clean.** Missing data is shown as `unknown` and never folded
   into a positive result. Per-check thresholds (for example holder
   concentration) are display conventions, not safety lines.
3. **Devnet only.** The endpoint rejects other chains. Devnet data is test data.
   The existing Mainnet decision pages are unchanged.
4. **Wallet labels are declarations.** Solana has no wallet identity registry. A
   project may declare team, insider, treasury, vesting or liquidity wallets.
   Labels are append-only, admin-published, shown as "declared, not verified", and
   never feed a score.
5. **Unsigned transactions are decoded, never signed or submitted.** The report
   lists programs, instruction counts and data sizes, and flags programs outside a
   reviewed allowlist. It does not simulate or endorse a transaction.
6. **Gate S and D4 are unchanged.** Nothing here creates, launches, trades or
   custodies a token, and no provider API is called.

## Consequences

- The product keeps its "no scores, rankings or safety ratings" claim.
- Devnet-only scope means wallet clustering and creator history are often
  faucet-driven and must be labelled as such.
- A future score would require a new product decision, published methodology,
  backtesting and legal review; it is explicitly not an incremental change.
- Users must read per-check caveats. The UI groups checks by contract, tokenomics,
  wallets and unsigned transaction, and never renders a total.
