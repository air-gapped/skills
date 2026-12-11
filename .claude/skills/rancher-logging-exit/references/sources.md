# Sources — rancher-logging-exit

Freshened: 2026-12-09 — every row probed; the newest rancher-logging chart is still `+up4.10.0` (now with Rancher-built images, no fix); fork builds with the CVE backport exist but no chart references them.

Dated per-URL index backing this skill's factual claims. Freshen Mode probes each
row and stamps `Last verified`.

## Most recent freshen pass: 2026-12-09

- Rancher v2.16.0 GA 2026-11-30; patches 2.15.4 / 2.14.8 / 2.13.12 / 2.12.16 (2026-11-25). Their release notes and the Rancher advisories page name no logging-operator fix.
- Chart `+up4.10.0-rancher.27` (ob-team-charts commit 62d9ad4, "UnRC" 2026-11-23, imported to rancher/charts by PRs 9619-9622) is newest on release-v2.12 (`107.0.7`), v2.13 (`108.0.6`), v2.14 (`109.0.2`), v2.15 (`110.0.1`), v2.16 (`111.0.0`). Its `values.yaml` moves images from `rancher/mirrored-kube-logging-*` to `rancher/kube-logging-logging-operator:v4.10.0_rancher.1`, `rancher/kube-logging-config-reloader:v0.0.6_rancher.1`, `rancher/fluent-bit:v3.1.8_rancher.1`, `rancher/fluentd:v1.16-4.10_rancher.1`; `.26` (111.0.0) was withdrawn for a prerelease image dependency (charts PR 9706). `rancher-logging-crd` has no `resource-policy` keep in 111.0.0 either.
- Operator fork `rancher/kube-logging-logging-operator` (description: builds images "so that we have control over the dependencies for CVE remediation"): compare `4.10.0...v4.10.0_rancher.1` touches only build files (Dockerfile, Makefile, workflows, go.mod/go.sum) and no `pkg/` file. `v4.10.0_rancher.2` (tag 2026-12-07) adds a cherry-pick of upstream's escaping fix to `pkg/sdk/logging/model/render/fluent.go` plus `fluent_injection_test.go`; `_rancher.3` (2026-12-07) narrows the fluentd/syslog-ng Role on Secrets to get/list/watch. All three tags are on Docker Hub (`rancher/kube-logging-logging-operator`). The `.2` renderer equals 6.6.0's; 6.7.0's adds `TrimRight` of trailing newlines (#2255). No chart on any rancher/charts branch references `_rancher.2`/`.3`. What was not verified: image contents (only source tags read), whether the Docker Hub images were built from those tags.
- SUSE CVE page: state "Resolved" refers to the `govulncheck-vulndb` package only (SUSE-SU-2026:23625-1); last modified 2026-11-10; no logging-operator or rancher-logging package. NVD: `Deferred`, last modified 2026-10-24.
- Upstream: 6.9.0 (2026-09-17) still latest; fluentd v1.20.1 still latest.

## Earlier freshen pass: 2026-09-15

**Two watch-list triggers fired, and both strengthen the skill's case rather than weakening it.**

*Upstream moved past the floor:* logging-operator **6.8.0** (2026-08-11) is out. It carries a breaking change — a duplicate parser name now crash-loops the Fluent Bit DaemonSet — which is upstream's business, not Rancher's, but it widens the version distance this skill exists to describe.

*The Rancher chart line moved and still did not move upstream:* the newest rancher-logging chart is now **`110.0.0+up4.10.0-rancher.24`** (release-v2.15 and dev-v2.15), up from the `107.0.2`/`109.0.0` recorded below, with `108.0.x` and `109.0.1` in between across release-v2.13/14/15. **Every one of them is still `+up4.10.0`.** Six chart releases, a fork suffix that advanced from `-rancher.15` to `-rancher.24`, and the bundled upstream version unchanged. So as of 2026-09-15 Rancher still ships logging-operator 4.10.0 while upstream is at 6.8.0, and 4.10.0 remains below the 6.6.0 that patched CVE-2026-54680. No SUSE backport was found.

