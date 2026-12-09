# vLLM configuration troubleshooting

Load when a configuration doesn't behave as intended — values aren't being applied, startup fails with obscure errors, or runtime behaviour doesn't match the config file.

## Table of contents
- [My config values aren't being applied](#my-config-values-arent-being-applied)
- [Startup failures](#startup-failures)
- [Runtime behaviour mismatches](#runtime-behaviour-mismatches)
- [Kubernetes / containerized issues](#kubernetes--containerized-issues)
- [Verifying effective config](#verifying-effective-config)

## My config values aren't being applied

### CLI arg silently overrides the YAML

This is usually intentional but surprising. Precedence is **CLI > YAML > defaults**. Positional args also win.

```bash
vllm serve /local/path --config prod.yaml
# /local/path is used; prod.yaml's `model:` is ignored
```

Fix: either drop the positional, or remove `model:` from the YAML to make intent explicit.

### Env var set but YAML also sets the same key

The YAML wins over env vars for engine-arg-space variables (env vars here are `VLLM_*` that mirror engine args, which is rare). Library-layer env vars (`HF_HUB_OFFLINE`, `HF_ENDPOINT`) always apply regardless.

### Boolean flag not being parsed

YAML is strict: `true`/`false` only. Don't use `yes`/`no`/`on`/`off`. Missing key = default (usually false).

```yaml
# wrong
enable-prefix-caching: yes
# right
enable-prefix-caching: true
```

### Nested dict not reaching the target

`speculative-config`, `compilation-config`, `kv-transfer-config` take dict values that get JSON-serialized. On a parse error, try writing the dict explicitly:

```yaml
# easier to debug
kv-transfer-config: '{"kv_connector":"NixlConnector","kv_role":"kv_producer"}'
```

### Older vLLM versions

- Key-order bug (#8947) on pre-v0.10.1: if `served-model-name` is last in YAML, parsing fails. Move it up or upgrade to v0.10.1+.
- Pre-v0.10: boolean handling inconsistent; upgrade.

## Startup failures

### `ValueError: max_model_len (X) is greater than max_position_embeddings`

The model's `config.json` says one thing; the request is for more. Two cases:
1. **Rope scaling was applied post-training** but isn't declared in `config.json`. Fix: set `VLLM_ALLOW_LONG_MAX_MODEL_LEN=1` **if and only if** rope scaling has been verified to be baked into the checkpoint.
2. **You're just asking for more context than the model supports.** Reduce `--max-model-len`.

**v0.30.0+: derived `max_model_len` drops for YaRN-family checkpoints on upgrade** (#56446, `vllm/config/model.py`). vLLM's `_get_and_verify_max_len` no longer re-multiplies `max_position_embeddings` by `factor` for `rope_type` in `yarn`, `deepseek_yarn`, or `deepseek_llama_scaling` — Transformers already applies the scaling once, so vLLM was doubling it. If a deploy pinned `--max-model-len` to the old (inflated) derived value, upgrading to v0.30.0 without also re-checking that value now fails with this error instead of a silent over-count. Read the new derived length from a v0.30.0 startup log rather than reusing a pre-upgrade config.

### `Cannot load model with a custom module without trust_remote_code=True`

The model's `config.json` has `auto_map` pointing at `modeling_*.py`. Two options:
1. Add `--trust-remote-code` (supply-chain decision — treats the model dir as executable code)
2. Use a model with a built-in vLLM architecture (check `vllm/model_executor/models/__init__.py`)

### `OSError: [Errno ...] Cannot connect to huggingface.co`

You're not fully offline. Set both:
```bash
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
```
If it still happens, `strace` to find the culprit (see `air-gapped.md`).

### OOM during model load with TP>1

- `gpu-memory-utilization` is **per-rank**, so setting 0.9 on 8 ranks uses 90% of each GPU — that's correct.
- Different footgun: `cpu-offload-gb` is total across TP, so setting too high can exhaust host RAM.
- Different footgun: `kv-offloading-size` is total across TP (opposite of SGLang which is per-rank).

### `AssertionError: <VAR> is not set` — distributed init

Usually `VLLM_HOST_IP` isn't set on a multi-node deployment and auto-detect picked a wrong interface. Set explicitly in the pod env; must be the IP on the interface that workers actually use (not the API-facing interface).

### Engine startup timeout (`VLLM_ENGINE_READY_TIMEOUT_S`)

Default is 600s. Large models (70B+) on slow storage (shared NFS, un-warmed OCI layers) can exceed this. Increase:
```bash
export VLLM_ENGINE_READY_TIMEOUT_S=1800
```
If the issue is torch.compile, persist `VLLM_CACHE_ROOT` to amortize across restarts.

## Runtime behaviour mismatches

### Prefix cache doesn't seem to hit

Verify three things:
1. `enable-prefix-caching: true` is set (it is **not** on by default pre-v0.19; is default on v1 engine)
2. Requests actually share prefixes — check with `curl -s http://localhost:8000/metrics | grep prefix_cache`
3. `block-size` is consistent across runs (unset resolves to 64 from v0.34.0, 16 before, or a backend's preferred size; changing it invalidates cache — an upgrade across v0.34.0 changes it)

### Tokenizer mismatch silently returning wrong token counts

`--tokenizer` defaults to `--model`. If they differ — common when serving via a local path but benching with an HF ID — token counts diverge. Always pass both explicitly.

### Chat template behaviour unexpected

- Check `chat_template.jinja` file in the model dir
- Render a request without generating: `POST /v1/chat/completions/render` with the chat body (v0.30.0+ needs `--enable-scale-out`, which `VLLM_SERVER_DEV_MODE=1` turns on from v0.35.0); or read the raw `tokenizer_config.json`
- To override: `--chat-template /path/to/template.jinja`

### `--reasoning-parser` / `--tool-call-parser` not firing

Server args only, not engine args. Must be on the `vllm serve` CLI, not in engine-args YAML sections. Check `endpoint-type`-style FrontendArgs in the config file block.

### LoRA adapter loads from HF despite `VLLM_USE_MODELSCOPE=true`

Below v0.15.0 the LoRA path ignores the flag. Upgrade to v0.15.0+, or download the adapter and pass `--lora-modules name=/local/path`.

### `--kv-cache-memory-bytes 0` sizes the cache automatically (reported on v0.34.0, unchanged in v0.35.0)

[#72631](https://github.com/vllm-project/vllm/issues/72631), open as of 2026-12-09: `0` is treated like unset (KV cache sized from free memory), and a negative value passes validation and fails only after the weights load, with advice to raise a utilization setting that this path ignores. Pass a positive byte count or leave the flag out. Fix PRs [PR #72651](https://github.com/vllm-project/vllm/pull/72651) and [PR #72662](https://github.com/vllm-project/vllm/pull/72662) (reject non-positive values at config time) are open; #72651 applies cleanly to the v0.35.0 tag.

### `max-num-seqs` seems ignored

Check `max-num-batched-tokens` — it's often the actual constraint. If `max-num-batched-tokens` is too low (default auto-sizes from `max-model-len`), the scheduler won't pack as many sequences as `max-num-seqs` allows.

## Kubernetes / containerized issues

### Service name collision

Symptom: startup fails with `ValueError: VLLM_PORT 'tcp://10.x.x.x:8000' appears to be a URI`. A Service named `vllm` makes Kubernetes inject `VLLM_PORT=tcp://<cluster-ip>:<port>` (plus `VLLM_SERVICE_HOST`, `VLLM_SERVICE_PORT`, `VLLM_PORT_<n>_TCP*`) into every pod started in the namespace after it. Rename the Service without a `vllm` prefix (`inference`, `llm-api`), or set `enableServiceLinks: false` in the pod spec. `vllm-api` still injects `VLLM_API_*` names: vLLM logs `Unknown vLLM environment variable detected` and raises under `--fail-on-environ-validation`.

Verify in the pod:
```bash
kubectl exec <pod> -- env | grep VLLM_ | sort
```

### Torch compile cache cold on every pod restart

`VLLM_CACHE_ROOT` defaults to `~/.cache/vllm`, which is ephemeral in most pod images. Mount a PVC or use a shared NFS path:

```yaml
volumeMounts:
  - name: vllm-cache
    mountPath: /root/.cache/vllm
volumes:
  - name: vllm-cache
    persistentVolumeClaim:
      claimName: vllm-compile-cache
```

Make sure the PVC has enough space — per-model-shape compile artifacts can add up to several GiB.

### `/dev/shm` too small

Not NCCL — vLLM's own `MessageQueue` allocates a POSIX shared-memory ring buffer
in `/dev/shm` whenever TP ≥ 2 (≈ 160 MiB under `vllm serve`: `VLLM_MQ_MAX_CHUNK_BYTES_MB`,
default 16, × 10 chunks). tmpfs
allocation is **lazy**, so `SharedMemory(create=True, ...)` succeeds on a 64 MB
`/dev/shm` and the pages only fault in later, under load — at which point the
worker takes an uncatchable `SIGBUS` and the operator sees an opaque
`EngineDeadError: EngineCore encountered an issue`. The classic shape is a
server that starts fine and serves text, then dies once multimodal requests
start broadcasting image payloads to the TP workers.

**From v0.27.0 this fails fast** with `RuntimeError: Insufficient space in /dev/shm …`
(required and free MiB follow) at buffer-creation time instead of a later `SIGBUS` ([PR #48879](https://github.com/vllm-project/vllm/pull/48879),
merged 2026-07-27). On older images the `EngineDeadError` is the only symptom, so
size `/dev/shm` before believing the error message.

`--enable-shm-tensor-arena` (v0.32.0) reserves more `/dev/shm` slots for multimodal
tensors. It is **off** by default in the v0.32.0 code (`ParallelConfig`), although
the release notes call it on. Size `/dev/shm` for it only when the flag is set.

Docker: `--ipc=host` or `--shm-size=10g`
Kubernetes:
```yaml
volumes:
  - name: shm
    emptyDir: {medium: Memory, sizeLimit: 10Gi}
volumeMounts:
  - {name: shm, mountPath: /dev/shm}
```

### GPU visible but kernels fail

Usually nvidia-container-toolkit missing or driver/CUDA mismatch. Diagnose inside the container:
```bash
nvidia-smi  # should show GPUs
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.device_count())"
```

### Secrets inlined into YAML ConfigMap

Don't do this. YAML config doesn't support env substitution; put secrets in env via Secret, not in the YAML. API keys, HF tokens, and ssl-keyfile paths should be env vars or mounted Secret paths.

## Verifying effective config

The only authoritative "what's the engine actually running with" signals. `vllm:cache_config_info` is missing under `VLLM_USE_RUST_FRONTEND=1` through v0.33.0 (exported from v0.34.0) — use the startup log there.

```bash
# 1. Model ID the server loaded
curl -s http://localhost:8000/v1/models | jq '.data[].id'

# 2. Prometheus — CacheConfig as labels on one gauge (block_size, cache_dtype,
#    gpu_memory_utilization, enable_prefix_caching, num_gpu_blocks, ...).
#    v0.34.0+: gpu_memory_utilization="None" means unset; read enable_extensible_kv_cache
#    ("True" → effective 1.0, "False" → 0.92)
curl -s http://localhost:8000/metrics | grep -E '^vllm:cache_config_info|^vllm:prefix_cache'

# 3. Startup log — printed once at boot, so read the head, not --tail
kubectl logs "$POD" | grep -E 'non-default args:|with config:'

# 4. Dev endpoint: full resolved VllmConfig + every VLLM_* value the server sees.
#    Unauthenticated even with --api-key — never enable on a reachable server
VLLM_SERVER_DEV_MODE=1 vllm serve ...
curl -s 'http://localhost:8000/server_info?config_format=json' | jq '.vllm_config, .vllm_env'
```

`scripts/check-config.sh [BASE_URL]` runs signals 1–2 and flags env footguns; exit 0 clean, 1 a check failed, 2 warnings only.

## What to include in a bug report

If config behaviour is genuinely unexpected (not covered above):

1. vLLM version: `pip show vllm | grep Version`
2. Full `vllm serve` command
3. `--config FILE.yaml` contents
4. Full env vars dump (redact tokens): `env | grep -E '^(VLLM_|HF_|TRANSFORMERS_)' | sort`
5. First 200 lines of startup log
6. `curl -s http://localhost:8000/v1/models`
7. `uname -a` + GPU model
8. Whether air-gapped and which pattern (A/B/C from `air-gapped.md`)
