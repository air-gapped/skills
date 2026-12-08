# Prefix models — asymmetric embedders in Open WebUI

Load this file when the embedding model is anything other than BGE-M3, or when
retrieval quality dropped after an embedding-model swap with no errors in any log.

## Why this file exists

BGE-M3 — this skill's worked example — is **symmetric**: text in, vector out, no
decoration. Its model card is explicit: *"The only difference is that the BGE-M3
model no longer requires adding instructions to the queries."* Its
`config_sentence_transformers.json` carries no `prompts` block at all.

**Every mainstream alternative is asymmetric.** Queries and documents must be
labelled with different prefix strings, because that is how the model was trained
to tell "someone is asking" from "this is corpus text". Feed an asymmetric model a
bare string and it does not error — it returns a well-formed vector of the right
dimensionality that is simply *worse*. Nothing logs a complaint. Retrieval just
quietly degrades.

So migrating off BGE-M3 always means taking on prefix configuration. BGE-M3 is the
comfortable spot, not the baseline.

## Symmetric vs asymmetric — the model matrix

| Model | Type | Query prefix | Document prefix |
|---|---|---|---|
| `BAAI/bge-m3` | **symmetric** | — none — | — none — |
| `intfloat/multilingual-e5-large` | asymmetric | `query: ` | `passage: ` |
| `nvidia/Nemotron-3-Embed-1B-BF16` | asymmetric | `query: ` | `passage: ` |
| `intfloat/multilingual-e5-large-instruct` | asymmetric + instruction | `Instruct: {task}\nQuery: ` | *(none)* |
| `google/embeddinggemma-300m` | asymmetric | `task: search result \| query: ` | `title: none \| text: ` |
| `Qwen/Qwen3-Embedding-{0.6,4,8}B` | asymmetric + instruction | `Instruct: {task}\nQuery:` | *(none)* |

Three distinct shapes hide in that table:

- **Both sides prefixed** — e5-large, Nemotron-3-Embed, EmbeddingGemma. Nemotron
  reuses e5's exact `query: ` / `passage: ` pair, so the two are drop-in
  interchangeable as far as *this file* is concerned (the vector dimension is not —
  see trap 6).
- **Query side only** — Qwen3 and e5-instruct ship `"document": ""` in their
  configs. Documents genuinely go in bare; omitting the content prefix is correct,
  not an oversight.
- **Fixed vocabulary vs free text** — EmbeddingGemma's task label comes from a
  closed menu (below); Qwen3's instruction is yours to write.

### EmbeddingGemma's task menu

`config_sentence_transformers.json` defines the full set. Retrieval uses `query` /
`document`; the rest exist for other task types:

| Prompt name | String |
|---|---|
| `query`, `Retrieval-query`, `Retrieval`, `Reranking`, `BitextMining` | `task: search result \| query: ` |
| `document`, `Retrieval-document` | `title: none \| text: ` |
| `Clustering` | `task: clustering \| query: ` |
| `Classification`, `MultilabelClassification` | `task: classification \| query: ` |
| `PairClassification`, `STS` | `task: sentence similarity \| query: ` |
| `InstructionRetrieval` | `task: code retrieval \| query: ` |
| `Summarization` | `task: summarization \| query: ` |

Pooling is `MEAN` with `include_prompt: true` (`1_Pooling/config.json`) — the prefix
tokens are pooled into the output vector, which is exactly why they change the result.

### Qwen3's instruction is a tunable

The default, verbatim from its config:

```
Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:
```

Qwen's guidance: task-specific instructions buy 1–5% on downstream tasks, and
should be **written in English even for non-English corpora**, because the training
instructions were English. Since Open WebUI takes `RAG_EMBEDDING_QUERY_PREFIX` as a
free-form string, swapping in a corpus-specific instruction needs no code:

```
Instruct: Given a question about internal infrastructure runbooks, retrieve the relevant runbook passages\nQuery:
```

### The adjacent silent failure: post-transformer modules

Prefixes are not the only thing that can go missing without an error. What the
sentence-transformers wrapper does *after* the transformer differs per model, and a
runtime that skips a step returns a well-formed vector of the right dimension that
is simply wrong — the same failure signature as a missing prefix.

