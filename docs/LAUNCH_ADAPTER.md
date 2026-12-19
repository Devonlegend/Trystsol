# Launch adapter (Devnet pilot)

**Status:** Meteora DBC provider implemented on Devnet. No mainnet launch.
Gate S remains open for Jupiter Studio.

## What this is

A provider-neutral token-launch adapter. The API builds an **unsigned**
transaction, the founder signs it, and the adapter submits and confirms it. The
server never holds a private key.

The first provider is **Meteora Dynamic Bonding Curve (DBC)** because its program
ID is the same on mainnet and Devnet and it is the primitive behind Jupiter
Studio and Believe:

```
dbcij3LWUppWqq96dh6gJWwBifmcGfLSB5D4DuSMaqN
```

See ADR-0022.

## Architecture

```
POST /api/projects/<id>/launches/        create a draft launch
POST /api/launches/<id>/build/           build unsigned DBC transaction
      -> Django LaunchProvider
      -> Node bridge (Meteora SDK)
      -> unsigned transaction + mint/config/pool + blockhash
POST /api/launches/<id>/submit/          submit signed transaction(s)
      -> bridge sends to RPC, confirms, returns signature
GET  /api/launches/<id>/status/          read DBC pool state
```

The founder must sign with:

- their creator/primary wallet
- the **base mint keypair**, which the client generates and keeps

The API only receives the base mint **public key**. Do not send a mint secret key
to the server.

## Provider interface

`apps/api/apps/launch/providers/base.py`:

| Method | Purpose |
|---|---|
| `capabilities()` | Provider, clusters, flow, caveats |
| `build(launch)` | Build an unsigned transaction and provider metadata |
| `submit(launch, signed_transactions)` | Send and confirm signed transaction(s) |
| `status(launch)` | Read provider/on-chain pool state |

Providers: `meteora_dbc` (default), `mock` (development only).

## API

Create a launch:

```bash
POST /api/projects/<project-id>/launches/
{
  "name": "Orbit Token",
  "symbol": "ORBIT",
  "description": "Optional",
  "base_mint": "<client-generated mint public key>",
  "config_address": "<optional; defaults to DBC_POOL_CONFIG>"
}
```

`uri` is optional. For normal users the `/launch` form does not show a metadata
URL field: the API generates `GET /api/launches/<id>/metadata.json` from `name`,
`symbol`, `description` and the project website, and uses that public URL as the
token metadata URI. Advanced API callers can still supply an explicit `uri`.

Build:

```bash
POST /api/launches/<launch-id>/build/
{}
```

Response includes `unsigned_transaction` (base64), `blockhash`,
`last_valid_block_height`, `required_signers`, `pool_address`, `base_mint`,
`config_address`.

Submit:

```bash
POST /api/launches/<launch-id>/submit/
{ "signed_transactions": ["<base64 signed transaction>"] }
```

Refresh:

```bash
GET /api/launches/<launch-id>/status/
```

A launch is `draft` → `awaiting_signature` → `confirmed` (or `failed`). The
founder can rebuild a `draft` or `failed` launch. Only the project founder and an
admin can read or manage it.

## What is linked automatically

- The `Launch` record is attached to the project.
- When a launch confirms, `project.devnet_token_mint` is set to the latest
  confirmed launch mint. The Mainnet-only `token_mint` field is not touched.
- The project manage payload includes `devnet_token_mint` and `devnet_launch`
  (mint, pool, provider, signatures).
- The project manage page shows the Devnet mint and links to pre-flight with the
  project slug and mint prefilled.
- The tokenomics panel prefills the Devnet mint and the DBC config's total supply.
  Buckets, wallets and vesting are still founder declarations and require admin
  approval.
- Proof-of-build remains separate: a launch does not create milestones,
  evidence, reviews or a completion record.

## Web UI

`/launch` (in the app shell) provides the founder flow:

1. choose a project
2. generate a base mint keypair in the browser
3. create the launch and build the unsigned transaction
4. sign with the connected wallet **and** the mint keypair
5. submit, confirm, and view the pool or transaction on Solana Explorer

The mint keypair lives only in the browser tab. Reloading before signing loses it;
rebuild the launch to generate a new mint. The server only receives the public
key.

## Setup

### Local host

```bash
cd apps/launch-bridge
npm install
npm run build

# choose a Devnet DBC pool config that allows new pools
export DBC_POOL_CONFIG=<devnet-pool-config>
export LAUNCH_BRIDGE_URL=http://127.0.0.1:8790
npm run serve
```

Django settings:

```env
LAUNCH_PROVIDER=meteora_dbc
LAUNCH_CLUSTER=devnet
LAUNCH_RPC_URL=https://api.devnet.solana.com
DBC_POOL_CONFIG=<devnet-pool-config>
LAUNCH_BRIDGE_URL=http://127.0.0.1:8790
```

### Docker Compose

The `launch-bridge` service is included. The API receives
`LAUNCH_BRIDGE_URL=http://launch-bridge:8790`. Set `DBC_POOL_CONFIG` in `.env`.
Do not set `LAUNCH_BRIDGE_URL` in `.env` to the host URL when using Compose.

### CLI instead of HTTP

If `LAUNCH_BRIDGE_URL` is empty, the adapter runs:

```bash
node apps/launch-bridge/dist/cli.js build-pool
```

and pipes JSON to stdin. Set `LAUNCH_BRIDGE_COMMAND` to override.

## Pool config

A launch needs an existing DBC `PoolConfig` that permits new pools. Devnet has
many configs, including legacy ones that reject new pools. Reject conditions
include:

- `BaseFeeMode.RateLimiter` (deprecated)
- `MigrationOption.MET_DAMM` (deprecated for new configs)
- less than 10% locked migrated liquidity
- mint-authority token update options on a non-transfer-hook config

A Devnet config verified on 2026-12-19:

```
12kE9mqwHiL8o1apce1JwAv8TGssrDj1npALmpYjdQ9H
```

It uses SOL as quote mint, 6 token decimals, immutable token update authority,
100% permanently locked migrated liquidity, 1B fixed supply, and permits new
pools. Set it as `DBC_POOL_CONFIG` in `.env` (or pass `config_address` per
launch; the `/launch` form exposes this as an optional advanced field with the
server default as fallback). The verified Devnet launch built with it:

- mint `2yjDm4dS2himRwi4Xg1TrJu2t8MpUkjy45UYo1PrvCzM`
- pool `J9STbbDoHnWzvrjoi7WbY4aQas8RmCaLMXiWQgcnc22a`
- tx `6pN59vCyJM5WdabZgg5YVCtT7Ft2C5gKwd8oRb7cDtuy4No34EmBeXPjiK1VErEUTSUaVn2ksefd4Y25oRaQNTE`

Create a fresh config with the DBC SDK/CLI if this one ever stops accepting new
pools. The adapter returns the provider error if the config rejects the pool.

## Devnet caveats

- The auto-migration keeper runs on **mainnet only**. Use the manual migrator for
  a Devnet pool that reaches its graduation threshold.
- Devnet tokens are not real and Devnet can reset.
- This adapter does not make Jupiter Studio Devnet-capable and does not close
  Gate S.
- The mock provider must never be used for a real launch.

## Tests

```bash
cd apps/api
python manage.py test apps.launch
cd ../launch-bridge
npm test
npm run build
```

`npm test` runs the bridge unit tests (5 tests, no network). CI has a dedicated
`launch_bridge` job that runs `npm ci`, `npm test` and `npm run build`.
