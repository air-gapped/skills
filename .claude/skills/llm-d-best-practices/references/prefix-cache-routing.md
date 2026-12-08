# Prefix-cache routing and KV events

## Contents
- [Choose a mode](#choose-a-mode)
- [Approximate](#approximate)
- [Precise](#precise)
- [Engine side](#engine-side)
- [Tokenizer for precise routing](#tokenizer-for-precise-routing)
- [Measure the hit rate](#measure-the-hit-rate)
- [Low hit rate: causes](#low-hit-rate-causes)
- [Tiered cache (CPU, storage)](#tiered-cache-cpu-storage)

## Choose a mode

| | Approximate (`approx-prefix-cache-producer`) | Precise (`precise-prefix-cache-producer`) |
|---|---|---|
| Knows | what this EPP routed (per-pod LRU) | what each engine actually holds (KV events) |
| Misses | engine evictions, restarts, other routers' traffic | requests before the first event (covered by speculative indexing) |
| Needs | nothing extra (estimate tokenizer) | ZMQ KV events from every pod, exact tokens (render pool), endpoint notifications |
| Active-active EPP | syncs recent hashes via a syncer | per replica; keep one EPP |
| Use when | default; prompts share long literal prefixes | KV hit rate is the goal, pods evict often, or several routers feed one pool |

Consumers (`prefix-cache-scorer`, `prefix-cache-affinity-filter`, `inflight-load-producer`,
`no-hit-lru-scorer`, `prefix-based-pd-decider`, `prefix-cache-aware-admitter`) read the
producer named in `prefixMatchInfoProducerName`; the default is `approx-prefix-cache-producer`.

## Approximate

| Param | Default | Notes |
|---|---|---|
| `autoTune` | true | derives `blockSizeTokens` and `lruCapacityPerServer` from engine metrics |
| `blockSizeTokens` | 64 | values < 64 clamped up |
| `maxPrefixTokensToMatch` | 131072 | wins over `maxPrefixBlocksToMatch` (2048); both 0 = whole prompt (CPU cost) |
| `lruCapacityPerServer` | 31250 | blocks per pod when auto-tune is off or metrics missing |
| `capacityTiers` | [hbm, cpu] | v1.1; index sized to the largest listed tier the engine reports (`vllm:kv_offload_config_info`, `sglang:hicache_host_total_tokens`). vLLM ≤ 0.32.0 / SGLang < 0.5.10: set `[cpu]` plus `lruCapacityPerServer` |
| `syncCrossReplicaState`, `maxSyncedTokens` | true, 2000000 | v1.1; active-active sync window |
| `excludeDecodeWhenDisaggregated` | false | v1.1; record P/D requests on prefill only (set for hybrid Mamba/GDN models) |

Failed requests (error or stream dead before the first chunk) are removed from the
index. The estimate tokenizer ignores `truncate_prompt_tokens` (open #4996).

## Precise

Pipeline: `token-producer` (exact tokens) → `precise-prefix-cache-producer` (index fed
by ZMQ events: BlockStored, BlockRemoved, AllBlocksCleared) → consumers. The index
recomputes its own keys from token IDs plus model, LoRA name, `cache_salt` and
multimodal `extra_keys`; engine hashes are opaque. Only `full_attention`,
`mla_attention` and `sink_full_attention` cache groups are indexed (sliding-window
groups skipped, counted in `llm_d_epp_kv_cache_events_stores_skipped_total`).

Guide config (precise-prefix-cache-routing, v1.1, vLLM):

```yaml
router:
  epp:
    replicas: 1
    flags:
      ha-enable-leader-election: false
    pluginsConfigFile: precise-prefix-cache-routing-plugins.yaml
    pluginsCustomConfig:
      precise-prefix-cache-routing-plugins.yaml: |
        apiVersion: llm-d.ai/v1
        kind: EndpointPickerConfig
        plugins:
        - type: token-producer
          parameters:
            modelName: Qwen/Qwen3-32B
            vllm:
              url: http://precise-prefix-cache-routing-tokenizer:8000
              messagesRenderMode: auto
              responsesRenderMode: auto
        - type: endpoint-notification-source
        - type: precise-prefix-cache-producer
          parameters:
            tokenProcessorConfig: {blockSizeTokens: 64, hashAlgorithm: xxh64}
            speculativeIndexing: true
            indexerConfig: {kvBlockIndexConfig: {enableMetrics: true}}
            kvEventsConfig:
              engineType: vllm
              topicFilter: "kv@"
              concurrency: 8
              discoverPods: true
              podDiscoveryConfig: {socketPort: 5556, replaySocketPort: 5559}
        - type: inflight-load-producer
          parameters: {prefixMatchInfoProducerName: precise-prefix-cache-producer}
        - type: prefix-cache-affinity-filter
          parameters:
            prefixMatchInfoProducerName: precise-prefix-cache-producer
            peakPrefillThroughput: 15926   # Qwen3-32B TP2 H100 only: calibrate
        - type: token-load-scorer
        dataLayer:
          sources:
          - pluginRef: endpoint-notification-source
            extractors: [{pluginRef: precise-prefix-cache-producer}]
        schedulingProfiles:
        - name: default
          plugins:
          - pluginRef: prefix-cache-affinity-filter
          - pluginRef: token-load-scorer
```

`kvEventsConfig`:

| Key | Default | Notes |
|---|---|---|
| `discoverPods` | true | per-pod SUB sockets dialed by the EPP; the supported mode |
| `podDiscoveryConfig.socketPort` | 5557 (guides 5556) | engine PUB port; DP rank *i* uses port + *i* |
| `podDiscoveryConfig.replaySocketPort` | unset (guides 5559) | vLLM replay (ROUTER socket) for EPP restarts; open #4981 plans to replace replay with snapshots |
| `podDiscoveryConfig.snapshotSocketPort` | unset | experimental; needs a vLLM with KV-event snapshots; upgrade the router before enabling it on vLLM |
| `podDiscoveryConfig.podLabelSelector` | guides: all pool pods | set e.g. `llm-d.ai/role=prefill` when decode pods publish no events |
| `podDiscoveryConfig.maxConcurrentReplays` | 8 | |
| `topicFilter` | `kv@` | |
| `concurrency` | 4 (guides 8) | raise when `llm_d_epp_kv_cache_events_pool_queue_depth` approaches `_pool_capacity` |
| `engineType` | `vllm` | `sglang` for SGLang |
| `zmqEndpoint` | "" | deprecated v1.1: EPP binds one socket, pod identity comes from the topic, any peer can spoof any pod |
| `allowUntrustedPublishers` | false | v1.1; required for a non-loopback `zmqEndpoint` |

Other producer params: `speculativeIndexing` (false; guides true) + `speculativeTTL` 2s
cover the gap between routing and the first event; `seedDecodeWhenDisaggregated` false
(hint only the prefill pod); `kvEventsSourceRef` (share a `kv-events-source`; then no
`kvEventsConfig`); `tokenProcessorConfig.hashAlgorithm` `cbor-fnv` default or `xxh64`
(faster; never change it while an index is persisted or shared);
`indexerConfig.kvBlockIndexConfig`: `inMemoryConfig` (default), `costAwareMemoryConfig`
(`size: 2GiB`), or `redisConfig` (`backendType: redis|valkey`);
`indexerConfig.kvCacheBackendConfigs` (`{name, weight, tailOnly}`) tier weights; defaults
`gpu` 1.0, `cpu` 0.8, `cpu_pinned` 0.8 (SGLang), `storage` 0.6, `disk` 0.6,
`shared_storage` 0.4, `external` 0.4, `object_store` 0.2. A configured list replaces the
defaults: list every tier the engines report (a tier with no entry scores 0).

## Engine side

vLLM (guide overlay):

```yaml
args:
- "--block-size=64"
- "--kv-events-config"
- '{"enable_kv_cache_events":true,"publisher":"zmq","endpoint":"$(KV_EVENTS_ENDPOINT)","replay_endpoint":"$(KV_EVENTS_REPLAY_ENDPOINT)","topic":"kv@$(POD_IP):$(POD_PORT)@Qwen/Qwen3-32B"}'
env:
- {name: POD_IP, valueFrom: {fieldRef: {fieldPath: status.podIP}}}
- {name: POD_PORT, value: "8000"}
- {name: KV_EVENTS_ENDPOINT, value: "tcp://*:5556"}
- {name: KV_EVENTS_REPLAY_ENDPOINT, value: "tcp://*:5559"}
ports:
- {containerPort: 5556, name: kv-events}
- {containerPort: 5559, name: kv-replay}
```

SGLang: `--page-size=64 --enable-metrics --kv-events-config
'{"publisher":"zmq","endpoint":"$(KV_EVENTS_ENDPOINT)","topic":"kv@$(POD_IP):$(POD_PORT)@<model>"}'`
— no `enable_kv_cache_events` key, no replay socket; only attention-TP rank 0 publishes.
The topic must end in `@<model>`, or the model name is empty and every lookup misses.

- Hash seed / `--prefix-caching-hash-algo` need not match the EPP in v1.1; set the same
  `PYTHONHASHSEED` across engines only for KV transfer between peers (P2P source).
- NetworkPolicy: allow EPP pods → model-server ports 5556/5559.
- EPP RBAC: get/list/watch pods in the pool namespace.

## Tokenizer for precise routing

v1.1 guides run a dedicated CPU render pool (`vllm launch render`, 2 pods ×
`--renderer-num-workers=4`, Service `<guide>-tokenizer:8000`, a PDB). Alternatives:
render on the model servers (vLLM only, `--enable-scale-out`, `vllm.endpointDiscovery`)
or the chart's tokenizer sidecar (`router.tokenizer.*`).

- Token parity requires the renderer to match the servers: model, tokenizer, chat
  template, tool/reasoning parser flags, vLLM release. A parser mismatch returns 400 on
  tool requests; the request is then routed without cache info (client still gets 200).
- In-flight renders = replicas × workers; the router does not retry a failed render.
  `vllm.timeout` 5s, `vllm.mmTimeout` 30s; optional `vllm.circuitBreaker` (Alpha).
- Air gap: the render pod loads the tokenizer from its local model path or HF cache;
  the EPP needs no hub access.
- A switch to a different tokenizer implementation on the servers (e.g. a fast
  third-party tokenizer) can drop the hit rate when renderer and servers diverge;
  compare against the default HF tokenizer first.

## Measure the hit rate

| Signal | Query |
|---|---|
| Router-predicted share | `sum(rate(llm_d_epp_prefix_predicted_cached_tokens_sum[5m])) / sum(rate(llm_d_epp_prefix_prompt_tokens_sum[5m]))` (label `endpoint_role` in P/D) |
| Delivered share (engine-reported) | `llm_d_epp_request_cached_tokens_sum / llm_d_epp_request_input_tokens_sum` |
| vLLM | `rate(vllm:prefix_cache_hits_total[5m]) / rate(vllm:prefix_cache_queries_total[5m])` |
| SGLang | `sglang:cached_tokens_total{cache_source="device"|"host"}` against prompt tokens; `sglang:cache_hit_rate` is a rolling gauge that drops to 0 after a burst |
| Index health | `llm_d_epp_kv_cache_events_{messages_received_total,zmq_errors_total,subscriber_reconnections_total,pool_queue_depth}`; `llm_d_epp_kv_cache_index_lookup_{requests,hits}_total` (only with `enableMetrics: true`) |
| Render health | `llm_d_epp_token_producer_render_failures_total`, `..._render_duration_seconds` |

Dashboard `llm-d-kv-cache-index` (v1.1) shows index throughput, lookup latency,
subscriber health and router vs engine hit rate. Engine rate clearly above the router
prediction → the index is incomplete. Both low → the workload shares little prefix.
`active_subscribers` alone is not a health check. Offline: `doctor analyze`
(`references/observability.md`) splits the loss into workload, capacity and routing.

Smoke test: 10 requests with a shared ~2k-token prefix, 3 s apart (past the 2 s
speculative TTL); one pod should take most of them.

## Low hit rate: causes

| Cause | Check / fix |
|---|---|
| Consumers read the approximate producer | `prefixMatchInfoProducerName` on every consumer (#4877) |
| No events arrive | port/topic/`topicFilter`, `podLabelSelector`, NetworkPolicy; `messages_received_total` per pod |
| Block size differs | `--block-size`/`--page-size` = `blockSizeTokens` |
| Render failing or divergent | render failure metric; renderer flags = server flags |
| EPP restarted on a warm fleet | replay covers the last 10,000 batches; blocks cached earlier (a shared system prompt) stay unindexed until re-stored; SGLang has no replay |
| SGLang with `cache_salt` or multimodal | SGLang emits no `extra_keys`: these miss |
| EAGLE/MTP lookahead hashing in vLLM | not modelled by the router (#5003); opt-out removed in vLLM v0.35.0 (`references/upgrade.md`) |
| Engine block not a multiple of `blockSizeTokens` | child stores hashed from the wrong offset (#5093); `--block-size` a multiple of 64 |
| Hybrid / sliding-window model | only full-attention groups indexed |
| Affinity filter mis-calibrated | `peakPrefillThroughput`, `affinityThreshold`; `llm_d_epp_prefix_cache_affinity_filter_decisions_total` |
| Active-active EPP without sync, or several routers | approximate index per replica; use a syncer or precise mode |
| Replica scale-out | new pods start cold and stay idle under affinity routing; expect a dip |
| Too small engine KV / heavy eviction | KV usage, `vllm:num_preemptions_total`; add a CPU tier |

## Tiered cache (CPU, storage)

Guides: `tiered-prefix-cache` (vLLM `OffloadingConnector`, LMCache, Mooncake store; SGLang
HiCache), `hyperconverged-cephfs` (v1.1; `OffloadingConnector` + `TieringOffloadingSpec`
on a CephFS RWX PVC built from GPU-node drives), `p2p-kv-cache-sharing`. The tiered
guide routes with one approximate producer per tier:

```yaml
plugins:
- type: approx-prefix-cache-producer
  name: gpu-prefix-cache-producer
  parameters: {capacityTiers: [hbm]}
- type: approx-prefix-cache-producer
  name: cpu-prefix-cache-producer
  parameters: {autoTune: false, lruCapacityPerServer: 19200}
- type: prefix-cache-scorer
  name: gpu-prefix-cache-scorer
  parameters: {prefixMatchInfoProducerName: gpu-prefix-cache-producer}
- type: prefix-cache-scorer
  name: cpu-prefix-cache-scorer
  parameters: {prefixMatchInfoProducerName: cpu-prefix-cache-producer}
- type: no-hit-lru-scorer
  parameters: {prefixMatchInfoProducerName: gpu-prefix-cache-producer}
- type: queue-scorer
- type: kv-cache-utilization-scorer
```

`lruCapacityPerServer` (64-token blocks) = CPU tier bytes per pod ÷ (64 × KV bytes per
token); Qwen3-32B at 256 KiB/token and 300 GiB → 19200. Too large → the router's CPU hit
ratio exceeds the engine's. The vLLM CPU tier lives in `/dev/shm` and counts against the
pod memory limit. With the precise producer, tiers come from the event medium and are
weighted by `kvCacheBackendConfigs`. Connector details: `vllm-caching`, `lmcache-mp`,
`sglang-hicache`. The LMCache overlay pins an older vLLM than the release
(vllm-project/vllm#69358); the kv-cache OBJ backend is broken in v1.1.0 (kv-cache #768).
