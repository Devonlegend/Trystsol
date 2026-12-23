# API Specification: Phase 0

Base URL: `http://127.0.0.1:8000`. JSON in/out. Bearer access tokens. Errors use:

```json
{"error": {"code": "string", "message": "human readable", "details": {}}}
```

OpenAPI schema: `GET /api/schema/` (drf-spectacular).

## Authentication

| Method | Path | Auth | Notes |
|---|---|---|---|
| POST | `/api/auth/nonce/` | public, 20/min/IP | returns SIWS input: domain, uri, version, chainId, statement, nonce, issuedAt, expirationTime |
| POST | `/api/auth/verify/` | public, 20/min/IP | `{message, signature}`; verifies Ed25519 + fields, consumes nonce, returns access/refresh and sets the httpOnly refresh cookie |
| POST | `/api/auth/refresh/` | public, 20/min/IP | rotates and detects reuse; reads the refresh cookie (JSON body still supported for API clients) |
| POST | `/api/auth/logout/` | public | revokes the token family from the cookie or JSON body and clears the cookie |
| GET | `/api/auth/me/` | bearer | user, role, wallets |
| PATCH | `/api/auth/me/` | bearer | display_name |
| POST | `/api/auth/me/role/<user_id>/` | admin | set role |

## Projects

| Method | Path | Auth | Notes |
|---|---|---|---|
| GET | `/api/projects/` | public | approved projects only, alphabetical, no ranking |
| POST | `/api/projects/` | founder/admin | create draft |
| GET | `/api/projects/<slug>/` | public; owner/admin for unapproved | public payload with milestones, submissions, reviews, notices |
| POST | `/api/projects/<id>/submit/` | founder owner | draft/rejected → submitted |
| POST | `/api/projects/<id>/decision/` | admin | `{decision: approve|reject, notes}`; approval returns a `project.register` intent. After it confirms, the API creates a `project.accept_authority` intent for the founder. |
| GET | `/api/criteria/` | bearer | active, admin-published criteria templates |
| POST | `/api/admin/criteria/` | admin | `{version, criteria_hash, criteria_uri}` or `{version, criteria_uri, spec}`; a structured `spec` derives the canonical `criteria_hash`; returns a `criteria.publish` intent |
| GET | `/api/admin/projects/` | admin | optional `?status=` |
| GET | `/api/founders/projects/` | bearer | own projects with milestone summaries |
| GET | `/api/projects/<id>/manage/` | owner/admin | includes drafts and chain state |
| GET/PUT | `/api/founders/me/` | bearer | founder profile |

## Token launches (Devnet pilot)

The server builds unsigned launch transactions; the founder signs. Gate S is
unchanged and mainnet is out of scope. See `docs/LAUNCH_ADAPTER.md`.

| Method | Path | Auth | Notes |
|---|---|---|---|
| GET/POST | `/api/projects/<id>/launches/` | founder owner (GET also admin) | create `{name, symbol, description?, uri?, base_mint?, config_address?}`; `base_mint` is the client-generated mint public key; when `uri` is omitted the API generates `/api/launches/<id>/metadata.json` as the metadata URI |
| GET | `/api/launches/<id>/metadata.json` | public | generated token metadata JSON (`name`, `symbol`, `description`, `external_url?`, `properties`) from the launch fields |
| GET | `/api/launches/<id>/` | founder owner/admin | launch status and unsigned transaction |
| POST | `/api/launches/<id>/build/` | founder owner | builds an unsigned Meteora DBC pool transaction; returns `unsigned_transaction`, `blockhash`, `required_signers`, `base_mint`, `config_address`, `pool_address` |
| POST | `/api/launches/<id>/submit/` | founder owner | `{signed_transactions: [base64]}`; sends and confirms |
| GET | `/api/launches/<id>/status/` | founder owner/admin | reads pool state and marks a found pool `confirmed` |

On confirmation the API sets `project.devnet_token_mint` (the latest confirmed
launch mint). The project manage/public payload includes `devnet_token_mint` and
`devnet_launch`. The existing `token_mint` field remains Mainnet-only.

