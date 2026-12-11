# Sources — redis-to-valkey

Freshened: 2026-12-09 — every row probed (41); the new rows (RDB version map, Sentinel CVEs, RedisShake compatibility doc, Redis RDB versions) added this pass.

Dated index of the primary sources backing this skill's factual claims. One
stamp asserts every row below was re-probed on that date, except rows carrying
an inline exception note. `Pinned:` records the version, tag, or commit the
claim was read at.

**Version-containment claims are checked by tag compare, not release notes.**
Both safety-critical fixes here (#2600, #2846) are absent from the 8.x and 9.0
lines despite closing well before those releases shipped — `gh api
repos/valkey-io/valkey/compare/<tag>...<commit>` returning `behind` is what
proves containment, and a release-notes read would have gotten both wrong.

## Primary sources (specs, source code, official docs)

| Ref | URL | Grounds | Pinned |
|---|---|---|---|
| valkey migration doc | https://valkey.io/topics/migration/ | Redis ≤7.2.x source bound; AOF-masks-RDB caveat; redis_version rationale; Lua namespaces | — |
| valkey persistence doc | https://valkey.io/topics/persistence/ | switch RDB→AOF on the live server with `CONFIG SET appendonly yes`, wait for `aof_rewrite_in_progress`/`aof_rewrite_scheduled` 0 and `aof_last_bgrewrite_status:ok`, then update the config; "just changing the config and restarting the server can result in data loss" (added 2026-12-09) | valkey-doc main |
| valkey SHUTDOWN doc + valkey.conf | https://valkey.io/commands/shutdown/ ; https://github.com/valkey-io/valkey/blob/8.1.2/valkey.conf | SHUTDOWN and SIGTERM/SIGINT "Perform a blocking SAVE if at least one save point is configured"; default save points 3600/1, 300/100, 60/10000 "unless specified otherwise" (added 2026-12-09) | valkey-doc main; valkey 8.1.2 |
| valkey rdb.h | https://github.com/valkey-io/valkey/blob/9.2.2/src/rdb.h | RDB_VERSION 11 (7.2/8.0/8.1) / 80 (9.0/9.1) / **81 (9.2.0–9.2.2)**; RDB_FOREIGN_VERSION_MIN 12 / MAX 79 (absent in 7.2.17 and 8.0.14); `rdbIsVersionAccepted` (strict default): rejects rdbver > RDB_VERSION and 12–79; `rdb-version-check relaxed` exists; `RDB_VERSION_MAP` {11→7.2, 80→9.0, 81→9.2} | tags 7.2.17/8.0.14/8.1.13/9.0.9/9.1.5/9.2.0/9.2.2 |
| valkey replication.c (RDB version negotiation) | https://github.com/valkey-io/valkey/blob/9.2.2/src/replication.c | `replicaRdbVersion()` (in 9.1.0+, absent in 9.0.9 and earlier): replica without CAPA EOF gets the latest RDB, otherwise the highest version in `RDB_VERSION_MAP` the announced replica version supports, fallback v11; `rdbGetObjectType` returns -1 for hash-field-TTL keys below v80 and path hashes below v81, `rdbSaveKeyValuePair` then fails ("Can't store key … in RDB version"). Code read only, not run end to end | tags 9.1.5/9.2.2 |
| Redis rdb.h | https://github.com/redis/redis/blob/8.12.2/src/rdb.h | RDB_VERSION 12 at 7.4.8, 8.0.0/8.0.2/8.0.6, 8.2.13, 8.4.10; **13** at 8.6.10, **14** at 8.8.6, **15** at 8.10.5, **17** at 8.12.2 | tags as listed |
| valkey version.h | https://github.com/valkey-io/valkey/blob/9.2.2/src/version.h | redis_version frozen at "7.2.4" in every current line (7.2.17, 8.0.14, 8.1.13, 9.0.9, 9.1.5, 9.2.0, 9.2.2) | tags as listed |
| valkey #2588 + **PR #2600** | https://github.com/valkey-io/valkey/pull/2600 | replica flushed before rejecting a foreign RDB; fix "validate before emptyData" merged 2025-11-19, **contained in 9.1.0+ and 9.2.x only** — `compare` says `behind` for 9.1.3, 9.1.5, 9.2.0, 9.2.2 and `diverged` from 8.0.14, 8.1.13, 9.0.9 (and `RDBFLAGS_EMPTY_DATA` is absent from rdb.h there); neither line's notes name a backport | fix ∈ 9.1.0+ (9.2.x) |
| valkey #2338 / PR #2846 | https://github.com/valkey-io/valkey/issues/2338 | dual-channel + Sentinel phantom replica; merged 2026-02-23, **9.1+ only** — `diverged` from 9.0.9, 8.1.13, 8.0.14, 7.2.17, `behind` for 9.1.3, 9.1.5, 9.2.0, 9.2.2; `dual-channel-replication-enabled` default 0 at 8.1.13, 9.0.9, 9.1.5, 9.2.2 | fix ∈ 9.1.0+ |
| valkey #4818 / PR #4819 | https://github.com/valkey-io/valkey/issues/4818 | 9.1.0–9.1.2 read listpack backlen narrower than Redis/Valkey ≤9.0 write (from PR #3601) → RDB load rejected / full sync loops at entry lengths 16383, 2097151, 268435455; fixed in 9.1.3 (release notes 2026-10-26). Source-confirmed: `lpEncodeBacklen` uses `< 16383` at redis 7.2.4, valkey 9.0.9, 9.1.3, 9.1.5, 9.2.0 and 9.2.2 (9.2 branch unaffected), `<= 16383` at 9.1.0 | fix ∈ 9.1.3 |
| valkey #845 | https://github.com/valkey-io/valkey/issues/845 | "Can't handle RDB format version 12" failure mode; still OPEN, no upstream fix — third-party tools are the only answer | — |
| valkey releases | https://github.com/valkey-io/valkey/releases | current lines **9.2.2 / 9.1.5 / 9.0.9 / 8.1.13 / 8.0.14 / 7.2.17** (all 2026-12-09, SECURITY urgency; Sentinel hello CVE-2026-125944 and Sentinel config injection CVE-2026-125945 fixed in every line, release notes); 9.2.0 GA 2026-11-18 (rc1 2026-09-16, rc2 2026-11-04); previous pins 9.1.3 / 8.1.11 / 8.0.12 / 7.2.15 (2026-10-26) are superseded; no 10.x | 9.2.2 (2026-12-09) |
| RedisShake | https://github.com/tair-opensource/RedisShake | v4.9.0 (2026-11-24; "support Redis 8.12 and Valkey 9.2 and document cross-engine migration", full command rewrite for cross-engine); v4.8.0 2026-11-18; README: Redis 2.8–8.12.x and Valkey 8.x–9.2.x, sync/scan/rdb readers; no-resume and topology-panic caveats still in README; linux amd64/arm64 tarballs published | v4.9.0 |
| RedisShake compatibility doc | https://github.com/tair-opensource/RedisShake/blob/v4.9.0/docs/src/en/others/compatibility.md | Redis↔Valkey cross-engine: type ids diverge (22, 23, streams 27 vs 21), direct RESTORE fails `ERR Bad data format`, **`target_redis_proto_max_bulk_len = 0` required in either direction**; Redis-only types (set member expiry, sparse array, roaring bitmap/GCRA, vector sets) not migratable. Code (`internal/rdb/rdb.go` `RequiresRewrite`) also force-rewrites the divergent types at v4.9.0; setting is `[advanced]`, default 512000000 in shake.toml | v4.9.0 |
| RedisShake #1016 | https://github.com/tair-opensource/RedisShake/issues/1016 | resume/checkpoint **declined by maintainers** as out of scope for a sync tool — the "restart = full recopy" caveat is permanent, not pending; still open, last comment 2026-03-03; v4.9.0 README repeats it | open |
| librdb / rdb-cli | https://github.com/redis/librdb | rdb-cli replay recipe; release **v3.0.0** (2026-12-01) adds RDB v17 (Redis 8.12) and a RESTORE size limit (`--max-restore-size`); v2.4.0 (2026-10-05); neither has **binary assets** (build via make) | tag v3.0.0 |
| groundhog2k valkey chart | https://github.com/groundhog2k/helm-charts/tree/master/charts/valkey | haMode defaults, auth-via-config-fragments, 26379-only HA service, storage/ServiceMonitor defaults, UID 999, DNS-failover fix in 2.2.2; still no `dnsConfig`/`dnsPolicy` value; `haMode` still in values.yaml; last chart commit 2026-12-02 | chart 2.4.3 / app 9.2.1 |
| Bitnami redis chart | https://github.com/bitnami/charts/blob/main/bitnami/redis/values.yaml | source-side key names/defaults (auth.*, sentinel.*, replica.*, metrics.*) across 19.x–23.x; GitHub source at 23.1.3 / app 8.2.1, while charts.bitnami.com publishes redis up to 28.3.20 / app 8.10.5 (2026-12-08) with no matching public source | 19.6.4–23.1.1 |
| CloudPirates charts | https://github.com/CloudPirates-io/helm-charts | sentinel + externalReplica modes, `sentinel.masterProxy` HAProxy front-end, cosign, common-lib OCI dep; `sentinel.masterProxy` and `externalReplica` still in values.yaml; default app still 9.1.0 (below the 9.1.3 floor); last chart commit 2026-12-02 | chart 0.26.2 / app 9.1.0 |
| valkey-io/valkey-helm | https://github.com/valkey-io/valkey-helm | official chart; **Sentinel + HAProxy released in valkey-1.0.0 (2026-11-13, app 9.1.3)**, 1.1.0 (2026-12-01), 1.1.1 (2026-12-09, app 9.2.2); values.yaml has `sentinel.*` (masterSet mymaster, quorum 2, `monitorUser`, mandatory `sentinel.password`/`existingSecret`), README: Sentinel's only ACL user is `sentinel`; UPGRADE.md 0.x→1.0 key renames and "Valkey 9.0 or later required"; open PRs #351/#352/#360 (Sentinel startup/failover fixes), issue #368 (no pod dnsConfig) | chart 1.1.1 (app 9.2.2) |
| valkey-io/valkey-operator | https://github.com/valkey-io/valkey-operator | cluster-mode only ("Cluster mode only (no standalone or sentinel)" in docs/quickstart.md), README still "not ready for production", v1alpha1 | v0.10.0 (2026-11-30) |
| redis_exporter | https://github.com/oliver006/redis_exporter | Valkey 7–9 support statement ("Supports Valkey 7.x, 8.x, 9.x (and Redis)"); docker.io/ghcr.io/quay.io mirrors | v1.99.0 (2026-11-24) |
| Bitnami lockdown issue | https://github.com/bitnami/charts/issues/35164 | timeline (2025-08-28 / 2025-09-29), bitnamilegacy semantics, :latest-only free tier; closed, **no comment since 2025-09-16 and no sunset date announced** | — |
| charts.bitnami.com (live probe) | https://charts.bitnami.com/bitnami/index.yaml | 302 → repo.broadcom.com; still serving 200, index last-modified 2026-12-09, **144 chart entries**, 12 with a version created since 2026-09-09 (same 12-chart set incl. redis, valkey). Published valkey chart 7.0.1 / app 9.2.1 (2026-12-05) references only `:latest` images (valkey, valkey-sentinel, redis-exporter, kubectl, os-shell); GitHub source bitnami/valkey frozen at 4.0.3 / app 8.1.3 | — |
| Argo CD Helm docs | https://argo-cd.readthedocs.io/en/stable/user-guide/helm/ | OCI repoURL **without** `oci://` prefix (page still states this verbatim); multi-source $values | — |
| ElastiCache Valkey deltas | https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/VersionManagementConsiderations-valkey.html | per-major behavior changes 7.2→8.0→8.1→9.0→9.1 (page lists 9.1, 9.0, 8.1, 8.0, 7.2; no 9.2); 9.1 adds the CLUSTER SHARDS/SLOTS AZ field (cluster-mode only — out of this skill's scope, see pitfall #14) | — |

## Consumer-app sources (ground known-consumers.md)

| Ref | URL | Grounds | Pinned |
|---|---|---|---|
| Harbor valkey decision | https://github.com/goharbor/harbor/issues/22935 | Redis→Valkey replacement; **closed**, shipped in v2.15.2; **v2.16.0 GA 2026-11-10** (notes: "replace redis with valkey as cache backend", #23157); latest v2.15.5 | closed 2026-04-28 |
| Harbor 2.15.2 notes | https://github.com/goharbor/harbor/releases/tag/v2.15.2 | valkey cache backend cherry-pick #23157 (PR #23261) | v2.15.2 |
| harbor-helm values | https://github.com/goharbor/harbor-helm/blob/v1.19.4/values.yaml | **released chart defaults `redis.internal.image.repository` to `docker.io/goharbor/valkey-photon`** (tag v2.15.4); external config keeps legacy `addr`/`sentinelMasterSet` names; still the latest chart (no 2.16 chart) | chart 1.19.4 (2026-10-16) |
| GitLab redis admin doc | https://docs.gitlab.com/administration/redis/ | Valkey beta 18.9 / GA 19.0; admin-area version display cosmetic (known issue 589642) | — |
| **GitLab bundled-chart removal** | https://docs.gitlab.com/charts/development/external-dependencies/ | "The bundled PostgreSQL, Redis, and MinIO charts have been deprecated and **were removed in GitLab 19.0**" — no replacement; Valkey is the suggested external substitute | 19.0 |
| GitLab external-redis chart doc | https://docs.gitlab.com/charts/advanced/external-redis/ | global.redis sentinel keys; `sentinelAuth.*` is documented on the globals page (next row) | — |
| GitLab chart globals doc | https://docs.gitlab.com/charts/charts/globals/ | "Redis Sentinel password support — Introduced in GitLab 17.1": `global.redis.sentinelAuth.{enabled,secret,key}`, not overridable per instance; **"sentinelAuth.username introduced in GitLab 19.6"** (ACL user for Sentinel; example `username: sentinel`); chart CHANGELOG 8.1.0 (2024-06-19) adds sentinel passwords for MailRoom/Exporter | 17.1 / 19.6 |
| GitLab requirements | https://docs.gitlab.com/install/requirements/ | Valkey min/rec 7.2; Redis Cluster not supported | — |
| oauth2-proxy session docs | https://oauth2-proxy.github.io/oauth2-proxy/configuration/session_storage/ | `--redis-use-sentinel`, `--redis-sentinel-master-name`, `--redis-sentinel-connection-urls`; `--redis-sentinel-password` is not on this page but is on the next row's | — |
| oauth2-proxy config overview | https://oauth2-proxy.github.io/oauth2-proxy/configuration/overview/ | lists `--redis-sentinel-password` (defined in pkg/apis/options/sessions.go) | — |
| Open WebUI valkey tutorial | https://docs.openwebui.com/tutorials/integrations/valkey/ | first-party Valkey endorsement; drop-in via REDIS_URL | — |
| Open WebUI #19401 | https://github.com/open-webui/open-webui/issues/19401 | sentinel-auth bug, closed 2025-11-25, no reopen — but the same failure was re-reported on v0.12.0 as #32240 | — |
| Open WebUI v0.12.1 notes | https://github.com/open-webui/open-webui/releases/tag/v0.12.1 | Sentinel password now passed to sentinels (#32240, PR #32241) and mixed-case master names no longer lowercased (#31918, PR #32234); v0.11.0 notes fix per-command master lookup + failover-on-timeout (#27210, PR #27213); v0.14.0 (2026-12-07) notes: "Redis Sentinel failover" presence/health-check stall fix (PR #35659) | v0.12.1 (2026-10-14); latest v0.14.0 |
| Sidekiq Valkey support | https://github.com/sidekiq/sidekiq/issues/6630 | Valkey supported. **8.0.1 relaxed the floor to Redis 7.0**, not 7.2 as recorded on 2026-07-18 | closed |
| Sentry version-parse crash | https://github.com/getsentry/sentry/issues/107394 | two-part "7.2" redis_version breaking parsers — **fixed, closed COMPLETED 2026-02-09** | closed |
| groundhog2k valkey 2.4.4 | https://github.com/groundhog2k/helm-charts/releases/tag/valkey-2.4.4 | Chart 2.4.4 / appVersion 9.2.2, released 2026-12-10 (master Chart.yaml read 2026-12-11) | 2.4.4 |
| harbor-helm v1.20.0 | https://github.com/goharbor/harbor-helm/releases/tag/v1.20.0 | Published 2026-12-09, "Harbor OSS version: v2.16.0", appVersion 2.16.0 (#2449); internal image switched to valkey-photon (#2367). v1.19.5 2026-12-09, v1.18.6 2026-12-10 (read 2026-12-11) | v1.20.0 |
| Valkey 9.1.5 security release | https://github.com/valkey-io/valkey/releases/tag/9.1.5 | 2026-12-09, upgrade urgency SECURITY: CVE-2026-125939/40/41/43/44/45/46/47 (GHSAs high, published 2026-12-08); same day 9.2.2, 9.0.9, 8.1.13, 8.0.14, 7.2.17. Practical 9.1 floor 9.1.5 (read 2026-12-11) | 9.1.5 |

## Open questions for the next freshen

Answered, kept because the answer can flip:

- `valkey-helm sentinel` — **released** in valkey-1.0.0 (2026-11-13). Watch the
  open Sentinel startup/failover fix PRs (#351, #352, #360) and when the
  maintainers call it production-ready.
- `valkey 9.2 GA` — **released** (9.2.0, 2026-11-18); writes RDB v81, loads
  v11, v80, v81.
- `RedisShake resume` — **declined by maintainers**, not pending. Stop watching.
- `bitnami charts sunset` — **no date announced** (issue quiet since 2025-09-16).
  A date changes urgency from "deliberate" to "now".
- `harbor-helm valkey-photon` — shipped in chart 1.19.2; Harbor 2.16.0 GA, no
  2.16 chart yet. Watch for Harbor switching the *external* config key names
  off `redis*`.
- `gitlab bundled valkey` — **resolved differently**: 19.0 deleted the bundled
  charts entirely. Watch the Omnibus Valkey epic for the non-Helm path.

Still open:

- Does the #2600 flush fix get backported to 9.0.x or 8.1.x? Not as of 9.0.9 /
  8.1.13; both lines carry the live hazard, which is the main argument for
  landing on 9.1.x or 9.2.x.
- Does a Valkey 9.1+/9.2 primary really downgrade the RDB stream to a Redis 7.2
  replica end to end? Read in code only (see the replication.c row); run it in
  the lab before the skill recommends it as a rollback path.
