# TrystSol

Proof, then funding. Proof-of-build for projects launching on Solana: wallet
sign-in, independent milestone review, on-chain records on Devnet, and a public
page that shows each claim with its source and timestamp. On Devnet, a test-mode
sandbox lets everyday supporters pledge valueless test SOL into an on-chain vault;
tranches unlock only after reviewers verify the linked milestone (ADR-0025).

**Status:** Phases 0-5 are complete and demonstrated on Devnet, plus the Devnet
milestone-gated funding sandbox (Phase 5.9). Reviewer conflict declarations, the
deterministic Proof Engine v1, pre-flight and the Meteora DBC launch adapter are
implemented; CI is green. Gate S (Jupiter launch provider) remains open and
mainnet/real-money funding are out of scope. See `DEVELOPMENT_STATUS.md`,
`docs/GATE_S_REPORT.md` and `docs/adr/0025-milestone-gated-funding-sandbox.md`.

Information only. Not investment advice. No scores, rankings or safety ratings.
The funding sandbox handles valueless Devnet test SOL only; no real funds.

## Repository layout

```
apps/web/                     Next.js 16, React 19, Wallet Adapter, Anchor client
apps/api/                     Django 6.1, DRF, Postgres, Redis, Celery
apps/indexer/                 Node 22 worker, explicit Borsh reader, cursor + backfill
programs/project_registry/    Anchor 1.2.2 program and LiteSVM tests
packages/ui/                  Reserved for shared UI (Phase 5)
docs/                         Architecture, schema, API, security, ADRs, reports
scripts/dev-services.sh       Userspace Postgres + Redis fallback (no sudo)
```

## Local setup

Versions are pinned in `docs/adr/0005-toolchain-versions.md` and lockfiles.
The short version: Node 22, Python 3.14, Rust 1.89, Solana CLI 4.1.2, Anchor
1.2.2, PostgreSQL 17, Redis 8.

### Standard path: Docker Compose

```bash
cp .env.example .env
# set SERVER_RPC_URL to a private Devnet RPC (Helius/QuickNode) if you have one
docker compose up --build
```

- Web: `http://localhost:3000`
- API: `http://localhost:8000` (health at `/api/health/`)
- Postgres: `localhost:5434` mapped to container `5432` (host `5432` is reserved here
  for the system PostgreSQL; adjust the compose port if yours is free), Redis:
  `localhost:6379`
- Migrations and `collectstatic` run once in the `migrate` service.
- API, Celery worker, beat, web and indexer run as separate services.

The browser uses `NEXT_PUBLIC_SOLANA_RPC_URL` (public Devnet). The API and indexer
use `SERVER_RPC_URL` (private credential, never exposed to the browser).

### Host-only fallback (no Docker)

```bash
./scripts/dev-services.sh start      # PostgreSQL 5433, Redis 6380
cp .env.example .env                 # keep DATABASE_URL 5433 and REDIS_URL 6380
```

Then run the API, web and indexer from their directories:

```bash
cd apps/api && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate && .venv/bin/python manage.py runserver 127.0.0.1:8000

cd apps/web && npm install && cp .env.example .env.local && npm run dev
cd apps/indexer && npm install && cp .env.example .env && npm run dev
```

### Production settings

Set `DJANGO_ENV=production`. The API refuses to start with a default/short secret,
empty or wildcard `ALLOWED_HOSTS`, empty CORS, http origins, or a localhost SIWS
domain. It enables HSTS and secure cookies. See `docs/SECURITY.md`.

## Decision pages

- `/explore` is the public, no-wallet browse page for approved project records,
  with search and direct pre-flight links.
- `/projects/<slug>` shows reviewed claims plus automated facts.
- `/tokens/<mint>` shows automated Jupiter and Mainnet mint facts only.
- Mainnet token pages, project pages, Explore cards and pre-flight reports link out
  to Jupiter, DexScreener, Birdeye, Solscan, GeckoTerminal and Solana Explorer.
  TrystSol does not execute trades or custody tokens; Devnet tokens link to
  explorers and pre-flight instead of trading venues.
- `/builders/<user-id>` shows the Builder Passport (verified milestones only, no score).
- A project page may also show a declared treasury wallet: SOL balance and recent
  transactions with source/time/caveats. It is read-only and not ownership-proven.

