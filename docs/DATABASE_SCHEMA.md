# Database Schema: Phase 0

Postgres 17. UUID primary keys unless stated. Migrations are reversible where the
operation allows it. `Review`, `AuditLog` and `BuilderContribution` are append-only
in code.

## accounts

**accounts_user** (custom model from day one)
`id` UUID PK · `display_name` · `role` (`founder|reviewer|admin`) · `is_active` ·
`is_staff` · `is_superuser` · `last_login` · `created_at` · `updated_at`.
No password login; SIWS only. `USERNAME_FIELD = id`.

**accounts_wallet**
`id` · `user` FK · `address` char(44) unique · `is_primary` · `linked_at`.
Unique (`user`,`address`).

**accounts_signin_challenge**
`id` · `nonce` unique · `domain` · `uri` · `chain_id` · `statement` ·
`issued_at` · `expires_at` · `consumed_at` · `wallet_address` · `request_ip_hash`.
Redis holds the authoritative single-use nonce; this row is the audit trail.

**accounts_refresh_token**
`id` · `user` FK · `token_hash` unique · `family_id` · `parent` FK self ·
`expires_at` · `revoked_at` · `replaced_by` FK self · `user_agent_hash`.
Reuse of a rotated token revokes the family.

## projects

**projects_founder_profile**: `user` OneToOne · `display_name` · `bio` · `website`.

**projects_category**: `slug` unique · `name`.

**projects_project**: `founder` FK · `name` · `slug` unique · `description` ·
`website` · `deployment_url` (optional public deployment monitored by Pulse) ·
`category` FK · `application_status` (draft, submitted, under_review,
approved, rejected) · `lifecycle_status` (active, completed, suspended) ·
`data_origin` (simulated, devnet, mainnet) · `review_notes` · `approved_at` ·
`approved_by` · `token_mint` (optional Mainnet mint) · `devnet_token_mint`
(confirmed Devnet launch mint) · `treasury_wallet` ·
`treasury_chain` (devnet/mainnet) · `onchain_project_pda` · `chain_authority` · `chain_signature` ·
`chain_slot` · `chain_lifecycle_status`. `chain_authority` is set only after the
founder accepts the on-chain authority transfer. Check constraints on all enums.

**projects_application**: `project` FK · `submitted_at` · `reviewed_at` ·
`reviewer` · `decision` (pending, approved, rejected) · `notes`.

## milestones

**milestones_roadmap**: `project` FK · `title` · `description` · `order` ·
`created_by` · timestamps. Off-chain grouping for milestones.

**milestones_verification_criteria**: `id` · `version` · `criteria_hash` · `criteria_uri` ·
`published_by` · `published_at` · `active` · `onchain_template_pda` · `chain_signature`.
Admin-published, versioned, immutable criteria. `version >= 1`.

**milestones_milestone**: `project` FK · `roadmap` FK (nullable) · `title` · `description` · `deadline` ·
`status` (draft, submitted, under_review, verified, rejected) · `current_round` ·
`required_approvals` · `criteria_template` FK · `criteria_hash` · `criteria_uri` ·
`criteria_version` · `created_by` · `onchain_milestone_pda` · `chain_signature` ·
`chain_slot` · `chain_status`. `required_approvals >= 1`, `current_round >= 0`.
Overdue is derived, not stored. Public output omits milestones with
`required_approvals < 2`.

**milestones_submission**: `milestone` FK · `round` · `evidence_hash` bytea(32) ·
`evidence_uri` ≤128 · `criteria_hash` bytea(32) · `criteria_uri` ≤128 ·
`submitted_by` · `submitted_at` · `data_origin` · chain fields.
Unique (`milestone`,`round`), `round >= 1`.

## evidence

**evidence_upload**: `milestone` FK · `uploaded_by` · `file` (local media storage
under `evidence/<uuid><ext>`) · `original_filename` · `content_type` (sniffed) ·
`size_bytes` · `sha256` bytea(32) · `evidence_type` · `uri` · timestamps. Staged
uploads are private to the uploader/admin; attached uploads are public.

**evidence_evidence**: `submission` FK · `upload` FK (nullable) · `kind` (repo,
document, url, file) · `evidence_type` (github_repository, github_commit,
pull_request, github_release, github_actions, solana_transaction,
solana_program_id, deployment_url, api_endpoint, technical_documentation, pdf,
image, video, audit_report, other) · `uri` · `sha256` bytea(32) · `content_type` ·
`size_bytes` (≤25 MiB enforced in `clean`) · `data_origin`. `kind` is the storage
shape; `evidence_type` is what the item claims to be. Missing types derive from
`kind` for backwards compatibility.

## reviews

**reviews_reviewer**: `user` OneToOne · `wallet_address` unique · `approved_by` ·
`approved_at` · `active` · `onchain_reviewer_pda` · `chain_signature`.

**reviews_assignment**: `milestone` FK · `reviewer` FK · `assigned_by` ·
`assigned_at` · `revoked_at` · `chain_signature`. Unique (`milestone`,`reviewer`).

**reviews_dispute**: `review` FK · `filed_by` · `reason` · `status`
(open/upheld/rejected) · `resolution` · `resolved_by` · `resolved_at`. The reason is
append-only; only resolution fields change.

**reviews_conflict_declaration** (append-only): `milestone` FK · `reviewer` FK ·
`round` · `has_conflict` · `details` · timestamps. Unique
(`milestone`,`reviewer`,`round`); `round >= 1`. `save()` rejects updates;
`delete()` raises. A verdict requires a declaration for the current round, and a
`has_conflict = true` declaration blocks the verdict.

