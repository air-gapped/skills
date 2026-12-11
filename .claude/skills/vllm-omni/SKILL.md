---
name: vllm-omni
description: |-
  vLLM-Omni output-side multimodal generation — image (FLUX.1/2, Qwen-Image, GLM-Image, BAGEL, SD3.5, HunyuanImage-3.0), video (Wan2.1/2.2, LTX-2, HunyuanVideo-1.5), TTS (Qwen3-TTS, CosyVoice3, Voxtral-TTS), any-to-any omni (Qwen3-Omni, Qwen2.5-Omni, MiMo-Audio) via `vllm serve --omni`. Stage-based disaggregation (OmniConnector + Mooncake + RDMA), `/v1/images/generations`, async+sync `/v1/videos`, `/v1/audio/speech` with voice-upload, PCM16 WebSocket `/v1/realtime`, Ulysses/Ring SP + CFG-parallel, DiT FP8/INT8/GGUF, CUDA/ROCm/NPU/XPU/MUSA matrix, release pitfalls (GLM-Image transformers>=5.0).
when_to_use: |-
  Trigger on any vLLM deployment producing non-text output (image/video/audio) or any-to-any omni model, or model names ending `-Image`/`-TTS`/`-Omni`/`-Video`. Keywords — `vllm serve --omni`, `vllm-omni`, `/v1/images/generations`, `/v1/videos`, `/v1/audio/speech`, `/v1/audio/voices`, `/v1/realtime`, `async_chunk`, `stage_configs_path`, OmniConnector, MooncakeStore, OmniDiffusionSamplingParams, FlowUniPC, TeaCache, Cache-DiT, Sage/Ring/Ulysses, `--ulysses-degree`, `--ring-degree`, Thinker/Talker/Code2Wav, BAGEL, Wan2.2, FLUX.2-klein, ComfyUI bridge, verl RL. Narrow phrasings — "serve Qwen-Image", "Qwen3-Omni streaming audio", "async video job". Also implicit — "deploy image gen", "TTS endpoint", "video gen pipeline", "audit omni", "deploy-memo for {model}-Image/-TTS/-Video". NOT for embeddings/reranking/STT/OCR (→ `vllm-input-modalities`).
---

# vLLM-Omni — output-side multimodal serving

Target: operators who serve image / video / audio / any-to-any generation models with vLLM-Omni, a plugin layer on upstream vLLM. vllm-omni extends upstream vLLM (same CUDA/ROCm/NPU/XPU runtime, same OpenAI-compat API server) to add non-autoregressive DiT models, multi-stage pipeline execution, diffusion schedulers, CFG plumbing, and real-time streaming audio I/O — things upstream vLLM does not ship.

This skill is a **reference**, not a tutorial. SKILL.md holds the mental model, quick-answer router, top pitfalls, and operator cheat sheet. The `references/` files hold endpoint catalogs, supported-model tables, stage-config grammar, and the diffusion/DiT details. Read only the reference file that matches the question.

## How it plugs into vLLM

vllm-omni layers on upstream vLLM: upstream's own CLI hands `vllm serve <model> --omni` to `vllm_omni.entrypoints.cli.main` (exit 1 with "--omni flag requires a valid instance of vllm-omni" when the package is missing), and omni model registrations reach worker subprocesses through the `vllm.general_plugins` entry point. Importing `vllm_omni` runs `vllm_omni/patch.py`, which replaces vLLM classes (`EngineCoreRequest`, `EngineCoreOutput`, `TokensPrompt`, `Request`, …) with Omni subclasses in every loaded module — so a vLLM/omni minor mismatch breaks at import, and `import vllm_omni` does not belong in a process meant to stay stock vLLM. Any-to-any models run as a **graph of disaggregated stages** (Thinker / Talker / Code2Wav for Qwen3-Omni; AR-encoder / DiT for Qwen-Image) joined by `OmniConnector`, so each stage is configured and scaled on its own (`references/stage-config.md`).

## Version pins — check before installing anything

