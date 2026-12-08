---
name: vllm-performance-tuning
description: |-
  vLLM performance-tuning operator reference — tuning workflow (baseline → bottleneck → knob → re-bench), fused-MoE kernel autotune (`benchmark_moe.py` generates `E=N,N=M,device_name=X.json` configs), DeepEP all-to-all + expert parallelism + EPLB, CUDA graph modes (FULL_AND_PIECEWISE default), torch.compile AOT + compile cache, scheduler knobs (`--max-num-batched-tokens`, `--max-num-seqs`, `--async-scheduling`), TP/EP/DP/PP decision tree, NCCL/DCGM on H100/H200/B200/GB200, PD disaggregation (Nixl/Mooncake/LMCache), known regressions + vendor quirks (v0.14→0.15.1 MiniMax, MI300X FP8<BF16, DeepGEMM M<128 TTFT).
when_to_use: |-
  Trigger on vLLM perf tuning, throughput/latency/goodput optimization, MoE deployment on new hardware, bringing up new GPU SKU (B200/B300/GB200/MI325X/Jetson Thor/RTX Pro Blackwell). Keywords — `benchmark_moe.py`, `VLLM_TUNED_CONFIG_FOLDER`, `VLLM_ALL2ALL_BACKEND`, `VLLM_USE_DEEP_GEMM`, `VLLM_USE_AOT_COMPILE`, `VLLM_ENABLE_MOE_DP_CHUNK`, DeepEP, DeepGEMM, EPLB, `--enable-expert-parallel`, `--enable-eplb`, `--enable-dbo`, `--cudagraph-capture-sizes` (formerly `--cuda-graph-sizes`), `--performance-mode`, `--watermark`, Wide-EP, MLA, PD disagg. Narrow — "tune MoE for B200", "TP vs EP for MoE", "MoE slow", "async scheduling broke latency". Also implicit — "vllm is slow", "why low TPS", "throughput too low", "TTFT too high", "tune model X", "perf regression after upgrade", "audit perf", "deploy-memo perf targets". NOT for measuring (→ `vllm-benchmarking`). NOT for KV cache (→ `vllm-caching`).
---

# vLLM performance tuning

Target: operators deploying models on new hardware, chasing throughput / latency / goodput SLOs, or diagnosing perf regressions. Verified against **v0.35.0** (2026-12-08), the latest stable.

Companion skills: `vllm-benchmarking` (measure), `vllm-caching` (KV), `vllm-nvidia-hardware` (GPU/GEMM), `vllm-configuration` (env vars), `vllm-observability` (metrics).

## Tuning levers (apply by goal, not in fixed order)

**The loop — one knob per round:**
1. Characterize the workload: ISL / OSL / req/s / concurrency / SLO (P95 TTFT, P95 TPOT, P95 ITL). Goodput = tok/s/GPU **under SLO**, not raw tok/s.
2. Baseline: `vllm bench serve` on that workload with `--goodput ttft:<ms> tpot:<ms>` (method: `vllm-benchmarking`); record goodput and the three P95s.
3. Find the row in the triage tree below that matches the numbers; take the lever for it.
4. Change one knob, re-run the identical benchmark; keep the knob only if goodput rose and no SLO broke, else revert.
5. Done when goodput meets the target at the target rate, or every lever for that row has been tried and its number recorded.

