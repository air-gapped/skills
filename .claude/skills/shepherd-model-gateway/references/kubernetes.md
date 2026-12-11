# Kubernetes deployment — SMG

Deep-dive on K8s manifests, RBAC, label selectors, probes, ServiceMonitor, and HA for the gateway. Pairs with the YAML in `assets/`.

## The pattern: one Deployment+RBAC per model

The shape that works is **one Deployment + Service + ServiceAccount + Role + RoleBinding + ServiceMonitor + PDB per model**, keyed by a `model_id` label. Reasons:

- Per-model RBAC bounds the gateway's pod-watching to the namespace it cares about.
- Per-model PDB protects the gateway during node drains without affecting other models.
- Per-model HPA (or KEDA) lets you scale the inference fleet for one model without ripple.
- The `model_id` label is the discriminator everywhere — Service selector, gateway `--selector`, ServiceMonitor relabeling, dashboard variables.

The alternative is one multi-model gateway (IGW mode, turned on automatically by service discovery). It works when each selector matches exactly one model's pods.

The upstream project ships a Helm chart (`oci://ghcr.io/smg-project/charts/smg`): router Deployment, optional worker Deployments, RBAC, PDB, HPA, ServiceMonitor-ready metrics, optional PrometheusRule and Grafana dashboard ConfigMap, and Secrets for keys and history DB URLs. Use it, or hand-write the per-model shape below.

## Service discovery: how it actually works

The gateway `watch`es **Pods** directly — not Endpoints, not Services — using `--discovery-provider kubernetes` (legacy spelling `--service-discovery`). It filters Pods by label selector with **AND semantics** across all selector keys, registers a pod when it is Ready and drains it when it turns unready or terminates (`--drain-settle-secs`, default 5). Connection mode (HTTP or gRPC) is probed automatically per worker; HTTP wins when both answer, so use `grpc://` URLs when static.

Implications:

- Selecting a Pod via `--selector model_id=foo` works regardless of whether the Pod is in any Service.
- A pod running several engines lists their ports in the `smg.ai/worker-ports` annotation (`"8000,8001"`) and registers one worker per port; without it the pod registers at `--service-discovery-port`.
- SGLang workers answer `/server_info`; vLLM workers 404 it and register with `model_id` from `/v1/models`. Override with `--model-id-from namespace|label:<key>|annotation:<key>`.
- AND semantics: `--selector app=worker model_id=foo` requires *both* labels.
- Service discovery turns IGW (multi-model) mode on automatically.
- With discovery on, a worker that keeps failing health checks is removed and re-registered while its pod stays Ready (`--remove-unhealthy-workers=false` turns that off; static and API-added workers recover in place).
- PD vLLM workers: annotate pods with `smg.ai/kv-connector` (`nixl` or `mooncake`) because HTTP vLLM cannot report it; gRPC workers report it themselves.

## Required RBAC

Minimum permissions:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: smg-gateway
  namespace: sglang
rules:
  - apiGroups: [""]
    resources: ["pods"]
    verbs: ["get", "list", "watch"]
```

The gateway reads nothing else; `endpoints` and `services` verbs are not needed.

For **cluster-wide** discovery (gateway in one namespace, workers in others), use `ClusterRole` + `ClusterRoleBinding`. For per-namespace discovery, `Role` + `RoleBinding` + `--service-discovery-namespace <ns>`. The latter is least-privilege.

## CLI flags for K8s

| Flag | Default | Notes |
|---|---|---|
| `--service-discovery` / `--discovery-provider kubernetes` | `false` | Master switch; give one. |
| `--model-id-from` | unset | `namespace`, `label:<key>` or `annotation:<key>`. |
| `--router-selector key=value` | empty | Sibling router pods for mesh peering. |
| `--selector key=value` | empty | Repeatable. AND-combined. |
| `--service-discovery-port` | `80` | The port the gateway probes on each Pod IP. **Must match the worker's container port** — set this explicitly to your worker's port (e.g. `30000` for SGLang, `8000` for vLLM). |
| `--service-discovery-namespace` | unset = all namespaces | Unset watches cluster-wide and needs a ClusterRole; set it to use a namespaced Role. |
| `--prefill-selector`, `--decode-selector` | empty | PD mode only. |
| `--bootstrap-port-annotation` | `sglang.ai/bootstrap-port` | Pod annotation read for PD bootstrap port. |

## Several engines in one pod

Annotate the pod with `smg.ai/worker-ports: "12121,12122"`; discovery registers one worker per listed port. The annotation key is configurable (`--worker-ports-annotation`).

## Labels you should put on workers

Recommended convention:

```yaml
metadata:
  labels:
    app.kubernetes.io/name: inference-worker
    app.kubernetes.io/component: inference
    model_id: gemma-3-4b                          # the discriminator
    model-version: 2026-04-25                     # for blue/green
```

Gateway selects on `model_id=gemma-3-4b`. The other labels are for observability and Service routing. **`model_id` value must be stable across replicas** of the same model.

## Probes that work

### HTTP gateway

```yaml
livenessProbe:
  httpGet: {path: /health, port: http}
  initialDelaySeconds: 30
  periodSeconds: 10
  timeoutSeconds: 5
