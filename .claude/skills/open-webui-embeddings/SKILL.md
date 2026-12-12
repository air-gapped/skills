---
name: open-webui-embeddings
description: |-
  Choose and wire open-weights embedding + reranker models into Open WebUI's RAG pipeline, across TEI, vLLM, OpenRouter or LiteLLM. Covers model selection on current MTEB data (quality, zero-shot contamination, and a FLOPs-based throughput model, since no leaderboard publishes speed), the query/document prefix strings each model needs and the PREFIX_FIELD_NAME mode switch that silently eats them, the exact wire shapes Open WebUI sends (URL auto-append on embed but NOT rerank; strict Cohere rerank shape), per-backend cliffs (LiteLLM encoding_format=null, TEI 422s, vLLM registry gaps and pooling fallbacks, OpenRouter's rerank shape), and copy-paste config per model.
when_to_use: |-
  Trigger on "open-webui rag", "RAG_OPENAI_API_BASE_URL", "RAG_EXTERNAL_RERANKER_URL", "ExternalReranker", "Cohere rerank shape", "RAG_EMBEDDING_CONCURRENT_REQUESTS", "encoding_format null", "tei docker image hangs"; on model choice: "which embedding model for open-webui", "best reranker", "embeddinggemma", "qwen3-embedding", "qwen3-reranker", "bge-m3", "multilingual-e5", "nemotron embed", "MTEB leaderboard", "embedding throughput"; on prefixes: "RAG_EMBEDDING_QUERY_PREFIX", "RAG_EMBEDDING_PREFIX_FIELD_NAME", "query: passage: prefix", "rag quality dropped after model swap"; and on backends: "vllm embedding serve", "openrouter embeddings", "openrouter rerank". NOT for Open WebUI chat-completion routing, multimodal, or UI/auth; or in-process sentence-transformers embedding.
---

# Open WebUI RAG — embedding + reranking models and backends

**Almost every failure here degrades quality silently** — right HTTP status, right vector dimension, worse answers. Catch it at config time with the checks below; a RAG that "feels worse" is already the late signal.

**Two layers, kept separate:**

- **Open WebUI's side is backend-agnostic.** `RAG_EMBEDDING_ENGINE=openai`, the `/v1/embeddings` payload, prefix handling, batching and concurrency are identical for TEI, vLLM, OpenRouter and OpenAI itself. That layer is this file plus `references/prefix-models.md`.
- **The serving layer differs per backend** and lives in `references/backends.md` (+ the TEI-specific cliffs in `references/gotchas.md` §2-§6, §9).

Wire shapes, defaults and env behaviour below hold for Open WebUI v0.11.0 through v0.14.0. Version-gated behaviour is marked with its release in place; to check a claim in source, resolve the file and symbol name given here, never a line number (`references/sources.md`).

## Start here

| Task | Go to |
|---|---|
| Pick an embedder or reranker (quality + speed + price) | `references/model-selection.md` |
| Copy a working config for a specific model | `references/model-selection.md` §Open WebUI config, per model |
| Know which prefix strings a model needs, and why they vanish | `references/prefix-models.md` |
| Serve it on TEI / vLLM / OpenRouter / behind LiteLLM | `references/backends.md` |
| Fix a specific HTTP error | §Triage table below |

**Before choosing a model:**

1. **A weak reranker is worse than no reranker.** `bge-reranker-v2-m3` (the worked example in `references/end-to-end-config.md`) scores *below* the un-reranked baseline on MTEB-R and MMTEB-R. Prefer `Qwen3-Reranker-0.6B` at identical size and cost.
2. **BGE-M3 is the only prefix-free model in common use.** Every migration off it inherits query/document prefix configuration, and getting that wrong costs quality with no error.
3. **Read MTEB's zero-shot column before its scores.** The current #1 sits at 78% zero-shot — up to 22% of the benchmark may be in its training data.

**Siblings in the `open-webui` plugin.** Setting these values *through the REST
API* rather than the settings UI — and the knowledge/RAG endpoints that ingest
documents — is the **`open-webui-api`** skill. Running more than one Open WebUI
replica, where RAG requests and their WebSocket streams must survive hitting a
different pod, is **`open-webui-valkey-websocket`**.

## The architecture in 30 seconds

Open WebUI terminates two contracts. Anything that speaks both works:

```
Open WebUI ──embed──→  POST {RAG_OPENAI_API_BASE_URL}/embeddings   OpenAI shape
           └─rerank──→ POST {RAG_EXTERNAL_RERANKER_URL}            Cohere shape, strict
```

| Backend | Embed | Rerank |
|---|---|---|
| TEI | direct — serves `/v1/embeddings` natively | ❌ native `/rerank` is `{query, texts}` → 422. **Needs LiteLLM** to translate |
| vLLM | direct — `--runner pooling` | via score API / a shim |
| OpenRouter | direct | direct — its `/api/v1/rerank` is already Cohere-shaped |
| + LiteLLM | proxy: virtual keys, rate limits, logging | proxy + shape translation |

The one hard constraint: **TEI rerank cannot be wired directly.** Its shape is
`{query, texts}` → `[{index, score}]`; Open WebUI demands
`{model, query, documents, top_n}` → `{results: [{index, relevance_score}]}`.
Everything else is a preference. Details in `references/backends.md`.

## Slim image (v0.11.4+) makes external embedding mandatory

The `slim` container variant (`USE_SLIM_DOCKER=true`) ships with no local embedding or reranking model. It still starts and chats fine unconfigured — it only fails once knowledge search is actually used.

| Slim requirement | What happens if unmet |
|---|---|
| `RAG_EMBEDDING_ENGINE` must be `openai`, `ollama`, or `azure_openai` | Saving embedding settings 400s: `Slim requires an external embedding engine (openai, ollama, azure_openai).` |
| No local reranker is ever loaded | Falls back to cosine scoring (Open WebUI's normal no-reranker behavior) unless `RAG_RERANKING_ENGINE=external` (or `decisions`) is set |
| `VECTOR_DB` defaults to `pgvector`, not `chroma`; knowledge search works only through pgvector | Any other `VECTOR_DB` still starts — the failure arrives on the first search, not at boot. Test a search after deploying |
| File storage must be `local` or (v0.12.0+) `s3`, not GCS/Azure | Configuring GCS or Azure (or S3 below v0.12.0) fails at startup on slim |

Once the external embedder/reranker is wired, every rule elsewhere in this file applies unchanged: prefixes (`references/prefix-models.md`), the strict Cohere rerank shape (§Wire shapes below), and the weak-reranker warning above.

## Wire shapes (exact)

### Embed — Open WebUI code path

`backend/open_webui/retrieval/utils.py` `agenerate_openai_batch_embeddings` (the async path RAG calls; the sync twin `generate_openai_batch_embeddings` sends the same body):

```http
POST {RAG_OPENAI_API_BASE_URL}/embeddings        ← URL is auto-appended
Authorization: Bearer {RAG_OPENAI_API_KEY}
Content-Type: application/json

{"input": ["text1", "text2", ...], "model": "{RAG_EMBEDDING_MODEL}"}
```

Response parsed as `data["data"][i]["embedding"]` (OpenAI shape).

Async fan-out (`get_embedding_function` in `utils.py`): chunks bundled into batches of `RAG_EMBEDDING_BATCH_SIZE` (default `1`); all batches dispatched concurrently via `asyncio.gather`, wrapped in an `asyncio.Semaphore` only when `RAG_EMBEDDING_CONCURRENT_REQUESTS` is non-zero (default `0` = unlimited). A 100-chunk file at default config fires **100 concurrent single-chunk requests**. From v0.12.5 file ingestion runs in waves of `RAG_EMBEDDING_BUFFER_SIZE` chunks (default `1000`, rounded up to a multiple of the batch size), each embedded and stored before the next, so at most that many are in flight; a failure part-way rolls back the rows already inserted. Memory embedding is not buffered. From v0.14.0 an embed request answered 429, 500, 502, 503 or 504, or failing on connection or timeout, is retried `EMBEDDING_MAX_RETRIES` times (default `2`, honouring `Retry-After` up to 10 s) before the file fails; `AIOHTTP_CLIENT_TIMEOUT_EMBEDDING` bounds one stalled request. Retries hide a backend that is merely overloaded: still cap concurrency.

### Rerank — Open WebUI code path

`backend/open_webui/retrieval/models/external.py` `ExternalReranker.predict`:

```http
POST {RAG_EXTERNAL_RERANKER_URL}                 ← URL is exact, NOT appended
Authorization: Bearer {RAG_EXTERNAL_RERANKER_API_KEY}
Content-Type: application/json

{"model": "{RAG_RERANKING_MODEL}", "query": "...",
 "documents": ["doc1", "doc2", ...], "top_n": <len(documents)>}
```

Response parsed: `data["results"]` sorted by `index`, extracts `relevance_score`. Cohere shape, strict.

With `ENABLE_FORWARD_USER_INFO_HEADERS=true`, rerank calls from chat knowledge search, the built-in knowledge tool and the collection-query API carry the user headers only from v0.12.0; earlier they went out anonymous while the same search's embed calls did not. A reranker that authenticates or rate-limits per user needs v0.12.0+.

Failure handling: `requests.post()` exception or non-2xx → `predict()` returns `None` → retrieval silently downgrades to **un-reranked hybrid order**. No user-visible error in Open WebUI. **Always alert on rerank-side 4xx in TEI/LiteLLM logs.**

`RAG_RERANKING_ENGINE=decisions` (v0.14.0) speaks a different protocol (`POST {url}/decisions`, path appended). Keep `external` for every Cohere-shape endpoint.

## Open WebUI environment variables

From v0.14.0 the embedding, reranking and retrieval variables also exist without the `RAG_` prefix (`EMBEDDING_MODEL`, `EMBEDDING_BATCH_SIZE`, `RERANKING_MODEL`, `EXTERNAL_RERANKER_URL`, `EMBEDDING_PREFIX_FIELD_NAME`, `EMBEDDING_OPENAI_API_BASE_URL`, `EMBEDDING_OPENAI_API_KEY`). The `RAG_` names below work on every version; when both are set the unprefixed one wins.

**Every variable below except `RAG_EMBEDDING_PREFIX_FIELD_NAME` seeds the database on first boot only** (the two prefix strings too, from v0.12.5). After that the stored value wins and an env change does nothing — on an existing install, change it in Admin Settings > Documents or through the REST API (`open-webui-api`), or set `ENABLE_PERSISTENT_CONFIG=false` to make env authoritative (UI edits then stop surviving restarts).

| Variable | Mode | Notes |
|---|---|---|
| `RAG_EMBEDDING_ENGINE` | embed | Set to `openai`. Works for OpenAI, LiteLLM, TEI direct, vLLM direct — anything OpenAI-compat. |
| `RAG_OPENAI_API_BASE_URL` | embed | Open WebUI appends `/embeddings`. `http://litellm:4000/v1`, `http://tei:8080/v1`, `http://vllm:8000/v1`, or `https://openrouter.ai/api/v1`. |
| `RAG_OPENAI_API_KEY` | embed | Bearer token. TEI ignores it; LiteLLM and OpenRouter enforce it. |
| `RAG_EMBEDDING_MODEL` | embed | Sent in payload as `model`. Must match the backend's served name exactly — LiteLLM `model_name`, vLLM `--served-model-name`, or the OpenRouter model id. Case-sensitive. |
| `RAG_EMBEDDING_BATCH_SIZE` | embed | Texts per HTTP request. Default `1` — **one round-trip per chunk**, usually the single biggest ingestion bottleneck. `32` is a safe default. Legacy alias `RAG_EMBEDDING_OPENAI_BATCH_SIZE` still honoured. |
| `RAG_EMBEDDING_CONCURRENT_REQUESTS` | embed | Concurrency cap. Default `0` = unlimited (`asyncio.gather` without semaphore). Set to 4-8 so a large upload doesn't burst the backend into 429s. |
| `RAG_EMBEDDING_PREFIX_FIELD_NAME` | embed | **A mode switch, not a value — leave UNSET for `RAG_EMBEDDING_ENGINE=openai`.** Unset = prefix is string-prepended to the text (what vLLM/LiteLLM/TEI need); set = prefix is sent as a separate JSON field, which only Ollama's native API understands. Setting it empty (`""`, or a k8s `name:` with no `value:`) silently disables prefixes. See `references/prefix-models.md`. |
| `RAG_EMBEDDING_QUERY_PREFIX` / `RAG_EMBEDDING_CONTENT_PREFIX` | embed | The query and document label strings. Unused for BGE-M3 (symmetric); **required** for every other mainstream embedder — e5, EmbeddingGemma, Qwen3-Embedding are all asymmetric. Exact per-model strings in `references/prefix-models.md`. From v0.12.5 stored settings like the rest (Admin Settings > Documents > Embedding > Advanced, or the API; no restart) — but the admin field drops the newline in Qwen3/e5-instruct prefixes, so set those via the API. v0.12.4 and earlier: env-only, restart to apply. |
| `RAG_RERANKING_ENGINE` | rerank | Set to `external` for Cohere-shape endpoints. |
| `RAG_EXTERNAL_RERANKER_URL` | rerank | **Full URL including path** (no auto-append). `http://litellm:4000/v1/rerank` or `https://openrouter.ai/api/v1/rerank`. |
| `RAG_EXTERNAL_RERANKER_API_KEY` | rerank | Bearer token. |
| `RAG_RERANKING_MODEL` | rerank | Sent in payload as `model`. Match the backend's served name. |
| `RAG_EXTERNAL_RERANKER_TIMEOUT` | rerank | Seconds. Bump for very large `Top_K × Hybrid Search` candidate pools. |

Further ingestion and retrieval env vars arrived after v0.11.0 (`RAG_EMBEDDING_BUFFER_SIZE`, `RAG_SOURCE_METADATA_KEYS`, `RAG_METADATA_MAX_VALUE_CHARS`, `ENABLE_KNOWLEDGE_FILE_RETENTION`, `PGVECTOR_ITERATIVE_SCAN`, `EMBEDDING_MAX_RETRIES`, `RAG_FULL_TEXT_THRESHOLD`), and v0.13.1 changed unsaved defaults (`CHUNK_SIZE` 1024 characters, `RAG_TOP_K` and `RAG_TOP_K_RERANKER` 10): defaults and effects in `references/ingestion.md`.

## Version floors

Run **Open WebUI ≥ v0.12.2** (the security floor; the RAG fixes need ≥ v0.11.4, and never exactly v0.11.0, which answers as though the knowledge base were empty), with the **pgvector extension ≥ 0.8** when `VECTOR_DB=pgvector`, and **LiteLLM ≥ v1.112.2** when it is in the path (rotate the backend API keys if an older proxy was exposed). Each fix below these floors is silent: cross-tenant results, lost recall, overwritten provider settings, stale citations. The failure and extra action per floor: `references/version-floors.md`.

## Done when — after wiring a backend or swapping a model

Run the checks with the values Open WebUI has **stored** (Admin Settings > Documents, or the API): env vars only seed the database on first boot.

```bash
# BASE_URL KEY EMBED_MODEL RERANK_URL RERANK_KEY RERANK_MODEL = the stored RAG_* values
# 1. Embed. Open WebUI appends /embeddings. Expect the model's dimension (bge-m3: 1024).
curl -s "$BASE_URL/embeddings" -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -d "{\"input\":[\"hello\"],\"model\":\"$EMBED_MODEL\"}" | jq '.data[0].embedding | length'
# 2. Rerank. The URL exactly as stored, no append. Expect 2xx and a relevance_score per document.
curl -s "$RERANK_URL" -H "Authorization: Bearer $RERANK_KEY" -H 'Content-Type: application/json' \
  -d "{\"model\":\"$RERANK_MODEL\",\"query\":\"q\",\"documents\":[\"a\",\"b\"],\"top_n\":2}" \
  | jq '.results[] | {index, relevance_score}'
```

3. Any embedder other than BGE-M3: the prefix check in `references/prefix-models.md` §Verifying the prefix is actually applied passes.
4. After an embedding-model swap: every knowledge base is re-embedded (`references/model-selection.md` §Switching models invalidates the index).
5. One uploaded file shows extracted text at `GET /api/v1/files/{id}`. Knowledge-base listings omit extracted text from v0.11.0, so an empty listing proves nothing (`references/ingestion.md`).
6. Rerank-side 4xx in the TEI/LiteLLM/vLLM logs raises an alert: Open WebUI drops to un-reranked order without any error of its own.

## Triage table

| Symptom | First check | Where |
|---|---|---|
| Embed returns 400 with `encoding_format: expected value` | LiteLLM < v1.85.0 sends `null` — upgrade, or pin `encoding_format: float` in litellm_params | `references/gotchas.md` §1 |
| Embed returns 422 with `inputs: data did not match...` | Switch to openai driver — HF driver's task_type detection failed | `references/gotchas.md` §2 |
| Rerank returns 422 with `batch size N > maximum allowed batch size M` | Bump TEI `--max-client-batch-size` | `references/gotchas.md` §3 |
| Rerank returns 404 on `POST /v1` | Open WebUI rerank URL needs full path including `/v1/rerank` | `references/gotchas.md` §7 |
| Open WebUI "Retrieved 1 source" but answer quality dropped | Rerank is silently 4xx — check TEI/LiteLLM logs | `references/gotchas.md` §3 |
| Retrieval quality dropped after an embedding-model swap, no errors anywhere | Asymmetric model needs query/document prefixes, or `PREFIX_FIELD_NAME` is set and eating them | `references/prefix-models.md` |
| TEI pod hangs at "Starting FlashBert model" | Wrong arch image — match GPU compute capability | `references/gotchas.md` §5 |
| TEI returns 429 during knowledge-base upload | Open WebUI concurrency too high; cap `RAG_EMBEDDING_CONCURRENT_REQUESTS` | `references/gotchas.md` §6 |
| Memory reindex (admin Reindex button, user reset, or after an embedding-model change) fails with 429s | Before v0.12.2 memory reindex sent one request per memory at once, ignoring the concurrency cap and batch size — upgrade | fixed v0.12.2 |
| Reranker quality degraded since recent config change | `--max-batch-tokens` past trained ceiling lets long inputs through | `references/gotchas.md` §4 |
| `vector_db` directory growing fast | ChromaDB is fine to ~1 GB; past that switch to pgvector halfvec | `references/gotchas.md` §8 |
| Answers got worse after *adding* a reranker | Weak rerankers score below the no-rerank baseline — check the model, not the wiring | `references/model-selection.md` §Rerankers |
| Ingestion is slow regardless of GPU | `RAG_EMBEDDING_BATCH_SIZE` defaults to `1` — one HTTP round-trip per chunk | `references/model-selection.md` §throughput |
| vLLM returns 200 but retrieval is nonsense | Architecture missing from vLLM's `_EMBEDDING_MODELS` → generic last-token pooling fallback | `references/backends.md` §vLLM |
| vLLM 400s on long chunks where TEI was fine | vLLM errors on over-length pooling input; TEI auto-truncates | `references/backends.md` §vLLM |
| OpenRouter rerank returns 200, ordering unchanged | Response shape must be `{results:[{index, relevance_score}]}` or `predict()` returns `None` | `references/backends.md` §OpenRouter |
| A vector-store outage logs hundreds of near-identical tracebacks per message | Expected before v0.11.4 — one record now names every failed collection instead of one full traceback per collection | fixed v0.11.4, PR #29981 |

## Reference index

- **`references/model-selection.md`** — which embedder and which reranker. MTEB scores with the zero-shot contamination column, a FLOPs/MFU throughput model (no leaderboard publishes speed), the reranker table including the below-baseline finding, OpenRouter's free tier with real prices, and a complete copy-paste Open WebUI config block per model. **Load first when choosing or replacing a model.**
- **`references/prefix-models.md`** — symmetric vs asymmetric embedders, exact prefix strings per model, the `PREFIX_FIELD_NAME` mode switch, post-transformer module stacks, and a numerical check that prefixes are really applied. Load whenever the embedder is **not** BGE-M3.
- **`references/backends.md`** — TEI, vLLM, OpenRouter and LiteLLM as peers: which to pick, serving commands, vLLM registry gaps and pooling fallbacks, OpenRouter's API quirks, and how to verify a backend swap numerically.
- **`references/gotchas.md`** — nine gotchas with HTTP error strings, root causes, and fixes. §2-§6 and §9 are TEI-specific; §1 is LiteLLM; §7-§8 are backend-agnostic. Load when the triage table points here.
- **`references/end-to-end-config.md`** — one fully worked TEI + LiteLLM + Open WebUI deployment. Historical worked example (BGE-M3 + BGE-Reranker-v2-m3): correct as a *TEI wiring* reference, but see `model-selection.md` before adopting those two models.
- **`references/version-floors.md`** — per-release silent RAG failures (empty-KB regression, cross-tenant results, pgvector recall and index, settings overwrite, loader fixes) with the action beyond upgrading. Load when pinning or upgrading Open WebUI or LiteLLM.
- **`references/ingestion.md`** — ingestion and knowledge-base env vars added after v0.11.0, and why only `GET /api/v1/files/{id}` proves extraction. Load when tuning ingestion or scripting an ingestion check.
- **`references/performance.md`** — cross-engine numerical-identity check + the measured throughput baseline that calibrates the estimates in `model-selection.md`.
- **`references/sources.md`** — authoritative source files and PR/issue URLs. Load to verify a claim or run `freshen` mode.
