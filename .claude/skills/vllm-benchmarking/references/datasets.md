# Dataset catalog for `vllm bench`

Load when picking `--dataset-name` for a specific test. What each tests, when to reach for it, and whether it hits the network.

**Module moved (2026-07-21).** The dataset registry is no longer
`vllm/benchmarks/datasets.py` — it is now a package,
`vllm/benchmarks/datasets/datasets.py` (~4,800 lines), alongside `utils.py` and
`create_txt_slices_dataset.py`. Any tooling or citation pointing at the old flat
path will 404.

**The complete `--dataset-name` value set at v0.35.0** (argparse `choices` in
`add_dataset_parser`, `vllm/benchmarks/datasets/datasets.py`): `sharegpt`, `burstgpt`, `random`, `random-mm`, `random-rerank`, `hf`,
`custom`, `custom_audio`, `custom_image`, `prefix_repetition`, `spec_bench`,
`speed_bench`, `timed_trace`. `vllm bench serve` defaults to `random`.

**`bfcl` is not one of them** — a previous revision listed it as a dataset name.
The BFCL tool-calling dataset is selected instead by pointing `--dataset-path`
(or `--hf-name`) at a path in `BFCLDataset.SUPPORTED_DATASET_PATHS`, and it
**requires `--backend openai-chat`** (vLLM raises otherwise). Category selection
is via `--bfcl-categories`.

## In-tree, no network required

- **`random`** — synthetic uniform tokens. Flags: `--random-input-len`, `--random-output-len`, `--random-num-prompts`. Use for: isolating engine throughput from prefix effects. **Avoid for: caching claims** — zero prefix structure makes cached workloads look flat.
- **`sonnet`** — **removed in v0.32.0** with `benchmarks/sonnet.txt` and the `--sonnet-input-len`/`--sonnet-output-len`/`--sonnet-prefix-len` flags; `--dataset-name sonnet` is an invalid choice. Rewrite scripts to `random` (engine isolation), `prefix_repetition` (caching) or `custom` (prod replay). Reproduce an old `sonnet` baseline only on the ≤v0.31 version that produced it, and re-baseline before comparing across the switch.
- **`prefix_repetition`** — synthetic with shared prefix across prompts. Flags: `--prefix-repetition-prefix-len`, `--prefix-repetition-suffix-len`, `--prefix-repetition-num-prefixes`, `--prefix-repetition-output-len`. **Use this** to benchmark prefix-cache hit rate and DRAM/NVMe offload wins.
- **`spec_bench`** — Spec-Bench, the dataset for **speculative-decoding** benchmarking (in docs dataset table, verified 2026-05-28). Use when measuring EAGLE / MTP draft-acceptance behavior (Medusa and the MLP speculator exist only through v0.32); pair with the `spec_decode_*` output fields in `output-schema.md`. Sourced from `raw.githubusercontent.com/hemingkx/Spec-Bench/.../question.jsonl` — stage the JSONL for air-gapped. `--seed` selects and orders the sampled prompts from v0.35.0 (#68859); earlier clients always shuffled with the default seed.
- **`speed_bench`** — SPEED-Bench, a unified speculative-decoding workload from NeMo-Skills (in docs dataset table, verified 2026-05-28). Same use case as `spec_bench`; prepared by the NeMo Gym `benchmarks/speed-bench/prepare.py` script (v0.35.0 prints `curl -LsSf https://raw.githubusercontent.com/NVIDIA-NeMo/Gym/refs/heads/main/benchmarks/speed-bench/prepare.py | python3 - --format raw --config all`; the older NeMo-Skills path is no longer the one vLLM points to) — stage the output directory for air-gapped. `--seed` applies from v0.35.0, as for `spec_bench`.
- **`random-mm`** — multimodal synthetic. Flags: `--random-mm-num-images`, `--random-mm-num-video-frames`, and from v0.35.0 `--random-mm-video-encode-fps` (default 30; container metadata only — set it to the target model's native sampling fps so `num_frames` in `--random-mm-bucket-config` matches the frames the model processes; the Rust client does not take it). For vision/audio model serving.
- **`random-rerank`** — reranking workload. Flags: `--random-rerank-input-len`, `--random-rerank-output-len`.

## External file-based

- **`sharegpt`** — real conversational data (ShareGPT dump). Use for: "realistic average prompt" when prod replay isn't available. Requires `--dataset-path` pointing at a JSON file. **Air-gapped:** pre-download `ShareGPT_V3_unfiltered_cleaned_split.json` on a connected host, rsync into the enclave.
- **`burstgpt`** — variable-length distributions mimicking real burst patterns. Flags: `--burstgpt-input-len`, `--burstgpt-output-len`.
- **`custom`** — arbitrary JSONL file. One prompt per line with `{"prompt": "..."}` schema, optional `"output_tokens"` field. **Best for production A/B** — capture real prod prompts, replay them. If `--output-len` is unset or `-1`, the `output_tokens` field per row is mandatory. With a chat backend add `--skip-chat-template` on a ≤ v0.33.0 client (SKILL.md pitfall 10; automatic from v0.34.0). Through v0.33.0 a number-shaped prompt (`"00123"`, `"1e5"`) is loaded as a number, not the string in the file — drop or pad such rows in a replay file (fixed in v0.34.0, #65083).
- **`custom_audio`** / **`custom_image`** — multimodal variants of `custom` (in docs dataset table, verified 2026-05-28). Local JSONL referencing audio/image inputs (`audio_data.jsonl` / `image_data.jsonl`). Use to replay real multimodal prod traffic against ASR / VLM endpoints; always local, no network.

## HuggingFace datasets (`hf`)

- `--dataset-name hf --hf-subset <subset> --hf-split <split>` loads a HF dataset. Supported templates include: Conversation, MultiModalConversation, VisionArena, MMVU, InstructCoder, AIMODataset, TxtSlices, ASRDataset.
- Requires network access OR a pre-seeded HF cache. See `air-gapped.md` for seeding.

## Picking a dataset for a given question

| Question | Dataset | Why |
|---|---|---|
| "Engine throughput regression?" | `random` | Isolates engine from prefix effects |
| "Does prefix caching help?" | `prefix_repetition` | Controlled prefix overlap, measurable hit rate |
| "Does change X help prod traffic?" | `custom` (replay) | Only prod-shaped data gives trustworthy A/B |
| "Rough serving baseline" | `sharegpt` | Natural structure, no prod data needed |
| "Burst load handling" | `burstgpt` | Variable lengths match real spiky traffic |
| "VLM performance" | `random-mm` or HF VisionArena | Exercises MM preprocessor + decode |
| "Cold-start / single-request" | `random` with `--num-prompts 1` | Isolates latency from queueing |

## Capturing production prompts for `custom` replay

Log prompts (not completions — no PII concerns) for a representative window, emit JSONL:

```python
# pseudo-code for a logger tap
import json
with open("prod-replay.jsonl", "a") as f:
    f.write(json.dumps({"prompt": request.prompt, "output_tokens": response.completion_token_count}) + "\n")
```

Then: `vllm bench serve ... --dataset-name custom --dataset-path prod-replay.jsonl`.

This is the single most important thing an operator can do for trustworthy benchmarking — everything else is a proxy for this.
