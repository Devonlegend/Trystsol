# Proof-of-Build

**Date:** 2026-11-28
**Status:** Implemented on Devnet. Deterministic evidence validation v1 is
implemented; AI assistance, deliverables/required-evidence metadata and
`request clarification` remain future work.

---

## 1. What it is

Proof-of-Build connects a token launch to verifiable delivery. A project publishes
a roadmap and measurable milestones, submits evidence, has objective checks run,
and then has independent reviewers decide the outcome. The result is published with
its on-chain record.

Verification means the published criteria were met for the submitted evidence. It is
not an endorsement, a safety rating or a guarantee of future delivery.

---

## 2. Lifecycle

```
Roadmap
  └── Milestone (criteria fixed at creation)
        ├── Reviewer assignment (R >= 2, no reassignment after a verdict)
        ├── Submission (round 1)
        │     ├── Evidence items (kind + evidence_type + URI + SHA-256)
        │     ├── Automated validation (GitHub / Solana / document / deployment)
        │     └── Human review (conflict declaration required)
        ├── Verified or Rejected
        ├── Stuck round expiry (admin)
        └── Resubmission (round 2, 3, ...; history preserved)
```

### Criteria

- Criteria templates are published by the admin, versioned and immutable
  (ADR-0007).
- A template may carry a structured `spec` (schema 1, deliverables + predicates).
  The canonical hash of the spec is the published `criteria_hash`; a milestone
  copies the spec and hash at creation so the evaluated rule cannot drift.
- The founder chooses an active template when creating a milestone; the program
  copies the criteria hash and URI into the milestone.
- Criteria cannot be supplied or changed at submission.
- Structured specs are evaluated deterministically in **shadow mode** only: the
  machine recommendation is recorded and compared with human review, never
  applied. See [EVIDENCE_VALIDATION.md](EVIDENCE_VALIDATION.md) §9.
- `required_evidence_types` is expressed per deliverable in the structured spec;
  richer deliverable metadata remains part of open product decision C1.

### Review

- A minimum of two required approvals (`R >= 2`) for a published verdict.
- A reviewer cannot review their own project.
- A reviewer must make an append-only conflict-of-interest declaration for the
  current round before a verdict can be prepared.
- A declared conflict blocks the verdict; the declaration is linked to the
  published review.
- No reviewer reassignment after a verdict in a round.
- A stuck round can be expired by the admin; history is preserved.
- Disputes are off-chain, append-only in their reason and resolved by an admin.
- An admin may opt a milestone into `automation_mode=auto`. The deterministic
  evaluator then prepares verdict intents for assigned, registered automated
  attestors; a separate key-holding signer submits them. The mode requires a
  definitive evaluation and at least `required_approvals` automated attestors.
  See `EVIDENCE_VALIDATION.md` §10 and ADR-0021.

### Evidence

Each evidence item carries:

- storage `kind`: `repo`, `document`, `url`, `file`
- semantic `evidence_type`: GitHub repository/commit/PR/release/Actions, Solana
  transaction/program ID, deployment URL, API endpoint, technical documentation,
  PDF, image, video, audit report, other
- URI and SHA-256
- content type and size where known
- submitter and submission timestamp through the round
- validation records

A new submission never overwrites an older round. The first evidence item's
URI/hash is anchored on-chain; all items are stored off-chain and published.

---

## 3. Automated validation

See [EVIDENCE_VALIDATION.md](EVIDENCE_VALIDATION.md) for the full design.

Summary:

- runs automatically after submission confirmation, and on demand by an admin or
  assigned reviewer
- GitHub, Solana, document and deployment validators
- append-only `EvidenceValidation` records with checks, source, source URL and
  timestamps
- strict SSRF guard for user-supplied URLs
- no AI and no code execution in v1
- validation status is advisory; it never changes the milestone outcome

---

## 4. On-chain record

The Anchor program stores the minimum verifiable state: project, milestone,
criteria hash/URI, evidence hash/URI, round, reviewer verdicts and verification.
Full evidence, comments and reports stay in PostgreSQL.

A hash proves that data has not changed relative to the recorded hash. It does not
prove that the underlying claim is true.

---

## 5. Current gaps

| Gap | Status |
|---|---|
| Deliverables / required evidence types in criteria | Open decision C1 |
| `request clarification` verdict | Open decision C2 |
| AI evidence assistant | Not implemented |
| Sandboxed project test execution | Not implemented |
| Expected-response / required-section checks | Not implemented |
| Binary evidence upload and malware scanning | Not implemented |
| Public display of automated validation reports | Not implemented (reviewer-facing only) |

---

## 6. Related documents

- [IMPLEMENTATION_ASSESSMENT.md](IMPLEMENTATION_ASSESSMENT.md)
- [EVIDENCE_VALIDATION.md](EVIDENCE_VALIDATION.md)
- [ARCHITECTURE.md](ARCHITECTURE.md)
- [SECURITY.md](SECURITY.md)
- [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md)
- [API_SPEC.md](API_SPEC.md)
- [ADR-0007](adr/0007-program-design-changes.md)
- [ADR-0014](adr/0014-proof-of-build-records.md)
