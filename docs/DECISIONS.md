# Product Decisions (D1-D6)

**Date:** 2026-12-21
**Status:** Recorded. D2 remains blocked by Gate S. D1/D4 amended by ADR-0025 for the Devnet funding sandbox.

| # | Decision | Answer | Effect |
|---|---|---|---|
| D1 | Money flow | **Evidence + Devnet sandbox vault (non-custodial for real funds)** | TrystSol never holds, releases or custodies real-value funds. On Devnet, an on-chain vault program may hold valueless test SOL for milestone-gated funding demonstration. No real-money custody or escrow. |
| D2 | Launch provider | **A. Jupiter Studio API** (preferred, not implemented) | No Phase 6 work until Gate S. The adapter boundary remains; no Studio calls or schema. |
| D3 | Treasury/monitoring | **B. Basic treasury view** | A declared project wallet can show SOL balance and recent transactions, with source/time/caveat. No custody, valuation, streaming or alerts. |
| D4 | Legal/payment basis | **Devnet, information-only, no real payments; Devnet test-mode funding sandbox allowed** | No real token sales, fundraising, payments or Mainnet until legal advice and an explicit decision. Devnet sandbox campaigns use test SOL only, labelled test-mode, no real value. |
| D5 | Reviewers | **Admin-appointed** | Admin appoints reviewers with conflict declarations on file. External nomination can be revisited for a pilot. |
| D6 | Funding mechanics | **Milestone-gated, keep-what-you-raise Devnet SOL sandbox** | Campaigns tie 1-5 tranches to on-chain milestones; contributions go to a vault PDA; releases scale pro-rata from the vault as milestones are Verified and their reviewers approve release on-chain (M-of-N multisig); 2% fee on released tranches; rejected milestones allow founder resubmission, supporter vote (weighted by contribution) or admin-opened refunds; optional link to a confirmed Devnet DBC token launch. |

## Still required before Phase 6 / Gate S

1. Written legal advice on token launches, publishing information about named
   tokens, and any real-money milestone-gated funding; recorded decision to lift
   the no-token-sales / no-real-payments rule.
2. Jupiter confirmation of API key access, Devnet support and integrator earnings.
3. A passed Phase 3 pilot and business decision gate.

Selecting Jupiter Studio as the preferred provider does **not** satisfy any Gate S
condition and does not authorise implementation.
