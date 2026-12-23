# Development Status: TrystSol

**Last updated:** 2026-12-21
**Current phase:** Phase 0-5 MVP complete on Devnet, plus the Devnet-only
milestone-gated funding sandbox (ADR-0025; D1/D4 amended, D6 recorded), with
product decisions D1-D5 recorded, a deterministic Proof Engine v1 (GitHub/Solana/document/deployment
checks, stored evidence uploads), Project Pulse v1 (scheduled observations),
launch pre-flight with declared tokenomics verification, structured criteria
shadow evaluation with opt-in automated attestors, and a Devnet-only Meteora DBC
launch adapter. A full specification assessment is recorded in
`docs/IMPLEMENTATION_ASSESSMENT.md`; Gate S has been investigated and is **not
satisfied** (`docs/GATE_S_REPORT.md`). Phase 6 (Jupiter Studio / mainnet / trading)
remains blocked.
**Environment:** Ubuntu 26.04 (native Linux). The Docker Compose stack is the
standard and is currently running (API 8000, web 3000, Postgres host port 5434,
Redis 6379). Host port 5432 is occupied by the system PostgreSQL, so Compose maps
its Postgres to `127.0.0.1:5434:5432`. The userspace PostgreSQL/Redis fallback
remains on 5433/6380 (ADR-0006).
Server-side reads use a Helius Devnet endpoint via `SERVER_RPC_URL` (secret,
.gitignored); the browser stays on the public Devnet RPC.

## Completed phases

- **Phase 0: Vertical slice.** Built, amended per ADR-0007, and demonstrated on
  Solana Devnet. See `docs/PHASE0_REPORT.md`.
- **Phase 1: Foundation.** Docker Compose stack, Celery worker/beat, production
  settings guard, CI with audits, and audit triage. See `docs/PHASE1_REPORT.md`.
- **Phase 2: Full program.** Governance and metadata/status instructions, 19 Anchor
  tests, deployment script, IDL published and Devnet upgrade verified. See
  `docs/PHASE2_REPORT.md`.
- **Phase 3: Proof-of-Build.** Roadmaps, multi-item evidence, reviewer comments,
  disputes, completion percentage and public progress page. 31 backend tests and a
  Devnet E2E. See `docs/PHASE3_REPORT.md`.
- **Phase 4: Decision pages and integrations.** Jupiter, Mainnet mint facts, GitHub
  signed-file proof, two-tier decision pages and Builder Passport. 46 backend tests.
  See `docs/PHASE4_REPORT.md`.
- **Phase 5: Hardening.** httpOnly refresh sessions, memory-only access tokens,
  general throttles, URI validation, security headers, noindex/staging stance, admin
  dispute UI, runbook and final Devnet demonstration. See `docs/PHASE5_REPORT.md`.
- **Phase 5.1: Assessment.** Full conformance review against the master
  specification in `docs/IMPLEMENTATION_ASSESSMENT.md`, and the Gate S launch/Swap
  investigation in `docs/GATE_S_REPORT.md`. No code changes.
- **Phase 5.2: Trust hardening.** Append-only reviewer conflict declarations (a
  verdict now requires a declaration and is blocked by a declared conflict), an
  expanded evidence-type taxonomy, the CI Redis fix and full-suite CI. **65 backend
  tests.**
- **Phase 5.3: Proof Engine v1.** Deterministic GitHub, Solana, document and
  deployment validators; append-only `EvidenceValidation`; SSRF-guarded fetcher;
  Celery auto-run after submission confirmation; reviewer report API and dashboard.
  **99 backend tests.** AI and sandboxed test execution remain future work.
- **Phase 5.4: Project Pulse v1.** Scheduled observations for milestone progress,
  GitHub activity, deployment availability, declared treasury, token facts and the
  on-chain registry; append-only metrics with observed/claim/missing statuses;
  public pulse API and project-page panel. **114 backend tests.** No streaming or
  alerts.
- **Phase 5.5: Launch pre-flight (Devnet).** Read-only pre-flight for a Devnet
  mint, wallet or unsigned transaction: authorities, Token-2022 extensions, metadata
  mutability, holder concentration, creator/funding history and decoded
  transaction programs. Founder label proposals with admin approval and append-only
  published labels. Declared tokenomics plans (team, insider, vesting, treasury)
  verified against observed balances, with a declared-basis circulating figure only
  when coverage is complete. No score, no signing and no provider calls; Gate S is
  unchanged.
