# KV-cache quantization

Separate CLI axis from weight quant. `--kv-cache-dtype` + optional pre-calibrated
scales in the model checkpoint. Source of truth:
[`vllm/config/cache.py`](https://github.com/vllm-project/vllm/blob/v0.35.0/vllm/config/cache.py) — grep the `CacheDType = Literal[...]` block rather than a line range (23 entries at v0.35.0; platform backends can register more through `register_kv_cache_dtype`) — and
[`vllm/model_executor/layers/quantization/kv_cache.py`](https://github.com/vllm-project/vllm/blob/main/vllm/model_executor/layers/quantization/kv_cache.py) (loading + scale handling).

## Table of Contents

- [Dtype options](#dtype-options)
- [Base method](#base-method)
- [Calibrating scales (pre-compute)](#calibrating-scales-pre-compute)
- [Dynamic (per-token-head) path](#dynamic-per-token-head-path)
- [`--calculate-kv-scales` (DEPRECATED v0.19)](#--calculate-kv-scales-deprecated-v019)
- [FNUZ adjustment (AMD)](#fnuz-adjustment-amd)
- [Attention backend × KV dtype matrix](#attention-backend--kv-dtype-matrix)
- [Known landmines](#known-landmines)
- [Roadmap items (feature requests)](#roadmap-items-feature-requests)
- [External](#external)

---

## Dtype options

| Dtype | Semantics | Hardware | Scales |
|---|---|---|---|
| `auto` | Match weight dtype; DeepSeek-V3.2, (v0.32.0+, SM100) GLM-5.x `GlmMoeDsaForCausalLM` and (v0.33.0+, SM100) GLM-5.3-Flash `Glm5NextForCausalLM` / `Glm5NextForConditionalGeneration` resolve it to FP8; Mistral Large 4 (v0.34.0+) resolves it to `fp8_ds_mla` (`fp8` on ROCm) when the checkpoint declares `fp8_kv_cache` — set `bfloat16` to opt out. v0.34.0+: a GLM-5.x speculative draft inherits the target's FP8 KV dtype (#65198); a GLM-5.3-Flash draft other than `mtp` / `dspark` keeps `auto` through v0.34.0; v0.35.0 lets a `dflash` draft inherit FP8 as well (#66292) | All | — |
| `float16` / `bfloat16` | No quant | All | — |
| `fp8` | Alias for `fp8_e4m3` | SM89+ | Loaded from checkpoint (`k_scale`, `v_scale`) |
| `fp8_e4m3` | Standard E4M3 | SM89+ | Loaded |
| `fp8_e5m2` | IEEE 754 E5M2 (ROCm-oriented) | SM89+ | Loaded |
| `fp8_inc` | Intel path | HPU | — |
| `fp8_ds_mla` | DeepSeek MLA-specific | SM89+ | — |
| `nvfp4_ds_mla` | Sparse-MLA NVFP4 NoPE + FP8 RoPE (FlashMLA sparse) | SM100 only | — |
| `int4_per_token_head` | Dynamic INT4 per (token, head) | FlashInfer / XPU | Computed in-kernel. Non-power-of-two head sizes work from v0.32.0 (#56198); verify kernel support for your backend before relying on it |
| `int8_per_token_head` | Dynamic INT8 per (token, head) | FlashInfer / XPU | Computed in-kernel — no checkpoint scales needed |
| `fp8_per_token_head` | Dynamic FP8 per (token, head) | FlashInfer / TRTLLM | Computed in-kernel |
| `turboquant_k8v4` | FP8 K + 4-bit V | SM89+ | Hadamard rotation, no checkpoint scales |
| `turboquant_4bit_nc` | 4-bit K + 4-bit V + NC | SM89+ | Hadamard |
| `turboquant_k3v4_nc` | 3-bit K + 4-bit V + NC | SM89+ | Hadamard |
| `turboquant_3bit_nc` | 3-bit K + 3-bit V + NC | SM89+ | Hadamard |
| `ultraquant_4bit` | FP4 E2M1 codes + UE8M0 per-32 scales, Hadamard-rotated K; ~2× FP8 density (v0.32.0, #57057) | ROCm only | No checkpoint scales |
| `octave_k3v4` | 3-bit K (four rotated 64-dim blocks) + 4-bit V, 3.88 bits/value (v0.33.0, #59774) | ROCm RDNA3 / CDNA3, `ROCM_OCTAVE`; head size 256 with 64 rotary dims only; v0.35.0 adds RDNA4 gfx1200 / gfx1201 (native HIP kernels, #67844) | fp16 scales stored in the slot |
| `octave_k3v3` | 3-bit block K + 3-bit V, 3.38 bits/value | same | same |
| `octave_k3v3_compact` | 3-bit K rotated over all 256 dims + 3-bit V, 3.06 bits/value | same | same |
| `nvfp4` | **Shipped — no longer roadmap** | FlashInfer: SM100 (TRTLLM); SM80 / SM90 / SM12x via the FA2 path from v0.32.0 (#46963, #60620; XQA decode on SM12x, #60452) — rejected at head size 64 and with attention sinks | Shipped v0.21.0 ([#40177](https://github.com/vllm-project/vllm/pull/40177)); `kv_cache_dtype_skip_layers` sliding window from v0.25.0 ([#42890](https://github.com/vllm-project/vllm/pull/42890)) |
| `mxfp4_mla` | MXFP4 NoPE latent (256 B of E2M1 codes + 16 inline E8M0 scales per 512-wide latent, 272 B per token vs 1024 B BF16, 3.76× capacity); v0.35.0, #60321 | ROCm AITER sparse MLA, rope-free latents (GLM-5.3-Flash) | Computed at write time |
| `nvfp4_4over6` | NVFP4 layout; picks max/6 or max/4 scale per 16 values by squared reconstruction error | FlashInfer SM100 (TRTLLM) only — the FA2 path accepts plain `nvfp4` only | Computed at write time |

## Base method

`BaseKVCacheMethod` (`kv_cache.py`) — parameters: `k_scale`, `v_scale`, `q_scale`, `prob_scale`. Loaded from checkpoint or computed.

Extensions:
- `Fp8KVCacheMethod` (`fp8.py`) — standard FP8 path.
- `ModelOptFp8KVCacheMethod` (`modelopt.py`) — ModelOpt calibrated scales.

Validation: `CacheConfig._validate_cache_dtype` (`vllm/config/cache.py`) rejects unknown dtypes; each attention backend's `supports_kv_cache_dtype()` decides the rest.

## Calibrating scales (pre-compute)

llm-compressor recipe (tensor-level; on MLA layers vLLM ≤ v0.35.0 ignores ModelOpt-stored scales and loads compressed-tensors ones only for Kimi-K2.5 / K2.6 — landmine 12):

```python
recipe = QuantizationModifier(
    targets="Linear",
    scheme="FP8_DYNAMIC",
    ignore=["lm_head"],
    kv_cache_scheme={
        "num_bits": 8, "type": "float", "strategy": "tensor",
        "dynamic": False, "symmetric": True,
    },
)
```

512 samples, seq 2048, ~35 min H100 for 70B.

Serve: `vllm serve <model> --kv-cache-dtype fp8`.

## Dynamic (per-token-head) path

New in v0.17 ([PR #34281](https://github.com/vllm-project/vllm/pull/34281)). No checkpoint scales; attention kernel computes per-(token, head) scale at write time.

Rules (`kv_cache.py`):
- `k_scale` / `v_scale` forced to 1.0.
- Requires FlashInfer or TRTLLM attention backend.
- Not all models supported — check `kv_cache_uses_per_token_head_scales()`.

Pro: no calibration step, no scale drift across domains.
Con: narrower backend support.

## `--calculate-kv-scales` (DEPRECATED v0.19)

Removed by [PR #37201](https://github.com/vllm-project/vllm/pull/37201). Use pre-calibrated scales or per-token-head dynamic path.

## FNUZ adjustment (AMD)

`kv_cache.py`:

```python
if current_platform.is_fp8_fnuz():
    scale *= 2
```

MI300/MI355X CDNA3/4 required. Handled automatically when platform is detected.

## Attention backend × KV dtype matrix

| Backend | fp8_e4m3 | fp8_e5m2 | int8_per_token_head | nvfp4 | turboquant |
|---|---|---|---|---|---|
| FlashAttention v2 | ✓ | ✓ | ✗ | ✗ | ✗ |
| FlashInfer | ✓ | ✓ | ✓ | ✓ | ✗ |
| FlashInfer Sparse MLA (v0.18+) | ✓ | — | — | — | — |
| TRTLLM (Hopper+) | ✓ | ✓ | ✗ | ✓ | ✗ |
| Triton MLA (v0.18+) | ✓ | — | — | — | — |
| XPU (Intel) | ✓ (incfp8) | ✗ | ✓ | ✗ | ✗ |
| Vanilla (CPU) | ✗ | ✗ | ✗ | ✗ | ✓ |

The FlashInfer `nvfp4` cell is SM100 only on ≤ v0.31.x; v0.32.0 extends it to SM80 / SM90 / SM12x (see the dtype table). Check `FlashInferBackend.supports_kv_cache_dtype()` for the release in hand.

## Known landmines

1. **FP8 KV on MLA multi-turn → garbage** ([#38652](https://github.com/vllm-project/vllm/issues/38652)) — **RESOLVED.** Closed 2026-05-15 with *"Fixed by #37054"* — the same PR already credited in item 5 below. This entry and item 5 were two descriptions of one bug; the blanket "avoid FP8 KV on DeepSeek / GLM-4.5-4.7 / Kimi K2" advice was over-cautious from v0.19 onward. On a current release, FP8 KV on MLA is usable — benchmark it rather than ruling it out. Item 5 has the mechanism.
2. **FP8 KV compile failure SM90 FlashInfer** ([#31843](https://github.com/vllm-project/vllm/issues/31843)) — upgrade FlashInfer to 0.6.6+ (bundled in v0.18+).
3. **`_init_kv_cache_quant` overly broad** ([#39137](https://github.com/vllm-project/vllm/issues/39137)) — fp8_e5m2 gate fired on any quantized checkpoint, blocking legit INT4/NVFP4 loads. Fixed by [PR #45040](https://github.com/vllm-project/vllm/pull/45040), v0.24.0 — upgrade.
4. **Qwen3-MoE k_scale/v_scale load** — fixed in v0.18.0 ([PR #35656](https://github.com/vllm-project/vllm/pull/35656)).
5. **MLA KV scale inconsistency FP8 → gibberish** — fixed v0.19 ([PR #37054](https://github.com/vllm-project/vllm/pull/37054), merged 2026-03-18). Title: *"Fix KV scales inconsistency in fp8 MLA & FlashInfer kv_cache_dtype 'auto' leading to gibberish."* Two causes in one PR: (a) FlashInfer applied `layer._[qkv]_scale` **unconditionally**, even when QKV values were unscaled BF16 — this hit both normal and MLA attention paths under `kv_cache_dtype=auto`; (b) MLA forces K and V to share one quantization scale (the KV latents are joint), so only one of `_k_scale` / `_v_scale` was being handled correctly. **This is also the fix for #38652** (item 1) — upstream confirmed the link on 2026-05-15, roughly two months after the PR merged.
6. **Skip SWA layers with FP8 KV** — added v0.19 ([PR #33695](https://github.com/vllm-project/vllm/pull/33695)).
7. **FlashInfer crash with `kv_cache_dtype_skip_layers`** — fixed [PR #39002](https://github.com/vllm-project/vllm/pull/39002).
8. **TurboQuant crash on A100 with BF16 + FP8 KV** ([#39992](https://github.com/vllm-project/vllm/issues/39992)) — A100 not a production TurboQuant target.
9. **Per-head FP8 KV experimental for checkpointed scales** — use per-token-head dynamic path instead on MLA.
10. **Qwen3.5 FP8 on B200 degraded-accuracy KV** v0.18 ([#37618](https://github.com/vllm-project/vllm/issues/37618)) — fixed v0.19 ([PR #38083](https://github.com/vllm-project/vllm/pull/38083)).
11. **`sleep(level=2)` zeroed compressed-tensors KV-FP8 scales** → NaN logprobs and a wrong first token on the first request after a weights-only reload (the RL weight-sync shape) — fixed v0.32.0 ([PR #57163](https://github.com/vllm-project/vllm/pull/57163)). Other KV quant methods were unaffected. On older releases use `sleep(level=1)` for compressed-tensors FP8 KV checkpoints.
12. **Checkpoint FP8 KV scales never reach these layers — the cache silently runs with `k_scale = v_scale = 1.0`.** Unfixed at v0.35.0 and on `main` except the compressed-tensors MLA half below; upstream reports without maintainer confirmation. Calibrating KV scales buys nothing here until the fix PR is in a release.

    | Attention layer | Checkpoint format | Versions | Issue · fix PR |
    |---|---|---|---|
    | `MLAAttention` — DeepSeek-V2 / V3, Kimi-K2, GLM-4.7-Flash, A.X-K1 | ModelOpt (`kv_cache_quant_algo: FP8`): the scale is renamed to a path MLA does not have. compressed-tensors (`kv_cache_scheme`): MLA gets no KV-cache method | ModelOpt: v0.25.0 – v0.35.0 (v0.24.0 loads them). compressed-tensors: no KV method on `MLAAttention` through v0.34.0 (checked back to v0.32.0); v0.35.0 registers one ([#63097](https://github.com/vllm-project/vllm/pull/63097)) and maps the Kimi-K2.5 / K2.6 q/k/v scale names; for other MLA families check the detect line below | [#65944](https://github.com/vllm-project/vllm/issues/65944) · [#65948](https://github.com/vllm-project/vllm/pull/65948) |
    | Kimi-Linear and Kimi-K3 full-attention layers (`MultiHeadLatentAttention`, CUDA) | ModelOpt and compressed-tensors: the class is neither `Attention` nor `MLAAttention`, so neither config gives it a KV-cache method | ≤ v0.35.0, checked back to v0.32.0 | [#65946](https://github.com/vllm-project/vllm/issues/65946) · [#65950](https://github.com/vllm-project/vllm/pull/65950) |
    | MiniMax-M3 sparse-attention layers (`MiniMaxM3SparseAttention`) | ModelOpt and compressed-tensors: the layer registers default scales and never requests a KV-cache method | ≤ v0.35.0, checked back to v0.32.0 | [#66120](https://github.com/vllm-project/vllm/issues/66120) · [#65950](https://github.com/vllm-project/vllm/pull/65950) |

    - Not affected: a checkpoint whose stored scales are all 1.0; `Attention` layers of that same model.
    - Detect: load log `Found k_scale in the checkpoint (e.g. …self_attn.attn.k_scale), but not found the expected name in the model (e.g. …self_attn.attn.attn.k_scale). k_scale is not loaded.`
    - No flag restores the scales. Where the stored scales differ from 1.0, A/B FP8 KV against `--kv-cache-dtype bfloat16` on the long-context eval before shipping it.
13. **FP8 KV with `--kv-cache-dtype-skip-layers` breaks on the skipped (BF16) layers.** Unfixed at v0.35.0 and on `main`, checked back to v0.32.0; upstream reports without maintainer confirmation.
    - **Silent wrong output — skipped layers on FlashInfer, compressed-tensors checkpoint with a `kv_cache_scheme`** ([#66129](https://github.com/vllm-project/vllm/issues/66129); fix PRs [#66471](https://github.com/vllm-project/vllm/pull/66471), [#66519](https://github.com/vllm-project/vllm/pull/66519) open). The skipped layers still take the checkpoint's k / v / q scales and FlashInfer multiplies them into unquantized attention: their output collapses toward zero while grammar-constrained responses still parse. Workaround: keep the skipped kind off FlashInfer — `--attention-config '{"backend_per_kind":{"sliding_window":"TRITON_ATTN"}}'` — or drop the skip list. Detect: prompt logprobs differ between that serve and the FlashInfer one.
    - **Crash — FlashAttention 3** ([#65821](https://github.com/vllm-project/vllm/issues/65821), reported on v0.31.0; fix [PR #65891](https://github.com/vllm-project/vllm/pull/65891) open): `RuntimeError: mha_fwd, …/flash_api.cpp:1096, scheduler_metadata must have shape (metadata_size)` on a prefill step. FA3's scheduler metadata is built for FP8 from the engine-wide cache dtype; the skipped layer's BF16 forward rejects it whenever the two dtypes split the key sequence differently — reported at head dim 128 with a longest key of 513 – 768 tokens, e.g. one 600-token prompt. Workaround: drop the skip list when the model runs on FA3. A run that does not crash computes correct attention.

14. **Known issues on v0.35.0 (as of 2026-12-09).**
    - **`--kv-cache-dtype fp8_e5m2` fails at the first profile forward** ([#72619](https://github.com/vllm-project/vllm/issues/72619)): backend selection accepts it, `Attention` builds a query quantizer for every `fp8*` dtype, and the assert in `Attention.forward` allows only `fp8` / `fp8_e4m3` / `nvfp4*` — `torch._dynamo.exc.Unsupported: Data-dependent assertion failed`. Use `fp8` (E4M3). State: open; [PR #65700](https://github.com/vllm-project/vllm/pull/65700) (native E5M2 for `TRITON_ATTN`) open and applies cleanly to the v0.35.0 tag; the mismatched condition is in `attention.py` at the tag.
    - **Decode context parallel + FP8 KV crashes FlashAttention at startup warmup** ([#72141](https://github.com/vllm-project/vllm/issues/72141)): `AssertionError: q.dtype torch.float8_e4m3fn != k.dtype torch.bfloat16` in `_forward_with_dcp` (16/16 launches with TP=4 + DCP=2 + `--kv-cache-dtype fp8`; bf16 KV or no DCP start). Use bf16 KV with DCP, or drop DCP. State: open; fix [PR #72144](https://github.com/vllm-project/vllm/pull/72144) (dequantize the query for attention to new K/V) open and applies cleanly to the v0.35.0 tag.

## Roadmap items (feature requests)

- INT8 KV — [#33480](https://github.com/vllm-project/vllm/issues/33480).
- Per-head/per-channel FP8 KV generalized — [#32227](https://github.com/vllm-project/vllm/issues/32227), closed not-planned: do not wait for it.
- Phase-aware KV quant for reasoning — [#39416](https://github.com/vllm-project/vllm/issues/39416), closed not-planned.

## External

- [vLLM docs — Quantized KV Cache](https://docs.vllm.ai/en/latest/features/quantization/quantized_kvcache/)
- [LLM Compressor docs — FP8 W/A/KV](https://docs.vllm.ai/projects/llm-compressor/en/latest/examples/quantization_kv_cache/)
- [NVIDIA — Optimizing Inference for Long Context with NVFP4 KV Cache](https://developer.nvidia.com/blog/optimizing-inference-for-long-context-and-large-batch-sizes-with-nvfp4-kv-cache/)
- [SqueezeBits — vLLM vs TensorRT-LLM KV Quantization](https://blog.squeezebits.com/vllm-vs-tensorrtllm-8-kv-cache-quantization-35079)
