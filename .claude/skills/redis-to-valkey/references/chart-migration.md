# Chart selection and Bitnami→Valkey values translation

Chart-health facts dated 2026-12-09 — chart landscapes shift; re-verify
release recency and Sentinel support before committing a new deployment.

## Chart landscape (Sentinel-capable options first)

| Chart | Sentinel | Images | Health signals (2026-12-09) | Air-gap surface |
|---|---|---|---|---|
| **groundhog2k/valkey** | ✅ `haMode` | `docker.io/valkey/valkey` (upstream) | chart 2.4.4 / appVersion 9.2.2; tracks Valkey point releases within days; 5 parallel appVersion lines maintained; issue turnaround in hours; **bus factor 1**; no values.schema.json | 1 image (+ optional exporter); per-image registry override |
| **CloudPirates valkey** | ✅ `architecture: replication` + `sentinel.enabled`; plus `externalReplica` mode (replicate from an external Redis/Valkey — cutover helper, source ≤ 7.2 rule still applies) and `sentinel.masterProxy` (HAProxy sidecar publishing a stable master endpoint — the escape hatch for the 26379-only trap below) | `docker.io/valkey/valkey` | chart 0.26.2 / appVersion 9.1.0; multi-maintainer + Renovate; cosign-signed; values.schema + tests + CHANGELOG | extra `common` library chart pulled via OCI — must also be mirrored for offline `helm dependency build` |
| **valkey-io/valkey-helm** (official) | ✅ since chart 1.0.0: `replica.enabled` + `sentinel.enabled` (own StatefulSet, `sentinel.masterSet` default `mymaster`, 3+ Sentinels, preStop failover) and optional HAProxy master front-end; **Valkey ≥ 9.0 required** (coordinated failover; one-way door applies). Sentinel's only ACL user is `sentinel` with `sentinel.password` (required even with auth off) — clients must send a Sentinel username; with auth on, `sentinel.monitorUser` must be defined in `auth.aclUsers` with the permissions its values.yaml lists, or failovers abort. 0.x → 1.0 renames keys (`valkeyConfig`→`extraConfig`, one `persistence` block, `env`→`extraEnv`) and refuses old ones: upgrade with the full migrated values file, never `--reuse-values` | `docker.io/valkey/valkey` (default tag = appVersion), `global.imageRegistry`; HAProxy image `docker.io/haproxy` | LF umbrella, 3 named maintainers, very active; values.schema; chart 1.1.1 / appVersion 9.2.2 (2026-12-09), 1.0.0 on 2026-11-13; Sentinel startup/failover fix PRs still open | HAProxy image extra when enabled; otherwise clean |
| valkey-io/valkey-operator (official) | ❌ "Cluster mode only (no standalone or sentinel)", self-declared not production-ready | — | early development at v0.10.0, still v1alpha1 | — |
| Bitnami valkey | ✅ | 5 Bitnami-built images, all `:latest`-only for free users — no pinnable tag | the published index still ships new chart versions, but the public GitHub source is frozen; pinned images are paid BSI | worst case |
| OpsTree redis-operator | ✅ (Redis) | OpsTree images | active, but Valkey support roadmap-only | — |

Selection heuristic: need Sentinel HA today → groundhog2k or CloudPirates
(groundhog2k = fastest tracking, single maintainer; CloudPirates = better
governance, one extra artifact; official chart = first-party, 1.x only weeks
old). Never adopt the Bitnami valkey chart for new work. Chart defaults lag
Valkey patch releases (CloudPirates ships 9.1.0) — pin `image.tag` to the
current patch of your line (≥ 9.1.5 on 9.1; pitfall 5b), never below 9.1.3
(SKILL.md wall, consequence 3).

## Values translation: Bitnami `redis` chart → groundhog2k `valkey`

Verified against groundhog2k valkey 2.3.x and Bitnami redis 19.x–23.x. Bitnami
redis charts above 23.x exist only on the published index, with no public
source: diff `helm show values` of the deployed version against this table
before translating.

