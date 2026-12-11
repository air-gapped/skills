---
name: shepherd-model-gateway
allowed-tools: Bash, Read, Write, Edit, Grep, Glob, WebFetch
description: |-
  Shepherd Model Gateway (SMG, `smg-project/smg`) — the Rust router fronting vLLM and SGLang workers on Kubernetes. It began as SGLang's `sgl-router`, then `sgl-model-gateway`, which SGLang v1.0 removed. Covers which artifact to run (`lightseekorg/smg`, `pip install smg`, the Helm chart; SGLang's separate slim `sgl-router` 0.1.0), vLLM over `vllm serve --grpc` or plain HTTP, the ten routing policies (`cache_aware` default), tokenizer-format dispatch, the air-gapped recipe, K8s discovery and RBAC, HA via mesh, `smg_*` metrics, and migration from `lmsysorg/sgl-model-gateway:v0.3.x`.
when_to_use: |-
  Trigger on "smg", "shepherd model gateway", "sgl-model-gateway", "sgl-router", "sglang router", "sglang-router", "amg", "model gateway", "inference gateway", "load balance vllm replicas", "kubernetes vllm router", "cache-aware routing", "prefix_hash policy", "PD disaggregation router", "--worker-urls", "--service-discovery", "--enable-mesh", "smg_* metrics", "--tokenizer-path", "tokenizer.json vs tiktoken.model", "Kimi K2", "DeepSeek tiktoken", "vllm --grpc", "smg-grpc-servicer", "lightseekorg/smg". Also: an SGLang 1.0 upgrade that dropped the gateway, `sgl_router_*` dashboards gone empty, gRPC probes needing numeric ports, over-engineered tokenizer init containers for cache_aware-only deployments.
---

# Shepherd Model Gateway (SMG) — formerly sgl-model-gateway

> **Frozen 2026-12-09:** facts as of that date, not maintained. Check the newest `smg-project/smg` release before acting on a version, flag or metric name.

Target audience: operators running **vLLM and/or SGLang inference on Kubernetes**, fronting workers with a router that does cache-aware load-balancing, optional prefill-decode disaggregation, and dynamic worker registration. Especially: hosting **multiple replicas of the same model** behind one address, in **air-gapped clusters with local model mirrors** (no live `huggingface.co`).

## Why this matters

A single vLLM or SGLang process serves one Pod. To scale beyond one GPU, operators either fan-out replicas (N Pods, one Service) or run engine-internal data-parallelism. Plain Kubernetes `Service` round-robins requests, which **fragments per-replica prefix caches** — every replica builds its own copy of the same prefix and hit rate divides by ~N. SMG is a Rust router that recovers most of that with a **cache-aware policy** (steers same-prefix requests to the same replica), adds health checks / circuit breakers / retries, exposes a unified OpenAI- and Anthropic-compatible endpoint regardless of backend, and integrates with Kubernetes service discovery via label selectors. It also handles prefill-decode disaggregation when phases are split across worker pools.

## Sibling skills — what NOT to duplicate here

This skill stays inside the router's territory. Defer to:

- **`vllm-deployment`** — vLLM pod shape: `/dev/shm` emptyDir, `initialDelaySeconds: 600` (matches `VLLM_ENGINE_READY_TIMEOUT_S`), RHAIIS root-UID gotcha, LWS multi-node, container image selection.
- **`vllm-configuration`** — `HF_HUB_OFFLINE`, `TRANSFORMERS_OFFLINE`, `HF_ENDPOINT` (no-trailing-slash gotcha), `VLLM_USE_MODELSCOPE`, `HF_TOKEN` for gated-offline, telemetry triple-opt-out.
- **`vllm-observability`** — vLLM-side `vllm:*` metric semantics (the gateway only adds `smg_*`).
- **`sglang-hicache`** — SGLang's three-tier prefix cache (orthogonal to the gateway).
- **`llm-d-best-practices`** — the other router option on Kubernetes (EPP / InferencePool); pick one per model fleet.
- **`keda`** — autoscaling on `smg_admission_queue_depth` or `smg_worker_requests_active`.
- **`helm`** — chart authoring; SMG ships its own chart (see "Kubernetes").