The chart-version numbers below are historical; re-read the branch listing rather than trusting them. What has not changed is the only thing the skill turns on: the `+upX.Y.Z` suffix.

## Historical — freshen pass 2026-07-22

Initial creation. Every row probed live 2026-07-22 (research pass: 9 agents over
2 rounds; rancher/charts chart internals read from local clone + release branches
via gh), same day the skill was authored.

**Freshen watch-list (things that would change this skill):** a SUSE advisory or
backport for CVE-2026-54680 · a rancher-logging rebase off 4.10.0 (check newest
`+upX.Y.Z` on release-v2.1{4,5,6} branches) · a formal deprecation/replacement of
rancher-logging · upstream releases past 6.7.0 (floor bump) · NVD publishing the
CVE.

## Primary sources

| Ref | URL | Grounds | Last verified | Pinned |
|---|---|---|---|---|
| GHSA-mjqf-28ph-426h | https://github.com/kube-logging/logging-operator/security/advisories/GHSA-mjqf-28ph-426h | CVE mechanics, CVSS 9.9, ≤6.5.2 affected / 6.6.0 patched, IMDS-theft example. Published 2026-07-29T17:01:29Z (`gh api /advisories/GHSA-mjqf-28ph-426h`, read 2026-12-11); 6.6.0 released 2026-06-08 (`gh release view 6.6.0`). Corrected 2026-12-11: the skill had dated the GHSA 2026-06-08, the release date | 2026-12-11 | — |
| rancher/charts branches | https://github.com/rancher/charts (release-v2.11…release-v2.16, dev-v2.1x; assets/rancher-logging) | chart-line enumeration per Rancher minor; all `+up4.10.0`; kube-gate annotations | 2026-12-09 | newest per branch 2026-12-09: v2.11 `106.0.8+up4.10.0-rancher.24`, v2.12 `107.0.7`, v2.13 `108.0.6`, v2.14 `109.0.2`, v2.15 `110.0.1`, release-v2.16 `111.0.0` (all `+up4.10.0-rancher.27`) |
| rancher-logging chart internals | rancher/charts `charts/rancher-logging{,-crd}/107.0.2+up4.10.0-rancher.15/` (+109.0.0 via gh) | values (images, disablePvc default, systemDefaultRegistry, loggingServiceAccountAnnotations), userroles.yaml RBAC aggregation, journald DaemonSet templates, windowsEnabled-gated nodeAgents, NO resource-policy keep in CRD chart; `_generic_logging.yaml` / `_generic_fluentbitagent.yaml` pin `spec.fluentd.image` + `configReloaderImage` and FluentbitAgent `spec.image` on the `<release>-root` CRs (re-read at 107.0.6 and 110.0.0) — upstream `logging_types.go`/`fluentd_types.go` @6.7.0 default only empty image fields ⇒ runbook step 6 unpin | 2026-12-09 | chart 107.0.2 / 109.0.0 / 110.0.0 |
| rancher/ob-team-charts | https://github.com/rancher/ob-team-charts | -rancher.N chart fork anatomy, package.yaml (`4.10.0-rancher.27`, image `v4.10.0_rancher.1`), issue #218 | 2026-12-09 | — |
| upstream releases | https://github.com/kube-logging/logging-operator/releases | 4.10.0 date, 5.0/5.3/6.0 breaking boundaries, 6.6.0/6.7.0 fix pair, air-gap image tables | 2026-12-09 | 6.7.0 image set read from the default-image constants at the tag (`logging_types.go`, `syslogng_types.go`, `extensionsconfig/config.go`): fluent-bit 5.0.5, pause 3.9, axosyslog **4.25.0**, metrics-exporter 0.0.15, eventrouter 1.0.0; operator-built images take the release version via `-ldflags -X ...v1beta1.Version` |
| 6.8.0 / 6.9.0 release notes | https://github.com/kube-logging/logging-operator/releases/tag/6.8.0 + /tag/6.9.0 | runbook header: duplicate parser name fatal from Fluent Bit 5.1.0 (6.8.0 "Breaking changes"), still on 5.1.2 in 6.9.0 (fluent-bit v5.1.1/v5.1.2 notes revert nothing); Rancher chart templates set no `customParsers` | 2026-12-09 | 6.9.0 latest (2026-09-17) |
| upstream chart @6.7.0 | https://github.com/kube-logging/logging-operator/tree/6.7.0/charts | crds/-dir skip semantics, logging-operator-crds subchart + `--skip-crds` guidance, CRD file sizes (828KB/557KB) | 2026-12-09 | tag 6.7.0 |
| CRD schema diff | rancher chart CRDs vs upstream 6.7.0 CRDs (local diff, research pass) | silent-pruning field list (sumologic, enhanceK8s, enabledNamespaces, nodeAgents); v1beta1 storage both sides | 2026-12-09 | 4.10-era vs 6.7.0 |
| upstream chart RBAC | kube-logging/logging-operator `charts/logging-operator/{values.yaml,templates/userrole.yaml}` @6.7.0 and @6.9.0; rancher-logging 107.0.6 `values.yaml` | upstream `rbac.createAggregatedEditClusterRole: true` + `createAggregatedAdminClusterRole: true` (write on flows/outputs/syslogng*) vs Rancher's `createAggregatedEditClusterRole: false` ⇒ install flag in runbook/entry-states, cr-compat §RBAC | 2026-12-09 | tags 6.7.0 / 6.9.0 |
| image-override fields | kube-logging/logging-operator@6.7.0 `pkg/sdk/logging/api/v1beta1/{fluentd_types.go,fluentbit_types.go}` json tags + `pkg/resources/{fluentd/statefulset.go,fluentbit/daemonset.go}` | airgap-prep.md §3 skeleton spellings (`image`, `configReloaderImage`, `scaling.drain.image`/`pauseImage`, `bufferVolumeImage`, `volumeModImage` — used only with `volumeMountChmod`; FluentbitAgent `bufferVolumeImage` only with `bufferVolumeMetrics`, `configHotReload.image` only with `configHotReload`) | 2026-12-09 | tag 6.7.0 |
| rancher-logging object names | kube-state-metrics `kube_{deployment,statefulset,daemonset}_created` on a running install; rancher-logging chart `templates/deployment.yaml`, `templates/loggings/rke2/daemonset.yaml` | runbook step 1/4 names: deployment `rancher-logging`, StatefulSet `rancher-logging-root-fluentd`, DaemonSet `rancher-logging-root-fluentbit`; journald DS `<release>-rke2-journald-aggregator` is a literal in the template | 2026-12-09 | — |
| StatefulSet/PVC naming | kube-logging/logging-operator pkg/resources/fluentd (4.10.0 vs 6.7.0) | `<logging>-fluentd` + `fluentd-buffer` stable ⇒ PVC preservation rule | 2026-12-09 | tags 4.10.0/6.7.0 |
| Renamed-Logging recovery | kube-logging/logging-operator@6.7.0 `pkg/resources/model/{repository.go,reconciler.go}` (Flows, ClusterOutputs and FluentbitAgents bind by `loggingRef` equality; same-`loggingRef` Loggings only get a `LoggingRefConflict` status problem), `pkg/sdk/logging/model/output/buffer.go` (buffer path `/buffers/<output id>.*.buffer`), `charts/logging-operator/templates/logging/logging.yaml` (chart Logging named after the release, gated by `logging.enabled`); https://docs.fluentd.org/buffer/file (file buffer chunks resumed on restart) | runbook §Recovery | 2026-12-09 | tag 6.7.0 |
| Rancher operator image fork | https://github.com/rancher/kube-logging-logging-operator (tags `v4.10.0_rancher.1/.2/.3`; compare vs tag `4.10.0`) + https://hub.docker.com/v2/repositories/rancher/kube-logging-logging-operator/tags | images not a stock mirror from chart `.27`; `.1` no renderer change, `.2` = escaping backport, `.3` = Secrets RBAC read-only; no chart references `.2`/`.3` | 2026-12-09 | tags .1 2026-11-19, .2/.3 2026-12-07 |
| Rancher fluentd / fluent-bit / config-reloader forks | https://github.com/rancher/kube-logging-fluentd, rancher/kube-logging-fluent-bit, rancher/kube-logging-config-reloader; Docker Hub `rancher/fluentd`, `rancher/fluent-bit`, `rancher/kube-logging-config-reloader` | image names/tags in chart `.27` (fluentd `v1.16-4.10_rancher.1`, fluent-bit `v3.1.8_rancher.1`, reloader `v0.0.6_rancher.1`, all pushed 2026-11-23) | 2026-12-09 | — |
| Axoflow Rancher-migration blog | https://axoflow.com/blog/get-the-latest-logging-operator-in-rancher | maintainer-endorsed release-secret strategy; historical 3.17 freeze precedent | 2026-12-09 (content 2023-09) | — |
| Rancher advisories page | https://ranchermanager.docs.rancher.com/reference-guides/rancher-security/security-advisories-and-cves | no logging CVE listed (negative evidence) | 2026-12-09 | — |
| SUSE CVE page | https://www.suse.com/security/cve/CVE-2026-54680.html | **now published** (created 2026-09-04, CVSS 9.9 critical). The "Released" status covers SUSE's `govulncheck-vulndb` tracking entry only — **no logging-operator/rancher-logging package backport is listed**, so the negative evidence for the operator itself still holds | 2026-12-09 | — |
| fluentd releases | https://github.com/fluent/fluentd/releases | "upstream at 1.20" staleness contrast with the bundled v1.16 | 2026-12-09 | v1.20.1 (2026-10-26) latest |
| NVD CVE-2026-54680 | https://nvd.nist.gov/vuln/detail/CVE-2026-54680 (API `services.nvd.nist.gov/rest/json/cves/2.0?cveId=`) | published 2026-07-29 from the GitHub CNA, `vulnStatus` Deferred, description names 6.6.0 as the fix | 2026-12-09 | — |
| rancher/rancher releases | https://github.com/rancher/rancher/releases (v2.12.0–v2.16.0; v2.16.0 GA 2026-11-30; patches v2.15.4/v2.14.8/v2.13.12/v2.12.16 2026-11-25) | no rancher-logging deprecation in release notes | 2026-12-09 | — |

