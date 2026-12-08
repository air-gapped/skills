# vLLM Prometheus metrics — full catalog

Names verified against vLLM **v0.35.0** (`references/sources.md`): every `"vllm:…"` string in the tree, Python and Rust, diffed against v0.34.0 — additions only; one counter changed meaning (`num_preemptions_total`). Names added in v0.31.0–v0.35.0 are marked inline with their release.

Load when looking up what a specific `vllm:*` metric means, its type/labels, or when debugging a dashboard/alert. Reflects V1 engine (default on current main); V0 deltas called out.

Source of truth: `vllm/v1/metrics/loggers.py` (primary), `vllm/v1/metrics/stats.py` (data classes), `vllm/v1/spec_decode/metrics.py` (spec decode), `vllm/v1/metrics/perf.py` (MFU).

## Table of contents
- [Labels on every metric](#labels-on-every-metric)
- [Queue & scheduler state](#queue--scheduler-state)
- [KV cache & memory](#kv-cache--memory)
- [Prefix cache](#prefix-cache)
- [Token throughput](#token-throughput)
- [Request outcomes](#request-outcomes)
- [Latency histograms](#latency-histograms)
- [Per-request count histograms](#per-request-count-histograms)
- [Iteration batch histogram](#iteration-batch-histogram)
- [KV block lifetime (sampled)](#kv-block-lifetime-sampled)
- [LoRA](#lora)
- [Tool-call parsing](#tool-call-parsing)
- [Per-request timing in the response body (not Prometheus)](#per-request-timing-in-the-response-body-not-prometheus)
- [Speculative decoding](#speculative-decoding)
- [MFU / performance](#mfu--performance)
- [Observability switches that never reach /metrics](#observability-switches-that-never-reach-metrics)
- [Rust frontend](#rust-frontend)
- [KV connector / offload](#kv-connector--offload)
- [Bucket boundaries](#bucket-boundaries)
- [V0 vs V1 deltas](#v0-vs-v1-deltas)
- [Code anchors](#code-anchors)

## Labels on every metric

Every `vllm:*` series carries:
- `model_name` — value of `--served-model-name` or the model ID
- `engine` — engine-core instance ID (matters in DP; `0` in single-engine)

Additional labels appear on specific series (`finished_reason`, `reason`, `source`, `sleep_state`, `position`). Callouts below where relevant.

**Exceptions — no `engine` label:** `vllm:admission_rejections_total` (`model_name`, `reason` only), `vllm:request_render_duration_seconds` (`model_name`, `request_type`) and the frontend operation metrics `vllm:sleep_mode_operation*` / `vllm:rl_weight_update_operation*` (`operation` only). Do not `sum by (engine)` or join them on `engine`.

## Queue & scheduler state

| Metric | Type | Unit | Extra labels | Meaning |
|---|---|---|---|---|
| `vllm:num_requests_running` | Gauge | count | — | Requests in active model-execution batches |
| `vllm:num_requests_waiting` | Gauge | count | — | Requests waiting for scheduling capacity (sum of waiting + deferred) |
| `vllm:num_requests_waiting_by_reason` | Gauge | count | `reason={capacity,deferred}` | **V1**. `capacity` = blocked by KV/token limits; `deferred` = transient (LoRA budget, KV transfer, blocked) |
| `vllm:num_preemptions_total` | Counter | count | — | Total scheduler preemptions (evictions). Alert on any sustained rate. **v0.35.0+** counts a preemption when the scheduler makes it, including requests aborted while preempted; on ≤ v0.34.x it was counted when the request resumed, so aborted ones were never counted and every count lagged ([#65317](https://github.com/vllm-project/vllm/pull/65317)). Do not compare rates across that upgrade |
| `vllm:request_num_preemptions` | Histogram | count | — | Per-request preemption count, buckets 1,2,3,4,5,10,20. **New in v0.30.0** ([#49984](https://github.com/vllm-project/vllm/pull/49984)) — use it to tell "a few requests preempted repeatedly" from "many preempted once", which the counter above cannot |
| `vllm:engine_sleep_state` | Gauge | binary | `sleep_state={awake,weights_offloaded,discard_all}` | **V1**. 1 = current state, 0 = other states |
| `vllm:admission_rejections_total` | Counter | count | `reason={max_num_queued_reqs,max_num_queued_tokens}` | **v0.32.0+**. Requests refused at the frontend by `--max-num-queued-reqs` / `--max-num-queued-tokens`. These never reach `num_requests_waiting` — alert on any sustained rate as load shedding. On the Rust frontend the limits are enforced and this counter is registered only from **v0.35.0** ([#69640](https://github.com/vllm-project/vllm/pull/69640), [#69856](https://github.com/vllm-project/vllm/pull/69856)) |
| `vllm:num_requests_kv_fetch_by_stage` | Gauge | count | `stage={waiting_to_start,in_progress,completed_waiting}` | **v0.32.0+**, KV-consumer instances only (`kv_role` `kv_consumer`/`kv_both`). Waiting requests split by async KV-load stage — growth in `in_progress` = slow transfer; in `completed_waiting` = scheduler not admitting loaded requests |
| `vllm:sleep_mode_operation_duration_seconds` / `vllm:sleep_mode_operations_in_flight` | Histogram / Gauge | s / count | `operation={sleep,release_kv_cache_memory,wake}` | **v0.32.0+**. Frontend sleep-mode call latency and concurrency |
| `vllm:rl_weight_update_operation_duration_seconds` / `vllm:rl_weight_update_operations_in_flight` | Histogram / Gauge | s / count | `operation={init,shutdown,start,start_draft,update,finish}` | **v0.32.0+**. RL weight-transfer call latency and concurrency |

Deprecated on V1: `vllm:num_requests_swapped` (always 0).

## KV cache & memory

| Metric | Type | Unit | Meaning |
|---|---|---|---|
| `vllm:kv_cache_usage_perc` | Gauge | fraction [0,1] | KV cache utilization. **Includes prefix-cached blocks.** Computed by scheduler, updated each iteration |
| `vllm:cache_config_info` | Gauge (info) | binary | Static cache config; value always 1. Labels expose `num_gpu_blocks`, `num_cpu_blocks`, `block_size`, and — since v0.24.0 — `kv_cache_size_tokens` and `kv_cache_max_concurrency` |

**Don't compute KV capacity as `num_gpu_blocks * block_size` — it is wrong on
hybrid models.** vLLM's startup log has always reported the correct
*group-aware* capacity, but Prometheus did not expose a matching figure, so
dashboards derived it from the block labels and silently disagreed with the
log (issue #42024). PR #42206 (merged 2026-06-12, **v0.24.0**) closes the gap
by adding two labels computed the same way the startup log computes them:

| Label | Meaning |
|---|---|
| `kv_cache_size_tokens` | Per-DP-engine KV cache capacity in tokens, group-aware |
| `kv_cache_max_concurrency` | Per-DP-engine max concurrency at `max_model_len` tokens |

On a hybrid model a request can occupy blocks in **multiple KV cache groups**,
so the naive product overstates capacity. Prefer the labels; keep the product
only as a fallback for pre-v0.24.0 engines, and expect the two to disagree
there rather than assuming one is a bug.

**Rename saga:** The new name `vllm:kv_cache_usage_perc` landed first; PR #24245 (merged 2025-09-16) then hid the deprecated `gpu_*` counterparts behind `--show-hidden-metrics-for-version=X.Y`. Proposed revert #25392 was **closed without merging** (2025-09-23), so the hiding stuck. **The `gpu_*` name is gone from the source from v0.12.0 (last present in v0.11.1), so `--show-hidden-metrics-for-version` cannot restore it.** On fleets still running ≤ v0.11.x, use `or` in PromQL; greenfield deployments drop the fallback:
```promql
vllm:kv_cache_usage_perc or vllm:gpu_cache_usage_perc
```

## Prefix cache

All counters are **token-weighted**, not block-weighted. A cached 2048-token prompt produces 2048 hits, not N-blocks.

| Metric | Type | Meaning |
|---|---|---|
| `vllm:prefix_cache_queries_total` | Counter | Tokens queried against local prefix cache |
| `vllm:prefix_cache_hits_total` | Counter | Tokens reused from local prefix cache |
| `vllm:external_prefix_cache_queries_total` | Counter | Tokens queried against external KV transfer cache (NIXL, LMCache, Mooncake) |
| `vllm:external_prefix_cache_hits_total` | Counter | Tokens reused from external cache |
| `vllm:mm_cache_queries_total` | Counter | Multimodal cache (images/audio) queries |
| `vllm:mm_cache_hits_total` | Counter | Multimodal cache hits |

**Hit rate** (always compute as rate-over-rate, not absolute):
```promql
rate(vllm:prefix_cache_hits_total[5m]) / rate(vllm:prefix_cache_queries_total[5m])
```

## Token throughput

| Metric | Type | Meaning |
|---|---|---|
| `vllm:prompt_tokens_total` | Counter | Prefill tokens actually **computed** (excludes cached/transferred). Use this for throughput math |
| `vllm:prompt_tokens_by_source` | Counter | **V1**. Split by `source={local_compute,local_cache_hit,external_kv_transfer}` |
| `vllm:prompt_tokens_cached_total` | Counter | Tokens reused from any cache. Complement to `prompt_tokens_total` |
| `vllm:prompt_tokens_cached_by_source_total` | Counter | **v0.32.0+**. Cache-hit tokens by supplying tier, `source={device,host,disk,p2p,external_unspecified}`. Sums to `prefix_cache_hits_total + external_prefix_cache_hits_total`. `external_unspecified` = connector that does not report its tier |
| `vllm:generation_tokens_total` | Counter | Decode tokens generated |

**Invariant:** `prompt_tokens_total + prompt_tokens_cached_total = total prompt tokens processed`. For compute/throughput analysis, use `prompt_tokens_total` alone.

## Request outcomes

| Metric | Type | Extra labels | Meaning |
|---|---|---|---|
| `vllm:request_success_total` | Counter | `finished_reason={stop,length,abort}` | Completed requests per reason |
| `vllm:corrupted_requests_total` | Counter | — | Requests with NaN logits. Only emitted when `VLLM_COMPUTE_NANS_IN_LOGITS=1`. **Page on any increment** |
| `vllm:watermark_requests_total` | Counter | `status={watermarked,skipped,not_watermarked}` | **v0.32.0+**, only with `--watermark-config` (output watermarking — not the scheduler's `--watermark`). `skipped` = requested but incompatible with the request, so the output went out unmarked; `not_watermarked` = client opted out with `false`. Alert on `skipped` |

## Latency histograms

All latency values in **seconds**.

| Metric | Covers | Meaning |
|---|---|---|
| `vllm:time_to_first_token_seconds` | arrival → first token | Includes queue time. User-facing TTFT |
| `vllm:request_queue_time_seconds` | WAITING state duration | Pure queue wait; excludes prefill |
| `vllm:request_prefill_time_seconds` | scheduled → first token | Prefill phase only |
| `vllm:request_decode_time_seconds` | first token → last token | Pure decode |
| `vllm:request_inference_time_seconds` | RUNNING state (prefill + decode) | Includes time during any preemption |
| `vllm:e2e_request_latency_seconds` | arrival → last token | Wall-clock end-to-end |
| `vllm:request_render_duration_seconds` | frontend, before the engine | **v0.34.0+**. Chat templating, tokenization and multimodal preprocessing. Labels `model_name`, `request_type` (`chat`\|`completion`); no `engine` label. Python frontend only. A slow value here is CPU contention on the API server, not the GPU |
| `vllm:inter_token_latency_seconds` | per-step decode | Token-to-token. Catches stalls that TPOT averages away |
| `vllm:request_time_per_output_token_seconds` | per-request TPOT (excluding first) | Averaged decode per request |

**`vllm:model_forward_time_milliseconds` and `vllm:model_execute_time_milliseconds` do not exist on V1** (v0.11.0–v0.35.0). The V0 engine emitted them under `--collect-detailed-traces`; nothing in V1 reads that flag. Use `request_prefill_time_seconds`, `request_decode_time_seconds` and `request_inference_time_seconds`.

## Per-request count histograms

All in tokens. Bucket pattern: `[1, 2, 5, 10, 20, 50, ...]` up to `max_model_len`.

| Metric | Meaning |
|---|---|
| `vllm:request_prompt_tokens` | Prompt tokens per finished request |
| `vllm:request_generation_tokens` | Generation tokens per finished request |
| `vllm:request_max_num_generation_tokens` | `max_tokens` parameter from client |
| `vllm:request_params_n` | `n` parameter (parallel completions) |
| `vllm:request_params_max_tokens` | `max_tokens` parameter histogram |
| `vllm:request_prefill_kv_computed_tokens` | New KV computed during prefill (excludes cached) |

## Iteration batch histogram

| Metric | Buckets | Meaning |
|---|---|---|
| `vllm:iteration_tokens_total` | `[1,8,16,32,64,128,256,512,1024,2048,4096,8192,16384]` | Total tokens per engine iteration (prefill + decode in same batch). Shows batch composition distribution |

Not useful for per-request latency; use for batch-size tuning.

## KV block lifetime (sampled)

Enable with `--kv-cache-metrics` (sample rate `--kv-cache-metrics-sample`, default 0.01).

| Metric | Buckets | Meaning |
|---|---|---|
| `vllm:kv_block_lifetime_seconds` | `[0.001…1800]` | Alloc → eviction time |
| `vllm:kv_block_idle_before_evict_seconds` | `[0.001…1800]` | Idle time before eviction |
| `vllm:kv_block_reuse_gap_seconds` | `[0.001…1800]` | Gap between consecutive accesses to same block (ring buffer, last N only) |

## LoRA

Enable with `--enable-lora`.

| Metric | Type | Labels | Meaning |
|---|---|---|---|
| `vllm:lora_requests_info` | Gauge (multiproc_mode=sum) | `max_lora`, `waiting_lora_adapters`, `running_lora_adapters` (comma-separated lists) | LoRA occupancy |

**Caveat:** DP + LoRA produces misleading metrics due to multiprocess aggregation.

## Tool-call parsing

| Metric | Type | Extra labels | Meaning |
|---|---|---|---|
| `vllm:tool_call_parser_invocations_total` | Counter | `mode={streaming,non-streaming}`, `outcome={tool call, no tool call}`, request type (`ChatCompletionRequest` \| `ResponsesRequest`) | How often the tool parser ran and whether it produced a tool call |

Added by PR #44448 (merged 2026-06-10, **v0.24.0**), recorded in
`DelegatingParser`. The point of it is rollout safety: a model or template
change that quietly stops emitting parseable tool calls shows up here as the
`outcome` ratio collapsing, while request-level metrics stay flat and healthy.

```promql
# fraction of parser invocations that produced no tool call
sum(rate(vllm:tool_call_parser_invocations_total{outcome!="tool call"}[5m]))
  / sum(rate(vllm:tool_call_parser_invocations_total[5m]))
```

**Coverage limit stated upstream:** the **non-harmony path only** — harmony
does not go through `DelegatingParser`, so a harmony deployment sees no
increments and the ratio above is not a valid health signal there.

## Per-request timing in the response body (not Prometheus)

**v0.25.0+** (#46768). With the server flag `--enable-per-request-metrics`, responses carry a top-level `metrics` object, streaming and non-streaming: `time_to_first_token_ms`, `generation_time_ms`, `queue_time_ms`, `mean_itl_ms`, `tokens_per_second`. Use it for billing, SLA and per-request debugging, where a Prometheus histogram cannot attribute.

| Rule | Detail |
|---|---|
| One gate | The server flag alone. No release (v0.25.0–v0.35.0) has an `include_metrics` request field — do not send or wait for one |
| Endpoints (v0.35.0) | `/v1/chat/completions`, `/v1/completions`, `/v1/responses`. **Not `/v1/messages`** |
| `--disable-log-stats` | Startup fails when combined with the flag |
| `n > 1` | `metrics` is `null` by design — check the request shape before calling it a bug |
| `time_to_first_content_token_ms` | **v0.35.0+** ([#56914](https://github.com/vllm-project/vllm/pull/56914)). Streaming only (`null` otherwise): time to the first output batch with non-empty text, excluding reasoning and tool-call output. Equals `time_to_first_token_ms` unless a reasoning parser is active — then the gap is the thinking time. Measure user-visible TTFT on reasoning models with this field, not `time_to_first_token_ms` |
| Cost | CPU overhead at high concurrency; benchmark before enabling fleet-wide |

**Spec-decode acceptance per request** (v0.29.0+, #48915): `--per-request-spec-decode-metrics summary|detailed` adds `metrics.speculative_decoding` — mean acceptance length, draft acceptance rate, accepted-length histogram; `detailed` adds per-step arrays. Independent of `--enable-per-request-metrics`; `n == 1` only; the field shape is experimental. On v0.29.0–v0.31.0 the streaming final usage chunk can omit it while the `vllm:spec_decode_*` counters keep advancing — fixed in v0.32.0 (#55708).

## Speculative decoding

Enable with `--speculative-config '{"model":...,"num_speculative_tokens":N}'`.

| Metric | Type | Extra labels | Meaning |
|---|---|---|---|
| `vllm:spec_decode_num_drafts_total` | Counter | — | Draft sequences generated |
| `vllm:spec_decode_num_draft_tokens_total` | Counter | — | Total draft tokens |
| `vllm:spec_decode_num_accepted_tokens_total` | Counter | — | Tokens accepted by verifier |
| `vllm:spec_decode_num_accepted_tokens_per_pos` | Counter vector | `position=0..N-1` | Per-draft-position acceptance |
| `vllm:spec_decode_num_verified_tokens_total` | Counter | — | **v0.35.0+**. Draft tokens the target model ran a forward pass on, bonus tokens excluded. Always `num_draft_tokens ≥ verified ≥ accepted`; smaller than `draft_tokens` when adaptive verification skips drafts or synchronous scheduling drops grammar-invalid ones |
| `vllm:spec_decode_num_verified_tokens_per_pos` | Counter vector | `position=0..N-1` | **v0.35.0+**. Verified count per draft position |

**Acceptance rate:** `rate(vllm:spec_decode_num_accepted_tokens_total[5m]) / rate(vllm:spec_decode_num_draft_tokens_total[5m])`.
On v0.35.0+ with adaptive verification (e.g. suffix decoding), `accepted / verified` is the rate the target actually judged; `accepted / draft_tokens` also counts skipped slots as misses. Position 0 is ~100% almost always; drop-off at higher positions tells whether draft compute is being wasted.

## MFU / performance

Enable with `--enable-mfu-metrics`.

| Metric | Type | Unit | Meaning |
|---|---|---|---|
| `vllm:estimated_flops_per_gpu_total` | Counter | FLOPs | Cumulative estimated FLOPs |
| `vllm:estimated_read_bytes_per_gpu_total` | Counter | bytes | Cumulative read bytes |
| `vllm:estimated_write_bytes_per_gpu_total` | Counter | bytes | Cumulative write bytes |

**MFU:** `rate(vllm:estimated_flops_per_gpu_total[1m]) / (peak_tflops_for_gpu_and_dtype * 1e12)`.
For H200 bf16 peak ≈ 989 TFLOPs, fp8 ≈ 1979 TFLOPs — consult hardware spec, not firmware claims.

**MFU on MLA models was wrong before v0.24.0.** The estimator's
`AttentionMetrics` assumed MHA/GQA — separate K/V projections and a KV cache
sized `2 * num_kv_heads * head_dim` per token per layer. MLA (DeepSeek-V2/V3/R1)
stores a single compressed `(kv_lora_rank + qk_rope_head_dim)` vector instead:
for DeepSeek-V3 that is **576 bytes per token per layer versus 32,768** under
the GQA assumption — a ~57× overestimate of KV bandwidth. PR #39457 (merged
2026-06-12, **v0.24.0**) adds `MLAAttentionMetrics` to model it correctly.
Treat any MFU or bandwidth figure collected from a DeepSeek deployment on
**< v0.24.0** as unusable, not merely imprecise.

**MFU/MBU on sliding-window and hybrid-attention models was overestimated
before v0.30.0.** The estimator summed `num_tokens * context_len` using the
full, unclamped context length for every layer, including SWA layers that
only ever attend to the last `sliding_window` tokens — inflating
`attn_qk`/`attn_av` FLOPs and KV read/write bytes on long-context requests for
Mistral, Qwen2.5, Gemma 2/3n, Llama 4, and hybrid Mamba models. PR #55624
(merged 2026-09-14, **v0.30.0**) clamps per-layer context length to
`sliding_window` via a new `num_swa_layers` split in `AttentionMetrics`.
Discard MFU/MBU history from SWA/hybrid deployments on **< v0.30.0** for
long-context workloads — short-context traffic was unaffected, since the
clamp only changes anything once `context_len > sliding_window`.

## Observability switches that never reach `/metrics`

`ObservabilityConfig` carries several operator-visible switches whose output is
**log-only**. Turning one on and then grepping `/metrics` for it is a wasted
half-hour, so the first column below is the one that matters. All are read from
`vllm/config/observability.py` and exposed as CLI flags in
`vllm/engine/arg_utils.py` (v0.35.0).

| Flag | Output | What it gives you |
|---|---|---|
| `--cudagraph-metrics` | **log only** | Padded/unpadded token counts, runtime cudagraph dispatch modes, and their observed frequencies, at every logging interval |
| `--enable-layerwise-nvtx-tracing` | **NVTX ranges** | **Deprecated in v0.34.0**: per-layer ranges are gone with Model Runner V1; it only marks calls to the compiled model, logs a deprecation warning and is slated for removal. Do not use it for per-layer Nsight work. Does not work with CUDA graphs enabled |
| `--enable-logging-iteration-details` | **log only** | Per-iteration context/generation request and token counts. **v0.35.0+**: elapsed time is GPU time from CUDA events on the output worker, absent (no elapsed field) where the worker does not time; ≤ v0.34.x logged EngineCore wall-clock time. Stat loggers also receive `scheduled_workload` and `queued_workload` summaries (custom stat loggers only, not printed). With `--api-server-count` > 1 each API server sees only part of the iterations |
| `--jit-monitor-mode` (`warn`\|`error`) | **log only** | How to handle post-warmup JIT compilation events. `error` turns a late recompile into a failure instead of a line nobody reads |
| `--jit-monitor-verbose` | **log only** | Every monitored JIT compile with runtime detail. Emits many logs and adds overhead — debugging only |

`--enable-mfu-metrics` is the exception in this family: it **does** produce
Prometheus series (see § MFU / performance above).

**`enable_mm_processor_stats` is not a CLI flag.** It collects multimodal
processor timings and its own docstring says it is for internal use, e.g.
benchmarks. If a config-file or env approach appears to set it, that is not a
supported operator surface.

## Rust frontend

Engine-core metrics registered by the Rust frontend (`vllm serve --grpc`, the
render/derender path) reuse the **same `vllm:`-prefixed names** as the Python
engine — `vllm:num_requests_running`, `vllm:kv_cache_usage_perc`,
`vllm:iteration_tokens_total`, and (as of **v0.30.0**,
[#52755](https://github.com/vllm-project/vllm/pull/52755)) the Mooncake/NIXL
KV-connector histograms `vllm:mooncake_store_operation_time_seconds` and
`vllm:nixl_xfer_time_seconds` — so the PromQL in this catalog applies
unchanged regardless of frontend. `vllm:iteration_tokens_total` on the Rust
frontend is new in v0.30.0 too
([#56990](https://github.com/vllm-project/vllm/pull/56990)); before that PR it
only existed on the Python engine.

Rust-frontend parity by release — a panel built on a name missing here is empty
on `--grpc` deployments:

| Name | Rust frontend |
|---|---|
| `vllm:request_num_preemptions` | v0.31.0+. `vllm:num_preemptions_total` is counted from scheduler stats from v0.35.0 ([#69862](https://github.com/vllm-project/vllm/pull/69862)), as on the Python engine |
| `vllm:mooncake_*` transfer series (not `mooncake_store_*`, there since v0.30.0) | v0.33.0+ |
| `vllm:corrupted_requests_total`, `vllm:prompt_tokens_cached_by_source_total` | v0.32.0+ |
| `vllm:watermark_requests_total`, `vllm:num_requests_kv_fetch_by_stage`, `vllm:engine_sleep_state`, `vllm:cache_config_info`, `vllm:umbp_transfer_*_total` | v0.34.0+ (not registered on v0.33.0) |
| `vllm:admission_rejections_total`, `vllm:nixl_num_declined_expired_reads_total`, OffloadingConnector `vllm:kv_offload_*` | v0.35.0+ (not registered through v0.34.0) |
| `vllm:lora_requests_info` `max_lora` label | v0.34.0+ |
| `--custom-histogram-buckets` | v0.33.0+. On v0.32.0 the flag is ignored and Rust histograms keep default buckets |
| Per-request `metrics` response field | v0.33.0+ |
| Per-request `metrics.speculative_decoding` field | v0.34.0+ |

HTTP-layer metrics (`http_requests_total`, `http_request_duration_seconds`)
are **not** `vllm:`-prefixed and mirror `PrometheusFastApiInstrumentator`
naming. Their `method` label is bounded to known HTTP verbs plus `other`
since v0.30.0 ([#56058](https://github.com/vllm-project/vllm/pull/56058),
a security fix); before it, an arbitrary request method string on the wire
became the label value directly — the same unbounded-cardinality failure
mode as pitfall 6 above, just on the Rust frontend's own metric family.

**Why this matters beyond the flags themselves:** "vLLM has a metric for X" and
"vLLM can tell you X" are different claims. Three of the five above answer real
operator questions — is the cudagraph dispatch doing what I configured, is
something recompiling after warmup — and none of them will ever appear on a
dashboard. Reach for the logs, or for `--jit-monitor-mode error` to turn a
silent regression into a loud one.

## KV connector / offload

**These names were guessed in earlier revisions of this catalog and two of the
three were wrong.** The set below is read verbatim from the v0.27.0 tree —
`vllm/distributed/kv_transfer/kv_connector/v1/offloading/metrics.py`,
`vllm/v1/kv_offload/cpu/common.py`, `vllm/v1/kv_offload/tiering/base.py`.

Transfer metrics are **split by direction**, not aggregated (declared names; the
Prometheus client appends `_total` to counters on the wire, as elsewhere in this
catalog):

| Metric | Type | Meaning |
|---|---|---|
| `vllm:kv_offload_load_bytes` | Counter | Bytes loaded back from the offload tier (CPU→GPU) |
| `vllm:kv_offload_store_bytes` | Counter | Bytes stored to the offload tier (GPU→CPU) |
| `vllm:kv_offload_load_time` | Counter | Cumulative time in load operations |
| `vllm:kv_offload_store_time` | Counter | Cumulative time in store operations |
| `vllm:kv_offload_load_size` | Histogram | Load operation size, in bytes |
| `vllm:kv_offload_store_size` | Histogram | Store operation size, in bytes |
| `vllm:kv_offload_lookup_sync_delay_seconds` | Histogram | Time inside a single offload lookup call |
| `vllm:kv_offload_lookup_async_delay_seconds` | Histogram | Time from a request's lookup first deferring until it resolves |
| `vllm:kv_offload_allocation_failure` | Counter | Store allocation attempts that failed |

`vllm:kv_offload_config_info` (**v0.33.0+**) — info gauge, value 1, one series per engine and per manager configuration. Its labels are the offload managers' static settings and vary with the configured offloading spec: read capacity and backend from them instead of hard-coding. Per engine, never an instance total — do not `sum` it.

CPU-tier gauges (`CPUOffloadingMetrics`) — the read/write split arrived in
**v0.26.0 (#47666)** and is the one worth alerting on, because it separates
back-pressure on the write path from stall on the read path:

| Metric | Type | Meaning |
|---|---|---|
| `vllm:kv_offload_cpu_cache_usage_perc` | Gauge | CPU cache space pinned by any in-flight transfer. **Equals write + read** |
| `vllm:kv_offload_cpu_cache_write_usage_perc` | Gauge | Fraction pinned by in-flight stores (GPU→CPU) not yet complete |
| `vllm:kv_offload_cpu_cache_read_usage_perc` | Gauge | Fraction pinned by in-flight loads (CPU→GPU) not yet complete |
| `vllm:kv_offload_cpu_allocation_size` | — | CPU-tier allocation size |
| `vllm:kv_offload_stores_skipped` | Counter | Stores skipped |
| `vllm:kv_offload_cpu_chunk_evictions_total` | Counter | **v0.35.0+** ([#68178](https://github.com/vllm-project/vllm/pull/68178)). Capacity evictions, label `ever_used` (`true` = a GPU load or peer demanded the chunk before eviction). A high `false` share means stores are wasted — the tier holds chunks nobody asks for |
| `vllm:kv_offload_cpu_chunk_lifetime_seconds` / `…_idle_before_evict_seconds` | Histogram | **v0.35.0+**. Chunk readiness → capacity eviction; last demand → eviction (not observed for unused chunks) |
| `vllm:kv_offload_cpu_chunk_time_to_first_demand_seconds` | Histogram | **v0.35.0+**. Chunk readiness → first demand |

Tiering metrics (`TieringOffloadingMetrics`), added by **v0.26.0 (#47679)** —
note these are a *different* pair from the connector-level lookup delays above:

| Metric | Meaning |
|---|---|
| `vllm:kv_offload_tiering_lookup_sync_delay_seconds` | Cost of a single secondary-tier lookup call |
| `vllm:kv_offload_tiering_lookup_async_delay_seconds` | Total time a request's lookup stays deferred across a tier promotion — first RETRY until resolved (or the request finishes unresolved) |
| `vllm:kv_offload_tiering_read_bytes` / `_read_time` | Bytes read from, and time spent reading from, the secondary tier |
| `vllm:kv_offload_tiering_write_bytes` / `_write_time` | Same for writes to the secondary tier |
| `vllm:kv_offload_tiering_chunk_queries` / `_chunk_hits` | Secondary-tier chunk lookups and hits — the tier's own hit rate, distinct from the engine's prefix-cache hit rate. **Renamed from `block_queries`/`block_hits` in v0.28.0 (#52812).** On v0.28.x–v0.29.x the Python constants are still `BLOCK_QUERIES`/`BLOCK_HITS` (renamed `CHUNK_*` in v0.30.0), so a source grep there finds no rename |
| `vllm:kv_offload_tiering_primary_read_usage_perc` / `_primary_write_usage_perc` | Occupancy of the primary tier's read and write paths |
| `vllm:kv_offload_tiering_active_promotion_jobs` / `_active_cascade_jobs` | In-flight promotion and cascade jobs |
| `vllm:kv_offload_tiering_promotion_job_failures` / `_cascade_job_failures` / `_promotion_allocation_failures` | Failure counters — watch these first when tiering silently stops helping |
| `vllm:kv_offload_tiering_deferred_release_chunks` | **v0.34.0+**. Gauge per tier: chunks whose release to the free pool is deferred after a failed promotion because the tier's I/O may still write into them. Stays above 0 while a tier's failed I/O is unsettled |
| `vllm:kv_offload_tiering_deferred_release_hold_seconds` | **v0.34.0+**. Histogram per tier: how long a deferred release was held before the tier settled. A rising tail means a slow or stuck tier is pinning primary-tier capacity |
| `vllm:kv_offload_tiering_promotion_latency_seconds` | **v0.33.0+**. Histogram per promotion job, creation → completion, labelled by tier and result (`success`/`failure`). Includes tier queueing and failed attempts — the one to put a promotion-latency SLO on |

**Apart from the two `lookup_*` histograms and names marked with a later release, the names above ship from v0.28.0 and do not exist before it.** Counted in `vllm/v1/kv_offload/tiering/base.py`: 2 names at v0.27.0, 15 at v0.28.0. On v0.27.x only the two `lookup_*_delay_seconds` metrics exist, so a dashboard built from this table will render empty panels there.

**Three legacy names are deprecated, and the two this catalog previously
published were misspelled.** Actual deprecated names are
`vllm:kv_offload_total_bytes`, **`vllm:kv_offload_total_time`** (not
`…_total_time_seconds`) and **`vllm:kv_offload_size`** (not `…_size_bytes`).
They carry a `transfer_type` label instead of splitting into separate series,
and they are **only observed when the offloading spec is a `CPUOffloadingSpec`**
(`_observe_deprecated_metrics = issubclass(spec_cls, CPUOffloadingSpec)`) — on
any other spec they are registered but never incremented, so a dashboard built
on them goes flat rather than erroring. Migrate to the load/store split.

**NIXL connector series are documented upstream** and no longer need guessing
(https://docs.vllm.ai/en/stable/usage/metrics/, probed 2026-08-11):
`vllm:nixl_bytes_transferred`, `vllm:nixl_xfer_time_seconds`,
`vllm:nixl_post_time_seconds`, `vllm:nixl_num_descriptors`,
`vllm:nixl_num_failed_transfers`, `vllm:nixl_num_failed_notifications`,
`vllm:nixl_num_kv_expired_reqs`. The two failure counters and the expired-request
counter are the alertable ones on a disaggregated deployment.
**v0.35.0+** adds `vllm:nixl_num_declined_expired_reads_total`: remote reads the
consumer declined because the producer's lease ran out first; each one is a
request that follows `kv_load_failure_policy`. Tracked on the reading (consumer)
instance — the producer-side view is `nixl_num_kv_expired_reqs`. Alert on any increase.

**Since v0.31.0 `nixl_num_failed_transfers` already includes handshake and
notification failures**; `nixl_num_failed_notifications` is a retained subset.
Never add the two — that double-counts. KV expiry stays separate in
`nixl_num_kv_expired_reqs`. v0.32.0 adds
`vllm:nixl_num_notifications_after_expiry_total`: completion notifications that
arrived after the request's KV lease expired, counted per remote rank. Page on
any increase — the KV blocks may have been reused before the transfer finished.

**HiSparse connector counters**, new in **v0.30.0**
([#56061](https://github.com/vllm-project/vllm/pull/56061)), only emit when
`HiSparseConnector` is the configured KV connector — the host-resident
sparse-MLA decode tier introduced this release:

| Metric | Type | Meaning |
|---|---|---|
| `vllm:hisparse_cache_hits_total` | Counter | Device hot-buffer hits |
| `vllm:hisparse_cache_misses_total` | Counter | Device hot-buffer misses |
| `vllm:hisparse_host_to_device_bytes_total` | Counter | Bytes moved from host KV storage into hot buffers |
| `vllm:hisparse_host_cache_usage_perc` | Gauge | **v0.32.0+**. Host-pool usage [0,1]; evictable cached blocks count as free |
| `vllm:hisparse_pending_page_transfers` | Gauge | **v0.32.0+**. Write-backs and restores not yet complete |
| `vllm:hisparse_host_block_{lifetime,idle_before_evict,reuse_gap}_seconds` | Histogram | **v0.32.0+**, only with `--kv-cache-metrics`. Host-pool counterparts of `vllm:kv_block_*_seconds`, which cover the GPU pool only |

**Tiering back-pressure** (v0.31.0+, `TieringOffloadingSpec`):
`vllm:kv_offload_tiering_backpressure_store_latency_ema` (Gauge),
`…_backpressure_stores_dropped` and `…_backpressure_blocks_dropped` (Counters).
Non-zero drops mean the secondary tier cannot keep up and stores are being shed.

**`SimpleCPUOffloadConnector`** (v0.31.0+), names as exported:

| Metric | Type | Meaning |
|---|---|---|
| `vllm:simple_kv_offload_save_outcomes_total` | Counter | Store decisions by `outcome` (`stored`, `dropped_*`, `skipped_*`). Eager-mode stores only |
| `vllm:simple_kv_offload_load_blocks_total` | Counter | Blocks restored to GPU — prefill avoided via offload hits |
| `vllm:simple_kv_offload_used_blocks` | Gauge | Pool blocks pinned by transfers or hits; excludes evictable cached blocks |
| `vllm:simple_kv_offload_pending_store_blocks` | Gauge | Blocks in pending stores. Persistent growth = stuck transfer |
| `vllm:simple_kv_offload_info` | Gauge (info) | Labels `backend`, `page_cache`, `lazy_offload`, `capacity_blocks` — use `capacity_blocks` as the `used_blocks` denominator |

A disk-backend "stored" block is not fsync-durable.

**Mooncake connector** — the transfer series are **v0.33.0+**; the store-operation series are older:

| Metric | Type | Meaning |
|---|---|---|
| `vllm:mooncake_xfer_time_seconds` | Histogram | Transfer duration, buckets 5 ms–5 s |
| `vllm:mooncake_bytes_transferred` | Histogram | Bytes per transfer |
| `vllm:mooncake_num_descriptors` | Histogram | Descriptors per transfer |
| `vllm:mooncake_num_failed_transfers_total` | Counter | Failed transfers |
| `vllm:mooncake_num_failed_recvs_total` | Counter | Failed receives |
| `vllm:mooncake_num_kv_expired_reqs_total` | Counter | Requests whose KV expired; counted on the prefill instance |
| `vllm:mooncake_store_operation_time_seconds`, `…_operation_total`, `…_operation_keys_total`, `…_operation_bytes_total`, `…_operation_failed_keys_total` | Histogram / Counters | `MooncakeStoreConnector` operations |

Mooncake pushes, so the three transfer histograms populate **only on the prefill instance** — empty on a decode instance is expected. Alert on the failure and expiry counters.

**UMBP connector** (v0.33.0+; v0.34.0+ on the Rust frontend): counters `vllm:umbp_transfer_{submitted,completed,failed,bytes}_total`, each with an extra `operation` label.

Other backends (`vllm:hf3fs_*`, LMCache) remain connector-version-dependent — grep
`/metrics` on a running deployment to see what the installed connector actually emits.

## Bucket boundaries

TTFT (`time_to_first_token_seconds`):
```
[0.001, 0.005, 0.01, 0.02, 0.04, 0.06, 0.08, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0, 20.0, 40.0, 80.0, 160.0, 640.0, 2560.0]
```

ITL / TPOT (`inter_token_latency_seconds`, `request_time_per_output_token_seconds`):
```
[0.01, 0.025, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0, 20.0, 40.0, 80.0]
```

Request-lifetime (`e2e_request_latency_seconds`, `request_queue_time_seconds`, `request_prefill_time_seconds`, `request_decode_time_seconds`, `request_inference_time_seconds`):
```
[0.3, 0.5, 0.8, 1.0, 1.5, 2.0, 2.5, 5.0, 10.0, 15.0, 20.0, 30.0, 40.0, 50.0, 60.0, 120.0, 240.0, 480.0, 960.0, 1920.0, 7680.0]
```

Token-count histograms (`request_prompt_tokens`, `request_generation_tokens`, `request_params_max_tokens`, `request_prefill_kv_computed_tokens`):
```
[1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, ...]   # up to max_model_len
```

KV block residency:
```
[0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 30, 60, 120, 300, 600, 1200, 1800]
```

**SLO calibration warning:** for a P99 TTFT SLO below 250ms, default buckets have coarse resolution there (next break is 0.5s); request-phase histograms start at 0.3s. On **v0.32.0+** override per family with `--custom-histogram-buckets '{"time_to_first_token": [0.05, 0.1, 0.15, 0.2, 0.25, 0.5, 1, 5]}'`. Family keys: `request_latency`, `time_to_first_token`, `inter_token_latency`, `iteration_tokens`, `request_params_n`, `request_num_preemptions`, `request_tokens`, `kv_cache_residency`. A listed family's list replaces the defaults verbatim; unknown keys and non-increasing or non-positive bounds fail at startup. Each bucket adds one series per label set — keep lists short. Changing buckets breaks `histogram_quantile` continuity across the rollout. Python engine, and the Rust frontend from v0.33.0; connector histograms (NIXL etc.) are unaffected.

## V0 vs V1 deltas

| V0 name | V1 name / fate |
|---|---|
| `vllm:gpu_cache_usage_perc` | → `vllm:kv_cache_usage_perc` (old name removed from v0.12.0; see rename saga) |
| `vllm:cpu_cache_usage_perc` | Removed (offload model changed) |
| `vllm:cpu_prefix_cache_hit_rate` | Removed |
| `vllm:num_requests_swapped` | Deprecated, always 0 — use `num_preemptions_total` |
| `vllm:time_in_queue_requests` | Duplicate of `request_queue_time_seconds` — removed |
| `vllm:time_per_output_token_seconds` | → `vllm:inter_token_latency_seconds` + `vllm:request_time_per_output_token_seconds` |
| `vllm:model_forward_time_milliseconds` | Removed with the V0 engine (v0.11.0); `--collect-detailed-traces` does not restore it |
| `vllm:model_execute_time_milliseconds` | Removed with the V0 engine (v0.11.0); `--collect-detailed-traces` does not restore it |

V0 metrics are hidden by default on V1. Re-enable during migration with `--show-hidden-metrics-for-version=X.Y`.

## Code anchors

For debugging, jumping into the source is fastest:

Anchors at tag v0.35.0:

- Prometheus setup & metric definitions: `vllm/v1/metrics/loggers.py`
- Bucket defaults: `vllm/v1/metrics/buckets.py`
- Data classes (SchedulerStats, IterationStats): `vllm/v1/metrics/stats.py`
- Spec decode counters: `vllm/v1/spec_decode/metrics.py`
- MFU (perf.py `PerfMetricsProm`): `vllm/v1/metrics/perf.py`
- Tracing init: `vllm/tracing/__init__.py`, `vllm/tracing/otel.py`
- Request span: `OutputProcessor.do_tracing` in `vllm/v1/engine/output_processor.py`; attribute names in `vllm/tracing/utils.py`
- ObservabilityConfig: `vllm/config/observability.py`
- Programmatic metric reader (`llm.get_metrics()`): `vllm/v1/metrics/reader.py`
- Canonical design doc: `docs/design/metrics.md`