## Names, artifacts and what replaced what

SGLang v1.0 removed `sgl-model-gateway/` from its repository. Three different things now carry the old names:

| Name | What it is | Use it for |
|---|---|---|
| **SMG** — `smg-project/smg`, `smg` crate / PyPI package, current line v1.x | The engine-agnostic gateway this skill covers: vLLM, SGLang, TRT-LLM, TokenSpeed, MLX, OpenAI-compatible servers and cloud providers; HTTP and gRPC workers; mesh HA; history backends; MCP; Anthropic Messages | **Default for everything below**, and for any vLLM worker |
| **`sgl-router` 0.1.0** — `sgl-project/sglang/sgl-router`, PyPI `sgl-router`, image `lmsysorg/sgl-router` | A different, slim Rust router for **SGLang workers only**: one model per router (`--model-id` required), policies `power_of_two` (default) / `cache_aware` / `session_aware`, KV-event-aware, Kubernetes discovery, ships inside the SGLang v1.0 images. The copy in SGLang v1.0 images rejects old gateway-only flags (`--pd-disaggregation`, `--enable-mesh`) with their replacement; the PyPI 0.1.0 package does not check. No mesh, no vLLM | An SGLang-only fleet that wants the engine-bundled router |
| `sgl-model-gateway` / `sglang-router` ≤ 0.3.2 | Frozen: last image `lmsysorg/sgl-model-gateway:v0.3.2` (May 2026), last PyPI `sglang-router` 0.3.2 | Nothing new; migrate to SMG |

**`sgl-router` is a reused name.** Before Dec 2025 it meant the old gateway; since SGLang v1.0 it means the slim router above. Metric prefix tells them apart: the slim router emits `sgl_router_*` on its serving port; SMG emits `smg_*` on a separate Prometheus port.

SMG artifacts:

| Artifact | Value |
|---|---|
| Gateway image | `lightseekorg/smg:<x.y.z>` (no `v` prefix). Pin the version: the `latest` tag can trail the newest release |
| Engine images | `ghcr.io/smg-project/smg:<smg-version>-<engine>-<engine-version>` (vLLM, SGLang, TRT-LLM) |
| Python | `pip install smg` → `smg launch` (router only), `smg serve` (workers + router) |
| Rust | `cargo install smg` (needs `protoc`); binaries `smg` and `amg` (same source) |
| Helm | `oci://ghcr.io/smg-project/charts/smg` |
| Image entrypoint | `python3 -m smg.launch_router` — the Python launcher's flag set |

Migration from the in-tree gateway:

| Was | Now |
|---|---|
| `lmsysorg/sgl-model-gateway:v0.3.x` | `lightseekorg/smg:<x.y.z>` |
| `pip install sglang-router`, `python3 -m sglang_router.launch_router` | `pip install smg`, `smg launch` / `python3 -m smg.launch_router` |
| Binary `sgl-model-gateway` | `smg` (`amg` is the same binary) |
| Release tags `gateway-vX.Y.Z` | `vX.Y.Z` in `smg-project/smg` |
| `--runtime` | `--backend` (`--runtime` stays an alias) |
| `--service-discovery` | Legacy spelling of `--discovery-provider kubernetes`; both work, give one |
| Mesh flags only in a source build | Present in the Python launcher and the image |
| Metric families of 0.3.x | `smg_*` prefix kept; many families renamed — see `references/metrics.md` |

Dashboards on `sgl_router_*` go silently empty after any swap to SMG, and several `smg_*` names from old gateway releases no longer exist. Rebuild panels from the live `/metrics` list.

## Architecture in one paragraph

