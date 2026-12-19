# Architecture

## Engines

| Engine | Present | Code |
|---|---|---|
| Trust | Yes | `apps/api/apps/{accounts,projects,milestones,evidence,reviews}`, `programs/project_registry`, `apps/indexer` |
| Proof Engine | Yes — deterministic v1 | `apps/api/apps/proof_engine` |
| Project Pulse | Yes — scheduled v1 | `apps/api/apps/project_pulse` |
| Intelligence | Yes — read-only | `apps/api/apps/{integrations,decision_pages,passport}` |
| Launch | No (Phase 6, Gate S) | future provider adapter |

Nothing in Trust imports Launch code. The Launch Engine does not exist yet.
A Devnet-only launch-provider adapter is a separate pilot (ADR-0022); it does not
close Gate S and does not enable mainnet launches.

## Request and chain flow

```
Wallet (Phantom)                Next.js                    Django API                 Solana Devnet
      |                            |                            |                          |
      |-- connect ---------------->|                            |                          |
      |-- signIn/signMessage ---->|-- nonce ------------------>|  Redis nonce (TTL)       |
      |                            |-- verify message+sig ----->|  Ed25519 + field checks  |
      |                            |<-- access + refresh -------|                          |
      |                            |                            |                          |
      |                            |-- create project --------->|  application_status      |
      |                            |-- submit application ---->|  Submitted               |
      |                            |-- admin decision -------->|  Approved + SignedIntent |
      |                            |<-- register intent --------|                          |
      |-- founder accepts -------->|-- accept intent ---------->|  chain_authority set     |
      |-- sign tx ---------------->|-- build/send transaction --------------------------->|
      |                            |-- confirm(signature) ----->|  getTransaction (RPC)    |
      |                            |                            |  checks program/signer    |
      |                            |                            |  records chain_* fields   |
      |                            |                            |                          |
      |                            |         Indexer polls signatures, re-reads accounts     |
      |                            |<-- POST /indexer/ingest ---|  ProcessedSignature      |
      |                            |                            |  IndexerCursor           |
```

## Proof-of-Build read model (Phase 3)

- Roadmaps group milestones into public delivery tracks; they are off-chain.
- A submission carries 1-10 evidence items. The first URI/hash is anchored on-chain;
  all items are stored off-chain and published. Each item records a storage `kind`
  and a semantic `evidence_type` (GitHub commit, Solana transaction, deployment URL,
  PDF, and so on).
- A reviewer must make an append-only conflict-of-interest declaration for the
  current round before a verdict can be prepared. A declared conflict blocks the
  verdict; the declaration is linked to the published `Review`.
- Reviewer comments are part of the append-only Review.
- Completion is verified published milestones divided by published milestones.
  Drafts and `R < 2` milestones are excluded; no weighting or composite score.
- Disputes are off-chain, append-only in their reason, and resolved by an admin; the
  on-chain verdict is never altered.

## Proof Engine (v1)

`apps/proof_engine` performs deterministic checks on submitted evidence and stores
append-only `EvidenceValidation` records.

- Dispatch by `evidence_type`: GitHub, Solana, document, deployment.
- GitHub checks use the allowlisted `api.github.com` client. Solana checks use the
  server-side RPC. Document and deployment checks use an SSRF-guarded HTTP fetcher
  (public IPs, ports 80/443, no redirects, timeouts and size caps).
- A confirmation of a milestone submission enqueues a Celery task via
  `transaction.on_commit`; admins and assigned reviewers can queue a re-run through
  the API.
- Reports expose checks, source, source URL and timestamps. They never change the
  milestone outcome and are not TrystSol verdicts.
- No AI, no project-code execution and no sandbox are present in v1.

## Project Pulse

`apps/project_pulse` records append-only observations about approved projects.

- Sources: TrystSol milestones, GitHub, deployment HTTP checks, declared Solana
  treasury, Jupiter token data and the on-chain project PDA.
- Statuses distinguish `observed`, `unverified_claim`, `estimated` and `missing`.
  Missing data is not a negative signal.
- Celery beat runs collection every six hours; admins can queue one project.
- Metrics are deduplicated per project/type/hour and never updated.
- Deployment checks reuse the Proof Engine SSRF guard.
- No streaming, alerts, ranking or scoring.

