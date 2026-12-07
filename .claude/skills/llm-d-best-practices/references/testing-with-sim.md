# Testing routing without GPUs: llm-d-inference-sim

## Contents
- [Version trap](#version-trap)
- [Deploy as a fake vLLM pool](#deploy-as-a-fake-vllm-pool)
- [Settings that matter for routing tests](#settings-that-matter-for-routing-tests)
- [What a sim test proves and what it does not](#what-a-sim-test-proves-and-what-it-does-not)
- [Recipes](#recipes)

## Version trap

Sim releases were renumbered to align with llm-d: old v1.1.0 → v1.0.1, old v1.2.0 →
v1.0.2; the current v1.1.0 (2026-12-03) is new. Image tags `v1.1.0` and `latest` were
repointed and `v1.2.0` will be overwritten. Pin `ghcr.io/llm-d/llm-d-inference-sim` by
digest. Router v1.1.0 dev manifests still reference `v1.2.0`; replace it.
`--force-dummy-tokenizer` was removed in v1.0.0 (some benchmark overlays still pass it).

## Deploy as a fake vLLM pool

```yaml
spec:
  replicas: 3
  template:
    metadata:
      labels: {llm-d.ai/engine-type: vllm, <pool selector labels>}
    spec:
      initContainers:
      - name: vllm-render            # native sidecar (K8s >= 1.29): real tokenizer
        image: docker.io/vllm/vllm-openai-cpu:v0.34.0
        restartPolicy: Always
        command: ["vllm"]
        args: ["launch", "render", "Qwen/Qwen3-32B", "--port=8082"]
      containers:
      - name: vllm-sim
        image: ghcr.io/llm-d/llm-d-inference-sim@sha256:<digest>
        args: ["--model", "Qwen/Qwen3-32B", "--port", "8000",
               "--render-url", "http://localhost:8082",
               "--enable-kvcache", "--block-size", "64",
               "--zmq-endpoint", "tcp://*:5556",
               "--max-num-seqs", "16",
               "--prefill-time-per-token", "200us", "--inter-token-latency", "20ms"]
        env:
        - {name: POD_IP, valueFrom: {fieldRef: {fieldPath: status.podIP}}}
        - {name: POD_NAME, valueFrom: {fieldRef: {fieldPath: metadata.name}}}
```

- The render sidecar needs the tokenizer files (air gap: mount them, set `HF_HUB_OFFLINE=1`).
- `POD_IP` is mandatory with `--enable-kvcache`. Default topic is
  `kv@<POD_IP>:<port>@<model>`, matching what the EPP expects.
- `--zmq-endpoint` with `*` or `::` = the sim listens (EPP dials per pod, the supported
  mode); a host address = the sim dials an EPP-bound socket (deprecated `zmqEndpoint` mode,
  needs `allowUntrustedPublishers`, used in router e2e only).
- Boolean flags: `--enable-kvcache`, `--enable-kvcache=true` or `--no-enable-kvcache`;
  `--enable-kvcache false` (separate word) is refused. An unknown YAML key fails startup.

## Settings that matter for routing tests

| Area | Keys (CLI = YAML) |
|---|---|
| Capacity / queueing | `max-num-seqs` (5), `max-waiting-queue-length` (1000), `max-model-len` (1024) |
| Latency | `latency-calculator: per-token` (prefill = `prefill-overhead` + uncached tokens × `prefill-time-per-token`; cache hits shorten TTFT) or `constant` (`time-to-first-token`, cache hits ignored); `inter-token-latency`; `time-factor-under-load` ≥ 1.0; `kv-cache-transfer-latency` / `-time-per-token` for P/D; std-devs capped at 30% |
| KV cache | `enable-kvcache`, `kv-cache-size` (1024 blocks), `block-size` (16; set to the EPP `blockSizeTokens`), `event-batch-size`, `kv-events-replay-endpoint` |
| KV-event faults (v1.1) | `kv-event-flush-interval` (1s), `kv-event-delay`, `kv-event-drop-rate` (0..1; skips sends but advances the sequence → tests gap handling) |
| Load shaping per pod | `--fake-metrics '{"running-requests":"oscillate:0:10:5s","waiting-requests":30,"kv-cache-usage":0.4}'` or `POST /admin/config` at runtime; with fake metrics on, only fakes are reported |
| Failures | `failure-injection-rate` (0-100), `failure-types` (`rate_limit`, `server_error`, `context_length`, ...) |
| Topology | `data-parallel-size` (ranks on port, port+1, ...), P/D via `kv_transfer_params.do_remote_prefill` |
| Startup | `startup-duration` (`/health/ready` returns 503 until elapsed) |
| Output | `mode: echo` (deterministic) or `random`; `reasoning-percentage`, `stream-interval` (v1.1) |
| Engine | `--engine sglang` is experimental: no KV cache, no KV events, no render, no LoRA, no gRPC |

## What a sim test proves and what it does not

| Meaningful | Not meaningful |
|---|---|
| EPP config loads; profiles, filters, scorer wiring, hot reload | absolute latency, throughput, capacity numbers |
| flow control: bands, per-flow bounds, 429/503 + Retry-After, fairness splits | saturation thresholds tuned to real KV and queue behaviour (KV usage is synthetic) |
| P/D decider decisions, sidecar plumbing, header flow | NIXL transfers, `vllm:nixl_*`, KV transfer failures |
| precise-routing plumbing: subscriptions, topic format, replay, gaps, drops | hit rates with the regex tokenizer (no `--render-url`): pseudo token IDs break prefix hashing |
| approximate/precise stickiness shape with a render sidecar | CPU/offload tiers (GPU tier only), preemption (never happens), speculative decoding |
| KEDA triggers, EPP metrics, dashboards, alerts | tool/reasoning parser behaviour, predicted-latency accuracy, engine startup time |

The sim's `vllm:*` metrics are a subset; `vllm:num_preemptions_total` is 0 unless faked.
Thresholds measured on the sim do not transfer to GPUs.

## Recipes

- **Prefix stickiness:** 3 sim pods + render sidecar, `--enable-kvcache`, block size 64,
  per-token latency; send 10 requests sharing a 2k-token prefix 3 s apart; expect one pod
  to take most; compare `llm_d_epp_prefix_predicted_cached_tokens` with
  `vllm:prefix_cache_hits_total` from the sims.
- **Flow control:** `max-num-seqs: 2`, long `inter-token-latency`; drive two fairness IDs
  and two objectives; read `llm_d_epp_flow_control_queue_size` and the 429
  `retry-after` / `x-llm-d-request-dropped-reason` headers.
- **Index recovery:** restart the EPP mid-load with `kv-events-replay-endpoint` set, then
  with `kv-event-drop-rate: 0.1`; watch `llm_d_epp_kv_cache_events_*`.
- **Scorer response to load:** `--fake-metrics` per pod (`POST /admin/config`) to skew one
  pod's queue and KV usage; check picks with `--emit-endpoint-scores`.
- **Offline config check:** `epp --validate-config` needs no sim at all.
- Local dev env: llm-d-router `make env-dev-kind` (`VLLM_SIM_MODE=echo|random`).
