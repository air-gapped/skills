# RKE2 — compat (sifted from release_notes)

- **Primary source:** https://github.com/rancher/rke2/releases
- **Secondary sources:** (none — RKE2 does not publish a separate compat-matrix page)
- **Truth source type:** `release_notes`
- **Axis type:** `single`
- **min_tracked_version:** 1.31
- **Last sifted:** 2026-12-07 — read release notes v1.37.2→v1.37.3, v1.36.6+rke2r2→v1.36.7, v1.35.10→v1.35.11 (all 2026-12-02), Calico v3.33.0 release notes, Traefik chart v42.4.0 notes. Bumped 1.35–1.37 headings and packaged/CNI floors; added the Calico 3.32 → 3.33 crossing and the chart 42.4 shutdown grace. Previous: 2026-11-25 — read release notes v1.37.1→v1.37.2, v1.36.5→v1.36.6+rke2r2, v1.35.9→v1.35.10, v1.34.12→v1.34.13, Prime-only v1.32.13+rke2r3; Traefik chart v41.0.0 / v42.0.0 notes; rke2 PR #11443 (external CCM). Bumped 1.34–1.37 headings and packaged/CNI floors; added the Traefik chart 41/42 and external-CCM changes.
- **Last release-verified:** 2026-12-07 — every tag/date below confirmed via `gh release list/view --repo rancher/rke2`: **1.37 → `v1.37.3+rke2r1`** (2026-12-02, `isLatest`), **1.36 → `v1.36.7+rke2r1`** (2026-12-02), **1.35 → `v1.35.11+rke2r1`** (2026-12-02), **1.34 → `v1.34.13+rke2r1`** (2026-11-05), **1.33 → `v1.33.13+rke2r2`** (2026-08-04, unchanged). Prime-only (body says so): `v1.33.13+rke2r3` (2026-10-02), `v1.32.13+rke2r3` (2026-11-16). k8s EOL dates re-checked against endoflife.date the same day.
- **Upstream k8s EOL per line** (endoflife.date): 1.31 → 2025-11-11 · 1.32 → 2026-02-28 · 1.33 → 2026-06-28 · 1.34 → 2026-10-27 — all four already past; **1.35 → 2027-02-28**, the next one to fall; 1.36 → 2027-06-28; 1.37 → 2027-10-28. A line whose upstream k8s is EOL gets no further community CVE backports regardless of RKE2 patch activity.
- **Watch the `+rke2rN` suffix.** A currency check that compares only the `X.Y.Z`
  part misses a same-k8s-patch rebuild carrying real changes: `v1.33.13+rke2r1` →
  `v1.33.13+rke2r2` left Kubernetes at 1.33.13 but bumped the Traefik chart to
  v40.x (provider-name breaking change, see § 1.33). Compare the whole tag,
  suffix included.

Versions tagged `vX.Y.Z+rke2rN`. Compat verdict is k8s-minor-driven (`X.Y`).
Each `## <version>` block below covers the **latest patch of one k8s minor**
in scope (current + prior 2). Patch-level signal collapses into the minor's
block; do not enumerate every `+rke2rN` rebuild.

## Upgrade mechanism (cross-version) — service-restart cutover vs reboot

A k8s minor upgrade in RKE2 **never requires a node reboot.** The cutover is always: swap the
`/usr/local/bin/rke2` binary (`install.sh`), then restart the `rke2-server` / `rke2-agent` systemd
unit. That restarts the static control-plane pods and the etcd member **in place** — the process is
gone for *seconds*, the data dir is intact, the member rejoins immediately, and already-running
workload pods survive (containerd re-attaches to the running shims). Net effect: a few seconds of
per-node glitches, masked by HA.

**Reboot ONLY when the node independently needs one — never "to be safe":** NVIDIA driver loaded ≠
on-disk after an unattended bump (`nvidia-smi` rc 18 — see `nvidia-gpu-operator.md`); a pending kernel
update; or a libc/systemd ABI change flagged by `needrestart` (KSTA 2|3). If a node needs a reboot
anyway, let that reboot **double as the cutover** — one disruption, not two.

