# KEDA Operations — deploy, authenticate, observe, harden

## Contents
- [Deploy and upgrade](#deploy-and-upgrade)
- [Components and their jobs](#components-and-their-jobs)
- [Authentication deep dive](#authentication-deep-dive)
- [Observability](#observability)
- [Operator configuration](#operator-configuration)
- [Production hardening checklist](#production-hardening-checklist)

---

## Deploy and upgrade

### Helm (recommended)

```bash
helm repo add kedacore https://kedacore.github.io/charts
helm repo update
helm upgrade --install keda kedacore/keda \
  --namespace keda --create-namespace \
  --values values.yaml
```

Common values.yaml knobs:

```yaml
operator:
  replicaCount: 2            # 2 for HA with leader election
  name: keda-operator
  revisionHistoryLimit: 5

metricsServer:
  replicaCount: 2            # only 1 is "active" at a time (external.metrics API)
  useHostNetwork: false

webhooks:
  enabled: true
  failurePolicy: Ignore      # set to Fail for strict validation in prod

podIdentity:
  azureWorkload:
    enabled: false
    clientId: ""
    tenantId: ""
  aws:
    irsa:
      enabled: false
      roleArn: ""
  gcp:
    gcpWorkloadIdentity:
      enabled: false
      clientName: ""

env:
  - name: KEDA_RESTRICT_SECRET_ACCESS
    value: "true"
  - name: WATCH_NAMESPACE
    value: ""                # "" = all namespaces; or "team-a,team-b"
  - name: KEDA_SCALEDOBJECT_CTRL_MAX_RECONCILES
    value: "10"

resources:
  operator:
    requests: {cpu: 100m, memory: 100Mi}
    limits:   {cpu: 1, memory: 1Gi}
  metricsServer:
    requests: {cpu: 100m, memory: 100Mi}
    limits:   {cpu: 1, memory: 1Gi}
  webhooks:
    requests: {cpu: 100m, memory: 100Mi}
    limits:   {cpu: 1, memory: 1Gi}

# Leader-election tuning for stable clusters
additionalEnvVars:
  - {name: KEDA_OPERATOR_LEADER_ELECTION_LEASE_DURATION, value: "15s"}
  - {name: KEDA_OPERATOR_LEADER_ELECTION_RENEW_DEADLINE, value: "10s"}
  - {name: KEDA_OPERATOR_LEADER_ELECTION_RETRY_PERIOD, value: "2s"}
```

### YAML manifest install

Pin `KEDA_VERSION` to the release being installed and reuse it in both URLs so
the version never drifts between the full and core manifests:

```bash
KEDA_VERSION=2.21.1   # latest release; check github.com/kedacore/keda/releases
kubectl apply --server-side -f \
  "https://github.com/kedacore/keda/releases/download/v${KEDA_VERSION}/keda-${KEDA_VERSION}.yaml"
```

For environments that don't want the admission webhook:

```bash
kubectl apply --server-side -f \
  "https://github.com/kedacore/keda/releases/download/v${KEDA_VERSION}/keda-${KEDA_VERSION}-core.yaml"
```

### Upgrades

- **Minor (2.x → 2.y)**: Helm upgrade or `kubectl apply` the new manifest. CRDs
  are part of the chart; `--server-side` avoids CRD conflicts.
- **CRD changes**: check the release notes for new fields. No CRD-breaking
  changes in 2.x so far, but 2.20 added CRD-level validation markers (Minimum,
  MinLength, MinItems, Enum) and rejects ScaledObject names over 63 chars — a
  previously-accepted object can fail admission after the upgrade.
- **CVE patches**: stay within 2 minor versions of latest — but the critical
  CVE-2026-77524 (≤ 2.20.2) is fixed only in 2.21.0; see § Upgrade notes by version
  below for the audience migration it forces.
- **→ 2.20 events RBAC**: 2.20 records Kubernetes events via `events.k8s.io`
  instead of the core `events` resource. Custom/restricted RBAC must grant the
  operator `create`/`patch` on `events.k8s.io/events` *before* upgrading, or
  event recording breaks. Bundled manifests and the Helm chart already have it.

### Upgrade notes by version (2.19 → 2.21)

Latest stable is **v2.21.1** (2026-11-15), a patch with no breaking changes. Read
the 2.21 breaking changes in full before choosing a target. Install 2.21.1, not
2.21.0.

**2.21.1 closes GHSA-gr7g-84gh-82fg (medium, ≤ 2.21.0).** A principal with only
`create` on ScaledObjects could make the operator delete an unrelated HPA by
setting `advanced.horizontalPodAutoscalerConfig.name` to its name on a paused
ScaledObject. 2.21.1 manages a named HPA only when the ScaledObject owns it (or
ownership transfer is requested for the same workload); otherwise the HPA is left
untouched, the conflict shows in `Ready`, and the webhook rejects the object.
Also fixed in 2.21.1: Splunk Observability scaler ignored trigger `metricType`,
InfluxDB scaler masked query errors as an empty result (now an error), ArangoDB
connection leak, MySQL `sql.DB` leak on failed ping.

**Three medium advisories are fixed in 2.20.0 and hit every earlier release:**
webhook logs inline Vault tokens of `(Cluster)TriggerAuthentication` at info
level (≥ 2.12); unbounded read of a user-supplied Vault service-account token path
can OOM the operator (≥ 2.1); the `external` scaler caches its gRPC connection by
address only, so a tenant can inherit another tenant's TLS settings for the same
`host:port` (≥ 2.8). On ≤ 2.19, upgrading to 2.20+ closes them.

**Every release ≤ 2.20.2 is exposed to GHSA-637c-6jxx-4rwm (critical).** A
tenant with `create` on TriggerAuthentication + ScaledObject in its own
namespace sets `hashiCorpVault.address` to its own URL and receives the
operator's ServiceAccount token: cluster-wide Secret read, namespace admin →
cluster admin. Vault use is irrelevant. Fixed only in 2.21.0; no 2.20 backport.

**2.17.0–2.20.x with `boundServiceAccountToken` enabled are also exposed to
GHSA-chq8-57p6-5q76 (high).** Once the operator holds the opt-in
`serviceaccounts/token: create` binding, a tenant who can create
TriggerAuthentication + ScaledObject gets a bound token for any ServiceAccount
in its namespace and sends it to its own `metrics-api` URL. Fixed in 2.21.0.
Without that binding the install is not exposed.

**The fix breaks Vault Kubernetes auth and all `boundServiceAccountToken`
auth.** 2.21 defaults to `serviceAccountTokens.mode: enforce-audience`; a token
without an approved audience fails per scaler while the operator stays healthy.
Before upgrading: find TA/CTAs using `hashiCorpVault.authentication:
kubernetes` or `boundServiceAccountToken`; give each an audience the API server
rejects (chart: `hashiCorpVault.kubernetesAuth.audience` (default `vault`),
`operator.serviceAccountTokens.additionalAllowedAudiences`,
`permissions.operator.restrict.serviceAccountTokenCreationRoles[].audience`);
make the receiver accept it; upgrade chart and operator together. `legacy` mode
is the explicit insecure bypass. Steps: keda.sh/docs/2.21/migration/.

Also breaking in 2.21: **Temporal** `buildId`, `selectAllActive`,
`selectUnversioned` are removed — objects using them fail metadata parsing;
move to `workerDeploymentName` / `workerDeploymentBuildId`. **Azure
Pipelines** gains `scaleOnInFlight` (default `true`): queue length now counts
assigned, unfinished jobs; set `false` for 2.20 behaviour (ScaledJob: with
`scalingStrategy: accurate`).

#### From 2.19 or older: the 2.20 steps, before the upgrade

**1. Grant RBAC on `events.k8s.io` first.** v2.20.0 moved Kubernetes event
recording from the legacy core `events` resource to the **`events.k8s.io`** API
group, following the Kubernetes 0.35 dependency bump. If you run KEDA with
custom or restricted RBAC, grant the operator `create` and `patch` on
`events.k8s.io/events` **before upgrading**, or event recording fails. The
bundled manifests and Helm chart already carry it. Note v2.20.2 then had to
**restore** the core `""` API group as well (kedacore/keda#7922), because
client-go's legacy event broadcaster still needs it — so a hand-rolled Role
wants both.

**2. Four deprecated scaler fields were removed in v2.20.0**, and a manifest
still using them breaks:

| Scaler | Removed | Use instead |
|---|---|---|
| GCP PubSub | `subscriptionSize` | `mode` + `value` (kedacore/keda#7720) |
| Huawei Cloudeye | `minMetricValue` | `activationTargetMetricValue` (kedacore/keda#7436) |
| InfluxDB | `authToken` in `triggerMetadata` | `authToken` via `resolvedEnv` or `authParams` (kedacore/keda#7722) |
| IBM MQ | the `tls` setting | removed outright (kedacore/keda#6094) |

**Security:** GHSA-6w3m-4hhp-775q (medium, 2026-06-01) is a connection-string
parameter injection in the **PostgreSQL scaler**, affecting **≤ 2.19.x** and
patched in 2.20. If you use that scaler and are below 2.20, that is the upgrade
reason.

**Kubernetes compatibility is a tested window, not a floor.** KEDA tests N-2
minors: v2.21 covers **1.34–1.36**, v2.20 covers 1.33–1.35, v2.19 covers
1.32–1.34. Kubernetes 1.36 needs 2.21; 1.33 is out of 2.21's tested window.

#### Open defects worth knowing before you rely on a feature

- **Finalizers could wedge a namespace teardown** on ≤ 2.20.1
  (kedacore/keda#7950): bulk deletes left ScaledObjects in `Terminating`. Not
  reproduced on 2.20.2, no fix PR named. If it recurs, a manual `kubectl patch`
  removing the finalizer clears it.
- **CloudEventSource can deadlock the operator** with two or more sources
  registered (kedacore/keda#8039), while still passing its liveness probe.
  Unfixed through 2.21.1: the stale bot closed the issue, and the fix PR
  (kedacore/keda#8040) was closed unmerged.
- **A busy workload can be scaled to zero** on 2.20.0–2.21.1
  (kedacore/keda#8298, open): a scalers cache closed mid-poll (e.g.
  `useCachedMetrics: true` on `metrics-api`, or an HPA metrics request that times
  out) reads as inactive, so with
  `minReplicaCount: 0` a metrics outage longer than `cooldownPeriod` ends at 0
  replicas. Suspect this before retuning cooldown.

### Kubernetes version support

KEDA follows an N-2 support window (2.21 supports k8s 1.34–1.36; 2.20 supports
k8s 1.33–1.35). Check
`keda-docs/content/docs/<version>/operate/cluster.md` for the exact matrix.

---

## Components and their jobs

| Component | Deployment | Job |
|---|---|---|
| `keda-operator` | `deploy/keda-operator` in `keda` ns | Reconciles CRDs, polls triggers for `0↔1` decisions, creates/maintains HPAs and Jobs. |
| `keda-operator-metrics-apiserver` | `deploy/keda-operator-metrics-apiserver` | Serves the `external.metrics.k8s.io/v1beta1` API. HPA reads from it for `1↔N` scaling. |
| `keda-admission-webhooks` | `deploy/keda-admission-webhooks` | Validates ScaledObjects on create/update (dup target, HPA conflict, broken config). |

Only **one** component per cluster can own the `external.metrics.k8s.io`
APIService. If Datadog Cluster Agent or Prometheus Adapter has already claimed
it, KEDA's metrics-apiserver silently fails to serve metrics.

---

## Authentication deep dive

Five common auth patterns. Most real deployments combine two (e.g., a
`TriggerAuthentication` that uses pod identity plus reads one secret).

### 1. Static secret

Simplest. Store creds in a k8s Secret, reference with `secretTargetRef`.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: rabbitmq-credentials
  namespace: apps
stringData:
  amqp-host: amqp://user:pw@rabbit:5672/
---
apiVersion: keda.sh/v1alpha1
kind: TriggerAuthentication
metadata:
  name: rabbitmq-auth
  namespace: apps
spec:
  secretTargetRef:
    - parameter: host
      name: rabbitmq-credentials
      key: amqp-host
```

### 2. AWS IRSA

Preferred for EKS. Annotate the KEDA operator SA (or the target workload SA
when `identityOwner: workload`) with a role ARN; AWS STS handles the rest.

```yaml
apiVersion: keda.sh/v1alpha1
kind: TriggerAuthentication
metadata:
  name: sqs-irsa
spec:
  podIdentity:
    provider: aws
    roleArn: arn:aws:iam::123456789:role/keda-sqs-reader
    identityOwner: keda      # use the keda-operator SA's IRSA
```

KEDA operator SA needs:

```yaml
metadata:
  annotations:
    eks.amazonaws.com/role-arn: arn:aws:iam::123456789:role/keda-sqs-reader
    eks.amazonaws.com/sts-regional-endpoints: "true"
```

### 3. Azure Workload Identity

Replaces the deprecated `azure` pod identity v1.

```yaml
apiVersion: keda.sh/v1alpha1
kind: TriggerAuthentication
metadata:
  name: servicebus-wi
spec:
  podIdentity:
    provider: azure-workload
    identityId: <user-assigned-managed-identity-client-id>
```

Helm: `--set podIdentity.azureWorkload.enabled=true
--set podIdentity.azureWorkload.clientId=<client-id>
--set podIdentity.azureWorkload.tenantId=<tenant-id>`.

### 4. GCP Workload Identity

```yaml
apiVersion: keda.sh/v1alpha1
kind: TriggerAuthentication
metadata:
  name: pubsub-wi
spec:
  podIdentity:
    provider: gcp
```

KSA annotation: `iam.gke.io/gcp-service-account=sa-name@project.iam.gserviceaccount.com`.
Grant the GSA the minimum roles (e.g., `roles/pubsub.subscriber` for a Pub/Sub
scaler).

### 5. HashiCorp Vault

Pull per-scaler secrets from Vault. Kubernetes auth mode is preferred over
static tokens.

```yaml
apiVersion: keda.sh/v1alpha1
kind: TriggerAuthentication
metadata:
  name: vault-prom
spec:
  hashiCorpVault:
    address: https://vault.example.com
    authentication: kubernetes
    role: keda-reader
    mount: kubernetes
    credential:
      serviceAccount: /var/run/secrets/kubernetes.io/serviceaccount/token
    secrets:
      - parameter: bearer_token
        path: secret/data/prometheus
        key: token
        type: secretV2
```

KEDA needs `create serviceaccounts/token` permission for the kubernetes auth
mode. In Helm:
`permissions.operator.restrict.allowAllServiceAccountTokenCreation=true`.

### TriggerAuthentication vs ClusterTriggerAuthentication

Scope and secret-lookup rules — which namespace each kind reads secrets from,
and how `KEDA_CLUSTER_OBJECT_NAMESPACE` and `KEDA_RESTRICT_SECRET_ACCESS`
change that — are in `references/crds.md` → "Secret namespace rules".

### TLS for scalers

For mTLS (Kafka, private Prometheus, etc.), pass cert material through
`secretTargetRef`:

```yaml
secretTargetRef:
  - parameter: ca              # scaler-specific parameter name; see scaler doc
    name: kafka-tls
    key: ca.crt
  - parameter: cert
    name: kafka-tls
    key: tls.crt
  - parameter: key
    name: kafka-tls
    key: tls.key
```

The actual parameter names vary by scaler — check the scaler's `metadata`
struct for tls-related fields.

---

## Observability

### Prometheus metrics

KEDA operator exposes on `:8080/metrics`, metrics-apiserver on `:9022/metrics`
(or the port configured in Helm).

Key metrics:

- `keda_scaler_errors_total{scaler, scaledobject, namespace, scaler_id}` —
  cumulative scaler failures. Alert on sustained non-zero rate.
- `keda_scaler_metrics_value{scaler, scaledobject, namespace, metric}` —
  last-reported metric value per scaler.
- `keda_scaled_object_errors_total{scaledobject, namespace}` — reconciliation
  errors.
- `keda_resource_total{type, namespace}` — count of ScaledObjects/ScaledJobs.
- `keda_internal_scale_loop_latency_seconds` — how long the polling loop takes.

Example alert rules:

```yaml
- alert: KEDAScalerErrors
  expr: rate(keda_scaler_errors_total[5m]) > 0.01
  for: 10m
  annotations:
    summary: "KEDA scaler {{ $labels.scaler }} for {{ $labels.scaledobject }} is erroring"

- alert: KEDAMetricsAPIUnavailable
  expr: up{job="keda-operator-metrics-apiserver"} == 0
  for: 2m
```

### OpenTelemetry

KEDA 2.12+ emits OTel traces/metrics. Enable with Helm
`opentelemetry.operator.enabled=true` and point
`opentelemetry.collector.uri=<collector-endpoint>` at the collector. Useful for
tying KEDA decisions to downstream scaling latency. On 2.21.0 and 2.21.1 OTel metrics crash
the operator about daily (kedacore/keda#8282; fixed on main, not in a 2.21 patch,
so it ships with 2.22) — see
`troubleshooting.md` § Operator CrashLoopBackOff.

### Probing the external metrics API

```bash
# Is the APIService registered?
kubectl get apiservice v1beta1.external.metrics.k8s.io

# List all available external metrics
kubectl get --raw "/apis/external.metrics.k8s.io/v1beta1" | jq

# Get the value KEDA is currently serving for a specific ScaledObject
kubectl get --raw \
  "/apis/external.metrics.k8s.io/v1beta1/namespaces/apps/s0-prometheus-rps?labelSelector=scaledobject.keda.sh%2Fname%3Dorder-api" | jq
```

The metric name on the external API follows the pattern
`s<index>-<type>-<hash>` where `<index>` is the position of the trigger in
`spec.triggers`. Use the label selector
`scaledobject.keda.sh/name=<name>` to narrow it.

---

## Operator configuration

Key environment variables / flags (set via Helm `additionalEnvVars` or
manifest patches):

| Variable / flag | Default | Purpose |
|---|---|---|
| `WATCH_NAMESPACE` | "" | Empty = all namespaces. Comma-separated list restricts scope. |
| `KEDA_OPERATOR_LOG_LEVEL` | `info` | `debug` \| `info` \| `error`. Debug is noisy. |
| `KEDA_HTTP_DEFAULT_TIMEOUT` | `3000` ms | HTTP timeout for HTTP-based scalers (Prometheus, metrics-api). |
| `KEDA_HTTP_MIN_TLS_VERSION` | `TLS12` | `TLS10` \| `TLS11` \| `TLS12` \| `TLS13`. |
| `KEDA_RESTRICT_SECRET_ACCESS` | `false` | `true` limits secret reads to the keda namespace. Forces ClusterTriggerAuthentication for cross-ns secrets. |
| `KEDA_SCALEDOBJECT_CTRL_MAX_RECONCILES` | `5` | Max concurrent ScaledObject reconciles. Raise at scale (100+ ScaledObjects). |
| `KEDA_SCALEDJOB_CTRL_MAX_RECONCILES` | `1` | Same for ScaledJob. |
| `KEDA_CLUSTER_OBJECT_NAMESPACE` | (operator ns) | Override where ClusterTriggerAuthentication's secrets live. |
| `--kube-api-qps` (flag) | `20` | Kubernetes client QPS. Raise for large clusters. |
| `--kube-api-burst` (flag) | `30` | Kubernetes client burst. Raise alongside QPS. |
| `KEDA_HTTP_DISABLE_KEEP_ALIVE` | `false` | Disable HTTP keep-alive to event sources (troubleshooting). |
| `--enable-cert-rotation` (flag) | `true` | Auto-rotate webhook/metrics-server self-signed certs. |
| `--ca-dir` (flag, repeatable) | "" | Additional CA directories trusted by operator. Use for private CAs. |

### HTTP proxy

Set `HTTP_PROXY`, `HTTPS_PROXY`, `NO_PROXY` as env vars on **both** the
operator and the metrics-apiserver deployments. Applies to all HTTP-based
scaler calls.

### Multiple KEDA instances in one cluster

Not recommended. See `references/patterns.md` → "Per-namespace KEDA instances"
for when it is justified and the `external.metrics.k8s.io` ownership constraint
that limits it.

---

## Production hardening checklist

- [ ] Run 2+ `keda-operator` replicas with leader election (1 active, 1 warm).
- [ ] Run 2+ `keda-operator-metrics-apiserver` replicas (only 1 active, but
      shortens failover).
- [ ] `KEDA_RESTRICT_SECRET_ACCESS=true` enforced.
- [ ] Admission webhook `failurePolicy: Fail` (catch invalid CRs at submit).
- [ ] `securityContext`: `runAsNonRoot: true`, `readOnlyRootFilesystem: true`,
      `capabilities.drop: [ALL]`, `allowPrivilegeEscalation: false`.
- [ ] PodDisruptionBudget `minAvailable: 1` on operator and metrics-server.
- [ ] NetworkPolicy in `keda` namespace: allow apiserver→metrics-server:443;
      allow egress only to event sources; deny east-west.
- [ ] RBAC minimization — avoid `cluster-admin`. Review any chart overrides.
- [ ] ResourceQuota on each tenant namespace:
      `count/scaledobjects.keda.sh: "50"` to cap runaway CR creation.
- [ ] Audit policy rule matching `keda.sh` `create|update|delete` verbs.
- [ ] Alerts on `keda_scaler_errors_total` and
      `keda_scaled_object_errors_total` sustained > 0.
- [ ] Upgrade cadence — stay ≤ 2 minor versions behind latest.
- [ ] Limit who can create/modify `TriggerAuthentication` and
      `ClusterTriggerAuthentication` — these are capable of reading secrets
      and vault paths.
- [ ] Grafana dashboard on keda metrics (community dashboards exist; search
      "KEDA dashboard" on grafana.com).