- **Phase 5.6: Structured criteria, automated attestors and Devnet launch adapter.**
  Criteria specs (schema 1) with canonical hashing and append-only shadow
  evaluation; opt-in `automation_mode` with threshold automated attestors and a
  separate `attestor_sign` process; provider-neutral LaunchProvider with a
  Meteora DBC Devnet adapter and Node bridge (ADR-0022). A real Devnet launch was
  built, signed and confirmed: mint `2yjDm4dS2himRwi4Xg1TrJu2t8MpUkjy45UYo1PrvCzM`,
  pool `J9STbbDoHnWzvrjoi7WbY4aQas8RmCaLMXiWQgcnc22a`, config
  `12kE9mqwHiL8o1apce1JwAv8TGssrDj1npALmpYjdQ9H`, tx
  `6pN59vCyJM5WdabZgg5YVCtT7Ft2C5gKwd8oRb7cDtuy4No34EmBeXPjiK1VErEUTSUaVn2ksefd4Y25oRaQNTE`.
- **Phase 5.7: UX and moderation hardening.** Stored evidence file uploads with
  magic-byte sniffing, server-side SHA-256, private staging and public download
  after submission; in-app admin moderation queue for wallet labels and tokenomics
  plans; structured criteria spec builder with example; simplified one-box
  pre-flight; human-readable tokenomics inputs (tokens + decimals + percentages);
  launch pool-config override and automatic token metadata JSON hosting (no URI
  input for average users); launch-bridge tests and CI job.
- **Phase 5.8: Regular-user entry and Mainnet pre-flight.** Public `/explore`
  page for approved project records with search and pre-flight links; marketing
  and app navigation reframed around readers (no wallet needed); pre-flight now
  accepts `chain=mainnet` with the same facts-only contract, chain-aware caveats
  and a Devnet/Mainnet toggle (ADR-0023); rate-limit errors report a clear
  private-RPC message. Read-only; Gate S and Phase 6 unchanged. **262 backend
  tests.**
- **Phase 5.9: Devnet milestone-gated funding sandbox.** Everyday supporters can
  pledge valueless Devnet SOL into an on-chain campaign vault. Keep-what-you-raise:
  verified milestones release pro-rata from the vault after the milestone's
  reviewers approve release on-chain (`approve_release`, M-of-N reviewer multisig);
  a 2% platform fee is taken on each released tranche. A Rejected milestone allows
  founder resubmission, a contribution-weighted supporter vote (`vote_refund`) to
  open refunds, or the admin to open refunds (`admin_open_refunds`). Campaigns can
  optionally link to a confirmed Devnet token launch. New `project_registry`
  instructions (`create_campaign`, `contribute`, `approve_release`,
  `release_tranche`, `vote_refund`, `admin_open_refunds`, `refund`; 24 total)
  deployed to Devnet; new Django `apps.funding` API/services/confirm handlers; and
  web UI (`/dashboard/campaigns` plus a funding panel on project pages). Test SOL
  only, labelled test-mode; no real-money funding. **276 backend tests; 22 Anchor
  LiteSVM tests.**

## Implemented features

### Milestone-gated funding sandbox (Devnet, test SOL only)
- `apps.funding`: `Campaign`, `CampaignTranche`, `Contribution` with 1-5
  milestone-linked tranches summing to the goal (target/cap, keep-what-you-raise).
- Seven on-chain instructions in the Devnet-upgraded `project_registry` program:
  `create_campaign`, `contribute`, `approve_release`, `release_tranche`,
  `vote_refund`, `admin_open_refunds`, `refund` (ADR-0025, amended). Campaign vault
  PDA holds test SOL; releases scale pro-rata from the vault, require the milestone
  to be `Verified` on-chain plus `required_approvals` reviewer approvals, and send
  2% (`PLATFORM_FEE_BPS = 200`) to the fee recipient.
- Rejected milestones: founder resubmission remains available; supporters can
  vote (weighted by contribution, >50% opens refunds); registry admin can open
  refunds directly. Refunds are pro-rata over the remaining vault.
