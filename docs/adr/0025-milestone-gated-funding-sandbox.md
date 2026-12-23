# ADR-0025: Milestone-gated funding sandbox (Devnet only)

- **Status:** Accepted (2026-12-21), amended (2026-12-21)
- **Date:** 2026-12-21

## Context

D1 recorded "evidence only, never holds, releases or custodies money" and D4
recorded "Devnet, information-only, no payments". The product now adds an
everyday-user loop: builders publish a campaign tied to roadmap milestones and
supporters pledge funds that unlock tranche by tranche as independent reviewers
verify the work.

Doing this with real money would bring securities/crowdfunding, money-transmission
and custody questions into scope before legal advice exists. The mechanics can
still be built and demonstrated with valueless Devnet SOL, clearly labelled as a
test-mode sandbox.

## Decision

1. **Amend D1 (money flow).** TrystSol never holds, releases or custodies
   *real-value* funds. On Devnet, an on-chain sandbox vault may hold valueless
   Devnet SOL to demonstrate milestone-gated funding. Any future real-money path
   must be non-custodial (on-chain escrow program or licensed partner) and needs
   written legal advice plus a new recorded decision.
2. **Amend D4 (legal/payment basis).** The Devnet sandbox is allowed with test
   funds only, labelled `test-mode`, `noindex` staging posture retained, and no
   real payments, token sales or public fundraising. All existing Gate S and
   Phase 6 blockers remain unchanged.
3. **Campaign model (amended).** Devnet SOL only, **keep-what-you-raise**, 2%
   platform fee on released tranches. A campaign has 1-5 ordered tranches, each tied
   to an on-chain milestone; tranche amounts must sum to the goal, which acts as the
   contribution cap and budget target. Contributions are only accepted while the
   campaign is Active, before the deadline, and cannot exceed the goal. Missing the
   goal by the deadline does not block releases or trigger refunds.
4. **Release rule (amended: reviewer multisig).** An assigned reviewer of the
   tranche's Verified milestone calls `approve_release` (one PDA per campaign /
   milestone / reviewer). Once `milestone.required_approvals` reviewers have approved
   on-chain, `release_tranche` executes if the campaign is Active, the tranche is
   unreleased, the milestone is `Verified` with `round >= 1` and
   `approvals >= required_approvals`, and the tranche has enough release approvals.
   Keep-what-you-raise scaling: the released amount is
   `vault_balance * tranche_amount / remaining_unreleased_budget` (the last tranche
   sweeps the vault). The program transfers 2% (`PLATFORM_FEE_BPS = 200`) to the
   fee recipient (registry admin snapshotted at campaign creation) and the rest to
   the founder.
5. **Rejected-milestone path (amended: combined).** A `Rejected` milestone does not
   auto-refund and does not block the existing resubmission flow. Instead:
   - the founder can resubmit/review the milestone as before (funds stay in the
     vault while the campaign is Active);
   - supporters can call `vote_refund` (weighted by contribution); a strict
     majority of contributed weight opens refunds for the remaining vault;
   - the registry admin can call `admin_open_refunds` to open refunds directly.
   Refunds are pro-rata over the remaining vault (`total_raised - total_released`)
   and each contribution can be claimed once. No deadline-based refund path exists
   under keep-what-you-raise.
6. **Implementation lives in the existing `project_registry` program.** A separate
   escrow program was considered, but keeping the funding instructions in the
   registry program lets release validate `Account<Milestone>` directly without
   cross-program Borsh parsing, keeps one upgrade authority/IDL, and reuses the
   existing client transaction builder. Existing accounts, instructions and PDA
   seeds are unchanged; new seeds are `campaign`, `contribution` and `vault`.
7. **Off-chain ledger and signing boundary.** A new Django app `apps.funding`
   records campaigns, tranches and contributions and prepares unsigned
   instructions through the existing signed-intent flow. The browser builds and
   signs with the user's wallet; the server never signs and confirms intents only
   after verifying the transaction on RPC. Campaigns are separate from token
   launches (the Meteora DBC Devnet adapter is unchanged).
8. **Optional token launch link.** A campaign may optionally reference a confirmed
   Devnet launch from the Meteora DBC adapter on the same project. Linking is a
   reference only; it does not mint a token or change the launch flow.
9. **Gate S is unaffected.** This does not make Jupiter Studio Devnet-capable,
   does not authorise Mainnet or trading, and does not satisfy Gate S.

## Consequences

- Builders and everyday supporters can exercise the full proof -> fund -> verify
  -> release/refund loop on Devnet with test SOL.
- `DECISIONS.md` records amended D1/D4 and new D6 (funding mechanics).
- Real-money, public fundraising or Mainnet use remains blocked on legal advice,
  audit, multisig and an explicit decision.
- Program upgrade on Devnet has 24 instructions total; LiteSVM tests cover
  keep-what-you-raise release with reviewer approvals and the 2% fee, supporter
  vote refunds and admin-opened refunds.
