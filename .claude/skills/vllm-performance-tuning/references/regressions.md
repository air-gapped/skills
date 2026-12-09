# Known regressions + vendor quirks

Load when: operator reports perf regression after vLLM upgrade, deploys on AMD/Ascend/XPU, or suspects a vendor-specific bug. Issue states below track vLLM v0.35.0.

## Contents

- [Version regressions](#version-regressions)
- [Vendor quirks](#vendor-quirks)
- [Published benchmark discrepancies](#published-benchmark-discrepancies)
- [Execution-path changes by minor, v0.22.0 → v0.35.0](#execution-path-changes-by-minor-v0220--v0350)
- [Defensive upgrade checklist](#defensive-upgrade-checklist)

## Version regressions

### Known issues on v0.35.0 (as of 2026-12-09)

- **[#72894](https://github.com/vllm-project/vllm/issues/72894) — garbled greedy output with PP and `--no-async-scheduling`.** Trigger: pipeline parallelism (reported at PP=4) with synchronous scheduling under concurrent load, no spec decode needed; answers come back as stutter (`1, 22,,  333,,`), HTTP 200, nothing logged. Workaround: keep async scheduling on (the default). State: open; fix [PR #72920](https://github.com/vllm-project/vllm/pull/72920) open, an independent reproduction got 15/240 wrong answers without it and 0/480 with it; the PR applies cleanly to the v0.35.0 tag.
- **[#72876](https://github.com/vllm-project/vllm/issues/72876) — API server stalls for tens of seconds**: no request gets tokens and `/health` and `/metrics` stop answering, so liveness probes can restart the pod. Trigger: a prompt that ends in special tokens (e.g. a chat message with the image last) or in an incomplete UTF-8 character, then output tokens that produce no text; `FastIncrementalDetokenizer` decodes the whole prompt again on each such token. CPU-side, so every GPU and model is affected. No upstream workaround. State: open, no fix PR yet (the reporter has one ready); `vllm/v1/engine/detokenizer.py` at the v0.35.0 tag is identical to the `main` file the report traced.
- **[#72665](https://github.com/vllm-project/vllm/issues/72665) — repeated image requests re-run the vision encoder** since the default `--block-size` became 64 in v0.34.0 (#63231). With a short text tail the prefix-cache hit stops inside the image, the encoder runs again and its cache has usually evicted the image: reporter measured a second pass of 10.1 s at block size 64 vs 0.2 s at 16 (Qwen2.5-VL-3B, 32 images). Workaround: `--block-size 16` for multimodal serving with repeated images (re-check other block-size constraints), or a larger encoder cache. State: open, no fix PR; confirmed at the v0.35.0 tag (default 64; the scheduler runs the encoder for any image not fully inside the computed prefix and not in the encoder cache).
- **[#73049](https://github.com/vllm-project/vllm/issues/73049) — P/D handoff waits one extra prefill step** with `MooncakeConnector` or `NixlPushConnector` when `PP >= 2` or `--async-scheduling` is on (the default): the producer's KV transfer starts a step late, adding about 450-2,085 ms to TTFT on 8K-32K prompts. Trigger: disaggregated prefill with a push-style connector and TTFT above prefill time plus transfer time. No flag removes it without giving up async scheduling; measure that trade with `--no-async-scheduling` on the producer only if TTFT is the SLO. State: open; fix [PR #69857](https://github.com/vllm-project/vllm/pull/69857) open.

### v0.33.0 only: MoE decode slower on pre-Hopper GPUs ([#65055](https://github.com/vllm-project/vllm/issues/65055))

- Affects SM80–SM89 (A100, RTX A4000, RTX 4090) with CUDA graphs on; SM90+ and eager mode are unaffected
- MoE top-k gating is launched with a PDL attribute on every arch (#59737); below SM90 each launch becomes a programmatic edge in the captured graph and slows replay
- Measured on 4× A100, 512-expert MoE, TP4 + EP, concurrency 16: per-request decode −9.6% and −8.1% against the commit before #59737
- **Fixed in v0.34.0** by #65059 (merged 2026-11-02, issue closed `COMPLETED` the same day). On pre-Hopper MoE use v0.34.0 or v0.32.0, not v0.33.0

### v0.26.0 → v0.29.0+ MiniMax-M2.7 TP4+EP decode regression ([#63705](https://github.com/vllm-project/vllm/issues/63705)) — open, cause not isolated

- 4× H100, TP=4 + `--enable-expert-parallel`, concurrency 8, 2048 in / 1024 out
- Mean TPOT 14.71 ms on v0.26.0 → 18.05 / 18.82 / 17.96 ms on v0.29.0 / v0.31.0 / v0.32.0; total throughput 1568 → 1288 / 1237 / 1294 tok/s. TTFT unchanged — decode only
- Two defaults changed in that window: FlashInfer all-reduce for the TP group (#52998) and Model Runner V2 for MoE (#53183)
- The regression may be image-specific: on pip installs (4× H100, TP4 + EP, concurrency 8) v0.29.0 ran ~8% faster than v0.26.0, `VLLM_ALLREDUCE_USE_FLASHINFER=0` returned v0.29.0 to v0.26.0 speed, and the V2 runner toggle changed nothing. Compare the official image against a pip install before bisecting
- **Bisect** with `VLLM_ALLREDUCE_USE_FLASHINFER=0` on the same benchmark. `VLLM_USE_V2_MODEL_RUNNER=0` was the second toggle up to v0.33.0; from v0.34.0 any value but `1` fails startup. No fix has shipped through v0.35.0; a third-party 4× H100 run could not reproduce it on pip installs (2026-11-10)

### v0.24.0–v0.33.x on Model Runner V1: structured-output decode ~2× slower ([#62442](https://github.com/vllm-project/vllm/issues/62442)) — open

- Introduced by #45424 (first release v0.24.0); the reporter attributes it to a ~12 MB staging allocation in `apply_grammar_bitmask` on every structured decode step
- Reporter's workload: 233 req/min on v0.21.0 → 120–121 on v0.24.0 and v0.28.0; reverting that staging change on v0.28.0 gives 242. `OMP_NUM_THREADS=4` and the worker thread fix (#49919) do not recover it
- The cited allocation is in the Model Runner V1 `apply_grammar_bitmask` (`vllm/v1/structured_output/utils.py`); the Model Runner V2 version copies into a preallocated device buffer, and v0.34.0 removes the V1 function with the V1 runner. Fix PR #62485 is open and unmerged (2026-12-08); the reporter's last comment says the V2 runner does not exercise the path. On v0.24.0–v0.33.0 with V1 (V2 is the default for all models from v0.29.0), and before upgrading a grammar- or JSON-schema-heavy service, benchmark with a structured-output workload, not plain chat

### v0.14.0 → v0.15.1 MiniMax latency regression ([#35048](https://github.com/vllm-project/vllm/issues/35048))

- Model: MiniMax-M2.1 / M2.5
- Median latency **+24%**, P95 TTFT **+73%** (95.9s → 118.9s)
- Throughput 41.7 → 33.6 tok/s per user
- System-wide throughput unchanged — V1 compensates with more concurrent requests at the expense of per-user latency
- **Workaround:** stay on v0.14.0
- **Status 2026-09-15: CLOSED `NOT_PLANNED` 2026-07-22 by the inactivity bot, with no linked fix.** This is the abandonment a previous pass predicted, not a resolution — the regression is unaddressed and the workaround stands.

### v0.13.0 → v0.14.0rc2 GLM-4.7-GPTQ-Int4 MTP regression ([#32547](https://github.com/vllm-project/vllm/issues/32547))

- 96 tps → 87 tps
- Only affects MTP (speculative decoding) path
- **Bot-closed `NOT_PLANNED` 2026-07-22, no fix** — re-measure MTP throughput on your build

### v0.9.0.1 → v0.10.0 scheduler regression ([forum](https://discuss.vllm.ai/t/performance-degradation-report-0-9-0-1-vs-0-10-0/1368))

Fixed by enabling `--async-scheduling` in newer versions. If on v0.10+ and seeing throughput drop vs v0.9.0.1, verify async scheduling is actually enabled.

### DeepGEMM M<128 removal → H200 TTFT regression ([#28882](https://github.com/vllm-project/vllm/issues/28882)) — **NOT FIXED; bot-closed 2026-04-21**

Between commits `d83f3f7` and `5a84b76`, the DeepGEMM MoE M<128 restriction was removed. Forces Triton fallback in low-concurrency cases:

- **H200 DeepSeek-R1 EP at concurrency ≤8: 1.5× worse TTFT**
- **Issue closed 2026-04-21 by `github-actions[bot]`** under a `stale` label, `state_reason: not_planned`, with a comment thread consisting of exactly two bot messages and no linked PR. Re-probed 2026-09-15. **Nothing was fixed** — the earlier "FIXED" reading came from the closure alone.
- **Keep the workaround**: `VLLM_MOE_USE_DEEP_GEMM=0` + FlashInfer FP8. Do not drop it on the strength of the closed state; measure TTFT at concurrency ≤8 on your own build first.

### v0.30.0: DeepGEMM build source moved to the vLLM fork ([#56876](https://github.com/vllm-project/vllm/pull/56876))

Building DeepGEMM from source (`tools/install_deepgemm.sh`, `cmake/external_projects/deepgemm.cmake`) now clones **`github.com/vllm-project/DeepGEMM.git`** at a pinned commit, not `deepseek-ai/DeepGEMM.git`. The fork carries upstream 2.8.0 plus vLLM's SM120 and SM90 paged-MQA ports, and the same PR changed the Mega MoE call convention. Vendoring upstream `deepseek-ai/DeepGEMM` directly (or an old `DEEPGEMM_SRC_DIR` checkout) after upgrading to v0.30.0 can build against the wrong ABI — rebuild from the vLLM fork.

**v0.33.0 removes `tools/install_deepgemm.sh`** (#61265). DeepGEMM is built and bundled by the wheel's CMake step (`vllm/third_party/deep_gemm`); a build script or recipe that still calls the installer fails on a v0.33.0 checkout — drop the call and install the vLLM wheel instead.

### v0.30.0: DCP now needs opt-in attention-backend support ([#55780](https://github.com/vllm-project/vllm/pull/55780))

`AttentionImplBase.supports_dcp` default flipped `True` → `False` (`vllm/v1/attention/backend.py`). Only FlashAttention, FlashInfer, and the MLA backends (Cutlass/FlashAttn/FlashInfer/FlashMLA/FlashMLA-Sparse/ROCm-AITER/Tokenspeed/Triton-MLA) explicitly re-declare `supports_dcp = True`. **ROCm standard attention, plain Triton attention, FlexAttention and TurboQuant now fail at backend selection** under `--decode-context-parallel-size > 1` instead of silently running unsupported. Fix: switch to a declared-DCP backend, or drop DCP on those backends.

### v0.19.0rc1 FLUX.1-dev regression ([vllm-omni #2730](https://github.com/vllm-project/vllm-omni/issues/2730))

Not vLLM core but documented here for operators running vllm-omni diffusion: FLUX.1-dev generated incorrect images (T5 text encoder). **Fixed by vllm-omni PR #2760 (merged 2026-04-24)** — upgrade vllm-omni rather than pinning v0.18.0. See `vllm-omni` skill.

### Preempt/resume thrashing ([#25538](https://github.com/vllm-project/vllm/issues/25538))

Insufficient token budget at resume triggers immediate re-preemption. Cycles worsen under load. Mitigations: raise `--max-num-batched-tokens`, raise `--watermark` to hold KV headroom at admission, or reduce `--max-num-seqs` to reduce competition. (`--swap-space` was the recorded mitigation here and no longer exists — see `scheduler-and-compile.md`.)

**#25538 now shows `CLOSED` / `NOT_PLANNED` (2026-02-26) — closed by the
inactivity bot, not by a fix.** The mitigations above are still the answer.

### Garbage `!!!` output — **two different root causes, don't stop at the first**

`!!!!!!` in generated text means NaNs reached the sampler. It is a *symptom*,
not a bug ID, and it has been produced by at least two unrelated defects. A
deployment hitting it in 2026-07 is far more likely to be the second one, so
matching on the symptom and concluding "fixed in January" is the trap.

| # | Root cause | Trigger | Status |
|---|---|---|---|
| [#29539](https://github.com/vllm-project/vllm/issues/29539) | CUDA-graph NaN under `FULL_AND_PIECEWISE` | certain compilation-config combinations | **CLOSED 2026-01-07 — genuinely fixed** ("NaN issue fixed, closing now") |
| [#48324](https://github.com/vllm-project/vllm/issues/48324) → [PR #48330](https://github.com/vllm-project/vllm/pull/48330) | Fused FlashInfer **allreduce + RMSNorm + static-quant** matching a *mixed-dtype* graph: BF16 residual stream against the FP32 weight that Gemma/Qwen-style `weight.float() + 1.0` produces | **NVFP4 model, multi-GPU** (allreduce fusion is default since v0.19.0). Reproducer: `nvidia/Qwen3.6-27B-NVFP4` | fixed in **v0.25.1** (2026-07-14); **v0.25.0 and earlier are exposed** |

Triage order: if the deployment is NVFP4 + multi-GPU, upgrade to ≥ v0.25.1
first — that is the live one. The `PIECEWISE` downgrade
(`--compilation-config '{"cudagraph_mode":"PIECEWISE"}'` or `-O1`) is the
workaround for the #29539 class and remains a useful bisection step, but it
will not fix the fusion bug. See `vllm-nvidia-hardware` §6 for the full
allreduce-fusion detail.

## Vendor quirks

### AMD MI300X

| Issue | Details |
|---|---|
| `VLLM_ROCM_USE_AITER_FP4BMM=True` default crash | MI300X gfx942 has no FP4 hardware. Regression from Jan 15 2026 commit `8c11001`. [#34641](https://github.com/vllm-project/vllm/issues/34641) — **closed 2026-05-28**. Legacy workaround for pre-fix builds: `VLLM_ROCM_USE_AITER_FP4BMM=False`; upgrade clears it |
| AITER FP8/FP4 BMM re-quantizes MLA `kv_b_proj` online, whatever precision the checkpoint asked for | ≤ v0.32.0 with `VLLM_ROCM_USE_AITER=1`: both `VLLM_ROCM_USE_AITER_FP8BMM` and `VLLM_ROCM_USE_AITER_FP4BMM` default `True`. Symptom: long-context repetition loops, MTP acceptance near 0% on MXFP4 MLA checkpoints. Set both to `0` on those builds. **v0.33.0 defaults both to `False`** (#53123) — MLA decode on ROCm moves to the BF16 BMM path, so re-benchmark; opt back in with `=1` only after checking long-context output |
| FP8 **slower** than BF16 in steady-state decode | Large MoE (GLM-4.7, MiniMax-M2.1). Counter-intuitive but reproducible. [#31475](https://github.com/vllm-project/vllm/issues/31475) — **now `CLOSED` / `NOT_PLANNED` (2026-06-09), closed by the inactivity bot with no fix.** Still benchmark FP8 against BF16 on MI300X rather than assuming FP8 wins |

### AMD MI325X

- Qwen2.5-VL silent 100× slowdown: MIOpen 3D conv "invalid configuration argument". [pytorch #169857](https://github.com/pytorch/pytorch/issues/169857) — **closed 2026-07-23**: naive-solver fix ships in ROCm 7.12.0; the GEMM search-cutoff fix ships in ROCm 7.13.0 behind `MIOPEN_SEARCH_CUTOFF=ON`. Upgrade ROCm instead of patching MIOpen.

### Huawei Ascend 910B (vllm-ascend)

| Issue | Details |
|---|---|
| vllm-omni fails to start on NPU 910B | [vllm-omni #2898](https://github.com/vllm-project/vllm-omni/issues/2898) — config, not a regression: use `ASCEND_RT_VISIBLE_DEVICES` (plural), give Qwen3-Omni ≥3× 64 GB NPUs, and set `--dtype`/`--max-model-len`/`-tp` in the stage YAML — multi-stage omni ignores them on the CLI |
| 8× 910B serving Qwen3.5-122B-A10B hangs at 8% | running_reqs peaks at ~60 (below configured concurrency), KV drops to 0. [forum](https://discuss.vllm.ai/t/on-8-card-ascend-910b-with-vllm-serving-qwen3-5-122b-a10b-the-client-freezes-at-8-progress-when-running-accuracy-test-as-the-server-stops-receiving-new-requests-after-running-reqs-and-kv-cache-fall-to-0/2538) |
| Async scheduling precision bug on v0.11.0rc2 | [vllm-ascend #4649](https://github.com/vllm-project/vllm-ascend/issues/4649) — **fixed, closed 2026-03-13**. Upgrade vllm-ascend rather than disabling async-sched |
| HunyuanVideo 1.5 `mindiesd` flash-attn shape | [vllm-omni #2880](https://github.com/vllm-project/vllm-omni/issues/2880) |

### Intel XPU

- torch-xpu 2.6 / ipex-xpu 2.6 oneapi dep conflict — fixed in ipex-xpu 2.7.
- [#28362](https://github.com/vllm-project/vllm/issues/28362): vLLM won't start on Intel 125H Arc — closed `NOT_PLANNED` 2026-03-12 with no fix.

### FlashInfer backend auto-select bugs

- Hopper FP8 MoE: auto-picks FLASHINFER_CUTLASS when DEEPGEMM would win. [#34249](https://github.com/vllm-project/vllm/issues/34249). Override with `VLLM_USE_DEEP_GEMM=1`.
- NVFP4 MoE on SM120 (RTX PRO 6000 Blackwell): the request for a backend-selection override was **answered, not just closed** — [#38971](https://github.com/vllm-project/vllm/issues/38971) closed 2026-04-05 with *"`--moe-backend` is what you looking for"*. Use that flag rather than hunting for an env var. (v0.25.0 also added `skip cooperative top-K on SM120`, #47164.)
- FlashInfer TRTLLM on SM103 (GB300) hangs on ≥0.6.7. See `vllm-nvidia-hardware` skill. Pin older FlashInfer or use non-TRTLLM backend.

## Published benchmark discrepancies

### SemiAnalysis InferenceMAX / InferenceX

- "tokens-per-MW" metric reported as "generated tokens" but includes processed+generated. [InferenceX #293](https://github.com/SemiAnalysisAI/InferenceX/issues/293) — corrected in the article (2025-12-07); check which revision a quoted number came from.
- Per-GPU disagg throughput comparisons are not apples-to-apples with standard multi-GPU. [#299](https://github.com/SemiAnalysisAI/InferenceX/issues/299) — maintainers declined (2026-03-23): they keep averaging prefill/decode over the GPUs doing each phase. Normalise yourself before comparing.

### Wide-EP throughput numbers

- vLLM Wide-EP H200 blog: 2.2k tok/s/GPU.
- LMSYS EP72 decode on H100: ~22k tok/s/node (= 2.75k tok/s/GPU).
- **Not directly comparable** — different hardware, configs, ISL/OSL mixes.

### async-scheduling default-on timeline

PRs to know:
- [#27614](https://github.com/vllm-project/vllm/pull/27614) — default-on landing
- [#28250](https://github.com/vllm-project/vllm/pull/28250) — follow-up fixes
- [#27679](https://github.com/vllm-project/vllm/issues/27679) — Async Scheduling umbrella tracker (PP, struct-out, spec-dec, MM) — **CLOSED 2025-12-29**, all sub-PRs merged. Verified 2026-04-24.
- [#31679](https://github.com/vllm-project/vllm/issues/31679) — Qwen3-VL + async-sched — **CLOSED 2026-01-07**.

For deployments mixing spec-dec + async-sched with post-upgrade perf drop, verify [#24799](https://github.com/vllm-project/vllm/pull/24799) and [#29821](https://github.com/vllm-project/vllm/pull/29821) fixes landed in the running version.

## Execution-path changes by minor, v0.22.0 → v0.35.0

Execution-path changes across these minors. These move the baseline a re-tune is
measured against — re-benchmark across any of these boundaries rather than
comparing to numbers taken before them.

**v0.34.0 → v0.35.0:**

- **`--all2all-backend` defaults to `auto`**: `flashinfer_nvlink_one_sided` on GB200 / GB300 / VR200 and on one-node x86 HGX B200 / B300 with EP (BF16/FP16, ModelOpt NVFP4 or 128×128 block FP8, no LoRA), `allgather_reducescatter` elsewhere (#54268) → `moe-and-ep.md` §all2all backends. Bisect EP throughput or accuracy shifts with `--all2all-backend allgather_reducescatter`.
- **PP>1 stage handoff uses copy engines** when every rank supports them (#65896, #66677); `VLLM_PP_TRANSPORT=nccl` restores NCCL. PP prefill chunks are sized by `--pp-microbatch-min-tokens` (4096).
- **DBO under pure TP** (#63483): `--enable-dbo` with TP>1, one DP rank and no EP now overlaps all-reduces (`--dbo-schedule all-reduce-overlap`); it was rejected before.
- **Lookahead block hashes are the only EAGLE/MTP prefix-cache mode** (#66234): the earlier alternative is gone; connectors without lookahead-hash support log a warning and may lose spec-decode acceptance. Re-measure acceptance with a KV connector.
- **`--async-scheduling-depth`** (#64145, default 2) and `--max-async-kv-loads-per-step` are new scheduler knobs → `scheduler-and-compile.md`.
- **Python 3.14 and CUDA 13.2.1 images** (#68457, #55387; NCCL 2.31.2, `flashinfer-python` 0.7.6.post1, `compressed-tensors` 0.20.1): rebuild every compile cache and any mounted site-packages.
- **AOT compile / mega-artifact torch-version gates removed**; `torch` stays 2.14.0.
- **Embedding and `lm_head` LoRA are opt-in** (`--lora-enable-vocab-modules`, #69354).
- **Removed:** `--mamba-cache-mode`, `--disable-cascade-attn`, `--log-config-file`, `VLLM_ENABLE_PREGRAD_PASSES`, the lm-format-enforcer structured-output backend, Mamba1 / Jamba, DBRX, TeleChat2/3, TeleFLM, OpenPangu-VL, JinaEmbeddingsV5Model; `CompilationConfig.cudagraph_copy_inputs` is a no-op. Strip them from recipes before the upgrade; a flag that parses nowhere fails startup.
- **Open since v0.34.0, unchanged:** extensible-KV-cache decode slowdown on ROCm RDNA (#69742: `GPU_MAX_HW_QUEUES=1` removes it per a commenter, or `--no-enable-extensible-kv-cache`); default `max_num_seqs` 1024 at very long `max_model_len` (#72161).

**v0.33.0 → v0.34.0:**

- **Model Runner V1 removed** (#63373). `VLLM_USE_V2_MODEL_RUNNER` set to anything but `1` fails startup (`1` only warns); a recipe carrying `=0`, the V1 logits-processor API, the `custom_class` speculative method, `disable_padded_drafter_batch` or PP with `external_launcher` fails or is rejected.
- **Extensible KV cache is on by default on CUDA and ROCm** (#56492): the cache is sized from memory free after warmup and graph capture, `gpu_memory_utilization` resolves to 1.0 when unset, and the cache is larger (release note: MiniMax-M3 on H200 433k → 672k tokens) while per-token decode latency can rise on some models (release note: TPOT +6–18% on some H200 models at concurrency 128). Bisect a decode regression with `--no-enable-extensible-kv-cache`; remove carried-over `--gpu-memory-utilization 0.9`.
- **Default `--block-size` is 64, was 16** (#63231); a backend's preferred size still overrides it (ROCm paged attention keeps 16) and an explicit value wins. Re-measure prefix-cache hit rate.
- **CUDA graph capture sizes split** into prefill (token) and decode (request) sets, wider on SM100 (#63406) → `scheduler-and-compile.md` §Default bucket list. Startup time and graph memory on B200/B300/GB200 move.
- **Sparse-MLA prefill is token-sharded under TP by default** (#63956) → `moe-and-ep.md` §DeepSeek-V3.2 FlashMLA-Sparse warning.
- **Best-effort NUMA binding is on by default** (#61258): spawned workers bind to GPU-local CPUs when the host supports it; `--no-numa-bind` disables it. Re-benchmark host-bound decode.
- **EPLB `num_redundant_experts` unset defaults to the minimum valid value** (#30614), was 0.
- **Pre-Hopper MoE decode regression of v0.33.0 fixed** (#65059).
- **Removed:** Marlin W4A8 paths and `VLLM_MARLIN_INPUT_DTYPE` (setting it fails startup; use `--quantization humming` with `VLLM_HUMMING_INPUT_QUANT_CONFIG`), QuTLASS / `fp_quant`, ROCm 7.2 wheels and images (ROCm 10.0 only). `huggingface_hub >= 2.0.0` is required.

**v0.32.0 → v0.33.0:**

- **torch 2.14.0 / torchvision 0.29.0 / Triton 3.8.0** (#52183), and release wheels and images are **CUDA 13.0 only** (#62575). Rebuild any pre-baked compile cache; a manifest pinned to a `-cu129` image tag has no v0.33.0 image to pull.
- **DeepEP v2 decode fuses globalize + align + sort into one launch** (#53911) on the CUDA Humming path under CUDA-graph decode: 1.14–1.36× on that chain at ≤ 64 tokens, up to 2.01× at 256, measured on H200 EP32. DeepEP-v2 decode baselines from ≤ v0.32.0 are not comparable.
- **Sparse MLA decode on Blackwell prefers the FA4 backend at ≤ 16 query heads per rank** (BF16 KV cache; #55866) → `moe-and-ep.md` §DeepSeek-V3.2 FlashMLA-Sparse warning.
- **NIXL connectors require NIXL ≥ 1.5.0** (#61032) — the worker refuses to start on older NIXL. Upgrade NIXL in the image before the vLLM bump.
- **Ray compiled-graph executor removed** (#61712, #62228). `--distributed-executor-backend ray` now always runs the MQ-based `RayExecutorV2`; `VLLM_USE_RAY_V2_EXECUTOR_BACKEND` and the three `VLLM_USE_RAY_COMPILED_DAG_*` / `VLLM_USE_RAY_WRAPPED_PP_COMM` env vars are gone and ignored with only an unknown-variable warning.

**v0.30.0 → v0.32.0:**

- **Compile-pass sequence parallelism + AsyncTP removed** (#60517, v0.32.0). They were on by default at `-O2` for dense models with TP>1 (above a hidden-size threshold), so dense TP throughput can move across this upgrade with nothing changed. `pass_config` keys `enable_sp`, `fuse_gemm_comms`, `sp_min_token_num` now fail config validation — delete them. Model-level MoE SP is unaffected.
- **DeepEP v2 auto-selects hybrid NVLink+RDMA by default** (#57991, v0.32.0); `VLLM_DEEPEP_V2_ALLOW_HYBRID_MODE=0` restores direct mode (RDMA straight to every off-node rank, no NVLink relay). Multi-node on the stock image fails at startup under the new default — `moe-and-ep.md` §DeepEP all-to-all.
- **`--max-num-active-seqs`** (#56758, v0.31.0) caps RUNNING admission without shrinking `max_num_seqs`-sized runner buffers and graphs.
- **`max_num_seqs` not a multiple of 8 hit a max-load throughput cliff before v0.31.0** (#57355) — on older builds round it to a multiple of 8.
- **`VLLM_ENGINE_ITERATION_TIMEOUT_S` removed** (#59781, v0.32.0) — it was already dead; drop it from manifests.

**v0.27.0 → v0.29.0:**

- **Model Runner V2 is the default for every model from v0.29.0** (#53183), MoE included (a few ROCm models excepted). V1 runs only when a requested feature is unsupported on V2 — startup logs `Model Runner V2 does not yet support …; using the V1 model runner instead`. `VLLM_USE_V2_MODEL_RUNNER=0` forces V1 for bisection.
- **FlashInfer all-reduce is on by default for TP CUDA groups from v0.29.0** (#52998) → `distributed.md`.

**v0.26.0 → v0.27.0 (the flag-surface window — these break configs, not just numbers):**

- **`--max-num-partial-prefills` / `--max-long-partial-prefills` removed**
  (#49244, v0.27.0). A recipe carrying them no longer starts. They were V0
  fields the V1 oracle already rejected, so nothing was lost.
- **First-request compilation stalls are gone.** FA4 JIT warmup infrastructure
  (#47451) plus runner-owned Triton kernel warmup before the first request
  (#49903). A pre-v0.27.0 TTFT baseline that swallowed a cold JIT is not
  comparable to one taken after.
- **torch 2.13.0 / torchvision 0.28.0** (#48155, upstream-flagged as a breaking
  environment change). Both AOT-compile gates are now satisfied by default, so
  AOT and the mega-artifact are on unless explicitly disabled.
- **Startup validation got stricter** and now fails fast instead of dying later:
  `/dev/shm` too small for the shm ring buffer (#48879), cgroup memory limits
  respected on all platforms (#49966), incompatible nested runtime overrides
  rejected (#49247), DCP topology validation (#49777), better data-parallel
  launch validation (#49124). Configs that "worked" by accident will now refuse
  to boot — that is the fix, not a regression.
- **`stream_interval` is a per-request sampling param** (#49754), so one
  interactive client no longer forces `N=1` server-wide.
- **`FusedMoE` renamed `FusedMoEFactory`** (#44941) — matters only to code that
  imports it; no operator-facing flag changed.

**v0.22.0 → v0.25.1:**

- **Model Runner V2 became the default execution path, in three steps.**
  Qwen3 (v0.22.0) → **+ Llama and Mistral dense models** (#43458, v0.23.0) →
  **all dense models** (#44443, v0.25.0). MRv2 also gained a FlashInfer sampler
  (#42472), breakable CUDA graphs (#44050), pipeline-parallel bubble
  elimination (#42187), and full-CUDA-graph-compatible dynamic speculative
  decoding (#45953). A throughput figure measured on a pre-MRv2 build is not
  comparable to one taken after the switch for the same model.
- **DeepEP v2 replaced v1** (#41183, v0.24.0), with follow-on token-bound and
  topk-index fixes (#46404, #46432).
- **Async EPLB is on by default** (#43219, v0.23.0). v0.24.0 then made
  NCCL-based EPLB **rejected** in combination with async EPLB (#44978) — a
  config that used to start will now fail fast.
- **Sequence parallelism no longer requires DP** (#47070, v0.25.0),
  +1.9–5.0% E2E throughput — a lever that was previously unavailable in
  non-DP deployments.
- **`CUDA_VISIBLE_DEVICES` is no longer set internally**; use the new
  `device_ids` argument (#45026, v0.24.0). Device-pinning wrappers need review.
- **PagedAttention was removed entirely** (#47361, v0.25.0).
- **The Transformers modeling backend is now as fast as native vLLM**
  (#47187, v0.25.0) — the historical "always convert to a native
  implementation for speed" reflex is worth re-testing.
- Notable kernel wins if hunting single-digit percentages: batch-invariant
  Cutlass FP8 **+28.9% E2E** (#40408, v0.22.0), CutlassFP8 padding
  pre-processing **+13.5% TTFT** (#42651), SM90 CUTLASS FP8 odd-M `swap_ab`
  **180–290% kernel** (#44572, v0.24.0), reduce-scatter MoE all-reduce
  +3.1–3.2% E2E (#46635, v0.25.0).

## Defensive upgrade checklist

Before bumping vLLM version:

0. **Diff the flag surface, not just the release notes.** Removed flags are a
   hard startup failure, and the notes rarely mention a knob that died three
   minors ago. `git diff v<current>..v<target> -- vllm/config/ vllm/engine/arg_utils.py`
   and grep your own serve args against it. v0.27.0 alone removed
   `--max-num-partial-prefills` / `--max-long-partial-prefills`; v0.32.0 removed
   `pass_config.enable_sp` / `fuse_gemm_comms` / `sp_min_token_num` and
   `VLLM_ENGINE_ITERATION_TIMEOUT_S`; v0.33.0 removed the Ray compiled-DAG env vars
   and `tools/install_deepgemm.sh`; v0.34.0 removed `VLLM_USE_V2_MODEL_RUNNER` and
   `VLLM_MARLIN_INPUT_DTYPE` (both fail startup). Also diff `vllm/envs.py` — most
   removed env vars are ignored with only an `Unknown vLLM environment variable`
   warning, so a dead setting does not announce itself.
1. `git log v<current>..v<target> -- benchmarks/` in the vLLM repo — any new benchmark_moe.py changes?
2. Check release notes for the deployed model family — DeepSeek-V3.2 / Qwen3-MoE / Kimi-K2 / Llama-4 all have fresh-release recipes that may change.
3. Clear `$VLLM_CACHE_ROOT/torch_compile_cache` — stale cache is the single most common upgrade-break.
4. Re-run `auto_tune.sh` for `max_num_seqs × max_num_batched_tokens` — defaults can shift.
5. Run `benchmark_moe.py --tune` if MoE — new kernels may have landed.
6. Verify `/metrics` numbers match pre-upgrade for the same workload before flipping production.
7. Test prefix-cache hit rate hasn't regressed.
8. If on vllm-ascend, pin to last-known-good version.
