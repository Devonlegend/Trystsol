# Deploying TrystSol on Coolify (trystsol.xyz)

Target: Coolify-managed VPS with Traefik TLS, Docker Compose resource built from
`docker-compose.coolify.yml` at the repository root.

This is a **Devnet staging deployment** (program + funding sandbox on Devnet test
SOL). Mainnet / real-money flows remain out of scope.

## 1. DNS

Create these A records pointing at the Coolify VPS IP (remove AAAA unless IPv6 is
configured):

| Type | Name  | Value        |
| ---- | ----- | ------------ |
| A    | `@`   | `<VPS IPv4>` |
| A    | `api` | `<VPS IPv4>` |

Public URLs:

- Web: `https://trystsol.xyz`
- API: `https://api.trystsol.xyz` (health: `https://api.trystsol.xyz/api/health/`)

## 2. Push the deploy files

Coolify's Git integration deploys what is on GitHub. The working tree currently has
uncommitted changes, so commit and push at least `docker-compose.coolify.yml` and
`deploy/coolify/` before creating the resource (or paste the Compose file into a
**Docker Compose Empty** resource — see step 3).

Alternative without Git: in Coolify **+ New → Docker Compose Empty**, paste the
contents of `docker-compose.coolify.yml`. Note that build contexts (`./apps/api`,
`./apps/web`, …) need the repository present, so the Git-based resource is the
recommended path.

## 3. Create the Coolify resource

1. **+ New → Public Repository** (or your GitHub App) → `Devonlegend/Trystsol`.
2. **Build Pack:** Docker Compose.
3. **Base Directory:** `/`
4. **Docker Compose Location:** `/docker-compose.coolify.yml`
5. Save, then open **Domains** and add two mappings:

   | Service | Domain                      |
   | ------- | --------------------------- |
   | `web`   | `https://trystsol.xyz:3000` |
   | `api`   | `https://api.trystsol.xyz:8000` |

   The `:3000` / `:8000` suffix is the **internal container port**; the public URL
   stays standard HTTPS. Do not add domains for `postgres`, `redis`,
   `launch-bridge`, `worker`, `beat`, `indexer` or `migrate`.

6. **General → Build pipeline:** keep compose as-is. Build args for the web image
   (`NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SOLANA_RPC_URL`) are declared in the Compose
   file and can be overridden in the Environment Variables tab.
7. **Deploy.**

## 4. Environment variables

Coolify auto-creates every `${VAR}` referenced in the Compose file under the
resource's **Environment Variables**.

### Auto-generated secrets (Coolify `SERVICE_*` magic variables)

These are generated once by Coolify and persisted; do not hand-edit them after the
first deploy (changing `POSTGRES_PASSWORD` or `REDIS_PASSWORD` after volumes exist
requires resetting the volumes/credentials):

| Variable in Compose              | Purpose                                     |
| -------------------------------- | ------------------------------------------- |
| `SERVICE_PASSWORD_64_POSTGRES`   | Postgres password                           |
| `SERVICE_PASSWORD_64_REDIS`      | Redis `requirepass`                         |
| `SERVICE_HEX_64_DJANGOSECRET`    | Django `DJANGO_SECRET_KEY` (64 hex chars)   |
| `SERVICE_HEX_64_ACCESSTOKENSECRET` | JWT signing `ACCESS_TOKEN_SECRET`         |
| `SERVICE_HEX_64_INDEXERSECRET`   | Shared secret for indexer → API callbacks   |

### Defaults already set for `trystsol.xyz`

These have production defaults in the Compose file; override only if you change
domains or add a private RPC:

| Variable | Default | Notes |
| -------- | ------- | ----- |
| `DJANGO_ALLOWED_HOSTS` | `api.trystsol.xyz,api,localhost,127.0.0.1` | `api` allows the indexer's internal `http://api:8000` calls; `localhost` keeps the container healthcheck working. Do not use `*` (production guard rejects it). |
| `CORS_ALLOWED_ORIGINS` | `https://trystsol.xyz` | Must be `https://`. Add `https://www.trystsol.xyz` here if you add a www domain. |
| `SIWS_DOMAIN` | `trystsol.xyz` | Must match the browser origin exactly (no scheme). |
| `SIWS_URI` | `https://trystsol.xyz` | |
| `NEXT_PUBLIC_API_URL` | `https://api.trystsol.xyz` | **Build-time** for the web image; changing it requires a rebuild/redeploy. |
| `NEXT_PUBLIC_SOLANA_RPC_URL` | `https://api.devnet.solana.com` | Browser-visible public Devnet RPC. |
| `PUBLIC_API_BASE_URL` | `https://api.trystsol.xyz` | Used for stored evidence links. |
| `SERVER_RPC_URL` | `https://api.devnet.solana.com` | **Recommended:** set to a private Devnet RPC (Helius/QuickNode). Server-only, never exposed to the browser. |
| `MAINNET_RPC_URL` | `https://api.mainnet-beta.solana.com` | Set to a private RPC for reliable Mainnet pre-flight reads. |
| `JUPITER_API_KEY` | empty | Optional; server-side only. |
| `GITHUB_TOKEN` | empty | Optional; raises GitHub API limits for Proof Engine / Pulse. |
| `DBC_POOL_CONFIG` | `12kE9mqwHiL8o1apce1JwAv8TGssrDj1npALmpYjdQ9H` | Devnet Meteora DBC pool config (verified 2026-12-19). |
| `FUNDING_FEE_RECIPIENT` | `FLJpn8DRQmha59NcNu3Sf42JDqUQ5P9L7NonnsbdNUUZ` | Devnet sandbox fee recipient. |

All other optional variables (`LAUNCH_*`, `FUNDING_*`, cache TTLs, indexer
polling) default to the values in `.env.example`.

## 5. What the stack looks like

Services: `postgres`, `redis`, `migrate` (one-shot), `launch-bridge`, `api`
(Gunicorn, 3 workers), `worker` (Celery), `beat`, `indexer`, `web` (Next.js
standalone).

- **No host ports are published** except through Coolify's proxy for `web` and
  `api`. Postgres, Redis and launch-bridge are reachable only on the resource's
  internal Docker network.
- `migrate` runs `migrate --noinput && collectstatic --noinput` once, then exits.
  `api`, `worker` and `beat` wait for it to complete.
- Production guardrails are active (`DJANGO_ENV=production`): Django refuses to
  start with default/short secrets, wildcard/empty hosts, http CORS origins or a
  localhost SIWS domain. HSTS, secure cookies and SSL redirect are enabled;
  `SECURE_PROXY_SSL_HEADER` trusts Coolify's `X-Forwarded-Proto`.
- WebSocket/HTTP traffic terminates at Coolify's Traefik reverse proxy with Let's
  Encrypt certificates.

## 6. Post-deploy verification

```bash
curl -fsS https://api.trystsol.xyz/api/health/
curl -I https://trystsol.xyz/
```

Expected: API health JSON (`{"status":"ok", ...}`) and a 200 from the web app.
In Coolify, check that `api`, `web`, `worker`, `beat`, `indexer`, `launch-bridge`,
`postgres`, `redis` are running/healthy and `migrate` completed successfully.

Optional demo data (Coolify → resource → **Terminal** on the `api` container):

```bash
python manage.py seed_demo_showcase
python manage.py seed_demo_declarations
```

## 7. Backups and operations

Coolify → resource **Persistent Storage** shows the Compose-owned volumes
`pgdata`, `redisdata`, `staticfiles`, `media`. `media` holds uploaded evidence
files and must be backed up together with `pgdata`.

Manual backup from the VPS (run from Coolify's compose directory, or via the
`postgres` container terminal):

```bash
pg_dump -U trystsol -Fc trystsol > trystsol-$(date +%F).dump
```

Updates: push to the branch Coolify tracks and click **Deploy** (or enable
auto-deploy webhook). Changing `NEXT_PUBLIC_API_URL` or
`NEXT_PUBLIC_SOLANA_RPC_URL` requires a rebuild, which Coolify does on deploy.

## Notes / limits

- Devnet only. The on-chain program is unaudited; no real-money flows.
- Pages are `noindex` on Devnet/staging by design; `robots.txt` disallows crawling.
- Access tokens live in memory, refresh tokens in an `HttpOnly` cookie scoped to
  `/api/auth/` on `api.trystsol.xyz` (same site as `trystsol.xyz`, so `SameSite=Lax`
  works across subdomains).
- If you later add `www.trystsol.xyz`, update DNS, the Coolify domain on `web`,
  `CORS_ALLOWED_ORIGINS`, `SIWS_DOMAIN`, `SIWS_URI`, `PUBLIC_API_BASE_URL` and
  rebuild `web`.
