# Diagnostics

Verification and observability recipes. Load when debugging why caching isn't working as expected.

## Is LMCache installed in the container?

Direct check:

```bash
docker run --rm --entrypoint bash <image> -c "pip show lmcache"
```

### Without pulling the image (Docker Hub manifest inspection)

Use the bundled helper script — it queries Docker Hub's manifest API and prints CUDA version, entrypoint, and whether LMCache/NIXL/Mooncake were baked in at build time. Pulls only a few kilobytes, never the layers.

```bash
${CLAUDE_SKILL_DIR}/scripts/inspect-vllm-image.sh v0.19.0-cu130
# or for arm64:
${CLAUDE_SKILL_DIR}/scripts/inspect-vllm-image.sh glm51-cu130 arm64
```

Expected output:

```
image:      vllm/vllm-openai:v0.19.0-cu130 (amd64)
CUDA:       13.0.1
entrypoint: ['vllm', 'serve']
LMCache/NIXL/Mooncake: YES (built with INSTALL_KV_CONNECTORS=true)
```

Safe to run against multi-GB images without filling local storage.

## Is LMCache actually caching?

Tail server logs for these patterns:

```
LMCache INFO: Storing KV cache for N out of N tokens for request <id>
LMCache INFO: Retrieved KV cache for N out of N tokens for request <id>
```

The ratio of retrieved:stored is the hit rate. For coding-agent workloads on a well-sized DRAM tier, expect > 0.7 after warmup.

## GDS sanity check

```bash
sudo modprobe nvidia-fs
lsmod | grep nvidia_fs
/usr/local/cuda/gds/tools/gdscheck -p | head -60
```

`gdscheck -p` enumerates every NVMe and prints GDS compatibility plus reasons for any "Unsupported." Also validates IOMMU, ACS, filesystem, and driver state.

## vLLM's own cache metrics

Exposed on the Prometheus endpoint:

```
vllm:cache_config_info{block_size=...,cpu_offload_gb=...,kv_offloading_size=...,kv_offloading_backend=...}
vllm:kv_cache_usage_perc
vllm:prefix_cache_queries_total                # GPU prefix cache (HBM)
vllm:prefix_cache_hits_total
vllm:external_prefix_cache_queries_total       # offload tier (CPU DRAM via OffloadingConnector)
vllm:external_prefix_cache_hits_total
```

### `vllm:kv_offload_*` — the offload tier's own gauges (v0.26.0+)

The native offloading path publishes its own family, so you no longer have to infer tier health from the log line alone. Names present at tag v0.35.0 in `vllm/v1/kv_offload/cpu/common.py`, `tiering/base.py` and `vllm/v1/metrics/loggers.py`; the family has more members than listed (load/store bytes and times, promotion/cascade job counters) — `grep vllm:kv_offload_` on `/metrics` for the full set:

```
vllm:kv_offload_stores_skipped                     # v0.25.x and earlier too
vllm:kv_offload_cpu_cache_usage_perc               # v0.25.x and earlier too
vllm:kv_offload_cpu_allocation_size                # new in v0.26.0 (#45958/#47666)
vllm:kv_offload_cpu_cache_write_usage_perc         # new in v0.26.0 (#47666)
vllm:kv_offload_cpu_cache_read_usage_perc          # new in v0.26.0 (#47666)
vllm:kv_offload_tiering_lookup_sync_delay_seconds  # histogram, new in v0.26.0 (#47679)
vllm:kv_offload_tiering_lookup_async_delay_seconds # histogram, new in v0.26.0 (#47679)
vllm:kv_offload_tiering_chunk_queries / _chunk_hits          # secondary-tier hit rate (present at v0.30.0)
vllm:kv_offload_tiering_deferred_release_chunks / _deferred_release_hold_seconds   # gauge + histogram, new in v0.34.0: primary-tier chunks of failed promotions held until the tier's I/O is done
vllm:kv_offload_tiering_backpressure_stores_dropped / _blocks_dropped  # v0.31.0+ (#50045)
vllm:prompt_tokens_cached_by_source{source=device|host|disk|p2p|external_unspecified}  # v0.32.0+ (#56318)
vllm:kv_offload_cpu_chunk_evictions_total{ever_used}   # new in v0.35.0 (#68178): capacity evictions, split by whether the chunk was ever demanded
vllm:kv_offload_cpu_chunk_lifetime_seconds / _idle_before_evict_seconds / _time_to_first_demand_seconds   # histograms, new in v0.35.0
```

`ever_used="false"` evictions are chunks stored and evicted without a single demand (a load, peer fetch or KVCR pin request). On NIXL P/D, `vllm:nixl_num_declined_expired_reads` (v0.35.0, counted on the decoder) counts reads declined because the prefiller's lease had run out; the producer-side view is `vllm:nixl_num_kv_expired_reqs`.