## Community / secondary

| Ref | URL | Grounds | Last verified |
|---|---|---|---|
| eumel.de migration blog | https://k8sblog.eumel.de/2023/08/08/migrate-rancher-logging-en.html | annotation-size failure on client-side CRD apply (independent confirmation) | 2026-12-09 |
| Sylva MR 3577 | https://gitlab.com/sylva-projects/sylva-core/-/merge_requests/3577 | production coexistence/gradual-adoption pattern (2025) | 2026-12-09 |
| janeczku/rancher-v2-logging | https://github.com/janeczku/rancher-v2-logging | legacy management.cattle.io CRD cleanup | 2026-12-09 |
| fluent-bit CVE set | https://kb.cert.org/vuls/id/761751 + New Relic NR25-02 + Oligo writeup | five-CVE plugin mapping → default-config non-exploitability analysis; fixed-version triple 4.2 / 4.1.1 / 4.0.13 from the vendor post https://fluentbit.io/blog/2025/10/28/security-vulnerabilities-addressed-in-fluent-bit-v4.1-and-backported-to-v4.0/ (CERT names only 4.2.0) | 2026-12-09 |
| CVE-2019-12303 | historical Rancher advisory record | same-class precedent (project-owner fluentd config injection) | 2026-12-09 |
| upstream #2254/#2255, #1522 | github.com/kube-logging/logging-operator issues/PRs | 6.6.0 newline-password regression + fix; ghcr OCI 403s | 2026-12-09 |
