# Hybrid-attention models × HiCache support matrix

The most consequential thing operators evaluating SGLang HiCache vs vLLM caching need to know in 2026.

## Why this matters

The 2026 dense-LLM lineup ships with hybrid attention — alternating sliding-window + full-attention layers (Gemma-4, gpt-oss, Llama-4) OR gated delta-net + attention (Qwen3-Next, Qwen3.5, Qwen3.6, MiniMax-M2). On vLLM this breaks any tier-extension connector that doesn't subclass `SupportsHMA` (Hybrid Memory Allocator).

**Status as of 2026-07-21 — the vLLM side largely caught up.** Native offload (`OffloadingConnector`) gained HMA support in vLLM v0.21.0 and HMA became the default for capable connectors in v0.23.0 (#41847); NixlConnector, MooncakeConnector, MultiConnector and LMCache **MP** (lmcache 0.5.x) all declare `SupportsHMA` too. What is still genuinely blocked is the **in-process `LMCacheConnectorV1`** ([LMCache #3106](https://github.com/LMCache/LMCache/issues/3106), open and active 2026-07-17). Treat "vLLM can't do hybrids" as a claim about one connector, not the stack. SGLang HiCache got there first and shipped arch-specific support iteratively — the matrix below is still worth consulting before claiming "hicache works" on a given arch × backend pair.

## Arch detection (where the routing happens)

Radix-cache selection through v0.5.20 (`managers/scheduler.py`); v0.5.21+ builds `UnifiedRadixCache` for every case:

```python
if is_hybrid_ssm:                               # Mamba / SSM family
    cache = HiMambaRadixCache(...)              # if --enable-hierarchical-cache
elif is_hybrid_swa:                             # SWA family (Llama4, GptOss, Gemma4, MiMoV2, Step3p5)
    cache = HiRadixCache(...)                   # SWA-aware as of v0.5.12 (PR #23391)
    # pre-v0.5.12 this branch fell through to MHA-only HiRadixCache and raised ValueError
else:                                           # MHA / MLA / DSA via NSA
    cache = HiRadixCache(...) or HiMambaRadixCache(...)  # depending on indexer pool
```

Hybrid-SWA detection list — `is_hybrid_swa_model()` in
`python/sglang/srt/configs/model_config.py` (arg plumbing in
`python/sglang/srt/arg_groups/`). The set grew from 8 architectures to 22 by v0.5.19; v1.0.0 adds `BeamForCausalLM` (only when its `layer_types` has sliding layers) and also treats any HF config whose `layer_types` mixes sliding and full attention as hybrid SWA. `EmbeddingGemma2Model` and `DiffusionGemmaForBlockDiffusion` are on the list too:

`Llama4ForConditionalGeneration` · `DeepseekV4ForCausalLM` ·
`DeepseekV4ForCausalLMNextN` · `DeepseekV4ForCausalLMDSpark` · `GptOssForCausalLM` ·
`GraniteSWAForCausalLM` · `GraniteMoeSWAForCausalLM` (those three via
`SWA_SINK_ARCHS`) · `MiMoV2ForCausalLM` · `MiMoV2FlashForCausalLM` (via
`MIMO_V2_MODEL_ARCHS`) · `MiMoV2MTP` · `Step3p5ForCausalLM` · `Step3p5MTP` ·
`Step3p7ForConditionalGeneration` · `Gemma4ForCausalLM` ·
`Gemma4ForConditionalGeneration` · `Gemma4UnifiedForConditionalGeneration` ·
`LagunaForCausalLM` (only when it actually carries a sliding window — the
function special-cases it) · `MellumForCausalLM` · `MuseGlimmerForCausalLM` ·
`MuseGlimmerForConditionalGeneration` · `InklingForConditionalGeneration` ·
`InklingForConditionalGenerationMTP` · `UnlimitedOCRForCausalLM`.

Hybrid-SSM detection (`scheduler.py:765-769`): models inheriting `Qwen3NextConfig`, `MambaConfig`, gated-delta-net (`gdn`) configs.

## Support matrix — by arch class × backend × release

| Arch class | Examples | L1+L2 only | Mooncake | 3FS | NIXL | aibrix |
|---|---|---|---|---|---|---|
| **MHA / MLA** | Llama-3, DeepSeek-R1, Qwen2.5, Mistral-Large | ✓ all | ✓ all | ✓ all | ✓ all | ✓ all |
| **NSA / DSA** | DeepSeek-V3.2 | ✓ v0.5.9+ | ✓ v0.5.9+ | ✓ v0.5.11 | ✓ v0.5.9+ | partial |
| **Hybrid SSM** (Mamba/GDN) | Qwen3-Next, **Qwen3.5**, Qwen3.6 *(if SSM)*, MiniMax-M2 | partial — needs `--mamba-scheduler-strategy extra_buffer` + `--max-mamba-cache-size N` | ✓ **v0.5.11** (PR #21259) | ✓ **v0.5.11** (PR #23241) | partial | not documented |
| **Hybrid SWA — guarded** | MiMoV2 (#11215), Step3p5, Step3p7, Gemma2, Gemma3, Gemma3n | ✓ (auto `disable_hybrid_swa_memory`) | ✓ | ✓ | ✓ | ✓ |
| **Hybrid SWA — unguarded** | **every hybrid-SWA arch except Step3p5 and Step3p7** — incl. Llama-4, gpt-oss, Gemma-**4**, Granite-SWA, DeepSeek-V4, MiMo-V2, Laguna, Mellum, MuseGlimmer, Inkling, UnlimitedOCR | ⚠ silent fallthrough — SWA layers treated as full attention (no hicache-conditional guard; orthogonal to v0.5.12 SWA HiCache) | same | same | same | same |
| **Hybrid SWA — proper** | Mistral-class SWA-only | ✓ **v0.5.12+** (PR #23391) | ✓ | ✓ | ✓ | ✓ |
| **DeepSeek V4 UnifiedRadix** | DeepSeek-V4 | tracking issue #23639 closed 2026-05-19 ("resolved on main"); test on the deployed tag | same | same | same | same |

Pre-v0.5.12 SWA error message: `ValueError: HiRadixCache only supports MHA, MLA, and NSA (DSA) models` (issue [#23659](https://github.com/sgl-project/sglang/issues/23659), closed 2026-05-08). PR [#23391](https://github.com/sgl-project/sglang/pull/23391) merged 2026-05-06 (day-0 Gemma 4), shipping proper SWA support in HiRadixCache as of v0.5.12. Upgrade to ≥ v0.5.12 to clear the error.

## What "unguarded SWA fallthrough" means in practice

**The footgun stands at v1.0.0, and it is wider than three architectures.**
Exactly **two** architectures get a guard that keys on hierarchical cache —
`Step3p5ForCausalLM` and `Step3p7ForConditionalGeneration`, at
`python/sglang/srt/arg_groups/overrides.py`, which under
`if cfg.enable_hierarchical_cache` sets `swa_full_tokens_ratio = 1.0` and
`disable_hybrid_swa_memory = True` (the log line names only Step3p5). Every *other* member of the
hybrid-SWA set above is unguarded.

Three archs look guarded but are not comparable: `gemma2_gemma3.py`, `exaone.py`
and `olmo2.py` set `disable_hybrid_swa_memory = True` **unconditionally**, so they
never enter the hybrid-SWA path at all. That is why **Gemma-3 is safe and Gemma-4
is not** — adjacent names, opposite behaviour, and the single likeliest mistake
on this page. `InklingForConditionalGeneration` is worse still: `models/inkling.py`
*asserts* `not disable_hybrid_swa_memory`, so the usual mitigation cannot be
applied to it.

`python/sglang/srt/arg_groups/hicache_hook.py` — the dedicated hierarchical-cache
argument hook — contains **no SWA handling whatsoever**. That absence is the
mechanism.

**Scope of this check:** the server-argument guard layer (`arg_groups/`) and the
detection function only. The downstream claim that `HiRadixCache` does not model
SWA is carried from the earlier pass and was **not** re-read at v0.5.19; a quality
eval on Gemma-4 or gpt-oss with hicache on is still the missing measurement.

For any unguarded arch with `--enable-hierarchical-cache`:

1. `is_hybrid_swa` is detected as `True` (`is_hybrid_swa_model()` in `model_config.py`).
2. No hicache-conditional guard force-disables hybrid SWA memory (only Step3p5 and Step3p7 have one).
3. `swa_full_tokens_ratio` keeps its model-config default (e.g. 0.5).
4. `HiRadixCache` doesn't model SWA; it treats SWA layers as full-attention layers in the radix tree.
5. **Effect**: pinned host pool (L2) over-allocates by the SWA ratio (full-len vs window-len), and prefix-cache hits on SWA layers may serve stale/wrong KV when the actual sliding window has scrolled past — quality drift, hard to spot.

**Mitigations**:

1. **Don't enable hicache on those archs** — easiest, lossless option for now.
2. **Pass `--disable-hybrid-swa-memory` explicitly** AND **verify quality** with a held-out eval (e.g. MMLU, GSM8K) before going live. See `test/manual/4-gpu-models/test_qwen35_hicache.py:32` for the verification pattern.
3. **Upgrade to ≥ v0.5.12** — PR #23391 (merged 2026-05-06) added proper SWA support to HiRadixCache, so on v0.5.12+ the guarded/unguarded distinction collapses for SWA-proper models; the unguarded-fallthrough footgun above remains for every hybrid-SWA arch lacking a hicache-conditional guard — which at v1.0.0 is all of them except Step3p5 and Step3p7.

## Tested combinations (CI / benchmark evidence)

| Model | Test file | Coverage |
|---|---|---|
| Qwen/Qwen3.5-27B (Mamba/SSM) | `test/manual/4-gpu-models/test_qwen35_hicache.py:32` | TP=4, file backend, `page_first_direct`, `wait_complete`, `--max-mamba-cache-size 500`, `--mamba-scheduler-strategy extra_buffer`. Verifies GSM8K accuracy with hicache prefetch on, and after `flush_cache` |
| MHA standard | `test/manual/hicache/test_hicache_variants.py:58` | `--hicache-size 100`. MMLU + MGSM thresholds |
| MLA (DeepSeek-distill) | `test_hicache_variants.py:73` | `--hicache-ratio 2`. Per-rank write-back optimisation |
| EAGLE3 + hicache | `test_hicache_variants.py:96` | `--hicache-ratio 1.2 --speculative-algorithm EAGLE3`. accept_length thresholds |
| Small page | `test_hicache_variants.py` | `--page-size 32 --hicache-write-policy write_back` (the #19212 crash is fixed) |
| Mooncake hybrid bench | PR [#21259](https://github.com/sgl-project/sglang/pull/21259) bench | Qwen3.5-9B: TTFT 714 ms cold → 218 ms warm, throughput 11.6k → 20.9k tok/s |

## Migration story from vLLM/LMCache

If the operator hit the vLLM hybrid wall on an older pair (LMCache fails to start on Qwen3.5/3.6/Gemma-4, NixlConnector kv_both no auto-discovery, SimpleCPUOffloadConnector TOCTOU race per vLLM #39702 — since fixed, closed 2026-05-19), the SGLang options are below. Check first whether a vLLM upgrade to v0.23.0+ resolves it more cheaply.

| Coming from | SGLang equivalent | Caveat |
|---|---|---|
| vLLM native CPU offload (`--kv-offloading-size`) on hybrid | `--enable-hierarchical-cache --hicache-ratio 2` (no L3) | Hybrid SSM since v0.5.10, hybrid SWA since v0.5.12 |
| LMCache + DRAM tier | Same — L1+L2 only | Hybrid works (Mamba v0.5.10, SWA v0.5.12+). Sizing is per-rank not total |
| LMCache + NVMe tier | `--hicache-storage-backend nixl` with NIXL POSIX plugin | NIXL hybrid support depends on plugin |
| NixlConnector 1P1D (P/D disagg) | SGLang PD-disagg + `--hicache-storage-backend mooncake/nixl --disaggregation-decode-enable-offload-kvcache` | PD itself works on hybrid; runtime attach/detach tied to Mooncake bug #23457 |
| MooncakeConnector | `--hicache-storage-backend mooncake` | Native; richer policy controls |

**For Qwen3.5 / Qwen3.6 specifically** (the cases where vLLM v0.19.1 + LMCache 0.4.4 outright crashes):

```bash
python -m sglang.launch_server \
  --model-path Qwen/Qwen3.5-9B \
  --tp 2 \
  --page-size 64 \
  --enable-hierarchical-cache \
  --hicache-ratio 2 \
  --hicache-mem-layout page_first_direct \
  --hicache-io-backend direct \
  --hicache-write-policy write_through \
  --hicache-storage-backend mooncake \
  --hicache-storage-prefetch-policy timeout \
  --hicache-storage-backend-extra-config '@/etc/sglang/mooncake.toml' \
  --mamba-scheduler-strategy extra_buffer \
  --max-mamba-cache-size 500 \
  --mem-fraction-static 0.85 \
  --enable-cache-report --enable-metrics
```

Verify against `test_qwen35_hicache.py` first — that's the only CI-covered path.

## Roadmap

- **v0.5.11 (shipped 2026-05-05):** Mooncake Mamba/DSA (PR #21259), 3FS Mamba/DSA (PR #23241).
- **v0.5.12:** SWA support in HiRadixCache (PR #23391, merged 2026-05-06).
- The 2026 Q1 SGLang roadmap (issue [#12780](https://github.com/sgl-project/sglang/issues/12780), inactivity-closed 2026-07-06) listed "production-level reliability across HiCache" as an open goal.
- DeepSeek V4 UnifiedRadix HiCache (issue [#23639](https://github.com/sgl-project/sglang/issues/23639)) — covers c4/c4_indexer/c128 compressed KV offload; closed 2026-05-19 as "resolved on main".