- Optional linked confirmed Devnet launch on the campaign (reference only).
- Signed-intent confirm handlers update campaigns/contributions; public campaign
  list/detail endpoints; reviewer approval, release, vote, admin-refund and
  contributor refund intents.
- Web: `/dashboard/campaigns` campaign builder (with optional launch link); funding
  panel on `/projects/<slug>` with test-mode banner, goal progress, fee/release
  figures, tranche table, approve/release/vote/admin-refund/claim actions, and
  Solana Devnet source links.
- No real-value custody or public fundraising; 2% sandbox fee; Gate S and Phase 6
  remain unchanged.

### Trust Engine (Phase 0 slice)
- SIWS wallet sign-in with strict message parsing, Ed25519 verification, single-use
  Redis nonce, rotating refresh tokens, throttling and fallback `signMessage`.
- Two-step project authority: admin registers, founder accepts from their own
  wallet before milestone work.
- Admin-published, versioned criteria templates; criteria are immutable and fixed
  at milestone creation; submission accepts evidence only.
- Review rules: `1 <= R <= N`, no reassignment after a verdict, `expire_round` for
  stuck rounds, `deactivate_reviewer`, `R >= 2` for published verdicts.
- Append-only `ReviewerConflictDeclaration` per reviewer and round; a verdict
  cannot be prepared until the reviewer declares, and a declared conflict blocks
  the verdict. The declaration is linked to the published Review.
- Custom UUID Django user, wallets, founder profile, reviewer registry.
- Project draft → submitted → admin approve/reject; admin-gated on-chain
  registration.
- Milestones with deadlines, on-chain creation, reviewer assignment, evidence
  submission with hashes/URIs, verify/reject, resubmission rounds.
- Append-only Review and AuditLog.
- Anchor program with Registry, Reviewer, Project, CriteriaTemplate, Milestone and
  Verification PDAs; 17 instructions and 19 LiteSVM tests.
- Two-step registry admin transfer, project authority propose/accept, authority-only
  metadata updates, admin-only lifecycle status.
- Deployment script with localnet support, IDL publication verification and IDL sync.
- Signed-intent pattern: server prepares, wallet signs, server confirms on RPC.
- Node indexer: signature polling, account-state re-read, explicit Borsh decoder,
  processed-signature cursor, backfill, idempotent ingest.
- Public project page with two-tier framing, source links, timestamps,
  `data_origin` badges and information-only notices.
- httpOnly refresh cookies; memory-only access tokens; no token persistence.
- General API throttles, http(s)-only evidence/criteria URIs, security headers,
  `noindex`/`robots.txt` disallow and a Devnet staging banner.
- Admin dispute list and resolution UI.
- Basic declared-wallet treasury view (D3 B): SOL balance and recent transactions with
  chain, source, fetch time and caveats. No custody or valuation.
- Full Compose stack: API (Gunicorn), worker, beat, web, indexer, Postgres, Redis,
  one-shot migrations/collectstatic.
- Celery tasks: RPC health, chain-state reconciliation, expired-intent pruning;
  static beat schedule.
- Production settings guard and WhiteNoise static serving.
- GitHub Actions CI for backend, program, indexer and web, with pip/npm/cargo
  audits.
- Founder, admin and reviewer dashboard; project manage page with pending-intent
  recovery.
- Off-chain roadmaps with ordered delivery tracks and milestone grouping.
- Multi-item evidence (`repo`, `document`, `url`, `file`) with SHA-256, content type
  and size; first item anchored on-chain. Each item also carries a semantic
  `evidence_type` (15 values: GitHub commit/PR/release/Actions, Solana transaction or
  program ID, deployment URL, API endpoint, documentation, PDF, image, video, audit,
  other) with a backward-compatible default from `kind`.
- Reviewer comments published with verdicts.
- Public completion percentage (verified published milestones only) with a visible
  basis and no composite score.
- Dispute filing and admin resolution, published next to the verdict.

### Proof Engine
- `apps/proof_engine` with append-only `EvidenceValidation` records.
- GitHub validator: repository, commit, pull request, release and Actions run,
  with declared-type/URL matching and a commit-before-submission check.
