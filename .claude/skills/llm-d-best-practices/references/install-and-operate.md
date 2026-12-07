# Install and operate

## Contents
- [Shape of an install](#shape-of-an-install)
- [Install flow (v1.1)](#install-flow-v11)
- [Chart values that matter](#chart-values-that-matter)
- [Gateway choice](#gateway-choice)
- [Air gap: images to mirror](#air-gap-images-to-mirror)
- [Verify images](#verify-images)
- [EPP availability, probes, drain](#epp-availability-probes-drain)
- [Model-server probes](#model-server-probes)
- [Sizing](#sizing)
- [Hardening](#hardening)

## Shape of an install

| Piece | Where it comes from |
|---|---|
| `InferencePool` CRD (`inference.networking.k8s.io/v1`) | GAIE `v1-manifests.yaml` at `GAIE_VERSION` (v1.6.2) |
| `InferenceObjective`, `InferenceModelRewrite` (`llm-d.ai`) | router release asset `manifests.yaml` at `ROUTER_RELEASE_VERSION`; needed for flow control, agent-substrate and async multitenant guides |
| Gateway API CRDs | gateway mode only (`GATEWAY_API_VERSION` v1.7.0) |
| LWS + DisaggregatedSet | P/D, wide-EP and coordinator guides (`LWS_VERSION` 1.1.0) |
| EPP (+ Envoy sidecar in standalone mode) | chart `oci://ghcr.io/llm-d/charts/llm-d-router-standalone` or `llm-d-router-gateway`, version `v1.1.0` |
| Model servers | `kubectl apply -k guides/<guide>/modelserver/<accelerator>/<engine>/...` overlays |

The release name must equal `GUIDE_NAME`: the InferencePool selector and Service
names derive from it. Pins live in `guides/env.sh`; it aborts when the
accelerator/engine pair has no overlay. GAIE's own Helm chart is no longer used
(CRDs only). On GKE, check for GKE-managed GAIE CRDs before applying the GAIE manifests.

Guides (`release-1.1`): optimized-baseline, precise-prefix-cache-routing,
pd-disaggregation, coord-disaggregation, wide-ep, tiered-prefix-cache,
hyperconverged-cephfs, p2p-kv-cache-sharing, flow-control, turn-priority-fairness,
predicted-latency-routing, multi-model-routing, multi-cluster-routing (experimental),
workload-autoscaling, thunder-agent, agent-substrate (experimental), agentic-api,
batch-serving, multimodal-serving, omni-serving, rollouts, no-kubernetes-deployment.
Each `guide.yaml` has a `support:` matrix: "validated" lanes run nightly E2E,
"community" lanes do not. DRA overlays (Intel XPU, Rebellions NPU) need Kubernetes 1.34+.

## Install flow (v1.1)

```bash
git clone https://github.com/llm-d/llm-d.git && cd llm-d && git checkout release-1.1
export REPO_ROOT=$(realpath $(git rev-parse --show-toplevel))
export GUIDE_NAME=optimized-baseline NAMESPACE=llm-d-optimized-baseline
export ACCELERATOR_TYPE=gpu MODEL_SERVER=vllm INFRA_PROVIDER=base MODEL=Qwen/Qwen3-32B
source ${REPO_ROOT}/guides/env.sh
kubectl apply -f https://github.com/kubernetes-sigs/gateway-api-inference-extension/${GAIE_URL}/v1-manifests.yaml
kubectl create secret generic llm-d-hf-token --from-literal="HF_TOKEN=${HF_TOKEN}" -n ${NAMESPACE}
export ROUTER_BASE_VALUES=${REPO_ROOT}/guides/recipes/router/base.values.yaml
export ROUTER_VALUES=${REPO_ROOT}/guides/${GUIDE_NAME}/router/${GUIDE_NAME}.values.yaml
# standalone (Envoy sidecar in the EPP pod; default)
helm install ${GUIDE_NAME} ${ROUTER_STANDALONE_CHART} -f ${ROUTER_BASE_VALUES} -f ${ROUTER_VALUES} \
  -n ${NAMESPACE} --version ${ROUTER_CHART_VERSION}
# or gateway mode
helm install ${GUIDE_NAME} ${ROUTER_GATEWAY_CHART} -f ${ROUTER_BASE_VALUES} -f ${ROUTER_VALUES} \
  --set provider.name=${GW_PROVIDER_NAME} --set httpRoute.create=true \
  --set httpRoute.inferenceGatewayName=llm-d-inference-gateway -n ${NAMESPACE} --version ${ROUTER_CHART_VERSION}
```

`GW_PROVIDER_NAME`: `none`, `gke`, `agentgateway`, `istio`. On GKE, `none` renders no
HealthCheckPolicy → backends unhealthy → 503.

## Chart values that matter

All values sit under `router.*` (both charts alias the `routerlib` subchart).

| Value | Use |
|---|---|
| `router.epp.image.{repository,tag,digest}` | `digest: sha256:...` pins and ignores the tag (v1.1). Chart default tag is `main`: always set the tag or digest |
| `router.epp.pluginsConfigFile` + `router.epp.pluginsCustomConfig.<file>` | the EndpointPickerConfig text; `router.epp.pluginsConfig` = structured form (needed for hot reload) |
| `router.epp.watchConfigFile` | hot reload of scheduling profiles (v1.1; `references/epp-config.md`) |
| `router.epp.flags.<flag>` | any EPP flag, e.g. `allow-experimental-plugins`, `ha-enable-leader-election`, `v` |
| `router.epp.replicas`, `router.epp.haMode`, `router.epp.crossReplica` | HA mode; replicas > 1 auto-enables leader election unless `haMode: all-active`, crossReplica, priority routing or GKE preferred backends |
| `router.epp.podDisruptionBudget`, `router.proxy.podDisruptionBudget` | opt-in PDBs |
| `router.epp.autoscaling.*` | HPA for the EPP; requires active-active |
| `router.modelServers.{matchLabels,type,protocol,targetPorts}` | pool membership; `type` = `vllm`/`sglang`/`triton-tensorrt-llm`/`trtllm-serve`/`triton`; `protocol` `http`/`grpc`; ranks on separate ports listed in rank order |
| `router.inferencePool.failureMode` | `FailOpen` (default): EPP down → gateway load-balances without EPP logic |
| `router.proxy.{proxyType,failOpen,upstreamIdleTimeout,extraRoutes,mode}` | standalone proxy: `envoy` or `agentgateway`; `failOpen: true` default (agentgateway has no fail-open) |
| `router.tokenizer.{enabled,flavor,modelName,image}` | render sidecar (`vllm launch render`); chart default image `vllm-openai-cpu:v0.31.0`: set it to the model-server vLLM release |
| `router.monitoring.prometheus.{enabled,auth.enabled}` | `auth.enabled: false` renders no cluster-scoped TokenReview/SubjectAccessReview RBAC |
| `router.tracing.*`, `router.latencyPredictor.*` | `references/observability.md`, `references/flow-control.md` |

`guides/recipes/router/base.values.yaml`: EPP requests 4 CPU / 8Gi, limit 16Gi, `v: 2`;
Envoy `--concurrency 8`.

## Gateway choice

| Mode | When |
|---|---|
| Standalone (Envoy sidecar, default) | no Gateway API controller, or simplest path; supports priority-routing failover |
| Gateway chart + `istio`, `agentgateway`, `kgateway`, `envoy-ai-gateway`, `nginx-gateway-fabric`, GKE L7 | an existing Gateway API controller |
| No Kubernetes | `guides/no-kubernetes-deployment`: `file-discovery` endpoints, `--objectives-file` |

Recipe dirs: `guides/recipes/gateway/{istio,agentgateway,agentgateway-openshift,kgateway,kgateway-openshift,envoy-ai-gateway,gke-l7-*,nginx-gateway-fabric}`.
With `failOpen`, Envoy load-balances through the headless Service
`<release>-epp-model-servers` and strips client `x-gateway-destination-endpoint` headers.

## Air gap: images to mirror

Mirror by digest; set `router.epp.image.digest`, `router.tokenizer.image` and the
model-server overlays to the mirror. Take every tag from the release-notes table of
the version being installed.

| Role | Image (v1.1.0) |
|---|---|
| EPP | `ghcr.io/llm-d/llm-d-router-endpoint-picker:v1.1.0` |
| P/D sidecar | `ghcr.io/llm-d/llm-d-router-disagg-sidecar:v1.1.0` |
| Coordinator | `ghcr.io/llm-d/llm-d-router-coordinator:v1.1.0` |
| Charts (OCI) | `ghcr.io/llm-d/charts/llm-d-router-standalone:v1.1.0`, `.../llm-d-router-gateway:v1.1.0` |
| Envoy (standalone) | `docker.io/envoyproxy/envoy` (tag from the chart's rendered manifest) |
| Render / tokenizer pool | `docker.io/vllm/vllm-openai-cpu` matching the model-server vLLM release |
| vLLM | `docker.io/vllm/vllm-openai:v0.34.0` (ROCm/XPU/TPU/CPU variants per accelerator) |
| SGLang | `docker.io/lmsysorg/sglang:v0.5.23` |
| Simulator | `ghcr.io/llm-d/llm-d-inference-sim:v1.1.0` (by digest) |
| Latency predictor | `ghcr.io/llm-d/llm-d-latency-predictor-{training,prediction}-server` (chart default 0.9.0) |
| Gateway / LWS / KEDA / monitoring | per chosen provider; LWS chart `registry.k8s.io/lws/charts/lws` |

Render the charts and kustomize overlays (`helm template`, `kubectl kustomize`) and
grep `image:` for the complete list. Guides also pull unpinned helpers:
`CURL_TEST_IMAGE=cfmanteiga/alpine-bash-curl-jq:latest`,
`quay.io/pvc-evictor/pvc-evictor:latest`, `ghcr.io/opencost/opencost:develop-latest`;
mirror them by digest or replace them. Model weights: pre-seed a PVC or an HF mirror
(`vllm-configuration` skill). The EPP needs no Hugging Face access when a render pool
or the model servers hold the tokenizer.

## Verify images

Router images carry SLSA provenance and SPDX SBOMs; charts carry neither.
Verify by digest, with the reusable workflow as signer:

```bash
gh attestation verify "oci://ghcr.io/llm-d/llm-d-router-endpoint-picker@$DIGEST" \
  --repo llm-d/llm-d-router \
  --signer-workflow llm-d/llm-d-router/.github/workflows/ci-build-images.yaml
```

Needs gh ≥ 2.51.0 (cosign ≥ 2.4.1 is the alternative). Images built in `llm-d/llm-d`
are cosign-signed on `ghcr.io`; their `quay.io` copies are unsigned PR builds.
Release images ≤ v0.10.0 have no attestation.

## EPP availability, probes, drain

| Mode | How | Gap on failure |
|---|---|---|
| Active-passive, priority routing (recommended) | `router.proxy.mode: service`, `router.proxy.priorityRouting.enabled: true`, `primaryReplicas: 1`, `standbyReplicas: 1` | sub-second (outlier detection) |
| Active-passive, GKE preferred backends | `provider.gke.preferredBackends.enabled` | GKE-managed |
| Leader election | `--ha-enable-leader-election`, lease 15s default | 10–30 s fail-open: no prefix affinity, no flow control |
| Active-active | `references/scaling-and-ha.md` | none, but per-replica state |

Standby replicas add no throughput. Ports: 9002 ext_proc gRPC, 9003 gRPC health
(plaintext even with TLS ext_proc), 9090 metrics. On SIGTERM the EPP drains for
`--drain-timeout` (chart: 45s when Envoy health-checks 9003); 9003 reports
NOT_SERVING while draining and until the datastore has synced. preStop sleep 5s,
`terminationGracePeriodSeconds` 130. Raise `--drain-timeout` when the Envoy health
check interval × unhealthy threshold is raised.

## Model-server probes

startupProbe + readinessProbe on `/v1/models` (`/health` answers before the model
loads; use it for liveness only). Guide values: startup period 30s × 60 failures
(30 min); readiness period 5s, timeout 2s, 3 failures; liveness `/health` period
10s, 3 failures. P/D decode: probe vLLM on 8200 (the sidecar listens on 8000);
prefill and aggregated pods on 8000. Long cold starts: `vllm-deployment` skill.
The EPP routes only to Ready pods: a new replica that never turns Ready gets no traffic.

## Sizing

- EPP CPU ≈ 0.5–1.0 core per req/s for ~100k-token agentic prompts; memory 4–6 GiB at
  50–100 req/s (20+ GiB at 5k-token outputs); idle CPU grows with pod count (~7.5
  cores at 100 pods).
- `maxPrefixTokensToMatch` drives CPU: 400k tokens can cost over twice the CPU of 16k.
- Flow control buffers request bodies in EPP memory: per band 5000 requests / 1G by
  default, global unlimited. Set `flowControl.maxBytes` below the container limit.
- Envoy: 1.2–2 cores below 10 req/s; ≥ 8 cores at 100 req/s with large contexts.

## Hardening

- ext_proc mTLS (v1.1): EPP `--client-ca-file` requires a verified client cert from
  the gateway. Server cert: `--cert-path` (tls.crt, tls.key), `--enable-cert-reload`,
  `--tls-min-version`. Without `--cert-path` the EPP self-signs (no SANs).
- Metrics: auth on by default (`--metrics-endpoint-auth`), TLS via `--metrics-cert-dir`,
  mTLS via `--metrics-client-ca-file`. The port also serves pprof.
- Body-field sanitization (v1.1): `requestHandler.bodyFieldsSanitizationPolicy`
  `strip` (default) | `reject` (400) | `trustCaller` (only behind the coordinator).
  Drops client `prompt_token_ids`, `kv_transfer_params`, `ec_transfer_params`,
  `input_ids` and render fingerprints on text routes.
- `/v1/responses` with `previous_response_id`, `conversation`, `background` or
  `file_id` is rejected with 400.
- Strip `X-Vllm-Priority` and client-sent `x-llm-d-*` routing headers at the edge.
