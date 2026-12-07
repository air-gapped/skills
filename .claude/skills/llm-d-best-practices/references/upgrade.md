# Upgrade

## Contents
- [1.0 → 1.1 checklist](#10--11-checklist)
- [Changes that need action](#changes-that-need-action)
- [0.x → 1.0 renames and removals](#0x--10-renames-and-removals)
- [Open issues after the 1.1 release](#open-issues-after-the-11-release)

## 1.0 → 1.1 checklist

1. Read the router v1.1.0 release notes ("Upgrade Steps & Deprecations") and the
   umbrella v1.1.0 notes; component deprecations live in the router notes only.
2. Mirror new images and charts (`references/install-and-operate.md`); bump guide pins:
   `ROUTER_CHART_VERSION=v1.1.0`, Gateway API v1.7.0, LWS 1.1.0, vLLM v0.34.0.
3. Apply CRDs first: router `manifests.yaml` (InferenceObjective/InferenceModelRewrite),
   GAIE v1.6.2 (unchanged). Helm does not upgrade CRDs.
4. Edit the EPP config for every row in the next table; run
   `epp --validate-config --config-file <file> --pool-name <pool>` with the v1.1.0 image.
5. Upgrade the EPP, then sidecars/coordinator, then model servers. Watch
   `llm_d_epp_ready_endpoints`, error ratio, prefix hit rate.
6. Rollback: `helm rollback` the router release together with the v1.0 EPP config; a
   v1.0 EPP refuses config keys it does not know.

## Changes that need action

| Change | Action |
|---|---|
| `kvEventsConfig.zmqEndpoint` deprecated; non-loopback bind fails startup | drop it; engines bind `tcp://*:5556`; EPP `discoverPods: true` + `podDiscoveryConfig.socketPort`; or `allowUntrustedPublishers: true` behind a NetworkPolicy |
| Startup fails on undefined `profileName` (`session-affinity-filter/scorer`, `multicluster-session-affinity-filter`, `topology-stamp-handler`) | fix the name |
| Startup fails when peer discovery namespace ≠ pool namespace | align namespaces |
| Legacy keys `inference.networking.k8s.io/active-ports` and `/engine-type` no longer read | relabel/annotate pods with `llm-d.ai/active-ports`, `llm-d.ai/engine-type` |
| `vllmgrpc-parser` deprecated (removal v1.3.0) | `vllminference-parser` |
| Coordinator `use_openai_format` deprecated | `worker_format: passthrough` (was true) / `tokens` (was false; needs a `render` step); never both |
| Coordinator `server.write_timeout` removed | delete it |
| Endpoint subsetting (`envoy.lb.subset_hint`, `x-gateway-destination-endpoint-subset`, `--disable-endpoint-subset-filter`) deprecated (conflicts with flow control) | select pods with `label-selector-filter` or separate pools |
| Sidecar `--decode-chunk-size` deprecated | remove |
| Body-field sanitization on by default | clients that sent `prompt_token_ids`/`kv_transfer_params` lose them; `trustCaller` only behind the coordinator |
| `InferenceObjective` v1alpha2 removed in v1.2 | move to `llm-d.ai/v1` + `poolRefs` now |
| Guides: tokenizer pool replaces render-on-model-servers (precise guide) | add the render pool or keep `vllm.endpointDiscovery` deliberately |
| Guides: `optimized-baseline` uses producers + `prefix-cache-affinity-filter` + `token-load-scorer` | optional; calibrate `peakPrefillThroughput` before adopting |
| `flow_id` and `target_model_name` metric labels bounded; predicted-latency label swap | adjust dashboards |
| `llm-d-inference-sim` releases renumbered | re-pin (`references/testing-with-sim.md`) |
| WVA references removed | migrate to KEDA (`references/scaling-and-ha.md`) |
| TPU P/D overlays: `kv_ip` removed from `--kv-transfer-config` (vLLM dropped the field) | remove it from custom overlays |
| ROCm: upstream `docker.io/vllm/vllm-openai-rocm`; `ghcr.io/llm-d/llm-d-rocm` deprecated | switch images |

New opt-ins worth reviewing after the upgrade: hot reload, `--validate-config`, ext_proc
mTLS, per-flow queue bounds and Retry-After, weighted fair share, prefix-cache-aware
admitter, qos-contract, p2p-syncer, `endpoint-health-filter`, image digest pinning, PDBs.

## 0.x → 1.0 renames and removals

| Old | New |
|---|---|
| repo/images `llm-d-inference-scheduler` | `llm-d-router`; images `llm-d-router-endpoint-picker`, `-disagg-sidecar`, `-coordinator`; charts `llm-d-router-{standalone,gateway}` |
| GAIE Helm chart | router charts; GAIE CRDs only |
| `InferencePool` `inference.networking.x-k8s.io` | `inference.networking.k8s.io/v1` only (migrate pools before upgrading) |
| InferenceObjective group `inference.networking.x-k8s.io` | `llm-d.ai` |
| EPP config `llm-d.ai/v1alpha1` | `llm-d.ai/v1` |
| `dataLayer.crossReplicaSyncerPluginRef` / `crossReplicaSyncInterval` / `crossReplicaPublishTimeout` | `dataLayer.crossReplica.{syncerPluginRef,syncInterval,publishTimeout}` |
| `dataLayer.discovery.pluginRef` | `dataLayer.discovery.endpoints.pluginRef` |
| top-level `saturationDetector`, `parser` | `flowControl.saturationDetector`, `requestHandler.parsers` |
| `pd-profile-handler` | `disagg-profile-handler` |
| `data-parallel-profile-handler` | `single-profile-handler` |
| `precise-prefix-cache-scorer` | `precise-prefix-cache-producer` + `prefix-cache-scorer` with `prefixMatchInfoProducerName` |
| `by-label`, `by-label-selector` | `label-selector-filter`, `decode-filter`/`prefill-filter`/`encode-filter` |
| `tokenizer` plugin; `udsTokenizerConfig`; `indexerConfig.tokenizersPoolConfig`; `kvBlockScorerConfig` | `token-producer`; removed (unknown field fails startup) |
| annotation `inference.networking.k8s.io/active-ports`, label `inference.networking.k8s.io/engine-type` | `llm-d.ai/active-ports`, `llm-d.ai/engine-type` (old keys still read in v1.0, ignored in v1.1) |
| role label `both` | `prefill-decode` |
| sidecar `--vllm-port` | `--model-server-port` (8200) |
| coordinator headers `EPP-Profile`, `X-AP-Mode`, `X-Team`, `X-Request-Timeout-Seconds` | `x-llm-d-epp-profile`, `x-llm-d-async-mode`, `x-llm-d-tenant`, `x-llm-d-request-timeout-seconds` |
| `x-prefiller-host-port` | `x-llm-d-prefiller-host-port` (EPP first, then sidecars) |
| metrics `inference_extension_*`, `llm_d_inference_scheduler_*`, `kvcache_*` | `llm_d_epp_*` |
| WVA | KEDA on EPP metrics |

Behaviour changes in 1.0: precise producer requires a `token-producer` with backend
`vllm`; approximate `blockSizeTokens` default 64; prefix hashes changed (mixed-version
EPP replicas disagree until all upgraded); error bodies are JSON envelopes; plugins must
declare the request attributes they read/write (undeclared writes fail the request).

## Open issues after the 1.1 release

| Repo # | Impact | Workaround |
|---|---|---|
| router #5047 | `X-Vllm-Priority` from clients overrides EPP priority (vLLM) | strip at the gateway |
| router #5029 | SGLang queue sizes inflated with `--enable-metrics-for-all-schedulers` | do not set it |
| router #4992 | WebSocket upgrades bypass scheduling (random decode pod) | route realtime traffic separately |
| router #4936/#4938 | Mooncake sidecar 502 with `--data-parallel-start-rank > 0` | avoid that layout |
| router #4877 | precise producer silently replaced by approximate when consumers lack the producer name | set `prefixMatchInfoProducerName` everywhere |
| router #4996 | `truncate_prompt_tokens` pollutes the approximate index | — |
| router #5003 | vLLM EAGLE/MTP lookahead hashing not modelled → precise misses | — |
| router #4644 | changing the EPP metrics port breaks Service/ServiceMonitor | keep 9090 |
| router #4844 | `kv_cache_events_missed_total` over-counts during replay cooldown | don't page on it alone |
| router #4970 | predicted-latency TPOT divided by chunks, not tokens | — |
| llm-d #3249 | uncached-concurrency autoscaler scales decode to max on 404s | fix model names; cap `maxReplicaCount` |
| llm-d #3196 | prefix hit rate 97% → 80% after switching servers to a fast third-party tokenizer | back to the default HF tokenizer |
| kv-cache #768 | OBJ offload backend raises TypeError on every offload/load | don't use OBJ |

Re-check states with `gh issue view <n> -R llm-d/<repo>` before quoting them.
