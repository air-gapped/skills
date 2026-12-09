---
name: transformers-config-tokenizers-expert
description: >-
  Preflight reference for HuggingFace snapshots — what vLLM, sglang, and
  transformers.generate see at runtime. Covers config-file precedence
  (tokenizer.json, tokenizer_config.json, generation_config.json,
  chat_template.jinja), transformers v5 tokenizer-class taxonomy
  (TokenizersBackend, PythonBackend, MistralCommonBackend, TikTokenTokenizer),
  special-token discovery (all_special_ids, added_tokens_decoder,
  extra_special_tokens, backend_tokenizer.get_added_tokens_decoder),
  chat-template Jinja contract (ImmutableSandboxedEnvironment, loopcontrols,
  raise_exception, strftime_now, tojson, add_generation_prompt), and engine
  knobs (skip_special_tokens, trust_request_chat_template,
  chat_template_kwargs allowlist, adjust_request, incremental detokenizer,
  EOS merge). Ships verified 2026 hall-of-shame for Kimi-K2.6, GLM-5.1,
  Gemma-4, Qwen3, DeepSeek-V3, plus drop-in Python for resolving markers to
  IDs, detecting turn-primer-as-EOS leaks, and cross-referencing
  tokenizer.json vs tokenizer_config.json.
when_to_use: >-
  Use proactively on preflight questions about HuggingFace models at
  runtime. Trigger on: loading a tokenizer, debugging vLLM/sglang
  emitting turn-role markers, EOS drift between generation_config.json
  and tokenizer_config.json, `apply_chat_template` dropping kwargs,
  `AttributeError 'list' object has no attribute 'keys'` on
  `extra_special_tokens`, turn primers leaking on stream, or
  `Cannot use chat template functions`. Apply even when phrasing omits
  these exact words.
---

# Transformers config + tokenizers expert

Decide, before an inference engine loads a HuggingFace snapshot, which
files win, which tokens are structural, and which tokenizer class
instantiates. Expect drift between `tokenizer_config.json`,
`generation_config.json`, `config.json` and the Rust tokenizer state.

---

## Stance

- **Cite, don't paraphrase.** Every load-bearing claim has a file:line
  or URL citation in `references/`. Point at the source.
- **Version-gate.** Transformers v5 (GA 2026-01-26) renamed the
  tokenizer classes and changed serialization shapes. Pre-5.0 and
  post-5.0 diverge — check `transformers.__version__` before claiming.
- **Rust is truth.** For any model with `tokenizer.json`, the
  authoritative added-token state is
  `tokenizer.backend_tokenizer.get_added_tokens_decoder()`. Python-side
  `all_special_ids` / `special_tokens_map` / `added_tokens_decoder` are
  views; treat them as such.
- **Engines disagree.** vLLM and sglang both union-merge
  `generation_config.eos_token_id`, but apply it through different
  pipelines (see `engine-knobs.md`). Predict per engine, not in the
  abstract.

---

## Triage: symptom → layer → reference

Use this table first. Deep dives live in `references/`.

