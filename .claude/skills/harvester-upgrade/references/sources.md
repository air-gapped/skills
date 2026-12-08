# Sources (primary / high-credibility)

Freshened: 2026-12-07 — every row probed. v1.9.1 is GA (2026-11-10) and fixes both v1.9.0 upgrade blockers, so the ladder's 1.9 rung targets 1.9.1; v1.8.3-rc1 (2026-11-12) and v1.10.0-rc4 (2026-11-28) are pre-releases.

Grounded 2026-06-01; release/edition rows re-grounded **2026-07-21**. The ladder/pairing/ordering *mechanics* are durable methodology; the volatile leaf
numbers — latest patch per minor, GA dates, "fixed in vX" claims, Node-Driver ranges — must be re-grounded via
`gh` at use time (House Rule #2). Distilled from a deep-research pass (see Provenance).

## Freshness ledger

Per-source verification dates (run `freshen harvester-upgrade` to re-probe and re-stamp).

| Source | Last verified | Note |
|---|---|---|
| Harvester docs `upgrade/index.md` (lifecycle, paths, component table) | 2026-12-07 — status re-probed (unversioned `upgrade/index` and `upgrade/automatic` 404; `latest/`, `v1.9/`, `v1.10/` 200). Content re-read: path table and component table unchanged (SL Micro 5.5 / 5.5 / 6.1 / 6.2 / 6.2), free space still "30 GiB", certs 7 days, `shutdownVMOnMigrationFailure` (v1.9.1+, default `false`) documented. Patch pages `upgrade/v1-{6,7,8,9}-x-to-v1-{6,7,8,9}-y` exist (the 1.8 and 1.9 ones carry the v1.8.3 / v1.9.1 behaviour change). Earlier note (2026-10-27): **docs are versioned: every unversioned `docs.harvesterhci.io/<slug>` 404s to curl; use `/latest/<slug>` or `/v1.9/<slug>` (Latest), `/v1.10/` (Dev)**. Section pages need the `index` slug (`/v1.9/upgrade/index`, `vm/index`, `advanced/index`, `networking/index` — bare dir 404s); `host/` and `host/index` both 200. The 2026-09-15 merges stand (`upgrade/automatic`, `vm/create-vm`, `host/host`, `networking/clusternetwork`, `advanced/settings` 404); `upgrade/automatic.md` is still the source file (`id: index`). New: `upgrade/v1-8-x-to-v1-9-x`. | no-skip ladder + per-minor stack + Rancher-first |
| Harvester docs `upgrade/{v1-5-x-to-v1-6-x,v1-6-x-to-v1-7-x,v1-7-x-to-v1-8-x,v1-8-x-to-v1-9-x}.md` | 2026-12-07 — re-read 1.5→1.6 (new items: secondary pod-VLAN trunk requirement, no-default-StorageClass cleanup stall, Xeon CPU-feature flag), 1.6→1.7 (pre-upgrade check of direct KubeVirt migration edits), 1.7→1.8 (SUC plan stall, CDI importer limit on 1.7.0/1.7.1), 1.8→1.9 (CPU topology known issue scoped to 1.9.0, CDI importer, `pendingOSImage` #11543 still listed) and the four patch pages (1.7.y: `upgrade-repo` volume stuck Attaching, #9597) | per-hop breaking changes — volatile fix versions |
| Harvester docs `upgrade/troubleshooting.md` + `advanced/addons/upgrade-manager.md` | 2026-12-07 — Phase-4 "DO NOT restart", five phases, upgrade-manager experimental / no air-gap / not alongside the built-in path all re-read | 5-phase flow, Phase-4 "do not restart", experimental/no-air-gap manager |
| Harvester docs `rancher/{virtualization-management,harvester-ui-extension}.md` + `airgap.md` | 2026-12-07 — `airgap.md` (v1.9 docs) still maps 1.7.x → 4.32.0 and 1.8.x → 4.30.0 and has no 1.9 row; `harvester-ui-extension.md` matrix stops at 1.8.x (2.14.0+). `rancher/ui-plugin-charts`: `charts/harvester/1.9.1` first appears in catalog release 4.58.0 (2026-11-18; chart annotation Rancher ≥ 2.15.0), 4.57.0 holds only up to 1.9.0, 4.45.0 (2026-09-16) = 1.9.0; the SUSE per-line page still lists only 1.9.0 → 4.45.0. 4.34.0 still holds 1.7.0–1.7.3 and 1.8.0–1.8.2. Earlier (2026-10-27): `airgap.md` image map moved upstream: 1.8.x → 4.30.0 (bae9b9e08c, 2026-07-06), 1.7.x → 4.32.0 (9db0105a09, 2026-07-16); the 1.9.x rows (Rancher 2.15.0+, image 4.45.0) exist only in the v1.10 dev docs (07866ddfb3). The SUSE per-line matrix is ahead of both: 4.34.0 carries ext 1.7.0–1.7.3 and 1.8.0–1.8.2 (4.32.0 = 1.7.0–1.7.2, 4.30.0 = 1.8.0–1.8.1) — the skill follows the matrix | 3-step order, UI-ext support matrix, ui-plugin-catalog image map |
| Harvester docs `rancher/{cloud-provider,csi-driver}.md` + `vm/{live-migration,create-vm,backup-restore}.md` | 2026-12-07 — `cloud-provider.md`: cloud-config generation via `POST` / `GET` on `/v1/harvester/kubeconfig` ("available as of v1.9.0"; bash script "will be deprecated"), new default cloud-config path on newer RKE2 with chart value `cloudConfigPath`; `csi-driver.md` still uses `generate_addon_csi.sh`, driver table up to 0.1.28; macvlan note unchanged | CCM/CSI standalone install, migratability, backup primitives |
| Harvester source `pkg/controller/master/upgrade/*` | 2026-12-07 @ v1.5.2/v1.6.1/v1.7.0/v1.9.1 — `rke2DrainNodes` block present, no `disableEviction` (lines 742-749 @ v1.8.2, 768-775 @ v1.9.1); `sendRestoreVMJob` present; `nodeUpgradeOption`/`pauseNodes` absent from `settings_helper.go` @ v1.6.1, present @ v1.7.0; `ShutdownVMOnMigrationFailure` present @ v1.9.1 (`upgrade_node.sh` honours `HARVESTER_SHUTDOWN_VM_ON_MIGRATION_FAILURE`); detector still `--shutdown --upgrade` for non-migratable VMs; webhook `checkNonLiveMigratableVMs` (unconditional @ v1.5.2, only when `restoreVM` is false from 1.6) and `checkStaleHotplugVolumes` (@ v1.8.2+); `AnnotationNodeUpgradePauseMap` in `util/constants.go` | node order delegated, serial interlock, restoreVM, pause-map |
| `gh release list/api -R harvester/harvester` + `curl -I releases.rancher.com/harvester/<tag>/…iso` + v1.9.0 / v1.9.1 / v1.8.2 / v1.7.3 release notes + docs `upgrade/v1-8-x-to-v1-9-x` | 2026-12-07 | Latest GA per line: **v1.9.1** (2026-11-10, `isLatest`), **v1.8.2** (2026-08-06), **v1.7.3** (2026-08-07), v1.6.1 (2025-10-16). Pre-releases: `v1.8.3-rc1` (2026-11-12; carries the failed-migration-blocks-upgrade change, KubeVirt v1.7.4, RKE2 v1.35.10), `v1.10.0-rc4` (2026-11-28), `prime-v1.9.1` (2026-11-19, `prerelease=false` build tag beside `v1.9.1`; `prime-v…` tags are not ladder targets). ISOs for v1.9.1 / v1.9.0 / v1.8.2 / v1.7.3 / v1.6.1 → HTTP 200 (patches stay community). v1.9.0 notes keep the "not recommended" warning; v1.9.1 notes drop it, list #11356 / #11615 / #11517 fixed (both closed COMPLETED 2026-11-04 / 2026-11-02 with QA runs of 1.8.2 → 1.9.1-rc5: fix is the KubeVirt virt-operator build `1.8.4-11.14`, plus an upgrade-helpers pre-check PR), and carry one known issue, #11741 (node promotion never completes after import into an external Rancher; open, milestone v1.10.0). 1.9.1 stack: RKE2 v1.36.6, KubeVirt v1.8.4, Longhorn v1.12.2, CDI v1.65.0, SL Micro 6.2, embedded Rancher v2.15.3; 1.9.0 had RKE2 v1.36.3 / Longhorn v1.12.1 / Rancher v2.15.0. #11543 (stuck Images preloaded) open, milestone v1.11.0, still listed in the 1.8→1.9 docs. v1.8.2 notes: IMPORTANT block on the 1.7→1.8 OS-image corruption (#10687, open); virt-handler console-socket CVE fixed in 1.8.2 (SUSE page: 1.8.1 not published to the upgrade responder). `releases/latest` = v1.9.1 today; it was v1.7.3 from 2026-08-07 until v1.9.0 shipped. |
| Security advisories — `gh api repos/harvester/harvester/security-advisories` | 2026-12-07 — four published; two new since 2026-10-27, both published 2026-11-18: GHSA-8p3v-4qq4-6rgf (CVE-2026-109910, high, VM action API read-level authz; `>=1.9.0, <=1.9.0` → 1.9.1) and GHSA-p8xv-g9x4-cfxj (CVE-2026-94289, high, image-clone webhook authz; `>=1.9.0, <1.9.1` → 1.9.1). GHSA-pgh9-mpwc-8jjf (CVE-2025-71261) unchanged: repo entry `< 1.8` patched **1.8.0** plus `<= 1.7.1`/`<= 1.6.1`/`<= 1.5.2` with no patch; workaround restrict `cluster-registration-url`. GHSA-6g8q-hp2j-gvwv (CVE-2025-62877, harvester-installer, critical): no patched version. | patch floors on the ladder |
| SUSE per-line support matrix `suse.com/suse-harvester/support-matrix/all-supported-versions/harvester-v1-{6,7,8,9}-x/` | 2026-12-07 (bare fetch, HTTP 200) — Node Driver RKE2: 1.6 = 1.31–1.33, 1.7 = 1.32–1.34, 1.8 = 1.33–1.35 (≤1.35.3 known issue #10188), 1.9 = 1.34–1.36; CCM/CSI: 1.6 v0.2.10 / v0.1.24, 1.7 v0.2.11 / v0.1.25, 1.8 v0.2.11 / ≥ v0.1.28 (RKE2 ≥ 1.33.11 / 1.34.7 / 1.35.4), 1.9 v0.2.15 / ≥ v0.1.31 (RKE2 ≥ 1.34.11 / 1.35.8 / 1.36.4); UI-ext → ui-plugin-catalog: 1.7.0–1.7.3 and 1.8.0–1.8.2 → 4.34.0, 1.9.0 → 4.45.0 (Rancher 2.15.0+; 1.9.1 not listed yet). The 1.8 page says v1.8.1 is not published to the upgrade responder because of CVE-2026-7374, addressed in v1.8.2. `compat/harvester.md` (sifted 2026-12-07) agrees on all ranges. | guest Node-Driver ranges, ui-plugin-catalog image map |
| harvester/upgrade-helpers `pre-check/v1.x/check.sh` + `pkg/webhook/resources/upgrade/validator.go` @ v1.9.1 | 2026-12-07 — webhook: `defaultNewImageSize` 13 GiB, `defaultImageGCHighThresholdPercent` 85, `defaultMinCertsExpirationInDay` 7; no 30 GiB check in source (docs figure only). check.sh (main, 2026-11-13): `-t <target>` flag (skips `check_vmi_cpu_topology` unless target is v1.9.0 or unset; #61); projected-usage 85% test, cert warning at 10 days; checks run for every source: certs, free space, bundles, nodes, CAPI state + `check_cluster_pause` (new, 2026-06), machines, volumes, attached volumes, images, `check_image_volume_size` (new, 2026-09), VM live-migration, error pods, kubeconfig secret, backup target, `check_storage_network_ip_availability` + `check_rwx_network_ip_availability` (new, 2026-07); version-gated: `check_network_config` (source 1.6), `check_cos_state_partition_size` (source 1.7, 15 GB), `check_vmi_cpu_topology` (source 1.8) | the enforced pre-flight gate thresholds |
| KubeVirt live-migration (user-guide + `types.go`/`virt-config.go` v1.4.0) + harvester#9144/#10482/#10698/#4375 | 2026-12-07 (user-guide HTTP 200; `virt-config.go` @ v1.4.0: `BandwidthPerMigrationDefault` 0Mi, auto-converge false, progress / completion 150; harvester#9144 closed duplicate, #4375 closed not planned, #10482 now a doc-only issue and open, #10698 open; kubevirt#3504 closed 2020, kubevirt#15373 closed 2026-03-20) | busy-etcd non-convergence; real v1.4 migration defaults; bandwidth-0 self-throttle; no-circuit-breaker |
| Harvester upgrade drain + gating (`upgrade_controller.go`, `job_controller.go`, `virtualmachineinstance.go`, `upgrade_node.sh` @ v1.5.0/1.6.0/1.7.0) | 2026-12-07 (see the `pkg/controller/master/upgrade/*` row for the symbols re-read) | drain is eviction-based + honors PDBs; detector force-stops NodeSelector-pinned VMs pre-eviction; `restoreVM` is 1.6+ (auto-restart job, not a gate); pause-map is 1.7.0+; no guest-etcd gate; PDB+VMI-readinessProbe native gate |
| `compat/harvester.md` + `compat/rancher.md` (k8s-components-checker) | 2026-12-07 — `compat/harvester.md` records v1.9.1 GA 2026-11-10 and `v1.8.3-rc1` (agrees with `gh`); `compat/rancher.md` records v2.16.0 GA 2026-11-30, 2.15 community ceiling v2.15.3 (v2.15.4, 2026-11-25, has an empty release body) and the 2.15 window 1.34–1.36 (rancher/rancher#54303 adds 1.36, #55306 removes 1.33, both milestone v2.15.0, closed) | pairing, Node-Driver ranges, Rancher mgmt-k8s windows (**the edition caveat that used to sit here is retired** — `compat/harvester.md` has since corrected its own edition claim and now agrees with this skill; historical note: it previously said the edition claim there is wrong — §Editions) |

## The ladder, editions, lifecycle
- Harvester docs `upgrade/index.md` — lifecycle (4-month minor / 2-month patch cadence), the supported
  upgrade-paths table (1.5.x→1.6.x→1.7.x→1.8.x, no skip), the per-minor component table, the k8s version-skew
  note, "Harvester does not support downgrades", free-space/cert gates, VM-handling + restoreVM, customize/pause
  node upgrade (v1.7.0+), air-gapped `version.yaml` registration.
- `gh release list/api -R harvester/harvester` (tag enumeration, GA dates, prerelease flags) +
  `curl -I releases.rancher.com/harvester/<tag>/harvester-<tag>-amd64.iso` (public patch ISOs, HTTP 200) +
  local `release-notes/v1.5.0–v1.8.0.md` — the edition correction (patches are community; "Prime" = paid
  support on the same bits; the lone Community↔Prime cross-upgrade bug v1.5.0).

## External Rancher coupling
- Harvester docs `rancher/virtualization-management.md` (the Rancher→UI-ext→Harvester upgrade order),
  `rancher/harvester-ui-extension.md` (the UI-ext↔Harvester↔Rancher support matrix), `airgap.md` (air-gapped
  ui-plugin-catalog image map + secret in `cattle-ui-plugin-system`).
- Companion: `rancher-upgrade` skill (the external Rancher's own 2.11→2.14 chain — KDM, cert-manager/Helm
  floors, CAPI→Turtles, the 2.14 one-way boundary) and `k8s-components-checker/references/compat/rancher.md`
  (mgmt-cluster k8s windows per Rancher minor).

## Controlled flow / upgrade controller
- Harvester source `pkg/controller/master/upgrade/{upgrade_controller,secret_controller,job_controller,
  node_controller,common}.go` (node order delegated to RKE2 with concurrency=1; one-at-a-time interlock;
  per-node state machine; pause-map annotation; `upgrade_controller.go` `*DrainOptions` block (`rke2DrainNodes = true`; lines 619-624 @ v1.5.2, 580-585 @ v1.6.1, 742-749 @ v1.8.2/v1.9.0, 768-775 @ v1.9.1 — find by symbol) = drain `Enabled/Force/
  IgnoreDaemonSets/DeleteEmptyDirData`, **no `disableEviction` → eviction-based, PDBs honored**;
  `job_controller.go sendRestoreVMJob`+`util.IsRestoreVM` = `restoreVM` is a post-host restart job, **not** a
  gate), `pkg/util/virtualmachineinstance/virtualmachineinstance.go GetAllNonLiveMigratableVMINames` (NodeSelector
  / HostDevices / node-affinity / CD-ROM → force-stopped pre-eviction, bypassing PDB),
  `pkg/upgradehelper/vmlivemigratedetector/detector.go` (only stops non-migratable; leaves migratable for the
  drain), `package/upgrade/upgrade_node.sh` (`command_pre_drain`→`wait_longhorn_engines`+`wait_vms_out_or_shutdown`;
  `--upgrade`/`restoreVM` absent on v1.5, present v1.6+; `wait_evacuation_pdb_gone`; no guest/etcd reference at all),
  `pkg/settings/settings_helper.go` (UpgradeConfig / nodeUpgradeOption — pause-map present v1.7.0+ only, 0 in
  v1.5/v1.6), `pkg/webhook/resources/upgrade/{mutator,validator}.go` (manual-mode→pause-map; degraded-volume gate).
- KubeVirt VMI `readinessProbe` (sets virt-launcher pod readiness via readiness gate → counted by PodDisruptionBudget);
  KubeVirt eviction / `kubevirt.io/drain` taint evacuation + per-VMI evacuation PDBs.
- Harvester docs `upgrade/troubleshooting.md` (5-phase flow + Phase-4 "do not restart"),
  `advanced/addons/upgrade-manager.md` (experimental, air-gap-unsupported, mutually exclusive).

## Guest RKE2 survivability
- Harvester docs `rancher/cloud-provider.md`, `rancher/csi-driver.md` (standalone CCM/CSI install + cloud-config
  token via `generate_addon.sh` / `generate_addon_csi.sh`; macvlan requirement; Node-Driver ranges),
  `vm/live-migration.md` (migratability rules, timeouts), `vm/index.md` (VM Scheduling / anti-affinity, VLAN
  auto-affinity), `vm/backup-restore.md` (VM Backup vs Snapshot; virt-freezer fsfreeze), `host/ (bare path)`
  (maintenance-mode strategy), `advanced/addons/virtual-machine-auto-balance.md`.
- harvester-csi-driver repo (`README`, `deploy/generate_addon_csi.sh`, `deploy/manifests/deployment.yaml`);
  cloud-provider-harvester `deploy/generate_addon.sh`; harvester/upgrade-helpers `pre-check/v1.x/check.sh`.

### Live migration of busy etcd / control-plane VMs (the §5 correction)
- KubeVirt user-guide Live Migration (kubevirt.io/user-guide/compute/live_migration/) + Migration Policies +
  Node maintenance/eviction; KubeVirt `staging/.../v1/types.go` + `pkg/virt-config/virt-config.go` @ v1.4.0 (real
  defaults: auto-converge off, post-copy off, `bandwidthPerMigration: 0`, completion/progress timeout 150;
  evictionStrategy semantics).
- kubevirt#3504 (busy-VM dirty-rate non-convergence, canonical repro), kubevirt#15924 (post-copy crashes VM, no — shows closed 2026-07-19, but kubevirt-bot rotted it closed with no fix, so the constraint stands;
  recovery — OPEN), kubevirt#15373 (1.6.0 upgrade left RKE2 control-plane VMs double-running/corrupt).
- Harvester: chart `deploy/charts/harvester/dependency_charts/kubevirt/values.yaml` (migrations block commented out in v1.5/v1.6; the root-level `dependency_charts/…` path cited before 2026-08-18 never existed),
  `pkg/settings/settings.go` + `pkg/controller/master/setting/kubevirt_migration.go` (the `kubevirt-migration`
  Setting, 1.7.0+ only, reconciles/overwrites direct CR edits), `package/upgrade/upgrade_node.sh`
  (`wait_vms_out_or_shutdown` — infinite wait on 1.5.x), `docs/advanced/{vm-migration-network,settings}.md`,
  `docs/networking/index.md` (mgmt bond active-backup), `docs/host/ (bare path)` (`maintain-mode-strategy`).
- harvester#9144 (real v1.5.x migration-config support-bundle dump), #10482 (bandwidth-0 self-throttle analysis),
  #4375 (auto-converge motivation), #5756/#8731/#10349 (pre-drain stuck "Waiting for VM live-migration"),
  #10698 (evacuation loop has no retry limit — maintainer-confirmed 2026-06-01), #10425 (**FIXED** — closed COMPLETED 2026-07-20 by `albinsun`, QA signed off against v1.9.0-rc2 via harvester-ui-extension PR #863. **The trailing "concurrent live migration — open" clause was removed 2026-09-15: it contradicted the same row's own FIXED verdict, and no second open issue exists — a search for "concurrent live migration" returns exactly one hit, #10425 itself.** Historically the row also said; concurrent live
  migration — open). OpenShift Virtualization "Live migration" docs + etcd.io tuning/maintenance (quorum,
  heartbeat/election, defrag).

## Landmines / pre-flight / rollback
- Harvester docs `upgrade/{automatic,troubleshooting,v1-5-x-to-v1-6-x,v1-6-x-to-v1-7-x,v1-7-x-to-v1-8-x}.md` +
  `release-notes/v1.5.0–v1.8.0.md` (per-hop known issues), `upgrade-helpers/pre-check/v1.x/check.sh` (enforced
  gates), `vm/backup-restore.md` (DR primitives).
- GitHub issues (re-check status via `gh`; states 2026-12-07: #11356 / #11615 closed fixed in 1.9.1, #11741 / #11543 / #10687 / #10447 / #10513 / #8949 / #8950 open, #10099 closed not planned, #9597 / #9880 / #12036 cited by the patch-hop rows): #10099, #10188, #10425, #10447, #10471, #10513, #10532 (fixed by PR #10543, backported to v1.8.1 via #10537 — QA verified v1.7.1 → v1.8.1-dev), #2316,
  #2323, #6418, #6849, #7366, #7650, #8949, #8950, #9033, #9260, #9367, #9644, #9738, #9815, #9845, #10349.

## Full research provenance
- Distilled from a 2026-06-01 multi-agent deep-research pass (6 parallel agents + a verification recurse that
  pinned the edition correction and the controlled-flow source-level facts). The report itself is not shipped
  (autoresearch `results/` is untracked); every claim it fed is cited to a primary source in the rows above.
