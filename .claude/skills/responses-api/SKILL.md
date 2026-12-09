---
name: responses-api
description: Reference for the OpenAI Responses API (/v1/responses), OpenResponses open standard, and Codex CLI. Covers the request/response schema, previous_response_id, Conversations API, server-side compaction, WebSocket transport, hosted Shell tool, Skills, tool_search, MCP connectors, prompt caching, phase field, 59 typed streaming events, 10-backend support matrix (vLLM, llama.cpp, mistral.rs, Ollama, LiteLLM, SGLang, Llama Stack, TensorRT-LLM, Bifrost, Lemonade), and Chat Completions translation with 17 gotchas.
when_to_use: Triggers on responses endpoint, output items, InputItem, OutputItem, conversations endpoint, /v1/responses/compact, compaction output item, phase field, tool_search, hosted shell, reasoning.encrypted_content, Codex CLI client_metadata, previous_response_id, conversation field, OpenResponses spec, prompt_cache_key, or migrating off the Assistants API. Also on "implementing Responses API", "proxying OpenAI Responses", "debugging streaming event order", "translating Chat Completions to Responses", or reviewing per-backend Responses quirks.
argument-hint: "[topic: spec, streaming, translation, backends, adoption]"
---

# Responses API Reference

The OpenAI Responses API (`POST /v1/responses`) is the recommended API for
agentic workloads. Chat Completions is NOT deprecated, but OpenAI calls it
legacy: build new projects on Responses.

**Sibling protocols in the `inference-apis` plugin.** Backend support for
Responses is far thinner than for **`chat-completions-api`**, which remains the
lingua franca every server implements — check that skill before assuming a
target speaks Responses, and for the translation seam when it doesn't. The
Anthropic-protocol equivalent is **`messages-api`**. Three protocols, one
question: which surface does this backend actually serve?

Codex CLI dropped Chat Completions in Feb 2026; most major clients (OpenCode, Continue.dev, Cline, Zed, Roo-Code, Vercel AI SDK 5+) now default to Responses. 10 backends serve `/v1/responses` (LM Studio also does). **Llama Stack and Ollama implement `/v1/responses/compact` themselves**; the LiteLLM and Bifrost gateways expose the route as passthrough only — it works when the upstream provider supports compaction. Full adoption timeline and per-client status in `references/adoption.md`.

## Key Differences from Chat Completions

| Aspect | Chat Completions | Responses API |
|--------|------------------|---------------|
| Input | `messages[]` with `role`+`content` | `input` (string or `InputItem[]`) + `instructions` |
| Output | `choices[0].message` | `output[]` array of typed `OutputItem`s |
| Tool defs | `tools[].function.{name,params}` (nested) | `tools[].{type,name,params}` (flat, `strict:true` default) |
| Tool calls | `message.tool_calls[].function` | Separate `function_call` output items |
| Tool results | `{"role":"tool","tool_call_id":"..."}` message | `{"type":"function_call_output","call_id":"..."}` input item |
| State | Client manages full history | Server via `previous_response_id` OR `conversation` (Conversations API) |
| Streaming | Single delta event, data-only SSE | 59 typed events (HTTP SSE or WebSocket since 2026-02-23) |
| Built-in tools | None | web_search, file_search, code_interpreter, computer (GA 2026-03-05), MCP, image_gen, **shell** (2026-02-10), **tool_search** (2026-03-05) |
| Skills | N/A | Attach via `tools[].environment.skills[]` inside hosted Shell |
| Reasoning | `reasoning_effort` top-level | `reasoning: {effort: "none".."xhigh" ("max" on GPT-5.6+), summary (`generate_summary` deprecated), context, mode}` |
| Context mgmt | None | `context_management.compact_threshold` + `compaction` output item, a final `compaction_trigger` input item, or `POST /v1/responses/compact` |
| Reasoning persistence | Discarded between turns | Kept server-side; pass via `previous_response_id` or `include: ["reasoning.encrypted_content"]` |
| Finish | `finish_reason` string | `response.status` + per-item `status` |
| Prompt caching | `prompt_cache_key` (same) | `prompt_cache_key` + `prompt_cache_retention` (pre-5.6) or `prompt_cache_options.ttl: "30m"/"12h"` (GPT-5.6+) |
| Resume dropped stream | No | `GET /v1/responses/{id}?stream=true&starting_after=<seq>` |

## Critical Gotchas

Non-obvious traps with silent failure modes. Full list: `references/translation-mapping.md` (17 gotchas).

