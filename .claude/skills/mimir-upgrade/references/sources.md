# Sources — mimir-upgrade

Freshened: 2026-12-09 — every row probed except the lab rehearsal. Stable charts unchanged (6.2.3 / app 3.2.7; 5.8.1; 6.1.1); the chart is deprecated in grafana/mimir and not yet imported into the community repository; every cited issue is in the state claimed. New since the last pass: Mimir 3.3.0-rc.0 (pre-release only).

Dated index of the authoritative URLs and artifacts behind this skill's claims. `skill-improver freshen` reads
this file, probes each row, and stamps `Last verified`.

## Convention

Each row carries `Source`, `URL`, `What it supports`, `Last verified` (YYYY-MM-DD), `Pinned` (optional). The
`Freshened:` stamp above is the current contract; a row's own date is older only when a later pass did not need
to re-read it. Rows marked `<!-- ignore-freshen -->` are deliberately not refreshed.

## How the claims were grounded

- Authored 2026-07-21 from a six-agent research pass: tagged upstream source (`help-all.txt.tmpl`,
  `config-descriptor.json`, `pkg/ingester`, `pkg/usagestats`, `pkg/storage/ingest`), kubectl's and Helm's
  source, both CHANGELOGs, the docs, and six issues cited as evidence of absence.
- Static verification: `helm template` renders of charts 5.7.0 / 5.8.0 / 6.0.6 / 6.1.0; the
  `classic-architecture.yaml` render diffed against upstream's golden CI fixture (79/79 config keys); a Go probe
  compiled against Mimir's YAML library to settle the `null`-semantics question.
- Lab rehearsal 2026-11-24/25 (last row of this file) is the source of every `[LAB]` tag. Claims without it
  have not been watched on a cluster.

## Chart artifacts (primary — highest credibility)

| Source | Path / URL | What it supports | Last verified | Pinned |
|---|---|---|---|---|
| `mimir-distributed` chart tarballs | https://grafana.github.io/helm-charts (`helm pull grafana/mimir-distributed --version X.Y.Z`) | Every `[RFC]` claim: values keys, template conditionals, defaults, `Chart.yaml` gates, subchart pins. Extract with `tar xzf … -O mimir-distributed/<path>`. Stable index on 2026-12-07: 6.1.1 (app 3.1.8, 2026-10-26) and 6.2.3 (app 3.2.7, 2026-11-30) are the newest patches; 5.8.1 (app 2.17.11, 2026-11-09) is the newest 5.x; no 6.0.x/6.1.x after 6.0.6/6.1.1. The 6.1.0..6.1.1 diff touches only CHANGELOG, Chart.yaml appVersion, README and the MinIO image block in values.yaml; 6.2.1 adds the MinIO image, 6.2.2 only appVersion; 6.2.2..6.2.3 adds appVersion 3.2.7 plus #16899 (downscale leader only when both zones set `prepareDownscale: true` and the operator webhooks are enabled; `_helpers.tpl`, values comments). The 6.2.3 tarball (GitHub release asset) bundles rollout-operator chart 0.50.1 (app v0.38.1), nginx `nginxinc/nginx-unprivileged:1.29-alpine`, `pgsty/silo` MinIO. Weekly builds 6.3.0-weekly.* are not stable charts (index regenerated 2026-12-09 for a weekly build; stable list unchanged) | 2026-12-09 | 5.7.0, 5.8.0, 6.0.6, 6.1.0; 6.1.1, 6.2.3 |
| `classic-architecture.yaml` (in-chart) | `mimir-distributed/classic-architecture.yaml` inside the 6.0.6 / 6.1.0 tarballs | The supported classic opt-out; byte-identical across both; absent in 5.x | 2026-12-09 | 6.0.6 = 6.1.0 |
| MinIO image availability | https://charts.min.io/helm-releases/minio-5.4.0.tgz (subchart defaults); `quay.io/v2/minio/{minio,mc}` | Subchart 5.4.0 (pinned on every hop) defaults to `quay.io/minio/minio:RELEASE.2024-12-18T13-15-44Z` and `quay.io/minio/mc:RELEASE.2024-11-21T17-21-54Z`. Anonymous registry token + manifest/tags request returns 401 for both (control: `quay.io/prometheus/node-exporter` lists tags); Docker Hub `minio/minio` 404. Chart override to `pgsty/silo`: #17004 (6.1.1), #16766 (6.2.1) | 2026-12-09 | 5.4.0 |
| Upstream golden CI render | https://github.com/grafana/mimir/tree/mimir-distributed-6.1.0/operations/helm/tests/classic-architecture-values-generated | Proves classic mode is regression-tested upstream; our render matched 79/79 config keys | 2026-12-09 | mimir-distributed-6.1.0 |
| chart CHANGELOG | https://github.com/grafana/mimir/blob/main/operations/helm/charts/mimir-distributed/CHANGELOG.md | Per-release chart changes. **Internally inconsistent** — see per-hop-runbook §7 for four claims contradicted by the tarballs. Re-read at mimir-distributed-6.2.3 (main also lists unreleased chart changes: nginx image → `nginx/nginx-unprivileged:1.31.9-alpine` #17250, pod checksum annotation change #16571, memcached 1.6.42, `ipv6-only` preset, annotation instead of label for min-time-between-zones-downscale #17308; none in a released chart): the `max_concurrent` entry now sits under 6.2.0 (#15984; 6.2.0 values carry `max_concurrent: 8`), so that row was dropped; 6.2.0's "rollout-operator chart 0.38.1" is chart 0.50.1 / app v0.38.1 (helm-charts `rollout-operator-0.50.1` Chart.yaml; 0.50.0→0.50.1 compare touches only Chart.yaml and README) | 2026-12-09 | mimir-distributed-6.2.3 |

