# Scheduler knobs + CUDA graphs + torch.compile

Load when: tuning TTFT vs TPOT tradeoffs, diagnosing "scheduler stalls", debugging CUDA-graph capture misses, setting up a torch.compile cache for K8s.

## Contents

- [Scheduler knobs](#scheduler-knobs) — primary flags, device-gated batching defaults, removed knobs, async-scheduling compatibility, preemption tuning, workload profiles, Red Hat 5-step triage
- [CUDA graph modes](#cuda-graph-modes) — mode table, v0.34.0+ prefill/decode capture-size split, default bucket grid, capture gotchas
- [torch.compile in vLLM](#torchcompile-in-vllm) — `-O<n>` levels, fusion gains, compile cache and AOT coupling, K8s cache strategy, common mistakes

## Scheduler knobs

Chunked prefill is on by default wherever the model supports it. `--num-scheduler-steps` no longer exists — V1 has no multi-step scheduling; `--async-scheduling` is the overlap mechanism. See [V1 Guide](https://docs.vllm.ai/en/latest/usage/v1_guide/).

### Primary knobs

| Flag | Default | Purpose / tuning rule |
|---|---|---|
| `--max-num-batched-tokens` | **device-gated, see below** | Tokens per engine step. Lower (1024) → better ITL for decode-heavy. Higher (4096-16384) → better TTFT for prefill-heavy / long-context |
| `--max-num-seqs` | **device-gated, see below** | Concurrent sequences. Higher → more concurrency but deeper queue; cap by KV-cache size. Also sizes runner buffers + graph capture |
| `--max-num-active-seqs` | unset (= `max_num_seqs`) | v0.31.0+. Caps RUNNING admission only, so decode batches shrink without shrinking runner/graph capacity. Must be ≤ `max_num_seqs` |
| `--long-prefill-token-threshold` | 0 (= no cap) | Requests with prompt > threshold are treated as "long" by the chunked-prefill scheduler. v0.31.0+: the cap is skipped when the request is alone in the batch; `--long-prefill-token-threshold-adaptive` (opt-in, default off) floors it at `max_num_batched_tokens / (queued+running)` |
| `--async-scheduling` | auto (default-on recent) | Overlap CPU scheduling with GPU compute. Resolves [v0.10.0 regression](https://discuss.vllm.ai/t/performance-degradation-report-0-9-0-1-vs-0-10-0/1368) |
| `--async-scheduling-depth` | 2 (minimum 2) | v0.35.0+. Steps in flight: the step on the GPU plus `depth - 1` scheduled ahead (per pipeline stage beyond the first). Raise only when the host round trip (output processing, scheduling, input prep) is longer than one GPU step, as in low-batch decode across nodes with speculative decoding; ignored without async scheduling |
| `--stream-interval N` | 1 | Token batching for SSE streaming. N=1 smooth, N≥10 less host overhead at high concurrency ([PR #27869](https://github.com/vllm-project/vllm/pull/27869)). Also settable **per request** as a sampling param ([#49754](https://github.com/vllm-project/vllm/pull/49754)) — one interactive client no longer forces N=1 server-wide |
| `--watermark` | 0.0 | Fraction of KV blocks held free when admitting waiting/preempted requests. Raise to buy anti-thrash headroom |
| `--cache-aware-admission-window` | 0 (off) | v0.34.0+. Within the first N waiting requests, admit those whose prefix is already cached ahead of cold ones, so a cold request does not evict blocks a resident one needs. Needs prefix caching and the `fcfs` policy; engages only above `--cache-aware-admission-threshold` KV usage (default 0.5); one prefix-cache lookup per window request per step, so keep N near the usual queue depth |
| `--max-num-inflight-kv-loads` | unset | v0.34.0+. P/D decode side: caps requests holding KV blocks for an async KV load, and lets those loads start while the running batch is full |
| `--max-async-kv-loads-per-step` | unset (no limit) | v0.35.0+, experimental. P/D decode side: caps how many async KV loads start in one scheduling step. Each start allocates KV blocks for the whole prompt on the main thread, and with DP every rank waits for the slowest step; `--max-num-inflight-kv-loads` bounds how many loads are held, this bounds how fast they start |
| `--pp-microbatch-min-tokens` | 4096 | v0.35.0+, PP>1 only. Prefill chunks are sized at uncached prefill backlog / `pp_size` so every stage stays fed, but not below this value; 0 disables |
| `--scheduler-reserve-full-isl` | `true` | Admit only if the **whole** input length fits in KV, not just the first chunk. The default that prevents over-admission |
| `--performance-mode` | `balanced` | `balanced` \| `interactivity` \| `throughput`. One flag for the whole latency-vs-throughput posture; `throughput` doubles the *defaulted* `max_num_batched_tokens` / `max_num_seqs` (explicit values are left alone) and picks larger graphs + throughput kernels; `interactivity` picks fine-grained graphs + latency kernels. Try this **before** hand-tuning the table below |

**Neither batching default is a constant — both are device-gated, and this is the
single most common source of "my numbers don't match the docs".** `EngineArgs`
picks from the usage context and the device. **v0.28.0 added a third tier — read all three, the branch is `if / elif / else`** (`arg_utils.py`, v0.35.0):

| Device memory | `vllm serve` (OPENAI_API_SERVER) | `LLM`-class (offline) |
|---|---|---|
| **≥160 GiB** (B200/B300) — **new in v0.28.0** | **16384** / seqs 1024 | 16384 / 1024 |
| ≥70 GiB, not A100, not GB10 (H100/H200) | **8192** / seqs 1024 | 16384 / 1024 |
| below 70 GiB, any A100, or GB10 (DGX Spark) | 2048 / seqs 256 | 8192 / 256 |

GB10 reports 121.7 GiB but stays on the small tier on every version: ≤ v0.32.0 because the NVML memory query fails and the default falls back silently, v0.33.0 by an explicit compute-capability 12.1 check. Raise both values by hand there only after measuring.

**The H100/H200 server default did NOT change in v0.28.0 — it is still 8192.** The release note phrased this as raising `max_num_batched_tokens` from 8192 to 16384, which reads as a fleet-wide bump; in the code it is a new ≥160 GiB branch inserted above the existing one. On B200/B300 your server default doubled without you touching anything; on H200 nothing moved. (`vllm bench throughput` and other `LLM`-class entry points
get 16384 / 1024 and 8192 / 256 respectively.) The flat "2048 / 256" figure from
PR #10544 is the *small-GPU* branch only, so a tuning plan built on it starts 4×
below where an H200 actually is.

**Removed knobs — do not reach for these.** `--max-num-partial-prefills` and
`--max-long-partial-prefills` were removed in **v0.27.0**
([PR #49244](https://github.com/vllm-project/vllm/pull/49244)); per the PR they
were V0 fields the V1 oracle already rejected, so they could only ever raise
`UnsupportedFeatureError` — nothing was lost by their deletion, and any older
recipe that sets them will now fail to start.
`--preemption-mode` and `--scheduler-delay-factor` went in
[PR #25334](https://github.com/vllm-project/vllm/pull/25334) (2025-09-21), and
`--swap-space` in [PR #36216](https://github.com/vllm-project/vllm/pull/36216)
(2026-03-07) — V1 hardcodes `num_cpu_blocks = 0`, so swap space was never
allocated even when the flag was accepted.

### async-scheduling compatibility

Incompatible-or-fragile paths:
- Structured outputs — fixed in [#26866](https://github.com/vllm-project/vllm/pull/26866)
- Spec-dec — fixed in [#24799](https://github.com/vllm-project/vllm/pull/24799), [#29821](https://github.com/vllm-project/vllm/pull/29821)
- Pipeline parallelism — umbrella tracker [#27679](https://github.com/vllm-project/vllm/issues/27679) closed 2025-12-29, sub-PRs merged
- v0.34.0 and v0.35.0 auto-disable it only for pooling models, an executor without support, and ROCm DeepEP-HT + DBO (hard error if forced on in the last two). The Model Runner V1 conditions are gone with V1 ([#63373](https://github.com/vllm-project/vllm/pull/63373)); on ≤ v0.33.0 V1 + PP>1 auto-disables it, and spec methods outside EAGLE/MTP/draft-model/GPU n-gram/DSpark/DFlash or `disable_padded_drafter_batch=True` disable it (on ≤ v0.32.0 on both runners)
- **≤ v0.33.0, Model Runner V1 + async scheduling + KV preemption can kill the engine**: `KeyError` at `req_data.all_token_ids[req_id]` in `_update_states`, then `EngineDeadError` ([#63549](https://github.com/vllm-project/vllm/issues/63549), open; the lookup exists only in the V1 worker, removed in v0.34.0). On ≤ v0.33.0 with V1 (startup logs `using the V1 model runner instead`) and preemption, set `--no-async-scheduling` or drop the feature that forces V1
- Some multimodal paths — [#31679](https://github.com/vllm-project/vllm/issues/31679) closed 2026-01-07
- vllm-ascend v0.11.0rc2 — precision regression **fixed**, [ascend #4649](https://github.com/vllm-project/vllm-ascend/issues/4649) closed 2026-03-13; upgrade rather than disabling

Disable per-deployment only when reproduced on the running version.

### Preemption tuning

**There is no swap tier to tune.** V1 always preempts by recompute — it discards
partial KVs and recomputes on resume. `--preemption-mode` and `--swap-space` are
both gone (see removed-knobs note above), and `--swap-space` never allocated
anything in V1 even while it was still accepted. Advice to "raise `--swap-space`
to absorb bursts" is a V0 reflex and does nothing.

Preemption thrashing signal: `num_preemptions_total` climbs monotonically +
`num_requests_waiting` flat. Mitigations, in order:

1. **`--watermark 0.02`–`0.05`** — hold a fraction of KV blocks free at admission.
   Headroom is what stops the admit→preempt→re-admit cycle; this is the direct
   replacement for the swap knob.
2. **Leave `--scheduler-reserve-full-isl` on** (it is the default). It admits a
   request only when the *whole* input length fits, instead of only checking the
   first chunk — the over-admission that produced most thrash reports.
3. **Lower `--max-num-seqs`** to reduce KV competition. Remember the default on a
   ≥70 GiB GPU is 1024, not 256, so there is usually far more headroom to cut
   than the old figure suggested.
4. **Add replicas.**

For deeper KV-tier sizing (CPU / NVMe / LMCache / GDS) see companion `vllm-caching` skill.

### Workload-first scheduler profiles

| Scenario | `max_num_batched_tokens` | `max_num_seqs` | Other |
|---|---|---|---|
| Throughput-heavy (batch decode) | 4096-16384 | 256-512 | async-sched on, `chunked_prefill` off if possible |
| Latency-heavy (chat) | 1024-2048 | 64-128 | async-sched on, `--stream-interval 1` |
| Long-context RAG | 8192-16384 | 32-64 | `--enable-prefix-caching`, raise `--long-prefill-token-threshold` |
| Wide-EP DeepSeek | 8192 | 256 | + `--enable-expert-parallel --enable-eplb --enable-dbo --all2all-backend deepep_low_latency` (CUDA `--enable-dbo` needs a DeepEP / `nixl_ep` / `mooncake_ep` backend), `FULL_AND_PIECEWISE` |
| CI / smoke test | default | default | shrink `--cudagraph-capture-sizes` to `[1]` to cut capture time |

**Very long `--max-model-len` (≥ 256K) on a ≥ 70 GiB GPU: set `--max-num-seqs` to what the KV cache can hold at that length.** The 1024 default is not tied to `max_model_len`, and the runner's `all_token_ids` buffer is `max_num_seqs × max_model_len` int32 — about 4 GiB of pinned host memory at 1024 × 1M tokens (GPU memory instead when the speculator is `ngram_gpu` or suffix decoding), plus activation-profiling and CUDA-graph memory that scale with `max_num_seqs`. An open report (one model, single runs) fits 15.4% more KV tokens at 1M context and 11.6% more at 262K with `--max-num-seqs 128` than with the default, at unchanged throughput ([#72161](https://github.com/vllm-project/vllm/issues/72161)); re-benchmark after lowering it.

### Red Hat 5-step triage ([2026-03-09](https://developers.redhat.com/articles/2026/03/09/5-steps-triage-vllm-performance))

1. Isolate TTFT vs ITL via Prometheus histograms.
2. Read `num_requests_waiting` + `num_requests_running`. Waiting=0 but TTFT high ⇒ **compute-bound**, not queue-bound.
3. KV cache occupancy + `num_preemptions_total` climbing ⇒ **thrashing** (lower `--max-num-seqs`, the article's fix, or raise `--watermark`).
4. Separate ISL (drives TTFT) from OSL (drives total). RAG's vector-DB lookup is NOT in vLLM TTFT.
5. Multi-GPU: `nvidia-smi topo -m`. PCIe ⇒ bottleneck. Rule: **"minimum TP that fits the model, then scale out with replicas."**

## CUDA graph modes

Source: [CUDA graphs design](https://docs.vllm.ai/en/stable/design/cuda_graphs/), [CompilationConfig API](https://docs.vllm.ai/en/latest/api/vllm/config/compilation/).

| Mode | When | Trade-off |
|---|---|---|
| `NONE` | Debugging, `--enforce-eager` | no capture overhead, no graph benefit |
| `PIECEWISE` | Attention kernel not CUDA-graph-safe | capture only safe subgraphs; attention stays eager via dynamo splits |
| `FULL` | Small models / short prompts with uniform batches | whole forward in one graph; reused for uniform-decode batches; high memory |
| **`FULL_AND_PIECEWISE`** (default V1) | Low-latency MoE, mixed prefill/decode | full graph for uniform decode + piecewise for mixed. Best default, longest capture, highest memory |

### Default bucket list

The flag is **`--cudagraph-capture-sizes`** (plus `--max-cudagraph-capture-size`).
`--cuda-graph-sizes` no longer exists anywhere in the tree — verified absent from
`vllm/config/compilation.py` and `vllm/engine/arg_utils.py` at both `v0.25.1` and
`v0.27.0`, and a repo-wide code search for the old symbol returns nothing. Older
recipes and blog posts still use the old spelling; they will fail to parse.

**v0.34.0 and later split capture sizes by graph kind** (#63406): prefill graphs (any batch that is not a uniform decode batch) are keyed by token count, FULL decode graphs by request count. `--cudagraph-capture-sizes` and `--max-cudagraph-capture-size` still parse but are deprecated (warning); they set both kinds from one token-count list. Set the split keys through `--compilation-config` / `-cc.<key>` (no dedicated CLI flags):

| Key | Default |
|---|---|
| `prefill_cudagraph_capture_token_sizes` / `max_prefill_cudagraph_capture_tokens` | the shared grid below; **8192 on SM100** (token grid, 54 sizes at 8192), at most `max_num_batched_tokens` |
| `decode_cudagraph_capture_request_sizes` / `max_decode_cudagraph_capture_requests` | the shared grid rounded to whole requests; **`max_num_seqs` on SM100** (request grid, 64 sizes at 1024) |
| `max_decode_cudagraph_capture_tokens` | none; **8192 on SM100** |

Wider graphs take memory from the KV cache and lengthen startup. Setting the deprecated keys together with the split keys raises `ValueError` unless they describe the same graphs; set only the split keys.

Shared grid when nothing is set (`vllm/config/vllm.py` and `Platform.get_cudagraph_capture_defaults` at v0.35.0; the SM100 ceiling and the SM100 prefill/decode defaults are unchanged since v0.34.0):
```
[1, 2, 4] + range(8, 256, 8) + range(256, max_cudagraph_capture_size+1, 16)
max_cudagraph_capture_size = min(max_num_seqs * (1 + num_speculative_tokens) * 2,
                                 1024 if SM100 (B200/B300/GB200) else 512)
```
`max_num_batched_tokens` is appended when it fits under the cap; with spec-dec the
uniform-decode sizes are appended too. After resolution `max_cudagraph_capture_size` holds the widest captured graph.

Rule: raising `--max-num-seqs` raises the generated cap with it, so only override
when you want to *shrink* capture time or pin exact buckets.

### Capture gotchas

- **Breakable CUDA graphs (`VLLM_USE_BREAKABLE_CUDAGRAPH=1`) replace torch.compile piecewise graphs**: v0.34.0 and later set compilation mode to NONE when they are on, so compile-cache and AOT steps do not apply to that deployment. An explicit env var wins; otherwise they auto-enable for a built-in architecture list (startup logs `Auto-enabling VLLM_USE_BREAKABLE_CUDAGRAPH=1`; `=0` opts out) and, with `VLLM_BATCH_INVARIANT=1`, for bf16 unquantized models on tuned CUDA arches. A PIECEWISE graph mode on a model that is neither compiled nor breakable fails at capture with a `RuntimeError` naming `cudagraph_mode=NONE/FULL`. ([#56312](https://github.com/vllm-project/vllm/pull/56312) scoped the flag to PIECEWISE dispatch in v0.30.0.)
- **`cudagraph_copy_inputs` is a no-op from v0.35.0** (deprecated, removal in v0.37.0; the runner already passes persistent input buffers): delete it from `-cc` / `--compilation-config` JSON.
- **FULL_AND_PIECEWISE garbage output** `!!!` on certain configs — [#29539](https://github.com/vllm-project/vllm/issues/29539).
- **ROCm V1 piecewise capture size** much higher than CUDA's — [#19579](https://github.com/vllm-project/vllm/issues/19579) (bot-closed, no fix).
- **Capture time is dominant cold-start cost.** CI: use `--cudagraph-capture-sizes 1` or `-O0` ([PR #25951](https://github.com/vllm-project/vllm/pull/25951)). Prefer `-O0` over `--enforce-eager` when first-request latency matters: v0.31.0+ `--enforce-eager` also skips JIT kernel warmup.
- **AMD MLPerf v5.1 tuning note:** `max_model_len` and `max_seq_len_to_capture` were "crucial for Hip graph capture to minimize GPU idle time" ([AMD MLPerf v5.1 blog](https://rocm.blogs.amd.com/artificial-intelligence/mlperf-inference-v5.1/README.html)). `max_seq_len_to_capture` no longer exists; the capture bound is now `--max-cudagraph-capture-size`.

## torch.compile in vLLM

Source: [torch.compile blog](https://vllm.ai/blog/torch-compile), [Red Hat deep-dive](https://developers.redhat.com/articles/2025/09/03/vllm-torchcompile-efficient-llm-inference-pytorch), [design docs](https://docs.vllm.ai/en/latest/design/torch_compile/).

### Optimization levels (`-O<n>`)

| Level | What it does |
|---|---|
| `-O0` | No compile, no CUDA graphs, no FlashInfer autotune. `--enforce-eager` is the same **plus** no JIT kernel warmup (v0.31.0+, unless fault tolerance is on) |
| `-O1` | Simple compile + fast fusions + PIECEWISE graphs |
| **`-O2`** | **default** — full compile + `FULL_AND_PIECEWISE` + fusions |
| `-O3` | reserved, currently equals `-O2` |

### Fusion gains at `-O2`

| Fusion | Gain |
|---|---|
| AllReduce + RMSNorm | +15% |
| ~~Sequence-Parallel + Async TP~~ | **removed in v0.32.0** (#60517) — `pass_config.enable_sp` / `fuse_gemm_comms` / `sp_min_token_num` now fail validation |
| Attention + Quant (FP8) | +7% |
| FP4 fusions | upcoming |

### Compile cache

Default dir: `$VLLM_CACHE_ROOT/torch_compile_cache` (= `~/.cache/vllm/torch_compile_cache`). Reusable across machines with **identical environment** (torch, CUDA, GPU arch, vLLM version).

| Env var | Purpose |
|---|---|
| `VLLM_DISABLE_COMPILE_CACHE=1` | Disable caching — forces recompile every run. **Required for Llama-4** (stale-cache bug). Note the coupling below |
| `VLLM_USE_AOT_COMPILE` | AOT compile path. **Default resolves to ON** — see below |
| `VLLM_USE_MEGA_AOT_ARTIFACT` | Single-file artifact. **Default resolves to ON** — see below |
| `VLLM_CACHE_ROOT` | Override cache root (default `~/.cache/vllm`) |

**Both AOT vars are opt-*out* on any current image, and one of them is coupled to the cache flag.** Their defaults are computed, not constant: AOT compile is on unless the compile cache is disabled; the mega-artifact is on whenever AOT compile is on. Through v0.34.0 two torch-version gates also applied (AOT needed torch ≥ 2.10, the mega-artifact torch ≥ 2.12); v0.35.0 removed them. `requirements/cuda.txt` pins **`torch==2.13.0`** / `torchvision==0.28.0` from v0.27.0 ([PR #48155](https://github.com/vllm-project/vllm/pull/48155)) and **`torch==2.14.0`** from v0.33.0 (#52183), unchanged in v0.35.0 (torchvision 0.29.0 → 0.29.2; Triton arrives transitively — no direct `triton` pin exists). A torch bump invalidates every pre-baked compile cache: rebuild it on the new image. v0.33.0 and later wheels and images have no CUDA 12.9 build and no `-cu129` image tag. v0.35.0 images move to **Python 3.14** and **CUDA 13.2.1** (the default PyPI wheel is CUDA 13.2): a compile cache baked on a v0.34.0 image is stale, and site-packages built for Python 3.12 and mounted into the image do not match its Python 3.14 interpreter.

The consequence worth internalising: setting `VLLM_DISABLE_COMPILE_CACHE=1` — the
documented Llama-4 workaround one row above — **also silently turns off AOT
compile, and that turns off the mega-artifact with it.** A Llama-4 deployment
carrying that flag is not comparable on startup time to anything else, and the
gap is not the cache alone.

### K8s compile-cache strategy

1. Pre-compile once on a representative pod (same model, same flags, same torch version).
2. Mount `$VLLM_CACHE_ROOT/torch_compile_cache` as a PVC OR bake into an OCI image layer.
3. Replicate — guarantees cold starts < 1 min on large models where full compile takes 5-15 min.

Autoscaling: "generate the cache directory once and share it among instances" — the Meta/vLLM integration blog endorses this as the primary mechanism.

### Common mistakes

- **Stale compile cache after vLLM upgrade** — symptoms range from silent perf regression to crash. Fix: clear `$VLLM_CACHE_ROOT/torch_compile_cache` after version bump.
- **Attributing the first request's latency to the model.** v0.27.0 warms JIT'd kernels *before* serving: FA4 gained JIT warmup infrastructure ([#47451](https://github.com/vllm-project/vllm/pull/47451)) and the model runner now warms its own Triton kernels ahead of the first request ([#49903](https://github.com/vllm-project/vllm/pull/49903)). A first-request stall that used to be normal is now a signal — and a pre-v0.27.0 TTFT baseline that included it is not comparable. Exception: `--enforce-eager` skips this warmup on v0.31.0+, so the stall is expected there.
- **CUDA graphs left enabled during debugging** — shape mismatch → crash/hang. Use `-O0` during iteration.
- **`--max-num-batched-tokens < max_model_len`** — scheduler can't fit even one sequence. Fix: raise batched-tokens OR use chunked prefill (default on V1).
