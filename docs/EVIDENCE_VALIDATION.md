# Evidence Validation — Proof Engine v1

**Date:** 2026-11-28
**Status:** Deterministic v1 implemented. AI assistance and sandboxed integration
tests are **not** implemented.
**Scope:** `apps/api/apps/proof_engine`

---

## 1. Purpose

The Proof Engine collects a submitted evidence item, performs objective checks and
records the observations in an append-only validation record. It does **not** decide
whether a milestone is verified. Human reviewers still make that decision under
ADR-0007.

The engine is deliberately conservative:

- A passed check means an objective fact was observed (a commit exists, a
  transaction succeeded, a file hash matched).
- It does not mean the evidence satisfies the acceptance criteria.
- It never produces a TrystSol verdict, safety rating or investment signal.
- Every result records its source, source URL (where applicable), fetch time and
  caveats.

---

## 2. Triggering

1. **Automatically** after a milestone submission is confirmed on-chain. The chain
   confirmation path enqueues `apps.proof_engine.tasks.validate_submission_task`
   via `transaction.on_commit`, controlled by `PROOF_ENGINE_AUTO_VALIDATE`
   (default `true`).
2. **Manually** by an admin or an assigned reviewer:
   `POST /api/milestones/<id>/validation/` queues a fresh run for every round.
3. The report is read with `GET /api/milestones/<id>/validation/`.

Runs are idempotent per evidence, validator and evidence hash. `dedupe_key` is
unique; forcing a re-run appends a new record and preserves history.

---

## 3. Data model

`proof_engine_validation` (append-only):

| Field | Meaning |
|---|---|
| `evidence` | FK to `evidence_evidence` |
| `validator` | `github`, `solana`, `document`, `deployment` |
| `status` | `passed`, `failed`, `inconclusive`, `error`, `skipped` |
| `checks` | JSON list of `{key, label, status, detail}` |
| `summary` | Plain-language summary of what was observed |
| `source` | Human-readable source, e.g. `GitHub REST API` |
| `source_url` | Canonical resource URL |
| `fetched_at` | When the external read happened |
| `dedupe_key` | Unique idempotency key |
| `raw` | Selected raw observations (never full payloads) |

`save()` rejects updates and `delete()` raises. Re-validation creates a new row.

### Status derivation

| Condition | Overall status |
|---|---|
| Any check `failed` | `failed` |
| Else any check `error` | `error` |
| Else any check `skipped` | `inconclusive` |
| Else all checks `passed` | `passed` |
| No checks | `skipped` |
| No validation yet (report level) | `pending` |

---

## 4. Validators

### 4.1 GitHub (`github`)

Evidence types: `github_repository`, `github_commit`, `pull_request`,
`github_release`, `github_actions`.

Supported URLs:

- `https://github.com/<owner>/<repo>`
- `https://github.com/<owner>/<repo>/commit/<sha>`
- `https://github.com/<owner>/<repo>/pull/<n>`
- `https://github.com/<owner>/<repo>/releases/tag/<tag>` or `/releases/latest`
- `https://github.com/<owner>/<repo>/actions/runs/<id>`

Checks:

| Type | Objective checks |
|---|---|
| repository | exists; default branch; visibility; archived flag |
| commit | exists; message; timestamp; commit does not post-date the submission |
| pull request | exists; state; merged flag; draft flag; title |
| release | exists; draft vs published; timestamp |
| Actions run | exists; status; conclusion is `success`; head SHA |

The declared evidence type must match the URL shape. A repo URL declared as a
commit fails with `url_type`.

Limitations:

- Repository activity and commit counts are **not** treated as proof of progress.
- The engine does not evaluate code quality, test coverage or whether the work
  matches the milestone.
- GitHub may return 403/429; the client retries once and then records an error.
- Only `api.github.com` is called; user URLs are parsed, never fetched directly.

### 4.2 Solana (`solana`)

Evidence types: `solana_transaction`, `solana_program_id`.

Accepted references:

- raw base58 transaction signature
- raw base58 account/program address
- `https://explorer.solana.com/tx/<sig>` and `/address/<addr>`
- `https://solscan.io/tx/<sig>` and `/account/<addr>`