## Mimir app source and config surface

| Source | URL | What it supports | Last verified | Pinned |
|---|---|---|---|---|
| Mimir CHANGELOG | https://github.com/grafana/mimir/blob/main/CHANGELOG.md | App-level removals/renames for 2.17, 3.0, 3.1, 3.2. The 3.2.0 entries behind per-hop-runbook §8: #15358 (gRPC change, requires 3.1), #15618 / prune-toggles / #16187 (flag removals), #15984, #15976, #16195, the `log-query-request-headers` and Alertmanager v0.33.0 entries. The three removed flags' YAML names were confirmed present in `config-descriptor.json` at mimir-3.1.8 and absent at mimir-3.2.3. Releases read 2026-12-07: 3.2.4 (CVE dependency bumps), 3.2.5 (#17320 Alertmanager SNS explicit credentials, `use_aws_http_client` rejected, tenant config validated on load; exemption flag), 3.2.6 (Go/otel CVEs), 3.2.7 (#17435 fallback-config tenants, #17555 per-tenant TSDB reload every second since 3.1.0); 3.1.9–3.1.11 and 2.17.12 carry the same CVE fixes and the SNS/validation change (3.1.10 #17319; 2.17.12 #17317) but no chart bundles them (6.1.1 ships 3.1.8, 5.8.1 ships 2.17.11); newest stable app lines 3.2.7 / 3.1.11 / 2.17.12; 3.3.0-rc.0 (pre-release, 2026-12-08, 717 PRs) is the only 3.3 build: its notes remove opaque gRPC hint support between queriers and store-gateways (3.3 must follow 3.2, same shape as the 3.2 rule), build binaries with GOAMD64=v3 / GOARM64=v8.1 (x86-64-v3 / ARMv8.1 CPUs required), and default MQE splitting/caching on; no chart bundles it and no stable 3.3 exists, so the skill text is unchanged | 2026-12-09 | mimir-3.2.7 |
| Chart CHANGELOG 6.2.0 + values.yaml | https://github.com/grafana/mimir/blob/mimir-distributed-6.2.2/operations/helm/charts/mimir-distributed/values.yaml | `ruler.memBallastSizeBytes` (#16159), `querier.max_concurrent: 8` in the chart config, KEDA fallback fix (#15793); chart already sets `parallelize_shardable_queries: true`, so 3.2's query-sharding default flip is a no-op for chart users | 2026-12-09 | mimir-distributed-6.2.2 |
| `cmd/mimir/help-all.txt.tmpl` | https://github.com/grafana/mimir/blob/mimir-3.1.2/cmd/mimir/help-all.txt.tmpl | Complete flag surface + defaults. The **negative** results matter: no `-querier.compare-*`, no fallback counter | 2026-12-09 | mimir-3.1.2 |
| `cmd/mimir/config-descriptor.json` | https://github.com/grafana/mimir/blob/mimir-3.1.2/cmd/mimir/config-descriptor.json | `ingest_storage.enabled` binary default is **false**; `distributor.remote_timeout` default 2s | 2026-12-09 | mimir-3.1.2 |
| `pkg/ingester/ingester.go` | https://github.com/grafana/mimir/blob/mimir-3.1.2/pkg/ingester/ingester.go | `-ingester.push-grpc-method-enabled` flag default is `true` (line ~220) — the null-semantics safety | 2026-12-09 | mimir-3.1.2 |
| `pkg/usagestats/reporter.go` | https://github.com/grafana/mimir/blob/mimir-3.1.2/pkg/usagestats/reporter.go | `-usage-stats.enabled` defaults true; endpoint + 4h interval | 2026-12-09 | mimir-3.1.2 |
| `pkg/storage/ingest/util.go` | https://github.com/grafana/mimir/blob/mimir-3.1.2/pkg/storage/ingest/util.go | `CreateTopic` uses broker default RF (-1); partition-from-instance-ID regex | 2026-12-09 | mimir-3.1.2 |
| `pkg/storage/ingest/version.go` | https://github.com/grafana/mimir/blob/mimir-3.1.2/pkg/storage/ingest/version.go | Kafka record V2; **absent at `mimir-2.16.0`** — the rollback edge | 2026-12-09 | mimir-3.1.2 |

