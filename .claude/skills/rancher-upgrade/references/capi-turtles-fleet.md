# capi-turtles-fleet.md — provisioning v2 (CAPI→Turtles) and Fleet across 2.11→2.16

**Grounded via per-`release-v2.X`-branch `gh` inspection of `rancher/charts` + release notes:
2026-05-30.** Re-ground specific chart/app versions at use time.

**2026-07-25 re-verification:** the Fleet per-minor mapping below is confirmed twice over — four live
stable lines (one per Rancher minor) plus v2.14.3's own image list pinning `fleet:v0.15.4`. Issue
states re-checked unchanged (#2176 MERGED, caprke2 #797 CLOSED). **The CAPI-contract and
chart-presence rows were NOT re-derived from the chart branches this pass** — re-ground those at use
time (`lifecycle.md` § Grounding).

**2026-12-07 re-verification:** the 2.15 and 2.16 rows come from each tag's `build.yaml` pins and release
image list (2.15.3: Turtles 0.27.4, Fleet 0.16.3, CAPI controller 1.13.3; 2.16.0: Turtles 0.28.0, Fleet
0.17.0, CAPI controller 1.14.4); `rancher-provisioning-capi` is absent from `release-v2.14` through
`release-v2.16`; CAPRKE2 `bootstrap/api` serves only v1beta1 and v1beta2.

## Embedded CAPI → Rancher Turtles timeline (definitive — from live chart branches)

| Rancher | embedded CAPI (`rancher-provisioning-capi` chart) | Rancher Turtles | CAPI contract |
|---------|---------------------------------------------------|-----------------|---------------|
| 2.11 | present (`…+up0.7.0`) | **absent** | embedded |
| 2.12 | present (`…+up0.8.0`) | **absent** | embedded |
| 2.13 | present (`…+up0.9.0`) | **introduced — Turtles v0.25.x** | v1.10.6 / **v1beta1** |
| 2.14 | **REMOVED** (chart 404 on `release-v2.14`, rancher/rancher#53291) | **only path — Turtles v0.26.x** | v1.12.x / **v1beta2** |
| 2.15 | removed | Turtles v0.27.x | v1.13.x / v1beta2 |
| 2.16 | removed | Turtles v0.28.x | v1.14.x |

So: embedded CAPI through **2.12**; **2.13** runs both (Turtles v0.25 introduced alongside);
**2.14** removes embedded CAPI entirely and runs Turtles **v0.26** with CAPI **v1beta2**. (Turtles
v0.26.0 ≈ 2.14.0 GA; **2.15** runs Turtles **v0.27** and **2.16** runs **v0.28**. Each Rancher tag pins its Turtles in
`build.yaml` `turtlesVersion` (v2.14.3 → 0.26.3, v2.15.3 → 0.27.4, v2.16.0 → 0.28.0); do not pull a v0.27 onto 2.14.) The
`rancher-provisioning-capi` chart being **404 on the
release-v2.14 branch** is the hard confirmation embedded CAPI is gone at 2.14.

## What this means at the 2.14 upgrade — and the real-vs-non-event test

- **Auto-migration:** the 2.13→2.14 upgrade migrates provisioning to Turtles automatically. A
  **startup warning fires if Turtles was previously disabled** → re-enable it first or v2prov
  (downstream provisioning) breaks. Pre-2.13 there is no longer any need to manually disable
  `embedded-cluster-api` / pre-clean webhooks (the docs dropped that step).
- **Is the migration a real event or a near-non-event?** Depends entirely on whether this Rancher
  actually provisions downstream clusters:
  ```bash
  kubectl get clusters.cluster.x-k8s.io -A          # populated → REAL migration (v1beta2 conversion + rollback hazard live)
  kubectl get clusters.provisioning.cattle.io -A    # any row name ≠ "local" → a downstream cluster
  kubectl get machines.cluster.x-k8s.io -A          # populated → CAPI is actually driving machines
  ```
  Empty `clusters.cluster.x-k8s.io` = standalone mgmt cluster: the chart/CRDs exist but there's
  nothing to convert, Turtles installs but manages nothing, and the v1beta2 rollback hazard is
  effectively absent. Don't over-weight the Turtles caveat for a standalone mgmt cluster.
- **One-way rollback hazard:** v1beta2 is a one-way contract — restoring a 2.13 backup after 2.14
  fails because v1beta2 CRs block dropping the v1beta2 CRD version. RKE2 etcd snapshot is the
  reliable rollback (see `prereqs-and-ordering.md`).
- **CAPRKE2 `v1alpha1` is gone at 2.14.** Turtles v0.25 (2.13) installs CAPRKE2 v0.21, which still
  serves it; Turtles v0.26 (2.14) installs v0.24, which does not. Before the 2.13→2.14 hop, rewrite
  any `bootstrap.cluster.x-k8s.io/v1alpha1` or `controlplane.cluster.x-k8s.io/v1alpha1` RKE2
  manifests (GitOps sources included) to `v1beta1`, and check that `status.storedVersions` on the
  four `rke2*` CRDs does not list `v1alpha1`. **CAAPF (Cluster API Addon Provider Fleet) disabled by
  default at 2.14.1** (turtles#2176) — where CAPI clusters were provisioned via CAAPF, set
  `features.use-caapf.enabled: true` before upgrading; standard (non-CAAPF) Fleet is unaffected. **CAAPF is unsupported at 2.16**: Turtles v0.28 drops the
  provider install from `rancher-turtles-providers` and absorbs its label sync, class-variable
  propagation and cross-namespace class references — migrate CAAPF-managed clusters (Turtles'
  CAAPF migration guide) before the 2.15→2.16 hop.

## Fleet per Rancher minor (grounded live from `release-v2.X` branches)

| Rancher | Fleet app version |
|---------|-------------------|
| 2.11 | **0.12.x** |
| 2.12 | **0.13.x** |
| 2.13 | **0.14.x** |
| 2.14 | **0.15.x** |
| 2.15 | **0.16.x** |
| 2.16 | **0.17.x** |

> Note: an earlier doc-only pass mis-derived this as "off by one" from a stale clone. The live
> release branches confirm the mapping above (and confirm the k8s-components-checker
> `compat/rancher.md` entries "Fleet 0.13 @ 2.12" and "0.15 @ 2.14" are CORRECT). Trust live
> `gh api repos/rancher/charts/contents/assets/fleet?ref=release-v2.X` over any cached/clone value.

- **Fleet Helm v3 → v4 at v0.15.0 / Rancher 2.14.** Because v0.15.0 also adopts Server-Side Apply,
  **drift correction can misbehave** — issue #4878, **fixed in Rancher 2.14.1**; interim workaround
  `correctDrift.force=true`. If GitOps/Fleet drift correction is in use, target **2.14.1+**, not the
  2.14.0 GA.
- HelmOps was promoted out of experimental (default-on) at Fleet 0.13.x / Rancher 2.12.
