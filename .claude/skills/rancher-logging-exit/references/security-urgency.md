# Security detail — CVE-2026-54680 and the precise exposure statement

For convincing stakeholders with facts, not FUD. Claims below are checked against the sources in `sources.md`.

## The vulnerability

**CVE-2026-54680 / GHSA-mjqf-28ph-426h** (GHSA and NVD published 2026-07-29;
the fix shipped in 6.6.0 on 2026-06-08). CVSS **9.9 Critical**. Operator ≤6.5.2 writes
CRD- and Secret-provided string values into the rendered `fluent.conf`
**unescaped**; a value containing a newline terminates its directive and injects
arbitrary fluentd configuration — e.g. a `<match **>` block with `@type exec` —
arbitrary command execution in the aggregator pod. Hardening shipped in 6.6.0;
6.6.0's escaping broke legitimate newline-containing passwords (#2254), corrected
in 6.7.0 (#2255). **Deploy 6.7.0, not 6.6.0.**

## Why Rancher installs are affected with no fix

- Bundled operator: charts before `+up4.10.0-rancher.27` use
  `rancher/mirrored-kube-logging-logging-operator:4.10.0` (stock upstream mirror);
  `.27` charts use `rancher/kube-logging-logging-operator:v4.10.0_rancher.1`
  (image built from the `rancher/kube-logging-logging-operator` fork). The
  `_rancher.1` source differs from upstream 4.10.0 only in build files and
  dependencies — the renderer that writes fluent.conf is untouched, so it is
  affected like 4.10.0. The 4.x line is EOL upstream.
- Fork builds with the fix exist but are not shipped: `v4.10.0_rancher.2` cherry-picks
  upstream's escaping/validation commit (newline values quoted and escaped, newlines
  in names/tags/ids rejected); `v4.10.0_rancher.3` additionally narrows the fluentd
  and syslog-ng Role to read-only on Secrets. Both tags are on Docker Hub, and no
  chart in `rancher/charts` references either. No documented Rancher upgrade path
  or support statement covers pinning them by hand.
- The backport matches 6.6.0's renderer, not 6.7.0's: it lacks the
  trailing-newline trim (#2255), so a value or Secret ending in a newline gets
  quoted and escaped. Treat a pin as an interim measure at best; ≥6.7.0 stays the target.
- Chart-level conclusion: **no chart in `rancher/charts` ships a fixed operator**;
  SUSE's CVE page lists only its `govulncheck-vulndb` tracking entry, no
  rancher-logging/logging-operator package; Rancher Security Advisories lists
  nothing for logging/fluentd. Verified "affected, unfixed in shipped charts" — not
  "not affected". Re-read the newest chart's `image.tag` before repeating this.

## Who can trigger it (Rancher RBAC, from the shipped chart)

- `templates/userroles.yaml` ships ClusterRole `logging-admin` (verbs `*` on
  `flows`/`outputs`) with `rbac.authorization.k8s.io/aggregate-to-admin: "true"`,
  unconditional ⇒ **any user bound to k8s `admin` in any namespace — i.e. any
  Rancher project-owner — can create Flow/Output CRs** and is a potential
  trigger. `logging-view` (get/list/watch) aggregates to admin/edit/view.
- The operator chart's aggregated **edit** role is gated behind
  `rbac.createAggregatedEditClusterRole` (default **false**) ⇒ project-members
  (edit) are read-only by default. If someone flipped it: members are triggers
  too.
- Secrets referenced by Outputs (`valueFrom.secretKeyRef`) are a second injection
  surface — anyone who can write those Secrets.

## Blast radius of aggregator RCE

The fluentd pod in cattle-logging-system holds: every Output credential
(ES/S3/Splunk/Loki secrets mounted or env-injected) · the fluentd SA — the chart's
`loggingServiceAccountAnnotations` value exists precisely to attach IRSA /
Workload Identity cloud roles to it · node/IMDS access in cloud (the advisory
itself cites AWS IMDS credential theft) · all cluster log traffic in transit.

Historical rhyme: **CVE-2019-12303** — Rancher ≤2.2.3, project owners injecting
fluentd config to read files/execute commands in the fluentd container. Same
class, same privilege tier, seven years apart.

## fluent-bit 3.1.8 — be precise, don't overstate

Bundled fluent-bit 3.1.8 is version-in-range for the Nov-2025 five-CVE set
(CVE-2025-12969/12970/12972/12977/12978; fixed 4.0.13/4.1.1/4.2.0+). BUT the
default rendered pipeline is `tail input → kubernetes filter → forward OUTPUT
(client)`; the vulnerable plugins (in_docker, out_file, in_http/in_splunk/
in_elasticsearch, in_forward server) are not enabled — and the forward *listener*
runs on the fluentd side. Correct framing: **outdated component that should be
updated**, exploitable only if someone enabled a vulnerable input/output. The
config-injection CVE above is the load-bearing urgency argument; this one is
supporting evidence of staleness.

## Interim mitigations (if the migration must wait)

- Audit who holds project-owner (⇒ Flow/Output authorship) per cluster; treat
  Flow/Output create rights as sensitive.
- Ensure `rbac.createAggregatedEditClusterRole` stays false — and set it false
  on the upstream install too, where it defaults true (cr-compat.md §RBAC).
- Alert on Flow/Output/ClusterFlow/ClusterOutput mutations
  (audit log: group `logging.banzaicloud.io`) and on fluentd pod exec/spawn
  anomalies (Falco/Tetragon: `@type exec` children of fluentd).
- Strip cloud IAM annotations from the logging SA if not strictly needed.
- These reduce, not remove, the exposure — 6.7.0 removes it.
