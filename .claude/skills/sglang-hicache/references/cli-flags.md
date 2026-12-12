# HiCache CLI flags

All defaults from `python/sglang/srt/arg_groups/fields/memory.py`. **The normalisation moved:** `_handle_hicache()` no longer exists — as of PR #38047 (merged 2026-09-06, after v0.5.19) the `--hicache-*` field declarations live in `python/sglang/srt/arg_groups/fields/memory.py` and the logic in `python/sglang/srt/arg_groups/hicache_hook.py::handle_hicache()`. Grep the symbol, not a line range; this file's ranges predate the move.

## Master switch

| Flag | Type | Default | Effect |
|---|---|---|---|
| `--enable-hierarchical-cache` | flag | `False` | Required to activate any of the flags below. Mutually exclusive with `--disable-radix-cache` (asserts at startup) |
| `--enable-lmcache` | flag | `False` | Use LMCache instead of HiCache. Cannot coexist with `--enable-hierarchical-cache` |

## Sizing

| Flag | Type | Default | Effect |
|---|---|---|---|
| `--hicache-ratio` | float | unset → `2.0` (`cache` mode), `1.2` (`buffer_only`) | L2 size = `ratio × L1 size`. **Must be > 1** in `cache` mode (host pool must exceed device pool) |
| `--hicache-size` | int | `0` | L2 size in **GB per rank**. When > 0, overrides `--hicache-ratio`. **NOT total** — `--hicache-size 30 --tp 8` allocates 240 GB total |
| `--hicache-host-memory-fraction` | float | `0.8` | v0.5.21+. Only when neither ratio nor size is passed: shrinks the default ratio until all ranks' host pools fit this fraction of host/cgroup memory (after a 10 GiB reserve). **An explicit `--hicache-ratio` or `--hicache-size` turns auto-sizing off** |
| `--hicache-host-memory-mode` | enum | `cache` | v0.5.19+. `buffer_only` = L2 is a staging buffer, not a cache tier; requires a storage backend, rejected on PD decode. With `write_back`: v0.5.22+ rewrites it to `write_through` (INFO log), v0.5.19–v0.5.21 raise `ValueError` |

## Write / IO / layout

| Flag | Type | Default | Valid values |
|---|---|---|---|
| `--hicache-write-policy` | enum | `write_through` | `write_through`, `write_through_selective`, `write_back` |
| `--hicache-io-backend` | enum | `kernel` | `direct`, `kernel`, `kernel_ascend` |
| `--hicache-mem-layout` | enum | `page_first` (`layer_first` before v0.5.14) | `layer_first`, `page_first`, `page_first_direct`, `page_first_kv_split`, `page_head`; v1.0.0 adds `layer_first_kv_split`, `page_unified` |

`page_head` was added in v0.5.6 for heterogeneous TP. `page_first_kv_split` separates K and V tiles for backends that prefer split storage. `page_first_direct` is the only layout that enables zero-copy with `direct` IO. `page_unified` requires `--hicache-io-backend kernel` (v1.0.0).

## Storage backend (L3)

| Flag | Type | Default | Effect |
|---|---|---|---|
| `--hicache-storage-backend` | enum | `None` | `file`, `fast_file` (v1.0.0+), `sim`, `mooncake`, `npu_memcache`, `hf3fs`, `nixl`, `aibrix`, `dynamic`, `eic`, `simm`, `mori`, `shm`, `tensorcast` (v0.5.21+), `seaweedfs` (v0.5.22+). Omit to skip L3. |
| `--hicache-storage-prefetch-policy` | enum | `timeout` | `best_effort`, `wait_complete`, `timeout`. Production: `timeout` |
| `--hicache-storage-backend-extra-config` | str | `None` | JSON inline OR `@/path/to/file.{json,yaml,toml}`; the parsed dict is flat (see keys below) |
| `--hicache-storage-key-scheme` | enum | `rank-suffix` | v1.0.0+. `unified` names L3 objects independent of TP/PP topology; file backend only, no speculative decoding, no DCP; forces layout `page_unified` + IO `kernel`. Needs `--hicache-storage-head-partition` / `--hicache-storage-layer-partition` agreed fleet-wide |

`extra_config` keys read by `parse_storage_backend_extra_config()` (`mem_cache/hybrid_cache/hybrid_cache_controller.py`); every other key is handed to the backend unchanged:

| Key | Type | What |
|---|---|---|
| `prefetch_threshold` | int | Min L3 prefetch size in tokens. Floored to `page_size`. Default 256 |
| `prefetch_timeout_base` | float | Constant component of timeout (s). Default 1 |
| `prefetch_timeout_per_ki_token` | float | Per-1024-token component of timeout. Default 0.25. `timeout = base + (tokens / 1024) × per_ki_token` |
| `hicache_storage_pass_prefix_keys` | bool | Pass leading prefix keys to backend (some backends index by full prefix) |
| `tp_lcm_size` | int | Heterogeneous TP — the LCM of TP sizes that share this L3 namespace |
| `master_server_address` | str | Mooncake-only, top level — RDMA master daemon. Mooncake keys sit at the top level of the file, never under a `[mooncake]` table; see `recipes.md` Recipe 1 |
| `[plugin.<name>]` tables | object | NIXL only — one table per plugin, `active = true` selects it |

## Related flags that interact with HiCache

| Flag | When it matters |
|---|---|
| `--page-size N` | Default 1 (CUDA), 64 (MUSA). Recommended 64 for hicache + L3. DSA forces 64. SSM `no_buffer` forces 1 (incompatible with `trtllm_mha`). SSM `extra_buffer` requires `mamba_track_interval % page_size == 0` |
| `--mem-fraction-static` | Lower (e.g. 0.85) to leave room for the L1 KV pool that L2 will mirror |
| `--disable-radix-cache` | Mutually exclusive with `--enable-hierarchical-cache` — asserts at startup |
| `--disaggregation-decode-enable-offload-kvcache` | Only valid when `--hicache-storage-backend` is set (asserts at startup) |
| `--enable-cache-report --enable-metrics` | Required to see per-tier cache-hit metrics |
| `--admin-api-key <KEY>` | v1.0.0: required for `GET/PUT/DELETE /hicache/storage-backend` (403 without it; `--api-key` is not accepted) and for `POST /hicache/storage-backend/clear` once any admin key is configured. Bearer token on every call. (≤ v0.5.20 the clear route was `/clear_hicache_storage_backend`) |
| `--mamba-scheduler-strategy {extra_buffer, no_buffer}` | Required for SSM hybrid models with hicache. `extra_buffer` is the production choice |
| `--max-mamba-cache-size N` | Required for SSM hybrid models with hicache; sizes the Mamba state pool |

## Auto-rewrite normalisation rules — silent flips, watch the boot log

`arg_groups/hicache_hook.py::handle_hicache()` (formerly `server_args.py:_handle_hicache`) enforces compatibility, never errors, just rewrites and logs WARNING. The two rewrite rules are `resolve_layout_io_compatibility()` and `resolve_storage_layout_compatibility()`. If benchmark numbers don't match the recipe, scan the boot log for these.

### Layout × IO compatibility (`hicache_hook.py::resolve_layout_io_compatibility()`)

```
page_first_direct + io=kernel    → io rewritten to direct
page_first        + io=direct    → layout rewritten to page_first_direct
```

Log line: `"switching to {new_layout} layout for {io_backend} io backend"`.

### Storage × layout compatibility (`hicache_hook.py::resolve_storage_layout_compatibility()`)

Mooncake requires `page_first*`. With Mooncake + `layer_first`:

```
io=direct     → layout becomes page_first_direct
io=kernel     → layout becomes page_first
io=otherwise  → layout unchanged (factory may still error)
```

Log: `"switching to {new_layout} layout for {io_backend} io backend"`.

### Key scheme and unified memory (v1.0.0)

```
--hicache-storage-key-scheme unified  → layout becomes page_unified, io becomes kernel
--enable-unified-memory + page_first_direct → layout becomes page_first, io becomes kernel
```

Logs (WARNING): `"--hicache-storage-key-scheme unified ... replacing --hicache-mem-layout ..."` / `"... replacing --hicache-io-backend ..."`, and `"--enable-unified-memory: the direct io backend cannot copy ... switching to the page_first layout with the kernel io backend"`. `--hicache-mem-layout page_unified` with an L3 backend but without the `unified` key scheme raises `ValueError`; `page_unified` with a non-`kernel` IO backend also raises.

### FA3 decode backend — builds before v0.5.14 only

