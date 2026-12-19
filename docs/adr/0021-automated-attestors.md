# ADR-0021: Opt-in automated attestors with a separate signer

- **Status:** Accepted (2026-12-01)
- **Date:** 2026-12-01

## Context

ADR-0020 introduced structured criteria and a deterministic shadow evaluator.
Human review remains the bottleneck and the social-engineering target. The next
step is to let the evaluator finalise a milestone when, and only when, the
outcome is mechanically determined.

Automating the decision introduces new risks: a buggy evaluator, a stolen
attestor key, a poisoned data source, or a compromised server. The design must
keep those risks separable and make the automation opt-in.

## Decision

1. **Opt-in per milestone.** `Milestone.automation_mode` is `human`, `shadow` or
   `auto`. Only an administrator can switch a milestone to `auto`; a founder can
   read the mode but cannot enable automation for their own project.
2. **Automated attestors are reviewers with `is_automated=True`.** They are
   ordinary reviewer wallets on-chain, so no program change is needed. The
   decision is submitted through the existing `verify_milestone` /
   `reject_milestone` instructions.
3. **A threshold is required.** The number of assigned automated attestors must
   meet `required_approvals` (the existing minimum is two). One compromised key
   is therefore not enough to finalise a milestone.
4. **Only definitive evaluations are eligible.** Automation is blocked unless:
   - the evaluation is for the current round and its spec hash matches the
     frozen milestone criteria hash;
   - the recommendation is `verify` or `reject`;
   - every required deliverable and predicate is `passed` or `failed` (no
     `inconclusive`, `error` or `skipped`);
   - the milestone is submitted or under review and has not already been
     finalised.
5. **The API never holds a private key.** The evaluation task prepares one
   `milestone.verdict` intent per eligible automated attestor, plus an append-only
   no-conflict declaration. A separate `attestor_sign` process, configured with
   keypair files, signs, sends and confirms the transaction. The API server cannot
   sign. The signer independently re-checks the automation policy and evaluation
   recommendation before signing a verdict.
6. **Admin setup remains a human step.** An administrator registers an automated
   reviewer, signs the `add_reviewer` intent, assigns the attestor to the
   milestone, and sets the mode to `auto`. Routine verdicts after that are
   automatic. Automating the admin appointment itself is a separate decision.
7. **Failures fall back.** Any inconclusive or errored evaluation, insufficient
   attestors or missing setup leaves the milestone with human reviewers and
   records the blockers on the decision.

## Consequences

- Routine verdicts can run without a human in the loop while criteria are
  objective.
- The trust surface moves from a bribed reviewer to the evaluator, the data
  sources and a threshold of attestor keys. Key custody (KMS/HSM, rotation) and
  independent evaluator operators remain operational requirements.
- The admin appointment and assignment are visible, auditable actions; they are
  not hidden inside the automation.
- Optimistic challenge windows, slashing, on-chain automation policy and
  sandboxed test execution remain future work.
