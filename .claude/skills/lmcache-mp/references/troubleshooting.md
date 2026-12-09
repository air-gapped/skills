# LMCache MP — troubleshooting and known bugs

## Symptom → diagnosis matrix

| Symptom | Most likely cause |
|---|---|
| `RuntimeError: LMCacheMPConnector only works without hybrid kv cache manager` at startup | On lmcache 0.5.x: the external lmcache import failed and vLLM fell back to its repo-local connector. Fix the import (`scripts/verify-bundling.sh`), don't add the flag. On lmcache ≤ 0.4.x: the flag genuinely is missing. |
| `ImportError: cannot import name 'ParallelStrategy'` from lmcache adapter | vLLM main paired with bundled lmcache 0.4.3 — upgrade to 0.4.4+ |
| `TypeError: ... got an unexpected keyword argument 'cache_salt'` | Falling through to repo-local fallback adapter (vLLM #40040). Make sure `import lmcache.integration.vllm.vllm_multi_process_adapter` succeeds. |
| `ModuleNotFoundError: No module named 'lmcache.integration.vllm.vllm_v1_adapter'` with `LMCacheConnectorV1` | lmcache 0.5.7+ removed the in-process adapter ([vLLM#69358](https://github.com/vllm-project/vllm/issues/69358), open). Use `LMCacheMPConnector`, or pin lmcache ≤ 0.5.6 for the in-process connector (below the security floor). |
| vLLM v0.34.0+ with `LMCacheMPConnector` sizes the KV cache at `gpu_memory_utilization` 0.92 instead of 1.0 | lmcache < 0.5.8 on the vLLM side reports legacy CUDA IPC, which turns extensible KV cache off. Install lmcache 0.5.9 on both sides. |
| vLLM v0.35.0 logs `External LMCacheMPConnector is not available (cannot import name 'get_kv_cache_spec_kind' …)` | The image's bundled lmcache 0.5.7.post1 predates vLLM's removal of that function (#61452); vLLM runs its in-tree fallback (no hybrid models, cache_salt bug). Install lmcache 0.5.9 in the vLLM image. |
| vLLM v0.35.0 startup fails: `ValueError: enable_extensible_kv_cache: a KV connector (e.g. LMCacheMPConnector with lmcache.mp.use_vmm_api) imports the KV cache through POSIX file descriptors …` | lmcache 0.5.8+ exports the KV cache as file descriptors, and `--no-enable-extensible-kv-cache`, `--kv-cache-memory-bytes`, `--num-gpu-blocks-override` or elastic EP turned the extensible KV cache off. Drop that flag, or set `"lmcache.mp.use_vmm_api": false` to use legacy CUDA IPC (vLLM issue #69662, open, asks for an automatic fallback). |
| `MambaSpec with mamba_cache_mode='none'` at startup on a Mamba/GDN hybrid | vLLM v0.35.0 removed `--mamba-cache-mode`, and lmcache ≤ 0.5.8 reads it as `none`. Install lmcache 0.5.9 and pass `--enable-prefix-caching`. On v0.35.0 `--mamba-cache-mode` itself is an unknown flag: remove it. |
| vLLM waits about 300 s at startup, then reports the LMCache server is not running | Transport mismatch: a lmcache ≤ 0.5.7 client (the v0.34.0/v0.35.0 image's bundled 0.5.7.post1) talking ZMQ to a 0.5.9 server that serves gRPC by default. Upgrade the vLLM-side lmcache, or start the server with `--transport zmq` for now. A 0.5.8 client fails at once with a message naming the transport. |
| LMCache 0.5.9 server segfaults on a retrieve right after the first L2 prefetch completes (`lmcache_driven` transfer mode, the default; hang instead without `--isolated-ipc`) | Open, single report ([LMCache#7189](https://github.com/LMCache/LMCache/issues/7189), `fs` L2 with O_DIRECT, ZMQ, vLLM 0.30). No fix or workaround yet; if it matches, run without the L2 tier or stay on 0.5.8 for non-hybrid models (vLLM ≤ v0.34.0). |
| `LMCache INFO: Registering kv caches!` never logs on vLLM side | vLLM can't reach the LMCache server — wrong host/port, or hostNetwork misconfig, or DaemonSet not on this node. (As of LMCache 0.4.5 / #3208, vLLM reconnects automatically after an LMCache restart — an LMCache pod restart no longer orphans connected vLLM pods.) |
| `CPU_to_GPU_total_bytes=0` consistently in vLLM logs | LMCache is reachable but never serving hits — wrong prefix-cache settings, low hit rate workload, or L1 too small |
| Eviction stutter every few seconds in LMCache logs | L1 sized too small relative to working set — increase `--l1-size-gb`, lower `--eviction-trigger-watermark`, or raise `--eviction-ratio` |
| Cryptic CUDA errors at startup | `/dev/shm` not host-mounted on both pods, or `--ipc host` missing in Docker |
| Hybrid model garbled output / 0% prefix hit rate | On lmcache ≤ 0.4.x: hybrids are unsupported — upgrade to 0.5.x. On 0.5.x: wrong `--chunk-size` for the model's unified block size `N` (0.5.7+ resolves it from `N`), or a multi-object-group retrieve mismatch (on ≤ 0.5.2 and 0.5.8+ separation is on by default, so try `--no-separate-object-groups`; on 0.5.3–0.5.7 it is off by default, so `--separate-object-groups` is the lever). See the hybrid-model section in SKILL.md. |
| Multiple vLLM pods on the same node, only one sees the cache | DaemonSet not on the same node, or `hostNetwork` missing, or vLLM pods using `Pod IP` instead of `status.hostIP` |

## Open bugs and version hazards

### vLLM #40040 — fallback adapter rejects cache_salt

**State**: open. **Affects**: vLLM main with `--kv-transfer-config` selecting `LMCacheMPConnector`.

`lmcache_mp_connector.py` falls back to a **repo-local** adapter (`vllm/distributed/kv_transfer/kv_connector/v1/lmcache_integration/multi_process_adapter.py`) when the external `lmcache.integration.vllm.vllm_multi_process_adapter` import fails. PR #39837 added `cache_salt`/`cache_salts` keyword args at the call sites but the fallback still has the old signature → `TypeError` at load.

**Avoidance**: Make sure the external `lmcache` package import succeeds (run `scripts/verify-bundling.sh` against your image). Don't deploy a pinned vLLM that needs args the bundled lmcache doesn't have.

### LMCache #2845 — hybrid model tracker (resolved in practice by the docs)

**State**: closed by the stale bot, no fix or maintainer answer — the closure is not evidence. **Affects**: nothing on lmcache 0.5.x.

MP mode gained hybrid support in the 0.5 line: `LMCacheMPConnector` declares vLLM's `SupportsHMA`, and upstream publishes per-model recipes for Gemma 3/4, gpt-oss, Qwen3.5/3.6 (GDN), DeepSeek-V4-Flash, GLM 5.1/5.2 and MiniMax-M3 (`docs/source/mp/hybrid_models.rst`). vLLM #38261 (HybridOffloadPlanner) is still open and no longer on the critical path.

**Avoidance**: none needed on 0.5.x — follow the recipe page for the model, and get the unified block size `N` from vLLM's own startup log rather than assuming one. On lmcache ≤ 0.4.x the old restriction stands: use vLLM native offload (`vllm-caching`), which has supported hybrids since vLLM v0.21.0.

### LMCache #2942 — LocalCPUBackend deadlock with `use_hot=False`

**State**: open. Affects: in-process `LMCacheConnectorV1` (not strictly MP), but documented here because operators often switch back and forth.

`LocalCPUBackend.allocate()` deadlocks when `use_hot=False` and the staging buffer fills. Reproduced 2026-04-23 even with `use_hot=True` on Llama-3.2-1B + ShareGPT.

**Avoidance**: Always set `LMCACHE_LOCAL_CPU=True` (default). Skip `LMCACHE_LOCAL_DISK` for now.

### LMCache #2502 — LocalDiskBackend benchmark crashes vLLM

**State**: closed by the stale bot with no fix — treat as open. Affects: in-process V1 with disk tier.

**Avoidance**: Skip the disk tier on production paths. In MP mode, use `nixl_store_dynamic` or `fs` adapter instead.

## Version compatibility matrix

Current stable pair: **vLLM v0.35.0 + LMCache v0.5.9**. Every row below also needs lmcache **0.5.8+** on both server and vLLM side for MP mode (security floor, see SKILL.md); the older entries are compatibility minimums only.

| vLLM version | Required lmcache | Notes |
|---|---|---|
| v0.19.0 | 0.4.0+ | Bundled image ships compatible version |
| v0.19.1 | 0.4.0+ | Image ships 0.4.3, all imports clean |
| v0.20.0 – v0.22.x | **0.4.4+** | `cache_salt` propagation added; verify on the released image |
| v0.23.0 – v0.34.0 | **0.5.x** | 0.4.x still loads, but only 0.5.x declares `SupportsHMA` — required for hybrid-attention models. `-cu129` image tags (v0.31.0/v0.32.0 only; none from v0.33.0) ship 0.4.4: use the default tag. The default v0.34.0 image ships 0.5.7.post1: upgrade to 0.5.8+ |
| v0.34.0 | **0.5.8+** | Extensible KV cache stays on only with 0.5.8+; lmcache 0.5.7+ breaks the in-process `LMCacheConnectorV1` |
| v0.35.0 (current stable) | **0.5.9** | Bundled 0.5.7.post1 connector does not import (in-tree fallback); 0.5.8 imports but rejects Mamba/GDN groups after `--mamba-cache-mode` was removed |
| main / nightly | **0.5.9+** | `ParallelStrategy` import requirement, plus the 0.5.0 renames |

To verify a specific image, use `scripts/verify-bundling.sh <tag>`.

## Prometheus metrics for triage

LMCache server exposes Prometheus on port 9090 (override with `--prometheus-port`). Useful counters:

- `lmcache_l1_cache_hits_total` / `lmcache_l1_cache_misses_total` — overall L1 hit rate
- `lmcache_l2_store_total_bytes` / `lmcache_l2_load_total_bytes` — L2 throughput by adapter
- `lmcache_l1_evictions_total` — eviction frequency
- `lmcache_registered_gpus` — current registered vLLM workers (should match TP × num-pods)

vLLM-side counters (port `--port` /metrics):

- `vllm:external_prefix_cache_hits_total` / `vllm:external_prefix_cache_queries_total` — vLLM's view of LMCache hit rate
- `vllm:cache_config_info` — total bytes vLLM allocated; useful sanity check

If `vllm:external_prefix_cache_hits_total` increments but `lmcache_l1_cache_hits_total` doesn't, you've got a metric-naming or scrape-target mismatch.

## Diagnostics commands

```bash
# Status of the LMCache HTTP server (if using `lmcache server` not `python3 -m`).
# 0.5.6+ binds 127.0.0.1 by default: run these on the node (or in the hostNetwork pod).
# With --api-key-file set, /status and /cache/clear need -H "Authorization: Bearer $(cat <key file>)".
curl http://127.0.0.1:8080/healthcheck
curl http://127.0.0.1:8080/status   # detailed internals

# Force-clear L1 (CPU); 0.4.x used POST /clear-cache
curl -X POST http://127.0.0.1:8080/cache/clear -H 'Content-Type: application/json' -d '{"tier":"l1"}'

# Verify vLLM-side connector registration
docker exec <vllm-pod> python3 -c "
from vllm.distributed.kv_transfer.kv_connector.factory import KVConnectorFactory
print(sorted(KVConnectorFactory._registry.keys()))"

# Verify lmcache and adapter classes import cleanly
docker exec <vllm-pod> python3 -c "
import lmcache; print('lmcache', lmcache.__version__)
from lmcache.integration.vllm.vllm_multi_process_adapter import (
    LMCacheMPSchedulerAdapter, LMCacheMPWorkerAdapter, LoadStoreOp)
print('MP adapter classes OK')"
```

## Logs to grep for

LMCache server side (search the DaemonSet pod's logs):

```
LMCache INFO: LMCache cache server is running...           # successful startup
LMCache INFO: Registered KV cache for GPU ID <pid>         # vLLM successfully registered
LMCache DEBUG: Submitted store task ...                    # L2 activity (with DEBUG level)
LMCache DEBUG: L2 store task N completed ...
LMCache ERROR: ...                                         # any error during cache ops
```

vLLM side:

```
LMCache INFO: Registering kv caches!                       # successful connection
KV Transfer metrics: GPU_to_CPU_total_bytes=N ...          # bidirectional transfer summary
```
