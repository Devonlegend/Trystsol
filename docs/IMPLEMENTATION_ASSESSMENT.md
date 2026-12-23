# Implementation Assessment: TrystSol

**Date:** 2026-11-28
**Author:** Implementation agent
**Scope:** Whole repository, measured against the Master Product & Engineering
Specification and the recorded architectural decisions (ADR-0001 to ADR-0017).
**Status:** Assessment complete. No code was changed as part of this document.

---

## 1. Summary

TrystSol is **not a greenfield repository**. A working Devnet MVP covering wallet
authentication, project registration, Proof-of-Build, human review, on-chain
verification records, indexing, read-only integrations and dashboards already
exists. The Trust Engine (Phases 0-5 of the project's own roadmap) is real and
tested.

The largest gaps against the specification are:

1. **The Automated Proof Engine is deterministic v1.** GitHub, Solana, document
   and deployment validators exist, with append-only records and reviewer reports.
   The AI evidence assistant and sandboxed project-test execution are still
   missing.
2. **The Jupiter launch and trading modules do not exist.** This is currently
   correct: Gate S has not been satisfied. `docs/GATE_S_REPORT.md` now records the
   investigation and the blockers.
3. **Project Pulse v1 exists; notifications do not.** Scheduled observations cover
   milestones, GitHub, deployment, treasury, token and the on-chain registry.
   Streaming, alerts and notifications remain missing.
4. **Proof-of-Build metadata is narrower than the specification**: no
   `deliverables` and no `required_evidence_types` inside the criteria template.
   Evidence now carries a semantic `evidence_type` in addition to its storage
   `kind`.
5. **Reviewer independence is only partly complete**: append-only conflict
   declarations are now implemented and enforced before a verdict, but
   `request clarification` is not an available verdict and there is no explicit
   `ReviewRound` model.

A separate engineering problem was found during the assessment and has since been
fixed: the authenticated API tests hard-coded Redis on `127.0.0.1:6380`, while the
CI workflow provisions Redis on `6379`. Tests now derive the Redis URL from
`TEST_REDIS_URL` or the configured `REDIS_URL`, isolated on database 15, and CI
runs the full backend suite. See §8 and §S1.

---

## 2. Verification performed

| Check | Command | Result |
|---|---|---|
| Compose services | `docker compose ps` | api, web, worker, beat, postgres, redis, indexer up; api healthy |
| API health | `GET http://localhost:8000/api/health/` | `{"status":"ok","checks":{"database":true,"redis":true}}` |
| Web availability | `GET http://localhost:3000/` | HTTP 200 |
| Backend tests (host, CI-equivalent Redis 6379) | `manage.py test` | **114 passed** |
| Backend tests (Compose API container) | `docker compose exec api python manage.py test` | **114 passed** (34 Proof Engine + 14 Pulse tests) |
| Anchor test count | `grep -c '#[test]'` | 19 tests present (not re-executed) |
| Indexer build/tests | `cd apps/indexer && npm run build && npm test` | build passed; **5 tests passed** |
| Web build | `cd apps/web && npm run build` | passed (TypeScript + 6 routes) |
| Source / docs inspection | N/A | Full inventory below |

The stack is running and healthy as of this assessment.

---

## 3. What already exists

### 3.1 Repository layout

```
apps/api/          Django 6.1 + DRF backend
apps/web/          Next.js 16 + React 19 + Tailwind 4
apps/indexer/      Node 22 indexer with an explicit Borsh decoder
programs/          Anchor 1.2.2 program (project_registry)
packages/          shared UI package (placeholder)
docs/              architecture, API, schema, security, runbook, 17 ADRs
docker-compose.yml api, web, worker, beat, indexer, postgres, redis, migrate
.github/workflows/ CI for api, program, indexer, web
```

### 3.2 Backend apps and responsibilities

| App | Contents |
|---|---|
| `accounts` | custom UUID user, wallets, SIWS challenges, refresh tokens, JWT auth, throttles |
| `projects` | founder profile, categories, project registry, applications, admin decision, management, token mint, treasury declaration |
| `milestones` | admin criteria templates, roadmaps, milestones, submissions, reviewer assignment, expiry |
| `evidence` | evidence model only (served through milestone submissions; no standalone endpoints) |
| `reviews` | reviewer registry, assignments, append-only reviews, disputes |
| `chain` | PDA derivation, RPC reads, signed intents, transaction confirmation, indexer ingest/cursor, chain models |
| `integrations` | GitHub signed-file proof and activity, Jupiter token/price reads, Mainnet mint facts, treasury view |
| `decision_pages` | two-tier project and token decision payloads |
| `passport` | Builder Passport derived from verified milestones |
| `common` | data-origin enum, health view, exceptions, structured logging, append-only `AuditLog` |

### 3.3 Anchor program (`programs/project_registry`)

Six account types: `Registry`, `Reviewer`, `Project`, `CriteriaTemplate`,
`Milestone`, `Verification`. Seventeen instructions, including the eight required
by the specification:

`initialize_registry`, `register_project`, `update_project_metadata`,
`create_milestone`, `submit_milestone`, `verify_milestone`, `reject_milestone`,
`update_project_status`, plus `publish_criteria_template`,
`accept_authority_transfer`, `propose_authority_transfer`, `add_reviewer`,
`deactivate_reviewer`, `assign_reviewers`, `expire_round`,
`propose_registry_admin`, `accept_registry_admin`.

The deployed program is `CThoKseeGQf6wN4jVADhLm549Nw89rsNL8p684iTK8BB` on Devnet.
It is **unaudited**.

### 3.4 Indexer

Node 22 worker that polls program signatures, re-reads account state, decodes
`Project` and `Milestone` with an explicit Borsh reader, posts idempotent
snapshots to the API, and supports backfill. Five tests are recorded as passing.

### 3.5 Web

Routes present:

- `/`: homepage
- `/login`: SIWS
- `/dashboard`: founder, reviewer and admin tools
- `/dashboard/projects/[id]`: project management
- `/projects/[slug]`: public project/decision page
- `/tokens/[mint]`: automated token facts
- `/builders/[id]`: Builder Passport
- `/robots.ts`: disallow all

Wallet adapter with Phantom, memory-only access token and httpOnly refresh cookie.

### 3.6 Documentation

Present: `README.md`, `DEVELOPMENT_STATUS.md`, `docs/ARCHITECTURE.md`,
`docs/API_SPEC.md`, `docs/DATABASE_SCHEMA.md`, `docs/SECURITY.md`,
`docs/INTEGRATIONS.md`, `docs/SMART_CONTRACTS.md`, `docs/RUNBOOK.md`,
`docs/WALLET_MATRIX.md`, `docs/DECISIONS.md`, phase reports 0-5, and ADR-0001 to
ADR-0017.

---

## 4. Specification conformance

Status key: **Implemented**, **Partial**, **Missing**, **Blocked**.

| Spec | Module | Status | Evidence | Principal gaps |
|---|---|---|---|---|
| 2.1 | Project Registry | **Partial** | `apps/projects`, founder/admin dashboards | no `ProjectMember`/team roles, no socials beyond `website`, no category listing/management endpoint (categories must be seeded), no transition sets `under_review` |
| 2.2 | Proof-of-Build | **Partial** | roadmaps, milestones, criteria, submissions, evidence types | no `deliverables` or `required_evidence_types` in the criteria template |
| 2.3 | Automated Proof Engine | **Partial** | `apps/proof_engine`; GitHub/Solana/document/deployment validators; append-only records | no AI assistant, no sandboxed test execution, no expected-response/required-section checks |
| 2.4 | Human Reviewer System | **Mostly** | R>=2, no reassignment after verdict, expiry, disputes, conflict declarations | no `request clarification`, no `ReviewRound` model |
| 2.5 | On-chain Registry | **Implemented** | 6 PDAs, 17 instructions, 19 tests | unaudited; assigned reviewers max 5; PDA seeds differ from the proposal (documented) |
| 2.6 | Builder Passport | **Partial** | `apps/passport`, append-only `BuilderContribution` ledger, proven GitHub repos | read-only; no `ProjectMember`/contributor roles beyond founder, no builders index, no social links |
| 2.7 | Treasury Transparency | **Partial (D3=B)** | declared wallet, SOL balance, recent signatures | no token balances, allocation, vesting, unlock schedules, transaction rows |
| 2.8 | Project Pulse | **Partial** | `apps/project_pulse`; 6-hour Celery collection; public API/UI | no streaming, alerts, notifications or project update posts |
| 3.1 | Jupiter Studio launch | **Blocked** | `docs/GATE_S_REPORT.md` | Gate S not satisfied; no Devnet support documented; Beta |
| 3.2 | Jupiter Swap / trading | **Missing** | none | no swap client, no Trade tab, no `SwapTransaction` |
| 4 | Frontend experience | **Partial** | 7 routes, dashboards | no Explore, Proof-of-Build, Builders index, Activity; no project tabs; no Trade |
| 5 | Backend architecture | **Implemented** | modular monolith | app names differ from the suggested list (`integrations`, `decision_pages`, `passport`); acceptable |
| 6 | Wallet authentication | **Implemented** | SIWS, nonce, replay, cookies | manual Phantom matrix still untested |
| 7 | Database design | **Partial** | 50 tests, migrations | many required models absent (see §7) |
| 8 | Security | **Partial** | throttles, headers, noindex, append-only logs | see §6 |
| 9 | Product/legal boundaries | **Respected** | Devnet, noindex, no sales, no custody | none |
| 10 | Recorded ADRs | **Respected** | ADR-0007 enforced in code | D3=B is a recorded deviation from the spec's default A |
| 11 | Gate S | **Investigated, not satisfied** | `docs/GATE_S_REPORT.md` | see report |
| 12 | Roadmap | **Phases 0-5 done; 6-8 not** | none | automated proof engine (spec Phase 3) is the major omission |
| 13 | Testing | **Partial** | 50 + 19 + 5 tests | CI now runs the full backend suite; not yet executed remotely; no browser E2E |
| 14 | Documentation | **Partial** | see §9 | 6 required documents absent |

---

## 5. Architectural conflicts and decisions required

### C1. Criteria ownership versus milestone deliverables

ADR-0007 makes criteria **admin-published templates**, fixed at milestone
creation. The specification's example implies founder-authored, milestone-specific
criteria. ADR-0007 is authoritative per the specification, so no change is
proposed to criteria authorship.

However, the specification also requires each milestone to carry **deliverables**
and **required evidence types**, which do not exist. Both can be added without a
program change by publishing a new criteria-template version whose content
(hash + URI) includes deliverables and required evidence types. This preserves the
existing trust model: the founder still selects an admin-published template and
cannot change it after submission.

**Decision needed:** confirm that deliverables and required evidence types belong
inside the versioned criteria template. Recommended: yes.

### C2. "Request clarification" verdict

The program supports only `verify` and `reject` (`Decision::Verify` /
`Decision::Reject`). The specification requires `request clarification` as a
third verdict. Options:

- **A. Off-chain semantic:** keep the program unchanged; a reviewer rejects with a
  comment and the admin expires or the founder resubmits. This is not a distinct
  verdict and would not satisfy the specification literally.
- **B. Program change:** add a third verdict and a `changes_requested` milestone
  state, with an ADR amendment, program upgrade and new tests.

**Decision needed.** Do not implement B silently; it changes ADR-0007's state
machine and requires an explicit amendment.

### C3. Evidence taxonomy versus storage

The model allows `repo`, `document`, `url`, `file`. The specification enumerates
fourteen evidence types. The deterministic Proof Engine needs machine-readable
types to choose a validator. Recommended: expand an **off-chain** evidence-type
enum (and keep the current four storage kinds as a storage category). No program
change is needed because the on-chain record is the hash/URI tuple.

### C4. Reviewer conflict declarations

`docs/SECURITY.md`, `docs/DECISIONS.md` and `docs/SMART_CONTRACTS.md` all state that
reviewer independence depends on conflict declarations, but no model or workflow
exists. This is a documented promise that the code does not keep. It can be added
entirely off-chain and append-only.

### C5. Project status model

The specification lists one status sequence (Draft, Submitted, Under review,
Approved, Rejected, Active, Suspended, Completed). The implementation splits this
into `application_status` and `lifecycle_status`, which is a reasonable model, but
no code path sets `under_review`: `submitted` is the effective review queue, while
`decide_project` accepts either value.

**Decision needed:** either add a transition to `under_review` when an admin opens
an application, or document that `submitted` means "awaiting decision" and remove
the unused state from the public vocabulary.

### C6. D3 is `B`, not the specification default `A`

`docs/DECISIONS.md` records D3 = B (basic declared-wallet view). This is a product
owner decision and is implemented. It should remain visible as a deviation from the
specification's stated default rather than silently treated as spec-compliant.

### C7. D2 wording versus Gate S

D2 records "A. Jupiter Studio API (preferred, not implemented)". The Gate S report
shows that Devnet support is undocumented and the API is Beta. "Preferred" must not
be read as "approved".

---

## 6. Security and trust findings

### S1. Test Redis configuration: **resolved 2026-11-28**

The authenticated API tests previously hard-coded `redis://127.0.0.1:6380/15`.
The CI workflow provisions Redis on `6379`, so ten authenticated-API tests errored
in CI and inside the Compose API container.

Resolution:

- `apps/common/support.py` provides `test_redis_url()`, which uses
  `TEST_REDIS_URL` when set, otherwise the configured `REDIS_URL`, and always
  switches to database 15. No port is hard-coded.
- `test_auth_api.py` and `test_phase0_flow.py` now use it.
- CI sets `TEST_REDIS_URL=redis://127.0.0.1:6379/15` and runs
  `python manage.py test`: the **full** backend suite.

Verified on 2026-11-28: 114 passed on the host against CI-equivalent Redis and 114
passed inside the Compose API container. The workflow is green on GitHub (run
`46185004031`).

A second first-run CI failure was also fixed: the indexer `tsconfig.json` included
`tests/**/*.ts` while `rootDir` was `src`, so `tsc` failed. The build config now
compiles only `src`; tests run through `tsx` (`npm test`). Both pass locally and in
the green CI run.

### S2. Reviewer independence: **declarations implemented 2026-11-28**

An append-only conflict-of-interest declaration is now required for each reviewer
and round before a verdict can be prepared, and a declared conflict blocks the
verdict. The declaration is linked to the published `Review`; public output shows
that a declaration exists without publishing its free-text details.

Residual: a reviewer can still make a false declaration. The platform cannot prove
independence cryptographically; it can only record and publish the declaration.

### S3. Evidence preservation is incomplete

Evidence is a URI plus SHA-256. There is no object storage, no binary upload, no
content-addressed store, no malware scan and no separate-origin download. The
specification's "preserve the original evidence" is therefore only satisfied for
externally hosted references.

### S4. Proof Engine will need an SSRF-safe fetcher

The current GitHub client is safe by construction: it accepts only `github.com`
URLs and calls `api.github.com` with a parsed owner/repo. A future deployment or
document validator must add private-IP blocking, redirect restrictions, timeouts,
response-size limits and content-type checks before fetching any project-supplied
URL.

### S5. Program and key management

The Devnet program is unaudited. The deploy/admin authority is a single local
keypair. This is permitted only under the Devnet-only boundary; multisig and audit
remain preconditions for any Mainnet step.

### S6. Known, documented residuals

- Access token lives in memory; an XSS can use it while the tab is open.
- CSP defines `frame-ancestors`, `object-src` and `base-uri` but not `script-src`.
- Mainnet reads fall back to the public RPC unless configured.
- Phantom has not been exercised by a human; `docs/WALLET_MATRIX.md` is honest
  about this.
- No streaming, alerts, rankings or discovery feeds.

### S7. Positive controls already present

- SIWS domain/nonce/expiry/chain binding, single-use nonce, Ed25519 verification.
- Rotating refresh tokens with reuse detection and family revocation.
- httpOnly refresh cookie, memory-only access token.
- Object-level checks on founder/admin/reviewer paths.
- Append-only `Review` and `AuditLog` with model-level mutation guards.
- R >= 2 enforced at API and public payload level; program validates `1 <= R <= N`.
- No private keys or seed phrases are requested or stored.
- `.env` is git-ignored; `.env.example` contains no secrets.
- `noindex` and a visible Devnet banner.

### S8. RPC API keys in INFO logs: **resolved 2026-11-28**

The live Pulse run showed `httpx` INFO logs printing full RPC URLs, including a
Helius `api-key` query parameter. The `httpx` and `httpcore` loggers are now pinned
to `WARNING`, and a regression test asserts it. No key was committed.

---

## 7. Data model gaps

Present: `User`, `Wallet`, `SignInChallenge`, `RefreshToken`, `FounderProfile`,
`ProjectCategory`, `Project`, `ProjectApplication`, `Roadmap`, `Milestone`,
`MilestoneSubmission`, `VerificationCriteria`, `Evidence`, `EvidenceValidation`,
`Reviewer`, `ReviewerAssignment`, `ReviewerConflictDeclaration`, `Review`,
`Dispute`, `GitHubAccount`, `GitHubProofChallenge`, `TokenCache`,
`BlockchainTransaction`, `ProcessedSignature`, `IndexerCursor`, `SignedIntent`,
`ProjectMetric`, `AuditLog`, `BuilderContribution`.

Absent or incomplete relative to the specification:

| Required model | Status |
|---|---|
| `DeveloperProfile` | absent (Builder Passport is derived) |
| `ProjectMember` | absent |
| `MilestoneCriteria` (separate per-milestone) | replaced by `VerificationCriteria` templates per ADR-0007 |
| `ReviewRound` | absent (round is an integer) |
| `BuilderContribution` | append-only `passport.BuilderContribution` ledger (founder role; contributor reserved) |
| `GitHubRepository` | `GitHubAccount` covers the project link; no per-repo record |
| `TreasuryWallet`, `TreasuryTransaction` | not modelled; read on demand |
| `Token`, `Launch`, `LaunchProviderRecord` | absent |
| `SwapTransaction` | absent |
| `Notification` | absent |

---

## 8. Test and CI status

| Suite | Status |
|---|---|
| Backend (host, CI-equivalent Redis 6379) | **114 passed** on 2026-11-28 |
| Backend (Compose API container) | **114 passed** on 2026-11-28 |
| Backend suite in CI | runs the full suite; not yet executed remotely |
| Backend CI coverage | all apps (`python manage.py test`) |
| Anchor | 19 tests present; last recorded pass 2026-11-28 |
| Indexer | build passes; 5 tests passed 2026-11-28 |
| Web | production build passes 2026-11-28; no browser E2E |
| End-to-end | Devnet E2E recorded pass 2026-11-28 (`orbit-tools-devnet-e2e-10`) |
| CI remotely | **green** on 2026-11-28 (run `46185004031`) |

---

## 9. Documentation gaps

Required by the specification but absent:

- `docs/GATE_S_REPORT.md`: **now created** with this assessment.
- `docs/PROOF_OF_BUILD.md`
- `docs/EVIDENCE_VALIDATION.md`
- `docs/JUPITER_INTEGRATION.md`
- `docs/LAUNCH_PROVIDER.md`
- `docs/TRADING_ARCHITECTURE.md`
- `docs/DEPLOYMENT.md` (deployment currently lives in `RUNBOOK.md`)
- `API_DOCUMENTATION.md` (the repository uses `docs/API_SPEC.md`)

The three integration/launch/trading documents are deliberately deferred until the
provider decision, so they do not encode unverified assumptions. `API_SPEC.md` is
the maintained equivalent of `API_DOCUMENTATION.md`; the assessment recommends
standardising the name rather than duplicating content.

---

## 10. Recommended implementation sequence

The specification's Phases 0-5 are substantially complete, but its Phase 3
(Automated Proof Engine) was not the phase actually built in this repository. The
next work should close that gap and the trust-model gaps around it.

### Task 1: Trust hardening and CI repair (no program change unless C2-B is chosen)

- ~~Fix S1: make test Redis configurable, run the **full** backend suite in CI.~~
  **Done 2026-11-28.** Awaiting the first remote CI run.
- ~~Add `ReviewerConflictDeclaration` (append-only, required before a verdict).~~
  **Done 2026-11-28**, linked to the published Review.
- Decide and implement `request clarification` semantics (C2).
- Add `deliverables` and `required_evidence_types` to the versioned criteria
  template content (C1).
- ~~Expand the evidence-type enum; keep storage kinds separate (C3).~~
  **Done 2026-11-28** (15 semantic types; storage `kind` retained).
- Add `ReviewRound` as an off-chain read model for deadlines and expiry metadata.
- Document the project status model (C5).

### Task 2: Deterministic Proof Engine v1 (**done 2026-11-28**)

- `apps/proof_engine` with append-only `EvidenceValidation` and a structured report.
- GitHub validator: repository, commit, pull request, release and Actions run, with
  source URL, fetch time and caveats. Required-file and activity-as-proof checks are
  intentionally not treated as milestone proof.
- Solana validator: signature existence/success and account owner/executable state
  via the Helius server-side endpoint.
- Document validator: PDF text/metadata, SHA-256 integrity and availability.
  Required-section checks await structured criteria.
- Deployment validator: SSRF-guarded checks with public-IP enforcement, no
  redirects, timeouts and size caps. Expected-response checks await structured
  criteria.
- Celery orchestration with idempotency and an admin/reviewer re-run.
- Reviewer dashboard shows the report next to the evidence.
- Still deferred: the AI evidence assistant and sandboxed project-test execution.

### Task 3: Gate S closure and frontend parity

- Obtain written answers from Jupiter on Devnet/testnet support, API key access,
  Beta terms and third-party integrator terms. Gate S remains **not satisfied**
  until then.
- Frontend: add Explore, Proof-of-Build, Builders index and Activity; convert the
  project page to Overview / Roadmap / Proof-of-Build / Trade / Activity tabs with
  Trade disabled and explicitly labelled until Gate S.
- Do **not** build the Launch Engine or real trading.

### Deferred until explicitly approved

Project Pulse, Notifications, Treasury expansion, AI evidence assistant, launch
orchestration, swap execution, Mainnet, audit, multisig.

---

## 11. Blockers

| Blocker | Owner | Effect |
|---|---|---|
| Gate S: no documented Jupiter Studio/Swap Devnet support | Jupiter / product owner | launch and trading implementation cannot start |
| Jupiter API key and Beta/commercial terms | product owner | cannot probe authenticated Studio endpoints |
| Legal advice on token launches and publishing verdicts | product owner | no public pilot with named projects |
| Mainnet, audit and multisig approval | product owner | no production deployment |
| Phantom/manual wallet test | human | wallet matrix incomplete |
| Node 20 action deprecation warnings in CI | engineering | non-blocking; actions still run on Node 24 |

---

## Appendix: API surface (implemented)

Auth: nonce, verify, refresh, logout, me, admin role change.

Projects: list/create, detail, submit, admin decision, admin list, founder profile,
founder projects, manage, token mint, treasury declaration, public treasury read.

Milestones: roadmap create/update, milestone create, reviewer assignment, submit,
expire, criteria list/publish.

Reviews: reviewer registry, deactivate, verdict, assignments, disputes, admin
disputes.

Chain: pending intents, confirm intent, indexer ingest, indexer state.

Integrations: GitHub challenge/verify/status.

Proof Engine: milestone validation report (GET) and re-run (POST).

Project Pulse: project pulse report (GET) and admin collection queue (POST).

Decision pages: project and token.

Passport: builder by user ID (contributions, proven GitHub repos).

This inventory is derived from the URL configuration, not from intent documents.
