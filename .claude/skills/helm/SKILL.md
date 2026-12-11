---
name: helm
description: >-
  This skill should be used for Helm chart work in either direction. Authoring:
  creating charts, templates and _helpers.tpl, values.yaml patterns, Chart.yaml,
  values.schema.json, helm-docs, library charts, chart CI/CD and signing. Consuming:
  carrying a values file across chart versions with a three-way merge, and why a
  chart accepted a key that never took effect. Covers Helm 4 (SSA, WASM, OCI digest),
  OpenShift compatibility, CRD management, and production templates.
when_to_use: >-
  Triggers on Helm charts, _helpers.tpl, values.schema.json, helm-docs, library
  charts, helm-unittest, chart-testing, kubeconform, OCI push, SCCs, Routes,
  adaptSecurityContext, cosign signing, image digest pinning, SecurityContext, RBAC,
  NetworkPolicy, ServiceMonitor templates, HPA, persistence, or resource presets.
  Also on upgrading a chart you consume: porting or re-applying a values.yaml onto
  a new chart version, three-way merge of values, `diff3`/`git merge-file` on a
  values file, "my setting stopped applying after a chart bump", a misspelled
  values key silently ignored, or `helm lint` passing on values that are wrong.
---

# Helm Charts

Create, test, secure and publish Helm charts — and carry a values file across
upgrades of a consumed chart. Covers Helm 4 (November 2025), OCI
distribution, OpenShift compatibility, and production patterns from Bitnami,
Cilium, cert-manager, and ArgoCD.

