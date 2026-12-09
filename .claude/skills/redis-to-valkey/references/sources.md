# Sources — redis-to-valkey

Freshened: 2026-10-27 — every row probed (36), no exceptions; the two inline exceptions of 2026-08-26 are resolved by new rows.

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
| valkey rdb.h | https://github.com/valkey-io/valkey/blob/9.1.3/src/rdb.h | RDB_VERSION 11 (8.x) / 80 (9.x); RDB_FOREIGN_VERSION_MIN 12; pre-release 9.2.0-rc1 has RDB_VERSION 81 | tags 8.1.11/9.0.7/9.1.3 |
| valkey version.h | https://github.com/valkey-io/valkey/blob/9.1.3/src/version.h | redis_version frozen at "7.2.4" (comment: "should never exceed 7.2.x") | tags 9.1.3/9.2.0-rc1 |
| valkey #2588 + **PR #2600** | https://github.com/valkey-io/valkey/pull/2600 | replica flushed before rejecting a foreign RDB; fix "validate before emptyData" merged 2025-11-19, **contained in 9.1.0+ only** — `compare` says `diverged` from 8.1.11 and 9.0.7, `behind` for 9.1.3; neither line's notes name a backport | fix ∈ 9.1.0–9.1.3 |
| valkey #2338 / PR #2846 | https://github.com/valkey-io/valkey/issues/2338 | dual-channel + Sentinel phantom replica; merged 2026-02-23, **9.1 line only** — `diverged` from 9.0.7 and 8.1.11, `behind` for 9.1.3 | fix ∈ 9.1.0+ |
| valkey #4818 / PR #4819 | https://github.com/valkey-io/valkey/issues/4818 | 9.1.0–9.1.2 read listpack backlen narrower than Redis/Valkey ≤9.0 write (from PR #3601) → RDB load rejected / full sync loops at entry lengths 16383, 2097151, 268435455; fixed in 9.1.3 (release notes 2026-10-26). Source-confirmed: `lpEncodeBacklen` uses `< 16383` at redis 7.2.4, valkey 9.0.7 and 9.1.3, `<= 16383` at 9.1.0 | fix ∈ 9.1.3 |
| valkey #845 | https://github.com/valkey-io/valkey/issues/845 | "Can't handle RDB format version 12" failure mode; still OPEN, no upstream fix — third-party tools are the only answer | — |
| valkey releases | https://github.com/valkey-io/valkey/releases | current lines **9.1.3 / 8.1.11 / 8.0.12 / 7.2.15** (2026-10-26) and **9.0.7** (2026-10-27), all SECURITY urgency (GHSA-f4q9-j22m-xqq9, cluster Pub/Sub); 9.2 exists only as 9.2.0-rc1 (2026-09-16, pre-release); no 10.x | 9.1.3 (2026-10-26) |
| RedisShake | https://github.com/tair-opensource/RedisShake | v4.7.0 (2026-10-20; adds slot filters, multi-part AOF fix — no resume, no support-range change); README still Redis 2.8–8.4.x → Valkey 8–9; sync/scan/rdb readers; topology-panic caveat; linux amd64/arm64 tarballs still published | v4.7.0 |
| RedisShake #1016 | https://github.com/tair-opensource/RedisShake/issues/1016 | resume/checkpoint **declined by maintainers** as out of scope for a sync tool — the "restart = full recopy" caveat is permanent, not pending | open |
| librdb / rdb-cli | https://github.com/redis/librdb | rdb-cli replay recipe; release v2.4.0 (2026-10-05) has **no binary assets** (build via make) | tag v2.4.0 |
| groundhog2k valkey chart | https://github.com/groundhog2k/helm-charts/tree/master/charts/valkey | haMode defaults, auth-via-config-fragments, 26379-only HA service, storage/ServiceMonitor defaults, UID 999, DNS-failover fix in 2.2.2; still no `dnsConfig`/`dnsPolicy` value or template | chart 2.3.4 / app 9.1.2 |
| Bitnami redis chart | https://github.com/bitnami/charts/blob/main/bitnami/redis/values.yaml | source-side key names/defaults (auth.*, sentinel.*, replica.*, metrics.*) across 19.x–23.x; GitHub source at 23.1.3 / app 8.2.1, while charts.bitnami.com publishes redis up to 28.3.10 / app 8.10.3 (2026-10-26) with no matching public source | 19.6.4–23.1.1 |
| CloudPirates charts | https://github.com/CloudPirates-io/helm-charts | sentinel + externalReplica modes, **new `sentinel.masterProxy` HAProxy front-end**, cosign, common-lib OCI dep; `sentinel.masterProxy` still in values.yaml | chart 0.25.16 / app 9.1.0 |
| valkey-io/valkey-helm | https://github.com/valkey-io/valkey-helm | official chart, **no Sentinel in any release**: Sentinel PR #234 merged 2026-09-24 and HAProxy PR #235 merged 2026-10-03, both after valkey-0.12.0 (2026-09-02); "Feat/1.0 Breaking changes" PR #272 merged 2026-10-20; main Chart.yaml still 0.12.0 | chart 0.12.0 (app 9.1.2) |
| valkey-io/valkey-operator | https://github.com/valkey-io/valkey-operator | cluster-mode only ("Cluster mode only (no standalone or sentinel)" now in docs/quickstart.md), README still "not ready for production", v1alpha1 | v0.8.0 (2026-10-22) |
| redis_exporter | https://github.com/oliver006/redis_exporter | Valkey 7–9 support statement; docker.io/ghcr.io/quay.io mirrors | v1.96.0 (2026-10-24) |
| Bitnami lockdown issue | https://github.com/bitnami/charts/issues/35164 | timeline (2025-08-28 / 2025-09-29), bitnamilegacy semantics, :latest-only free tier; closed, **no comment since 2025-09-16 and no sunset date announced** | — |
| charts.bitnami.com (live probe) | https://charts.bitnami.com/bitnami/index.yaml | 302 → repo.broadcom.com; still serving 200, index last-modified 2026-10-27, **144 chart entries**, 12 with a version created since 2026-07-27 (incl. redis, valkey). Published valkey chart 6.3.13 / app 9.1.2 (2026-10-26) references only `:latest` images; GitHub source bitnami/valkey frozen at 4.0.3 / app 8.1.3 | — |
| Argo CD Helm docs | https://argo-cd.readthedocs.io/en/stable/user-guide/helm/ | OCI repoURL **without** `oci://` prefix (page still states this verbatim); multi-source $values | — |
| ElastiCache Valkey deltas | https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/VersionManagementConsiderations-valkey.html | per-major behavior changes 7.2→8.0→8.1→9.0→9.1; 9.1 adds the CLUSTER SHARDS/SLOTS AZ field (cluster-mode only — out of this skill's scope, see pitfall #14) | — |

## Consumer-app sources (ground known-consumers.md)

| Ref | URL | Grounds | Pinned |
|---|---|---|---|
| Harbor valkey decision | https://github.com/goharbor/harbor/issues/22935 | Redis→Valkey replacement; **closed**, shipped in v2.15.2; 2.16.0 exists only as v2.16.0-rc1 (pre-release, 2026-10-27) | closed 2026-04-28 |
| Harbor 2.15.2 notes | https://github.com/goharbor/harbor/releases/tag/v2.15.2 | valkey cache backend cherry-pick #23157 (PR #23261) | v2.15.2 |
| harbor-helm values | https://github.com/goharbor/harbor-helm/blob/v1.19.4/values.yaml | **released chart now defaults `redis.internal.image.repository` to `goharbor/valkey-photon`**; external config keeps legacy `addr`/`sentinelMasterSet` names | chart 1.19.4 (2026-10-16) |
| GitLab redis admin doc | https://docs.gitlab.com/administration/redis/ | Valkey beta 18.9 / GA 19.0; admin-area version display cosmetic (known issue 589642) | — |
| **GitLab bundled-chart removal** | https://docs.gitlab.com/charts/development/external-dependencies/ | "The bundled PostgreSQL, Redis, and MinIO charts have been deprecated and **were removed in GitLab 19.0**" — no replacement; Valkey is the suggested external substitute | 19.0 |
| GitLab external-redis chart doc | https://docs.gitlab.com/charts/advanced/external-redis/ | global.redis sentinel keys; `sentinelAuth.*` is documented on the globals page (next row) | — |
| GitLab chart globals doc | https://docs.gitlab.com/charts/charts/globals/ | "Redis Sentinel password support — Introduced in GitLab 17.1": `global.redis.sentinelAuth.{enabled,secret,key}`, not overridable per instance; chart CHANGELOG 8.1.0 (2024-06-19) adds sentinel passwords for MailRoom/Exporter | 17.1 |
| GitLab requirements | https://docs.gitlab.com/install/requirements/ | Valkey min/rec 7.2; Redis Cluster not supported | — |
| oauth2-proxy session docs | https://oauth2-proxy.github.io/oauth2-proxy/configuration/session_storage/ | `--redis-use-sentinel`, `--redis-sentinel-master-name`, `--redis-sentinel-connection-urls`; `--redis-sentinel-password` is not on this page but is on the next row's | — |
| oauth2-proxy config overview | https://oauth2-proxy.github.io/oauth2-proxy/configuration/overview/ | lists `--redis-sentinel-password` (defined in pkg/apis/options/sessions.go) | — |
| Open WebUI valkey tutorial | https://docs.openwebui.com/tutorials/integrations/valkey/ | first-party Valkey endorsement; drop-in via REDIS_URL | — |
| Open WebUI #19401 | https://github.com/open-webui/open-webui/issues/19401 | sentinel-auth bug, closed 2025-11-25, no reopen — but the same failure was re-reported on v0.12.0 as #32240 | — |
| Open WebUI v0.12.1 notes | https://github.com/open-webui/open-webui/releases/tag/v0.12.1 | Sentinel password now passed to sentinels (#32240, PR #32241) and mixed-case master names no longer lowercased (#31918, PR #32234); v0.11.0 notes fix per-command master lookup + failover-on-timeout (#27210, PR #27213) | v0.12.1 (2026-10-14) |
| Sidekiq Valkey support | https://github.com/sidekiq/sidekiq/issues/6630 | Valkey supported. **8.0.1 relaxed the floor to Redis 7.0**, not 7.2 as recorded on 2026-07-18 | closed |
| Sentry version-parse crash | https://github.com/getsentry/sentry/issues/107394 | two-part "7.2" redis_version breaking parsers — **fixed, closed COMPLETED 2026-02-09** | closed |

## Open questions for the next freshen

Answered this pass, kept because the answer can flip:

- `valkey-helm sentinel` — **merged, not released** (PRs #234/#235 on main for
  1.0). Flips the chart recommendation to a first-party chart the day a
  release carries it.
- `RedisShake resume` — **declined by maintainers**, not pending. Stop watching.
- `bitnami charts sunset` — **no date announced** (issue quiet since 2025-09-16).
  A date changes urgency from "deliberate" to "now".
- `harbor-helm valkey-photon` — **shipped in chart 1.19.2**. Watch instead for
  Harbor switching the *external* config key names off `redis*`.
- `gitlab bundled valkey` — **resolved differently**: 19.0 deleted the bundled
  charts entirely. Watch the Omnibus Valkey epic for the non-Helm path.

Still open:

- Does the #2600 flush fix get backported to 9.0.x or 8.1.x? Not as of 9.0.7 /
  8.1.11; both lines carry the live hazard, which is the main argument for landing on 9.1.x.
- `valkey 9.2 GA` — rc1 writes RDB_VERSION 81; extend the wall table when it
  ships, after checking what 9.2 still loads.
