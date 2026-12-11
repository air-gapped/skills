# Tokenizers — `tokenizer.json` (HuggingFace) vs `tiktoken.model` (BPE) vs unsupported

The gateway loads a tokenizer through the **`llm-tokenizer` Rust crate** (2.0.x in SMG 1.15), whose source lives in `smg-project/smg` under `crates/tokenizer/`. The gateway re-exports it as `crate::tokenizer`.

This doc answers two questions operators repeatedly hit:

1. **When does the tokenizer choice actually matter for routing?**
2. **Which tokenizer formats does the gateway accept, and which silently break?**

It also calls out two surprises Kimi-K2 / K2.6 operators run into.

## When the gateway uses a tokenizer (and when it doesn't)

This is the most-misunderstood piece of the gateway. The four cases:

| Code path | Needs tokenizer? | What it does |
|---|---|---|
| **`cache_aware` policy over HTTP** | **No** | String tree of **raw text characters**. Tokenizer choice does not affect routing. |
| **`cache_aware` over gRPC** | **Yes** | Token tree, or the engine's real KV events when the worker publishes them. |
| **`prefix_hash` policy** | **Yes** | xxh3 over the first N (default 256) token IDs against a consistent-hash ring. In HTTP mode tokens are produced gateway-side. |
| **gRPC and ZMQ routing** | **Yes** | Gateway tokenizes locally, applies the chat template and sends token IDs. Tiktoken-format and tekken directories load; an HF tokenizer is not required. A tokenizer path that does not exist on the gateway host is allowed when a gRPC worker can register (the gateway loads from the first one); it is a config error otherwise. |
| **`/v1/tokenize`, `/v1/detokenize`** | **Yes** | Gateway-side tokenization exposed to clients; needs at least one loaded tokenizer (`--model-path`, `--tokenizer-path`, a gRPC/ZMQ worker, or `POST /v1/tokenizers`). |

**The "I thought cache_aware was token-based" trap.** `cache_aware` has nothing to do with the worker's KV cache directly — it's **text-prefix routing on the gateway**, designed to make same-prefix requests hit the same replica so that replica's *own* prefix cache builds up. The radix tree key space is UTF-8 strings, not token IDs. This is why operators can run HTTP cache_aware with Kimi-K2 / DeepSeek / any tiktoken model with no tokenizer on the gateway at all.

## What the loader accepts — full dispatch matrix

Loader: `factory.rs` in `crates/tokenizer` of `smg-project/smg`. `create_tokenizer_with_chat_template(source, chat_template_path)` branches on whether `source` is a path or a bare name.

### `source` is a directory path

Priority order (returns the first match):

1. **`tekken.json`** exists → tekken vocabulary through the tiktoken backend (outranks a `tokenizer.json` in the same directory).
2. **`tokenizer.json`** exists → `HuggingFaceTokenizer`. The fast / preferred path.
3. **`vocab.json` + `merges.txt`** without `tokenizer.json` → BPE loader.
4. **`tiktoken.model` or any `*.tiktoken`** → `TiktokenTokenizer`. Reads `tokenizer_config.json` from the same dir for `added_tokens_decoder`, special tokens and (optionally) `chat_template`.
5. **None of these** → error: *"Directory '...' does not contain a valid tokenizer file (tekken.json, tokenizer.json, tiktoken.model, *.tiktoken, or vocab.json)"*.

### `source` is a single file path

Dispatched by extension:

- `.json` → `HuggingFaceTokenizer::from_file_with_chat_template`.
- `.model` or `.tiktoken` → `is_tiktoken_file()` check (filename match). If yes → `TiktokenTokenizer::from_file_with_chat_template`. If no (looks like SentencePiece) → **error: *"SentencePiece models not yet supported"***.
- `.gguf` → **error: *"GGUF format not yet supported"***.
- Anything else → magic-byte auto-detect on first 512 bytes:
  - JSON-leading character → `HuggingFaceTokenizer`.
  - GGUF magic → error.
  - SentencePiece magic / `<unk` / `<s>` / `</s>` markers → *"SentencePiece model detected but not yet supported"*.
  - Else → *"Unable to determine tokenizer type"*.

### `source` is a bare name (not a path on disk)

1. **`is_likely_openai_model(name)` matches** (`gpt-` + digit, `chatgpt-`, `o<digit>` reasoning models, `davinci`/`curie`/`babbage`/`ada` families, `text-davinci-*`, `code-davinci-*`, `code-cushman-*`, `text-embedding-ada-*`) → built-in tiktoken via `tiktoken_rs`: `cl100k_base` / `p50k_base` / `p50k_edit` / `r50k_base`. **No network**.
2. **Otherwise** → `download_tokenizer_from_hf(name)` (HF Hub fetch through the `hf-hub` client, which honours `HF_ENDPOINT`, `HF_TOKEN` and `HF_HOME`; always revision `main`). After download, re-enter directory-scan logic.