**Parallelism + MoE kernels (biggest single wins):**
- **Pick parallelism** (see `references/moe-and-ep.md`) — model-fits-1-GPU → TP=1 + replicas (DP); MoE MLA (DeepSeek/Kimi-K2) → DP-attn + EP; multi-node → TP intra + PP inter OR Wide-EP.
- **MoE on a new SKU, model shape or dtype → run `benchmark_moe.py --tune`** — generates `E=*,N=*,device_name=*.json` configs. Without tuned configs vLLM logs "Using default MoE config. Performance might be sub-optimal!" = 20-40% throughput loss.
- **Wide-EP** (`--enable-expert-parallel --enable-eplb --enable-dbo`) for DeepSeek/Qwen3/Kimi-K2 at ≥16 GPUs. On CUDA `--enable-dbo` asserts at startup unless `--all2all-backend` is `deepep_low_latency`, `deepep_high_throughput`, `nixl_ep` or (v0.35.0+) `mooncake_ep`; neither the v0.34.0 default `allgather_reducescatter` nor the v0.35.0 default `auto` passes (ROCm also accepts `allgather_reducescatter`). Pure-TP DBO below is exempt.
- **`--enable-dbo` on pure TP** (v0.35.0+: TP>1, one DP rank, no EP) overlaps each microbatch's TP all-reduces with the other's compute (`--dbo-schedule all-reduce-overlap`, picked automatically). Batches above `--dbo-prefill-token-threshold` (512 tokens; `--dbo-decode-token-threshold`, 32, for decode-only batches) split into two microbatches; smaller batches run whole. Benchmark with and without it; ≤ v0.34.0 rejects this combination.

**Throughput / batching:**
- **`auto_tune.sh`** (`benchmarks/auto_tune/`) sweeps `max_num_seqs × max_num_batched_tokens`.
- **`--gpu-memory-utilization`** — v0.34.0 and later on CUDA/ROCm: leave it **unset**. The extensible KV cache (default) sizes the cache from memory free after warmup and graph capture, and the unset value resolves to 1.0; an explicit value is a hard cap that only shrinks the cache (startup warns when a value in (0.8, 1.0) withholds ≥ 1 GiB). Set it only to share the GPU with other processes, on unified-memory devices (DGX Spark), for weight-transfer buffers, or for KV connectors that allocate device buffers. With the extensible cache off (`--no-enable-extensible-kv-cache`, `--kv-cache-memory-bytes`, `--num-gpu-blocks-override`, other platforms, ≤ v0.33.0): dense: raise from 0.90 toward 0.95 until the OOM margin is steady, then back off (0.92 is the safe dense value); MoE: cap at 0.85 — all-to-all staging buffers (DeepEP, NVSHMEM) are outside the memory accounting and OOM at high concurrency.
- **Chunked prefill (on by default where supported)** — raise `--max-num-batched-tokens` if TTFT > SLO; lower if ITL > SLO. The default is gated on **both** device memory and entrypoint (`vllm/engine/arg_utils.py`, v0.35.0):

  | Device | `vllm serve` (OpenAI API) | Offline `LLM(...)` |
  |---|---|---|
  | ≥160 GiB (B200/B300) | 16384 / seqs 1024 | 16384 / seqs 1024 |
  | ≥70 GiB, not A100, not GB10 (H100/H200) | **8192** / seqs 1024 | 16384 / seqs 1024 |
  | everything else, incl. A100 and DGX Spark (GB10, 121.7 GiB) | 2048 / seqs 256 | 8192 / seqs 256 |

  **On H100/H200 the `vllm serve` default is still 8192.** v0.28.0's "raised from 8192 to 16384" note (#51726) applies only to the offline path and the new ≥160 GiB tier. TPU chips have their own smaller table (V6E 1024, V5E 512, V5P lower still, on the serving path).
- **`--performance-mode {balanced,interactivity,throughput}`** — one flag for the whole posture; try it before hand-tuning the batching pair.