| Bitnami redis | groundhog2k valkey | Trap |
|---|---|---|
| `auth.password` / `auth.existingSecret` (bare value under key `redis-password`) | **no auth block** — `valkeyConfig` (multiline conf string, rendered to a plaintext ConfigMap) or `extraSecretValkeyConfigs` (name of ONE Secret whose file contents are appended to valkey.conf) | the secret must contain **config-file fragments** (`requirepass <pw>`, `masterauth <pw>`), not a bare password. Reshape the secret; don't reuse |
| (sentinel auth implied by `auth.sentinel: true`) | `sentinelConfig` / `extraSecretSentinelConfigs` with `sentinel auth-pass <group> <pw>` (+ `sentinel sentinel-user/-pass` if sentinels themselves require auth) | the chart's init script greps **exactly** `masteruser`/`masterauth` from valkey.conf and `sentinel sentinel-user`/`sentinel sentinel-pass` from sentinel.conf to authenticate its own CLI calls — express auth in precisely those directives |
| `sentinel.enabled: true` | `haMode.enabled: true` | both = init + server + sentinel containers per pod, StatefulSet |
| `sentinel.masterSet` (default `mymaster`) | `haMode.masterGroupName` (default **`valkeyha`**) | client-visible! Set `masterGroupName: mymaster` to keep every client config unchanged, or plan a coordinated client update |
| `sentinel.downAfterMilliseconds` (default 60000) | default **30000** | halved default — align intentionally |
| `sentinel.failoverTimeout: 180000` | `180000` | same |
| `sentinel.quorum: 2` / `replica.replicaCount: 3` | `haMode.quorum: 2` / `haMode.replicas: 3` | same |
| — | `haMode.failoverWait` (**seconds**, default 35) | must exceed `downAfterMilliseconds` (**milliseconds**) — cross-unit comparison; raising downAfter to 60000 requires failoverWait > 60 |
| `master.persistence.enabled/size` | `storage.requestedSize` | **unset ⇒ emptyDir ⇒ data loss on pod delete.** Always set explicitly |
| `networkPolicy.enabled: true` (default on) | `networkPolicy: {}` — renders **nothing** by default | author ingress/egress rules manually or knowingly drop the policy |
| `metrics.enabled` + `metrics.serviceMonitor.enabled: false` | `metrics.enabled: false`, but once on, **`metrics.serviceMonitor.enabled` defaults true** | inverted default — fails install on clusters without prometheus-operator CRDs |
| runAsUser/fsGroup **1001** | **999** | do not reuse Bitnami PVCs (ownership + different on-disk layout; physical reuse is moot for 7.4+ sources anyway — side-by-side instead) |

## Behavioral differences that break clients

- **HA main service `<fullname>` exposes ONLY the sentinel port 26379** —
  no 6379 (Bitnami's sentinel-mode service exposes both `tcp-redis` and
  `tcp-sentinel`). Any client that lazily used the main service's 6379
  breaks; clients must perform real Sentinel discovery
  (`SENTINEL get-master-addr-by-name <group>`) and connect to the announced
  address. The `<fullname>-headless` service carries both ports.
- **Port names** differ: `valkey`/`sentinel` vs Bitnami's
  `tcp-redis`/`tcp-sentinel` — audit NetworkPolicies, ServiceMonitors, and
  probes that reference named ports.
- `haMode.useDnsNames: false` (default) announces **pod IPs**; `true`
  announces `<pod>.<fullname>-headless.<ns>.svc...` with
  `SENTINEL resolve-hostnames yes`. A DNS-resolution-during-failover fix
  landed in chart 2.2.2 — don't run older chart versions in HA.
- No equivalents exist for Bitnami's graceful failover-on-shutdown prestop
  choreography (`redisShutdownWaitFailover`), `auth.acl.*`,
  volumePermissions/sysctl init containers. If any of these carried real
  weight in the old deployment, plan replacements explicitly.

## Prometheus exporter continuity

`oliver006/redis_exporter` is the de-facto Valkey exporter (README now
titled "Prometheus Valkey & Redis Metrics Exporter"; supports Valkey 7–9).
Published on `docker.io/oliver006/redis_exporter`, **`ghcr.io/oliver006/redis_exporter`**,
and **`quay.io/oliver006/redis_exporter`** — pick ghcr/quay to dodge Docker
Hub rate limits; any of the three works as a mirror source. Bitnami's
`redis-exporter` image was just a repackage of it and is dead-ended.

groundhog2k wiring: `metrics.enabled: true` adds the exporter as a per-pod
sidecar + `<fullname>-metrics` service (port 9121) + ServiceMonitor.
Exporter auth is NOT derived from valkeyConfig — pass `REDIS_PASSWORD`
(and `REDIS_USER` if ACLs) via `metrics.exporter.env` or
`metrics.exporter.extraExporterEnvSecrets`. The chart pins its own exporter
tag independent of chart version — set `metrics.exporter.image.*`
explicitly in air-gapped installs so the mirror list stays deterministic.

Dashboards/alerts keyed on exporter metric names carry over unchanged (same
exporter); alerts keyed on `redis_version` labels will report 7.2.4 forever
— key on `valkey_version` or the exporter's build info instead where the
distinction matters.