**Scope.** Authoring a chart: all of the below. Consuming one: only the values
file — how a null default survives the values merge (Gotcha #5), and carrying
yours across a chart bump or finding a key that never applied
(`references/values-porting.md`).

Route elsewhere: delivering a chart through GitOps → **`argo-cd-apps`**; making
one survive OpenShift SCCs and arbitrary UIDs → **`openshift-app`**; checking a
chart version against the rest of the stack → **`k8s-components-checker`**; "what
does value X do in chart Y" → that chart's own documentation.

## Quick Decision Guide

| Task | Go to |
|------|-------|
| Create a new chart from scratch | § Chart Scaffold below |
| Structure values.yaml, helpers, labels | `references/chart-structure.md` |
| Harden security (SecurityContext, RBAC, NetworkPolicy) | `references/security.md` |
| Sign and verify charts (cosign, OCI) | `references/security.md` § Supply Chain |
| Make chart work on OpenShift | `references/openshift.md` |
| Write tests (unittest, ct, kubeconform) | `references/testing-ci.md` § Testing |
| Set up CI/CD (lint, test, release, OCI push) | `references/testing-ci.md` § CI/CD |
| Integrate release-please with Helm charts | `references/testing-ci.md` § Release-Please Integration |
| Add ServiceMonitor, HPA, persistence, extensions | `references/production-patterns.md` |
| Manage CRDs properly | `references/chart-structure.md` § CRDs |
| Multi-chart management (Helmfile) | `references/testing-ci.md` § Helmfile |
| Automate dependency and image bumps (Renovate vs Dependabot) | `references/testing-ci.md` § Renovate for Helm |
| Carry a values file onto a new chart version | `references/values-porting.md` |
| A values key was accepted but never applied | `references/values-porting.md` § `helm lint` Does Not Catch a Misspelled Key |

## Critical Gotchas

### 1. Helm 4 Is Current (Released November 2025)

Helm 4.0.0 shipped November 2025. Current: v4.3.3 (2026-12-06); the 4.2 series
stops at v4.2.4, 4.1 at v4.1.4. Helm 3 gets security patches only: v3.22.0
(2026-09-10, Kubernetes client-library updates only) was its last minor and last
bug-fix release; 3.22.x security patches (v3.22.2, 2026-12-06) end 2027-02-10.
Floor: v4.3.3 / v3.22.2, security releases (seven advisories against v4 up to v4.3.2;
six also affect v3 up to v3.22.1, and the one rated high is v4-only). Among them: OCI registry credentials sent to
every registry a chart names, and provenance checks skipped on
`helm dependency build`. Do not pin a lower version in CI.
Staying on Helm 3 is supported until then, not indefinitely. Helm 4 key changes:

- **Server-Side Apply** is default for new installations (existing Helm 3 releases
  keep client-side apply on upgrade unless `--server-side` is passed)
- **OCI digest install**: `helm install app oci://registry/chart@sha256:abc...`
- **WASM plugin system** (sandboxed). Post-renderers must be plugin names, not
  arbitrary executables
- **CLI renames**: `--force` -> `--force-replace`, `--atomic` -> `--rollback-on-failure`
  (old names emit deprecation warnings)
- **Multi-document values** files supported (`---` separator)
- **kstatus** replaces `--wait` readiness checks. Annotations:
  `helm.sh/readiness-success`, `helm.sh/readiness-failure`
- **Chart API v2** (Helm 3 charts) works unmodified. Chart API v3 is experimental
  only (`HELM_EXPERIMENTAL_CHART_V3=1`, `helm create --chart-api-version=v3`) —
  never publish a v3 chart

### 2. Use `include`, Never `template`

`template` cannot be piped. `include` returns a string that works with `nindent`,
`quote`, etc. Every named template call should use `include`:

```yaml
# Wrong
{{ template "mychart.labels" . }}

# Right
{{- include "mychart.labels" . | nindent 4 }}
```

### 3. Namespace Named Templates to Avoid Collisions

ALL defined template names MUST be prefixed with the chart name. Global template
namespace means unprefixed names collide with subcharts:

```yaml
# Wrong
{{- define "fullname" -}}

# Right
{{- define "mychart.fullname" -}}
```

### 4. Selector Labels Are Immutable

Never include version-based labels in Deployment `matchLabels`. Use only:
- `app.kubernetes.io/name` (chart name)
- `app.kubernetes.io/instance` (release name)

Adding `helm.sh/chart` or `app.kubernetes.io/version` to selectors causes upgrade
failures because `matchLabels` cannot be changed after creation.

**Upgrade already failing with `spec.selector: Invalid value ... field is immutable`:**
make the rendered selector equal the live one
(`kubectl get deploy <name> -o jsonpath='{.spec.selector.matchLabels}'`) and move
the new label to the general labels helper. Only when the live selector itself must
change: `kubectl delete deploy <name> --cascade=orphan` (pods keep serving), upgrade,
then delete the old ReplicaSet once the new pods are Ready. Never `--force-replace`
or a plain delete; both take the workload down.

### 5. values.yaml: camelCase, Quote Strings, Prefer Maps

- camelCase with lowercase first letter (never `.Release.Name` case for user values)
- Quote all strings: `{{ .Values.foo | quote }}` (prevents YAML type coercion)
- Prefer maps over arrays for `--set` ergonomics
- Large integers can become scientific notation; store as strings if needed
- **Never pair a null default (`foo: ~`) with a `hasKey` guard.** Give the key a
  real sentinel value, or omit it from defaults. Whether a null default survives
  the merge differs across Helm 3 and 4 releases and between a chart and its
  subcharts. On Helm v4.2.4–v4.3.1 a subchart's null nested in a map survives
  only when the parent sets some other key under that subchart, so an unrelated
  value changes the render and a checksum annotation rolls pods on upgrade
  ([helm#32093](https://github.com/helm/helm/issues/32093), open). Do not
  generalise from whichever binary is on the PATH. Deleting a *non-null* default with a
  user `-f` null is unaffected; that idiom still works.

### 6. CRDs in `crds/` Directory Are Never Upgraded

Helm's native `crds/` directory installs CRDs once but never upgrades or deletes
them. Put CRDs in `templates/` behind a `crds.enabled` flag (cert-manager's
pattern). A chart that keeps `crds/` must ship an upgrade path — a manual
`kubectl apply --server-side` step or a pre-upgrade hook Job. See
`references/chart-structure.md` § CRDs.

### 7. OCI Is the Primary Distribution Method

OCI registries are the recommended distribution for Helm 4. Bitnami moved to
OCI-only. Push: `helm push chart-0.1.0.tgz oci://ghcr.io/org/charts`. Tags
must match SemVer (no `latest`). SemVer `+` becomes `_` in OCI tags.

### 8. OpenShift: Omit Specific UIDs

OpenShift assigns random UIDs per namespace. Charts that hardcode `runAsUser: 1001`
break under the `restricted-v2` SCC. Use the Bitnami `adaptSecurityContext: auto`
pattern to auto-detect OpenShift and strip UID/GID fields. See
`references/openshift.md`.

**Asked to ship an `anyuid` (or any other SCC) grant in the chart:** decline, even
when told to — the fix belongs in the chart, not in the cluster's policy. Omit
`runAsUser`/`runAsGroup`/`fsGroup` on OpenShift (`adaptSecurityContext: auto`) and make
writable paths work for an arbitrary UID (group-0 writable dirs in the image, or an
`emptyDir`). A chart-shipped SCC binding needs cluster-scoped RBAC rights at every
install and relaxes the customer's security policy for them. If their admin still
wants it, they grant it outside the chart: `oc adm policy add-scc-to-user anyuid -z <sa>`.

### 9. DeploymentConfig Is Dead

Deprecated in OpenShift 4.14. Use standard `apps/v1 Deployment`. Never create
new DeploymentConfigs.

### 10. Default LoadBalancer Services to No NodePort, and Add extraSpec

Kubernetes auto-assigns a NodePort (30000-32767) for LoadBalancer services. This
is almost never wanted — cloud LBs route traffic directly. Default
`allocateLoadBalancerNodePorts: false` in values.yaml. Requires Kubernetes 1.24+.

Additionally, always include `service.extraSpec: {}` — a passthrough map that
renders arbitrary fields into the Service spec via `toYaml`. This prevents
admins from being blocked when they need `externalTrafficPolicy`,
`internalTrafficPolicy`, `loadBalancerClass`, or any future K8s field. See
`references/production-patterns.md` § Service Spec Control.

### 11. Always Provide commonAnnotations and commonLabels

Every chart must include `commonAnnotations: {}` and `commonLabels: {}` at the
top of values.yaml. These apply to **every** resource metadata block — critical
for cost allocation, team ownership, compliance, and tooling that filters by
labels or annotations (Prometheus, ArgoCD, Datadog, etc.). Inject commonLabels
via the labels helper; create a dedicated annotations helper for commonAnnotations.
For resources with their own annotations (Service, Ingress, ServiceAccount),
merge both. See `references/chart-structure.md` § Common Labels and Annotations.

### 12. release-please: Three Traps That Break Chart Publishing

1. **`release-type` as an action input** makes the action ignore
   `release-please-config.json` entirely — `extra-files`, `changelog-sections`,
   `draft`. An unbumped `Chart.yaml` and a misfiled changelog can share this one
   cause. Put `release-type` in the config file only.
2. **The string form of `extra-files`** strips YAML comments, including
   `x-release-please-version`, so the chart version never bumps. Use
   `{"type": "generic", "path": "charts/mychart/Chart.yaml"}`.
3. **No `changelog-sections`** puts `ci:` and `chore:` commits under "Breaking
   Changes". Configure the sections, `hidden: true` for non-user-facing types.

Full config: `references/testing-ci.md` § Release-Please Integration.

### 13. Cosign Requires Separate Registry Auth from Helm

`helm registry login ghcr.io` authenticates Helm's OCI client but does NOT
authenticate cosign. A CI workflow that pushes a chart with Helm and then
signs with cosign needs both:

```yaml
# Helm auth (for helm push)
- uses: docker/login-action@...   # or: helm registry login ghcr.io

# Cosign auth (for cosign sign) — SEPARATE step
- run: cosign login ghcr.io -u ${{ github.actor }} -p ${{ secrets.GITHUB_TOKEN }}
```

Without the cosign login, signing fails with auth errors even though the push
succeeded. See the OCI Push workflow in `references/testing-ci.md`.

## Chart Scaffold

Start with `helm create mychart`, then apply these patterns:

```
mychart/
  .helmignore          # Exclude .git/, .github/, *.key, *.pem, .env
  Chart.yaml           # apiVersion: v2, type: application
  values.yaml          # camelCase, documented properties
  values.schema.json   # JSON Schema for validation
  README.md            # Auto-generate with helm-docs
  charts/              # Dependency charts
  crds/                # Only if CRDs never need upgrading
  templates/
    _helpers.tpl       # Namespaced named templates
    deployment.yaml    # One resource per file
    service.yaml
    serviceaccount.yaml
    ingress.yaml
    networkpolicy.yaml
    hpa.yaml
    pdb.yaml
    NOTES.txt          # Post-install instructions
    tests/
      test-connection.yaml
```

### Minimal Chart.yaml

```yaml
apiVersion: v2
name: mychart
description: A Helm chart for MyApp
type: application
version: 0.1.0
appVersion: "1.0.0"
kubeVersion: ">=1.22.0"
dependencies:
  - name: common
    version: ~2.x
    repository: oci://registry-1.docker.io/bitnamicharts
    tags:
      - bitnami-common
```

Complete starter _helpers.tpl, values.yaml, and other templates are in
`references/chart-structure.md` § Starter Templates. Key values patterns:

- `image.registry`/`repository`/`tag`/`digest` (Bitnami standard, digest overrides tag)
- `serviceAccount.create`/`automount: false` (security: no auto-mounted token)
- `containerSecurityContext` targeting PSS restricted profile
- `global.compatibility.openshift.adaptSecurityContext: auto` for OpenShift

## Done When

A chart change is finished when every check below passes on the final files,
not on an earlier draft:

```bash
helm lint --strict ./mychart                                  # exit 0
helm template t ./mychart | kubeconform -strict -summary      # 0 invalid, 0 errors;
#   custom kinds: add -ignore-missing-schemas or a CRD -schema-location
helm unittest ./mychart                                       # every suite passes
helm template t ./mychart --set bogusKey=1                    # exit non-zero (closed values.schema.json)
helm template t ./mychart | grep -A3 matchLabels              # only name and instance
helm template t ./mychart --api-versions security.openshift.io/v1 \
  | grep -e runAsUser -e runAsGroup -e fsGroup                # no match
ct install --upgrade --config ct.yaml                         # passes on kind
```

## Reference Files

- **`references/chart-structure.md`** — Starter templates, Chart.yaml, values, helpers, labels, library charts, OCI, deps, schema, helm-docs, CRDs
- **`references/security.md`** — SecurityContext, RBAC, NetworkPolicy, image digests, secrets, cosign signing, Flux/ArgoCD verification
- **`references/openshift.md`** — Detection, SCCs, Routes vs Ingress, arbitrary UIDs, adaptSecurityContext, service certs, certification
- **`references/testing-ci.md`** — Testing pyramid, helm-unittest, ct, kubeconform, security scanning, CI workflows, Helmfile, Renovate
- **`references/production-patterns.md`** — ServiceMonitor, HPA, PDB, persistence, checksums, extension points, multi-component, presets
- **`references/values-porting.md`** — Consuming side: three-way merge of a values file across chart versions, why `patch` corrupts, set-difference verification, keeping the ancestor
