# vLLM environment variables — full catalog

Load when the operator needs to look up a specific env var or survey what's configurable. Source of truth is `vllm/envs.py` (verify against the installed version — this table reflects **v0.18–v0.35**, re-diffed against `envs.py` at tag `v0.35.0`). Model- and hardware-specific kernel knobs are outside this catalog; removals are in §Removed and renamed.

**Every vLLM minor adds and deletes env vars** (v0.35.0: 2 removed, 11 added).
Check a name against the installed `vllm/envs.py` before writing it into a manifest.

The docs page at https://docs.vllm.ai/en/stable/configuration/env_vars/ is literally generated from `vllm/envs.py` via an `--8<--` include, so both are the same list.

## Boolean values: write `1` / `0`

Each boolean var has its own parser (open upstream issue #66493). `1` / `0` is the
only spelling every one of them accepts.

| Parser | `=true` does | Catalogued vars |
|---|---|---|
| `== "1"` | **silently nothing** | `VLLM_NO_USAGE_STATS`, `VLLM_DO_NOT_TRACK`, `DO_NOT_TRACK`, `VLLM_SKIP_P2P_CHECK`, `VLLM_USE_AOT_COMPILE`, `VLLM_USE_MEGA_AOT_ARTIFACT` |
| `bool(int(...))` | raises `ValueError: invalid literal for int()` when read | `VLLM_SERVER_DEV_MODE`, `VLLM_CONFIGURE_LOGGING`, `VLLM_ALLOW_INSECURE_SERIALIZATION`, `VLLM_DISABLE_COMPILE_CACHE`, `VLLM_USE_RUST_FRONTEND`, `VLLM_USE_RUST_BENCH`, `VLLM_USE_DEEP_GEMM`, `VLLM_USE_DEEP_GEMM_E8M0`, `VLLM_ALLREDUCE_USE_FLASHINFER`, `VLLM_STRICT_QUANT_SCHEME` |
| `in ("1", "true")` | works | `VLLM_USE_MODELSCOPE`, `VLLM_ALLOW_LONG_MAX_MODEL_LEN`, `VLLM_ALLOW_RUNTIME_LORA_UPDATING` |

`VLLM_NO_USAGE_STATS=true` leaves telemetry **on**.

## Quick-grouping

- **Storage / cache** — where models, compile artifacts, assets live
- **Network / distributed** — internal worker-to-worker plumbing (NOT the API server)
- **Server auth / behaviour** — OpenAI-compat surface
- **Hugging Face integration** — inherited from `huggingface_hub` / `transformers`
- **Telemetry** — usage stats phone-home
- **Logging & debug**
- **Compile / kernel tuning**
- **Experimental / safety overrides** — footguns

## Storage / cache

| Variable | Default | Purpose | Set when |
|---|---|---|---|
| `VLLM_CACHE_ROOT` | `~/.cache/vllm` | Root for Torch compile cache, Triton, XLA, assets | Multi-user node; persist across pod restarts (PVC / hostPath) |
| `VLLM_ASSETS_CACHE` | `$VLLM_CACHE_ROOT/assets` | Cached datasets, benchmark fixtures | Offline MM workloads |
| `VLLM_XLA_CACHE_PATH` | `$VLLM_CACHE_ROOT/xla_cache` | TPU XLA compile cache | TPU deployments |
| `VLLM_MEDIA_CACHE` | `""` | MM input cache (images/video) | Offline MM serving; avoid re-downloading request media |
| `VLLM_MEDIA_CACHE_MAX_SIZE_MB` | `5120` | Media cache size cap | Disk-constrained deployments |

## Network / distributed (internal plumbing)

| Variable | Default | Purpose | Set when |
|---|---|---|---|
| `VLLM_HOST_IP` | `""` | **Internal** distributed bind IP (worker-to-worker TP/PP/DP) | Multi-node deployments where auto-detect picks the wrong interface |
| `VLLM_PORT` | unset (auto) | **Internal** base port; each worker takes an incremented port | Port conflicts / firewall rules |
| `VLLM_ENGINE_READY_TIMEOUT_S` | `600` | Max time to wait for engine startup | Large models (70B+) on slow storage |
| `VLLM_HTTP_TIMEOUT_KEEP_ALIVE` | `5` (s) | API server keep-alive | Tuning |
| `VLLM_PP_TRANSPORT` | `auto` | v0.35.0+: how a pipeline stage sends activations onward: `auto`, `nccl` or `copy_engine`. `auto` uses copy engines (CUDA over NVLink, one node or one multi-node NVLink domain with an IMEX channel) when every rank can, else NCCL; ROCm stays on NCCL. `copy_engine` fails startup where the GPUs are not directly connected | PP over NVLink: leave `auto`; pin `nccl` to compare or to opt out |
| `VLLM_WORKER_MULTIPROC_METHOD` | `fork` as a library; the `vllm` CLI sets `spawn` when unset | `fork` or `spawn` | Forcing `fork` under `vllm serve`, or `spawn` when embedding vLLM |

**Critical:** `VLLM_HOST_IP` / `VLLM_PORT` are **not** the API server host/port. Use `--host` / `--port` on the CLI for the OpenAI-compat server.

**`VLLM_RPC_TIMEOUT` removed 2026-07-21 — it never worked.** This table used to
carry it as "RPC call timeout between engine & workers, default `10000` ms, set
on slow networks / large TP groups". vLLM PR
[#44128](https://github.com/vllm-project/vllm/pull/44128) (merged 2026-06-03)
deleted it, and the PR states the reason bluntly: it *"has no consumers anywhere
in the tree — it is a V0 leftover."* In V1 the engine-core client waits on
utility RPCs with **no timeout argument at all** (`SyncMPClient.call_utility` →
`future.result()`; `AsyncMPClient._call_utility_async` → `await future`), so
there was no client-side RPC timeout for the variable to control.

Two consequences worth internalising:

- **Setting it did nothing, silently.** Anyone who "fixed" a slow-network or
  large-TP hang by raising it was reading noise, and the real cause went
  undiagnosed.
- **Presence in `envs.py` is not evidence that anything reads it.** vLLM's
  published env-var docs page is *generated from* `envs.py`, so the docs
  faithfully advertised a dead knob for as long as it existed. Grep for
  consumers, not just for the definition.

If the actual need is a timeout on engine/worker plumbing, these exist and are
live:

| Variable | Default | Controls |
|---|---|---|
| `VLLM_ENGINE_READY_TIMEOUT_S` | `600` | wait for engine startup |
| `VLLM_EXECUTE_MODEL_TIMEOUT_SECONDS` | `300` | model-execution call |
| `VLLM_WORKER_SHUTDOWN_TIMEOUT_SECONDS` | `5` | worker shutdown grace |
| `VLLM_P2P_HANDSHAKE_TIMEOUT_S` / `VLLM_P2P_IDLE_TIMEOUT_S` / `VLLM_P2P_MAX_PEERS` | `30` / `300` / `128` | P2P ZMQ peer-session bounds (v0.32.0+, #51504 — bounds ZMQ socket exhaustion) |
| `VLLM_P2P_TRANSFER_STALL_TIMEOUT_S` | `20` | v0.34.0+: seconds a P2P WRITE may stay in progress before the source treats the peer as faulted (no new WRITEs, session torn down); `0` disables |

`VLLM_ENGINE_ITERATION_TIMEOUT_S` is gone too — see §Removed and renamed.

## Removed and renamed (v0.29 – v0.35)

Delete these from manifests on upgrade. A removed env var is read by nothing; the
only trace is a startup warning `Unknown vLLM environment variable detected: <NAME>`
(v0.17.0+). `--fail-on-environ-validation` turns it into a startup `ValueError`. From v0.34.0 the names in `envs.removed_environment_variables` fail startup regardless: any set value, even empty, raises `ValueError: <NAME> has been removed`.

| Name | Status | Use instead |
|---|---|---|
| `VLLM_TEST_FORCE_FP8_MARLIN` | removed v0.29.0 (#52182) | `--linear-backend` / `--moe-backend` |
| `VLLM_ROCM_USE_AITER_FP4_ASM_GEMM` | removed v0.29.0 (#53141), restored v0.31.0 (#57055), **removed again v0.33.0** (#61278) | nothing — AITER tuned configs pick the kernel; set it only on v0.31–v0.32 |
| `VLLM_PREFIX_CACHE_RETENTION_INTERVAL` | deprecated v0.29.0 (#52216), removed v0.30.0 (#55353) | `--prefix-cache-retention-interval` |
| `VLLM_MM_HASHER_ALGORITHM` | removed v0.30.0 | `--mm-hasher-algorithm` |
| `use_fp4_indexer_cache` (config alias) | removed v0.30.0 | `indexer_kv_dtype` |
| ROCm `CUDA_VISIBLE_DEVICES` fallback | removed v0.30.0 | `HIP_VISIBLE_DEVICES` |
| `VLLM_ENABLE_SCALE_OUT_ENDPOINTS` | removed v0.30.0 (#54579, #55176) | `--enable-scale-out` (default `False`) — without it plain `vllm serve` does not register `/render`, `/derender`, `/inference/v1/generate`; `vllm launch render` and `vllm serve --tokens-only` always register them |
| `VLLM_ENGINE_ITERATION_TIMEOUT_S` | removed v0.32.0 (#59781); had no consumer at v0.30.0 either | nothing — no per-iteration timeout knob exists |
| `VLLM_USE_RAY_V2_EXECUTOR_BACKEND`, `VLLM_USE_RAY_COMPILED_DAG_CHANNEL_TYPE`, `VLLM_USE_RAY_COMPILED_DAG_OVERLAP_COMM`, `VLLM_USE_RAY_WRAPPED_PP_COMM` | removed v0.33.0 (#61712, #62228) | nothing — the compiled-graph executor is gone and `RayExecutorV2` is the only Ray executor |
| `VLLM_ROCM_MONO_DECODE` | removed v0.33.0 (#61082) | `--monokernel` |
| `VLLM_ROCM_AITER_MLA_DCP_VERIFY`, `VLLM_ROCM_AITER_MEGA_MOE_FUSE_SHARED_EXPERTS` | removed v0.33.0 (#61628, #61345) | nothing |
| `VLLM_USE_V2_MODEL_RUNNER` | removed v0.34.0 (#63373): Model Runner V1 is gone, V2 is the only runner | unset it — `=1` only warns; any other value raises `ValueError` at startup |
| `VLLM_MARLIN_INPUT_DTYPE` | removed v0.34.0 (#65542), fails startup | Marlin no longer takes INT8/FP8 activations: `--quantization humming` plus `VLLM_HUMMING_INPUT_QUANT_CONFIG='{"dtype":"int8"}'` |
| `python -m vllm.entrypoints.grpc_server` | deprecated v0.30.0 (#56746), `DeprecationWarning`; file removal announced for v0.37.0 (#66688) | `vllm serve <model> --grpc` |
| `python -m vllm.entrypoints.openai.api_server`, `python -m vllm.entrypoints.openai.run_batch` | `DeprecationWarning`; removal announced for v0.37.0 (#66688) | `vllm serve <model>`, `vllm run_batch` |
| `VLLM_XPU_FORCE_N_CONTIG_WEIGHT` | removed v0.35.0 (#67864) | nothing |
| `VLLM_ENABLE_PREGRAD_PASSES` | removed v0.35.0 (#69572) | nothing |
| `VLLM_OBJECT_STORAGE_SHM_BUFFER_NAME` | deprecated v0.35.0, removal announced for v0.36.0 | `--mm-shm-cache-buffer-name` (the config field defaults to a generated unique name) |

Added in v0.29.0: `VLLM_ALLREDUCE_USE_FLASHINFER` (default on) — set `0` to opt
out of FlashInfer all-reduce.

## Distributed (DP-specific)

| Variable | Default | Purpose | Set when |
|---|---|---|---|
| `VLLM_DP_RANK` | `0` | Data-parallel rank | Multi-replica DP |
| `VLLM_DP_RANK_LOCAL` | value of `VLLM_DP_RANK` | Local DP rank within node | Debugging placement |
| `VLLM_DP_SIZE` | `1` | Total DP replicas | DP inference |
| `VLLM_DP_MASTER_IP` | `127.0.0.1` | DP coordinator IP | Multi-node DP — the default only works single-node |
| `VLLM_DP_MASTER_PORT` | `0` | DP coordinator port | Multi-node DP |
| `VLLM_RAY_DP_PACK_STRATEGY` | `strict` | `strict` / `fill` / `span` — how Ray packs DP workers onto nodes | Ray-based DP deployments |

## Server auth / OpenAI-compat surface

| Variable | Default | Purpose |
|---|---|---|
| `VLLM_API_KEY` | unset | Bearer token the server requires; equivalent to CLI `--api-key` |
| `VLLM_SERVER_DEV_MODE` | `0` | Enables dev-only endpoints (`/server_info`, `/reset_prefix_cache`, sleep, RPC), none behind `--api-key`; from v0.35.0 it also turns `--enable-scale-out` on unless `--disable-scale-out` is passed. **Never set in production.** |
| `VLLM_ALLOW_RUNTIME_LORA_UPDATING` | `0` | Allows runtime `load_lora_adapter` via admin endpoint |
| `VLLM_CHAT_TEMPLATE_RENDER_TIMEOUT` | `30.0` (s) | v0.32.0+: chat-template render timeout (#50300 — template DoS fix); raise only for templates that legitimately render slowly |
| `VLLM_MAX_MEDIA_REQUEST_DOWNLOAD_SIZE_MB` | `256` | v0.33.0+: total remote media bytes one request may download, retries included. Over budget → request rejected, error names the variable. `0` disables |
| `VLLM_MAX_MEDIA_PREPROCESSING_BYTES` | `715827880` (~683 MiB) | v0.35.0+: estimated bytes one prompt may spend in the Python multimodal processors that check it (tensors produced plus scratch). `0` disables. Independent of the decode budget below; the Rust frontend accepts only `0` or less |
| `VLLM_MAX_TOKENIZE_TOKENS` | unset → `max(max_model_len × 2, 131072)` | v0.35.0+: token cap for `/tokenize`, `/detokenize` and `/v1/messages/count_tokens`; `<= 0` disables; `--max-tokenize-tokens` wins |
| `VLLM_MAX_STOP_TOKEN_IDS` | `128` | v0.35.0+: most `stop_token_ids` one request may carry; more is a validation error |
| `VLLM_MAX_COMPLETION_PROMPTS` | `1024` | Most prompts one batched request may carry; from v0.35.0 it also bounds `/score`, `/rerank`, `/pooling`, `/classify` and batched chat |
| `VLLM_MAX_MEDIA_REQUEST_DECODE_BYTES` | `715827880` (~683 MiB) | v0.33.0+: aggregate decoded image / video-frame / audio bytes per request (images charged 4 bytes per pixel). `0` disables. Raise both for legitimate many-image or long-video requests; they close GHSA-5r3c-5x4v-8gjh (HIGH, `>= 0.6.0, < 0.33.0`). Both budgets are bypassable below v0.35.0: a crafted ICNS image passes the pixel and decode checks (GHSA-g284-v48f-44r4, `>= 0.25.0, < 0.35.0`), and `/score`, `/rerank` and batched `/v1/embeddings` give each document its own budget (GHSA-7679-2q84-9pq3, `>= 0.33.0, < 0.35.0`); run v0.35.0+ before relying on them |
| `VLLM_USE_RUST_FRONTEND` | `0` | Serve the OpenAI-compat API from the `vllm-rs` binary instead of the Python API-server process(es) |
| `VLLM_USE_RUST_BENCH` | `0` | Opt in to the Rust `vllm bench serve` client; Python remains the default |
| `VLLM_RUST_FRONTEND_PATH` | `auto` | Path to the `vllm-rs` binary. `auto` looks for it next to the installed `vllm` package |
| `VLLM_HTTP_MAX_REQUEST_BODY_SIZE` | `33554432` (32 MiB) | v0.33.0+, **Rust frontend only**: largest accepted request body in bytes; `0` removes the limit. The Python frontend enforces none |
| `VLLM_CHAT_TEMPLATE_FUEL` | `500000` | v0.33.0+, **Rust frontend only**: instruction budget for a request-supplied chat template (`--trust-request-chat-template`); `0` disables. The server's own template is unlimited |

**Rust frontend failure modes** — check each before setting `VLLM_USE_RUST_FRONTEND=1`:

| Setup | Result |
|---|---|
| `VLLM_RUST_FRONTEND_PATH` set, neither `VLLM_USE_RUST_*` flag set | Warning; the path is ignored |
| A flag set, path `auto`, image ships no `vllm-rs` next to the package | `FileNotFoundError` at startup ("Build with setuptools-rust or set the path explicitly") |
| A frontend flag or YAML key `vllm-rs` does not implement, at a non-default value | Startup fails: `The following arguments are not implemented in Rust frontend yet`. At v0.35.0 that covers `middleware`, `otlp-traces-endpoint`, `collect-detailed-traces`, `allowed-local-media-path`, `allowed-media-domains`, `enable-prompt-embeds`, `reasoning-parser-plugin`, `tool-parser-plugin`, `max-tokenize-tokens`; `uvicorn-log-level` and `enable-offline-docs` only warn. Implemented from v0.34.0: `root-path`, `max-log-len`; from v0.35.0: `tokens-only`, `override-generation-config`, `default-mm-loras`, `hf-token`, `kv-sharing-fast-prefill`, `max-num-queued-reqs`, `max-num-queued-tokens`. Remove the key or stay on the Python frontend |
| An env-only setting `vllm-rs` does not implement (v0.35.0+; through v0.34.0 these were ignored silently) | Startup fails naming the variable: `VLLM_USE_MODELSCOPE=true` (pattern C needs the Python frontend), `VLLM_MAX_TOKENIZE_TOKENS`, `VLLM_LORA_RESOLVER_CACHE_DIR`, `VLLM_LORA_RESOLVER_HF_REPO_LIST`, `VLLM_MAX_IMAGE_PIXELS`, `VLLM_MAX_AUDIO_DECODE_DURATION_S`, `VLLM_MAX_AUDIO_DECODE_BYTES`, `VLLM_MAX_MEDIA_PREPROCESSING_BYTES` above 0, `VLLM_MEDIA_FETCH_MAX_RETRIES` above 1, `VLLM_MEDIA_URL_ALLOW_REDIRECTS=0`, a non-default `VLLM_VIDEO_LOADER_BACKEND` or `VLLM_MEDIA_CONNECTOR`. Unset it or stay on the Python frontend |

## Hugging Face integration (inherited)

| Variable | Default | Purpose |
|---|---|---|
| `HF_HOME` | `~/.cache/huggingface` | Canonical HF root. **Preferred pre-seed target.** |
| `HF_HUB_CACHE` | `$HF_HOME/hub` | Model cache subdir |
| `TRANSFORMERS_CACHE` | `$HF_HOME/hub` | **Deprecated alias** for `HF_HUB_CACHE`; emits FutureWarning |
| `HUGGINGFACE_HUB_CACHE` | unset | Explicit override; wins over `HF_HUB_CACHE` |
| `HF_ENDPOINT` | `https://huggingface.co` | Redirect target for all HF API calls. **No trailing slash.** |
| `HF_TOKEN` | unset | Gated-repo access token; required even offline for gated models (issue #9255) |
| `HUGGING_FACE_HUB_TOKEN` | unset | Older alias for `HF_TOKEN`; both read |
| `HF_HUB_OFFLINE` | `0` | Set `1` for fully offline operation |
| `TRANSFORMERS_OFFLINE` | `0` | Parallel flag; some transformers paths honor only this |

## vLLM-specific model source

| Variable | Default | Purpose |
|---|---|---|
| `VLLM_USE_MODELSCOPE` | `false` | Route model downloads to ModelScope (`modelscope.cn`); repo-id LoRA adapters too from v0.15.0 |
| `VLLM_LORA_RESOLVER_CACHE_DIR` | `None` | Dir where resolved LoRA adapters are kept |
| `VLLM_LORA_RESOLVER_HF_REPO_LIST` | `None` | Comma-separated whitelist of HF repos for LoRA; air-gap hardening |

## Telemetry (disable in air-gap)

| Variable | Default | Purpose |
|---|---|---|
| `VLLM_USAGE_STATS_SERVER` | `https://stats.vllm.ai` | Phone-home endpoint |
| `VLLM_NO_USAGE_STATS` | `0` | Set `1` to disable; `true` is ignored |
| `VLLM_DO_NOT_TRACK` | `0` | Set `1` to disable; `true` is ignored |
| `DO_NOT_TRACK` | `0` | `dnt.sh` standard; also honoured |
| `VLLM_USAGE_SOURCE` | `production` | Free-form tag in the payload |

Belt-and-braces: set **both** `VLLM_NO_USAGE_STATS=1` and `VLLM_DO_NOT_TRACK=1` (literal `1`), or simply `touch $HOME/.config/vllm/do_not_track`.

## Logging & debug

| Variable | Default | Purpose |
|---|---|---|
| `VLLM_LOGGING_LEVEL` | `INFO` | Verbosity; v0.31.0+ `--log-level` overrides it |
| `VLLM_LOGGING_PREFIX` | `""` | Prepended to every line — useful for multi-replica log grep |
| `VLLM_LOGGING_COLOR` | `auto` | Set `0` when piping to files |
| `VLLM_LOGGING_STREAM` | `ext://sys.stdout` | Target stream |
| `VLLM_LOGGING_CONFIG_PATH` | unset | Path to a JSON `dictConfig`; v0.31.0+ default for `--logging-config.pylogging_config_file` |
| `VLLM_CONFIGURE_LOGGING` | `1` | Set `0` if the embedding host app owns logging config; v0.31.0+ default for `--logging-config.configure_logging` |
| `VLLM_REQUEST_BODY_LOG_LEVEL` | `DEBUG` | v0.33.0+: level at which `--enable-log-requests` logs the request JSON body; an invalid level name disables body logging with one warning |
| `VLLM_LOG_STATS_INTERVAL` | `10.0` (s) | Perf-stats cadence. A value ≤ 0 falls back to 10 s — to stop stats logging use `--disable-log-stats` |
| `VLLM_TRACE_FUNCTION` | `0` | Function-level tracing; very noisy, use only when debugging |

## Compile / kernel tuning

| Variable | Default | Purpose |
|---|---|---|
| `VLLM_DISABLE_COMPILE_CACHE` | `0` | `1` forces a rebuild of torch.compile artifacts |
| `VLLM_COMPILE_ON_ONE_RANK` | `0` | v0.34.0+: `1` compiles so the cache is reusable on any device index (e.g. across `--device-ids`). Needs torch ≥ 2.14 on CUDA, ROCm or XPU, else stays off. Not yet compatible with `use_inductor_graph_partition` or `debug_dump_path`. The v0.34.0 release notes say "on by default"; the code default is off |
| `VLLM_USE_AOT_COMPILE` | **on** (see below) | Ahead-of-time compile path |
| `VLLM_USE_MEGA_AOT_ARTIFACT` | **on** (see below) | Single-file precompiled bundle |
| `VLLM_TRITON_USE_TD` | unset (auto) | Tri-state override for the Triton tensor-descriptor path — unset lets the backend auto-select (currently XPU only), `1` forces on, `0` off. Renamed from `VLLM_TRITON_ATTN_USE_TD`, which is now warn-and-ignore ([PR #42436](https://github.com/vllm-project/vllm/pull/42436)) |
| `VLLM_TARGET_DEVICE` | `cuda` | `cuda` / `cpu` / `tpu` / `xpu` / `rocm` |
| `VLLM_MAIN_CUDA_VERSION` | `13.2` | CUDA version of precompiled wheels (13.2 from v0.35.0; 13.0 at v0.33.0 – v0.34.0, 12.9 before; follows PyTorch, overridable) |
| `VLLM_STRICT_QUANT_SCHEME` | `0` | v0.35.0+: `1` fails startup instead of warning when a kernel would run a different activation quantization than the checkpoint requests (e.g. Marlin running FP8 W8A8 layers as W8A16) |
| `VLLM_USE_DEEP_GEMM` | `1` on Hopper+ | Enable DeepGEMM FP8 kernel path. See `vllm-nvidia-hardware` → `gemm-backends.md` |
| `VLLM_USE_DEEP_GEMM_E8M0` | `1` | Pack FP8 scales as E8M0 (Hopper FP8 E4M3 only — faster, tiny accuracy cost); set `0` to opt out |
| `DG_JIT_CACHE_DIR` | `~/.cache/deep_gemm` | DeepGEMM JIT kernel cache. **Mount as PVC** — avoids per-pod warm-up tax (200-800 ms/shape) |

**The two AOT vars are opt-*out* on any current image.** Their defaults are
computed: `VLLM_USE_AOT_COMPILE` is on when the compile cache is enabled;
`VLLM_USE_MEGA_AOT_ARTIFACT` is on when AOT compile is on. Through v0.34.0 each also
needed torch ≥ 2.10 / ≥ 2.12; v0.35.0 dropped those gates, and vLLM pins
`torch==2.13.0` from v0.27.0 and `torch==2.14.0` at v0.33.0 – v0.35.0, so
both hold out of the box — set them to `0` to disable. `VLLM_DISABLE_COMPILE_CACHE=1`
also turns AOT compile off, and the mega-artifact with it. Triton has no direct pin
to grep for; it arrives through torch.

## Experimental / safety overrides (footguns)

| Variable | Default | Effect | Why it's dangerous |
|---|---|---|---|
| `VLLM_ALLOW_LONG_MAX_MODEL_LEN` | `0` | Set `1` to bypass `max_position_embeddings` sanity check | Usually indicates wrong rope scaling config; silent quality degradation |
| `VLLM_ALLOW_INSECURE_SERIALIZATION` | `0` | Permits unsafe serialization formats on RPC wire | Code execution risk; never in multi-tenant |
| `VLLM_SKIP_P2P_CHECK` | `1` | Default trusts the driver's P2P report. Set `0` to make vLLM test GPU peer access itself | Leave at `1` unless custom all-reduce hangs (seen with 535-series drivers) — then set `0` |

## Table lookup tips

- To dump the full current list from a running deployment: `python -c "import vllm.envs; print('\n'.join(v for v in dir(vllm.envs) if v.startswith('VLLM_')))"`
- To check the current *resolved* value: `python -c "import vllm.envs as e; print(e.VLLM_CACHE_ROOT)"`
- vLLM's env var introspection module: `vllm/envs.py` (direct grep is fastest; the file grows release-over-release)
