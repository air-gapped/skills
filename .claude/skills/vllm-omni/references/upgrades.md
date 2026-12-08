# Upgrading vllm-omni across minors — what fails at startup

Load before bumping vllm-omni (and its paired vLLM) to a newer minor, or when a server that ran on an older minor stops at startup. Read every row between the installed and the target version. Each removal below fails at load: there is no fallback and no silent drop.

| Version | Change | Symptom | Fix |
|---|---|---|---|
| v0.30.0 | `diffusion_batch_size` removed (#6484) | Startup error naming the field and stage id | Use `max_num_seqs` |
| v0.30.0 | Unknown diffusion config fields raise instead of being dropped (#5172) | A stale or misspelled key that used to be ignored stops the server | Delete or correct the key the error names |
| v0.30.0 | First-party Dynin-Omni and dots.tts support removed (#7655) | The architecture no longer resolves | Stay on the previous minor for that model |
| v0.32.0 | An LLM stage's `engine_output_type` must be exactly `text`, `image`, `audio`, `latent` or `token_ids`, joined by `+` or `,` (#7843) | `Unknown modality` when the output processor initialises (legacy alias, case variant or padded value) | Rewrite the value with the exact lowercase names |
| v0.32.0 | First-party HiDream-I1-Full (`HiDreamImagePipeline`) removed from the registry (#9065) | The architecture no longer resolves | Stay on the previous minor for that model |
| v0.32.0 | Python 3.10 no longer accepted | Install refuses the wheel | Rebuild the env on Python 3.12 |
| v0.34.0 | Model Runner V1 removed (#10365) | Any stage that resolves to `model_runner: v1` — a custom YAML, a platform override or a shipped profile — fails at startup | Drop `model_runner: v1`. Unavailable profiles: `qwen3_omni_duplex.yaml` (use `qwen3_omni_duplex_mrv2.yaml`), PersonaPlex, VibeVoice, LFM3-Omni, Fish Audio Drama 3 and the MUSA overrides of Qwen3-TTS and Qwen3-Omni |
| v0.34.0 | `--shm-threshold-bytes` CLI option removed (#9992) | Argument parser rejects the flag | Delete the flag |
| v0.34.0 | JoyAI-Image-Edit and Kokoro-82M removed from the registry (#10393) | The architecture no longer resolves | Stay on the previous minor for that model |
