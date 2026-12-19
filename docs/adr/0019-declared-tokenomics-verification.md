# ADR-0019: Declared tokenomics with observed verification

- **Status:** Accepted (2026-12-01)
- **Date:** 2026-12-01

## Context

The pre-flight report could observe supply, authorities, extensions and holder
concentration, but not team allocation, insider allocation, vesting, treasury or
circulating supply. Those values are not encoded in a token mint, and Solana has no
wallet identity registry. The original "Launch Score" pitch implied they were
available automatically; they are not.

Two options were considered:

1. Infer allocations from wallet clustering and top-holder data.
2. Require a declared plan and verify it against observed balances.

Option 1 cannot distinguish a team wallet from an exchange, a market maker or an
unrelated holder. It would produce confident-looking numbers with no basis.

## Decision

1. **The plan is declared, versioned and approved.** A founder submits a plan with
   a mint, total supply in base units, and buckets (team, insider, advisor,
   treasury, liquidity, public sale, community, ecosystem, other). Each bucket has
   an amount, an optional wallet or token account, and an optional linear vesting
   schedule (start, cliff, duration). An admin approves or rejects it. Approved
   plans are append-only; a new approval supersedes the previous plan.
2. **Arithmetic is validated.** Bucket amounts must equal the declared total
   supply exactly. Duplicate addresses and malformed amounts are rejected.
3. **Chain data verifies holdings, not intent.** For each bucket the report
   observes the token balance at the declared address and marks it
   `observed_match`, `observed_shortfall`, `observed_excess`, `unknown` or
   `declared_only`. Vesting is backed when the observed balance is at least the
   declared unvested amount.
4. **Known escrow programs are observed.** If a bucket supplies a token account
   held by a known program, the report detects it. Jupiter Lock is decoded from
   its official IDL (`VestingEscrow`), including recipient, cliff, frequency,
   periods, claimed amount and cancellation state. When decoded, the report uses
   the on-chain unlocked and unvested amounts instead of the declared schedule and
   checks the escrow recipient against the declared wallet. Streamflow and Squads
   are identified by program ownership, but their schedules are not decoded in
   this version.
5. **Circulating supply is conditional.** It is computed as
   `supply - unvested backed escrow balances - observed treasury balances` and
   shown as complete only when every bucket is observed, the vesting is backed, no
   escrow is undecoded or cancelled, recipients match, and the declared buckets
   cover the supply. Otherwise the report shows a partial figure with explicit
   reasons, or `unknown`.
6. **No score or verdict.** Insider percentage, coverage and vesting are facts with
   caveats. A high insider allocation is not labelled bad, and a low one is not
   labelled safe.
7. **Provider config is a source, not a fetch.** A plan may record
   `provider_config` as its source if the founder supplies it. No Studio or
   provider API is called; Gate S remains closed.

## Consequences

- Team and insider allocation are now expressible and partially verifiable without
  inventing data.
- Jupiter Lock escrows turn "declared schedule" into "on-chain schedule with an
  observed recipient" on the chains where the program is deployed.
- Streamflow and Squads are only identified, not decoded. Their buckets keep the
  circulating figure partial until support is added.
- They remain declarations for ordinary wallets: a wallet can be controlled by
  someone else, and tokens can move after the report. Every check says so.
- Vesting for non-escrow buckets is the declared linear schedule, not a provider's
  exact contract.
- A future provider integration could replace the declaration with a fetched
  config, but that is a separate Gate S decision.
