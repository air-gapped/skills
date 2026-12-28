# Silent degradation to per-pod enforcement — the headline failure mode

LiteLLM's coordination paths are written fail-open: catch any Redis/Lua exception, log at `warning`/`debug`, fall back to in-memory per-pod state, return 200. No metric or health-endpoint signal reports the fallbacks themselves. Breaker events do have Prometheus series from **v1.108.0** when Prometheus logging is on: `litellm_redis_circuit_breaker_state`, `litellm_redis_circuit_breaker_transitions`, `litellm_redis_circuit_breaker_failures`. The Admin UI "no Redis" banner shows only when neither a coordination nor a router Redis resolved (`LITELLM_DISABLE_NO_REDIS_WARNING=true` hides it). Rate limits got a fail-closed option only in **v1.105.0**: `general_settings.fail_closed_rate_limit_enforcement: true` makes the v3 limiter's batch read/check, parallel count/acquire and check-and-increment paths reject with 503 (`RateLimitUnverifiableError`, logged as `fail_closed_rate_limit_enforcement: rejecting request`) instead of falling back. Slot release and the routing/budget queue flushes still degrade silently; with no Redis wired it only logs a startup warning; the legacy limiter (`LEGACY_MULTI_INSTANCE_RATE_LIMITING=true`) ignores it. Older images: rate limits always fail open. Budgets have `general_settings.fail_closed_budget_enforcement: true`, which rejects when the spend cannot be verified in Redis or the database, or its reservation cannot be written; the default fails open.

Python line numbers in this file are from the July snapshot and have moved: find code by symbol or log string. From v1.112.0 the v3 limiter engine is Rust (crate `callbacks-parallel-request-limiter`) with the same fallbacks.

## The fallback catalogue

| Step | Falls back to | Log substring |
|---|---|---|
| whole key-group rate check (`batch_rate_limiter_script`) | in-memory sliding window | `Redis Lua script failed for slot group` |
| descriptor count read (`batch_counter_read_script`) | local mirror | `batch_counter_read_script failed, using local mirror` |
| `max_parallel_requests` count read | local mirror | `parallel_count_script failed, using local mirror` |
| gauge acquire | local gauge | `parallel_acquire_script failed, falling back to in-memory gauge` |
| slot release | local release (Redis slot leaks until 3600s TTL) | `parallel_release_script failed, falling back to in-memory release` |
| atomic check-and-increment (`check_and_increment_by_n_script`) | refund attempt + in-memory | none specific |
| `DualCache` `async_increment_cache` / `_pipeline` | the in-memory increment result | `Redis async_increment_cache failed, falling back to in-memory result` |
| usage-based-routing increment flush (`base_routing_strategy`) | **queue dropped entirely** (`redis_increment_operation_queue = []`) | none |
| provider/tag budget flush (`budget_limiter`) | **queue dropped entirely** | none |

The limiter rows are the Rust engine from v1.112.0 and the Python limiter before it; the log strings are the same. The last two rows are the Python router strategies; re-check them on v1.110.0+ (Rust router core).

Two structural amplifiers:

1. **The shared circuit breaker.** After `REDIS_CIRCUIT_BREAKER_FAILURE_THRESHOLD=5` consecutive failures the breaker raises *without a network call* for `REDIS_CIRCUIT_BREAKER_RECOVERY_TIMEOUT=60`s, and that raise is caught by every fallback above. When the coordination client is the borrowed response-cache client (the default whenever `cache: true` supplies the client), **five failing cache writes fast-fail rate limiting and spend tracking for a minute** — cache health is coupled to enforcement health. Knobs: `REDIS_CIRCUIT_BREAKER_{ENABLED,FAILURE_THRESHOLD,RECOVERY_TIMEOUT}`. A dedicated `coordination_redis` block decouples the clients (v1.93.0+). From v1.110.0 one native breaker exists per Redis server (host and port, cluster node set, or Sentinel service) and every cache or store on that server shares it, so decoupling then needs a different server. An open breaker on an idle pod leaves OPEN only when a call arrives (open #48376). A breaker stuck half-open after a READONLY failover was fixed in v1.110.0 (#49884, PR #50473).
2. **Swallowed errors starve the breaker where it would help.** #34299 (fixed by PR #35273, merged 2026-07-30; older images only): `RedisCache.async_set_cache` swallows exceptions itself, so its failures never count toward the breaker — the breaker trips on read paths while write paths degrade invisibly (fixed v1.96.0).

## Environment-shaped triggers

- **SCRIPT-blocking Redis proxies** (Codis, Twemproxy, some managed proxies): the v3 limiter is Lua/EVALSHA-based; blocked scripts → every check takes the fallback → fleet limit becomes `limit × pods`. #32232 was stale-closed unfixed; fix PR #32230 never merged.
- **Redis Cluster slot errors**: the warning `TTL preservation failed, falling back to regular pipeline: EVALSHA - all keys must map to the same key slot` (#25049, stale-closed, no fix). On Redis Enterprise / Azure Managed Redis the v3 limiter hits CROSSSLOT and falls back per pod: set `litellm_settings.force_redis_hash_tag_grouping: true` (v1.106.0+).
- **`ssl: false` with an `ssl_*` kwarg** (#34614, fixed v1.112.0, absent from LTS v1.108.30): `TypeError: ... unexpected keyword argument 'ssl_check_hostname'` on every async call kills cache *and* budget counters; reproduces against Valkey.
- **Clean-miss fallback**: a Redis read that returns nothing falls back to stale per-pod spend → end-user budget bypass (open #34238).

## What to alert on

The fallbacks emit no metric; alert on logs. Watch for these substrings (re-grep on the deployed tag, strings drift):

- `falling back to in-memory` and `using local mirror` (the catalogue's log substrings; `Redis async_increment_cache failed, falling back to in-memory result` for `DualCache`)
- the queue-drop except handlers in `base_routing_strategy` and `budget_limiter` log without a fixed string; compare Redis routing counters with per-pod values after a failover
- `Redis circuit breaker is open — skipping` (breaker fast-fail), or the `litellm_redis_circuit_breaker_state` series on v1.108.0+
- `fail_closed_rate_limit_enforcement: rejecting request` (fail-closed rejections; the Redis outage signal when the flag is on)
- `Got exception from REDIS` (connection pool exhaustion — see `config-reference.md` §connection-churn)
- `Data already popped from Redis may be lost` (<v1.98.0) — spend rows silently dropped; on v1.98.0+ `Restoring N transaction sets to in-memory queues` repeating means the DB commit keeps failing (a Redis ACL denying unprefixed keys is one cause)

Cheap black-box canary: from outside, drive one virtual key past its RPM limit across all pods simultaneously; if observed throughput at 429-onset ≈ `limit × N_pods`, the fleet is per-pod. Repeat after any Redis failover.

## Budget-specific posture

`fail_closed_budget_enforcement: true` makes budget checks reject when the atomic reservation fails (fixed to actually do so in #33923, closed 2026-07-23 — earlier versions failed open despite the flag). The budget family of open issues (admission at exact limit #33321, `max_budget_limiter` failing open on lookup errors #33323-family, pod-local `model_max_budget` reads #33325/#33330) is catalogued in `known-issues.md`; the flag closes the Redis-failure hole, not the semantics bugs.
