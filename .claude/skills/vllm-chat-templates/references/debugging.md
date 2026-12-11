# Debugging chat-template problems

Load when nothing in the triage table fits, or when verifying before changing flags.

## Contents

- [Golden rule](#golden-rule)
- [Stepwise workflow](#stepwise-workflow) — log prompt, bypass vLLM, capture raw output, pin versions, check known bugs
- [Error-message catalog](#error-message-catalog)
- [Rendering limits and request-supplied templates](#rendering-limits-and-request-supplied-templates) — CVE upgrade floor, render timeout, Rust fuel cap
- [Silent-misbehavior triage](#when-the-model-silently-misbehaves-no-exception) — `reasoning_content` null, empty `tool_calls`, wrong prompt, stateful breakage
- [Passing `chat_template_kwargs` correctly](#how-to-pass-chat_template_kwargs-correctly)
- [Verifying kwargs reach template](#verifying-the-kwarg-actually-reached-the-template)
- [Raw prompt dump without running inference](#raw-prompt-dump-without-running-inference)
- [Verifying tool template resolves](#verifying-a-tool-template-resolves-correctly)
- [Last resort — copy a known-good template](#last-resort-copy-a-known-good-template-and-edit)

## Golden rule

**Change one thing at a time.** Template, parser, and kwargs are three independent layers — mixing changes makes it impossible to know which fix worked.

## Stepwise workflow

### Step 1: Log the actual prompt

Enable prompt logging and compare byte-for-byte against the model card's example:

```
VLLM_LOGGING_LEVEL=DEBUG vllm serve --enable-log-requests ...
# v0.31.0+ also accepts: vllm serve --enable-log-requests --log-level DEBUG ...
```

`--disable-log-requests` was removed in v0.17.0; passing it fails argument parsing. Prompt text and token IDs are logged only at DEBUG.

In the OpenAI client, send a minimal request and `grep "prompt_token_ids\|prompt:"` the server log. If the rendered prompt lacks expected tokens (`<|im_start|>`, `<tool_call>`, `<think>`, chat-role delimiters), the chat template is the problem.

### Step 2: Bypass vLLM — reproduce with transformers alone

If the tokenizer itself produces wrong output, vLLM isn't to blame:

```python
from transformers import AutoTokenizer
t = AutoTokenizer.from_pretrained("the/model", revision="<sha>")
print(t.apply_chat_template(
    messages,
    tools=tools,                       # if applicable
    add_generation_prompt=True,
    tokenize=False,
    enable_thinking=True,              # if Qwen3
))
```

- Output matches the model card → tokenizer is fine, vLLM is dropping a kwarg. Check the allowlist (pattern #6).
- Output doesn't match the model card → tokenizer's shipped template is broken. Override with `--chat-template examples/tool_chat_template_<family>.jinja` or pin to a revision where it worked.

### Step 3: Capture raw model output

Disable all output parsing to see what the model actually emits:

```
vllm serve ...
# don't pass --tool-call-parser or --reasoning-parser
```

Then send a request and inspect `choices[0].message.content`. If the model:

- Emits `<think>...</think>` → use `--reasoning-parser` matching family.
- Emits `<tool_call>{...}</tool_call>` JSON → `--tool-call-parser hermes`.
- Emits `[{"name": ...}]` pythonic-style → `pythonic` / `llama4_pythonic`.
- Emits XML like `<tool_name>...</tool_name>` → `qwen3_xml` or model-specific.
- Emits nothing / repeats itself → template is wrong; model is seeing a malformed prompt.

### Step 4: Pin versions

Before filing a bug, record:

```bash
vllm --version
python -c "import transformers; print(transformers.__version__)"
python -c "import vllm; from vllm.model_executor.models import registry as r; print(sorted(r.ModelRegistry.get_supported_archs())[:3])"
# HF model revision — from .cache/huggingface/hub/... or huggingface-cli scan-cache
```

vLLM v0.35.0 requires **`transformers >= 5.16.1, < 5.26.0`** and `tokenizers >= 0.23.3` (`requirements/common.txt`); v0.34.0 capped it at `< 5.23.0`; v0.33.0 at `< 5.21.0`; v0.32.0 capped it at `< 5.20.0`; v0.31.0 required `>= 5.10.4, < 5.18.0` and `tokenizers >= 0.21.1`. Note this is unrelated to the "v4.44" in the error message below — that string names the transformers release that removed default chat templates, and vLLM still prints it verbatim. Do not edit it.

**Security floor: `transformers >= 5.15.0`.** It clears all three 2026 fixes in the tokenizer-loading path — including one where a hostile repo's **chat-template names** become filenames and `save_pretrained` writes outside the target directory.

| vLLM | Pin | Action |
|---|---|---|
| v0.27.0–v0.28.0 | `>= 5.5.3` | below the floor — pin `transformers >= 5.15.0` explicitly |
| v0.29.0–v0.30.0 | `>= 5.10.4` | below the floor — pin explicitly |
| v0.31.0 | `>= 5.10.4, < 5.18.0` | below the floor — pin `>= 5.15.0, < 5.18.0` |
| v0.32.0 | `>= 5.16.1, < 5.20.0` | clears it |
| v0.33.0 | `>= 5.16.1, < 5.21.0` | clears it |
| v0.34.0 | `>= 5.16.1, < 5.23.0` | clears it |
| v0.35.0 | `>= 5.16.1, < 5.26.0` | clears it; the `< 5.26.0` cap blocks any later transformers fix until a vLLM bump |

Per-fix detail: `transformers-config-tokenizers-expert` § "Loading a tokenizer is a trust decision".

Many template bugs track a specific `tokenizer_config.json` commit. Mention revision SHA in issues.

### Step 5: Check known bugs

Before assuming a new issue, search the skill's `references/sources.md` for the model family. ~80% of reports match a known issue.

## Error-message catalog

Exact strings operators see, with meaning:

| Error | Meaning | Fix |
|---|---|---|
| `ChatTemplateResolutionError: "As of transformers v4.44, default chat template is no longer allowed..."` | Neither `--chat-template`, processor, nor tokenizer provided a template. | Supply `--chat-template <path>`. |
| `VLLMValidationError: "The supplied chat template ... appears path-like, but doesn't exist! Tried: ..."` | `--chat-template` path invalid (also not found in the bundled `chat_templates/` dir). | `ls` the path; or use relative `examples/tool_chat_template_X.jinja`. |
| `TimeoutError: "Chat template rendering timed out after 30.0s..."` (v0.32.0+) | Python renderer hit `VLLM_CHAT_TEMPLATE_RENDER_TIMEOUT`; the render pool is replaced and the stuck thread keeps burning CPU. | Pathological template loop → fix the template. Legitimately huge prompt → raise `VLLM_CHAT_TEMPLATE_RENDER_TIMEOUT` (seconds; `<= 0` disables). |
| HTTP 500 `"chat template error: failed to render jinja template: engine ran out of fuel"` (Rust frontend, v0.32.0) | 500,000-instruction MiniJinja budget hit by the server's own template on a long conversation. | Upgrade to v0.33.0, or serve chat through the Python frontend. On v0.33.0+ the message reads `chat template exceeded its fuel budget; adjust VLLM_CHAT_TEMPLATE_FUEL to override` and only a request-supplied template can hit it. |
| `"Chat template is passed with request, but --trust-request-chat-template is not set."` | Request carried `chat_template` (top-level or in `chat_template_kwargs`); `/v1/responses` enforces this from v0.32.0. | Move the template to `--chat-template`, or set `--trust-request-chat-template` on trusted deployments only. |
| `--chat-template is not supported by the <renderer> renderer; use --tokenizer-mode hf to render a Jinja chat template` (Rust frontend startup, v0.34.0+; a request `chat_template` returns HTTP 400 with `param: "chat_template"`) | The resolved renderer is native (DeepSeek V3.2/V4/V4.1, Harmony, Inkling, Kimi K3, GLM-5.3) and renders no Jinja; earlier builds ignored the template silently. | Drop `--chat-template`, or serve with `--tokenizer-mode hf` to render a Jinja template. |
| `ValueError: "Found unexpected chat template kwargs from request: {...}"` | Request passed reserved kwargs (`chat_template`, `tokenize`). | Remove from `extra_body`. |
| `chat_template_kwargs contains server-owned tokenizer options: ...` (HTTP 400, v0.35.0+) | Request passed `tokenize`, `padding`, `max_length` or `tokenizer_kwargs` (HF renderers also `return_dict`, `return_tensors`). | Remove from `chat_template_kwargs`; the server sets them. |
| `Cohere tokenizer mode does not support request-supplied chat templates. Use --chat-template to configure a server template.` (HTTP 400, v0.35.0+) | `--tokenizer-mode cohere` refuses a request `chat_template`, trusted or not. | Set the template with `--chat-template`. |
| `VLLMValidationError: "Found more '<##IMAGE##>' placeholders in input prompt than actual multimodal data items."` | Template has more image placeholders than images in request. | Reduce placeholders or include more images. |
| `VLLMValidationError: "Missing 'type' field in multimodal part."` | Malformed content part. | Every `content` item needs `{"type": "..."}`. |
| `VLLMValidationError: "Mixing raw image and embedding inputs is not allowed"` | Request has both `image_url` and `image_embeds`. | Pick one. |
| `VLLMValidationError: "You must set \`--enable-mm-embeds\` to input \`image_embeds\`"` | Embeddings provided but flag missing. | Add `--enable-mm-embeds`. |
| `"Unexpected combination of role and message content"` with `tool_chat_template_granite_20b_fc.jinja` | The shipped template raises on any `system` message through v0.34.0 (fixed in v0.35.0, #66348). | Upgrade to v0.35.0, or patch a copy to loop over `loop_messages`, or drop the system message. |
| `ValueError: "Cannot put tools in the first user message when there's no first user message!"` | Tool template injects into first user msg; none exists. | Prepend a user message. |
| `ValueError: "This model only supports single tool-calls at once!"` | Multiple tool calls in message but template is single-call. | Switch to parallel-tool template or send one at a time. |
| `HarmonyError: ...` (on gpt-oss) | `openai_harmony` vocab load failed. | v0.31.0+: `oss-harmony` embeds the vocab — check `pip show openai-harmony`; if present it overwrote the module, uninstall it and reinstall `oss-harmony`. v0.30.0 and older: pre-download tiktoken, set `TIKTOKEN_ENCODINGS_BASE`. |
| Template renders `<tools>\n</tools>` instead of tool result | `--chat-template-content-format auto` misrouting. | Set content-format to `openai` or `string` explicitly; see GLM #39614. |
| Jinja `_try_extract_ast()` exception | `\n` escape double-converted. | Pass template file path, don't shell-interpolate string. |

## Rendering limits and request-supplied templates

- **Below v0.32.0 one request can wedge every chat endpoint — upgrade** (CVE-2026-115911, CVE-2026-115918). v0.16.0–v0.31.0: `/v1/responses` accepts `chat_template_kwargs.chat_template` from any authenticated caller without `--trust-request-chat-template`. v0.19.0–v0.31.0: rendering has no time or size bound, so one hostile template — from that request path, or shipped in a model repo's `tokenizer_config.json` — blocks `/v1/chat/completions`, `/v1/responses` and `/tokenize` until the API-server process restarts, or OOM-kills it. `/v1/systemone` on v0.32.0–v0.33.x accepts a request-supplied template without `--trust-request-chat-template` (fixed in v0.34.0). Not upgraded yet: pass a vetted `--chat-template` — it overrides both the request-supplied and the repo template.
- **Below v0.35.0 one small request can OOM-kill the server through `chat_template_kwargs`** (GHSA-6gwm-4grm-wq99, v0.15.0–v0.34.x). A request that turns on `tokenize` and sets `padding` / `max_length` makes the API server build a padded token list (tens of millions of entries) before the model-length check. v0.35.0 rejects these keys with HTTP 400 (`server-owned tokenizer options`). Not upgraded yet: have a gateway reject requests whose `chat_template_kwargs` holds `tokenize`, `padding`, `max_length`, `tokenizer_kwargs`, `return_dict` or `return_tensors`.
- **v0.32.0+ bounds template rendering** (#50300; no static template validation shipped despite the release note). Python online renderer: `TimeoutError: Chat template rendering timed out after 30.0s` — raise `VLLM_CHAT_TEMPLATE_RENDER_TIMEOUT` (seconds, default 30; `<= 0` disables) for a legitimately huge prompt. Rust frontend **on v0.32.0**: every render, the server's own template included, is capped at 500,000 MiniJinja instructions with no knob — a long conversation (reported from ~1,700 messages; template-dependent) returns HTTP 500 `engine ran out of fuel` and every later request in that session fails; the Rust frontend on v0.22.0–v0.32.x also renders any request-supplied `chat_template` regardless of `--trust-request-chat-template` (GHSA-pg33-83w5-55qm). Fix: v0.33.0 (#62374, #62673) — the cap applies only to request-supplied templates, which now need `--trust-request-chat-template`; `VLLM_CHAT_TEMPLATE_FUEL` raises it (`0` disables). Staying on v0.32.0: serve chat through the Python frontend. `/v1/responses` now refuses `chat_template` inside `chat_template_kwargs` unless `--trust-request-chat-template` is set, as chat-completions already did.

## When the model silently misbehaves (no exception)

### Symptom: `reasoning_content` is `null`

Order of checks:

1. On v0.16.0+, does the client read `reasoning`? The response no longer carries `reasoning_content`; run `jq '.choices[0].message | keys'` — `reasoning` present means the parser worked and the client needs fixing (SKILL.md pattern 15). Below v0.16.0 skip this check.
2. Is `--reasoning-parser <name>` set and matching the model family?
3. Is the model emitting `<think>...</think>` in raw output (step 3 above)?
4. Is the template **prepending** `<think>\n` before generation? → DeepSeek-R1 pattern: output carries only `</think>`. Breaks the split only on vLLM ≤ v0.7.2; on v0.7.3+ the parser treats text before `</think>` as reasoning, so look elsewhere.
5. Is `skip_special_tokens=true` stripping control tokens? Try `extra_body={"skip_special_tokens": false}`.

If 4 applies: newer vLLM versions' `deepseek_r1` parser handles the missing open tag. Upgrade.

### Symptom: `tool_calls` is empty but model clearly tried

1. Is `--tool-call-parser` right? Common mismatches:
   - Qwen3-Coder with `hermes` → wrong (use `qwen3_xml`).
   - Llama-4 with `hermes` → wrong (use `llama4_pythonic`).
   - Gemma-3 with `hermes` → wrong (use `pythonic`).
2. Is the template injecting `tools` at all? Dump prompt (step 1) and look for tool definitions.
3. Try `tool_choice="required"` or a named tool. If it works, the model emits tool calls but the `auto`-mode parser can't detect them — fall through to `required` or fix the template.
4. Multi-turn: is there a `tool_calls=[]` history item that crashes the template (Llama #13978)?

### Symptom: Prompt doesn't match model card

1. Check which template actually resolved — grep server startup log for "chat template". vLLM logs the path used.
2. Does the `--chat-template` path exist? If not, vLLM raises on some tokenizer modes, silently ignores on others.
3. Tokenizer mode: `--tokenizer-mode mistral` silently ignores `--chat-template` (#25401).
4. Multimodal: AutoProcessor template is skipped when `tools` is in request (intentional).

### Symptom: Works once, breaks on second request

1. Whitespace accumulation in template? DeepSeek V3.1 #28804.
2. Template is stateful and mutating global? Rare but happens — restart server between requests to confirm.
3. Concurrent load? Gemma-4 `<pad>` token bug #39392 — try `--max-num-seqs 1` to isolate.

## How to pass `chat_template_kwargs` correctly

The OpenAI Python client swallows unknown top-level kwargs. Use `extra_body`:

```python
response = client.chat.completions.create(
    model="Qwen/Qwen3-30B-A3B-Instruct-2507",
    messages=[{"role": "user", "content": "hi"}],
    extra_body={
        "chat_template_kwargs": {
            "enable_thinking": False,
        }
    },
)
```

Not:

```python
# WRONG — silently dropped by OpenAI client
response = client.chat.completions.create(
    ...,
    chat_template_kwargs={"enable_thinking": False},
)
```

## Verifying the kwarg actually reached the template

Write a throwaway Jinja template that emits the kwarg value:

```jinja
{%- if enable_thinking is defined -%}
  DEBUG: enable_thinking={{ enable_thinking }}
{%- endif -%}
...
```

Save as `/tmp/debug.jinja`, pass `--chat-template /tmp/debug.jinja`, fire a request, inspect server log for the rendered prompt. If `DEBUG:` line is missing, the kwarg got dropped.

## Raw-prompt dump without running inference

Use `scripts/render_template.py` (if present in the vLLM checkout) or run directly in Python:

```python
from vllm.tokenizers import get_tokenizer   # old vllm.transformers_utils.tokenizer path removed in v0.22.0
t = get_tokenizer("Qwen/Qwen3-30B", trust_remote_code=True)
print(t.apply_chat_template(
    [{"role":"user","content":"hi"}],
    tokenize=False, add_generation_prompt=True,
))
```

Use this to test chat-template overrides before starting a server.

## Verifying a tool template resolves correctly

After starting the server, one-off request:

```bash
curl -s http://localhost:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "Qwen/Qwen3-30B",
    "messages": [{"role": "user", "content": "what time is it?"}],
    "tools": [{
      "type": "function",
      "function": {"name": "now", "description": "current time", "parameters": {"type": "object"}}
    }],
    "tool_choice": "required"
  }' | jq .
```

`tool_choice: "required"` forces a structured-output FSM — if the model still can't produce a tool call, the template isn't injecting tools at all.

## Last resort: copy a known-good template and edit

The `examples/tool_chat_template_*.jinja` files are maintained by model-family experts. For a near-sibling model (e.g. Llama-3.1 template applied to a Llama-3 finetune), copy the existing template, adjust the `bos_token` / `eos_token` / role tokens to match the target tokenizer, then test. Writing Jinja from scratch requires understanding how the family's native parser expects its output shaped — the chat template must match the parser's state machine, not the other way around.
