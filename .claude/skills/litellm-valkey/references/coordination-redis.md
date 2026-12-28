# The coordination Redis — resolution, config surface, verification

Line numbers in this file are from the July snapshot and have moved: find code by symbol. The resolution order below holds through v1.113.x.

## What "coordination" covers (and what it doesn't)

The coordination Redis (`redis_usage_cache` internally) backs: v3 rate limiting (Lua scripts), spend counters (`spend_counter_cache`, `RedisCache.async_set_max` Lua CAS-max), the spend→DB transaction buffer (RPUSH/LPOP lists), the pod lock manager / cron leader election (`SET NX EX` + Lua compare-and-delete), shared health checks, config param cache, CLI SSO sessions, MCP OAuth token store + distributed locks, and the scheduler/priority queue. The **response cache** (`litellm.cache`) and the **router cache** (cooldowns, usage-based routing) are separate objects that may or may not share the same client.

Three Redis client sets a "normal" prod config creates:

1. `router_settings.redis_*` → `Router._create_redis_cache` (`824-840`) → `Router.cache` (cooldowns, tpm/rpm routing, scheduler).
2. `litellm_settings.cache_params` → `Cache` → `litellm.cache.cache`, borrowed as `redis_usage_cache`.
3. Semantic caches build their own `Redis.from_url` pair bypassing `_redis.py` entirely.

Each `RedisCache` builds a sync client + async client + `BlockingConnectionPool`, so 2 configured backends ≈ 4 clients + 2 pools per pod (see `config-reference.md` §connection-churn for the 600s rebuild issue).

## Resolution order (the 4 sources)

Mirrored by `_coordination_redis_source`:

1. **`general_settings.coordination_redis`** — `CoordinationRedisParams`: `host, port, username, password, url, ssl, startup_nodes, sentinel_nodes, sentinel_password, service_name, aws_iam_auth, aws_iam_user_name, aws_iam_cache_name, aws_iam_region, aws_iam_serverless` plus any extra key, forwarded to the client (`socket_timeout`, `max_connections`, `namespace`, `ssl_*`). Raise `socket_timeout` here for `Timeout reading from` errors. Validated at (`_init_coordination_redis`); runs **before** cache init, so it takes precedence. First-class since **v1.93.0** (PR #32661, merged 2026-07-11). Values support `os.environ/VAR` refs. **No `namespace` field** — see §namespacing.
2. **DB-persisted block** (Admin UI writes it): loaded at, `7718-7755`; applied after the file config, so the DB copy **silently outranks config.yaml** (before v1.115.0 for the rate limiter only: spend counters, auth cache and router kept the Redis resolved first, PR #58305). Audit-logged, but nothing warns that the file value is being shadowed.
3. **Borrowed response cache**: `_init_cache` — the cache backend is attached as the usage cache iff it is a `RedisCache`/`RedisClusterCache`. Semantic/disk/s3 backends are not borrowed.
4. **`REDIS_*` env fallback**: `_build_redis_usage_cache_from_environment`, gated by `_environment_has_redis_connection_target`, which counts `REDIS_HOST`+`REDIS_PORT`, `REDIS_URL`, `REDIS_CLUSTER_NODES`, and `REDIS_SENTINEL_NODES`. Added in the v1.93.0 window (PR #32635: "build redis usage cache from REDIS_* env when cache backend is not Redis").

**The `cache: true` gate (<v1.101.0 only).** From v1.101.0, `_init_coordination_redis_env_fallback` runs after config load whenever no block and no borrowed cache produced a coordination Redis — no `cache: true` needed. It is gated on a 2s boot ping: an unreachable or malformed env target logs `cross-pod coordination stays in-memory` and is never retried until restart, so a Redis that is down while a pod boots leaves that pod per-pod for its lifetime. Docs that say env vars alone are not enough describe older images. On older images: sources 3 and 4 execute inside `_init_cache`, which is only called from the config branch `elif key == "cache" and value is True`. Consequences:

- `REDIS_HOST`/`REDIS_URL` env alone, **no** `litellm_settings.cache: true`, **no** `coordination_redis` block → `redis_usage_cache` stays `None` → rate limits, spend counters, pod locks all per-pod. ("Redis … shares rate limit counters, router state, and the response cache across instances") and ("Required once you run more than one instance") both omit this precondition.
- The env fallback is otherwise reachable only via `_get_transaction_buffer_redis_cache` when `use_redis_transaction_buffer: true`.
- **#26233 (<v1.93.0; closed as fixed 2026-12-14)**: the guard `len(cache_params.keys()) == 0` means *any* key in `cache_params` — even `mode: default_off` — suppresses the env fallback. Symptom: single knob added to cache config, multi-pod spend tracking silently breaks.

**The router gate.** `Router.__init__` creates its Redis cache only when `redis_url` or (`redis_host` **and** `redis_port`) is passed; it does not read env vars. `router_settings: {redis_host: x}` without `redis_port` → in-memory router cache, no warning. Mitigation: back-fills `router.cache.redis_cache` from `redis_usage_cache` when one exists — so the visible symptom depends on whether another source produced a coordination Redis.

## Verification endpoints (admin-only)

- `GET /coordination_redis/settings` — returns the live (credential-redacted) config **and `source`**: `"coordination_redis"` (explicit block, file or DB), `"cache_backend"` (borrowed), `"environment"`, or null (per-pod mode).. `_coordination_redis_source` evaluates config/env, never the live `redis_usage_cache`: `"environment"` is reported even when the env client was never built (<v1.101.0 without `cache: true`) or failed its boot ping, and a DB-saved block shows before the restart that applies it.
- `POST /coordination_redis/settings` — persists a block to the DB (this is how the UI shadows the config file).
- `POST /coordination_redis/settings/test` — builds a throwaway client from submitted params (redacted credential fields fall back to saved values) and pings it..
- `GET /cache/ping` — response cache **only**, and only when `litellm.cache.type == "redis"`. Blind to a dedicated coordination Redis. Same for `/cache/flushall` — which, when the client is borrowed, wipes rate-limit counters, spend counters, spend buffer lists, and cron locks along with the cache ( → `redis_client.flushall`).

`scripts/litellm-redis-preflight.sh` chains these.

## Helm chart wiring

The single `litellm/deploy/helm/litellm` chart (upstream repo; the old `helm/litellm-helm` chart with a bundled Redis subchart is gone) ships **no Redis and no Sentinel values**:

- `redis.host` (or `passwordSecret.hostKey` / `urlKey`), `redis.port`, `redis.passwordSecret.*`, `redis.ssl`, `redis.sslCertReqs`, `redis.sslCaCerts` render `REDIS_HOST`/`REDIS_PORT`/`REDIS_PASSWORD`/`REDIS_SSL*` env vars, which feed the env fallback (§Resolution order, source 4; needs v1.101.0+).
- `redis.cluster: true` renders `REDIS_CLUSTER_NODES` with `host:port` as the single seed.
- Sentinel: put an explicit `general_settings.coordination_redis` block (`sentinel_nodes`, `service_name`, `sentinel_password`) under `gateway.config.proxy_config`; a top-level `proxy_config` (the old chart's key) is silently ignored. The block overrides the chart's env vars.
- Response caching stays off unless `gateway.config.proxy_config.litellm_settings.cache` enables it.
- Migrating a values file from the old chart: `redis.enabled: true` has no equivalent; point `redis.host` at your own Redis or Valkey.

Validate the rendered config with `helm template <release> <chart> -f <values.yaml> | grep -A8 coordination_redis` before rollout; no output means the block did not reach the ConfigMap.

## Namespacing — two deployments, one Valkey

`cache_params.namespace` sets `self.cache.namespace` and `check_and_fix_namespace` prefixes every key on that client — **including** rate-limit and lock keys *when the client is borrowed*. `CoordinationRedisParams` declares no `namespace` field but allows extra keys and forwards them to `RedisCache`, so `namespace: <name>` in the block prefixes coordination keys too. `cache_params.namespace` on its own (no `coordination_redis` block) prefixed the native Rust stores only from **v1.113.0**; on v1.110.0–v1.112.x those keys stayed unprefixed. Without it — and always for env-only coordination, which cannot carry one — keys are **unprefixed**: `cronjob_lock:*`, `litellm_spend_update_buffer`, `{api_key:…}:requests`. Two LiteLLM deployments pointed at one Valkey DB then interleave locks and counters. Give each deployment its own namespace, logical DB, or instance.

Before v1.100.0, `check_and_fix_namespace` used `key.startswith(self.namespace)`, so a key that begins with the namespace string (e.g. `litellm_spend_update_buffer` under namespace `litellm`) escaped prefixing — and an ACL scoped to `~<namespace>:*` denies it. v1.100.0+ requires the `:` delimiter.

## Migrating a pre-v1.93 borrowed-cache deployment to `coordination_redis`

For a fleet where coordination borrows the response-cache client (source `cache_backend`) — the standard pre-v1.93 Sentinel topology:

1. Add a `general_settings.coordination_redis` block mirroring the current `cache_params` connection values (same Redis is fine initially; before v1.110.0 this already gives coordination its own circuit breaker, from v1.110.0 the breaker is per Redis server, so only a block on a different server decouples enforcement from cache failures; see `silent-degradation.md`).
2. Roll all pods (the block is read at startup), then confirm `GET /coordination_redis/settings` reports `source: "coordination_redis"` on every pod — the explicit block outranks the borrow, no cache config change needed.
3. Optionally repoint the block at a dedicated Redis/Valkey later; keys are unprefixed (§Namespacing), so counters and locks start fresh on the new instance — expect one rate-limit window and one spend-sync cycle of discontinuity, and roll during low traffic.
4. Keep `cache_params` untouched throughout — response caching and coordination are now independent.

Do NOT do this by deleting `cache_params` first: removing `cache: true` without an explicit block lands in per-pod mode (the `cache: true` gate above).

## History: how the Sentinel/Cluster asymmetry arose

- The response cache accepted both Cluster (`redis_startup_nodes`) and Sentinel (`sentinel_nodes`/`service_name`, `REDIS_SENTINEL_NODES`) long before the core path did; `docs/proxy/caching.md` documents both.
- `router_settings` accepted only `redis_host/redis_port/redis_password/redis_url`. Feature request #22796 (Sentinel in `router_settings`, for "cooldown tracking, RPM/TPM limits") was **closed by the stale bot 2026-06-11 — never implemented**. `REDIS_CLUSTER_NODES` was ignored on the router path until #22748.
- Practical pre-v1.93 workaround was configuring the *response cache* with Sentinel and letting coordination borrow the client — which coupled cache health to enforcement health (see `silent-degradation.md` §circuit-breaker) and is what most Sentinel deployments were actually running.
- v1.93.0 (2026-07-11 merge window) shipped the clean split: #32661 (`coordination_redis` block + env fallback + `/coordination_redis/*` endpoints), #32635 (env fallback for non-Redis cache backends), #32662 (chart + terraform surface).