## Official documentation

| Source | URL | What it supports | Last verified | Pinned |
|---|---|---|---|---|
| Migrate Helm chart 5.x → 6.0 | https://grafana.com/docs/helm-charts/mimir-distributed/latest/migration-guides/migrate-helm-chart-5.x-to-6.0/ | The 6.0 procedure, CRD prerequisites, and the "Continue using classic architecture" section. **Snippet is incomplete vs the shipped preset**; contains the `rollout-operator:` vs `rollout_operator:` typo | 2026-12-09 | latest |
| Unified-proxy migration (nginx → gateway) | https://grafana.com/docs/helm-charts/mimir-distributed/v5.8.x/migration-guides/migrate-to-unified-proxy-deployment/ | The full nginx→gateway key mapping. **Only the `v5.8.x` path resolves** (200) — `latest` 404s; `v5.6.x` now 301s to archive.grafana.com and back until curl's 50-redirect cap (was a 502; the browser shows an error page too). **Archive this** | 2026-12-09 | v5.8.x |
| Migrate to ingest storage | https://grafana.com/docs/mimir/latest/set-up/migrate/migrate-ingest-storage/ | The two-cluster blue/green procedure and the doubled-cost warning | 2026-12-09 | latest |
| About Mimir architecture | https://grafana.com/docs/mimir/latest/get-started/about-grafana-mimir-architecture/ | The two supported architectures table, "Ingest storage (preferred)" / "Classic" | 2026-12-09 | latest |
| About classic architecture | https://grafana.com/docs/mimir/latest/get-started/about-grafana-mimir-architecture/about-classic-architecture/ | The "set to be deprecated in a future release" statement — **no removal version named**; same sentence on the 3.2 docs | 2026-12-09 | latest (3.2) |
| Run production environment with Helm | https://grafana.com/docs/helm-charts/mimir-distributed/latest/run-production-environment-with-helm/ | Names `classic-architecture` a supported preset; also the external-Kafka path that shares `kafka.enabled: false` | 2026-12-09 | latest |
| Configure Kafka backend | https://grafana.com/docs/mimir/latest/configure/configure-kafka-backend/ | Supported backends, `message.max.bytes`, partition rule | 2026-12-09 | latest |
| Perform a rolling update | https://grafana.com/docs/mimir/latest/manage/run-production-environment/perform-a-rolling-update/ | "one ingester at a time", or one whole zone with zone-aware replication | 2026-12-09 | latest |
| Mimir runbooks | https://grafana.com/docs/mimir/latest/manage/mimir-runbooks/ | Alert runbooks; the readiness-gated definition of "caught up" | 2026-12-09 | mimir-3.1.2 |
| Mimir Query Engine reference | https://grafana.com/docs/mimir/latest/references/architecture/mimir-query-engine/ | The four documented MQE-vs-Prometheus divergences | 2026-12-09 | latest |
| continuous-test | https://grafana.com/docs/mimir/latest/manage/tools/continuous-test/ | Smoke-test semantics, metric names. **Page renamed — the `mimir-` prefix was dropped**; the old path 301s here | 2026-12-09 | latest |
| query-tee | https://grafana.com/docs/mimir/latest/manage/tools/query-tee/ | Differencing flags and comparison metrics | 2026-12-09 | latest |
| About versioning | https://grafana.com/docs/mimir/latest/configure/about-versioning/ | Forward-only data guarantee; **no downgrade commitment** | 2026-12-09 | latest |

## Rollout-operator and Helm behaviour

