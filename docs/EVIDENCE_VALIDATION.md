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
