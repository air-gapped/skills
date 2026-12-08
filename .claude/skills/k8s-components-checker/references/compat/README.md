# compat/ — per-component compatibility signal

One file per registry component. Each file carries **sifted** highlights from
whatever authoritative source the component publishes:

- Vendor support matrix pages (Cilium, cert-manager, Argo CD, NVIDIA GPU Operator, ECK)
- Official documentation (Harbor, GitLab, OpenEBS, Kyverno, KEDA)
- GitHub release notes (Traefik, Zalando, RKE2, Rancher)
- Wiki pages with per-version compatibility tables (Harvester)
- Helm `Chart.yaml` `kubeVersion:` constraints at release tags (Grafana Mimir)
- Cross-references from another component's release notes (Ceph from Rook)

The `truth_source_type` field in `references/components.md` says where the
*primary* signal lives. Freshen probes all sources listed in
`references/sources.md` for the component and reconciles findings — if the
matrix page says one thing and a recent release note contradicts it, the file
calls out the discrepancy with both citations rather than silently picking one.

Release ceilings and the Rancher/RKE2/Harvester pairings that can be read mechanically live in
`generated.json`, written by `scripts/compat.py sync` — never hand-edit it; see SKILL.md
§ Machine-owned data. These files are **read at use time** during a survey. They are **maintained at
freshen time** by `skill-improver freshen`.

## generated.json keys

