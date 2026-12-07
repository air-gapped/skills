# Cloud providers' Chat-Completions-compatible endpoints

Documented deviations from the OpenAI CC contract across 10 non-OpenAI cloud
products. All from official vendor docs (URLs in `sources.md`). The #1 cross-provider trap is the **failure-mode split**:
some providers silently ignore unsupported params, others hard-400 on them —
a portable client must know which is which.

## Contents
- [Gotcha matrix](#gotcha-matrix)
- [Anthropic (OpenAI SDK compatibility layer)](#anthropic-openai-sdk-compatibility-layer)
- [Google Gemini](#google-gemini-beta) · [DeepSeek](#deepseek-cc-is-their-native-api) · [xAI Grok](#xai-grok)
- [Groq](#groq) · [Mistral](#mistral) · [Together / Fireworks](#together--fireworks)
- [OpenRouter](#openrouter-the-normalizer) · [Azure OpenAI](#azure-openai-foundry)

## Gotcha matrix

| Gotcha | Providers |
|---|---|
| Unsupported params **silently ignored** | Anthropic (`seed`, `logprobs`, `logit_bias`, `reasoning_effort`, …), Gemini, DeepSeek (sampling in thinking mode) |
| Unsupported params **rejected 400** | Groq (`logprobs`, `logit_bias`, `top_logprobs`, `messages[].name`), xAI reasoning models (`presence_penalty`, `frequency_penalty`, `stop`), Anthropic (`n`≠1, `response_format` other than strict `json_schema`, audio/file parts, some sampling combinations) |
| `n` must be 1 | Anthropic, Groq |
| Temperature range ≠ OpenAI 0..2 | Anthropic (0..1, capped; <1 rejected on newer Claude models), Groq (0 → 1e-8), Mistral (per-model) |
| tool `strict` not honored | Anthropic (ignored — no schema guarantee) |
| `response_format` | Anthropic: only `json_schema` with `strict:true`; `json_object`/`text` → 400 |
| Reasoning field name | `reasoning_content` (DeepSeek, xAI CC), `reasoning` (Together, Groq parsed, OpenRouter), inline `<think>` (Groq raw), hidden (Anthropic compat) |
| Reasoning must be passed BACK in tool loops | DeepSeek (any request carrying `tools` → 400 if missing), OpenRouter (exact block sequence) |
| Silent truncation on context overflow | Fireworks (`context_length_exceeded_behavior: truncate` default) |
| System messages repositioned | Anthropic (all hoisted + `\n`-concatenated to one initial system) |
| CC declared legacy, Responses promoted | xAI, Groq, Azure; OpenAI itself banner-recommends Responses |

## Anthropic (OpenAI SDK compatibility layer)

Base `https://api.anthropic.com/v1/`, Anthropic key, Claude model names.
Positioning verbatim: "primarily intended to test and compare model
capabilities … not considered a long-term or production-ready solution".

- Rule: most unsupported fields are silently ignored: `reasoning_effort`,
  tool `strict`, `logprobs`, `logit_bias`, `seed`, penalties, `store`,
  `metadata`, `prediction`, `service_tier`, `image_url.detail`,
  `messages[].name`. Hard 400s: `n`≠1; `input_audio` and `file` content
  parts; `response_format` other than `json_schema` with `strict:true`
  (`json_object`/`text` rejected; schema output is supported with limits);
  on Claude 4.7+ models `temperature`<1, `top_p`≠0.99, or both set;
  forced `tool_choice` (`required`/named) on some Claude 5 models.
- `temperature` capped at 1 (Anthropic range). System/developer messages are
  ALL hoisted and concatenated (`\n`) into one initial system message —
  mid-conversation system turns lose position.
- Thinking via `extra_body {"thinking": {...}}` — improves output but the
  trace is NOT returned through CC; thinking is on by default on Claude 5 and
  Mythos models, `type:"adaptive"` is rejected (400), and `enabled` is
  converted to adaptive where the model refuses it. No prompt caching through
  this layer.
- Always-empty response fields: `usage.*_tokens_details`, `refusal`,
  `audio`, `logprobs`, `service_tier`, `system_fingerprint`. Error formats
  match OpenAI but messages differ ("only use … for logging").

## Google Gemini (beta)

Base `https://generativelanguage.googleapis.com/v1beta/openai/` (docs now at
aistudio.google.com/docs/openai). "Any other parameters … will be silently
ignored."

- `reasoning_effort` → fixed thinking budgets on 2.5 models: minimal/low=1,024,
  medium=8,192, high=24,576; Gemini 4 maps `minimal` to low and accepts
  `xhigh` only on `gemini-4-neon`/`gemini-4-hydrogen`. `none` disables
  thinking on 2.5 models only — reasoning cannot be turned off for Gemini 3 or
  Gemini 4. Can't combine with native `thinking_level`/`thinking_budget`.
- Extensions via `extra_body`: `cached_content`, `google.thinking_config`
  (`thinking_level`, `include_thoughts`), `safety_settings`, image/video params.
- Tools + structured outputs fully supported; audio input actually works
  (unlike Anthropic's layer); `service_tier` accepted (`priority`, `flex`,
  default `standard`). Also: embeddings, image gen, async video (poll
  `/v1/videos/{id}`), Batch.

## DeepSeek (CC is their native API)

Bases: `api.deepseek.com` (OpenAI format), `/anthropic` (Anthropic format),
`/beta` (prefix completion + FIM).

- **Model names**: `deepseek-flash` and `deepseek-v4-pro`. `deepseek-chat` /
  `deepseek-reasoner` were discontinued 2026-07-24; `deepseek-v4-flash` is a
  legacy alias still accepted (served by the current Flash model). Thinking
  defaults ENABLED (`extra_body {"thinking":{"type":"enabled"|"disabled"}}`);
  effort default `high`, `reasoning_effort` maps minimal→low, medium→high,
  xhigh→high, max/ultra→max.
- Originated the `reasoning_content` convention (delta + message level).
- Thinking mode: `temperature`/penalties "will not trigger an error but will
  also have no effect" — silent no-op; `top_p` is model-dependent
  (`deepseek-flash` honors it only in thinking mode, clamped to ≥0.95, fixed 1.0
  otherwise; `deepseek-v4-pro` ignores it in thinking mode — fixed 0.95 with
  tools, 1.0 without).
- Server-side tools on `deepseek-flash`: `tools:[{"type":"deepseek_web_search"},
  {"type":"deepseek_read_url"}]` in a CC request; `tool_choice` cannot name
  them. DeepSeek also serves a Responses endpoint (`/responses`).
- **Pass-back rule keyed on `tools`**: a request without `tools` need not
  resend `reasoning_content`; **a request carrying `tools` must pass back every
  prior turn's `reasoning_content` — even turns with no tool call — or the API
  returns 400**. Clients that strip reasoning break agentic loops.
- Beta: Chat Prefix Completion (last message `role:"assistant"` +
  `prefix:true`, e.g. seed ```` ```python ```` + `stop:["```"]`); FIM on
  `/completions` with `prompt`+`suffix`, max 4K tokens.

## xAI Grok

Base `https://api.x.ai/v1` (docs moved to docs.grok.com). Chat Completions is
labeled deprecated, with the Responses API promoted as better performing.

- Reasoning models **400 on** `presence_penalty`, `frequency_penalty`,
  `stop` (the classic n8n integration failure). `reasoning_effort`
  model-dependent: grok-4.7/4.6/4.5/4.3, default high (grok-4.3 low); only
  grok-4.3 accepts `none`, the others 400; grok-4.20-multi-agent uses it to
  pick agent count.
- CC responses use `reasoning_content` (DeepSeek spelling); raw traces are
  mostly encrypted (Responses-side `reasoning.encrypted_content`).
- Vendor extension — **deferred completions**: POST with `"deferred": true`
  → `{request_id}`; poll `GET /v1/chat/deferred-completion/{id}` (202 while
  pending); result readable **exactly once within 24h**.

## Groq

Base `https://api.groq.com/openai/v1`.

- **400s (not ignores)**: `logprobs`, `logit_bias`, `top_logprobs`,
  `messages[].name`; `n` must be 1. temperature 0 silently becomes 1e-8.
- Reasoning: `reasoning_format` = `parsed` (dedicated `message.reasoning`) |
  `raw` (inline `<think>`) | `hidden`; **`raw` + JSON mode/tools → 400**
  (auto-switches to parsed when unset). `include_reasoning` mutually
  exclusive with reasoning_format. Groq promotes its own Responses API.

## Mistral

Base `api.mistral.ai/v1` — CC-shaped native API, not a strict clone:
**`random_seed`** instead of `seed`; extensions `safe_prompt`,
`prompt_mode:"reasoning"`, `reasoning_effort` (none, minimal, low, medium, high, xhigh, max),
`prompt_cache_key` (cached tokens billed at 10%), `prediction`,
`guardrails`. Temperature range is per-model (discover via `/models`).

## Together / Fireworks

- Together (`api.together.ai/v1`): reasoning in **`reasoning`** field;
  `logprobs` in Together's own richer shape; `seed` best-effort; `n` and
  `logit_bias` model-dependent; `service_tier`/`store`/`metadata`/
  `prediction` accepted-but-ignored; no moderations endpoint.
- Fireworks (`api.fireworks.ai/inference/v1`): **silently truncates on
  context overflow by default** (`context_length_exceeded_behavior:
  truncate` lowers max_tokens; set `error` for OpenAI behavior); streaming
  usage ALWAYS on final chunk (no stream_options needed); extensions
  `top_k`, `min_p`, `repetition_penalty`, `mirostat_*`,
  `prompt_truncate_len`, `raw_output`, `echo`, `perf_metrics_in_response`.

## OpenRouter (the normalizer)

Base `openrouter.ai/api/v1`.

- Response carries normalized `finish_reason` PLUS `native_finish_reason`
  (raw provider value); errors normalized `{code, message, metadata}` with
  raw provider error inside; `model` = actual model served.
- **Unified reasoning**: request `reasoning: {effort | max_tokens, exclude,
  enabled}` (effort accepts max..none; Anthropic gets budget percentages —
  max/xhigh=95%, high=80%, medium=50%, low=20%, minimal=10%, min 1024;
  Gemini 3 gets thinkingLevel). Response: `message.reasoning` (plaintext) +
  `message.reasoning_details` (typed blocks).
- **Tool-loop preservation**: pass reasoning back via
  `reasoning`/`reasoning_details`; "the entire sequence of consecutive
  reasoning blocks must match the outputs generated by the model during the
  original request" — critical for Anthropic signed thinking routed through
  OpenRouter.
- Request-level `provider` object controls routing/fallbacks; middle-out
  compression is now a plugin (formerly `transforms:["middle-out"]`).

## Azure OpenAI (Foundry)

- **v1 API (GA Aug 2025)**: base `https://<res>.openai.azure.com/openai/v1/`,
  vanilla `OpenAI()` client, NO `api-version` param, plain
  OPENAI_BASE_URL/OPENAI_API_KEY; Entra ID tokens work through the vanilla
  client. Preview features opt-in via feature headers, not api-versions.
- **`model` field is still the DEPLOYMENT name**, not the model id.
- Legacy dated api-versions silently lack newer params
  (`max_completion_tokens`, `reasoning_effort`, `stream_options`, structured
  outputs each arrived in specific versions). v1 also fronts non-OpenAI
  models (DeepSeek, Grok) speaking v1 CC syntax.