Configure `JUPITER_API_KEY`, `GITHUB_TOKEN` and `MAINNET_RPC_URL` for production
limits and reliability. Keys are server-side only.

## Milestone-gated funding sandbox (Devnet only)

Keep-what-you-raise campaigns with 1-5 tranches tied to on-chain milestones, a 2%
platform fee on released tranches, and reviewer-multisig release approvals (ADR-0025):

- `/dashboard/campaigns`: founder creates a campaign (project, goal, deadline,
  milestones + tranche amounts, optional confirmed Devnet token launch link) and signs
  `create_campaign`.
- `/projects/<slug>`: public funding panel: goal progress, tranche table, test-mode
  banner, contribute (signs `contribute`), reviewer `approve_release` (M-of-N),
  founder/admin release once approvals are met (pro-rata from the vault, 2% fee),
  supporter `vote_refund` or admin-open refunds on Rejected milestones, claim refund.
- API: `GET /api/projects/<slug>/campaigns/`, `POST /api/projects/<id>/campaigns/`,
  `GET /api/funding/campaigns/<id>/`,
  `POST /api/funding/campaigns/<id>/contribute/`,
  `POST /api/funding/campaigns/<id>/tranches/<index>/approve/`,
  `POST /api/funding/campaigns/<id>/tranches/<index>/release/`,
  `POST /api/funding/campaigns/<id>/tranches/<index>/vote-refund/`,
  `POST /api/funding/campaigns/<id>/tranches/<index>/admin-open-refunds/`,
  `POST /api/funding/campaigns/<id>/refund/`. All mutations return signed intents
  confirmed through `/api/chain/intents/<id>/confirm/`.
- On-chain instructions live in `project_registry` (Devnet upgrade, 24
  instructions total): `create_campaign`, `contribute`, `approve_release`,
  `release_tranche`, `vote_refund`, `admin_open_refunds`, `refund`. Release requires
  the milestone to be `Verified` on-chain plus `required_approvals` reviewer release
  approvals; rejected milestones can be resubmitted, refund-voted by supporters, or
  opened for refunds by the admin.
- Devnet test SOL only; 2% sandbox fee; no real-value custody. Real-money or public
  fundraising remains blocked on legal advice and an explicit decision (D4).

## Proof Engine

Submissions are checked deterministically after on-chain confirmation:

- GitHub repository/commit/PR/release/Actions checks
- Solana transaction and program-account checks via server-side RPC
- PDF/document hash, metadata and text extraction
- deployment/API reachability and content-type checks
- strict SSRF guard for user-supplied URLs

Founders can also upload evidence files directly from the milestone form (PDF,
image, video, text, JSON or ZIP, max 25 MiB). The server sniffs the type, computes
SHA-256, stores the file under `MEDIA_ROOT`, and the Proof Engine reads stored
uploads directly. Staged uploads are private; attached submission files are public
at `/api/evidence/u/<upload_id>/`.

Results are append-only `EvidenceValidation` records and appear in the reviewer
dashboard. They are advisory and never change a milestone outcome. See
`docs/EVIDENCE_VALIDATION.md` and `docs/PROOF_OF_BUILD.md`.

## Project Pulse

Approved projects are observed every six hours: milestone progress, GitHub
activity, deployment reachability, declared treasury balance, token facts and the
on-chain registry. Each observation records source, time, data origin and caveats,
and distinguishes observed facts from unverified founder claims and missing data.
See `docs/PROJECT_PULSE.md`.

## Launch pre-flight (Devnet)

`/preflight` (and `POST/GET /api/preflight/`) inspects a Devnet **or Mainnet**
mint, wallet or unsigned transaction and returns observed facts: mint/freeze
authority, Token-2022 extensions, metadata mutability, holder concentration,
creator and funding history, and decoded transaction programs. Mainnet mints also
get a Jupiter-reported liquidity check with a display threshold and caveat; Devnet
marks it not applicable. Every check carries a source, fetch time and caveat, and a
per-check status of `no_issue_observed`, `attention`, `unknown` or `not_applicable`.
Devnet remains the default; Mainnet uses `MAINNET_RPC_URL` for read-only server-side
reads and the cached Jupiter Price API for the liquidity observation. See ADR-0023
and ADR-0024.

There is no score, ranking or verdict, and nothing is signed or submitted. Wallet
labels are declared by the project, append-only, and shown as "declared, not
verified". Founders propose labels from the project dashboard and an admin approves
them. See `docs/adr/0018-preflight-facts-no-score.md`.

