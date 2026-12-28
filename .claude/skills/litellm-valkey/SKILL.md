---
name: litellm-valkey
description: |-
  Run a LiteLLM proxy on several pods with Redis or Valkey (standalone, Sentinel or Cluster) so rate limits, budgets and router state are really shared. LiteLLM silently falls back from Redis to per-pod in-memory limits through several code paths, so a fleet enforces N times its limits. Covers which Redis config wins (including `coordination_redis` and the UI-stored value), Sentinel and Cluster support per subsystem, what is per-pod vs shared and how stale, knobs that do nothing, and open issues.
when_to_use: |-
  Use for LiteLLM with Redis, Valkey, Sentinel or Cluster, rate limits or budgets not enforced across pods, wrong spend, `BudgetExceededError`, stuck `max_parallel_requests`, `No connection available`, CROSSSLOT, or limits that only work sometimes. Not for response-cache tuning or the management API (`litellm-api`).
---

# LiteLLM proxy + Redis/Valkey multi-pod — operator reference

Target: operating LiteLLM proxy with 2+ replicas (typically the in-repo Helm chart) where Redis or Valkey is supposed to make rate limits, spend/budget enforcement, cooldowns, and locks fleet-wide. Checked through **v1.115.1** (latest stable); **v1.108.x** is the LTS line (v1.108.35). LiteLLM releases weekly: confirm any claim on the deployed tag. **From v1.110.0 the Redis stores (rate limits, spend counters, router usage, cooldowns, auth cache, session pins) run as native Rust; from v1.112.0 so does the v3 limiter engine.** Config surface, endpoints, key shapes and the limiter fallback log strings are unchanged, but Python line references no longer apply: find code by symbol or log string. Images before v1.110.0, including LTS v1.108.x, run the Python implementation.

Sibling skill: the proxy's management REST API (keys, teams, budgets semantics) is **`litellm-api`**. Migrating the Redis itself to Valkey is **`redis-to-valkey`**.

The single most important thing to internalize: **when Redis fails — or is never wired in — LiteLLM does not fail. It silently enforces everything per-pod.** No 5xx, no metric, log-level `warning` at best. A fleet of N pods enforces N× every rate limit and lets budgets drift. Verifying that coordination is *actually* shared is the operator's job; nothing in the product surfaces the loss. Read `references/silent-degradation.md` first.

## Which Redis am I actually coordinating through?

The coordination Redis (rate limits, spend counters, pod locks — NOT the response cache) is resolved in this precedence order (`proxy_server.py` `_init_coordination_redis` → `_init_cache`):

