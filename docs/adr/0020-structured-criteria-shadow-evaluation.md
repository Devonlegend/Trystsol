# ADR-0020: Structured criteria and shadow-mode evaluation

- **Status:** Accepted (2026-12-01)
- **Date:** 2026-12-01

## Context

Proof-of-build reviewers decide whether a milestone was met. That decision is a
bottleneck and a social-engineering target: a reviewer can be bribed, phished,
impersonated or simply run out of time. The Proof Engine v1 already records
objective evidence checks, but it deliberately does not decide anything.

The limiting factor is not the reviewer. It is that a criteria template is a hash
and a URI. No machine can evaluate an opaque document, so a human must perform the
mapping from evidence to acceptance criteria on every round.

Automating the reviewer without changing the criteria would only move trust: a bot
would have to trust a document, an LLM or another person. That is not an
improvement.

## Decision

1. **Criteria may carry a structured spec** (schema 1). It lists deliverables,
   evidence types and deterministic predicates. The canonical hash of the
   normalised spec is the published `criteria_hash`, and the milestone copies the
   spec and hash at creation. The evaluated rule therefore cannot drift from the
   on-chain commitment.
2. **Evaluation is deterministic and shadow-only.** The evaluator binds each
   predicate to submitted evidence and produces `verify`, `reject` or
   `inconclusive`. It writes an append-only `CriteriaEvaluation` record and never
   changes `Milestone.status`, submits a verdict or signs anything.
3. **Unknown is not a pass.** A source error or missing data produces
   `inconclusive`. A deliverable fails only when a predicate definitively fails.
4. **Human review remains authoritative in this version.** The report compares the
   machine recommendation with the human outcome per round. Agreement is `null`
   while review is pending, so pending work is not counted as a mismatch.
5. **Predicate coverage grows incrementally.** Schema 1 covers evidence presence,
   GitHub, Solana, HTTP and document checks. Sandboxed tests, reproducible builds,
   threshold attestors and on-chain automation are separate decisions.

## Consequences

- The product keeps its "facts, not scores" position: a recommendation is a
  criteria outcome, not a safety rating.
- Admins must author machine-checkable criteria for automation to be possible.
  Subjective criteria remain human-only until operationalised.
- The shadow data shows where the evaluator and reviewers disagree before any
  verdict is delegated to code.
- A later ADR is required before an automated attestor may finalise a milestone,
  including key custody, threshold policy and dispute handling.
