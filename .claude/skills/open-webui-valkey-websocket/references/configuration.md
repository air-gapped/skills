# Configuration reference — multi-pod env vars and Valkey config

Defaults and source locations are based on `backend/open_webui/env.py` and `backend/open_webui/config.py`; anchors are symbols, last resolved at v0.14.1. Versions noted are when each variable was added or its semantics last changed.

## Streaming (#23733 mitigation)

| Var | Default | Notes |
|---|---|---|
| `CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE` | `1` | **The most important multi-pod knob.** Deltas to buffer per Socket.IO emit. Each emit carries only the buffered delta from v0.11.1 on (see `issue-23733.md`) — pre-v0.11.1 each emit carried the full accumulated message. Set to `10` for production multi-pod, `20` for reasoning-heavy traffic. |
| `ENABLE_WEBSOCKET_SUPPORT` | `True` | When `False`, Socket.IO falls back to polling only — `transports=['polling']`, no upgrades. Polling fallback requires sticky sessions even with `WEBSOCKET_MANAGER=redis`. |
| `REDIS_RESPONSE_STREAM_TTL` | `3600` (seconds) | Added v0.11.1. TTL on the Redis-held resume snapshot of a reply still in progress — the key's `EX` from v0.12.3 (`{prefix}:tasks:response_streams:<run_id>`, `runs.py` from v0.14.0, `tasks.py` before), a per-field `HEXPIRE` on the shared hash before that. Reopening a chat mid-stream after a refresh resumes from this snapshot instead of showing blank; without Redis the snapshot lives in worker memory only, so a killed worker loses it regardless of this var. |
| `ENABLE_CHAT_RESPONSE_STREAM_INPLACE_APPEND` | `False` | Added v0.11.4. Assembles streamed replies with CPython's in-place string append instead of the default path. Off while rolled out gradually — verify on staging before enabling. |

## Core Valkey/Redis (`env.py`)

