# Embedding — operator reference

Load when the question is about serving a text or multi-modal embedding
model, Matryoshka / dimension reduction, pool-type overrides, or the
`/v1/embeddings` + `/v2/embed` endpoints.

## 1. Endpoints

| Route | Spec | When to use |
|---|---|---|
| `/v1/embeddings` | OpenAI-compatible | default; any OpenAI-SDK client works |
| `/v2/embed` | Cohere v2 compatible | client expects `input_type`, `embedding_types`, per-request `truncate` |

Both endpoints are live whenever the loaded model's supported tasks include
`embed`. No flag to toggle. Code: `vllm/entrypoints/pooling/embed/api_router.py`.

**Instruction-style embedding prompts — v0.24.0 and later.** `/v1/embeddings`
now accepts chat-message-shaped input and honours `chat_template_kwargs`
(PR #45173, merged 2026-06-15). Before that release, message-shaped input to
`/v1/embeddings` was rejected during request validation and
`chat_template_kwargs` never reached the renderer — only the separate
top-level messages extension worked. If a model's embeddings depend on being
rendered through its chat template (instruction-prefixed embedders), this is
the supported path; on an older engine the request fails validation outright
rather than silently embedding the raw text.

**Token vectors and late chunking — v0.33.0 and later** (#61772). On a server
started with `--pooler-config.task token_embed`, `/v1/embeddings` returns a
token-vector matrix per input; add `"late_chunking_params": {"chunk_size": N}`
for one vector per N-token chunk, with each chunk's `token_range` /
`char_range` under `late_chunking.chunks`. vLLM extension, not the OpenAI
shape: `encoding_format="float"` only, plain-text input, no `dimensions`,
truncation, padding or chat messages; not available on `/v2/embed`. Below
v0.33.0, token vectors come only from `/pooling` with `"task": "token_embed"`
(no late chunking).

**Batch size cap — v0.35.0 and later** (#53473). A list `input` of more than
1,024 items (`VLLM_MAX_COMPLETION_PROMPTS`, server-side env var) is rejected
with a 400 naming the variable, on `/v1/embeddings`, `/pooling` and
`/classify`; the same cap applies to each of `documents`, `text_1` and
`text_2` on `/rerank` and `/score`. A single token-id list is not counted,
and neither are message-shaped `/v1/embeddings` input or `/v2/embed` `inputs`
(issue #72622 open at v0.35.0). Split larger batches client-side, or raise
the variable on the server.

**Truncating long inputs.** `/v1/embeddings`, `/score` and `/rerank` take
`truncate_prompt_tokens` (N) plus `truncation_side`: `"right"` keeps the first
N tokens, `"left"` keeps the last N (`PoolingBasicRequestMixin` in
`vllm/entrypoints/pooling/base/protocol.py`). `/v2/embed` uses its own
`truncate=END|START|NONE`.

## 2. Pooling types

Two enums in `vllm/config/pooler.py`: `SequencePoolingType` = `CLS`,
`LAST`, `MEAN`; `TokenPoolingType` = `ALL` (token-wise), `STEP` (with
`returned_token_ids`). `pooling_type` accepts either and fills
`seq_pooling_type` / `tok_pooling_type`.

Default is picked per-model from:

1. Model's `Pooler.get_supported_tasks()` + `default_seq_pooling_type`
2. Sentence-Transformers `modules.json` if present
3. `--pooler-config` override (wins over both)

| Model family | Default | Override if… |
|---|---|---|
| BGE-M3, BGE-base/large (XLM-Roberta / BERT) | CLS | never |
| E5, GTE (BERT-family) | CLS or MEAN per config | mean-pool variants need `"pooling_type":"MEAN"` |
| Qwen3-Embedding (causal LM) | LAST | never |
| Jina v3 (XLM-Roberta) | MEAN | never (Sentence-Transformers config correct) |
| Jina v4 `-vllm-retrieval` | ALL (multi-vector) | never (this IS the pool config) |
| ssmits/Qwen2-7B-Instruct-embed-base | broken in ST config | force `"pooling_type":"MEAN"` |

Override syntax:

```bash
vllm serve <model> --runner pooling \
  --pooler-config '{"pooling_type":"MEAN"}'
```

## 3. Matryoshka / MRL

Native: model config must have `is_matryoshka: true` **or**
`matryoshka_dimensions: [256, 512, 768]`. `vllm/config/model.py`.

Forcing on for a model that supports MRL but lacks config:

```bash
--hf-overrides '{"is_matryoshka": true}'
--hf-overrides '{"matryoshka_dimensions":[256,512,768]}'
```

Per-request:

```python
client.embeddings.create(model="...", input=[...], dimensions=512)
```

Non-MRL models return 400 for `dimensions` — deliberate. BGE-M3 is a common
example of a well-loved model that simply doesn't support MRL; that's not a
bug to chase.

**Upper bound enforced since v0.24.0.** `PoolingParams._set_default_parameters`
used to validate only `dimensions >= 1` when the model had `is_matryoshka:
true` but no explicit `matryoshka_dimensions` list. A value above the model's
`hidden_size` then sliced `[..., :d]` and returned a `hidden_size`-length
vector — the request succeeded with the *wrong width*, silently. PR #46313
(merged 2026-06-22) adds the upper-bound check and raises instead, mirroring
sglang's `_validate_for_matryoshka_dim`. The bound is
`ModelConfig.embedding_size`: `hf_config.embedding_size` if set, else
`embedding_dim` (v0.34.0+, #60978), else the Sentence-Transformers Dense
output width, else `hidden_size`. Models with `matryoshka_dimensions` accept
only the listed values.

Practical consequence: an index built on a pre-v0.24 engine with an oversized
`dimensions` value contains `hidden_size`-width vectors, not the width the
client asked for. If the same client now 400s after an upgrade, the *old*
vectors are the thing to check — the request was never honoured as written.
Pinning `matryoshka_dimensions` explicitly avoids the whole ambiguity.

## 4. The four+ embedding families an operator encounters

### BGE — BAAI

- `BAAI/bge-m3` — XLM-Roberta, CLS pool, 8192-tok context, multi-lingual,
  no MRL.
- `BAAI/bge-base-en-v1.5`, `bge-large-en-v1.5` — BERT, CLS, 512 tok.
- Command: `vllm serve BAAI/bge-m3 --runner pooling`. Nothing else needed.

### E5 / GTE (Microsoft, Alibaba)

- `intfloat/e5-large-v2`, `intfloat/multilingual-e5-large-instruct`.
- `Alibaba-NLP/gte-Qwen2-*-instruct` needs `--trust-remote-code`.
- Instruction-aware: clients prepend `"query: "` / `"passage: "` as needed
  (not enforced server-side).

### Qwen3-Embedding (Qwen team)

- Sizes: 0.6B, 4B, 8B. Base is Qwen3 causal LM.
- **Do not use `--convert embed` any more.** Qwen3-Embedding's config
  registers the right pooling; `--runner pooling` alone works. Older
  cheat-sheet advice that says `--convert embed` is from the pre-runner era.
- Context length: up to 32K on the 4B variant.
- MRL: 4B / 8B support MRL per model card; activate with
  `--hf-overrides '{"is_matryoshka": true}'` if the config doesn't advertise.

### Jina embeddings v3 / v4 / v5

- **v3** (`jinaai/jina-embeddings-v3`, XLM-Roberta): `--trust-remote-code`.
  vLLM currently merges only the `text-matching` LoRA — if another task
  (retrieval, classification) is needed, run the official Jina HF endpoint.
- **v4 base is NOT vLLM-compatible.** Use the pre-merged variant:
  ```bash
  vllm serve jinaai/jina-embeddings-v4-vllm-retrieval --runner pooling \
    --pooler-config '{"pooling_type":"ALL"}' --dtype float16
  ```
  Output is multi-vector per token — client-side normalization required.
- **v5** (`-text-small` Qwen3 decoder, `-text-nano` EuroBERT encoder): from
  **v0.35.0** the dedicated `JinaEmbeddingsV5Model` class and the
  `--hf-overrides '{"jina_task":...}'` override are gone (#70800). On v0.35.0
  the base repos fail at startup with `architectures ['JinaEmbeddingsV5Model']
  are not supported`. Serve a per-task repo (one task per instance, plain
  `--runner pooling`, no `--trust-remote-code`):
  ```bash
  vllm serve jinaai/jina-embeddings-v5-text-small-retrieval --runner pooling
  # also -text-matching, -classification, -clustering; same for -text-nano-*
  ```
  or serve a base repo with all four adapters and pick the task per request
  through the `model` field:
  ```bash
  hf download jinaai/jina-embeddings-v5-text-small --local-dir jina-v5-small
  vllm serve jina-v5-small --enable-lora --max-lora-rank 32 \\
    --lora-modules retrieval=jina-v5-small/adapters/retrieval \\
                   text-matching=jina-v5-small/adapters/text-matching \\
                   classification=jina-v5-small/adapters/classification \\
                   clustering=jina-v5-small/adapters/clustering
  ```
  `-nano` also needs `--pooler-config '{"seq_pooling_type":"LAST"}'` on the
  base repo. The base repo's `config.json` must list `Qwen3Model`
  (`-small`) or `EuroBertModel` (`-nano`) in `architectures`; if it still
  lists `JinaEmbeddingsV5Model`, download the revision the model card names
  (`--revision refs/pr/23` for `-small`, `refs/pr/14` for `-nano` until the
  Hub repos merge them). On v0.20.0–v0.34.0 keep `jina_task` (default
  `retrieval`; also `text-matching`, `classification`, `clustering`) with the
  base repo.

### EmbeddingGemma 2 (Google, v0.32.0+)

- `google/embeddinggemma-2` (`EmbeddingGemma2Model`, #60254): text/image/audio/video into one 768-dim normalized space. `vllm serve google/embeddinggemma-2 --runner pooling --max-model-len 8192`.
- Text-only deployment: add `--limit-mm-per-prompt '{"image":0,"audio":0,"video":0}'` — unused modality encoders are not loaded (#60289).
- MRL (the model card lists 128/256/512/768): v0.34.0 and later accept `dimensions` of 128, 256, 512 and 768 with no override (#64885, #60978). On v0.32.0–v0.33.0 every request carrying `dimensions` fails with `does not support Matryoshka embeddings`: add `--hf-overrides '{"matryoshka_dimensions":[128,256,512]}'`, and for 768 omit `dimensions` (768 is the default width, but an explicit 768 is rejected as outside `[1, 512]`).

### LFM2.5-Embedding (Liquid AI, v0.33.0+)

- `LiquidAI/LFM2.5-Embedding-350M` (`Lfm2BidirectionalModel`, #62201): encoder-only attention, CLS pooling. `vllm serve LiquidAI/LFM2.5-Embedding-350M --runner pooling`.

## 5. Generative-model adaptation (`--convert embed`)

For a `*ForCausalLM` that doesn't have its own pooling head, vLLM can adapt
it by hooking a `LAST`-token pooler. Command:

```bash
vllm serve <causal-lm> --runner pooling --convert embed
```

This is rarely needed in 2026 because the popular embedding-from-LM models
(Qwen3-Embedding, GTE-Qwen2) already register pooling in their config.
Reserve `--convert embed` for custom checkpoints.

## 6. Client-side patterns

```python
from openai import OpenAI
client = OpenAI(base_url="http://localhost:8000/v1", api_key="unused")

# Standard
r = client.embeddings.create(model="BAAI/bge-m3", input=["hello", "world"])

# MRL
r = client.embeddings.create(
    model="Qwen/Qwen3-Embedding-4B",
    input=["hello"],
    dimensions=256,
)

# Cohere v2 shape
import requests
r = requests.post("http://localhost:8000/v2/embed", json={
    "model": "jinaai/jina-embeddings-v5-text-small-retrieval",
    "texts": ["hello"],
    "input_type": "search_document",
    "output_dimension": 256,
    "truncate": "END",
    "embedding_types": ["float", "binary"],
})
```

## 7. Performance notes

- Pooling models run in **PIECEWISE** CUDA graph mode, not full. Don't force
  `--enforce-eager` for production.
- vLLM docs explicitly note pooling is "primarily for convenience" and not
  always faster than Sentence-Transformers; benchmark against your alt path
  before committing.
- v0.20.0 shipped mean-pooling optimisation via `index_add` (#38559) — ~5.9%
  throughput win on mean-pool models.
- **Long-text chunked processing** (`--pooler-config
  '{"enable_chunked_processing": true}'`) returned **non-unit-length**
  embeddings for multi-chunk inputs below v0.31.0 — averaged normalized chunks
  were not re-normalized (#57498). Re-embed long documents indexed on an older
  engine if the index assumes unit vectors (dot product as cosine).
- **Never combine `enable_chunked_processing` with a multimodal embedder below
  v0.33.0.** Image/audio inputs to `/v1/embeddings` or `/v2/embed` lost their
  multimodal data silently — even short ones — and were embedded as text
  (#62859). v0.33.0 rejects such requests with a 400; text-only chunking is
  unchanged. Re-embed multimodal items indexed that way.
- **`/pooling` returns HTTP 400 `Chunked embedding metadata not available` on
  every request when `enable_chunked_processing` is on** (v0.25.0 through
  v0.34.0; `/v1/embeddings` on the same server works). Fixed in v0.35.0
  (#67791, issue #67790). Below v0.35.0 use `/v1/embeddings`, or turn chunked
  processing off.
- **Large steps on a model with no KV cache (#68381, fix PR #68382 open; still
  unfixed at v0.35.0):** a model with no
  KV cache (encoder-only embedder, or `hf_overrides={"is_causal": false}`)
  skips the engine's profile run, so `torch.compile` traces at the 2048-token
  warmup and picks 32-bit indexing. A single step above `2**31 / widest
  activation width` (about 110k tokens for a 19456-wide MLP) then crashes with
  an illegal memory access or silently returns wrong embeddings. Keep
  `--max-num-batched-tokens` below that bound on such models, or run
  `--enforce-eager`.
- Chunked prefill + prefix caching: both work on embedding models; leave
  defaults on — **but only from v0.26.0**. Below that, chunked prefill plus
  `torch.compile` (the default pair) silently produced *wrong* vectors and
  scores on LAST-pooling models; PR #48901 is the fix. See
  `references/reranking.md` §2 for the repro and the re-score consequence.
- Tensor parallel is supported: `--tensor-parallel-size 2`. Hidden-dim
  divisibility applies.

## 8. Common configuration gotchas

- **Local path loading** — some embedding models (notably older BGE-M3
  checkpoints) refuse to load from a local directory. Use the HF ID and let
  the resolver handle download to `$HF_HUB_CACHE`.
- **Precision differences vs HF Transformers** — ~1e-4 expected from
  attention-kernel + activation differences. Don't chase.
- **`--max-model-len`** — set explicitly for long-context embedders
  (8192 BGE-M3, 32 k Qwen3-Embedding-4B); auto-detection picks the HF
  config's `max_position_embeddings`, which may be smaller than the model
  actually supports.
- **HF gated models** — set `HF_TOKEN` even in offline mode (known quirk,
  issue #9255).

## 9. Source anchors (v0.35.0)

- `vllm/entrypoints/pooling/embed/api_router.py` — route definitions
- `vllm/entrypoints/pooling/factories.py` — IO processor registration
- `vllm/config/pooler.py` — `PoolerConfig` schema (pool type,
  dimensions, chunked processing, Platt scaling)
- `vllm/config/model.py` — `is_matryoshka` detection
- `vllm/model_executor/models/bert.py` — embedding model definitions
  (`jina.py` now holds only `JinaForRanking`)
- Docs: `docs/models/pooling_models/embed.md` in the repo
