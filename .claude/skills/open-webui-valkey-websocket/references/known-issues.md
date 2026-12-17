# Known issues, fixes shipped, and what to watch

Issue states re-probed 2026-12-07 against v0.14.0 (no new multi-pod issue opened 2026-12-17): #23733 closed won't-fix but its amplification is fixed from v0.11.1; #15162 fixed in v0.11.4; #19840 fixed from v0.11.2; #23650 closed unmerged; #27622 and #27651 fixed in v0.11.1. Cross-reference for the triage table in `SKILL.md` and the timeline in `references/icons-thumbnails.md`.

## Open issues that affect multi-pod

### #23733 — Socket.IO frame amplification (THE BIG ONE) — **fixed in v0.11.1, outside the issue thread**

Opened 2026-04-14, **closed NOT_PLANNED 2026-08-11** — won't-fix on GitHub, no PR linked to the issue. But v0.11.1's "Streaming rebuilt from the ground up" (commit `a1579a01f`) independently replaced the full-message-per-emit path in `utils/middleware.py` with per-token delta events — verified by diffing v0.11.0 against v0.11.4. The O(N²) amplification this section describes applies only to **<v0.11.1**. Full story, evidence, and PR history in `references/issue-23733.md`. `CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE=10` remains the right setting — it now bounds emit frequency rather than amplification.

### #15162 — direct-connection chat with `workers > 1` — **FIXED in v0.11.4**

With `UVICORN_WORKERS > 1` or multi-pod and `WEBSOCKET_MANAGER=redis`, the WebSocket connection and the direct-connection completion request could land on different workers; the reply went to a worker with no listener and the chat hung. Commit `0180efec` (v0.11.4) relays the events over the `open-webui:direct_completion` Redis channel; the issue closed COMPLETED 2026-09-22 with "Fixed in v0.11.4". The earlier PRs #22402, #24099 and #24100 closed **without merge** — no release before v0.11.4 carries a fix.

Mitigation below v0.11.4: keep `UVICORN_WORKERS=1` and avoid direct connections on multi-pod.

### #19840 — RedisCluster `publish()` AttributeError on `/api/tasks/stop/{id}` — **FIXED, from v0.11.2**

**Resolved 2026-09-15.** Issue closed `COMPLETED` 2026-08-29 by the final PR **#29165** ("fix: stopping a response across instances on Redis Cluster"), merged the same day. **The fix ships from v0.11.2, not v0.11.1** — `compare <tag>...<merge-sha>` reports `diverged` for v0.11.1 and `behind` for v0.11.2 and v0.11.3. The issue thread credits v0.11.1 with "basically 99%" of it, so taking the comment at face value would put the fix one release too early. **On v0.11.2+ the RedisCluster `publish()` warning below no longer applies**; on v0.11.1 and earlier it still does. Retained as history:

Opened 2025-12-09, still open as of May 2026. The redis-py `RedisCluster` client doesn't expose `publish()` (cluster mode requires `spublish` to a specific node). The `tasks.py` stop-cancellation path calls `redis.publish(...)`, raises `AttributeError`, stop-button is broken on RedisCluster setups.