## Milestones

| Method | Path | Auth | Notes |
|---|---|---|---|
| POST | `/api/projects/<id>/roadmaps/` | founder owner | `{title, description, order}`; off-chain roadmap |
| PATCH | `/api/roadmaps/<id>/` | founder owner | update title/description/order |
| POST | `/api/projects/<id>/milestones/` | founder whose authority was accepted | `{title, description, deadline, required_approvals>=2, criteria_id}`; returns `milestone.create` intent. Criteria come from the admin-published template. |
| POST | `/api/milestones/<id>/assign/` | admin | `{reviewer_ids, required_approvals}` with `2 <= R <= N`; returns `milestone.assign` intent |
| POST | `/api/evidence/milestones/<id>/upload/` | founder owner | multipart `{file, evidence_type?}`; max 25 MiB; content is sniffed (PDF, raster image, MP4/WebM/MOV, text, JSON, ZIP); returns `upload` with `id`, `uri`, `sha256`, `content_type`, `size_bytes` and `evidence_type` |
| GET | `/api/evidence/u/<upload_id>/` | public after attachment; uploader/admin while staged | serves the stored file with `nosniff` and a sandbox CSP; staged uploads are private |
| POST | `/api/milestones/<id>/submit/` | founder owner | `{evidence: [{kind, evidence_type?, uri, sha256, content_type?, size_bytes?}]}` or `{kind:"file", upload_id}` (1-10 items); `evidence_type` defaults from `kind`; the first item is written on-chain; criteria cannot be supplied; returns `milestone.submit` intent |
| POST | `/api/milestones/<id>/expire/` | admin | expires a stuck Submitted/UnderReview round; returns `milestone.expire` intent |
| POST | `/api/reviews/<id>/disputes/` | authenticated | `{reason}` (min 20 chars); one open dispute per user per verdict |
| POST | `/api/disputes/<id>/resolve/` | admin | `{status: upheld|rejected, resolution}` |

## Reviews

| Method | Path | Auth | Notes |
|---|---|---|---|
| GET | `/api/admin/reviewers/` | admin | registry, including on-chain status |
| POST | `/api/admin/reviewers/` | admin | `{wallet_address, is_automated?}`; user must have signed in; returns `reviewer.add` intent |
| POST | `/api/admin/reviewers/<id>/deactivate/` | admin | returns `reviewer.deactivate` intent |
| POST | `/api/milestones/<id>/conflict-declaration/` | assigned reviewer | `{has_conflict, details?}`; append-only, one per reviewer per round; `details` required when `has_conflict=true` |
| POST | `/api/milestones/<id>/review/` | reviewer | `{decision: verify|reject, comment}`; requires a conflict declaration for the current round; a declared conflict blocks the verdict; returns `milestone.verdict` intent |
| GET | `/api/reviewer/assignments/` | reviewer | assigned milestones with `conflict_declaration` and `conflict_declaration_required` |

A verdict cannot be prepared until the reviewer has declared, for the current
round, that no conflict exists. The declaration is recorded append-only and is
linked to the resulting `Review` when the transaction confirms.

## Proof Engine

| Method | Path | Auth | Notes |
|---|---|---|---|
| GET | `/api/milestones/<id>/validation/` | admin, project founder, assigned reviewer | append-only validation report for every round; each evidence item has `status`, `validator`, `checks`, `source`, `source_url` and timestamps |
| POST | `/api/milestones/<id>/validation/` | admin or assigned reviewer | queues a fresh run for every round and returns `202`; the report is refreshable |
| GET | `/api/milestones/<id>/criteria-evaluation/` | admin, project founder, assigned reviewer | shadow structured-criteria evaluation per round, with per-predicate observations and a machine-versus-human comparison |
| POST | `/api/milestones/<id>/criteria-evaluation/` | admin or assigned reviewer | queues a fresh shadow evaluation for every round and returns `202`; it does not change the milestone outcome |
| GET | `/api/milestones/<id>/automation/` | admin or project founder | current automation mode and available modes |
| POST | `/api/milestones/<id>/automation/` | admin | `{mode: human|shadow|auto}`; only `auto` permits automated attestors to prepare verdicts |

