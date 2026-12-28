# Known-issue catalog — Redis/Valkey-relevant, BerriAI/litellm

LiteLLM's tracker moves fast (a stale bot closes real bugs — "closed" ≠ "fixed" without a linked PR). **stale-closed** = closed NOT_PLANNED by the stale bot with no fix: treat as open. Dates in the tables are 2026 month-day of closure. Several threads carry LLM-generated spam comments (notably user IgorGanapolsky) — do not mistake those for maintainer acknowledgment. Maintainers acknowledge the area: #30484 "LiteLLM Stability Sprint Roadmap" (OPEN, 2026-06-15) lists "Spend Tracking and Budgets" and "P0: Virtual key spend limits are not being enforced".

## Rate limiting (v3 parallel_request_limiter) — multi-instance accuracy

| Issue | State | Impact |
|---|---|---|
| #34534 | closed 12-18, not reproducible on main 2026-12-17 (first good tag unknown) | Every MCP tool call permanently leaks a `max_parallel_requests` slot; key wedges into 100% 429s; only restart (or 3600s TTL) clears |
| #34140 | closed 11-09 (COMPLETED, no matching fix PR) | v3 double-counts team per-model descriptors → effective RPM/TPM is **half** configured; load-test the deployed tag before trusting it |
| #27736 | stale-closed 08-19 | Deployment-level TPM per-pod (RPM batch-syncs since #9357, TPM doesn't) → ceiling `tpm × N` through v1.109; the Rust router (v1.110.0+) writes deployment tpm and rpm to Redis together, so re-run the 429 canary there |
| #24677 | FIXED v1.103.0 (PR #41838) | TPM fires ~30% below configured, 2–5 min cooldown; recurrence of "fixed" #18953 |
| #32232 | stale-closed 10-12 | SCRIPT-blocking proxies (Codis/Twemproxy) → silent per-pod fallback; fix PR #32230 never merged |
| #27748 | stale-closed 08-19 | `x-ratelimit-*` headers dropped on streaming responses |
| #27900 | stale-closed 08-21 | `global_max_parallel_requests` not enforced |
| #28991 / #35197 | #28991 stale-closed; #35197 FIXED v1.96.0 (PR #35207) | Internal `_litellm_*` reservation fields leak to upstream providers (chat + /v1/responses); recurring (#30544, #28146 closed earlier) |
| #34728 / #32865 | #34728 closed 12-14 (counters matched usage on main); #32865 stale-closed | /v1/responses token accounting: reserves 1 token / massively over-estimates base64 images |
| #27738 | closed 06-10 | Embedding/TextCompletion/Responses never counted toward TPM — fix version matters |
| #14820 | closed | v3 requests failed outright when Redis down (now: silent fallback instead) |

## Spend / budget counters (§spend-drift)

| Issue | State | Impact |
|---|---|---|
| #30460 | stale-closed 09-21 | Redis spend counters inflate over time (multi-pod + ElastiCache timeouts; Redis=50 vs DB=14) → false BudgetExceededError; flush fixes for hours |
| #26233 | FIXED v1.93.0 for coordination (PR #32635), closed 12-14; the response cache still stays in memory | Any key in `cache_params` suppresses `REDIS_*` env for the usage cache → silent in-memory spend tracking |
| #34238 | OPEN (07-23) | End-user budget bypass via stale per-pod fallback after Redis clean miss |
| #26239 | closed 12-14, not planned | Team-key spend also increments personal user spend (maintainer: intentional, default changed ~1.94) |
| #26672 | OPEN | Key/user max_budget not enforced on fresh v1.82.3 deploys (regression from v1.81.0) |
| #27735 | OPEN | BudgetExceededError on stale spend while `/key/info` shows under-budget |
| #52577 | OPEN | Budget holds from a crashed proxy stay in the spend counter while the team keeps sending requests |
| #50317 | OPEN | Daily tag spend already drained from the Redis buffer is lost if the writer exits before the DB commit |
| #33321/33323/33325/33330 | #33330 OPEN; #33321 FIXED v1.111.0 (PR #51535); #33323 closed 09-27; #33325 FIXED v1.101.0 | Family: team/end-user/tag budgets admitted at the exact limit before v1.111.0; spend-lookup errors reject only under `fail_closed_budget_enforcement` (limiter hook removed); `model_max_budget` read pod-local spend (PRs #37736, #39375); soft budgets use stale spend |
| #32614, #34732, #34733 | #32614 FIXED v1.104.0 (PR #43125); others OPEN | Races: budget sync overwrites memory with stale Redis; concurrent window resets bypass caps |
| #33872 | FIXED v1.98.0 (PR #33881) | Redis spend buffer loses dequeued transactions on DB commit failure (silent loss) |
| #33923 | closed 07-23 | `fail_closed_budget_enforcement` didn't reject failed atomic reservations — flag is only trustworthy after this fix |

