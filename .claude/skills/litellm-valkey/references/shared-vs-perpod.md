# Per-pod vs shared — the truth table

Which enforcement is actually fleet-wide, how stale each shared view can be, and what breaks it. Python line numbers in this file are from the July snapshot and have moved: find code by symbol. The Redis stores are Rust from v1.110.0 and the v3 limiter engine from v1.112.0.

## The table

| Enforcement | Shared via Redis? | Staleness / failure mode |
|---|---|---|
| RPM / TPM (v3 limiter, default) | Yes — Lua per request | Local pre-check can over-reject up to `window_size` after the shared window rolled (`should_rate_limit` local OVER_LIMIT short-circuit); **any** Redis error → per-pod counters |
| `max_parallel_requests` | Yes — ZSET gauge + Lua | Slot leak self-heals only after `PARALLEL_REQUEST_SLOT_TTL_SECONDS=3600` (hardcoded); Redis error → per-pod gauge in a 200-entry LRU; only the `api_key` descriptor carries it today |
| TPM token reservation | Yes — `CHECK_AND_INCREMENT_BY_N` Lua | On cluster: not atomic across descriptors, refunds best-effort |
| Key/team/user/org budgets | Yes — `spend_counter_cache` + `async_set_max` (Lua CAS-max) | 60s in-memory tier; fails open unless `fail_closed_budget_enforcement` |
| Router cooldowns | Yes — DualCache | Reads throttled to 10s (below); ≤v1.109 **writes are sync/blocking** on the async path; sync-write `str()` serialization can make entries unreadable (see `config-reference.md` §sync-async) |
| usage-based-routing-v2 tpm/rpm | Eventually | Local increment immediate; Redis flush every `DEFAULT_REDIS_SYNC_INTERVAL=1`s; reads up to 10s stale → N pods can overshoot by ~N×1s of traffic |
| Provider/tag budget routing | Eventually | Same 1s queue; queue **dropped** on Redis error |
| Deployment-level TPM | **No** ≤v1.109 (#27736, stale-closed) | RPM batch-syncs to Redis (#9357); TPM never did → effective ceiling `tpm × N_pods`. From v1.110.0 the Rust router's `router_usage` store writes deployment tpm and rpm to Redis in one pipeline; load-test before relying on it |
| Virtual-key auth cache | **No** unless `litellm_settings.enable_redis_auth_cache: true` | 60s per-pod TTL; key revocation/team deletion lags per pod. The in-memory tier holds 200 entries per worker by default: raise `general_settings.user_api_key_cache_max_size` when active keys exceed it |
| Spend → DB buffer | Yes — RPUSH/LPOP lists | <v1.98.0 **at-most-once**: leader LPOPs then commits; "Data already popped from Redis may be lost". v1.98.0+ restores drained transactions to in-memory queues on commit failure (`Restoring N transaction sets to in-memory queues`, `redis_update_buffer.py`); drain capped at `MAX_REDIS_BUFFER_DEQUEUE_COUNT=100`/cycle → sustained overproduction grows the list unboundedly before v1.115.0; from v1.115.0 each list is trimmed to `REDIS_TRANSACTION_BUFFER_MAX_LEN` (10000) and expires `REDIS_TRANSACTION_BUFFER_TTL_SECONDS` (86400) after its last write, so in a long DB outage the oldest spend is **lost** with only a warning: raise both first; daily tag spend already drained is lost if the writer dies before the DB commit (open #50317) |
| Cron jobs (budget reset, key rotation, session cleanup, prometheus budget metrics, CloudZero/Vantage/FOCUS export) | Yes — `PodLockManager` (SET NX EX + Lua compare-and-delete) | Lock TTL `DEFAULT_CRON_JOB_LOCK_TTL_SECONDS=60`; call sites guard on `pod_lock_manager.redis_cache` — **no Redis = every pod runs the job unlocked**, not "job never runs" |
| Shared health checks | Yes | `release_health_check_lock` is non-atomic GET-then-DEL — unlike PodLockManager |
| DB config params | Cached per pod | `litellm_config_cache` 60s both tiers; `invalidate_config_param` deletes local + Redis; <v1.96.0 other pods serve stale config up to 60s. v1.96.0+ pushes changes over pub/sub channel `litellm_proxy.config_change` (needs the coordination Redis and an ACL channel grant) |
| Response cache | Yes (when redis) | **No in-memory tier** — `Cache.cache` is a bare `RedisCache`: every lookup is a Redis GET on the request path |

## The four staleness constants

- **1s** — `DEFAULT_REDIS_SYNC_INTERVAL`: flush cadence for routing/budget increment queues.
- **10s** — `default_redis_batch_cache_expiry` (; settable via `cache_params.default_redis_batch_cache_expiry`, **undocumented**): `DualCache.async_batch_get_cache` serves the in-memory copy and skips Redis for this long per key (`301-310`). This is the real staleness bound for `lowest_tpm_rpm_v2.async_get_available_deployments` and `CooldownCache.async_get_active_cooldowns`.
- **60s** — in-memory TTLs: `spend_counter_cache`, `litellm_config_cache`, `user_api_key_cache` (`user_api_key_cache_ttl`), cron lock TTL.
- **3600s** — `PARALLEL_REQUEST_SLOT_TTL_SECONDS` (hardcoded): the only self-heal for leaked parallel slots (relevant to open #34534, MCP slot leak).

## In-memory tier semantics that surprise

- **Every DualCache's local tier is `InMemoryCache(max_size_in_memory=200, default_ttl=600)`** — 200 entries, not configurable (the virtual-key auth cache is: `general_settings.user_api_key_cache_max_size`). >200 hot keys (keys × descriptors across tenants) thrash the local tier; correctness survives while Redis is healthy because Redis is authoritative, but the *fallback* paths and the local parallel-slot registry silently lose state under pressure.
- **TTL is not refreshed on rewrite** (`allow_ttl_override`): a counter keeps its original expiry regardless of updates — bounds, but does not eliminate, the local over-reject window after the shared window rolls.
- **`DualCache.async_delete_cache` clears this pod + Redis only**; the only cross-pod invalidation is pub/sub for config sync (v1.96.0+) and the virtual-key auth cache (`litellm_proxy.auth_cache_invalidation`, v1.97.0+); everything else waits out its TTL. Deleted models ghost in other workers (#27852, stale-closed unfixed); customer mutations don't invalidate Redis end-user counters (stale-closed #31838/#31839).

## Multi-instance correctness checklist

1. `GET /coordination_redis/settings` → `source` non-null on every pod.
2. `enable_redis_auth_cache: true` if key revocation must propagate in less than 60s/pod.
3. `fail_closed_budget_enforcement: true` if budget overruns cost real money.
4. Accept that deployment-level TPM (#27736) and soft budgets (#33330) are per-pod — `model_max_budget` reads are shared only from v1.101.0 (#33325) — size limits with `× N_pods` headroom in mind or enforce at key/team level, which is shared.
5. End-to-end 429 canary after every failover (see `silent-degradation.md`).