Validation runs automatically after a submission is confirmed on-chain unless
`PROOF_ENGINE_AUTO_VALIDATE=false`. Statuses are `passed`, `failed`,
`inconclusive`, `error`, `skipped` and `pending` (no run yet). These are objective
observations, not TrystSol verdicts, and they never change the milestone outcome.
See `docs/EVIDENCE_VALIDATION.md`.

## Decision pages and integrations

| Method | Path | Auth | Notes |
|---|---|---|---|
| GET | `/api/decision/projects/<slug>/` | public | reviewed claims + automated sections; every fact has source, source URL, fetched at and caveat |
| GET | `/api/decision/tokens/<mint>/` | public | automated Jupiter + Mainnet mint facts only; no reviewed claims |
| GET | `/api/passport/<user_id>/` | public | Builder Passport from verified milestones with R>=2; includes `github_repos` and per-entry `github` proofs; no score |
| PATCH | `/api/projects/<id>/token/` | founder/admin | set/clear the Mainnet token mint |
| PATCH | `/api/projects/<id>/treasury/` | founder/admin | declare a Devnet/Mainnet treasury wallet |
| PATCH | `/api/projects/<id>/deployment/` | founder/admin | declare the public deployment URL monitored by Project Pulse |
| GET | `/api/projects/<slug>/pulse/` | public | latest observation per metric type with source, time, status and caveats; overall status is `pending`, `missing`, `partial` or `observed` |
| POST | `/api/projects/<slug>/pulse/` | admin | queue a fresh pulse collection for one project |
| GET | `/api/treasury/<slug>/` | public | declared wallet SOL balance + recent transactions, source/time/caveats; no custody or valuation |
| POST/GET | `/api/preflight/` | public | Launch pre-flight: `{chain: devnet|mainnet, mint?, wallet?, transaction?, project?}` (default devnet); returns sourced checks with `no_issue_observed`/`attention`/`unknown`/`not_applicable` and declared wallet labels; no score, no signing |
| GET/POST | `/api/preflight/projects/<id>/wallet-labels/` | founder/admin | published labels and proposals; POST creates a pending label proposal |
| POST | `/api/preflight/proposals/<id>/decision/` | admin | `{decision: approve|reject, note?}`; approval creates an append-only `WalletLabel` |
| GET/POST | `/api/preflight/projects/<id>/tokenomics/` | founder/admin | approved plan and pending plans; POST submits buckets, vesting and total supply for review |
| POST | `/api/preflight/tokenomics/<id>/decision/` | admin | `{decision: approve|reject, note?}`; approval makes the plan active and supersedes the previous one |
| GET | `/api/preflight/admin/wallet-label-proposals/` | admin | moderation queue across projects; optional `?status=pending|approved|rejected|all` (default pending) |
| GET | `/api/preflight/admin/tokenomics-plans/` | admin | moderation queue across projects; optional `?status=pending|approved|rejected|all` (default pending) |
| POST | `/api/integrations/github/challenge/` | founder/admin | `{project_id, repo_url}`; returns the proof message and `.trystsol/proof.json` instructions |
| POST | `/api/integrations/github/verify/` | founder/admin | `{challenge_id}`; fetches the committed proof file and verifies it |
| GET | `/api/integrations/github/<project_id>/` | founder/admin | linked repo status |

Automated facts are not TrystSol verdicts. Jupiter values are Jupiter's Mainnet
data; no ranking or discovery feed is provided.

## Chain

| Method | Path | Auth | Notes |
|---|---|---|---|
| POST | `/api/chain/intents/<id>/confirm/` | bearer matching intent signer | `{signature}`; fetches the transaction from RPC, checks success/program/signer/PDA, writes `chain_*`, applies the DB transition |
| GET | `/api/chain/intents/pending/` | bearer | recover un-signed, unexpired intents; optional `object_type`, `object_id` |
| POST | `/api/chain/indexer/ingest/` | `x-indexer-secret` | account snapshots; idempotent on `(signature, instruction_index)`; advances cursor |
| GET | `/api/chain/indexer/state/?name=` | `x-indexer-secret` | cursor |

