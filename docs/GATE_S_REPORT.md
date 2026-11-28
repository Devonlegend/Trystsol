# Gate S Report — Launch Provider Approval

**Date:** 2026-11-28
**Status:** Investigation complete. **Gate S is NOT satisfied.**
**Decision requested:** none yet — this report records facts and blockers; it does
not authorise implementation.
**Scope:** Jupiter Studio (token launching) and Jupiter Swap (embedded trading),
assessed against §11 of the Master Product & Engineering Specification.

---

## 1. Executive summary

Jupiter Studio is a **real, documented, Beta REST API** for creating a token on a
Dynamic Bonding Curve (DBC) with configurable parameters, optional vesting, LP
locking and creator fees. Its flow is compatible with TrystSol's signing model: the
API returns an **unsigned** transaction, the founder signs it in their own wallet,
and the signed transaction is submitted back to Studio.

Two findings prevent Gate S approval:

1. **No documented Devnet or Testnet support.** Every official example targets
   Mainnet (`api.mainnet-beta.solana.com`). Jupiter's public documentation does not
   state a cluster for Studio or Swap, and a 2024 maintainer answer for the older
   Jupiter Swap SDK said Jupiter does not support devnet or testnet. TrystSol is
   currently restricted to Devnet, information-only operation (D4). A launch
   cannot be exercised under that boundary without either a Jupiter test
   environment or an explicit, legally reviewed Mainnet exception.
2. **No published third-party integrator or commercial terms** for using Studio as
   a launchpad behind another product. The API is Beta; API-key access, rate
   limits and fee behaviour are documented, but white-label rights, revenue share,
   content responsibility and support expectations are not.

The recommended provider remains **Jupiter Studio as first candidate**, but Gate S
should remain open until Jupiter confirms network support and commercial terms in
writing, and until legal advice is recorded.

---

## 2. Method and sources

All findings below come from official Jupiter documentation and public API
documentation, accessed **2026-11-28**. No authenticated Studio request was made
(no API key, and no Devnet endpoint is documented). No endpoint, parameter or
capability has been invented.

| Source | URL |
|---|---|
| Studio overview | https://developers.jup.ag/docs/studio |
| Studio create-token guide | https://developers.jup.ag/docs/studio/create-token |
| Studio claim-fee guide | https://developers.jup.ag/docs/studio/claim-fee |
| Studio API reference (OpenAPI) | https://developers.jup.ag/docs/api-reference/studio |
| Studio DBC create-tx reference | https://developers.jup.ag/docs/api-reference/studio/dbc-pool-create-tx |
| Swap API overview | https://developers.jup.ag/docs/swap |
| Jupiter docs index | https://developers.jup.ag/docs/llms.txt |
| Jupiter user docs — Studio | https://docs.jup.ag/user-docs/launch/studio |
| Jupiter user docs — graduation and fees | https://docs.jup.ag/user-docs/launch/studio/graduation-and-fees |
| Developer platform / keys | https://developers.jup.ag/docs/portal/setup |
| Rate limits | https://developers.jup.ag/docs/portal/rate-limits |

