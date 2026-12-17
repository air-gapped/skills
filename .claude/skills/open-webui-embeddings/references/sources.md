# Sources

Freshened: 2026-12-17 — probed against Open WebUI v0.14.1 (2026-12-17, latest; diff v0.14.0..v0.14.1 of `retrieval/`, `routers/retrieval.py`, `routers/openai.py`, `config.py`, `env.py`, `storage/provider.py`, requirements). Wire shapes, env defaults, retry loop, slim guards and `ExternalReranker` unchanged; code anchors re-resolved at v0.14.1; added the ColBERT install note and Reindex Vectors (a v0.14.0 feature: listed in the v0.14.0 CHANGELOG section). Other rows keep their 2026-12-09 probe (TEI v1.10.1, LiteLLM v1.113.1, vLLM v0.35.0 not re-run).

Freshened: 2026-12-09 — every row probed against Open WebUI v0.14.0 (2026-12-07, latest), TEI v1.10.1 (2026-12-02, latest; no commits on main since), LiteLLM v1.113.1 (2026-12-09) and vLLM v0.35.0 (2026-12-08, stable).

Authoritative references underlying this skill. Read these when this skill is wrong.

> **Version note.** Line numbers below are resolved at open-webui **v0.14.1**
> (2026-12-17). They have moved on every release since 0.9.x — re-resolve by
> symbol name, never by remembered line number. Behaviour re-read at v0.14.1 and
> unchanged since v0.14.0: embed URL auto-append (`f'{url}/embeddings'`), payload
> `{input, model}`, parse `data['data'][i]['embedding']`; rerank exact-URL,
> Cohere body `{model, query, documents, top_n=len(documents)}`, parse
> `data['results']` → `relevance_score`, `return None` on non-2xx and on missing
> `results`. Env defaults unchanged: `RAG_EMBEDDING_BATCH_SIZE` 1 (legacy alias
> `RAG_EMBEDDING_OPENAI_BATCH_SIZE`), `RAG_EMBEDDING_CONCURRENT_REQUESTS` 0,
> reranker keys empty strings. Changed since v0.13.0: every embedding, reranking and
> retrieval variable gained an unprefixed name (`EMBEDDING_MODEL`, …) with the
> `RAG_` name kept as fallback (v0.14.0); embed requests retry (v0.14.0); unsaved
> `CHUNK_SIZE` / top-k defaults (v0.13.1). `PersistentConfig` no longer exists;
> persisted settings are the `DEFAULT_CONFIG` dict, seeded into the DB by
> `Config.seed_defaults` (insert-if-missing). The dict also holds the two prefix strings.