| Source | URL | What it supports | Last verified | Pinned |
|---|---|---|---|---|
| grafana/rollout-operator | https://github.com/grafana/rollout-operator | Sequencing, `rollout-group`/`OnDelete` requirement, webhook behaviour, `rollout-paused` availability (v0.36.0+). Upstream latest is v0.42.1 (2026-11-12, `isLatest`); v0.41.2 (2026-11-25) is a patch on the v0.41 line (Go net bump, image rebuild), v0.28.12 the newest v0.28 backport. v0.42.0: Go-native FIPS (separate BoringCrypto image dropped), opt-in `-kubernetes.allow-missing-crds`, fix for pods a StatefulSet has not recreated counting as Ready, `grafana.com/rollout-delayed-downscale-exclude-from-status-replicas` annotation, observer-ready metrics and alerts; v0.42.1: allow-missing-crds also tolerates Forbidden ZPDB errors. v0.41.0: Lease leader election, ReplicaTemplate watch, paused-StatefulSet readiness gate preserved. Helm chart `rollout-operator` newest 0.56.0 (app v0.42.0, 2026-11-24). No stable Mimir chart bundles anything past v0.38.1; `mimir-distributed` 6.3.0-weekly.422/.423 depend on rollout-operator chart 0.54.0 (app v0.42.0) per the grafana/helm-charts index.yaml read 2026-12-11 | 2026-12-11 | v0.24.0 → v0.38.0 across the ladder; v0.38.1 at 6.2.x |
| rollout-operator runbooks | https://github.com/grafana/rollout-operator/blob/main/docs/runbooks.md | Warning about restarting the operator pod (ZPDB race) | 2026-12-09 | main |
| Helm CRD best practice | https://helm.sh/docs/chart_best_practices/custom_resource_definitions/ | "No support at this time for upgrading or deleting CRDs using Helm" | 2026-12-09 | — |
| Helm `pkg/kube/ready.go` | https://github.com/helm/helm/blob/main/pkg/kube/ready.go | `statefulSetReady()` short-circuits non-RollingUpdate STS — why `--wait` is not a gate. Same early return at v3.22.2 (latest v3, 2026-12-06) and v4.3.3 (latest v4) / `main` | 2026-12-09 | v3.22.2; v4.3.3; main |
| kubectl `objectrestarter.go` | https://github.com/kubernetes/kubernetes/blob/master/staging/src/k8s.io/kubectl/pkg/polymorphichelpers/objectrestarter.go | No `OnDelete` guard — disproves the "rollout restart errors" folklore | 2026-12-09 | — |

## Issues and discussions — cited as evidence of absence

| Source | URL | What it supports | Last verified | Pinned |
|---|---|---|---|---|
| #13351 in-place migration | https://github.com/grafana/mimir/issues/13351 | In-place classic→ingest-storage is a **request, not a feature**. Open since 2025-11-05, no maintainer response | 2026-12-09 | OPEN |
| #2807 downgrade support | https://github.com/grafana/mimir/issues/2807 | Downgrade support is undocumented; open and unanswered since 2022-08-22 | 2026-12-09 | OPEN |
| #12012 Kafka best practices | https://github.com/grafana/mimir/issues/12012 | Maintainer declines to advise on Apache Kafka ("we use a different Kafka-compatible backend"); community AutoMQ/Redpanda datapoints | 2026-12-09 | OPEN |
| #14008 capacity planning | https://github.com/grafana/mimir/issues/14008 | Confirms the ingest-storage sizing-doc gap | 2026-12-09 | OPEN |
| #5449 global image registry | https://github.com/grafana/mimir/issues/5449 | No global registry override exists in the chart | 2026-12-09 | OPEN |
| #13354 Kafka disk sizing | https://github.com/grafana/mimir/discussions/13354 | The only real-world datapoint (~50k samples/s → 50 GB / ~12 h) + maintainer retention guidance | 2026-12-09 | — |

## Companion skills

| Source | Path | What it supports | Last verified | Pinned |
|---|---|---|---|---|
| k8s-components-checker | `.claude/skills/k8s-components-checker/references/compat/mimir.md` | **The** authority for chart→app mapping, `kubeVersion` floors, in-scope window. This skill cites it and must never restate it | 2026-12-09 | — |
| prometheus-mimir-grafana | `.claude/skills/prometheus-mimir-grafana/` | Querying Mimir, PromQL, dashboards — the non-upgrade half | 2026-12-09 | — |
| airgap-vetting | `.claude/skills/airgap-vetting/` | Vetting a Kafka platform for air-gap readiness, if ingest storage is ever adopted | 2026-12-09 | — |

## Chart deprecation and move (2026-12-07)