| Key | What `sync` parses |
|---|---|
| `components.<c>.lines` | Every stable release, newest patch per line. Rancher and RKE2: community edition only; `top_tag` = newer Prime patch, `unclassified` = empty release body (edition unknown — never count it as community). `upcoming` = unreleased lines above the newest GA. |
| `edges.rancher_mgmt_k8s` | `kubeVersion` in `chart/Chart.yaml` at the Rancher tag — the k8s the Rancher management cluster may run. |
| `edges.rancher_provisions_rke2` | KDM `data.json` on `release-v2.X` — RKE2 versions that Rancher line can provision (min/max channel server version). |
| `edges.rancher_logging` | `catalog.cattle.io/kube-version` + `rancher-version` annotations in `rancher/charts` `index.yaml`. |
| `edges.rke2_bundles` | Component tables in the RKE2 release body (k8s, etcd, containerd, CNIs, ingress, charts). |
| `edges.harvester_embeds` | "Component Versions" table in the Harvester release body (embedded RKE2, Rancher, KubeVirt, Longhorn). |
| `edges.harvester_rancher` | SUSE per-line support matrix `…/harvester-vX-Y-x/` — the Rancher line that manages each Harvester line and the RKE2 versions its Node Driver provisions. The `all-supported-versions/` index lags the per-line pages. |
| `edges.gitlab_k8s` | GitLab chart `doc/installation/cloud/_index.md` at the newest chart tag: status + minimum GitLab per k8s minor; chart→GitLab from `version_mappings.md`. |
| `edges.k8s_windows.<c>.<line>` | Vendor k8s window, `[min, max]`: Cilium `compatibility.rst`, Argo CD `tested-kubernetes-versions.md`, Rook `prerequisites.md` (each at the line's tag); KEDA `keda-docs`, cert-manager `website` releases table, Kyverno `website` `version.ts`, ECK support-matrix CSV (`elastic.co/support/matrix`); NVIDIA version-pinned `platform-support.html`. `k8s: null` = not machine-readable for that line — the prose owns it. |


## File shape

```markdown
# <component-name> — compat (sifted from <primary source type>)

- **Primary source:** <URL>
- **Secondary sources:** <URLs, if any>
- **Truth source type:** `published_matrix` | `release_notes` | `chart_metadata`
- **Axis type:** `single` | `multi`
- **min_tracked_version:** <semver>     # default = current + prior 2 minors; operator override sticks
- **Last sifted:** YYYY-MM-DD            # stamped by `skill-improver freshen`
- **Last release-verified:** YYYY-MM-DD  # when version numbers were grounded vs `gh` releases (House Rule #8); omit while numbers are UNVERIFIED

## <version 1.X.0>

- **k8s floor:** <range, e.g. `1.27 – 1.31`>
- **Breaking:** <one-liner per breaking change; cite source if non-obvious>
- **CRD migrations:** <CRD version bumps that require conversion or manual steps>
- **Upgrade ordering:** <"must upgrade X before this"; "must upgrade this before Y">
- **Deprecations:** <APIs/flags/CRDs deprecated, with removal version if announced>
- **Cross-component:** <e.g. for Rook: "supports Ceph 18.2.x, 19.x"; for Ceph: "requires Rook ≥ 1.14">
- **Notable:** <anything else that would change a compat verdict>

## <version 1.Y.0>
...
```

Order versions newest → oldest. Trim entries below `min_tracked_version`.

## Sifting discipline

Include only what affects a compat verdict. Exclude:

- Feature additions that don't move the k8s floor and don't deprecate anything.
- Bug fixes that don't change observable behavior.
- Refactors, doc updates, internal cleanups.
- Performance improvements without API/floor changes.

If a section has no signal for a version, omit it. An empty `## <version>`
block is acceptable — the version is tracked, nothing relevant changed. Do not
fabricate signal to fill sections.

## Version grounding — no invented releases

Specific version numbers are the #1 fabrication risk in these files, in both
directions: sifting release notes into prose invents plausible patches, and a
"correction" from recall strikes real ones. Argo CD `v3.2.10`–`v3.2.12` are real
(the 3.2 line runs to `v3.2.12`, `argo-cd.md`); Harbor 2.15.x is a real line
above an older `releases/latest`.

Rules (full protocol: `references/version-verification.md`, House Rule #8):

- Distinguish **support windows** (k8s minor floors — durable, the registry's
  job) from **version specifics** (latest patch, newest minor, "CVE fixed in
  vX.Y.Z" — volatile, must be release-grounded).
- Only write a version number that appears in a **freshly fetched, uncontaminated**
  release listing. Derive "latest patch of minor X" by enumeration
  (`… | sort -V | tail -1`), never by extrapolation.
- **Never name a candidate version in a verification query** — a named guess
  biases you toward confirming it. **`releases/latest` is recency, not rank** (the
  most-recently-published / maintainer-pinned release, NOT the highest version):
  never reject a higher enumerated minor against it; enumerate per minor line and
  confirm a surprising tag with `gh release view <tag>`.
- Ground every "fixed-in vX.Y.Z" against that release's own notes
  (`gh release view <tag>`). If you cannot ground it, **omit the claim**.
- Stamp `Last release-verified:` when numbers were checked against `gh`; leave it
  off (and mark the numbers `UNVERIFIED`) when they were not.

## Multi-source reconciliation

When a component publishes both a matrix page and release notes (most do):

1. The matrix establishes the k8s-version support window.
2. Release notes refine with breaking-change, CRD-migration, deprecation, and
   ordering signal that the matrix omits.
3. If they disagree on a k8s minor: call out the discrepancy in the file with
   both citations. Do not silently pick one.

For `chart_metadata` components: `Chart.yaml`'s `kubeVersion:` is canonical for
the chart-version → k8s-version axis; release notes of the underlying app are
secondary for app-level breaking changes.

## Citation

When a verdict references a finding from one of these files, the source line
points at the exact `## <version>` block:

```
source: references/compat/cilium.md § 1.17.0
```

That citation is the contract — the line must exist, with the named signal.

## Maintenance

Files are touched by:

- `skill-improver freshen <skill>` — probes all sources, updates `Last sifted`,
  adds new versions, trims rows below `min_tracked_version`. Respects per-row
  operator overrides. **Must ground every version number against real releases
  (`references/version-verification.md`): enumerate-and-derive, never extrapolate
  a patch line, and never write a release it hasn't confirmed.**
- The operator, by hand, when adding a `min_tracked_version` override or when
  documenting a finding that freshen missed.

Do not hand-edit during a survey. Surveys are read-only against this directory.
