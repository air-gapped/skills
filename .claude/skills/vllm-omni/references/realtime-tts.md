# Qwen3-Omni realtime + Qwen3-TTS serving

Load when serving Qwen3-Omni with `/v1/realtime`, serving Qwen3-TTS via `/v1/audio/speech`, or debugging audio output. Source: `vllm_omni/entrypoints/openai/realtime/connection.py`, `examples/online_serving/qwen3_omni/README.md`, `vllm_omni/entrypoints/openai/serving_speech.py`.

**Contents:** Qwen3-Omni realtime (constraints · serve · wire contract · turn detection · client templates · gotchas · full-duplex sessions) · Qwen3-TTS via `/v1/audio/speech` (constraints · task types · serve · tokenizer rates · request shapes · voice upload · streaming · batch) · MiMo-Audio · Voxtral TTS · Stable-Audio-Open.

## Qwen3-Omni realtime (`/v1/realtime`)

### Hard constraints

1. **The turn-mode wire contract changed at v0.32.0** (#8339, table below). Match the client to the server version: a v0.30.0 client never sends `response.create`, so a v0.32.0 server commits the audio and stays silent.

2. **`async_chunk` is allowed.** The default `qwen3_omni_moe.yaml` ships `async_chunk: true` and serves `/v1/realtime`.

3. **Audio is headerless PCM16 mono** at the rate in the table. Stereo, the wrong rate, 24-bit or WAV-with-header → garbage or silence.

4. **Turn vs duplex.** Plain `/v1/realtime` on `qwen3_omni_moe.yaml` is turn mode. `?duplex=1` needs a duplex deployment (`qwen3_omni_duplex_mrv2.yaml`, `session_mode: duplex`; see Full-duplex sessions below); against a turn deployment it returns `unsupported` and closes with 1008. On a duplex deployment plain `/v1/realtime` opens a duplex session.

### Serve command

```bash
# Default deploy YAML: stage 0 on cuda:0, stages 1+2 share cuda:1.
# Do not pass global --gpu-memory-utilization / --tensor-parallel-size —
# they apply to every stage; use --stage-overrides per stage instead.
vllm serve Qwen/Qwen3-Omni-30B-A3B-Instruct --omni --port 8091
```

### Turn-mode wire contract by version

| | v0.30.0 | v0.32.0 and v0.34.0 |
|---|---|---|
| Input audio (`input_audio_buffer.append`, base64) | PCM16 mono 16 kHz | PCM16 mono **24 kHz**; a `session.update` declaring another rate or format → `unsupported_audio_format` |
| Start a reply | `input_audio_buffer.commit` with `"final": true` | `input_audio_buffer.commit`, then **`response.create`** |
| Audio out | `response.output_audio.delta`: base64 in `audio`, rate in `sample_rate_hz` (24 kHz) | `response.output_audio.delta`: base64 in **`delta`**, always 24 kHz PCM16 |
| Transcript of the reply | `transcription.delta` / `transcription.done` (+ usage) | `response.output_audio_transcript.delta` / `.done` |
| Text-only reply | `"modalities": ["text"]` in `session.update` | `"output_modalities": ["text"]` in `session.update` or `response.create` → `response.output_text.delta` / `.done` |
| Turn end | `response.output_audio.done` (`has_audio`) | `response.done` (usage inside) |
| Conversation history | none — one turn per commit | kept on the connection; `conversation.item.create` / `.delete` / `.truncate` / `.retrieve`, `response.cancel` |
| Images | — | `conversation.item.create` with `input_image`, then `response.create` |
| Function tools | — | `tools` in `session.update` or `response.create`; server needs `--enable-auto-tool-choice --tool-call-parser <name>`, else `invalid_request_error` |
| Close | `session.close` | close the WebSocket (`session.close` is not a turn-mode event) |

Minimal v0.32.0+ turn (client → server):

```json
{"type": "session.update", "session": {"type": "realtime", "output_modalities": ["audio"]}}
{"type": "input_audio_buffer.append", "audio": "<base64 PCM16 mono 24 kHz>"}
{"type": "input_audio_buffer.commit"}
{"type": "response.create"}
```

### Turn detection (v0.32.0+ turn mode: `server_vad` #8600; `semantic_vad` v0.34.0 #9170)

Send `session.update` with `session.audio.input.turn_detection: {"type": "server_vad"}`; the server then commits the turn and creates the response itself, so send neither `commit` nor `response.create`. `semantic_vad` (v0.34.0, `eagerness` low/medium/high/auto, requires `interrupt_response: true`) keeps Silero for speech and asks a Smart Turn model whether the user has finished before committing. Server VAD defaults: `threshold` 0.5, `prefix_padding_ms` 300, `silence_duration_ms` 500, `create_response` and `interrupt_response` true.

| Symptom | Cause | Fix |
|---|---|---|
| `server_vad_unavailable` on the first append | No usable Silero VAD backend: the ONNX model is read only from the local HF cache or a configured path (never downloaded while serving), and a configured path that is missing is a hard error | Pre-download `istupakov/silero-vad-onnx` into the HF cache or set `duplex_session.server_vad_model_path` in the deploy YAML; install `onnxruntime` |
| `semantic_vad_unavailable` | Silero or the Smart Turn model artifact is missing | Prepare both artifacts as in `examples/online_serving/realtime_web/README.md` (§Semantic VAD), or use `server_vad` |
| `unsupported_turn_detection` | Any type other than `server_vad` / `semantic_vad`, or `semantic_vad` with `interrupt_response: false` | Fix the `turn_detection` object |

### Client templates

- **v0.32.0 and v0.34.0:** `python -m examples.online_serving.realtime_web --profile qwen3-turn --backend ws://127.0.0.1:8091 --manual --port 7863` (browser UI; connects to `/v1/realtime?duplex=0`).
- **Through v0.30.0** (`examples/online_serving/qwen3_omni/openai_realtime_client.py`, removed at v0.32.0):

```bash
python examples/online_serving/qwen3_omni/openai_realtime_client.py \
  --url ws://localhost:8091/v1/realtime \
  --input-wav sample_16k_mono.wav \
  --output-wav output_24k.wav \
  --chunk-ms 200 \
  --send-delay-ms 200
```

| Flag | Purpose |
|---|---|
| `--url` | Full WebSocket URL (include `/v1/realtime`) |
| `--input-wav` | 16-bit PCM mono @ 16 kHz WAV file (required; other rates rejected) |
| `--output-wav` | Output WAV path (default `realtime_output.wav`) |
| `--chunk-ms` | Input chunk size ms (default 200) |
| `--send-delay-ms` | Simulated realtime send delay (default 0) |
| `--server-vad` | Let the server detect speech end and commit the turn |
| `--model`, `--output-text` | Model name for `session.update`; transcript output path |
| `--delta-dump-dir` | Save per-delta WAV for debugging |
| `--num-requests`, `--concurrency` | Sequential or parallel sessions |

### Common realtime gotchas

- **Over-generation on incomplete input**: if Thinker runs before input audio is fully committed, it may ramble past the intended end. Cap `max_output_tokens` (v0.32.0 `session.update` / `response.create`) or the stage's `max_tokens`.
- **Voice**: no session voice field in turn mode. Ask in the prompt ("Reply with Ethan's voice: ..."); the talker voice defaults to Ethan (v0.32.0 and v0.34.0).

### Full-duplex sessions

- Engine-owned duplex framework (v0.30.0, #7413) for MiniCPM-o 4.5, PersonaPlex and Qwen3-Omni. On v0.34.0 the PersonaPlex profile is unavailable (it needs the removed Model Runner V1).
- Connect to `/v1/realtime?duplex=1`; `/v1/duplex` is an alias. The server needs a duplex plugin and a deploy YAML with `session_mode: duplex`. The default `qwen3_omni_moe.yaml` is a turn deployment; on v0.34.0 use `qwen3_omni_duplex_mrv2.yaml` (`qwen3_omni_duplex.yaml` still resolves to V1 and fails at startup).
- With `--api-server-count` > 1 a duplex connection is accepted only when the deployment sets `replica_policy: least_sessions`, and session resume is unsupported; otherwise the socket closes with 1008 `multi_api_duplex_unsupported` (v0.34.0).
- Client contract since v0.30.0: `native_duplex` and the experimental client params are gone; send `auto_response` (the `full_duplex` alias was removed). Rewrite clients written against v0.26–v0.28.
- Supports streaming audio in and out with cancel, barge-in, playback-aware session state and session resume. Wire contract: `docs/serving/realtime_duplex_api.md`.

## Qwen3-TTS via `/v1/audio/speech`

### Hard constraints

1. **`--trust-remote-code`** required — custom model code lives in the HF repo.
2. **`--task-type`** must match the checkpoint variant: `CustomVoice`, `VoiceDesign`, or `Base`.
3. **`--enforce-eager`** is not needed: TTS CUDA-graph capture is on by default.
4. **Model Runner V2 is the only runner on v0.34.0** (#10365): `qwen3_tts.yaml` selects `v2` on CUDA, ROCm, NPU and XPU, and any resolved `v1` stage (the MUSA override, or a custom YAML) fails at startup. On v0.30.0–v0.32.0 CUDA ran experimental V2 (#7930) and a regression was worked around with `model_runner: v1`; that fallback no longer exists. Event-driven orchestration is the default for Qwen3-TTS on v0.30.0 (#7088) and for every pipeline on v0.32.0 (#8675); `VLLM_OMNI_EVENT_DRIVEN_ORCH=0` restores the legacy 1 ms poll loop.
5. **Single-GPU option (v0.32.0):** `--deploy-config vllm_omni/deploy/qwen3_tts_fused_single_gpu.yaml` runs one stage whose Talker decodes PCM itself (no Code2Wav stage, #8259). Opt-in; the two-stage `qwen3_tts.yaml` stays the default.

### Three task types

| Task | HF ID pattern | Behavior |
|---|---|---|
| `CustomVoice` | `Qwen/Qwen3-TTS-*-CustomVoice` | Fixed set of preset voices (`vivian`, `ryan`, `aiden`, ...) |
| `VoiceDesign` | `Qwen/Qwen3-TTS-*-VoiceDesign` | Instruction-guided voice via the request `instructions` field |
| `Base` | `Qwen/Qwen3-TTS-*-Base` | Voice cloning from `ref_audio` sample |

### Serve commands per task type

```bash
# CustomVoice (preset voices):
vllm serve Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice --omni \
  --trust-remote-code --task-type CustomVoice \
  --port 8091

# VoiceDesign (instruction-guided):
vllm serve Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign --omni \
  --trust-remote-code --task-type VoiceDesign \
  --port 8091

# Base (voice cloning):
vllm serve Qwen/Qwen3-TTS-12Hz-0.6B-Base --omni \
  --trust-remote-code --task-type Base \
  --port 8091
```

### Tokenizer frame rates

- 12 Hz (shipped by default): lower bitrate, sufficient for most speech
- 25 Hz (also supported): higher fidelity, roughly 2× decode time

Set via model name (`12Hz` vs `25Hz` in repo name), not a flag.

### Request shapes

```bash
# Basic TTS (CustomVoice)
curl http://localhost:8091/v1/audio/speech \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",
    "input": "Hello from vllm-omni.",
    "voice": "vivian",
    "response_format": "wav",
    "speed": 1.0
  }' --output hello.wav

# Voice cloning (Base)
curl http://localhost:8091/v1/audio/speech \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "Qwen/Qwen3-TTS-12Hz-0.6B-Base",
    "input": "This should sound like the reference.",
    "voice": "my_uploaded_voice"
  }' --output clone.wav
```

### Uploading custom voice samples (Base mode)

```bash
curl http://localhost:8091/v1/audio/voices \
  -F "name=jane_narrator" \
  -F "consent=rec-jane-0001" \
  -F "ref_text=Hello, my name is Jane, and this is a voice sample." \
  -F "speaker_description=warm mid-range female voice, narrating" \
  -F "audio_sample=@jane_voice_30s.wav"
```

Required: `name`, `consent` (consent-recording ID), and exactly one of `audio_sample` (≤10 MB) or `speaker_embedding` (JSON float list, 1024-dim for 0.6B, 2048-dim for 1.7B). `ref_text` and `speaker_description` are optional; `ref_text` enables the higher-quality ICL clone. From audio, the embedding is extracted on first use (Base models only). Uploads persist under `SPEAKER_SAMPLES_DIR` (default `~/.cache/vllm-omni/speakers`) and survive restarts; set it per deployment, since servers run by one user share the default. With `--api-server-count` > 1 expect 409 on v0.30.0; v0.32.0 shares the registry across API processes. Metadata comes back in `GET /v1/audio/voices`.

### Streaming TTS

```python
# Python client, PCM streaming:
from openai import OpenAI
client = OpenAI(base_url="http://localhost:8091/v1", api_key="dummy")

with client.audio.speech.with_streaming_response.create(
    model="Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",
    input="Long piece of text...",
    voice="vivian",
    response_format="pcm",
    extra_body={"stream": True, "stream_format": "audio"},  # raw bytes; stream alone = SSE events
) as response:
    with open("out.pcm", "wb") as f:
        for chunk in response.iter_bytes():
            f.write(chunk)
```

Sporadic silence gaps in streamed Qwen3-TTS audio (#2562) have no upstream fix — the issue was closed for inactivity. Chunk cadence is per-sentence boundary for `/v1/audio/speech/stream` WebSocket, or per-codec-frame for `stream: true` + `stream_format: "audio"` + `response_format` `pcm`/`wav` on `/v1/audio/speech` (`stream: true` alone sends OpenAI `speech.audio.*` SSE events).

### Batch TTS

`POST /v1/audio/speech/batch` with `BatchSpeechRequest` (`{"items": [...]}`; request-level fields are per-item defaults). Returns `{"id", "results": [{"index", "status": "success"|"error", "audio_data": base64, "media_type", "error"}], "total", "succeeded", "failed"}` — check each item's `status`.

Useful for large synthesis runs that don't require interactive streaming.

## MiMo-Audio — related but different

`XiaomiMiMo/MiMo-Audio-7B-Instruct` It's a general audio generation model — not purely TTS. Served via `/v1/audio/speech` but supports arbitrary-audio prompts.

The `online_serving mimo_audio` bug (#2683) is fixed from v0.20.0 (#2693); an older build needs the fix before batch output can be trusted.

## Voxtral TTS

`mistralai/Voxtral-4B-TTS-2603` is Mistral's TTS entry. Active forum thread: [discuss.vllm.ai/t/2549](https://discuss.vllm.ai/t/issues-with-voxtral-models-and-omni/2549). Validate against the intended workload before committing — deployment maturity is still early.

## Stable-Audio-Open (music / SFX)

`stabilityai/stable-audio-open-1.0` generates music / SFX (not speech). Different endpoint behavior — it produces longer-form audio via diffusion, not AR-codec TTS. Check `docs/serving/` for the exact request shape; the `/v1/audio/speech` TTS shape doesn't carry some of its params (genre, BPM, duration).
