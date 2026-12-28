---
name: rook-ceph-best-practices
description: |-
  Operate, configure and upgrade Rook-managed Ceph on Kubernetes (CephCluster CR, rook-ceph, rook-ceph-cluster and ceph-csi-drivers charts, ceph-csi-operator): the Rook, Ceph and key-rotation upgrade order and its gates, the CVE-2025-30156 fix (AES256K CephX keys, daemon key rotation, AUTH_INSECURE_* health codes), CSI moving to ceph-csi-operator, the rook mgr module before Tentacle, and Helm monitoring RBAC.
when_to_use: |-
  Use for upgrading Rook or Ceph under Rook, `cephVersion.image`, cephx key rotation, HEALTH_ERR after a point release, CSI ctrlplugin 0/2 after an upgrade, toolbox `handle_auth_bad_method`, mgr crash-looping on Tentacle, PVC mounts failing after key rotation, or ServiceMonitor forbidden. PG states, slow ops and OSD OOM are `ceph-troubleshooting`; sizing and networks `ceph-performance`; RGW and S3 `ceph-s3`.
---

# rook-ceph-best-practices

Facts cover Rook through v1.21.5 and Ceph through 19.2.8 / 20.2.6 / 21.2.2.
Everything here is version-gated: re-check `references/sources.md` before
relying on it for a newer release.

## Version gates

| Rook | Kubernetes | Ceph supported | Notes |
|---|---|---|---|
| v1.18.x | 1.29–1.34 | Reef 18.2, Squid 19.2 | Last line that runs Reef. ceph-csi-operator becomes the default CSI config path. Key rotation experimental. |
| v1.19.x | 1.30–1.35 | Squid 19.2.0+, Tentacle | **Reef dropped** (min Ceph 19.2.0). AES256K from **v1.19.9**; CVE floor **v1.19.10**. v1.19.11 ships ceph-csi 3.16.3 (AES256K backport). |
| v1.20.x | 1.31–1.37 | Squid 19.2.0+, Tentacle 20.2.1+; Umbrella only with `allowUnsupported: true` | **Rook no longer deploys CSI** — ceph-csi-operator + new `ceph-csi-drivers` chart required. AES256K from v1.20.5; CVE floor **v1.20.6**. v1.20.7 ships ceph-csi 3.17.1. |
| v1.21.x | 1.32–1.37 | Squid 19.2.0+, Tentacle 20.2.1+, Umbrella 21.2.0+ (no `allowUnsupported`; 21.2.1+ needs Rook **v1.21.5**) | **msgr2 required by default**: kernel clients need 5.11+, else set `network.connections.requireMsgr2: false` before the hop. Rook pins no CSI images. |