The `is_likely_openai_model` check is name-prefix-only: `openai/gpt-oss-20b` correctly does **not** match (the `4` after `gpt-` test catches OpenAI naming, "oss" doesn't start with a digit).

### Formats not supported

- **SentencePiece** (`.model` with SP magic) — explicit error.
- **GGUF** — explicit error.
- **Custom Python tokenizers** (`tokenization_*.py`, `trust_remote_code=True`) — silently ignored. The Rust gateway never executes Python; if a model's "real" tokenizer lives in a Python class (Qwen-old, some Yi variants, Kimi's `tokenization_kimi.py`), the gateway falls back to whatever HF/tiktoken file is present, and behavior is determined by that file alone.

## The Kimi-K2 / K2.6 case (and any other cl100k_base-style model)

Kimi-K2.6 (`moonshotai/Kimi-K2.6`) ships **a lot more than just tokenizer files** — and several are Python that the Rust gateway flatly cannot use. Inspect repo contents with the `hf` CLI (see the `hf-cli` skill):

```bash
hf models info moonshotai/Kimi-K2.6 --json | jq -r '.siblings[].rfilename'
```

Relevant non-weight files in K2.6:

| File | Loaded by gateway? | What it is |
|---|---|---|
| `tiktoken.model` | **Yes** | BPE pairs in tiktoken format. The only tokenizer file the Rust gateway actually reads. |
| `tokenizer_config.json` | **Yes** | Special tokens, `added_tokens_decoder`, optional inline `chat_template`. |
| `chat_template.jinja` | **Yes** (auto-discovered if `tokenizer_config.chat_template` is absent) | Jinja chat template. |
| `config.json`, `generation_config.json` | **Partially** (EOS IDs only via `crates/tokenizer/src/eos.rs`) | Model architecture / generation defaults. |
| `preprocessor_config.json` | **No** | Multimodal preprocessor config. |
| `tokenization_kimi.py` | **No — silently ignored** | Python tokenizer class. Gateway never executes Python; if the model's "real" tokenizer logic lives here, the gateway's `tiktoken.model`-based path is an *approximation* (see cl100k_base regex caveat below). |
| `kimi_k25_processor.py`, `kimi_k25_vision_processing.py`, `media_utils.py` | **No** | Multimodal request processor. The gateway never executes this Python; for HTTP routing, image preprocessing is the worker's job (vLLM/SGLang, with `trust_remote_code=True` at the worker). SMG's own multimodal processing exists only on its gRPC pipeline. |
| `configuration_deepseek.py`, `configuration_kimi_k25.py`, `modeling_deepseek.py`, `modeling_kimi_k25.py` | **No** | Inference-time custom code, used by the worker via `trust_remote_code`, irrelevant to the gateway. |
| `tool_declaration_ts.py` | **No** | Tool-declaration helper, irrelevant to the gateway. |
| `tokenizer.json` | — | **Not present.** This is the file `HuggingFaceTokenizer` would prefer; without it, the directory-scan path falls through to `tiktoken.model`. |

So the gateway's view of K2.6 is essentially `tiktoken.model + tokenizer_config.json + chat_template.jinja + EOS IDs`. Everything else (the Python tokenizer logic, the multimodal preprocessor, the modeling code) lives only on the worker.

**Multimodal implication for `cache_aware`.** K2.6 is a vision-language model; clients send image data inline (base64 in `messages[*].content[*].image_url.url` for OpenAI-format chat). The radix tree hashes whatever string the request builder feeds it. Identical text prompts with different images may collide on prefix; identical images with different prompts won't. Verify what the gateway actually feeds the tree before assuming cache_aware behaves well for your workload — for pure text-prompt traffic it's fine; for mixed image/text traffic the routing is "best-effort text prefix" and the cache hit rate is empirical, not guaranteed.

What the gateway does when pointed at the snapshot dir:

1. Directory scan finds no `tokenizer.json`, finds `tiktoken.model` → `TiktokenTokenizer::from_dir_with_chat_template`.
2. Loads BPE encoder, reads `tokenizer_config.json` for special tokens and `chat_template`, falls back to `chat_template.jinja` if config has no inline template.
3. Loads EOS token IDs by merging `config.json::eos_token_id` and `generation_config.json::eos_token_id` (`crates/tokenizer/src/eos.rs::load_eos_token_ids`).
4. Builds `CoreBPE` with the model's own split regex. Kimi K2-family checkpoints get the Kimi-native pattern (with the `\p{Han}` Chinese-script alternation); other tiktoken checkpoints use the `cl100k_base` pattern, which is correct for OpenAI models and most open tiktoken models.

