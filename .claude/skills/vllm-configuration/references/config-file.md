# YAML config file — full schema

Load when building or debugging a `--config` file. vLLM parses YAML via `FlexibleArgumentParser.load_config_file` (in `vllm/utils/argparse_utils.py`). Every CLI flag has a YAML equivalent; the parser converts YAML keys to `--kebab-case` CLI args internally.

## How parsing works

- **Scalar** (`port: 8000`) → appended as `--port 8000`
- **Boolean** (`enable-prefix-caching: true`) → `--enable-prefix-caching`; `false` → `--no-enable-prefix-caching` when a `--no-` form exists, otherwise omitted
- **`enable-x` / `disable-x` pairs** — v0.33.0+ accepts the opposite spelling of every boolean `enable-…` / `disable-…` flag (`disable-prefix-caching: true` ≡ `enable-prefix-caching: false`). v0.32.0 and older reject the invented spelling: keep `key: false` in a config shared across versions
- **List** (`served-model-name: ["a", "b"]`) → `--served-model-name a b` (one flag, items as separate argv)
- **JSON-typed lists** — `allowed-origins`, `allowed-methods`, `allowed-headers` run `json.loads` on one argv, so a YAML sequence fails with `invalid loads value`. Write a quoted JSON string: `allowed-origins: '["https://app.example.com"]'`
- **Dict / nested map** (`speculative-config: {model: ..., num_speculative_tokens: 3}`) → JSON-serialized: `--speculative-config '{"model":"...","num_speculative_tokens":3}'`

Keys accept either `hyphen-case` or `snake_case` — matches whichever argparse exposes.

**`key: null` (or an empty value) is not "unset" for every key.** The parser emits `--key None`, and only keys whose config type includes `None` map that back to unset. For `tokenizer`, `max-model-len`, `block-size`, `max-num-batched-tokens`, `max-num-seqs`, `enable-chunked-prefill`, `enable-extensible-kv-cache` and `allowed-local-media-path` the type has no `None`, so omit the key (they appear commented out in the catalog below). Upstream issue #68619 (open) reports `tokenizer: null` becoming a tokenizer named `None`. Configs rendered from Helm or Jinja templates must drop unset keys, not leave them empty.

## Precedence

**CLI args > YAML > library defaults.** Env vars (`VLLM_*`) are read separately and do not participate directly in this chain; they gate behaviour at the library layer.

Positional args beat YAML keys of the same name:
```bash
vllm serve /local/path --config prod.yaml
# uses /local/path, NOT whatever `model:` says in prod.yaml
```

## Section catalog

Config groups under the engine are:

### ModelConfig
```yaml
model: meta-llama/Llama-3.1-70B-Instruct
# tokenizer:                       # omit to use the model's tokenizer
tokenizer-mode: auto                # auto | hf | mistral | model-specific modes; `slow` removed at v0.31.0
revision: null                      # or a commit SHA / tag
tokenizer-revision: null
code-revision: null                 # for trust-remote-code modules
trust-remote-code: false
dtype: auto                         # auto | half | bfloat16 | float | float32 | ...
# max-model-len:                    # omit to use config.json max_position_embeddings; a number or `auto`
quantization: null                  # awq | gptq | fp8 | compressed-tensors | modelopt | ...
                                    # full list: `vllm-quantization` skill; `bitsandbytes`
                                    # is out-of-tree from v0.28.0 and `squeezellm` is gone
served-model-name: null             # name surfaced at /v1/models
chat-template: null
# allowed-local-media-path:         # omit unless serving file:// image URIs; a directory path
```

### LoadConfig
```yaml
load-format: auto                   # auto | safetensors | pt | dummy | runai_streamer | tensorizer
download-dir: null                  # where HF cache lands
ignore-patterns: ["original/**/*"]  # glob patterns to skip in snapshot_download
model-loader-extra-config: null     # backend-specific dict (runai-streamer tuning)
```