**Latency / graph + compile:**
- **CUDA graphs** — keep `FULL_AND_PIECEWISE` (default). v0.34.0 and later capture prefill graphs (token counts) and decode graphs (request counts) separately; `--cudagraph-capture-sizes` / `--max-cudagraph-capture-size` still parse but are deprecated and set both. Defaults: generated cap `min(max_num_seqs × (1+spec_tokens) × 2, ceiling)`, ceiling 512; on **SM100 (B200/B300/GB200)** prefill graphs go to 8192 tokens and decode graphs to `max_num_seqs` requests. Details and the new `-cc.*` keys: `references/scheduler-and-compile.md`.
- **`--async-scheduling`** — auto-on unless: pooling model, an executor without support, or ROCm DeepEP-HT + DBO (v0.34.0 and later). `--async-scheduling-depth N` (v0.35.0+, default 2) sets the steps in flight; raise it only when the host round trip is longer than one GPU step (low-batch decode across nodes with speculative decoding). Model Runner V2 is the only runner, so the V1-only blockers (PP>1, `disable_padded_drafter_batch`, spec methods outside EAGLE/MTP/draft-model/GPU n-gram/DSpark/DFlash) are gone; on ≤ v0.33.0 they still apply.
- **`-O<n>`** — keep the default `-O2` (full compile + `FULL_AND_PIECEWISE` + fusions). For fast startup use `-O0`, not `--enforce-eager`, which also skips JIT kernel warmup (v0.31.0+). Levels and fusion gains: `references/scheduler-and-compile.md` §Optimization levels.
- **Compile cache** — pre-bake `$VLLM_CACHE_ROOT/torch_compile_cache` on a representative pod; mount as PVC / bake into OCI layer.

**Distributed (last resort, only when the lever above is exhausted):**
- **NCCL** — on well-configured clouds do nothing. Bare-metal IB: `NCCL_IB_HCA`, `NCCL_IB_GID_INDEX`, `NCCL_NET_GDR_LEVEL`. Never `NCCL_CUMEM_ENABLE=0` on GB200.
- **PD disagg** — reach for only after the above are exhausted and prefill interference is the actual bottleneck.

## Triage tree ("why is it slow")

From Red Hat's 5-step triage ([2026-03-09](https://developers.redhat.com/articles/2026/03/09/5-steps-triage-vllm-performance)):

| Symptom | Look at | Common cause |
|---|---|---|
| TTFT high, queue empty | compute-bound prefill | chunked-prefill budget too low, no prefix cache, bad parallelism |
| TTFT high, queue growing | capacity | raise replicas, raise `max_num_seqs`, check preemption rate |
| TPOT high, TTFT fine | decode-bound | MoE kernel not tuned, wrong attention backend, async sched off |
| ITL spikes | CUDA-graph miss | batch sizes fall outside captured buckets |
| Preemptions climbing | KV thrashing | raise `--watermark`, lower `--max-num-seqs`, or add replicas (`--swap-space` is gone — V1 always recomputes) |
| TPOT up after moving to v0.34.0 or later, config unchanged | extensible KV cache (default-on) | bisect with `--no-enable-extensible-kv-cache`; other per-minor causes: `references/regressions.md` §"Execution-path changes by minor" |
| MoE-EP or PP>1 numbers moved after v0.35.0, config unchanged | `--all2all-backend auto` now picks `flashinfer_nvlink_one_sided` (GB200/GB300/VR200, or one-node HGX B200/B300); PP>1 sends stage tensors with copy engines when every rank can | bisect with `--all2all-backend allgather_reducescatter` and `VLLM_PP_TRANSPORT=nccl` |
| `num_running` < configured concurrency | scheduler stall | check async-sched blockers, multimodal path, structured output |

**DCGM signals** (not `GPU_UTIL`): `DCGM_FI_PROF_SM_OCCUPANCY`, `DCGM_FI_PROF_PIPE_TENSOR_ACTIVE`. Low tensor-core active on a GEMM-bound workload = memory-bound. dcgm-exporter ≥ 4.9.0 exports these as `DCGM_FI_PROF_SM_OCCUPANCY_RATIO` / `DCGM_FI_PROF_TENSOR_UTIL_RATIO`, and SM occupancy is commented out of the default counters file on every version — name map in `references/distributed.md` §DCGM.

## Quick-answer router

**MoE tuning + expert parallelism + DeepEP + EPLB + parallelism decision matrix** → `references/moe-and-ep.md`

**Scheduler knobs + CUDA graphs + torch.compile + compile cache** → `references/scheduler-and-compile.md`

**NCCL / InfiniBand / DCGM + PD disaggregation (Nixl/Mooncake/LMCache)** → `references/distributed.md`

**Known regressions + vendor quirks (AMD / Ascend / XPU) + per-minor execution-path changes + upgrade checklist** → `references/regressions.md`

