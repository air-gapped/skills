---
name: open-webui-valkey-websocket
description: |-
  Run Open WebUI on several pods with WebSockets and Valkey or Redis Sentinel at 1000+ users on Kubernetes: the Socket.IO + Redis frame-amplification bug and its `CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE` mitigation, every multi-pod env var, the model-icon performance history, the Helm chart's gaps (bundled Redis, no HPA, PDB, probes or sticky sessions), and known multi-pod issues.
when_to_use: |-
  Use for Open WebUI replicas, scaling, websocket disconnects, `WEBSOCKET_MANAGER` or `WEBSOCKET_REDIS_URL`, Helm and rolling updates, slow model icons or SSO avatars, or "we had to drop to one replica". Not for RAG and embeddings (`open-webui-embeddings`), the admin API (`open-webui-api`) or single-pod setups.
---

# Open WebUI multi-pod with Valkey Sentinel + WebSockets — operator reference

Target: deploying Open WebUI on Kubernetes with 3+ replicas, WebSocket support enabled, Valkey Sentinel for shared state and Socket.IO pub/sub, at 1000+ user scale. Sentinel is the topology — not a recommendation, just the operating reality.

Siblings in the `open-webui` plugin: driving configuration, users, and the model catalog through the REST API instead of the UI is **`open-webui-api`**; the RAG/embedding pipeline that multi-pod state has to keep consistent is **`open-webui-embeddings`**.

## Streaming frames and the chunk-size knob (#23733)

**At v0.11.1 and later, streaming frames carry deltas, not the full message.** Before v0.11.1 every token re-sent the whole accumulated message through Valkey pub/sub to every pod (O(N²) bandwidth, ~10,000× infrastructure-traffic amplification at 100 concurrent streams). That amplification is the most likely cause of "we had to turn off multi-pod and websockets" on any pre-v0.11.1 deployment. The GitHub issue stays closed won't-fix; the fix came from the v0.11.1 streaming rebuild. Mechanism, maintainer rationale and the unmerged PRs: `references/issue-23733.md`.

Full-message frames remain on current releases at **boundaries**: reasoning/solution/code-interpreter tag edges, tool-call steps, the start of a continued reply and completion — a handful per reply. Two earlier full-message paths are fixed; on the affected releases upgrade rather than tune:

- **A continued reply** (Continue response, or a reply resuming after a tool approval) re-sent the full message on every flush through v0.13.0. From v0.13.1 it sends one snapshot, then deltas.
- **Other tabs on the same chat** (a second tab, a reload, a viewer of a shared chat) received the accumulated reply about every 150 ms from v0.12.0 through v0.13.5, and every saved chat also published those copies to Valkey with no second tab open (#35445). Fixed in v0.14.0. `CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE` does not bound this path.

A reconnecting client reads a Redis-held resume snapshot (`REDIS_RESPONSE_STREAM_TTL`, default 3600s) instead of getting a full resend. From v0.14.0 the snapshot grows by appended events instead of full rewrites (#35446).

**Set the chunk size on every release:**

```bash
CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE=10
```

Default is `1` (emit on every token). It batches N tokens per emit, so it bounds emit frequency on current releases and the continued-reply path, and cuts legacy amplification ~N× on pre-v0.11.1. Use `20` for reasoning-heavy traffic; above that streaming looks chunky. Read at process start: restart pods after changing it.

## Triage table

| Symptom | Probable cause | Where |
|---|---|---|
| Multi-pod + WS works at 10 users, melts at 100+ on **<v0.11.1** | #23733 amplification — every token re-broadcast the full message via Valkey pub/sub; **fixed in v0.11.1** (streaming rebuild, commit `a1579a01f`) — frames now carry deltas | `references/issue-23733.md` |
| `/api/models` response is multi-MB; reconnect storms during rollouts | Pre-0.6.37 base64 model icons in `model.meta.profile_image_url` | `references/icons-thumbnails.md` |
| Cancelling a reply (`POST /api/v1/runs/{run_id}/cancel`; `/api/tasks/stop/{id}` before v0.14.0) does nothing across pods | Worker-local task tracking — fixed for Sentinel, and **fixed for RedisCluster too from v0.11.2** (#19840 / PR #29165); still broken on RedisCluster at v0.11.1 and earlier (#19840) | `references/known-issues.md` §#19840 |
| "Model not found" intermittent under load | `RedisDict.set()` race (DELETE + HSET non-atomic) — fixed in 0.8.x (#22734) | `references/known-issues.md` §#22734 |
| Login loop / 401 on session validation across pods | `WEBUI_SECRET_KEY` differs across replicas | `references/configuration.md` §Secrets — must be identical |
| Direct-connection chat hangs with `workers > 1` | WS lands on one worker, API request on another (#15162); fixed in v0.11.4 | `references/known-issues.md` §#15162 |
| Inflated active user count, never goes down | Pre-0.6.41 socket-pool counter; fixed via DB-backed heartbeat (commit `70948f880`) | `references/known-issues.md` §Inflated active user count |
| Sentinel readiness probe fails on 0.9.1 with `'coroutine' object is not callable` | #23987 — `pubsub()` regression; closed 2026-05-08, fix shipped in 0.9.4 | `references/known-issues.md` §#23987 |
| Admin pages take 30s to load after SSO migration | SSO avatar sync stuffs base64 into user records (#12325) | `references/icons-thumbnails.md` §SSO avatars |
| WS stable for hours, then mass disconnect after firewall idle | No TCP keepalive on Redis pool — set `REDIS_SOCKET_KEEPALIVE=True`, `REDIS_HEALTH_CHECK_INTERVAL=60` (added 0.9.0+) | `references/configuration.md` §Core Valkey/Redis |
| Migration races when several pods start at once (`Recreate` upgrade, scale-up) | Multiple pods running migrations simultaneously — set `ENABLE_DB_MIGRATIONS=false` on all but one | `references/configuration.md` §Database |
| Pods crash/500 mid-rollout on a version upgrade | **Rolling updates across a schema change are unsupported** — old and new pods cannot share a schema. Take the deployment down and replace all pods at once | this file, §Version upgrades |
| No live chat updates after enabling Valkey ACLs on 0.12.x; log shows `Redis denied publishing` / `Redis denied subscribing` | `WEBSOCKET_REDIS_ROOM_CHANNELS` (v0.12.0+ default) needs `+publish +subscribe +unsubscribe +ping` and channels `&socketio &socketio#*` | `references/configuration.md` §WebSocket-specific |
| Every Redis call fails with `No master found` under Sentinel | Pre-v0.12.1: a master name with capitals in `REDIS_URL` was lowercased, and the URL's credentials were not sent to password-protected Sentinels. Upgrade (≥v0.12.1) | `references/configuration.md` §Core Valkey/Redis |
| New browser connections hang after a Valkey blip, until the pod restarts | v0.12.3 regression with `retry_on_timeout` in `WEBSOCKET_REDIS_OPTIONS`; fixed in v0.12.4 | `references/configuration.md` §WebSocket-specific |
| Valkey publish volume and CPU climb with each extra tab or shared-chat viewer on v0.12.0–v0.13.5 | Other tabs received the accumulated reply about every 150 ms, and saved chats published those copies to Valkey (#35445); fixed in v0.14.0 | this file, §Streaming frames |
| After a Sentinel failover some writes fail or are lost; pods keep talking to the old master on connections that were busy during the switch | redis-py stale-master bug; fixed in v0.14.1 (`redis==8.2.1`). Upgrade | `references/known-issues.md` §Sentinel failover on busy connections |
| Every request, `/health` included, freezes 5–10 s when a Sentinel master stops answering (no TCP reset) | Sync Redis calls on the event loop (#35628); fixed in v0.14.0 (commit `c8d07ed15`). Upgrade | `references/known-issues.md` §#35628 |
| Helm chart bundled Redis loses state on restart | Bundled Redis is a no-PVC Deployment; unsuitable for production | `references/helm-chart.md` §Bundled Redis is not for production |
| Pods fail to start on 0.11.0 with a non-root securityContext | #27651 — `runAsNonRoot: true` broke on 0.11.0; **fixed in v0.11.1** | this file, §Version upgrades |
| Idle cluster showed constant DB load on 0.11.0 | #27622 — chat-timer polling scanned the chat table every second while idle; **fixed in v0.11.1** (PR #27663) | this file, §Version upgrades |

## Production env block (read before deploying)

The minimum viable env block for multi-pod with Valkey Sentinel and WebSockets enabled:

```bash
# --- Database (Postgres mandatory; SQLite-on-shared-storage corrupts) ---
DATABASE_URL=postgresql://owui:***@postgres:5432/openwebui
DATABASE_POOL_SIZE=15
DATABASE_POOL_MAX_OVERFLOW=20

# --- Vector DB (default ChromaDB cannot be shared across pods) ---
VECTOR_DB=pgvector
PGVECTOR_DB_URL=postgresql://owui:***@postgres:5432/openwebui

# --- Valkey + Sentinel (general state and Socket.IO pub/sub) ---
REDIS_URL=redis://:<password>@valkey-master:6379/0   # with *_SENTINEL_HOSTS set, the host part is the Sentinel MASTER NAME
REDIS_SENTINEL_HOSTS=valkey-sentinel-0,valkey-sentinel-1,valkey-sentinel-2
REDIS_SENTINEL_PORT=26379
REDIS_KEY_PREFIX=open-webui                  # same across replicas of THIS deployment
REDIS_HEALTH_CHECK_INTERVAL=60
REDIS_SOCKET_KEEPALIVE=True
REDIS_SOCKET_CONNECT_TIMEOUT=5

# --- WebSocket via Socket.IO + Valkey ---
ENABLE_WEBSOCKET_SUPPORT=true
WEBSOCKET_MANAGER=redis
WEBSOCKET_REDIS_URL=redis://:<password>@valkey-master:6379/1   # /1 separates WS pub/sub from app state
WEBSOCKET_SENTINEL_HOSTS=valkey-sentinel-0,valkey-sentinel-1,valkey-sentinel-2
WEBSOCKET_SENTINEL_PORT=26379
WEBSOCKET_REDIS_LOCK_TIMEOUT=60

# --- THE #23733 mitigation. Set this. ---
CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE=10

# --- Memory-leak guard (default pypdf + SentenceTransformers leak in long-running pods) ---
CONTENT_EXTRACTION_ENGINE=tika
TIKA_SERVER_URL=http://tika:9998
EMBEDDING_ENGINE=openai                      # v0.14.0+ name; RAG_EMBEDDING_ENGINE is still read

# --- Concurrency model: 1 worker per pod, scale via replicas ---
UVICORN_WORKERS=1

# --- Migrations: exactly one designated pod. Better: separate Job. ---
ENABLE_DB_MIGRATIONS=false      # set to true on the designated migration pod only

# --- SSO avatar bloat killer (only relevant if OIDC/OAuth) ---
OAUTH_PICTURE_CLAIM=""
OAUTH_UPDATE_PICTURE_ON_LOGIN=false

# --- Identical on every pod (otherwise login loops, OAuth-token decryption fails) ---
WEBUI_SECRET_KEY=<32+ bytes, identical across pods>
OAUTH_SESSION_TOKEN_ENCRYPTION_KEY=<same>      # falls back to WEBUI_SECRET_KEY
OAUTH_CLIENT_INFO_ENCRYPTION_KEY=<same>        # falls back to WEBUI_SECRET_KEY
```

Per-variable defaults, semantics, and version-added details live in `references/configuration.md`. Helm chart override block in `references/helm-chart.md`.

Every variable in that block still exists and is still read in v0.14.1. Also set `ENABLE_RUNTIMES=false` unless admins install Ollama or llama.cpp on remote machines: local runtime installs are single-instance only (default `true`, `false` in offline mode). To run migrations through a direct database address instead of a pooler such as PgBouncer, set `DATABASE_MIGRATION_URL` (defaults to `DATABASE_URL`). Also set `THREAD_POOL_SIZE=500` on a multi-user instance: the default leaves 40 concurrent blocking operations, and requests queue while CPU and memory look idle. 0.11.0 added one worth knowing: **`REDIS_SOCKET_TIMEOUT`** (`env.py`), a read/write timeout that complements the existing `REDIS_SOCKET_CONNECT_TIMEOUT` — a hung Valkey read previously had no ceiling.

### Raising the #23733 mitigation per model, not just globally

`CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE` is not the only lever. The same knob exists as a **model/request param**, `stream_delta_chunk_size` (`utils/payload.py`), and the effective value is `max(env, per_request or 1)` (`utils/middleware.py`, `delta_chunk_size = max(...)`; unchanged at v0.13.0). The env var is therefore a **floor**, and a per-model param can raise it further but never lower it.

Practical use: keep the global at `10`, and set `stream_delta_chunk_size: 20` (or higher) in `params` on the reasoning and long-output models specifically — those produce the most emits per reply — without coarsening streaming for short chat models. This predates 0.11.0 (present in 0.10.2) but is absent from most deployment guides.

## Security floor: v0.14.1, and the advisory feeds trail the release

**Run v0.14.1 or later.** Open WebUI ships security fixes before it publishes
the advisories, so no advisory feed gives you the floor on its own:

- **v0.14.1's notes say it contains security fixes that are "not listed in this
  changelog"**; the advisories follow CVE assignment. v0.14.0, v0.13.5, v0.13.1, v0.13.0,
  v0.12.5, v0.12.4, v0.12.0 and v0.11.1 carry the same warning. The newest
  release is the floor until its advisories appear.
- **Read the repository's advisory list, not the global database.** `gh api
  repos/open-webui/open-webui/security-advisories` carries advisories weeks
  before they reach the global GitHub Advisory Database (what Dependabot alerts
  read). Take the floor from the highest `vulnerable_version_range`
  ceiling / `patched_versions` there, then raise it to the newest release if
  that release announced unlisted fixes.
- Releases that changed the floor so far: v0.11.1, v0.11.4, v0.12.2, v0.12.4, v0.12.5,
  v0.13.0, v0.13.1, v0.13.5, v0.14.0, v0.14.1. The highest published ceiling is
  `< 0.14.1`.

**Do not assume an internal-only deployment behind an authenticating proxy is
covered.** The proxy removes one narrow slice — advisories needing an
*unauthenticated* caller, and only if it actually fronts `/ws`, the OAuth
callback and `/api/v1/` rather than just `/`. It does nothing for the rest:

| Class | Why the proxy does not help |
|---|---|
| **Cross-tenant / privilege** (~30 of the 69 advisories published 2026-06-01 to 09-15, the largest cluster) | Needs only "any authenticated user". An endpoint trusting a client-supplied `knowledge_id`, folder parent or model metadata is exactly the multi-tenant case an internal instance exists to serve. |
| **XSS to account takeover** | One authenticated user attacking another's browser through a profile image, message or shared terminal link. Never crosses the network boundary. |
| **Code execution** (terminal, Pyodide) | Reached through legitimate features by an authenticated user. |
| **Denial of service** | Any authenticated user can hang a shared worker with a pathological input. |
| **SSRF** | **Worse internally, not better.** The mechanism is the server reaching hosts the attacker cannot — which internally means your service endpoints and cloud metadata. Internal placement changes the target set, not the risk. |

## Version upgrades — rolling updates are NOT supported

**0.11.0 (2026-07-27) changes the database schema, and the release states plainly that rolling updates will fail:**

> "If you are running a multi-worker, multi-server, or load-balanced deployment, all instances must be updated simultaneously, rolling updates are not supported and will cause application failures due to schema incompatibility."

This is the opposite of the usual k8s instinct and it invalidates a `RollingUpdate` strategy across any schema-changing release. Old pods hitting the new schema (or vice versa) fail at the query layer, so the symptom is 500s and crashlooping *during* the rollout rather than a clean failure.

For a schema-changing upgrade on Kubernetes:

- Set the Deployment/StatefulSet strategy to `Recreate` for the upgrade (or scale to 0, upgrade, scale back up). A `maxUnavailable`-tuned rolling update does not help — the problem is version skew, not availability.
- Run migrations once — a dedicated Job, or the single designated pod with `ENABLE_DB_MIGRATIONS=true` while all others have it `false`. Concurrent migrations remain a separate hazard.
- **Budget time for v0.13.5.** Its upgrade converts every chat's history into a per-message table, in batches that resume after an interruption. Extend the maintenance window and the startup probe for it.
- **Back up the database first.** The 0.11.0 migration set includes a case-insensitive unique index on user email (`uq_user_email_lower`) whose migration **raises `RuntimeError` and aborts startup** if two accounts differ only by case — a real possibility on OAuth-provisioned instances. Dedupe before upgrading.
- Accept a hard maintenance window. There is no zero-downtime path across a schema change.

**The same warning is on v0.11.1, v0.12.0, v0.12.1, v0.13.0, v0.13.1, v0.13.5, v0.14.0 and v0.14.1**
— nine schema-changing releases from 0.11.0 through 0.14.1 (v0.13.1 adds 3 migrations,
v0.13.5 adds 4, v0.14.0 adds 9, v0.14.1 adds 5: pins, note links and history, archived users, canvas, artifacts). Only v0.12.2–v0.12.5 and v0.13.2–v0.13.4 add none. Any
hop that crosses one of the nine, v0.14.0 to v0.14.1 included, is a `Recreate` upgrade.

**From v0.12.0 a mixed-version fleet also drops live chat updates even without a
schema change.** With `WEBSOCKET_REDIS_ROOM_CHANNELS` on (the default), updates
sent by an upgraded pod do not reach a pod still on <0.12.0. Upgrade all pods at
once, or set `WEBSOCKET_REDIS_ROOM_CHANNELS=false` on every pod for the transition.

v0.12.5 has no migrations but renamed the note socket events (`join-note` →
`note:join`), and v0.13.4 has none but moved note, comment, inbox and access updates
onto typed messages on the `events` socket channel: browser tabs and pods still on
older code stop receiving those updates until they reload or are replaced.

Not every release changes the schema; check the CHANGELOG.md entry's "Database
Migrations" warning (the GitHub release body can omit it — v0.12.0's does) or diff
`backend/open_webui/migrations/versions/` between the two tags before assuming a
rolling update is safe.

### Behaviour that changed in v0.11.1 and v0.11.4 and still holds

Re-check a values file carried from an older release against `references/configuration.md` §Behaviour changes in v0.11.1 and v0.11.4: `ENABLE_REALTIME_CHAT_SAVE` is a no-op, `THREAD_POOL_SIZE` sizes both thread pools, Redis-held token revocation fails open on a Redis error, `REDIS_TASK_TTL` expires orphaned task state, and direct-connection replies stream across workers only from v0.11.4.

## Custom model icons / thumbnails — was this our problem?

For deployments that ran multi-pod + WS in early 2026 and disabled it after performance died, custom model thumbnails are a strong suspect alongside #23733. Pre-0.6.37 (Nov 2025) the entire base64 image lived in `model.meta.profile_image_url` and was returned in `/api/models` for every model on every page load and every WS reconnect. With ~350 models and HD icons, the response payload exceeded 4 MB (issue #18950). On reconnect storms during rollouts: N pods × M users × 4 MB simultaneously, on top of the WS amplification.

The full audit of fixes (PR #19097 Nov 2025, tjbck commit drops `meta.profile_image_url` Nov 21, PR #19519 Dec 2025 strips from "most endpoints", PR #24015 Apr 2026 default-avatar redirect, PR #23796 reuse DB session) lives in `references/icons-thumbnails.md`. **Most of the bloat is gone in ≥0.6.42, fully cleaned up by 0.9.4** — so any currently supported release is past it (the line is at v0.14.1). A couple of admin endpoints (`/api/v1/users`, `/api/v1/tools`, etc.) lagged behind the model-list fix — verify on the deployment's target version.

## Reference index

- **`references/issue-23733.md`** — The Socket.IO frame amplification bug. Architecture explanation, full maintainer quote with rationale, the four PRs that didn't merge, the mitigation knob, and what the eventual fix likely looks like (Yjs document streaming).
- **`references/configuration.md`** — Every multi-pod-relevant env var with default, source-file location, and version added. Valkey/Redis configuration (`maxclients`, `timeout`, `maxmemory-policy`). Why `WEBUI_SECRET_KEY` must be shared.
- **`references/helm-chart.md`** — `open-webui/helm-charts` v19.0.0 (appVersion 0.14.0; no chart carries 0.14.1 yet, so set `image.tag`) specifics. The bundled Redis is unsuitable for production — disable it. What the chart doesn't ship (HPA, PDB, probes, sticky sessions). The values.yaml override block. `service.appProtocol` for Gateway API. The chart trails the app by hours to days: when a release has no chart yet, set `image.tag` explicitly; on a Deployment set `strategy: {type: Recreate}` for a schema-changing hop.
- **`references/icons-thumbnails.md`** — Why custom model icons crashed multi-pod pre-0.6.37. The full chronology of fixes. Endpoints to spot-check on the upgrade target. SSO avatar mitigation.
- **`references/known-issues.md`** — #23733, #15162 direct-connection multi-worker routing, #19840 RedisCluster publish — fixed from v0.11.2, #22734 RedisDict race, #23987 Sentinel 0.9.1 regression, the inflated user count, plus the April-2026 batch of merged fixes (#23571 keepalive, #23709 ASGI middleware, #23642 stale Socket.IO sessions).
- **`references/sources.md`** — Authoritative source files in the open-webui codebase, GitHub issue/PR numbers with dates, and docs.openwebui.com URLs underlying every claim. Load to verify a specific fact or run `freshen` mode.

### Scripts

- **`scripts/check-amplification.sh <valkey-host:port> [duration-seconds]`** — Sample Valkey `MONITOR` for the given duration, count Socket.IO `PUBLISH` ops, and estimate whether `CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE` is set to a sane value. Run during an active long-response chat stream to verify the #23733 mitigation is in effect. Exit 3 = MONITOR refused (Sentinel port or no `+monitor`), exit 4 = no PUBLISH seen (inconclusive) — neither is a pass. `scripts/test-check-amplification.sh` re-checks those exits offline after any edit.

## Non-negotiables before re-enabling multi-pod + WS

These are the few things that will sink a deployment if missed. The env block above and the references cover the full configuration; this list is the irreducible minimum to internalize.

- **≥v0.14.1.** It is the security floor (§Security floor) and carries the v0.12.1 Sentinel fixes, the v0.12.4 websocket-reconnect fix, the v0.14.0 fixes for the full-reply resend to other tabs and the silent-Sentinel-master freeze, and the v0.14.1 fix for writes to a stale master after a Sentinel failover. Plan the hop with §Version upgrades (`Recreate`, not a rolling update), then run §Staging validation; release notes are not a scaling test.
- **`CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE=10`.** Bounds emit frequency and the continued-reply full-message path (§Streaming frames).
- **Identical `WEBUI_SECRET_KEY` on every pod.** Different keys → login loops and OAuth-token decryption failures across pods.
- **One pod runs migrations** (or a separate Job). Other pods set `ENABLE_DB_MIGRATIONS=false`. Pods that start together otherwise migrate concurrently and corrupt schema state — `Recreate` upgrades start them together.
- **No bundled chart Redis in production.** It is a no-PVC single-pod Deployment. Set `websocket.redis.enabled: false` and point at external Valkey Sentinel. See `references/helm-chart.md`.

## Staging validation — done when every check passes

Run each on staging before production. A failing check goes to the triage table.

1. **Shared secret:** `kubectl exec <pod> -- sh -c 'printf %s "$WEBUI_SECRET_KEY" | sha256sum'` on every pod prints one hash.
2. **Chunk size in effect:** during a long (>500-token) streaming reply, `scripts/check-amplification.sh <ws-valkey-master:6379> 30` exits 0 and reports the bracket of the configured `CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE` (divide by concurrent streams). Exit 3 or 4 is not a pass.
3. **Load:** 100+ concurrent reasoning-model streams finish with no websocket disconnects; Valkey master CPU, the first metric to saturate, stays flat.
4. **Pod replacement:** delete one pod while users are connected; their browsers reconnect to another pod and stay signed in, and streams on the other pods continue.
5. **Sentinel failover:** `valkey-cli -p 26379 SENTINEL FAILOVER <master-name>`; every pod in `kubectl get endpoints <owui-svc>` is Ready again, no pod logs `No master found`, and a new chat streams end to end.
6. **Admin endpoints:** the spot-checks in `references/icons-thumbnails.md` §What to verify on the upgrade target pass.