Multiple proposed fixes (`spublish`, `execute_command`, PR #20803) but none merged.

**Mitigation: don't use Redis Cluster.** Use Sentinel. (Note: this is **not** a recommendation — Sentinel is the operating reality for this environment; this is a warning *against* RedisCluster.)

### #23987 — Sentinel coroutine-not-awaited regression in 0.9.1 (FIXED in 0.9.4)

Opened 2026-04-22, **closed 2026-05-08** by tjbck. `SentinelRedisProxy.__getattr__` regression introduced via the `/ready` endpoint PR (#22507) caused readiness probe and login to fail with `'coroutine' object is not callable`. Fix shipped in 0.9.4 (released 2026-05-09). On any 0.9.0–0.9.3 deployment with Sentinel: upgrade to 0.9.4 immediately, or pin to 0.9.0 if upgrade is blocked. **Validate the readiness probe + login flow on a staging cluster after upgrade.**

### #23939 — Loading and login issues on 0.9.0/0.9.1 (CLOSED 2026-04-22)

**Closed 2026-04-22** — re-probed 2026-07-21. This skill listed it among the
*open* issues through two verification passes, including one dated 2026-05-10,
by which point it had been closed for over two weeks. The technical content below
still stands as history for anyone on 0.9.0/0.9.1.

Opened 2026-04. 39 comments. Includes a `KeyError` in socketio's `enter_room` (bidict) on connect — Socket.IO state corruption on connect path. `Classic298`'s diagnosis pivoted the thread to NFS-backed SQLite I/O ("MUST use Postgres for multi-replica"), but the underlying Socket.IO breakage on 0.9.0/0.9.1 is real and a separate concern.

### #23650 — PR closed unmerged: evict Socket.IO room subscriptions when access revoked

Opened 2026-04-12, closed without merge 2026-09-22. A user whose access to a channel or note is revoked keeps receiving its live updates until they disconnect. No merged fix is recorded.

## Fixed issues — what shipped, when

### #35445 / #35446 / #35447 — full-reply copies to other tabs and Valkey (v0.14.0)

From v0.12.0 through v0.13.5 the tab that sent a message received only new text, but every other tab on that chat (a second tab, a reload, a shared-chat viewer) received the whole accumulated reply about every 150 ms, and with `WEBSOCKET_MANAGER=redis` those copies were also published for every saved chat. Measured in the issue: one extra tab took one long chat from 7% to 38% of a core. #35446 covered the Valkey resume snapshot being rewritten in full at each tool step (210 MB for a 2 MB reply); #35447 the whole-message resend and re-save for channel replies (about 7 per second to every online member). Fixed in v0.14.0 (commits `209ffacbf`, `364cddba2`); not in v0.13.5. No env var bounds it: upgrade.

### #35628 — silent Sentinel master freezes the whole process (v0.14.0)

`RedisLock` and `RedisDict` used the synchronous Redis client on the event loop, so a Sentinel master that stopped answering without a TCP reset (lost host, partition, frozen process) blocked every request, `/health` included, and every websocket event for 5–10 s. Fixed in v0.14.0 (PR #35659, commit `c8d07ed15`).
### Sentinel failover on busy connections (v0.14.1)

After a Sentinel failover, connections that were busy during the switch kept sending commands to the old master, so writes failed or were lost. Redis Cluster treated the whole cluster as down when the node named in `REDIS_URL` failed, and moved keys returned "TTL exhausted". Fixed in v0.14.1 by the `redis==8.2.1` bump (PR #36372); no env var. After the upgrade rerun the Sentinel failover check in SKILL.md §Staging validation.

### #34752 — per-deployment Socket.IO channel (declined)

A `WEBSOCKET_REDIS_CHANNEL` setting to isolate deployments sharing one Valkey was closed without implementation. Room channels already keep chat, user and note traffic apart; only small control traffic stays on the shared `socketio` channel. The project does not recommend sharing one Valkey between deployments.

### #29976 / #29977 — Redis blips no longer take down auth or session cleanup (v0.11.4)

Both fixed 2026-09-14, shipped v0.11.4. **#29977**: the sign-in rate limiter did synchronous, unbounded Redis round-trips inline on the event loop, so a slow (not even down) Redis froze the whole worker for every request, not just the one signing in — PR #29977 made it async against `request.app.state.redis`. **#29976**: the websocket session-pool reaper's lock-acquire sat outside its `try`, so the first `ConnectionError` ended the cleanup coroutine for the life of the process with only a swallowed "Task exception was never retrieved" at shutdown — PR #29976 wraps the whole loop body and retries. Both are Redis-only; the in-memory fallback path was never affected.

### #22734 — RedisDict.set() race condition

Closed (fix in 0.8.x dev, then 0.9.0). `RedisDict.set()` did pipelined `DELETE + HSET` (non-atomic). Concurrent reader saw empty hash → "Model not found" intermittents at scale. Fix: HSET first, HDEL only stale keys (no DELETE-then-HSET window). `socket/utils.py::RedisDict.set`.

Comment in fixed code: *"We never DELETE the whole hash — this eliminates the race window where concurrent readers would see an empty models dict."*

### #21410 — Memory leak in SESSION_POOL, USAGE_POOL, YdocManager

Closed. `RedisDict` had no TTL/eviction; `USAGE_POOL` not cleaned on disconnect; `YdocManager._updates` grew unboundedly. Both Redis RAM and Python RAM grew without bound until restart. Addressed by the v0.9 socket refactor (PR #16693, an earlier TTL attempt, closed unmerged).

### #18073 — Redis ReadOnlyError after upgrade to 0.6.32 (Oct 2025)

Closed. PR #17223 introduced `starsessions` Redis backend without a Sentinel-aware client → writes went to read-only replica. Fixed in `861953fd2d`.

### #19401 — Redis Sentinel auth bug (password not passed to Sentinel client)

Closed Nov 2025.

### #16979 — RedisLock REDIS_KEY_PREFIX bug

Closed Aug 2025. Lock keys ignored prefix → collisions across deployments sharing one Redis. Fixed.

### #16157 — Backend cannot connect to Redis Cluster

Closed Aug 2025. Foundational cluster-mode work. (Note: even with this fixed, Cluster has the unfixed #19840 `publish()` bug; Sentinel is the way.)

### #20142 — `YDocManager.remove_user_from_all_documents` throws on WebSocket disconnect with Sentinel

Closed Dec 2025.

### #18223 — Redis exception in ydoc manager when working with AWS ElastiCache

Closed Oct 2025.

### #18950 — `/api/models` slow and very heavy with larger instances

Closed Nov 2025. 4.3 MB payload for 350 models because `meta.profile_image_url` returned for every model, plus `get_filtered_models` calling `has_access` per-model with no preloaded group IDs (~4.7s → ~0.2s after fix). PR #19097 + tjbck strip commit. Full chronology in `references/icons-thumbnails.md`.

### #11934 — Large Base64-Encoded Images in `model.meta` cause performance problems

Closed. Mar 2025 — this is the originally-flagged version of the issue eventually fixed in 0.6.37.

### #12325 — Microsoft SSO profile pictures cause severe degradation

Closed. 30s admin loads with 5 users — admin panel fetched full base64 SSO avatars (1–10 MB each) on every page. Fixed by allowing `OAUTH_PICTURE_CLAIM=""` / `OAUTH_UPDATE_PICTURE_ON_LOGIN=false`.

### #14340 — Multi-pod task cancellation broken

Closed (Jun 2025). `tasks.stop` only knew about its local pod's in-memory task dict. Fixed via Redis pub/sub broadcast in commits `db3c26ab` / `ea8dc333`.

### #18366 — Multiple uvicorn workers do not refresh config from DB

Closed Oct 2025.

### #10278 / #10365 — Replicas don't update certain settings until pod restart (split-brain)

Closed Feb 2025. Original split-brain config-refresh bug.

### Inflated active user count, never goes down (fixed 0.6.41)

Fixed in 0.6.41. Counter moved from socket-based USER_POOL to DB-backed heartbeat. *"Resolving long-standing issues where Redis deployments displayed inflated user counts due to stale sessions never being cleaned up on disconnect."* Commit `70948f880`.

## The April 2026 batch — what came in 0.9.0–0.9.4

This is the burst of multi-pod robustness work that, combined with the icon fixes from Nov 2025, makes today's situation materially better than early 2026.

| PR | Date | What it does |
|---|---|---|
| #22507 | 2026-03-15 | Added `/ready` endpoint that returns 200 only after startup + DB ping + Redis ping. Use as readiness probe. (Caused #23987 Sentinel regression.) |
| #22980 | 2026-03 | WebSocket heartbeat handler no longer blocks the event loop. |
| #22734 | 2026-03 | RedisDict.set race condition fix. |
| #23571 | 2026-04-11 | Enable TCP `SO_KEEPALIVE` on all Redis client connections. Lets the kernel detect dead peers on idle pooled connections. |
| #23572 | 2026-04-11 | Honor `REDIS_SOCKET_CONNECT_TIMEOUT` on non-Sentinel clients. |
| #23573 | 2026-04-11 | Add `REDIS_HEALTH_CHECK_INTERVAL` for stale-pooled-connection detection. |
| #23642 | 2026-04-12 | Invalidate stale Socket.IO sessions on role change and user deletion. |
| #23649 | 2026-04-12 | Apply `REDIS_KEY_PREFIX` to `tool_servers` and `terminal_servers` cache keys. |
| #23709 | 2026-04-14 | **Replace BaseHTTPMiddleware with pure ASGI implementations.** Major perf fix — removes serialization bottleneck under concurrency. |
| #23829 | 2026-04-17 | Fix `chat:outlet` update overwritten by stale write-back (race in event ordering). |
| #24015 | 2026-04-24 | `perf: redirect default model profile image to canonical static URL`. Browser caches one asset. |
| #24412 | 2026-05-08 | Arena model profile images (issue; shipped in v0.9.4, 2026-05-09). |
| #24420 | 2026-05-08 | `profile_image_url` validation — replace brittle allowlist with safe-scheme validation. |

Plus the Nov–Dec 2025 work:

| PR | Date | What it does |
|---|---|---|
| #18996 | 2025-11 | User-specific Socket.IO rooms — eliminates O(N) user fan-out on each event. |
| #19097 | 2025-11-11 | Preload group IDs, drop `profile_image_url` from list responses. |
| #19395 | 2025-11-27 | Redis-shared `MODELS` state (commit `b5e5617a4`; issue #19395 closed 2025-12-14). |
| #19488 | 2025-12 | `rediss://` (TLS) restored via python-socketio 5.15.0. |
| #19519 | 2025-12-21 | Base64 stripped from "most endpoints". |
| #19871 | 2025-12-11 | Use `SCAN` instead of `KEYS` for Redis Cluster compatibility. |
| #19959 | 2025-12 | Model avatar Cache-Control headers. |
| #20076 | 2025-12 | MCP OAuth tool servers work in multi-node via lazy-load from Redis. |
| #20145 | 2025-12-31 | `SentinelRedisProxy` async-generator handling for `YDocManager.remove_user_from_all_documents`. |

## Summary table — what to know at a glance

| Concern | Status |
|---|---|
| Custom model icons crash multi-pod | Fixed in 0.6.37–0.9.4. Spot-check non-model endpoints. |
| Inflated active user count | Fixed in 0.6.41. |
| `/api/tasks/stop` doesn't reach all pods | Fixed for Sentinel; fixed on RedisCluster from v0.11.2 (#19840). Sentinel stays the topology. |
| RedisDict.set race ("Model not found") | Fixed in 0.8.x dev / 0.9.0. |
| Memory leak in SESSION_POOL etc. | Fixed in 0.9.x. |
| WS heartbeat blocking event loop | Fixed in 0.8.x. |
| Sentinel ReadOnlyError | Fixed Oct 2025. |
| Sentinel auth password | Fixed Nov 2025. |
| Sentinel coroutine-not-awaited (0.9.1) | Fixed in 0.9.4 (#23987 closed 2026-05-08). Upgrade required for Sentinel users on 0.9.1–0.9.3. |
| Direct-connection chat with `workers > 1` | Fixed in v0.11.4 (#15162). |
| Socket.IO frame amplification (#23733) | GitHub issue closed won't-fix 2026-08-11, but the amplification itself is **fixed in v0.11.1** (streaming rebuild emits deltas, not full messages). Still applies on <v0.11.1. Keep `CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE=10` regardless. Other-tab and shared-viewer copies on v0.12.0–v0.13.5 are fixed only in v0.14.0 (#35445). |
| Helm chart bundled Redis is no-PVC | Disable, use external Valkey. |
| Helm chart no HPA/PDB/probes | Add yourself. |
| Helm gateway-API WS appProtocol | Fixed: `service.appProtocol: kubernetes.io/ws` (chart ≥14.11.0, #383). |

## See also

- `references/issue-23733.md` for the deep dive on the open structural bug.
- `references/configuration.md` for the env vars introduced by these fixes.
- `references/sources.md` for direct GitHub issue/PR links.
