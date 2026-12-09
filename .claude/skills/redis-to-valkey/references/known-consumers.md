# Known consumers — dated compatibility log

Append-only product findings (research pass 2026-07-18, primary sources).
Config-surface classes refer to `app-cutover.md`. Re-verify anything
version-gated at use time.

## 2026-12-09 — freshen delta (supersedes the dated entries below where noted)

- **Harbor 2.16.0 is GA** (2026-11-10) and carries the Valkey cache backend;
  the "no 2.16.0 exists" note below is obsolete. harbor-helm is still
  v1.19.4 (internal default `goharbor/valkey-photon`); no chart for 2.16 yet.
- **GitLab — `global.redis.sentinelAuth.username` arrived in 19.6.** A
  Sentinel that authenticates an ACL user (the official valkey chart's fixed
  user `sentinel`) needs it set; below 19.6 only the password key exists.
- **Open WebUI v0.14.0** stops presence updates stalling while Sentinel elects
  a new primary; the Sentinel floor stays v0.12.1.

## 2026-10-27 — freshen delta (supersedes the dated entries below where noted)

- **Open WebUI — Sentinel floor is v0.12.1**, superseding the ≥0.9.5 floor
  below. Through v0.12.0 two Sentinel setups fail every Redis call with
  "No master found": sentinels that require a password (the `REDIS_URL`
  credentials never reached the sentinels — #19401's closure did not hold)
  and a master-set name with capitals (`myMaster` was lowercased). Below
  v0.11.0 it also opened a fresh connection per command (churn, stalls,
  liveness kills under load) and did not retry against the new primary after
  a failover. Upgrade to ≥0.12.1 before repointing; if that must wait, keep
  the sentinels unauthenticated and the master-set name lowercase.
- **GitLab — `global.redis.sentinelAuth.*` arrived in 17.1**, not the 17.2
  recorded below. The Valkey floor (≥18.9) clears it either way.

## 2026-08-26 — freshen delta (supersedes the dated entries below where noted)

- **Harbor — the chart now ships Valkey.** goharbor#22935 is **closed**; the
  swap landed in app **v2.15.2**, not the 2.16.0 the July entry names (no
  2.16.0 exists). More importantly **harbor-helm v1.19.2 (2026-08-03) sets
  `redis.internal.image.repository: goharbor/valkey-photon`** — the released
  chart default, not just `main`. Any advice to wait for a chart release is
  obsolete: an internal-cache Harbor already runs Valkey after a chart bump.
  External-Sentinel keys are unchanged (`addr`, `sentinelMasterSet`).
- **GitLab — there is no bundled Redis left to migrate.** GitLab **19.0
  removed the bundled Bitnami PostgreSQL, Redis and MinIO charts outright,
  with no replacement**; operators must move to externally managed services
  *before* upgrading. The "replace the bundled subchart with Valkey" path is
  moot (spike gitlab-org/charts/gitlab#6227 closed 2025-12-10). GitLab's own
  dev tooling provisions Valkey as the external replacement. Route GitLab
  users to the external-Redis/Valkey wiring in the entry below, and treat the
  19.0 upgrade and the Valkey cutover as one coupled migration.
- **Sentry — fixed.** getsentry#107394 (two-part `7.2` version-string crash)
  closed **COMPLETED 2026-02-09**. Still test version parsers on any app, but
  Sentry is no longer the live example.
- **Sidekiq — floor is lower than recorded.** 8.0.1 relaxed the requirement
  to Redis **7.0** (Ubuntu 24.04 compatibility), not 7.2. Valkey's frozen
  7.2.4 clears either gate; the entry below overstates the constraint.
- Unchanged and re-verified: Open WebUI tutorial + #19401 (closed, no
  reopen), oauth2-proxy sentinel flags, GitLab Valkey beta 18.9 / GA 19.0 and
  the 7.2 minimum.

## 2026-07-18 — Harbor (classes A + C)

- Harbor is **itself replacing Redis with Valkey**: decision goharbor#22935
  (target 2.16.0); valkey cache backend cherry-picked into **v2.15.2**
  (#23157). harbor-helm main branch defaults the internal redis image to
  `goharbor/valkey-photon`; released 1.19.x charts still ship redis-photon.
  Strong first-party evidence of client compatibility.
- External sentinel config (chart): `redis.type: external`,
  `redis.external.addr: "s1:26379,s2:26379,s3:26379"` (comma list ⇒
  sentinel mode), `redis.external.sentinelMasterSet`, password via
  `existingSecret` (key `REDIS_PASSWORD`). Sentinel support since chart 1.9.0.
- DB indexes: `coreDatabaseIndex` **must be 0**; jobservice=1, registry=2,
  trivy=5 by default (+optional 6/7). Class C: transfer/verify all of them.
- No mTLS to redis; TLS server-auth only (`tlsOptions` + CA bundle secret).
- Clients: go-redis v9 + redigo. Data classes: jobservice **queues**
  (transfer or accept losing pending GC/replication/scan jobs and re-verify
  schedules after), registry cache + sessions (disposable).

## 2026-07-18 — GitLab (classes A + D, self-hosted chart/omnibus)

- Official support: Valkey **beta in 18.9, GA in 19.0**; requirements list
  Valkey min/recommended 7.2. GitLab 19.0 removed Redis 6 support and names
  Valkey an approved migration target. Earlier 18.x: protocol-compatible
  (frozen 7.2.4 passes the ≥7.0 gate) but formally unsupported — prefer
  sequencing the Valkey cutover with an upgrade to ≥18.9.
- Chart keys: `global.redis.host` = **master-set name** under Sentinel,
  `global.redis.sentinels[].host/port`, `global.redis.auth.*`, separate
  `global.redis.sentinelAuth.*` (chart ≥17.2) for authed sentinels.
- Data classes: Sidekiq **queues live in Redis — never flush**; drain to
  empty in maintenance mode or transfer logically. Cache instance is
  disposable. Admin Area shows "7.2.4" post-migration (documented cosmetic).
- Container-registry's own Redis cache had no Valkey statement yet
  (gitlab-org/container-registry#1648) — check if that feature is enabled.

## 2026-07-18 — oauth2-proxy (class A)

- Sentinel flags: `--redis-use-sentinel`, `--redis-sentinel-master-name`,
  `--redis-sentinel-connection-urls`, `--redis-sentinel-password`
  (sentinel-only; data nodes use `--redis-password`). go-redis v9.
- Sessions only (encrypted SETEX payloads): fresh start = one forced
  re-auth for users. No Valkey statement in docs; compatibility is
  protocol-level and unremarkable. Good first-mover app for proving a
  migration pattern.

## 2026-07-18 — Open WebUI (classes A + B)

- **First-party Valkey endorsement**: official tutorial states the Redis
  websocket guidance "applies as-is" to Valkey.
- Env surface: `REDIS_URL` (+`WEBSOCKET_REDIS_URL`) where host = master-set
  name when `REDIS_SENTINEL_HOSTS` (+`WEBSOCKET_SENTINEL_HOSTS`,
  `*_SENTINEL_PORT`) are set.
- Redis **Cluster** mode broken (#16157) — Sentinel is the HA path.
- Sentinel-auth bug #19401 (password not passed to sentinel client) was
  fixed shortly after report (closed 2025-11-25) — still, unauthenticated
  sentinels remain the safe posture. Multi-pod Sentinel floor: ≥0.9.5
  (readiness-probe regression fixed there).

## 2026-07-18 — cross-ecosystem client notes

- **Sidekiq** v8 requires Redis ≥7.2 and officially supports Valkey
  ("Redis 7.2.4 is the canonical implementation").
- **Sentry** crashed parsing Valkey's two-part `redis_version:7.2`
  (getsentry#107394) — the class-D poster child; test version parsers.
- **redis-py**: sentinel auth must go via `sentinel_kwargs={"password":…}`,
  not the top-level `password=` (recurring foot-gun).
- **go-redis**: old versions rejected Valkey 9.1's extra AZ field in
  `CLUSTER SHARDS` — fixed upstream; only affects cluster-mode clients.
