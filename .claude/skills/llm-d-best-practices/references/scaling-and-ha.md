# Scaling: active-active EPP and autoscaling

## Contents
- [Active-active EPP](#active-active-epp)
- [What is shared](#what-is-shared)
- [Autoscaling model servers](#autoscaling-model-servers)
- [ScaledObject rules](#scaledobject-rules)

## Active-active EPP

Run one EPP (or active-passive, `references/install-and-operate.md`) unless the
throughput needs more: measured scaling 1 → 1.0×, 2 → 2.0×, 3 → 2.7×, 4 → 3.5×.
Active-active is safe with stateless plugins, session affinity, or plugins that read
only engine metrics. The v1.1 Active-Active design is still an RFC; the syncers are Alpha.

| Syncer | Config | Needs |
|---|---|---|
| `redis-syncer` (v1.0+) | chart `router.epp.haMode: all-active` + `router.epp.crossReplica.enabled: true` + `router.epp.crossReplica.redis.{address,db,passwordSecretRef}` (plaintext `redis.password` rejected); `syncInterval` 200ms, `publishTimeout` 1s | Redis ≥ 7.4 or Valkey ≥ 9 (hash-field TTL), provisioned separately; outage → replicas keep last peer state |
| `p2p-syncer` (v1.1) | EPP config below | gRPC between EPP pods, no external store |

```yaml
# helm: router.epp.replicas: 3, router.epp.haMode: all-active,
#       router.epp.flags.allow-experimental-plugins: true
plugins:
- type: k8s-peer-discovery
  name: peers
  parameters: {selector: "app=my-router-epp", port: "9005", namespace: my-namespace}
- type: p2p-syncer
  name: p2p
  parameters: {port: "9005", stateTTL: 2s, refreshInterval: 100ms}
dataLayer:
  discovery:
    peers: {pluginRef: peers}
  crossReplica:
    syncerPluginRef: p2p
    syncInterval: 20ms
```

- `port` must equal the peer-discovery port; `refreshInterval` < `stateTTL`.
- Peer namespace = pool namespace (v1.1 fails startup otherwise).
- Traffic is gob over plain TCP, unauthenticated: a NetworkPolicy restricting port 9005 to
  EPP pods is mandatory.
- Limits: 64 peers, 1 MiB messages. Plugins needing an atomic GetOrSet fail with
  `p2p-syncer` (`disaggregatedset-rollout-screener`: set `disableCoordination: true`).
- State is eventually consistent (one sync interval + one hop); no global admission quota.
- `router.epp.autoscaling` (HPA on the EPP) needs active-active.

## What is shared

| Shared by the syncer | Per replica (not shared) |
|---|---|
| in-flight load (`inflight-load-producer`, `syncCrossReplicaState: true`) | flow-control queues and fairness accounting |
| recent approximate prefix hashes (`maxSyncedTokens` 2000000) | precise prefix index and speculative hints |
| per-band queued demand (`flowControl.crossReplica`); a replica holds lower bands while a peer queues higher ones (peer-demand policy) | `no-hit-lru-scorer` LRU, session-affinity bindings, qos-contract counters, thunder-agent ledger, rendezvous moved table |

Consequence: with the precise producer, keep `replicas: 1` or active-passive; a replica
that starts late misses earlier prefixes until replay or snapshot catch it up.

## Autoscaling model servers

KEDA `ScaledObject` on Prometheus queries of EPP and engine metrics; KEDA owns the HPA.
The Workload Variant Autoscaler (WVA) is deprecated: last supported v0.9.0, references
removed from the v1.1 guides; `llm-d-autoscaling` now ships KEDA blueprints and a test bed.
Prometheus Adapter is being retired. OpenShift: Custom Metrics Autoscaler (KEDA).

| Guide path | Signal | Flow control needed | Scale to zero | Maturity |
|---|---|---|---|---|
| `keda-epp` inflight (default) | `llm_d_epp_inflight_requests` | no | yes | nightly E2E |
| `keda-epp` queue | `llm_d_epp_flow_control_queue_size` + `llm_d_epp_request_running` | yes | yes | mature |
| `keda-epp` saturation | `max(llm_d_epp_flow_control_pool_saturation{inference_pool=...})` (`metricType: Value`, 0.7) + running (`AverageValue`, 16) | yes | needs validation | experimental |
| `keda-epp-token-aware` | prefill: `llm_d_epp_inflight_tokens` / `peakPrefillThroughput` = seconds of backlog; decode: `sum(vllm:kv_cache_usage_perc{pod=~".*decode.*"})` threshold 0.8 | no | needs validation | GA in v1.1 |
| `keda-epp-uncached-concurrency` (v1.1) | P/D: prefill on uncached prompt tokens/s; decode on running+waiting guarded by output tok/s, KV, ITL | no | no (min 1) | experimental |
| `slo-aware` | predicted TTFT/TPOT vs SLO via recording rule + `scalingModifiers` | — | yes | — |
| `kueue-rebalancing` | GPU quota in a Kueue cohort | — | — | experimental |

Pick uncached-concurrency over token-aware when prefix caching absorbs a large or varying
share of prompt tokens (raw prompt tokens overstate prefill work). Do not scale on GPU or
CPU utilization: batching keeps GPUs pegged.

## ScaledObject rules

- Aggregated: `scaleTargetRef` Deployment. P/D: one ScaledObject per role,
  `apiVersion: disaggregatedset.x-k8s.io/v1`, `kind: DisaggregatedSetRoleScaler`.
- Do not also apply an `hpa.yaml`; KEDA creates `keda-hpa-<name>`.
- `inference_pool` label = EPP `--pool-name` = Helm release name.
- `AverageValue` divides by replicas, `Value` compares pool-wide; the HPA takes the max
  across triggers. Use `sum()` with `AverageValue`, not `avg()`.
- `cooldownPeriod` only applies to scale-to-zero; with `minReplicaCount ≥ 1` KEDA 2.20 warns
  that `pollingInterval` is irrelevant.
- `peakPrefillThroughput` in the token-aware query is a unit conversion, not the
  threshold; calibrate it per model and GPU.
- Under prefix-affinity routing new replicas start cold and may stay idle; watch
  `llm_d_epp_ready_endpoints` and the affinity filter decisions.
- Uncached-concurrency constants marked CALIBRATE come from one reference model; open
  llm-d #3249: refused (404) requests drive decode to max replicas.
- Engine scope: inflight/queue/saturation paths read only EPP metrics (vLLM and SGLang);
  token-aware decode and uncached-concurrency read `vllm:*` series.
- KEDA mechanics: `keda` skill.