**Full citation anchors** → `references/sources.md`

## Top 10 operator mistakes this skill exists to prevent

1. **Assuming a tuned MoE config exists because the SKU is common.** A config matches only on the exact file name `E=<experts/rank>,N=<N>,device_name=<name>[,dtype=…][,block_shape=…].json`. v0.35.0 ships files for H100 / H200 / H20 / A100 / L40S / L4, B200 / B300 / GB200 / GB10, RTX PRO 6000 Blackwell and MI300X–MI355X — only for the shapes someone tuned, so a new model, TP/EP split or dtype on a covered SKU still misses. GB300, GH200 and Jetson Thor ship none. Symptom: `Using default MoE config. Performance might be sub-optimal! Config file not found at <path>` — the path names the file to generate; a hit logs `Using configuration from <path> for MoE layer`. Fix: `python benchmarks/kernels/benchmark_moe.py --model <moe-model> --tp-size <N> --enable-expert-parallel --tune --save-dir ./configs`, then `export VLLM_TUNED_CONFIG_FOLDER=./configs`. Expected: 20-40% throughput recovery.

2. **`gpu_memory_utilization=0.95` on MoE, or any hand-set value on v0.34.0+ CUDA/ROCm.** MoE at 0.95 with estimate-based sizing OOMs at high concurrency; a carried-over 0.9 on v0.34.0+ only withholds memory from the extensible KV cache. Fix: the `--gpu-memory-utilization` lever above.

3. **TP not divisible by head count.** Model has 32 heads, TP=7 → shape mismatch. Rule: `num_heads % TP == 0` AND `hidden_size % TP == 0`.

