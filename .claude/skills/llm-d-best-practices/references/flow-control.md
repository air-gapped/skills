# Flow control, priority, admission

## Contents
- [Model](#model)
- [Enable and size](#enable-and-size)
- [Rejections and Retry-After](#rejections-and-retry-after)
- [Fairness and ordering policies](#fairness-and-ordering-policies)
- [Saturation detectors and usage limits](#saturation-detectors-and-usage-limits)
- [Admitters and qos-contract (v1.1)](#admitters-and-qos-contract-v11)
- [InferenceObjective](#inferenceobjective)
- [Several EPP replicas](#several-epp-replicas)
- [Metrics](#metrics)
- [Open issues](#open-issues)

## Model

Request → priority band (from the InferenceObjective) → flow (fairness ID) → queue.
Dispatch: strict band order (highest priority first), the fairness policy picks a flow
inside the band, the ordering policy picks a request inside the flow. Requests wait
while the saturation detector says the pool is full, bounded by TTL and capacity.

| Input | Header / source |
|---|---|
| Objective (→ priority) | `x-llm-d-inference-objective` (alias `x-gateway-inference-objective`, deprecated) naming an InferenceObjective in the pool namespace; none = priority 0 |
| Fairness ID (flow) | `x-llm-d-inference-fairness-id` (alias `x-gateway-inference-fairness-id`, deprecated); missing = one default flow; `requestHandler.composeFairnessIDs` + `agent-identity` → `<tenant>/<session>` |
| Queue TTL | `x-llm-d-inference-ttl` (Go duration): shortens a finite TTL, never extends |
| SLO deadline | `x-llm-d-slo-ttft-ms` (for `slo-deadline-ordering-policy`) |

Priority < 0 = sheddable. Gate off: sheddable requests get 429 as soon as the pool is
saturated. Gate on: they queue in their band like others and are shed by band
capacity, TTL or eviction. The fairness ID comes from the client: authenticate it upstream.

## Enable and size

```yaml
featureGates: [flowControl]
flowControl:
  maxBytes: 8Gi                # global; set below the EPP memory limit (default unlimited)
  defaultRequestTTL: 60s       # 0s = unbounded
  noEndpointRequestTTL: 300s   # waiting room while the pool has no endpoints (scale from zero)
  defaultPriorityBand:         # template for priorities not listed
    maxRequests: "1000"        # default 5000
    maxBytes: 16Mi             # default 1G
    maxRequestsPerFlow: "100"  # v1.1
    maxBytesPerFlow: 1Mi       # v1.1
  defaultNegativePriorityBand:
    maxRequests: "50"          # small = sheddable traffic is rejected quickly
  priorityBands:
  - priority: 100
    orderingPolicyRef: edf-ordering-policy
    fairnessPolicyRef: round-robin-fairness-policy
  saturationDetector:
    pluginRef: utilization-detector
```

Other keys: `maxRequests` (global), `usageLimitPolicyPluginRef`,
`bandSelectionPolicyPluginRef` (default `strict-band-selection-policy`), `enableEviction`
(evict in-flight priority < 0 requests under demand), `crossReplica`. Quantities use
Kubernetes quantity syntax. A `defaultNegativePriorityBand` value of 0 means "unset",
not zero capacity. Through Helm the block lives inside the EPP config text
(`router.epp.pluginsCustomConfig` / `pluginsConfig`); a change to it is not hot-reloadable.

## Rejections and Retry-After

| Status | `x-llm-d-request-dropped-reason` | When | `retry-after` |
|---|---|---|---|
| 429 | `rejected-saturated` | band or global capacity full | yes (v1.1): projected drain, whole seconds, cap 30 s, suppressed under 0.5 s; not configurable |
| 429 | `rejected-flow-limit` | only the flow's own `maxRequestsPerFlow`/`maxBytesPerFlow` hit (v1.1) | no |
| 429 | `rejected-ttl-expired` | queued past TTL, pool has endpoints | no |
| 503 | `rejected-no-endpoints` | pool empty (any capacity refusal, or TTL expiry) | no |
| 429 / 400 | `rejected-over-quota` / `rejected-size-limit` | qos-contract | 429 yes |
| 503 | `rejected-shutting-down`, `rejected-context-cancelled` | drain, client gone | no |
| 500 | `rejected-internal` | flow-control internal error | no |
| — | `evicted`, `evicted-queue-pressure`, `evicted-priority` | eviction | |

Bodies are JSON error envelopes (OpenAI shape; Anthropic shape on `/v1/messages`).
Clients should honour `retry-after` with jitter and treat `rejected-flow-limit` as
"slow this tenant down", not "the pool is full".

## Fairness and ordering policies

| Type | Role | Stab. | Notes |
|---|---|---|---|
| `global-strict-fairness-policy` | fairness | Stable, default | best head request across flows |
| `round-robin-fairness-policy` | fairness | Beta | equal dispatch turns per flow |
| `weighted-fair-share-fairness-policy` | fairness | Alpha (v1.1) | share by weight on token cost |
| `program-aware-fairness` | fairness | Beta | `strategy: las`; `lasHalfLifeSeconds` 60 (`lasDecayFactor` removed) |
| `fcfs-ordering-policy` | ordering | Stable, default | |
| `edf-ordering-policy` | ordering | Beta | deadline = enqueue + TTL; starvation risk for no-deadline requests |
| `slo-deadline-ordering-policy` | ordering | Beta | deadline from `x-llm-d-slo-ttft-ms` |

Weighted fair share (needs `--allow-experimental-plugins`):

```yaml
plugins:
- type: weighted-fair-share-fairness-policy
  parameters:
    flowWeights: {team-a: 7, team-b: 3}
    defaultFlowWeight: 1
    costPerRequest: 0          # default 0
    costPerInputToken: 0       # default 1
    costPerOutputToken: 1      # default 2; this example shares generation only
    idleTtlSeconds: 3600
flowControl:
  defaultPriorityBand:
    fairnessPolicyRef: weighted-fair-share-fairness-policy
```

The flow with the smallest virtual service (Σcost/weight) is served next; cost is
charged at completion, so the split lags with few slots or long requests; no idle
credit. All-zero costs fail startup. It has no smoothing parameter. Open #4998: paths
handled only by `passthrough-parser` are charged 0. Metrics
`llm_d_epp_weighted_fair_share_{virtual_service,flow_weight}`.

## Saturation detectors and usage limits

| Detector | Params (default) | Notes |
|---|---|---|
| `utilization-detector` (default) | `queueDepthThreshold` 5, `kvCacheUtilThreshold` 0.8, `metricsStalenessThreshold` 200ms, `headroom` 0, `stalenessPolicy` `saturated` | endpoint score = max(queue/threshold, kv/threshold), pool = mean; stale = saturated, so a scrape outage halts dispatch (`ignore` excludes stale endpoints) |
| `concurrency-detector` | `maxConcurrency` 100, `concurrencyMode` requests/tokens/hybrid, `maxTokenConcurrency` 1000000, `endpointOverrides` | open loop, blind to KV pressure; counts dispatch reservations |
| `max-saturation-detector` | `detectors: [...]`, optional `stages` | max of children |

- The detector is also a scheduling filter (auto-injected in every profile).
- `--refresh-metrics-interval` must be below `metricsStalenessThreshold`.
- P/D pools: saturation per stage from `llm-d.ai/role`; backpressure on max(prefill, decode);
  pods with an empty role label count as decode capacity but get no traffic (#4909).
- Pool saturation pinned at exactly 1.0 with `llm_d_epp_flow_control_stale_endpoints` > 0
  = scrape outage, not overload.

Usage-limit policies (gate dispatch per band against saturation):
`static-usage-limit-policy` (default, ceiling 1.0), `priority-holdback-policy` (Beta),
`soft-reflective-ceiling-policy` (Alpha), peer-demand policy (Alpha, v1.1, reads peers'
band demand via `flowControl.crossReplica`).

```yaml
plugins:
- type: priority-holdback-policy
  name: holdback
  parameters: {shape: linear, domain: rank, minCeiling: 0.4, maxCeiling: 0.9}
  # or domain: explicit, ceilings: {100: 0.95, 50: 0.70, 10: 0.30}
flowControl:
  usageLimitPolicyPluginRef: holdback
```

## Admitters and qos-contract (v1.1)

Admitters act only on priority < 0 and run before scheduling; declare them under
`plugins` only.

**`prefix-cache-aware-admitter`** (Alpha): above `shedThreshold` saturation, admit a
sheddable request only if some pod has prefix hit ratio ≥ `minHitRatio`, the prompt is
under one block, or uncached tokens < `minUncachedTokens`; else 429 (or
`shedStatusCode: 503`).

```yaml
plugins:
- type: approx-prefix-cache-producer
- type: concurrency-detector
  parameters: {concurrencyMode: hybrid, maxConcurrency: 32, maxTokenConcurrency: 40000}
- type: inflight-load-producer
- type: prefix-cache-aware-admitter
  parameters:
    saturationDetectorRef: concurrency-detector
    shedThreshold: 0.85
    minHitRatio: 0.6
    prefixMatchInfoProducerName: approx-prefix-cache-producer   # or the precise producer
```

Metric `llm_d_epp_prefix_cache_aware_admitter_decisions_total{outcome}`
(`shed_cold`, `admitted_hot`, ...).

**`qos-contract`** (Alpha, request-header plugin, runs before flow control): maps teams to
classes (priorities); out-of-contract traffic drops one class; the lowest class gets
429/400. Starts in `mode: report-only`; switch to `enforce-limits` after reading
`llm_d_epp_qos_contract_decisions_total`.

```yaml
- type: qos-contract
  parameters:
    mode: enforce-limits
    teamHeader: x-llm-d-inference-fairness-id   # default
    outputTokenWeight: 2
    defaultOutputReservation: 1000
    classes:                       # highest first, strictly decreasing
    - {name: critical, priority: 100}
    - {name: standard, priority: 10}
    - {name: batch, priority: -10}
    defaultTeam: {class: standard}
    teams:
    - {id: team-a, class: critical, maxConcurrency: 20, maxPromptTokens: 8192, maxOutputTokens: 4096}
    - {id: evals, class: batch, dailyTokens: 50000000}
```

Counters are in memory per EPP replica (divide commits by replicas); the daily budget is
a UTC day; input tokens are estimated as bytes/4. Do not combine `enforce-limits` with
`agent-lineage` yet.

Others: `latency-slo-admitter` (Beta, predicted latency), `probabilistic-admitter` (Beta).
**`thunder-agent`** (Alpha; guide `thunder-agent`): session admission for agentic
traffic — one instance acts as scorer, saturation detector and band fairness policy,
holds excess sessions queued so admitted sessions keep their KV; requires
`agent-identity`; set `defaultRequestTTL` above its `forceAdmitTimeout` (5m) or "0s";
needs vLLM `cache_config_info`; ledger per EPP replica.

## InferenceObjective

```yaml
apiVersion: llm-d.ai/v1
kind: InferenceObjective
metadata: {name: premium-traffic, namespace: <pool namespace>}
spec:
  priority: 100          # int, unset = 0, negative = sheddable
  poolRefs:              # 1-16 pools, or poolSelector (non-empty); both = union
  - name: default-pool
```

- v1.0 and v1.1 serve `llm-d.ai/v1` and `llm-d.ai/v1alpha2`; v1alpha2 (`spec.poolRef`)
  returns a deprecation warning and is removed in v1.2. Migrate in place: apiVersion →
  `llm-d.ai/v1`, `poolRef: {name: X}` → `poolRefs: [{name: X}]`. Reapply the router
  `manifests.yaml` CRDs first (Helm does not upgrade CRDs).
- `inference.networking.x-k8s.io` objectives are not read since v1.0.
- Status condition `Accepted` shows whether the EPP took it.

## Several EPP replicas

Queues, limits, fairness accounting and qos counters are per replica: N active replicas
queue up to N × each limit and can dispatch N × pool capacity without a syncer.
`flowControl.crossReplica` (v1.1, with `redis-syncer` or `p2p-syncer`) publishes per-band
queued demand; it changes dispatch only through the peer-demand policy or
concurrency-detector reservations. Fixed share per replica:

```yaml
plugins:
- type: inflight-load-producer
- type: inflight-load-producer
  name: admission-load
  parameters: {syncCrossReplicaState: false}
- type: concurrency-detector
  parameters: {maxConcurrency: 5, inFlightLoadProducerName: admission-load}  # 10 per pod / 2 replicas
flowControl:
  saturationDetector: {pluginRef: concurrency-detector}
```

## Metrics

`llm_d_epp_flow_control_queue_size`, `_queue_bytes` (by `fairness_id`, `priority`),
`_request_queue_duration_seconds{outcome}`, `_requests_total{outcome}` (e.g.
`RejectedCapacity`, `EvictedTTL`, `EvictedNoEndpoints`), `_pool_saturation{stage}`,
`_stale_endpoints`, `_detector_saturation`, `_capacity_utilization_requests/_bytes` (per
band), `_global_capacity_utilization_*`, `_peer_queued_requests`. Dashboard
`llm-d-router-fairness-ids` (v1.1). Cap label cardinality with
`--fairness-id-metric-label-limit`.

## Open issues

| # | Impact |
|---|---|
| router #5047 | client `X-Vllm-Priority` overrides EPP priority at vLLM — strip it at the gateway |
| #4208 | flow control unsafe when one EPP serves both prefill and decode legs |
| #4999 | gate off: a P/D pool keeps admitting sheddable requests while one stage is saturated |
| #4611 | utilization detector misses requests between dispatch and PreRequest (overshoot in bursts) |
| #4662 | a draining EPP cannot dispatch held requests |
| #4998 | weighted fair share charges 0 on passthrough-parser paths |
| #4646 | saturation filter injected even with the gate off |
| #5012 | utilization detector off-by-one at `headroom` 0.1 |