Weak, non-authoritative corroboration for the Devnet question: a 2024 GitHub issue
in a third-party SDK (https://github.com/0xTaoDev/jupiter-python-sdk/issues/11)
records a maintainer answer that Jupiter does not support devnet or testnet. This
predates Studio and is **not** treated as proof about Studio; it is only a reason
to require written confirmation rather than assume support.

---

## 3. Jupiter Studio — findings

### 3.1 Access, tiers and authentication

| Item | Documented value |
|---|---|
| Status | **Beta** |
| Main base URL | `https://api.jup.ag/studio/v1` |
| Free/lite base URL | `https://lite-api.jup.ag/studio/v1` |
| Authentication | `x-api-key` header for the main endpoint |
| Key issuance | Jupiter Developer Platform portal |
| Free usage limit | 100 requests per 5 minutes |
| Paid usage limit | 10 requests per 10 seconds (all tiers) |
| Permissions | API keys are scoped by product prefix; Studio is a selectable scope |
| SDK | No official Studio SDK is documented; integration is REST |
| Webhooks | None documented for Studio |

The API key must remain server-side. It must never be exposed to the browser.

### 3.2 Documented endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/studio/v1/dbc-pool/create-tx` | Build an unsigned DBC pool creation transaction, mint, presigned upload URLs and image URL |
| POST | `/studio/v1/dbc-pool/submit` | Submit the signed transaction (multipart) and optionally Studio-page content/header image |
| GET | `/studio/v1/dbc-pool/addresses/{mint}` | Resolve config key, DBC pool address and Meteora DAMM v2 pool address for a mint |
| POST | `/studio/v1/dbc/fee` | Query total and unclaimed LP fees for a pool address |
| POST | `/studio/v1/dbc/fee/create-tx` | Build an unsigned fee-claim transaction |

No endpoint is documented for: listing a creator's launches, retrieving launch
status by launch ID, webhooks, or cancelling a launch. Those must be derived
locally from the mint, config key and pool addresses.

### 3.3 Documented creation flow

1. `POST /dbc-pool/create-tx` with the curve parameters, fee configuration,
   anti-sniping flag, LP-lock flag, token name/symbol, image content type and the
   creator wallet.
2. Response contains:
   - `transaction`: base64-encoded **unsigned** transaction
   - `mint`: the generated token mint
   - `imagePresignedUrl`: `PUT` target for the token image
   - `metadataPresignedUrl`: `PUT` target for the off-chain metadata JSON
   - `imageUrl`: final image URL used in metadata
3. `PUT` the image, then `PUT` the metadata JSON (`name`, `symbol`, `description`,
   `image`, `website`, `twitter`, `telegram`).
4. The founder signs the transaction in their wallet.
5. `POST /dbc-pool/submit` as `multipart/form-data` with:
   - `transaction`: base64 signed transaction
   - `owner`: creator wallet public key
   - optional `content`: off-chain Studio-page description
   - optional `headerImage`: off-chain Studio-page header image

**Critical behavioural constraint:** the signed transaction must be submitted
through `/dbc-pool/submit`. If it is submitted directly to the network, Jupiter
does not record it as a Studio token and it gets no Studio token page. TrystSol
must therefore treat Studio submit as part of the launch lifecycle, not an optional
convenience.

### 3.4 Documented DBC configuration capabilities

| Capability | Documented |
|---|---|
| Quote mint | USDC, SOL or JUP |
| Initial market cap | yes, in quote-token units |
| Migration/graduation market cap | yes, in quote-token units |
| Quote decimals | 6 or 9 |
| Total supply | fixed at 1,000,000,000; not configurable |
| Locked vesting | 0-80% of supply; cliff, number of periods and duration from a fixed enum |
| Anti-sniping | boolean; starts at 99% and decays |
| Transaction fee | `feeBps` 100 or 200 (1% or 2%), optional fee schedule |
| LP lock | boolean; when enabled 50% of graduated LP unlocks after one year |
| Creator allocation | up to 80% of supply, subject to vesting |
| Graduation venue | Meteora DAMM v2 |
| Minimum raise to graduate | 15,000 USDC (or equivalent), per user docs |
| Token page content | off-chain content and header image, optional |

Not documented: arbitrary supply, arbitrary fee values outside the enum, multiple
concurrent pools per mint, token metadata mutation after creation, or launch
cancellation.

### 3.5 Creator fees

Per Jupiter user documentation:

- Studio creators receive **50% of the transaction fee** charged on buys and sells,
  before and after graduation.
- The transaction fee is 1% or 2%, selected at launch.
- Anti-sniper fees, when enabled, are shared on the same basis.
- Fee lookup and claim are exposed through `/dbc/fee` and `/dbc/fee/create-tx`.
- Creator earnings depend on volume; there is no guarantee of graduation or fees.

TrystSol must never present creator-fee estimates as guaranteed income.

### 3.6 Network support — the critical finding

| Question | Finding |
|---|---|
| Is a Devnet endpoint documented for Studio? | **No** |
| Is a Testnet endpoint documented? | **No** |
| Do official examples target Mainnet? | **Yes** — the claim-fee example uses `https://api.mainnet-beta.solana.com` |
| Does the OpenAPI schema declare a cluster? | **No** — only an HTTPS base URL |
| Is there a documented sandbox? | **No** |
| Can a launch be simulated without creating a real token? | Not documented |

This is **unconfirmed**, not disproven. It must be resolved by written confirmation
from Jupiter. Under the current D4 boundary (Devnet, information-only, no token
sales), a real Studio launch is out of scope.

### 3.7 Commercial and integrator requirements

Documented:

- API key required for the main endpoint; free/lite tier exists.
- Paid plans exist for higher rate limits.
- Keys can be permission-scoped to Studio.
- The API is Beta.

Not documented:

- Whether a third-party platform may embed Studio as its launch provider.
- Revenue share between a launchpad and Jupiter/creator.
- White-label or co-branding terms.
- Responsibility for token content, metadata and moderation.
- Support/SLA commitments for Beta.
- Data-processing or user-data terms for creator content.

These are Gate S blockers, not engineering details.

---

## 4. Jupiter Swap — findings (separate integration)

Swap is **not** the same product as Studio and must remain a separate service.

| Item | Documented value |
|---|---|
| Current API | **Swap API V2** at `https://api.jup.ag/swap/v2` |
| Managed path | `GET /order` then `POST /execute` |
| Custom path | `GET /build` then own RPC or `POST` to `https://tx.jup.ag` |
| Quote without transaction | `GET /order` without `taker` |
| Transaction with transaction | `GET /order` with `taker`; response includes `requestId` |
| Signing | Client-side; the user signs the returned transaction |
| Execution | `POST /execute` with `signedTransaction` and `requestId` |
| Rate limits | keyless 0.5 RPS; Free 1 RPS; paid tiers higher; `/execute` has a separate bucket |
| Platform fee | 0-50 bps depending on pair/token age, shown in `feeBps`/`feeMint` |
| Integrator fee | referral on `/order`, or platform fee on `/build` |
| Routers | Metis, JupiterZ, Dflow, OKX (Meta-Aggregator); Metis only on `/build` |
| Network | Mainnet; no Devnet/Testnet documented |

Consequences for TrystSol:

- The specification's assumed `/quote` + `/swap` flow is obsolete. Any trading
  client must target V2 `/order` + `/execute` (or `/build`).
- Managed execution sends the signed transaction to Jupiter; the user must still
  review and sign. TrystSol must not sign.
- `/execute` is only for `/order` transactions; `/build` transactions must be
  landed through an RPC or `/submit`.
- Without Devnet support, embedded trading cannot be functionally tested within
  the current boundary. A quote-only, execution-disabled prototype is possible,
  but it is not "trading" and must be labelled as such.
- Bonding-curve tokens may not be routable before graduation. The UI must read the
  actual route/venue rather than assume tradability.

---

## 5. Capability matrix

| Specification question | Finding | Confidence |
|---|---|---|
| 1. API access | REST API, Beta, API key via Developer Platform, lite tier without key | Documented |
| 2. API key requirements | `x-api-key`; scoped permissions; rate-limited | Documented |
| 3. Supported launch operations | create-tx, submit, pool addresses, fee query, fee claim | Documented |
| 4. Devnet availability | **Not documented** | Unconfirmed — blocker |
| 5. Signing/submission flow | Server builds, founder signs, signed tx submitted to Studio | Documented |
| 6. DBC configuration | quote mint, market caps, vesting, anti-snipe, fee, LP lock | Documented |
| 7. Creator fee | 50% of 1%/2% fee; claim endpoints | Documented |
| 8. Commercial/integrator terms | **Not published** | Blocker |
| 9. API limitations | Beta, fixed supply, enum-bound params, no status/list endpoint, submit mandatory for Studio page | Documented |
| 10. Security responsibilities | Client signing, transaction validation, key custody, upload validation | Derived from documented flow |
| 11. Desired UX achievable | Creation flow yes; status/pool info partial; Devnet no | Partly confirmed |

---

## 6. Implications for the LaunchProvider adapter

The specification's illustrative adapter is too simple for Studio's real flow.
Studio launch is a **multi-step state machine**, not a single
`create_launch(config) -> launch_id` call:

1. build transaction + mint + upload URLs
2. upload image and metadata
3. founder signs
4. submit signed transaction to Studio
5. confirm on-chain and persist mint/configKey/pool addresses
6. optionally query pool addresses and fees

Recommended capability declaration (to be implemented only after Gate S):

- `create_launch_intent` — build and return the unsigned payload, mint and upload
  targets.
- `finalize_launch` — accept the signed transaction and submit it to the provider.
- `get_launch` — resolve locally stored mint/configKey; optionally enrich with the
  addresses endpoint.
- `get_launch_status` — **derived** from on-chain state, not a provider endpoint.
- `get_pool_info` — provider addresses endpoint plus on-chain reads.
- `get_supported_capabilities` — static, explicit declaration.

Do not assume a launch ID exists. Do not assume status or cancellation endpoints
exist. Do not build a Meteora DBC operating system.

---

## 7. Security responsibilities

### Signing and custody

- TrystSol never holds a founder's private key or seed phrase.
- The server never signs a launch or swap transaction.
- The founder signs in their own wallet after reviewing the transaction.
- The API key is server-side only and rotatable.

### Transaction validation before signing

The client must display, and the server should independent-check where possible:

- fee payer and creator wallet
- mint address
- program IDs invoked and their ownership
- fees and platform/referral fee fields
- token name/symbol/image URL
- absence of unexpected instructions or authority changes

Program IDs must be derived from the returned transaction and checked against a
reviewed allowlist before release. This report does **not** publish program IDs
that the official documentation does not state.

### Upload handling

- The presigned URLs come from Jupiter, not from user input. Still enforce HTTPS,
  expected host, single use, content-type allowlist, size limit and timeout.
- Treat image and metadata content as untrusted.
- Do not let user-supplied metadata drive server-side fetches without SSRF
  protection.

### Submission and reconciliation

- Persist the exact request/response hashes for audit.
- Make submit idempotent; handle documented `403` (not authorised for pool) and
  `404` (proxy account not found).
- Verify the resulting mint and signature on-chain independently; do not trust the
  provider response alone.

### Trading

- Display quote, route, fees, price impact and slippage before signing.
- Never silently re-quote or change the transaction after review.
- Treat Jupiter data as Jupiter's data, not a TrystSol verdict.
- Never enable real-money trading under the current boundary.

---

## 8. Commercial and legal position

Current standing constraints remain in force:

- Devnet/staging only.
- Information-only; no real-money fundraising or public token sales.
- No custody, escrow or release of funds.
- No production token launch.
- No production trading.
- No Mainnet deployment.

Before any pilot involving named projects or token launches, the product owner must
obtain jurisdiction-specific legal advice covering publication of project and
reviewer information, token-launch activity, privacy and liability.

Gate S cannot be closed by engineering alone.

---

## 9. Recommendation

1. **Retain Jupiter Studio as the first candidate** behind the `LaunchProvider`
   adapter. Its documented flow fits the "founder signs, platform never custodies"
   model.
2. **Do not implement the Launch Engine.** Gate S is not satisfied.
3. **Do not build an independent Meteora DBC system.** That remains out of scope.
4. **Ask Jupiter in writing** for:
   - Devnet or Testnet support for Studio and Swap, now or on a roadmap;
   - API-key access and Beta terms;
   - whether a third-party launchpad may embed Studio, and on what commercial
     terms;
   - content-moderation and liability expectations;
   - whether a sandbox exists for integration testing.
5. **Keep Swap separate.** Record Swap API V2 as the target for a future trading
   client; do not conflate it with Studio.
6. **If no test environment exists**, revisit D2: either defer launches until a
   controlled Mainnet pilot is explicitly approved with legal advice, or evaluate
   an alternative provider. Do not silently relax D4.

---

## 10. Gate S verdict

**NOT SATISFIED.**

Outstanding blockers:

| # | Blocker | Type |
|---|---|---|
| 1 | No documented Devnet/Testnet support for Studio | Technical / provider |
| 2 | No documented Devnet/Testnet support for Swap | Technical / provider |
| 3 | No published third-party integrator/commercial terms | Commercial |
| 4 | API key and Beta access not confirmed for TrystSol | Access |
| 5 | Legal advice on token launches not recorded | Legal |
| 6 | No approved controlled-Mainnet test plan | Product / legal |
| 7 | No automated launch/trading tests can run in the current boundary | Engineering consequence |

Until these are resolved, the correct state is:

- `launch_engine` not implemented;
- `trading` not implemented;
- no Studio API calls;
- no swap execution;
- frontend Trade tab disabled and explicitly labelled.

---

## 11. What this report deliberately does not do

- It does not invent endpoints, status fields or Devnet URLs.
- It does not claim Studio supports Devnet.
- It does not claim a commercial relationship with Jupiter.
- It does not authorise a Mainnet launch, token sale or real-money trade.
- It does not publish program IDs that the official documentation does not state.
- It does not implement any Gate S-dependent code.