4. **DeepSeek-V3.2 at TP=8 on H100/H200/B200/B300.** FlashMLA-Sparse only uses 16 heads per rank, padded to 64 → overhead. Fix: DP/EP mode with **TP=2 on Hopper, TP=1 on Blackwell** (`-dp 8 --enable-expert-parallel` is the TP=1 form). ([DeepSeek-V3.2 recipe](https://docs.vllm.ai/projects/recipes/en/latest/DeepSeek/DeepSeek-V3_2.html))

5. **Llama-4-Maverick with `--enable-expert-parallel`.** Activation density 0.78% (1/128) — AllToAll overhead exceeds parallelism win. **EP hurts 7-12%** vs TP-only for Maverick. DeepSeek-R1 (3.13%) and Qwen3-235B (6.25%) benefit from EP. Rule: only enable EP when `(experts_per_token / total_experts) > 2%`.

6. **MLA model with TP=8.** Single KV head, TP duplicates ~84.5 GB KV cache per rank. Fix: DP-attention + EP-MoE splits KV to ~0.125 GB/GPU/request.

7. **Disabling `--async-scheduling` on an old incompatibility report.** The structured-output, spec-dec, PP and vllm-ascend precision paths are fixed, and v0.34.0 and later auto-disable it only where they must. Symptom that tempts it: stall, latency regression, or precision loss. Fix: upgrade; set `--no-async-scheduling` only after reproducing the issue on the running version. On ≤ v0.33.0 with Model Runner V1 and preemption it can kill the engine — `references/scheduler-and-compile.md` §async-scheduling compatibility.

8. **Shipping `VLLM_MOE_USE_DEEP_GEMM=1` blindly on H200.** Without the DeepGEMM MoE M<128 restriction, H200 DeepSeek-R1 EP at concurrency ≤8 has 1.5× worse TTFT. [#28882](https://github.com/vllm-project/vllm/issues/28882) is closed with no fix — treat it as open. Keep `VLLM_MOE_USE_DEEP_GEMM=0` + FlashInfer FP8 for low-concurrency decode; drop the override only after measuring TTFT at concurrency ≤8 on the running build.

9. **Skipping compile cache on K8s.** First-pod torch.compile = 5-15 min on large models. Fix: pre-bake `$VLLM_CACHE_ROOT/torch_compile_cache` on one pod, mount as PVC / OCI layer. Llama-4 specifically needs `VLLM_DISABLE_COMPILE_CACHE=1` — stale-cache bug.

10. **`NCCL_CUMEM_ENABLE=0` on GB200.** Disables multi-node NVLink, forces TCP/IB fallback. Nvidia's rule: **"users should not need to tune or set NCCL environment variables"**. `NCCL_NET_GDR_C2C` already defaults to `1` on NCCL ≥ 2.27; set it only on 2.26. PR [#16992](https://github.com/vllm-project/vllm/pull/16992) fixed vLLM's defaults.

## Operator cheat sheet

### MoE tune on new hardware (canonical recipe)

```bash
# Step 1 — run the tuner (uses Ray to parallelize across local GPUs)
python benchmarks/kernels/benchmark_moe.py \
  --model deepseek-ai/DeepSeek-V3 \
  --tp-size 8 --enable-expert-parallel --dtype fp8_w8a8 \
  --tune --save-dir ./moe_configs

# Step 2 — point vLLM at the configs
export VLLM_TUNED_CONFIG_FOLDER=./moe_configs

# Step 3 — serve + verify no "default MoE config" warning in logs
# On CUDA, --enable-dbo also needs --all2all-backend deepep_high_throughput | deepep_low_latency | nixl_ep | mooncake_ep
vllm serve deepseek-ai/DeepSeek-V3 --tensor-parallel-size 8 \
  --enable-expert-parallel --enable-eplb --enable-dbo --all2all-backend deepep_low_latency
```

On ≤ v0.33.0 (estimate-based KV sizing) add `--gpu-memory-utilization 0.85`.

### Parallelism first-pick table

| Model family | Small-scale | Large-scale (≥16 GPUs) |
|---|---|---|
| Dense (Llama, Qwen3-dense) | TP=N, DP=replicas | TP=8 intra-node + PP=nodes OR TP=8 + DP=N |
| MoE non-MLA (Mixtral, Qwen3-MoE) | TP=N, EP off | TP + EP: EP = E / TP |
| MoE MLA (DeepSeek-V3/R1, Kimi-K2) | DP=N + EP | Wide-EP: DP-attn + EP-MoE, `--enable-eplb` |
| Llama-4-Maverick (0.78% density) | TP only | TP only (EP hurts) |
| DeepSeek-V3.2 (FlashMLA-Sparse) | DP + EP, TP=2 (Hopper) / TP=1 (Blackwell) | same |

Concurrency crossover (8× MI300X benchmarks): ≤128 concurrent → TP wins, ≥512 → DP wins, 256-512 mixed. ([AMD MoE playbook](https://rocm.blogs.amd.com/software-tools-optimization/vllm-moe-guide/README.html))

### Scheduler first-pass by workload

| Scenario | `max_num_batched_tokens` | `max_num_seqs` | Other |
|---|---|---|---|
| Throughput-heavy (batch decode) | 4096-16384 | 256-512 | async sched on |
| Latency-heavy (chat) | 1024-2048 | 64-128 | async sched on, `--stream-interval 1` |
| Long-context RAG | 8192-16384 | 32-64 | `--enable-prefix-caching`, `--long-prefill-token-threshold` |
| Wide-EP DeepSeek | 8192 | 256 | `--enable-expert-parallel --enable-eplb --enable-dbo`, `FULL_AND_PIECEWISE` |

### Upgrading across v0.22.0 → v0.35.0

Re-benchmark after crossing any minor in this range; do not compare against numbers taken before it. Per-minor execution-path changes and the config keys that now fail validation → `references/regressions.md` §"Execution-path changes by minor".

## Source policy

Citations and refresh triggers: `references/sources.md`. Two standing rules when checking any claim here against a live build:

- **A `CLOSED` issue is unfixed until its closing comment names a fix PR.** Several regressions this skill tracks were closed `NOT_PLANNED` by the inactivity bot; their workarounds still apply.
- **A flag named here may no longer exist on a newer tag.** Grep `vllm/config/*.py` and `vllm/engine/arg_utils.py` at the running tag before putting it in serve args; a removed flag is a startup failure.
