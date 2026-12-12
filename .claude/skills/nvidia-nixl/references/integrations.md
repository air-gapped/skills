# NIXL Integrations — Dynamo, vLLM, SGLang, Observability

NIXL is a transport library, not a serving framework. The frameworks below consume NIXL as their data plane.

## Table of Contents
- [NVIDIA Dynamo](#nvidia-dynamo)
- [vLLM NixlConnector](#vllm-nixlconnector)
- [SGLang](#sglang)
- [TensorRT-LLM (TRT-LLM)](#tensorrt-llm-trt-llm)
- [Observability stack](#observability-stack)
- [Choosing between connectors](#choosing-between-connectors)

## NVIDIA Dynamo

`https://github.com/ai-dynamo/dynamo` — high-throughput, low-latency open-source inference serving framework. Announced GTC 2025. NIXL is its data plane for KV-cache and tensor transfers in disaggregated serving.

**Where NIXL plugs in:**
- Dynamo's planner separates prefill and decode pools onto different GPU/node populations.
- KV cache produced by prefill workers is transferred to decode workers via a NIXL agent on each side.
- For MoE models, NIXL-EP handles the expert-parallel all-to-all dispatch.

**KV-transfer methods Dynamo's TRT-LLM backend supports** (see [TensorRT-LLM](#tensorrt-llm-trt-llm)):
- NIXL with UCX (default) — RDMA/IB/RoCE.
- NIXL with Libfabric — AWS EFA.
- UCX directly, without NIXL.

**Operational pattern:**
- Both prefill and decode pods run with `NIXL_ETCD_ENDPOINTS` set to a shared ETCD.
- Side-channel mode also supported but adds Service plumbing complexity.
- Dynamo planner + Kubernetes operator handle pod scheduling; NIXL handles the transfer.
- For elastic scale-up/down (mid-day prefill capacity changes), use NIXL-EP for MoE; for non-MoE the regular agent API + ETCD invalidation suffices.

**WEKA, VAST, and other tiered-storage vendors** integrate via NIXL's storage plugins (GDS, OBJ) to extend KV cache to remote tiered storage. The Dynamo blog/docs cover the patterns.

## vLLM NixlConnector

vLLM's `NixlConnector` sits in `vllm.distributed.kv_transfer.kv_connector.v1.nixl_connector`. It's a v1 KVConnector implementation that uses NIXL for asynchronous send/receive of KV blocks.

**Configuration via `--kv-transfer-config`:**

```bash
vllm serve <model> \
  --kv-transfer-config '{
    "kv_connector":"NixlConnector",
    "kv_role":"kv_both",
    "kv_buffer_device":"cuda",
    "kv_connector_extra_config":{"backends":["UCX"]}
  }'
```

| Field | Purpose |
|---|---|
| `kv_connector` | `NixlConnector` |
| `kv_role` | `kv_both` / `kv_producer` (prefill) / `kv_consumer` (decode). NIXL connector itself does NOT distinguish — proxy server (`toy_proxy_server.py --prefiller-hosts ... --decoder-hosts ...`) decides. So `kv_role` is effectively a placeholder. |
| `kv_buffer_device` | `cuda` (default) or `cpu`. CPU buffer support added in PR #18293 (juncgu). |
| `kv_connector_extra_config.backends` | List of NIXL backend names to use. Default `["UCX"]`. |
| `kv_load_failure_policy` | `fail` (default — abort request on KV-load fail) or `recompute` (recompute the failed blocks locally). |

**Critical env vars (set per pod):**

```yaml
env:
- name: VLLM_NIXL_SIDE_CHANNEL_HOST
  valueFrom: { fieldRef: { fieldPath: status.podIP } }
- name: VLLM_NIXL_SIDE_CHANNEL_PORT
  value: "5557"
- name: UCX_TLS
  value: "cuda_copy,sm,tcp"          # mandatory; tcp alone segfaults
```

**For full operator-grade recipes** (live-lab verified) including the toy proxy server, headless Service spec, and gotchas list: consult the `vllm-caching` skill, especially `references/connectors.md` "NixlConnector — disaggregated prefill" section. Verified 2026-04-25 on consumer 2× RTX 4060 Ti + Qwen3-4B + vLLM v0.19.2rc1.

**Observed gotchas in vLLM+NIXL deploys** (from `vllm-caching`):
1. `UCX_TLS=tcp` alone segfaults. Use `cuda_copy,sm,tcp`.
2. First request after pod-ready may `NIXL_ERR_REMOTE_DISCONNECT`; second works.
3. Proxy httpx client pool caches pod IPs — restart proxy if you restart vLLM pods.
4. Headless Service required.

**Disaggregation does not always win.** From the vllm-caching live-lab measurement: 1P1D vs single-pod baseline on consumer hardware with short prompts: −34% throughput, 9× worse TTFT. Disaggregation pays off when input ≫ output (16k+ prefill), prefill latency dominates TTFT, 1P:N-D ratio, AND multi-node where prefill pool scales independently. Don't deploy 1P1D for short-prompt chat workloads.

**Resolved:** vllm-project/vllm#27055 — "Prefill disaggregation failed kv transfer with NiXL connector using LIBFABRIC backend with vllm 0.11 and nixl 0.6.1" — closed COMPLETED with the reporter confirming "Verified the fix" (the NIXL libfabric thread-safety work landed). No longer a live concern on current NIXL.

**vLLM image bundled NIXL versions** (from `requirements/kv_connectors.txt`):
- **`nixl == 1.5.2`** at vLLM v0.34.0 and v0.35.0; `1.5.0` at v0.32.0–v0.33.0 — an *exact* pin, not a floor. From v0.33.0 the NixlConnector needs NIXL ≥ 1.5 (strided descriptors), so an older wheel in a new image fails. Installing a different NIXL wheel (including the newer 1.6.0) into a vLLM image is now a deliberate deviation, not a version bump. (History: `>= 1.1.0` earlier in the 1.x line; `nixl-cu12 / cu13 >= 0.7.1, <= 0.10.1` before that — if debugging an old vLLM image against `nixl 0.10.1`, that legacy window explains it.)
- vLLM v0.22.1 (#44266) normalized the KV-connector wheel install so only the wheel matching the image's CUDA major survives. If you see `ImportError: libcudart.so.12` when importing `nixl_ep` on a CUDA 13 image, that's the bug — upgrade past v0.22.1 rather than hand-patching the wheel set.
- vLLM v0.23.0 began a **deprecation cycle for the NixlConnector `kv_both` role** (#43874). Symmetric-role configs will need revisiting; prefer explicit `kv_producer` / `kv_consumer` for new disaggregated deploys.
- vLLM v0.24.0 consumes NIXL-EP: NIXL EP + DBO (#45275), the elastic-EP communicator (#45013), and the NVFP4 post-receive quantization skip (#45606).
- vLLM v0.35.0 NixlConnector pull mode has open lease races: the producer can reap a send lease (and free the KV blocks) before it polls a queued heartbeat, and early heartbeats or ones sent during a pending handshake are dropped (failed receives, or reads of recycled blocks). Connector-side; the `vllm-caching` skill owns it.
- vLLM v0.24.0 added **KV push from prefill to decode over NIXL** (#35264) — a push topology alongside the existing pull — plus NIXL Mamba1 support (#45019) and, in v0.23.0, a Nixl Mamba prefix-caching mode (#42554).

## SGLang

SGLang has its own KV-cache transport layer with NIXL as one of the backends. The connector lives in `sglang/srt/disaggregation/`. Configuration is via SGLang launch flags (`--disaggregation-mode prefill|decode`, `--disaggregation-bootstrap-port`, `--disaggregation-transfer-backend nixl`). 

NIXL plugin selection is implicit (UCX-default); per-deploy tuning via `UCX_TLS` and the SGLang transfer config. Refer to SGLang docs for the canonical flag set; NIXL itself is the same library as in vLLM.

## TensorRT-LLM (TRT-LLM)

The Dynamo TRT-LLM backend uses NIXL for KV-cache transfer between prefill and decode engines. Current doc: `docs/fern/pages/developer-guide/knowledge-base/modular-components/backends/tensorrt-llm/reference-guide.md` in `ai-dynamo/dynamo` (rendered under `https://docs.nvidia.com/dynamo/`).

**LIBFABRIC with TRT-LLM KV cache V2 needs NIXL ≥ 1.5.1** (use 1.5.2, which also fixes EFA write-completion loss and provider-threading races). KV cache V2 allocates through CUDA VMM (`cuMemCreate`), whose pointers carry no CUDA context; below 1.5.1 the LIBFABRIC backend fails to post transfers on them (#2425).

Config patterns are framed inside Dynamo's deploy spec (Helm values for TRT-LLM workers), not directly inside TRT-LLM. NIXL agent comes up with the worker container, ETCD endpoints come from the Dynamo control plane.

## Observability stack

NIXL emits Prometheus metrics via the (beta) Prometheus exporter. Wire that into a standard inference-stack observability:

| Layer | Tool | What to look at |
|---|---|---|
| Per-transfer NIXL telemetry | `agent.get_xfer_telemetry(handle)` | Per-request latency, bytes, descCount |
| Agent-level NIXL telemetry | NIXL Prometheus / cyclic buffer | Aggregate TX/RX bytes, request counts, error counts, transfer time histogram |
| vLLM | vLLM `/metrics` | TTFT, TPOT, queue depth, KV cache utilization |
| Dynamo | Dynamo planner + worker metrics | Pod-pool occupancy, prefill/decode imbalance |
| Underlying NIC | Mellanox NIC counters / EFA telemetry | bytes_in / bytes_out / errors / RDMA-recv-CQE |
| K8s | kubelet + cAdvisor | CPU / memory / GPU / network |

For dashboards: ship NIXL `agent_xfer_time` histogram alongside vLLM TTFT — TTFT = prefill_compute + xfer_time + decode_first_token. If TTFT degrades but vLLM prefill stays flat, NIXL transfer time is the suspect.

The `vllm-observability` skill covers the vLLM side. The `prometheus-mimir-grafana` skill covers querying the resulting metrics.

## Choosing between connectors

vLLM ships several KV-transfer connectors. NIXL is one. Quick selector:

| Goal | Connector | Why |
|---|---|---|
| Single-node, CPU DRAM tier only | Native `OffloadingConnector` | No network plane needed, zero deps |
| Single-node, NVMe spillover | `LMCacheConnectorV1` | LMCache native NVMe + GDS path |
| Cross-node KV transfer (prefill→decode) | `NixlConnector` | NIXL is the wire-speed transport for this |
| Multi-protocol KV with KVCache-centric design | `MooncakeConnector` | Mooncake has its own engine |
| LMCache-style P2P between vLLM pods | `LMCacheConnectorV1` + `transfer_channel: nixl` | LMCache uses NIXL under the hood |
| Compose: Nixl across nodes + CPU offload locally | `MultiConnector(NixlConnector + OffloadingConnector)` | The vllm-caching skill has this recipe |

The `vllm-caching` skill is the operator reference for this decision tree. NIXL itself is just the transport — choosing the right vLLM connector is a separate decision.