Tokenomics works the same way: a founder publishes a plan with bucket amounts,
wallets and vesting, an admin approves it, and the report compares each bucket with
the observed token balance. Team, insider and treasury allocation are therefore
declared and partially verified, not inferred. If a bucket points at a token
account held by a known escrow program, the report detects it: Jupiter Lock
schedules are decoded from its official IDL, while Streamflow and Squads are
identified but not decoded. Circulating supply is shown only when coverage is
complete. See `docs/adr/0019-declared-tokenomics-verification.md`.

To exercise the attention path against real Devnet data:

```bash
./scripts/preflight-demo.sh          # Token-2022 mint with risky extensions
./scripts/preflight-demo.sh clean    # plain mint for contrast
```

To attach a declared tokenomics plan to a project for a demo:

```bash
cd apps/api
python manage.py seed_preflight_tokenomics \
  --project orbit-tools-devnet-e2e-10 \
  --mint <devnet-mint> \
  --supply <raw-base-units> \
  --wallet <team-wallet> \
  --vesting-days 365
```

To curate the showcase Explore dataset and admin queue for a pitch:

```bash
cd apps/api
python manage.py seed_demo_showcase
```

To seed the complete demo moderation queue (published team label, pending
liquidity label and pending tokenomics plan for the confirmed Devnet launch):

```bash
cd apps/api
python manage.py seed_demo_declarations
```

## Devnet launch adapter

`/launch` builds an unsigned Meteora DBC pool transaction on Devnet, the founder
signs it with their wallet and a client-side base-mint keypair, and the
`apps/launch-bridge` service submits and confirms it. The server never holds a
private key. Token metadata is generated automatically from the name, symbol and
description at `/api/launches/<id>/metadata.json`; the user does not paste a
metadata URI. Set `DBC_POOL_CONFIG` in `.env` to a Devnet DBC pool config that
permits new pools; `/launch` also accepts an optional per-launch config override.
The configured demo default is `12kE9mqwHiL8o1apce1JwAv8TGssrDj1npALmpYjdQ9H`.
This is a Devnet pilot; Gate S and mainnet are unchanged. See
`docs/LAUNCH_ADAPTER.md` and ADR-0022.

```bash
cd apps/launch-bridge && npm test && npm run build
```

## Program

```bash
cd programs/project_registry
anchor build
cargo test                 # 19 LiteSVM tests
```

Deploy and publish the IDL:

```bash
./scripts/deploy-devnet.sh
# Local validation without Devnet funds:
ANCHOR_CLUSTER=localnet ANCHOR_RPC_URL=http://127.0.0.1:8899 ./scripts/deploy-devnet.sh
```

Program ID: `CThoKseeGQf6wN4jVADhLm549Nw89rsNL8p684iTK8BB`.

**Deployment status:** the Phase 2 build (17 instructions) is deployed on Devnet;
the on-chain IDL was verified after the upgrade. It remains unaudited and Devnet-only.

## Tests

```bash
cd apps/api && .venv/bin/python manage.py test apps.accounts apps.chain
cd programs/project_registry && cargo test
cd apps/indexer && npm test && npm run build
cd apps/web && npm run build
```

## Devnet end-to-end

Requires the API running, a funded `~/.config/solana/id.json`, and the program
deployed. It creates/reuses founder and reviewer keypairs, signs in with SIWS,
runs the full flow with real transactions, blanks the indexer-owned fields, then
replays the indexer to prove backfill.

```bash
cd apps/indexer
npm run e2e:devnet
```

Latest successful run: project `orbit-tools-devnet-e2e-10`, second verification
signature `3CBgsTBuX2WCAVQtBfRabs1HMwzM4t4m94oG3MteHjjVbzUeCYBTMjkCjShaiLPqyduPVi95RXTzGqnooVoAgq4v`.
It covers the hardened stack, founder profile, roadmap, multi-item evidence, two
independent reviewers, the Phase 2 program, and Helius for server-side reads.

## Security

Read `docs/SECURITY.md` and `docs/RUNBOOK.md` before exposing anything publicly.
Devnet only. No real-money flows. Refresh tokens are in an httpOnly cookie; access
tokens are memory-only. Never commit `.env` or keypairs.
