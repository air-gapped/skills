# Gotchas catalog

Each gotcha is independent — load this file when the triage table in SKILL.md points here for a specific symptom.

## 1. LiteLLM < v1.85.0 injects `encoding_format: null` → TEI 400

```
HTTP 400: "Failed to parse the request body as JSON:
encoding_format: expected value at line 1 column 57"
```

LiteLLM releases before v1.85.0 serialise `encoding_format=None` as JSON `null` on the openai driver whenever the caller (Open WebUI) does not set the field. TEI's strict JSON parser rejects null on enum fields.

| LiteLLM | Unset `encoding_format` goes out as |
|---|---|
| < v1.85.0 | `null` — TEI 400s |
| v1.85.0 – v1.100.x | `"float"` (or `LITELLM_DEFAULT_EMBEDDING_ENCODING_FORMAT`) |
| ≥ v1.101.0 | omitted from the request |

**Fix:** upgrade — the LiteLLM security floor (`references/version-floors.md`) is already past the fix. On a release you cannot upgrade yet, pin `encoding_format: float` in the model's `litellm_params`; the pin is harmless on every version:

```yaml
- model_name: BAAI/bge-m3
  litellm_params:
    model: openai/BAAI/bge-m3
    api_base: http://tei:8080/v1
    api_key: dummy
    encoding_format: float       # ← stops LiteLLM from sending null
```

**Also affects** (below v1.85.0): GiteeAI, SiliconFlow, any provider with strict JSON validation on OpenAI fields.

## 2. LiteLLM HF driver task_type misdetection → TEI 422

Symptom (with `model: huggingface/BAAI/bge-m3` for embedding):

```
HTTP 422: "Failed to deserialize the JSON body into the target type:
inputs: data did not match any variant of untagged enum Input"
```

The HF embedding handler queries `<api_base>/api/models/<model>` to discover `pipeline_tag`. The query 404s against a TEI endpoint; the handler defaults wrongly (often `sentence-similarity`) and sends the wrapped shape `{"inputs": {"source_sentence": ..., "sentences": [...]}}`, which TEI's `/embed` route rejects.

**Fix:** do not use the HF driver for embedding. Use the openai driver against TEI's `/v1/embeddings`:

```yaml
litellm_params:
  model: openai/BAAI/bge-m3      # NOT huggingface/...
  api_base: http://tei:8080/v1   # /v1 for OpenAI-compat
  encoding_format: float
```

The HF driver is the **right** choice for **rerank** — it sees `mode: rerank` in `model_info`, uses the rerank-specific transformation, and translates Cohere shape correctly to TEI native.

## 3. TEI `--max-client-batch-size` rejects hybrid-search rerank

```
HTTP 422: {"error": "batch size 91 > maximum allowed batch size 64",
           "error_type": "Validation"}
```

Open WebUI hybrid search merges BM25 top-K + dense top-K (deduplicated). With low overlap, the union approaches `2 × Top_K`. Open WebUI sends ALL candidates to the reranker in one request. TEI's `--max-client-batch-size` (default 32) caps client-supplied batch size.

**Fix:** bump TEI manifest to cover the worst case:

```yaml
args:
  - --max-client-batch-size=128       # cover 2 × Top_K=50 + headroom
```

Latency impact: 128-doc rerank request ≈ N forward passes (bounded by `--max-batch-tokens`). For BGE-Reranker-v2-m3 at typical query+doc lengths and `--max-batch-tokens=1024`, ~25-30 forwards × 13 ms ≈ 350-400 ms inference, plus tokenization + queue. ~1-2 s wall time per rerank under typical load — acceptable for chat.

The Open WebUI `ExternalReranker.predict()` swallows the 422 and returns `None`. Retrieval silently falls back to un-reranked hybrid order. **Failure is invisible to users.**

## 4. TEI `--max-batch-tokens` IS the auto-truncate boundary

With `--auto-truncate=true`, individual inputs are truncated at `min(model_native_max, --max-batch-tokens)`. So `--max-batch-tokens=1024` on a model with native 8192 max → all inputs truncated at 1024.

