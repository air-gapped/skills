---
name: sglang-hicache
allowed-tools: Bash, Read, Write, Edit, Grep, Glob, WebFetch
description: |-
  SGLang HiCache (hierarchical KV cache) — three-tier prefix cache: GPU HBM (L1) → pinned host DRAM (L2) → distributed L3 (Mooncake / 3FS / NIXL / AIBrix / EIC / SiMM / file / LMCache). Covers `--enable-hierarchical-cache`, all `--hicache-*` flags, write policies, page_first* layouts, prefetch policy (best_effort / wait_complete / timeout), per-rank sizing, MHA / MLA / DSA / Mamba / SWA support matrix (SWA HiCache from v0.5.12; Mamba/DSA on Mooncake and 3FS from v0.5.11), runtime attach/detach HTTP admin, and auto-rewrite startup log lines that silently substitute layout × IO × storage combinations.
when_to_use: |-
  Trigger on "sglang hicache", "hierarchical cache", "sglang kv offload / cache / prefix caching", "sglang ttft too slow", "sglang long context", "--enable-hierarchical-cache", "--hicache-ratio / size / storage-backend / write-policy / io-backend / mem-layout / storage-prefetch-policy", "page_first / layer_first / page_first_direct", "mooncake / 3fs / hf3fs / nixl / aibrix / eic / simm backend", "hicache runtime attach / detach", "DeepSeek R1 / V3.2 prefix cache", "Qwen3-Next / Qwen3.5 sglang cache", "Gemma 3-4 sliding window sglang", "Mamba / SSM state offload", "DSA / NSA indexer offload", "PD-disagg decode kv offload", "sglang vs vllm caching", "sglang hybrid model caching", "migrating from LMCache to sglang". Audit / review `sglang.launch_server` invocations referencing hicache flags. Defer to `vllm-caching` for vLLM, and `nvidia-nixl` for transport-level NIXL details.
---

# SGLang HiCache — hierarchical KV cache

Target audience: operators running SGLang on H100/H200/H20/B200-class datacenter GPUs in production, especially long-context agentic workloads (coding agents, RAG, multi-turn chat) with strong prefix locality.

## Why this matters

