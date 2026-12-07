# Config knob inventory, connection behavior, and doc corrections

Python line numbers in this file are from the July snapshot and have moved: find code by symbol.

## How env vars actually work

`_get_redis_kwargs` builds the supported `REDIS_<KWARG>` set by **introspecting `redis.Redis.__init__` of the installed redis-py at import time** (`116-130`). So `REDIS_DB`, `REDIS_MAX_CONNECTIONS`, `REDIS_RETRY_ON_TIMEOUT`, `REDIS_SOCKET_KEEPALIVE`, `REDIS_HEALTH_CHECK_INTERVAL`, … exist because redis-py has those kwargs — and the set silently shifts when a transitive dependency bumps redis-py. All env values arrive as **strings**; redis-py tolerates some, not others (see `REDIS_SOCKET_TIMEOUT` below).

`redis` itself is **not a declared dependency**: `pyproject.toml` has only `redisvl`, `types-redis`, `fakeredis`; redis-py comes transitively via `rq>=2.7.0` (proxy extra) and `redisvl` (extra_proxy); `uv.lock` resolves **redis 5.3.1** (the #34614 pin). `pip install litellm` + `litellm.Cache(type="redis")` fails at `import redis`.

Kwarg precedence: explicit kwargs (including `RedisCache.__init__` defaults!) beat env (`_get_redis_client_logic`). An explicitly configured target (host/startup_nodes/sentinel_nodes) outranks `REDIS_URL` from the environment.

## Documented knobs

`docs/proxy/config_settings.md` + `docs/proxy/caching.md` cover: `REDIS_HOST/PORT/PASSWORD/USERNAME/URL/SSL/SSL_CERT_REQS`, `REDIS_CLUSTER_NODES`, `REDIS_SENTINEL_NODES/SENTINEL_PASSWORD/SERVICE_NAME`, `REDIS_GCP_SERVICE_ACCOUNT/GCP_SSL_CA_CERTS`, `REDIS_SOCKET_TIMEOUT`, `REDIS_CONNECTION_POOL_TIMEOUT`, `REDIS_CIRCUIT_BREAKER_{ENABLED,FAILURE_THRESHOLD,RECOVERY_TIMEOUT}`, `DEFAULT_REDIS_SYNC_INTERVAL`, `DEFAULT_REDIS_MAJOR_VERSION`, `DEFAULT_MAX_REDIS_BATCH_CACHE_SIZE`, `MAX_REDIS_BUFFER_DEQUEUE_COUNT`, `LITELLM_RATE_LIMIT_WINDOW_SIZE`, `LITELLM_TPM_TOKEN_RESERVATION_ENABLED`, `LEGACY_MULTI_INSTANCE_RATE_LIMITING`, `DEFAULT_CRON_JOB_LOCK_TTL_SECONDS`, `DEFAULT_SHARED_HEALTH_CHECK_{TTL,LOCK_TTL}`, `LITELLM_KEY_ROTATION_LOCK_TTL_SECONDS`, `DEFAULT_IN_MEMORY_TTL`, `VALKEY_HOST/PORT/PASSWORD`.

## Exists in code, not in docs (zero grep hits in the docs corpus)

| Knob | Location | Why it matters |
|---|---|---|
| `general_settings.coordination_redis` (full block) | | see `coordination-redis.md` — the headline undocumented surface, incl. UI/DB persistence |
| `cache_params.default_redis_batch_cache_expiry` |; default **10s** | the routing/cooldown staleness bound |
| `REDIS_AZURE_AD_TOKEN` + `AZURE_CLIENT_ID/TENANT_ID/CLIENT_SECRET` for Redis | | Entra ID auth for Azure Managed Redis, fully implemented, undocumented |
| `REDIS_CLUSTER_HEALTH_CHECK_INTERVAL` | — **hardcoded 25, not env-read** | cluster conns get `health_check_interval=25` + forced keepalive; not tunable |
| `PARALLEL_REQUEST_SLOT_TTL_SECONDS = 3600` | — hardcoded | longest request `max_parallel_requests` tracks; also the leak self-heal bound |
| `InMemoryCache.max_size_in_memory = 200` | `InMemoryCache` | cap on the local tier of every DualCache; `general_settings.user_api_key_cache_max_size` raises it for the virtual-key auth cache only |
| `spend_counter_cache` / `litellm_config_cache` / `cli_sso_session_cache` TTLs (60s) | | per-pod staleness on budgets and DB config |

## Documented knobs that are no-ops or wrong

- **`REDIS_CONNECTION_POOL_KWARGS`**: no such variable; `connection_pool_kwargs` is not a `redis.Redis.__init__` argument, so it never enters the introspected mapping. Older docs listed it; current docs recommend `cache_params.max_connections` (URL path and `BlockingConnectionPool`), which works.
- **`REDIS_SOCKET_TIMEOUT`** (documented default 5): each client constructor passes its own `socket_timeout` (5.0), which beats the env var, and the sentinel initialisers' `setdefault` is likewise pre-empted. The env var is only the fallback for clients built without an explicit value. Set `socket_timeout` per block: `cache_params`, `general_settings.coordination_redis`, `router_settings.cache_kwargs`.
- ** "Multi-instance rate limiting"** describes the **v1** limiter ("in-memory cache synced with redis every 0.01s", drift ≤10 requests). The default is v3 (`PROXY_HOOKS["parallel_request_limiter"] = _PROXY_MaxParallelRequestsHandler_v3`), Lua-per-request; no 0.01s sync exists; `DEFAULT_REDIS_SYNC_INTERVAL` is 1s. `LEGACY_MULTI_INSTANCE_RATE_LIMITING=true` restores v1.
- ** "Redis (7.0 or newer)"**: the code carries `<7` compat branches for `LPOP count` (`1644-1670`) via `DEFAULT_REDIS_MAJOR_VERSION`; the real floor is lower — but the version probe fails on cluster (see `cluster-sentinel.md`), so on cluster the assumed version is always 7.
- **#34727 (docs issue)**: caching docs still warn against `REDIS_URL` in prod for perf; the underlying ~2-connections-per-request bug (#3188, 2024) is fixed (v1.95+). Still true: URL mode drops kwargs not encoded in the URL string.

## Connection churn (§connection-churn)

The mechanism behind growing `connected_clients` and `Got exception from REDIS No connection available`:

1. Every `RedisCache.__init__` builds a **sync client** + a connection pool — the sync client is barely used (startup `info`/`ping`, plus the sync cooldown-write path) but holds connections.
2. The **async** client is cached in `litellm.in_memory_llm_clients_cache` — an `InMemoryCache` with `max_size_in_memory=200, default_ttl=600`. After **600s** the entry expires and `init_async_client` builds a **new `BlockingConnectionPool` + client**. Cluster clients are marked litellm-owned and closed by the evicted-client closer; standalone and Sentinel clients are not, so the old pool lingers until garbage collection (the closer only handles clients registered as owned).
3. The same 200-entry cache holds every OpenAI/Azure/httpx client, so size pressure can evict the Redis client **early** (eviction is by earliest expiration).
4. The pool built in `__init__` is orphaned on the first `init_async_client` miss.

Mitigations: cap `maxclients` sanely on the Valkey side and watch churn rather than absolute count; set `cache_params.max_connections`; treat step-function growth every ~10 min as this bug, not load.

## Sync/async seams (§sync-async)

- **Sync writes on the async path** (≤v1.109; v1.110.0+ keeps cooldowns in the native router core): `CooldownCache.add_deployment_to_cooldown` → sync `DualCache.set_cache` → blocking `redis_client.set`, called from async router code and. `CooldownCache.get_min_cooldown` (sync) → `DualCache.batch_get_cache`, which **spawns a ThreadPoolExecutor + fresh event loop per call** and blocks on `future.result` — invoked from async error paths: every "no healthy deployment" error blocks the loop on a threaded MGET.
- **Serialization asymmetry** (≤v1.109): sync `set_cache` writes `str(value)`; `async_set_cache` writes `json.dumps`. Reads try `json.loads` then bare `ast.literal_eval` — a sync-written value `literal_eval` rejects raises, is swallowed, and reads as `None` — i.e. a cooldown that silently doesn't exist. Error handling is asymmetric too: `set_cache` swallows, `increment_cache` re-raises.
- Startup does blocking `info` and `ping` on the event loop.
- `_pretty_print_redis_config` renders a rich panel to stdout when DEBUG — surprising in JSON log pipelines.
- `DualCache.batch_get_cache` passes `locals` including `kwargs` → callee receives `kwargs={'kwargs': {}}`. Harmless, fragile.

## Well-documented corners — cite, don't restate

`valkey-semantic`/ElastiCache constraints, `enable_redis_auth_cache`, `use_redis_transaction_buffer`, `fail_closed_budget_enforcement`, shared health checks page.