| Symptom | Layer | Open |
|---|---|---|
| `tokenizer.eos_token_id` disagrees with `generation_config.eos_token_id` | Config drift | `config-files.md#eos-drift` |
| Engine stops on token X, template emits token Y | Config drift | `config-files.md#eos-drift` + `engine-knobs.md#stop-token-merge` |
| `AutoTokenizer.from_pretrained` wants `trust_remote_code=True` | Class selection | `tokenizer-classes.md#tiktoken-path` |
| `KeyError: 'TokenizersBackend'` on import | Version gate | `tokenizer-classes.md#version-aliases` |
| `AutoTokenizer` IDs differ from `tokenizer.json` on Arabic/Thai text (Qwen3.6/3.8) | Hub-class override | `tokenizer-classes.md#qwen-hub-class` |
| `AttributeError: 'list' object has no attribute 'keys'` on `extra_special_tokens` | Cross-version serialization | `precedence-rules.md#extra-special-tokens-shape` |
| `all_special_ids` misses DeepSeek `<｜place▁holder…｜>` tokens | Discovery precedence | `precedence-rules.md#backend-fallback` |
| `added_tokens_decoder` absent from `tokenizer_config.json` | v5 consolidation | `config-files.md#v5-consolidation` |
| `Cannot use chat template functions because tokenizer.chat_template is not set` | Template file not wired | `chat-template-contract.md#gemma-4-issue-45205` |
| `chat_template_kwargs` silently dropped at request time | Allowlist filter | `engine-knobs.md#chat-template-kwargs-allowlist` |
| `enable_thinking=false` has no effect | Allowlist filter (pre-v0.11.1) | `engine-knobs.md#pr-27622` |
| Tool-call arguments render as `"None"` instead of `null` | Template scalar bug | `hall-of-shame.md#gemma-4-ap-45` |
| Turn primers (`<\|user\|>`, `<\|observation\|>`) leak into output | EOS list contains turn markers (GLM-5.1) | `hall-of-shame.md#glm-5-1-three-id-eos` |
| Streaming chunks arrive as word fragments | sglang `serving_chat.py` double-slice (#22549) OR vLLM `skip_special_tokens=False` | `engine-knobs.md#incremental-detokenizer` |
| `apply_chat_template` crashes with `UndefinedError` on `tc.arguments.items()` | Arguments arrived as JSON string, not dict | `hall-of-shame.md#glm-5-1-ap-45` |
| Kimi emits `[EOS]` but engine expects `<\|im_end\|>` (or vice versa) | Kimi EOS split-brain | `hall-of-shame.md#kimi-k2-6-half-fix` |

---

## Preflight procedure

Run on the downloaded snapshot directory before an engine loads it. Import
with `sys.path.insert(0, "<skill-dir>/references"); import snippets`.
Steps 1-3 and 5 read JSON only; no tokenizer load, no network.

1. `snippets.cross_ref_files(snapshot)` — each finding is drift. For
   `EOS_MISMATCH`, predict each engine's stop set with the config-file
   precedence table below; for `EXTRA_SPECIAL_TOKENS_TYPE`, require
   transformers ≥ 5.0.
2. `snippets.version_gate_tokenizer_class(tokenizer_config)` — compare with
   the engine image's installed transformers.
3. `snippets.is_turn_marker_eos(snapshot)` — each hit is an EOS id the
   template emits mid-conversation: the engine stops on turn boundaries, and
   `skip_special_tokens=False` leaks the marker into output (GLM-5.1).
4. For "is this token structural?": `snippets.discover_added_tokens(tok, snapshot)`
   on the loaded tokenizer. Never decide from `all_special_ids` alone.
5. `snippets.find_nested_quantization_config(config)` — take the quant
   scheme from every nested path, never from `config["quantization_config"]` alone.
6. Fix pinned by commit: `snippets.verify_commit_reachable(repo_id, sha)`.
   `False` (not on `main`, or the repo is unreachable) means the fix is not
   live; do not assume it.

Done when every `cross_ref_files` finding and every `is_turn_marker_eos`
hit carries a per-engine consequence (stops correctly, leaks the marker, or
runs past the turn end) and the transformers version clears step 2.

---

## The precedence cheat sheet

Five sources exist for "is this token structural?" They disagree.
Reach for them in this order when writing preflight code:

1. **`tokenizer.backend_tokenizer.get_added_tokens_decoder()`** — Rust
   truth. `dict[int, AddedToken]`. Every added token, with `special`
   flag, `lstrip/rstrip/normalized` attrs. Source:
   `tokenization_utils_tokenizers.py:488-495` (v5), passthrough.
   Only available for `TokenizersBackend`.
2. **`tokenizer.added_tokens_decoder`** — Python mirror. For
   `TokenizersBackend` it's a passthrough to #1. For
   `PythonBackend` it's deserialized from
   `tokenizer_config.json["added_tokens_decoder"]`.
3. **`tokenizer.all_special_tokens` / `all_special_ids`** — the narrow
   union of SEVEN named role slots (`SPECIAL_TOKENS_ATTRIBUTES` at
   `tokenization_utils_base.py:1040-1047`) + `extra_special_tokens`.
   **Does not include** any added token registered with
   `special=False`. This is why DeepSeek's reserved-token slabs and
   GLM-5.1's `<\|user\|>`-as-turn-primer are invisible.
4. **`tokenizer.special_tokens_map`** — only the seven role slots as
   `dict[str, str]`. No extras, no added_tokens. Legacy shape.
5. **`tokenizer.extra_special_tokens`** — list internally
   (`self._extra_special_tokens = []` at `tokenization_utils_base.py:1074`).
   v5.0.0rc0 *serialized* this as a list into `tokenizer_config.json`,
   crashing `<5.0` readers that call `.keys()`. GLM-5.1 ships
   extra_special_tokens as a **list**; GLM-4.6 ships it as `{}` (dict).
   See `precedence-rules.md#extra-special-tokens-shape`.

**Preflight rule of thumb.** For any structural question beyond "is
this a named role slot", go to #1. If #1 is unavailable (no
`tokenizer.json`, i.e. Kimi via TikTokenTokenizer), fall through to
#2 from `tokenizer_config.json["added_tokens_decoder"]`, and
cross-ref against `generation_config.json`.