- Solana validator: transaction existence/success/signers/fee; account existence,
  owner, executable flag and data length via server-side RPC.
- Document validator: SSRF-guarded fetch, SHA-256 match, PDF signature, page count,
  metadata and text extraction; image/video type checks.
- Deployment validator: reachability, status, content type, non-empty body and JSON
  requirement for API endpoints.
- SSRF guard: HTTP(S), public IPs only, ports 80/443, no redirects, timeouts and
  size caps.
- Stored evidence uploads: founder multipart upload per milestone (max 25 MiB),
  magic-byte type sniffing (PDF/image/video/text/JSON/ZIP), server-side SHA-256,
  private staged files, public files after attachment, local `MEDIA_ROOT` volume;
  the document validator reads stored uploads directly. **253 backend tests.**
- Celery auto-run after submission confirmation (`PROOF_ENGINE_AUTO_VALIDATE`), plus
  admin/assigned-reviewer re-run.
- Reviewer dashboard shows per-round automated checks; reports are advisory and do
  not change the milestone outcome.

### Project Pulse
- `apps/project_pulse` with append-only `ProjectMetric` records.
- Monitors milestone progress, GitHub activity, deployment availability, declared
  treasury balance, treasury ownership claim, token facts and the on-chain project
  PDA.
- Statuses distinguish `observed`, `unverified_claim`, `estimated` and `missing`;
  missing data is explicitly not a negative signal.
- Celery beat runs every 6 hours; admins can queue one project; metrics are
  deduplicated per project/type/hour.
- Public `GET /api/projects/<slug>/pulse/` and a Project Pulse panel on the project
  page, with source, time, data origin and caveats.
- Optional `deployment_url` on projects, settable by the founder/admin.

### Intelligence Engine
- Jupiter Token/Price read-only clients with Redis cache, 429 handling and source/
  time/caveat labels.
- Mainnet mint facts via RPC (supply, decimals, authorities, owner program).
- GitHub signed-file repo-control proof and activity cache.
- Project decision endpoint combining reviewed claims + automated sections.
- Token-only decision page with automated facts and no reviewed claims.
- Builder Passport derived only from verified milestones with R>=2; no score.
  Backed by an append-only `BuilderContribution` ledger populated on verification
  and backfilled for existing verified milestones, and shows proven GitHub
  repositories with a commit-control caveat.

### Launch pre-flight (Devnet)
- `apps/preflight` with a public read-only `POST/GET /api/preflight/`.
- Accepts a Devnet mint, wallet, unsigned transaction, or a combination, plus an
  optional approved project for declared wallet labels.
- Contract: mint/freeze authority, token program, Token-2022 extensions and
  Metaplex metadata mutability.
- Tokenomics: supply/decimals and declared allocations matched to sampled holders.
- Declared tokenomics plan: mint, total supply, bucket allocations, wallets or token
  accounts, and linear cliff vesting. Founder submits; admin approves; approved plans
  are append-only and versioned.
- Verification compares each declared bucket with the observed token balance
  (`observed_match`, `observed_shortfall`, `observed_excess`, `unknown`,
  `declared_only`) and checks whether the unvested amount is backed.
- Circulating supply is computed as `supply - unvested backed escrow - observed
  treasury` and shown as complete only when every bucket is observed and coverage is
  100%. Otherwise the reasons are listed.
- Known escrow programs are detected from the token account authority: Jupiter Lock
  (decoded from the official `VestingEscrow` layout, with on-chain recipient,
  cliff/frequency/periods, unlocked and unvested), Streamflow and Squads v3/v4
  (identified by program ownership only). Escrow recipients are checked against the
  declared wallet.
- `seed_preflight_tokenomics` management command seeds an approved plan for a demo.
- Wallets: creator history, top-holder concentration and a bounded funding-source
  sample. Concentration thresholds are display conventions, not a safety line.
- Market liquidity: a Mainnet `market.liquidity` observation from the cached Jupiter
  Price API, with `attention` below a display threshold and `not_applicable` on
  Devnet. Missing provider data stays `unknown` (ADR-0024).
- Transaction: `solders` decoding of programs, instruction counts and data sizes,
  with an allowlist for common programs. Nothing is simulated, signed or submitted.