readinessProbe:
  httpGet: {path: /readiness, port: http}
  initialDelaySeconds: 10
  periodSeconds: 5
  timeoutSeconds: 3
```

`/readiness` answers 200 only while every worker role has enough healthy workers; `/health` answers 200 regardless. `--health-check-port` serves `/liveness`, `/readiness` and `/health` on a dedicated listener that a saturated gateway cannot starve; point probes there when the main port can back up.

Gateway startup is fast (Rust binary, no model loading), so 10-30s initial delays are sufficient.

### gRPC gateway

For gRPC probes, Kubernetes requires **numeric port numbers**, not named ports — this is a `kubelet` API constraint:

```yaml
readinessProbe:
  grpc:
    port: 8080            # numeric, NOT "http"
  initialDelaySeconds: 10
  periodSeconds: 5
```

If you use a named port, kubelet rejects the probe at admission.

## Worker probes

vLLM and SGLang both expose `/health`. Critically, vLLM's FastAPI app only binds **after** engine init, so:

- Connection refused → still booting (probe failure is correct).
- `200` OK → ready (live AND ready, single endpoint).
- `503` → engine crashed.

Configure `failureThreshold * periodSeconds > cold-load time`. For 8B models on a single GPU, ~2-5 min cold load. For 70B+ models, 8-12 min. SGLang worker example:

```yaml
livenessProbe:
  httpGet: {path: /health, port: http}
  initialDelaySeconds: 300         # 5 min — well past first /health-able state
  periodSeconds: 30
  timeoutSeconds: 10
  failureThreshold: 3
readinessProbe:
  httpGet: {path: /health, port: http}
  initialDelaySeconds: 120
  periodSeconds: 10
  timeoutSeconds: 5
  failureThreshold: 3
```

## ServiceMonitor with relabelings

If using Prometheus Operator, the ServiceMonitor needs to surface `model_id`, `pod`, and `node` so dashboards can group by them. Pattern:

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: smg-gateway
  namespace: sglang
spec:
  selector:
    matchLabels:
      app.kubernetes.io/name: smg-gateway
  endpoints:
    - port: metrics
      interval: 15s
      relabelings:
        - sourceLabels: [__meta_kubernetes_pod_label_model_id]
          targetLabel: model_id
        - sourceLabels: [__meta_kubernetes_pod_name]
          targetLabel: pod
        - sourceLabels: [__meta_kubernetes_pod_node_name]
          targetLabel: node
```

Apply the same relabeling to the worker ServiceMonitor so vLLM-side `vllm:*` metrics and gateway-side `smg_*` metrics carry the same `model_id` for joined queries.

## Service shape

Two flavors:

```yaml
# 1. Standard ClusterIP — clients hit one IP, Service load-balances among gateway replicas
apiVersion: v1
kind: Service
metadata:
  name: gateway
spec:
  type: ClusterIP
  ports:
    - {name: http,    port: 8080, targetPort: http}
    - {name: metrics, port: 29000, targetPort: metrics}
  selector: {app.kubernetes.io/name: smg-gateway, model_id: gemma-3-4b}

# 2. Headless — only useful if a sidecar wants to enumerate Pod IPs directly;
# rare for the gateway itself.
spec:
  type: ClusterIP
  clusterIP: None
```

ClusterIP for the gateway. Headless is for the *worker* Service when the gateway uses Pod-IP-direct addressing (which it does via service discovery).

## HA: multiple gateway replicas

Each gateway replica owns an independent radix tree (cache-aware policy) by default. Running 2+ replicas behind a Service without further config:

- HTTP traffic round-robins among gateway replicas (default Service behaviour).
- Each gateway sees only its own request stream → its radix tree reflects its own routing decisions.
- Two same-prefix requests landing on different gateways may pick different workers → cache miss.
- Older docs quoted a **10-20% cache hit reduction** for this.

Three mitigations, in increasing operational complexity. The third (`--enable-mesh`) is the only one that **actually shares state** across replicas (worker registry and cache-tree updates; not rate limits or circuit-breaker state); the first two work around the lack of sharing.

### Mitigation 1: single replica + PDB

Best cache locality. Brief unavailability during restarts (Rust binary, sub-second cold start). Default recommendation if 1-replica fits the SLA.

### Mitigation 2: `sessionAffinity: ClientIP`

Clients pin to a gateway, so the same prefix lands on the same gateway → same routing decision.

```yaml
apiVersion: v1
kind: Service
spec:
  type: ClusterIP
  sessionAffinity: ClientIP
  sessionAffinityConfig:
    clientIP:
      timeoutSeconds: 10800   # 3 hours
```

Fine for chat workloads where one user hits one gateway repeatedly. For uniform-load batch traffic, ClientIP affinity creates hot spots — disable it.

### Mitigation 3: `--enable-mesh` (gossip and CRDT sync across replicas)

Replicas form a SWIM gossip mesh (membership) and replicate state over a gRPC mesh port (default `39527`). No leader, no external store. The mesh does not steer client traffic; keep a Service or load balancer in front.