**Why not reboot otherwise:** a reboot removes the etcd member for *minutes* (POST + boot), not
seconds. On a 3-member control plane that long absence at bare 2/3 quorum is exactly what trips the
restart-storm → transient `NotReady` cascade (§ 1.33 "Benign restart-storm"); a service-restart
cutover's absence is too short to trip it. **Observed:** 1.32→1.33 rebooted every node (driver reload +
pending kernel) → storm seen per master; 1.33→1.34 needed no reboot → service-restart cutover → no
storm, no NotReady (field-validated 2026-05-31). When a hop also crosses a **containerd** version,
already-running pods keep their old `containerd-shim` until recreated (only new pods get the new shim) —
a no-reboot cutover leaves old shims until natural churn; don't stretch mixed-shim state across >2 minors.

**Per-node procedure (serial):** one node at a time, order **followers → etcd leader LAST → workers**
(restarting the leader forces one re-election — do it last). Take an `rke2 etcd-snapshot save` on each
master first (rollback point). Between nodes verify: node `Ready` on the new version,
`etcdctl endpoint status --cluster` aligned (same etcd version, no learners, `alarm list` empty, ≤1
expected re-election), and `CephCluster … HEALTH_OK` — before touching the next.

**Benign post-upgrade Warning events (cross-version — do NOT escalate)**, all transient artifacts of a
node's control plane briefly restarting, self-clearing in seconds: `FailedMount "failed to fetch token …
connection reset/refused"` (pod hit the local apiserver mid-restart); `"… no relationship found between
node and this object"` (NodeRestriction node→pod graph not yet repopulated after a kubelet restart);
`kube-apiserver livez/readyz [-]etcd failed` (peer apiservers during a leader re-election); `RBAC:
clusterrole … not found` (bootstrap roles re-applied on apiserver startup); `InvalidDiskCapacity:
invalid capacity 0 on image filesystem` (kubelet startup before cAdvisor populates imagefs).

## 1.37 (latest patch v1.37.3+rke2r1, 2026-12-02; GA v1.37.0 2026-09-14)