- Append-only `WalletLabel` records (team, insider, treasury, vesting, liquidity)
  published as "declared, not verified".
- Founders propose labels from the project dashboard; an admin approves or rejects.
  A decided proposal cannot be edited; approval supersedes a prior role for the
  same wallet.
- `scripts/preflight-demo.sh` creates a Devnet Token-2022 mint with attention-heavy
  extensions and runs the report end to end.
- No aggregate score or ranking (ADR-0018).

### Launch Engine
Jupiter Studio Launch Engine, embedded trading and mainnet remain not started
(Phase 6). Gate S is **not satisfied**; see `docs/GATE_S_REPORT.md`. No Studio or
Swap calls are made. A separate Devnet-only provider-neutral launch adapter using
Meteora DBC is implemented as a pilot (ADR-0022, `docs/LAUNCH_ADAPTER.md`); it does
not close Gate S and does not enable a mainnet launch. The `/launch` page defaults
to server-configured `DBC_POOL_CONFIG` and accepts an optional config override.
`apps/launch-bridge` has 5 unit tests and a `launch_bridge` CI job.

## Outstanding tasks

1. Human pilot/business decision; Phase 6 is blocked by Gate S. D1-D5 are recorded in
   `docs/DECISIONS.md`; the Gate S findings are in `docs/GATE_S_REPORT.md`.
2. Decide whether to keep the Helius free tier or upgrade before a pilot.
3. Manual Phantom wallet test and completed `docs/WALLET_MATRIX.md`.
4. ~~Confirm the CI workflow is green on GitHub.~~ **Green on 2026-11-28**
   (run `46185004031`: api, web, indexer and program jobs all passed).
5. Choose the production/PaaS target and verify the production settings guard there.
6. Expose the Phase 2 governance/metadata/status instructions in the API/UI.
7. Configure `JUPITER_API_KEY`, `GITHUB_TOKEN` and a private Mainnet RPC for
   production.
8. Evidence binary upload pipeline, malware scanning and a live GitHub proof test.
9. Security review before any public pilot; Mainnet/audit/multisig are out of scope
   until explicitly approved.
10. Close Gate S: obtain written Jupiter confirmation on Devnet/Testnet support,
    API-key/Beta terms and third-party integrator terms.
11. Pilot the deterministic Proof Engine on real GitHub/Solana evidence before
    adding an advisory AI assistant.
12. Add sandboxed project-test execution, expected-response checks and
    required-section checks with structured criteria.

## Known bugs / limitations

- **CI is green** (2026-11-28, run `46185004031`). The first remote run failed on
  the old Redis configuration and the indexer `tsconfig`; both are fixed. GitHub
  now emits non-blocking Node 20 deprecation warnings for several actions.
- **Host test runs need the configured services.** With the repository `.env`, host
  tests expect PostgreSQL/Redis on 5433/6380; start `./scripts/dev-services.sh
  start`, or pass Compose URLs (`DATABASE_URL=…:5432`,
  `TEST_REDIS_URL=…:6379/15`). CI uses 6379.
- **Proof Engine v1 is deterministic only.** No AI assistant, no sandboxed
  execution of project tests, no expected-response or required-section matching.
  Reports are advisory and never change a milestone outcome.
- **Auto-validation needs the Celery worker.** If the broker is unavailable the
  submission still confirms; enqueue failure is logged and the report stays
  `pending` until an admin/reviewer re-runs it.
- **Evidence URLs must be public.** The SSRF guard rejects private addresses,
  non-80/443 ports and redirects, so private dashboards and authenticated endpoints
  cannot be validated.
- **DNS-rebinding residual.** DNS is resolved before the request; a
  resolve-then-connect pinning transport and an egress-restricted worker remain
  future hardening.
- **Project Pulse is scheduled, not streaming.** No alerts, notifications or real-time
  monitoring; deployment availability is not correctness or uptime proof. Missing
  data means the source was unavailable, not that the project is inactive.
- **No browser test of the UI.** The production build and API payload were verified;
  the browser tool was unavailable. Phantom test is pending.
- **Access token in memory.** An XSS can use it while the tab is open; the refresh
  token is httpOnly. The CSP does not yet define `script-src`.