Full table with file:line per backend: `references/precedence-rules.md`.

---

## Config-file precedence

For the "which EOS wins" question:

| Consumer | Reads | Wins |
|---|---|---|
| `model.generate()` (transformers) | `generation_config.eos_token_id` | Primary; `config.json` only fills unset fields |
| `apply_chat_template` | `tokenizer.eos_token` (from `tokenizer_config.json`) when template says `{{ eos_token }}` | Render only; not enforcement |
| vLLM stop-matching | Unions `generation_config.eos_token_id` list into `stop_token_ids` at `sampling_params.py:540-560` | Union |
| sglang stop-matching | Unions `hf_config.eos_token_id` and `hf_generation_config.eos_token_id` at `model_config.py:580-598` | Union |

**Consequence:** a single-int `eos_token` in `tokenizer_config.json`
paired with a three-ID list in `generation_config.json` is fine for
engines (they union) but ambiguous for any tool that only reads the
tokenizer. Preflight must read both and diff.

Full catalogue per file: `references/config-files.md`.

---

## Tokenizer-class cross-reference (2026)

Which class actually instantiates for major lab repos. Verified
against each repo's `tokenizer_config.json`.

| Lab / repo | `tokenizer_class` | Backend | Files shipped | Trust remote code? |
|---|---|---|---|---|
| moonshotai/Kimi-K2-Instruct, K2.6 | `TikTokenTokenizer` (custom, `auto_map`) | `PythonBackend` (slow) | `tiktoken.model`, NO `tokenizer.json` | **Yes** + `pip install tiktoken` |
| google/gemma-4-E4B, 26B-A4B-it | `GemmaTokenizer` + `Gemma4Processor` | `TokenizersBackend` | `tokenizer.json` (LFS), sep `chat_template.jinja` (issue #45205) | No |
| zai-org/GLM-5.1, GLM-5.1-FP8 | `TokenizersBackend` (explicit) | `TokenizersBackend` | `tokenizer.json`, no `special_tokens_map.json` | No; **transformers ≥5.0 required** |
| zai-org/GLM-4.6 | `PreTrainedTokenizer` | `PythonBackend` (alias) | `tokenizer.json` + dict `extra_special_tokens` | No |
| Qwen/Qwen3-0.6B | default | `TokenizersBackend` | Full set | No |
| Qwen/Qwen3.5-35B-A3B-Base | default | `TokenizersBackend` | Base flips EOS to `<\|endoftext\|>` vs `<\|im_end\|>` on Instruct | No |
| deepseek-ai/DeepSeek-V3 | `LlamaTokenizerFast` | `TokenizersBackend` | `tokenizer.json` (7.85 MB LFS); `added_tokens_decoder` NOT in `tokenizer_config.json` | No |
| deepseek-ai/DeepSeek-R1 | `LlamaTokenizerFast` | `TokenizersBackend` | `<think>`/`</think>` only in `chat_template.jinja`, NOT in `added_tokens_decoder` | No |
| microsoft/phi-4 | `GPT2Tokenizer` | `TokenizersBackend` | EOS is `<\|im_end\|>`; BOS is `<\|endoftext\|>` (inverted vs Qwen-Base) | No |
| mistralai/Mistral-Small-24B-Instruct-2501 | `LlamaTokenizer` | `MistralCommonBackend` if `tekken.json` present, else fast | `[INST]`/`[/INST]` at ids 3/4 | No |

Full taxonomy + `auto_map` mechanics: `references/tokenizer-classes.md`.

---

## Chat-template Jinja rendering contract

Environment built at `transformers/utils/chat_template_utils.py:234`:

```python
jinja_env = ImmutableSandboxedEnvironment(
    trim_blocks=True, lstrip_blocks=True,
    extensions=[AssistantTracker, jinja2.ext.loopcontrols]
)
jinja_env.filters["tojson"] = tojson                     # ensure_ascii=False default
jinja_env.globals["raise_exception"] = raise_exception   # throws TemplateError
jinja_env.globals["strftime_now"] = strftime_now         # LOCAL TZ, not UTC
```

Five gotchas:

1. **`tojson` defaults to `ensure_ascii=False`** — stdlib Jinja's
   default is `True`. Templates that dump CJK/emoji tool schemas rely
   on this override. A preflight tool that renders in a naive Jinja
   env will produce HTML-escaped output the model never trained on.
2. **`strftime_now` uses local time.** Llama-3.1/3.2 templates inject
   a date header; the host's timezone determines the value. A
   container running in UTC produces different prompts than a laptop
   in Europe.
3. **`ImmutableSandboxedEnvironment` blocks mutation.** Templates
   cannot `.pop()` `messages` or write to passed objects. Workarounds
   copy into locals.
4. **`loopcontrols` enables `{% break %}` and `{% continue %}`.**
   Some templates depend on these; a stripped-down renderer missing
   the extension raises `TemplateSyntaxError`.
5. **Sandbox hardening (5.22.2+, 5.23.0+).** The `dict` global exposes
   only a call and `fromkeys`; `namespace(...)` and `ns[...] = ...` raise
   `SecurityError` on a name starting with `_`; `apply_chat_template`
   drops message keys whose value is `None`. A template that renders on
   5.22.1 can fail on 5.22.2; rebuild the env with
   `snippets.build_chat_template_env()` before blaming the model.

`add_generation_prompt` semantics, `continue_final_message`,
`apply_chat_template` resolution order, `AssistantTracker` offsets:
`references/chat-template-contract.md`.

---

## Engine knob precedence (vLLM + sglang)

Predict per engine; the two diverge on every knob. File:line per knob:
`references/engine-knobs.md`.

| Knob | vLLM | sglang | Detail |
|---|---|---|---|
| `chat_template_kwargs` | Request merges over `--default-chat-template-kwargs` (request wins), then an **allowlist** drops keys the template does not declare. Allowlist fix PR #27622 shipped in **v0.11.1**; earlier versions silently dropped every kwarg for tokenizers whose `apply_chat_template` takes `**kwargs` (Kimi K2) | Literal dict update, **no allowlist**: any key reaches `apply_chat_template` | `engine-knobs.md#chat-template-kwargs-allowlist` |
| Per-request `chat_template` (top level or inside `chat_template_kwargs`) | Rejected unless `--trust-request-chat-template` (default off); other kwargs pass | `chat_template` inside `chat_template_kwargs` rejected unless `--trust-request-chat-template` (default off, since v0.5.21); other kwargs pass | `engine-knobs.md` (`validate_chat_template`) |
| Request rewrite before sampling | `adjust_request`: reasoning parser, then tool parser; may change `tools`, `stop`, `structured_outputs`, `response_format` | No hook. Hardcoded `skip_special_tokens=False`: gpt-oss/gemma4 models, `request.tools` present, and a reasoning-parser list (Mistral with `reasoning_effort`, kimi_k3, inkling, muse, others) | `engine-knobs.md` |
| Stop tokens | Primary EOS plus the `generation_config.eos_token_id` list appended to `stop_token_ids`, unless `ignore_eos` | Union of `hf_config` and `hf_generation_config` EOS ids | `engine-knobs.md#stop-token-merge` |
| Streaming detokenizer | Fast `DecodeStream`; slow path diffs `prefix_offset`/`read_offset` with a U+FFFD guard | `DetokenizerManager` subprocess, four offsets | `engine-knobs.md#incremental-detokenizer` |

Word-fragment chunks on sglang were a `serving_chat.py` double-slice
(#22510, fixed by PR #22549), not `skip_special_tokens=False`: check the
sglang version before blaming the detokenizer.

---

## Loading a tokenizer is a trust decision, even without `trust_remote_code`

A plain `AutoTokenizer.from_pretrained(...)` on a hostile repo could read
arbitrary local files (#46279, fixed 5.13.0), hit a ReDoS (#47498, 5.15.0) or
write outside the target directory on `save_pretrained` (#46191, 5.10.1).

- **Pin `transformers >= 5.15.0`** explicitly on vLLM ≤ v0.31.0: the engine
  floor alone resolves to 5.10.4. From v0.31.0 keep the pin inside vLLM's
  upper bound in `requirements/common.txt`.
- **Never pin `transformers==5.10.0`**: it is yanked, yet an exact pin
  installs it and the advisory calls it patched. First real fix: 5.10.1.
- Treat repo provenance, not the `trust_remote_code` flag, as the boundary.

Per-version floor table, CI test pin vs install floor, and the yank detail:
`references/loading-security.md`.

## Hall of shame (verified 2026)

Real incidents; token IDs, files and commit SHAs in
`references/hall-of-shame.md` at the anchor given.

| Model | Trap | Preflight check | Anchor |
|---|---|---|---|
| GLM-5.1 | EOS `[154820, 154827, 154829]`: 154827/154829 are `<\|user\|>`/`<\|observation\|>` turn primers; engines stop on turn boundaries, `skip_special_tokens=False` leaks them. `extra_special_tokens` is a **list**; `TokenizersBackend` fails import on transformers < 5.0 | `is_turn_marker_eos`, `cross_ref_files` | `#glm-5-1-three-id-eos` |
| GLM-5.1-FP8 | Patch SHA `6ad52ee` not reachable from `main` (`f396cf80`): the fix is not live | `verify_commit_reachable` against HF `/refs` | `#glm-5-1-ap-45` |
| Gemma-4-26B-A4B-it | EOS `[1, 106, 50]`; `added_tokens_decoder` only in LFS `tokenizer.json`; sidecar `chat_template.jinja` not loaded by 5.5.0 (#45205); `format_argument` renders `None`, not `null` | `cross_ref_files`, render a tool call | `#gemma-4-ap-45` |
| Kimi-K2.6 | EOS split: generation_config 163586 (`<\|im_end\|>`), tokenizer_config `[EOS]` 163585. vLLM (default `--generation-config auto`) and sglang stop on 163586; vLLM `--generation-config vllm` or a tokenizer-only reader stops on `[EOS]` alone and runs past the turn end. No `tokenizer.json`; needs `tiktoken` | `cross_ref_files` | `#kimi-k2-6-half-fix` |
| Kimi-K2.6 | `quantization_config` under `text_config`; top level looks BF16, reality is W4A16 compressed-tensors | `find_nested_quantization_config` | `#kimi-k2-6-nested-quant` |
| Qwen3 | `<\|im_end\|>` is EOS and turn terminator; Qwen3.5-**Base** flips EOS to `<\|endoftext\|>`, so a hardcoded `<\|im_end\|>` runs away on base variants | resolve EOS per snapshot, never hardcode | `#qwen3-im-end` |
| DeepSeek-V3 / R1 | Added tokens only in `tokenizer.json` (7.85 MB LFS); R1's `<think>`/`</think>` only in `chat_template.jinja` | `discover_added_tokens` with `snapshot_dir` | `#deepseek-added-tokens` |
| Phi-4 | EOS `<\|im_end\|>`, BOS `<\|endoftext\|>`, the inverse of Qwen-Base; never infer the role from the string | read ids from config | `#phi-4-inversion` |

---

## Drop-in snippets

`references/snippets.py` — copy-paste Python for preflight init-time
questions:

| Function | Answers |
|---|---|
| `discover_added_tokens(tokenizer, snapshot_dir=None)` | Every added token ID, walked Rust→Python→config→tokenizer.json |
| `resolve_marker_to_id(tokenizer, marker_str)` | ID(s) for `<\|im_end\|>` / `<\|endoftext\|>` / `<｜end▁of▁sentence｜>` etc. Length >1 = vocab collision |
| `is_turn_marker_eos(snapshot_dir)` | `[(eos_id, content, where_in_template)]` for EOS entries that the template emits as turn primers (leak-on-stream set) |
| `cross_ref_files(snapshot_dir)` | Drift findings: EOS mismatch, extra_special_tokens shape, special_tokens_map drift, template sidecar-vs-inline |
| `version_gate_tokenizer_class(cfg)` | Minimum transformers version (`TokenizersBackend` → `>=5.0`; `PreTrainedTokenizerFast` → `>=4.0` alias) |
| `build_chat_template_env()` | Minimal faithful `ImmutableSandboxedEnvironment` for offline render testing |
| `verify_commit_reachable(repo_id, sha)` | Guards against GLM-5.1-FP8-style orphan-commit traps via HF `/refs` |
| `find_nested_quantization_config(config)` | Walks `text_config`, `vision_config`, etc. — catches Kimi-K2.6 W4A16 hidden under `text_config.quantization_config` while top-level looks BF16. Returns `[(dotted_path, value)]`. |
| `summarize_quant_config(qc)` | One-line render of a `quantization_config` dict — `compressed-tensors num_bits=4 group_size=32 format=pack-quantized ignore_patterns=4 kv_cache_scheme=None`. Surfaces `kv_cache_scheme:null` (no shipped K/V scales → scale=1.0 fallback risk on `--kv-cache-dtype fp8`). |

---

## Reference map

- `references/config-files.md` — catalogue per file, drift matrix
- `references/tokenizer-classes.md` — v5 taxonomy, `auto_map`, aliases
- `references/precedence-rules.md` — five-source discovery w/ file:line
- `references/chat-template-contract.md` — Jinja env, globals, `add_generation_prompt`
- `references/engine-knobs.md` — vLLM + sglang tokenizer-adjacent flags
- `references/hall-of-shame.md` — verified 2026 incidents
- `references/snippets.py` — drop-in preflight Python
- `references/loading-security.md` — tokenizer-path CVE fixes, transformers pin per vLLM release
- `references/sources.md` — dated external references (freshen target)