**reviews_review** (append-only): `milestone` FK · `submission` FK · `round` ·
`reviewer` FK · `conflict_declaration` FK (nullable for legacy rows) · `decision`
(verify, reject) · `comment` · `criteria_hash` · `data_origin` · chain fields.
Unique (`milestone`,`round`,`reviewer`). `save()` rejects updates; `delete()`
raises; the declaration must match the milestone, reviewer and round.

## chain

**chain_transaction**: `signature` · `instruction_index` · `program_id` · `slot` ·
`block_time` · `status` (pending, confirmed, failed) · `error` · `intent` ·
`object_type` · `object_id` · `payload` · `processed_at` · `data_origin`.
Unique (`signature`,`instruction_index`).

**chain_processed_signature**: (`signature`,`instruction_index`) unique · `slot` ·
`processed_at`.

**chain_indexer_cursor**: `name` unique · `last_signature` · `last_slot` ·
`updated_at`.

**chain_signed_intent**: `intent` · `object_type` · `object_id` · `payload` ·
`expires_at` · `consumed_at` · `data_origin`.

## integrations

**integrations_github_account**: `project` OneToOne · `linked_by` · `repo_url` ·
`repo_owner` · `repo_name` · `github_login` · `proof_method` · `verified_at` ·
`last_activity` JSONB · `activity_fetched_at`.

**integrations_github_challenge**: `user` · `project` · `repo_url` · `repo_owner` ·
`repo_name` · `nonce` unique · `message` · `expires_at` · `consumed_at`.

**integrations_token_cache**: `mint` unique · `name` · `symbol` · `payload` JSONB ·
`fetched_at` · `source`. Audit of the latest Jupiter snapshot; Redis is the hot cache.

## proof_engine

**proof_engine_validation** (append-only): `evidence` FK · `validator`
(github/solana/document/deployment) · `status`
(passed/failed/inconclusive/error/skipped) · `checks` JSONB (list of
`{key,label,status,detail}`) · `summary` · `source` · `source_url` ·
`fetched_at` · `dedupe_key` unique · `raw` JSONB · timestamps. `save()` rejects
updates; `delete()` raises. Re-validation appends a new row.

## project_pulse

**project_pulse_metric** (append-only): `project` FK · `metric_type`
(milestone_progress, github_activity, deployment, treasury, treasury_claim, token,
onchain_registry) · `status` (observed, estimated, missing, unverified_claim) ·
`value` JSONB · `source` · `source_url` · `observed_at` · `data_origin` ·
`caveats` JSONB · `dedupe_key` unique (project + type + hour) · timestamps.
`save()` rejects updates; `delete()` raises.

## common

**common_audit_log** (append-only): `id` · `actor` · `action` · `object_type` ·
`object_id` (≤128) · `metadata` JSONB · `created_at`.

## Additional pilot models

**preflight_wallet_label**, **preflight_wallet_label_proposal**,
**tokenomics_plan**, **proof_engine_criteria_evaluation** and **launch_launch**
record declared labels, declared allocation plans, shadow criteria evaluations and
the Devnet launch adapter. See ADR-0019, ADR-0020, ADR-0021 and ADR-0022.

## passport

**passport_builder_contribution** (append-only): `builder` FK User · `project` FK ·
`milestone` FK · `role` (founder; contributor reserved for team members) ·
`source` (`verified_milestone`) · `verified_at` · `chain_signature` ·
`chain_slot` · timestamps. Unique (`builder`, `milestone`, `role`); indexes on
(`builder`, `verified_at`) and (`project`). Created when a milestone becomes
`verified` with at least two approvals; backfilled for existing verified
milestones. Rows are never updated or deleted and carry no score.

## Deliberately absent

`DeveloperProfile`, `ProjectMember`, `ReviewRound`,
`SwapTransaction`, `Notification`, provider launch records for Jupiter Studio and
dedicated treasury transaction/allocation tables. (The Devnet funding sandbox adds
`funding_campaign`, `funding_campaign_tranche` and `funding_contribution`; it is
not a real-money escrow/treasury system.)


## funding (Devnet sandbox; see ADR-0025)

**funding_campaign**: `project` FK · `created_by` FK · `founder_wallet` ·
`fee_recipient` · `fee_bps` (default 200) · `launch` FK nullable ·
`title` · `description` · `goal_lamports` · `deadline` · `status` (draft, active,
refunding, completed) · `total_raised` · `total_released` · `total_fees` ·
`refund_votes` · `refund_pool` · `campaign_pda` · `vault_pda` · `chain_signature` ·
`chain_slot` · `data_origin` (devnet) · timestamps. Goal must be positive.

**funding_campaign_tranche**: `campaign` FK · `milestone` FK · `amount_lamports` ·
`order` · `released` · `released_at` · `release_approvals` · `released_amount` ·
`fee_amount` · `chain_signature` · timestamps. Unique (`campaign`, `milestone`) and
(`campaign`, `order`); amount positive.

**funding_contribution**: `campaign` FK · `contributor` FK · `contributor_wallet`
· `amount_lamports` · `contribution_pda` · `voted_refund` · `claimed` ·
`refunded_at` · `refund_lamports` · `chain_signature` · `chain_slot` ·
`refund_signature` · timestamps. Unique (`campaign`, `contributor_wallet`); amount
positive.
