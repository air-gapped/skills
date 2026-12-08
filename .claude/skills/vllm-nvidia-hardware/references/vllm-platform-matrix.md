# vLLM on NVIDIA — attention backends, quantization, KV connectors, Blackwell readiness

**Contents:** [1. Attention backend × SM compatibility](#1-attention-backend--sm-compatibility) · [2. Quantization support](#2-quantization-support) · [3. KV connectors](#3-kv-connectors-all-in-vllmdistributedkv_transferkv_connectorv1) · [4. Speculative decoding](#4-speculative-decoding--platform-angle-only) · [5. Blackwell readiness](#5-blackwell-readiness) · [6. Release-note highlights](#6-release-note-highlights-what-shipped-for-blackwell) · [7. NVL72 handling in vLLM](#7-nvl72-handling-in-vllm) · [Sources](#sources)

Repo paths below reference the vLLM checkout. Cross-check against the running vLLM
version; the support matrix changes materially between point releases.

## 1. Attention backend × SM compatibility

Backends gate on `DeviceCapability` in `vllm/v1/attention/backends/`:

| Backend | Hopper (sm_90) | Blackwell (sm_100/103) | Notes |
|---|---|---|---|
| `FLASH_ATTN` (FA2/FA3) | ✅ | ✅ | CC ≥ 8.0; FA3 for ViT added v0.11 |
| `FLASH_ATTN_MLA` | ✅ | ❌ | `capability.major == 9` (`flashattn_mla.py`) |
| `FLASHINFER` | ✅ | ✅ | CC 8.0–12.1 — SM75 (T4) temporarily excluded from auto-selection (`flashinfer.py`); FlashInfer 0.3.1+ default v0.11 |
| `FLASHINFER_MLA` (dense) | ❌ | ✅ | Blackwell-only: `capability.major == 10` (`flashinfer_mla.py`). The gate is on the *major* only, so Rubin (10.7) passes it — that admits the backend, it does not prove the kernels exist there |
| `FLASHINFER_MLA_SPARSE` (DeepSeek V3.2) | via `_SM90` key | ✅ | TRTLLM kernel, `major == 10`; default for FP8 KV cache v0.19 (#37252). Hopper and SM12x use the separate `FLASHINFER_MLA_SPARSE_SM90` / `FLASHINFER_MLA_SPARSE_SM120` registry keys |
| `FLASH_ATTN_MLA_SPARSE_FA4` | ❌ | ✅ | v0.33.0 (#55866): FA4 sparse MLA decode, `major == 10`. **BF16 KV cache only**, `index_topk` a multiple of 128. Auto-selected first at ≤ 16 query heads with a BF16 KV cache (then `FLASHINFER_MLA_SPARSE`, then `FLASHMLA_SPARSE`); above 16 heads it is opt-in, and a quantized KV cache still selects `FLASHINFER_MLA_SPARSE` first. An unchanged DeepSeek-V3.2-class config can land on a different decode kernel after the upgrade |
| `FLASHMLA` (dense & sparse) | ✅ | ✅ | `capability.major in [9, 10]`; disabled on Blackwell in v0.10.2 (#24521), restored |
| `CUTLASS_MLA` | ❌ | ✅ | `sm100_cutlass_mla_decode`; FP8 MLA (#23289, v0.10.2) |
| `TRTLLM attention` | ❌ | ✅ | SM100 and SM103; **SM103 (GB300) previously hung with FlashInfer 0.6.7 (regression vs 0.6.6)** — **fixed 2026-04-07** via flashinfer-ai/flashinfer#2956 (a *revert* of the Blackwell-Ultra optimization that caused the deadlock; closes #2939), first shipped in 0.6.7.post2 (post1 lacks it). If stuck on 0.6.7 or 0.6.7.post1, disable TRTLLM on SM103 or upgrade. |
| `TRITON_ATTN` / `FLEX_ATTENTION` | ✅ | ✅ | Generic. `TREE_ATTN` was removed in v0.21.0 (#42121) |
| `xformers` | removed v0.11 | removed | V0 deprecation |
| `B12X` | ❌ | SM120/121 only | Causal paged attention, v0.30.0 (#52017): `--attention-backend B12X` (registry key is `B12X`, not `B12X_ATTN` despite the release-note prose). Gates on `(capability.major, capability.minor) in ((12, 0), (12, 1))` exactly — SM100/SM103 don't qualify (`vllm/v1/attention/backends/b12x.py`). **Through v0.33.0:** pass `--block-size 64` or `128` explicitly or startup fails with `b12x requires --block-size in (64, 128), got 16` (#62264, fixed in v0.34.0 by #62265); head_dim-64 models crash at the first forward (#63011, fixed in v0.34.0: the backend no longer advertises head_dim 64, #63012). **v0.33.0 through v0.35.0:** the first requests can kill the engine with a CUDA illegal memory access or illegal instruction after a cold CuTe DSL JIT (#65139, open; fix PR #66277 unmerged) — keep B12X deployments on v0.32.0 with an explicit `--block-size`. **From v0.35.0** the backend runs from the `b12x` inside `flashinfer-python` ≥ 0.7.2 and the `vllm[b12x]` extra is empty (#64765): do not install the standalone `b12x` package, which shadows FlashInfer's copy. head_dim 64 stays excluded at v0.35.0 |

**FlashAttention 4 (default MLA prefill on SM90+ paged-KV since v0.20.0) grew two
Blackwell-only capabilities in v0.27.0:** FP8 KV cache on SM100 (#42569) and
headdim-256 on SM100 (#42669). Both are the difference between FA4 serving a model
and silently falling back, so re-check the backend actually selected after upgrading.
v0.27.0 also added JIT warmup infrastructure (#47451) and runner-owned Triton kernel
warmup before the first request (#49903) — first-request compilation stalls that
previously polluted TTFT measurements on a cold replica are now warmed by the engine.

## 2. Quantization support

- **FP8** (`fp8.py`): CC ≥ 8.9 (Ada, Hopper, Blackwell). Per-tensor/block/channel
  flavors. Hardware-accelerated FP8 in v0.11 (#24757). FP8 MLA via CUTLASS on SM100
  (#23289).
- **NVFP4 / MXFP4** (`modelopt.py`, `mxfp4.py`): ModelOpt checkpoints native.
  `FLASHINFER_TRTLLM_MXFP4_MXFP8` backend SM100-only. CUTLASS MoE NVFP4 for SM120
  (v0.12, #29242). Default MXFP4 MoE on Blackwell since v0.10.2 (#23008). NVFP4
  dense in v0.11 (#25609).
- **FP4 scale groups vs TP — unfixed through v0.35.0 (#66211):** compressed-tensors NVFP4
  (group 16) and MXFP4 (group 32) row-parallel layers allocate
  `input_size_per_partition // group_size` scales with no divisibility check. When
  `K / TP` is not a whole number of groups the model loads without a warning and
  serves garbage. Before choosing TP, divide every `down_proj` / `o_proj` / expert
  `down_proj` input width by TP × group size; e.g. K = 2112 and 704 are whole at
  TP=2 and TP=4, not at TP=8.
- **MXFP4 linear layers on Hopper — fixed in humming-kernels 0.1.20 (#66074), pinned
  from v0.35.0 (v0.32.0 through v0.34.0 pin ≤ 0.1.19):** from v0.32.0 SM90
  picks Humming over Marlin, and Humming below 0.1.20 silently rounds or zeroes MXFP4
  blocks whose scale sits more than 11 binades below the fused layer's largest. On
  v0.32.0–v0.34.0 upgrade `humming-kernels` to 0.1.20 or set
  `VLLM_DISABLED_KERNELS=HummingMxFp4LinearKernel` to restore Marlin.
- **Humming W4A16 with a group size that does not tile its K blocks (48, 96, 160,
  192, 320, ...) returns garbage or NaN (#66437):** affects humming-kernels ≤ 0.1.19
  (vLLM ≤ v0.34.0); fixed in humming-kernels 0.1.20, which v0.35.0 pins (humming#203). Detection:
  `vllm-quantization` skill, `references/kernels.md` §Hopper-specific notes.
- **MXFP8**: compressed-tensors MoE + W8A8 online quantization in v0.19 (#35448).
- **QuTLASS**: new quant method added v0.11.1.

## 3. KV connectors (all in `vllm/distributed/kv_transfer/kv_connector/v1/`)

| Connector | Status | Key flag / note |
|---|---|---|
| Native CPU weight offload | Production | `--cpu-offload-gb` |
| Native KV offload | Production | `--kv-offloading-size <GiB>` + `--kv-offloading-backend {native,lmcache}`. **Flag is total across TP ranks** (opposite of SGLang convention) |
| `LMCacheConnector` / `LMCacheMPConnector` | Production | CPU + NVMe + GDS tiering |
| `NixlConnector` | Beta / early-production | UCX/NIXL disagg; heavy dev v0.10.2–v0.19 |
| `MooncakeConnector` | 🧪 Limited | **PP is supported since v0.24.0** (#44528, merged 2026-06-16) — the old "no pipeline parallelism" limit is gone; the connector now carries `pp_size`/`pp_rank` and PP-rank address routing. Heterogeneous TP added v0.19 (#36869). Path moved to `v1/mooncake/mooncake_connector.py`; the store connector moved to `v1/mooncake_store` in v0.35.0 (a config naming the old module path breaks) |
| `MultiConnector` | Production | Composition |
| `hf3fs`, `moriio`, `flexkv`, `offloading`, `simple_cpu_offload`, `hisparse` | Varies | Specialized transports. `P2pNcclConnector` was removed in v0.24.0 (#44854). v0.35.0 adds native GDS filesystem KV offload (#66805) |

## 4. Speculative decoding — platform angle only

Full method catalogue, config, metrics, and per-method pitfalls: see the
`vllm-speculative-decoding` skill. Hardware-relevant notes only here:

- **Decode is memory-bandwidth-bound** (AI ≈ 1). Spec-dec amortises BW by
  verifying k tokens per target forward — ROI grows the more BW-bound decode
  is. FP4 on Blackwell pushes AI lower still, enlarging spec-dec's upside:
  3–4× routine on B200/B300, typically +30–80% on Hopper.
- **DFlash requires FlashAttention backend** (v0.19 path). Triton/FlashInfer-
  TRTLLM can't serve the non-causal cross-attention head. Affects backend
  selection on SM100/SM103.
- **Target-model gating moved.** The flat EAGLE-3/DFlash allow-list is gone as of
  v0.27.0; supported draft methods and per-family MTP types are now `Literal`
  unions near the top of `config/speculative.py` (`MTPModelTypes`,
  `EagleModelTypes`, `SpeculativeMethod`) plus per-`model_type`
  coercion further down. Read the file, don't trust a cached list; the
  `vllm-speculative-decoding` skill owns the catalogue.
- **BS ≥ 32 regime**: target becomes compute-bound, spec-dec hurts. On
  Blackwell with FP4 weights + FP8 KV this BS shifts down compared to Hopper
  (higher compute-per-BW ratio) — verify the break-even for your hardware.

## 5. Blackwell readiness

- **CUDA 13 support** landed in v0.11 (#24599); v0.12 on PyTorch 2.9.0 / CUDA 12.9;
  v0.19 ships `cu130` wheels.
- **Older host drivers, v0.33.0+ (unchanged through v0.35.0, whose image is CUDA 13.2.1 and whose only wheel variant is `cu132`):** no CUDA 12 image or wheel exists (#62575). R580+
  runs the CUDA 13 image (CUDA 13.x minor-version compatibility; R595 is the CUDA 13.2 driver branch); on R535/R570 set
  `VLLM_ENABLE_CUDA_COMPATIBILITY=1` on the container (datacenter and professional
  GPUs only). The last `-cu129` image is v0.32.0, and it dies at import with
  `OSError: libnvrtc.so.13` (#63121) until `torchcodec==0.16.0+cu129` is reinstalled
  in a derived image.
- **For B300/GB300: CUDA 13 recommended**, `torch_cuda_arch_list='9.0 10.0+PTX'`
  (`docs/getting_started/installation/gpu.cuda.inc.md`; still the documented
  arch list at v0.35.0 — `10.0` covers SM103 via the `10.0f` family target).
- **SM100 (B200)** broadly supported; **SM103 (GB300)** was recognized with known hang
  in TRTLLM/FlashInfer 0.6.7 — **fixed 2026-04-07** via flashinfer-ai/flashinfer#2956,
  which *reverts* the Blackwell-Ultra optimization that introduced the deadlock
  (closes #2939), first shipped in 0.6.7.post2. **This is now history for anyone on a
  current vLLM**: v0.22.0 ships FlashInfer 0.6.11.post2, v0.23.0 ships 0.6.12,
  v0.25.0 ships 0.6.13, v0.32.0 ships 0.7.0.post1, v0.34.0 ships 0.7.3, v0.35.0 ships 0.7.6.post1 — all far past the fix. It only bites a deployment that
  pins FlashInfer independently of vLLM. If pinned to 0.6.7 or 0.6.7.post1,
  disable TRTLLM on SM103 (`--attention-config.use_trtllm_attention=0`); 0.6.6
  works, and the FlashInfer default backend on SM103 actually benchmarks faster than
  the old 0.6.6 TRTLLM path (~56 vs ~35 req/s in the upstream repro).
- **SM120 (RTX PRO 6000 desktop Blackwell):** specific CUTLASS optimizations (v0.19
  #37970), NVFP4 NaN fix (#37725).
- **⚠ SM121 (GB10 / DGX Spark) source builds before v0.27.0 silently produce a
  kernel-less binary.** Torch's vendored `select_compute_arch.cmake` carries a
  Fermi-era `string(REPLACE "2.1" "2.1(2.0)" ...)`; `12.1` contains `2.1`, so it
  emits `arch=compute_20,code=sm_121`. vLLM read the `arch=compute_*` half, saw
  arch `2.0`, matched nothing in `CUDA_SUPPORTED_ARCHS`, and skipped **every**
  arch-gated kernel — the `.so` ends up with only `sm_75` cubins and **the build
  reports success**. It surfaces later as
  `NotImplementedError: No compiled cutlass_scaled_mm for a compute capability
  less than CUDA device capability: 121` on the first FP8 model. Hits the plain
  documented path (`uv pip install -e .`, `TORCH_CUDA_ARCH_LIST` unset) on every
  torch up to 2.11. **Fixed in v0.27.0 (#49904)**: vLLM now reads `code=sm_*` and
  hard-errors when no supported arch matches instead of shipping a kernel-less
  build. Pre-v0.27.0 workaround: set `TORCH_CUDA_ARCH_LIST` explicitly.
- **Non-CDMM Grace-Blackwell NUMA handling:** `get_device_numa_node` in `platforms/cuda.py` (v0.35.0)
  — each GPU's HBM is a separate NUMA node with no CPUs;
  vLLM falls back to CPU-affinity-based detection to find the nearest CPU node.

## 6. Release-note highlights (what shipped for Blackwell)

- **v0.10.2** (Sep 2025) — aarch64 + GB200; FP8 MLA CUTLASS (SM100); MXFP4 fused
  CUTLASS MoE; default MXFP4 MoE on Blackwell; FP8-qkv TRTLLM.
- **v0.11.0** (Oct 2025) — V0 fully removed; CUDA graph FULL_AND_PIECEWISE default;
  NVFP4 dense; FP8 FlashInfer MLA decode; BF16 fused MoE EP (Hopper/Blackwell);
  FlashInfer 0.3.1; CUDA 13; NCCL symmetric memory default.
- **v0.11.1** (Nov 2025) — Batch-invariant torch.compile (DeepGEMM+FlashInfer);
  EAGLE-3 +32% over EAGLE-1 on MT-Bench; QuTLASS; mixed MXFP6-MXFP4; TRTLLM MLA
  prefill accuracy.
- **v0.12.0** (Dec 2025) — GPU Model Runner V2 (experimental); +18.1% throughput
  from batch-invariant BMM; Prefill Context Parallel (PCP) preparatory; NVFP4 MoE
  CUTLASS SM120; TRTLLM MoE NVFP4.
- **v0.19.0** (Apr 2026) — **B300/GB300 (SM 10.3) first-class support**, allreduce
  fusion default, tuned all-reduce communicator (#37755/37756); SM120 CUTLASS
  blockwise FP8 GEMM; FlashInfer sparse MLA default for FP8 KV cache; Gemma 4;
  zero-bubble async + spec decode; general CPU KV offloading for V1 (#37160, #37874,
  #34805).
- **v0.20.0** (Apr 2026, GA 04-27) — **CUDA 13.0 default** (breaking env change),
  PyTorch 2.11, **FlashAttention 4 as default MLA prefill** (SM90+ paged-KV),
  TurboQuant 2-bit KV cache, MXFP4 W4A4 CUTLASS MoE on SM100.
- **v0.22.0** (May 2026) — FlashInfer b12x MoE + FP4 GEMM for **SM120/121**
  (#40082), per-tensor FP8 CUTLASS on SM12.1 (#41215), GDN prefill kernel for
  SM100 (#43273), `head_dim=512` for FlashInfer TRTLLM attention (#38822).
  FlashInfer bumped to **0.6.11.post2** (#41711).
- **v0.23.0** (Jun 2026) — **Triton MoE backend becomes the default on Hopper**
  (#44220) — a default change that silently alters the H100/H200 MoE path, so
  benchmark before and after this version. Also: CUTLASS FP8 scaled-mm padding
  bypass (+20%, #43706), tuned `selective_state_update` for **H200/RTX PRO**
  (#44251), **NUMA auto-binding on DGX B300** (#43270), Marlin MoE on SM 12.x
  (#40923), and **fail-fast on an unsupported NVFP4 KV-cache-dtype arch**
  (#43669) instead of failing obscurely later. FlashInfer **0.6.12** (#44036).
- **v0.24.0** (Jun 2026) — SM90 CUTLASS FP8 mm odd-M via `swap_ab`
  (**180–290% kernel speedup**, #44572), tuned `fused_moe` FP8 for
  Qwen3-Next-80B on H100 (+25%, #44830), native DSA indexer decode on SM100
  (#45322), FP8 MoE re-enabled on **NVIDIA Thor** (#46339). **vLLM stopped
  setting `CUDA_VISIBLE_DEVICES` internally** — use the new `device_ids`
  argument (#45026); ROCm began a deprecation window for the old behaviour
  (#46636).
- **v0.25.0** (Jul 2026) — **PagedAttention removed entirely** (#47361);
  Model Runner V2 default for all dense models (#44443). Blackwell:
  FlashInfer fused all-reduce tuned for **world_size=16 on GB300** (#46392),
  restored NVFP4 swizzled-scale zero-init to recover Blackwell decode
  throughput (#45739), skip cooperative top-K on SM120 (#47164).
  FlashInfer **0.6.13** (#46683).
- **v0.25.1** (2026-07-14) — see the NVFP4 corruption fix below. Patch release,
  and the reason not to sit on v0.25.0.
- **v0.26.0** (2026-07-27) — **arm64 Blackwell SM10x/SM110 image builds** (#48041),
  so GB200/GB300 and Thor no longer need a local aarch64 build. Attention backend
  is now selectable **per KV-cache group** (#48012) and sliding window became an
  explicit backend capability (#48011). Hopper FA4 relative attention (#48858).
  FlashAttention-3 pinned to the torch stable-ABI commit (#47995) and an ABI-stable
  FlashMLA build (#48174) — both reduce torch-upgrade breakage. FlashInfer
  **0.6.14** (#47669); NIXL 1.3.1 (#47559); nvidia-cutlass-dsl 4.6.0 (#47442).
- **v0.35.0** (2026-12-08, **newest release**) — **environment change, rebuild the
  container:** release images move to Python 3.14 (a custom 3.12 `site-packages`
  mount breaks) and CUDA 13.2.1 (#68457, #55387); the PyPI wheel and
  `wheels.vllm.ai/0.35.0` carry only `cu132`. Unchanged: `torch==2.14.0`,
  `NCCL_VERSION=2.31.2`, GCC ≥ 13, wheel Python ≥ 3.11. Pins: `torchvision==0.29.2`,
  `torchaudio==2.11.1`, `torchcodec>=0.16`, `PyNvVideoCodec>=2.2.4`; FlashInfer
  **0.7.6.post1** with `nvidia-cudnn-frontend>=1.33.0` (#67042, #70075, #71868);
  `transformers>=5.16.1,<5.26.0`; `xgrammar==0.2.9`; `compressed-tensors==0.20.1`;
  `humming-kernels[cu13]==0.1.20` (carries the Hopper MXFP4 and W4A16 fixes, §2);
  `nixl==1.5.2`, `lmcache==0.5.7.post1`, `mooncake-transfer-engine==0.3.14`.
  Default changes: copy-engine zero-SM pipeline-parallel transport over NVLink
  (#65896); `--all2all-backend auto` can pick `flashinfer_nvlink_one_sided` (§7);
  Hopper unquantized MoE defaults to FlashInfer CuTe-DSL (#66749), so benchmark
  before and after as at v0.23.0; GLM-5.3-Flash `latency_specialized` on GB300
  (#67099) and fused all-reduce + mHC + RMSNorm on Hopper (#69001). Removed: Mamba1
  models and the `MAMBA1` backend, Jamba included (#68177); `TORCH_SDPA` is rejected
  for decoder attention (#64965). New: native GDS filesystem KV offload (§3);
  `/health_generate`. The Rubin build recipe moved to CUDA 13.5 (Rubin section).
- **v0.34.0** (2026-11-16) — no environment change: still
  `torch==2.14.0`, image `CUDA_VERSION=13.0.3`, `NCCL_VERSION=2.31.2`, Python ≥ 3.11,
  GCC ≥ 13, `humming-kernels[cu13]==0.1.19`. FlashInfer **0.7.3** (#65930);
  `transformers>=5.16.1,<5.23.0`, `huggingface_hub>=2.0.0`, `tokenizers>=0.23.3`;
  NIXL **1.5.2** (also pinned in `rubin-prerelease.txt`), `mooncake-transfer-engine>=0.3.14`;
  DeepEP commit bumped in the image. The default CUDA image now ships the AWS EFA
  userspace; `-efa` adds DeepEP built for EFA (#65576). **Marlin W4A8 removed**: use
  `--quantization humming` with `VLLM_HUMMING_INPUT_QUANT_CONFIG` instead of
  `VLLM_MARLIN_INPUT_DTYPE` (#65542). Fixes b12x block-size and head_dim-64 startup
  failures (above). New: opt-in Muse Spark decode on GB300 (#64077), Step5 NVFP4
  TRTLLM-Gen MoE on GB200 (#65152), `lut_b_moe` quantization native on Rubin (#62759).
- **v0.33.0** (2026-11-02) — **`torch==2.14.0` /
  `torchvision==0.29.0`** (#52183) and image **`NCCL_VERSION=2.31.2`** (was 2.30.7):
  an environment change, rebuild the container. **CUDA 13.0 artifacts only** — no
  `cu129` wheels or `-cu129` images (#62575). FlashInfer **0.7.2.post1**;
  `transformers>=5.16.1,<5.21.0`; `lmcache>=0.5.6`; the NIXL connector requires
  NIXL ≥ 1.5 (#61032; `nixl==1.5.0` is the pin). Hopper: DeepSeek-V4/V4.1 MXFP4
  experts run as block FP8 through Humming (#61875). Rubin: low-latency BF16 GEMM on
  SM107 (#62843). New default: FA4 sparse MLA decode on Blackwell at ≤ 16 query
  heads (#55866, §1). **Fixes wrong output from the default TRTLLM NVFP4 MoE backend
  under torch.compile on SM100/SM103** when the hidden size is padded (#61749, see
  SKILL.md floors). Unchanged from v0.32.0: Python ≥ 3.11, GCC ≥ 13, image
  `CUDA_VERSION=13.0.3`, `vllm download-kernels` after every pip install. MRV1 is
  still present (removed in v0.34.0).
- **v0.32.0** (2026-10-18) — **NVFP4 KV cache on SM8x/SM12x**
  (#46963), **SM90** (#60620) and with XQA decode on SM12x (#60452). **Fixes silent
  CUTLASS NVFP4/MXFP4 MoE corruption under EP** (#59042, see SKILL.md). DeepEPv2
  hybrid NVLink+RDMA mode now **on by default** (`VLLM_DEEPEP_V2_ALLOW_HYBRID_MODE=1`,
  was `0`; #57991). Humming preferred over Marlin on SM90 (#56997); native 64-head
  FlashMLA sparse prefill on SM100 (#60029); SM120 split-K attention (#58482). Cascade
  attention removed (#61126). NIXL 1.5.0 (#56907); CuTe DSL 4.8.0. **Env floors:**
  Python ≥ 3.11 (#60402), `transformers>=5.16.1,<5.20.0` + `tokenizers>=0.23.2`,
  GCC ≥ 13 for CUDA source builds (CMake fails early, #60259); unchanged since
  v0.27.0: `torch==2.13.0`, image `CUDA_VERSION=13.0.3`, `NCCL_VERSION=2.30.7`.
  FlashInfer 0.7.0.post1 with `flashinfer-cubin` dropped as a pip dependency — run
  `vllm download-kernels` after every pip install/upgrade (#58765).
- **v0.31.0** (2026-10-05) — FlashInfer **0.7.0.post1** (#58069, #59323); Rubin
  `cu134-nightly` images (#55953, see Rubin section below); low-SM multimem
  reduce-scatter on SM100/SM103 (#55072); MoonEP all2all `--all2all-backend moonep`
  (#52101); `--enforce-eager` now also disables JIT kernel warmup (#58197).
- **v0.30.0** (2026-09-22) — **B12X causal paged attention
  backend for SM120/SM121** (#52017, table above). **FlashInfer XQA decode
  extended from SM12x-only to SM90** (#50439) — Hopper now shares the same
  decode kernel path Blackwell consumer parts already had. **W4A4 NVFP4 linear
  kernels now preferred over weight-only kernels on SM120/SM121** — a default
  flip, not just an available path (#55170). **Opt-in FlashInfer PCIe IPC
  all-reduce for NVLink-less boxes** (#53576) — a communicator option for
  PCIe-only multi-GPU servers that previously had no all-reduce path besides
  NCCL. SM12x blockwise FP8 CTA-raster swizzle for weights that exceed L2,
  named for **GB10/DGX Spark** (24 MiB L2) specifically, up to 3.3× faster
  (#55180). **Public CUDA 13.4 Rubin build path**: `INSTALL_RUBIN_PRERELEASE=true`
  build arg, documented in `docs/getting_started/installation/gpu.cuda.inc.md`,
  pins CUDA 13.4 PyTorch/torchvision/torchaudio nightlies from
  `requirements/rubin-prerelease.txt` (#54640, #56545) — still opt-in/preview,
  not the default wheel or image, and tracking issue #49735 stays open; see
  `rubin-roadmap.md`. DeepGEMM's upstream moved from `deepseek-ai/DeepGEMM` to
  the `vllm-project/DeepGEMM` fork (release notes call it "2.8.0"), adding the
  SM120 port and an SM90 paged-MQA port (#56876) — rebuild any vendored
  `DEEPGEMM_SRC_DIR` checkout against the new remote.
- **v0.29.0** (2026-09-09) — **FlashInfer
  all-reduce is now ON by default** for TP CUDA groups; opt out with
  `VLLM_ALLREDUCE_USE_FLASHINFER=0` (#52998). That is the one default flip in this
  release that changes behaviour on an existing deployment without a config change.
  **Opt-in Rubin Docker builds for CUDA 13.4 / 13.5** (#53443) — first appearance of
  that generation here. FA4 re-enabled for `head_size=256` on Blackwell / SM100
  (#52980); FP4 MoE backend for **SM120 / SM121** plus SM120 sparse-MLA fixes
  (#52018, #51395, #53574); FlashInfer all-reduce tuning on **SM103** (#53318,
  #53606); cuBLAS router GEMM extended to all archs including **GB10** (#54048).
  FlashInfer **0.6.18** (#54313); **NIXL 1.3.2** (#51777) — the latter confirmed by
  running the published image. AMD: CPU offload on ROCm 7.13+ (#43018), fused KDA
  decode on MI325X (#52293). **Model Runner V2 is now the default for all models**
  (#53183); MRV1 was removed in v0.34.0 (#63373) and `VLLM_USE_V2_MODEL_RUNNER=0` now fails at startup. **PyAV video decoder removed** — use OpenCV or
  Torchcodec (#54231); ROCm's `VLLM_ROCM_USE_AITER_FP4_ASM_GEMM` removed (#53141).
- **v0.28.0** (2026-08-26) — **Blackwell CUDA-graph capture default raised to 1024**
  (#49390), an arch-specific default worth knowing before sizing memory. Runtime
  Docker image moved to **Ubuntu 24.04**, picking up rdma-core > 44 (#51058).
  FlashInfer XQA decode on **SM12x** (#49718); CuTeDSL fused query kernel on SM100
  (#49792); native DSA decode for MTP=3 on SM90 (#52164); GB10 fused-MoE FP8 tuning
  configs (#52502). ROCm stack to torch **2.12** / triton **3.7** (#50607), with
  DeepSeek-V4 on gfx11 and gfx950 (#47017, #52212). CPU: GPTQ/AWQ on **s390x**
  (#51148), unquantized MoE for **Power VSX** (#51624). Transformers **CI pin** raised to
  **5.15.0** (#51668) — `requirements/test/*` only; the runtime floor in
  `requirements/common.txt` stays `>= 5.5.3` here and moves to `>= 5.10.4` in v0.29.0. **bitsandbytes moved out-of-tree to a plugin** (#43529) — a
  removal, not a deprecation warning. No FlashInfer, NIXL or CUDA base-version bump
  is stated in this release's notes.
- **v0.27.1** (2026-08-11) — patch on v0.27.0; sole change is
  "Support quantized DSpark Markov heads" (#50424), a model-specific quantization
  path with no hardware or platform implications. Everything in the v0.27.0 row
  below still applies unchanged.
- **v0.27.0** (2026-08-10) — **`torch==2.13.0` +
  `torchvision==0.28.0`** in `requirements/cuda.txt` (#48155), called out upstream as
  a *breaking environment change*; plan the container rebuild, not just a pip bump.
  (Triton 3.7.1 comes in transitively with torch — vLLM does not pin it in any
  runtime requirements file.) **NCCL 2.30.7** in the `vllm/vllm-openai` image
  (`docker/versions.json`), which is what enables **DeepEPv2** (GIN backend needs
  NCCL ≥ 2.30.4, #45321) — the row that matters for Wide-EP on NVL72. FlashInfer
  **0.6.16.post3** (#48914 → 0.6.15, #50892 → 0.6.16.post3); at ≥ 0.6.14 the
  DeepSeek-V4 **sparse-MLA q-head padding is gone** (#48047). Blackwell/Rubin:
  `sm_107` for Rubin (#49387) with SM107 NVLink all-reduce (#49647); **SM121
  kernel-less build fixed** (#49904, below); **FlashAttention 4 on SM100 gained
  FP8 KV cache** (#42569) **and headdim-256** (#42669).

### ⚠ v0.25.0 corrupts output on some NVFP4 models — fixed in v0.25.1

**PR #48330 (merged 2026-07-12), fixing issue #48324.** The fused FlashInfer
**allreduce + RMSNorm + static-quantization** patterns could match graphs where
the activation and the RMSNorm weight have *different dtypes*. Gemma/Qwen-style
RMSNorm computes `weight.float() + 1.0`, so the effective weight is FP32 while
the residual stream is BF16. Selecting the fused quantized op for that graph
**corrupts the hidden state** and emits repeated tokens — the reported symptom
is a stream of `!!!!!!!!!!!!`.

- **Reproducer named upstream:** `nvidia/Qwen3.6-27B-NVFP4`.
- **Exposure:** NVFP4 model + Gemma/Qwen-style RMSNorm + allreduce fusion
  (which has been *default* since v0.19.0) — i.e. a Blackwell multi-GPU serve.
- **Nature:** silent wrong output, not a crash. No error, no metric moves;
  only the generated text is garbage. Nothing in the logs points at the fusion.
- **Fix:** the `_norm_input_weight_dtype_match` compatibility check is now
  applied to `AllReduceFusedAddRMSNormStaticQuantFP8Pattern` and
  `...NVFP4Pattern`; incompatible graphs fall back to fused allreduce + Gemma
  RMSNorm with `weight_bias=1.0` plus separate quantization. Same-dtype models
  keep the full fusion, so there is no throughput cost for the unaffected case.
- **Action:** on Blackwell + NVFP4, run **≥ v0.25.1**. If pinned to v0.25.0,
  disabling allreduce fusion is the workaround.

### Rubin (R100 / Vera Rubin NVL72) — enablement started in v0.27.0, not finished

**v0.27.0 added `sm_107` as a native build target** (#49387, merged 2026-07-24)
and wired SM107 into the NVLink all-reduce paths — custom all-reduce, PyTorch
symmetric-memory multimem, FlashInfer allreduce+RMSNorm fusion — reusing the size
thresholds validated for SM103 (#49647). This reverses the v0.25.1 finding that
vLLM had no Rubin code path. Three caveats decide whether it means anything yet:

- **`sm_107` exists only under CUDA ≥ 13.4** (`CMakeLists.txt`). Under
  CUDA 13.0–13.3 the list is `7.5;8.0;8.6;8.7;8.9;9.0;10.0;11.0;12.0`.
- **The shipped image does not carry it.** `docker/Dockerfile` defaults to
  `CUDA_VERSION=13.2.1` (13.0.3 through v0.34.0) with `torch_cuda_arch_list='7.5 8.0 8.6 8.9 9.0 10.0 11.0 12.0'`
  — no native SM107 cubins. vLLM's own comment says "Rubin (10.7)
  can run SM100 family code", so a Rubin falls back to the `10.0f` family target.
- **Tracking issue #49735 is still open** (updated 2026-11-23) with the CUDA 13.4
  dev-preview build, the NVLink all-reduce item and the FlashInfer sm_107 bump still open; FlashInfer's own
  SM107 PR (flashinfer-ai/flashinfer#4122) merged 2026-07-25.

**Public, documented build path (since v0.30.0, #54640, #56545; current recipe at v0.35.0).**
Build `docker/Dockerfile` (`docs/getting_started/installation/gpu.cuda.inc.md`) with
`INSTALL_RUBIN_PRERELEASE=true`, `CUDA_VERSION=13.5`,
`FINAL_BASE_IMAGE=nvidia/cuda:13.5.0-base-ubuntu24.04`,
`BUILD_BASE_IMAGE=pytorch/manylinux2_28-builder:cuda13.5`
(`manylinuxaarch64-builder:cuda13.5` on ARM64), `NCCL_VERSION=2.32.3` (first NCCL with
SM107) and `RUN_WHEEL_CHECK=false`. Torch comes from the cu135 nightly in
`requirements/rubin-prerelease.txt` (`2.16.0.dev20261116+cu135`; torchvision and
torchaudio are cu134 nightlies of the same date), with Triton 3.9.0 from PyTorch's index.
`TRITON_INSTALL_FROM_SOURCE_*` and `BUILD_NIXL` no longer exist; drop them from older
recipes (v0.32.0-v0.33.0 used CUDA 13.4.1 and `BUILD_NIXL=true`).

- **CUDA 13.5.0's `ptxas` 13.5.37 miscompiles some `sm_107a` code and can corrupt
  output.** Run the image with
  `--env TRITON_PTXAS_BLACKWELL_PATH=/usr/local/lib/python3.14/dist-packages/triton/backends/nvidia/bin/ptxas-blackwell`
  (Triton's bundled 13.4 ptxas; the path assumes Python 3.14).
- **Run it on an R620 or newer driver.** On older drivers the container toolkit loads the
  image's CUDA 13.5 compat driver; on R610 that driver reports no CUDA peer access
  (symmetric memory and the FlashInfer all-reduce fusion fall back to NCCL), and the
  toolkit refuses to start the image on R570/R590.
- **Prebuilt nightlies:** `vllm/vllm-openai:cu135-nightly` (#65765); `cu134-nightly` was
  last pushed 2026-11-11.

This is a real, working build recipe — not the default wheel or image, and still pinned to
PyTorch nightlies rather than a stable release; tracking issue #49735 is still open.

Treat day-one Rubin serving as *in progress*, not shipped — see
`references/rubin-roadmap.md` before sizing a purchase on it.

**`sm_110` is Thor, not Rubin.** vLLM's own build comments place `sm_110`
in the Blackwell/Thor family alongside `sm_100`/`sm_103`
(`.buildkite/image_build/image_build_arm64.sh`,
`csrc/launch_bounds_utils.h`). Don't read a Rubin target into it.

**Thor + CUDA 13 + Triton gotcha.** `ptxas fatal: Value 'sm_110a' is not
defined for option 'gpu-name'` means the ptxas bundled with Triton predates
the device. It surfaces as `EngineDeadError`, which looks like an engine bug
rather than a toolchain mismatch. Fix: point `TRITON_PTXAS_PATH` at the CUDA
toolkit's own ptxas. Documented in `docs/usage/troubleshooting.md`.

## 7. NVL72 handling in vLLM

- No hardcoded 72-GPU logic; NVLink detected generically via NVML p2p
  (`is_fully_connected` in `platforms/cuda.py` at v0.35.0).
- Communicator layer has FlashInfer NVLink one-/two-sided all-reduce
  (`fused_moe/prepare_finalize/flashinfer_nvlink_*.py`) and NCCL symmetric memory
  default TP (v0.11 #24532, #25070, +3–4% throughput).
- **`--all2all-backend auto` (v0.35.0, #54268)** picks `flashinfer_nvlink_one_sided` for expert parallelism on GB200/GB300/VR200 (any data-parallel size) or on a single HGX B200/B300 node launched by vLLM, for BF16/FP16, ModelOpt NVFP4 or 128x128 block-FP8 models without LoRA; every other deployment keeps `allgather_reducescatter`. A multi-host HGX deployment gets no one-sided path.
- Scale-out pattern: **large DP/EP engine + NixlConnector/Mooncake for cross-node
  P/D disagg**, not a single 72-way TP. EPLB (Expert Parallel Load Balancer) matured
  v0.11–v0.19; Elastic EP (dynamic scale up/down) in v0.19 (#37131).
- **Multi-node `--all2all-backend deepep_v2` on the `vllm/vllm-openai` v0.32.0 to
  v0.35.0 images dies at startup**: log `Failed to get RDMA connection speed: [Errno 2] No such file
  or directory: 'ibstat'`, then `ZeroDivisionError` in `get_theoretical_num_sms`
  (#62677, open; fix PR #63588 unmerged; v0.35.0's Dockerfile still installs no `infiniband-diags`). DeepEP reads the RDMA rate from `ibstat` for the HCA named by
  `EP_NIC_NAME` (default `mlx5_0`); the image ships no `ibstat`. Fix: build a derived
  image with `infiniband-diags` and set `EP_NIC_NAME` to the fabric HCA.
- **PCP/DCP (Prefill/Decode Context Parallel)** + **DBO (Dual-Batch Overlap)**
  framework being built out; see `docs/serving/expert_parallel_deployment.md`.

## Sources

[vLLM v0.10.2](https://github.com/vllm-project/vllm/releases/tag/v0.10.2) ·
[vLLM v0.11.0](https://github.com/vllm-project/vllm/releases/tag/v0.11.0) ·
[vLLM v0.11.1](https://github.com/vllm-project/vllm/releases/tag/v0.11.1) ·
[vLLM v0.12.0](https://github.com/vllm-project/vllm/releases/tag/v0.12.0) ·
[vLLM v0.19.0](https://github.com/vllm-project/vllm/releases/tag/v0.19.0) ·
[vLLM v0.26.0](https://github.com/vllm-project/vllm/releases/tag/v0.26.0) ·
[vLLM v0.27.0](https://github.com/vllm-project/vllm/releases/tag/v0.27.0) ·
[NVIDIA vLLM release notes 25.09](https://docs.nvidia.com/deeplearning/frameworks/vllm-release-notes/rel-25-09.html).