- **k8s floor:** 1.37 (binds the cluster's k8s minor to 1.37).
- **Breaking:**
  - **`ingress-controller: ingress-nginx` (standalone) removed** (PR #11156): "Users can no longer select `ingress-controller: ingress-nginx`. Only `traefik, ingress-nginx` is still supported to allow a last chance for migration." Community clusters still on bare `ingress-nginx` must switch to the combined `traefik,ingress-nginx` value before upgrading to 1.37.
    **Corrects the § 1.36 entry below:** despite 1.36's release notes warning ingress-nginx would be "completely removed in v1.37 for community users," v1.37.0 still packages `Ingress-Nginx v1.14.5-hardened2` and the `rke2-ingress-nginx` chart (4.15.109) — what 1.37 actually removed is the standalone controller-selection option, not the chart or image.
  - **etcd minor jump 3.6 → 3.7 at v1.37.0** (`v3.6.14-k3s1` → `v3.7.1-k3s1`, PR #11147). Unlike the 3.5→3.6 jump in 1.33 (which landed several patches into that line), this one lands at 1.37.0 itself — every 1.36→1.37 upgrade crosses an etcd minor on the first hop. Apply the same staged, quorum-checked rollout as § 1.33's etcd jump until later 1.37 patches establish this line's own floor/rollback guidance.
- **CRD migrations:** new `GatewayAPI` CRD chart bundled (gateway-api CRDs v1.6.1 at 1.37.0, v1.6.3 at 1.37.2, Gateway API v1.7 at the latest patch via `rke2-gateway-api-crd` 1.7.1) — additive, no existing-CRD conversion. rke2-traefik chart steps 40.1.x → 41.2.003 at 1.37.0 and → 42.1.301 (Traefik v3.7.16) at 1.37.2 → **42.4.203 (Traefik v3.7.20) at 1.37.3**; `rke2-traefik-crd` bumps in lockstep via helm-controller.
  - **Traefik chart 41.x log-key rename** (applies from 1.37.0): `logs.general` → `log`, `logs.access` → `accessLog`; `filters.statuscodes`/`retryattempts`/`minduration` → `statusCodes`/`retryAttempts`/`minDuration`; `fields.general.defaultmode` → `fields.defaultMode`; `providers.file.content` is now an object, not a string. A `HelmChartConfig` for `rke2-traefik` still using the 1.34–1.36 (chart 40.x) keys silently stops applying after 1.36 → 1.37. Chart 42.x adds a k8s ≥ 1.30 chart floor and Traefik Hub secret-RBAC changes (no effect on a community Traefik install). **Chart 42.4 (1.37.3)** keeps `web`/`websecure` accepting requests for 5 s after SIGTERM (`transport.lifeCycle.requestAcceptGraceTimeout: 5s`): every Traefik pod takes 5 s longer to terminate; set it to `0` in the `HelmChartConfig` to restore the old behaviour.
- **Upgrade ordering:** standard RKE2 in-place upgrade order (servers first, then agents). Confirm every etcd member is healthy before starting, given the etcd 3.6→3.7 jump above.
- **External cloud provider (v1.37.2):** `cloud-provider-name: external` now also sets `disable-cloud-provider` by default (rke2 PR #11443, backported to 1.37 and 1.36 only) — the bundled CCM is no longer deployed. Operators who relied on the bundled CCM running alongside `external` must set `disable-cloud-provider: false` or move to the cloud's own CCM before taking 1.37.2 / 1.36.6.
- **Deprecations:** `ingress-controller: ingress-nginx` standalone value (see Breaking).
- **Notable:**
  - New `rke2-security-responder` chart bundled (PR #10935, #11142) — an added component, not a replacement for anything tracked here.
  - Packaged at the latest patch: etcd v3.7.1-k3s3, containerd v2.3.7-k3s1, runc v1.4.4, CoreDNS v1.14.7 (chart 1.50.804), Ingress-Nginx v1.14.5-hardened2 (chart 4.15.121), Traefik v3.7.20 (inside the three Traefik advisories published 2026-12-09, fixed from v3.7.21; the 2026-12-09 RKE2 `-rc1` builds are pre-releases, no GA patch carries it yet), helm-controller v0.17.11, metrics-server v0.9.1.
  - CNI floor: Cilium v1.20.1 at 1.37.0, v1.20.5 at the latest patch; Calico v3.33.1, Flannel v0.28.11, Multus v4.3.2.
  - **Bundled Calico crosses a minor on a patch upgrade: 3.32.2 → 3.33.1 at `v1.37.3+rke2r1`** (rke2-calico chart 3.33.104, rke2-canal 3.33.108). On a Calico or Canal cluster, Felix (not BIRD) now programs the cluster routes for IPIP pools by default; BIRD programming of them is deprecated, removal planned for Calico 3.35. Read the Calico 3.33 release notes before the first node takes this patch.

## 1.36 (latest patch v1.36.7+rke2r1, 2026-12-02)

- **k8s floor:** 1.36 (binds the cluster's k8s minor to 1.36).
- **Breaking:**
  - **Default ingress controller flips from `ingress-nginx` to Traefik for new clusters** (PR #10037). Existing clusters upgrading from 1.35 keep their currently-installed default — no silent flip on upgrade. New installs that need ingress-nginx as default must set it explicitly.
  - **Airgapped image tarball reshuffle:** `rke2-images-core` now bundles Traefik instead of ingress-nginx (PR #10269). The standalone `rke2-images-traefik` tarball is **removed**. Airgapped operators continuing on ingress-nginx must additionally stage the `rke2-images-ingress-nginx` tarball — a 1.35→1.36 airgap upgrade without this step leaves the ingress-nginx pods unable to pull.
  - **Traefik chart bumped to v40.x (landed by 1.36.3):** renames the ingress-nginx-migration provider key `kubernetesIngressNginx` → `kubernetesIngressNGINX` — values files or GitOps manifests still setting the old key silently stop taking effect.
  - **Bundled Cilium crosses a minor on a patch upgrade: 1.19.6 → 1.20.2 at `v1.36.5+rke2r1`** (2026-09-30, rke2-cilium chart 1.20.200); the latest patch ships Cilium v1.20.5 (chart 1.20.503), so any target ≥ `v1.36.5` crosses it. On a Cilium-CNI cluster this patch bump is a Cilium 1.19 → 1.20 upgrade: complete `compat/cilium.md` § 1.20.0 *Upgrade ordering* (strip Kafka/L7 CNP rules, Gateway API ≥ v1.6.1 with the Experimental CRD if `TLSRoute` is used) **before** the first node takes this patch.
- **CRD migrations:** rke2-traefik chart steps 37.4.x → 40.1.29 (Traefik v3.7.20 at the latest patch); `rke2-traefik-crd` chart bumps in lockstep. CRDs auto-apply via helm-controller; manual `kubectl apply -f` of older Traefik CRDs is not needed and will conflict.
- **Upgrade ordering:** standard RKE2 in-place upgrade order (servers first, then agents). No ordering against other RKE2 components beyond the airgap-tarball staging above.
- **External cloud provider (v1.36.6+):** `cloud-provider-name: external` now also sets `disable-cloud-provider` by default (rke2 PR #11443 backport) — see § 1.37; set `disable-cloud-provider: false` to keep the bundled CCM.
- **Deprecations:**
  - **`ingress-nginx` chart frozen** — no further chart updates. **Correction (2026-09-24):** the "scheduled for complete removal in v1.37 (community)" claim previously here did not happen — see § 1.37 Breaking; ingress-nginx is still shipped, only the standalone selection option was removed.
- **Notable:**
  - New cloud provider flag: `--cloud-provider-name=ovirt` (PR #10315) bundles ovirt CSI on amd64 only (skipped on arm64 per #10341).
  - Packaged at the latest patch: etcd v3.6.14-k3s3, containerd v2.3.7-k3s1, runc v1.4.4, CoreDNS v1.14.7 (chart 1.50.804), Ingress-Nginx v1.14.5-hardened2 (chart 4.15.121), Traefik v3.7.20 (inside the three Traefik advisories published 2026-12-09, fixed from v3.7.21; the 2026-12-09 RKE2 `-rc1` builds are pre-releases, no GA patch carries it yet), helm-controller v0.17.11, metrics-server v0.9.1. `v1.36.6+rke2r2` (2026-11-20) was a rebuild of the same k8s patch (Traefik v3.7.19, ingress-nginx chart 4.15.121, Go 1.26.11) — compare whole tags, not the k8s patch.
  - CNI floor at the latest patch: Cilium v1.20.5 (v1.19.6 through v1.36.4), Calico v3.33.1, Flannel v0.28.11, Multus v4.3.2.
  - **Bundled Calico crosses a minor on a patch upgrade: 3.32.2 → 3.33.1 at `v1.36.7+rke2r1`** (rke2-calico chart 3.33.104, rke2-canal 3.33.108). On a Calico or Canal cluster, Felix (not BIRD) now programs the cluster routes for IPIP pools by default; BIRD programming of them is deprecated, removal planned for Calico 3.35. Read the Calico 3.33 release notes before the first node takes this patch.

## 1.35 (latest patch v1.35.11+rke2r1, 2026-12-02)

- **k8s floor:** 1.35.
- **Breaking:**
  - **Traefik chart bumped to v40.x (landed by 1.35.7):** renames the ingress-nginx-migration provider key `kubernetesIngressNginx` → `kubernetesIngressNGINX` — same break as § 1.36; values files or GitOps manifests still setting the old key silently stop taking effect.
  - **Bundled Cilium crosses a minor on a patch upgrade: 1.19.6 → 1.20.2 at `v1.35.9+rke2r1`** (2026-09-30, rke2-cilium chart 1.20.200); the latest patch ships Cilium v1.20.5 (chart 1.20.503), so any target ≥ `v1.35.9` crosses it. On a Cilium-CNI cluster this patch bump is a Cilium 1.19 → 1.20 upgrade: complete `compat/cilium.md` § 1.20.0 *Upgrade ordering* (strip Kafka/L7 CNP rules, Gateway API ≥ v1.6.1 with the Experimental CRD if `TLSRoute` is used) **before** the first node takes this patch.
- **CRD migrations:** snapshot-controller chart steps 4.0.x → 4.2.x across 1.35 patches (CRD bump from `rke2-snapshot-controller-crd` 4.0.003 → 4.2.003). helm-controller applies in place; no manual conversion needed.
- **Upgrade ordering:** servers before agents; no cross-RKE2-component ordering.
- **Deprecations:** none new at the RKE2 layer in 1.35.
- **Notable:**
  - kine bumped to v0.14.9 (PR #9405). Kine is only on the path for non-etcd datastores (SQLite/PostgreSQL/MySQL) — etcd clusters unaffected.
  - `FlannelBackend` config reverted back in (PR #9420) after a prior removal attempt — config-file consumers that referenced it remain valid in 1.35.
  - Canal: the `rke2-killall.sh` script now also removes Canal blackhole routes (PR #11619, in v1.35.10 and v1.34.13).
  - Packaged at the latest patch: etcd v3.6.14-k3s3, containerd v2.2.10-k3s1, runc v1.4.4, CoreDNS v1.14.7 (chart 1.50.804), Ingress-Nginx v1.14.5-hardened2 (chart 4.15.121), Traefik v3.7.20 (rke2-traefik 40.1.29), helm-controller v0.17.11, metrics-server v0.9.1.
  - CNI floor at the latest patch: Cilium v1.20.5 (v1.19.6 through v1.35.8), Calico v3.33.1, Flannel v0.28.11, Multus v4.3.2.
  - **Bundled Calico crosses a minor on a patch upgrade: 3.32.2 → 3.33.1 at `v1.35.11+rke2r1`** (rke2-calico chart 3.33.104, rke2-canal 3.33.108). On a Calico or Canal cluster, Felix (not BIRD) now programs the cluster routes for IPIP pools by default; BIRD programming of them is deprecated, removal planned for Calico 3.35. Read the Calico 3.33 release notes before the first node takes this patch.

## 1.34 (latest patch v1.34.13+rke2r1, 2026-11-05; upstream k8s 1.34 EOL 2026-10-27)

- **k8s floor:** 1.34.
- **Breaking:**
  - **`--cloud-config` arg removed from kubelet** (PR #8927). Out-of-tree cloud providers that previously injected a `cloud-config` file via kubelet-arg drop the flag silently — re-route the config to the CCM (cloud-controller-manager) deployment instead. Affects on-prem providers with custom `cloud-config` (e.g. vSphere with non-default zones, custom Harvester wiring); managed-cloud paths unaffected.
  - **Traefik chart bumped to v40.x (landed by 1.34.10):** renames the ingress-nginx-migration provider key `kubernetesIngressNginx` → `kubernetesIngressNGINX` — same break as § 1.36; values files or GitOps manifests still setting the old key silently stop taking effect.
  - **Bundled Cilium crosses a minor on a patch upgrade: 1.19.6 → 1.20.2 at `v1.34.12+rke2r1`** (2026-09-30, rke2-cilium chart 1.20.200); the latest patch ships Cilium v1.20.4 (chart 1.20.400), so any target ≥ `v1.34.12` crosses it. On a Cilium-CNI cluster this patch bump is a Cilium 1.19 → 1.20 upgrade: complete `compat/cilium.md` § 1.20.0 *Upgrade ordering* (strip Kafka/L7 CNP rules, Gateway API ≥ v1.6.1 with the Experimental CRD if `TLSRoute` is used) **before** the first node takes this patch.
- **CRD migrations:** none at the RKE2 layer at 1.34.0; later 1.34 patches pull the same snapshot-controller CRD bump that lands in 1.35.
- **Upgrade ordering:** servers before agents.
- **Deprecations:** none new at the RKE2 layer in 1.34 (see 1.36/1.37 for ingress-nginx).
- **Notable:**
  - **Benign helm-install CrashLoopBackOff during a MIXED control plane.** The 1.34.8 bundled charts `rke2-runtimeclasses` and `rke2-snapshot-controller-crd` pin `kubeVersion: >= v1.34.8` in `Chart.yaml`. While some masters are still 1.33, the helm-install Job hits the apiserver LB (`kubernetes.default`) and may land on a not-yet-upgraded 1.33 apiserver → `helm upgrade` fails the kubeVersion check (`chart requires kubeVersion: >= v1.34.8 which is incompatible with v1.33.x`) and the Job pod CrashLoopBackOffs. **Benign + self-healing:** the charts are already `deployed`, only the upgrade *retry* fails (zero functional impact — runtimeclasses + snapshot CRDs keep working); the next retry Completes once the **last** master reaches 1.34.8. A signal to finish the rollout, not to stop. (Field-validated 2026-05-31.)
  - Packaged at 1.34.1: etcd v3.6.4-k3s3, containerd v2.1.4-k3s2, runc v1.3.1, CoreDNS v1.12.3, helm-controller v0.16.13. At the latest patch: etcd v3.6.14-k3s3, containerd v2.2.10-k3s1, runc v1.4.3, CoreDNS v1.14.7, Ingress-Nginx v1.14.5-hardened2 (chart 4.15.115), Traefik v3.7.16, helm-controller v0.16.27, metrics-server v0.9.0.
  - CNI floor at 1.34.1: Cilium 1.18.1, Calico 3.30.3. Latest patch ships Cilium v1.20.4 (v1.19.6 through v1.34.11), Calico v3.32.2, Flannel v0.28.10, Multus v4.3.1 (1.35–1.37 moved to Calico 3.33 / Cilium 1.20.5 on 2026-12-02; 1.34 had no patch that day).
  - **1.34 is past upstream k8s EOL (2026-10-27):** no further community k8s CVE backports expected on this line; plan 1.34 → 1.35 (or later).

## 1.33 (latest patch v1.33.13+rke2r2, 2026-08-04)

- **Community ceiling stays `v1.33.13+rke2r2`.** `v1.33.13+rke2r3` (2026-10-02) self-declares "a Prime-only release" in its body — it is `generated.json` `top_tag`, not a community patch. 1.33 is past upstream k8s EOL (2026-06-28); further fixes on this line are Prime-only.

- **k8s floor:** 1.33.
- **Breaking:**
  - **etcd minor jump 3.5 → 3.6, *within* the 1.33 line.** The 3.6 bump does not
    land at 1.33.0 — it first ships at **v1.33.11+rke2r1** (grounded vs RKE2
    release notes: 1.33.10 packages etcd `v3.5.26-k3s1`, 1.33.11 packages
    `v3.6.7-k3s1`). 1.33.0–1.33.10 stay on etcd 3.5. A 1.32 → 1.33 upgrade that
    targets a patch ≥ .11 crosses the etcd minor; targeting ≤ .10 does not (and
    defers the jump to a later hop). This is the single highest-risk item in the
    1.32 → 1.33 window — see Upgrade ordering.
  - **Traefik chart bumped to v40.x (landed at the +rke2r2 rebuild, same 1.33.13 k8s patch):** renames the ingress-nginx-migration provider key `kubernetesIngressNginx` → `kubernetesIngressNGINX` — same break as § 1.36. This is the content behind the `+rke2r1` → `+rke2r2` rebuild flagged in the file header; `1.33.13` alone does not change.
- **CRD migrations:** snapshot-controller chart steps 4.0.x → 4.2.x within the 1.33 series (CRD bump to `rke2-snapshot-controller-crd` 4.2.003 lands the `VolumeGroupSnapshot v1beta2` CRDs, PR #9905). helm-controller applies in place; consumers of the v1beta1 group-snapshot API must re-cut manifests against v1beta2. rke2-traefik chart steps from the 27.0.x series (Traefik v2) up to 40.1.009 (Traefik v3.7.8) across 1.33 patches — workloads pinned to v1 Middleware/IngressRoute CRDs need to be re-validated against Traefik v3, and the v40.x provider-key rename above.
- **Upgrade ordering:**
  - Servers before agents.
  - **etcd 3.5 → 3.6 hard prereq:** every etcd member MUST be on **≥ 3.5.26**
    (the zombie-member fix) before *any* member moves to 3.6, or quorum-loss is
    on the table. Convenient anchor: RKE2 1.33.10 ships exactly etcd 3.5.26, so a
    cluster on the last pre-jump patch already meets the floor. Mixed 3.5/3.6 is
    supported transiently (cluster runs at the 3.5 protocol; storage version
    auto-promotes 3.5.0 → 3.6.0 only once **all** members are 3.6) — keep the
    mixed window to hours, not days. Reboot the etcd **leader last** (rebooting it
    forces a re-election = extra churn).
  - **Rollback narrows after convergence:** while still mixed, rollback = reinstall
    the prior RKE2 (etcd 3.5.26) on a node or snapshot-restore; once **all**
    members are 3.6, binary rollback is unsafe (3.6 storage can't be read by 3.5)
    — snapshot-restore / `etcdctl downgrade` only.
- **Deprecations:** none new at the RKE2 layer in 1.33 (see 1.36/1.37 for ingress-nginx).
- **Notable:**
  - 1.33 is the last RKE2 minor that ships in lockstep across community and Prime channels before the 1.36 ingress-nginx/Traefik default flip — community users on 1.33 still get ingress-nginx as the shipped default.
  - **Benign restart-storm during a rolling master reboot (do not escalate).** When
    one master's etcd peer drops (drain/reboot) on a 3-node control plane, the
    remaining members run at bare quorum: slow raft agreement, `etcdserver: too
    many requests`, dropped-heartbeat / "overloaded network", leader election.
    This trips rke2-server's etcd health check → systemd restarts rke2-server →
    the load spike can flip a *different* master `NotReady` for ~5 min, which then
    self-heals. Benign (rke2#5614, etcd#16287/#19635) and distinct from the
    zombie-member failure (which ≥ 3.5.26 prevents). **Readiness signal:** the real
    risk is **OOM on low-RAM, swap-off masters** during the convergence load spike
    — size master RAM (or enable swap) before the upgrade and check
    `journalctl -k | grep -i oom` after. Field-validated 2026-05-30 (community
    RKE2 1.32 → 1.33).
  - **Server-version display lag** in a partially-upgraded control plane — see
    `references/cluster-survey.md` Phase 1 (trust per-node `kubectl get nodes`,
    not `kubectl version`).
  - Packaged at 1.33.13+rke2r2: etcd v3.6.14-k3s1, containerd v2.2.6-k3s1, runc v1.4.3, CoreDNS v1.14.6, Traefik v3.7.8, helm-controller v0.16.26. (Within the line: 1.33.0–1.33.10 ship etcd v3.5.x, the latest being v3.5.26-k3s1 at 1.33.10.)
  - CNI floor at 1.33.13+rke2r2: Cilium v1.19.6, Calico v3.32.1, Flannel v0.28.8, Multus v4.3.0.

## 1.32 (latest community patch v1.32.13+rke2r1, 2026-03-05)

- **k8s floor:** 1.32.
- **Breaking:** none at the RKE2 layer beyond upstream k8s 1.32 API churn. A `+rke2r2` rebuild (2026-05-27) and a `+rke2r3` rebuild (2026-11-16, etcd v3.5.26-k3s2) ship CVE/etcd backports but upstream labels both Prime-only; manually installable from the public tag if the operator chooses, but the registry positions community per house rule #1.
- **CRD migrations:** snapshot-controller chart steps 4.0.x → 4.2.x in the 1.32 series (CRD bump for `VolumeGroupSnapshot v1beta2`, PR #9905) — same break as 1.33. rke2-traefik chart bumps to 39.0.700 (Traefik v3.6.12) within 1.32 patches; existing 1.32.0 clusters on Traefik v2 must reconcile v2→v3 CRD/config differences on upgrade (chart-managed; not in-place CRD conversion).
- **Upgrade ordering:** servers before agents.
- **Deprecations:** none new at the RKE2 layer in 1.32.
- **Notable:**
  - runc bumped to v1.4.1 mid-series (PR #9958). Combined with the containerd v2.2.x bump, hosts with cgroup-v1 fallback hacks (RHEL/CentOS 8-style boot args) should be re-validated.
  - PSA namespace exceptions updated (PR #9931) — workloads relying on the old exception list in `kube-system`/`kube-public` may now hit PSA `restricted` warnings.
  - Packaged at 1.32.13+rke2r2: etcd v3.5.26-k3s1 (still on etcd 3.5 — the 3.6 jump first lands at 1.33.11; the 3.5.26 here already satisfies the ≥3.5.26 prereq for that jump), containerd v2.2.2-k3s1, runc v1.4.1, CoreDNS v1.14.2, Traefik v3.6.12, helm-controller v0.16.17.
  - CNI floor at 1.32.13+rke2r2: Cilium 1.19.1, Calico 3.31.4, Flannel 0.28.2, Multus 4.2.4.

## 1.31 (latest community patch v1.31.14+rke2r1, 2025-11-20; upstream k8s 1.31 EOL 2025-11-11)

- **k8s floor:** 1.31.
- **Breaking:** upstream Kubernetes 1.31 reached EOL **2025-11-11** (corrected 2026-09-15; previously recorded as "October 2025") — no further community CVE backports at the k8s layer. A `+rke2r2` rebuild (2026-03-18) exists upstream but is labeled Prime-only; manually installable if needed. Treat 1.31 as a freeze-in-place tier regardless — new deploys SHOULD target 1.32+.
- **CRD migrations:** snapshot-controller stays at the 4.0.x line (`rke2-snapshot-controller-crd` 4.0.003) — the 4.2.x / `VolumeGroupSnapshot v1beta2` jump does **not** backport to 1.31. rke2-traefik is pinned to the 27.0.x chart (Traefik v2.x) for the entire 1.31 series — the v2→v3 break lives in 1.32+.
- **Upgrade ordering:** servers before agents. Cross-minor: 1.31 → 1.32 is the first hop that crosses Traefik v2→v3, the snapshot-controller v1beta1→v1beta2 group-snapshot break (the etcd 3.5→3.6 jump comes later, within the 1.33 line at 1.33.11 — see § 1.33; 1.32 still ships etcd 3.5). Stage tests at each minor; don't skip.
- **Deprecations:** etcd v3.5 in use across the entire 1.31 series; the 3.6 transition does not happen until 1.33. Operators staying on 1.31 should expect no further etcd minor bumps on this branch.
- **Notable:**
  - **Correction (2026-09-15): the Ingress-Nginx field is NOT empty on the community build.** At `v1.31.14+rke2r1` it reads **`v1.13.4-hardened1`** with chart `rke2-ingress-nginx 4.13.400`. The `4.13.500` chart previously cross-referenced here belongs to the later **`+rke2r2` Prime rebuild** (2026-03-18), not to the community r1 — so the "empty field, look up the chart version" workaround was reading a Prime artifact to fill a gap that did not exist. Historically, packaged at 1.31.14+rke2r2: etcd v3.5.21-k3s1, containerd v2.1.5-k3s1, runc v1.3.3, CoreDNS v1.13.1, helm-controller v0.16.16; Ingress-Nginx version field **empty** in the published release notes (Prime-only build artifact tagged externally); cross-reference the chart version `rke2-ingress-nginx 4.13.500` rather than the packaged-components table.
  - No Traefik listed under packaged components (chart-only delivery in this minor; expected).
  - CNI floor at 1.31.14+rke2r2: Cilium 1.18.4, Calico 3.31.2, Flannel 0.27.4, Multus 4.2.4. Cilium 1.18.x is the ceiling for 1.31 — the Cilium 1.19 jump tracks with 1.33+.
