---
name: vllm-caching
description: |-
  vLLM tiered KV cache configuration for production H100/H200 clusters. Native CPU offload, LMCache (CPU+NVMe+GDS), NixlConnector (disaggregated prefill), MooncakeConnector (RDMA), MultiConnector composition. Version gates, sizing math (flag total across TP, not per-GPU — opposite of SGLang), KV-vs-weights offload distinction operators most often get wrong.
when_to_use: |-
  Trigger on "vllm kv cache", "kv offload", "prefix caching", "LMCache", "NixlConnector", "MooncakeConnector", "kv_offloading_size", "kv-offloading-backend", "disaggregated prefill", "tiered kv", "CPU offload kv", "long context concurrency", "TTFT too slow", "prefill bottleneck", "GDS cuFile", "gpu_memory_utilization full", "how many concurrent requests", "KV won't fit", "long prompts too slow", "extending vLLM KV beyond HBM". SGLang-to-vLLM migration on CPU KV sizing, whether to add LMCache to existing deploy. Also implicit contexts — "audit KV config", "deploy-memo cache", "serve_args kv", "cache strategy for {model}", "long-context serve recipe" — any time authoring/reviewing a KV-cache deploy recipe.
---

# vLLM tiered KV caching

Target audience: operators running vLLM on H100/H200-class datacenter GPUs in production. Assumes CUDA 12/13, Kubernetes or bare container deployment, multi-GPU tensor parallel.