Removed in v0.5.14. On older builds, an explicitly set FA3 decode backend with `--hicache-io-backend kernel` rewrote IO to `direct`; with FA3 only implied, the decode backend was swapped instead. Log: `"FlashAttention3 decode backend is not compatible with hierarchical cache. Setting hicache_io_backend to vanilla I/O, ..."`. A current build emits neither.

### Hybrid SWA model handling

**RESOLVED for the three named architectures — re-verified in source 2026-09-15 at tag v0.5.19.**

The routing question is now decided by `is_hybrid_swa_model()` in
`python/sglang/srt/configs/model_config.py`, whose `hybrid_swa_archs` allowlist
**includes all three**: `Llama4ForConditionalGeneration`, `GptOssForCausalLM`
(via `SWA_SINK_ARCHS`, alongside `GraniteSWAForCausalLM` and
`GraniteMoeSWAForCausalLM`) and `Gemma4ForCausalLM` / `Gemma4ForConditionalGeneration`
/ `Gemma4UnifiedForConditionalGeneration`. Also on it: the DeepSeek-V4 family,
MiMo-V2, Step3p5 / Step3p7, Laguna (only when it actually has a sliding window),
Mellum, MuseGlimmer, Inkling and UnlimitedOCR. A model on this list is routed
through `UnifiedRadixCache` with the SWA component, so its sliding-window layers
are cached and evicted as SWA rather than as full attention. PR #27759 made that
the default for hybrid models in v0.5.14, and **v0.5.19 made the unified radix
tree the default for every model, not just hybrid ones**. Do not tell an operator
to pass `--disable-hybrid-swa-memory` or avoid hicache for these three.

**The failure class has not gone away, it has narrowed.** The guard is an
allowlist plus two opt-in escape hatches (`hf_text_config.is_hybrid_swa` and, from
v1.0.0, a `layer_types` list that mixes sliding and full attention). An
architecture that is genuinely SWA but appears in neither returns a plain
`False` — no assertion, no error — and its SWA layers are treated as full
attention exactly as before. That is the shape to check for a new, custom or
vendor-forked architecture, rather than for the three models above.

### Decode-side offload validation

Startup validation (grep the assertion text, not a line number):

- `--enable-hierarchical-cache + --disable-radix-cache` → assertion error
- `--disaggregation-decode-enable-offload-kvcache` without `--hicache-storage-backend` → assertion error
- (some configurations) → `enable_hierarchical_cache = False` is silently set if a parallelism mode is incompatible

## Runtime attach/detach HTTP API

For switching the L3 backend without engine restart. Documented in `docs/advanced_features/hicache_storage_runtime_attach_detach.md`.

```http
GET  /hicache/storage-backend                                  → current config
PUT  /hicache/storage-backend                                  → attach / swap
     Body: { "hicache_storage_backend": "...",
             "hicache_storage_backend_extra_config_json": "...",
             "hicache_storage_prefetch_policy": "...",
             "hicache_write_policy": "..." }
DELETE /hicache/storage-backend                                → detach
```

Constraints:

- Engine must pass `is_fully_idle()` — no running, queued, chunked-prefill, PD-bootstrap, or DLLM-staging requests. Returns HTTP 400 otherwise.
- With `dp_size > 1`, success is AND-aggregated across DP ranks. **Partial-success has no automatic rollback** — drain traffic before switching.
- v1.0.0: without `--admin-api-key` the attach/detach/status routes return 403. Earlier builds leave them open unless it is set.

## Quick verification

After boot, confirm hicache wired up:

```bash
# The startup `server_args=` log line carries the effective values:
#   hicache_ratio=..., hicache_mem_layout=..., hicache_io_backend=..., hicache_storage_backend=...
#   any auto-rewrite: "switching to ..." / "replacing --hicache-..." (WARNING)

# Per-tier hit rates via Prometheus (needs --enable-metrics; metric names use a colon prefix):
curl -s http://localhost:30000/metrics | grep -E '^sglang:(cache_hit_rate|cached_tokens_total|storage_prefetch_hit_tokens_total|prefetched_tokens_total|hicache_host_used_tokens|evicted_tokens_total)'
```

Look for `sglang:cached_tokens_total{cache_source="device|host|storage"}` (L1 / L2 / L3 hits), `sglang:storage_prefetch_hit_tokens_total` (L3 prefetch hits, v0.5.20+), `sglang:hicache_host_used_tokens` / `sglang:hicache_host_total_tokens` (L2 occupancy) and `sglang:cache_hit_rate`.
