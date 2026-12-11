---
name: llm-d-best-practices
description: >-
  Deploy, configure, operate and upgrade llm-d, the Kubernetes inference stack
  whose router (the EPP in llm-d-router, formerly llm-d-inference-scheduler)
  routes requests to vLLM or SGLang pods. Covers EndpointPickerConfig scheduling
  profiles, filters, scorers and pickers; approximate and precise prefix-cache
  routing with KV events; flow control (priority bands, fairness policies,
  per-flow queue bounds, Retry-After, admitters, qos-contract) and
  InferenceObjective; P/D disaggregation with the sidecar; active-active EPP and
  hot reload; KEDA autoscaling on EPP metrics; llm_d_epp_* metrics, dashboards
  and tracing; air-gapped install and image mirroring; minor-version upgrades;
  routing tests on llm-d-inference-sim without GPUs.
when_to_use: >-
  Use for llm-d, EPP, InferencePool, kvEventsConfig, precise-prefix-cache-producer,
  a low prefix-cache hit rate behind llm-d, 429 rejected-saturated, an EPP that
  fails at startup after an upgrade ("failed to create KV-events pool",
  zmqEndpoint, allowUntrustedPublishers, KV events over ZeroMQ). Not for a bare vLLM manifest
  (vllm-deployment) or the SGLang Model Gateway (shepherd-model-gateway).
---

# llm-d

llm-d = Gateway API Inference Extension (`InferencePool`) + the llm-d router
(EPP, optional P/D sidecar and coordinator) + vLLM or SGLang pods, installed from
the `guides/` tree of `llm-d/llm-d`. The EPP picks the pod; the model servers
do the work. Most llm-d failures are EPP configuration, KV-event wiring, or a
pinned name that changed between minor versions.

## Versions

| Component | v1.0 (2026-10-20) | v1.1 (2026-12-07) |
|---|---|---|
| Router images + charts (`llm-d-router-endpoint-picker`, `-disagg-sidecar`, `-coordinator`) | v1.0.0 | v1.1.0 |
| `llm-d-kv-cache` (library; indexer now lives in the router) | v1.0.0 | v1.1.0 |
| `llm-d-inference-sim` | v1.0.0 | v1.1.0 (releases renumbered, see `references/testing-with-sim.md`) |
| vLLM image in guides (`docker.io/vllm/vllm-openai`) | v0.31.0 | v0.34.0 |
| SGLang image (`docker.io/lmsysorg/sglang`) | v0.5.22 | v0.5.23 |
| GAIE CRDs (`InferencePool` `inference.networking.k8s.io/v1`) | v1.6.2 | v1.6.2 |
| Gateway API CRDs | v1.6.2 | v1.7.0 |
| LeaderWorkerSet + DisaggregatedSet | 1.0.0 | 1.1.0 |

All core components share major.minor; `llm-d-benchmark` stayed at v1.0.0 for
v1.1. Running model servers on vLLM v0.35.0 (newer than the 1.1 pin): read
`references/upgrade.md` → "Model servers on vLLM 0.35.0" first. Read guides from the `release-1.1` branch or the `v1.1.0` tag, never
`main`: plugin names and defaults move between minors.

## Pick the reference

| Task | Read |
|---|---|
| Install, charts, gateway choice, CRDs, air-gap image list, signatures, EPP HA modes, probes, sizing | `references/install-and-operate.md` |
| Write or debug `EndpointPickerConfig`: profiles, filters, scorers, pickers, producers, hot reload, `--validate-config`, startup failures | `references/epp-config.md` |
| Prefix-cache routing (approximate or precise), KV events, tokenizer pool, hit rate, tiered cache | `references/prefix-cache-routing.md` |
| Priority, fairness, queue bounds, Retry-After, admitters, qos-contract, saturation, InferenceObjective | `references/flow-control.md` |
| P/D or E/P/D disaggregation, sidecar, deciders, data-parallel ranks | `references/disaggregation.md` |
| Active-active EPP (`p2p-syncer`, `redis-syncer`), KEDA autoscaling | `references/scaling-and-ha.md` |
| Metrics, dashboards, alerts, tracing, `doctor analyze` | `references/observability.md` |
| Upgrade 1.0 → 1.1 (and from 0.x), open issues after the 1.1 release | `references/upgrade.md` |
| KV events / ZeroMQ on 1.1: `zmqEndpoint`, `kvEventsConfig`, `allowUntrustedPublishers`, "failed to create KV-events pool", moving a 1.0 deployment to per-pod mode | `references/upgrade.md` → "Upgrading 1.0 → 1.1: KV-events ZMQ (breaking)" |
| Test routing without GPUs | `references/testing-with-sim.md` |

## Rules

1. **Validate before applying.** v1.1: `epp --validate-config --config-file
   epp-config.yaml --pool-name <pool>` exits 0/1 without a cluster. Pass the same
   flags as the real start (`--pool-name` or `--endpoint-selector` is required).
   For a Helm change, render with `helm template --is-upgrade`, extract the
   config, validate it.
2. **Alpha plugins need `--allow-experimental-plugins=true`** or the EPP refuses
   to start. Alpha includes `p2p-syncer`, `redis-syncer`,
   `weighted-fair-share-fairness-policy`, `prefix-cache-aware-admitter`,
   `qos-contract`, `kv-events-source`, `endpoint-health-filter`,
   `session-affinity-*`, `thunder-agent`, all `multicluster-*`.
