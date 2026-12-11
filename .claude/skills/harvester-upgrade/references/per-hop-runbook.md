# Per-hop runbook — breaking changes & manual steps

Each hop: **external Rancher → UI-extension → pre-flight → Harvester → verify guests**
(`external-rancher-coupling.md` + `landmines-and-rollback.md` § Pre-flight). Below is what is *specific* to each
minor jump. Ground exact patch numbers / fix versions via `gh` at run time (House Rule #2).

## Hop 1.5.x → 1.6.x

- **Rancher first → 2.12, UI-ext → 1.6.x.** No OS base bump (SLE Micro stays 5.5).
- **Mass live-migration storm:** KubeVirt 1.4→1.5 with the `LiveMigrate` workloadUpdateMethod migrates **all**
  running VMs at once. Set `workloadUpdateMethods: []` before, restore after (auto-handled only from 1.8.0).
  (v1-5-x-to-v1-6-x.md; harvester#10349)
- **Secondary VLAN interfaces stripped from `mgmt-br`/`mgmt-bo`** — 1.6.0 attaches only required VLANs;
  workloads (and CP VMs!) on a secondary VLAN on the mgmt network lose connectivity. Re-add each VLAN in
  `/oem/90_custom.yaml` and reboot. (harvester#7650)
- **Guest RKE2 stuck "Updating" / etcd broken if a CP VM's IP changes** on reboot (new DHCP lease) — the
  marquee self-managed-guest risk. Prevent with MAC-based DHCP reservations; fix by deleting the bad node +
  restarting the VM. (harvester#8950)
- **Longhorn volume Detaching/Detached flap after live-migration → VM stuck "Starting":** clear
  `status.currentMigrationNodeID` on the volume. (harvester#8949 / longhorn#11479)
- **`90_custom.yaml` sed-truncation → node stuck "Waiting Reboot"** (only if originally installed ≤1.2.1).
  (harvester#9033)
- **Secondary pod-network VLAN default changed** (1.6.1 CNI bridge): the external switch port must be a trunk,
  not an access port.
- **Cleanup phase stuck without a default StorageClass** (images created on ≤1.5.0): annotate one StorageClass
  `storageclass.kubernetes.io/is-default-class=true` before the hop.
- **Intel Xeon Gold 5418Y / 6542Y or Silver 4509Y hosts:** set a common CPU model on the VMs, or annotate the nodes
  `node-labeller.kubevirt.io/skip-node` for the hop and remove it afterwards.
- **No pause control on this hop** — rely on the serial interlock + anti-affinity spread + N+1
  (`controlled-flow-and-node-order.md`).

## Hop 1.6.x → 1.7.x

- **Rancher first → 2.13, UI-ext → 1.7.x.** **OS base bump SLE Micro 5.5 → 6.1.**
- **wicked → NetworkManager migration (the big one).** No 1:1 mapping; NM profiles are regenerated from
  `/oem/harvester.config`. **If the mgmt interface was ever hand-edited (`90_custom.yaml`/ifcfg) or the cluster installed
  ≤1.1**, that config is **silently ignored** post-upgrade → broken mgmt networking. Pre-upgrade: edit
  `/oem/harvester.config` to the current schema; if origin ≤1.1, rename `/oem/99_custom.yaml` →
  `/oem/90_custom.yaml`. The pre-check detects both. Recovery: console `nmcli`, or
  `harvester-installer generate-network-config`. (v1-6-x-to-v1-7-x.md)
- **Host IP change from DHCP client-ID difference** (wicked vs NM): nodes stuck "Waiting Reboot". Manual only
  for **1.7.0**; **auto-handled for later 1.7 patches** — a reason to target the latest 1.7 patch. Mitigate with
  MAC reservations. (harvester#9260, #3418)
- **Intel NIC rename** (`i40e`/`ice` driver bump, e.g. `enp6s0f0`→`enp6s0f0np0`) → connectivity lost. Pin names
  via grub `third_party_kernel_args="… ifname=NAME:MAC …"`. Required for 1.7.0 (any NIC) and 1.7.1
  (bonded only); automated from 1.7.2. (harvester#9815, #9802)
- **Stuck "Upgrading System Service" (Fleet pending-upgrade):** `helm rollback fleet -n cattle-fleet-system`,
  let Rancher reconcile. Never upgrade from an RC. (harvester#9738, #9680)
- **kube-ovn** addon (if enabled) didn't support upgrades in 1.6 — verify/replan. (harvester#9845, #9533)
- **Custom migration settings:** if `kubectl get kubevirt kubevirt -n harvester-system -o jsonpath='{.spec.configuration.migrations}'`
  returns values, create the `kubevirt-migration` setting from them before the hop; direct KubeVirt CR edits are
  overwritten on 1.7+.
- Same live-migration-storm workaround as the prior hop.
- **Still no pause control** (must already be on 1.7+ to use it) — structural protection only.

## Hop 1.7.x → 1.8.x

- **Rancher first → 2.14.1+** (not 2.14.0 — Google OAuth broken), **UI-ext → 1.8.x**; the external Rancher
  inherits 2.14's CAPI-v1beta2 one-way boundary + Turtles + Fleet Helm-v4 (defer to `rancher-upgrade`). **OS
  base bump 6.1 → 6.2.**
- **Pause control finally available** (`nodeUpgradeOption`, `controlled-flow-and-node-order.md`) — pause-all →
  unpause-one → verify guest etcd → next. (harvester#10099: an air-gapped pause/unpause once stalled at 0%; closed unresolved.)
- **"KubeVirt is not ready" / virt-handler missing annotations** blocks all VM migration → delete the
  un-annotated virt-handler pod. (v1-7-x-to-v1-8-x.md; harvester#10447, OPEN)
- **Stuck Post-draining when Longhorn storage-network-for-RWX is enabled** (`nfs://None/...`) — **fixed in
  1.8.1; target 1.8.3**. Only on a 1.8.0 target: multi-step patch to restore the setting + restart
  share-manager. (harvester#10532)
- **CP node fails to rejoin, upgrade wedged at "Images preloaded"** (kubelet bearer-token / SA-UID mismatch;
  longhorn driver not found) — open, no clean fix; worst case for a self-managed-CP host. (harvester#10513, OPEN)
- **Guest RKE2 1.35 stuck (Calico grabs the VIP)** — fixed in **RKE2 1.35.4 / Rancher 2.14.1**; or set Calico
  `nodeAddressAutodetectionV4: skipInterface: vip.*`. (harvester#10188, fixed)
- **Failed live migration blocks the upgrade from v1.8.3**: see the 1.8→1.9 hop.
- **v1.8.3 turns HTTP/2 off in `rke2-ingress-nginx`** (`use-http2: "false"`, NGINX HTTP/2 CVEs): clients reach the ingress over HTTP/1.1 after the hop; check anything that needs HTTP/2 through it (gRPC backends) before upgrading. (harvester#12450)
- **Start from 1.7.2+** — on 1.7.0/1.7.1 the CDI importer's 600M limit can OOM-kill the upgrade-repo ISO import
  (`importer-prime-*` CrashLoopBackOff); recovery as in the 1.8→1.9 hop.
- **COS_STATE partition < 15 GB (cluster first installed ≤1.4.1 with a separate data disk, upgraded in place):** the
  OS-image write runs out of space and corrupts the active image (every TLS client on the node then fails). The
  pre-check fails `COS_STATE-Size`. Before the hop either reinstall the node, or remount
  `/run/initramfs/cos-state` read-write, delete `cOS/passive.img` (frees ~5.5 GB; the swap needs ~4.3 GB), remount read-only.
- **Stalled at image preloading** (no `prepare` job for a node, plan stuck `applying`): `kubectl rollout restart
  deployment/system-upgrade-controller -n cattle-system`.
- **Volumes smaller than the image they came from:** the pre-check `Image-Volume-Size` test lists them; expand each
  before the hop.
- **Legacy BIOS boot removed** — confirm nodes boot **UEFI** before 1.8 (future upgrades may need UEFI
  reinstall). Built-in air-gap path only (the upgrade-manager has no air-gap).

## Hop 1.8.x → 1.9.x (target v1.9.1 or later; never v1.9.0)

- **Land on v1.9.1.** v1.9.0 shut VMs down instead of live-migrating them and failed migration of VMs with
  `cores * threads > 1` (`extra features: ht`); v1.9.1 fixes both and closes two authorization advisories. Run the
  pre-check with `-t v1.9.1` (it then skips the CPU-topology check). A cluster already on 1.9.0 takes a 1.9.0 → 1.9.1
  patch hop.
- **A failed live migration now blocks the upgrade** (v1.9.1+, and v1.8.3+): the VM keeps running and the
  node upgrade waits, with no timeout, until the migration succeeds or the VM is stopped. To keep the old behaviour
  (VM shut down so the upgrade proceeds; it stays off afterwards, `restoreVM` does not restart it), set
  `shutdownVMOnMigrationFailure: true` in `upgrade-config` before starting: `kubectl edit settings.harvesterhci.io
  upgrade-config` (no UI field; copy the `default` value in first when the value is empty; read once when node
  upgrades start). Find the VM in the node's `pre-drain` job log.
- **Rancher first → 2.15, UI-ext → 1.9.x** (target patch per `rancher-upgrade`; the guest-cluster
  load-balancer-on-non-mgmt-interface UI needs Rancher ≥ 2.15.1). **No OS base bump** (SL Micro stays 6.2);
  RKE2 1.35 → 1.36, KubeVirt 1.7 → 1.8, Longhorn 1.11 → 1.12.
- **Start from 1.8.1+** (land the 1.8 rung on 1.8.3 first) — on 1.8.0 the CDI importer's 600M limit OOM-kills the upgrade-repo ISO import
  (`importer-prime-*` CrashLoopBackOff; slow storage can do it on 2G too). Recover: stop the upgrade, raise
  `cdi.spec.config.podResourceRequirements.limits.memory` in the `harvester` ManagedChart `spec.values`,
  restart, and remove the override afterwards.
- **Stuck at "Images preloaded"** (harvester#11543, open, rare): an upgraded node shows `Succeeded` while
  its `harvesterhci.io/pendingOSImage` annotation equals its current `osImage`. Only then, patch that node's
  `/status/nodeStatuses/<node>/state` in the `Upgrade` CR back to `Waiting Reboot`.
- **Ingress controller ingress-nginx → Traefik** (harvester#10067): port any `ssl-parameters` customization to
  `traefik-default-tls-options`; re-check nginx-specific annotations on Ingresses in the Harvester cluster.
- **External Rancher import:** add and promote any new node before importing the cluster; a node that joins after
  the import never completes promotion to control-plane/etcd (open in 1.9.0 and 1.9.1).
- **Guest RKE2 Node-Driver range moves to v1.34–1.36** (`guest-rke2-survivability.md` §4).
- **Parallel live migration** arrives (UI batch-migrate) — never put two guest etcd members in one batch.

## Mechanism note (how the upgrade runs, per version)

- **1.5.x:** in-binary upgrade via a VM-based upgrade-repo.
- **1.6.0:** adds "Upgrade via ISO Upload"; still in-binary.
- **1.7.0+:** Deployment-based upgrade repo (more reliable) **and** the `nodeUpgradeOption` pause feature.
- **1.8.0:** built-in path unchanged; a separate experimental upgrade-manager exists but is **air-gap-unsupported
  and off-limits** (`controlled-flow-and-node-order.md`).

Air-gapped upgrade is the **built-in** path on every minor: stage the ISO/images on an internal HTTP server and
register a `version.yaml` (UI: Advanced → Settings → server-version → Upgrade), then drive it per
`controlled-flow-and-node-order.md`.