| Model | `modules.json` stack | Risk |
|---|---|---|
| `bge-m3` | Transformer → Pooling → Normalize | none |
| `multilingual-e5-large` | Transformer → Pooling → Normalize | none |
| `Nemotron-3-Embed-1B` | Transformer → Pooling (MEAN) → Normalize | none |
| `Qwen3-Embedding-*` | Transformer → Pooling (last-token) → Normalize | pooling mode must be read correctly |
| `embeddinggemma-300m` | Transformer → Pooling (MEAN) → **Dense 768→3072** → **Dense 3072→768** → Normalize | projector must be applied |

EmbeddingGemma is the outlier: its real output depends on a two-layer bottleneck
projector that lives in the ST wrapper, not the transformer. vLLM implements it
(PR #24318, `tests/models/language/pooling/test_st_projector.py`) — but any runtime
that only loads the transformer will not.

So when validating a *new* backend, check the numbers, not just that requests
return 200. The recipe in §Verifying below catches missing prefixes; comparing
against the model card's own published reference scores catches missing modules.

## How Open WebUI delivers a prefix — two modes, one switch

Three env vars, and the third is not what its name suggests:

```
RAG_EMBEDDING_QUERY_PREFIX      ← a string: the query label
RAG_EMBEDDING_CONTENT_PREFIX    ← a string: the document label
RAG_EMBEDDING_PREFIX_FIELD_NAME ← NOT a value. A mode switch.
```

`RAG_EMBEDDING_PREFIX_FIELD_NAME` decides *how the prefix reaches the server*:

| Value | Mode | Behaviour |
|---|---|---|
| **unset** | A — glue | Prefix is string-prepended to the text |
| any string | B — sidecar field | Text untouched; prefix sent as a separate JSON field under that name |

`generate_embeddings` in `retrieval/utils.py` (v0.14.0) — mode A:

```python
if prefix is not None and EMBEDDING_PREFIX_FIELD_NAME is None:
    if isinstance(text, list):
        text = [f'{prefix}{text_element}' for text_element in text]
    else:
        text = f'{prefix}{text}'
```

`retrieval/utils.py:891-893` (`generate_openai_batch_embeddings`) — mode B:

```python
json_data = {'input': texts, 'model': model}
if isinstance(RAG_EMBEDDING_PREFIX_FIELD_NAME, str) and isinstance(prefix, str):
    json_data[RAG_EMBEDDING_PREFIX_FIELD_NAME] = prefix
```

The same mode-B block is repeated in the ollama, azure_openai, and sync/async
variants (`utils.py:922, 957, 999, 1038, 1071`).

**Mode B exists for Ollama**, whose native embed API accepts a sibling field.
`/v1/embeddings` — vLLM, LiteLLM, TEI, OpenAI — has no such field. With
`RAG_EMBEDDING_ENGINE=openai`, mode B is always wrong.

### On the wire

Query *"How do I reset my password?"*, chunk *"To reset your password, click Forgot
Password on the login screen."*, EmbeddingGemma.

**Mode A — `PREFIX_FIELD_NAME` unset (correct):**

```json
POST http://litellm:4000/v1/embeddings
{"input": ["task: search result | query: How do I reset my password?"],
 "model": "embeddinggemma"}
```

```json
POST http://litellm:4000/v1/embeddings
{"input": ["title: none | text: To reset your password, click Forgot Password on the login screen."],
 "model": "embeddinggemma"}
```

**Mode B — `PREFIX_FIELD_NAME: prompt` (broken on any OpenAI-compat backend):**

```json
POST http://litellm:4000/v1/embeddings
{"input": ["How do I reset my password?"],
 "model": "embeddinggemma",
 "prompt": "task: search result | query: "}
```

`input` is naked. LiteLLM strips the unknown param or vLLM 400s on it. Either way
the label never reaches the model — the failure mode is a quality regression with
no error anywhere.

## Configuration per model

`RAG_EMBEDDING_PREFIX_FIELD_NAME` stays **unset** in every one of these.

**BGE-M3** — nothing to set.

**multilingual-e5-large — and `nvidia/Nemotron-3-Embed-1B-BF16`, same strings:**

```yaml
- name: RAG_EMBEDDING_QUERY_PREFIX
  value: "query: "
- name: RAG_EMBEDDING_CONTENT_PREFIX
  value: "passage: "
```

**EmbeddingGemma:**

```yaml
- name: RAG_EMBEDDING_QUERY_PREFIX
  value: "task: search result | query: "
- name: RAG_EMBEDDING_CONTENT_PREFIX
  value: "title: none | text: "
```

**Qwen3-Embedding** — query only:

```yaml
- name: RAG_EMBEDDING_QUERY_PREFIX
  value: "Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:"
# RAG_EMBEDDING_CONTENT_PREFIX — omit the entry entirely
```

## Traps

**1. `RAG_EMBEDDING_PREFIX_FIELD_NAME: ""` is the worst possible value.** In
Kubernetes, a bare `- name: RAG_EMBEDDING_PREFIX_FIELD_NAME` with no `value:` also
yields an empty string. `os.getenv(..., None)` then returns `""` — a `str`, not
`None` — so `utils.py:1203` skips the prepend *and* `utils.py:892` fires, injecting
a JSON key with an empty name. Prefixes silently vanish. **Omit the variable
entirely; never set it empty.** (`RAG_EMBEDDING_CONTENT_PREFIX: ""` is harmless by
contrast — an empty prepend is a no-op. The two variables do not behave alike.)

**2. Trailing whitespace is load-bearing, and inconsistent between models.** The
code does `f'{prefix}{text}'` with no separator. `query: ` and
`task: search result | query: ` end in a space. Qwen3's `Query:` **does not** — its
config string ends flush. Copy each string exactly; do not normalise. YAML strips
unquoted trailing whitespace, so quoting is mandatory.

**3. Qwen3 and e5-instruct contain a real newline.** YAML double-quoted scalars
interpret `\n` as a newline, so the block above is correct. Single quotes
(`'...\n...'`) and `|` block scalars keep it **literal**, shipping the two
characters `\` and `n` to the model. If templating through Helm, check the
rendered manifest, not the values file.

**4. Set both sides or neither.** Query prefix is applied at search time
(`retrieval/utils.py`, `routers/retrieval.py`, `retrieval/external.py`,
`tools/builtin.py`, `routers/memories.py`); content prefix at ingestion
(`routers/retrieval.py`, `retrieval/utils.py`, `routers/knowledge.py`,
`routers/memories.py`) — all re-read at v0.14.0. A half-configured pair labels
queries and documents inconsistently — worse than labelling neither. The exception
is the query-only models, where the document side is *specified* as empty.

**5. From v0.12.5 the two prefix strings are stored settings; the mode switch is not.**
`RAG_EMBEDDING_QUERY_PREFIX` / `_CONTENT_PREFIX` (from v0.14.0 also `EMBEDDING_QUERY_PREFIX` / `_CONTENT_PREFIX`) only seed `rag.embedding_query_prefix`
/ `rag.embedding_content_prefix` on first boot; after that the stored value wins and
an env change does nothing. Change them in Admin Settings > Documents > Embedding >
Advanced or with `POST /api/v1/retrieval/embedding/update` — read per call, no restart.
Those admin fields are single-line inputs, so editing one there drops the newline in
the Qwen3 / e5-instruct prefix (trap 3): set those through the API.
`RAG_EMBEDDING_PREFIX_FIELD_NAME` (from v0.14.0 also `EMBEDDING_PREFIX_FIELD_NAME`) stays a plain env read — restart to apply. On
v0.12.4 and earlier all three are env-only, restart to apply.

**6. Changing a prefix invalidates the index.** Everything already in the vector DB
was embedded under the old prefix (or none). Changing the string means a full
re-ingest, same as changing the model. Switching models additionally changes the
vector dimension (BGE-M3 1024 → EmbeddingGemma 768 → Qwen3-4B 2560), which forces
collection recreation regardless.

## Verifying the prefix is actually applied

The mode switch is read from the pod environment; the labels, from v0.12.5, from
the stored settings (trap 5):

```bash
# 1. The mode switch must be ABSENT: printenv exits 1. Exit 0 with no output
#    means it is set to "" — trap 1, prefixes silently dropped.
kubectl exec deploy/open-webui -- printenv RAG_EMBEDDING_PREFIX_FIELD_NAME; echo "exit=$?"

# 2. The exact bytes of each label. od -c prints a trailing space as an empty
#    cell before the final \n, and a real newline as one \n cell mid-string.
#    "\" and "n" in two separate cells is a literal backslash-n — trap 3.
#    v0.12.5+: the stored value ($B base URL, $T admin token):
curl -s -H "Authorization: Bearer $T" $B/api/v1/retrieval/embedding | jq -j .RAG_EMBEDDING_QUERY_PREFIX | od -c
curl -s -H "Authorization: Bearer $T" $B/api/v1/retrieval/embedding | jq -j .RAG_EMBEDDING_CONTENT_PREFIX | od -c
#    v0.12.4 and earlier: the env, after a pod restart.
kubectl exec deploy/open-webui -- printenv RAG_EMBEDDING_QUERY_PREFIX | od -c
```

On v0.12.3 and earlier with `ENV=dev`, `GET /api/v1/retrieval/ef/{text}` returns
the vector Open WebUI itself computes with `RAG_EMBEDDING_QUERY_PREFIX` applied.
Compare its first values with a direct backend call on the prefixed string: a match
proves the label reaches the model. v0.12.4 removed that route. This is the same
numerical-identity idiom as `references/performance.md`; it works because
embedding is deterministic.

## Reranking is unaffected

Cross-encoder rerankers (`Qwen3-Reranker-*`, `bge-reranker-v2-m3`) take the
(query, document) pair directly and apply no prefixes. None of this file applies to
`RAG_RERANKING_*`.

## Sources

| Claim | Source | Verified |
|---|---|---|
| EmbeddingGemma prompt strings + full task menu | `google/embeddinggemma-300m` → `config_sentence_transformers.json` (gated repo; needs `HF_TOKEN`; contents not re-read, repo `lastModified` 2025-09-25 predates the last read) | 2026-12-07 |
| EmbeddingGemma MEAN pooling, `include_prompt: true` | same repo → `1_Pooling/config.json` (gated; same `lastModified` evidence) | 2026-12-07 |
| Qwen3 query prompt, empty document prompt | `Qwen/Qwen3-Embedding-0.6B` → `config_sentence_transformers.json` | 2026-12-07 |
| Qwen3 instruction guidance (1–5%, write in English) | `Qwen/Qwen3-Embedding-0.6B` → `README.md` | 2026-12-07 |
| e5 `query: ` / `passage: `, required even for non-English | `intfloat/multilingual-e5-large` → `README.md` FAQ | 2026-12-07 |
| Nemotron `query: ` / `passage: `; MEAN pooling, 2048d, 32768 max_seq_length, no Dense module | `nvidia/Nemotron-3-Embed-1B-BF16` → `config_sentence_transformers.json`, `modules.json`, `1_Pooling/config.json`, `sentence_bert_config.json` | 2026-12-07 |
| Nemotron vLLM support is unregistered + version-bounded | `Ministral3Model` absent from vLLM main's `registry.py`; model card validates `vllm serve` on v0.20.0–v0.24.0 and `/v2/embed` on v0.25.0 (re-checked at v0.34.0, `Ministral3Model` still absent; vLLM stable is v0.34.0 as of 2026-12-07, nine minors past the newest version the card validates; v0.33.0 was tagged without a GitHub release); [vLLM #48621](https://github.com/vllm-project/vllm/issues/48621) "Ministral3 RoPE scaling ignores YaRN mscale and nested Llama 4 fields" CLOSED 2026-11-27 as not planned | 2026-12-07 |
| e5-instruct `Instruct: {task}\nQuery: ` | `intfloat/multilingual-e5-large-instruct` → `README.md` (`get_detailed_instruct`) | 2026-12-07 |
| BGE-M3 needs no instructions | `BAAI/bge-m3` → `README.md`; no `prompts` in its ST config | 2026-12-07 |
| Mode A / mode B dispatch | open-webui v0.14.0 `retrieval/utils.py` `generate_openai_batch_embeddings` (`isinstance(EMBEDDING_PREFIX_FIELD_NAME, str)` sidecar, line 907) and `generate_embeddings` (string prepend, lines 1230-1234) | 2026-12-07 |
| Prefix strings are stored settings from v0.12.5; `PREFIX_FIELD_NAME` env-only | open-webui v0.14.0 `config.py` (`rag.embedding_query_prefix` / `_content_prefix` in `DEFAULT_CONFIG`; `EMBEDDING_PREFIX_FIELD_NAME` `os.getenv`, `RAG_` name as fallback); `routers/retrieval.py` `get_embedding_config` / `update_embedding_config` (written only when the field is in the body); admin `Documents.svelte` single-line `<input>` (WHATWG text-input sanitization strips newlines); commit `4a10c093`, CHANGELOG 0.12.5 "Embedding prefixes in settings". Absent from `DEFAULT_CONFIG` at v0.12.4 | 2026-12-07 |
