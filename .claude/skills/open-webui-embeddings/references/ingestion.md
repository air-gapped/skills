# Ingestion — knowledge-base env vars and verifying extraction

Load when tuning file ingestion, forwarding chunk metadata, keeping removed files searchable, or scripting a check that a knowledge base extracted text.

## Ingestion and knowledge-base env vars added since v0.11.0

| Variable | Since | Notes |
|---|---|---|
| `RAG_EMBEDDING_BUFFER_SIZE` | v0.12.5 | Chunks embedded and stored per wave during file ingestion; default `1000`, invalid or ≤0 falls back to `1000`. Env-only (not a stored setting). `RAG_EMBEDDING_TIMEOUT` becomes one budget shared across waves. |
| `RAG_SOURCE_METADATA_KEYS` | v0.11.4 | Comma-separated allowlist of per-chunk metadata keys forwarded to the model alongside retrieved text. Empty (default) means no custom metadata reaches the model even if it was attached at upload. |
| `RAG_METADATA_MAX_VALUE_CHARS` | v0.11.1 | Caps any single stored chunk-metadata value; oversized values are dropped. Default: `RAG_FILE_MAX_SIZE` (MB) converted to characters; no cap only when both are unset. |
| `ENABLE_KNOWLEDGE_FILE_RETENTION` | v0.11.1 | `false` by default. When `true`, removing a file from a knowledge base (or emptying one) keeps the stored file and its vector-search data instead of deleting them. |
| `PGVECTOR_ITERATIVE_SCAN` | v0.11.4 | pgvector only: `relaxed_order` (default), `strict_order`, or `off`. Needs pgvector ≥0.8, silently ignored below that. Fixes multi-knowledge-base recall on a shared pgvector store — see §Version floors. |

## Verifying ingestion (changed in 0.11.0)

The obvious way to confirm a knowledge base actually extracted text — list its files and look at the content — **stopped working in 0.11.0**: the listing query leaves out `File.data`, which is where the extracted text lives. On v0.13.0 the paginated `GET /api/v1/knowledge/{id}/files` defers `File.data` (`Knowledges.search_files_by_id`), `GET /api/v1/knowledge/{id}` returns no files at all, and from v0.12.5 the add/update/remove-file calls return only the affected file or `[]`.

Consequence: no knowledge-base response carries **extracted content**, so an empty-looking listing does not distinguish "extraction failed" from "extraction succeeded, field not selected". To verify extraction actually produced text, fetch the individual file (`GET /api/v1/files/{id}`) rather than reading the collection listing. Knowledge list items gained a `file_count` in exchange.

This is a pure API-shape change — embedding and retrieval quality are unaffected. It matters only for ingestion-verification scripts and health checks.