- **`phase` field must be preserved verbatim** on assistant messages for gpt-5.3-codex and later (gpt-5.4/5.5/5.6). Dropping it silently re-emits preambles as final answers (opencode #15528). Codex CLI's protocol treats availability as provider/model-varying — preserve when present, treat absent as phase-unknown.
- **GPT-6.2+ prefix rules**: top-level `instructions` is appended after `input` and is never cache-eligible — put reusable instructions in the first `developer` input message. Editing earlier `developer` messages or tool calls, or changing model, drops reasoning items. Change reasoning effort mid-conversation with a trailing `configuration_update` input item, not the top-level `reasoning.effort`. Tool calling on GPT-6.2 requires the Responses API.
- **`reasoning.encrypted_content` required with `store: false`**. Set `include: ["reasoning.encrypted_content"]` every turn; dropping reasoning costs ~3% SWE-bench on GPT-5 and about a third of the score on long-horizon agent loops (`references/translation-mapping.md` gotcha 2).
- **`ResponseInputMessageItem.type` is REQUIRED** (breaking 2026-03-25). Implicit-type messages fail.
- **Tool defs are flat, not nested**: `{"type":"function","name":"...","parameters":{...}}` — NOT `{"type":"function","function":{"name":...}}` (Chat Completions form).
- **`strict` default flipped**: Responses API = `true`, Chat Completions = `false`. Set explicitly when converting.
- **MCP `{never: {tool_names: []}}` silently disables ALL approvals**. With an empty exempt list, use string `"always"` instead (community 1368778, llama-stack #3443).
- **Compaction output items are opaque encrypted** — preserve byte-for-byte when chaining; drop items preceding the most recent `compaction` when chaining stateless.
- **WebSocket needs session-sticky routing**. `previous_response_id` state is connection-local; without stickiness, multi-turn tool chains break on reconnect (CLIProxyAPI #2596).
- **vLLM silently ignores `store: true`** unless launched with `VLLM_ENABLE_RESPONSES_API_STORE=1` (env var, no CLI flag) — retrieval and `previous_response_id` chaining then 404 with nothing in the server log (still the case at v0.35.0). SGLang gates the same features behind `--enable-response-store` (default off, 400 error when off).
- **The vLLM store is per-replica in-memory** (plain dict, no shared backend, through v0.35.0) — behind a load balancer, `previous_response_id` chaining 404s (`"Response with id ... not found"`) whenever the next turn lands on a different replica. For fleets: keep clients stateless (full-history replay) or let the gateway own sessions (LiteLLM spend-log reconstruction); never enable per-replica stores without affinity.

## Quick Reference

- **Spec**: `references/spec.md` — full request/response schema, Conversations
  API, Prompt Caching, Transport Modes, Breaking Changes 2026, OpenResponses spec
- **Streaming**: `references/streaming-events.md` — all 59 SSE event types,
  WebSocket transport, resumable streaming, OpenResponses vs OpenAI event
  naming, per-backend quirks
- **Translation**: `references/translation-mapping.md` — Chat Completions <->
  Responses conversion with 17 gotchas
- **Backends**: `references/backend-implementations.md` — 10-column support
  matrix and per-backend notes (including new Llama Stack, TensorRT-LLM,
  Lemonade, Bifrost)
- **Adoption**: `references/adoption.md` — Client adoption, timeline Feb-Dec 2026,
  OpenResponses backer list
- **Sources**: `references/sources.md` — dated per-URL index with `Last verified:`
  stamps and tracked issue/PR statuses; consult before flagging a claim as stale

## Procedures

### Adding Responses API support to a provider
1. Check the backend support matrix in `references/backend-implementations.md`
   (10 backends).
2. If the backend serves `/v1/responses` natively, a proxy can pass it
   through opaquely.
3. If the backend only serves Chat Completions, translation is needed — see
   `references/translation-mapping.md` for the field mapping and 17 critical
   gotchas.
4. Probe the live endpoint: a text request returns a `message` output item; a
   `function_call` answered by `function_call_output` (same `call_id`) yields
   a reply; a stream passes **Debugging** steps 2–4; with `store: true`,
   `GET /v1/responses/{id}` and a `previous_response_id` turn return 200 (404 =
   store off or another replica). Done when every matrix row for that backend
   is confirmed or marked unsupported.

### Debugging a Responses API streaming issue
1. Capture the raw SSE stream first — event names arrive in the `event:` field:
   ```bash
   curl -sN http://localhost:8000/v1/responses -H "Content-Type: application/json" \
     -d '{"model":"<model>","input":"hi","stream":true}' | head -40
   ```
2. Check the required event ordering in `references/streaming-events.md` —
   `response.created` MUST be first.
3. Verify `response.output_item.added` precedes any deltas for that
   `output_index`. Note: OpenAI gpt-5.3-codex and some backends skip this
   (LiteLLM #22102, closed without a fix).
4. Verify `response.content_part.added` precedes any `output_text.delta` for
   that `content_index`. Azure passthrough via LiteLLM still strips these
   setup events (#20975, closed unfixed — treat as broken).
5. Check Known Backend Quirks table in `references/streaming-events.md` for
   per-backend deviations (vLLM omits `[DONE]`, llama.cpp emits all
   `output_item.done` at stream end, mistral.rs has stream+store bugs, etc.).
6. If parallel tool calls crash on vLLM+Qwen3.5 (AssertionError in serving.py):
   fixed in vLLM ≥ v0.25 (#39584) — upgrade; on older versions switch to
   sequential tool calls.
7. Done when every `output_index` in the capture passes steps 2–4, or each
   deviation matches a row in the Known Backend Quirks table.

### Handling stateful conversations
1. Client may pass either `previous_response_id` OR `conversation`
   (Conversations API, IDs like `conv_...`). They are **billing-equivalent**
   but the latter has no 30-day TTL.
2. ZDR tenants auto-enforce `store: false` — use the Conversations API or
   replay the full input client-side.
3. See **Critical Gotchas** above for `phase`, `reasoning.encrypted_content`,
   and `compaction` preservation requirements — all three apply here. Done
   when a replayed turn carries all three unchanged from the prior response.

### Understanding a Responses API request/response
Read `references/spec.md`: §Request Schema, §Output Item Types (2026 items
`compaction`, `shell_call`, `tool_search_call`, `output_video`,
`mcp_approval_request`), §Tool Definitions (incl. GPT-5.6
`programmatic_tool_calling`) and §Breaking Changes 2026.

### Handling WebSocket transport
1. `wss://api.openai.com/v1/responses` (launched 2026-02-23). Same event model
   as HTTP SSE.
2. Sequential only — one in-flight per socket. 60-minute connection cap.
3. `stream` and `background` flags ignored. See **Critical Gotchas** for the
   session-sticky routing requirement on multi-turn chains.