### CacheConfig
```yaml
# block-size:                      # omit: unset → 64 from v0.34.0 (16 before); a backend's preferred size overrides it (ROCm paged attention: 16)
gpu-memory-utilization: null        # v0.34.0+: unset = 1.0 with the extensible KV cache, 0.92 without; leave unset on CUDA/ROCm
# enable-extensible-kv-cache:      # omit: unset = on where supported (CUDA, ROCm, v0.34.0+); sizes the KV cache from memory free after warmup
cpu-offload-gb: 0                   # GiB for weights CPU offload (NOT KV); lives on UVAOffloadConfig
kv-cache-dtype: auto                # auto | fp8 | fp8_e4m3 | fp8_e5m2
enable-prefix-caching: true         # default ON
prefix-caching-hash-algo: sha256    # sha256 | sha256_cbor | xxhash | xxhash_cbor (xxhash needs the `xxhash` package)
num-gpu-blocks-override: null       # force exact block count
```

### ParallelConfig
```yaml
tensor-parallel-size: 1
pipeline-parallel-size: 1
data-parallel-size: 1
distributed-executor-backend: null  # mp | ray | external_launcher
ray-workers-use-nsight: false
```

### SchedulerConfig
```yaml
# max-num-batched-tokens:          # omit → usage-context default (see note)
# max-num-seqs:                    # omit → usage-context default (see note)
max-num-scheduled-tokens: null      # ≤ max-num-batched-tokens; spec-dec appends beyond it
max-num-active-seqs: null           # v0.31.0+; ≤ max-num-seqs; caps RUNNING admission without shrinking CUDA-graph capacity
max-num-queued-reqs: null           # in-flight (waiting + running) requests across all DP ranks; over the cap → HTTP 503. null = unbounded
max-num-queued-tokens: null         # prompt tokens in prefill across all DP ranks; over the cap → HTTP 503
async-scheduling-depth: 2           # v0.35.0+; ≥ 2; steps in flight under async scheduling, raise for low-batch decode across nodes with spec-dec
long-prefill-token-threshold: 0     # 0 disables the long-prompt cap
# enable-chunked-prefill:          # omit → auto-enabled where the model supports it
scheduler-reserve-full-isl: true    # admit only if the full ISL fits in KV — anti-thrash
watermark: 0.0                      # fraction of KV blocks kept free on admission
prefill-schedule-interval: 1        # DP: admit prefills every N steps, aligned across ranks
stream-interval: 1                  # SSE token batching; also a per-request sampling param
scheduling-policy: fcfs             # fcfs | priority
```

**Unset does not mean a fixed number.** `max-num-batched-tokens` / `max-num-seqs`
are filled in by `EngineArgs` from the *usage context* and the device. For
`vllm serve`: ≥160 GiB (B200/B300) → **16384 / 1024** (v0.28.0+); ≥70 GiB and
not an A100 → **8192 / 1024**; anything else → **2048 / 256**. From v0.33.0 a
GB10 (DGX Spark) also takes the low tier despite its memory. The `SchedulerConfig` class defaults
(2048 / 128) are test conveniences and are not what a server runs with.

### LoRAConfig
```yaml
enable-lora: false
max-loras: 1
max-lora-rank: 16
max-cpu-loras: null
lora-dtype: auto
fully-sharded-loras: false
lora-modules:
  - name: sql-adapter
    path: /models/lora/sql
  - name: summarization
    path: /models/lora/summary
```

### SpeculativeConfig (nested dict)
```yaml
speculative-config:
  model: nvidia/Llama-3.1-70B-Instruct-Eagle3
  num_speculative_tokens: 3
  draft_tensor_parallel_size: 1
  quantization: null                # draft-model quantization
```

### ObservabilityConfig
```yaml
otlp-traces-endpoint: null          # OTLP/HTTP endpoint for traces
collect-detailed-traces: null       # model | worker | all
disable-log-stats: false
```

### LoggingConfig (v0.31.0+)
```yaml
logging-config:
  log_level: INFO                   # default from VLLM_LOGGING_LEVEL
  formatter: json                   # text | json
log-level: INFO                     # shortcut; overrides logging-config.log_level
```

