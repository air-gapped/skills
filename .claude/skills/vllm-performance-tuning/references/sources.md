# Sources

Freshened: 2026-12-09 — every row probed against vLLM v0.35.0 (2026-12-08, still the latest release on 2026-12-09; 59 non-GitHub URLs: 58 return 200 to curl, 1 (Azure DeepEP article) 403 to curl, read through a page reader 2026-12-09, `lspci ... | grep AtomicOpsCap` line present; haoailab DistServe page re-read, goodput definition quote unchanged, Last-Modified is a rebuild of a 2024-03-17 post; all 141 cited issues/PRs batched via GraphQL, no state changed since 2026-12-08; issues opened since 2026-12-08 swept) (72 non-GitHub URLs: 71 return 200 to curl, 1 read through a page reader after a 403 to curl; every cited issue/PR state batched via GraphQL, plus a sweep of issues opened since 2026-11-17; `vllm/config/`, `vllm/envs.py`, `vllm/engine/arg_utils.py`, `vllm/platforms/` and `docker/` diffed v0.34.0→v0.35.0; the flag and env names this skill tells operators to type grepped at the tag; fix-in-release checks with `merge-base --is-ancestor` against the tag). Moved: the 2026-12-08 delta table below. Stale since earlier tags: shipped MoE configs cover Blackwell and MI325X; `SharedStorageConnector` / `LMCacheConnector` are not registered connector names; the DeepSeek-V3.2 recipe says TP=2 on Hopper; `NCCL_NET_GDR_C2C` is default-on since NCCL 2.27; Model Runner V2 is the only runner from v0.34.0; the default all2all backend is `auto` from v0.35.0.


All citations backing the skill. Verify any claim via the linked source.

## vLLM source code + benchmarks (read at tag v0.35.0)

Read at tag via `git show v0.35.0:<path>` in a local clone, or `gh api "repos/vllm-project/vllm/contents/<path>?ref=v0.35.0" --header 'Accept: application/vnd.github.raw'`.
This is the probe that answers "does this flag still exist". `requirements/cuda.txt` is the authority on runtime pins —
the release note's Dependencies section mixes runtime and CI pins.

### Flag-surface deltas found 2026-12-08 (v0.34.0 → v0.35.0, read at tag)

v0.35.0 is git tag `v0.35.0` (release published 2026-12-08, commit `4cc0dd4c`; 1709 commits since v0.34.0). The release notes have no known-issues section; the rows below come from the tag, not the notes.