1. **`general_settings.coordination_redis`** in config.yaml — the only clean way to point coordination at its own Redis. First-class since **v1.93.0** (PR #32661, 2026-07-11). Documented in `docs/proxy/coordination_redis.md`; the DB shadowing and `source` semantics below are not.
2. **A `coordination_redis` block persisted in the DB by the Admin UI** — applied after the config file, so it **silently outranks** it. GitOps drift hazard. **Before v1.115.0** the saved block moved only the rate limiter when another Redis was already resolved (file, cache or env): spend counters, auth cache and router stayed on that one (PR #58305). On those versions set the block in the config file only.
3. **Borrowing the response-cache client** — iff `litellm_settings.cache: true` and the cache backend is plain Redis (`RedisCache`/`RedisClusterCache`). A semantic/disk/s3 cache is not borrowable.
4. **`REDIS_*` env fallback** — **≥v1.101.0**: applies with or without `cache: true`, but only if the target answers a 2s ping at boot; unreachable or malformed → warning `cross-pod coordination stays in-memory`, and that pod stays per-pod until restarted. **<v1.101.0**: steps 3 and 4 live inside `_init_cache`, which only runs on the `cache: true` branch — **`REDIS_HOST` alone, with no `cache: true` and no `coordination_redis` block, coordinates nothing**. Prefer the explicit block on any version: it is the opt-in that fails loudly.

Two more traps in the same area:

- **#26233, <v1.93.0 only**: putting *any* key in `cache_params` (even `mode: default_off`) made the proxy ignore `REDIS_*` env vars for the usage cache. From v1.93.0 (PR #32635) coordination still builds from `REDIS_*`; only the response cache stays in memory.
- `Router` only creates its own Redis cache when `redis_url` or `redis_host` **and** `redis_port` are set; `redis_host` without `redis_port` silently yields an in-memory router cache, and the router does not read env vars itself. (The proxy back-fills `router.cache.redis_cache` from the coordination Redis when one exists.)

**Verify, don't assume:** `GET /coordination_redis/settings` (admin) returns `{"values": {...redacted config...}, "fields": [...], "source": "coordination_redis"|"cache_backend"|"environment"|null}` — `source` names which of the four sources won; **null means per-pod mode**. `source` is *predicted* from config and env, not read from the live client: `"environment"` only means `REDIS_*` names a target — still per-pod on <v1.101.0 without `cache: true`, or after a failed boot ping — so confirm the boot log line `using a standalone Redis built from REDIS_*` on every pod. A DB block saved but not yet applied by a restart also reports `"coordination_redis"`. `POST /coordination_redis/settings/test` pings with candidate params (`{"settings": {}}` tests the saved block; HTTP 400 when no block is saved or configured, so also for a healthy `cache_backend` or `environment` source). `GET /cache/ping` tests **only the response cache** — it is blind to a separate coordination Redis. `scripts/litellm-redis-preflight.sh` runs the whole check.

## Sentinel and Cluster — support matrix that moved late

A commonly-remembered version of this is "one function supported Sentinel, the other Cluster". The real historical split: the **response cache** (`cache_params`) supported both Sentinel and Cluster for years; the **core/coordination path had no direct Sentinel config at all until v1.93.0** (and its Cluster wiring had gaps, #22748). The feature request for Sentinel in `router_settings` (#22796) was never implemented — the stale bot closed it 2026-06-11; `coordination_redis` landed by another route a month later.

| Capability | Since | Notes |
|---|---|---|
| Sentinel for coordination (`coordination_redis.sentinel_nodes` + `service_name`) | **v1.93.0** | PR #32661. The chart `litellm-helm` rendered it from `redis.sentinel.enabled` + `redis.sentinel.masterSet` (PR #32662); that chart was retired in v1.111.0 and its replacement (`litellm/deploy/helm/litellm`) has no Sentinel values, so put the block in `gateway.config.proxy_config` (a top-level `proxy_config` is silently ignored) |
| Sentinel via `REDIS_SENTINEL_NODES` env for the usage cache | v1.93.0 | `_environment_has_redis_connection_target` counts it — but only reachable per the resolution rules above |
| Cluster for coordination (`startup_nodes` / `REDIS_CLUSTER_NODES`) | earlier, gaps until ~v1.9x | router-path `REDIS_CLUSTER_NODES` was ignored (#22748); the cluster `EVALSHA ... same key slot` warning (#25049) was stale-closed without a fix. CROSSSLOT on Redis Enterprise / Azure Managed Redis: set `litellm_settings.force_redis_hash_tag_grouping: true` (v1.106.0+, PR #45085; default false). `RedisClusterCache` gets one async client per event loop and waits for a pool slot instead of tripping the breaker from v1.108.0 |
| Sentinel bugs reported on older images | stale-closed, no fix PR | wrong password kwarg (#20734), SSL/kwargs not forwarded to master (#21197), DB index (#10276). Current code forwards the connection kwargs to `master_for` and sets `sentinel_password` on the monitors; test Sentinel auth and TLS on an older image before rollout |

Cluster mode changes semantics, not just topology: the v3 rate limiter's all-or-nothing check across key/user/team descriptors degrades to per-slot Lua calls with best-effort refunds (a crash mid-loop inflates counters until window expiry), `SCAN`-based paths silently return `[]`, and the version probe fails (per-node `INFO`) so Redis ≤6 clusters get sent Redis-7 command forms. Details + Sentinel rough edges: `references/cluster-sentinel.md`.

## Triage table

| Symptom | Probable cause | Where |
|---|---|---|
| Limits enforce ~N× configured across N pods | Coordination never wired (resolution order above) or silent fallback after Redis errors | `references/coordination-redis.md`, `references/silent-degradation.md` |
| Rate limiting AND budgets break together for ~60s bursts | Shared Redis circuit breaker: 5 consecutive failed ops fast-fail every call that shares it for `REDIS_CIRCUIT_BREAKER_RECOVERY_TIMEOUT=60s`. The borrowed cache client shares it; from v1.110.0 the breaker is per Redis server, so a `coordination_redis` block on the same host still shares it | `references/silent-degradation.md` |
| False `BudgetExceededError`, `/key/info` shows spend under budget; Redis flush "fixes" it | Redis spend counters inflate/drift (stale-closed #30460; open #27735, #52577 holds from a crashed pod); nothing reconciles them across pods | `references/known-issues.md` §spend-drift |
| Effective RPM/TPM is half of configured | v3 limiter double-counts team per-model descriptors (#34140, closed 2026-11-09 with no matching fix PR; load-test the deployed tag) | `references/known-issues.md` |
| Deployment TPM ceiling = `tpm × N_pods`, zero 429s | Deployment-level TPM is per-pod — RPM batch-syncs to Redis, TPM never did (stale-closed #27736). From v1.110.0 the Rust router writes deployment tpm and rpm to Redis in one pipeline: re-run the 429 canary before sizing for `× N_pods` | `references/known-issues.md` |
| Key wedges into 100% 429s until proxy restart | Older images: MCP tool calls leak `max_parallel_requests` slots (#34534; not reproducible on main 2026-12-17, first good tag unknown): test on the newest stable first; slot TTL self-heal is 3600s | `references/known-issues.md` |
| `TypeError: ... unexpected keyword argument 'ssl_check_hostname'` kills cache + budget counters | Non-TLS Redis (`ssl: false`) with an `ssl_*` kwarg set; reported v1.93.0–v1.106, fixed v1.112.0 (PR #52344), absent from LTS through v1.108.35. Reproduces with Valkey | `references/known-issues.md` |
| Rate limits become per-pod behind Codis/Twemproxy/SCRIPT-blocking proxies | Lua/EVALSHA blocked → silent in-memory fallback (unfixed #32232) | `references/silent-degradation.md` |
| Redis `connected_clients` grows; `No connection available` | Standalone/Sentinel: async client + pool rebuilt every 600s (LLM-client cache TTL) and the old pool is not disconnected; Cluster clients are closed on eviction. Sync client per RedisCache mostly unused | `references/config-reference.md` §connection-churn |
| Response/tool-call cross-talk between users | Unfixed #25447 (multi-replica + cluster, also seen on single Redis). Workaround: `cache_params.supported_call_types: []` | `references/known-issues.md` |
| Cooldowns randomly "don't exist"; event loop stalls on errors | ≤v1.109 only: sync blocking writes on the cooldown path + `str()` vs `json.dumps` serialization asymmetry. The Rust router core (v1.110.0+) keeps cooldowns in a native store; re-check there before reporting | `references/config-reference.md` §sync-async |
| Two proxies on one Valkey DB corrupt each other | Coordination keys unprefixed: no `namespace:` in the `coordination_redis` block (it forwards one), or env-only coordination (cannot carry one) — `cronjob_lock:*`, spend buffer, `{api_key:…}:requests` collide | `references/coordination-redis.md` §namespacing |
| Config/key changes take a minute to apply on other pods | <v1.96.0: no cross-pod invalidation, 60s in-memory TTLs. Newer: config sync (v1.96.0+) and auth-cache invalidation (v1.97.0+) ride Redis pub/sub on `litellm_proxy.*` channels — a Redis ACL without that channel grant logs `No permissions to access a channel` and falls back to TTL lag | `references/shared-vs-perpod.md` |

## Per-pod vs shared — the numbers that matter

Full table in `references/shared-vs-perpod.md`. The staleness bounds to memorize: **1s** (usage-based-routing/budget-router increments flush to Redis on `DEFAULT_REDIS_SYNC_INTERVAL`), **10s** (`DualCache` batch reads throttled per key by undocumented `default_redis_batch_cache_expiry` — this is why routing and cooldown reads lag), **60s** (in-memory tiers for budgets/auth/config; `user_api_key_cache` is per-pod-only unless `enable_redis_auth_cache: true`, and holds 200 entries per worker unless `general_settings.user_api_key_cache_max_size` is raised), **3600s** (leaked parallel-request slots self-heal). The spend→DB pipeline is **at-most-once before v1.98.0** (log: "Data already popped from Redis may be lost"); v1.98.0+ restores drained transactions to in-memory queues when the DB commit fails, so a pod crash before the retry still loses them.

## Production config that actually coordinates

```yaml
general_settings:
  coordination_redis:          # v1.93.0+; wins over cache-borrow + env
    sentinel_nodes: [["valkey-sentinel-0", 26379], ["valkey-sentinel-1", 26379], ["valkey-sentinel-2", 26379]]
    service_name: "mymaster"
    password: os.environ/REDIS_PASSWORD          # data-node auth
    # sentinel_password: os.environ/SENTINEL_PW  # only if sentinels themselves require auth
  fail_closed_budget_enforcement: true   # budgets reject on Redis failure
  fail_closed_rate_limit_enforcement: true  # v1.105.0+: 503 on Redis errors instead of per-pod counters
litellm_settings:
  cache: true                  # optional response cache; independent of coordination since v1.93.0
  cache_params: {type: redis, host: ..., port: ...}
  enable_redis_auth_cache: true  # else key revocation lags 60s per pod
```

Helm chart wiring (`redis.host`/`cluster`/`ssl` render `REDIS_*` env vars for the env fallback; Sentinel needs an explicit `coordination_redis` block; precedence rules; the Admin-UI DB copy that beats all of it): `references/coordination-redis.md` §Helm. After any Admin-UI use, re-check `GET /coordination_redis/settings`.

## Gotchas that cost hours

- **`REDIS_CONNECTION_POOL_KWARGS` does nothing** — there is no such variable (`REDIS_<kwarg>` maps only `redis.Redis.__init__` args; older docs listed it). Size a pool with `cache_params.max_connections`, `max_connections` inside the `coordination_redis` block (it forwards extra keys), `router_settings.cache_kwargs`, or `REDIS_MAX_CONNECTIONS` for env-only coordination.
- **`REDIS_SOCKET_TIMEOUT` (default 5) never changes a cache, coordination or router client that passes its own timeout** — each defaults to 5.0 s and the env var is only the fallback. Set `socket_timeout` in `cache_params`, in the `coordination_redis` block, and in `router_settings.cache_kwargs`; raise the coordination one for `Timeout reading from` logged by spend tracking or rate limiting.
- **Older copies of the docs ("Multi-instance rate limiting" in `docs/proxy/users.md`) describe the legacy v1 limiter** (0.01s sync loop); the current text is in `docs/proxy/rate_limits.md` and is correct. The default is the v3 Lua-per-request limiter (`LEGACY_MULTI_INSTANCE_RATE_LIMITING=true` restores v1); no 0.01s sync exists in the tree.
- **`redis` is not a declared dependency** of the `litellm` package — it arrives transitively (`rq`, `redisvl`; lockfile resolves redis-py 5.3.1). SDK-only installs fail at `import redis`; the supported `REDIS_*` env-var set is *introspected from the installed redis-py at import time* and can shift on a transitive bump.
- **`POST /cache/flushall` wipes coordination too** when the cache client is borrowed (the common case): rate-limit counters, spend counters, spend buffer, cron locks — and any co-tenant of the instance.
- **A shared Redis must not evict.** Once `maxmemory` fills (unique-embedding batches write one full vector per input), `volatile-lru` evicts rate-limit counters, spend state and the spend buffer along with cache entries; a shorter `ttl` does not prevent it. Use `noeviction` (or a separate instance for the response cache) and exclude embeddings from the cache: `cache_params.excluded_call_types: [embedding, aembedding]` (v1.112.0+; earlier: list every wanted call type in `supported_call_types`).
- **Valkey is a supported plain-Redis target** (`docs/proxy/caching_redis.md` "Redis and Valkey Cache"; ElastiCache IAM page covers Valkey). Standard `cache_params`/`coordination_redis` against Valkey behaves as Redis 7.2 (ElastiCache-Valkey float-version parse fix #16207). `valkey-semantic` (valkey-search) rejects cluster-mode-enabled endpoints with an explicit error and needs a node-based cluster with the search module.
- The **v3 limiter's odd key shapes are load-bearing**: `{api_key:sk-…}:requests` — the braces are cluster hash tags, not a bug. Don't "clean them up".

## Task → reference routing

| Task | Read |
|---|---|
| Wire/verify coordination Redis; namespacing; the 4 sources; endpoints | `references/coordination-redis.md` |
| Alert on silent degradation; log strings to watch; circuit-breaker coupling | `references/silent-degradation.md` |
| What's shared vs per-pod, exact staleness, which knob controls each | `references/shared-vs-perpod.md` |
| Sentinel/Cluster wiring, history, per-topology sharp edges, fix versions | `references/cluster-sentinel.md` |
| "Is this a known bug on my version?" — the issue catalog | `references/known-issues.md` |
| Full knob inventory (documented vs not), connection churn, sync/async seams | `references/config-reference.md` |
| Verify a claim / freshen | `references/sources.md` |

### Scripts

- **`${CLAUDE_SKILL_DIR}/scripts/litellm-redis-preflight.sh <base-url> <admin-key>`** — asks the proxy which coordination source won (`/coordination_redis/settings`), pings it (`/settings/test`), pings the response cache (`/cache/ping`), and prints the per-pod-enforcement warning if no source is active. Exit 0 coordinating (`source=environment`: ping untestable — confirm the boot log; `source=cache_backend`: the borrowed client is pinged through `/cache/ping`), 1 usage error or key rejected, 2 per-pod or endpoint missing, 3 ping failed or unhealthy.

## Non-negotiables before trusting multi-pod enforcement

- **Prove coordination is wired**: `GET /coordination_redis/settings` must name a source. On <v1.101.0, env vars alone without `cache: true` or a `coordination_redis` block = per-pod everything.
- **≥ v1.93.0** for Sentinel on the core path and for independent coordination config at all. With `ssl: false` and any `ssl_*` kwarg set, upgrade to ≥v1.112.0 (the `ssl_check_hostname` TypeError, #34614, persists through v1.111 and LTS v1.108.35).
- **`fail_closed_budget_enforcement: true`** if budget overrun costs real money — the default fails open. Rate limits fail open too; on ≥v1.105.0 set `fail_closed_rate_limit_enforcement: true` to get 503s on Redis errors (no effect when no Redis is wired — prove wiring first; the legacy limiter ignores it). Older images have no closed mode for rate limits.
- **Alert on the degradation log strings** (`references/silent-degradation.md` has the exact list) — they are the only signal that the fleet has stopped coordinating.
- **One Redis logical DB per LiteLLM deployment**, or a distinct `namespace:` in each `coordination_redis` block (≥v1.100.0 for the delimiter fix) — `cache_params.namespace` alone is ignored by the native Redis stores on v1.110.0–v1.112.x (fixed v1.113.0), so set it in the `coordination_redis` block there — env-only coordination is always unprefixed; shared unprefixed keys collide locks and counters.
- Load-test the actual limit: run > limit RPM across all pods and confirm 429s at ~1× (not ~N×) the configured value. This is the only end-to-end proof.
