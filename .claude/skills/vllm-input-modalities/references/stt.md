# Speech-to-text (ASR) — operator reference

Load when the question is about serving Whisper / Voxtral / Qwen3-ASR /
Kimi-Audio, the `/v1/audio/transcriptions` / `/v1/audio/translations`
endpoints, audio chunking, or STT-specific quantisation.

## 1. The mental model

STT runs on the **generate runner**, not pooling. Any model implementing
the `SupportsTranscription` interface gets the two audio endpoints for free;
the model class is otherwise a standard encoder-decoder.

```
--runner generate            # implicit default — don't set it
```

No `--runner transcription` flag. The dispatch is by model type, not flag.

## 2. Endpoints

| Route | Spec | Request body |
|---|---|---|
| `/v1/audio/transcriptions` | OpenAI-compatible | `multipart/form-data` with `file`, `model`, optional `language`, `prompt`, `response_format`, `temperature` |
| `/v1/audio/translations` | OpenAI-compatible (translate to English) | same |

**Code moved.** The STT entrypoints no longer live under
`vllm/entrypoints/openai/` — that path 404s at v0.27.0. Current layout:

- `vllm/entrypoints/speech_to_text/base/` — `protocol.py`, `serving.py`, `utils.py`
- `vllm/entrypoints/speech_to_text/transcription/` — `api_router.py`, `protocol.py`, `serving.py`
- `vllm/entrypoints/speech_to_text/translation/`, `.../realtime/` — siblings
- `vllm/entrypoints/speech_to_text/factories.py`

