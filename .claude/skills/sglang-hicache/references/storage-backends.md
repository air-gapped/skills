# L3 storage backends

Pick exactly one (omit `--hicache-storage-backend` for L1+L2 only). Backend factory at `python/sglang/srt/mem_cache/storage/backend_factory.py`.

## Selection summary

| Backend | Production-ready | Hybrid-model support (2026-05-29; v0.5.14 #27759 made HiCache default-on for hybrids via UnifiedTree — re-verify per backend) | Layout requirement | Key dep |
|---|---|---|---|---|
| `mooncake` | ✓ best-tested 2026 | Mamba/SSM ✓ (v0.5.11), DSA ✓ (v0.5.11), SWA ✓ (v0.5.12) | `page_first` or `page_first_direct` | RDMA NICs + master daemon |
| `hf3fs` | ✓ on DeepSeek operator clusters | Mamba/SSM + DSA ✓ (v0.5.11, PR #23241) | any | DeepSeek 3FS deployment |
| `nixl` | ✓ for NVIDIA Dynamo / GB200 | depends on NIXL plugin | `page_first` or `page_first_direct` for zero-copy | `nixl-cu12` or `nixl-cu13` |
| `aibrix` | partial (PrisKV not OSS) | not documented | configurable | `aibrix-kvcache` Python lib |
| `eic` | volcengine cloud only | recipes.md § Recipe 12 | `page_first` | proprietary |
| `simm` | scitix RDMA shops | recipes.md § Recipe 11 | `page_first` or `page_first_direct` | scitix cluster manager |
| `dynamic` | user-supplied | recipes.md § Recipe 13 | depends | none |
| `lmcache` | replaces hicache, doesn't extend it | depends on LMCache (still broken on hybrid per LMCache #3106) | n/a | `pip install lmcache` |
| `file` | DEV / CI ONLY | yes (any model) | any | none |
| `fast_file` | v1.0.0+; local NVMe / filesystem tier (`readv`/`writev` straight from page-first host buffers, atomic page writes, background LRU eviction). Unmeasured here — benchmark before relying on it | any | `page_first*` skips the staging copy | none |

Also accepted, no recipe in this skill: `sim`, `mori` (the AMD UMBP store, module `storage/umbp/`), `shm`, `npu_memcache` (Ascend; needs `page_first*` like Mooncake), `tensorcast` (v0.5.21+), `seaweedfs` (v0.5.22+). Before wiring one, read the module that `backend_factory.py` registers for it at the deployed tag.

## `mooncake`

Best-supported L3 backend in 2026. First with hybrid-Mamba support (PR [#21259](https://github.com/sgl-project/sglang/pull/21259), merged ten days before `hf3fs`'s PR #23241; both first ship in v0.5.11).

### Install

```bash
# The lmsysorg/sglang image already bundles the engine (0.3.14 at v1.0.0).
pip install mooncake-transfer-engine          # CUDA 13 hosts: mooncake-transfer-engine-cuda13
# RDMA NIC required (mlx5 / RoCE / IB). GPU↔CPU↔NIC topology matters for perf.
```

### Required env / extra-config

```toml
# /etc/sglang/mooncake.toml — pass via --hicache-storage-backend-extra-config "@..."
# Flat top-level keys. Keys under a [mooncake] table are ignored and startup raises
# "master_server_address is required".
master_server_address = "10.0.0.10:50051"
metadata_server       = "etcd://10.0.0.20:2379"  # default "P2PHANDSHAKE"; or http://host:port/metadata
global_segment_size   = "256gb"                  # node total, split across tp_size × pp_size ranks; 0 = contribute nothing
protocol              = "rdma"                   # default; "tcp" without RDMA
device_name           = ""                       # empty = auto; or the HCA/IB device name(s)
local_buffer_size     = 4294967296               # integer bytes, default 16 MiB

prefetch_threshold              = 1024
prefetch_timeout_base           = 0.05
prefetch_timeout_per_ki_token   = 0.01
tp_lcm_size                     = 8              # if sharing namespace across heterogeneous TP
```

L3 eviction is configured on the Mooncake master (`mooncake_master --eviction_high_watermark_ratio`, default 0.90), not in this file.

Equivalent env-var fallbacks (used when no extra-config provided): `MOONCAKE_TE_META_DATA_SERVER`, `MOONCAKE_GLOBAL_SEGMENT_SIZE`, `MOONCAKE_PROTOCOL`, `MOONCAKE_DEVICE`, `MOONCAKE_MASTER`. A JSON file named by `SGLANG_HICACHE_MOONCAKE_CONFIG_PATH` takes the same flat keys.

### Gotchas

- KV tensors are NOT persistent — process exit drops them. For persistence, use 3FS or NIXL+S3.
- Memory fragmentation can fail allocations before reaching 100% usage. Tune `global_segment_size`.
- SGLang 0.5.6+ TTFT regression vs 0.5.5 with Mooncake L3 — issue [#16797](https://github.com/sgl-project/sglang/issues/16797), inactivity-closed with no fix. A/B against L1+L2 only; `best_effort` prefetch bypasses and isolates the L3 wait.
- Multi-node runtime-attach uses the head node's hostname for all ranks — issue [#23457](https://github.com/sgl-project/sglang/issues/23457), fixed in v0.5.21 (PR #29668). Below that, inject `MOONCAKE_LOCAL_HOSTNAME` per node before launch.
- Layer-first layout is auto-rewritten to `page_first*` (`resolve_storage_layout_compatibility()` in `hicache_hook.py`). Check boot log.
- DeepSeek-V3.2 PD tool-call empty output — issue [#21176](https://github.com/sgl-project/sglang/issues/21176) (v0.5.9). Pin v0.5.10+.

## `hf3fs`

DeepSeek 3FS distributed filesystem. The LMSYS blog's flagship reference (8× H20-3e + DeepSeek-R1 + 65,536-token context). Hybrid Mamba/DSA support shipped in v0.5.11 (PR #23241).

### Install

```bash
# 3FS deployment is operator-managed (helm chart, Mountpoint or usrbio).
# Client lib build for ubuntu24.04 added in PR #15230.
pip install -e "git+https://github.com/sgl-project/sglang.git#subdirectory=sgl-kernel/3fs-client"
mount /mnt/3fs   # via the cluster's mount setup
```

### Recipe

```bash
export SGLANG_HICACHE_HF3FS_CONFIG_PATH=/etc/sglang/hf3fs.json
--hicache-storage-backend hf3fs \
--hicache-mem-layout page_first_direct \
--hicache-io-backend direct
```

The JSON file needs `file_path_prefix`, `file_size`, `numjobs` and `entries`; `metadata_server_url` and `client_timeout` (default 5) are optional. **MLA models (DeepSeek) raise `ValueError` without `metadata_server_url`** — start `python3 -m sglang.srt.mem_cache.storage.hf3fs.mini_3fs_metadata_server` and point every node at it. With no env var set, a single-node default (`/data/hicache.<rank>.bin`, 1 TiB) is used for non-MLA models. extra-config does not carry these keys.

### Gotchas

- Hybrid Mamba/DSA support shipped in v0.5.11 (PR #23241). Pre-v0.5.11 fails with `ValueError: HiRadixCache only supports MHA and MLA yet` on Qwen3-Next / Qwen3.5 / DeepSeek-V3.2 — upgrade to ≥ v0.5.11.
- `/flush_cache` times out under TP=2 — issue [#20499](https://github.com/sgl-project/sglang/issues/20499), closed 2026-05-13 with no linked fix; re-test on your version before relying on `/flush_cache` under TP > 1.

## `nixl`

NVIDIA NIXL transfer library. Wraps POSIX, 3FS, GDS, GDS_MT, S3-OBJ. Auto-priority `3FS > POSIX > GDS_MT > GDS > OBJ`. Best fit for NVIDIA Dynamo / GB200 / KVBM stacks.

### Install

```bash
pip install nixl-cu12        # or nixl-cu13 for CUDA 13
# requires NIXL >= 0.4
```

For NIXL deep-dive (UCX_TLS, GDS, libfabric, plugin authoring, telemetry, agent API), see the dedicated **`nvidia-nixl`** skill.

### Recipe — config file (recommended for prod)

```bash
--hicache-storage-backend nixl \
--hicache-mem-layout page_first_direct \
--hicache-io-backend direct \
--hicache-storage-backend-extra-config '@/etc/sglang/nixl.toml'
```

```toml
# /etc/sglang/nixl.toml — one [plugin.<name>] table per plugin; the first with active = true is used
# Top-level keys: use_direct_io (default true), l3_cleaner_enabled, l3_cleaner_high_watermark / _low_watermark
[plugin.posix]
active    = true
use_uring = "true"
```

Storage directories for FILE plugins (POSIX, 3FS, GDS): `SGLANG_HICACHE_NIXL_BACKEND_STORAGE_DIR`, comma-separated. Object-store plugins take `bucket` (or `AWS_DEFAULT_BUCKET`) in their `[plugin.obj]` table.

### Recipe — quick env-var path

```bash
SGLANG_HICACHE_NIXL_BACKEND_PLUGIN=POSIX \
SGLANG_HICACHE_NIXL_BACKEND_STORAGE_DIR=/var/cache/sglang \
python -m sglang.launch_server ... --hicache-storage-backend nixl
```

### Gotchas

- `page_first` / `page_first_direct` enable zero-copy when the per-page stride is a multiple of 4 KiB; other layouts use page-aligned bounce buffers (automatic, WARNING logged). With `use_direct_io = true` (default) FILE plugins open files with `O_DIRECT`.
- Use `@config.toml` for prod — flags don't fit on one line.

## `aibrix`

ByteDance AIBrix KVCache offloading framework. Cross-engine reuse with vLLM. PrisKV variant not yet open-source.

### Install

```bash
pip install aibrix-kvcache
# AIBrix Infinistore daemon (deployable via aibrix Helm chart).
```

### Recipe

```bash
--hicache-storage-backend aibrix \
--hicache-storage-backend-extra-config '{"AIBRIX_KV_CACHE_OL_INFINISTORE_ENDPOINT":"infinistore-master:50051"}'
```

Configurable via `AIBRIX_KV_CACHE_OL_*` env vars (see `python/sglang/srt/mem_cache/storage/aibrix_kvcache/README.md`).

## `eic`, `simm`, `dynamic`

- **`eic`** — Elastic Instant Cache (Volcengine). Closed-source SDK. Use only on volcengine cloud.
- **`simm`** — Scitix SiMM (RDMA distributed memory pool). Requires cluster-manager +
  data-server services. The address goes in extra-config as `manager_address`, or in a JSON
  file pointed at by `SGLANG_HICACHE_SIMM_CONFIG_PATH`. The backend's bundled README also
  names `SIMM_CLUSTER_MANAGER` and `DEFAULT_SIMM_CONFIG_PATH_ENV`; neither string exists in
  SGLang's source, so setting them does nothing. Added in PR #18016, first release tag
  v0.5.11. Full config: recipes.md § Recipe 11.
- **`dynamic`** — User-supplied class via `backend_name` + `module_path` + `class_name`
  extra-config keys — **all three required**, a missing one raises `ValueError` at startup. Add `interface_v1: 1` to opt into the zero-copy v1 path:
  ```bash
  --hicache-storage-backend-extra-config '{"backend_name":"mykv","module_path":"my_pkg.kv","class_name":"MyKV","interface_v1":1}'
  ```
  Subclass `HiCacheStorage` (`python/sglang/srt/mem_cache/hicache_storage.py`).

## `lmcache` — alternative path, not a backend

`--enable-lmcache` replaces HiCache with LMCache. Different stack:

- Cannot coexist with `--enable-hierarchical-cache`.
- Inherits LMCache's hybrid-attention bug ([LMCache #3106](https://github.com/LMCache/LMCache/issues/3106)) — broken on Gemma-4 / Qwen3.5 / Qwen3.6 / gpt-oss / Llama-4.
- Useful when standardised on LMCache for vLLM/SGLang sharing OR migrating an LMCache deploy to SGLang piecewise.

## `file` — DEV ONLY

Pure Python, one `.bin` per (key, tp_rank) pair. Per-rank suffix `_{model}_{tp_rank}_{tp_size}` (`HiCacheFile` in `hicache_storage.py`).

```bash
SGLANG_HICACHE_FILE_BACKEND_STORAGE_DIR=/tmp/hicache \
python -m sglang.launch_server ... --hicache-storage-backend file
```

**Issue [#21880](https://github.com/sgl-project/sglang/issues/21880) — extremely slow in containers.** Prefetch path dominates wall-time even with all data warm in CPU. Use this for unit tests and reproducing bugs, never production.