| Rule | Action |
|---|---|
| omni major.minor must equal vLLM major.minor (`vllm_omni/version.py` warns on mismatch) | Install omni **v0.34.0** (current stable) with vLLM **0.34.0** |
| vLLM **0.35.0** is the newest vLLM release but omni 0.35 exists only as the pre-release v0.35.0rc1; omni v0.34.0 pairs with vLLM **0.34.0** (PyTorch 2.14.0). omni v0.33.0rc1 targets vLLM 0.33.0 and is a pre-release | Always write `vllm==0.34.0` beside `vllm-omni==0.34.0`; an unpinned `pip install vllm` now resolves to 0.35.0. Do not use `vllm/vllm-openai:v0.35.0` as a base (Python 3.14 default; omni needs `<3.14`). Do not deploy v0.33.0rc1 or v0.35.0rc1 |
| transformers ranges differ across omni minors: v0.30.0 pins `>= 5.13.0, < 5.15` (disjoint from the others), v0.32.0 `>= 5.16.1, < 5.20.0`, v0.34.0 `>= 5.16.1, < 5.23.0` (same as vLLM 0.34.0) | Upgrade omni and vLLM together, in a fresh venv/image. Never mix an omni minor with another vLLM minor |
| v0.32.0 and v0.34.0 require Python `>=3.11,<3.14` (v0.30.0 accepted 3.10) | Use 3.12; rebuild 3.10 envs before upgrading |
| Odd omni minors (v0.21 … v0.33) exist only as `rc1`; v0.34.0 is stable | Check `prerelease` before pinning a minor; a missing stable is not a withdrawn one |
| Docker `vllm/vllm-omni:latest` follows the newest image, and has pointed at rc builds (v0.29.0rc1, v0.31.0rc1; today v0.35.0rc1) | Pin `vllm/vllm-omni:v0.34.0` (`-x86_64` / `-aarch64` variants) in every manifest |
| ROCm images live in `vllm/vllm-omni-rocm`, newest stable **v0.30.0** (no tag after v0.31.0rc1, no `latest`) | On ROCm deploy the v0.30.0 pair, or build from the v0.34.0 source tag against vLLM 0.34.0 (ROCm runtime unvalidated; no 0.33/0.34 `rocm723` wheels) (Install below) |
| A tag is not a wheel and not an image | Check GitHub releases, PyPI and both Docker repos before quoting a version |

Release-by-release history and channel evidence: `references/sources.md` §Releases.

## Deploy or audit a deployment

1. **Choose the server.** Output modality is non-text, or the model name ends `-Omni` / `-Image` / `-TTS` / `-Video` → vllm-omni. Otherwise use stock vLLM: omni adds overhead for features a text-only model never exercises.
2. **Pin the pair** from the table above. Confirm with `uv pip show vllm vllm-omni`: both on the same minor. Bumping an existing deployment → apply `references/upgrades.md` first.
3. **Check the model** in `references/models.md` (platform column for the target hardware). Multi-stage model → start from its shipped YAML in `vllm_omni/deploy/` and size each stage with `--stage-overrides` (`references/stage-config.md`).
4. **Serve**, then wait for `GET /health` → `{"status":"healthy"}` and the model in `GET /v1/models`.
5. **Smoke-test every output endpoint the model serves**, with the requests in `references/endpoints.md`: an image decodes from `data[0].b64_json`; `file out.wav` reports RIFF WAVE; an async video job reaches `completed` and `/content` returns MP4 bytes; a realtime turn returns `response.output_audio.delta` events.

Done when the pair shares one minor, `/health` is healthy, and every endpoint from step 5 returned a non-empty artifact of the right type.

## Quick-answer router

**Serving a specific endpoint** → `references/endpoints.md`
  - `/v1/images/generations`, `/v1/images/edits` (DALL·E-shape)
  - `/v1/videos` (async job) + `/v1/videos/sync` (raw MP4, 600s default timeout)
  - `/v1/audio/speech`, `/v1/audio/voices` (list + upload), `/v1/audio/speech/batch`, `/v1/audio/speech/stream` (WebSocket)
  - `/v1/realtime` (WebSocket PCM16 in/out for Qwen3-Omni; `?duplex=1` / `/v1/duplex` for duplex deployments)
  - `/v1/chat/completions` with diffusion via `extra_body`