**`response_format` gained `diarized_json`** (#48543, v0.27.0), transcriptions
only — translations are unchanged, matching the OpenAI contract. It returns
OpenAI-shaped speaker-attributed segments, preserving the model's own labels
(`S01`, `S02`). The parser is model-gated and only runs for this format, so
`json` / `text` / `verbose_json` behave exactly as before.
`OpenMOSS-Team/MOSS-Transcribe-Diarize` is the first supported model.

**Streaming `diarized_json` — v0.35.0 and later** (#65779). `stream=true` with
`response_format=diarized_json` returns server-sent events: for each finalized
segment a `transcript.text.delta` event (`delta`, `segment_id`) followed by
the segment itself (`start`, `end`, `speaker`, `text`), then one
`transcript.text.done` event (`text`, token `usage`) and `[DONE]`. Below
v0.35.0 the combination is rejected with 400, and `verbose_json` with
`stream=true` still is.

Task types (from `vllm/tasks.py:7`):
`GenerationTask = Literal["generate", "transcription", "realtime"]`.

## 3. Supported models

| Family | Model | Class | Notes |
|---|---|---|---|
| Whisper | `openai/whisper-large-v3` | `WhisperForConditionalGeneration` | 1.6 GB checkpoint, but wants ≥32 GB HBM for comfortable batch |
| Whisper | `openai/whisper-large-v3-turbo` | same | ~8× faster decoder than v3; quality near-equal |
| Whisper (RedHatAI) | `whisper-large-v3-turbo-FP8-dynamic` | same | fits 24 GB; validated |
| Whisper (RedHatAI) | `whisper-large-v3-turbo-quantized.w8a8` | same | smaller again |
| Whisper (RedHatAI) | `whisper-large-v3-turbo-quantized.w4a16` | same | smallest, some quality drop |
| Whisper-causal | (internal variant) | `WhisperCausal*` | for causal decoders on Whisper features |
| Voxtral | `mistralai/Voxtral-Mini-3B-2507` | `VoxtralForConditionalGeneration` | Mistral's speech model; Small variant also exists |
| Qwen2-Audio | `Qwen/Qwen2-Audio-*` | `Qwen2AudioForConditionalGeneration` | **audio chat only** — no `SupportsTranscription`, so no `/v1/audio/*`; use `/v1/chat/completions` |
| Qwen3-Omni | `Qwen/Qwen3-Omni-MoE-Thinker-*` | `Qwen3OmniMoeThinkerForConditionalGeneration` | unified audio+vision |
| Qwen3-ASR | `Qwen/Qwen3-ASR-*` | `Qwen3ASRForConditionalGeneration` | dedicated ASR; realtime variant `Qwen3ASRRealtimeGeneration`, forced aligner `Qwen3ASRForcedAlignerForTokenClassification` (below v0.34.0 it needs `--hf-overrides '{"architectures":["Qwen3ASRForcedAlignerForTokenClassification"]}'`; v0.34.0 loads it from the upstream config, #66097, #63274) |
| Ultravox | `fixie-ai/ultravox-v0_*` | `UltravoxModel` | **audio chat only** — no `/v1/audio/*`. LLaMA 3 + Whisper encoder |
| Kimi-Audio | `moonshotai/Kimi-Audio-7B-Instruct` | `KimiAudioForConditionalGeneration` | long-form audio understanding |
| FunASR | `funasr/*` | family | Chinese-first ASR |
| FireRedASR2 | `FireRedASR2-*` | family | Chinese-first ASR, v2 |
| MiniCPM-O | `openbmb/MiniCPM-o-2_6` | `MiniCPMO` | **audio chat only** — no `/v1/audio/*`. On-device scale |
| Cohere ASR | `cohere/*` | `CohereAsrForConditionalGeneration` | newer addition. Transcription only: `/v1/audio/translations` is rejected from v0.35.0 (#66117) |
| Omnilingual ASR | `hf-audio/omniasr-llm-300m-v2` | `OmniASRForConditionalGeneration` | v0.35.0 (#69683), Transformers modeling backend only (the log says so). Takes one audio per prompt: add `--limit-mm-per-prompt.audio 1` |
| VibeVoice-ASR | `microsoft/VibeVoice-ASR-HF` | `VibeVoiceAsrForConditionalGeneration` | Transformers modeling backend only; same `--limit-mm-per-prompt.audio 1` advice |
| GLM-ASR | — | `GlmAsrForConditionalGeneration` | |
| Granite Speech | — | `GraniteSpeechForConditionalGeneration` | |
| Nemotron 3.5 ASR | `nvidia/nemotron-3.5-asr-streaming-0.6b` | `Nemotron3_5AsrForRNNT` | v0.32.0 (#59827). **Out-of-tree** — install `vllm-nemotron-asr-plugin` first; in-tree vLLM only points at it. Complete-audio transcription only, no realtime streaming |
| MOSS | `OpenMOSS-Team/MOSS-Transcribe-Diarize` | `MossTranscribeDiarizeForConditionalGeneration` | added v0.26.0 (#47729). **The only entry here that diarizes** — end-to-end long-form transcription with timestamped *speaker labels*, Whisper-style audio encoder feeding a Qwen3 causal decoder. Reach for this instead of bolting a separate diarization stage onto Whisper. Ask for it via `response_format=diarized_json` (#48543, v0.27.0). Max audio duration is **90 minutes** as of #49403 (v0.27.0) — before that it inherited Whisper's 30 s assumption, sized the encoder cache from `max_num_batched_tokens`, and **rejected long audio at request time**. The `hotwords` form field (comma-separated terms) takes effect from v0.33.0 (#62329); below that it is silently ignored for this model — put the terms in `prompt` instead |
| Nemotron-3.5-Transcribe | `nvidia/NVIDIA-Nemotron-3.5-Transcribe-30B-A4B` (also `-FP8`, `-NVFP4`) | `Nemotron3_5TranscribeForConditionalGeneration` | v0.34.0 (#64282), in-tree; not the out-of-tree RNNT model above. MTP and DFlash2 drafters supported |
| Canary | `nvidia/canary-1b-v2` | `CanaryForConditionalGeneration` | v0.34.0 (#64215). Cannot detect the language: transcription and translation without `language` return HTTP 400 (#65445); translation is to or from English only and needs `language` and `to_language` |
| Ming-3.0-ASR | `inclusionAI/Ming-3.0-asr-tiny` | `MingV3ASRForConditionalGeneration` | v0.34.0 (#63585); `language` zh or en |
| Gemma 3n | `Gemma3nForConditionalGeneration` | family | multimodal, audio optional |

Model files live under `vllm/model_executor/models/` — grep for
`*audio*.py`, `whisper*.py`, `voxtral*.py`, `ultravox.py`, `funasr*.py`.

## 4. Canonical serve commands

```bash
# Whisper large-v3-turbo (base)
vllm serve openai/whisper-large-v3-turbo

# Red Hat validated quant (fits on 24 GB comfortably, production-tested)
vllm serve RedHatAI/whisper-large-v3-turbo-FP8-dynamic

# Voxtral Mini
vllm serve mistralai/Voxtral-Mini-3B-2507

# Ultravox
vllm serve fixie-ai/ultravox-v0_5-llama-3_1-8b

# Kimi-Audio
vllm serve moonshotai/Kimi-Audio-7B-Instruct --trust-remote-code
```

## 5. Client patterns

```bash
# curl — multipart/form-data is mandatory
curl -X POST http://localhost:8000/v1/audio/transcriptions \
  -F "file=@meeting.wav" \
  -F "model=openai/whisper-large-v3-turbo" \
  -F "language=en" \
  -F "response_format=json" \
  -F "temperature=0"

# translation (target language = English regardless of source)
curl -X POST http://localhost:8000/v1/audio/translations \
  -F "file=@japanese_audio.mp3" \
  -F "model=openai/whisper-large-v3-turbo"
```

The translation endpoint accepts `top_p`, `top_k`, `min_p`,
`frequency_penalty`, `repetition_penalty`, `presence_penalty` and
`vllm_xargs` from **v0.27.0** (#45839); defaults are neutral, so nothing
changes unless you send them. Before that only `temperature` was plumbed
through, and the transcription endpoint had the richer parameter set.

```python
from openai import OpenAI
client = OpenAI(base_url="http://localhost:8000/v1", api_key="unused")

with open("meeting.wav", "rb") as f:
    r = client.audio.transcriptions.create(
        model="openai/whisper-large-v3-turbo",
        file=f,
        language="en",
        temperature=0,
    )
print(r.text)
```

## 6. Audio format handling

Server-side:

1. **Decoding** — backend-selectable (`vllm/multimodal/media/audio.py`,
   `AUDIO_BACKENDS = ("auto", "soundfile", "pyav", "torchcodec")`). `auto`
   (default) order is **torchcodec → soundfile → PyAV from v0.32.0** (#58364,
   which also trims Vorbis tail padding on FFmpeg < 5); on v0.30.x–v0.31.x it
   was soundfile → torchcodec → PyAV (#51826, #55642). Only an import failure
   (or a container soundfile cannot read) falls through; any other decode
   error raises. **From v0.35.0** (#67105) a torchcodec *decode* failure on a
   corrupt or odd file (MP3 frames FFmpeg aborts on) also falls back, to
   soundfile only — not PyAV. `torchcodec` ships in the CUDA/CPU/XPU
   requirement files (`>=0.16` at v0.35.0), not ROCm's, and needs FFmpeg
   libraries at runtime.
   Force one: `--media-io-kwargs '{"audio": {"audio_backend": "soundfile"}}'`.
   WAV / FLAC / MP3 work out of the box; MP4 / M4A / WebM decoding support
   landed in v0.18. (Not librosa — that claim predates this baseline and
   was already wrong at v0.27.0.)
2. **Resampling** — automatic to `SpeechToTextConfig.sample_rate` per model
   (Whisper = 16 kHz, Voxtral = 16 kHz, etc.). Default method switched from
   PyAV to **torchaudio** in v0.30.0 (#52598, `MultiModalDataParser`'s
   `audio_resample_method` default in `vllm/multimodal/parse.py`); torchaudio
   ships in the standard CUDA/ROCm/CPU/XPU requirement files, no extra
   install needed.
3. **Chunking** — for audio longer than `max_audio_clip_s` (usually 30 s),
   vLLM splits with energy-aware detection at
   `min_energy_split_window_size`. Set `min_energy_split_window_size=None`
   if the model handles its own chunking. From v0.35.0 a model without
   `max_audio_clip_s` ignores the checkpoint's default `max_tokens`, so only
   the context window bounds its output: send `max_completion_tokens` to cap
   runaway generation.
3a. **Size limits** — an upload over `VLLM_MAX_AUDIO_CLIP_FILESIZE_MB` (25) is
   rejected, and decoding stops at `VLLM_MAX_AUDIO_DECODE_DURATION_S` (600 s)
   or `VLLM_MAX_AUDIO_DECODE_BYTES` (256 MiB of float32 PCM). Raise them for
   long recordings; `0` disables a decode limit from v0.35.0 (#67611).
4. **Cache correctness (v0.30.0)** — `media_io_kwargs` (including
   `audio_backend`) is now part of the multimodal cache hash, and hash
   kwargs are scoped per modality instead of shared (#54241, #54918).
   Before this, switching `audio_backend` between requests risked reusing a
   stale cached decode taken with a different backend. From v0.31.0
   per-request `media_io_kwargs` / `mm_processor_kwargs` are rejected unless
   the server runs with `--trust-request-mm-kwargs` (#58830); the server-level
   `--media-io-kwargs` is the normal place for decode settings.

Recent fix: **#39116** (merged 2026-04-09) fixed a spacing bug between
chunks in multi-chunk transcription. **It ships in v0.20.0 (2026-04-27) and not
before — pin ≥v0.20.0 for long-form audio.** v0.19.1 was published 2026-04-18, nine
days *after* the merge, and still does not contain the fix: its branch was already
cut. Established by `git tag --contains` on the merge commit, not by comparing dates
— comparing dates is what produced the earlier, too-low floor of ≥v0.19.1.

**Long-form timestamps were wrong until v0.27.0** (#41131, fixes issue
#32588). Chunk start times were computed as if `split_audio` cut exactly at
30 s, but the splitter searches a 1-second window before that point and can
land at 29.2 s. The error *accumulated*: ~1 s per chunk, so a 10-chunk file
drifted ~5 s by the end. The fix carries the previous chunk's actual end
forward instead. Transcript text was always correct — only the timestamps
lied, which is exactly the failure a caption pipeline notices late.
`TranscriptionSegment.seek` also became an `int`.

## 7. Beam search + streaming

- **Beam-search transcription** (offline + online) shipped in v0.18.
  Improves WER on noisy audio at latency cost. Request fields on
  `/v1/audio/transcriptions`: `use_beam_search=true`, `n` (beam width),
  `length_penalty`. **Below v0.33.0 beams were ranked by log-prob over prompt
  + generated length**, so `length_penalty` did nothing and beams that hit
  EOS early — short or empty transcripts — won (#62928). Upgrade before
  judging beam-search quality.
- **Streaming transcriptions** — `stream=true` works with `json` and
  `text`; `verbose_json` with `stream=true` is rejected; `diarized_json`
  streams from v0.35.0 (§2).
- **Whisper `prompt` below v0.35.0** conditioned the decoder with `<|prev|>`
  text instead of the tokenizer's `<|startofprev|>` token, so a prompted
  transcript was not conditioned as Whisper expects (#53207). v0.35.0 uses
  `<|startofprev|>` and strips the prompt. Re-run any evaluation of
  vocabulary or style prompts made on an older engine.

## 8. Production path — Red Hat AI Inference Server (RHAIIS)

Red Hat's blog series is the closest thing to a canonical production
deployment guide for vLLM STT. Key artefacts:

- Container: the Red Hat AI Inference Server image (hardened vLLM
  distribution; the posts name the old `rhaiis/vllm-cuda-rhel9:3.0.0`). Current
  path and tag: `vllm-deployment` skill, `references/openshift.md`.
- Pre-validated quants under `RedHatAI/` namespace on HF.

Source URL: <https://developers.redhat.com/articles/2026/03/06/private-transcription-whisper-red-hat-ai>

## 9. Known sharp edges

1. **Whisper OOM on 24 GB GPU** (issue #15216). The checkpoint is 1.6 GB
   but encoder KV + graph state push total VRAM past 24 GB at even modest
   batch. Fix: use a RedHatAI quant, reduce `--gpu-memory-utilization`, or
   move to a ≥32 GB GPU.
2. **"model doesn't support audio"** — the model file is missing the
   `SupportsTranscription` interface. Check the model's class in
   `vllm/model_executor/models/`; not every "audio" model exposes the STT
   endpoints (some are audio-understanding chat only — use `/v1/chat/completions`).
3. **Non-16 kHz audio** — vLLM resamples, but very low sample rates
   (≤8 kHz phone audio) degrade Whisper quality. Consider a phone-tuned
   model (FunASR has variants) or upsample + de-noise client-side first.
4. **Language hint wrong** — `language="zh"` on an English audio tanks WER.
   Leave blank to let Whisper auto-detect on the first chunk, then pin for
   the rest of the file if using long-form.
5. **Engine dies on a >30 s clip outside `/v1/audio/*` (v0.29.0–v0.30.x).**
   Whisper or Qwen2-Audio audio longer than 30 s through offline
   `LLM.generate` or chat-style multimodal input crashed the engine
   (tensor-size `RuntimeError`, then `EngineDeadError` on every request).
   Fixed in v0.31.0 (#57769, #56912). The transcription/translation
   endpoints chunk server-side and were not affected.
6. **`vllm serve` exits at import with `OSError: Could not load this library:
   …/torchcodec/libtorchcodec_*.so` or `libnvrtc.so.13: cannot open shared
   object file` — any model, `-cu129` images of v0.31.0 and v0.32.0.** Those
   images ship a CUDA-13 `torchcodec` 0.17.0 and the audio module imported it
   unguarded. v0.33.0 and later catch the error and fall back to soundfile/PyAV
   (#61090) and publish CUDA 13 images only. On the older `-cu129` images
   reinstall `torchcodec==0.16.0+cu129`.
7. **`/v1/audio/speech` (TTS)** — **not** currently supported. That's a
   request-output shape nobody in vLLM serves; use a dedicated TTS engine.
8. **`--enable-log-requests` fails every transcription and translation request
   with HTTP 400** (`Unable to serialize unknown type: … UploadFile`; issue
   #72032 open at v0.35.0, no fix merged). The request-body log serializes the
   upload field. Leave the flag off on STT servers and log at the proxy.
9. **English-only Whisper checkpoints (`*.en`) without `language` return
   HTTP 500** with an empty message (issue #72142 open at v0.35.0): language
   detection has no language tokens to choose from. Send `language=en`.
10. **Doubled space at each chunk boundary of a long Whisper transcription**,
   and a separator chosen from the source language on `/v1/audio/translations`
   (issue #72316 open at v0.35.0). Normalise whitespace client-side when exact
   text matters.
11. **Voxtral Realtime (`mistralai/Voxtral-Mini-4B-Realtime-2602`) returns other
   requests' speech under batching** (issue #73056 open at v0.35.0): a request
   that decodes past the end of its audio shifts the multimodal rows of every
   later request in the batch, and `/v1/audio/transcriptions` sets `max_tokens`
   from `max_model_len`, so it triggers routinely. Serve it with
   `--max-num-seqs 1`, or cap `max_tokens` near the audio length.

## 10. Metrics

STT shares the generate-runner Prometheus metrics:
- `vllm:e2e_request_latency_seconds` (request duration)
- `vllm:num_preemptions_total`
- `vllm:generation_tokens_total`
- `vllm:prompt_tokens_total`

Audio-specific metrics (seconds of audio processed, real-time factor) are
not currently surfaced as counters in vLLM itself. For production, wrap
the request client with your own timing instrumentation.

## 11. Source anchors (v0.35.0)

- `vllm/entrypoints/speech_to_text/transcription/api_router.py` — routes
- `vllm/entrypoints/speech_to_text/base/serving.py` — dispatch + chunking
- `vllm/entrypoints/speech_to_text/base/protocol.py` — `response_format`
  values incl. `diarized_json`
- `vllm/entrypoints/speech_to_text/factories.py` — per-model wiring
- `vllm/model_executor/models/interfaces.py` — which models may diarize
- `vllm/config/speech_to_text.py` — `SpeechToTextConfig` (sample rate,
  chunking params)
- `vllm/tasks.py:7` — `GenerationTask`
- `docs/contributing/model/transcription.md` — interface spec for
  `SupportsTranscription`
- Red Hat STT blog: <https://developers.redhat.com/articles/2025/06/10/speech-text-whisper-and-red-hat-ai-inference-server>