`cpu_cache_usage_perc` pinned near 1.0 with a rising `stores_skipped` is the DRAM tier being too small — the same condition the bench section calls thrashing. The two `tiering_lookup_*_delay` histograms only appear under `TieringOffloadingSpec` and are the cost of consulting a secondary tier; a fat sync-delay tail means secondary lookups are blocking scheduling. A rising `backpressure_stores_dropped` means a secondary tier is too slow to absorb writes and stores are being shed — size or speed up that tier before reading its hit rate. On v0.32.0+, `prompt_tokens_cached_by_source` splits prefix hits by the tier that served them and sums to `prefix_cache_hits` + `external_prefix_cache_hits` — use it to tell an HBM hit from a DRAM, disk or peer hit. `SimpleCPUOffloadConnector` publishes its own `vllm:simple_kv_offload_*` family (v0.31.0+, #57251).

Monitor `prefix_cache_hits_total / prefix_cache_queries_total` — the GPU-level hit rate. The `external_prefix_cache_*` pair is the **offload-tier** counterpart: queries count tokens looked up in the CPU tier; hits count tokens recovered from there. Note that on `cache_config_info`, `num_cpu_blocks="None"` is normal for the native backend even when CPU offload is allocated and active — the label is populated by older offload paths only. Trust the engine startup log + `external_prefix_cache_queries_total` to confirm allocation.

In vLLM 0.20+ the metric prefix dropped the legacy `gpu_` segment — `vllm:gpu_prefix_cache_hits_total` does NOT exist on a fresh install; it's `vllm:prefix_cache_hits_total`. Older grep regexes targeting `^vllm:gpu_prefix_cache` silently return zero; update them when reading post-v0.20 metrics.

## LMCache's own metrics — separate endpoint

LMCache defines **117 `lmcache:*` metric families** (verified 2026-04-25 on v0.4.4-cu13) — request volume, token volume, eviction counts, latency histograms, hit rates, remote-tier ping health, and chunk-statistics. **None of them appear on vLLM's `/metrics`**: they live in the `EngineCore` subprocess's Prometheus REGISTRY, not the API server's. Stock setup hides them entirely.

LMCache's in-process internal API server exposes its own `/metrics`. Every lmcache that has it (≤ 0.5.7; 0.5.8 removed it) also serves, without authentication, `GET /env` with the whole process environment (GHSA-8rv9-xhqq-8vqg, high) and `POST /conf`, which can switch `run_script_api_enabled` back on (GHSA-4c7h-gxgm-3xqj, critical); below 0.5.6 `POST /run_script` runs caller-supplied Python with no switch at all (CVE-2026-107204, critical). Enable it only on 0.5.6 or 0.5.7, keep `run_script_api_enabled` unset, keep secrets out of the pod environment, and limit the port to the Prometheus scraper with a NetworkPolicy.

```yaml
# in lmcache.yaml
internal_api_server_enabled: True
internal_api_server_port_start: 7000
internal_api_server_host: "0.0.0.0"
```

Worker N exposes `http://<pod>:<port_start + N>/metrics`. With one LMCache worker per pod, that's port 7000.

Add a container port + Service port mirroring 7000 so Prometheus can scrape it. Configure a separate Prometheus job (or a second `prometheus.io/port` annotation) — the vLLM main `/metrics` annotation can't be reused since it points at port 8000.

### Metric families worth scraping

| Family | What it tells you |
|---|---|
| `lmcache:num_{store,retrieve,lookup}_requests_total` | RPS shape per operation type |
| `lmcache:num_{stored,hit,prompt,vllm_hit,lookup,requested}_tokens_total` | Hit-rate calc (`num_hit_tokens / num_lookup_tokens`), throughput |
| `lmcache:num_remote_{read,write}_{requests,bytes}_total` | Cross-instance / remote-backend bandwidth |
| `lmcache:local_cpu_evict_{count,keys_count,failed_count}_total` | DRAM cap pressure, eviction storms |
| `lmcache:forced_unpin_count_total`, `lookup_0_hit_requests_total` | Sizing / hit-rate degradation signals |
| `lmcache:num_slow_retrieval_by_{time,speed}_total`, `get_blocking_failed_count`, `put_failed_count` | SLO regression hooks |
| `lmcache:retrieve_hit_rate`, `lookup_hit_rate`, `request_cache_hit_rate` | Live hit-rate gauges (no need to compute deltas) |
| `lmcache:local_cache_usage`, `remote_cache_usage`, `local_storage_usage` | Tier fill % |
| `lmcache:active_memory_objs_count`, `pinned_memory_objs_count`, `kv_msg_queue_size` | Internal queue/object pressure |
| `lmcache:lmcache_is_healthy` | 0/1 health gauge |
| `lmcache:time_to_{retrieve,store,lookup}` | Per-operation latency histograms |
| `lmcache:retrieve_{process_tokens,broadcast,to_gpu}_time`, `store_{from_gpu,put}_time` | Stage breakdown of retrieve/store path |
| `lmcache:remote_time_to_{get,put,get_sync}`, `remote_backend_batched_get_blocking_time` | Remote-tier latency stages |
| `lmcache:retrieve_speed`, `request_cache_lifespan` | Effective throughput, reuse-window distribution |
| `lmcache:remote_ping_{latency,errors,successes,error_code}` | Connection health to remote URL backends (Mooncake, S3-style stores) |
| `lmcache:periodic_threads_{total,running,active}_count`, `pin_monitor_pinned_objects_count` | Liveness of internal worker threads |
| `lmcache:chunk_statistics_*` | Prefix-reuse analytics; opt in with `enable_chunk_statistics: True` (memory-bloom-filter or file-based strategies) |

Each metric is labelled `model_name`, `served_model_name`, `role`, `worker_id` so multi-instance deployments are queryable.

### vLLM-side metrics that LMCache populates

Visible on the **main vLLM `/metrics`** endpoint (port 8000), populated by LMCacheConnectorV1:

| Metric | Source |
|---|---|
| `vllm:external_prefix_cache_queries_total` | LMCache lookup count (in tokens) |
| `vllm:external_prefix_cache_hits_total` | LMCache hit count (in tokens) |
| `vllm:prompt_tokens_cached_total` | local + external combined |

For most operator dashboards the vLLM-side three are enough; the lmcache-side 117 are for deep diagnosis (eviction storms, latency stage breakdowns, remote-backend ping failures).

## Native offload — confirm it's actually transferring

The native `OffloadingConnector` emits a periodic log line that names the actual GPU↔CPU bytes moved:

```
INFO ... [metrics.py:103] KV Transfer metrics: GPU_to_CPU_total_bytes=1363673088, GPU_to_CPU_total_time=0.20692592173814772
```

Bytes ÷ time = effective transfer bandwidth. Verified on RTX 4060 Ti 16 GB + cu130-nightly = ~6.6 GB/s for the host-pinned path, in line with PCIe Gen4 x8 ceilings on consumer boards. The presence of these lines in pod logs is the simplest "is it really offloading" check — if the line never appears, the connector either wasn't loaded (check `cache_config_info{kv_offloading_backend=...}`) or the workload didn't generate enough KV pressure to trigger eviction to CPU.

A missing line plus `external_prefix_cache_queries_total > 0` and `external_prefix_cache_hits_total = 0` is a different story: the connector IS loaded and IS being consulted, but the workload prefix shape is too varied for the CPU tier to actually score hits. Send the same prefix multiple times (or run a coding-agent-shaped workload) before concluding the tier is broken.

## Verify `--kv-offloading-size` is allocated as expected

The engine startup logs report the actual allocation. Cross-check against `vllm:cache_config_info` — if the value is 1/TP of what was configured, the flag was probably interpreted as per-rank (the SGLang habit). Recheck the configuration.

On v0.33.0+ read the resolved CPU-tier size from the `vllm:kv_offload_config_info` gauge instead of the launch flags: labels `cpu_kv_cache_size_bytes`, `cpu_kv_cache_size_tokens`, `cpu_num_chunks`, `cpu_blocks_per_chunk`, plus `tier` (`0:primary`, `1:fs`, …) under `TieringOffloadingSpec`. The series appears only after the first scheduler step, and each engine reports its own configuration.

## Pre-flight checklist for a new offload deploy

Before recommending a config, confirm in this order:

1. `--disable-hybrid-kv-cache-manager` is **absent** on v0.23.0+ (it is required only on v0.22.x and earlier, where the engine otherwise crashes at `KVConnectorFactory.create_connector` with the "does not support HMA" ValueError). Since #41847 the flag defaults to auto and vLLM disables HMA by itself for non-`SupportsHMA` connectors, logging a warning that names the connector — read that warning, and the previous-container log (`kubectl logs --previous`), on any first-boot crash before changing anything else.
2. `--enable-prefix-caching` is in the args. Without it, prefix reuse is off and offload has nothing to populate.
3. `--max-model-len` is set sensibly (or `auto`). `auto` means vLLM picks the max that fits available KV — useful starting point on small / consumer GPUs. Grep `Auto-fit max_model_len` in startup logs to learn the chosen value.
4. If the model is hybrid-attention (Qwen3.5/Mamba, Gemma-4, DeepSeek-V4), the chosen connector supports HMA. Native offload does (v0.21.0+, #36463 folded into that enablement) and so does LMCache **MP**; the in-process `LMCacheConnectorV1` does not (LMCache #3106, open).
5. `cache_config_info` reports the expected `kv_offloading_backend` and `kv_offloading_size`. If both are missing, the flags didn't take.
