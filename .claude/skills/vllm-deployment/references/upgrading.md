# Upgrading a deployment through v0.35.0

Upstream is at **v0.35.0** (2026-12-08). Changes since v0.28.0 that affect a
deployment manifest or its rollout plan:

- **Images move to Python 3.14 and CUDA 13.2.1** (#68457, #55387, v0.35.0).
  Anything built for Python 3.12 and mounted into or installed over the image
  (custom `site-packages`, compiled extensions, a plugin wheel) breaks: rebuild it
  for 3.14. The node driver must be R580 or newer, NVIDIA's minimum for the CUDA
  13.x family.
- **Removed in v0.35.0: delete from `args:`.** `--mamba-cache-mode` (#63830),
  `--disable-cascade-attn` (#68789) and `--log-config-file` (#67679; put
  `pylogging_config_file` inside `--logging-config` instead). The `lm-format-enforcer`
  structured-output backend (#69564), Mamba1 models (Jamba, Falcon-Mamba,
  `MambaForCausalLM`) with the `jamba` tool parser (#68177), DBRX, TeleChat2/3,
  TeleFLM, OpenPangu-VL and `JinaEmbeddingsV5Model` are gone too: serving them
  needs a v0.34.0 or older tag.
- **Embedding and `lm_head` LoRA are opt-in** (#69354, v0.35.0): add
  `--enable-lora-embedding-modules` to keep serving adapters that target them.
- **`--root-path` with `--api-key`:** before v0.35.0 (#52794) prefix matching in
  the auth middleware could let a request skip the key check. Upgrade, or
  authenticate at the ingress as well.
- **Leave `--gpu-memory-utilization` unset** (#56492, v0.34.0). The KV cache is
  sized from the memory actually free after warmup (extensible KV cache, default
  on CUDA and ROCm) and the unset value resolves to 1.0. Set it only when
  something else shares the GPU, e.g. two engines on one device. Opt out of the
  sizing with `--no-enable-extensible-kv-cache`; the unset default is then 0.92.
  The feature turns itself off for some KV connectors (a connector that shares
  the cache over legacy CUDA IPC, such as LMCache MP, and NIXL, Mooncake or
  MoRI-IO on ROCm). Remove inherited `0.85`/`0.9` values from manifests.
- **Default `--block-size` is 64** (was 16; #63231, v0.34.0). ROCm paged
  attention keeps 16 and an explicit `--block-size` wins. Pass `--block-size 16` to
  keep the old layout (e.g. while prefill and decode pools run different tags).
- **Model Runner V1 is removed** (#63373, v0.34.0). `VLLM_USE_V2_MODEL_RUNNER`
  set to anything but `1` aborts startup (`1` only logs that it is redundant);
  delete it from manifests. Features that fell back to V1 (e.g. `--enable-dbo`)
  now run on V2.
- **A removed env var fails or does nothing.** `VLLM_MARLIN_INPUT_DTYPE` aborts
  startup (use `--quantization humming` with `VLLM_HUMMING_INPUT_QUANT_CONFIG`).
  Any other unknown `VLLM_*` variable, such as the Ray and scale-out names below,
  only logs `Unknown vLLM environment variable detected`.
- **No `-rocm72` images from v0.34.0** (#61939): ROCm images are ROCm 10.0 in v0.34.0
  and ROCm 10.1 from v0.35.0 (#62536; `vllm/vllm-openai-rocm:v0.35.0`, aliases
  `vllm/vllm:v0.35.0-rocm` and `-rocm101`), Python 3.14 only, `rocm-smi_lib` removed.
- **`huggingface_hub >= 2.0.0`** (with `tokenizers >= 0.23.3`) from v0.34.0
  (#64779): a derived image that pins `huggingface_hub<2` conflicts with it.
  v0.35.0 also caps `transformers < 5.26.0`.
- **No CUDA 12.9 image from v0.33.0** (#62575): a manifest pinned to a `-cu129` or
  `-ubuntu2404` tag has no v0.33.0, v0.34.0 or v0.35.0 tag to roll to and fails with
  `ImagePullBackOff`. Switch to the plain tag once the node driver supports
  CUDA 13 (R580+); otherwise hold at `v0.32.0-cu129`.
- **Ray tuning env vars are removed** (#61712, #62228, v0.33.0):
  `VLLM_USE_RAY_COMPILED_DAG_CHANNEL_TYPE`, `VLLM_USE_RAY_COMPILED_DAG_OVERLAP_COMM`,
  `VLLM_USE_RAY_WRAPPED_PP_COMM` and `VLLM_USE_RAY_V2_EXECUTOR_BACKEND` went with
  the legacy compiled-graph executor. A manifest still setting them has no
  effect; `--distributed-executor-backend ray` always runs `RayExecutorV2`.
- **`NixlConnector` requires NIXL ≥ 1.5** from v0.33.0 — `references/disagg.md`.
- **CORS is closed by default** (#61009, v0.32.0): `--allowed-origins` now
  defaults to `[]`, so a browser front end calling vLLM directly gets CORS
  errors after the upgrade. Set `--allowed-origins '["https://ui.example"]'`;
  server-to-server clients are unaffected.
- **`--enforce-eager` also disables JIT kernel warmup** from v0.31.0 (#58197)
  unless fault tolerance is on — the first requests pay the kernel JIT instead
  of the boot. See `references/pod-shape.md` §Serve-args review.
- **Fast Start daemon is launched with `vllm preload`** and supports DP and PP
  from v0.31.0/v0.32.0 — `references/pod-shape.md` §Fast Start.
- **Scale-out endpoints (`/render`, `/derender`, `/inference/v1/generate`) are
  opt-in on plain `vllm serve`.** Pass `--enable-scale-out` (from v0.35.0 its
  default follows `VLLM_SERVER_DEV_MODE`, #66478); the old
  `VLLM_ENABLE_SCALE_OUT_ENDPOINTS` env var is removed, so a manifest still
  setting it has no effect (#54579, #55176, v0.30.0). `vllm launch
  render` and `vllm serve --tokens-only` still register their endpoints
  unconditionally.
- **`python -m vllm.entrypoints.grpc_server` is deprecated** in favour of
  `vllm serve --grpc` (#56746, v0.30.0; removal in v0.37.0, #66688) — same fix as
  the api_server line below if a container `command:` still spells the module form.
- **YaRN-scaled `max_model_len` can drop on upgrade.** vLLM stops
  re-multiplying an already-scaled `max_position_embeddings` by `factor` for
  yarn-family rope types (#56446, v0.30.0); a manifest with a hardcoded
  `--max-model-len` derived from the old (inflated) value needs recomputing,
  not carrying forward.
- **`python -m vllm.entrypoints.openai.api_server` is deprecated** in favour of
  `vllm serve` (#52131, v0.29.0; removal in v0.37.0, #66688), and
  `python -m vllm.entrypoints.openai.run_batch` in favour of `vllm run_batch`. If a
  container `command:` still spells a module form, change it now. `--quantization
  torchao` is deprecated for the same release (#69066).
- **FlashInfer all-reduce is on by default** for TP CUDA groups (#52998,
  v0.29.0). Opt out with `VLLM_ALLREDUCE_USE_FLASHINFER=0` to keep collective
  behaviour pinned across the upgrade.
- **New admission-control flags** `--max-num-queued-reqs` and
  `--max-num-queued-tokens` (#49445, v0.29.0) give queue-depth limits that
  previously had to be approximated with autoscaling thresholds.

Do not read v0.28.0's "`max_num_batched_tokens` raised from 8192 to 16384" as a
change to the `vllm serve` default — it is not. See `vllm-performance-tuning` for
the entrypoint-gated table; on H100/H200 `vllm serve` still starts at 8192.