For a tiktoken checkpoint with a different native regex, gateway-side token IDs can differ from the worker's on inputs the regex splits differently (typically non-Latin scripts). Text round-trips stay correct. This matters for `prefix_hash` and for `/v1/tokenize` IDs fed back to a worker as `prompt_token_ids`; it does not matter for HTTP `cache_aware`. If exact ID parity matters, run HTTP `cache_aware` and let each worker tokenize natively.

## Routing-mode + tokenizer compatibility matrix

| Worker model ships | gRPC mode | HTTP + `cache_aware` | HTTP + `prefix_hash` | `/v1/tokenize` |
|---|---|---|---|---|
| `tokenizer.json` (most HF models) | ✅ | ✅ (no tokenizer needed) | ✅ | ✅ |
| `tiktoken.model` only (Kimi K2/K2.6, DeepSeek-V3 family, GPT-OSS-style) | ✅ | ✅ (no tokenizer needed) | ✅ (check ID parity for non-Latin scripts on non-Kimi models) | ✅ |
| `tekken.json` (Mistral tekken) | ✅ | ✅ | ✅ | ✅ |
| SentencePiece-only `.model` (rare today; older Llama/Mistral variants, some Indic models) | ❌ load fails | ✅ if you don't pass `--tokenizer-path` | ❌ | ❌ |
| GGUF | ❌ load fails | ✅ if you don't pass `--tokenizer-path` | ❌ | ❌ |
| Python-only custom tokenizer (`tokenization_*.py`, `trust_remote_code`) | ❌ unless an HF/tiktoken sibling file is also shipped | ✅ no tokenizer needed | ❌ unless sibling file present | ❌ unless sibling file present |

## Picking `--tokenizer-path` / `--model-path` correctly

The CLI accepts either a HuggingFace repo ID or a local directory. In an air-gapped cluster:

- **Pass a local path.** A repo ID is fetched lazily by the `hf-hub` client, which honours `HF_ENDPOINT`, `HF_TOKEN` and `HF_HOME` but not `HF_HUB_OFFLINE`, and always asks for revision `main`. A local snapshot directory pins the revision and needs no network.
- **Point at the snapshot directory**, not the symlink layer. Standard HF cache layout:
  ```
  /models/huggingface/hub/
    models--moonshotai--Kimi-K2.6/
      snapshots/<sha>/
        tiktoken.model
        tokenizer_config.json
        chat_template.jinja
        config.json
        generation_config.json
        ...
  ```
  Pass `--tokenizer-path /models/huggingface/hub/models--moonshotai--Kimi-K2.6/snapshots/<sha>/`.
- **For cache_aware-only deployments, you can omit `--tokenizer-path` entirely.** The gateway still routes correctly because the policy is text-based. The only thing you lose is `/v1/tokenize` and the chat-template-applied request handling on the gRPC path — both of which you weren't using anyway.

When in doubt:

```bash
docker run --rm \
  -v /models/huggingface/hub/models--moonshotai--Kimi-K2.6/snapshots/<sha>:/m:ro \
  lightseekorg/smg:<x.y.z> \
  --tokenizer-path /m --policy cache_aware --worker-urls http://example:8000 \
  --host 0.0.0.0 --port 8080
```

If the boot log shows `Successfully loaded tokenizer 'X' (id: Y) with vocab_size: Some(Z)`, the load worked. If it shows the *"does not contain a valid tokenizer file"* error, the snapshot dir is wrong (or this is a SentencePiece / GGUF model not yet supported).

## Quick decision flow for new models

```
Does the model ship tokenizer.json?
├── Yes → use it, all gateway features work.
└── No
    ├── Does it ship tiktoken.model or *.tiktoken?
    │   ├── Yes → tiktoken path; HTTP and gRPC both work; check ID parity on non-Latin scripts for non-Kimi models if you use `prefix_hash`.
    │   └── No
    │       ├── Does it ship a SentencePiece .model?
    │       │   └── Yes → not supported by the loader. Either run HTTP + cache_aware (no tokenizer needed) or wait for SP support.
    │       └── Does it ship only Python tokenization_*.py?
    │           └── Yes → not loadable by the Rust gateway. Same fallback: HTTP + cache_aware works, anything tokenizer-touching does not.
```

For the typical 2026 deployment (HTTP + cache_aware), the answer almost always reduces to "you don't need a working tokenizer, just point `--worker-urls` at the workers and skip `--tokenizer-path`." The exception is when you specifically need `prefix_hash` (KV-locality routing on token IDs) or `/v1/tokenize` for clients.

## Source pins

- Loader and format dispatch: `crates/tokenizer/src/factory.rs` in `smg-project/smg`.
- Tiktoken loader and split patterns: `crates/tokenizer/src/tiktoken.rs`, `kimi_k2_tokenizer.rs`.
- Hub fetch: `crates/tokenizer/src/hub.rs`.
- Policies: `model_gateway/src/policies/cache_aware.rs`, `prefix_hash.rs`.