| Component | Synced? |
|---|---|
| Worker registry | **Yes.** A worker registered on only one router vanishes shortly after that router is marked down; register each worker on more than one router, or let discovery add it on all |
| `cache_aware` tree updates | **Yes**, best effort; dropped updates are not resent |
| Rate limits, sticky sessions, other policy state | **No**, per replica |
| Circuit-breaker state | **No**, per replica |
| History backend (`/v1/responses`, `/v1/conversations`) | **No.** Use `--history-backend redis|postgres|oracle`; see `references/history.md` |

#### CLI surface

```
--enable-mesh
--mesh-server-name <name>        # unique per pod, non-empty, no ":"
--mesh-host <ip>                 # bind IP; never a hostname
--mesh-advertise-host <ip>       # routable IP; required when --mesh-host is 0.0.0.0
--mesh-port 39527
--mesh-peer-urls IP1:port [IP2:port ...]   # static bootstrap peers
--router-selector key=value      # Kubernetes discovery of sibling routers (with --service-discovery)
--mesh-tls-ca-cert / --mesh-tls-cert / --mesh-tls-key   # all three or startup fails
```

`--mesh-host`, `--mesh-advertise-host` and `--mesh-peer-urls` take **IP addresses**; hostnames and `grpc://` URLs fail at startup. The mesh port is plaintext and unauthenticated unless the TLS flags are set: restrict it with a NetworkPolicy as well.

#### Recipe — Kubernetes discovery of routers

Give each router pod a label (for example `app.kubernetes.io/component: router`), expose the mesh port, and pass the pod IP from the downward API:

```bash
smg launch \
  --service-discovery --selector model_id=<name> --service-discovery-namespace <ns> \
  --enable-mesh --mesh-host 0.0.0.0 --mesh-advertise-host "$POD_IP" --mesh-port 39527 \
  --mesh-server-name "$POD_NAME" \
  --router-selector app.kubernetes.io/component=router \
  ...
```

Each peer's mesh port is read from its `sglang.ai/mesh-port` annotation, else this router's `--mesh-port`. The ServiceAccount needs `get, list, watch` on pods (already granted for worker discovery).

#### Recipe — static `--mesh-peer-urls`

Set `--mesh-server-name` per pod: a random `Mesh_xxxx` name per restart reshuffles rate-limit hash-ring positions. Resolve a peer's pod IP first (an init container reading a headless Service) and pass that IP.

```bash
# Pod 0 (10.42.1.10); later pods bootstrap through it
smg launch --enable-mesh --mesh-host 0.0.0.0 --mesh-advertise-host 10.42.1.10 \
  --mesh-server-name gateway-0 ...
# Pod 1 (10.42.1.11)
smg launch --enable-mesh --mesh-host 0.0.0.0 --mesh-advertise-host 10.42.1.11 \
  --mesh-server-name gateway-1 --mesh-peer-urls 10.42.1.10:39527 ...
```

## PDB

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: gateway
spec:
  maxUnavailable: 1
  selector:
    matchLabels:
      app.kubernetes.io/name: smg-gateway
      model_id: gemma-3-4b
```

For a 1-replica gateway, set `minAvailable: 0` and accept brief unavailability during node drains. For 2+, `maxUnavailable: 1` keeps at least one available.

## Resource requests/limits

The gateway is light — a few hundred MB of RAM, low CPU. Measured on a small deployment:

```yaml
resources:
  requests: {memory: "768Mi", cpu: "100m"}
  limits:   {memory: "1Gi",   cpu: "500m"}
```

For high-throughput deployments (>5k req/s), bump to 2 vCPUs and 4 GiB. The gateway is mostly waiting on workers, so CPU saturation is rare except during heavy tokenization.

## Image and tag selection

```yaml
image: lightseekorg/smg:<x.y.z>   # no "v" prefix; pin an exact version
```

Do not use `:latest`: it can trail the newest release. Engine-bundled images live at `ghcr.io/smg-project/smg:<smg-version>-<engine>-<engine-version>`. The old `lmsysorg/sgl-model-gateway` image is frozen at `v0.3.2`.

## Network policy

If your cluster runs NetworkPolicy:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: gateway-allow
spec:
  podSelector:
    matchLabels: {app.kubernetes.io/name: smg-gateway}
  policyTypes: [Ingress, Egress]
  ingress:
    - {from: [{namespaceSelector: {matchLabels: {ingress: allowed}}}], ports: [{port: 8080}]}
    - {from: [{namespaceSelector: {matchLabels: {kubernetes.io/metadata.name: monitoring}}}], ports: [{port: 29000}]}
  egress:
    - {to: [{podSelector: {matchLabels: {app.kubernetes.io/name: inference-worker}}}]}  # to workers
    - {ports: [{port: 53, protocol: UDP}, {port: 53, protocol: TCP}]}                 # DNS
    - {to: [{namespaceSelector: {matchLabels: {kubernetes.io/metadata.name: kube-system}}}], ports: [{port: 6443}]}  # kube-apiserver for service discovery
```

The kube-apiserver egress is essential — service discovery does `watch Pods` against the API server.