## Intelligence Engine (Phase 4)

- `apps/integrations`: Jupiter, GitHub and Mainnet mint clients. All server-side,
  read-only, Redis-cached and rate-limit aware.
- `apps/decision_pages`: assembles `reviewed` (Phase 3 payload) and
  `automated_sections`; each fact carries source, source URL, fetch time and caveat.
- `apps/passport`: derives the Builder Passport from verified milestones with at
  least two approvals.
- Project and token decision pages are separate routes; token-only pages state that
  no reviewed claims are attached.
- Jupiter/mint facts are Mainnet; the registry remains Devnet. Failures degrade to
  explicit unavailable facts.

### Treasury view (D3 B)

A project may declare a Devnet or Mainnet wallet. `apps/integrations/treasury.py`
reads the SOL balance and recent signatures through RPC, caches briefly, and returns
source, time and caveats. It is read-only and never moves funds; ownership is
declared, not proven.

## Trust decisions

- The **server prepares** metadata, PDAs and instruction arguments. It does not
  hold a signing key for user actions. Project registration is two-step: the admin
  registers, the founder accepts authority from their own wallet.
- Admin-published criteria templates are selected by the founder at milestone
  creation; submission carries evidence only.
- The **wallet signs**. The API confirms the transaction by fetching it from RPC
  and checking: success, program id, expected signer, expected PDA.
- The **program is authoritative** for project, milestone, reviewer and
  verification state. Postgres is the workflow and read model.
- The **indexer re-reads account state** after each successful transaction, keyed
  on `(signature, instruction_index)`. Phase 0 does not rely on program logs.
- `chain_*` fields are written only by confirmation or indexing. Workflow fields
  (`application_status`, `status`) are separate.

## Intent pattern

`SignedIntent` rows are server-prepared operations with a 15-minute TTL. They
carry the instruction, args, accounts, expected signer, and internal metadata
needed to update Postgres after confirmation. Pending intents can be recovered
after a page reload via `GET /api/chain/intents/pending/`.

## Indexer

Node 22 worker:

1. Read cursor from `GET /api/chain/indexer/state/`.
2. Fetch signatures for the program (newest first) and stop at the cursor.
3. Process oldest-first; skip failed transactions.
4. Fetch the transaction's account keys and their account data.
5. Decode `Milestone` / `Project` with an explicit Borsh reader (ADR-0009).
6. POST snapshots to Django; the server writes `ProcessedSignature` and advances
   `IndexerCursor` idempotently.

Backfill is tested by stopping/blanking and rerunning; the Devnet E2E does this
for real.

## Launch adapter (Devnet pilot)

`apps/launch` is a provider-neutral launch adapter. `apps/launch-bridge` is a
Node 22 sidecar that wraps the Meteora DBC TypeScript SDK.

```
Founder -> Django /api/launches/ -> LaunchProvider
        -> Node bridge -> unsigned DBC transaction
Founder signs with wallet + base-mint keypair
Founder -> /api/launches/<id>/submit/ -> bridge -> Devnet RPC
```

- The API never holds a key and never signs.
- The first provider is Meteora DBC, program ID
  `dbcij3LWUppWqq96dh6gJWwBifmcGfLSB5D4DuSMaqN` on Devnet and Mainnet.
- A launch needs an existing DBC pool config that permits new pools.
- The automatic migration keeper is mainnet-only; Devnet uses the manual migrator.
- `LAUNCH_PROVIDER=mock` is development-only and never touches a chain.
- See `docs/LAUNCH_ADAPTER.md` and ADR-0022.

## Deployment

Phase 1 standardises on Docker Compose (ADR-0010):

- `postgres`, `redis`, `migrate` (one-shot), `api` (Gunicorn), `worker`, `beat`,
  `web` (Next standalone) and `indexer`.
- Migrations and `collectstatic` run in the one-shot service; the API waits for it.
- A shared static volume is served by WhiteNoise.
- `SERVER_RPC_URL` (Helius) is server-only; the browser uses the public endpoint.
- The userspace Postgres/Redis fallback (ADR-0006) remains for machines without
  Docker; the standard path is Compose.

A PaaS deployment can reuse the same images and environment contract. The Anchor
toolchain is only needed where the program is built/deployed (WSL2 or CI).