**Security floor: v1.21.5.** v1.20.x has no release with the two high-severity fixes of 2026-12-18 (ceph-volume log on the node holds OSD cephx keys and is world-readable: rotate the OSD keys after the hop; bucket notification controllers act on another claim's bucket). Five earlier high-severity advisories (cephx keys leaked in OSD prepare logs, the OSD status ConfigMap and world-readable keyrings on the node; a crash-collector key with full mgr command rights; forged OSD prepare ConfigMaps that run commands in privileged OSD pods; `requireMsgr2` leaving the msgr v1 port open on dual-stack) are fixed in v1.21.4 and v1.20.11. v1.19.x and older get no fix: go through v1.20 to v1.21.5+.

Ceph lines: Reef 18.2.x is EOL (last 18.2.8, 2026-03-20). Squid 19.2.x
latest 19.2.8, estimated EOL **2026-12-02** (passed) — plan the Tentacle
or Umbrella hop. Tentacle 20.2.x latest 20.2.6. Umbrella latest 21.2.2; 21.2.0 (2026-10-28)
was the first stable one; `v21.1.z` are release candidates. Umbrella
images are Rocky Linux 10 and need an x86-64-v3 CPU; older hosts cannot run
the daemons. Ceph tests rolling upgrades only from the last two stable
releases, so Umbrella is entered from Squid or Tentacle, never Reef. Existing
pools may autoscale to more PGs after the hop (`mon_target_pg_per_osd` 100 →
200). Go to 21.2.1 or newer, not 21.2.0: its mgr leaks memory. A cluster already on
21.2.0 that cannot move yet: `ceph config set mgr mgr_map_cache_enabled false`;
under Rook set it in the toolbox, or `spec.cephConfig.mgr.mgr_map_cache_enabled: "false"`
in the CephCluster, then `ceph mgr fail`. Do not run **20.2.0** (data corruption with CSI read affinity,
rook#16839) or **18.2.5/18.2.6**
(BlueStore corruption regression, fixed 18.2.7). `x.2.z` is a stable
release; a `v19.3.0`-style tag is a development tag, never deploy it.

## Upgrade order — never reorder

1. **Rook operator** (Helm `rook-ceph` chart; CRDs ship as chart templates
   when `crds.enabled`, so `helm upgrade` applies them).
2. **Ceph image** (`CephCluster.spec.cephVersion.image`).
3. **CephX key rotation** (can ride on step 2's restart — same patch).
4. **Toolbox.** The `rook-ceph-cluster` chart toolbox follows `cephImage`
   unless `toolbox.image` / `repository` / `tag` is set. Rook never touches a
   manifest toolbox: re-apply `deploy/examples/toolbox.yaml` from the new tag.

A Rook minor hop must start from a supported patch: v1.19 → v1.20 requires
**v1.19.5+** first; v1.20 → v1.21 accepts any v1.20 patch (checklist in
`references/upgrade-path.md`). Clusters below v1.18 heading for the CVE fix take the
path in `references/upgrade-path.md` — do not jump straight to Ceph 19.2.6.

### Gates between hops

| When | Check | Pass |
|---|---|---|
| Before any hop | `ceph status`, CephCluster `.status.phase` | HEALTH_OK, phase Ready, all PGs active+clean, all mons in quorum |
| Operator hop done | `kubectl -n <ns> get deploy -l rook_cluster=<ns> -o jsonpath='{range .items[*]}{.metadata.labels.rook-version}{"\n"}{end}' \| sort \| uniq -c` | one line |
| Ceph hop done | `ceph versions` | `overall` has one line whose count = total daemons |
| Rotation done | CephCluster `.status.cephx.<type>.keyGeneration` for admin, mon, mgr, osd, crashCollector, cephExporter; also CephFilesystem / CephObjectStore `.status.cephx.daemon` | every entry at the target generation |

`ceph versions` does not change during an operator-only hop — use the
`rook-version` label. Watch progress with the `ceph-version` label, not the
toolbox (the toolbox loses auth mid-rotation).

**HEALTH_ERR semantics.** The operator checks health *when an update is
requested* and refuses to start from HEALTH_ERR. HEALTH_ERR raised *during*
a started rolling upgrade by the new AUTH_INSECURE_* codes did not stop it
(observed on v1.19.11). A reconcile restart in that window (operator restart,
CephCluster edit, reconcile error) re-runs the check: below Rook v1.20.11 / v1.21.3 it
refuses with `ceph status … is not healthy, refusing to upgrade` and the
upgrade deadlocks, because only finishing the upgrade clears
`AUTH_INSECURE_SERVICE_KEY_TYPE` / `AUTH_INSECURE_SERVICE_TICKETS`. v1.20.11 and
v1.21.3 and newer ignore those errors in that check; v1.20.10 and older do not. On older Rook,
leave the operator and CR alone mid-upgrade; a cluster already stuck resumes
after the operator image moves to v1.20.11 / v1.21.3 or newer. Do not pre-emptively set `skipUpgradeChecks: true`;
in rook#18240 forcing past HEALTH_ERR mid-rotation preceded a full OSD
outage.

### Pin images by digest

Use full build tags plus digest: `quay.io/ceph/ceph:v19.2.8-20261219@sha256:…`.
A floating tag (`:v20`) with `imagePullPolicy: IfNotPresent` keeps running
a stale cached image — root cause of the toolbox `Malformed input` keyring
error in rook#18240. The CVE quick-fix patch in Rook docs up to v1.19.11 /
v1.20.7 shows `quay.io/ceph/ceph:v1.20.4-20260818` — a typo for
`v20.2.4-20260818` (fixed in v1.19.12 / v1.20.8); do not copy it.

## CVE-2025-30156 and AES256K — the short path

Unaided models get this wrong in three ways, so do not repeat them:
`AUTH_INSECURE_*_KEY_TYPE` / `AUTH_INSECURE_SERVICE_TICKETS` are new in
19.2.6 / 20.2.4 and are **not** the 2021 `AUTH_INSECURE_GLOBAL_ID_RECLAIM*`
codes (CVE-2021-20288) — `auth_allow_insecure_global_id_reclaim` does
nothing here; `aes256k` **is** a real CephX key type; and
`spec.security.cephx.allowedCiphers` / `keyType` **are** real CephCluster
fields (Rook ≥ v1.19.9 / v1.20.5).

The image bump alone does **not** fix the CVE. The fix is Ceph ≥ 19.2.6 /
20.2.4 **plus** rotating the core daemon keys (mon, mgr, osd, mds) to
AES256K. Client kernels do not matter for this step: once daemon keys are
AES256K every client, including `aes` ones, receives AES256K service tickets.

Before the Ceph bump:

1. Check node kernels, never a note:
   `kubectl get nodes -o custom-columns=NODE:.metadata.name,KERNEL:.status.nodeInfo.kernelVersion`.
2. Pin CSI key type if any node is < 7.0 (FIPS: < 7.2) without a
   vendor-documented libceph AES256K backport (CentOS Stream 9/10 have one):
   `spec.security.cephx.csi.keyType: aes`. Each CSI role has one key for the
   whole cluster, so a single pre-7.0 node keeps every node on `aes`. With
   `keyRotationPolicy` unset this triggers no rotation; Rook only creates CSI
   keys that are missing.
3. Remove auth entities for OSDs that no longer exist — Rook only rotates
   live daemons, so a stale `osd.N` stays `aes` and is the one HEALTH_ERR
   left afterwards. Compare `ceph auth ls | grep ^osd.` with `ceph osd ls`;
   for each orphan: `ceph osd find N` (must be ENOENT) → `ceph auth get osd.N`
   (backup) → `ceph auth rm osd.N`.
4. Save a baseline: CephCluster YAML (`status.cephx`), `ceph auth ls`,
   `ceph osd tree`, pods, full operator log. Take `ceph auth ls` now — after
   the admin key rotates the toolbox cannot authenticate until it reloads
   the keyring (~60 s; manifest toolbox from v1.19.9 / v1.20.5, chart
   toolbox from v1.20.7) or, if older, is restarted.

Then apply image + rotation in one patch:

```yaml
spec:
  cephVersion:
    image: quay.io/ceph/ceph:v19.2.8-20261219   # or v20.2.6-20261219; pin the digest. Not 19.2.6 / 20.2.4: they break S3 clients
  security:
    cephx:
      daemon:
        keyRotationPolicy: KeyGeneration
        keyGeneration: 2          # any integer above current status
```

Expect, in order: HEALTH_ERR `AUTH_INSECURE_SERVICE_KEY_TYPE` +
`AUTH_INSECURE_SERVICE_TICKETS` as soon as the first daemons run the new
version; rotation admin → mon → mgr → OSDs one at a time → RGW/MDS/others;
OSD pods briefly 1/2 or Init (normal); the toolbox failing with
`handle_auth_bad_method … [errno 13] RADOS permission denied` (an older
toolbox needs a restart; a current one recovers by itself).
The two errors clear when the core daemons are rotated. Remaining warnings
are expected — see the health-code table in `references/cephx-aes256k.md`
and mute them with `spec.healthCheck.muteHealthWarning.<CODE>.policy: mute`
(Rook ≥ v1.19.10).

**If rotation stalls** (a daemon type stuck at the old generation, OSDs
losing auth): per the maintainer in rook#18240 — apply no workarounds,
restart no pods in the Rook namespace, collect the operator log immediately.
`allowedCiphers` edits did not help that case.

**Never** set `allowedCiphers: [aes256k]` until
`ceph auth dump-keys --format=json-pretty` shows no `aes` key anywhere, and
never while any node kernel is < 7.0 with CSI keys that could rotate.
Recovery and the CSI key migration procedure: `references/cephx-aes256k.md`.

`status.cephx.osd` shows `keyGeneration` but not `keyType`; `ceph health
detail` / `ceph auth dump-keys` are the authority on key type.

## Rook v1.20: CSI moves to ceph-csi-operator

Rook v1.20 removed every CSI setting from `rook-ceph-operator-config` and
from the `rook-ceph` chart. Helm install/upgrade order becomes:
**`rook-ceph` → `ceph-csi-drivers` (new, required) → `rook-ceph-cluster`**.
Skipping `ceph-csi-drivers` leaves the CSI ServiceAccounts/RBAC missing:
ctrlplugin Deployments sit at 0/2 and every attach/detach in the cluster
fails (rook#17644). Migrate custom CSI settings to ceph-csi-operator
`OperatorConfig` / `Driver` CRs by hand before the hop.

Install `ceph-csi-drivers` with Rook's values file
(`deploy/charts/ceph-csi-drivers/values.yaml` at the Rook tag). The chart's
own defaults lack the Rook-prefixed driver names and
`operatorConfig.driverSpecDefaults.imageSet.name:
rook-csi-operator-image-set-configmap`; without the image set
ceph-csi-operator runs its built-in cephcsi — 3.17.0 in the operator
versions Rook v1.20.x bundles, below the AES256K floor
(ceph-csi-operator#605). From v1.21 Rook leaves that configmap empty and
the bundled operator's default applies (cephcsi 3.18.1; 3.18.2 from v1.21.5). Verify the running
cephcsi image after the hop; AES256K needs cephcsi ≥ 3.17.1.

## Tentacle: disable the rook mgr module first

Rook docs (v1.20.6+) recommend, before upgrading to Tentacle:

```yaml
spec:
  mgr:
    modules:
    - name: rook
      enabled: false
```

On Tentacle the enabled module makes the mgr crash-loop in the prometheus
module (`NotImplementedError` from `node_proxy_fullreport`, rook#18124,
ceph tracker 79106), and a day of crash records then breaks `ceph crash ls`
(tracker 79357). Its verbose logging is also one of two causes of mgr
OOM kills after Rook v1.20.1 / Ceph 20.2.2 (rook#17786; the other, a
`remote()` refcount leak, is tracker 77724). Ceph 20.2.5 stops recording the
crash dumps and fixes the leak; Rook docs still recommend the disable. The only loss is some dashboard orchestrator pages; Rook
does not use the module. The chart default was flipped — check the live
CephCluster, not the chart.

## Monitoring with a Helm-installed operator

Needs the operator chart value `monitoring.enabled: true` (ServiceMonitor
RBAC) as well as `CephCluster.spec.monitoring.enabled`; without it the
operator loops on `servicemonitors.monitoring.coreos.com … is forbidden`
and never enables the mgr prometheus module. After the RBAC lands, restart
the operator — it did not create the ServiceMonitors until restarted.
`metricsDisabled: false` turns on both the mgr prometheus module and the
per-node `ceph-exporter`; the `rook-ceph-cluster` chart passes the
`monitoring.metricsDisabled` value through only from v1.20.11 / v1.21.3. The operator never creates PrometheusRules; ship
them separately.

## Other hazards worth checking before a hop

Per-release breaking changes (CRUSH rule deletion, MDS standby removal,
chart field splits, S3 credential purge) are in `references/upgrade-path.md`.

| Hazard | Source |
|---|---|
| OSDs with `encryptedDevice: true`: daemon key rotation can leave them in `Init:CrashLoopBackOff` with `Unable to retrieve dmcrypt secret` — ceph-volume's tmpfs remount discards the refreshed lockbox keyring; pod/operator restarts do not fix it (reporter fixed the lockbox LVM tag by hand). Open; rotate a single encrypted OSD's node first | rook#18282 |
| 19.2.6 → Tentacle below 20.2.4 drops AES256K (20.2.0–20.2.3 predate it): go 19.2.6 → 20.2.4+ only | ceph-users 2026-09-03 |
| After 19.2.6 → 20.2.4, re-check `auth_allowed_ciphers` in `ceph mon dump -f json` (a monmap value, not a config option): a cephadm upgrade reset `aes256k` to `aes, aes256k` | tracker 80295 |
| RGW SigV4 fix (19.2.6 / 20.2.4) breaks S3 clients sending unsigned headers (restic, PHP, minio-go: Mimir, Thanos, Loki). Go to 19.2.7 / 20.2.5 or later; details → `ceph-s3` | tracker 79674 |
| Squid→Tentacle below Rook v1.19.12 / v1.20.8: Rook rolls RGW before all OSDs are upgraded, breaking S3 multipart during the window — upgrade Rook first. MDS still rolls once the mons are done (v1.21.3) | rook#18367 |
| RGW multisite on 19.2.6: SigV4 rejects RGW's own forwarded requests (`403 AccessDenied`, e.g. bucket creation on a non-master zone); `rgw_sigv4_insecure` alone does not help. Upgrade Squid to 19.2.7 (fixed). A zone that must run 19.2.6 needs `rgw_sigv4_insecure: "true"` **and** `rgw_s3_client_max_sig_ver: "2"` in each store's `gateway.rgwConfig` **before** upgrading; revert to `"false"` / `"-1"` once every zone is fixed. Releases before 19.2.6 / 20.2.4 do not know `rgw_sigv4_insecure`: until the mons are upgraded Rook logs `failed to set keys [rgw_sigv4_insecure]`, so put it in the `rook-config-override` ConfigMap instead. Tentacle has the fix since 20.2.2, though Rook docs also list 20.2.4 | tracker 79698 → 74579; Rook ceph-object-multisite.md |
| Squid or Tentacle → Umbrella 21.2.0 or newer under Rook: upgrade Rook to **v1.21.5 or newer first**. Older Rook cannot parse the standby mgr list of Ceph 21.2.1+, reports the healthy cluster as HEALTH_ERR and stops all reconciles. Pin a full build tag (`v21.2.2-20261219`), check host CPUs for x86-64-v3 first, rotate daemon keys as for 19.2.6 / 20.2.4 | rook#19075; Ceph 21.2.x release notes |
| Mons of a fresh cluster never hold quorum when the container runtime passes an unbounded open-files limit into pods (`Max open files 2147483584`): every `ceph` CLI spawn hangs, the admin-socket probe times out, kubelet kills healthy mons. Cap the runtime's default nofile (e.g. 1048576). Not a kernel 7.0 regression | rook#18370 |
| 1500-OSD-scale 18.2.8 → 19.2.6 upgrade: mon slow ops climbing into tens of thousands on each mon restart; did not reproduce in staging | ceph-users 2026-09-14 |
| NFS-Ganesha per-export keys cannot be rotated (Ceph has no mechanism) | Rook cephx-key-rotation.md |

## References

- `references/cephx-aes256k.md` — key types, all six health codes, CSI key
  migration and revert, `allowedCiphers` recovery, CephClient / RBD-mirror /
  external-cluster keys. Read before any rotation beyond the daemon keys.
- `references/upgrade-path.md` — release-by-release breaking changes
  v1.16–v1.21 and the multi-hop CVE path from older Rook.
- `references/sources.md` — every source with its verification stamp.
- Sibling skills: `ceph-troubleshooting`, `ceph-performance`, `ceph-s3`.