**Picking a model** → `references/models.md`
  - Full supported-architecture → HuggingFace-ID table
  - Per-model platform matrix (CUDA / ROCm / NPU / XPU), synced with upstream at v0.34.0
  - Known-issue flags per family

**Writing / debugging stage configs** → `references/stage-config.md`
  - OmniModelConfig + StageConfig YAML grammar
  - OmniConnector types (Shared-memory / Mooncake-Store / Mooncake-Transfer-Engine / MORI / NIXL / Yuanrong)
  - Pipeline edge validation, entry-point requirement
  - `stage_id`, `model_stage`, `worker_type`, `engine_output_type`, `async_chunk`

**DiT-specific questions** → `references/diffusion.md`
  - Schedulers (FlowUniPC + model-specific)
  - CFG plumbing (dual CFG for Wan2.2, true_cfg_scale for Qwen-Image, cfg_branch_past_key_values)
  - Caches: TeaCache / Cache-DiT / latent cache / noise_pred cache
  - Quantization: FP8 (Flux #1640), INT8 (Z-Image/Qwen-Image #1470) per-component via `ComponentQuantizationConfig`; **GGUF moved out of tree in v0.26.0** (#4769) to `vllm-project/vllm-gguf-plugin`
  - Ulysses / Ring sequence parallel, CFG-parallel merged-batch TP

**Upgrading to a newer omni minor** → `references/upgrades.md` (per-version removals that fail at startup)

**Qwen3-Omni realtime + Qwen3-TTS** → `references/realtime-tts.md`
  - Turn-mode wire contract per version: v0.32.0 and v0.34.0 take PCM16 mono 24 kHz and need `response.create`; v0.30.0 takes 16 kHz and emits `transcription.*`
  - Qwen3-TTS CustomVoice / VoiceDesign / Base modes, 12 Hz / 25 Hz tokenizers
  - Full-duplex sessions (`/v1/realtime?duplex=1`, `/v1/duplex`): deploy YAML, multi-API-server limit, client contract
  - Voice-upload surface (`name` + `consent` + audio ≤10 MB or a speaker embedding; persisted under `SPEAKER_SAMPLES_DIR`)

## The top operator mistakes this skill exists to prevent

- **`async_chunk` and realtime**. Default `qwen3_omni_moe.yaml` ships `async_chunk: true` and serves `/v1/realtime`; do not turn it off for realtime. `--no-async-chunk` / `--async-chunk` override the YAML.

- **Realtime client written for another server version.** v0.32.0 and v0.34.0 turn mode takes headerless PCM16 mono **24 kHz** and replies only after `input_audio_buffer.commit` **plus `response.create`**; v0.30.0 takes 16 kHz and replies on commit. A v0.30.0 client hangs on v0.32.0+, and the reverse writes silence. Stereo, the wrong rate, 24-bit or WAV-with-header input gives garbage or silence. Event-by-event table, server VAD and client templates: `references/realtime-tts.md`.

- **Upgrading omni across minors.** Removed config keys, runners and registry entries stop the server at startup; nothing is silently ignored. Before a bump, apply every row of `references/upgrades.md` between the installed and the target version. On v0.34.0 any stage that resolves to `model_runner: v1` fails with no fallback.

- **Prefix caching on a stage that emits latents**. `enable_prefix_caching` is a flat per-stage key in the deploy YAML. v0.34.0 enables it by default only on the Qwen3-Omni Thinker and the MiniCPM-o 4.5 turn profile on CUDA (#9203). Keep it `false` on every other latent-emitting stage, on the MRv2, duplex, ROCm, NPU and XPU profiles, and on a stage that uses LMCache offload. On v0.32.0 and older set it `false` on every latent stage; the shipped YAML did.

- **`/v1/videos/sync` for long jobs**. The sync endpoint times out at `VIDEO_SYNC_TIMEOUT_S` — **600 s** by default, overridable with `VLLM_OMNI_VIDEO_SYNC_TIMEOUT` — and returns 504 past it. Long Wan2.2 / HunyuanVideo-1.5 jobs should use `POST /v1/videos` (async), then poll `GET /v1/videos/{id}` and fetch `/content`.

- **Orphan processes after a Wan2.2 crash** (#2768). Killing one worker leaves sibling stage processes alive. Launch in a process group and `kill -- -<PGID>` on failure, or run under `systemd` with `KillMode=control-group`. PR #3214 (v0.22.0+) makes the inline diffusion engine propagate worker death so the server exits; killing the serve process itself was the reporter's last, unfixed case, so keep the process-group launch.

- **LTX registry names and GGUF.** `LTX2Pipeline` is the single one-stage entry for LTX-2 and LTX-2.3, T2V and I2V (checkpoint metadata picks the version, `image=` picks I2V); `LTX2ImageToVideoPipeline`, `LTX23Pipeline` and `LTX23ImageToVideoPipeline` no longer resolve. Take every other LTX pipeline name and checkpoint from `references/models.md`. The official guidance recipe runs up to four transformer passes per denoise step. A GGUF DiT deployment needs `vllm-project/vllm-gguf-plugin`; the in-core path is gone.

## Operator cheat sheet

### Install

```bash
uv venv --python 3.12 --seed
source .venv/bin/activate

# CUDA 13.0 — vLLM and omni on the same minor (needs a CUDA 13 driver):
uv pip install "vllm==0.34.0" "vllm-omni==0.34.0" --torch-backend=cu130
# OR omni from source, after `uv pip install "vllm==0.34.0" --torch-backend=cu130`:
#   git clone -b v0.34.0 https://github.com/vllm-project/vllm-omni && cd vllm-omni && uv pip install -e .

# ROCm — the only prebuilt pair is still 0.30.0 (vLLM wheel is cp312-only):
uv pip install vllm==0.30.0+rocm723 \
  --extra-index-url https://wheels.vllm.ai/rocm/0.30.0/rocm723
uv pip install vllm-omni==0.30.0
```

Resulting CUDA stack (vLLM v0.34.0 `requirements/cuda.txt` + omni `requirements/common.txt`): PyTorch 2.14.0, FlashInfer 0.7.3, torchvision 0.29.0, `transformers >= 5.16.1, < 5.23.0`, `diffusers==0.42.0`. Keep transformers inside the range of the omni version installed. Python 3.11–3.13 is declared; use 3.12 (quickstart default, and the ROCm wheel is cp312-only). The `vllm==0.32.0+rocm723` wheel does not provide the APIs omni v0.34.0 uses, and there is no ROCm image after v0.30.0: for v0.34.0 on ROCm build vLLM 0.34.0 from its source tag, then `VLLM_OMNI_TARGET_DEVICE=rocm uv pip install -e .` (runtime validation pending upstream). Docker model tags (`minimax-h3`, `qwen-image21`, `cosmos3`, …) and `nightly*` tags are not releases.

### Container launch

```bash
docker run --runtime nvidia --gpus 2 --ipc=host -p 8091:8091 \
  -v ~/.cache/huggingface:/root/.cache/huggingface --env "HF_TOKEN=$HF_TOKEN" \
  vllm/vllm-omni:v0.34.0 \
  vllm serve Qwen/Qwen3-Omni-30B-A3B-Instruct --omni --port 8091
```

- The CUDA image sets an empty entrypoint: write the full `vllm serve <model> --omni …` after the image name. Arguments copied from a `vllm/vllm-openai` manifest (model id first) do not start a server.
- Keep `--ipc=host` (Kubernetes: an `emptyDir` with `medium: Memory` mounted at `/dev/shm`). The default `SharedMemoryConnector` passes every inter-stage payload through `/dev/shm`, and a container's default `/dev/shm` is 64 MB.

### Serving canonical forms

```bash
# Text-to-image (default Z-Image-Turbo quickstart):
vllm serve Tongyi-MAI/Z-Image-Turbo --omni --port 8091

# Qwen-Image with tensor parallelism:
vllm serve Qwen/Qwen-Image --omni --tensor-parallel-size 2 --port 8091

# Qwen3-Omni (registry loads vllm_omni/deploy/qwen3_omni_moe.yaml: stage 0 on
# cuda:0, stages 1+2 share cuda:1, async_chunk ON; serves chat + /v1/realtime).
# No global --gpu-memory-utilization: it applies to every stage and
# oversubscribes the shared GPU — tune per stage with --stage-overrides.
vllm serve Qwen/Qwen3-Omni-30B-A3B-Instruct --omni --port 8091

# Same, with chunk-level stage overlap off (overrides the YAML):
vllm serve Qwen/Qwen3-Omni-30B-A3B-Instruct --omni --port 8091 --no-async-chunk

# Qwen3-TTS (--trust-remote-code required; no --enforce-eager, CUDA graphs work):
vllm serve Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice --omni \
  --trust-remote-code --task-type CustomVoice

# Wan2.2 T2V with Ulysses sequence parallel:
vllm serve Wan-AI/Wan2.2-T2V-A14B-Diffusers --omni \
  --ulysses-degree 4 --ulysses-mode strict --port 8091
```

### Common extra flags

| Flag | Purpose |
|---|---|
| `--omni` | Enable vllm-omni entrypoint (load-bearing) |
| `--deploy-config` | Stage-config YAML. **`--stage-configs-path` and the legacy `stage_args` loader were REMOVED at v0.28.0** — with them went `vllm_omni/deploy/qwen3_omni_moe_async_chunk.yaml`. Use `--deploy-config` plus the `--async-chunk` / `--no-async-chunk` override. |
| `--stage-overrides` | Per-stage JSON, e.g. `'{"0": {"gpu_memory_utilization": 0.8}}'` — use instead of global engine flags on multi-stage models |
| `--task-type` | Qwen3-TTS: `CustomVoice` \| `VoiceDesign` \| `Base` |
| `--ulysses-degree` / `--usp` | Ulysses sequence parallelism for DiT |
| `--ulysses-mode` | `strict` (divisibility) \| `advanced_uaa` (uneven shapes) |
| `--ring-degree` | Ring-based parallelism |
| `--num-gpus` | GPUs allocated to diffusion pipeline |
| `--omni-master-address` / `-oma` | Orchestrator hostname (multi-node) |
| `--omni-master-port` / `-omp` | Orchestrator port |
| `--stage-id` | Single-stage mode (requires master address) |
| `--worker-backend` | `multi_process` \| `ray` |
| `--model-class-name` | Override diffusion pipeline class |

### Key numbers to memorize

| Metric | Value |
|---|---|
| `/v1/realtime` input | PCM16 mono @ 24 kHz on v0.32.0 and v0.34.0; 16 kHz through v0.30.0 |
| Qwen3-Omni audio output rate | 24 kHz |
| Qwen3-TTS tokenizer rate | 12 Hz or 25 Hz |
| `/v1/videos/sync` timeout | 600 s default; `VLLM_OMNI_VIDEO_SYNC_TIMEOUT` overrides |
| Voice upload size cap | 10 MB |

## Paired skills

- **`vllm-input-modalities`** — the complement: text embeddings, reranking, STT (Whisper/Voxtral-STT/Qwen3-ASR), OCR (DeepSeek-OCR). Trigger together when the deployment does both input and output non-text modalities.
- **`vllm-nvidia-hardware`** — for sizing GB300/NVL72/Rubin capacity for diffusion + CFG-parallel + Ulysses footprints.
- **`vllm-caching`** — OmniConnector borrows Mooncake from upstream vLLM; the caching skill has the connector-config surface.
- **`vllm-observability`** — vllm-omni inherits upstream `/metrics`; profiler hooks (`OmniTorchProfilerWrapper`) add stage_id + rank awareness to trace files.

## Source policy

Verify a claim, or find its source, in `references/sources.md`.

`references/models.md` mirrors upstream's list at v0.34.0 only — on any other tag, read `docs/models/supported_models.md` at that tag before calling a model unsupported.
