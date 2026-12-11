# Troubleshooting — symptom → issue → fix

Organised by symptom. Look up the symptom, read the issue, apply the workaround. Many of these are *open* — treat memory as possibly stale; verify on [the issue tracker](https://github.com/vllm-project/vllm/issues).

## Table of Contents

- [Garbage / repetitive output](#garbage--repetitive-output)
- [Load / init failures](#load--init-failures)
- [OOM / memory](#oom--memory)
- [CUDA errors](#cuda-errors)
- [Kernel / backend not dispatched](#kernel--backend-not-dispatched)
- [Performance regression](#performance-regression)
- [Quant config / checkpoint semantics](#quant-config--checkpoint-semantics)
- [Concurrent / multi-request](#concurrent--multi-request)
- [Decision pattern for common "my quantized model X is broken" cases](#decision-pattern-for-common-my-quantized-model-x-is-broken-cases)
- [Useful diagnostics](#useful-diagnostics)

---

## Garbage / repetitive output

| Symptom | Model / scenario | Issue | Fix |
|---|---|---|---|
| Repetitive garbage after FP8-block load | Gemma 4 31B | [#39407](https://github.com/vllm-project/vllm/issues/39407) | Use non-block FP8 or static per-tensor |
| FP8 dynamic → gibberish | Gemma 4 (any size) | [#39049](https://github.com/vllm-project/vllm/issues/39049) | Avoid FP8 on Gemma 4, use FP16/BF16 |
| NVFP4 Qwen3-Next → garbage | Any hybrid-attention model | [#40252](https://github.com/vllm-project/vllm/issues/40252) | Audit `quantization_config.ignore` — add all `linear_attn`, `fla`, `mamba` entries |
| FP8 KV MLA multi-turn corruption | DeepSeek V3/V3.2, GLM-4.5/4.6/4.7, Kimi K2 | [#38652](https://github.com/vllm-project/vllm/issues/38652) | **FIXED** — closed 2026-05-15, *"Fixed by #37054"*, the same PR as the row below. Upgrade rather than avoid |
| NVFP4 Marlin NaN/Inf with fp16 | — | Fixed [PR #33972](https://github.com/vllm-project/vllm/pull/33972) | v0.19+ |
| NVFP4 NaN on desktop Blackwell (SM12x) | RTX 5090, RTX 6000 Pro | Fixed [PR #37725](https://github.com/vllm-project/vllm/pull/37725) | v0.19+ |
| BF16 NVFP4 Marlin garbled on non-FP4 GPU | H100, older | [#34694](https://github.com/vllm-project/vllm/issues/34694) | Partial fix [PR #34577](https://github.com/vllm-project/vllm/pull/34577) v0.19.0; latent cases remain |
| Wrong output with float16 activations (`--dtype float16` or an fp16 checkpoint), correct with `bfloat16` | NVFP4 linear or MoE on Marlin — the `auto` pick on SM75 – SM89, and on SM90 with Humming disabled — when the checkpoint's E4M3 block scales are not normalized toward 448. v0.32.0 – v0.35.0, unfixed on `main` | [#66109](https://github.com/vllm-project/vllm/issues/66109) — open, fix [PR #66110](https://github.com/vllm-project/vllm/pull/66110) unmerged; upstream report without maintainer confirmation on 2026-11-09 | Marlin zeroes every block scale below 2^-6 and skips its power-of-two rescale for float16. Serve with `--dtype bfloat16` (SM80+). Detect: startup logs `Using MarlinNvFp4LinearKernel for NVFP4 GEMM`, model dtype is float16, and a `weight_scale` tensor's largest value is well below 448 — every block under 2^-6 in it is dropped |
| FP8 MLA KV gibberish from scale inconsistency | DeepSeek V3/V3.2, GLM-4.5/4.6/4.7, Kimi K2 | Fixed [PR #37054](https://github.com/vllm-project/vllm/pull/37054) (merged 2026-03-18) | v0.19 — **this is the same defect as the #38652 row above** |
| Empty output FP8 + TP=2 Qwen3-8B | Qwen3-8B | [#36583](https://github.com/vllm-project/vllm/issues/36583) | Closed by the inactivity bot, no fix (2026-07-09) |
| GPTQ exclamation-point-only output | Qwen3.5 397B on ROCm | [#37996](https://github.com/vllm-project/vllm/issues/37996) | Not reproduced on v0.25.1 (gfx942; AWQ and GPTQ-Int4 builds serve normally) — upgrade |
| Marlin wrong first Harmony token | GPT-OSS-120B SM121 | [#37030](https://github.com/vllm-project/vllm/issues/37030) | Open; SM121 not production |
| Repetition loops and long-context degradation; MTP acceptance near 0 % | MLA model on ROCm with `VLLM_ROCM_USE_AITER=1`, ≤ v0.32.x — `kv_b_proj` is re-quantized online by default whatever precision the checkpoint asked for | Fixed [PR #53123](https://github.com/vllm-project/vllm/pull/53123) (both defaults flipped off) | Upgrade to v0.33.0, or set `VLLM_ROCM_USE_AITER_FP8BMM=0 VLLM_ROCM_USE_AITER_FP4BMM=0` |
| Non-deterministic degenerate output | Dynamic FP8 + LoRA-merged on B200 | [#39662](https://github.com/vllm-project/vllm/issues/39662) | Pin static FP8, or unmerge LoRA |
| Wrong / degraded output only with `--enable-expert-parallel` | NVFP4 or MXFP4 MoE on the CUTLASS MoE backend, ≤ v0.31.x | Fixed [PR #59042](https://github.com/vllm-project/vllm/pull/59042) (CUTLASS FP4 MoE ignored the EP `expert_map`) | Upgrade to v0.32.0; on older releases pin a non-CUTLASS `--moe-backend` or drop EP |
| Fluent but semantically wrong output, deterministic under greedy decoding; clean with `--enforce-eager` | NVFP4 MoE on the default `flashinfer_trtllm` MoE backend (SM100) when the backend pads the hidden size — Nemotron-3-Nano-30B-A3B-NVFP4 (hidden 2688), v0.26.0 – v0.32.x | [#52308](https://github.com/vllm-project/vllm/issues/52308), fixed [PR #61749](https://github.com/vllm-project/vllm/pull/61749) | Upgrade to v0.33.0; below it `--moe-backend flashinfer_cutlass` or `--enforce-eager` |
| Near-zero accuracy at one TP, normal at a smaller TP; loads with no warning | compressed-tensors NVFP4 (W4A4 or W4A16) or MXFP4, dense or MoE, at a TP where a row-parallel input width (`down_proj`, `o_proj`, expert `down_proj`) ÷ TP is not a multiple of 16 (NVFP4) / 32 (MXFP4) — Gemma-4-26B-A4B NVFP4 (widths 2112, 704) at TP=8. v0.32.0 – v0.35.0, unfixed on `main` | [#66211](https://github.com/vllm-project/vllm/issues/66211) — open, fix [PR #66213](https://github.com/vllm-project/vllm/pull/66213) unmerged; upstream report without maintainer confirmation on 2026-11-09 | Pick a TP that leaves whole groups per rank (TP=2 or 4 for that checkpoint). Detect before serving: `width / TP % group_size != 0` for any of those layers |

## Load / init failures

| Symptom | Model / scenario | Issue | Fix |
|---|---|---|---|
| `AttributeError: cannot deserialize quantization_config` | — | — | Upgrade: `vllm>=0.5.5`, `compressed-tensors>=0.5.0` |
| `ValueError: The fp8 quantization method no longer supports online quantization` (message quotes `fp8` in backticks) | `Fp8Config` built with `is_checkpoint_fp8_serialized=False`, v0.31.0+ | [PR #53585](https://github.com/vllm-project/vllm/pull/53585) | Use `--quantization fp8_per_tensor` (or another online shorthand) for a BF16 checkpoint |
| Unknown quantization method: mxfp4 | — | Closed [#22276](https://github.com/vllm-project/vllm/issues/22276) | Upgrade vLLM; mxfp4 needs v0.14+ |
| NVFP4 weight missing `_double_scale` key | ModelOpt export on DGX Spark | [#38980](https://github.com/vllm-project/vllm/issues/38980) | Regenerate with ModelOpt ≥ current release |
| Uninitialised `PerTensorScaleParameter` → NaN | Fused-QKV NVFP4, below v0.20.0 | [#39764](https://github.com/vllm-project/vllm/issues/39764) | Upgrade to v0.20.0+ ([PR #39765](https://github.com/vllm-project/vllm/pull/39765)); below it use split-QKV checkpoints |
| `quant_algo MIXED_PRECISION` rejected | NGC vLLM 26.02 + Nemotron-3 NVFP4 | [#37854](https://github.com/vllm-project/vllm/issues/37854) | Use plain NVFP4 config; allow-list gap |
| PTX toolchain error | Kimi-K2.5 compressed-tensors MoE on H200 | [#38619](https://github.com/vllm-project/vllm/issues/38619) | Driver ≥ 575 or rebuild Marlin |
| Gemma 4 MoE NVFP4 `expert_params_mapping` | Gemma 4 | [#38912](https://github.com/vllm-project/vllm/issues/38912) | Closed by the inactivity bot, no fix (2026-08-06) |
| Can't start Qwen3.5-397B NVFP4 on 2×/4× B200 | SM100 | [#38550](https://github.com/vllm-project/vllm/issues/38550) | Use 8× B200 |
| "Waiting for core engine" hang | Mistral Large 3 NVFP4 on 8× B300 | [#34133](https://github.com/vllm-project/vllm/issues/34133) | Closed by the inactivity bot, no fix (2026-07-02) |
| Qwen3.5 AWQ crash with Triton OOM | RTX 5090 | [#36450](https://github.com/vllm-project/vllm/issues/36450) | Workaround: TP=1, manual Triton cache clear |
| Qwen3-14b-AWQ PTX toolchain error v0.16.0 | — | [#36235](https://github.com/vllm-project/vllm/issues/36235) | Upgrade driver |
| MemoryError loading AWQ/GPTQ v0.11.1+ | — | [#29762](https://github.com/vllm-project/vllm/issues/29762) | `parse_safetensors_file_metadata` regression |
| ModelOpt Llama-4 load > 5 min | — | [#31624](https://github.com/vllm-project/vllm/issues/31624) | Fixed by [PR #65987](https://github.com/vllm-project/vllm/pull/65987) (fused MoE expert weights made contiguous before the GPU copy): first in v0.34.1rc0 and in v0.35.0, not in v0.34.0. Below it, expect a multi-minute load |
| Startup `TypeError: Input tensor data type is not supported for NCCL process group: Float8_e8m0fnu`, or `EPLB communicator 'pynccl' requested but expert weights contain unsupported dtypes` | MXFP4 / MXFP8 experts with EPLB enabled, ≤ v0.32.x | Fixed [PR #61786](https://github.com/vllm-project/vllm/pull/61786) | Upgrade to v0.33.0, or run without EPLB |

## OOM / memory

| Symptom | Model / scenario | Issue | Fix |
|---|---|---|---|
| GPU OOM processing AWQ Marlin with UVA offload | — | [#21864](https://github.com/vllm-project/vllm/issues/21864) | Disable UVA or load less aggressively |
| Gemma-4-31B-IT-NVFP4 OOM RTX 5090 | — | [#40291](https://github.com/vllm-project/vllm/issues/40291) | Not a vLLM bug: the published checkpoint is 32.7 GB on disk (BF16 and FP8 tensors beside the FP4 ones). Size a checkpoint from its files, not its name |
| Qwen3.5 INT4 memory > FP8 (unexpected) | — | [#37080](https://github.com/vllm-project/vllm/issues/37080) | Closed by the inactivity bot, no fix (2026-07-13) |
| Gemma 4 31B INT4 on 2×24 GB: log reports a 25K-token KV cache at 131K ctx | — | [#39133](https://github.com/vllm-project/vllm/issues/39133) | The figure was a logging artifact, since corrected. On SM86 `fp8_e4m3` KV is a hardware limit (needs SM89+) — use `fp8_e5m2`, accepted for INT4 checkpoints from v0.24.0 ([PR #45040](https://github.com/vllm-project/vllm/pull/45040)) |
| Online FP8 drops bias → memory surprises | below v0.21.0 only | [#39663](https://github.com/vllm-project/vllm/issues/39663) | Fixed in v0.21.0 (PR #41424); below that, use a pre-quantized checkpoint |
| Online FP8 + MoE + TP/EP: single-GPU OOM | Qwen3-Next | [#34129](https://github.com/vllm-project/vllm/issues/34129) | Use pre-quantized checkpoint |

## CUDA errors

| Symptom | Model / scenario | Issue | Fix |
|---|---|---|---|
| CUDA illegal memory access awq_marlin | — | [#32834](https://github.com/vllm-project/vllm/issues/32834) | Closed by the inactivity bot, no fix (2026-06-05); try `--enforce-eager` |
| CUDA graph replay triggers Xid 13 | Qwen3-32B-AWQ TP=2 | [#40121](https://github.com/vllm-project/vllm/issues/40121) | `--enforce-eager` |
| CUDA illegal instruction during NVFP4 decode | aarch64 GB10 DGX Spark | [#35519](https://github.com/vllm-project/vllm/issues/35519), [#39761](https://github.com/vllm-project/vllm/issues/39761) | Tracked [#37141](https://github.com/vllm-project/vllm/issues/37141) |
| CUDA illegal memory access GPTQ Marlin | — | [#36811](https://github.com/vllm-project/vllm/issues/36811) | Closed by the inactivity bot, no fix (2026-08-01) |
| CUDA illegal memory access at the first MTP verify step | b12x attention on SM120, v0.33.0 – v0.35.0 (not v0.32.0) | [#65139](https://github.com/vllm-project/vllm/issues/65139) | Open; fix [PR #66277](https://github.com/vllm-project/vllm/pull/66277) not merged. Stay on v0.32.0 for b12x with MTP |
| Hang mid-inference FP8 | Qwen3.5-35B-A3B-FP8 | [#36736](https://github.com/vllm-project/vllm/issues/36736) | Closed by the inactivity bot, no fix (2026-07-12) |
| FlashInfer FP8 ScaledMM segfault SM100 | — | [#39814](https://github.com/vllm-project/vllm/issues/39814) | Pin to CUTLASS backend |

## Kernel / backend not dispatched

| Symptom | Model / scenario | Issue | Fix |
|---|---|---|---|
| `No NvFp4 MoE backend supports the deployment configuration` | RTX 5090 (SM120) | [#35065](https://github.com/vllm-project/vllm/issues/35065) | SM120 gap [#31085](https://github.com/vllm-project/vllm/issues/31085); partial [PR #33417](https://github.com/vllm-project/vllm/pull/33417). Not production. |
| MXFP4 Marlin MoE fails K=N=2880 | GPT-OSS-20B | [#38022](https://github.com/vllm-project/vllm/issues/38022) | Closed by the inactivity bot, no fix (2026-07-23); K=N=2880 is not aligned for the Marlin thread config |
| GPT-OSS-120b SM120 → kernel not dispatched | RTX Pro 6000 | [#34817](https://github.com/vllm-project/vllm/issues/34817) | SM120 gap |
| GLM-5 MXFP4 sparse MLA decode crash MI355x | — | [#38924](https://github.com/vllm-project/vllm/issues/38924) | Closed by the inactivity bot, no fix (2026-08-02) |
| Triton MXFP4 MoE device capability `<(11,0)` breaks RDNA3.5 | — | [#40301](https://github.com/vllm-project/vllm/issues/40301) | Closed `COMPLETED` 2026-06-08; linked PR [#37826](https://github.com/vllm-project/vllm/pull/37826) (merged 2026-05-15) widens the Triton MoE capability range to gfx12 |
| Misleading FP8 error about CUDA version (below v0.22.0) | torchao FP8 on an unsupported GPU | [#36805](https://github.com/vllm-project/vllm/issues/36805) | Message corrected in v0.22.0 ([PR #36854](https://github.com/vllm-project/vllm/pull/36854)); on older releases read it as an SM-capability failure |
| Gemma 4 MoE 26B-A4B MXFP4 crash | — | [#39000](https://github.com/vllm-project/vllm/issues/39000) | Closed by the inactivity bot 2026-12-09, no fix merged |
| `CompressedTensorsWNA16MarlinMoEMethod` crash actorder=null AWQ MoE | — | [#35303](https://github.com/vllm-project/vllm/issues/35303) | Closed by the inactivity bot, no fix (2026-06-27) |
| `CutlassW4A8LinearKernel` dim alignment DeepSeek-V3.1 W4AF8 (K=7168, N=2112) | — | [#33783](https://github.com/vllm-project/vllm/issues/33783) | Dims must be %128==0 |
| FP8 + FlashInfer on Llama-4 B200 | — | [#32488](https://github.com/vllm-project/vllm/issues/32488), [#32862](https://github.com/vllm-project/vllm/issues/32862) | #32862 closed 2026-04-23 (a torch 2.9 bug, fixed in a newer torch); #32488 closed unfixed 2026-05-20, FlashInfer-side change landed, PR [#40957](https://github.com/vllm-project/vllm/pull/40957) still open |

## Performance regression

| Symptom | Issue | Fix |
|---|---|---|
| FP8 speed regression 0.16.0rc2 | [#34377](https://github.com/vllm-project/vllm/issues/34377) | Upgrade |
| W4Afp8 slower than FP8-W8A8 | [#34212](https://github.com/vllm-project/vllm/issues/34212) | Closed by the inactivity bot, no fix (2026-07-02); the format does not pay off |
| AWQ-Marlin long-input perf (closed 2026-03-04) | [#27956](https://github.com/vllm-project/vllm/issues/27956) | Upgrade |
| FP8 MoE backend regression Nemotron-3 v0.15.0/0.15.1 | [#34356](https://github.com/vllm-project/vllm/issues/34356) | Upgrade to v0.16+ |

## Quant config / checkpoint semantics

| Symptom | Issue | Fix |
|---|---|---|
| Online FP8 drops bias weights (below v0.21.0) | [#39663](https://github.com/vllm-project/vllm/issues/39663) | Upgrade to v0.21.0+ (PR #41424), or use a pre-quantized checkpoint |
| Online FP8 doesn't split MoE across TP/EP | [#34129](https://github.com/vllm-project/vllm/issues/34129) | Use pre-quantized checkpoint |
| fp8_e5m2 KV gate fires on any quantized load (below v0.24.0) | [#39137](https://github.com/vllm-project/vllm/issues/39137) | Upgrade to v0.24.0+ ([PR #45040](https://github.com/vllm-project/vllm/pull/45040)) |
| MLA casts activations to int32 with Marlin FP8 sm<89 | [#38658](https://github.com/vllm-project/vllm/issues/38658) | Upgrade or switch kernel |
| Run:ai streamer drops every weight after an empty safetensors shard → FP8 checkpoint loads broken | [#38991](https://github.com/vllm-project/vllm/issues/38991) | Install `runai-model-streamer` ≥ 0.16.1 in the image (v0.33.0 and earlier require only ≥ 0.15.7; the `runai` extra and OpenAI image of v0.34.0 and v0.35.0 require ≥ 0.17.1), or use the regular safetensors loader |
| MTP speculative decoding with NVFP4 weight shape mismatch (Qwen3-Next, below v0.25.0) | [#35031](https://github.com/vllm-project/vllm/issues/35031) | Upgrade to v0.25.0+ — [PR #46316](https://github.com/vllm-project/vllm/pull/46316) keeps `mtp.fc` unquantized |

## Concurrent / multi-request

| Symptom | Issue | Fix |
|---|---|---|
| Qwen3.5-122B-A10B-FP8 EngineCore crash on concurrent image requests | [#37602](https://github.com/vllm-project/vllm/issues/37602) | Closed `COMPLETED` 2026-07-23; a commenter traced a TP=2 hang on aarch64 to NCCL 2.28.x-2.29.2 (fixed in 2.29.7 or later), not vLLM |

## Decision pattern for common "my quantized model X is broken" cases

1. **First** — check vLLM version. Most production bugs fix within 2-3 minor releases. If < v0.19, upgrade.
2. **Second** — is the checkpoint from ModelOpt or llm-compressor? If ModelOpt NVFP4, cross-check `quantization_config.ignore` covers all non-linear layers and `_double_scale` keys are present.
3. **Third** — is it MLA + FP8 KV? [#38652](https://github.com/vllm-project/vllm/issues/38652) is **resolved** (PR #37054, v0.19), so on a current release this is no longer the likely cause. If you see it on ≥v0.19, treat it as a new bug and check the attention backend and checkpoint scales rather than assuming the known issue — start with the unfixed items at the end of `kv-cache.md` §Known landmines.
4. **Fourth** — is it Gemma 4? If yes, avoid FP8 entirely.
5. **Fifth** — is the GPU SM120/SM121? If yes, expect kernel gaps; try `fp8` only.
6. **Sixth** — if on B300/GB300 and v0.18 or older, upgrade to v0.19+ immediately.
7. **Seventh** — if online-quantized, check bias / MoE gotchas. Switch to pre-quantized.
8. **Eighth** — `--enforce-eager` isolates CUDA-graph bugs from dispatch bugs.

## Useful diagnostics

```bash
# Check effective kernel dispatch
VLLM_LOGGING_LEVEL=DEBUG vllm serve ... 2>&1 | grep -E "(kernel|dispatch|capability)"

# Pin a kernel family to A/B a dispatch change (values: kernels.md)
--moe-backend <value> --linear-backend <value>
--moe-backend flashinfer_trtllm --quantization-config.moe.activation mxfp8  # GPT-OSS on Blackwell, MXFP8 activations (v0.24.0+; the old env var is gone)

# Disable CUDA graphs to isolate
--enforce-eager

# Examine config.json quantization_config
python -c 'import json; print(json.dumps(json.load(open("config.json"))["quantization_config"], indent=2))'
```