| Source | URL | What it supports | Last verified | Pinned |
|---|---|---|---|---|
| mimir#17112 | https://github.com/grafana/mimir/issues/17112 | `mimir-distributed` deprecated in grafana/mimir; 6.3.0 (planned Q4 2026) is the last chart release there; nothing changes for Mimir images, packages, binaries | 2026-12-09 | open |
| grafana-community/helm-charts#828 | https://github.com/grafana-community/helm-charts/issues/828 | Move proposal; community plan: rebase the fork onto the 6.3.0 tag, release as 6.4.0 so the two repos never publish overlapping versions | 2026-12-09 | open |
| grafana-community/helm-charts#972 | https://github.com/grafana-community/helm-charts/pull/972 | Draft import of the chart (pinned to a mimir commit); no `mimir-distributed` directory under `charts/` on 2026-12-07 | 2026-12-09 | open |
| mimir#16899 | https://github.com/grafana/mimir/pull/16899 | Zone downscale leader only when both zones set `prepareDownscale`; shipped in 5.8.1 and 6.2.3 | 2026-12-09 | closed |
| Chart 6.2 release notes | https://github.com/grafana/mimir/blob/mimir-distributed-6.2.3/docs/sources/helm-charts/mimir-distributed/release-notes/v6.2.md | 6.2.3 entries: app 3.2.7, downscale chaining change | 2026-12-09 | mimir-distributed-6.2.3 |

## Upgrade paths, rollout-operator and object storage (2026-11-25)

| Source | URL | What it supports | Last verified | Pinned |
|---|---|---|---|---|
| Mimir CHANGELOG 3.2.0 | https://github.com/grafana/mimir/blob/mimir-3.2.0/CHANGELOG.md | #15358: 3.2 requires every querier on 3.1 before the upgrade | 2026-12-09 | mimir-3.2.0 |
| Mimir 3.2 release notes | https://github.com/grafana/mimir/blob/main/docs/sources/mimir/release-notes/v3.2.md | Remote execution on by default; queriers on 3.1 first | 2026-12-09 | main |
| Chart 5.8.1 | https://github.com/grafana/mimir/pull/17231 | (closed, docs/changelog PR) 5.8.1 = appVersion 2.17.11, `kubeVersion ^1.20.0-0`, zone-downscale leader fix #16899 | 2026-12-09 | mimir-distributed-5.8.1 |
| mimir#14919 | https://github.com/grafana/mimir/issues/14919 | prepare-downscale webhook failures after the v5 → v6 chart upgrade | 2026-12-09 | open |
| mimir#13928 | https://github.com/grafana/mimir/issues/13928 | Without the operator, `OnDelete` zones never update | 2026-12-09 | open |
| helm-charts#4132 | https://github.com/grafana/helm-charts/pull/4132 | Operator runs as a singleton; its webhooks are unreachable while it restarts | 2026-12-09 | closed |
| rollout-operator#472 | https://github.com/grafana/rollout-operator/pull/472 | Lease leader election, merged 2026-10-09, in rollout-operator v0.41.0 (`-leader-election.enabled=true`); no Mimir chart bundles it (6.2.3 ships v0.38.1) | 2026-12-09 | v0.41+ |
| rollout-operator config.go | https://github.com/grafana/rollout-operator/blob/v0.38.0/pkg/config/config.go | `grafana.com/rollout-paused` key; controller skips paused StatefulSets, rest of the group continues | 2026-12-09 | v0.38.0 |
| Ceph tentacle.rst | https://github.com/ceph/ceph/blob/main/doc/releases/tentacle.rst | 20.2.5 (2026-11-02) fixes the SigV4 regression, pr#71364; squid.rst v19.2.7 (2026-10-12) lists the same Content-Type signature fix | 2026-12-09 | main |
| Lab rehearsal | — | All `[LAB]` claims. k8s 1.35, Helm 3.17.3, Ceph RGW 20.2.4. Runs 2026-11-24/25: 5.7.0 → 6.1.1 → 6.2.2 with ~57 min 2.16↔3.1.8 and ~27 min 3.1.8↔3.2.3 mixed windows, 36 h backfill read through store-gateways (7,241 and 2,468 Series calls on old pods), 0 wrong of 4,099 checks; operator-restart webhook failure reproduced 3×, rerun succeeded each time; proxy alias Service; delayed client break with failed counter 0; block upload of Mimir 2.16.0, 2.17.12, 3.0.4, 3.1.8, 3.2.3 to RGW 20.2.4 denied, control upload to another S3 succeeded | 2026-11-25 | <!-- ignore-freshen --> |
