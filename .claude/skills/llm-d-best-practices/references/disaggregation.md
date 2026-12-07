# P/D disaggregation

## Contents
- [Pieces](#pieces)
- [EPP config](#epp-config)
- [Deciders: when to skip prefill](#deciders-when-to-skip-prefill)
- [Sidecar](#sidecar)
- [Headers](#headers)
- [Data-parallel ranks](#data-parallel-ranks)
- [SGLang](#sglang)
- [Rollouts and upgrades](#rollouts-and-upgrades)
- [Open issues](#open-issues)

## Pieces

| Piece | Role |
|---|---|
| `disagg-profile-handler` (EPP) | runs the decode profile first, then asks deciders whether to add prefill (and encode) |
| Pod label `llm-d.ai/role` | `prefill`, `decode`, `prefill-decode`, `encode`, `encode-prefill`, `encode-prefill-decode` (`both` is gone) |
| P/D sidecar (`llm-d-router-disagg-sidecar`) | next to each decode vLLM/SGLang; listens on 8000, model server on 8200 (`--model-server-port`); runs the prefill leg against the chosen prefill pod, then decode |
| Coordinator (optional) | separate service driving E/P/D stages as separate requests (`header-profile-handler`); coord-disaggregation guide runs E/P/D as a `DisaggregatedSet` |
| LWS + DisaggregatedSet | prefill/decode roles as one object; install LWS with `enableDisaggregatedSet=true` |
| KV transport | NIXL (`nvidia-nixl` skill), Mooncake, shared storage, offloading |

## EPP config

pd-disaggregation guide (v1.1):

```yaml
plugins:
- type: always-disagg-pd-decider
- type: disagg-profile-handler
  parameters:
    deciders: {prefill: always-disagg-pd-decider}
- type: prefill-filter
- type: decode-filter
- type: approx-prefix-cache-producer
  parameters: {maxPrefixTokensToMatch: 131072}
- type: inflight-load-producer
- type: prefix-cache-affinity-filter
  parameters: {peakPrefillThroughput: 33821}   # gpt-oss-120b fleet: calibrate
- type: token-load-scorer
- type: active-request-scorer
- type: max-score-picker
schedulingProfiles:
- name: prefill
  plugins:
  - pluginRef: prefill-filter
  - pluginRef: prefix-cache-affinity-filter
  - pluginRef: token-load-scorer
  - pluginRef: max-score-picker
- name: decode
  plugins:
  - pluginRef: decode-filter
  - pluginRef: active-request-scorer
  - pluginRef: max-score-picker
```

`disagg-profile-handler` params: `profiles.{decode,prefill,encode}` (default names),
`deciders.prefill`, `deciders.encode` (unset = stage off), `reportPrefillRank`.
P/D needs a prefix producer. Only inference API paths the sidecar serves get a prefill
stage; other paths run decode-only. Keep `router.epp.replicas: 1` (in-flight accounting).

## Deciders: when to skip prefill

| Decider | Behaviour |
|---|---|
| `always-disagg-pd-decider` | always prefill remotely |
| `prefix-based-pd-decider` | disaggregate when the uncached suffix on the chosen **decode** pod ≥ `nonCachedTokens`; `promptTokens` = minimum prompt length; both default 0 = never disaggregates — set them (e.g. 512 / 1024) |
| `always-disagg-multimodal-decider` | image/video/audio input → encode stage |

With the precise producer, `prefix-based-pd-decider` and the precise producer must share
`prefixMatchInfoProducerName`; keep `seedDecodeWhenDisaggregated: false` so a decode pod
that holds no KV yet is not mistaken for warm. Approximate producer:
`excludeDecodeWhenDisaggregated: true` for hybrid Mamba/GDN models.

## Sidecar

| Flag | Values / notes |
|---|---|
| `--kv-connector` | `nixlv2` (default, vLLM NixlConnector), `shared-storage`, `mooncake`, `offloading` (prefill+decode concurrently; needs EPP `p2p-source-producer`, Alpha), `sglang` |
| `--ec-connector` | encoder cache transfer (E/P/D) |
| `--prefill-max-retries` (0), `--prefill-retry-backoff`, `--prefill-timeout` | retryable prefill failures re-run |
| `--enable-ssrf-protection` + `--inference-pool` | allow prefill targets only from the pool |
| `--data-parallel-size` | DP ranks |
| `--secure-serving`, `--cert-path` | TLS (`--secure-proxy` = deprecated alias) |
| `--metrics-port` | 0 = off; `llm_d_disagg_sidecar_*` |
| `--decode-chunk-size` | deprecated v1.1 |

v1.1: the sidecar and coordinator drain on SIGTERM; the sidecar holds a streaming
response until the prefill outcome is known (not on SGLang gRPC or Mooncake vLLM gRPC
paths, #4794). gRPC: serves `/vllm.Inference/Generate` and `GenerateStream`; strips client
`kv_transfer_params`. vLLM P/D failure metrics: `vllm:nixl_num_failed_transfers_total`,
`vllm:nixl_num_failed_notifications_total`, `vllm:nixl_num_kv_expired_reqs_total` (tune
`kv_lease_duration`), surfaced by the EPP as
`llm_d_epp_per_endpoint_nixl_*`.

## Headers

EPP → sidecar (stripped from clients): `x-llm-d-prefiller-host-port`,
`x-llm-d-encoder-hosts-ports`, `x-llm-d-prefiller-data-parallel-rank`, the kv-cache P2P
source headers (`x-llm-d-kv-cache-source-p2p-host-port`); client-facing
`x-data-parallel-rank`. The coordinator forwards `x-llm-d-disagg-revision` between
phases (rollout revision). Legacy `x-prefiller-host-port` / `x-encoder-hosts-ports` are
still sent and will be removed. Response `x-llm-d-failed-stage`
(`prefill|encode|decode|none-prefilled|none`) tells which leg failed.

## Data-parallel ranks

| Layout | Config |
|---|---|
| One port per rank | list `router.modelServers.targetPorts` in rank order |
| Several ranks behind one port | pod annotation `llm-d.ai/data-parallel-size-local: "N"` (≤ 64); EPP splits the pod into `<pod>-rank-<i>` endpoints and sets `x-data-parallel-rank`; vLLM Rust frontend (`vllm-rs serve`) only — `vllm serve` rejects out-of-range ranks |
| Multi-pod DP group (LWS) | `--data-parallel-start-rank-label=leaderworkerset.sigs.k8s.io/worker-index` (Rust frontend) |

Precise routing: each rank publishes KV events on socketPort + rank and is indexed as
`<address>:<port>/rank-<i>`. Metrics per rank via `filterByRank`.

## SGLang

Sidecar `--kv-connector=sglang`, parser `sglanggrpc-parser` or `sglanghttp-parser`. Multi-port
prefill pools: `reportPrefillRank: true` on `disagg-profile-handler`; the coordinator path
also needs `SGLANG_DISAGGREGATION_FORCE_QUERY_PREFILL_DP_RANK=1` on prefill pods. One
prompt per request. SGLang bootstrap fields survive sanitization on some paths (#4842).

## Rollouts and upgrades

- Upgrade the EPP before decode pods with the sidecar whenever header names change.
- Singleton P/D roles: keep `maxSurge` so a role is never empty during a rollout; a role
  with zero pods fails every request (never scale a P/D role to zero).
- Pin model-server images by tag or digest: NIXL compatibility depends on the vLLM release.
- Drain in-flight requests on shutdown (`--shutdown-timeout` on vLLM; guides set 45).

## Open issues

| # | Impact |
|---|---|
| router #4936 / #4938 | Mooncake sidecar with `--data-parallel-start-rank > 0`: 502 on every prefill (local vs global rank) |
| #4794 | streaming prefill hold skipped on SGLang gRPC and Mooncake vLLM gRPC |
| #4208 | flow control unsafe with one EPP serving both legs |
| #4909 | pods with an empty `llm-d.ai/role` count as decode capacity, receive nothing |
