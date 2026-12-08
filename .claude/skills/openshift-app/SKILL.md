---
name: openshift-app
disable-model-invocation: true
description: >-
  Package applications for OpenShift deployment: container images (UBI, arbitrary
  UID, multi-stage builds), packaging formats (Helm, Kustomize, Operators, OLM v1),
  CI/CD (Tekton, ArgoCD, Shipwright, Conforma), security (SCC, PSA, supply chain,
  image signing, secrets), operations (Routes, probes, scaling, monitoring, storage),
  disconnected/air-gapped patterns, and critical gotchas. Also when an app
  "works on Kubernetes but fails on OpenShift" (SCC denied, random/arbitrary UID,
  permission errors). Covers OCP 4.14-5.0. NOT for cluster installation or
  infrastructure management.
---

# OpenShift Application Packaging

Package, build, secure, and deploy applications on OpenShift Container Platform
4.14-5.0. Covers container images, deployment manifests, CI/CD pipelines, security
hardening, operational patterns, and disconnected environments.

## Quick Decision Guide

| Task | Go to |
|------|-------|
| Build a container image for OpenShift | [Container Images](#container-image-essentials) below; `references/container-images.md` for Podman, ImageStreams, certification |
| Certify an image for the Red Hat Ecosystem Catalog (preflight, labels, recertification) | `references/container-images.md` (Red Hat Container Certification section) |
| Choose Helm vs Kustomize vs Operator | [Packaging Decision Matrix](#packaging-decision-matrix) below; `references/packaging-formats.md` for OLM v1 RBAC and certified charts |
| Fix SCC / permission errors | `references/security.md` (Restricted-v2 section) |
| Set up CI/CD pipeline | `references/cicd-gitops.md` |
| Harden supply chain (sign, attest, scan) | `references/security.md` (Supply Chain section) |
| Configure Routes, probes, scaling | `references/operations.md` |
| Deploy in air-gapped / disconnected env | `references/disconnected.md` |
| Migrate from DeploymentConfig | `references/gotchas.md` (DeploymentConfig section) |
| Understand OCP version breaking changes | `references/gotchas.md` (Version Timeline section) |

## Critical Gotchas (Read First)

### 1. Arbitrary UID -- The #1 "Works on K8s, Fails on OpenShift" Issue

OpenShift assigns a **random UID** from a namespace-specific range but always
sets **GID 0** (root group). Hardcoded `USER 1000` in Dockerfiles will fail
under `restricted-v2` SCC.

```dockerfile
# OpenShift-compatible Dockerfile pattern
FROM registry.access.redhat.com/ubi9/ubi-minimal:latest

COPY --chown=1001:0 app /app
RUN chmod -R g=u /app && \
    chgrp -R 0 /app

# Use 1001 as conventional non-root UID
# OpenShift ignores this and assigns its own UID, but vanilla K8s respects it
USER 1001
EXPOSE 8080
ENTRYPOINT ["/app/server"]
```

Key rules:
- **Files**: `chgrp -R 0 && chmod -R g=u` (mirror owner perms to root group)
- **Ports**: listen above 1023; for a lower port add `NET_BIND_SERVICE` to `capabilities.add` (the only capability restricted-v2 and PSS restricted allow back)
- **USER**: set to 1001 for portability, but leave `runAsUser` empty in pod spec
- **ENTRYPOINT**: always use exec form `["binary"]` (not shell form) for signal propagation
- **`/etc/passwd`**: if app needs username lookup, make it group-writable and use entrypoint to append dynamic entry
- **`/tmp`**: mount emptyDir if using `readOnlyRootFilesystem: true`

### 2. restricted-v2 SCC (Default Since OCP 4.11)

All authenticated users get `restricted-v2`. It enforces what K8s PSS restricted
does and adds namespace-assigned identity; the UID, fsGroup and SELinux rows are
what break K8s manifests:

| Field | restricted-v2 SCC | K8s PSS restricted |
|-------|--------------|-------------------|
| Capabilities | drop ALL; only `NET_BIND_SERVICE` may be added | same |
| allowPrivilegeEscalation | false | false |
| seccompProfile | `runtime/default` only | RuntimeDefault or Localhost |
| runAsUser | MustRunAsRange: assigned from the namespace range; a UID outside it is rejected | any non-zero; `runAsNonRoot: true` |
| fsGroup, SELinux | MustRunAs (namespace values) | not constrained |
| Volume types | configMap, csi, downwardAPI, emptyDir, ephemeral, PVC, projected, secret; 4.20+ adds `image` | same list, no `image` |

Minimum compliant securityContext (capabilities and allowPrivilegeEscalation
exist only at container level; a pod-level copy is an unknown field and never takes effect):
```yaml
spec:
  securityContext:            # pod level
    runAsNonRoot: true        # no runAsUser/fsGroup: OpenShift assigns from the namespace range
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    securityContext:          # container level
      allowPrivilegeEscalation: false
      capabilities:
        drop: ["ALL"]
```

PSA runs **in parallel** with SCCs. A pod must pass both. OpenShift auto-labels
namespaces with PSA levels matching the most privileged SCC available.

### 3. Helm 4 with Argo CD: 3.5+ and OpenShift GitOps 1.22+ render with Helm 4

| Argo CD line | Bundled Helm | OpenShift GitOps |
|---|---|---|
| 3.6.x | Helm 4 (4.3.2 at 3.6.4) | -- (no GitOps release ships 3.6 yet) |
| **3.5.x** | Helm 4 (4.2.1 upstream) | **1.22** (Argo CD 3.5.x, Helm 4.2.4; supports OCP 4.18-5.0) |
| 3.4.x | 3.19.4 | 1.21 (Argo CD 3.4.x; Helm 3.19.4, 3.19.5 from 1.21.4) |
| 3.3.x | 3.19.4 | 1.20 (Argo CD 3.3.2) |

**Upgrading Argo CD 3.4 → 3.5 (GitOps 1.21 → 1.22) can change your rendered
manifests with no chart or values change.** Helm 4.2 stopped copying a chart's
`null` defaults into the values, and keeps a nested `null` your values set when
the chart default is also `null`. A template that renders or iterates the map
(`toYaml`, `range`, `hasKey`) renders differently; a value that a `null` default
overrode on Helm 3 now applies, which shows as OutOfSync. Explicit `null` fields
of built-in kinds do not by themselves cause OutOfSync. Pre-render the charts
with Helm 4 and diff before the bump.
- **Plain-HTTP OCI registries break on Argo CD 3.5+**: set `--insecure-oci-force-http`
  on each such repo and on each OCI dependency repo.
- **`spec.source.helm.version: v3` is ignored on 3.5+**; Helm 4 renders regardless.

- **The web terminal's `helm` is Helm 4 from Web Terminal Operator 1.18 (oc 5.0.1);
  `helm3` is the Helm 3 binary.** Earlier operators ship Helm 3: v3.20.2 (1.17,
  OCP 4.22), v3.17.1 (OCP 4.19-4.21).
- **Helm 3 is security-fix only.** v3.22 (2026-09-10) was its final feature
  release; security patches end **2027-02-10**, and no Helm 3 release of any
  kind follows. OCP 5.0 deprecates the Helm v3 CLI; OCP 5.1 and later do not
  ship it. Migrate charts and pipelines to Helm 4 before then. Current patch
  releases: Helm 4.3.3 and 3.22.2 (security fixes).
- **Recommendation**: GitOps 1.21 / Argo CD 3.4.x renders with Helm 3. Moving
  to GitOps 1.22 / Argo CD 3.5 is the Helm 4 migration — do it deliberately,
  with a render diff, not as a side effect of an operator update.

### 4. DeploymentConfig Is Deprecated (OCP 4.14)

Use `Deployment` for all new work. For ImageStream triggers on Deployments:
```yaml
metadata:
  annotations:
    image.openshift.io/triggers: >-
      [{"from":{"kind":"ImageStreamTag","name":"myapp:latest"},
        "fieldPath":"spec.template.spec.containers[?(@.name==\"myapp\")].image"}]
```
Also set `lookupPolicy.local: true` on the ImageStream.

### 5. Cluster Removals That Break Apps on Upgrade

OpenShift SDN (removed 4.17: MTU drops 50 bytes, `100.64.0.0/16` and
`100.88.0.0/16` reserved), cgroup v1 (removed 4.19) and the EFK logging stack
(removed in Logging 6.0, no in-place migration): `references/gotchas.md`.

OCP 5.0 (GA 2026-11-03, Kubernetes 1.36; the `oc` 5.0 client) changes what a
publisher ships: the default Ingress Controller is HAProxy 3.2 (stricter request
and Host-header validation; `spec.haproxyVersion: "2.8"` defers it), new
installs run RHCOS 10.2, the Helm v3 CLI is deprecated, and OLM v1
`ClusterExtension.spec.serviceAccount` is ignored. Details:
`references/gotchas.md` (OCP 5.0 section).

## Readiness Check -- Done When Every Line Holds

Run against every image and every workload the app ships; one failure means
not done.

| Check | Command | Pass |
|---|---|---|
| Image runs as an arbitrary UID | `podman run --rm --user 1000770000:0 IMAGE` | starts; writes only to group-0-writable paths |
| No hardcoded UID/GID in manifests | `grep -rn -e runAsUser -e fsGroup -e runAsGroup <manifests>` | no hit, or `null` |
| Namespace passes PSA restricted | `oc label --dry-run=server --overwrite ns NS pod-security.kubernetes.io/enforce=restricted` | no warnings |
| Each pod admitted by the intended SCC | `oc get pods -o custom-columns=NAME:.metadata.name,SCC:.metadata.annotations.openshift\.io/scc` | `restricted-v2` (or an SCC granted on purpose) |
| UID came from the namespace range | `oc get pod NAME -o jsonpath='{.spec.containers[0].securityContext.runAsUser}'` | a value inside `openshift.io/sa.scc.uid-range` of the namespace; the manifest itself stays empty |
| No SCC denials | `oc get events -n NS --field-selector reason=FailedCreate` | no "unable to validate against any security context constraint" |
| Chart renders the same on Helm 3 and Helm 4 | `diff <(helm3 template ...) <(helm4 template ...)` | empty diff, or every difference explained |

## Container Image Essentials

### UBI Base Image Selection

| Variant | Size (~compressed) | Package Manager | Use Case |
|---------|-------------------|----------------|----------|
| `ubi9/ubi` | ~80 MB | dnf/yum | Builder stages, development |
| `ubi9/ubi-minimal` | ~36 MB | microdnf | Light runtime, need to install packages |
| `ubi9/ubi-micro` | ~12 MB | None | Production runtime (multi-stage required) |
| `ubi9/ubi-init` | ~80 MB | dnf/yum | systemd services (StopSignal: SIGRTMIN+3) |

**Recommendation**: UBI Micro for production runtime via multi-stage build.
UBI Minimal as builder stage. UBI Micro is preferred over `scratch` because
compliance scanners classify `scratch` images as unrecognizable.

UBI is freely redistributable without a Red Hat subscription.

**UBI 10** ships the same four variants under `registry.access.redhat.com/ubi10/`.
Keep FIPS workloads on `ubi9`: no RHEL 10 crypto module is FIPS-validated yet
(`references/container-images.md`, FIPS section).

### Multi-Stage Build Pattern

```dockerfile
# Stage 1: Build
FROM registry.access.redhat.com/ubi9/ubi-minimal:latest AS builder
RUN microdnf install -y --setopt=tsflags=nodocs --setopt=install_weak_deps=0 \
    golang && microdnf clean all
COPY . /src
WORKDIR /src
RUN CGO_ENABLED=0 go build -o /app/server ./cmd/server

# Stage 2: Runtime
FROM registry.access.redhat.com/ubi9/ubi-micro:latest
COPY --from=builder --chown=1001:0 /app/server /app/server
RUN chmod g=u /app/server
USER 1001
EXPOSE 8080
ENTRYPOINT ["/app/server"]
```

## Packaging Decision Matrix

| Format | When to Use | Limitations |
|--------|------------|-------------|
| **Helm** | Distribute to other teams/customers; values-driven config; OperatorHub Helm operators | Web terminal before 1.18 ships Helm 3, GitOps 1.22+ and the 1.18+ web terminal render with Helm 4 -- test charts on both; chart-verifier for certification |
| **Kustomize** | Same-team env overlays (dev/staging/prod); GitOps prerequisite | No templating logic; `oc apply -k` does NOT support `--enable-helm` |
| **Helm + Kustomize** | Dominant hybrid: Helm for packaging, Kustomize for env patches | Requires `--enable-helm` flag (only works in `kustomize build` or ArgoCD) |
| **Operator (Go)** | Stateful apps needing Day-2 ops (backup/restore/scaling); L3-L5 maturity | Complex to develop; Operator SDK CLI deprecation announced at OCP 4.16, **4.18 was the last OpenShift to ship it** — on 4.19+ install it yourself from upstream, which continues |
| **Operator (Helm)** | Simple operators for OperatorHub distribution | Limited to L1-L2 capability maturity |
| **OLM v1 ClusterExtension** | Install operators on OCP 4.18+ | 4.18-4.22: requires user-provided ServiceAccount + RBAC; 5.0: `serviceAccount` field deprecated and ignored; AllNamespaces only |
| **OpenShift Templates** | Legacy only (NOT recommended for new work) | Not portable to vanilla K8s; Template Service Broker removed in 4.4 |

### Helm on OpenShift -- Key Patterns

Detect OpenShift at template time:
```yaml
{{- define "mychart.isOpenshift" -}}
{{- if .Capabilities.APIVersions.Has "security.openshift.io/v1" -}}true{{- end -}}
{{- end -}}
```

Conditional Route vs Ingress:
```yaml
{{- if .Capabilities.APIVersions.Has "route.openshift.io/v1" }}
apiVersion: route.openshift.io/v1
kind: Route
{{- else }}
apiVersion: networking.k8s.io/v1
kind: Ingress
{{- end }}
```

SCC-compatible values (let OpenShift assign UIDs):
```yaml
securityContext:
  runAsUser: null    # Do NOT hardcode
  fsGroup: null      # Do NOT hardcode
  runAsNonRoot: true
```

See `references/packaging-formats.md` for OLM v1, Kustomize patterns, and
certified chart requirements.

## Additional References

| Reference | Contents |
|-----------|----------|
| `references/container-images.md` | UBI variants, multi-stage builds, arbitrary UID, certification, Podman, ImageStreams |
| `references/packaging-formats.md` | Helm on OCP, OLM v1 RBAC, Kustomize overlays, certified operators/charts |
| `references/security.md` | SCC/PSA, supply chain (Sigstore/RHTAS/Conforma), secrets (ESO/Vault), FIPS, compliance, NetworkPolicy |
| `references/cicd-gitops.md` | Tekton Pipelines, Chains, Pipelines-as-Code, ArgoCD Agent, Shipwright, image promotion |
| `references/operations.md` | Routes/TLS, probes, HPA/KEDA/VPA, monitoring, logging, storage, sidecars, serverless, multi-arch |
| `references/gotchas.md` | Version timeline (4.14-5.0), DeploymentConfig migration, SDN removal, networking changes |
| `references/disconnected.md` | oc-mirror v2, registry mirroring, OCI GitOps, Tekton bundles, OSUS upgrades, air-gap patterns |