`log-config-file` was removed in v0.35.0 (#67679) — argparse rejects it; use `logging-config: {pylogging_config_file: /path.json}` (default from `VLLM_LOGGING_CONFIG_PATH`).

Request logging is opt-**in**: `enable-log-requests: true`. `disable-log-requests`
is rejected through v0.32.0; from v0.33.0 it parses again and means "off", the default.

### FrontendArgs (server-only, `vllm serve` layer)
```yaml
host: 0.0.0.0
port: 8000
uds: null                           # Unix domain socket path
api-key: null                       # or a list
allow-credentials: false
allowed-origins: '[]'                # v0.32.0+ default: no cross-origin access (was ["*"])
allowed-methods: '["*"]'
allowed-headers: '["*"]'
ssl-keyfile: null
ssl-certfile: null
ssl-ca-certs: null
ssl-cert-reqs: 0
root-path: null                     # for reverse-proxy URL prefix
middleware: []
uvicorn-log-level: info
enable-log-requests: false          # opt-in per-request logging
enable-auto-tool-choice: false
tool-call-parser: null              # hermes | mistral | llama3_json | pythonic | ...
reasoning-parser: null              # deepseek_r1 | qwen3 | granite | ...
enable-offline-docs: false          # serve docs locally (air-gap friendly)
```

### KV transfer / offload (composite config)
```yaml
# Single backend
kv-transfer-config:
  kv_connector: NixlConnector
  kv_role: kv_producer
  kv_buffer_device: cuda

# Multi-backend via MultiConnector
kv-transfer-config:
  kv_connector: MultiConnector
  kv_connector_extra_config:
    connectors:
      - kv_connector: NixlConnector
        kv_role: kv_producer
      - kv_connector: LMCacheConnectorV1
        kv_role: kv_both

# Native CPU offload (v0.11.1+)
kv-offloading-backend: native
kv-offloading-size: 800            # TOTAL across all TP ranks, in GiB
```

See the sibling `vllm-caching` skill for the full KV offload / tiered caching configuration.

## Full production example

```yaml
# prod-llama70b.yaml
# 8x H200, TP=8, prefix caching, CPU offload KV, usage stats disabled

model: /mnt/models/Llama-3.1-70B-Instruct
served-model-name: llama-70b
dtype: bfloat16
tensor-parallel-size: 8
max-model-len: 32768
trust-remote-code: false

# Memory (gpu-memory-utilization left unset: v0.34.0+ sizes the KV cache from free memory)
kv-cache-dtype: auto
enable-prefix-caching: true
kv-offloading-backend: native
kv-offloading-size: 1600            # 1.6 TB total across TP=8 ranks

# Scheduler
max-num-batched-tokens: 32768
max-num-seqs: 512
enable-chunked-prefill: true

# Server
host: 0.0.0.0
port: 8000
api-key: "${VLLM_API_KEY}"          # env var substitution NOT supported; see note
allowed-origins: '["https://app.example.com"]'   # JSON string, not a YAML list
uvicorn-log-level: info
enable-auto-tool-choice: true
tool-call-parser: llama3_json
```

**Note on env substitution:** vLLM's YAML parser does not do `${VAR}` substitution. For secrets, set them via env (`VLLM_API_KEY=... vllm serve --config prod.yaml`) rather than inlining in YAML.

## Composition patterns

- **Shared base + per-model overlay:** not natively supported (no `include` mechanism). Use `yq merge` or Helm templating upstream of vLLM.
- **Kustomize / Helm charts** often generate the YAML into a ConfigMap, mount it read-only, and pass `--config /etc/vllm/config.yaml`.
- **Start from an upstream recipe** (source tree, v0.28.0+): `python3 tools/recipes/recipe_json_to_vllm_config.py --model <repo-id> --hardware <key>` writes `config.yml` + `env.sh` from recipes.vllm.ai; then `source env.sh && vllm serve --config config.yml`. Needs only PyYAML. Air-gapped: download `https://recipes.vllm.ai/<repo-id>/hw/<key>.json` on a connected host and pass the file path as the argument.
- **Precedence escape:** to override one YAML value at runtime, pass the corresponding CLI flag after `--config`: `vllm serve --config prod.yaml --max-num-seqs 1024`.

## Keys that no longer exist (as of v0.35.0)

A YAML key that vLLM no longer recognises is not ignored — argparse rejects it
and the server refuses to start. Config dataclasses use `extra="forbid"`, so a
stale key inside a nested dict (`speculative-config`, `kv-transfer-config`)
fails validation the same way.

| Removed key | Removed in | Do this instead |
|---|---|---|
| `max-num-partial-prefills`, `max-long-partial-prefills` | v0.27.0, [PR #49244](https://github.com/vllm-project/vllm/pull/49244) | Nothing — these were V0 fields the V1 oracle already rejected, so they could *only* raise `UnsupportedFeatureError`. Use `long-prefill-token-threshold` alone. |
| `preemption-mode`, `scheduler-delay-factor` | [PR #25334](https://github.com/vllm-project/vllm/pull/25334) (merged 2025-09-21) | V1 always recomputes. For KV pressure use `watermark` / `scheduler-reserve-full-isl`. |
| `swap-space` | [PR #36216](https://github.com/vllm-project/vllm/pull/36216) (merged 2026-03-07); warning cleaned up by [#48549](https://github.com/vllm-project/vllm/pull/48549) | Never allocated in V1 (`num_cpu_blocks` is hardcoded 0) — it only ever backed `best_of`. For real CPU KV tiering see `vllm-caching`. |
| `num-scheduler-steps` | V0 removal | V1 has no multi-step scheduling; use `--async-scheduling`. |
| `worker-use-ray` | V0 removal | `distributed-executor-backend: ray` |
| `lora-extra-vocab-size` | V0 removal | Nothing — LoRA vocab extension is gone. |
| `disable-log-requests` | inverted; rejected through v0.32.0, accepted again from v0.33.0 as the opposite of `enable-log-requests` (logging off) | `enable-log-requests: true` to log requests |
| `disable-frontend-multiprocessing` | V0 removal | Nothing — V1 always runs the frontend out-of-process. |
| `enable-mamba-fine-grained-prefix-cache` | v0.31.0, renamed ([PR #57382](https://github.com/vllm-project/vllm/pull/57382)) | `enable-mamba-shared-prefix-checkpoint` |
| `speculative-config.disable_by_batch_size`, `.speculative_model_quantization` | v0.17.0 / v0.8.3 | Drop the first; use `speculative-config.quantization` for the second. |
| `kv-transfer-config.kv_buffer_size`, `.kv_rank`, `.kv_parallel_size`, `.kv_ip`; `ec-transfer-config.ec_rank`, `.ec_parallel_size` | v0.32.0 ([PR #59781](https://github.com/vllm-project/vllm/pull/59781)) | Delete them — old 1P1D connector fields; `kv_port` remains. |
| `speculative-config.method: medusa` / `mlp_speculator` | v0.33.0 ([PR #61701](https://github.com/vllm-project/vllm/pull/61701)) | Another method (`eagle3`, `draft_model`, `ngram`, …) — see `vllm-speculative-decoding`. |
| `log-config-file` | v0.35.0 ([PR #67679](https://github.com/vllm-project/vllm/pull/67679)) | `logging-config: {pylogging_config_file: …}` |
| `mamba-cache-mode` | v0.35.0 ([PR #63830](https://github.com/vllm-project/vllm/pull/63830)) | Nothing — Mamba prefix caching follows `enable-prefix-caching`. |
| `disable-cascade-attn` | v0.35.0 ([PR #68789](https://github.com/vllm-project/vllm/pull/68789)) | Nothing — it had no effect since cascade attention was removed. |
| `speculative-config.method: custom_class` | v0.34.0 ([PR #63373](https://github.com/vllm-project/vllm/pull/63373), Model Runner V1 removal) | A plugin method registered with `register_speculative_method` — see `vllm-speculative-decoding`. |

Still accepted at v0.35.0 but dead — delete on sight:

| Key | Status | Why |
|---|---|---|
| `ir-op-priority` | deprecated (#63371); the warning's "removed in v0.34.0" did not happen, still registered at v0.35.0 | vLLM IR is being removed. |

## Version notes

- Section catalog above re-read key-by-key against tag `v0.35.0`
- YAML config support: stable since v0.5.0
- Nested dict-to-JSON conversion: enhanced in v0.11 to handle `compilation-config`, `speculative-config`, `kv-transfer-config` reliably
- Boolean handling: pre-v0.10 was inconsistent; current parser requires explicit `true`/`false`
- Issue #8947 (key-order bug): fixed in v0.10.1

## References

- Parser: `vllm/utils/argparse_utils.py`, `FlexibleArgumentParser.load_config_file`
- Docs: https://docs.vllm.ai/en/latest/configuration/serve_args/