**Where this sits.** Cache flags are one slice of a serving config: the manifest
that carries them (cache mounts, probes, image tags) is **`vllm-deployment`**,
the non-cache throughput knobs are **`vllm-performance-tuning`**, and the numbers
that justify either are **`vllm-benchmarking`** — all in the `vllm` plugin. For
the same problem on other stacks, see **`sglang-hicache`** (SGLang's tiering) and
**`lmcache-mp`** (LMCache as a standalone server rather than in-process).

## Version gates — check these FIRST

Confirm the vLLM version before recommending any config.

| Feature | First release | Notes |
|---|---|---|
| Native CPU KV offload (`vllm/v1/kv_offload/`) | **v0.11.0** (2025-10-02) | Infrastructure + scheduler integration |
| CLI flags `--kv-offloading-size` / `--kv-offloading-backend` | **v0.11.1** (2025-11-18) | Before this, required editing config objects |
| LMCache / NIXL built into the official x86 `vllm/vllm-openai` image | **v0.11.0 or earlier** | Build flag set on `v0.11.0`; `v0.13.0` ships lmcache 0.3.11 and nixl 0.8.0, both importable. Every checked tag from v0.22.0 up bundles them — never `pip install lmcache` at container start to make up for a supposedly missing package. |
| `--calculate-kv-scales` deprecated, then removed | deprecated pre-v0.19; **removed in v0.28.0** (#49389) | Accepted with a deprecation warning through v0.27.1; on v0.28.0+ the flag no longer exists — delete it from serve args before upgrading. FP8 KV without shipped scales falls back to scale=1.0 (see pitfalls). |
| KV Offload + Hybrid Memory Allocator (HMA) | **v0.21.0** (2026-05-15) | Native offload integrates with HMA — full enablement (#41445) + sliding-window groups (#41228) + multi-connector HMA (#39571), plus Qwen3.5/Mamba hybrid support (#35520). |
| **Native multi-tier offloading** (`TieringOffloadingSpec`, fs / obj / p2p secondary tiers) | **v0.22.0** (2026-05-29) | Framework #40020 + Python filesystem tier #41735; object-store tier #41968 and per-request policy hooks landed in v0.23.0. Native offload is no longer CPU-DRAM-only — an NVMe or S3 tier no longer requires LMCache. See the decision tree. |
| **HMA on by default for capable connectors** | **v0.23.0** (2026-06-15) | #41847. `disable_hybrid_kv_cache_manager` became tri-state (`None` = auto): vLLM disables HMA only for connectors that don't subclass `SupportsHMA`. This retires the manual-flag pitfall for native offload — see "Critical pitfalls". |
| `--kv-offloading-backend lmcache` means LMCache **MP** | **v0.23.0** (2026-06-15) | #42865. With `--kv-offloading-size` set, the flag selects `LMCacheMPConnector`, which dials an LMCache server at `tcp://localhost:5555` unless `kv_connector_extra_config` gives `lmcache.mp.host`/`lmcache.mp.port` (the in-tree fallback class; the external lmcache connector uses its own default, `grpc://localhost` from lmcache 0.5.9). Client and server transports must match: the 0.5.9 server defaults to gRPC and deprecates ZMQ, so a ZMQ client (the image's lmcache 0.5.7.post1, or the fallback class) needs `lmcache server --transport zmq`, or set `lmcache.mp.host` to `grpc://<host>` on a 0.5.9 client. The size value only switches offloading on; it is not passed to LMCache. Through v0.22.x the flag selected in-process `LMCacheConnectorV1`. |
| `P2pNcclConnector` removed | **v0.24.0** (2026-06-29) | #44854. Migrate to NixlConnector or the `p2p` secondary tier. |
| `p2p` secondary tier gets env-var defaults + hard `PYTHONHASHSEED` check | **v0.26.0** (2026-07-27) | #47636. `host`/`port` now default to `VLLM_P2P_SIDE_CHANNEL_HOST` (`localhost`) / `VLLM_P2P_SIDE_CHANNEL_PORT` (`5710`), not the old literal `7777`, and the tier raised at startup if `PYTHONHASHSEED` was unset — **lifted in v0.29.0** (#51875), which gives `NONE_HASH` a fixed default seed so cross-instance prefix sharing works unpinned. See `references/connectors.md`. |

Latest stable: **v0.35.0** (2026-12-08); `gh release view v0.35.0`, the git tag, PyPI `0.35.0` and the `vllm/vllm-openai:v0.35.0` image all resolve. Confirm the deployed tag before recommending a config; per-tag evidence lives in `references/sources.md`.

| Question | Answer at v0.35.0 | Action |
|---|---|---|
| Does the image bundle LMCache / NIXL / Mooncake? | Build flag `INSTALL_KV_CONNECTORS=true` is set on every checked tag from `v0.11.0` through `v0.35.0`, including `-efa`, `-cu129`/`-cu130`, arm64 and model tags such as `glm51-cu130` (per-tag list: `references/sources.md`). Runtime imports load on `v0.29.0`, `v0.32.0`, `v0.33.0`, `v0.34.0` and `v0.35.0` (lmcache 0.5.7.post1, nixl 1.5.2, mooncake 0.3.14 on the last two). | Run the two-step check below on the exact tag before production. The `v0.34.0` and `v0.35.0` images' lmcache 0.5.7.post1 is below the 0.5.8 security floor: for `LMCacheMPConnector` install lmcache ≥ 0.5.8 over it; do not use in-process `LMCacheConnectorV1` on it (`references/known-bugs.md`, lmcache ≥ 0.5.7 row). **On `v0.35.0` the bundled 0.5.7.post1 connector no longer imports** (`cannot import name 'get_kv_cache_spec_kind'`, logged as `External LMCacheMPConnector is not available`): vLLM falls back to its in-tree class, which has no `SupportsHMA`, so HMA turns off and hybrid models lose support. lmcache 0.5.8 and 0.5.9 import cleanly there and declare `SupportsHMA`. Treat `v0.28.0`, `v0.30.0` and `v0.31.0` as unknown, not known-bad. |
| Is the tag safe to run? | Bundled ≠ safe. Floor **v0.35.0**: high-severity advisories are fixed in every release up to v0.34.0 (GHSA-55m4-88pw-2875, remote DoS, < 0.34.0), and `--api-key` is bypassable below v0.22.0 (CVE-2026-48746, `Host:` header). **v0.14.1** (CVE-2026-22778, pre-auth RCE, video models only). | Run ≥ v0.35.0. `v0.14.0`, `v0.19.0`, `v0.19.0-cu130` bundle correctly but sit below the floor. Detail: `vllm-configuration` § Server auth. |
| CUDA 12 (`-cu129`) tag? | None from v0.33.0 through v0.35.0: wheels and images are CUDA 13 only (#62575); v0.35.0 images are CUDA 13.2.1 on Python 3.14 (CUDA 13.0.2 and Python 3.12 through v0.34.0). The v0.31.0–v0.32.0 `-cu129` images pin `lmcache == 0.4.4`, `nixl == 1.4.1`. | Use the CUDA 13 tag; a custom Python 3.12 `site-packages` mounted into a v0.35.0 container no longer loads. Never serve LMCache from a `-cu129` image: 0.4.4 is below the lmcache security floor (≥ 0.5.8 for MP, see Hybrid models) and too old for MP on a hybrid model. |
| Installing a NIXL or LMCache wheel by hand? | At v0.35.0 `requirements/kv_connectors.txt` pins `nixl == 1.5.2` (same at v0.34.0; `1.5.0` at v0.33.0), `lmcache == 0.5.7.post1` and `mooncake-transfer-engine == 0.3.14` (both exact; `lmcache >= 0.5.6` and `mooncake-transfer-engine >= 0.3.14` at v0.34.0, `lmcache >= 0.3.9` through v0.32.0, `mooncake-transfer-engine >= 0.3.12` through v0.33.0), `cupy-cuda13x != 14.1.0`. From v0.33.0 NixlConnector raises `RuntimeError: NIXL >= 1.5.0 is required` on an older wheel (#61032). | Match the pin of the tag in use: read `requirements/kv_connectors.txt` at that tag (v0.30.0–v0.31.0 pin `nixl == 1.4.1`). `ImportError: libcudart.so.12` importing `nixl_ep` on a CUDA 13 image = dual-wheel build bug, fixed in v0.22.1. |
| Is the tag out yet? | Container images can appear before the GitHub release. | Gate on image availability (Docker Hub tag list), not on PyPI. |

### Two-step bundling verification (build flag + runtime import)

Build flag = "we tried to install it." Runtime import = "the package actually loads." Different things — the torch-conflict era of mid-2025 had cases where the build flag said yes but `import lmcache` failed at runtime.

**Step 1 — build-flag check (no pull, ~1s):**

```bash
${CLAUDE_SKILL_DIR}/scripts/inspect-vllm-image.sh <tag>
```

Prints `LMCache/NIXL/Mooncake: YES (built with INSTALL_KV_CONNECTORS=true)` if the build layer ran the kv_connectors install.

**Step 2 — runtime-import check (pull if needed, ~30s after pull):**

```bash
${CLAUDE_SKILL_DIR}/../lmcache-mp/scripts/verify-bundling.sh <tag>
```

Where the `lmcache-mp` skill is absent, `docker run --rm --entrypoint python3 vllm/vllm-openai:<tag> -c 'import lmcache, nixl, mooncake'` covers the package imports only, not the adapter and connector checks below.

The script starts a sleep-overridden container, exec's a Python probe that confirms `lmcache`, `nixl`, `mooncake` import cleanly; checks the LMCache MP adapter classes and the `ParallelStrategy` version-hazard symbol; lists all registered KV connectors; loads each connector class through the factory's own thunk. Exit 0 = the connectors are usable on that tag (bundling only; the security floor is separate). Also grep the output for `External LMCacheMPConnector is not available`: it means the bundled lmcache cannot serve MP on that vLLM tag and the in-tree fallback (no `SupportsHMA`) took over. The four connectors it loads are the KV-offload set; the factory registers more (18 at v0.34.0 and v0.35.0), and its list is the only place the rest appear.

**`ImportError: cannot import name 'ParallelStrategy'`** at startup means a pre-0.4.4 lmcache (images from the v0.19.x era) paired with a newer vLLM. Pin a matching image pair; images from v0.29.0 on are unaffected. Never `pip install -U lmcache` to fix it: lmcache ≥ 0.5.7 breaks in-process `LMCacheConnectorV1` (`references/known-bugs.md`). Detail: `lmcache-mp`.

**Step 2 needs no GPU.** With lmcache 0.5.6+ the first MP-adapter import fails on `libcuda.so.1` where the NVIDIA driver is absent; the script retries once and prints `OK  (retried: …)`. A remaining `MP adapter classes FAIL` line is a real bundling failure.

For other diagnostics (LMCache logs, `gdscheck`, Prometheus metrics), see `references/diagnostics.md`.

## Decision tree — which backend

Ask these in order:

1. **Single node, CPU DRAM tier only, no disk?** → `--kv-offloading-backend native`. Zero extra deps, included since v0.11.1. Start here unless there is a concrete reason to add complexity.
2. **Single node, want NVMe (or S3, or a peer's DRAM) as a third tier?** → **on v0.22.0+, prefer the native multi-tier framework** — `OffloadingConnector` with `spec_name: TieringOffloadingSpec` and a `secondary_tiers` list. Registered tier types are `fs` (local filesystem/NVMe), `obj` (object store), `p2p` (peer vLLM instances over NIXL), `kvcr` (v0.30.0+, see `references/connectors.md`), and `example`. On v0.35.0+ with NVIDIA GPUDirect Storage on the host, `spec_name: FSOffloadingSpec` with `fs_backend: gds` moves blocks between GPU and files without the CPU tier (single file tier, no `secondary_tiers`; recipe in `references/connectors.md`). Zero extra pods, no second cache implementation to keep in version-sync. A deploy that needs LMCache-specific features goes to LMCache MP (step 3). Do not start a deploy on in-process `LMCacheConnectorV1`: LMCache deprecated the mode and closes its defects unfixed (`references/known-bugs.md`).
3. **Multiple vLLM pods on the same node want a SHARED KV cache, OR cache CPU work should not contend with the inference GIL, OR cache memory needs to scale independently of GPU pods?** → **LMCache MP mode** (separate-pod LMCache server, vLLM connects via ZMQ using `LMCacheMPConnector`; `--kv-offloading-backend lmcache` is its CLI shorthand on v0.23.0+). Defer to the **`lmcache-mp` skill** for the DaemonSet+Deployment pattern, image pair, ZMQ protocol, L2 adapter cascade.
4. **Disaggregated prefill across nodes (separate prefill and decode pods)?** → NixlConnector via `--kv-transfer-config`. Tunes TTFT and ITL independently.
5. **RDMA-backed KV transfer between nodes, high-throughput datacenter fabric?** → MooncakeConnector.
6. **NIXL between prefill/decode pods AND local CPU overflow on each?** → MultiConnector, composing NixlConnector + OffloadingConnector.
7. **Sparse-MLA decode model (e.g. DeepSeek-style), want a host-resident tier for cold KV pages?** → **`HiSparseConnector`, experimental; run v0.33.0+.** See `references/connectors.md` § HiSparseConnector.

Do not reach for LMCache or NIXL or Mooncake just because they exist. Native offload handles the 80% case with zero operational surface area. LMCache MP adds an extra pod and another image — only justified by the multi-pod-shared-cache or GIL-isolation cases above.

**For concrete config recipes for any of the above, see `references/connectors.md`.** Load that reference once a backend has been selected — it contains copy-paste-ready invocations with all required env vars, GDS host prerequisites (cuda-keyring, open kernel modules, Secure Boot), and the MultiConnector JSON format.

> **NIXL deep-dive** — NIXL itself (transfer library, 13 backend plugins, agent API, telemetry, ETCD/side-channel metadata, plugin authoring) lives in the dedicated **`nvidia-nixl`** skill. This skill covers vLLM-side wiring of NixlConnector / LMCache-P2P-over-NIXL only. Reach for `nvidia-nixl` when picking transports (`UCX_TLS`, GDS, Mooncake, libfabric…), tuning UCX, debugging `nixl_agent` directly, or writing custom plugins.

> **LMCache MP deep-dive** — the standalone-server multiprocess mode (`LMCacheMPConnector`, `lmcache server`, `lmcache/standalone:nightly`, DaemonSet+Deployment, L2 adapters: nixl_store / fs / mooncake_store / s3) is its own operational shape. The dedicated **`lmcache-mp`** skill covers it.

## Sizing math — READ BEFORE RECOMMENDING A NUMBER

**`--kv-offloading-size` is TOTAL across all TP ranks, in GiB.** This is the OPPOSITE of SGLang's equivalent flag (which is per-rank). Teams migrating from SGLang routinely under-allocate by a factor of TP.

If an SGLang config was 200 GB per GPU × 8 GPUs = 1600 GB, then on vLLM use `--kv-offloading-size 1600`. Not 200.

**For per-token KV formulas, worked slot-math examples, Dell XE9680 hardware reference numbers, and NVMe-vs-DRAM-vs-prefill load-time comparisons, see `references/hardware-sizing.md`.**

**Since v0.34.0 (unchanged at v0.35.0) vLLM sizes the KV cache from memory free after warmup (extensible KV cache, #56492), and `gpu_memory_utilization` unset means 1.0.** Leave `--gpu-memory-utilization` out unless the GPU is shared with another process, the device uses unified memory, or a connector allocates device buffers of its own; an explicit value in (0.8, 1.0) that withholds 1 GiB or more logs a warning. Opt out with `--no-enable-extensible-kv-cache` or `--gpu-memory-utilization 0.9`. The feature turns itself off — and sizing reverts to the estimate with a 0.92 default — for `--kv-cache-memory-bytes`, `--num-gpu-blocks-override`, elastic EP, a non-CUDA/ROCm platform, ROCm with a registering connector (NIXL, Mooncake, MoRI-IO, UMBP), `LMCacheMPConnector` through an lmcache without the `kv_cache_access` hook (before 0.5.8: legacy CUDA IPC cannot export it), and NIXL on device memory without an IMEX channel (log line `Extensible KV cache off: without an IMEX channel`; `--enable-extensible-kv-cache` keeps it on for cross-host transfers only). Explicitly requesting it where unsupported raises at startup. **`LMCacheMPConnector` with lmcache 0.5.8+ on v0.35.0 needs it on**: lmcache exports the KV cache as file descriptors, so `--no-enable-extensible-kv-cache`, `--kv-cache-memory-bytes`, `--num-gpu-blocks-override` or elastic EP fail startup with `ValueError: enable_extensible_kv_cache: a KV connector (e.g. LMCacheMPConnector with lmcache.mp.use_vmm_api) imports the KV cache through POSIX file descriptors, which needs it, but …`. Drop the flag, or set `"lmcache.mp.use_vmm_api": false` in `kv_connector_extra_config` (legacy CUDA IPC, estimate-based sizing); the automatic fallback (vLLM#69662) is unmerged. The default `--block-size` is 64 (was 16); `--block-size 16` restores the old value, ROCm paged attention keeps 16, and an offload `block_size` must be a multiple of it. Model Runner V1 is gone: `VLLM_USE_V2_MODEL_RUNNER=0` fails at startup.

**Delete `--mamba-cache-mode` from serve args before moving to v0.35.0.** The flag is removed in v0.35.0 (#63830): it no longer exists in the argument parser. On v0.33.0–v0.34.0 it is accepted and ignored whatever its value ([#60043](https://github.com/vllm-project/vllm/pull/60043)). Mamba prefix caching follows `--enable-prefix-caching` (`align` when on, `none` when off). LMCache MP on a Mamba/GDN hybrid then needs lmcache **0.5.9+** on the vLLM side: 0.5.8 reads the missing setting as `none` and rejects every Mamba group at startup (`MambaSpec with mamba_cache_mode='none'`). The value `all` already fails config validation from v0.32.0 ([#58997](https://github.com/vllm-project/vllm/pull/58997)); on v0.30.0–v0.31.x it warned and forced MRV1 ([#55041](https://github.com/vllm-project/vllm/pull/55041)).

**With `--kv-offloading-backend lmcache`, `--kv-offloading-size` sizes nothing on v0.23.0+**: the pair starts the LMCache MP connector and the standalone LMCache server owns capacity (→ `lmcache-mp`). For in-process LMCache pass `--kv-transfer-config '{"kv_connector":"LMCacheConnectorV1","kv_role":"kv_both"}'` and size it with `LMCACHE_MAX_LOCAL_CPU_SIZE`, which is GiB **per rank** — on ≤ v0.22.x vLLM set it to `--kv-offloading-size ÷ (TP × PP)` itself.

## Critical pitfalls

### `--disable-hybrid-kv-cache-manager` — required only for connectors that lack HMA support

**This changed in v0.23.0 (#41847) and the old advice is now actively harmful.** `disable_hybrid_kv_cache_manager` is tri-state, defaulting to `None` (auto): vLLM turns HMA off by itself, with a warning, only when the selected connector does not subclass `SupportsHMA`. Passing the flag by reflex on a modern build costs hybrid-model support and sliding-window performance for nothing.

Which connectors declare `SupportsHMA` at v0.35.0 (`HiSparseConnector`, `MoRIIOConnector`, `SimpleCPUOffloadConnector` and `UMBPStoreConnector` also declare it):

| Connector | `SupportsHMA`? | Consequence |
|---|---|---|
| `OffloadingConnector` (native, `--kv-offloading-size`) | **yes** | Do NOT pass the flag. HMA stays on. |
| `NixlConnector` / `NixlPullConnector` / `NixlPushConnector` | **yes** | Do NOT pass the flag. |
| `MooncakeConnector`, `MooncakeStoreConnector` | **yes** | Do NOT pass the flag. |
| `MultiConnector` | **yes**, but only if *every* child supports HMA | One non-HMA child disables HMA for the whole composition. |
| `LMCacheMPConnector` | **yes** with lmcache ≥ 0.5.0 (the external package's class); the vLLM-repo fallback class does not | Keep the external `lmcache` import healthy and omit the flag. See the `lmcache-mp` skill. |
| `LMCacheConnectorV1` (in-process) | **no** | HMA auto-disables. This is why LMCache in-process is still blocked on hybrid models (LMCache #3106). |

On vLLM ≤ v0.22.x the flag was mandatory with `OffloadingConnector`, and the startup error named it:

```
ValueError: Connector OffloadingConnector does not support HMA but HMA is enabled.
Please set `--disable-hybrid-kv-cache-manager`.
```

If a deploy still hits that error on v0.23.0+, the cause is a connector genuinely lacking HMA support, not a missing flag — read the warning line vLLM emits, which names the connector.

### Hybrid models (Qwen3.5, Gemma-4, Mamba+attention)

Pick in this order: native offload → native multi-tier (disk/object tier) → LMCache MP → never the in-process `LMCacheConnectorV1`.

| Path | Status at v0.35.0 | Action |
|---|---|---|
| Native offload (`OffloadingConnector`) | Works from v0.21.0; HMA on by default from v0.23.0 | Serve with `--kv-offloading-size` and no HMA flag. Do NOT apply the old Gemma-4 + spec-decode workaround (disable HMA + shrink `--max-model-len`): the 0% hit-rate bug (vLLM#40624) is fixed and the workaround now costs performance. |
| LMCache MP (`LMCacheMPConnector`, lmcache ≥ 0.5.8 and **0.5.9 for Mamba/GDN hybrids on v0.35.0** (0.5.8 rejects their groups once `--mamba-cache-mode` is gone); 0.5.9 is current — earlier releases carry critical advisories: 0.3.9–0.5.5 an unauthenticated RCE over the MP transport, `/run_script` code execution below 0.5.6, further critical ones below 0.5.7 and 0.5.8) | Supported per model: upstream validates sliding-window (Gemma 3/4, gpt-oss), Mamba/GDN (Qwen3.5/3.6/3.8), KDA (Kimi), sparse-MLA (DeepSeek-V4/V4.1-Flash) and sparse-attention (GLM 5.x, MiniMax-M3) recipes | Use when a hybrid needs an LMCache tier, after finding the model on https://docs.lmcache.ai/mp/hybrid_models.html. Needs a CUDA 13 image (`-cu129` bundles lmcache 0.4.4). Detail: `lmcache-mp`. |
| LMCache in-process (`LMCacheConnectorV1`) | **Blocked**, LMCache#3106 open: no `SupportsHMA`, so HMA auto-disables and the single-shape `MemoryObj.tensor` fails on mixed attention groups | Never use on a hybrid. The object-group-collapsing workaround posted on #3106 is unverified; see `lmcache-mp`. |
| `MoRIIOConnector` (ROCm), SWA hybrids | READ mode works from v0.30.0. WRITE raises `NotImplementedError: MoRIIO WRITE mode does not support sliding-window cache groups` (≤ v0.32.0: `…hybrid KV cache groups`) | Use READ mode, or pass `--disable-hybrid-kv-cache-manager` with WRITE. |
| `MoRIIOConnector`, Mamba/KDA hybrids | READ mode from v0.31.0, WRITE mode from v0.33.0 (#60544; heterogeneous TP is not supported for Mamba/KDA at v0.35.0). Startup-checked: two Mamba states (conv + SSM), one cache spec across Mamba groups, DSpark the only spec-decode method; READ also needs exactly one transferable attention group. On v0.31.0–v0.32.0 WRITE fails with `set kv_connector_extra_config.read_mode=true` | On ≤ v0.32.0 set `kv_connector_extra_config.read_mode=true`. At v0.33.0 mismatched prefill/decode TP sizes need MLA or both TP sizes ≥ the KV head count, else `NotImplementedError: MoRIIO heterogeneous TP requires replicated KV heads` (#61726). |

**`--prefix-cache-retention-interval` (SWA and SSM models only).** From v0.29.0 the default is `0`: only the latest replayable prompt boundary is retained (the system prompt is still kept); a positive `N` retains every `N` tokens.

- Set it as the CLI flag. `VLLM_PREFIX_CACHE_RETENTION_INTERVAL` is removed from v0.30.0 and does nothing.
- Hybrids running EAGLE or MTP get dense retention automatically; they need no flag. On ≤ v0.34.0 never set a positive interval on one that also runs a KV connector (`--kv-offloading-size`, `--kv-transfer-config`): the first revisit of a prefix then hits only up to the interval (vLLM#64808). On v0.35.0 lookahead block hashes are the only EAGLE/MTP prefix-cache mode (#66234; `disable_lookahead_block_hashes` is gone) and #65263 is in, so the connector no longer zeroes the lookahead; #64808 itself is still open, so re-measure the hit rate after combining a positive interval with a KV connector. A connector without lookahead support (`LMCacheConnectorV1`, `LMCacheMPConnector`, FlexKV, HF3FS) logs `does not support hash lookahead; spec decode acceptance may drop` on a spec-decode deploy; every other connector supports it by default.
- Agentic multi-turn traffic without spec-decode is where `0` bites. If prefix hit rate drops after an upgrade to v0.29.0+, set a positive interval and re-measure before changing anything else.
- From v0.30.0 the interval also gates which SWA/SSM chunks `OffloadingConnector` offloads (native and multi-tier). It must be a multiple of the SWA group's `tokens_per_chunk`, or startup raises `ValueError`.

v0.29.0+ also cuts Mamba prefix-caching TTFT by 9–25% with no flag; count it when weighing an upgrade for a Mamba or hybrid deploy.

Pure-transformer models (Qwen3-14B, Llama-3, Mistral-7B) are unaffected; the standard offload recipes work on any v0.14.0+ tag.

Recheck the hybrid state at a new tag:

```bash
gh issue view 3106 --repo LMCache/LMCache --json state,updatedAt   # LMCacheConnectorV1 hybrid block
# which connectors declare HMA support at a given tag:
git -C <vllm-clone> grep -n "SupportsHMA)" v0.35.0 -- vllm/distributed/kv_transfer/kv_connector/v1/
```

### `--cpu-offload-gb` is NOT the same as `--kv-offloading-size`

| Flag | What it offloads | Unit | Effect |
|---|---|---|---|
| `--cpu-offload-gb` | **Model weights** | Per-GPU | Hurts prefill throughput; lets larger-than-HBM models fit |
| `--kv-offloading-size` | **KV cache** | Total across TP | Helps TTFT on cache hits; no effect on compute throughput |

Never recommend `--cpu-offload-gb` for a KV-tiering question. They are different subsystems with opposite throughput implications.

### FP8 KV cache without shipped scales

`--calculate-kv-scales` is gone from v0.28.0 (#49389); through v0.27.1 it only warned and had no effect. The checkpoint is the only source of KV scales, and through v0.35.0 vLLM silently drops the stored ones on MLA layers (DeepSeek-V2/V3, Kimi-K2, GLM-4.7-Flash; compressed-tensors Kimi-K2.6 checkpoints load q/k/v scales from v0.35.0, #63097), on Kimi-Linear / Kimi-K3 full-attention layers and on MiniMax-M3 sparse layers — those run at scale 1.0 exactly as if the checkpoint shipped none (vllm-project/vllm#65944, #65946, #66120, unfixed; the load log says `k_scale is not loaded`; detail in the `vllm-quantization` skill, `references/kv-cache.md` landmine 12). **On SM10x GPUs `--kv-cache-dtype auto` selects FP8 KV for GLM-5.x (`GlmMoeDsaForCausalLM`) from v0.32.0** (#60140, #60281) **and for GLM-5.3-Flash (`Glm5NextForCausalLM`) from v0.33.0, unchanged at v0.35.0** (#61228) — pass `--kv-cache-dtype bfloat16` to keep BF16 KV there. If `--kv-cache-dtype fp8` is set on a model whose checkpoint doesn't ship calibrated `k_scale`/`v_scale`, vLLM defaults to scale=1.0, which can clip pathological activations — especially on long code contexts where specific tokens produce large activations in specific layers.

Symptoms: subtle quality degradation, often only past 128k context. "Usually works fine" is the common operator experience because most activations fit, but the risk is real.

Recommend: stay on BF16 KV and use offload to claw back the memory. The prefill savings from offload hits dwarf whatever would be saved by moving KV from BF16 to FP8.

### NVSwitch doesn't accelerate host-to-GPU offload

Operators new to tiered caching sometimes assume NVSwitch/NVLink helps. It doesn't — those interconnects are GPU↔GPU only. KV offload traffic is **CPU DRAM → PCIe Gen5 x16 → GPU HBM**, one link per GPU. See `references/hardware-sizing.md` for the bandwidth numbers on XE9680-class hardware.

### NVMe tier is NOT a hot path

Loading a 100k-token BF16 context from NVMe takes ~5–7 seconds (Gen4 U.2, buffered) — still beats a ~10 second re-prefill, but DRAM beats NVMe by 20×. Size the DRAM tier to hold the hot working set; treat NVMe as overflow for sessions from "earlier today" that might come back.

## Offload "doesn't help" — root causes

Check in order, most common first:

1. **Concurrency is already at the memory wall, not the cache.** On an 8× H200 with a 300–500 GB weight footprint serving 200k+ contexts, 1–2 live slots is physics — compute jumped ~6× over the previous generation but memory bandwidth only ~1.6×. Adding offload doesn't raise live concurrency; it raises the *warm-set* size (sessions that skip re-prefill on return). Confirm the expectation is "more warm sessions," not "more simultaneous running."
2. **Hit rate is low.** No prefix reuse in the workload → offload gains nothing. Check `prefix_cache_hits_total` / `prefix_cache_queries_total`. Non-agentic, non-RAG traffic often has low prefix locality.
3. **Prefix caching is off.** It is on by default (`enable_prefix_caching: bool = True` in `vllm/config/cache.py` at v0.35.0); check the serve args for `--no-enable-prefix-caching`. With it off, offload has nothing to hit against.
4. **Flag sized as per-GPU (SGLang habit).** Check `vllm:cache_config_info` — the number reported is what vLLM actually allocated. If it's 1/TP of what was expected, this is the cause.
5. **Cold cache.** First N requests pay full prefill cost while filling the cache. Measure steady-state, not ramp-up.
6. **Max context set higher than needed.** If `--max-model-len` is 200k but typical requests are 8k, the scheduler reserves capacity for 200k; effective concurrency is starved. Tune `--max-model-len` to the 95th or 99th percentile of real traffic, not the theoretical maximum.
7. **Actually compute-bound.** Short prompts + many tokens out = decode-dominated. Offload can't help; more GPUs or a smaller model is the fix.

## Known bugs to check before recommending offload

Before authoring or approving an offload deploy, read `references/known-bugs.md` and recheck every row with `gh issue view <N> --repo <repo> --json state,stateReason`. It covers silent misses and stalls in native tiering (`TieringOffloadingSpec` secondary tiers, `OffloadingConnector` under long returning sessions), NVFP4 corruption over NixlConnector with mismatched block sizes, Mooncake Store under the BHLNC layout, `sync_load_budget_bytes` > 0 on Mamba/GDN hybrids (wrong output), and the in-process `LMCacheConnectorV1` defects that are no longer fixed upstream (including the lmcache ≥ 0.5.7 init failure).

## Other long-context knobs worth tuning alongside offload

Offload is necessary but not sufficient for stable long-context serving. Tune these alongside it:

- **`--block-size`** — default 16 through v0.33.0, **64 from v0.34.0**. Larger blocks reduce internal fragmentation at very long contexts (win past ~128k); on ≤ v0.33.0 try 32 there. On v0.34.0 and v0.35.0 pass `--block-size 16` or 32 only for short-context, high-concurrency prefix reuse where 64-token boundaries cut hits, and keep it identical on prefill and decode (#65218).
- **`--max-num-batched-tokens <N>`** — caps how many prefill tokens vLLM will batch in one step. Without it, a burst of long-prompt arrivals can starve decode and spike tail TTFT. Good starting value: 4096–8192 on H200-class.
- **`--load-format fastsafetensors`** — direct-mapped safetensors loader. Bundled in NVIDIA Dockerfile from v0.20.0 (#38950); also present in cu130-nightly. **`fastsafetensors` is a CLI flag, not an env var** — `VLLM_USE_FASTSAFETENSOR=1` does NOT exist. On consumer GPUs (no GDS) it auto-falls back to non-GDS mode with a `GDS is not supported in this platform` warning; loader still ~3× faster than default safetensors path (3.7 s for Qwen3-4B BF16 on RTX 4060 Ti). Pair with `HF_HUB_ENABLE_HF_TRANSFER=1` for first-pull download speed.

Do not enable `--enforce-eager` as a fragmentation workaround — it disables CUDA graphs and hurts steady-state throughput by more than fragmentation costs. Verified live: dropping `--enforce-eager` on Qwen3-4B (pure transformer, RTX 4060 Ti) cut prefix-cache-hit turn from 2.4 s → 0.64 s (-73 %). Only keep it when the architecture genuinely needs it (hybrid DeltaNet+Attention models like Qwen3.5).

## Validating that offload is actually helping

Prove the offload path end-to-end with `vllm bench serve --dataset-name prefix_repetition`, sized so the aggregate prefix footprint is above 2× the GPU KV slots and below the CPU tier's capacity (overshooting the CPU tier collapses the hit rate). Pass: `vllm:external_prefix_cache_hits_total` rises across the run and the pod log's `KV Transfer metrics` line shows non-zero `CPU_to_GPU_total_bytes`; then compare P50/P99 TTFT against a run without `--kv-offloading-size`. The bench command, sizing arithmetic, metrics snapshot and other cache workloads are in `references/validation.md`.

## Done when — authoring or auditing a KV-cache config

The recipe is finished only when every item holds for the exact tag deployed:

1. Every cache-related flag and env var in the serve args is accounted for: available at that tag (version gates), not removed or ignored (`--calculate-kv-scales`, `--mamba-cache-mode`, `VLLM_PREFIX_CACHE_RETENTION_INTERVAL`), and not the weights flag `--cpu-offload-gb` standing in for KV offload.
2. `--kv-offloading-size` is the TP-wide total in GiB with backend `native`. `--kv-offloading-backend lmcache` appears only where an LMCache MP server is deployed (v0.23.0+); in-process LMCache is sized per rank by `LMCACHE_MAX_LOCAL_CPU_SIZE`.
3. `--disable-hybrid-kv-cache-manager` appears only for a connector without `SupportsHMA` or MoRI-IO WRITE mode on a sliding-window hybrid.
4. The image tag passed both bundling steps and is ≥ v0.35.0.
5. Every row of `references/known-bugs.md` was rechecked and its avoidance applied.
6. A validation run shows `external_prefix_cache_hits_total` rising and a non-zero `CPU_to_GPU_total_bytes`.

## External references

- vLLM source: `vllm/v1/kv_offload/` (native), `vllm/distributed/kv_transfer/kv_connector/v1/` (all connectors), `requirements/kv_connectors.txt` (bundled backend pins)
- `docs/features/disagg_prefill.md` — overview of the disaggregation connector types (the doc says 9 at v0.35.0)
- LMCache config reference: https://docs.lmcache.ai/api_reference/configurations.html
- NVIDIA GPU Operator GDS: https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-rdma.html

See `references/sources.md` for verification dates and probe notes.