3. **Precise prefix routing: name the producer on every consumer.** Set
   `prefixMatchInfoProducerName: precise-prefix-cache-producer` on
   `prefix-cache-scorer`, `prefix-cache-affinity-filter`,
   `inflight-load-producer`, `no-hit-lru-scorer`, `prefix-based-pd-decider` and
   `prefix-cache-aware-admitter`.
   Unset, each one silently reads an auto-created approximate producer.
4. **KV events: per-pod subscription, not a shared socket.** Each engine binds
   its own PUB socket (`tcp://*:5556`); the EPP discovers pods and dials them
   (`kvEventsConfig.discoverPods: true`, the default) on
   `podDiscoveryConfig.socketPort` — default 5557, so set it to the engine port. `kvEventsConfig.zmqEndpoint`
   is deprecated in v1.1, and a non-loopback bind fails startup unless
   `kvEventsConfig.allowUntrustedPublishers: true` (any peer can then publish as
   any pod). Migration steps, YAML and checks: `references/upgrade.md`,
   "Upgrading 1.0 → 1.1: KV-events ZMQ (breaking)".
5. **Block granularity matches.** vLLM `--block-size` / SGLang `--page-size` =
   the producer's `blockSizeTokens` (guides: 64). Hash seed and hash algorithm
   need not match the engine in v1.1: the index recomputes its keys from tokens.
6. **Precise routing needs exact tokens.** `token-producer` backend `vllm` (a
   render service running the same model, chat template, parser flags and vLLM
   release as the servers) or `passthrough`. Backend `estimate` is rejected at
   startup.
7. **Flow control is off until `featureGates: [flowControl]`.** Without it the
   `flowControl:` block is ignored except `saturationDetector`, and sheddable
   (negative-priority) requests are rejected on saturation instead of queued.
   Queues, limits and qos-contract counters are per EPP replica.
8. **Keep one EPP replica, or active-passive, unless the plugins are safe
   active-active.** The precise index, `token-load-scorer` accounting, flow-control
   queues and session/rendezvous tables are per replica. Guides set
   `router.epp.replicas: 1` and `flags.ha-enable-leader-election: false`. Use
   Envoy priority routing for failover (`references/scaling-and-ha.md`).
9. **Calibrate `peakPrefillThroughput`.** The guide values (15926/15928 for
   Qwen3-32B TP2 on H100, 33821 for a gpt-oss-120b P/D fleet) are one hardware
   point; run `guides/recipes/router/calibration/calibrate.sh`. A wrong value
   breaks stickiness or hot-spots one pod, and skews token-aware autoscaling.
10. **Metric names are `llm_d_epp_*`.** `inference_extension_*`,
    `llm_d_inference_scheduler_*` and `kvcache_*` are no longer emitted; old
    dashboards and alerts read empty. The metrics port (9090) needs a token with
    `get` on non-resource URL `/metrics` and also serves pprof: keep it internal.
11. **`InferenceObjective` is `llm-d.ai/v1` with `spec.poolRefs`.** v1alpha2
    (`spec.poolRef`) is removed in v1.2. Group `inference.networking.x-k8s.io` is
    unsupported since v1.0.
12. **Strip `X-Vllm-Priority` at the gateway** in front of vLLM: clients can
    otherwise override EPP-assigned priority at the engine.
13. **Change a P/D header or sidecar version in order:** EPP first, then the
    decode pods with the sidecar.
14. **Pin `llm-d-inference-sim` by digest**: tags `v1.1.0`, `v1.2.0` and `latest`
    were repointed when releases were renumbered.

## Engine support

| Feature | vLLM | SGLang |
|---|---|---|
| Approximate prefix routing, load scorers, flow control, admitters | yes | yes |
| Precise prefix routing (KV events) | yes, reference engine | yes (`engineType: sglang`); no replay socket, no `extra_keys` (salted and multimodal requests miss), CPU tier reported as `cpu_pinned` |
| KV-event replay on EPP restart, snapshot (experimental) | yes | no |
| Render on the model server (`--enable-scale-out`) for `token-producer` | yes | no (use the tokenizer pool) |
| P/D sidecar `--kv-connector` | `nixlv2` (default), `shared-storage`, `mooncake`, `offloading` | `sglang` |
| Several DP ranks behind one port (`llm-d.ai/data-parallel-size-local`) | Rust frontend (`vllm-rs serve`) only | multi-port prefill with `reportPrefillRank: true` |
| gRPC parser | `vllminference-parser` | `sglanggrpc-parser` |
| Token-aware / uncached-concurrency autoscaling guides | yes (read `vllm:*`) | inflight/queue/saturation signals only |

## Upgrade 1.0 → 1.1

Beyond rules 4 and 11: an undefined `profileName` or a peer-discovery namespace other
than the pool's now fails startup; `vllmgrpc-parser`, coordinator `use_openai_format`,
endpoint subsetting and sidecar `--decode-chunk-size` are deprecated; router-owned
request fields (`prompt_token_ids`, `kv_transfer_params`) are stripped by default.
Ordered checklist, rollback and the full table: `references/upgrade.md`.

## Related skills

- `vllm-deployment` — model-server pod shape, probes, LWS multi-node, other control planes.
- `vllm-caching` — vLLM KV offload and connectors (`OffloadingConnector`, LMCache, NIXL wiring).
- `lmcache-mp`, `sglang-hicache` — the cache tiers behind tiered-prefix-cache guides.
- `nvidia-nixl` — NIXL transport under P/D (`NIXL_ERR_*`, UCX).
- `keda` — ScaledObject mechanics behind the autoscaling guides.
- `vllm-observability` — the `vllm:*` metrics the EPP scrapes.
- `vllm-configuration` — offline model weights and HF mirrors for air-gapped installs.
- `shepherd-model-gateway` — the alternative router; not llm-d.
