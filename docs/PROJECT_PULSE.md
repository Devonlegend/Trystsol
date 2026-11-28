# Project Pulse

**Date:** 2026-11-28
**Status:** Scheduled v1 implemented. Streaming and real-time alerts are out of
scope. Devnet/staging only.

---

## 1. Purpose

Project Pulse periodically records observable project activity so users can see
what is happening between milestone submissions. It distinguishes:

- **observed** facts read from a source,
- **unverified founder claims** (for example treasury wallet ownership),
- **estimated** data (reserved, not currently produced),
- **missing** data (the source was unavailable or not configured).

Missing data is **not** a negative signal. Pulse is not a score, ranking,
endorsement or safety rating.

---

## 2. Sources

| Metric | Source | Notes |
|---|---|---|
| `milestone_progress` | TrystSol database | verified/total/overdue; drafts excluded |
| `github_activity` | GitHub REST API | 30-day commit count (capped at 100), stars, forks, open issues, pushed-at |
| `deployment` | Direct HTTP fetch | reachability, status, content type and body digest |
| `treasury` | Solana RPC | declared SOL balance and recent transaction count |
| `treasury_claim` | Project declaration | wallet + chain, marked `unverified_claim` |
| `token` | Jupiter Token/Price + Mainnet RPC | symbol, price, liquidity, holders, mint/freeze authority |
| `onchain_registry` | Solana RPC | project PDA existence, owner and executable flag |

Every metric records `source`, `source_url` (where applicable), `observed_at`,
`data_origin` and caveats.

---

## 3. Scheduling

- Celery beat runs `apps.project_pulse.tasks.run_project_pulse` every **6 hours**.
- It observes up to 100 approved projects per run.
- Admin can queue one project with `POST /api/projects/<slug>/pulse/`.
- Metrics are append-only and deduplicated by project, metric type and hour. A
  rerun in the same hour does not create a duplicate.

A collector failure is recorded as `missing` with the error reason; it does not stop
the other collectors or the scheduler.

---

## 4. API and UI

`GET /api/projects/<slug>/pulse/` is public for approved projects and returns the
latest metric per type:

```json
{
  "project": {"id": "...", "slug": "orbit-tools", "name": "Orbit Tools"},
  "status": "observed",
  "metrics": [
    {
      "metric_type": "github_activity",
      "status": "observed",
      "value": {"commits_since": 12, "stars": 4, "open_issues": 1},
      "source": "GitHub REST API",
      "source_url": "https://github.com/example/orbit",
      "observed_at": "...",
      "data_origin": "devnet",
      "caveats": ["Repository activity is not proof of meaningful progress."]
    }
  ],
  "notice": "Project Pulse shows observations, not endorsements..."
}
```

The project page renders these as a **Project Pulse** panel with a status badge per
metric, a source link, a timestamp and caveats.

The overall `status` is `pending` before the first collection, `missing` when every
metric is missing, `partial` when some are missing, and `observed` otherwise.

---

## 5. Data model

`project_pulse_metric` (append-only):

| Field | Meaning |
|---|---|
| `project` | FK |
| `metric_type` | milestone_progress, github_activity, deployment, treasury, treasury_claim, token, onchain_registry |
| `status` | observed, estimated, missing, unverified_claim |
| `value` | JSON observation |
| `source`, `source_url` | provenance |
| `observed_at` | when the observation was made |
| `data_origin` | simulated, devnet, mainnet |
| `caveats` | JSON list |
| `dedupe_key` | project + type + hour, unique |

`save()` rejects updates and `delete()` raises.

---

## 6. Security

- Deployment checks use the same SSRF guard as the Proof Engine: HTTP(S), public
  IPs, ports 80/443, no redirects, timeouts and size caps.
- RPC API keys are never logged: the `httpx` and `httpcore` loggers are pinned to
  `WARNING`.
- Founders can declare a deployment URL and treasury wallet, but ownership is not
  proven and is labelled.
- Pulse does not hold, move or value funds. Token prices are external observations.

---

## 7. Not implemented

- Streaming or real-time alerts.
- Notifications when a deployment goes down or GitHub activity stops.
- Full treasury accounting, token balances or valuations.
- Project-authored update posts.
- Deployment correctness, security or uptime SLAs.
- Liquidity venues beyond what Jupiter reports.
- Ranking, scoring or discovery feeds.

These are deliberate boundaries, not hidden claims.