SMG is a Rust process that accepts OpenAI-compatible HTTP (chat, completions, responses, embeddings, rerank), Anthropic Messages and native gRPC traffic on a front port (default 30000), maintains a registry of healthy workers, and forwards each request to one worker chosen by a **policy**. Ten policies; the Python launcher (the image entrypoint) takes nine via `--policy`: `cache_aware` (default), `power_of_two`, `least_load`, `round_robin`, `random`, `prefix_hash` (xxh3 over the first 256 token IDs, `--prefix-token-count`, against a consistent-hash ring — needs a working tokenizer), `consistent_hashing`, `manual`, `passthrough`. The tenth, `bucket`, is prefill-side: the launcher accepts it only for `--prefill-policy` (the Rust binary also takes `--policy bucket`). `cache_aware` works in three modes chosen per worker: **event-driven** (gRPC workers publishing KV events: routes on the engine's real cache state), **approximate token tree** (gRPC, no KV events), **approximate string tree** (HTTP workers: raw text characters, no tokenizer). Workers join statically (`--worker-urls` with `http://`, `grpc://`, or ZMQ `ipc://` / `tcp://` URLs), dynamically (`POST /workers`), or through discovery (`--discovery-provider kubernetes|file|slurm|consul`). The engine is auto-detected; pin it with `--backend` (`sglang`, `vllm`, `trtllm`, `tokenspeed`, `openai`, `anthropic`, `gemini`). Worker roles are regular, prefill, decode and encode (`--pd-disaggregation`, `--epd-disaggregation`). Tool-call and reasoning parsing happens gateway-side on the gRPC path (`--parser symphony` default, `--parser legacy` for the per-model parsers; `--tool-call-parser` / `--reasoning-parser` pin one). A separate Prometheus exporter on `--prometheus-port` (default 29000) emits 200+ `smg_*` metric families.

"Stateless" holds for chat traffic only. If clients use `/v1/responses` or `/v1/conversations`, the gateway keeps that conversation state in a `--history-backend`, which defaults to in-process `memory` (bounded by `--history-memory-max-responses` / `-max-items` / `-retention-secs`) — so a gateway restart or a second replica loses or splits it. Anyone running more than one replica, or serving stateful endpoints at all, needs `references/history.md` before choosing a backend.

## Decision tree — vLLM behind the gateway

The single most-asked question is "how do I put N vLLM replicas behind one SMG?" There are **three viable paths**:

```
Worker condition                                                       → Path
├── vLLM with the gRPC server (vllm serve --grpc, vLLM ≥ 0.14)         → Path A: gRPC native (full SMG pipeline, PD supported)
├── Any vLLM (HTTP), basic load-balancing                              → Path B: HTTP via --worker-urls or discovery
└── Non-MoE model, N engines                                           → Path C: N independent Pods; no vLLM DP flags
```

### Path A — vLLM gRPC native

`vllm serve <model> --grpc` starts vLLM's gRPC server; it needs the SMG servicer package (`pip install vllm[grpc]` pulls `smg-grpc-servicer`; use the servicer release that matches the gateway minor — `smg-grpc-servicer` 0.16.0 pairs with SMG 1.15.0). From SMG 1.15 the Rust servicer is the default on vLLM, SGLang and TokenSpeed (`--servicer-impl python` keeps the deprecated Python one; TRT-LLM stays on Python). Register with `--worker-urls grpc://host:50051` or discovery; connection mode is probed automatically, HTTP wins when both answer, so pin `grpc://` URLs when static.

On gRPC the gateway tokenizes, applies the chat template and parses tool calls and reasoning itself, so it needs a tokenizer for the model (autoloaded from the worker's model path; see tokenizer tree). Prefill-decode disaggregation with vLLM works over gRPC with NIXL or Mooncake KV connectors; annotate vLLM pods with `smg.ai/kv-connector` (HTTP vLLM workers cannot report their connector; gRPC workers report it themselves). Multimodal encode-prefill-decode and worker-side media processing exist; multimodal EPD requires `n=1`. Check `n>1`, logprobs and LoRA on the target build before relying on them over gRPC.

**SGLang workers over gRPC:** `pip install smg-grpc-servicer[sglang]`, then `sglang serve --model-path <m> --grpc-mode`. SMG 1.15 builds this on SGLang 0.5.21 (engine image `ghcr.io/smg-project/smg:1.15.0-sglang-v0.5.21`). SGLang v1.0 accepts `--grpc-mode` only together with `--encoder-only`, so on SGLang ≥ 1.0 keep regular workers on HTTP, or use the SMG engine image, until `sglang serve --grpc-mode` starts on that build.

### Path B — HTTP via `--worker-urls` or service discovery

Vanilla vLLM speaks OpenAI-compatible HTTP (`/v1/chat/completions`, `/v1/completions`, `/v1/models`, `/health`, `/metrics`). It does not expose `/server_info` unless `VLLM_SERVER_DEV_MODE=1` (dev endpoints; do not enable in production). SMG detects the engine from `/v1/models` (`owned_by`), registers the worker with the first model `id` as its `model_id`, and routes. Clients must send that `id` as `model` (vLLM's `--served-model-name`, else the `--model` value); any other name gets 404. Both `--worker-urls` and `--service-discovery --selector ...` work. It also records `model_path` (the card's `root`) and `max_model_len`, no TP size; an HTTP worker never triggers a gateway tokenizer load. To choose the `model_id` yourself, use `--model-id-from namespace|label:<key>|annotation:<key>` under discovery, or `POST /workers` with a `models` card. For Kubernetes, prefer service discovery so worker autoscaling adds/removes Pods without gateway restarts:

```bash
smg launch \
  --worker-urls http://vllm-pool-0:8000 http://vllm-pool-1:8000 http://vllm-pool-2:8000 \
  --policy cache_aware \
  --host 0.0.0.0 --port 8080
```

Confirm it came up before sending traffic — three checks, in this order:

```bash
curl -s http://localhost:8080/v1/models | jq '.data[].id'   # models the gateway will route
curl -s http://localhost:8080/workers   | jq                # every worker registered, not just reachable
curl -s http://localhost:29000/metrics | grep -c '^smg_'    # non-zero: metrics live on the Prometheus port
```

An empty `/workers` list with a healthy `/v1/models` means discovery registered nothing — check the selector and namespace before assuming the workers are down. `/workers` is a control-plane route: send the control-plane key (or `--api-key` when no control-plane auth is configured).

No `--tokenizer-path` is needed for HTTP + cache_aware deployments — the approximate string tree is text-based, not token-based (see "Decision tree — where the tokenizer must live"). Cache-aware policy steers same-prefix requests to the same replica so vLLM's *own* prefix cache hits. Set `--enable-prompt-tokens-details` on vLLM for OpenAI-standard `usage.prompt_tokens_details.cached_tokens` in responses (off by default).

For dynamic worker membership without K8s service discovery, use the runtime endpoints:

```bash
curl -X POST http://gateway:8080/workers -H "Authorization: Bearer $ADMIN_KEY" -H "Content-Type: application/json" \
  -d '{"url":"http://vllm-3:8000","models":[{"id":"llama-3-8b"}]}'
curl -X DELETE http://gateway:8080/workers/<worker_id> -H "Authorization: Bearer $ADMIN_KEY"   # worker_id is the UUID from POST
curl -H "Authorization: Bearer $ADMIN_KEY" http://gateway:8080/workers
```

Unknown JSON fields are ignored, so a misspelled field silently does nothing.

### Path C — vLLM data parallelism

vLLM's own DP load-balancer modes:

- **Internal LB** (default): one `vllm serve --data-parallel-size N` process exposes a single `--port` and fans out to N engines. From the gateway's perspective this is one upstream — DP is invisible, and requests double-hop. **Don't put a gateway in front of it.**
- **External LB** (`--data-parallel-external-lb` + `--data-parallel-rank` per Pod): one Pod per DP rank, the gateway routes per replica. Supported only for MoE deployments (a "one-pod-per-rank" wide-EP setup).
- **Hybrid LB**: per-node API server, internal LB across local ranks, external LB across nodes.

For a non-MoE model (the common case), run N independent vLLM instances without any `--data-parallel-*` flag and let the gateway spread across Pods.

## Decision tree — where the tokenizer must live

The gateway invokes a tokenizer in these situations:

1. **gRPC and ZMQ workers (always)** — the gateway applies the chat template and sends token IDs to the worker. Tiktoken-only models (Kimi K2/K2.6, DeepSeek-V3-style) load through the tiktoken path and work over gRPC.
2. **`prefix_hash` policy** — hashes the first 256 token IDs; needs a working tokenizer.
3. **`/v1/tokenize`, `/v1/detokenize`** — gateway-side tokenization exposed to clients.
4. **`cache_aware` over gRPC** — token tree or KV-event mode.

**`cache_aware` over HTTP does NOT need a tokenizer.** Its string tree stores raw text characters; routing is pure text-prefix matching. This is why operators run Kimi K2.6 (tiktoken-only) behind HTTP cache_aware with no tokenizer on the gateway side.

Pass via `--tokenizer-path /local/dir` or `--model-path /local/dir` (alias `--model`). Both accept a local directory or an HF repo ID. A repo ID is fetched lazily over the network with the Rust `hf-hub` client, which honours `HF_ENDPOINT`, `HF_TOKEN` and `HF_HOME` (always revision `main`; `HF_HUB_OFFLINE` is not read). In an air-gapped cluster pass a local directory anyway: it pins the revision and never touches a network. `--disable-tokenizer-autoload` stops the startup and worker-registration tokenizer load.

For the full format-dispatch matrix (`tokenizer.json` vs `tiktoken.model` vs `tekken.json` vs SentencePiece vs GGUF), the pre-tokenizer regex per model family, and the K2.6 multimodal-file inventory, see `references/tokenizers.md`. For air-gapped specifics, see `references/air-gapped.md`.

## Hosting multiple replicas of the same model — gateway replicas and cache locality

Each router replica keeps its own cache-aware state unless mesh is on, so a same-prefix request that lands on a different router may pick a different worker and miss. Older docs quoted a 10-20% cache-hit penalty for this; it applies to multiple **gateway** replicas, not to multiple **worker** replicas behind one gateway.

**Three mitigations**, in increasing operational complexity:

1. **Single gateway replica + PDB**. Best cache locality. Brief unavailability during restarts (Rust binary, sub-second cold start). Default recommendation.
2. **`sessionAffinity: ClientIP` on the gateway Service**. Clients pin to one gateway replica. Simple, no gateway-side config. Hot-spot risk if a single client IP dominates traffic.
3. **`--enable-mesh`** — routers gossip membership (SWIM) and replicate state over a gRPC mesh port (default `39527`); no leader, no external store. **Synced:** workers registered on any router (workers registered on only one router vanish shortly after that router is marked down — register each worker on more than one router), and cache-aware tree updates (best-effort; dropped updates are not resent). **Not synced:** rate limits, sticky sessions, other policy state, and circuit-breaker state — all per-router. The mesh does not steer client traffic; keep a load balancer or Service in front.

Mesh setup rules:

- `--mesh-host`, `--mesh-advertise-host` and `--mesh-peer-urls` take **IP addresses**, never hostnames or `grpc://` URLs; startup fails on a hostname. With `--mesh-host 0.0.0.0` the router refuses to start until `--mesh-advertise-host` names a routable IP.
- On Kubernetes use router discovery, not static peers: `--router-selector key=value` together with `--service-discovery` finds sibling router pods. Set `--mesh-server-name` to the pod name (unique, non-empty, no `:`).
- The mesh port is plaintext and unauthenticated by default. Set `--mesh-tls-ca-cert`, `--mesh-tls-cert` and `--mesh-tls-key` together (all three or startup fails) and restrict the port with a NetworkPolicy.
- Static `--mesh-peer-urls IP:port` (space- or comma-separated) bootstraps a first router; later routers join through it.

For **N worker replicas behind 1 gateway** (the common case), cache_aware routing is *the recovery mechanism*, not a penalty. It only pays when:

- Prefix sharing across requests is high (chat with system prompts, RAG with same retrieved chunks, code-review of same repo).
- Per-replica KV memory is **constrained** — abundant memory means vLLM's own prefix cache absorbs the win regardless of routing.
- Workers are CPU-pinned to keep tokenizer / scheduler latency from drowning the routing benefit.

For single-turn unique-prompt workloads, cache_aware ≈ random — that's fine, just don't expect a TTFT win.

## Air-gapped + local mirror — the recipe that works

**Worker pods always need the model snapshot mounted.** The worker loads weights, tokenizer, and chat template from disk. Specifically:

- A read-mostly model store (PVC or hostPath) that already contains the HF snapshot — `tokenizer.json` (or `tiktoken.model`), `tokenizer_config.json`, `chat_template.jinja` (or embedded in `tokenizer_config.chat_template`), `config.json`, weights.
- `HF_HOME` and `HF_HUB_CACHE` env vars pointing into that store.
- A **writable** `HF_HOME` location for any side-files vLLM/transformers caches at runtime — never point `HF_HOME` at a read-only PVC mount or initialization writes will fail.
- `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` on the **worker** (the gateway does not read these; it just does not try the network when given a local path).

**Gateway pods only need the snapshot if they actually use a tokenizer** — `prefix_hash`, `/v1/tokenize`, or gRPC/ZMQ workers. For the most common case (HTTP + cache_aware), the gateway pod needs **no model files at all** — no PVC mount, no init container, no S3 pull.

If a tokenizer is needed on the gateway, the gateway args reference a local path:

```bash
--tokenizer-path /models/huggingface/hub/models--meta-llama--Llama-3.1-8B-Instruct/snapshots/<sha>/
```

For tiktoken-only models (Kimi K2/K2.6, DeepSeek-V3 family) the same flag works — point at the dir containing `tiktoken.model` + `tokenizer_config.json` + `chat_template.jinja`. The loader's directory scan picks the right format automatically.

For the full flag list, snapshot directory layout, ModelScope alternative, and gated-model-offline trap, see `references/air-gapped.md`. For tokenizer format dispatch, see `references/tokenizers.md`.

## Kubernetes — minimal working pattern

Two routes: the **chart** (`helm install smg oci://ghcr.io/smg-project/charts/smg` — router plus optional engine workers, RBAC, PDB, HPA, ServiceMonitor-ready metrics, optional Grafana dashboard ConfigMap, Secrets for keys and history DB URLs; examples for vLLM HTTP/gRPC, SGLang, PD, mesh HA, Postgres) or **hand-written manifests**. The hand-written pattern is **one Deployment+Service+RBAC per model**, keyed by a `model_id` label:

- Worker Deployment: `model_id=<name>`, port 30000 (SGLang) or 8000 (vLLM), `httpGet /health` probes, hostPath/PVC for `/models`.
- Worker Service: `clusterIP: ClusterIP` (or headless), selects on `model_id`.
- Gateway Deployment: 1 replica (or N for HA — see mesh), `lightseekorg/smg:<x.y.z>`, args include `--service-discovery --selector model_id=<name> --service-discovery-namespace <ns> --service-discovery-port <30000 SGLang | 8000 vLLM>` **OR** static `--worker-urls http://worker-svc:<port>`.
- Gateway ServiceAccount + Role + RoleBinding: `pods` with verbs `get, list, watch` (nothing else is read). Without `--service-discovery-namespace` the gateway watches all namespaces and needs a ClusterRole.
- Gateway Service: routes 8080 (HTTP) and 29000 (Prometheus).
- ServiceMonitor with relabelings to surface `model_id`, `pod`, `node` labels.

Discovery notes: a pod running several engines lists their ports in the `smg.ai/worker-ports` annotation (`"8000,8001"`) and gets one worker per port. Service discovery turns IGW (multi-model) mode on automatically, so one gateway can front several models; keep the `model_id` selector discipline so a selector never matches another model's pods. A pod is registered when Ready and drained when it turns unready or terminates (`--drain-settle-secs`, default 5): give engine containers a `preStop` sleep longer than discovery observation plus the longest in-flight request, and a matching `terminationGracePeriodSeconds`. With discovery on, workers that keep failing health checks are removed and re-registered while their pod stays Ready (`--remove-unhealthy-workers=false` turns that off).

Full manifests in `assets/sglang-gateway-deployment.yaml` (SGLang worker) and `assets/vllm-behind-gateway.yaml` (vLLM worker). For RBAC details, gRPC probes-need-numeric-ports, and the HA gateway pattern, see `references/kubernetes.md`.

Verify the rollout before pointing clients at it:

```bash
kubectl -n <ns> rollout status deploy/smg --timeout=120s
kubectl -n <ns> port-forward svc/smg 8080:8080 &
curl -s -H "Authorization: Bearer $ADMIN_KEY" localhost:8080/workers | jq 'length'   # equals the worker replica count
kubectl -n <ns> logs deploy/smg | grep -i 'discover\|registered' | tail
```

If `/workers` returns fewer entries than there are worker Pods, the RBAC verbs or the `--selector`/`--service-discovery-namespace` pair is wrong — the gateway starts healthy either way, so an unvalidated rollout looks identical to a working one.

## Two defects to guard against

Both look like an infrastructure fault rather than a gateway bug.

- **Unauthenticated `PUT /route` on the PD-disaggregation bootstrap service** (an SGLang **engine** defect, present in the Python and Rust servers, no fix landed). In PD mode the prefill-side bootstrap HTTP service accepts `PUT /route` with **no authentication and no integrity check**, so any client that can reach it can overwrite the decode transfer endpoint — route poisoning, or redirection of metadata to an attacker's endpoint. Treat the bootstrap port as a **trusted-network service**; a NetworkPolicy restricting it to the worker set is the cheap mitigation.
- **A worker whose metadata discovery failed registered permanently as `model_id: "unknown"`**, reported against the removed in-tree gateway (closed not-planned, no fix). The symptom is capacity that exists and passes health checks but receives no traffic, which reads as a load-balancer or autoscaling problem. After any rollout, compare the registered `model_id` values in `/workers` with the expected set, not just worker readiness; clear a bad entry with `DELETE /workers/<id>` and let discovery re-add it.

## Critical pitfalls

1. **HTTP discovery gives vLLM workers no gateway tokenizer.** `model_id`, `model_path` and `max_model_len` come from `/v1/models`; an HTTP worker never triggers a tokenizer load. For `prefix_hash` or `/v1/tokenize` pass `--tokenizer-path` explicitly. Static `--worker-urls` is also fine.

2. **gRPC liveness/readiness probes need numeric ports**, not named (Kubernetes API constraint, not gateway-specific). For HTTP gateways probing `/health`, named ports work fine.

3. **Several engines in one pod need `smg.ai/worker-ports`.** Without the annotation discovery registers one worker at `--service-discovery-port`.

4. **Multi-replica gateway → split cache state** unless `--enable-mesh` is on. Mitigations covered above in `"Hosting multiple replicas"`.

5. **Control-plane routes need control-plane auth, and workers do not inherit the gateway key through the API.** `/workers` and the other admin routes require a control-plane credential (`--control-plane-api-keys id:name:role:key` or JWT) — or `--api-key` when none is configured; with no keys at all they are open. A worker added by `POST /workers` uses only the `api_key` in its own spec. Since v1.14 the gateway's own API key is no longer forwarded upstream: workers and external providers needing a key get it at registration.

6. **Metric prefix changed twice.** `sgl_router_*` → `smg_*` (Dec 2025), and many `smg_*` families changed again by v1.x. Update Grafana dashboards and Prometheus alerts from the live `/metrics` list. The chart can ship a Grafana dashboard ConfigMap.

7. **vLLM's `prompt_tokens_details.cached_tokens` is gated behind `--enable-prompt-tokens-details`.** Off by default. Without it responses carry `prompt_tokens_details: null` — `vllm:prefix_cache_hits` from `/metrics` is the fallback signal.

8. **Don't put a gateway in front of vLLM `--data-parallel-size N` internal-LB Pods.** Per-replica visibility is lost and requests double-hop; see Path C.

9. **Workers behind cache_aware need similar GPU memory budgets.** The policy assumes uniform replicas; mixing a 24 GB and an 80 GB GPU in the same pool produces uneven evictions and the cache score becomes meaningless.

10. **Over-engineered tokenizer init pipeline for cache_aware-only deployments.** Common shape: an init container pulls tokenizer files from S3 onto an emptyDir, the gateway mounts it, `--tokenizer-path` points at it. Dead weight for HTTP + cache_aware. Drop the init container, the mount, and the flag. Keep only when the deployment calls `/v1/tokenize`, runs `prefix_hash`, or uses gRPC/ZMQ workers. Reproduction and fix in pitfall #19 in `references/pitfalls.md`.

11. **Unset `--max-concurrent-requests` is not unlimited.** The default `-1` derives a bound of 1024 in-flight requests per core (at least 4096); the surplus gets 429 `admission_queue_full`. Set `0` for no bound.

12. **`consistent_hashing` no longer keys on the `Authorization` header** (v1.13). Send an explicit routing key header for per-credential affinity (`--routing-key-headers`, default `x-smg-routing-key`).

13. **Postgres or Oracle history stores need a schema migration on upgrade** (v1.13+): set `auto_migrate: true` in the store's schema config (or `DB_AUTO_MIGRATE=true`), or apply the statements the gateway prints; a store at an older schema refuses to start.

For the extended troubleshooting list, see `references/pitfalls.md`. For tokenizer format dispatch, see `references/tokenizers.md`.

## Where to go next

- **Tokenizer formats** (`tokenizer.json` vs `tiktoken.model` vs `tekken.json`, what the Rust loader accepts, which routes need a tokenizer, K2.6 multimodal-file inventory) → `references/tokenizers.md`
- **vLLM-specific deep-dive** (gRPC vs HTTP path matrix, `--enable-prompt-tokens-details`, DP modes, what vLLM endpoints the gateway sees) → `references/vllm-backend.md`
- **Air-gapped / mirror recipes** (what files the snapshot dir needs, env vars, ModelScope, gated-model HF_TOKEN trap) → `references/air-gapped.md`
- **Kubernetes deep-dive** (RBAC, label selectors, worker ports, gRPC probes, ServiceMonitor relabelings, PDB, multi-gateway HA) → `references/kubernetes.md`
- **Full CLI flag reference** (flags grouped by category, defaults) → `references/cli-flags.md`
- **`smg_*` Prometheus surface** (names, alert recipes, PromQL for cache hit rate / queue depth / circuit breaker state) → `references/metrics.md`
- **Extended pitfalls** (the long list with reproductions and fixes) → `references/pitfalls.md`
- **Chat history backends** (`/v1/responses` and `/v1/conversations` — what they're for, when a non-`memory` backend is genuinely needed, the privacy/proxy angle) → `references/history.md`
- **Reference manifests** (drop-in YAML for SGLang and vLLM workers behind a gateway) → `assets/sglang-gateway-deployment.yaml`, `assets/vllm-behind-gateway.yaml`

## Source of truth

- Upstream docs: lightseek.org/smg (versioned; the reference section lists every flag and metric)
- Source: `smg-project/smg`, tags `vX.Y.Z`, router crate in `model_gateway/`, tokenizer crate `llm-tokenizer` in `crates/tokenizer/`
- Verify a flag with `--help`: `smg launch --help` or `docker run --rm lightseekorg/smg:<x.y.z> --help`. If this skill disagrees with `--help`, trust `--help` and freshen the skill.
