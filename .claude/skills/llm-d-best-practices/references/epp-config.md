# EndpointPickerConfig

## Contents
- [Schema](#schema)
- [Defaults the loader injects](#defaults-the-loader-injects)
- [Guide configs](#guide-configs)
- [Plugin catalog](#plugin-catalog)
- [Flags](#flags)
- [Hot reload (v1.1)](#hot-reload-v11)
- [Startup failures](#startup-failures)

## Schema

`apiVersion: llm-d.ai/v1`, `kind: EndpointPickerConfig` (`v1alpha1` still loads with a
deprecation log). Top-level keys:

| Key | Holds |
|---|---|
| `featureGates` | list; `flowControl` (off by default), `haPopulateNonLeaderDatastore` (on). CLI `--feature-gates=name=bool` overrides the file |
| `plugins[]` | `{type, name (defaults to type), parameters}`; several instances of one type need distinct names |
| `schedulingProfiles[]` | `{name, plugins: [{pluginRef, weight}]}`; scorer weight defaults to 1.0 |
| `dataLayer` | `sources[] {pluginRef, extractors[]}`, `discovery {endpoints, peers}`, `crossReplica {syncerPluginRef, syncInterval, publishTimeout}`, `injectDefaults` |
| `flowControl` | `references/flow-control.md` |
| `requestHandler` | `parsers[]`, `dataProducers[]` (run before screeners), `propagatePriority`, `composeFairnessIDs`, `bodyFieldsSanitizationPolicy` |
| `metrics` | `requestTPOTBuckets`, `requestITLBuckets` |

A profile runs filters → scorers (weighted sum) → picker. Admitters, producers,
parsers and header plugins are declared under `plugins` only, never in a profile.

## Defaults the loader injects

- No `schedulingProfiles` → one profile `default` with every filter/scorer/picker listed.
- One profile and no handler → `single-profile-handler`.
- Profile without a picker → first `max-score-picker` in `plugins`, else `max-score-picker`.
- No parsers → `openai-parser`, `anthropic-parser`, `vllmhttp-parser`, `systemone-parser`, `passthrough-parser`.
- `metrics-data-source` + `core-metrics-extractor` (scrapes engine `/metrics`).
- A `token-producer` with backend `estimate` when an approximate producer or
  `prefix-based-pd-decider` needs tokens and none is declared.
- The saturation detector `utilization-detector` is appended as a filter to every
  profile that does not list it, even with flow control off. It drops endpoints whose
  metrics are older than 200ms, whose waiting queue ≥ 5, or KV utilization ≥ 0.8; it
  keeps all endpoints when it would drop all.

## Guide configs

optimized-baseline (v1.1) — guides moved from weighted `prefix-cache-scorer` +
`queue-scorer` + `kv-cache-utilization-scorer` to producers + an affinity filter:

```yaml
apiVersion: llm-d.ai/v1
kind: EndpointPickerConfig
plugins:
- type: approx-prefix-cache-producer
- type: inflight-load-producer
- type: prefix-cache-affinity-filter
- type: token-load-scorer
schedulingProfiles:
- name: default
  plugins:
  - pluginRef: prefix-cache-affinity-filter
  - pluginRef: token-load-scorer
```

Weighted-scorer style (still valid; used by the keda-epp guide):

```yaml
featureGates: [flowControl]
plugins:
- type: queue-scorer
- type: kv-cache-utilization-scorer
- type: prefix-cache-scorer
- type: no-hit-lru-scorer
schedulingProfiles:
- name: default
  plugins:
  - {pluginRef: queue-scorer, weight: 2}
  - {pluginRef: kv-cache-utilization-scorer, weight: 2}
  - {pluginRef: prefix-cache-scorer, weight: 3}
  - {pluginRef: no-hit-lru-scorer, weight: 2}
```

Precise and P/D configs: `references/prefix-cache-routing.md`, `references/disaggregation.md`.

## Plugin catalog

Stability: Stable (compatible), Beta (+2 minor deprecation policy), Alpha (no
guarantee; needs `--allow-experimental-plugins=true`).

### Profile handlers and pickers

| Type | Stab. | Notes |
|---|---|---|
| `single-profile-handler` | Stable | auto-added |
| `disagg-profile-handler` | Beta | P/D and E/P/D; replaces `pd-profile-handler` |
| `header-profile-handler` | Alpha | coordinator drives each stage; header `x-llm-d-epp-profile` |
| `max-score-picker` | Stable | ties broken round-robin |
| `random-picker` | Stable | |
| `weighted-random-picker` | Stable | `temperature` 1.0, `explorationBudget` 0 (> 0 can pick zero-score endpoints) |

Pickers take `maxNumOfEndpoints` (1); with > 1 the post-scheduling plugins see only the first.

### Filters

| Type | Stab. | Notes |
|---|---|---|
| `label-selector-filter` | Stable | `matchLabels`, `matchExpressions`; replaces `by-label`/`by-label-selector` |
| `decode-filter` / `prefill-filter` / `encode-filter` | Beta | label `llm-d.ai/role`; unlabeled pods pass `decode-filter` only |
| `prefix-cache-affinity-filter` | Beta | keeps endpoints with prefix score ≥ `affinityThreshold` (0.80); no-op when none pass; breaks stickiness when sticky TTFT exceeds the best other by `maxTTFTPenaltyMs` (18000); TTFT estimate = in-flight tokens / `peakPrefillThroughput` (calibrate); `explorationProbability` 0; `ttftSource` `prefillThroughput` or `latencyPredictor`. Pair with `weighted-random-picker` to spread inside the sticky set |
| `utilization-filter` | Alpha | `conditions[] {metric: active-requests|running-requests|waiting-queue|kv-cache-utilization, maxValue}` |
| `endpoint-health-filter` | Alpha (v1.1) | ejects on scrape failures or `responseFailureCodes` [502,503]; `ejectionDuration` 30s, `maxEjectionPercent` 100 |
| `session-affinity-filter` | Alpha | `strategy` `encoded_endpoint_header` (`x-session-token`) or `session_id` (header `x-session-id`, TTL 300s); `profileName` must exist |
| `context-length-aware` | Beta | label `llm-d.ai/context-length-range` "min-max"; scorer, filters with `enableFiltering` |
| `slo-headroom-tier-filter` | Beta | latency predictor |
| `multicluster-rendezvous-filter` | Alpha (v1.1) | hub routing; one hub replica or active-passive |

### Scorers

| Type | Stab. | Needs / params |
|---|---|---|
| `prefix-cache-scorer` | Beta | a prefix producer; `prefixMatchInfoProducerName` (default approximate); `matchLengthWeight` 0.0, `matchLengthScaleTokens` 8192 (set ≈ P95 prompt length) |
| `token-load-scorer` | Beta | `inflight-load-producer`; `queueThresholdTokens` 4194304; accounting is per EPP process |
| `active-request-scorer` | Beta | `inflight-load-producer`; `requestTimeout` ignored |
| `queue-scorer` | Beta | engine metrics; min-max normalized waiting queue |
| `kv-cache-utilization-scorer` | Beta | 1 − KV usage |
| `load-aware-scorer` | Beta | `threshold` 128 |
| `running-requests-size-scorer` | Beta | |
| `no-hit-lru-scorer` | Beta | spreads cold prompts by LRU; list a prefix scorer before it; set `prefixMatchInfoProducerName`; `lruSize` 1024 |
| `lora-affinity-scorer` | Beta | `vllm:lora_requests_info` |
| `lora-residency-scorer` | Alpha (v1.1) | `baseModels` required; per-EPP state |
| `session-affinity-scorer` | Alpha | same params as the filter |
| `latency-scorer` | Beta | predicted-latency producer + predictor sidecars |
| `thunder-agent` | Alpha | `references/flow-control.md` |
| `multicluster-{queue,kv-cache-utilization,prefix-cache}-scorer` | Alpha | multicluster data source |

### Data producers and sources

| Type | Stab. | Produces |
|---|---|---|
| `approx-prefix-cache-producer` | Beta | prefix match info from what this router routed |
| `precise-prefix-cache-producer` | Beta | prefix match info from engine KV events |
| `token-producer` | Beta | tokens; backend `estimate` (default, ~4 bytes/token) / `vllm` (render API) / `passthrough` |
| `inflight-load-producer` | Beta | in-flight requests/tokens, uncached tokens; discounts cached prompt tokens |
| `kv-events-source` | Alpha (v1.1) | one KV-event subscription shared by producers (`kvEventsSourceRef`) |
| `predicted-latency-producer` | Beta | TTFT/TPOT predictions |
| `p2p-source-producer` | Alpha | KV P2P for sidecar `--kv-connector=offloading` |
| `metrics-data-source` + `core-metrics-extractor` | Beta | engine metrics; `engineConfigs` per engine (`vllm`, `sglang`, `trtllm-serve`, `triton-tensorrt-llm`, `triton`, `atom`, `tokenspeed`, `vllm-omni`); engine from pod label `llm-d.ai/engine-type` |
| `endpoint-notification-source`, `k8s-notification-source` | Beta | pod add/delete events (precise producer needs the first) |
| `file-discovery` (Beta), `k8s-peer-discovery` (Alpha) | | endpoints without Kubernetes; EPP peers |

### Parsers

`openai-parser`, `anthropic-parser`, `vllmhttp-parser`, `systemone-parser`,
`passthrough-parser`, `vertexai-parser`, `sglanghttp-parser`, `sglanggrpc-parser`,
`vllminference-parser` (v1.1; upstream `vllm.Inference` gRPC). `vllmgrpc-parser` is
deprecated (removal v1.3.0).

## Flags

| Flag | Notes |
|---|---|
| `--config-file` / `--config-text` | only a file can be watched |
| `--watch-config-file` | v1.1 hot reload |
| `--validate-config` | v1.1; validate and exit 0/1; no cluster |
| `--allow-experimental-plugins` | Alpha plugins |
| `--pool-name`, `--pool-namespace`, `--endpoint-selector`, `--endpoint-target-ports` | pool; one of the first or selector required |
| `--emit-endpoint-scores` | per-endpoint scores in dynamic metadata, for debugging a pick |
| `--refresh-metrics-interval` | must stay below the saturation detector's staleness threshold |
| `--total-queued-requests-metric` and other metric-name flags | deprecated; use `core-metrics-extractor` `engineConfigs` |
| `--fairness-id-metric-label-limit` | caps `fairness_id` label cardinality |

## Hot reload (v1.1)

- Enable: chart `router.epp.watchConfigFile: true` with `router.epp.pluginsConfig`
  (structured), or flags `--watch-config-file --config-file <path>`. Setting
  `router.epp.flags.watch-config-file=false` at the same time fails the chart.
- Applies in place: plugin lists and weights inside **existing** `schedulingProfiles`
  (also during `helm upgrade`).
- Rejected (last valid config keeps running, `result=unsupported`, log "fields outside
  schedulingProfiles changed"): adding, removing or renaming a profile; any change to
  `plugins` parameters, `dataLayer`, `flowControl`, `featureGates`, `requestHandler`.
  These need a rollout.
- The first switch to the watcher or to structured values rolls the pods once.
- Mount the ConfigMap as a directory; a `subPath` mount never updates. File limit 1 MiB.
- Metrics: `llm_d_epp_config_reload_total{result=success|invalid|unsupported|read_error|watch_error}`,
  `llm_d_epp_config_active_generation`, `llm_d_epp_config_last_reload_success_timestamp_seconds`.
- Before `helm upgrade`: `helm template --is-upgrade`, extract the config, run
  `epp --validate-config --watch-config-file --config-file epp-config.yaml --pool-name <pool>`.
  A rejected reload leaves pods on the old scheduler: `helm rollback`.
- v1.0 has no watcher: every config change restarts the EPP.

## Startup failures

| Message or cause | Fix |
|---|---|
| `scheduling profile 'X' is not defined` (v1.1) | `profileName` on `session-affinity-filter/scorer` or `topology-stamp-handler` must name a profile in `schedulingProfiles` (or the implicit `default`) |
| `deciders.prefill plugin not found` | declare the decider plugin in `plugins` |
| schedulingProfiles reference an undefined plugin | every `pluginRef` must match a plugin `name` |
| Alpha plugin without the flag | `--allow-experimental-plugins=true` |
| precise producer + `token-producer` backend `estimate` | backend `vllm` or `passthrough` |
| `failed to create KV-events pool: kvEventsConfig.zmqEndpoint "..." binds a non-loopback address...` | per-pod discovery, or `allowUntrustedPublishers: true` behind a NetworkPolicy; full migration in `references/upgrade.md` |
| peer discovery in another namespace than the pool (v1.1) | same namespace |
| `p2p-syncer` without `dataLayer.discovery.peers` | add `k8s-peer-discovery` |
| `either pool-name or endpoint-selector must be set` | pass `--pool-name` (also to `--validate-config`) |
| unknown field `udsTokenizerConfig`, `tokenizersPoolConfig`, `kvBlockScorerConfig`, top-level `saturationDetector`/`parser` | removed before v1.0; `references/upgrade.md` |
| `lasDecayFactor` on `program-aware-fairness` | use `lasHalfLifeSeconds` |
| `multicluster-rendezvous-filter` without `multicluster-metrics-extractor` | add the extractor |