| Topic | Reference | Last verified | Pinned |
|---|---|---|---|
| ColBERT no longer bundled | v0.14.1 release notes ("ColBERT reranking ... install colbert-ai==0.2.22"); `backend/requirements-slim.txt` at v0.14.1 (line commented out: "optional: install manually if using ColBERT reranking"); `backend/open_webui/retrieval/models/colbert.py` raises `ImportError('colbert-ai is required ... pip install colbert-ai==0.2.22')`; selected in `routers/retrieval.py` for `jinaai/jina-colbert-v2` | 2026-12-17 | open-webui **v0.14.1** |
| Reindex Vectors | v0.14.0 release notes ("Background search reindex", CHANGELOG.md at v0.14.0); `routers/retrieval.py` `GET`/`POST /reindex` (router prefix `/api/v1/retrieval`, `main.py` line 801), `reindex_all_vectors` → `reindex_knowledge_file_vectors` (`routers/knowledge.py` line 395, deletes then rebuilds each collection), `reindex_file` (line 1690) | 2026-12-17 | open-webui **v0.14.0** (routes unchanged at v0.14.1) |
| Unknown-model error on embeddings | v0.14.1 release notes ("OpenAI model selection"); `routers/openai.py` `embeddings` raises 404 `MODEL_NOT_FOUND`. This is Open WebUI's own `/openai/embeddings` proxy; RAG embedding calls `agenerate_openai_batch_embeddings` directly and never reaches it | 2026-12-17 | open-webui **v0.14.1**; not a skill claim |
| Slim image S3 storage | v0.12.0 release notes ("S3 file storage on the slim image ... Google Cloud and Azure storage still need the standard image", commit 425da8b6); `backend/open_webui/storage/provider.py` line 349 at v0.14.1 ("Slim supports local and S3 file storage"); `routers/retrieval.py` lines 595 and 1046 slim 400s | 2026-12-17 |
| Open WebUI embed code | `backend/open_webui/retrieval/utils.py` (`generate_openai_batch_embeddings` line 862, async `agenerate_openai_batch_embeddings` line 892 using the pooled `get_session()`; `get_embedding_function` line 1084, semaphore line 1141, `asyncio.gather` line 1152; `generate_embeddings` line 1184 with mode-A prepend at 1195-1199 and the retry loop from 1202 over `EMBEDDING_RETRY_STATUS_CODES` {429,500,502,503,504}, line 859) | 2026-12-17 | open-webui **v0.14.1**; file 1978 lines (v0.14.1 drops langchain retrievers for in-file BM25 plus reciprocal-rank fusion; embed path untouched). Wire shape unchanged: `f'{url}/embeddings'`, payload `{input, model}`, parse `data['data'][i]['embedding']` |
| Open WebUI rerank code | `backend/open_webui/retrieval/models/external.py` (`ExternalReranker` line 13, `predict` line 26, `requests.post` line 48); new sibling `retrieval/models/decisions.py` (`DecisionsReranker`, `POST {url}/decisions`, selected by `RAG_RERANKING_ENGINE=decisions`) | 2026-12-17 | open-webui **v0.14.1**; 68 lines, file unchanged since v0.14.0, body `{model, query, documents, top_n=len(docs)}` unchanged, still synchronous `requests.post`, `None` on error or missing `results` |
| Open WebUI RAG config keys | `backend/open_webui/config.py` (unprefixed names with `RAG_` fallbacks: `EMBEDDING_BATCH_SIZE` line 1055, `EMBEDDING_CONCURRENT_REQUESTS` 1063, prefix trio 1067-1071, `RERANKING_ENGINE` 1073, `EXTERNAL_RERANKER_URL` 1092, `CHUNK_SIZE` 1109 default 1024, `FULL_TEXT_THRESHOLD` 977; `DEFAULT_CONFIG` line 3092, `rag.*` keys 3138-3225) | 2026-12-17 | open-webui **v0.14.1**; 3592 lines (+58 are canvas, artifacts, tether, SAML keys; no embedding key changed). The `RAG_`-dropping rename is in the v0.14.0 release notes ("Document environment variables"); defaults unchanged except `CHUNK_SIZE` 1000→1024 and `RETRIEVAL_TOP_K` / `RERANKING_TOP_K` 3→10 (v0.13.1 notes, "Retrieval defaults") |
| LiteLLM HF embedding handler | `litellm/llms/huggingface/embedding/transformation.py` (`HuggingFaceEmbeddingConfig` line 74) | 2026-12-09 | litellm tag **v1.113.1** (latest, 2026-12-09); no behavioural change since v1.106.6 (commits to the directory are typing refactors and a timeout fix, #48593); no file under `litellm/llms/huggingface` changed between v1.112.3 and v1.113.1 |
| LiteLLM HF rerank handler | `litellm/llms/huggingface/rerank/transformation.py` (`HuggingFaceRerankConfig` line 53, maps `documents` → `texts`, forwards `truncate`) | 2026-12-09 | litellm **v1.113.1**. PR 48706 (`fix(huggingface): stop forcing truncate=false on TEI rerank`, merged 2026-10-28, merge `4ce260254`) is in v1.109.0 and later, absent from the v1.108.x line |
| LiteLLM `encoding_format` fix | https://github.com/BerriAI/litellm/pull/25395 — `fix(embedding): omit null encoding_format for openai requests`, MERGED 2026-04-12 | 2026-12-09 | PR 25395 |
| LiteLLM `encoding_format` revert | https://github.com/BerriAI/litellm/pull/25698 — `Revert "fix(embedding): omit null encoding_format..."`, MERGED 2026-04-14 (2 days after the fix) | 2026-12-09 | **revert still stands** |
| LiteLLM `encoding_format` issue | https://github.com/BerriAI/litellm/issues/25388 — `[Bug] LiteLLM sends encoding_format: None causing Gitee AI and SiliconFlow API errors`, CLOSED 2026-04-14 | 2026-12-09 | issue 25388 |
| LiteLLM `encoding_format` default → float | https://github.com/BerriAI/litellm/pull/26976 — `feat(embedding): default OpenAI-path encoding_format to float`, MERGED 2026-05-01 (merge `0b87bdff`). Ancestry: in v1.85.0 and v1.94.0, absent from v1.84.0/v1.84.1. Resolution order request/`litellm_params` → `LITELLM_DEFAULT_EMBEDDING_ENCODING_FORMAT` → `float` | 2026-12-09 | first release v1.85.0 |
| LiteLLM `encoding_format` omitted when unset | https://github.com/BerriAI/litellm/pull/38774 — `fix(embeddings): omit encoding_format when the client omits it on OpenAI-compatible calls`, MERGED 2026-09-01 (merge `6661e915`); in v1.101.0, absent from v1.100.0. Code at v1.113.1: `litellm/main.py` pops `encoding_format` when the resolved value is None/`"none"` (lines 7550-7558) | 2026-12-09 | first release v1.101.0 |
| TEI HTTP routes (`/v1/embeddings`, `/rerank`, `/embed`) | `router/src/http/server.rs` (`path = "/v1/embeddings"` line 1107, `"/rerank"` 285, `"/embed"` 564; v1.10.0 adds `--root-path` / `ROOT_PATH`, which mounts every route under a prefix) | 2026-12-09 | TEI **v1.10.1** (2026-12-02, isLatest; v1.10.0 2026-11-25) |
| TEI CLI defaults | `router/src/main.rs` (`max_concurrent_requests` default 512 line 60; `max_client_batch_size` default 32 line 82) | 2026-12-09 | re-resolved at tag **v1.10.1**: unchanged |
| TEI `cuda-` image arch dispatch | `cuda-all-entrypoint.sh` @ v1.10.1: 75→router-75, 80–89→router-80, 90→router-90, 100→router-100, 120→router-120, else `cuda compute cap N is not supported` + exit 1 | 2026-12-09 | v1.10.1 |
| TEI image tags (`turing-1.10` exp., `1.10` for A100, `86-1.10`, `89-1.10`, `hopper-1.10`, `100/120/121-1.10` exp.) | https://github.com/huggingface/text-embeddings-inference#docker-images — README image-tag table | 2026-12-09 | TEI README @ main (`e5bae877`) and v1.10.1; `hpu-1.10.1` images are unavailable (not used here) |
| BGE-Reranker-v2-m3 trained max_length=1024 | https://huggingface.co/BAAI/bge-reranker-v2-m3/discussions/9 — maintainer Shitao: "max length of this model is 8192, ... we fine-tune this model with a max length of 1024, so we recommend to set max_length=1024" | 2026-12-09 | discussion 9 (re-read with bare curl) |
| Slim image cuts local embedding/reranking models | https://github.com/open-webui/open-webui/commit/cb942bb94c8dc7941336088fb3392e2398ff56c1 — `Dockerfile`, `backend/requirements-slim.txt`, `backend/open_webui/routers/retrieval.py` (`USE_SLIM` guards at v0.14.0 lines 156, 179, 590, 1003, 1367; slim `VECTOR_DB` default `pgvector` in `config.py` line 484). v0.14.0 allows `RAG_RERANKING_ENGINE=decisions` on slim | 2026-12-09 | first release v0.11.4; commit contained in v0.14.0 |
| pgvector multi-KB recall + connection-leak fix | https://github.com/open-webui/open-webui/pull/30142 — `retrieval/vector/dbs/pgvector.py`, adds `PGVECTOR_ITERATIVE_SCAN` (`config.py:726-728` at v0.14.0), MERGED 2026-09-18 | 2026-12-09 | v0.11.4 |
| pgvector index-built-too-early fix | https://github.com/open-webui/open-webui/pull/30143 — `retrieval/vector/dbs/pgvector.py` `_index_is_ready`/min_training_rows deferral, MERGED 2026-09-18 | 2026-12-09 | v0.11.4 |
| Knowledge folder deletion leaves stale index/blobs | https://github.com/open-webui/open-webui/commit/17dbc6f001aeea25ae1df528cb79bb272eca4a77 — `models/knowledge.py`, `routers/knowledge.py` (contained in v0.14.0) | 2026-12-09 | v0.11.4 |
| Docling failure/skip now fails the upload | https://github.com/open-webui/open-webui/pull/30107 — `retrieval/loaders/main.py:322-329` at v0.14.0, MERGED 2026-09-17 | 2026-12-09 | v0.11.4 |
| ftfy no longer partially rewrites extracted text | https://github.com/open-webui/open-webui/commit/1bfa59acb — `retrieval/loaders/main.py`, `ftfy.fix_text(..., unescape_html=False)` (line 387 at v0.14.0) | 2026-12-09 | v0.11.4 |
| Duplicate vector-search tracebacks per outage | https://github.com/open-webui/open-webui/pull/29981, MERGED 2026-09-16 | 2026-12-09 | v0.11.4 |
| `RAG_SOURCE_METADATA_KEYS` custom file metadata | https://github.com/open-webui/open-webui/pull/29499 — `backend/open_webui/env.py:367-369` (`RETRIEVAL_SOURCE_METADATA_KEYS`, `RAG_` name as fallback), `retrieval/utils.py:1467` at v0.14.0, MERGED 2026-09-03 | 2026-12-09 | v0.11.4 |
| `RAG_METADATA_MAX_VALUE_CHARS` / `ENABLE_KNOWLEDGE_FILE_RETENTION` | https://github.com/open-webui/open-webui/commit/278e97589e71d119b887d5bca9d6ae32912d1dff ; `backend/open_webui/config.py:1011` (retention), `env.py:881-886` (`VECTOR_METADATA_MAX_VALUE_CHARS`, `RAG_` name as fallback) at v0.14.0 | 2026-12-09 | v0.11.1 |
| Rerank calls carry user-info headers | https://github.com/open-webui/open-webui/pull/32061 — `fix: reranker gets no user info headers in chat and knowledge search`, MERGED 2026-10-08 (merge `c04c7ddae0`, contained in v0.14.0 by ancestry); fixes issue #32060 | 2026-12-09 | v0.12.0 |
| Memory reindex honours concurrency cap + batch size | https://github.com/open-webui/open-webui/pull/32420 — `fix: memory reindex ignores the Embedding Concurrent Requests limit`, MERGED 2026-10-14; v0.12.2 notes: "where it sent one request per memory at once and rate-limited providers failed most of them with 429 errors" | 2026-12-09 | v0.12.2 |
| Dev-only `/api/v1/retrieval/ef/{text}` route removed | https://github.com/open-webui/open-webui/pull/32869 — `refactor: remove unused development route`, MERGED 2026-10-21 (merge `d1e31cbb81`). Route present at v0.12.3, absent at v0.12.4 and at v0.14.0 | 2026-12-09 | v0.12.4 |
| `RAG_EMBEDDING_BUFFER_SIZE` waves | open-webui v0.12.5 commit `58536b65` (CHANGELOG 0.12.5 "Batched document embedding", fixes #33316); v0.14.0 `env.py:764-769` (`EMBEDDING_BUFFER_SIZE`, `RAG_` name as fallback; default 1000, ≤0/invalid → 1000), `routers/retrieval.py` `save_docs_to_vector_db` (waves, rollback on failure); memory paths unbuffered | 2026-12-09 | v0.12.5 |
| RAG env vars are first-boot seeds, DB wins after | open-webui v0.14.0 `config.py` `DEFAULT_CONFIG` (line 3042; `rag.embedding_*` incl. the two prefixes 3144-3153, `rag.reranking_*`, `rag.external_reranker_*` 3154-3159, `rag.openai.*` 3167-3168) → `models/config.py` `Config.seed_defaults` ("Existing DB values take precedence over defaults", line 256-260) and `Config.get` (DB unless `persistent_enabled_for` is false, line 146); `routers/retrieval.py:549` and `:1607` read `config['rag.embedding_batch_size']`; `ENABLE_PERSISTENT_CONFIG` at `config.py:3527` | 2026-12-09 | v0.14.0 |
| Embed retries (`EMBEDDING_MAX_RETRIES`) | open-webui v0.14.0 release notes "Large file uploads" (issue #29297); `env.py:772-777` (default 2, negative/invalid → 2), `retrieval/utils.py:1237-1278`; timeout `AIOHTTP_CLIENT_TIMEOUT_EMBEDDING` `env.py:712-720` | 2026-12-09 | v0.14.0 |
| Full-text threshold, unsaved defaults | v0.13.1 notes ("Full text for small files", "Retrieval defaults"); v0.13.5 notes (`RAG_FULL_TEXT_THRESHOLD`, `_TYPE`); `config.py:977-992`, `:960-961`, `:1109` at v0.14.0 | 2026-12-09 | v0.13.1 / v0.13.5 |
| Open WebUI security floor | https://github.com/open-webui/open-webui/security/advisories — highest `vulnerable_version_range` ceiling among published advisories is `< 0.12.2` (GHSA-3vvh-g22g-jq6r, published 2026-10-18); next `< 0.12.0` (GHSA-vmv4-587g-282m, 2026-12-01); `patched_versions` is set, `first_patched_version` is null | 2026-12-09 | 186 advisory entries read |
| LiteLLM security floor | https://github.com/BerriAI/litellm/security/advisories — highest ceiling `< 1.112.2` (GHSA-mr5r-2ffj-28wp, 2026-12-05, no advisory published since; patched 1.108.25 / 1.112.2 / 1.113.0rc2); also `< 1.111.0` (GHSA-w5h5-479w-p5hx), `< 1.108.6`/`< 1.109.1` (GHSA-2rwg-2wh4-7c4f, Azure Entra parameter exfiltration), `< 1.106.5` (GHSA-w4c7-34wj-hqm8, unauthenticated file read leaking the master key) | 2026-12-09 | 31 advisory entries read |
| vLLM embedding registry | `vllm/model_executor/models/registry.py` `_EMBEDDING_MODELS` at v0.35.0: `Gemma3TextModel`, `BgeM3EmbeddingModel`, `XLMRobertaModel`, `LlamaBidirectionalModel` present; `Qwen3Model`, `Qwen3ForCausalLM`, `Ministral3Model` absent; `model_executor/models/config.py` `Gemma3TextModelConfig` sets `is_causal = not use_bidirectional_attention`; `entrypoints/pooling/base/protocol.py` carries `truncate_prompt_tokens`/`truncation_side`; `/v2/embed` router in `entrypoints/pooling/embed/api_router.py`. `--runner pooling` / `--convert embed` still in `config/model.py` | 2026-12-09 | vLLM **v0.35.0** (2026-12-08, isLatest; v0.34.0 2026-11-16). v0.35.0 removes `JinaEmbeddingsV5Model` and `--hf-overrides '{"jina_task": ...}'` (#70800) and makes embedding/`lm_head` LoRA opt-in; registry entries named in this row unchanged. Tag v0.33.0 exists with no GitHub release. Issue 48621 CLOSED 2026-11-27 as not planned; issue 41390 still OPEN |

**This file covers the open-webui / LiteLLM / TEI code and issue trail only.**
Two other reference files carry their own dated Sources tables, because they cite
a different class of fact on a different clock:

- **`references/prefix-models.md`** — `config_sentence_transformers.json` prompt
  strings, model-card FAQs, and the open-webui prefix-dispatch call sites.
- **`references/model-selection.md`** — MTEB leaderboard figures, reranker
  evaluation tables, OpenRouter catalogue and pricing, vLLM registry state.

Re-probe those there. The leaderboard and OpenRouter entries in particular are the
fastest-moving claims in the skill — MTEB shipped releases daily around
2026-08-05, and the multilingual top-10 turned over substantially in the preceding
year. Anything sourced to a leaderboard should be treated as stale after ~3 months.

**The `encoding_format: None` gotcha is fixed upstream from LiteLLM v1.85.0** (PR 26976),
and from v1.101.0 the field is omitted entirely (PR 38774). PR 24277 was stale-closed
unmerged on 2026-08-10 and is not the fix; issue 25388 was closed by the reverted
25395 and is not evidence of a fix either. The per-model pin stays in the skill as a
harmless workaround for releases below v1.85.0.

Run `/skill-improver freshen open-webui-embeddings` to re-probe these refs and rewrite the `Freshened:` stamp.