## Connections / TLS / config parsing

| Issue | State | Impact |
|---|---|---|
| #34614 | FIXED v1.112.0 (PR #52344); absent from LTS v1.108.30 | `ssl: false` with an `ssl_*` kwarg: `ssl_check_hostname` TypeError on the async pool kills cache and budget counters; reproduces on Valkey |
| #48376 | OPEN | Redis circuit breaker stays OPEN on an idle instance; OPEN→HALF_OPEN only happens when a guarded call arrives |
| #49884 | FIXED v1.110.0 (PR #50473) | Breaker stuck HALF_OPEN when the probe fails with a non-connectivity error (READONLY after a primary failover) |
| #16587 | FIXED (closed 2026-08-09, PR #30770) | Presence-based check makes `ssl: False` force `SSLConnection` — breaks non-TLS Redis |
| #34727 | stale-closed 11-02 [Docs] | Caching docs warned "don't use REDIS_URL in prod (perf)"; the perf gap is gone (v1.95+). URL mode still silently drops kwargs set outside the URL string |
| #34299 | FIXED (closed 2026-08-03, PR #35273) | `RedisCache.async_set_cache` swallows exceptions → circuit breaker never learns from writes |
| #20231 / #19724 | closed | Socket-timeout override; init connection-storm race |

## Caching correctness (affects coordination only when client is shared)

#31610 stale-closed semantic cache broken; #28778 stale-closed tool-return content lost with semantic cache; #32318 stale-closed cache debug logs never emitted; #29955 stale-closed no per-team cache scoping (cross-tenant reuse); #32068 stale-closed reasoning_content lost on streaming cache hit; #27852 stale-closed deleted models ghost in other workers (no cross-pod invalidation); #34681 stale-closed DualCache evicts fresh Redis batch-throttle entries. Closed with fix versions: #29414 cache key embedded full payload (huge keys/timeouts), #25962 semantic-cache init failure crashed proxy (now degrades, 07-25), #18641 caching persisted despite `cache_responses: false`.

## Cluster / Sentinel

See `cluster-sentinel.md` for the full lists: #25447 (cross-user cross-talk, stale-closed 08-13), #30065 (Azure Redis Enterprise CROSSSLOT), #28379 (GCP IAM + cluster), #31206, #27982; sentinel closed set #20734/#21197/#10276; cluster closed set #25049/#27919/#22748/#8878/#15066.

## Valkey

#29121 (feature, closed 06-20) drove valkey-search semantic cache; #32324 (REOPENED; PR #32295 merged) `_get_async_embedding` kwargs bug; #16207 (closed) ElastiCache-Valkey float version parse; #11243 (closed 2025-09) Redis/Valkey backend didn't initialize in v1.71.x; #34614 reproduces on Valkey. Docs: `docs/proxy/caching_redis.md` documents Valkey as a Redis-compatible target; `valkey-semantic` and the IAM-auth pages cover the rest.

## Reading the tracker

When triaging a symptom against this catalog: check the deployed tag first (`litellm --version` / image tag), then search linked PRs on the issue — stale-bot closures (#22796, #25495-style) have no fix commit. `gh issue view N --repo BerriAI/litellm --json title,state,closedAt,comments` and look for a `fix(...)` PR cross-reference before believing a "closed".