## Operations

| Method | Path | Auth |
|---|---|---|
| GET | `/api/health/` | public |
| GET | `/api/schema/` | public |

The public project payload includes `progress` (`verified`, `total`, `percentage`,
`basis`), `roadmaps`, milestone `roadmap`, per-submission `evidence` items (each with
`kind` and `evidence_type`), each review's `conflict_declaration` summary, and
`disputes` on each review. `percentage` is verified published milestones divided by
published milestones; drafts and `R < 2` milestones are excluded. Conflict details
are not published; the public record shows only that a declaration was made and
whether a conflict was declared.

## Publication rule

The API requires `required_approvals >= 2` for assignment and public output omits
milestones with `R < 2`. The program itself validates `1 <= R <= N`; `R = 1` is
internal/dev only and is never published as a TrystSol verdict.

## Phase 2 governance instructions

`propose_registry_admin`, `accept_registry_admin`, `update_project_metadata`,
`propose_authority_transfer` and `update_project_status` are implemented and tested
in the Anchor program but are **not yet exposed by the API**. API/UI wiring is
Phase 3 work. The Phase 2 program upgrade is deployed on Devnet.

## Intent payload shape

```json
{
  "id": "uuid",
  "intent": "project.register",
  "object_type": "project",
  "object_id": "uuid",
  "payload": {
    "instruction": "register_project",
    "program_id": "7UUN…",
    "signer": "wallet",
    "account": "pda",
    "args": {"project_id_hex": "…", "metadata_hash_hex": "…", "metadata_uri": "…", "founder": "wallet"},
    "accounts": {"admin": "…", "registry": "…", "project": "…", "system_program": "111…"}
  },
  "expires_at": "ISO-8601"
}
```

The client maps `instruction`/`args`/`accounts` to the Anchor program. The server
never signs.


## Funding sandbox (Devnet, test SOL only; see ADR-0025)

- `GET /api/projects/<slug>/campaigns/`: public list of active/refunding/completed
  campaigns for an approved project (includes `my_contribution` when signed in).
- `POST /api/projects/<uuid:project_id>/campaigns/`: founder creates a campaign
  (`title`, `description`, `goal_lamports`, `deadline`, `tranches` of
  `{milestone_id, amount_lamports}`, optional `launch_id` for a confirmed Devnet
  launch); returns `campaign` and a `create_campaign` signed intent.
- `GET /api/funding/campaigns/<uuid:campaign_id>/`: public campaign detail with
  tranche milestones, goal progress, fee/release totals, refund votes/pool, linked
  launch and `my_contribution`.
- `POST /api/funding/campaigns/<uuid:campaign_id>/contribute/`:
  `{amount_lamports}`; returns a `contribute` intent signed by the supporter wallet.
- `POST /api/funding/campaigns/<uuid:campaign_id>/tranches/<int>/approve/`:
  assigned active reviewer prepares an `approve_release` intent (M-of-N reviewer
  multisig for the tranche).
- `POST /api/funding/campaigns/<uuid:campaign_id>/tranches/<int>/release/`:
  founder/admin prepares `release_tranche` once the milestone is Verified and the
  tranche has enough reviewer release approvals; releases pro-rata from the vault
  with a 2% fee.
- `POST /api/funding/campaigns/<uuid:campaign_id>/tranches/<int>/vote-refund/`:
  supporter prepares a contribution-weighted `vote_refund` intent while the
  milestone is Rejected; a strict majority opens refunds.
- `POST /api/funding/campaigns/<uuid:campaign_id>/tranches/<int>/admin-open-refunds/`:
  admin prepares `admin_open_refunds` to open refunds on a Rejected milestone.
- `POST /api/funding/campaigns/<uuid:campaign_id>/refund/`: contributor prepares
  a `refund` intent while the campaign is in refund mode.

All mutation endpoints return `{intent}` in the shared signed-intent shape and are
confirmed through `POST /api/chain/intents/<id>/confirm/`.