Checks:

| Type | Objective checks |
|---|---|
| transaction | exists; `meta.err is null`; slot; block time; required signers present; fee |
| program/account | exists; owner; executable flag (must be true); lamports; data length |

The validator uses the **server-side RPC** (Helius via `SERVER_RPC_URL`). It does
not inspect instruction semantics beyond what the RPC returns and does not prove
which instructions a program implements.

### 4.3 Document (`document`)

Evidence types: `pdf`, `technical_documentation`, `audit_report`, `image`, `video`.

Checks:

- reachable through the SSRF guard (HTTP 2xx)
- content type recorded
- SHA-256 of the fetched bytes matches `Evidence.sha256`
- PDFs: `%PDF-` signature, page count, metadata fields, text extraction (first 10
  pages). Scanned PDFs with no extractable text are `inconclusive`, not failed.
- images/videos: content-type prefix matches `image/` or `video/`
- other documents: UTF-8 text preview and length

The engine does not compare document text to criteria. Required-section checks need
structured criteria and are not part of v1.

### 4.4 Deployment (`deployment`)

Evidence types: `deployment_url`, `api_endpoint`, `other`.

Checks:

- reachable through the SSRF guard
- HTTP 2xx
- content type
- non-empty body
- API endpoints must return JSON
- body SHA-256 and server header recorded

Expected response content is **not** verified. That needs a structured acceptance
criterion (for example a JSON path and expected value) and is future work.
Controlled integration tests in a sandbox are **not** implemented.

---

## 5. SSRF and fetch security

All user-supplied URLs go through `apps/proof_engine/http.py`:

| Control | Implementation |
|---|---|
| Scheme | `http` and `https` only |
| Credentials in URL | rejected |
| Ports | 80 and 443 only |
| Host resolution | DNS resolved before the request; every address must be public |
| Private ranges | loopback, private, link-local, multicast, reserved and unspecified rejected |
| Redirects | not followed; a 3xx becomes a `failed` fetch check |
| Timeout | 10 seconds |
| Size cap | 10 MiB documents, 5 MiB default, 2 MiB deployments |
| Content type | recorded; media/API checks apply where relevant |
| User agent | explicit TrystSol user agent |

Residual risk: DNS resolution and the HTTP connection are separate operations, so a
DNS-rebinding race is theoretically possible. A future hardening step is a custom
transport that connects to the validated IP and pins the Host header. Evidence
content is treated as untrusted data; it is never executed.

The engine does **not** run project code, tests or containers in v1.

### 5.1 Stored uploads

A founder may upload evidence bytes to
`POST /api/evidence/milestones/<id>/upload/` (multipart `file`, optional
`evidence_type`). The upload is stored under `MEDIA_ROOT/evidence/<uuid><ext>`:

- maximum 25 MiB; empty files are rejected;
- the content type is sniffed from magic bytes, never trusted from the client:
  PDF, PNG/JPEG/GIF/WebP, MP4/WebM/MOV, UTF-8 text/JSON, or ZIP;
- SHA-256 is computed server-side and stored;
- the original filename is sanitised for display only and never used on disk;
- staged uploads are visible only to the uploader or an admin; once attached to a
  confirmed submission the file is public at `/api/evidence/u/<upload_id>/`;
- file responses set `X-Content-Type-Options: nosniff` and a sandbox CSP; only
  PDFs and raster images/videos are served inline, everything else is an
  attachment.

Deterministic validation reads stored uploads directly instead of fetching a URL,
and applies the same hash, PDF, media-type and text checks. The submission's
`Evidence.upload` FK links the attached file to its staged upload.

---

## 6. Report

`GET /api/milestones/<id>/validation/` returns:

```json
{
  "milestone_id": "...",
  "overall": "passed|failed|inconclusive|error|skipped|pending",
  "rounds": [
    {
      "submission_id": "...",
      "round": 1,
      "overall": "passed",
      "evidence": [
        {
          "evidence_id": "...",
          "kind": "repo",
          "evidence_type": "github_repository",
          "uri": "https://github.com/example/orbit",
          "filename": "",
          "sha256": "...",
          "status": "passed",
          "validator": "github",
          "summary": "...",
          "checks": [{"key": "exists", "label": "Repository exists", "status": "passed", "detail": "..."}],
          "source": "GitHub REST API",
          "source_url": "...",
          "fetched_at": "...",
          "validated_at": "..."
        }
      ],
      "notice": "..."
    }
  ],
  "notice": "Automated checks are objective observations..."
}
```

Access: admin, project founder and assigned reviewers. Running a re-check is
restricted to admins and assigned reviewers.

---

## 7. What this version deliberately does not do

- No AI summaries, criteria comparison or reviewer reports.
- No sandboxed execution of project tests.
- No expected-response / required-section matching.
- No binary evidence upload or malware scanning.
- No instruction-level Solana analysis beyond RPC account/transaction facts.
- No automatic milestone outcome change.
- No public publication of validation reports.

These are documented as future work; none of them are required to make a human
review safer today.

---

## 8. Tests

`apps/proof_engine/tests/` covers:

- SSRF guard: schemes, credentials, ports, private DNS/IP, public classification
- status precedence and report aggregation
- GitHub URL/type matching, missing resources, post-submission commits, draft
  releases, failed Actions runs
- Solana successful/failed transactions and non-executable accounts
- PDF hash/page checks, hash mismatch, safe-fetch failures
- deployment/API status and JSON checks
- idempotency, forced re-runs, append-only behaviour and pending reports

All tests use mocks; no external network calls are made.

---

## 9. Structured criteria evaluation (shadow mode, v2 slice 1)

V1 validates evidence in isolation. That is not enough to decide whether a
milestone was met, because the acceptance criteria are still a hash and a URI.
The first slice of v2 lets a criteria template carry a machine-readable `spec`
and evaluates it deterministically.

### 9.1 Spec shape

```json
{
  "schema": 1,
  "deliverables": [
    {
      "id": "contracts",
      "label": "Contracts deployed to Devnet",
      "required": true,
      "evidence_types": ["solana_transaction", "solana_program_id"],
      "predicates": [
        {"type": "solana.transaction_success", "evidence_type": "solana_transaction"},
        {"type": "solana.account_executable", "evidence_type": "solana_program_id"}
      ]
    }
  ]
}
```

- The spec is normalised (defaults filled) and hashed canonically. The admin
  publishes the template with `spec`; the derived `criteria_hash` is committed
  on-chain. A milestone copies both `criteria_spec` and `criteria_hash` at
  creation, so the evaluated rule cannot drift from the on-chain commitment.
- Legacy criteria without a `spec` keep the v1 human-only behaviour.

### 9.2 Binding and recommendation

- A deliverable is evaluated against submitted evidence whose `evidence_type` is
  in `evidence_types` (or all evidence when absent).
- A predicate may narrow the set with its own `evidence_type`.
- A predicate passes when at least one bound evidence item satisfies it.
  `error`/`inconclusive` is preferred over a definitive `failed`, so a transient
  source outage never becomes a rejection.
- A deliverable passes only when every predicate passes. Any failed predicate
  makes it fail.
- Recommendation: `verify` when every required deliverable passes, `reject` when
  any required deliverable fails, otherwise `inconclusive`.

### 9.3 Predicates (schema 1)

| Family | Predicates |
|---|---|
| Evidence | `evidence.present`, `evidence.type_is`, `evidence.uri_regex`, `evidence.hash_equals` |
| GitHub | `github.exists`, `github.pr_merged`, `github.actions_success`, `github.commit_before_submission`, `github.release_published` |
| Solana | `solana.transaction_success`, `solana.account_executable`, `solana.account_owner_is`, `solana.signer_is` |
| HTTP | `http.status_equals`, `http.status_2xx`, `http.content_type_in`, `http.json_path_equals`, `http.body_contains` |
| Document | `document.hash_matches`, `document.contains_text` |

All URL predicates reuse the SSRF guard in `proof_engine/http.py`. GitHub and
Solana reads reuse the server-side clients.

