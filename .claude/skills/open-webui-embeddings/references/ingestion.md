# Ingestion — knowledge-base env vars and verifying extraction

Load when tuning file ingestion, forwarding chunk metadata, keeping removed files searchable, or scripting a check that a knowledge base extracted text.

## Ingestion and knowledge-base env vars added since v0.11.0

From v0.14.0 each name below also exists without `RAG_` (`EMBEDDING_BUFFER_SIZE`, `RETRIEVAL_SOURCE_METADATA_KEYS`, `VECTOR_METADATA_MAX_VALUE_CHARS`, `FULL_TEXT_THRESHOLD`); the `RAG_` name keeps working and the unprefixed one wins when both are set.

| Variable | Since | Notes |
|---|---|---|
| `RAG_EMBEDDING_BUFFER_SIZE` | v0.12.5 | Chunks embedded and stored per wave during file ingestion; default `1000`, invalid or ≤0 falls back to `1000`. Env-only (not a stored setting). `RAG_EMBEDDING_TIMEOUT` becomes one budget shared across waves. |
| `RAG_SOURCE_METADATA_KEYS` | v0.11.4 | Comma-separated allowlist of per-chunk metadata keys forwarded to the model alongside retrieved text. Empty (default) means no custom metadata reaches the model even if it was attached at upload. |
| `RAG_METADATA_MAX_VALUE_CHARS` | v0.11.1 | Caps any single stored chunk-metadata value; oversized values are dropped. Default: `RAG_FILE_MAX_SIZE` (MB) converted to characters; no cap only when both are unset. |
| `ENABLE_KNOWLEDGE_FILE_RETENTION` | v0.11.1 | `false` by default. When `true`, removing a file from a knowledge base (or emptying one) keeps the stored file and its vector-search data instead of deleting them. |
| `EMBEDDING_MAX_RETRIES` | v0.14.0 | Retries of one embed request answered 429/500/502/503/504 or failing on connection or timeout; default `2`, invalid or negative falls back to `2`. Waits `Retry-After` (capped at 10 s) else 1 s, 2 s, 4 s, at most 8 s. `AIOHTTP_CLIENT_TIMEOUT_EMBEDDING` (falls back to `AIOHTTP_CLIENT_TIMEOUT`) bounds each attempt. |
| `RAG_FULL_TEXT_THRESHOLD` | v0.13.5 (v0.13.1 as `RAG_FULL_TEXT_CHAR_THRESHOLD`) | A file whose extracted text is shorter than this (default `50000` characters) goes to the model whole instead of through retrieval, so small files never touch the embedder or reranker. `RAG_FULL_TEXT_THRESHOLD_TYPE` set to tokens counts tokens instead. Also an admin Documents setting. When a small file answers fine but a large one does not, suspect embedding or rerank, not the model. |
| `PGVECTOR_ITERATIVE_SCAN` | v0.11.4 | pgvector only: `relaxed_order` (default), `strict_order`, or `off`. Needs pgvector ≥0.8, silently ignored below that. Fixes multi-knowledge-base recall on a shared pgvector store — see §Version floors. |

## Unsaved defaults changed in v0.13.1

`CHUNK_SIZE` 1000 → **1024** characters (overlap `CHUNK_OVERLAP` stays `100`), `RAG_TOP_K` 3 → **10**, `RAG_TOP_K_RERANKER` 3 → **10**. They apply only where the setting was never saved. A new chunk size reaches files processed from then on; existing knowledge keeps its chunks until re-embedded. Ten passages per query lengthen every knowledge prompt.

## Verifying ingestion (changed in 0.11.0)

The obvious way to confirm a knowledge base actually extracted text — list its files and look at the content — **stopped working in 0.11.0**: the listing query leaves out `File.data`, which is where the extracted text lives. On v0.14.0 the paginated `GET /api/v1/knowledge/{id}/files` defers `File.data` (`Knowledges.search_files_by_id`), `GET /api/v1/knowledge/{id}` returns no files at all, and from v0.12.5 the add/update/remove-file calls return only the affected file or `[]`.

Consequence: no knowledge-base response carries **extracted content**, so an empty-looking listing does not distinguish "extraction failed" from "extraction succeeded, field not selected". To verify extraction actually produced text, fetch the individual file (`GET /api/v1/files/{id}`) rather than reading the collection listing. Knowledge list items gained a `file_count` in exchange.

This is a pure API-shape change — embedding and retrieval quality are unaffected. It matters only for ingestion-verification scripts and health checks.