| Item | Status at v0.35.0 | Source |
|---|---|---|
| `--all2all-backend` | default `"auto"`, resolved in `ParallelConfig` post-init to `flashinfer_nvlink_one_sided` (EP, no elastic EP; GB200/GB300/VR200 any DP size, or x86 HGX B200/B300 on one node via `mp`/`uni`/`ray`; BF16/FP16, ModelOpt NVFP4 or 128×128 block FP8; no LoRA or MoE-EP backend) else `allgather_reducescatter`; new values `auto`, `alltoall_batched`, `mooncake_ep`, `passthrough`; `naive` / `pplx` still warn and fall back | [PR #54268](https://github.com/vllm-project/vllm/pull/54268); `_prefers_one_sided_all2all`, `_resolve_all2all_backend` in `vllm/config/parallel.py` |
| `--enable-dbo` | CUDA assert still lists `deepep_low_latency`, `deepep_high_throughput`, `nixl_ep`, plus new `mooncake_ep`; the assert is skipped when `dbo_schedule == "all-reduce-overlap"`; new `--dbo-schedule` (`dispatch-combine-overlap` default with EP, `all-reduce-overlap` default for TP>1 on one DP rank without EP, forced `all-reduce-overlap` elsewhere raises); thresholds 32 / 512 unchanged | [PR #63483](https://github.com/vllm-project/vllm/pull/63483); `vllm/config/vllm.py` (ubatching block), `vllm/config/parallel.py` |
| `--async-scheduling-depth` | **new**, default 2, minimum 2, ignored without async scheduling; auto-resolution of `--async-scheduling` unchanged | [PR #64145](https://github.com/vllm-project/vllm/pull/64145); `vllm/config/scheduler.py` |
| `--pp-microbatch-min-tokens`, `--max-async-kv-loads-per-step` | **new** (4096; unset); PP prefill chunks sized at backlog / `pp_size` | `vllm/config/scheduler.py` (PR numbers not read) |
| `VLLM_PP_TRANSPORT` | **new**, `auto` / `nccl` / `copy_engine`; `auto` uses copy engines when every rank can (one NVLink domain with IMEX on CUDA), NCCL otherwise and on ROCm; `copy_engine` fails startup where unsupported | [PR #65896](https://github.com/vllm-project/vllm/pull/65896), [PR #66677](https://github.com/vllm-project/vllm/pull/66677); `vllm/envs.py` |
| AOT compile gates | the torch ≥ 2.10 (AOT) and ≥ 2.12 (mega-artifact) version gates are gone; defaults still follow the compile-cache flag | `vllm/envs.py`, `vllm/config/compilation.py` |
| `CompilationConfig.cudagraph_copy_inputs` | deprecated no-op, removal v0.37.0 | [PR #69675](https://github.com/vllm-project/vllm/pull/69675) |
| CUDA graph capture defaults | refactored into `Platform.get_cudagraph_capture_defaults`; values unchanged: SM100 8192 prefill tokens, `max_num_seqs` decode requests, 8192 decode tokens; shared grid cap 1024 (SM100) / 512 | `vllm/platforms/cuda.py`, `vllm/config/compilation.py` |
| Docker images | Python 3.12 → **3.14**; CUDA 13.0.3 → **13.2.1**; NCCL 2.31.2; DeepEP pin `a56d6156fe` unchanged; no `infiniband-diags`; short aliases `vllm/vllm`, `vllm/vllm-rocm`, `vllm/vllm-xpu`; `-efa` tag; ROCm images `rocm101` | [PR #68457](https://github.com/vllm-project/vllm/pull/68457), [PR #55387](https://github.com/vllm-project/vllm/pull/55387); `docker/Dockerfile`, `docker/versions.json`; Docker Hub tag listing 2026-12-08 |
| runtime pins | torch 2.14.0 unchanged; torchvision 0.29.0 → 0.29.2; flashinfer-python 0.7.3 → 0.7.6.post1; transformers <5.23.0 → <5.26.0; compressed-tensors 0.17.0 → 0.20.1; xgrammar 0.2.9; lm-format-enforcer removed | `requirements/cuda.txt@v0.35.0`, `requirements/common.txt`; release notes (dependencies section) |
| removed | `--mamba-cache-mode`, `--disable-cascade-attn`, `--log-config-file`, `VLLM_ENABLE_PREGRAD_PASSES`, `VLLM_XPU_FORCE_N_CONTIG_WEIGHT`; Mamba1 / Jamba, DBRX, TeleChat2/3, TeleFLM, OpenPangu-VL, JinaEmbeddingsV5Model; lm-format-enforcer backend; `jamba` tool parser (61 tool parsers, 44 reasoning parsers, none added or removed) | [PR #63830](https://github.com/vllm-project/vllm/pull/63830), [PR #68789](https://github.com/vllm-project/vllm/pull/68789), [PR #68177](https://github.com/vllm-project/vllm/pull/68177), [PR #70133](https://github.com/vllm-project/vllm/pull/70133), [PR #69564](https://github.com/vllm-project/vllm/pull/69564); registry diff of `vllm/tool_parsers` and `vllm/reasoning` |
| LoRA | embedding and `lm_head` LoRA opt-in via `--lora-enable-vocab-modules` | [PR #69354](https://github.com/vllm-project/vllm/pull/69354) |
| speculative decoding | lookahead block hashes are the only EAGLE/MTP prefix-cache mode; KV connectors without lookahead-hash support log a warning; new method `dfly` | [PR #66234](https://github.com/vllm-project/vllm/pull/66234); `vllm/config/speculative.py`, `kv_connector/factory.py` |
| KV connector registry | adds `HF3FSKVConnector`, `SimpleCPUOffloadConnector`, `FlexKVConnectorV1`, `DecodeBenchConnector`, `MooncakeStoreConnector` (module moved to `mooncake_store`); NIXL `check_nixl_version("1.5.0")` unchanged | `vllm/distributed/kv_transfer/kv_connector/factory.py`, `v1/nixl/base_worker.py` |
| shipped fused-MoE tuned configs | 32 → 34 distinct `device_name` values (new `NVIDIA_L4`, `Intel(R)_Arc(TM)_Pro_B60_Graphics`); `NVIDIA_H200` 54 → 55 files; none for GB300, GH200, Jetson Thor | `git ls-tree v0.35.0 vllm/model_executor/layers/fused_moe/configs/` |
| `benchmark_moe.py` | ROCm Ray `HIP_VISIBLE_DEVICES` rename removed; other flags unchanged | [PR #65935](https://github.com/vllm-project/vllm/pull/65935), commit `491e221fb2`, ancestor of the tag |
| `sparse_mla_shard_q` | still default `True` with a 1024-token floor; new `sparse_mla_shard_q_mode` (`default` / `fuse_sp`), FlashAttention sparse MLA added to the covered backends, ROCm HY4 opt-in | `vllm/config/attention.py` |
| `EPLBConfig` | `communicator` accepts a free string and auto-selects (`torch_xccl` on XPU, `nixl` on CUDA, else `torch_gloo`); `num_redundant_experts` minimum now from `get_min_num_redundant_experts`; `draft_num_redundant_experts` new | `vllm/config/parallel.py` |
| unchanged | `VLLM_MARLIN_INPUT_DTYPE` removal; `VLLM_ALLREDUCE_USE_FLASHINFER` / `VLLM_DEEPEP_V2_ALLOW_HYBRID_MODE` defaults; `get_batch_defaults` tiers; `-O0`–`-O3` tables; extensible KV cache on by default | `vllm/envs.py`, `vllm/engine/arg_utils.py`, `vllm/config/vllm.py` (no diff in the cited blocks) |

### Flag-surface deltas found 2026-11-24 (v0.33.0 → v0.34.0, read at tag)

v0.34.0 is git tag `v0.34.0` (release published 2026-11-16).

| Item | Status at v0.34.0 | Source |
|---|---|---|
| Model Runner V1 | **removed**; `VLLM_USE_V2_MODEL_RUNNER` and `VllmConfig.use_v2_model_runner` gone; any value but `1` fails startup (`1` warns, redundant) | [PR #63373](https://github.com/vllm-project/vllm/pull/63373), commit `aac1b2a4f3` in the tag; `validate_environ` in `vllm/platforms/interface.py` |
| extensible KV cache | `enable_extensible_kv_cache` (`--enable-extensible-kv-cache`) on by default on CUDA and ROCm; `gpu_memory_utilization` is `None` and resolves to 1.0 with it, 0.92 without; off for `kv_cache_memory_bytes`, `num_gpu_blocks_override`, elastic EP, legacy-IPC connectors, custom mem pool, ROCm RDMA-registering connectors, NIXL without an IMEX channel; explicit request where unsupported raises | [PR #56492](https://github.com/vllm-project/vllm/pull/56492), [PR #66704](https://github.com/vllm-project/vllm/pull/66704) (startup warning for 0.8 < value < 1.0), [PR #67071](https://github.com/vllm-project/vllm/pull/67071) (when to set it); `vllm/config/cache.py`, `VllmConfig._resolve_extensible_kv_cache` |
| default `--block-size` | 16 → **64** (`CacheConfig.DEFAULT_BLOCK_SIZE`); platform-preferred size and explicit value still win | [PR #63231](https://github.com/vllm-project/vllm/pull/63231); `vllm/config/cache.py`, `vllm/platforms/interface.py` |
| async scheduling auto-resolution | disabled only for pooling models, an executor without support, ROCm DeepEP-HT + DBO (forced-on is a hard error for the last two); the MRV1-only blockers are gone | `vllm/config/vllm.py` (async block); [PR #62521](https://github.com/vllm-project/vllm/pull/62521) context |
| CUDA graph capture sizes | `prefill_cudagraph_capture_token_sizes`, `max_prefill_cudagraph_capture_tokens`, `decode_cudagraph_capture_request_sizes`, `max_decode_cudagraph_capture_requests`, `max_decode_cudagraph_capture_tokens` **new**; `cudagraph_capture_sizes` / `max_cudagraph_capture_size` deprecated (still CLI flags `--cudagraph-capture-sizes`, `--max-cudagraph-capture-size`); SM100 defaults 8192 prefill tokens, `max_num_seqs` decode requests, 8192 decode tokens; shared formula and 1024/512 ceiling unchanged | [PR #63406](https://github.com/vllm-project/vllm/pull/63406); `vllm/config/compilation.py`, `VllmConfig._set_cudagraph_sizes` / `_split_cudagraph_capture_sizes` |
| batching defaults | three tiers, `is_gb10` gate and TPU/CPU branches **unchanged** | `get_batch_defaults` in `vllm/engine/arg_utils.py` |
| optimization levels | `-O0`–`-O3` pass/cudagraph tables **unchanged** (`FULL_AND_PIECEWISE` at O2/O3, O3 = O2); `--enforce-eager` still sets `enable_jit_warmup=False` unless fault tolerance is on; `--performance-mode` unchanged | `OPTIMIZATION_LEVEL_0*` in `vllm/config/vllm.py` |
| `--cache-aware-admission-window`, `--cache-aware-admission-threshold`, `--max-num-inflight-kv-loads` | **new** (0, 0.5, unset) | [PR #54625](https://github.com/vllm-project/vllm/pull/54625), [PR #65319](https://github.com/vllm-project/vllm/pull/65319); `vllm/config/scheduler.py` |
| `EPLBConfig.num_redundant_experts` | default `0` → `None` (minimum valid value computed from experts and EP size); `communicator` gains `symm_mem` | [PR #30614](https://github.com/vllm-project/vllm/pull/30614), [PR #62009](https://github.com/vllm-project/vllm/pull/62009); `vllm/config/parallel.py` |
| `--all2all-backend mori` | **new**; `mori_high_throughput` / `mori_low_latency` deprecated aliases; `VLLM_MORI_EP_V2`, `VLLM_MORI_DISPATCH_INTER_KERNEL_SWITCH_THRESHOLD` new; `naive` / `pplx` still parse and fall back to `allgather_reducescatter` | [PR #61361](https://github.com/vllm-project/vllm/pull/61361); `vllm/config/parallel.py`, `vllm/envs.py` |
| `sparse_mla_shard_q` | **new**, default `True`, `sparse_mla_shard_q_min_tokens` 1024; `indexer_tp_shard_min_rows` deprecated no-op | [PR #63956](https://github.com/vllm-project/vllm/pull/63956), merged in the tag; `vllm/config/attention.py` |
| `VLLM_MARLIN_INPUT_DTYPE` | **removed**, listed in `removed_environment_variables` (setting it raises) | [PR #65542](https://github.com/vllm-project/vllm/pull/65542); `vllm/envs.py` |
| `VLLM_ALLREDUCE_USE_FLASHINFER`, `VLLM_ALLREDUCE_USE_FLASHINFER_PCIE_IPC`, `VLLM_DEEPEP_V2_ALLOW_HYBRID_MODE` | defaults `1`, `0`, `1` **unchanged** | `vllm/envs.py` |
| NIXL connectors | `check_nixl_version("1.5.0")` unchanged; `NixlConnector` + `kv_connector_extra_config.transfer_mode` `pull` (default) / `push` picks `NixlPullConnector` / `NixlPushConnector`; push still rejects `--decode-context-parallel-size > 1`; registry gains `UMBPStoreConnector` | `vllm/distributed/kv_transfer/kv_connector/factory.py`, `v1/nixl/base_worker.py`, `v1/nixl/connector.py` |
| runtime pins | torch 2.14.0, torchvision 0.29.0 unchanged; flashinfer-python 0.7.3; DeepEP image pin `a56d6156fe` (was `d4f41e4e93`) | `requirements/cuda.txt@v0.34.0`; `docker/Dockerfile` `DEEPEP_COMMIT_HASH` |
| shipped fused-MoE tuned configs | still 32 distinct `device_name` values; `NVIDIA_H200` 52 → 54 files; none for GB300, GH200, Jetson Thor | `git ls-tree v0.34.0 vllm/model_executor/layers/fused_moe/configs/`; `get_moe_configs` in `fused_moe.py` (optional `_down.json` lookup new) |
| DeepGEMM | `tools/install_deepgemm.sh` still absent; `cmake/external_projects/deepgemm.cmake` clones `vllm-project/DeepGEMM` | `git cat-file -e v0.34.0:tools/install_deepgemm.sh` fails |
| sparse MLA backend priority on SM10x | `_get_backend_priorities` in `vllm/platforms/cuda.py` **unchanged** since v0.33.0 | `git diff v0.33.0 v0.34.0 -- vllm/platforms/cuda.py` |
| `supports_dcp` | `AttentionImplBase.supports_dcp = False` unchanged | `vllm/v1/attention/backend.py` |
| `benchmark_moe.py`, `auto_tune.sh` | flags unchanged; `auto_tune.sh` drops `--gpu-memory-utilization` on GPU unless `GPU_MEMORY_UTILIZATION` is set | `git diff v0.33.0 v0.34.0 -- benchmarks/` |

### Flag-surface deltas found 2026-11-09 (v0.32.0 → v0.33.0, read at tag)

v0.33.0 is PyPI `vllm==0.33.0` (uploaded 2026-11-02) and git tag `v0.33.0`; the GitHub Release named "v0.33.0" is attached to tag `v0.33.0rc3`, the same commit `4ba787ec99` ([#65662](https://github.com/vllm-project/vllm/issues/65662)).

| Item | Status at v0.33.0 | Source |
|---|---|---|
| `VLLM_USE_RAY_COMPILED_DAG_CHANNEL_TYPE`, `VLLM_USE_RAY_COMPILED_DAG_OVERLAP_COMM`, `VLLM_USE_RAY_WRAPPED_PP_COMM`, `VLLM_USE_RAY_V2_EXECUTOR_BACKEND` | **removed** with the legacy Ray compiled-graph executor | [PR #61712](https://github.com/vllm-project/vllm/pull/61712), merged 2026-10-15; [PR #62228](https://github.com/vllm-project/vllm/pull/62228), merged 2026-10-19; `vllm/envs.py` v0.32.0 vs v0.33.0 |
| `VLLM_ROCM_USE_AITER_FP8BMM`, `VLLM_ROCM_USE_AITER_FP4BMM` | default `True` → **`False`** | [PR #53123](https://github.com/vllm-project/vllm/pull/53123), merged 2026-10-14, first tag v0.33.0; PR body cites 0% → 58.5% MTP acceptance on `amd/GLM-5.2-MXFP4` with the re-quantization skipped; `vllm/envs.py` |
| async scheduling auto-resolution | spec-method and `disable_padded_drafter_batch` fallbacks now apply only when `use_v2_model_runner` is false (`v1_async_sched_incompat`); pooling, executor, ROCm DeepEP-HT+DBO, MRV1+PP>1 unchanged | [PR #62521](https://github.com/vllm-project/vllm/pull/62521), merged 2026-10-20; `vllm/config/vllm.py` L1651-1719 of 3661 at v0.33.0 |
| batching defaults | three tiers unchanged; the ≥70 GiB branch gains `and not is_gb10` (device capability 12.1) | [PR #57378](https://github.com/vllm-project/vllm/pull/57378), merged 2026-10-14 — its body records GB10 at 121.7 GiB resolving to 2048/256 before the change because `nvmlDeviceGetMemoryInfo` raises; `vllm/engine/arg_utils.py` L2958-3006 of 3279 at v0.33.0 |
| runtime pins | torch 2.14.0, torchvision 0.29.0, flashinfer-python 0.7.2.post1; AOT gates unchanged (torch ≥ 2.10 with the compile cache on; mega-artifact ≥ 2.12) | [PR #52183](https://github.com/vllm-project/vllm/pull/52183), merged 2026-10-14; `requirements/cuda.txt@v0.33.0`; `vllm/envs.py` L379-398. CUDA 12.9 artifacts dropped: [PR #62575](https://github.com/vllm-project/vllm/pull/62575), merged 2026-10-20, and the v0.33.0 release notes |
| registered `kv_connector` names | `ExampleConnector`, `LMCacheConnectorV1`, `LMCacheMPConnector`, `NixlConnector` (alias of `NixlPullConnector`), `NixlPushConnector`, `MooncakeConnector`, `MoRIIOConnector`, `MultiConnector` — `SharedStorageConnector` and `LMCacheConnector` are not registered (already absent at v0.19.0) | `vllm/distributed/kv_transfer/kv_connector/factory.py` and `v1/nixl/connector.py` L350-432 of 440 at v0.33.0; push connector: [PR #35264](https://github.com/vllm-project/vllm/pull/35264), first tag v0.24.0 |
| NIXL minimum version | `check_nixl_version("1.5.0")` in the connector worker; descriptors prepared as NIXL 1.5 strided lists | [PR #61032](https://github.com/vllm-project/vllm/pull/61032), merged 2026-10-14; `vllm/distributed/kv_transfer/kv_connector/v1/nixl/base_worker.py` L613 at v0.33.0 |
| `tools/install_deepgemm.sh` | **removed**; `cmake/external_projects/deepgemm.cmake` still clones `vllm-project/DeepGEMM` and vendors it into `vllm/third_party/deep_gemm`. Recipe YAMLs and one error message in the tree still name the script | [PR #61265](https://github.com/vllm-project/vllm/pull/61265), merged 2026-10-16; `git cat-file -e v0.33.0:tools/install_deepgemm.sh` fails |
| DeepEP v2 decode metadata chain | `_globalize_recv_topk_idx` + `moe_align_block_size` + `count_and_sort_expert_tokens` fused into one launch for CUDA Humming INDEXED experts | [PR #53911](https://github.com/vllm-project/vllm/pull/53911), merged 2026-10-13, first tag v0.33.0; speedup table in the PR body (H200, EP32) |
| sparse MLA backend priority on SM10x | BF16 KV cache, `num_heads <= 16`: `FLASH_ATTN_MLA_SPARSE_FA4` → `FLASHINFER_MLA_SPARSE` → `FLASHMLA_SPARSE` (v0.32.0: FlashInfer → FlashMLA); above 16 heads FlashMLA first; quantized KV cache FlashInfer first | [PR #55866](https://github.com/vllm-project/vllm/pull/55866), merged 2026-10-13, first tag v0.33.0; `_get_backend_priorities` in `vllm/platforms/cuda.py` L96-133 of 1054 at v0.33.0, L95-119 at v0.32.0 |
| shipped fused-MoE tuned configs | 32 distinct `device_name` values at v0.32.0 and v0.33.0 — 35 files for `NVIDIA_B200`, 11 `NVIDIA_GB200`, 3 `NVIDIA_B300_SXM6_AC`, 19 `AMD_Instinct_MI325X`, 6 RTX PRO 6000 Blackwell, 2 `NVIDIA_GB10`; none for GB300, GH200, Jetson Thor. The skill had said only H100/H200/A100/MI300X were covered | `git ls-tree v0.33.0 vllm/model_executor/layers/fused_moe/configs/`; `get_config_file_name` / `get_moe_configs` in `fused_moe.py` L1095-1170 of 1868 (warning text, H200 name normalisation) |

### Flag-surface deltas found 2026-10-18 (v0.30.0 → v0.32.0, read at tag)

| Item | Status at v0.32.0 | Source |
|---|---|---|
| `PassConfig.enable_sp` / `fuse_gemm_comms` / `sp_min_token_num` | **removed** — `PassConfig` is `extra="forbid"`, so setting them fails validation. At v0.30.0 O2/O3 set both to `IS_DENSE` | [PR #60517](https://github.com/vllm-project/vllm/pull/60517), merged 2026-10-08; `vllm/config/compilation.py`, `vllm/config/vllm.py` OPTIMIZATION_LEVEL_02/03 |
| `VLLM_ENGINE_ITERATION_TIMEOUT_S` | **removed** (dead env) | [PR #59781](https://github.com/vllm-project/vllm/pull/59781), merged 2026-10-02; first tag v0.32.0 |
| `VLLM_DEEPEP_V2_ALLOW_HYBRID_MODE` | default `0` → **`1`** | [PR #57991](https://github.com/vllm-project/vllm/pull/57991), merged 2026-09-29; `vllm/envs.py` at v0.30.0 vs v0.32.0. `0` is DeepEP direct mode, not NVLink-only: `deepseek-ai/DeepEP` at `d4f41e4e93` `csrc/kernels/backend/nccl.cu` L56-60 puts every rank in one scale-up domain, and `deep_ep/buffers/elastic.py` L650-659 still counts RDMA traffic to off-node ranks; hybrid (L637-648) adds the NVLink forward step |
| `--max-num-active-seqs` | **new**, `None`, must be ≤ `max_num_seqs` | [PR #56758](https://github.com/vllm-project/vllm/pull/56758), merged 2026-09-17; `vllm/config/scheduler.py` |
| `--long-prefill-token-threshold` | cap skipped for a lone request; `--long-prefill-token-threshold-adaptive` **new, default `False`** — the release note's "now adapts" is opt-in in code | [PR #57951](https://github.com/vllm-project/vllm/pull/57951), [PR #58459](https://github.com/vllm-project/vllm/pull/58459); `vllm/config/scheduler.py` |
| `--enforce-eager` | also sets `kernel_config.enable_jit_warmup=False` unless fault tolerance is on; `-O0` does not | [PR #58197](https://github.com/vllm-project/vllm/pull/58197), [PR #58593](https://github.com/vllm-project/vllm/pull/58593); `vllm/config/vllm.py` |
| async scheduling auto-resolution | off for pooling, unsupported spec methods, `disable_padded_drafter_batch`, unsupported executor, ROCm DeepEP-HT+DBO, MRV1+PP>1; MRV1+PP>1+async+structured output rejected | [PR #56250](https://github.com/vllm-project/vllm/pull/56250), merged 2026-09-22; `vllm/config/vllm.py` |
| `--all2all-backend moonep` | **new** | [PR #52101](https://github.com/vllm-project/vllm/pull/52101), merged 2026-09-18; `vllm/config/parallel.py` `All2AllBackend` |
| `pplx`, `naive` all2all | **removed long ago** — parse, warn, fall back to `allgather_reducescatter` | `eb19955c37` (#33724, first tag v0.17.0) and `91be5f9be3` (#36294, first tag v0.19.0); `vllm/config/parallel.py` `__post_init__` |
| `EPLBConfig.enable_migration_batching` | **new**, `False`, async EPLB only | [PR #52641](https://github.com/vllm-project/vllm/pull/52641), merged 2026-10-03 |
| default `max_cudagraph_capture_size` | `min(max_num_seqs*(1+spec)*2, 1024 if SM100 else 512)` — skill had `min(max_num_seqs*2, 512)` | [PR #49390](https://github.com/vllm-project/vllm/pull/49390) (first tag v0.28.0), [PR #50488](https://github.com/vllm-project/vllm/pull/50488); `vllm/config/vllm.py` |
| `max_num_seqs` not a multiple of 8 throughput cliff | **fixed** | [PR #57355](https://github.com/vllm-project/vllm/pull/57355), merged 2026-09-17 (v0.31.0) |
| batching defaults (three tiers + TPU), `FULL_AND_PIECEWISE` at O2/O3, `-O3 == -O2`, `allgather_reducescatter` default, EPLB defaults, `--watermark`, `--scheduler-reserve-full-isl`, `--performance-mode`, `stream_interval`, AOT/mega-artifact gates, `VLLM_USE_BREAKABLE_CUDAGRAPH` PIECEWISE scoping, DeepEP v2 DBO-only sync combine, DeepGEMM `vllm-project/DeepGEMM` source, `supports_dcp=False`, `benchmark_moe.py` flags | **unchanged** | read at v0.32.0 |
| runtime pins | torch 2.13.0, torchvision 0.28.0 unchanged; flashinfer-python 0.7.0.post1 (flashinfer-cubin pin dropped) | `requirements/cuda.txt@v0.32.0` |
| `nixlRole`, `vllm bench serve --disagg-split` | **never vLLM surface** — `kv_role` ∈ `kv_producer`/`kv_consumer`/`kv_both`; `nixl_role` is an LMCache YAML key; no `disagg-split` anywhere in the tree | tree-wide grep at v0.32.0; `vllm/config/kv_transfer.py` |

### Flag-surface deltas found 2026-08-11

| Flag the skill named | Status at v0.27.0 | Source |
|---|---|---|
| `--max-num-partial-prefills`, `--max-long-partial-prefills` | **removed** | [PR #49244](https://github.com/vllm-project/vllm/pull/49244), merged 2026-07-21. Body: V0 fields "explicitly rejected by the V1 enablement oracle… can only ever raise `UnsupportedFeatureError`" |
| `--preemption-mode`, `--scheduler-delay-factor` | **removed** | [PR #25334](https://github.com/vllm-project/vllm/pull/25334), merged 2025-09-21 |
| `--swap-space` | **removed** | [PR #36216](https://github.com/vllm-project/vllm/pull/36216), merged 2026-03-07 — V1 hardcodes `num_cpu_blocks = 0`, so it never allocated anything |
| `--num-scheduler-steps` | **removed** | absent from `arg_utils.py` at v0.25.1 and v0.27.0 |
| `--cuda-graph-sizes` | **renamed** → `--cudagraph-capture-sizes` / `--max-cudagraph-capture-size` | absent from `compilation.py` + `arg_utils.py` at both tags; repo-wide code search for the old symbol returns nothing |
| `--watermark`, `--scheduler-reserve-full-isl`, `--prefill-schedule-interval`, `--max-num-scheduled-tokens`, `--performance-mode` | **new since the skill was written** | `vllm/config/scheduler.py` + `vllm/config/vllm.py` at v0.27.0 |
| `-O0`–`-O3`, `FULL_AND_PIECEWISE` default, `min(max_num_seqs*2, 512)` graph cap, `--enable-expert-parallel` / `--enable-eplb` / `--enable-dbo` | **fresh, unchanged** | re-read at v0.27.0; `-O` still aliases `--optimization-level`, `-O2` still default, `-O3` still equals `-O2` |
| `max_num_batched_tokens` / `max_num_seqs` defaults | **device-gated, not constant** | `arg_utils.py@v0.27.0` L2544-2563: ≥70 GiB non-A100 → 8192/1024 for `OPENAI_API_SERVER`; else 2048/256 |
| runtime dependency pins | torch 2.13.0, torchvision 0.28.0, flashinfer 0.6.16.post3 | `requirements/cuda.txt@v0.27.0`. **No direct `triton` pin** — 3.7.1 arrives transitively via torch |


- `benchmarks/kernels/benchmark_moe.py` — [GitHub](https://github.com/vllm-project/vllm/blob/main/benchmarks/kernels/benchmark_moe.py)
- `vllm/model_executor/layers/fused_moe/configs/` — shipped MoE configs
- `vllm/model_executor/layers/fused_moe/prepare_finalize/deepep_ht.py` + `deepep_ll.py` — DeepEP paths
- `vllm/config/compilation.py` — CUDAGraphMode enum
- `vllm/config/scheduler.py` — scheduler knobs
- `vllm/config/parallel.py` — TP/PP/EP/DP config
- `vllm/engine/arg_utils.py` — CLI flag surface
- `vllm/envs.py` — env var catalog
- `benchmarks/auto_tune/auto_tune.sh` — `max_num_seqs × max_num_batched_tokens` sweep

## Community tuned-config repos

- [MissionSquad/vllm-moe-configs](https://github.com/MissionSquad/vllm-moe-configs) — crowd-sourced tuned MoE JSONs
- [Jetson AGX Thor perf thread](https://forums.developer.nvidia.com/t/jetson-agx-thor-vllm-26-02-moe-performance-significantly-below-reference-missing-fused-moe-config/364663)

## Official vLLM docs

- [Optimization & Tuning](https://docs.vllm.ai/en/stable/configuration/optimization/)
- [CUDA graphs design](https://docs.vllm.ai/en/stable/design/cuda_graphs/)
- [torch.compile design](https://docs.vllm.ai/en/latest/design/torch_compile/)
- [CompilationConfig API](https://docs.vllm.ai/en/latest/api/vllm/config/compilation/)
- [V1 User Guide](https://docs.vllm.ai/en/latest/usage/v1_guide/)
- [Expert Parallel Deployment](https://docs.vllm.ai/en/latest/serving/expert_parallel_deployment/)
- [Parallelism scaling](https://docs.vllm.ai/en/stable/serving/parallelism_scaling/)
- [Disaggregated prefill](https://docs.vllm.ai/en/latest/features/disagg_prefill/)
- [NixlConnector usage](https://docs.vllm.ai/en/stable/features/nixl_connector_usage/)
- [Perf benchmarking dashboard](https://docs.vllm.ai/en/latest/benchmarking/dashboard/)

## vLLM recipes (per-model deployment guides)

- [DeepSeek-V3.2](https://docs.vllm.ai/projects/recipes/en/latest/DeepSeek/DeepSeek-V3_2.html) — "Prefer TP=1~2 + DP/EP … Hopper: TP=2, Blackwell: TP=1"; same text in `vllm-project/vllm` `recipes/models/deepseek-ai/DeepSeek-V3.2.yaml` at v0.33.0 (the recipes moved into the main repo in v0.33.0)
- [Qwen3-Coder-480B-A35B](https://docs.vllm.ai/projects/recipes/en/latest/Qwen/Qwen3-Coder-480B-A35B.html)
- [Kimi-K2](https://docs.vllm.ai/projects/recipes/en/latest/moonshotai/Kimi-K2.html)
- [GLM-4.X](https://docs.vllm.ai/projects/recipes/en/latest/GLM/GLM.html)

## vLLM blog (headline perf posts)

- [V1 Alpha — 2025-01-27](https://blog.vllm.ai/2025/01/27/v1-alpha-release.html) — 1.7× vs V0
- [Anatomy of vLLM — 2025-09-05](https://vllm.ai/blog/anatomy-of-vllm) — V1 internals
- [Llama-4 serving — 2025-04-05](https://blog.vllm.ai/2025/04/05/llama4.html) — Scout / Maverick recipes
- [torch.compile — 2025](https://vllm.ai/blog/torch-compile) — `-O` levels, fusions
- [DeepSeek-V3.2 — 2025](https://vllm.ai/blog/deepseek-v3-2) — FlashMLA-Sparse recipe
- [Blackwell InferenceMAX — 2025-10-09](https://vllm.ai/blog/blackwell-inferencemax) — Blackwell wins, `--async-scheduling`
- [Wide-EP H200 — 2025-12-17](https://vllm.ai/blog/large-scale-serving) — 2.2k tok/s/GPU DeepSeek-R1
- [Wide-EP GB200 Part I — 2026-02-03](https://vllm.ai/blog/dsr1-gb200-part1) — 26.2K / 10.1K TPGS
- [Speculators v0.3.0 — 2025-12-13](https://blog.vllm.ai/2025/12/13/speculators-v030.html)
- [MORI-IO KV connector — 2026-04-07](https://vllm.ai/blog/2026-04-07-moriio-kv-connector) — single-node 8× MI300X P/D head-to-head, 26 / 30 / 70 / 73 of 100 requests meeting both SLOs
- [vLLM blog index](https://vllm.ai/blog) — enumerated through 2026-12-08 (no P/D post since 2026-11-24; posts 2026-11-24 to 2026-12-07: ERNIE 5.5 Flash, suffix decoding in Model Runner V2, speculative-decoding drafts for Kimi K3.1 Pro, Amazon Ergo, Semantic Router v0.5, Qwen4-35B-A3B, sleep-mode, MixFusion) for the single-node P/D absence claim in `distributed.md`: the P/D posts since 2026-09-16 (Qwen3.8 PD serving 2026-09-21, disaggregated serving guide 2026-09-29, NIXL push connector 2026-10-14, DeepSeek-V4.1-Flash P/D + Wide-EP 2026-10-23, encoder disaggregation 2026-11-11, DeepSeek-V4.1-Flash on Vera Rubin NVL72 2026-11-12, a 1P1D 2×8 MI355X KV-tier post 2026-11-23) are rack- or multi-node-scale

## Red Hat posts

- [Performance boosts v0.8.1 V1 — 2025-04-28](https://developers.redhat.com/articles/2025/04/28/performance-boosts-vllm-081-switching-v1-engine)
- [Scaling DeepSeek-style MoEs — 2025-09-08](https://developers.redhat.com/articles/2025/09/08/scaling-deepseek-style-moes-vllm-and-llm-d-using-wide-ep)
- [torch.compile deep-dive — 2025-09-03](https://developers.redhat.com/articles/2025/09/03/vllm-torchcompile-efficient-llm-inference-pytorch)
- [Practical strategies — 2026-03-03](https://developers.redhat.com/articles/2026/03/03/practical-strategies-vllm-performance-tuning)
- [5 steps to triage — 2026-03-09](https://developers.redhat.com/articles/2026/03/09/5-steps-triage-vllm-performance) — preemption advice on the page is "reduce `--max-num-seqs`"; the page contains no `--swap-space` text (rechecked 2026-12-08)
- [Red Hat MLPerf v5.1 — 2025](https://www.redhat.com/en/blog/efficient-and-reproducible-llm-inference-red-hat-mlperf-inference-v51-results)

## Cloud + partner posts

- [LMSYS DeepSeek 96× H100 — 2025-05-05](https://www.lmsys.org/blog/2025-05-05-large-scale-ep/) — PD-disagg production numbers
- [Microsoft Azure DeepEP — 2025](https://techcommunity.microsoft.com/blog/azurehighperformancecomputingblog/achieving-optimal-performance-for-deepseek-expert-parallelism-deepep-on-azure/4414699) — NVSHMEM tuning (403 to bare curl; article read through a page reader 2026-12-08 (403 to curl again) — dated 2025-05-16, NVSHMEM settings, `AtomicOpsCap` check and 12-core-per-process binding confirmed)
- [Google Cloud xPU tuning guide](https://cloud.google.com/blog/topics/developers-practitioners/vllm-performance-tuning-the-ultimate-guide-to-xpu-inference-configuration) — `auto_tune.sh`
- [Anyscale Ray Serve LLM](https://www.anyscale.com/blog/ray-serve-llm-anyscale-apis-wide-ep-disaggregated-serving-vllm) — Wide-EP + PD as Pythonic builder
- [LMCache NIXL — 2025-04-11](https://blog.lmcache.ai/en/2025/04/11/shaping-nixl-based-pd-disaggregation-in-vllm-v1) — PD-disagg in vLLM V1
- [PyTorch + vLLM disagg](https://pytorch.org/blog/disaggregated-inference-at-scale-with-pytorch-vllm/)
- [kraghavan.ca — 2026-04-21](https://kraghavan.ca/llm-infrastructure/inference/2026/04/21/llm-d-pd-disaggregation.html) — llm-d + NIXL P/D on one GH200, Qwen3-0.6B: E2E 6.5×, TTFT 3.7×, ITL 3.5× worse than aggregated
- [deepseek-ai/DeepEP](https://github.com/deepseek-ai/DeepEP) — the all-to-all library
- [AMD vLLM MoE Playbook](https://rocm.blogs.amd.com/software-tools-optimization/vllm-moe-guide/README.html) — activation density + concurrency crossover
- [AMD MLPerf v5.1](https://rocm.blogs.amd.com/artificial-intelligence/mlperf-inference-v5.1/README.html)
- [NVIDIA Blackwell Ultra MLPerf](https://developer.nvidia.com/blog/nvidia-blackwell-ultra-sets-new-inference-records-in-mlperf-debut/)
- [Lambda HGX B200 MLPerf](https://lambda.ai/blog/lambda-mlperf-inference-v5.1)

## NVIDIA docs

- [GB200 multi-node NCCL tuning](https://docs.nvidia.com/multi-node-nvlink-systems/multi-node-tuning-guide/nccl.html) — the "should not need to tune or set" quote; MNNVL supported from NCCL 2.25.2; `NCCL_MNNVL_ENABLE=0`; NVLS default-on. The page does not mention `NCCL_CUMEM_ENABLE` or `NCCL_NET_GDR_C2C`
- [NCCL env vars](https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/env.html) (NCCL 2.32.3 docs) — `NCCL_NET_GDR_C2C` since 2.26, default 0 in 2.26 and 1 since 2.27; `NCCL_MNNVL_ENABLE` (since 2.21) requires `NCCL_CUMEM_ENABLE`
- [DCGM field IDs](https://docs.nvidia.com/datacenter/dcgm/latest/dcgm-api/dcgm-api-field-ids.html) — lists the DCGM 4.7 names only (`DCGM_FI_PROF_SM_OCCUPANCY_RATIO` 1003, `DCGM_FI_PROF_TENSOR_UTIL_RATIO` 1004); the pre-4.6 names survive as deprecated aliases in `NVIDIA/DCGM` `dcgmlib/dcgm_fields.h` (renamed between tags v4.5.3 and v4.6.0)
- `NVIDIA/dcgm-exporter` `etc/default-counters.csv` at tags `4.8.4`, `4.9.0` and `4.10.0` — exported metric names, units, and which rows ship commented out; 4.10.0 renames `DCGM_FI_PROF_PCIE_TX_BYTES` / `_RX_BYTES` and `DCGM_FI_PROF_NVLINK_TX_BYTES` / `_RX_BYTES` to `_PER_SECOND` and leaves the saturation metrics unchanged; [4.9.0 release](https://github.com/NVIDIA/dcgm-exporter/releases/tag/4.9.0), published 2026-11-06, ships DCGM 4.7.0: "renames default metrics and labels, changes some units"

## MLCommons / MLPerf

- [MLPerf v5.0 announcement](https://mlcommons.org/2025/04/llm-inference-v5/) — Llama 3.1 405B added
- [MLPerf Inference v5.1 results](https://mlcommons.org/2025/09/mlperf-inference-v5-1-results/) — MLCommons announcement dated 2025-09-09 (replaces an HPCwire article that returned 403 and rendered a front page): new DeepSeek-R1, Llama 3.1 8B and Whisper Large V3 benchmarks. The MLPerf v5.1 figures the skill quotes rest on the NVIDIA and AMD rows
- Newer rounds exist, not yet used by the skill: MLPerf Inference [v6.0](https://mlcommons.org/2026/04/mlperf-inference-v6-0-results/) (2026-04-01) and [v6.1](https://mlcommons.org/2026/09/mlperf-inference-v6-1-results/) (2026-09-16; [MLCommons datacenter results](https://mlcommons.org/benchmarks/inference-datacenter/))

## Goodput / SLO / inference perf research

- [DistServe paper / goodput blog](https://haoailab.com/blogs/distserve/)
- [Revisiting SLO & Goodput arxiv 2410.14257](https://arxiv.org/html/2410.14257v1)
- [SemiAnalysis InferenceMAX announcement](https://newsletter.semianalysis.com/p/inferencemax-open-source-inference)
- [InferenceX dashboard](https://inferencex.semianalysis.com/) — live; the page title now reads "AcceleratorX by SemiAnalysis", the site name in its metadata is still InferenceX

## Key issues / PRs referenced

### Version-specific regressions (states re-probed 2026-12-08)

**Closure-reason column matters more than state** — see the §3.0 note at the end of this section.

- [#65055](https://github.com/vllm-project/vllm/issues/65055) — MoE top-k gating PDL launch slows CUDA graph replay on pre-Hopper GPUs — **CLOSED `COMPLETED` 2026-11-02 against fix [PR #65059](https://github.com/vllm-project/vllm/pull/65059)** (merge commit `187f1a27dc`, an ancestor of `v0.34.0`: fixed in v0.34.0). Cause [PR #59737](https://github.com/vllm-project/vllm/pull/59737), commit `3c9beb82d1`, first tag v0.33.0
- [#63705](https://github.com/vllm-project/vllm/issues/63705) — MiniMax-M2.7 TP4+EP throughput regression in v0.29/v0.31/v0.32 — **OPEN** (opened 2026-10-26, 8 comments, last 2026-11-10). Figures from the reporter's table; the two changed defaults were confirmed from startup logs in the thread (TP all-reduce chain `['PYNCCL']` → `['FLASHINFER', 'PYNCCL']`, `Using V2 Model Runner` only on 0.29.0). A commenter's 4× H100 pip-install runs (3 each, concurrency 8, 2048 in / 1024 out): v0.26.0 591 tok/s / 13.3 ms TPOT, v0.29.0 641 / 12.2, v0.29.0 with `VLLM_USE_V2_MODEL_RUNNER=0` 638 / 12.3, with `VLLM_ALLREDUCE_USE_FLASHINFER=0` 597 / 13.2 — not reproduced; the reporter's toggle runs are not posted
- [#62442](https://github.com/vllm-project/vllm/issues/62442) — ~2× decode throughput regression for structured outputs since #45424 — **OPEN** (opened 2026-10-19, re-filed from #49013); cause [PR #45424](https://github.com/vllm-project/vllm/pull/45424), commit `7df3d7dada`, first tag v0.24.0; earlier attempt [PR #49919](https://github.com/vllm-project/vllm/pull/49919), merged 2026-08-04; fix [PR #62485](https://github.com/vllm-project/vllm/pull/62485) open, unmerged. The regressed function is the Model Runner V1 `apply_grammar_bitmask` (`vllm/v1/structured_output/utils.py` at v0.33.0, called from `gpu_model_runner.py`); at v0.34.0 that function is gone with MRV1 and the MRV2 `StructuredOutputsWorker.apply_grammar_bitmask` copies into a preallocated device buffer. A 2026-11-10 comment says the V2 path is not affected; no v0.34.0 measurement is posted
- [#69742](https://github.com/vllm-project/vllm/issues/69742) — extensible KV cache makes single-stream decode ~44% slower on gfx1201 (Gemma-4 W4A16, v0.34.0 ROCm image: 48 vs 85 tok/s with `--disable-extensible-kv-cache`) — **OPEN** (opened 2026-11-24, 6 comments, 2026-12-08). A commenter reproduces ~10% on gfx1200 with a dense single-group model and reports `GPU_MAX_HW_QUEUES=1` removes the slowdown (HIP stream-to-hardware-queue mapping, not memory); no maintainer fix. Backs the `SKILL.md` triage row on extensible-KV-cache bisects.
- [#72161](https://github.com/vllm-project/vllm/issues/72161) — default `max_num_seqs` 1024 ignores `max_model_len`; `all_token_ids` is `max_num_seqs × max_model_len` int32 (pinned host memory, or GPU with `ngram_gpu` / suffix decoding), 4 GiB at 1024 × 1,048,576 — **OPEN** (opened 2026-12-06, 2 comments). Reporter's single runs on a 96 GB Blackwell, Qwen4-35B-A3B-FP8: 3,737,232 → 4,314,259 KV tokens (+15.4%) at 1M context with `--max-num-seqs 128`, +11.6% at 262K, throughput unchanged; a commenter notes lowering the default exposes an image-input OOM fixed by #72203. Code read at `vllm/v1/worker/gpu/states.py`, v0.35.0. Backs the `scheduler-and-compile.md` long-context `--max-num-seqs` note.
- [#72894](https://github.com/vllm-project/vllm/issues/72894) — PP + `--no-async-scheduling` garbled greedy output — **OPEN** (2026-12-09; filed 2026-12-08). Fix PR #72920 OPEN; independent reproduction on 4× H100 (15/240 wrong without, 0/480 with). `gh pr diff 72920` applies to the v0.35.0 tree with `git apply --check`.
- [#72876](https://github.com/vllm-project/vllm/issues/72876) — API server stall in `FastIncrementalDetokenizer` — **OPEN** (2026-12-09; filed 2026-12-08), no fix PR. `git diff v0.35.0 05574f8 -- vllm/v1/engine/detokenizer.py` is empty: the file the reporter traced is the one in the release.
- [#73049](https://github.com/vllm-project/vllm/issues/73049) — P/D KV handoff stalls one extra prefill step under PP >= 2 or async scheduling (Mooncake, NIXL push) — **OPEN** (2026-12-09; filed 2026-12-09); fix [PR #69857](https://github.com/vllm-project/vllm/pull/69857) OPEN, created 2026-11-25. Numbers (450-2,085 ms, 8K-32K prompts) are the reporter's.
- [#72665](https://github.com/vllm-project/vllm/issues/72665) — vision encoder re-runs on repeated images since block size 64 — **OPEN** (2026-12-09; filed 2026-12-08), no fix PR. Block-size default change #63231 (`732e49d442`) is an ancestor of v0.34.0; at v0.35.0 `scheduler.py` (encoder-input scheduling) takes every multimodal item that overlaps `[num_computed_tokens, …)` and runs the encoder for it unless the encoder cache still holds it.
- [#35048](https://github.com/vllm-project/vllm/issues/35048) — v0.14→v0.15.1 MiniMax latency +24% — **CLOSED `NOT_PLANNED` 2026-07-22 by the inactivity bot, no linked fix.** The prediction recorded here when it was only stale-marked held: this is abandonment, not a fix.
- [#32547](https://github.com/vllm-project/vllm/issues/32547) — GLM-4.7-GPTQ-Int4 MTP v0.13→v0.14.0rc2 — **bot-closed `NOT_PLANNED` 2026-07-22, no fix PR**
- [#28882](https://github.com/vllm-project/vllm/issues/28882) — H200 DeepSeek-R1 EP 1.5× TTFT regression (DeepGEMM M<128) — **CLOSED 2026-04-21 by the inactivity bot, NOT fixed.** Re-probed 2026-09-15: `state_reason: not_planned`, `closed_by: github-actions[bot]`, label `stale`, and the entire comment thread is two bot messages — no human confirmation and no linked PR. The earlier "genuinely fixed" reading came from `stateReason` alone. **Treat this regression as open on H200 + DeepSeek-R1 + EP** until a fix is found
- [#29539](https://github.com/vllm-project/vllm/issues/29539) — CUDA-graph NaN → `!!!` output — **CLOSED 2026-01-07, genuinely fixed** (*"NaN issue fixed, closing now"*). **But the `!!!` symptom recurred from an unrelated cause** — see [#48324](https://github.com/vllm-project/vllm/issues/48324) / [PR #48330](https://github.com/vllm-project/vllm/pull/48330), the mixed-dtype allreduce+RMSNorm+quant fusion on NVFP4, fixed only in **v0.25.1**. Two root causes, one symptom.
- [#48324](https://github.com/vllm-project/vllm/issues/48324) — NVFP4 garbage `!!!!!` via fused allreduce+RMSNorm+static-quant on mixed-dtype graphs — **fixed v0.25.1** (PR #48330, merged 2026-07-12). Reproducer `nvidia/Qwen3.6-27B-NVFP4`.
- [#25538](https://github.com/vllm-project/vllm/issues/25538) — preempt/resume thrashing — **CLOSED `NOT_PLANNED` 2026-02-26 by the inactivity bot.** Not fixed; mitigations still apply.
- [#19579](https://github.com/vllm-project/vllm/issues/19579) — ROCm V1 piecewise capture size — **bot-closed `NOT_PLANNED` 2025-10-17, no fix PR**

### Async-scheduling status (states re-probed 2026-12-08)
- [#27679](https://github.com/vllm-project/vllm/issues/27679) — Async Scheduling Plan (umbrella tracker, PP/struct-out/spec-dec/MM) — **CLOSED 2025-12-29** (all sub-PRs merged)
- [#27614](https://github.com/vllm-project/vllm/pull/27614) — PR "[Core] Enable async scheduling by default" — **MERGED 2025-12-29**
- [#28250](https://github.com/vllm-project/vllm/pull/28250) — PR "[Core] Rework handling of async scheduling config" — **MERGED 2025-11-07**
- [#26866](https://github.com/vllm-project/vllm/pull/26866) — PR "[Core] Async scheduling + structured outputs compatibility" — **MERGED 2025-11-01**
- [#24799](https://github.com/vllm-project/vllm/pull/24799) — PR "[Core] Async Scheduling X Spec Decoding Compatibility" — **MERGED 2025-11-17**
- [#29821](https://github.com/vllm-project/vllm/pull/29821) — PR "[Perf] Async Scheduling + Speculative Decoding + Structured Outputs" — **MERGED 2026-01-06**
- [#31679](https://github.com/vllm-project/vllm/issues/31679) — multimodal (Qwen3-VL) — **CLOSED 2026-01-07**
- [#63549](https://github.com/vllm-project/vllm/issues/63549) — async scheduling + preemption crashes Model Runner V1 with `KeyError all_token_ids[req_id]` — **OPEN** (opened 2026-10-25). Reported on v0.30.0; the thread traces the lookup to #27756 (first release v0.11.1) and scopes it to the V1 worker; `--no-async-scheduling` is the reporter's control. A 2026-10-31 comment confirms the lookup exists only in the V1 worker (V2 asserts and seeds `all_token_ids`); V1 removal ([PR #63373](https://github.com/vllm-project/vllm/pull/63373), merged 2026-11-07) is in v0.34.0, where the cited line no longer exists (`git grep 'all_token_ids\[req_id\]' v0.34.0` empty)

### MoE / DeepEP
- [#39107](https://github.com/vllm-project/vllm/pull/39107) — "[MoE Refactor] Remove MoE DP chunking" — **MERGED 2026-04-14, verified directly 2026-07-21** (no longer inferred from release notes; this closes a carried backlog item). Stated purpose: *"Remove DP chunking MoE runner. Use `max_num_batched_tokens` as default for `max_num_tokens` in `FusedMoEConfig`."* Grepping `vllm/envs.py` at v0.25.1 returns **zero** hits for `VLLM_ENABLE_MOE_DP_CHUNK`, `VLLM_MOE_DP_CHUNK_SIZE`, **and** `VLLM_FUSED_MOE_CHUNK_SIZE` — all three gone, one more than previously recorded. `max_num_batched_tokens` is the replacement knob.
- [#65919](https://github.com/vllm-project/vllm/issues/65919) — `benchmark_moe.py` fails with Ray 2.59 on ROCm — **CLOSED `COMPLETED` 2026-11-20** against fix [PR #65935](https://github.com/vllm-project/vllm/pull/65935) (merge commit `491e221fb2`, not an ancestor of `v0.34.0`, an ancestor of `v0.35.0`: fixed in v0.35.0). The rename is still in `benchmarks/kernels/benchmark_moe.py` at v0.34.0 and absent at v0.35.0 (`git grep ROCR_VISIBLE_DEVICES v0.35.0 -- benchmarks/kernels/benchmark_moe.py` empty)
- [#62677](https://github.com/vllm-project/vllm/issues/62677) — multi-node `deepep_v2` startup `ZeroDivisionError` after the `ibstat` probe fails — **OPEN** (opened 2026-10-20 against the `vllm/vllm-openai:v0.32.0` image, 0 comments, no maintainer reply as of 2026-12-08; all four PRs below still open at v0.35.0, whose Dockerfile still installs no `infiniband-diags`). Fix PRs, none merged: [#63588](https://github.com/vllm-project/vllm/pull/63588) (adds `infiniband-diags` to the image, declares it closes the issue; a second user reports the same failure in its thread), [#62695](https://github.com/vllm-project/vllm/pull/62695) (try/except around the call), [#52524](https://github.com/vllm-project/vllm/pull/52524) (same package, open since 2026-08-16); [#56878](https://github.com/vllm-project/vllm/pull/56878), a collaborator's "[DeepEPv2] Add ibstat to the container image", was closed unmerged 2026-10-26. Mechanism read at tag v0.33.0 and re-read at v0.34.0, not taken from the report: `vllm/distributed/device_communicators/all2all.py` L1114-1118 (L1181 at v0.32.0, the traceback's line) calls `handle.get_theoretical_num_sms(num_experts, num_topk)` with no bandwidth arguments; `docker/Dockerfile` L495 pins `deepseek-ai/DeepEP` at `d4f41e4e93` (same pin at v0.27.0–v0.33.0) and names `infiniband-diags` nowhere (runtime apt lists at L763-790); `vllm/envs.py` L2055-2057 defaults `VLLM_DEEPEP_V2_ALLOW_HYBRID_MODE` to `1` (`0` at v0.27.0 and v0.31.0). In `deepseek-ai/DeepEP` at `d4f41e4e93`: `deep_ep/utils/envs.py` L245-268 `get_rdma_gbs()` runs `ibstat`, matches `CA '<EP_NIC_NAME>' … Rate:` and returns 0 on any exception, L192-219 does the same for `nvidia-smi nvlink -s`; `deep_ep/buffers/elastic.py` L613-616 calls both and L662 evaluates `rdma_traffic / rdma_gbs` then `nvlink_traffic / nvlink_gbs` only when `num_scaleout_ranks > 1`; `csrc/kernels/backend/nccl.cu` L56-60 sets `num_scaleout_ranks` to the RDMA rank count in hybrid mode and to 1 otherwise. `main` at `8729aad3a2` and `v0.34.0` (`docker/Dockerfile` `DEEPEP_COMMIT_HASH`) pin DeepEP `a56d6156fe`, where `elastic.py` L809 is the same expression, `get_rdma_gbs()` / `get_nvlink_gbs()` still return 0 on failure and `nccl.cu` still sets one scale-out rank when hybrid mode is off. The v0.34.0 Dockerfile installs no `infiniband-diags` (EFA installer runs `--skip-mpi --skip-rdma-core`: libfabric, aws-ofi-nccl, hwloc) and `vllm/envs.py` still defaults `VLLM_DEEPEP_V2_ALLOW_HYBRID_MODE` to `1`; the v0.34.0 image itself was not run. Images `vllm/vllm-openai:v0.32.0` (`sha256:befccf0e7e40…`) and `:v0.33.0` (`sha256:d825baf9ce4b…`): `command -v ibstat` empty, installed `deep_ep/buffers/elastic.py` L662 as above; `apt-get install infiniband-diags` in the v0.33.0 image gives `/usr/sbin/ibstat` 50.0. Read and checked in the image, not run on a multi-node fabric.
- [#62945](https://github.com/vllm-project/vllm/issues/62945) — EP + TP>1 + PCP>1 on the NVIDIA DeepSeek-V3.2 decoder returns silently wrong output — **OPEN** (opened 2026-10-21, single reporter, GSM8K 0.00 at TP4×PCP2 on v0.31.0 and v0.32.0, 0.85 with the one-line fix); fix [PR #62947](https://github.com/vllm-project/vllm/pull/62947) open, review required. Mechanism confirmed at tags v0.33.0 and v0.34.0: `vllm/models/deepseek_v32/nvidia/model.py` L104/L115 (v0.34.0) build the MoE with `reduce_results=False`, and `fused_moe/config.py` `use_all2all_kernels` is true for EP with `pcp_size > 1`, so the runner reduces as well; neither v0.34.0 nor `main` carries the fix. Backs the `moe-and-ep.md` §Supported combinations row.
- [#17619](https://github.com/vllm-project/vllm/issues/17619) — default-config warning — closed `NOT_PLANNED`
- [#24112](https://github.com/vllm-project/vllm/issues/24112) — RFC improve MoE tuning — closed `NOT_PLANNED`
- [#28456](https://github.com/vllm-project/vllm/issues/28456) — config discovery improvements — closed `NOT_PLANNED`
- [#12408](https://github.com/vllm-project/vllm/pull/12408) — MI300 Mixtral 8x7B/8x22B configs
- [#27513](https://github.com/vllm-project/vllm/issues/27513) — pplx + microbatching incompat — bot-closed 2026-02-23; moot, pplx itself was removed (#33724, v0.17.0)
- [#21306](https://github.com/vllm-project/vllm/issues/21306) — DeepEP dp=2,tp=8,ep=16 hang — closed `COMPLETED` 2025-10-09 by the reporter after switching container environment; root cause never located, no fix PR
- [#18343](https://github.com/vllm-project/vllm/pull/18343) — EPLB

### Scheduler
- [#10544](https://github.com/vllm-project/vllm/pull/10544) — `max_num_batched_tokens` 512→2048 default. **Read as the small-GPU branch only** — the ≥70 GiB non-A100 serve default is 8192.
- [#27869](https://github.com/vllm-project/vllm/pull/27869) — `--stream-interval`
- [#49754](https://github.com/vllm-project/vllm/pull/49754) — `stream_interval` as a per-request sampling param — **MERGED 2026-07-27**
- [#25951](https://github.com/vllm-project/vllm/pull/25951) — CI CUDA-graph size

### Startup / warmup (v0.27.0)
- [#47451](https://github.com/vllm-project/vllm/pull/47451) — FA4 JIT warmup infrastructure — **MERGED 2026-07-20**
- [#49903](https://github.com/vllm-project/vllm/pull/49903) — runner-owned Triton kernel warmup before first request — **MERGED 2026-07-28**
- [#48155](https://github.com/vllm-project/vllm/pull/48155) — torch 2.13.0 / torchvision 0.28.0 — **MERGED 2026-07-23**; makes both AOT-compile gates default-satisfied
- [#44941](https://github.com/vllm-project/vllm/pull/44941) — `FusedMoE` → `FusedMoEFactory` — **MERGED 2026-07-31**; import-level only, no flag changed

### Cloud / infra
- [#16992](https://github.com/vllm-project/vllm/pull/16992) — GB200 NCCL env-var defaults

### Vendor-specific
- [#34641](https://github.com/vllm-project/vllm/issues/34641) — MI300X FP4BMM crash — **CLOSED 2026-05-28**
- [#31475](https://github.com/vllm-project/vllm/issues/31475) — MI300X FP8 slower than BF16 — Last verified: 2026-07-21 — **CLOSED `NOT_PLANNED` 2026-06-09 by the inactivity bot, NOT fixed.** Was listed as "still-open" in the prior pass's refresh policy; the state changed but the hazard did not. Keep benchmarking FP8 vs BF16 on MI300X.
- [#34249](https://github.com/vllm-project/vllm/issues/34249) — Hopper FP8 MoE FlashInfer auto-select — Last verified: 2026-07-21 — **CLOSED `COMPLETED` 2026-02-20** against a real PR (closed in favour of an equivalent change)
- [#38971](https://github.com/vllm-project/vllm/issues/38971) — NVFP4 MoE on SM120 backend override — Last verified: 2026-07-21 — **CLOSED `COMPLETED` 2026-04-05 with an answer, not a patch**: *"`--moe-backend` is what you looking for"*. That flag is the resolution.
- [#30758](https://github.com/vllm-project/vllm/issues/30758) — gpt-oss B200/GB200 perf tracker — Last verified: 2026-07-21 — **CLOSED 2026-05-28**, but as a tracker wind-down: *"remaining low-priority follow-up has been deferred indefinitely"*. Not "all work done".
- [#20069](https://github.com/vllm-project/vllm/issues/20069) — MI300X Whisper inaccurate — closed by the reporter 2025-07-23 ("the issue is with our image"); not a vLLM bug, row removed from `regressions.md`
- [#28362](https://github.com/vllm-project/vllm/issues/28362) — Intel 125H Arc fail — closed `NOT_PLANNED` 2026-03-12, no fix PR
- [#30758](https://github.com/vllm-project/vllm/issues/30758) — gpt-oss B200/GB200 tracker
- [vllm-ascend #4649](https://github.com/vllm-project/vllm-ascend/issues/4649) — async-sched precision — Last verified: 2026-08-18 — **CLOSED 2026-03-13** (fixed)
- [pytorch #169857](https://github.com/pytorch/pytorch/issues/169857) — MI325X Qwen2.5-VL 100× slowdown — **closed `COMPLETED` 2026-07-23**: AMD states the naive-solver fix is in ROCm 7.12.0 and the GEMM search cutoff lands in ROCm 7.13.0 (`MIOPEN_SEARCH_CUTOFF=ON`)
- [vllm-omni #2730](https://github.com/vllm-project/vllm-omni/issues/2730) — FLUX.1-dev wrong images — **fixed** by [vllm-omni PR #2760](https://github.com/vllm-project/vllm-omni/pull/2760), merged 2026-04-24
- [vllm-omni #2898](https://github.com/vllm-project/vllm-omni/issues/2898) — 910B start failure — closed 2026-04-20 as configuration (`ASCEND_RT_VISIBLE_DEVICES`, stage-YAML args)
- [vllm-omni #2880](https://github.com/vllm-project/vllm-omni/issues/2880) — HunyuanVideo 1.5 `mindiesd` shape — closed 2026-06-02, no fix named in the thread
- [InferenceX #293](https://github.com/SemiAnalysisAI/InferenceX/issues/293) — tokens-per-MW wording — closed 2025-12-07, corrected in the article
- [InferenceX #299](https://github.com/SemiAnalysisAI/InferenceX/issues/299) — disagg per-GPU normalisation — closed 2026-03-23, maintainers declined to change it

### PD-disaggregation issues
- [#55434](https://github.com/vllm-project/vllm/issues/55434) — GLM-5.3 P/D on GB200, NIXL descriptor count — **OPEN** (opened 2026-09-05, 10 comments, last 2026-11-06; unchanged 2026-12-08). Thread: NIXL 1.5 left posting at 509.9 ms of 814.9 ms (62.6%); SGL covers WRITE only; H200 Qwen3-8B 1P1D pull at 16 ms median for 4608 scattered descriptors; H100 TP4→TP4 Qwen3-235B FP8 at ~3.7 µs per descriptor; `NixlPushConnector` 4.8–7.3× slower per transfer than pull on that workload at c16/c256 (2026-10-24 comment); a maintainer asks (2026-11-06) whether push over MNNVL was tried, unanswered
- [#23144](https://github.com/vllm-project/vllm/issues/23144) — disaggregated prefilling slower than chunked prefill, Qwen3-8B on A100 — bot-closed `NOT_PLANNED` 2025-12-20; cited as a measurement, not a defect

### v0.29.0 defaults
- [#53183](https://github.com/vllm-project/vllm/pull/53183) — "[Model Runner V2] Use MRV2 for all models by default" — **MERGED 2026-08-27**, commit `4aab2b0ebe`, first tag v0.29.0; selection logic in `VllmConfig.use_v2_model_runner`, `vllm/config/vllm.py` at v0.33.0; removed at v0.34.0 with Model Runner V1
- [#52998](https://github.com/vllm-project/vllm/pull/52998) — FlashInfer all-reduce on by default — **MERGED 2026-08-20**

### v0.30.0 release-note items (verified 2026-09-23 at tag v0.30.0)
- [#52781](https://github.com/vllm-project/vllm/pull/52781) — DeepEP v2 async finalize combine overlap, default-on — **MERGED**; the PR's own claimed `VLLM_DEEPEP_V2_COMBINE_OVERLAP` disable env var is absent from the merged diff, confirmed by reading `deepep_v2.py` at the tag
- [#53576](https://github.com/vllm-project/vllm/pull/53576) / [#54869](https://github.com/vllm-project/vllm/pull/54869) — opt-in FlashInfer PCIe IPC all-reduce, `VLLM_ALLREDUCE_USE_FLASHINFER_PCIE_IPC` (default `0`) — **MERGED**, confirmed in `vllm/envs.py`
- [#56312](https://github.com/vllm-project/vllm/pull/56312) — `VLLM_USE_BREAKABLE_CUDAGRAPH` scoped to PIECEWISE only on MRV1 — **MERGED**, confirmed in `vllm/v1/worker/gpu_model_runner.py`
- [#56876](https://github.com/vllm-project/vllm/pull/56876) — DeepGEMM build source moved to `vllm-project/DeepGEMM` fork — **MERGED**, confirmed in `cmake/external_projects/deepgemm.cmake` and `tools/install_deepgemm.sh`
- [#55780](https://github.com/vllm-project/vllm/pull/55780) — `AttentionImplBase.supports_dcp` default flipped to `False` — **MERGED**, confirmed in `vllm/v1/attention/backend.py`

### Forum threads
- [MoE config on GH200](https://discuss.vllm.ai/t/moe-config-on-gh200/1718)
- [Ascend 910B hang](https://discuss.vllm.ai/t/on-8-card-ascend-910b-with-vllm-serving-qwen3-5-122b-a10b-the-client-freezes-at-8-progress-when-running-accuracy-test-as-the-server-stops-receiving-new-requests-after-running-reqs-and-kv-cache-fall-to-0/2538)
- [v0.9.0.1 vs v0.10.0 regression](https://discuss.vllm.ai/t/performance-degradation-report-0-9-0-1-vs-0-10-0/1368)
- [CUDA-graph capture size](https://discuss.vllm.ai/t/why-is-cuda-graph-capture-sizes-limited-by-max-num-seqs/954)

## Paired vLLM skills

- `vllm-benchmarking` — how to measure (`vllm bench`, goodput)
- `vllm-caching` — KV cache, LMCache, Nixl / Mooncake
- `vllm-nvidia-hardware` — GPU SKUs, GEMM backends
- `vllm-configuration` — env var catalog, YAML
- `vllm-observability` — `/metrics`, DCGM dashboards
- `vllm-speculative-decoding` — EAGLE-3, DFlash
- `vllm-input-modalities` — embeddings / rerank / STT / OCR
- `vllm-omni` — output-side modalities (image / video / TTS)

## Refresh policy

Compiled 2026-04-18 against vLLM v0.19.0. Freshened 2026-05-28 (v0.21.0), 2026-07-21 (v0.25.1), 2026-08-11 (v0.27.0), 2026-09-22 (v0.30.0), 2026-10-18 (v0.32.0 — flag surface and issue tracker both re-probed), 2026-11-09 (v0.33.0), 2026-11-24 (v0.34.0), 2026-12-08 (v0.35.0).

**Do not treat "issue closed" as "regression fixed".** Of the issues re-probed on 2026-07-21, more closed for inactivity than for a fix. Read the closing comment every time — the previous pass's refresh policy listed #31475 as "still-open" and it is now `CLOSED`, which would read as resolved and is not.

**Verify the flag surface, not only the issue tracker.** Three consecutive passes
probed issues carefully and never checked whether the flags this skill tells
operators to type still exist. Two of them (`--preemption-mode`, `--swap-space`)
had been gone for eleven and five months, and `--cuda-graph-sizes` had been
renamed. A removed flag is a hard startup failure — strictly worse than a stale
issue state. Every pass should diff `vllm/config/*.py` + `vllm/engine/arg_utils.py`
between the old and new tags and grep this skill's flags against it.

Refresh when:
- v0.36.0 or a v0.35.x patch lands. Latest stable is **v0.35.0** (2026-12-08). Code claims were read at tag `v0.35.0` — do not restamp to a tag nobody read.
- A referenced issue closes **against a named fix PR** — genuinely fixed so far: #29539 (2026-01-07), #34249 (2026-02-20), #27679 (2025-12-29), #31679 (2026-01-07), #34641 (2026-05-28), vllm-ascend #4649 (2026-03-13). Closed *without* a fix: **#28882** (moved here 2026-09-15 — bot-closed, two bot comments, no PR), #31475, #25538, and now [#35048](https://github.com/vllm-project/vllm/issues/35048) (autoclosed 2026-07-22).
- Wide-EP GB200 Part II ships — currently Part I only (no such post on the vLLM blog index through 2026-12-08).
- #63705 / #62442 / #55434 / #63549 / #62945 / #62677 closes against a merged fix (all open 2026-12-08; #65935 shipped in v0.35.0), or #69742 (ROCm RDNA extensible-KV-cache decode slowdown) or #72161 (default `max_num_seqs` at very long `max_model_len`) closes.
- Model Runner V1 removal shipped in v0.34.0 ([PR #63373](https://github.com/vllm-project/vllm/pull/63373)); every "Model Runner V1 only" note applies to ≤ v0.33.x.
- dcgm-exporter 4.10.x gathers field reports — 4.10.0's profiling-metric renames are recorded from its default counters file only.
- An MLPerf round is re-sourced: v6.0 and v6.1 are out; the skill still quotes v5.1.
