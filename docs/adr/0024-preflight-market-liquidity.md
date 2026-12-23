# ADR-0024: Market liquidity observation in pre-flight

- **Status:** Accepted (2026-12-19)
- **Date:** 2026-12-19

## Context

Pre-flight shows whether a mint can be inspected and what its on-chain facts are,
but it did not show whether a market exists with meaningful liquidity. A user could
see clean contract checks and still be unable to exit a position without large
price impact. Devnet tokens are test assets and have no real trading market.

ADR-0018 originally avoided provider calls in pre-flight, and its facts-only rule
must not turn a market reading into a recommendation. Jupiter market data is
already used, read-only, on Mainnet decision pages with source, time and caveat
labels.

## Decision

1. **Add one observation:** `market.liquidity` reports Jupiter's liquidity value
   in USD for a Mainnet mint, with source, fetch time, block id and caveat.
2. **No score or verdict.** Liquidity below a display threshold
   (`LIQUIDITY_ATTENTION_USD`, initially $10,000) gets the same `attention` status
   used by holder concentration. The threshold is a review convention, not a
   safety line or buy/avoid signal.
3. **Missing data stays unknown.** A Jupiter error or absent numeric value is
   `unknown`. Devnet mints get `not_applicable`, not a zero-liquidity reading.
4. **Trade impact is not claimed.** Jupiter's aggregate liquidity is not
   order-book depth or executable price impact. The caveat says so explicitly.
5. **Read-only remains.** The check uses the cached Jupiter Price API read path
   and persists no token record. Mainnet pre-flight remains read-only, and Gate S,
   launches, trading and custody are unchanged.

## Consequences

- Mainnet pre-flight now depends on Jupiter availability for this one check; if
  Jupiter is unavailable the check is unknown and the rest of the report still
  runs.
- Devnet reports gain one `not_applicable` check and still make no provider call.
- The report keeps its no-score contract and displays liquidity separately from
  on-chain contract facts.
