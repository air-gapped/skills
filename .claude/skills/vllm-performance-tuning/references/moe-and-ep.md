# MoE tuning + expert parallelism + parallelism decision matrix

Load when: operator is deploying an MoE model, hitting "Using default MoE config. Performance might be sub-optimal!" in logs, choosing between TP / EP / DP / PP, or configuring Wide-EP for DeepSeek / Qwen3-MoE / Kimi-K2.

## Contents

- [`benchmark_moe.py` — fused-MoE kernel autotune](#benchmark_moepy--fused-moe-kernel-autotune) — CLI flags, output filename convention, runtime lookup path
- [DeepEP all-to-all](#deepep-all-to-all) — HT / LL modes, backend selection, multi-node `deepep_v2` startup `ZeroDivisionError`, NVSHMEM tuning
- [EPLB (Expert Parallel Load Balancer)](#eplb-expert-parallel-load-balancer)
- [Published Wide-EP numbers](#published-wide-ep-numbers) — H200, GB200, LMSYS
- [Parallelism decision matrix](#parallelism-decision-matrix) — activation density, concurrency crossover, MLA rule, DeepSeek-V3.2 warning, supported combos, PP rules
- [Model-specific recipes](#model-specific-recipes) — Llama-4, DeepSeek, Qwen3-Coder, Kimi-K2, Mixtral
- [Common MoE-specific mistakes](#common-moe-specific-mistakes-beyond-skillmds-top-10)

## `benchmark_moe.py` — fused-MoE kernel autotune

**Location:** `benchmarks/kernels/benchmark_moe.py` in the vLLM repo ([code on main](https://github.com/vllm-project/vllm/blob/main/benchmarks/kernels/benchmark_moe.py)).

**What it does:** tunes Triton kernel configurations (block sizes `BLOCK_SIZE_M/N/K`, `GROUP_SIZE_M`, `num_warps`, `num_stages`) for FusedMoE layers across batch sizes 1–4096 and quantization schemes. Auto-extracts MoE shape from HuggingFace config. Uses Ray to parallelize across local GPUs.

**CLI flags:**

| Flag | Default | Purpose |
|---|---|---|
| `--model` | `mistralai/Mixtral-8x7B-Instruct-v0.1` | HF model ID |
| `--tp-size` / `-tp` | 2 | Tensor-parallel degree |
| `--enable-expert-parallel` / `-enable-ep` | off | Activate EP |
| `--dtype` | `auto` | `auto` \| `fp8_w8a8` \| `int8_w8a16` \| `int4_w4a16` |
| `--use-deep-gemm` | off | Use DeepGEMM instead of Triton |
| `--save-dir` | `./` | Output dir for JSON configs |
| `--tune` | off | Tuning phase (else just bench) |
| `--batch-size` | 1..4096 list | Override sweep |
| `--trust-remote-code` | off | Needed for some models |

**Output filename convention** (from `get_config_file_name()`):

```
E=<experts_per_rank>,N=<intermediate/2>,device_name=<GPU>[,dtype=<quant>][,block_shape=<shape>].json
```

Examples: `E=256,N=128,device_name=NVIDIA_B200.json`, `E=8,N=2048,device_name=NVIDIA_H200,dtype=fp8_w8a8.json`, `E=128,N=1024,device_name=AMD_Instinct_MI325X.json`.

- `E` = experts per rank. With EP: `global_E / TP_size`.
- `N` = intermediate size AFTER `silu_and_mul` (= `shard_intermediate_size // 2`).
- `device_name` — spaces replaced with `_`; auto-detected.

**Config contents:** JSON mapping batch size → kernel params:

```json
{
  "1":    {"BLOCK_SIZE_M": 16, "BLOCK_SIZE_N": 32, "BLOCK_SIZE_K": 64,  "GROUP_SIZE_M": 1, "num_warps": 4, "num_stages": 4},
  "8":    {"BLOCK_SIZE_M": 32, "BLOCK_SIZE_N": 64, "BLOCK_SIZE_K": 128, "GROUP_SIZE_M": 1, "num_warps": 8, "num_stages": 3},
  "4096": {"BLOCK_SIZE_M": 128,"BLOCK_SIZE_N": 256,"BLOCK_SIZE_K": 64,  "GROUP_SIZE_M": 8, "num_warps": 8, "num_stages": 3}
}
```

**Runtime lookup** (from `get_moe_configs()`):
1. `VLLM_TUNED_CONFIG_FOLDER` env var (user override)
2. `vllm/model_executor/layers/fused_moe/configs/` (shipped with package)
3. Fallback: generic default + warning → 20–40% throughput loss

**Canonical serve flow after tune:**

```bash
python benchmarks/kernels/benchmark_moe.py \
  --model deepseek-ai/DeepSeek-V3 \
  --tp-size 8 --enable-expert-parallel --dtype fp8_w8a8 \
  --tune --save-dir ./moe_configs

export VLLM_TUNED_CONFIG_FOLDER=./moe_configs

vllm serve deepseek-ai/DeepSeek-V3 \
  --tensor-parallel-size 8 --enable-expert-parallel \
  --enable-eplb --enable-dbo
```

Verify: no `default MoE config` warning in logs. On ≤ v0.33.0 add `--gpu-memory-utilization 0.85` to the serve line (all-to-all buffers are outside the estimate-based accounting); on v0.34.0 and later leave it unset.

**Which models need re-tune on new hardware:** DeepSeek-V2/V3/V3.2/R1, Qwen2-MoE / Qwen3-MoE (incl. Qwen3-235B-A22B, Qwen3-Coder-480B-A35B), Mixtral 8x7B/8x22B, Llama-4-Scout (17B-16E), Llama-4-Maverick (17B-128E), Kimi-K2, GLM-4.5/4.6 MoE, Granite-MoE. (Jamba and DBRX are removed in v0.35.0.) 

**Shipped coverage is per file, not per SKU.** At v0.35.0 files exist for Hopper (H100 / H200 / H20 / H800), A100 / A800, L4 / L20 / L40S, Blackwell (B200 / B300 / GB200 / GB10, RTX PRO 6000), RTX 4090, MI300X–MI355X, Radeon and Arc Pro B60 / B70 — each only for the `E` / `N` / `dtype` shapes that were tuned, and under one exact `device_name` string (`NVIDIA_B300_SXM6_AC`, `NVIDIA_H100_80GB_HBM3`; any name with an `H200` token maps to `NVIDIA_H200`; an optional `_down.json` suffix is a down-projection config whose miss logs nothing). None ship for GB300, GH200 or Jetson AGX Thor ([Jetson AGX Thor thread](https://forums.developer.nvidia.com/t/jetson-agx-thor-vllm-26-02-moe-performance-significantly-below-reference-missing-fused-moe-config/364663)); community-tuned files: [MissionSquad/vllm-moe-configs](https://github.com/MissionSquad/vllm-moe-configs). Check a deployment with `ls $(python -c 'import vllm,os;print(os.path.dirname(vllm.__file__))')/model_executor/layers/fused_moe/configs | grep 'device_name=<NAME>'`, or read the startup warning — it prints the exact file name it looked for.

**Env vars:** `VLLM_MOE_TUNE_CACHE_CLEAR_INTERVAL=50` (clear Triton JIT cache every N iters — OOM prevention on many-expert models).

**ROCm with Ray ≥ 2.59:** the script renames `HIP_VISIBLE_DEVICES` to `ROCR_VISIBLE_DEVICES` before `ray.init()`, and Ray aborts with `RuntimeError: Please use HIP_VISIBLE_DEVICES instead of ROCR_VISIBLE_DEVICES` ([#65919](https://github.com/vllm-project/vllm/issues/65919)): v0.34.0 still has the rename; the fix, [PR #65935](https://github.com/vllm-project/vllm/pull/65935) (merged 2026-11-20), ships in v0.35.0. Workaround on v0.34.0: delete that rename (the `is_rocm() and "HIP_VISIBLE_DEVICES" in os.environ` block in `main`) in a local copy and keep `HIP_VISIBLE_DEVICES` set; leaving it unset makes Ray count an integrated GPU too.

## DeepEP all-to-all

**What it is:** DeepSeek AI's all-to-all kernel library for MoE dispatch/combine. Two modes:

- **`deepep_high_throughput`** — batched GEMM with unpadded activations. For prefill, long ISL.
- **`deepep_low_latency`** — padded activations to preserve CUDA graphs. For decode.

Repo: [github.com/deepseek-ai/DeepEP](https://github.com/deepseek-ai/DeepEP). vLLM docs: [Expert Parallel Deployment](https://docs.vllm.ai/en/latest/serving/expert_parallel_deployment/).

**Select a backend:**

```bash
# --all2all-backend, NOT an env var. VLLM_ALL2ALL_BACKEND was deprecated in
# v0.15.0 and removed in #33535 (2026-02-03) — setting it does nothing.
--all2all-backend {auto|allgather_reducescatter|alltoall_batched|deepep_high_throughput|deepep_low_latency|deepep_v2|mori|moonep|nixl_ep|mooncake_ep|flashinfer_nvlink_two_sided|flashinfer_nvlink_one_sided|passthrough}
```

| Backend | Use when | Caveats |
|---|---|---|
| `auto` | **the default from v0.35.0**, resolved at config time. `flashinfer_nvlink_one_sided` when EP is on (no elastic EP) and either the host is GB200 / GB300 / VR200 (any DP size, may span nodes) or it is one x86 HGX B200 / B300 node launched by vLLM (`mp`, `uni` or `ray`), and the model is BF16/FP16, ModelOpt NVFP4 or 128×128 block FP8 without LoRA or a MoE-EP backend; `allgather_reducescatter` everywhere else | A v0.34.0 → v0.35.0 upgrade changes the backend on those Blackwell hosts: bisect an EP regression with `--all2all-backend allgather_reducescatter`. One-sided on a multi-host HGX layout fails at startup |
| `allgather_reducescatter` | the default through v0.34.0 and the `auto` fallback | |
| `alltoall_batched` | v0.35.0. `all_to_all_single` that sends each token only to the ranks owning its experts, in batched activation format | |
| `mooncake_ep` | v0.35.0. Mooncake EP low-latency kernels with elastic buffers | accepted by `--enable-dbo` |
| `passthrough` | set automatically when the MoE backend dispatches and combines itself (FlashInfer MoE-EP megakernels) | not a value to pick |
| `naive`, `pplx` | **removed** — still parse, but log a warning and fall back to `allgather_reducescatter` | pplx removed v0.17.0 (#33724), naive v0.19.0 (#36294). Delete them from recipes |
| `moonep` | v0.31.0+. Balanced EP with dynamic redundant experts over NVLink | |
| `mori` | ROCm. v0.34.0+: MoRI EPv2 where supported (single host, bf16, validated on gfx950/gfx1250), else EPv1 with the inter-node kernel picked from the token budget; `VLLM_MORI_EP_V2=1` forces EPv2, `0` selects EPv1 | `mori_high_throughput` / `mori_low_latency` are deprecated aliases |
| `deepep_high_throughput` | prefill, long ISL | needs compiled `deep_ep` package |
| `deepep_low_latency` | decode, CUDA-graph-compatible | same |
| `deepep_v2` | DeepEP v2 `ElasticBuffer` over NCCL GIN — one backend for prefill and decode | NCCL ≥ 2.30.4 at runtime; multi-node needs `ibstat` in the container — see the startup failure below |

**Known hang (v0.9.2 only):** `dp=2, tp=8, ep=16` with DeepEP hung during warm-up ([#21306](https://github.com/vllm-project/vllm/issues/21306)); the reporter cleared it by changing the container environment, root cause never found. The old `naive` workaround no longer exists.

**`--enable-dbo` on CUDA asserts at startup unless the resolved backend is `deepep_low_latency`, `deepep_high_throughput`, `nixl_ep` or (v0.35.0+) `mooncake_ep`** (ROCm also takes `allgather_reducescatter`). Neither the v0.34.0 default nor `auto` qualifies, so set `--all2all-backend` explicitly with DBO. `--dbo-schedule dispatch-combine-overlap` (the default with EP) overlaps a microbatch's all-to-all with the other's compute; `all-reduce-overlap` (v0.35.0+, the default for TP>1 on one DP rank without EP) overlaps TP all-reduces, skips the backend assert, and raises at startup if forced with EP or DP>1.

**v0.30.0: DeepEP v2 combine overlaps the shared-expert FFN by default** ([#52781](https://github.com/vllm-project/vllm/pull/52781)). `finalize_async` now issues the combine on DeepEP's comm stream and joins via a device-side event instead of blocking the caller — DeepSeek-R1-class models with a shared expert saw 5-9% lower decode ITL in the PR's own A/B. **The release note's claimed `VLLM_DEEPEP_V2_COMBINE_OVERLAP=0` opt-out does not exist in the merged code** (verified: `vllm/model_executor/layers/fused_moe/prepare_finalize/deepep_v2.py` at v0.30.0 has no such env var read). Overlap is unconditional except under DBO (`dbo_enabled()`), which forces the synchronous path — that is currently the only way to disable it.

**v0.32.0: DeepEP v2 auto-selects hybrid NVLink+RDMA mode by default** (`VLLM_DEEPEP_V2_ALLOW_HYBRID_MODE=1`, was `0`; #57991). Set `=0` for DeepEP direct mode (RDMA straight to every off-node rank, no NVLink relay) when a multi-node regression appears after the upgrade.

**Multi-node `deepep_v2` in hybrid mode fails at startup with `ZeroDivisionError` when DeepEP cannot read a link speed.** Hybrid mode is the default from v0.32.0 and opt-in (`VLLM_DEEPEP_V2_ALLOW_HYBRID_MODE=1`) on v0.27.0–v0.31.0; v0.33.0, v0.34.0 and v0.35.0 (DeepEP pin `a56d6156fe`) still fail. An EP group inside one NVLink domain is not affected. Upstream report [#62677](https://github.com/vllm-project/vllm/issues/62677): open, no maintainer reply, fix PRs [#63588](https://github.com/vllm-project/vllm/pull/63588) and [#62695](https://github.com/vllm-project/vllm/pull/62695) unmerged (2026-12-08).

| | |
|---|---|
| Symptom | after the checkpoint loads, each worker logs `Failed to get RDMA connection speed: [Errno 2] No such file or directory: 'ibstat'`, then `ZeroDivisionError: float division by zero` in `deep_ep/buffers/elastic.py` `get_theoretical_num_sms`; the server never becomes ready |
| Cause | the `vllm/vllm-openai` v0.32.0 and v0.33.0 images contain no `ibstat`, and the v0.34.0 and v0.35.0 Dockerfiles install no `infiniband-diags` (its EFA install is libfabric, aws-ofi-nccl and hwloc only); DeepEP turns any failed speed probe into 0 GB/s and divides by it |
| Check in the container before loading weights | `ibstat "${EP_NIC_NAME:-mlx5_0}" \| grep Rate:` and `nvidia-smi nvlink -s \| grep GB/s` must each print a line |
| Fix | `apt-get install -y --no-install-recommends infiniband-diags` in a derived image, or at container start before `vllm serve` (needs root and an apt mirror) |
| `ibstat` present, same traceback | DeepEP reads the CA named by `EP_NIC_NAME` (default `mlx5_0`); set it to a CA that `ibstat` lists with a `Rate:` line |
| Log says `Failed to get NVLink connection speed` | same division; `nvidia-smi nvlink -s` printed no `Link N: <x> GB/s` line in the container |
| Image cannot change | `VLLM_DEEPEP_V2_ALLOW_HYBRID_MODE=0` skips the division; the `Failed to get RDMA connection speed` line still prints and is harmless there. Transport changes — re-benchmark |

**NVSHMEM + IB tuning** (two Azure `Standard_ND96isr_H100_v5` VMs, 8 processes each, from [Microsoft blog](https://techcommunity.microsoft.com/blog/azurehighperformancecomputingblog/achieving-optimal-performance-for-deepseek-expert-parallelism-deepep-on-azure/4414699)):

```bash
export NVSHMEM_IB_ENABLE_IBGDA=1
export NVSHMEM_IBGDA_NIC_HANDLER=gpu
export NVSHMEM_QP_DEPTH=1024
export NVSHMEM_ENABLE_NIC_PE_MAPPING=1
export NVSHMEM_HCA_LIST=mlx5_ib0:1,mlx5_ib1:1,mlx5_ib2:1,mlx5_ib3:1,mlx5_ib4:1,mlx5_ib5:1,mlx5_ib6:1,mlx5_ib7:1
```

Bind 12 cores per process to the matching NUMA node of the HCA. DeepEP needs NICs with atomic operations: `lspci -s <bdf> -vvv | grep AtomicOpsCap` must show `32bit+ 64bit+ 128bitCAS+`. A NIC showing `-` (Azure's accelerated-networking Ethernet VF does) fails QP creation — keep it out of `NVSHMEM_HCA_LIST`.

Measured Azure: dispatch FP8 45.9 GB/s RDMA / 149.82 GB/s NVLink; combine 61.34 / 200.22 GB/s.

## EPLB (Expert Parallel Load Balancer)

Distributes hot experts as **redundant replicas** across ranks so traffic balances. PR [#18343](https://github.com/vllm-project/vllm/pull/18343).

```bash
vllm serve <model> --enable-expert-parallel \
  --enable-eplb \
  --eplb-config '{"window_size":1000,"step_interval":3000,"num_redundant_experts":32,"log_balancedness":true}'
```

Recommended **32 redundant experts at scale** — hot experts get replicated across multiple ranks. v0.34.0 and later: `num_redundant_experts` unset now defaults to the minimum valid value for the expert count and EP size (was 0), so set it explicitly when you want headroom; `eplb_config.communicator: "symm_mem"` pushes expert rows over CUDA symmetric memory and needs every EP rank in one NVLink domain. Async EPLB (the default) also accepts `"enable_migration_batching": true` (v0.32.0+, off by default): each rank migrates with at most one peer per step — less network contention, more sequential steps.

## Published Wide-EP numbers

| Setup | Model | Throughput | Source |
|---|---|---|---|
| 96× H100 (12 nodes, PD-disagg) | DeepSeek-V3 prefill | 57,674 tok/s/node @ 1K ISL (EP32) | [LMSYS 2025-05-05](https://www.lmsys.org/blog/2025-05-05-large-scale-ep/) |
| same | decode | 22,282 tok/s/node @ 2K ctx (EP72) | same |
| H200 + CX-7 IB (Coreweave) | DeepSeek-R1 | 2.2k tok/s/GPU (vs ~1.5k baseline) | [vllm.ai/blog/large-scale-serving](https://vllm.ai/blog/large-scale-serving) |
| 8× GB200 decode + 4×(2× GB200) prefill | DeepSeek-R1 | 26.2K TPGS prefill, 10.1K TPGS decode (3-5× H200) | [vllm.ai/blog/dsr1-gb200-part1](https://vllm.ai/blog/dsr1-gb200-part1) |

Non-Wide-EP reference point: MLPerf v5.1 Blackwell Ultra, 5,842 tok/s/GPU offline / 2,907 server ([NVIDIA blog](https://developer.nvidia.com/blog/nvidia-blackwell-ultra-sets-new-inference-records-in-mlperf-debut/)).

GB200 numbers used NVFP4 dispatch (4× less comm volume vs FP16), weight-offload v2 over NVLink-C2C, and the then-current chunk knobs `VLLM_ENABLE_MOE_DP_CHUNK`, `VLLM_MOE_DP_CHUNK_SIZE`, `VLLM_FUSED_MOE_CHUNK_SIZE`. **MoE DP chunking was removed in the v0.20.0 MoE refactor — verified directly on 2026-07-21, no longer inferred from release notes.** [PR #39107](https://github.com/vllm-project/vllm/pull/39107) "[MoE Refactor] Remove MoE DP chunking" is **MERGED 2026-04-14**. Its stated purpose: *"Remove DP chunking MoE runner. Use `max_num_batched_tokens` as default for `max_num_tokens` in `FusedMoEConfig`."*

Grepping `vllm/envs.py` at tag **v0.25.1** returns **zero** occurrences of `VLLM_ENABLE_MOE_DP_CHUNK`, `VLLM_MOE_DP_CHUNK_SIZE`, **and** `VLLM_FUSED_MOE_CHUNK_SIZE` — all three are gone, not just the first two. Setting any of them today is a silent no-op.

**The replacement knob is `max_num_batched_tokens`**, which now feeds `max_num_tokens` in `FusedMoEConfig`. Tune that instead of reaching for the retired chunk-size vars. These env vars remain historically accurate for the GB200 Part-I numbers above and should be read as period detail.

## Parallelism decision matrix

### Activation density — the first question for MoE

Activation density = `(experts_per_token / total_routed_experts) × 100%`.

| Model | Density | EP verdict |
|---|---|---|
| Llama-4-Maverick | 0.78% (1/128) | **EP hurts 7-12%** — use TP only |
| Llama-4-Scout | 6.25% (1/16) | EP neutral |
| DeepSeek-R1 / V3 | 3.13% (8/256) | EP wins |
| Qwen3-235B-A22B | 6.25% (8/128) | EP wins big |
| Mixtral 8x22B | 25% (2/8) | EP wins |

Rule: enable `--enable-expert-parallel` only when density > 2%.

### Concurrency crossover (AMD 8× MI300X benchmarks, [MoE playbook](https://rocm.blogs.amd.com/software-tools-optimization/vllm-moe-guide/README.html))

| Concurrency | Winner |
|---|---|
| ≤128 | TP (40-86% higher throughput, lower TTFT) |
| 256-512 | Mixed — benchmark both |
| ≥512 | DP (16-47% higher throughput) |

Example: DeepSeek-R1 at concurrency 1024 → DP=8+EP = 7,114 tok/s vs TP=8+EP = 4,838 tok/s (+47%).

### MLA / MQA rule

Models with **single KV head** (DeepSeek-V2/V3/V3.2/R1, Kimi-K2) can't shard KV cache by head dimension. TP duplicates full KV per rank → 84.5 GB/GPU at TP=8. **Rule: DP-attention + EP-MoE**. Partitions KV to ~0.125 GB/GPU/request.

### DeepSeek-V3.2 FlashMLA-Sparse warning

**Avoid TP=8 on H100/H200/B200/B300.** Only 16 heads per rank, padded to 64 → overhead. **Recipe: DP/EP mode with TP=2 on Hopper (64 heads per rank), TP=1 on Blackwell** — `vllm serve deepseek-ai/DeepSeek-V3.2 -dp 8 --enable-expert-parallel` is the TP=1 form ([DeepSeek-V3.2 recipe](https://docs.vllm.ai/projects/recipes/en/latest/DeepSeek/DeepSeek-V3_2.html), [vllm.ai/blog/deepseek-v3-2](https://vllm.ai/blog/deepseek-v3-2)).

v0.34.0 and later shard sparse-MLA (DSA) prefill by token across TP ranks by default (`--attention-config.sparse_mla_shard_q`, steps with ≥ 1024 prefill tokens; FlashInfer sparse MLA, or FlashMLA sparse with an FP8 DeepSeek KV cache; not with DCP, PCP or HiSparse): GLM-5.3 NVFP4 TP4 on GB200 TTFT 1.24× at 32K and 1.40× at 128K ([#63956](https://github.com/vllm-project/vllm/pull/63956)). That is prefill only; re-benchmark TTFT at TP > 1 before attributing it to head padding.

The padding is a FlashMLA-Sparse property, not a TP property. On Blackwell with a BF16 KV cache and ≤ 16 heads per rank, auto-selection ranks other sparse backends first: FlashInfer sparse on ≤ v0.32.0, FA4 sparse (`FLASH_ATTN_MLA_SPARSE_FA4`) then FlashInfer on v0.33.0 and v0.34.0 (#55866). An FP8 KV cache ranks FlashInfer sparse first at any head count. Read the selected attention backend in the startup log before attributing a TP=8 slowdown to padding, and re-benchmark TP=8 on Blackwell after moving to v0.33.0 or later.

### Supported combinations

| Combination | Supported | Notes |
|---|---|---|
| TP + PP | Yes | Intra-node TP, cross-node PP |
| TP + EP | Yes | EP requires `TP_SIZE × DP_SIZE > 1` |
| TP + DP | Yes | Replicate + distribute |
| EP + DP | Yes | DP-attn + EP-MoE common pattern |
| TP + PP + EP | Yes | DeepSeek / Qwen3 multi-stage |
| TP + EP + DP | Yes | Full 3D parallelism |
| EP + TP>1 + `--prefill-context-parallel-size` > 1 on the NVIDIA DeepSeek-V3.2 decoder (`nvidia/GLM-5.3-NVFP4`) | **No — silently wrong output** | v0.31.0–v0.35.0: the MoE output is all-reduced twice and enters the residual stream scaled by TP size — word salad at TP=4, degraded at TP=2, no error or warning. Run PCP=1 or TP=1 until [#62947](https://github.com/vllm-project/vllm/pull/62947) is in a release ([#62945](https://github.com/vllm-project/vllm/issues/62945)). |

### PP rules

- Intra-node NVLink: prefer TP.
- Cross-node / PCIe-only: PP beats TP.
- Multi-node convention: `tensor_parallel_size = GPUs_per_node`, `pipeline_parallel_size = nodes`.
- L40S / no NVLink: PP over TP even within a single node.
- v0.35.0+: stage-to-stage tensors move with copy engines (no SMs) when every rank can — one NVLink domain with an IMEX channel on CUDA; otherwise NCCL, and ROCm keeps NCCL. `VLLM_PP_TRANSPORT=copy_engine` fails startup where unsupported; `=nccl` restores the old path for a bisect.
- v0.35.0+: prefill chunks are sized at uncached backlog / `pp_size`, floored at `--pp-microbatch-min-tokens` (4096; 0 disables), so a PP stage is not starved by one long chunk.

## Model-specific recipes

| Model | Recipe | Source |
|---|---|---|
| Llama-4-Scout | 8× H100: TP=8, up to 1M ctx. 8× H200: up to 3.6M ctx. `VLLM_DISABLE_COMPILE_CACHE=1`, `--override-generation-config='{"attn_temperature_tuning": true}'` | [vLLM Llama-4 blog](https://blog.vllm.ai/2025/04/05/llama4.html) |
| Llama-4-Maverick | 8× H100: ~430K ctx, EP=0. 8× H200: 1M ctx, EP=0 | same |
| DeepSeek-V3 (FP8, 128K) | TP=8 + EP, 96 GPUs for Wide-EP | LMSYS |
| DeepSeek-V3.2 | DP + EP; TP=2 on Hopper, TP=1 on Blackwell — see warning | [recipe](https://docs.vllm.ai/projects/recipes/en/latest/DeepSeek/DeepSeek-V3_2.html) |
| Qwen3-Coder-480B-A35B-FP8 | `--max-model-len 131072 --enable-expert-parallel --data-parallel-size 8` | [recipe](https://docs.vllm.ai/projects/recipes/en/latest/Qwen/Qwen3-Coder-480B-A35B.html) |
| Kimi-K2 FP8 128K | Smallest = 16 GPUs (2× 8× H800). TP=16 OR DP+EP=16 OR TP=8+PP=2 | [recipe](https://docs.vllm.ai/projects/recipes/en/latest/moonshotai/Kimi-K2.html) |
| Mixtral-8x7B | TP=2, EP=1 (or TP=1, DP=8) | standard |

## Common MoE-specific mistakes (beyond SKILL.md's top 10)

- **`EP = E / TP` must be integer.** For 256 experts, TP=8 → EP=32 (each rank holds 1 expert) or TP=4, EP=64. Fractional → error at init.
- **EP > E** — cannot split 128 experts across 256 ranks; violates expert placement.
- **Skipping `--enable-eplb` at ≥16 GPUs** — hot-expert imbalance caps throughput; recommend 32 redundant experts at scale.

For general top-10 pitfalls (benchmark_moe.py skip, gpu_memory_utilization cap, Llama-4-Maverick EP, DeepSeek-V3.2 TP=8, DeepGEMM M<128 regression), see SKILL.md.