| Var | Default | Notes |
|---|---|---|
| `REDIS_URL` | `''` (off) | E.g. `redis://:<password>@valkey-master:6379/0`. Empty disables Valkey/Redis entirely. **With `REDIS_SENTINEL_HOSTS` set, the host part is the Sentinel master name** (default `mymaster` when empty), and the URL's credentials authenticate to the master and, from v0.12.1, to the Sentinels. Before v0.12.1 the master name was lowercased and Sentinel auth was not sent — both fail with `No master found`. |
| `REDIS_KEY_PREFIX` | `open-webui` | Prefix all keys. Use the **same** prefix across replicas of one deployment. It does **not** isolate Socket.IO pub/sub: every deployment on one Valkey shares the `socketio` channel, and a per-deployment channel was declined (#34752); the project does not recommend sharing one Valkey between deployments, so run one Valkey (or Sentinel set) per deployment. |
| `REDIS_CLUSTER` | `False` | Use `redis.cluster.RedisCluster.from_url(...)`. **Avoid** — Sentinel is the topology here. `RedisCluster.publish()` did not exist before v0.11.2 (#19840), which broke `tasks/stop` and other pub/sub paths. |
| `REDIS_CLUSTER_DYNAMIC_STARTUP_NODES` | `False` | Added v0.14.0. Re-reads Cluster topology from `REDIS_URL` instead of node IPs that managed clusters replace during maintenance. Only with `REDIS_CLUSTER=True`. |
| `REDIS_SENTINEL_HOSTS` | `''` | Comma-separated hostnames of Sentinels. |
| `REDIS_SENTINEL_PORT` | `26379` | |
| `REDIS_SENTINEL_MAX_RETRY_COUNT` | `2` | Retries on `ConnectionError` / `ReadOnlyError` during failover. |
| `REDIS_RECONNECT_DELAY` | unset | Float ms between Sentinel failover retries. |
| `REDIS_SOCKET_CONNECT_TIMEOUT` | unset | Float seconds. Without this, Sentinel failover can hang the app indefinitely. **Set to `5`.** Broadened to non-sentinel clients in 0.9.0 (#23572). |
| `REDIS_SOCKET_KEEPALIVE` | `False` | TCP `SO_KEEPALIVE`. Detects half-closed sockets after silent firewall/LB resets or NIC flaps. **Set to `True`.** Added 2026-04-12 (#23571). |
| `REDIS_HEALTH_CHECK_INTERVAL` | unset | Seconds between idle-conn pings. Must be shorter than the Valkey `timeout` setting and any firewall/LB idle timeout on the path. **Set to `60`.** Added 2026-04-12 (#23573). |

## WebSocket-specific Valkey (`env.py`)

These default to the `REDIS_*` versions if unset, but separating them is documented best practice (different DB number, easier to size, easier to monitor).

| Var | Default | Notes |
|---|---|---|
| `WEBSOCKET_MANAGER` | `''` | Set to `redis` to use `socketio.AsyncRedisManager`. **Required for multi-pod.** |
| `WEBSOCKET_REDIS_URL` | falls back to `REDIS_URL` | Recommended: same Valkey, different DB number (`/1`). Isolates Socket.IO pub/sub from app state. |
| `WEBSOCKET_REDIS_CLUSTER` | falls back to `REDIS_CLUSTER` | |
| `WEBSOCKET_REDIS_ROOM_CHANNELS` | `True` | Added v0.12.0. Publishes each room's events on its own channel (`socketio#/#<room>`), and each pod subscribes only to rooms with a local member, so it skips work for chats it does not serve. **A restricted Valkey ACL user needs** `+publish +subscribe +unsubscribe +ping` and channels `&socketio &socketio#*` (v0.12.0–v0.12.2 also needed `+psubscribe`); a denial is logged as `Redis denied publishing` / `Redis denied subscribing`. Set `False` on **every** pod and restart the whole fleet to restore single-channel delivery. |
| `WEBSOCKET_REDIS_OPTIONS` | unset | Arbitrary JSON of `redis-py` kwargs. Auto-includes `socket_connect_timeout` if set. Sentinel credentials set here override those from the URL. On v0.12.3, `retry_on_timeout` here made new connections hang after a Redis reconnect until restart — fixed v0.12.4. |
| `WEBSOCKET_REDIS_LOCK_TIMEOUT` | `60` | Seconds. Used for SET-NX cleanup locks (`socket/utils.py::RedisLock`). |
| `WEBSOCKET_SENTINEL_HOSTS` | `''` | Sentinel set for the WS manager. **Set it explicitly** — `socket/main.py` reads only `WEBSOCKET_SENTINEL_*`, never `REDIS_SENTINEL_*`; usually the same host list. |
| `WEBSOCKET_SENTINEL_PORT` | `26379` | |
| `WEBSOCKET_SERVER_LOGGING` | `False` | Socket.IO server logger. Useful for diagnosing #23733 emit rate. |
| `WEBSOCKET_SERVER_ENGINEIO_LOGGING` | inherits `WEBSOCKET_SERVER_LOGGING` | EngineIO logger. |
| `WEBSOCKET_SERVER_PING_TIMEOUT` | `20` | Seconds before Socket.IO considers a client dead. |
| `WEBSOCKET_SERVER_PING_INTERVAL` | `25` | Heartbeat interval. |
| `WEBSOCKET_EVENT_CALLER_TIMEOUT` | `None` (no timeout) | Server-to-client `sio.call(...)` timeout. Falls back to 300s on invalid string. |
| `WEBSOCKET_HEARTBEAT_INTERVAL` | unset (client uses `30`) | Added v0.11.1. Per-tab check-in interval, clamped to `5`–`90` seconds; invalid values fall back to `30`. Raise it on a large deployment to cut background tab-heartbeat traffic. |
| `UVICORN_WS_PER_MESSAGE_DEFLATE` | `True` | Added v0.11.1. Compresses every outgoing websocket frame. Now that streaming emits small deltas (see `CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE` above), the per-frame CPU cost of compressing them buys little — set `False` on a busy multi-pod deployment to trade bandwidth for CPU. |

## Database

| Var | Default | Notes |
|---|---|---|
| `DATABASE_URL` | SQLite | **Postgres mandatory for multi-pod.** SQLite-on-shared-storage corrupts under concurrent writes. |
| `DATABASE_POOL_SIZE` | `0` (no pool) | Set to `15` per replica. With 6 replicas → 90 conns base. |
| `DATABASE_POOL_MAX_OVERFLOW` | `0` | Set to `20` per replica. With 6 replicas → 120 conns max overflow. Bump Postgres `max_connections` to ≥ `(replicas × 35) + 50` to leave headroom for migrations and ad-hoc tools. |
| `DATABASE_MIGRATION_URL` | `DATABASE_URL` | Added v0.14.1. Address Alembic migrations use; point it at Postgres directly when `DATABASE_URL` goes through a pooler such as PgBouncer. |
| `ENABLE_DB_MIGRATIONS` | `True` | **Set `False` on every pod except one designated migration pod.** Or run migrations as a separate Job before the pods start. Without this, pods that start together (a `Recreate` upgrade, a scale-up, a node drain) run migrations concurrently, race, and corrupt schema state. Added 0.6.34 (`9824f0e33`). |

## Vector DB

| Var | Default | Notes |
|---|---|---|
| `VECTOR_DB` | `chroma` | **Cannot share ChromaDB across pods** — SQLite + fork = instant worker death during document uploads. Set to `pgvector` (recommended), `milvus`, or `qdrant`. |
| `PGVECTOR_DB_URL` | unset | If `VECTOR_DB=pgvector`. Can share connection with `DATABASE_URL`. |
| `ENABLE_MILVUS_MULTITENANCY_MODE` / `ENABLE_QDRANT_MULTITENANCY_MODE` | `False` | Per-user collections for higher throughput on Milvus/Qdrant. |

Maintainers consistently maintain pgvector and ChromaDB; others are community-supported.

## Concurrency

| Var | Default | Notes |
|---|---|---|
| `THREAD_POOL_SIZE` | unset (AnyIO limit `40`) | **Set `500`** on a multi-user instance. Sizes both the AnyIO limiter and the event loop's default executor. Above 40 concurrent blocking operations, further requests queue and the app looks hung while CPU and memory stay idle. A large pool keeps memory in the process; `MALLOC_RELEASE_THRESHOLD` (default 1 MiB, Linux/glibc) returns it. |
| `UVICORN_WORKERS` | `1` | **Keep at 1.** Scaling via replicas is the supported path. Multiple workers per pod re-creates the cross-worker routing class of bug (#15162) within a single pod — same root cause as the multi-pod version, no in-memory state shared. |

## Memory-leak guard (RAG pipeline)

Default `pypdf` and `SentenceTransformers` are documented (in the official scaling guide) as the two most common causes of memory leaks in long-running pods. For multi-pod they will eventually OOM.

| Var | Default | Notes |
|---|---|---|
| `CONTENT_EXTRACTION_ENGINE` | `''` (built-in loaders) | Set to `tika` and run an Apache Tika sidecar/service. |
| `TIKA_SERVER_URL` | `http://tika:9998` | Set it when the Tika service has another name or port. |
| `EMBEDDING_ENGINE` (v0.14.0+; `RAG_EMBEDDING_ENGINE` still read as fallback) | `sentencetransformers` | Set to `openai` (works for any OpenAI-compat) or `ollama`. Saves ~500 MB per worker. |

## Secrets — must be identical across all pods

| Var | Default | Notes |
|---|---|---|
| `WEBUI_SECRET_KEY` | random per-pod | **MUST be identical across all replicas.** Without it, login loops, 401s, OAuth tokens written by one pod fail decryption on another. |
| `OAUTH_SESSION_TOKEN_ENCRYPTION_KEY` | falls back to `WEBUI_SECRET_KEY` | Same — keep identical. |
| `OAUTH_CLIENT_INFO_ENCRYPTION_KEY` | falls back to `WEBUI_SECRET_KEY` | Same. |

Mount via a Kubernetes Secret referenced by every pod's `envFrom` — never let the chart auto-generate per-pod, never use the `existingSecret`-less paths in random pods.

## OAuth/SSO avatar bloat killers

When the IdP returns large profile pictures (Microsoft/Entra is notorious — 1024×1024 base64 PNGs), every login round-trips the avatar through Postgres and the bytes appear in `/api/v1/users` payloads (issue #12325 — 30s admin loads).

| Var | Default | Notes |
|---|---|---|
| `OAUTH_PICTURE_CLAIM` | `picture` | Set to `""` to skip avatar pickup entirely. |
| `OAUTH_UPDATE_PICTURE_ON_LOGIN` | `False` | Keep it `False` (pin it explicitly) so existing avatars are not re-synced on every login. |
| `ENABLE_PROFILE_IMAGE_URL_FORWARDING` | `True` | Added 0.9.3. Set `False` to suppress 302→external profile-image URLs (privacy/perf). |

## OAuth multi-pod session state

| Var | Default | Notes |
|---|---|---|
| `ENABLE_STAR_SESSIONS_MIDDLEWARE` | `False` | Experimental: backs OAuth session state with Valkey via `starsessions.RedisStore`. Fixes CSRF errors during multi-pod OAuth (#17223, 0.6.31). Validate per upgrade. |

## Instance identification (operational hygiene)

| Var | Default | Notes |
|---|---|---|
| `DEPLOYMENT_ID` | `''` | Useful for log correlation across replicas. Set to deployment name. |
| `INSTANCE_ID` | random uuid4 | Per-pod ID. Logged on startup. |

## Observability

| Var | Default | Notes |
|---|---|---|
| `ENABLE_OTEL` | `False` | OpenTelemetry export (traces/metrics/logs). |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `http://localhost:4317` | E.g. `http://otel-collector:4317`. |
| `OTEL_SERVICE_NAME` | `open-webui` | Override per environment. |

---

## Valkey configuration (`valkey.conf`)

Required for production at 1000-user scale. None of these are env-vars on Open WebUI's side — they're Valkey server config.

```conf
# Sufficient headroom for replicas × pool_size × concurrent connections
maxclients 10000

# Drop idle connections after 30 min — half-dead client cleanup
timeout 1800

# Never evict: the session and usage pools and token-revocation keys live here.
# Leave maxmemory unset (working set is small); if you cap it, alert on usage.
maxmemory-policy noeviction

# AOF for durability on the small amount of state OWUI cares about
appendonly yes
appendfsync everysec
```

Without enough client slots the deployment hits `max number of clients reached` after days of uptime — every login burst, every Socket.IO reconnect storm, every connection-pool growth event eats slots.

**The shipped default is not the problem, and there is no version cliff here.** `maxclients` has defaulted to **10000 in every Redis release from 2.6.0 onward and in every Valkey release**, verified against `redis.conf` / `valkey.conf` and the `createUIntConfig("maxclients", ...)` literal in `src/config.c` at each major tag (2026-09-15). Setting it explicitly is belt-and-braces, not a fix for an old default.

**What actually lowers it is the file-descriptor limit.** At startup `adjustOpenFilesLimit()` needs `maxclients + 32` descriptors, tries to raise `RLIMIT_NOFILE`, and if it cannot, silently reduces `maxclients` to `bestlimit - 32`. So a container with a low `ulimit -n` runs with a far smaller effective limit than the config file says. Check the log for:

```
Current maximum open files is <N>. maxclients has been reduced to <M> to compensate for low ulimit. If you need higher maxclients increase 'ulimit -n'.
```

If that line is present, raising `maxclients` changes nothing — raise the process `ulimit -n` instead. The logic and its constants are identical in Redis and Valkey, so a config file moves between them unchanged on this axis.

Do not confuse `maxclients` with **`maxmemory-clients`** (Redis 7.0+), which caps client output-buffer *memory*, not connection count.

`timeout 1800` only works if `REDIS_HEALTH_CHECK_INTERVAL` is set on the client side to less than that — otherwise long-idle pooled connections get killed by Valkey and the app sees them only when it tries to use them. The pair must be set together.

Do not use `allkeys-lru`, `allkeys-lfu` or `allkeys-random`: Open WebUI treats Valkey as a stateful store, and eviction can drop a token-revocation key (a signed-out token works again) or the session and usage pools. If a memory cap with eviction is unavoidable, use `volatile-ttl` or `volatile-lru`, which evict only keys that carry a TTL, and prefer more RAM.

If streams stall or logs show `Cannot publish to redis... retrying`, check `INFO stats` for `client_output_buffer_limit_disconnections` rising and `SLOWLOG GET` for large `PUBLISH socketio` payloads. Raise the pub/sub output-buffer limit in `valkey.conf`, for example `client-output-buffer-limit pubsub 1073741824 268435456 180` (hard 1 GiB, soft 256 MiB for 180 s). Each slow subscriber then buffers that much memory before disconnect.

## What's actually in Valkey at runtime

When `WEBSOCKET_MANAGER=redis`, the keys present (with prefix `open-webui:`):

| Key pattern | What it is | Sizing |
|---|---|---|
| `open-webui:models` | Distributed `MODELS` dict (model registry) | ~1 KB per model; from v0.13.4 it no longer carries model profile images. Since v0.11.4 each worker caches this hash and only refetches when its signature key changes (`CachedRedisDict`, PR #28176); the signature no longer flaps on Ollama's `expires_at` countdown (commit `649c012e`), so a stable model list means near-zero repeat traffic. |
| `open-webui:session_pool` (one hash, one field per Socket.IO `sid`) | Authenticated user data per session, **excluding** profile images; from v0.12.5 also the session's open `note_ids` and cursor `note_locations` (≤1 KB each) | ~1 KB per active session. Reaped after `max(4 × WEBSOCKET_HEARTBEAT_INTERVAL, 120)` seconds without a heartbeat (120 s when the interval is unset). Since v0.11.1 the "still signed in" write happens at most once a minute per person (PR #28177), not on every request — an open idle tab used to cost two write transactions a minute on its own. |
| `open-webui:usage_pool` | Per-model active session counts | Reaped at 3s. Cheap. |
| Socket.IO pub/sub channels `socketio` and, with room channels (v0.12.0+ default), `socketio#/#<room>` | Cross-pod event fan-out | Each emit carries only a delta from v0.11.1 on — see §Streaming and `issue-23733.md`. |
| `open-webui:tasks:*` | Background-run tracking (`:commands` is a pubsub channel, `:item` maps items to runs). The `:tasks` key names are unchanged by the v0.14.0 move from `tasks.py` to `runs.py`. | Small. RedisCluster `publish()` worked only from v0.11.2 (#19840); Sentinel stays the topology. Since v0.11.4, `REDIS_TASK_TTL` (default 300s) expires an entry if its owning worker stops renewing it. |
| `open-webui:tasks:response_streams:<task_id>` | Resume snapshot of a reply still streaming | From v0.12.3 one string key per reply, `SET … EX` then grown by a Lua `EVAL` that `APPEND`s new text (a restricted ACL user needs `+eval +append`); from v0.14.0 the appended unit is an event line, and a full snapshot is rewritten only when the key outgrows twice the last snapshot or an item cannot be appended; v0.11.1–v0.12.2 used one shared `open-webui:tasks:response_streams` hash with per-field `HEXPIRE`. TTL from `REDIS_RESPONSE_STREAM_TTL` (default 3600s). Lets a reopened chat resume an in-flight reply instead of showing blank. |
| `open-webui:ydoc:documents:<id>:updates` | Yjs CRDT state for collaborative notes | Only when notes are open. Compaction at 500 entries. A document may grow to 16 MiB from v0.13.0 (`YdocManager.MAX_DOCUMENT_SIZE`, was 2 MiB) — budget for large notes. |
| `open-webui:chat:<id>:presence:lock`, `open-webui:note:<id>:presence:lock` (note: v0.12.5+) | Short locks for publishing who has a chat or note open | Tiny, transient. |
| `open-webui:chat:<id>:session` (v0.13.0+) | Owner session of a temporary chat, so its events reach that tab only | JSON, 24 h TTL, `SET NX EX` + `EVAL` compare-and-set. Without Redis this is a per-worker dict, so a temporary chat's resume works only on the worker that started it. |
| `open-webui:ratelimit:*` | Sign-in rate limit buckets | Falls back to in-memory if Valkey unreachable. |

Profile images are explicitly excluded from `SESSION_POOL` since 0.6.37 (`socket/main.py::connect` excludes `profile_image_url`, `profile_banner_image_url`, `date_of_birth`, `bio`, `gender`). Session state is small.

Total working-set estimate for 1000 users: <500 MB even at peak. Sizing constraint is usually CPU under #23733 fan-out, not memory.

## Behaviour changes in v0.11.1 and v0.11.4

Both hold on every current release. Check a values file carried from an older release against them.

### v0.11.1

- **`ENABLE_REALTIME_CHAT_SAVE` is now a no-op.** Verbatim: *"The
  `ENABLE_REALTIME_CHAT_SAVE` setting no longer has any effect, because a reply
  in progress is now held outside the database and written once when it
  finishes."* If your values file sets it either way, it is doing nothing — and
  the write pattern it used to control changed underneath you.
- **`THREAD_POOL_SIZE` now sizes both pools**, where it previously governed only
  one while the other carried most of the blocking work. A value tuned as a
  ceiling under the old meaning now applies somewhere it never did; re-check it.
- **Two new tunables**: `WEBSOCKET_HEARTBEAT_INTERVAL` (the per-tab check-in was
  hardcoded at 30s, so a large deployment can cut background traffic) and
  `REDIS_RESPONSE_STREAM_TTL` (expires the saved state of a reply that never
  finished, so a server killed mid-answer stops leaking that state permanently).
- **Password change revokes other sessions only when Redis is configured**
  (v0.11.1–v0.11.4). Without Redis nothing is revoked and a warning is logged.
  From v0.12.0 a password change rotates a database `session_stamp` and signs
  the account out everywhere, Redis or not.

### v0.11.4

- **Redis-held revocation fails open on a Redis error.** `is_valid_token()`
  (`utils/auth.py`) catches `RedisError` and accepts the token, logging a
  warning. On v0.11.4 that covers every revocation; from v0.12.0 the
  account-wide check (password change) reads the database `session_stamp`
  first and fails closed, so only per-token sign-out and per-user `revoked_at`
  (OIDC back-channel logout) still lapse while Redis is failing over.
- **Sign-in rate limiting no longer blocks the whole worker.** The limiter's
  Redis calls are async now (PR #29977); a slow Redis used to freeze every
  request on that worker, not just the one signing in.
- **The websocket session-pool reaper survives a Redis error** instead of
  dying for the life of the process on the first `ConnectionError` (PR
  #29976) — previously silent beyond one "Task exception was never
  retrieved" log line at shutdown.
- **`REDIS_TASK_TTL`** (default `300`, floored at `60`) expires a background
  task's Redis bookkeeping once its owning worker stops renewing it, so a
  killed worker no longer leaves orphaned task state behind permanently.
- **The shared model registry (`MODELS`) is cached per worker** and only
  refetched when its signature changes (PR #28176), and that signature no
  longer flaps on every refresh from Ollama's `expires_at` countdown (commit
  `649c012e`) — a chat request no longer pulls the whole model hash from
  Redis just to answer about one or two models.
- **Direct-connection replies stream across workers.** A reply over a user's
  direct connection used to go quiet mid-stream when its events landed on
  another worker; they now travel through the Redis manager like other chat
  events (commit `0180efec`). Pre-v0.11.4 with direct connections enabled:
  expect stalled replies on multi-pod.

## Behaviour changes in v0.13.1 to v0.14.0

- **v0.13.1:** a continued reply sends deltas after one snapshot instead of the full message on every flush. A Redis Cluster chat no longer fails while the personal terminal relay starts.
- **v0.13.4:** the shared model hash no longer holds model profile images (#34595); live updates for notes, comments, inbox and access changes arrive as typed messages on the `events` socket channel (custom clients listening for `events:note` or `note:presence` must move).
- **v0.14.0:**
  - Other tabs and shared-chat viewers receive the same small updates as the sending tab, and saved chats no longer publish full copies to Valkey (#35445).
  - The Valkey resume snapshot grows by appended events instead of full rewrites (#35446), and channel replies stream changed text only (#35447).
  - A silent Sentinel master no longer freezes every request for 5–10 s (#35628, #35659).
  - Sidebar and search skip Valkey status checks for chats with finished replies (#35868).
  - A worker reuses the cached model list for one second between Valkey checks (#35884).
  - Several pods starting together no longer crash on a duplicate-key insert of a new default setting (#35740).
  - Deleting an OpenAI or Ollama connection reaches every worker through Valkey (#35114).
  - `REDIS_CLUSTER_DYNAMIC_STARTUP_NODES` is new.

## Behaviour changes in v0.14.1

- Five migrations: the ninth schema-changing release since 0.11.0; `Recreate` from v0.14.0 too (SKILL.md §Version upgrades).
- `redis==8.2.1`: after a Sentinel failover, busy connections stop sending commands to the old master; Redis Cluster survives loss of the node named in `REDIS_URL` and moved keys ("TTL exhausted").
- `ENABLE_RUNTIMES` (default `true`, `false` offline): Admin > Connections > Runtimes installs Ollama or llama.cpp on the server or a remote machine; a local install is single-instance only.
- `/ready` returns 503 `Startup not complete`, `Database not ready` or `Redis not ready`; `/health/db` returns 503 `Database not ready`.
- A socket connect error is logged (`Socket connect failed for <sid>`) instead of leaving the client waiting; archived users are refused at sign-in and their sockets are not tracked.
- Shared canvases and artifacts add `canvas:` documents and `artifact:` rooms to the existing Yjs and room-channel traffic; no new env var.

## See also

- `references/issue-23733.md` for `CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE` deep-dive.
- `references/known-issues.md` for what each fix corresponds to in version history.
- `references/sources.md` for the file paths and PR numbers behind these defaults.