### 9.4 Shadow mode

- `CriteriaEvaluation` rows are append-only and idempotent per
  `(submission, evaluator version, spec hash)`.
- The evaluator never writes `Milestone.status` or submits a verdict.
- The report includes, per round, the machine recommendation, the per-deliverable
  predicate observations, and `agreement` against the human outcome. Agreement is
  `null` while review is pending, so pending work is not counted as a mismatch.
- `GET/POST /api/milestones/<id>/criteria-evaluation/` exposes and queues it.
- `python manage.py criteria_shadow_report` summarises agreement across projects;
  `--dry-run` uses existing records only.

### 9.5 Not in slice 1

- No automatic verdict submission or attestor key (slice 2, §10).
- No sandboxed project-test execution or reproducible-build verification.
- No challenge window, slashing or on-chain automation policy.
- No AI judgement. The evaluator is deterministic and open to inspection.

---

## 10. Automated attestors (slice 2)

Slice 2 lets the deterministic evaluator finalise a milestone, but only when the
outcome is mechanically determined and an administrator has opted the milestone
in.

### 10.1 Policy

`Milestone.automation_mode` is `human`, `shadow` or `auto`:

| Mode | Behaviour |
|---|---|
| `human` | Existing human review only |
| `shadow` | Evaluation is recorded and compared, never submitted |
| `auto` | Eligible automated attestors prepare verdict intents |

Only an administrator can change the mode:
`GET/POST /api/milestones/<id>/automation/`.

### 10.2 Eligibility

Automation is blocked if any of these is true:

- the evaluation is missing, for a different round, or its spec hash does not
  match the milestone's frozen `criteria_hash`;
- the recommendation is `inconclusive`;
- any required deliverable or predicate is not `passed`/`failed`;
- the milestone is already finalised;
- there are fewer assigned automated attestors than `required_approvals`;
- every automated attestor already has a review or a pending intent for the
  round.

Blockers are returned as a list and recorded in the task result. An ineligible
milestone simply remains with human reviewers.

### 10.3 Flow

```
submission confirmed
  -> evidence validation
  -> criteria evaluation (verify/reject/inconclusive)
  -> automation policy (mode=auto + definitive + threshold)
  -> one milestone.verdict intent per automated attestor
  -> separate attestor_sign process: sign, send, confirm
  -> program finalises the milestone when required_approvals is reached
```

The server prepares intents and conflict declarations only. It never holds a
private key; `attestor_sign` reads keypair files from the environment. Before
signing a verdict, the signer independently re-checks the automation policy and
the evaluation recommendation, so a compromised API cannot make it sign an
ineligible verdict.

### 10.4 Setup

```bash
# 1. Create the automated reviewer rows and an admin-signed add_reviewer intent
python manage.py register_automated_attestor \
  --wallet <attestor-wallet> \
  --name "Attestor 1" \
  --admin-wallet <admin-wallet>

# 2. Sign pending intents (add_reviewer, assign_reviewers, verdicts)
ATTESTOR_KEYPAIRS='{"<wallet>":"/secure/attestor-1.json","<admin-wallet>":"/secure/admin.json"}' \
  python manage.py attestor_sign --loop --interval 15

# 3. Prepare the admin assignment intent for a registered milestone
python manage.py assign_automated_attestors \
  --milestone <milestone-id> \
  --admin-wallet <admin-wallet>

# 4. As admin: opt the milestone in
curl -X POST /api/milestones/<id>/automation/ -d '{"mode":"auto"}'
```

The signer command signs pending intents for the wallets whose keypairs it is
given, so the same process can complete the one-time admin setup when the admin
keypair is configured. Store admin keys separately from attestor keys where
possible.

Use at least two independently operated attestors. A single key is a single
point of failure.

### 10.5 Not in slice 2

- Automatic on-chain assignment and admin appointment (one-time human setup).
- KMS/HSM key custody, rotation and threshold signatures at the key layer.
- Optimistic challenge windows, bonds and slashing.
- Sandboxed test execution and reproducible-build verification.
- An on-chain automation policy; the program still sees ordinary reviewers.
