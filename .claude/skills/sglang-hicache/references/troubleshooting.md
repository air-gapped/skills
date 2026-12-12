# Troubleshooting

Symptom → diagnosis → fix. Recheck via `gh issue view <N> --repo sgl-project/sglang` before quoting.

## Engine fails to start

### `ValueError: HiRadixCache only supports MHA, MLA, and NSA (DSA) models`

- **Cause**: SWA-class model (Gemma 3-4, Mistral, Llama-4 SWA layers) on v0.5.11 or earlier.
- **Fix**: Upgrade to ≥ v0.5.12 — PR [#23391](https://github.com/sgl-project/sglang/pull/23391) (merged 2026-05-06, closing #23659) ships SWA HiCache with day-0 Gemma 4. On builds you cannot upgrade, disable hicache on this arch.

### `AssertionError: enable_hierarchical_cache and disable_radix_cache are mutually exclusive`

- **Cause**: Both flags passed.
- **Fix**: Remove `--disable-radix-cache`. HiCache is itself a radix cache.

### `AssertionError: disaggregation-decode-enable-offload-kvcache is only supported when hicache-storage-backend is provided`

- **Cause**: PD decode-offload requires L3.
- **Fix**: Add `--hicache-storage-backend mooncake` (or another).

### `--hicache-ratio` at or below 1 (no startup error)

- **Cause**: the host pool is not larger than the device pool, so L2 holds nothing the device does not already hold. SGLang does not reject the value.
- **Fix**: Use `≥ 2` for production.

### `OOM: failed to allocate pinned host memory`

- **Cause**: `--hicache-size N` is per-rank — `--hicache-size 100 --tp 8` = 800 GB total. Host doesn't have it pinned-available.
- **Fix**: Either reduce `--hicache-size`, ensure `MEMLOCK` ulimit is high (`ulimit -l unlimited` or container caps), or switch to `--hicache-ratio` which auto-sizes from L1.

## Hits look low or hicache "doesn't help"

### Boot log shows auto-rewrite warnings

```
[WARNING] switching to page_first_direct layout for direct io backend
```

- **Cause**: layout × IO compatibility normalisation kicked in.
- **Action**: Not necessarily wrong, but verify it's the intended layout. The warning is the only signal.

### `sglang:cache_hit_rate` stays low

- **Cause options** (in order):
  1. **No prefix locality in workload** — non-agentic, non-RAG traffic has low reuse. `cat ~/sglang.log | grep prefix_cache` will show low matches even before hicache.
  2. **Cold cache** — first N requests pay full prefill cost. Measure steady-state.
  3. **Hicache ratio too small** — `--hicache-ratio 1.2` leaves only ~16% L1 size for prefetched-but-not-yet-used pages. Production: `≥ 2`.
  4. **L3 prefetch policy = best_effort** — returns L1+L2 hit immediately, ignores incomplete L3. Try `timeout` to actually wait for L3.
  5. **Storage backend slow** — Mooncake 0.5.6+ regression (#16797), file backend always slow (#21880). Check `sglang:prefetch_bandwidth` and the share of `sglang:cached_tokens_total{cache_source="storage"}`.

### TTFT regressed after enabling hicache

- **Cause**: Mooncake L3 regression from SGLang 0.5.5 to 0.5.6+ — issue [#16797](https://github.com/sgl-project/sglang/issues/16797) (inactivity-closed, no fix linked; unresolved). Or `wait_complete` prefetch policy (blocks request until L3 lands).
- **Fix**: A/B against L1+L2 only on identical traffic. Try `--hicache-storage-prefetch-policy best_effort` to bypass the L3 wait. Pinning `mooncake-transfer-engine` does not address it.

## Crashes / IMA at runtime

### `AssertionError: parent does not have child key` in `evict_host`

- **Cause**: Issue [#19212](https://github.com/sgl-project/sglang/issues/19212). Radix tree mutated during heap iteration in `write_back` policy.
- **Fix**: `--hicache-write-policy write_through` (the default). The `write_back` crash (#19212) was fixed and closed 2026-05-24 (PRs #22592, #23696), but write_through remains the safe default.

### `RuntimeError: Expected all tensors to be on the same device` in `mamba_pool_host.free`

- **Cause**: Issue [#23429](https://github.com/sgl-project/sglang/issues/23429). Mamba + write_back + `_evict_host_leaf` race on Qwen3.6-35B-A3B-FP8.
- **Fix**: `--hicache-write-policy write_through`. No other workaround.

### Shape-mismatch crash under PP>1 within minutes/hours

- **Cause**: Issue [#22607](https://github.com/sgl-project/sglang/issues/22607). Async prefetch + per-rank LRU diverge.
- **Fix**: Upgrade to ≥ v0.5.19 (PR #27010). Below that, `--pp-size 1`. Also see #30760: the same prefetch `all_reduce` mismatch at TP=4 with no PP, unfixed (inactivity-closed 2026-11-04), so `--pp-size 1` may not be sufficient; `SGLANG_ENABLE_RANK_CONSENSUS_CHECKER=1` detects rank divergence.

### Same crash with `Indexer with GLM5 pp2`

- **Cause**: Issue [#20529](https://github.com/sgl-project/sglang/issues/20529). Same root cause as #22607, surfaces around request 700-800.
- **Fix**: Drop to `--pp-size 1` for hicache + DSA stacks.

### `CUDA_EXCEPTION_4: Warp Illegal Instruction` in FlashAttnFwdSm90

- **Cause**: Issue [#19737](https://github.com/sgl-project/sglang/issues/19737). PyPI sgl-kernel 0.3.21 + FA3 + MoE + SXM (Hopper SXM, GB200).
- **Fix**: Install `sgl-kernel` from the GitHub Release artifact (built with `-DCUTLASS_ENABLE_GDC_FOR_SM90`), not PyPI. Or apply 3-line patch from the issue body to `cache_controller.py`.

## Mooncake-specific

### `Connection refused` / `Peer nic not found` after multi-node runtime-attach

- **Cause**: Issue [#23457](https://github.com/sgl-project/sglang/issues/23457). `local_hostname` falls back to `"localhost"` for all ranks; head node value broadcast to workers.
- **Fix**: Inject `MOONCAKE_LOCAL_HOSTNAME=$(hostname)` per node before launch and omit `local_hostname` from the attach payload. On builds older than the #23457 fix, use the static `--hicache-storage-backend mooncake` startup flag, not runtime attach.

### `segfault in cache_controller.backup_thread_func` on DSA + Mooncake L3

- **Cause**: Issue [#22757](https://github.com/sgl-project/sglang/issues/22757). Reproduced on H20 (DeepSeek-V3.2-AWQ) **and** B300 (GLM-5-NVFP4-MTP) at commit `e9d6b9e` — do not treat it as hardware-specific. Suspect the shared config, not the GPU: `--hicache-io-backend direct` + `--hicache-mem-layout page_first_direct` + `--hicache-storage-prefetch-policy timeout` + mooncake with `global_segment_size: "0"`, EAGLE spec-dec, `--page-size 64`.
- **Fix**: None confirmed — PR #22120 from the thread is closed unmerged and fixes a different issue. The crash is in the host→L3 backup path, so dropping L3 (omit `--hicache-storage-backend`, keep L2) removes it. Narrowing the shared flags above is untested.

## File-backend specific

### TTFT regresses massively despite all data in CPU

- **Cause**: Issue [#21880](https://github.com/sgl-project/sglang/issues/21880). Prefetch path dominates wall-time even with file backend warm.
- **Fix**: Don't use `file` in production. Use `mooncake` / `hf3fs` / `nixl`.

## Validation / debug commands

```bash
# Full boot log scan (use after engine starts)
journalctl -u sglang | grep -iE '(hicache|warning|error)'

# Per-tier hit counters (run twice, compare)
curl -s http://localhost:30000/metrics | \
  grep -E '^sglang:(cache_hit_rate|cached_tokens_total)'

# Verify backend wired up (v1.0.0: admin key required)
curl http://localhost:30000/hicache/storage-backend -H "Authorization: Bearer $ADMIN_KEY"
# {"hicache_storage_backend":"mooncake","hicache_storage_backend_extra_config":"...","hicache_storage_prefetch_policy":"timeout"}

# Force-flush all tiers (debug only — drops the cache)
curl -X POST http://localhost:30000/flush_cache \
  -H "Authorization: Bearer $ADMIN_KEY"
```

## When the user says "I migrated from vLLM and hicache numbers are worse"

Common causes in order:

1. **Sizing in wrong units** — vLLM `--kv-offloading-size` is total across TP, SGLang `--hicache-size` is **per rank**. `100 GB → 100 / TP per rank`. See `references/migration-from-vllm-caching.md`.
2. **Reasoning-parser missing** — SGLang reports `output_token_count` differently if `reasoning_content` is folded in. Check whether the comparison was apples-to-apples (e.g. `--reasoning-parser deepseek-r1` for R1 family on both sides).
3. **Page size mismatch** — vLLM default block 16, SGLang default page 1 on CUDA. Recommended 64 for hicache. The first hit rate from a page-size-1 baseline can look worse than vLLM's 16 default until set to 64.
4. **Workload doesn't have prefix locality** — agentic / RAG workloads do; raw chat usually doesn't. Hicache won't help on the latter.
5. **Prefetch policy** — the default is `timeout`; a launch command or YAML that sets `best_effort` returns before L3 hits land. Use `timeout` to wait for them.
