# Gotchas and Migration Reference

## Table of Contents
- [Version Timeline (OCP 4.14-5.0)](#version-timeline-ocp-414-50)
- [DeploymentConfig Migration](#deploymentconfig-migration)
- [OpenShift SDN to OVN-Kubernetes](#openshift-sdn-to-ovn-kubernetes)
- [restricted to restricted-v2 SCC](#restricted-to-restricted-v2-scc)
- [Logging Stack Migration](#logging-stack-migration)
- [Common "Works on K8s, Fails on OpenShift" Scenarios](#common-works-on-k8s-fails-on-openshift-scenarios)
- [API Deprecations and Removals](#api-deprecations-and-removals)

---

## Version Timeline (OCP 4.14-5.0)

| Version | K8s | Key Breaking Changes / Features |
|---------|-----|--------------------------------|
| **4.14** | 1.27 | cgroup v2 default on fresh installs. OpenShift SDN deprecated. DeploymentConfig deprecated. |
| **4.15** | 1.28 | OVN-Kubernetes required for new installs (SDN still works on upgrades). Builds for OpenShift 1.0 GA. |
| **4.16** | 1.29 | cgroup v1 deprecated. IPTables API deprecated (warning events). SHA-1 certs disabled in ingress. FlowSchema v1beta2 removed. **Operator SDK CLI deprecation notice.** OLM v1 Tech Preview. Cluster Samples Operator deprecated. |
| **4.17** | 1.30 | **OpenShift SDN fully removed.** No K8s API removals. |
| **4.18** | 1.31 | **OLM v1 GA** (ClusterExtension; registry+v1 bundles, AllNamespaces install mode, no webhooks). **Last OpenShift planned to ship the Operator SDK CLI** — 4.19+ does not. oc-mirror v2 GA. Builds 1.6 (Buildpacks GA). UDN GA. ESO GA (4.20 operator). |
| **4.19** | 1.32 | **cgroup v1 removed.** RHCOS built as layered image. Image mode for OpenShift GA. Gateway API CRDs ship by default. |
| **4.20** | 1.33 | Pipelines 1.20. GitOps 1.18. In-place VPA beta (k8s 1.33). |
| **4.21** | 1.34 | **ClusterImagePolicy GA** (sigstore verification enforced by default for OCP releases). Needs Pipelines 1.22+, GitOps 1.19+, RHTAS 1.4+ (earlier minors do not list 4.21 support). RHADS-SSC 1.8. GA 2026-02-03. |
| **4.22** | 1.35 | GA 2026-06-09 (RHEA-2026:0449), CRI-O 1.35. JobSet controller GA for multi-Job orchestration. **Lazy image pulling** via a plug-in CRI-O architecture — containers start before the image is fully pulled, aimed at large AI/ML images. Dev Spaces 3.26–3.28. Headline items only — read the 4.22 release notes for the full list. |
| **5.0** | 1.36 | GA 2026-11-03 (RHEA-2026:4893); RHCOS 10.2 is the default for new installs. See the OCP 5.0 section below. |

OCP 5.1 and 4.23 exist only as early-candidate builds; a minor has shipped only
when its `stable-X.Y` update-graph channel carries versions.

### OCP 5.0: what an app publisher changes

| Area | 5.0 behaviour | Action |
|---|---|---|
| Ingress Controller | HAProxy 3.2 is the default (4.22 ran 2.8). Malformed request targets and commas in the Host header get HTTP 400; header/URI limits return 414/431; empty `OPTIONS` paths are no longer rewritten to `/`; passthrough Routes with consistent-hash affinity remap backends once | Retest Routes, CORS preflight handlers that match only `/`, and passthrough affinity. Cluster admins can defer with `IngressController.spec.haproxyVersion: "2.8"` (set it before the update) |
| Node OS | New installs use RHCOS 10.2; RHCOS 9.x is deprecated, removed in 5.3. A 4.x cluster upgraded to 5.0 keeps RHCOS 9.x until its nodes are moved, all at once; downgrade is unsupported. runC is deprecated, crun is required to move to 10.2 | Test images on both streams; for FIPS see `container-images.md` |
| Helm | Helm v3 CLI deprecated; not shipped in 5.1+ | Render charts with Helm 4 |
| OLM v1 | `ClusterExtension.spec.serviceAccount` is optional, deprecated and ignored: operator-controller installs with its own cluster-admin account. Default catalogs use the `v5.0` tag | Omit the field and the installer RBAC on 5.0 clusters; keep both for 4.18-4.22 |
| Gateway API | CRDs at v1.5.1 (CORS filter on HTTPRoute, stable ReferenceGrant) | Use `v1` ReferenceGrant |
| Mirroring | `ImageContentSourcePolicy`, oc-mirror v1 and `oc adm release mirror` are deprecated | Use IDMS/ITMS and oc-mirror v2 |
| Removed | Red Hat Marketplace catalog (4.22), kvc kernel-module feature, Node Observability Operator | Drop dependencies on them |
| Unchanged | restricted-v2 SCC (same fields, `image` volume allowed), DeploymentConfig still deprecated, Pod Security admission restricted enforcement still Tech Preview, no Kubernetes API removals | None |

---

## DeploymentConfig Migration

Deprecated since OCP 4.14. Only security/critical fixes. No removal date set.

### Features Without Direct Deployment Equivalent

| DeploymentConfig Feature | Replacement |
|-------------------------|-------------|
| Automatic rollbacks | Argo Rollouts (GitOps 1.9+) or Helm rollbacks |
| ImageStream change triggers | `image.openshift.io/triggers` annotation on Deployment |
| Lifecycle hooks (pre/post) | Resource Hooks in GitOps or Helm Chart Hooks |
| Custom deployment strategies | Deployments have rolling and recreate only; use Argo Rollouts for canary/blue-green |

### ImageStream Triggers on Deployments

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  annotations:
    image.openshift.io/triggers: >-
      [{"from":{"kind":"ImageStreamTag","name":"myapp:latest"},
        "fieldPath":"spec.template.spec.containers[?(@.name==\"myapp\")].image"}]
spec:
  template:
    spec:
      containers:
      - name: myapp
        image: myapp:latest  # Resolved by trigger
```

**Critical**: the ImageStream must have `lookupPolicy.local: true`:
```bash
oc set image-lookup myapp
```
Without this, OpenShift tries to pull from external registries instead of resolving
locally, causing ErrImagePull errors.

---

## OpenShift SDN to OVN-Kubernetes

SDN removed in OCP 4.17. Migration must happen before upgrading past 4.16.

### Breaking Changes

- **IP range conflicts**: OVN reserves `100.64.0.0/16` and `100.88.0.0/16`. Patch
  before migration if these conflict with existing networks.
- **MTU decrease**: 50 bytes smaller due to OVN overlay overhead. Requires interface
  reconfiguration.
- **Two node reboots**: approximately doubles upgrade time.
- **Egress changes**: `EgressNetworkPolicy` auto-converts to `EgressFirewall`.
  HTTP proxy and DNS proxy egress router modes are NOT supported in OVN -- only
  redirect mode works.
- **NetworkPolicy enforcement**: SDN didn't support egress or IPBlock in NetworkPolicy.
  OVN does. Existing policies that couldn't be enforced before now CAN be -- audit
  for unintended enforcement.

### Migration Steps

1. Verify no IP range conflicts with OVN reserved ranges
2. Plan for MTU adjustment
3. Audit egress router pods (convert to redirect mode)
4. Audit NetworkPolicies for egress rules that were previously unenforced
5. Perform migration (requires admin acknowledgment)
6. Verify two-reboot completion

---

## restricted to restricted-v2 SCC

### What Changed

| Aspect | restricted v1 | restricted-v2 |
|--------|--------------|---------------|
| Capabilities | Drop KILL, MKNOD, SETUID, SETGID | Drop ALL |
| allowPrivilegeEscalation | Allowed (true) | false (enforced) |
| seccompProfile | Unset/Unconfined OK | RuntimeDefault required |

### Impact

Workloads that:
- Set `allowPrivilegeEscalation: true` will be rejected
- Require capabilities beyond `NET_BIND_SERVICE` will be rejected
- Don't set seccompProfile will be rejected (if they also don't match the namespace range)

### Divergence Between Fresh Install and Upgrade

- **New clusters (4.11+)**: only `restricted-v2` granted to authenticated users
- **Upgraded clusters**: both `restricted` and `restricted-v2` available
- This means the same manifest may work on an upgraded cluster but fail on a fresh one

---

## Logging Stack Migration

### Logging 6.0 (EFK Completely Removed)

- **Elasticsearch**: removed -- use LokiStack (via Loki Operator)
- **Fluentd**: removed -- use Vector
- **Kibana/Curator**: removed -- use OpenShift console UI plugin
- **Logging 5.9 EOL**: November 2025

### Migration Steps

1. Deploy Loki Operator and create LokiStack
2. Deploy Vector collector alongside existing Fluentd
3. Configure ClusterLogForwarder (observability.openshift.io API group)
4. Run both stacks during log retention window
5. Verify log completeness in LokiStack
6. Remove Elasticsearch/Fluentd deployments

**NOT an in-place upgrade** -- parallel deployment required.

---

## Common "Works on K8s, Fails on OpenShift" Scenarios

### 1. Container Runs as Root

**Symptom**: CrashLoopBackOff, permission denied in logs.
**Cause**: Dockerfile has `USER root` or no USER directive; OpenShift assigns random UID.
**Fix**: `chgrp -R 0 && chmod -R g=u`, set `USER 1001`, leave `runAsUser` empty.

### 2. Privileged Port Binding

**Symptom**: Permission denied binding to port 80/443.
**Cause**: Ports < 1024 need `NET_BIND_SERVICE`; restricted-v2 drops ALL capabilities unless the container adds it back.
**Fix**: Listen on 8080/8443 and remap via Service/Route. When the port cannot change, add `NET_BIND_SERVICE` to the container's `capabilities.add` (restricted-v2 and PSS restricted both allow it).

### 3. Init Container chown

**Symptom**: Init container fails to fix permissions on volume.
**Cause**: Init containers run as same arbitrary UID under restricted SCC.
**Fix**: Fix permissions in Dockerfile, or use `fsGroup` in pod securityContext.

### 4. Nginx/Apache Default Config

**Symptom**: Crash on startup trying to bind port 80 or write to /var/cache/nginx.
**Fix**: Use unprivileged config (listen 8080), make cache dirs group-writable.

### 5. Hardcoded UID/GID

**Symptom**: `mkdir: cannot create directory: Permission denied`.
**Cause**: App assumes it runs as specific user (e.g., UID 1000).
**Fix**: Remove hardcoded UIDs; use `chgrp -R 0 && chmod -R g=u` pattern.

### 6. Community Helm Chart Defaults

**Symptom**: Chart install fails with SCC errors.
**Fix**: Override with `--set securityContext.runAsUser=null --set securityContext.fsGroup=null`.

### 7. Ingress Annotations Silently Ignored

**Symptom**: Features like rate limiting, proxy timeouts don't work.
**Cause**: nginx/traefik-specific annotations are ignored by OpenShift Router.
**Fix**: Use `haproxy.router.openshift.io/*` annotations or native Route objects.

### 8. Volume Mount Owned by root:root

**Symptom**: App can't write to PVC mount.
**Fix**: Use `fsGroup` in securityContext, or design app to create subdirectories.

### 9. /etc/passwd Lookup Fails

**Symptom**: App crashes with "no such user" for the container UID.
**Fix**: Make `/etc/passwd` group-writable + entrypoint script to append entry.

### 10. Helm chart cannot look up namespace UID range

**Symptom**: Hardcoded UIDs in chart don't match namespace allocation.
**Cause**: `openshift.io/sa.scc.uid-range` annotation can't be read during `helm template`.
**Fix**: Don't hardcode UIDs; use `null` and let OpenShift assign.

---

## API Deprecations and Removals

### OCP 4.16 (K8s 1.29)

- `flowcontrol.apiserver.k8s.io/v1beta2` removed for FlowSchema and
  PriorityLevelConfiguration. Migrate to `v1`.
- Upgrade from 4.15 to 4.16 requires manual administrator acknowledgment.

### OCP 4.17-4.18

No Kubernetes API removals.

### OCP 4.19 (K8s 1.32)

- `flowcontrol.apiserver.k8s.io/v1beta3` removed for FlowSchema and
  PriorityLevelConfiguration (PriorityLevelConfiguration has notable field
  changes). Migrate to `v1`.
- Every 4.18 → 4.19 upgrade requires manual administrator acknowledgment
  (gate added in 4.18.13).

### OCP 4.20

- `admissionregistration.k8s.io/v1beta1`, which 4.17-4.19 inadvertently served
  again, is removed. Move every manifest and client on that group-version to
  `v1`. Details: Red Hat KCS 7130599 (subscriber-only).

### OCP 4.21 - 5.0

No Kubernetes API removals (Red Hat KCS 6955985 lists each release's removals;
check it before every minor upgrade).

### Service Serving Certificates

The service CA certificate is valid for 26 months and auto-rotates at 13 months
remaining. If you don't upgrade your cluster during the grace period, manual
certificate refresh may be needed.