- **Evidence uploads** are references only; binary upload, type allowlist, malware
  scan and separate-origin downloads remain future work.
- **GitHub live proof** still needs a real committed `.trystsol/proof.json`.
- **Mainnet RPC** falls back to the public endpoint; configure a private endpoint.
- **Treasury ownership** is declared, not proven; only SOL and recent signatures are
  shown, with no valuation or custody.
- **Evidence/criteria/website links** are http(s)-validated; legacy unsafe links are
  suppressed in public payloads.
- **GitHub proof was tested with mocked GitHub content**, not a live repository
  commit. The human must commit `.trystsol/proof.json` to a repo for a live check.
- **Mainnet RPC** falls back to the public endpoint; configure a private Mainnet RPC
  for production.
- **Jupiter/GitHub keys** are optional; keyless/free limits apply.
- **No streaming, alerts, rankings or discovery feeds.**
- **CI workflow added but not yet observed on GitHub.** It now runs the full
  backend suite. npm highs are resolved via the `toml` override; 15 web and 4
  indexer moderate advisories remain via web3.js v1 / Wallet Adapter. Rust has two
  dev-only advisories allowlisted in ADR-0011.
- **Helius free tier** is used for server-side reads; upgrade or tune polling before
  a bursty pilot.
- **Admin/deploy key is a single local keypair**, not a multisig. Devnet only.
- **Phase 2 is deployed on Devnet but unaudited.** Registry/admin transfers and
  lifecycle updates are program-level only; API/UI wiring is Phase 3.
- The program was previously redeployed at a new Devnet ID after the original
  account was closed to reclaim rent for a larger build.
- **Anchor 1.2.2 TS account coder** is not used for indexing because its
  encode/decode layout did not match for these accounts (ADR-0009).

## Test results