Long-context inference is almost always KV-cache bound, not compute bound. HiCache extends effective KV capacity beyond HBM through pinned host DRAM (L2) and an optional distributed L3 (Mooncake / 3FS / NIXL / AIBrix / EIC / SiMM / file). Reported gains: TTFT –56% / throughput ×2 (Novita Qwen3-Coder-480B + 3FS), TTFT –84% on cache hits (Ant Group DeepSeek-R1-671B + Mooncake) — see [LMSYS blog 2025-09-10](https://www.lmsys.org/blog/2025-09-10-sglang-hicache/). LMSYS's headline "up to 6× / up to 80%" is uncited — trust the deployment-specific numbers.

**Why this skill exists alongside `vllm-caching`:** the two stacks are at parity on hybrid-attention models, so choose on topology and L3 ecosystem, not on a capability gap. Do not tell an operator that vLLM cannot cache 2026 hybrids — vLLM's native offload gained HMA support in v0.21.0 and HMA became the default for `SupportsHMA` connectors in v0.23.0, and LMCache MP added hybrid support in its 0.5 line. SGLang HiCache reached hybrid support first (v0.5.11 Mooncake and 3FS Mamba/DSA, v0.5.12 SWA, default-on via UnifiedTree in v0.5.14) and still has the broader menu of distributed L3 backends. Where vLLM's in-process `LMCacheConnectorV1` remains genuinely blocked (LMCache #3106), that is one connector, not the stack. For the arch × backend × release matrix and the "should we migrate?" decision tree, see `references/hybrid-models.md`.

> **NIXL deep-dive** — the NIXL transfer library (UCX / GDS / Mooncake / S3-OBJ plugins, agent API, telemetry) lives in the dedicated **`nvidia-nixl`** skill. This skill covers SGLang-side wiring of `--hicache-storage-backend nixl` only.

> **Routing across workers** — this skill is per-worker: the cache tiers inside one SGLang process. Deciding *which* worker a request reaches, so it lands where its prefix is already cached, is the router's job — see the **`shepherd-model-gateway`** skill (same `sglang` plugin) for cache-aware policy. A correctly tiered HiCache still thrashes if the router sprays requests round-robin.

## Versions

- **Latest stable**: v1.0.0 (2026-12-04); the last 0.5 line is v0.5.23 (2026-11-02). Release dates for every tag: `references/sources.md`.
- **v0.5.11 shipped the L3 hybrid milestones**: Mooncake Mamba/DSA (PR #21259), 3FS Mamba/DSA (PR #23241). **v0.5.12** added SWA HiCache (PR [#23391](https://github.com/sgl-project/sglang/pull/23391), merged 2026-05-06, day-0 Gemma 4).
- **v0.5.14 made HiCache the default for hybrid models**: `HybridModel` (SWA/Mamba) launches HiCache via **UnifiedTree** by default (PR [#27759](https://github.com/sgl-project/sglang/pull/27759), merged 2026-06-11), so hierarchical offload reaches sliding-window and Mamba hybrids out of the box rather than through arch-specific opt-in. v0.5.13 had already added decode-side HiCache for incremental KV transfer (#26227) and made Spec V2 the default speculative-decoding path (Spec V1 deprecated).
- **Image**: `lmsysorg/sglang:v1.0.0` (CUDA 13.0.3; bundles `mooncake-transfer-engine` 0.3.14 and `nixl-cu13` — `nixl-cu12` is no longer bundled; install `aibrix-kvcache`, `lmcache`, `simm` etc. as needed for that backend). Replacing an older pin: read § Upgrading past v0.5.15 first. Confirm any tag's bundle with `scripts/inspect-sglang-image.sh <tag>` (manifest and config only, no layer pull).
- **Source of truth for flags**: `python -m sglang.launch_server --help`. If this skill disagrees with `--help` on a flag spelling, trust `--help` and freshen the skill. Flags derive from dataclass field names; grep a field name, never a line number.
- **Flag surface**: `--hicache-write-policy` takes `write_through` (default), `write_back`, **`write_through_selective`**. `--hicache-io-backend` defaults to **`kernel`** and adds `kernel_ascend` alongside `direct`. `--hicache-mem-layout` defaults to `page_first` and adds **`page_first_kv_split`** and **`page_head`** to the old three; v1.0.0 adds `layer_first_kv_split` and `page_unified`. `--hicache-storage-backend` at **v1.0.0** accepts fifteen values — `file`, `fast_file`, `sim`, `mooncake`, `npu_memcache`, `hf3fs`, `nixl`, `aibrix`, `dynamic`, `eic`, `simm`, `mori`, `shm`, `tensorcast`, `seaweedfs`. `npu_memcache` arrived in v0.5.20, `tensorcast` in v0.5.21, `seaweedfs` in v0.5.22, `fast_file` in v1.0.0 — an older build rejects them as an invalid choice. `--enable-hicache` is an alias of `--enable-hierarchical-cache` from v0.5.23. v1.0.0 adds `--hicache-storage-key-scheme {rank-suffix,unified}` (`unified` is file-backend only, pins layout `page_unified` and IO `kernel`, and takes `--hicache-storage-head-partition` / `--hicache-storage-layer-partition` so one L3 serves different TP/PP topologies). `--hicache-ratio` unset resolves to 2.0 (1.2 under `--hicache-host-memory-mode buffer_only`), `--hicache-size` to 0 (ratio wins unless size is set).

## Security floor: v0.5.13

**Run ≥ v0.5.13.** Three **critical** advisories reach `<= 0.5.12`, all
published 2026-05-18, and `sgl-project/sglang`'s repo advisory feed returns
nothing — they are only in the **ecosystem** database
(`gh api "/advisories?ecosystem=pip&affects=sglang"`) — query that, not the repo
feed, when checking an sglang build.

| CVE | What it is |
|---|---|
| **CVE-2026-7301** (GHSA-gwv6-pq6m-p3rq) | The multimodal generation runtime scheduler's **ROUTER socket binds to `0.0.0.0` by default** and calls `pickle.loads()` on incoming messages — **RCE** for anyone who can reach the port |
| **CVE-2026-7302** (GHSA-qwrp-wghp-94q2) | Unauthenticated **path traversal**: `../` in an upload filename on certain endpoints writes arbitrary files anywhere the server process can write |
| **CVE-2026-7304** (GHSA-36m8-w8qf-g76p) | `>= 0.4.1.post7`: with `--enable-custom-logit-processor` on, objects go through `dill.loads()` unvalidated — **unauthenticated RCE**. Check for that flag before ruling a server out |

**All three are scoped to the multimodal generation runtime** (7304 only with
its flag on), so a text-only deployment is not exposed to any of them — do not raise a fleet-wide floor on this
without checking what each server actually serves.

**Do not confuse that ROUTER socket with HiCache's ZMQ.** They are different
sockets in different subsystems; the advisory is about the multimodal scheduler,
not about anything `--hicache-*` configures. **A default `0.0.0.0` bind plus
pickle on the wire recurs in this class of software** (CVE-2025-32444 and
CVE-2025-47277 in vLLM's KV-transfer pipes): when wiring any KV transport, ask
which interface it binds and whether it deserializes.

## Upgrading past v0.5.15 (latest stable v1.0.0)

**v0.5.21–v0.5.22 remove things an existing HiCache setup may still call:**

- `/clear_hicache_storage_backend` is gone (v0.5.21) — use
  `POST /hicache/storage-backend/clear`.
- `HiRadixCache`, `MambaRadixCache` and `SWARadixCache` are deleted (v0.5.21).
  Plugins or patches importing them fail; port them to `UnifiedRadixCache`.
- The unified radix tree runs on a Rust core by default (v0.5.21). Set
  `SGLANG_UNIFIED_RADIX_TREE_CORE_BACKEND=python` to rule it out of a regression.
- v0.5.22 needs Python ≥ 3.11 — on 3.10, `pip install sglang` silently resolves
  to an older release. `--enable-dp-attention` is removed in v1.0.0 — use
  `--attn-dp-size N`; `--dp-size` counts model replicas only.

**v1.0.0 turns deprecations into startup errors and locks the admin routes:**

- Every flag, choice value and environment variable deprecated during 0.5 is
  removed; the launch stops and names the replacement (or says the option had
  no effect). An invalid environment-variable value also stops startup instead
  of falling back to the default. Launch once on v1.0.0 and fix each named
  option before rolling out.
- `GET/PUT/DELETE /hicache/storage-backend` return 403 unless the server runs
  with `--admin-api-key` (or `SGLANG_ADMIN_API_KEY`); send that key as the
  bearer token — `--api-key` is not accepted. `POST /hicache/storage-backend/clear`
  needs the admin key only when one is configured.
- `PUT /hicache/storage-backend` also takes `hicache_write_policy`. A runtime
  `write_back` under `--hicache-host-memory-mode buffer_only` is rejected.
- Hybrid Mamba models checkpoint recurrent state only at fork points and
  request ends (`--hybrid-cache-checkpoints-level 2`); pass `3` for the old
  every-chunk checkpoints.
- `--enable-unified-cache-external-linker` (Mooncake direct linker) is a
  separate L3 path: it excludes `--enable-hierarchical-cache` and
  `--hicache-storage-backend`, and needs `--pp-size 1`.

**Two flags were renamed with no deprecated alias, so an existing launch command
dies with `unrecognized arguments`** (both v0.5.16):

| Old | New |
|---|---|
| `--enable-deepep-waterfill` | `--enable-waterfill` |
| `--optimistic-prefill-retries` | `--optimistic-prefill-attempts` |

**The unified radix tree became the default for everything.** v0.5.16 made it
the default for SWA, Mamba and DSA models; **v0.5.19 extended that to every
configuration including full-attention-only models**, and
`SGLANG_ENABLE_UNIFIED_RADIX_TREE` is ignored and can be unset.

**v0.5.18 relocates every compiled-kernel cache under `SGLANG_CACHE_DIR`**, so
the first launch after upgrading recompiles once. On a pod with a mounted cache
volume, expect one slow boot and re-point the mount — the release notes give
copy/symlink paths for `~/.triton`, `~/.cache/flashinfer`, `~/.cache/deep_gemm`,
`/tmp/torchinductor_$USER` and `~/.nv/ComputeCache`. Same release moves the CUDA
stack to torch 2.13.0.

**Two more defaults flipped**, both with an env-var escape hatch: MoE deferred
finalize on the NVFP4 + `flashinfer_trtllm` path
(`SGLANG_ENABLE_MOE_DEFERRED_FINALIZE=False` to revert), and unified-cache
out-of-window SWA slot freeing
(`SGLANG_OPT_UNIFIED_CACHE_FREE_OUT_OF_WINDOW_SLOTS=False`).

## Three-tier architecture, in one paragraph

L1 = GPU HBM, per-rank, owned by the engine. L2 = pinned CPU DRAM, per-rank (`MHATokenToKVPoolHost` / `MLATokenToKVPoolHost`), sized by `--hicache-ratio` or `--hicache-size`. L3 = an optional distributed pluggable backend (`HiCacheStorage` ABC, see backend table below). All three are addressed through one radix tree whose nodes carry extra `host_value` / `hash_value` fields: `UnifiedRadixCache` (`mem_cache/unified_radix_cache.py`) on v0.5.21+; `HiRadixCache` on older builds (plus `HiMambaRadixCache` through v0.5.17). A `HiCacheController` runs two CUDA streams (`write_stream`, `load_stream`) for L1↔L2 transfers and two daemon threads (prefetch, backup) for L2↔L3. TP ranks synchronise hit length via `all_reduce(op=min)` over a separate `gloo` `prefetch_tp_group`. Eviction: L1 follows `--radix-eviction-policy` (LRU); L2 only frees pages already replicated to L3; L3 eviction is delegated to the L3 backend (e.g. Mooncake's `eviction_high_watermark_ratio`). For full call paths, classes, and per-tier policies, see `references/architecture.md`.

## Decision tree — pick the L3 backend

Ask in order:

1. **Single node, host-DRAM tier only, no L3 needed?** → omit `--hicache-storage-backend`. Just `--enable-hierarchical-cache --hicache-ratio 2`. The L1↔L2 pipeline alone is the 80% case and doesn't need any extra service.
2. **Cluster with RDMA fabric and a managed Mooncake deployment?** → `mooncake`. The most-tested L3 in 2026, and the first with hybrid-Mamba support (PR [#21259](https://github.com/sgl-project/sglang/pull/21259); 3FS's #23241 followed, both first in v0.5.11). Requires Mooncake master + (optional) metadata server.
3. **Cluster with the DeepSeek 3FS operator already deployed?** → `hf3fs`. Best-tested with DeepSeek-R1 on H20-3e (LMSYS benchmark). Hybrid Mamba/DSA support shipped in v0.5.11 (PR #23241).
4. **NVIDIA Dynamo / GB200 / KVBM stack?** → `nixl`. Wraps 3FS / GDS / POSIX / OBJ; auto-priority `3FS > POSIX > GDS_MT > GDS > OBJ`. Use a `@config.toml` file via `--hicache-storage-backend-extra-config` — flags don't fit on one line.
5. **ByteDance AIBrix shop?** → `aibrix`. Volcengine cloud? → `eic`. Scitix RDMA cluster? → `simm`.
6. **Already standardised on LMCache and want vLLM/SGLang sharing?** → `--enable-lmcache` (an *alternative* to HiCache, not a backend underneath it). Cannot coexist with `--enable-hierarchical-cache`.
7. **Dev / CI / smoke test only?** → `file`. `SGLANG_HICACHE_FILE_BACKEND_STORAGE_DIR=/tmp/hicache`. **Do not use in production** — issue [#21880](https://github.com/sgl-project/sglang/issues/21880) documents the prefetch path as the bottleneck even with all data in CPU.

For per-backend env vars, install steps, and config recipes, see `references/storage-backends.md`.

## Baseline production config (the happy path)

The recipe in `docs/advanced_features/hicache_best_practices.md` converges across HF3FS and Mooncake examples:

```bash
python -m sglang.launch_server \
  --model-path Qwen/Qwen3-235B-A22B-Instruct-2507 \
  --tp 8 \
  --page-size 64 \
  --enable-hierarchical-cache \
  --hicache-ratio 2 \
  --hicache-mem-layout page_first_direct \
  --hicache-io-backend direct \
  --hicache-write-policy write_through \
  --hicache-storage-backend mooncake \
  --hicache-storage-prefetch-policy timeout \
  --hicache-storage-backend-extra-config '@/etc/sglang/mooncake.toml' \
  --mem-fraction-static 0.85 \
  --enable-cache-report --enable-metrics
```

`timeout` is the only prefetch policy explicitly recommended for production SLOs in the official docs — `best_effort` runs prefetches in the background and returns the device hit even if L2/L3 is partially loaded; `wait_complete` blocks until L3 hits land (high TTFT variance); `timeout` waits up to a budget then degrades gracefully. Tune via `prefetch_timeout_base` and `prefetch_timeout_per_ki_token` in the extra-config.

For PD-disaggregation add `--disaggregation-decode-enable-offload-kvcache` (only valid with a storage backend set). For full recipes (Mooncake H100 RDMA, 3FS DeepSeek-R1, NIXL Dynamo, runtime attach/detach), see `references/recipes.md`.

## Critical pitfalls

1. **`--hicache-size` is per rank, not total.** `--hicache-size 30 --tp 8` allocates 240 GB total across ranks, not 30 GB. The opposite of vLLM's `--cpu-offload-gb` (per-GPU) and `--kv-offloading-size` (total). Operators repeatedly OOM their hosts on this. Same convention as SGLang's other `--*-size` flags. On v0.5.21+, leaving both `--hicache-ratio` and `--hicache-size` unset auto-shrinks the pool to `--hicache-host-memory-fraction` (0.8) of host/cgroup memory; passing either one — as every recipe here does — turns that guard off, so size by hand.

2. **`--hicache-ratio` must be > 1.** Host pool must exceed device pool. The L2 capacity used for prefetch is `0.8 * (mem_pool_host.size − mem_pool_device.size)`, so `--hicache-ratio 1.2` leaves only ~16% of L1 for prefetched-but-not-yet-used pages — enough for spec-decode tests but chokes under multi-turn workloads. Production deployments use ratio ≥ 2.

3. **Layout × IO × storage are silently auto-rewritten at boot.** Normalisation rules live in `arg_groups/hicache_hook.py::handle_hicache()` (`server_args.py::_handle_hicache()` before v0.5.20); grep the symbol, not a line range:
   - `page_first_direct` + `kernel` IO → forces IO to `direct`
   - `page_first` + `direct` IO → forces layout to `page_first_direct`
   - Mooncake (or `npu_memcache`) + `layer_first` → forces `page_first` or `page_first_direct`
   - v0.5.22+: `--hicache-host-memory-mode buffer_only` + `write_back` → forces `write_through`, logged at **INFO** as `... resolves --hicache-write-policy write_back to write_through` (v0.5.19–v0.5.21 refuse to start instead)
   - `--hicache-storage-key-scheme unified` (v1.0.0) → forces layout `page_unified` and IO `kernel`, logged at WARNING as `replacing --hicache-mem-layout ...` / `replacing --hicache-io-backend ...`
   - `--enable-unified-memory` + `page_first_direct` → forces layout `page_first` and IO `kernel` (`switching to the page_first layout with the kernel io backend`)
   - Builds before v0.5.14 only: explicit FA3 decode backend + `kernel` IO → forces IO to `direct` ("FlashAttention3 decode backend is not compatible" warning). Gone from v0.5.14 on — do not blame FA3 for a layout/IO mismatch on a current build.
   
   If benchmark numbers don't match the recipe, **scan the boot-time WARNING log** for the substitution — no error, just a log line. Verify with `journalctl -u sglang | grep -iE 'switching to|replacing --hicache|resolves --hicache'` (or `docker logs <id> 2>&1 | grep ...`); the effective values are the `hicache_mem_layout=` / `hicache_io_backend=` fields of the `server_args=` line logged at startup.

4. **Hybrid-attention model support is version-gated, and the gate moved twice.** As of v0.5.14+ hybrids are the *default* path, not an opt-in:
   - **v0.5.14 (#27759)**: `HybridModel` (SWA/Mamba) launches HiCache through **UnifiedTree by default**. This supersedes the per-arch opt-in story below and is the single most important version line for hybrid deploys — a config tuned on v0.5.11–v0.5.13 may take a different code path after upgrade, so re-benchmark rather than assuming continuity.
   - **Mamba / SSM** (Qwen3-Next, Qwen3.5, MiniMax-M2 family): ✓ on Mooncake L3 (#21259, v0.5.11) and 3FS (#23241, v0.5.11).
   - **DSA** (DeepSeek-V3.2): ✓ on Mooncake and 3FS (v0.5.11).
   - **SWA** (Gemma 3-4, Mistral-class): ✓ as of v0.5.12 — PR [#23391](https://github.com/sgl-project/sglang/pull/23391) merged 2026-05-06 (day-0 Gemma 4), closing #23659. Pre-v0.5.12 raises `ValueError: HiRadixCache only supports MHA, MLA, and NSA (DSA) models` — upgrade to ≥ v0.5.12.
   - **Hybrid SWA without a hicache guard.** Exactly **two** architectures have a guard that keys on hierarchical cache: `Step3p5ForCausalLM` and `Step3p7ForConditionalGeneration` (`arg_groups/overrides.py` sets `swa_full_tokens_ratio = 1.0` and `disable_hybrid_swa_memory = True` under `enable_hierarchical_cache`; the log line names only Step3p5). Every other member of the hybrid-SWA set is unguarded — Llama-4, gpt-oss, Gemma-4, Granite-SWA, DeepSeek-V4, MiMo-V2, Laguna, Mellum, MuseGlimmer, Inkling, UnlimitedOCR. From v1.0.0 a model whose HF config mixes sliding and full `layer_types` also takes the hybrid-SWA path, so an unlisted architecture can land in the unguarded set. UnifiedTree-by-default (#27759) did **not** add guards.
     - **Gemma-3 is safe, Gemma-4 is not.** `gemma2_gemma3.py` (like `exaone.py`, `olmo2.py`) disables hybrid SWA memory *unconditionally*, so those archs never enter the path. Adjacent names, opposite behaviour.
     - **Inkling cannot take the usual mitigation** — `models/inkling.py` asserts `not disable_hybrid_swa_memory`.
     - Before serving an unguarded arch with hicache, run a quality eval against hicache off. Full list: `references/hybrid-models.md`.
   
   For the full arch × backend matrix and migration story from vLLM/LMCache, see `references/hybrid-models.md`.

5. **`write_back` crashes under load — fixed, but verify before switching.** Issue [#19212](https://github.com/sgl-project/sglang/issues/19212) (`AssertionError: parent does not have child key` in `evict_host()`) is fixed by PRs [#22592](https://github.com/sgl-project/sglang/pull/22592) and [#23696](https://github.com/sgl-project/sglang/pull/23696). `write_through` is still the default and still the safe choice; `write_back` is now a defensible experiment on ≥ v0.5.12 rather than a known crash.

6. **PP + HiCache: fixed in v0.5.19. Below that, keep `pp_size = 1`.** Issue [#22607](https://github.com/sgl-project/sglang/issues/22607) (high-priority meta): async L3 prefetch + per-rank scheduler diverge under `--pp-size > 1`; wall-clock LRU selects different victims per rank → host-tree shape mismatch → crash. **Closed 2026-08-25 by PR [#27010](https://github.com/sgl-project/sglang/pull/27010)** ("Fix PP inconsistency with HiCache L3"), first released in **v0.5.19**. The earlier writing-ack-sync PR #22878 was closed unmerged and is not the fix. **Separately unfixed:** [#30760](https://github.com/sgl-project/sglang/issues/30760) reports a HiCache prefetch `all_reduce` deadlock at **TP=4 with no PP** — mismatched call count across ranks. The inactivity bot closed it 2026-11-04 and candidate PR [#33029](https://github.com/sgl-project/sglang/pull/33029) was closed unmerged, so treat it as live. It is independent of PP, so v0.5.19 does not clear a TP-only deploy; `SGLANG_ENABLE_RANK_CONSENSUS_CHECKER=1` makes the scheduler detect divergence among TP ranks.

7. **Mooncake L3 TTFT regression from SGLang 0.5.5 to 0.5.6+** (TTFT ~0.5 s → 5+ s, hit rate ~90% → ~30%; L3 only, worse as benchmark concurrency rises; the Mooncake engine version was held fixed, so pinning `mooncake-transfer-engine` does not address it). Issue [#16797](https://github.com/sgl-project/sglang/issues/16797) was closed by the inactivity bot 2026-05-12 with no fix linked — treat as unresolved. After enabling `mooncake`, A/B against L1+L2 only on identical traffic; if L3 is slower, try `--hicache-storage-prefetch-policy best_effort` to bypass and isolate.

8. **PyPI sgl-kernel 0.3.21 + FA3 + MoE + SXM = IMA.** Issue [#19737](https://github.com/sgl-project/sglang/issues/19737) (`CUDA_EXCEPTION_4: Warp Illegal Instruction` within ~10 min) was **closed COMPLETED 2026-05-03**. The workaround — install `sgl-kernel` from the GitHub Release artifact (built with `-DCUTLASS_ENABLE_GDC_FOR_SM90`) rather than PyPI — only matters if you are pinned to that old kernel build.

9. **Runtime attach/detach blocks until idle.** `PUT/DELETE /hicache/storage-backend` admin endpoints reject with HTTP 400 if any request is running, queued, in chunked-prefill, in PD bootstrap, or DLLM staging (`is_fully_idle()` check). With `dp_size > 1`, success is AND-aggregated across DP ranks — partial-success has no automatic rollback. Drain traffic before switching backends. From v1.0.0 these routes need `--admin-api-key` / `SGLANG_ADMIN_API_KEY` (403 otherwise; `--api-key` is not accepted); earlier builds leave them open unless it is set.

10. **`--page-size` is global, defaults to 1 on CUDA, recommended 64 for HiCache + L3.** Bigger pages reduce metadata / I/O overhead but lower hit rate when prefixes don't align. DeepSeek DSA forces `page_size = 64`; on SM100 with the `fa4` attention backend, non-MLA models are forced to `page_size = 128` (WARNING log); SSM models with `no_buffer` strategy + radix cache force `page_size = 1` and break with `trtllm_mha`. SSM with `extra_buffer` requires `mamba_track_interval % page_size == 0`.

## Open bugs to know before recommending

Recheck each state with `gh issue view <N> --repo sgl-project/sglang` before quoting.

PP+HiCache (#22607) is fixed in v0.5.19; the TP-only #30760 is not. Both are detailed with root-cause in "Critical pitfalls" #6 above. Unfixed:

| Issue | Severity | Affects | Workaround |
|---|---|---|---|
| [#30760](https://github.com/sgl-project/sglang/issues/30760) | high | HiCache prefetch `all_reduce` deadlock at **TP=4 with no PP** — mismatched call count across ranks. Inactivity-closed 2026-11-04, fix PR #33029 closed unmerged | None. `SGLANG_ENABLE_RANK_CONSENSUS_CHECKER=1` detects rank divergence. TP-only deploys are not safe from the #22607 family |
| [#39147](https://github.com/sgl-project/sglang/issues/39147) | medium | `file` backend only: `HiCacheFile.batch_exists_v2()` returns a shared prefix the SWA pool cannot serve on hybrid SWA+Mamba pools (`MooncakeStore` intersects correctly). Inactivity-closed 2026-11-15; fix PR #39267 still open | Use Mooncake for hybrid SWA+Mamba models |
| [#39444](https://github.com/sgl-project/sglang/issues/39444) | medium | `write_through` + Mooncake Store: a first-seen prefix can leave L1/L2 before its KV finishes backing up, so replay restores a partial prefix. Inactivity-closed 2026-11-16; v1.0.0 (#47626) stops recording a failed backup batch's unwritten tail as stored, so the next write-through rewrites it | Below v1.0.0 none published; `write_back` with `--hicache-storage-prefetch-policy wait_complete` does not reproduce it |
| [#22105](https://github.com/sgl-project/sglang/issues/22105) | medium | Input-length validation rejects requests that fit in L1+L2 (shows closed — stale-bot, no fix) | `--allow-auto-truncate` (silent truncation, not a real fix) |

**Closed with a fix** (no workaround needed on current releases): [#19212](https://github.com/sgl-project/sglang/issues/19212) `write_back` crash (2026-05-24, via PRs #22592 + #23696); [#23429](https://github.com/sgl-project/sglang/issues/23429) Mamba + write_back host-pool crash (2026-04-25); [#23457](https://github.com/sgl-project/sglang/issues/23457) Mooncake multi-node attach hostname (2026-06-15); [#19737](https://github.com/sgl-project/sglang/issues/19737) sgl-kernel 0.3.21 IMA (2026-05-03); [#20529](https://github.com/sgl-project/sglang/issues/20529) GLM5 pp2 indexer shape mismatch (2026-05-20); [#23659](https://github.com/sgl-project/sglang/issues/23659)/PR [#23391](https://github.com/sgl-project/sglang/pull/23391) SWA HiCache (2026-05-08); [#22572](https://github.com/sgl-project/sglang/issues/22572)/PR #23241 3FS hybrid Mamba/DSA (v0.5.11).

**Closed by the stale bot — treat as still-live risks, not fixes.** No maintainer fix was linked on any of them:

| Issue | Closed | Reality |
|---|---|---|
| [#21880](https://github.com/sgl-project/sglang/issues/21880) | 2026-06-18, inactivity | `file` backend slow in containers (`Pin budget: 0 tokens (ratio=0.000)`, prefetch dominates). Last substantive comment 2026-04-18 reproduced it. **Still don't use `file` in production** — though note the CP-aware LRU eviction added in v0.5.14 (#26670) touches this backend, so a fresh measurement is worth taking |
| [#22757](https://github.com/sgl-project/sglang/issues/22757) | 2026-06-14, inactivity | Segfault in `cache_controller.backup_thread_func` on DSA + Mooncake L3. **Not an H20 erratum** — the report carries two reproductions at commit `e9d6b9e`: H20 + DeepSeek-V3.2-AWQ (TP/DP 8) and **B300** + GLM-5-NVFP4-MTP (TP/DP 4). GPU, model, TP/DP and quantization all differ; the HiCache config is identical (`--hicache-io-backend direct` + `--hicache-mem-layout page_first_direct` + `--hicache-storage-prefetch-policy timeout` + mooncake with `global_segment_size: "0"`, EAGLE spec-dec, `--page-size 64`) — the combination this skill's recipes recommend. PR #22120 from the thread is **closed unmerged** and is a CUDA-13 `cudaMemcpyBatchAsync` fix for #21869, not a fix for this |
| [#16797](https://github.com/sgl-project/sglang/issues/16797) | 2026-05-12, inactivity | Mooncake L3 TTFT regression from SGLang 0.5.5 to 0.5.6+. No fix PR is linked. See pitfall 7 |

For symptom → diagnosis → fix flow, see `references/troubleshooting.md`.

## What to read next — and when

| File | Read when... |
|---|---|
| `references/architecture.md` | Understanding L1/L2/L3 paths, the radix-cache / `HiCacheController` classes, write/read/eviction policies, prefetch_tp_group, and which HiCache features landed in v0.5.14–v0.5.15. |
| `references/cli-flags.md` | Looking up a flag, default, valid values, or one of the auto-rewrite normalisation rules with the exact log line. |
| `references/storage-backends.md` | Picking or wiring up `mooncake` / `hf3fs` / `nixl` / `aibrix` / `eic` / `simm` / `dynamic` / `lmcache` / `file`. Per-backend deps, env vars, layout requirements, gotchas. |
| `references/recipes.md` | Concrete production commands for Mooncake-on-H100, 3FS DeepSeek-R1, NIXL Dynamo, file-backend dev, LMCache replacement, runtime attach/detach. |
| `references/hybrid-models.md` | The model-arch × storage-backend × version support matrix. Why `Llama4` / `GptOss` / `Gemma4` are footguns. The migration story from vLLM/LMCache. |
| `references/troubleshooting.md` | A specific error message, a wrong-looking number, or "TTFT regressed when I added hicache". Open bug list with symptoms + workarounds. |
| `references/migration-from-vllm-caching.md` | Operators with a vLLM/LMCache deploy hitting the hybrid-attention wall. What's equivalent, what's better, what's worse. |
| `references/sources.md` | Verifying or freshening external claims. Per-row `Last verified:` dates. |
| `scripts/hicache-doctor.sh` | Surfacing the boot-time auto-rewrites. Auto-detects systemd / docker / kubectl (or `--file` / `--stdin`), prints the resolved HiCache configuration and every rewrite line (`switching to ...`, `replacing --hicache-...`, plus the INFO-level `resolves --hicache-...`). Exit 1 when a rewrite fired, so it works as a post-deploy gate. Run it before trusting any benchmark. |
| `scripts/inspect-sglang-image.sh <tag>` | Confirm which `mooncake-transfer-engine` / `nixl-cu*` / `aibrix-kvcache` / `lmcache` versions an `lmsysorg/sglang:<tag>` image bundles, without pulling. Reads the image config blob from Docker Hub. |

The upstream repo at https://github.com/sgl-project/sglang is the most authoritative reference — `docs/advanced_features/hicache*.md`, `python/sglang/srt/arg_groups/fields/memory.py` for flag definitions (v0.5.20+; `server_args.py` before that), and `docs/advanced_features/hicache_storage_runtime_attach_detach.md` for the admin HTTP API. When this skill disagrees with the repo, trust the repo (and update this skill).
