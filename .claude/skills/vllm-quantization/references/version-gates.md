# Version gates — v0.14 → v0.35

Quantization churns fast enough that cached operator knowledge goes stale
within a release cycle. This table is the ground-truth for "what does vLLM
version N support".

Check actual version: `vllm --version`. Release notes: [github.com/vllm-project/vllm/releases](https://github.com/vllm-project/vllm/releases).

## Table of Contents

- [v0.35.0 — 2026-12-08 (current)](#v0350--2026-12-08-current)
- [v0.34.0 — 2026-11-16](#v0340--2026-11-16)
- [v0.33.0 — 2026-11-02](#v0330--2026-11-02)
- [v0.32.0 — 2026-10-18](#v0320--2026-10-18)
- [v0.31.0 — 2026-10-05](#v0310--2026-10-05)
- [v0.28.0 – v0.30.0](#v0280--v0300)
- [v0.27.1 — 2026-08-11](#v0271--2026-08-11)
- [v0.27.0 — 2026-08-10](#v0270--2026-08-10)
- [v0.26.0 — 2026-07-27](#v0260--2026-07-27)
- [v0.22–v0.25 — 2026-05-28 → 2026-07-14](#v022v025--2026-05-28--2026-07-14)
- [v0.21.0 — 2026-05-15](#v0210--2026-05-15)
- [v0.20.x — 2026-04-27 → 2026-05-10](#v020x--2026-04-27--2026-05-10)
- [v0.19.1 — 2026-04-18 (patch)](#v0191--2026-04-18-patch)
- [v0.19.0 — 2026-04-03](#v0190--2026-04-03)
- [v0.18.1 — 2026-03-31 (patch)](#v0181--2026-03-31-patch)
- [v0.18.0 — 2026-03-20](#v0180--2026-03-20)
- [v0.17.0 — 2026-03-07](#v0170--2026-03-07)
- [v0.16.0 — 2026-02-25 (branch cut 2026-02-08)](#v0160--2026-02-25-branch-cut-2026-02-08)
- [v0.15.1 — 2026-02-04 (patch)](#v0151--2026-02-04-patch)
- [v0.15.0 — 2026-01-29](#v0150--2026-01-29)
- [v0.14.1 — 2026-01-24](#v0141--2026-01-24)
- [v0.14.0](#v0140)
- [Cross-release upgrade advice](#cross-release-upgrade-advice)
- [Deprecation watch](#deprecation-watch)

---

## v0.35.0 — 2026-12-08 (current)

**Breaking / defaults:**
- [PR #68457](https://github.com/vllm-project/vllm/pull/68457) — all images move to Python 3.14 (ROCm wheels are 3.14 only); [PR #55387](https://github.com/vllm-project/vllm/pull/55387) — default CUDA 13.2.1. A custom site-packages tree or plugin built for Python 3.12 does not load.
- Pins: `compressed-tensors` 0.20.1 (was 0.17.0, [#61666](https://github.com/vllm-project/vllm/pull/61666)), `humming-kernels` 0.1.20 (was 0.1.19, [#68007](https://github.com/vllm-project/vllm/pull/68007)), FlashInfer 0.7.6.post1 (was 0.7.3), `nvidia-cudnn-frontend` ≥ 1.33.0, xgrammar 0.2.9, `transformers` ≥ 5.16.1 < 5.26.0; PyTorch 2.14.0 unchanged. `lm-format-enforcer` backend removed ([#69564](https://github.com/vllm-project/vllm/pull/69564)).
- [PR #69066](https://github.com/vllm-project/vllm/pull/69066) — `torchao` quantization backend deprecated, removal in v0.37.0.
- `--quantization` values 35 (was 32: +`modelopt_int8`, `inkling2`, `nvfp4_weight_only`), `CacheDType` 23 (+`mxfp4_mla`), `LinearBackend` 21, `MoEBackend` 26 (+`aiter_triton_mxfp8_mxfp8`, `rdna3_int4_int8`), `QUANT_KEY_NAMES` 14 (+`int4_per_group_32_asym`). `DEPRECATED_QUANTIZATION_METHODS` still only `fbgemm_fp8`.

**Quantization:**
- [PR #61666](https://github.com/vllm-project/vllm/pull/61666) — compressed-tensors MXFP6 (`mxfp6-pack-quantized`, 16-bit or dynamic MXFP8 activations; Humming on CUDA).
- [PR #65272](https://github.com/vllm-project/vllm/pull/65272) / [#66717](https://github.com/vllm-project/vllm/pull/66717) / [#67302](https://github.com/vllm-project/vllm/pull/67302) — ModelOpt `INT8_PB_WO` linear, routed MoE, and ROCm via Triton WNA16 (`modelopt_int8`).
- [PR #67006](https://github.com/vllm-project/vllm/pull/67006) — online `nvfp4_weight_only` (dense linear; also a BF16 drafter's `quantization` in `--speculative-config`).
- [PR #61620](https://github.com/vllm-project/vllm/pull/61620) / [#68171](https://github.com/vllm-project/vllm/pull/68171) — online re-quantization from ModelOpt NVFP4 linear and from block-FP8 to MXFP4, with lower peak load memory; [#61815](https://github.com/vllm-project/vllm/pull/61815) / [#70214](https://github.com/vllm-project/vllm/pull/70214) / [#62708](https://github.com/vllm-project/vllm/pull/62708) — online `lm_head` quantization (per-channel FP8, int4 asymmetric); [#67136](https://github.com/vllm-project/vllm/pull/67136) — online quantization with `--cpu-offload-gb`.
- [PR #59460](https://github.com/vllm-project/vllm/pull/59460) — activation-quantization fallbacks warn once; `VLLM_STRICT_QUANT_SCHEME=1` rejects them.
- [PR #60321](https://github.com/vllm-project/vllm/pull/60321) — ROCm `mxfp4_mla` KV cache; [#66036](https://github.com/vllm-project/vllm/pull/66036) — ROCm per-tensor FP8 KV for DeepSeek-V4 / V4.1 (gfx950); [#67844](https://github.com/vllm-project/vllm/pull/67844) — Octave KV on RDNA4.
- [PR #63097](https://github.com/vllm-project/vllm/pull/63097) — compressed-tensors registers a KV-cache method on `MLAAttention`; Kimi-K2.5 / K2.6 q/k/v scale names mapped.
- [PR #66292](https://github.com/vllm-project/vllm/pull/66292) — GLM-5.3-Flash `dflash` draft inherits the target's FP8 KV dtype.
- Fast Start weight-cache restarts for compressed-tensors CUTLASS FP8 / block-FP8 / WNA16 and ModelOpt INT8 ([#63673](https://github.com/vllm-project/vllm/pull/63673), [#63976](https://github.com/vllm-project/vllm/pull/63976), [#68328](https://github.com/vllm-project/vllm/pull/68328), [#68176](https://github.com/vllm-project/vllm/pull/68176)); direct weight reload (`VLLM_RELOAD_MODE=auto`) now covers online-quantized models ([#68041](https://github.com/vllm-project/vllm/pull/68041)).
- b12x (SM120 / SM121) ships inside FlashInfer ≥ 0.7.2; the `vllm[b12x]` extra is a no-op.

**Fixed by pins and merges:** Humming MXFP4 small scales (#66074) and Humming W4A16 odd group sizes (#66437) via `humming-kernels` 0.1.20; ModelOpt Llama-4 slow load (#31624) via #65987.

**Still open at v0.35.0 (fix PRs unmerged):** the checkpoint-KV-scale landmines for ModelOpt-on-MLA, Kimi-Linear / Kimi-K3 and MiniMax-M3 (`kv-cache.md` item 12), FP8 KV with skip-layers (item 13, #66129, #65821), Marlin NVFP4 small scales with float16 activations (#66109), compressed-tensors FP4 at a TP that cuts a scale group (#66211), b12x MTP crash (#65139).

---

## v0.34.0 — 2026-11-16

**Breaking:**
- [PR #65230](https://github.com/vllm-project/vllm/pull/65230) — QuTLASS and `--quantization fp_quant` removed: `fp_quant` checkpoints no longer load; re-export as compressed-tensors. The QuIP NVFP4 transform now runs on Humming.
- [PR #65542](https://github.com/vllm-project/vllm/pull/65542) — Marlin INT8 / FP8 activation (W4A8) paths and `VLLM_MARLIN_INPUT_DTYPE` removed (setting the variable is an error); use `--quantization humming` with `VLLM_HUMMING_INPUT_QUANT_CONFIG`.
- [PR #56492](https://github.com/vllm-project/vllm/pull/56492) — extensible KV cache on by default on CUDA and ROCm: `gpu_memory_utilization` defaults to 1.0 when unset and the cache is sized from memory free after warmup; set it only to share the GPU or when extensible KV cache is off.
- [PR #63231](https://github.com/vllm-project/vllm/pull/63231) — default `--block-size` 64 (was 16); a backend's preferred block size still wins.
- [PR #63373](https://github.com/vllm-project/vllm/pull/63373) — Model Runner V1 removed.
- FlashInfer **0.7.3** (was 0.7.2.post1); PyTorch 2.14.0 and compressed-tensors 0.17.0 unchanged.

**Quantization:**
- [PR #64410](https://github.com/vllm-project/vllm/pull/64410) — `--quantization w4afp8`.
- [PR #62759](https://github.com/vllm-project/vllm/pull/62759) — `lut_b_moe` online shorthand (Rubin-native).
- [PR #62750](https://github.com/vllm-project/vllm/pull/62750) — `mxfp4_hadamard32` online shorthand and Quark online-rotation checkpoints.
- [PR #51808](https://github.com/vllm-project/vllm/pull/51808) — activation quant override for online MXFP4; `targets` values may be `{weight, activation}` specs.
- [PR #64312](https://github.com/vllm-project/vllm/pull/64312) — CSF-compressed NVFP4 block scales in ModelOpt.
- [PR #63672](https://github.com/vllm-project/vllm/pull/63672) / [#63754](https://github.com/vllm-project/vllm/pull/63754) / [#64119](https://github.com/vllm-project/vllm/pull/64119) / [#64182](https://github.com/vllm-project/vllm/pull/64182) — Fast Start weight-cache restarts for online FP8 / MXFP8, ModelOpt CUTLASS FP8 / NVFP4 / block-FP8, AWQ / GPTQ Marlin.
- [PR #65198](https://github.com/vllm-project/vllm/pull/65198) — GLM-5.x speculative draft KV cache follows the target's dtype.
- `--quantization` flags 32 (was 30), `CacheDType` 22, `LinearBackend` 21 and `MoEBackend` 24 unchanged.

**Known failures at v0.34.0:** Humming MXFP4 small scales (#66074) and Humming W4A16 odd group sizes (#66437) — both fixed by `humming-kernels` 0.1.20, which v0.34.0 does not pin (v0.35.0 does); ModelOpt Llama-4 slow load (#31624) fixed by #65987 in v0.34.1rc0; the checkpoint-KV-scale landmines (`kv-cache.md` items 12-13); #66109; #66211; #65139.

## v0.33.0 — 2026-11-02

Read the notes with `gh release view v0.33.0rc3` — the GitHub release named
v0.33.0 hangs off that tag and `gh release view v0.33.0` returns "release not
found". The `v0.33.0` git tag, the PyPI wheel and the `v0.33.0` images are that
same commit; it is the final release, not an rc.

**Breaking:**
- [PR #52183](https://github.com/vllm-project/vllm/pull/52183) — PyTorch **2.14.0**, torchvision **0.29.0**, Triton **3.8.0**; FlashInfer **0.7.2.post1**, compressed-tensors **0.17.0**. Rebuild custom kernels and quantization plugins.
- [PR #62575](https://github.com/vllm-project/vllm/pull/62575) — CUDA 12.9 wheels and the `-cu129` / `-cu129-ubuntu2404` images are no longer published; CUDA 13.0 only.
- [PR #61278](https://github.com/vllm-project/vllm/pull/61278) — `VLLM_ROCM_USE_AITER_FP4_ASM_GEMM` removed again (restored in v0.31.0); AITER tuned configs select the W4A4 GEMM kernel.
- [PR #61701](https://github.com/vllm-project/vllm/pull/61701) — Medusa and the MLP speculator removed from speculative decoding.
- [PR #53123](https://github.com/vllm-project/vllm/pull/53123) — ROCm **default change:** `VLLM_ROCM_USE_AITER_FP8BMM` and `VLLM_ROCM_USE_AITER_FP4BMM` now default off (MLA `kv_b_proj` is no longer re-quantized online); set to `1` to opt back in.

Quantization:
- [PR #61875](https://github.com/vllm-project/vllm/pull/61875) — Humming on SM90 runs a checkpoint's MXFP8 MoE activations (DeepSeek-V4 / V4.1 MXFP4 experts) as block FP8; an explicit `--quantization-config.moe.activation` wins ([#62751](https://github.com/vllm-project/vllm/pull/62751)).
- [PR #60276](https://github.com/vllm-project/vllm/pull/60276) — online re-quantization extended from linear to MoE: serialized compressed-tensors / ModelOpt / Quark NVFP4 experts to any online MoE method.
- [PR #59973](https://github.com/vllm-project/vllm/pull/59973) — `draft_lm_head_quantization` (`fp8` / `nvfp4`) in `--speculative-config`: quantized drafter copy of a shared target lm_head, EAGLE / EAGLE-3 / MTP, Model Runner V2.
- [PR #63125](https://github.com/vllm-project/vllm/pull/63125) — Quark MXFP8 (W8A8) routed experts. [PR #51933](https://github.com/vllm-project/vllm/pull/51933) — `--linear-backend torch` for MXFP8 on XPU. [PR #50415](https://github.com/vllm-project/vllm/pull/50415) — MoNe expert-pruning checkpoints.
- Fix: NVFP4 MoE garbage under `torch.compile` on the FlashInfer TRTLLM backend for hidden sizes it pads ([PR #61749](https://github.com/vllm-project/vllm/pull/61749), Nemotron-3-Nano-30B-A3B-NVFP4).
- Batch invariance under `VLLM_BATCH_INVARIANT`: compressed-tensors W4A16/W8A16 linear ([#60524](https://github.com/vllm-project/vllm/pull/60524)), online FP8 MoE ([#57092](https://github.com/vllm-project/vllm/pull/57092)).

KV cache:
- [PR #59774](https://github.com/vllm-project/vllm/pull/59774) — `octave_k3v4` / `octave_k3v3` / `octave_k3v3_compact` KV dtypes (ROCm `ROCM_OCTAVE`).
- [PR #52670](https://github.com/vllm-project/vllm/pull/52670) — pluggable KV dtypes: platform backends register extra `--kv-cache-dtype` values.
- [PR #61228](https://github.com/vllm-project/vllm/pull/61228) — **default change:** GLM-5.3-Flash (`Glm5Next*`) resolves `--kv-cache-dtype auto` to `fp8` on SM100.

Kernel config: `--moe-backend aiter_triton_mxfp4_mxfp4` added (AITER MXFP4 W4A4, ROCm gfx1250). Online activation name `int8_per_group_32` added (RDNA3 MXFP4 W4A8 decode).

## v0.32.0 — 2026-10-18

Quantization:
- [PR #59042](https://github.com/vllm-project/vllm/pull/59042) — **silent CUTLASS NVFP4/MXFP4 MoE corruption under expert parallelism fixed** (the CUTLASS FP4 MoE path ignored the EP `expert_map`). Any EP deployment on CUTLASS FP4 MoE at ≤ v0.31.x is suspect.
- [PR #56997](https://github.com/vllm-project/vllm/pull/56997) — **default change:** Humming outranks Marlin on SM90 for linear and MoE kernel selection (`auto`).
- [PR #60079](https://github.com/vllm-project/vllm/pull/60079) — MXFP4 MoE oracle: CUTLASS W4A4 backend; W4A4 checkpoints without a W4A4 kernel fall back to BF16 activations with a warning.
- [PR #55684](https://github.com/vllm-project/vllm/pull/55684) — online re-quantization of linear layers (ModelOpt MXFP8 source only).
- [PR #50030](https://github.com/vllm-project/vllm/pull/50030) / [#56740](https://github.com/vllm-project/vllm/pull/56740) — per-token NVFP4 CuTe-DSL MoE backend, with ReLU2.
- [PR #59815](https://github.com/vllm-project/vllm/pull/59815) — compressed-tensors MXFP4 MoE with FP8 activations.
- [PR #59604](https://github.com/vllm-project/vllm/pull/59604) — ModelOpt IQ2_XS / IQ2_XXS / Q8_0 via b12x on SM120/121.
- Fixes: GPTQ checkpoints with non-default safetensors names ([#60411](https://github.com/vllm-project/vllm/pull/60411)), `moe_wna16` 8-bit asymmetric zero points ([#58950](https://github.com/vllm-project/vllm/pull/58950)), ModelOpt mixed-precision NVFP4 detection ([#56050](https://github.com/vllm-project/vllm/pull/56050)).

KV cache:
- [PR #46963](https://github.com/vllm-project/vllm/pull/46963) / [#60620](https://github.com/vllm-project/vllm/pull/60620) / [#60452](https://github.com/vllm-project/vllm/pull/60452) — NVFP4 KV on SM8x/SM12x and SM90 (FlashInfer FA2 path), XQA decode on SM12x.
- [PR #57057](https://github.com/vllm-project/vllm/pull/57057) — `ultraquant_4bit` KV dtype (ROCm).
- [PR #60140](https://github.com/vllm-project/vllm/pull/60140) / [#60281](https://github.com/vllm-project/vllm/pull/60281) — **default change:** `GlmMoeDsaForCausalLM` resolves `--kv-cache-dtype auto` to `fp8_e4m3` on SM100.
- [PR #56198](https://github.com/vllm-project/vllm/pull/56198) — `int4_per_token_head` on non-power-of-two head sizes. [PR #57163](https://github.com/vllm-project/vllm/pull/57163) — `sleep(level=2)` no longer zeroes compressed-tensors KV scales.

Kernel config: `--moe-backend flashinfer_moe_ep_mega_cutedsl` renamed `flashinfer_moe_ep_cutedsl`; `aiter_mega_moe` added ([#59685](https://github.com/vllm-project/vllm/pull/59685)).

## v0.31.0 — 2026-10-05

**Breaking:**
- [PR #53585](https://github.com/vllm-project/vllm/pull/53585) — `fp8` no longer quantizes online: `Fp8Config` rejects non-serialized checkpoints; `--quantization fp8` on a checkpoint without a quant config warns and loads as `fp8_per_tensor`.
- [PR #51800](https://github.com/vllm-project/vllm/pull/51800) — Quark silent online MXFP4 quantization removed.
- [PR #58001](https://github.com/vllm-project/vllm/pull/58001) — AllSpark INT8 W8A16 GEMM backend removed.
- [PR #57055](https://github.com/vllm-project/vllm/pull/57055) — `VLLM_ROCM_USE_AITER_FP4_ASM_GEMM` restored (removed in v0.29.0); AITER W4A4 ASM GEMM default off.

Quantization:
- [PR #56685](https://github.com/vllm-project/vllm/pull/56685) — Humming Hadamard transforms and NVFP4/MXFP4/MXFP8 online quantization.
- [PR #48606](https://github.com/vllm-project/vllm/pull/48606) — native Quark W4A16 INT4/UINT4 exports. [PR #50814](https://github.com/vllm-project/vllm/pull/50814) — opt-in load-time MXFP4 dequantization. [PR #57176](https://github.com/vllm-project/vllm/pull/57176) — explicit per-token NVFP4 MoE backends.
- Fixes: MXFP8 on layers below `mm_mxfp8` shape limits ([#54223](https://github.com/vllm-project/vllm/pull/54223)), online NVFP4 scales on reload ([#57954](https://github.com/vllm-project/vllm/pull/57954)).

## v0.28.0 – v0.30.0

No per-release section; the load-bearing changes are inline where an agent acts on them: `bitsandbytes` out-of-tree, env-var and KV-scale removals (SKILL.md flag-values section), `use_fp4_indexer_cache` removal, GPTQ `g_idx` removal, `targets` and partially-pre-quantized online quantization (SKILL.md), CuTeDSL W4A16 default on SM100/103 and `linear_backend_per_quant` (`kernels.md`).

## v0.27.1 — 2026-08-11

Single-change patch on v0.27.0:

- [PR #50424](https://github.com/vllm-project/vllm/pull/50424) (merged 2026-08-03) — **quantized DSpark Markov heads.** `DSparkMarkovHead` forwards `quant_config` to its `ParallelLMHead`-based `markov_w2` projection, and `Qwen3DSparkModel` passes the model quantization config when constructing the head (`vllm/model_executor/models/qwen3_dspark.py`). W4A16 `markov_w2` weights, including `weight_scale_2`, now load through normal quantization dispatch; unquantized behaviour unchanged.

**Availability:** The **container images** shipped first: `vllm/vllm-openai:v0.27.1` (plus `-x86_64`/`-aarch64`/`-cu129`/`-ubuntu2404` variants) were pushed 2026-08-11 10:24-10:42Z, *before* the GitHub release at 10:47Z — so "no release yet" never implies "no image yet". (PyPI still served 0.27.0, which does not gate this stack —
the image is the delivery vehicle.) Stage the image
artifact or stay on 0.27.0 until the wheel publishes.

## v0.27.0 — 2026-08-10

**Breaking environment change** ([PR #48155](https://github.com/vllm-project/vllm/pull/48155)):
PyTorch **2.13.0**, torchvision **0.28.0**, Triton **3.7.1**. Transformers **5.14.1**
([#49223](https://github.com/vllm-project/vllm/pull/49223)), FlashInfer **0.6.16.post3**
([#50892](https://github.com/vllm-project/vllm/pull/50892)), AITER **0.1.19**
([#49361](https://github.com/vllm-project/vllm/pull/49361)). Rebuild custom kernels
and quantization plugins before upgrading.

Quantization:
- [PR #50273](https://github.com/vllm-project/vllm/pull/50273) — **`--linear-backend` honored for ModelOpt W4A16.** Previously `ModelOptNvFp4W4A16LinearMethod` hardcoded Marlin and silently ignored the flag. `auto` still resolves to Marlin.
- [PR #43229](https://github.com/vllm-project/vllm/pull/43229) — FP4 Qutlass integration for compressed-tensors.
- [PR #49580](https://github.com/vllm-project/vllm/pull/49580) — CuTeDSL MoE for ReLU2 NVFP4.
- [PR #50019](https://github.com/vllm-project/vllm/pull/50019) — ModelOpt FP8 **emulation on SM80** (A100 can now load ModelOpt FP8 checkpoints).
- [PR #50533](https://github.com/vllm-project/vllm/pull/50533) — KV quant mode for TurboQuant.
- [PR #47514](https://github.com/vllm-project/vllm/pull/47514) — MXFP8 linear support in INC.
- [PR #47124](https://github.com/vllm-project/vllm/pull/47124) — AutoRound W4A16 MoE + MXFP4 linear/MoE on XPU.
- [PR #41276](https://github.com/vllm-project/vllm/pull/41276) / [#50500](https://github.com/vllm-project/vllm/pull/50500) — compressed-tensors checkpoints for DeepSeek-V4 and Kimi-K3.
- [PR #49483](https://github.com/vllm-project/vllm/pull/49483) — `find_matched_target` prioritizes fused-name matches (affects `ignore` / target resolution on fused QKV and MoE layers).

MoE refactor (source-navigation impact, not behaviour):
- [PR #44941](https://github.com/vllm-project/vllm/pull/44941) — **`FusedMoE` renamed to `FusedMoEFactory`.** Any grep or doc pointing at `FusedMoE` needs updating.
- [PR #44120](https://github.com/vllm-project/vllm/pull/44120) — MoeWNA16 migrated to the MK oracle scheme.
- [PR #44570](https://github.com/vllm-project/vllm/pull/44570) — compressed-tensors WNA16 Marlin/MoE methods merged.
- [PR #46765](https://github.com/vllm-project/vllm/pull/46765), [#49348](https://github.com/vllm-project/vllm/pull/49348), [#48949](https://github.com/vllm-project/vllm/pull/48949) — Quark w8a8-int8 and MXFP4 `aiter`/`emulation` backends moved onto kernel abstractions.

## v0.26.0 — 2026-07-27

- [PR #48538](https://github.com/vllm-project/vllm/pull/48538) — **`nvfp4_per_token` online MoE quantization** (new `--quantization` shorthand).
- [PR #46390](https://github.com/vllm-project/vllm/pull/46390) — Humming w[2-7]a[4,8] weight-only for compressed-tensors.
- [PR #48451](https://github.com/vllm-project/vllm/pull/48451) — int4 for the emulation MoE backend.
- [PR #48417](https://github.com/vllm-project/vllm/pull/48417) — CuTe-DSL FlashInfer MXFP4 quantization.
- [PR #47521](https://github.com/vllm-project/vllm/pull/47521) — INT2 XPU weight-only quant linear.
- [PR #47309](https://github.com/vllm-project/vllm/pull/47309) — MLA `kv_cache_dtype_skip_layers`.
- [PR #40977](https://github.com/vllm-project/vllm/pull/40977) — ROCm HybridW4A16 linear kernel.

## v0.22–v0.25 — 2026-05-28 → 2026-07-14

Removals that affect the flag catalog:
- [PR #43841](https://github.com/vllm-project/vllm/pull/43841) (merged 2026-05-28) — **`cpu_awq` folded into `awq_marlin`**; the flag value is gone.
- **`gguf` migrated out-of-tree** to [`vllm-gguf-plugin`](https://github.com/vllm-project/vllm-gguf-plugin); `quantization/gguf.py` no longer exists. See `formats.md`.

NVFP4 multi-GPU: **run v0.25.1+, not v0.25.0** — v0.25.0 and earlier corrupt
output via the fused allreduce+RMSNorm+quant path on Gemma/Qwen-style RMSNorm
([PR #48330](https://github.com/vllm-project/vllm/pull/48330)).
v0.25.0 also removed PagedAttention entirely and made Model Runner V2 the
default for all dense models.

Quantization surface:
- NVFP4 fused MoE for DeepSeek-V4 (#42209); NVFP4 Cutlass linear on the batch-invariant path (#39912); padded NVFP4 quant kernel (#42774).
- ModelOpt W4A16 NVFP4 fused MoE with mixed-precision dispatch (#42566).
- FlashInfer cutedsl NVFP4 GEMM (#42235) and cute-dsl MXFP8 linear (#46393).
- FP8 weight layout canonicalized to `(K, N)` (#44735).
- `fp8_e5m2` KV cache allowed for non-fp8 checkpoints (#45040).
- Decode context parallelism (DCP) with FP8 KV cache in the MLA decode path (#44044, v0.25.0).
- W8A8 int-quant scheme-selection regression fixed (#46860); actionable error on group-size/TP mismatch (#46230) in place of an obscure failure.

## v0.21.0 — 2026-05-15

New surface:
- [PR #40177](https://github.com/vllm-project/vllm/pull/40177) — **NVFP4 KV cache support** — NVFP4 becomes a `--kv-cache-dtype` option, not weights-only.
- [PR #41769](https://github.com/vllm-project/vllm/pull/41769) — **ModelOpt NVFP4 W4A16** — ModelOpt checkpoints usable on the W4A16 path.
- [PR #41083](https://github.com/vllm-project/vllm/pull/41083) — Humming MXFP4 MoE backend.
- [PR #39931](https://github.com/vllm-project/vllm/pull/39931) — TurboQuant gains hybrid-model and uniform-quantization support.
- [PR #40033](https://github.com/vllm-project/vllm/pull/40033) — Triton dequant / QDQ emulation kernels for Hopper and AMD — NVFP4 where no native kernel exists.
- [PR #41882](https://github.com/vllm-project/vllm/pull/41882) — NVFP4 all-gather GEMM fusion for AsyncTP.
- [PR #42153](https://github.com/vllm-project/vllm/pull/42153) — 2D-grid W8W8 group-quant kernel.
- [PR #39712](https://github.com/vllm-project/vllm/pull/39712) — FP8 on NVIDIA Thor / SM110.

Correctness fixes — upgrade reasons, not features:
- [PR #41424](https://github.com/vllm-project/vllm/pull/41424) — FP8 bias loading fix.
- [PR #41755](https://github.com/vllm-project/vllm/pull/41755) — GLM4-MoE NVFP4 loading fix.
- [PR #42089](https://github.com/vllm-project/vllm/pull/42089) — FlashInfer CUTLASS MXFP4-MXFP8 MoE fix.
- [PR #41524](https://github.com/vllm-project/vllm/pull/41524) — FlashInfer autotune **temporarily disabled** for FP8 correctness — expect the perf back in a later release.
- [PR #41965](https://github.com/vllm-project/vllm/pull/41965) — compressed-tensors: accept configs with non-explicit `ignore` lists.

CPU quantization landed broadly this release: FP8 attention for AMX/AVX-512 ([#39445](https://github.com/vllm-project/vllm/pull/39445)), FP8 W8A16 linear ([#41186](https://github.com/vllm-project/vllm/pull/41186)) and MoE ([#41314](https://github.com/vllm-project/vllm/pull/41314)), DNNL AVX2 W8A8 INT8 ([#41318](https://github.com/vllm-project/vllm/pull/41318)).

## v0.20.x — 2026-04-27 → 2026-05-10

v0.20.0 went **stable** 2026-04-27 (not a pre-release), followed by v0.20.1
(2026-05-04) and v0.20.2 (2026-05-10). Run v0.21.0+ rather than pinning v0.19.1.

**Breaking — flag catalog:**
- [PR #32694](https://github.com/vllm-project/vllm/pull/32694) — **Petit NVFP4 removed.** Listed under the release's own Breaking Changes and V0 deprecation.

**The online-quantization frontend was rebuilt here.** Anything written against the pre-v0.20 online schema is wrong:
- [PR #38138](https://github.com/vllm-project/vllm/pull/38138) — new end-to-end online quantization frontend. First release where `fp8_per_tensor` / `fp8_per_block` exist as `--quantization` values.
- [PR #39736](https://github.com/vllm-project/vllm/pull/39736) — `experts_int8` consolidated into the FP8 online path.
- [PR #38463](https://github.com/vllm-project/vllm/pull/38463) — MXFP8 online quant moved onto the new frontend.
- [PR #40152](https://github.com/vllm-project/vllm/pull/40152) — follow-up to the same frontend work.
- [PR #40109](https://github.com/vllm-project/vllm/pull/40109) — MoE Triton fix inside online FP8 quantization.

**KV cache:**
- [PR #38479](https://github.com/vllm-project/vllm/pull/38479) — TurboQuant 2-bit KV cache compression, with FA3/FA4 prefill support ([#40092](https://github.com/vllm-project/vllm/pull/40092)).
- [PR #38378](https://github.com/vllm-project/vllm/pull/38378) — per-token-head INT8/FP8 KV cache quantization.
- [PR #37332](https://github.com/vllm-project/vllm/pull/37332) — NVFP4 in `reshape_and_cache_flash`.
- [PR #35792](https://github.com/vllm-project/vllm/pull/35792) — fused FP8/NVFP4 output quantization in MLA attention.

**Wider hardware reach via emulation** — NVFP4 stops being Blackwell-only:
- [PR #35733](https://github.com/vllm-project/vllm/pull/35733) — NVFP4 dense models on MI300 / MI355X and Hopper via emulation.
- [PR #35737](https://github.com/vllm-project/vllm/pull/35737) — NVFP4 MoE emulation fallback for H100 / MI300 / MI350.
- [PR #34664](https://github.com/vllm-project/vllm/pull/34664) — MXFP8 in Marlin GEMM/MoE with an `Mxfp8LinearOp` refactor.
- [PR #37463](https://github.com/vllm-project/vllm/pull/37463) — MXFP4 W4A4 CUTLASS MoE for SM100.
- [PR #38815](https://github.com/vllm-project/vllm/pull/38815) — W8A8 MXFP8 (`CompressedTensorsW8A8Mxfp8`).

**Correctness fixes worth the upgrade:**
- [PR #40310](https://github.com/vllm-project/vllm/pull/40310) — W4A8_FP8 MoE TP>1 correctness fix.
- [PR #40351](https://github.com/vllm-project/vllm/pull/40351) — NVFP4 CUTLASS MoE out-of-bounds read on expert counts not a multiple of 4/16.
- [PR #40552](https://github.com/vllm-project/vllm/pull/40552) — RMSNorm + quant fusion fix on the DeepGEMM UE8M0 path for B200.
- [PR #40432](https://github.com/vllm-project/vllm/pull/40432) — quantized-model init failure with prefetch offloading.

**Packaging:** DeepGEMM is compiled into the vLLM wheel via CMake ([#37980](https://github.com/vllm-project/vllm/pull/37980)) — no separate install from this release on.

**CPU / ROCm / XPU:** CPU int8 compute mode in AWQ ([#35697](https://github.com/vllm-project/vllm/pull/35697)), W4A16 AutoRound on CPU ([#38192](https://github.com/vllm-project/vllm/pull/38192)), Quark W8A8 INT8 MoE ([#36320](https://github.com/vllm-project/vllm/pull/36320)), XPU MXFP8 and MXFP4 quant ops ([#38682](https://github.com/vllm-project/vllm/pull/38682), [#39857](https://github.com/vllm-project/vllm/pull/39857)).

Patch releases: v0.20.1 fixed `input_ids` / `expert_map` args for ROCm Quark W4A8 GPT-OSS ([#41165](https://github.com/vllm-project/vllm/pull/41165)); v0.20.2 plumbed `hidden_dim_unpadded` so gpt-oss MXFP4 works under `torch.compile` ([#42002](https://github.com/vllm-project/vllm/pull/42002), backport of [#41646](https://github.com/vllm-project/vllm/pull/41646)).
## v0.19.1 — 2026-04-18 (patch)

Transformers v5 upgrade + Gemma 4 fixes.

- [PR #39045](https://github.com/vllm-project/vllm/pull/39045) — Gemma 4: support quantized MoE.

## v0.19.0 — 2026-04-03

**Landmark release for quantization**. Run this on any Blackwell fleet.

Quantization:
- [PR #35448](https://github.com/vllm-project/vllm/pull/35448) — Online MXFP8 quantization (MoE + dense).
- [PR #38815](https://github.com/vllm-project/vllm/pull/38815) — `CompressedTensorsW8A8Mxfp8` linear + MoE.
- [PR #39205](https://github.com/vllm-project/vllm/pull/39205) — MXFP8 into `MxFp8LinearKernel`.
- [PR #32929](https://github.com/vllm-project/vllm/pull/32929) — FP8 WoQ kernel abstraction.
- [PR #38092](https://github.com/vllm-project/vllm/pull/38092) — Marlin FP8 for compressed-tensors fix.
- [PR #34577](https://github.com/vllm-project/vllm/pull/34577) — NVFP4 rescale weight scales (fix BF16 dequant underflow).
- [PR #33972](https://github.com/vllm-project/vllm/pull/33972) — NVFP4 Marlin NaN/Inf fp16 fix.
- [PR #39129](https://github.com/vllm-project/vllm/pull/39129) — NVFP4 into `NvFp4LinearKernel`.
- [PR #38148](https://github.com/vllm-project/vllm/pull/38148) — fix NaN from stale FP4 scale padding.
- [PR #38032](https://github.com/vllm-project/vllm/pull/38032) — QeRL online quant composed with quantized reloading.
- [PR #38219](https://github.com/vllm-project/vllm/pull/38219) — CPU W4A16 compressed-tensors.
- [PR #37207](https://github.com/vllm-project/vllm/pull/37207) — XPU compressed-tensor W4A8.
- [PR #36505](https://github.com/vllm-project/vllm/pull/36505) — ROCm AWQ Marlin.
- [PR #37358](https://github.com/vllm-project/vllm/pull/37358) — MXFP8 + DeepGEMM crash fix.
- [PR #39510](https://github.com/vllm-project/vllm/pull/39510) — TRTLLM GEN NVFP4 MoE for non-512-aligned hidden dims.
- [PR #37463](https://github.com/vllm-project/vllm/pull/37463) — MXFP4 W4A4 CUTLASS MoE SM100.
- [PR #38479](https://github.com/vllm-project/vllm/pull/38479) — **TurboQuant 2-bit KV cache**, 4× capacity.

KV cache:
- [PR #33695](https://github.com/vllm-project/vllm/pull/33695) — skip SWA layers with FP8 KV.
- [PR #37054](https://github.com/vllm-project/vllm/pull/37054) — fix FP8 MLA KV gibberish from scale inconsistency.
- [PR #39418](https://github.com/vllm-project/vllm/pull/39418) — fix KV cache scale handling.
- [PR #39002](https://github.com/vllm-project/vllm/pull/39002) — fix FlashInfer crash with `kv_cache_dtype_skip_layers`.
- [PR #37201](https://github.com/vllm-project/vllm/pull/37201) — `--calculate-kv-scales` **deprecated**.
- [PR #37252](https://github.com/vllm-project/vllm/pull/37252) — FlashInfer sparse MLA default for FP8 KV.

Blackwell / B300:
- [PR #37755](https://github.com/vllm-project/vllm/pull/37755) — B300/GB300 (SM 10.3) allreduce fusion default.
- [PR #37756](https://github.com/vllm-project/vllm/pull/37756) — tuned all-reduce.
- [PR #37970](https://github.com/vllm-project/vllm/pull/37970) — optimized SM120 CUTLASS blockwise FP8 GEMM.
- [PR #37725](https://github.com/vllm-project/vllm/pull/37725) — SM12x arch-suffix fix (NVFP4 NaN on desktop Blackwell).
- [PR #38083](https://github.com/vllm-project/vllm/pull/38083) — **DeepGemm E8M0 accuracy fix for Qwen3.5 FP8 on Blackwell**.
- [PR #38730](https://github.com/vllm-project/vllm/pull/38730) — restrict TRTLLM attention to SM100, fix GB300 hang.
- [PR #38126](https://github.com/vllm-project/vllm/pull/38126) — DGX Spark fix.

GPT-OSS:
- [PR #37205](https://github.com/vllm-project/vllm/pull/37205) — router GEMM kernel.
- [PR #30647](https://github.com/vllm-project/vllm/pull/30647) — eliminate padding with FlashInfer MXFP4/MXFP8 MoE.

Dependencies:
- [PR #36988](https://github.com/vllm-project/vllm/pull/36988) — compressed-tensors → 0.14.0.1.

Removals:
- [PR #32700](https://github.com/vllm-project/vllm/pull/32700) — per-tensor-per-channel FP8 removed.
- [PR #36799](https://github.com/vllm-project/vllm/pull/36799) — Sparse24 integration removed.

## v0.18.1 — 2026-03-31 (patch)

Narrow cherry-picks.

## v0.18.0 — 2026-03-20

**Known issue**: degraded accuracy Qwen3.5 with FP8 KV cache on B200 ([#37618](https://github.com/vllm-project/vllm/issues/37618)). Fixed v0.19.

Quantization:
- [PR #35986](https://github.com/vllm-project/vllm/pull/35986) — ModelOpt MXFP8 MoE.
- [PR #33595](https://github.com/vllm-project/vllm/pull/33595) — MXFP4 MoE routing simulation override.
- [PR #35242](https://github.com/vllm-project/vllm/pull/35242) — FP8 LoRA dense kernel.
- [PR #35316](https://github.com/vllm-project/vllm/pull/35316) — ROCm Quark W4A8 MXFP4/FP8 for LinearLayer.
- [PR #36247](https://github.com/vllm-project/vllm/pull/36247) — compressed-tensors fix for DSR1 on MI300x.
- [PR #34695](https://github.com/vllm-project/vllm/pull/34695) — MLA crash with AWQ/GPTQ fix.
- [PR #35849](https://github.com/vllm-project/vllm/pull/35849) — score layer quantization for reranker.
- [PR #36321](https://github.com/vllm-project/vllm/pull/36321) — GLM-4.1V non-default quant.
- [PR #35656](https://github.com/vllm-project/vllm/pull/35656) — FP8 k_scale/v_scale loading for Qwen3-MoE.
- [PR #34732](https://github.com/vllm-project/vllm/pull/34732) — FA4 for MLA prefill.
- [PR #35891](https://github.com/vllm-project/vllm/pull/35891) — FlashInfer Sparse MLA FP8 KV.
- [PR #36307](https://github.com/vllm-project/vllm/pull/36307) — TRTLLM FP8 MoE modular kernel.
- [PR #34597](https://github.com/vllm-project/vllm/pull/34597) — **FP8 KV in Triton MLA decode**.

## v0.17.0 — 2026-03-07

Quantization:
- [PR #30286](https://github.com/vllm-project/vllm/pull/30286) — quantized LoRA adapters.
- [PR #34281](https://github.com/vllm-project/vllm/pull/34281) — **per-head KV cache scales**.
- [PR #34906](https://github.com/vllm-project/vllm/pull/34906) — FP8 MoE bias for GPT-OSS.
- [PR #34448](https://github.com/vllm-project/vllm/pull/34448) — SM100 MXFP8 blockscaled grouped MM and quant kernels.
- [PR #35047](https://github.com/vllm-project/vllm/pull/35047) — mixed precision for ModelOpt.
- [PR #34243](https://github.com/vllm-project/vllm/pull/34243) — Llama-4 attention quant (int8, fp8).
- [PR #33446](https://github.com/vllm-project/vllm/pull/33446) — Sparse24 compressed-tensors fix.
- [PR #35430](https://github.com/vllm-project/vllm/pull/35430) — KV scale loading fix for MLA.
- [PR #34254](https://github.com/vllm-project/vllm/pull/34254) — **compressed-tensors as ground truth** for quant strategies.
- [PR #34301](https://github.com/vllm-project/vllm/pull/34301) — AMD CK backend for MoE.
- [PR #34157](https://github.com/vllm-project/vllm/pull/34157) — dynamic MXFP4 for DSv2 (ROCm).
- [PR #34688](https://github.com/vllm-project/vllm/pull/34688) — bitsandbytes on ROCm.
- [PR #29008](https://github.com/vllm-project/vllm/pull/29008) — GPT-OSS Quark format.
- [PR #35289](https://github.com/vllm-project/vllm/pull/35289) — Qwen3.5 FP8 weight loading fix.
- [PR #35156](https://github.com/vllm-project/vllm/pull/35156) — mlp.gate not quantizable.
- [PR #34130](https://github.com/vllm-project/vllm/pull/34130) — `int4_w4a16` fused_moe tuning.
- [PR #35053](https://github.com/vllm-project/vllm/pull/35053) — FlashInfer integrate mm_mxfp8 in ModelOpt MXFP8.
- [PR #35658](https://github.com/vllm-project/vllm/pull/35658) — amd-quark package added.

NVIDIA:
- [PR #31195](https://github.com/vllm-project/vllm/pull/31195) — SM100 FMHA FP8 prefill for MLA.
- [PR #34424](https://github.com/vllm-project/vllm/pull/34424) — SM120 FP8 GEMM optimization.
- [PR #34924](https://github.com/vllm-project/vllm/pull/34924) — DeepGEMM swapAB default on SM90.

## v0.16.0 — 2026-02-25 (branch cut 2026-02-08)

Quantization:
- [PR #33280](https://github.com/vllm-project/vllm/pull/33280) — FP8 block quant for `CompressedTensorsW8A16Fp8`.
- [PR #33786](https://github.com/vllm-project/vllm/pull/33786) — ModelOpt MXFP8 for dense.
- [PR #33076](https://github.com/vllm-project/vllm/pull/33076) — NVFP4/FP8 on Turing via emulation.
- [PR #31099](https://github.com/vllm-project/vllm/pull/31099) — TP > 4 for FP4 GEMM.
- [PR #31914](https://github.com/vllm-project/vllm/pull/31914) — FP8 online quant memory fix.
- [PR #33200](https://github.com/vllm-project/vllm/pull/33200) — asymmetric W4A16 (ConchLinear).
- [PR #33932](https://github.com/vllm-project/vllm/pull/33932) — DSv3.2 NVFP4 fix.
- [PR #33879](https://github.com/vllm-project/vllm/pull/33879) — LoRA FP8 fix.
- [PR #32728](https://github.com/vllm-project/vllm/pull/32728) — Falcon-H1 loading fix.
- [PR #33257](https://github.com/vllm-project/vllm/pull/33257) — quantized Mamba TP n_groups=1.
- [PR #33582](https://github.com/vllm-project/vllm/pull/33582), [PR #33727](https://github.com/vllm-project/vllm/pull/33727) — CPU W8A8 fixes.

Hardware:
- [PR #32437](https://github.com/vllm-project/vllm/pull/32437) — SM100 INT4 W4A16 kernel.
- [PR #33967](https://github.com/vllm-project/vllm/pull/33967) — FP8 fusion QK Norm+RoPE on B200.
- [PR #32224](https://github.com/vllm-project/vllm/pull/32224) — CUTLASS FP8 blockwise on SM103a.
- [PR #33637](https://github.com/vllm-project/vllm/pull/33637) — CUTLASS MLA on B200 fix.

Removals:
- [PR #32683](https://github.com/vllm-project/vllm/pull/32683) — BitBlas removed.
- [PR #32688](https://github.com/vllm-project/vllm/pull/32688) — Marlin 24 removed.

## v0.15.1 — 2026-02-04 (patch)

Fix regression [#34356](https://github.com/vllm-project/vllm/issues/34356) — FP8 MoE backend regression on Nemotron-3 (present since 0.15.0).

## v0.15.0 — 2026-01-29

Quantization:
- [PR #32285](https://github.com/vllm-project/vllm/pull/32285) — MXFP4 W4A16 compressed-tensors MoE.
- [PR #32257](https://github.com/vllm-project/vllm/pull/32257) — non-gated MoE quant: Marlin, NVFP4 CUTLASS, FP8, INT8, compressed-tensors.
- [PR #31716](https://github.com/vllm-project/vllm/pull/31716) — Intel Quantization Toolkit integration.
- [PR #30141](https://github.com/vllm-project/vllm/pull/30141) — FP8 KV: per-tensor + per-attention-head via llmcompressor.

Hardware:
- [PR #32615](https://github.com/vllm-project/vllm/pull/32615) — Blackwell defaults: FlashInfer MLA default, TRTLLM default prefill.
- [PR #32520](https://github.com/vllm-project/vllm/pull/32520) — FP4 kernel optimization, +65 % on SM100F via 256-bit loads.

Deprecations:
- [PR #32679](https://github.com/vllm-project/vllm/pull/32679) — DeepSpeedFp8 removed.
- [PR #32697](https://github.com/vllm-project/vllm/pull/32697) — RTN removed.
- [PR #32681](https://github.com/vllm-project/vllm/pull/32681) — HQQ deprecated.

Fix:
- [PR #32361](https://github.com/vllm-project/vllm/pull/32361) — DSv3.1 + DeepGEMM incompatible scale shapes.

## v0.14.1 — 2026-01-24

Security / memory leak patch on top of v0.14.0. No quantization changes.

## v0.14.0

- [PR #31926](https://github.com/vllm-project/vllm/pull/31926) — MXFP4 W4A16 for compressed-tensors dense.
- [PR #31572](https://github.com/vllm-project/vllm/pull/31572) — activation-quantization fix for compressed-tensors W4A16.

## Cross-release upgrade advice

- **Hopper (H100/H200)** — safe to run any version from v0.16 onwards. v0.19 recommended for DeepGEMM E8M0 fix on Qwen3.5.
- **Blackwell (B200/GB200)** — **v0.19+ only** for production. v0.18 had the Qwen3.5 FP8 KV accuracy regression ([#37618](https://github.com/vllm-project/vllm/issues/37618)).
- **Blackwell Ultra (B300/GB300, SM103)** — **v0.19.1 only**. Earlier versions had TRTLLM-attention hang.
- **SM120 / SM121 (RTX 5090 / DGX Spark)** — not a production target; v0.19 fixes arch-suffix but MoE kernel set still incomplete.
- **MI300X / MI355X** — v0.19+ for ROCm AWQ Marlin and NVFP4 emulation.

## Deprecation watch

vLLM's own `DEPRECATED_QUANTIZATION_METHODS`
(`layers/quantization/__init__.py`) contains exactly one entry at v0.35.0:

- `fbgemm_fp8` — use `fp8`.

**Already removed** (do not offer): `fp_quant` and QuTLASS (#65230, v0.34.0), Marlin 8-bit activations and `VLLM_MARLIN_INPUT_DTYPE` (#65542, v0.34.0), `gguf` and `bitsandbytes` (out-of-tree
plugins), `cpu_awq` (folded into `awq_marlin`, #43841), online quantization
through `fp8` (#53585, v0.31.0), AllSpark W8A16 (#58001, v0.31.0), `--calculate-kv-scales` (#37201, v0.19),
per-tensor-per-channel FP8 (#32700), Sparse24 (#36799), BitBlas (#32683),
Marlin 24 (#32688), DeepSpeedFp8 (#32679), RTN (#32697).

**Still present but discouraged** (an editorial call, except `torchao`):
`experts_int8` (use `int8_per_channel_weight_only`), `moe_wna16`. `torchao` is deprecated upstream since v0.35.0 (warning at load, removal v0.37.0, #69066).
`awq`/`awq_marlin` and `gptq`/`gptq_marlin` are the same config each
(`AutoAWQConfig` / `AutoGPTQConfig`); the suffix no longer picks a kernel.