This matters for the **reranker** (BGE-Reranker-v2-m3 was trained at `max_length=1024` per HF disc #9; technical max 8192). Setting `--max-batch-tokens=1024` enforces the trained ceiling — bumping past 1024 lets untrained-length inputs through and degrades quality.

For **BGE-M3** (trained at full XLM-R 8192), `--max-batch-tokens=32768` (or higher) only constrains pack budget, not per-input length — the model's 8192 native max binds first. Pack-budget bumps do not hurt quality for the embedder.

Through LiteLLM below v1.109.0 the TEI rerank request always carried `truncate: false`, which overrides `--auto-truncate`: a document over the limit returned HTTP 413 instead of being cut. From v1.109.0 LiteLLM omits the field unless the caller sets `truncate`, so the TEI flag applies.

To relax the reranker batch budget for throughput, raise `--max-concurrent-requests=1024` (queue admission) and `--max-client-batch-size=128` (per-client cap) — leave `--max-batch-tokens=1024` to preserve quality.

## 5. TEI Docker image arch matching

The generic `text-embeddings-inference:cuda-1.10` image picks a binary by compute capability: 7.5, 9.0, 10.0 and 12.0 get native builds, but **every 8.x GPU (8.6, 8.9) runs the SM 8.0 build**, where Candle's FlashBert JIT-compiles kernels at runtime and can hang silently for >10 minutes (eventually liveness-killed). Any other capability (6.1, 12.1) exits at start with `cuda compute cap N is not supported`. Use the arch-specific tag:

| GPU family | Compute capability | TEI image tag |
|---|---|---|
| Pascal (1050 Ti, 1080 Ti) | 6.1 | none — build from source with `CUDA_COMPUTE_CAP=61` |
| Turing (T4, 2080 Ti, 16xx) | 7.5 | `turing-1.10` (experimental; FlashAttention off by default) |
| Ampere datacenter (A100, A30) | 8.0 | `1.10` |
| Ampere 8.6 (A10, A40, RTX 30xx) | 8.6 | `86-1.10` |
| Ada Lovelace (RTX 40xx) | 8.9 | `89-1.10` |
| Hopper (H100/H200) | 9.0 | `hopper-1.10` |
| Blackwell datacenter (B200, GB200) | 10.0 | `100-1.10` (experimental) |
| Blackwell consumer (RTX 50xx, RTX PRO 6000) | 12.0 | `120-1.10` (experimental) |
| Blackwell GB10 (DGX Spark) | 12.1 | `121-1.10` (experimental, multi-arch) |

If the image tag does not match the GPU, expect either silent hang at warmup OR much slower throughput from FlashAttention disabled. FlashBert requires compute capability ≥ 7.5 — Pascal cannot use it at all and falls back to slower kernels.

## 6. Open WebUI concurrent fan-out can overwhelm TEI

A 100-chunk knowledge-base file at default Open WebUI config (`RAG_EMBEDDING_CONCURRENT_REQUESTS=0` = unlimited, `RAG_EMBEDDING_BATCH_SIZE=1`) fires 100 concurrent embed requests via `asyncio.gather`. TEI's `--max-concurrent-requests` (default 512) is the queue cap; beyond which requests get HTTP 429. From v0.14.0 Open WebUI retries a 429 up to `EMBEDDING_MAX_RETRIES` (default `2`) times, so a brief burst now succeeds slowly and a sustained one still fails the file.

**Fix (Open WebUI side, preferred):** bound the fan-out:

```
RAG_EMBEDDING_CONCURRENT_REQUESTS=4
RAG_EMBEDDING_BATCH_SIZE=32
```

Small concurrency × bigger batches reduces request count 32× while keeping pipelining healthy. TEI's batching fuses adjacent requests anyway — bigger client batches do not hurt internal throughput.

**Fix (TEI side, defensive):** raise the queue cap:

```yaml
args:
  - --max-concurrent-requests=1024
```

## 7. `RAG_EXTERNAL_RERANKER_URL` is exact-URL, not auto-append

The embed URL auto-appends `/embeddings` (`generate_openai_batch_embeddings` in `retrieval/utils.py`). The rerank URL does NOT (`ExternalReranker.predict` in `retrieval/models/external.py`: `requests.post(f'{self.url}', ...)`). Mirror the embed convention and the request 404s.

```
RAG_OPENAI_API_BASE_URL=http://litellm:4000/v1            # → POSTs to /v1/embeddings
RAG_EXTERNAL_RERANKER_URL=http://litellm:4000/v1/rerank   # ← MUST include /v1/rerank
```

## 8. ChromaDB vector_db storage growth

Open WebUI's default vector backend is ChromaDB (SQLite). Growth math for BGE-M3 embeddings (1024-dim fp32) at Open WebUI defaults (chunk size 1024 characters from v0.13.1, 1000 before; overlap 100):

```
Per chunk:  ~4 KB embedding + ~3-4 KB HNSW index + ~1 KB chunk text + metadata
            ≈ 10-12 KB total
≈ 1.4 × source PDF size, indexed.
```

For a 9 MB source PDF (~600 chunks): ~13 MB in `/data/vector_db`. Acceptable up to a few hundred MB. Past 1 GB consider switching to pgvector with `halfvec` (50% storage reduction) via `VECTOR_DB=pgvector`. Past 10 GB, evaluate a dedicated vector DB.

## 9. LiteLLM model_list — do not request features TEI does not honour

Common mistake: copying full OpenAI embedding entries (`encoding_format`, `dimensions`, etc.) for TEI-backed models. TEI does not honour OpenAI's `dimensions` parameter (no Matryoshka support in BGE-M3). Stick to the minimum-viable spec.

```yaml
- model_name: BAAI/bge-m3
  litellm_params:
    model: openai/BAAI/bge-m3
    api_base: http://tei:8080/v1
    api_key: dummy
    encoding_format: float       # ← only the load-bearing field
  model_info:
    max_input_tokens: 8192
    output_vector_size: 1024
    mode: embedding
```