| Date | Command | Result |
|---|---|---|
| 2026-12-21 | `cd apps/api && ... .venv/bin/python manage.py test --noinput` | **276 passed** (includes 8 funding sandbox tests) |
| 2026-12-21 | `cd programs/project_registry && anchor build && cargo test` | **22 passed** (19 existing + 3 funding LiteSVM tests); Devnet upgrade `2tQymxpUHvP7DmjhbWq6aELAMYHXM4ZaTV11G5kwfp7MaW3MZuEW56v8u5DVhYpUo4bse5Emn14sJXgLDERbszDV`, 23 instructions |
| 2026-12-21 | `cd apps/web && npm run build` | passed (TypeScript + `/dashboard/campaigns`) |
| 2026-12-19 | `cd apps/api && ... .venv/bin/python manage.py test --noinput` | **268 passed** (incl. evidence uploads, admin moderation lists, structured criteria/attestors, launch, auto-generated metadata JSON, Mainnet pre-flight liquidity) |
| 2026-12-19 | `cd apps/launch-bridge && npm test && npm run build` | **5 tests passed**; build passed |
| 2026-12-19 | `cd apps/web && npm run build` | passed (TypeScript + routes incl. `/launch`, `/preflight`, `/dashboard`) |
| 2026-12-19 | Real Devnet launch through `apps.launch` services + `launch-bridge` | confirmed; mint `2yjDm4dS2himRwi4Xg1TrJu2t8MpUkjy45UYo1PrvCzM`, pool `J9STbbDoHnWzvrjoi7WbY4aQas8RmCaLMXiWQgcnc22a`, tx `6pN59vCyJM5WdabZgg5YVCtT7Ft2C5gKwd8oRb7cDtuy4No34EmBeXPjiK1VErEUTSUaVn2ksefd4Y25oRaQNTE`; linked to `orbit-tools-devnet-e2e-10` |
| 2026-12-19 | `manage.py seed_demo_declarations` | approved team label, pending liquidity proposal and pending tokenomics plan seeded for the demo |
| 2026-11-28 | GitHub Actions run `46185004031` | **green**: api 1m5s, web 33s, indexer 10s, program 8m7s |
| 2026-11-28 | `cd apps/api && DATABASE_URL=…:5432 DB REDIS_URL=…:6379/0 TEST_REDIS_URL=…:6379/15 .venv/bin/python manage.py test` | **114 passed** (CI-equivalent) |
| 2026-11-28 | `docker compose exec api python manage.py test` | **114 passed** |
| 2026-11-28 | `docker compose run --rm migrate` | `proof_engine.0001`, `projects.0005`, `project_pulse.0001` applied |
| 2026-11-28 | Live `collect_project` for `orbit-tools-devnet-e2e-10` | 7 metrics: milestone/token/treasury/on-chain observed; GitHub/deployment missing; treasury claim unverified |
| 2026-11-28 | `cd apps/indexer && npm run build && npm test` | build passed; **5 tests passed** |
| 2026-11-28 | `cd apps/web && npm run build` | passed (TypeScript + 6 routes) |
| 2026-11-28 | `docker compose run --rm migrate` | `evidence.0002`, `reviews.0003` applied |
| 2026-11-28 | `docker compose ps` + `/api/health/` + web `/` | all services up; DB/Redis true; web 200 |
| 2026-11-28 | `cd programs/project_registry && anchor build && cargo test` | **19 passed** |
| 2026-11-28 | `./scripts/deploy-devnet.sh` | Devnet upgrade succeeded; IDL 17 instructions verified; tx `4tNt5toQVbgoaEBuyea5jvzhCBYd5PQFtGmKjKdSWupxWDZbxF1NRrXhz1qeaLYXzXA3dLLC15P6sdjeCsJSHk6k` |
| 2026-11-28 | `cd apps/indexer && npm run e2e:devnet` | passed after hardening; project `orbit-tools-devnet-e2e-10`, two reviewers, sig `3CBgsTBuX2WCAVQtBfRabs1HMwzM4t4m94oG3MteHjjVbzUeCYBTMjkCjShaiLPqyduPVi95RXTzGqnooVoAgq4v` |
| 2026-11-28 | `GET /api/decision/projects/orbit-tools-devnet-e2e-10/` with JUP mint | Jupiter + Mainnet RPC facts returned with source/time/caveat |
| 2026-11-28 | `GET /api/treasury/orbit-tools-devnet-e2e-10/` | linked Devnet wallet, 0.228 SOL, 10 recent transactions, source/time/caveats |
| 2026-11-25 | `cd apps/indexer && npm test` | **5 passed** |
| 2026-11-25 | `cd apps/indexer && npm run build` | passed |
| 2026-11-25 | `cd apps/web && npm run build` | passed (Next 16.4.6) |
| 2026-11-25 | `cd apps/indexer && npm run e2e:devnet` | passed with criteria templates, two-step authority and two reviewers over Helius; project `orbit-tools-devnet-e2e-6`, second verify sig `4twMmRUwc3o5QANUCVFK8P2c7nPKTvRwCkKoMRnFytg4BK5s7QjbWU2NVq6UsWBPF42PE2HAgd6sEbR91ZjJ1ZKe` |
| 2026-11-25 | `curl /api/health/` | database true, redis true |
| 2026-11-25 | `docker run --rm hello-world` / `docker compose version` | Docker 29.1.3, Compose 5.8.0 verified |
| 2026-11-25 | `docker compose up --build` | all services healthy; API/web 200 |
| 2026-11-25 | `docker compose exec api python manage.py shell -c "...check_rpc_health.delay().get(...)"` | Celery task returned `ok` |
| 2026-11-25 | `pip-audit` / `npm audit --audit-level=high` / `cargo audit` | Python clean; npm web 15 moderate/0 high; indexer 4 moderate/0 high; Rust 2 dev-only allowlisted |
| 2026-11-24 | Toolchain inventory and docs review | recorded in `docs/PHASE0_PLAN.md` |

## Devnet deployment

- Program: `CThoKseeGQf6wN4jVADhLm549Nw89rsNL8p684iTK8BB`
- Deploy authority: `~/.config/solana/id.json`
  (`FLJpn8DRQmha59NcNu3Sf42JDqUQ5P9L7NonnsbdNUUZ`)
- E2E project: `orbit-tools-devnet-e2e-10`
- Program is unaudited. Devnet only.

## Architectural decisions

- [ADR-0001](docs/adr/0001-indexer-language.md): Node indexer, account-state reads.
- [ADR-0002](docs/adr/0002-client-library.md): Anchor TS 1.2.2 + web3.js v1.
- [ADR-0003](docs/adr/0003-attestations.md): custom program authoritative; SAS
  deferred.
- [ADR-0004](docs/adr/0004-wallet-matrix.md): Phantom primary; others untested.
- [ADR-0005](docs/adr/0005-toolchain-versions.md): pinned versions and commands.
- [ADR-0006](docs/adr/0006-local-dev-services.md): userspace Postgres/Redis.
- [ADR-0007](docs/adr/0007-program-design-changes.md): six program changes,
  **Accepted** with human amendments (two-step authority, criteria templates,
  expanded review rules).
- [ADR-0008](docs/adr/0008-siws-python-verifier.md): Python SIWS verifier.
- [ADR-0009](docs/adr/0009-indexer-account-decoder.md): explicit Borsh reader.
- [ADR-0010](docs/adr/0010-compose-topology.md): Compose topology.
- [ADR-0011](docs/adr/0011-ci-audit-policy.md): CI and audit policy.
- [ADR-0012](docs/adr/0012-helius-rpc.md): Helius server-side RPC.
- [ADR-0013](docs/adr/0013-governance-transfers.md): governance transfers and
  admin-only lifecycle.
- [ADR-0014](docs/adr/0014-proof-of-build-records.md): roadmaps, evidence,
  completion metric and disputes.
- [ADR-0015](docs/adr/0015-decision-pages.md): automated facts, decision pages and
  Builder Passport.
- [ADR-0016](docs/adr/0016-session-hardening.md): httpOnly refresh sessions and
  memory-only access tokens.
- [ADR-0017](docs/adr/0017-product-decisions.md): D1-D5 product decisions.
- [ADR-0018](docs/adr/0018-preflight-facts-no-score.md): pre-flight facts only,
  no score (amended by ADR-0023 for read-only Mainnet).
- [ADR-0019](docs/adr/0019-declared-tokenomics-verification.md): declared
  tokenomics with observed verification.
- [ADR-0020](docs/adr/0020-structured-criteria-shadow-evaluation.md): structured
  criteria and shadow evaluation.
- [ADR-0021](docs/adr/0021-automated-attestors.md): opt-in automated attestors
  with a separate signer.
- [ADR-0022](docs/adr/0022-devnet-launch-adapter.md): Devnet launch adapter with
  Meteora DBC.
- [ADR-0023](docs/adr/0023-mainnet-preflight.md): read-only Mainnet pre-flight.
- [ADR-0024](docs/adr/0024-preflight-market-liquidity.md): pre-flight market liquidity observation.
- [ADR-0025](docs/adr/0025-milestone-gated-funding-sandbox.md): Devnet milestone-gated funding sandbox (amends D1/D4, adds D6).

## Assessment documents

- `docs/IMPLEMENTATION_ASSESSMENT.md`: specification conformance, gaps, security
  findings and the recommended next three tasks.
- `docs/GATE_S_REPORT.md`: Jupiter Studio and Swap investigation. Gate S is **not
  satisfied**.
- `docs/PROOF_OF_BUILD.md`: lifecycle, evidence types, review rules and gaps.
- `docs/EVIDENCE_VALIDATION.md`: deterministic validators, report shape and the
  SSRF guard.
- `docs/PROJECT_PULSE.md`: scheduled observations, statuses and boundaries.

## Open questions for the human

See `docs/IMPLEMENTATION_ASSESSMENT.md` §5 and `docs/GATE_S_REPORT.md` §9-§10.

1. Confirm that milestone deliverables and required evidence types belong inside the
   admin-published, versioned criteria template (ADR-0007-compatible).
2. Decide whether `request clarification` is an off-chain semantic or requires a
   program change and ADR amendment.
3. Confirm the project status model (`application_status` plus `lifecycle_status`,
   and whether `under_review` is used).
4. Obtain written Jupiter answers on Devnet/Testnet support and third-party
   integrator terms before any launch work.

## Notes

- Documentation is current as of 2026-12-19 (phases 5.6/5.7 and Devnet launch
  adapter added). Evidence uploads use local `MEDIA_ROOT` (shared Compose `media`
  volume) with no malware scan yet; host-only object storage is future work.
- No Mainnet deployment, no audit, no real-money flow, no Launch Engine, no Studio
  call.
