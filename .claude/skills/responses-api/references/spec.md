# Responses API Specification

Source: OpenAI OpenAPI spec (openai-python v3.66.0 types), OpenResponses spec (release 2026-04-24), Azure Foundry docs, OpenAI changelog through 2026-12-06.

## Contents
- [Endpoint](#endpoint) — POST /v1/responses and related endpoints
- [Request Schema](#request-schema) — required and optional fields
- [Input Item Types](#input-item-types) — message, function_call, function_call_output, reasoning
- [Response Object](#response-object) — complete JSON structure with usage
- [Output Item Types](#output-item-types) — message, function_call, reasoning, web_search, etc.
- [Tool Definitions](#tool-definitions) — function (flat), shell, tool_search, computer, web_search, file_search, code_interpreter, mcp
- [Conversation State](#conversation-state) — previous_response_id, Conversations API, client-side, compaction
- [Conversations API](#conversations-api) — /v1/conversations endpoint
- [Prompt Caching](#prompt-caching) — prompt_cache_key, prompt_cache_retention, prompt_cache_options
- [Transport Modes](#transport-modes) — HTTP SSE vs WebSocket
- [Breaking Changes 2026](#breaking-changes-2026) — field renames and required-field flips
- [OpenResponses Specification](#openresponses-specification) — open standard differences

## Endpoint

`POST /v1/responses` — Create a model response

Additional endpoints:
- `GET /v1/responses/{id}` — Retrieve stored response
- `GET /v1/responses/{id}?stream=true&starting_after=<seq>` — Resumable streaming after dropped connection
- `DELETE /v1/responses/{id}` — Delete stored response
- `GET /v1/responses/{id}/input_items` — List input items
- `POST /v1/responses/compact` — Standalone one-shot compaction (accepts `model` + `input` or `previous_response_id`, returns compacted response)
- `POST /v1/conversations` — Create persistent conversation (see Conversations API below)
- `GET/DELETE /v1/conversations/{id}` — Manage conversation
- `GET /v1/conversations/{id}/items` — List conversation items

WebSocket transport (launched 2026-02-23): `wss://api.openai.com/v1/responses`.
60-minute connection cap, one in-flight request per socket. See Transport Modes.

## Request Schema

### Required fields
| Field | Type | Description |
|-------|------|-------------|
| `model` | `string` | Model ID |
| `input` | `string \| InputItem[]` | Text or array of typed input items |

### Optional fields
| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `instructions` | `string?` | null | System message (NOT carried over via previous_response_id; billed every turn when chaining) |
| `previous_response_id` | `string?` | null | Chain to prior response for multi-turn |
| `conversation` | `string \| object?` | null | Conversation ID (`conv_...`) or object. Coexists with `previous_response_id`; no 30-day TTL |
| `stream` | `boolean?` | false | Enable SSE streaming (ignored on WebSocket transport) |
| `store` | `boolean?` | true | Persist for later retrieval (30 days). ZDR tenants auto-enforce `false` |
| `temperature` | `number?` | 1 | 0-2 |
| `top_p` | `number?` | 1 | 0-1 |
| `max_output_tokens` | `integer?` | null | Min 16 |
| `tools` | `Tool[]` | [] | Tool definitions |
| `tool_choice` | `string \| object` | "auto" | "none"/"auto"/"required"/specific |
| `parallel_tool_calls` | `boolean?` | true | Allow concurrent tools |
| `text` | `object?` | null | `{format: {type: "text"/"json_object"/"json_schema"}}` |
| `reasoning` | `object?` | null | `{effort, summary: "auto"/"concise"/"detailed", context: "auto"/"current_turn"/"all_turns", mode: "standard"/"pro"}`. `effort` takes `none`/`minimal`/`low`/`medium`/`high`/`xhigh`/`max` (not every model takes every value); `"none"` is default on gpt-5.2+; `"max"` and Pro mode added with GPT-5.6 (2026-07-09). `generate_summary` is deprecated in favour of `summary`. `context` picks which reasoning items are re-rendered on later turns (`gpt-5.6` family defaults to `all_turns`, earlier models `current_turn`). GPT-6.2 does not accept `temperature`, `top_p` or `top_logprobs` |
| `truncation` | `string?` | "disabled" | "auto" or "disabled" |
| `include` | `string[]?` | null | Extra data: `reasoning.encrypted_content`, `file_search_call.results`, `web_search_call.results`, `web_search_call.action.sources`, `message.input_image.image_url`, `computer_call_output.output.image_url`, `code_interpreter_call.outputs`, `message.output_text.logprobs` (not on GPT-6.2) |
| `metadata` | `object?` | {} | Up to 16 key-value pairs |
| `user` | `string?` | null | End-user ID |
| `service_tier` | `string?` | null | "auto"/"default"/"flex"/"scale"/"priority"/"fast"/"ultrafast". `fast` is echoed back as `priority`; `ultrafast` is access-controlled and model-gated. The response echoes the tier actually used, which may differ from the request |
| `background` | `boolean` | false | Run asynchronously; retained ~10 min; NOT ZDR-compatible; poll via `GET /v1/responses/{id}` |
| `background_options` | `object?` | null | `{completion_window: "soonest"/"2h"/"8h", continuation_id}` (public beta, 2026-11-17). `2h`/`8h` need `background: true`, Standard processing and no streaming; token rates 30% / 40% below Standard. `continuation_id` only groups related background requests, it adds no history. New models (GPT-6.2) do not support `service_tier: flex` |
| `access_programs` | `object?` | null | `{cyber: "standard"/"daybreak_blue"/"daybreak_red"}`; a proxy must forward it, and a Daybreak requirement the key lacks returns 403 |
| `max_tool_calls` | `integer?` | null | Cap agentic loop iterations |
| `context_management` | `object[]?` | null | Server-side compaction: `[{type: "compaction", compact_threshold: <int>}]`. Min threshold 1000. Emits `compaction` output item when triggered |
| `prompt_cache_key` | `string?` | null | Routing stickiness for prefix cache. Combines with prefix hash |
| `prompt_cache_retention` | `string?` | "24h" (non-ZDR) | **Pre-GPT-5.6 models only** (SDK marks it deprecated). `"in_memory"` (5-60 min) or `"24h"`; gpt-5.5/5.5-pro accept `"24h"` only. **Default flipped to `"24h"` for non-ZDR orgs 2026-05-29** (was `"in_memory"`); ZDR orgs stay `"in_memory"`. 24h is pricing-neutral but ZDR-ineligible |
| `client_metadata` | `object?` | null | Free-form metadata; Codex CLI populates `installation_id`, `session_id`, `thread_id`, `turn_id`, `window_id` here and caps its turn-metadata value at 8096 characters (the API rejects a larger value) |
| `moderation` | `object?` | null | Input/output moderation assessment (added 2026-06-04, also on Chat Completions) |
| `prompt_cache_options` | `object?` | null | GPT-5.6+ cache control: `{mode: "implicit"/"explicit", ttl: "30m"/"12h", prewarm, comparison_response_id}`. `ttl` is a minimum lifetime; writes cost 1.25× input at `"30m"`, 2.5× at `"12h"` (Responses only), reads 0.1× (0.05× on GPT-6.1/6.2 Sol and Terra, GPT-6.2 Astra). Explicit breakpoints go on content blocks as `prompt_cache_breakpoint: {mode: "explicit", ttl?}` — max 4 writes per request, none in top-level `instructions` or on `additional_tools` items. Unsupported `ttl` → 400 |

## Input Item Types (discriminated by `type`)

| Type | Role | Key Fields | Maps to Chat Completions |
|------|------|------------|--------------------------|
| `message` | user/system/developer/assistant | `content`, optional `phase` on assistant | `messages[]` |
| `function_call` | (replay previous) | `call_id`, `name`, `arguments` | `assistant` message with `tool_calls` |
| `function_call_output` | (tool result) | `call_id`, `output` | `tool` role message |
| `reasoning` | (replay reasoning) | `summary`, `content`, `encrypted_content` | `reasoning_content` field on assistant message |
| `computer_call_output` | (screenshot) | `call_id`, `output`, `acknowledged_safety_checks` | N/A |
| `item_reference` | (pointer) | `id` | N/A |
| `compaction` | (server-emitted) | opaque, encrypted — preserve between turns | N/A |
| `compaction_trigger` | (client) | must be the FINAL input item; asks the server to compact the current context and answer with one `compaction` output item (Codex sends it on `POST /v1/responses`) | N/A |
| `configuration_update` | (client) | `reasoning.effort` and `text.format` for later responses, until a later update replaces them (GPT-6+; keeps the cached prefix intact) | N/A |
| `program`, `program_output` | (replay) | programmatic-tool-calling pair; round-trip `fingerprint` unchanged | N/A |
| `additional_tools` | (replay) | `role`, `tools[]` made available at this point in the conversation | N/A |

**Breaking (2026-03-25)**: `ResponseInputMessageItem.type` is REQUIRED.
Implicit-type messages now fail. Also: `InputAudio` removed from
`ResponseInputContent`.

**`phase` field** (added 2026-02-24, REQUIRED on gpt-5.3-codex+): on assistant
messages only, values `"commentary"` or `"final_answer"`. API rejects `phase`
on user messages. Dropping `phase` when replaying silently re-emits preambles
as final answers. Codex CLI's protocol models it as optional and
provider/model-varying — consumers treat absent as phase-unknown.

Content types for user messages: `input_text`, `input_image` (image_url +
detail), `input_file` (filename, file_data/file_url). Input files now accept
docs, presentations, spreadsheets, code, and plain text — not only PDFs
(2026-02-24). `input_image.detail` accepts `"low"/"high"/"auto"/"original"` —
`"original"` (GPT-5.6, 2026-07-09) submits images at native dimensions.

## Response Object

```json
{
  "id": "resp_...",
  "object": "response",
  "created_at": 1741476777,
  "status": "completed",       // "completed" | "failed" | "in_progress" | "incomplete"
  "error": null,
  "incomplete_details": null,  // {reason: "max_output_tokens" | "content_filter"}
  "model": "gpt-4o-2024-08-06",
  "output": [...],             // OutputItem[]
  "output_text": "...",        // convenience: aggregated text
  "usage": {
    "input_tokens": 328,
    "input_tokens_details": {"cached_tokens": 0},
    "output_tokens": 52,
    "output_tokens_details": {"reasoning_tokens": 0},
    "total_tokens": 380
  },
  // All request params echoed back:
  "instructions": null, "previous_response_id": null,
  "metadata": {}, "temperature": 1.0, "top_p": 1.0,
  "max_output_tokens": null, "tools": [], "tool_choice": "auto",
  "parallel_tool_calls": true, "truncation": "disabled",
  "store": true, "reasoning": null, "text": null, "user": null
}
```

## Output Item Types (discriminated by `type`)

### `message`
```json
{"type": "message", "id": "msg_...", "role": "assistant", "status": "completed",
 "content": [{"type": "output_text", "text": "Hello!", "annotations": [...]}]}
```

### `function_call`
```json
{"type": "function_call", "id": "fc_...", "call_id": "call_abc123",
 "name": "get_weather", "arguments": "{\"location\":\"SF\"}", "status": "completed"}
```

### `reasoning`
```json
{"type": "reasoning", "id": "rs_...", "status": "completed",
 "summary": [{"type": "summary_text", "text": "Analyzing..."}]}
```

### `web_search_call`
```json
{"type": "web_search_call", "id": "ws_...", "status": "completed"}
```

### `file_search_call`
```json
{"type": "file_search_call", "id": "fs_...", "status": "completed",
 "queries": ["query"], "results": [{file_id, text, filename, score}]}
```

### `computer_call`
```json
{"type": "computer_call", "id": "cu_...", "call_id": "call_...",
 "action": {/* click/type/screenshot/scroll */, "keys": ["ctrl"]},
 "status": "completed"}
```

GPT-5.4+ may batch actions in an `actions[]` array. `keys` array (added
2026-03-17) carries held modifier keys for click/double_click/drag/move/scroll.

### `shell_call` + `shell_call_output` (added 2026-02-10)
```json
{"type": "shell_call", "id": "sh_...", "call_id": "call_...",
 "command": "...", "status": "completed"}
{"type": "shell_call_output", "call_id": "call_...",
 "output": "stdout...", "exit_code": 0}
```

### `tool_search_call` + `tool_search_output` (added 2026-03-05, gpt-5.4+)
```json
{"type": "tool_search_call", "id": "ts_...", "query": "...",
 "status": "completed"}
{"type": "tool_search_output", "id": "tso_...",
 "tools": [/* resolved tools */], "status": "completed"}
```

### `compaction` (server-emitted, added 2026-02-10)
Opaque encrypted item emitted inline in stream when
`context_management.compact_threshold` is crossed. Preserve between turns via
`previous_response_id` or include in next `input` array. Drop items preceding
the most recent compaction when chaining stateless.

### `output_video` (Sora, added 2026-03-12)
Video output item with generated content reference.

### `mcp_approval_request` + `mcp_approval_response`
Surfaces when an MCP call requires approval (see MCP tool `require_approval`).
Clients reply with an `mcp_approval_response` input item.

### `program` + `program_output` (programmatic tool calling, GPT-5.6+)
```json
{"type": "program", "id": "...", "call_id": "call_...", "code": "<JavaScript>", "fingerprint": "<opaque>"}
{"type": "program_output", "id": "...", "call_id": "call_...", "result": "...", "status": "completed"}
```
`fingerprint` is an opaque replay token that must be round-tripped. A `function_call`, `shell_call` or `apply_patch_call` the program emits carries `caller: {type: "program", caller_id: <program call_id>}` (`{type: "direct"}` otherwise); its output input-item carries a matching `caller`.

### `apply_patch_call` + `apply_patch_call_output`
Emitted for the `apply_patch` tool (`create_file` / `delete_file` / `update_file` operations as unified diffs).

Additional types: `code_interpreter_call`, `image_generation_call`, `mcp_call`,
`mcp_list_tools`, `local_shell_call`, `custom_tool_call`, `additional_tools`.

## Tool Definitions

### function (note: flat, NOT nested like Chat Completions)
```json
{"type": "function", "name": "get_weather",
 "description": "Get weather", "parameters": {...}, "strict": true,
 "defer_loading": false}
```

`defer_loading: true` (gpt-5.4+) registers a function without loading its
schema into context until `tool_search` resolves it. Use with large tool sets.

### web_search / web_search_preview
```json
{"type": "web_search_preview",
 "user_location": {"type": "approximate", "city": "SF", "region": "CA", "country": "US"},
 "search_context_size": "medium"}
```

`return_token_budget` (added 2026-05-11) allows longer web search runs.
Web search returns image results alongside text since 2026-06-09.

### file_search
```json
{"type": "file_search", "vector_store_ids": ["vs_..."],
 "max_num_results": 10, "ranking_options": {"ranker": "auto", "score_threshold": 0.0}}
```

### code_interpreter
```json
{"type": "code_interpreter", "container": {"type": "auto", "file_ids": ["file-1"]}}
```

### computer (GA 2026-03-05)
```json
{"type": "computer", "display_width": 1280, "display_height": 800, "environment": "browser"}
```

GA rename from `computer_use_preview`. openai-python 2.26 moved `ComputerTool`
class to GA target; preview moved to `ComputerUsePreview`. Code pinning to the
old class name breaks.

### shell (added 2026-02-10)
```json
{"type": "shell",
 "environment": {"type": "container_auto",
                 "skills": [{"type": "skill_reference", "skill_id": "skill_..."}],
                 "network_policy": {"type": "allowlist", "allowed_domains": ["github.com"]},
                 "file_ids": ["file-1"]}}
```

Debian 12 container with Python 3.11, Node 22, Java 17, Go 1.23, Ruby 3.1.
`skills[]` attaches via three kinds: `skill_reference` (stored skill), curated,
or `inline` (SKILL.md = YAML front-matter name/description + instruction body).
Skills are NOT a top-level tool type — attach inside `shell.environment.skills`.

### namespace
```json
{"type": "namespace", "name": "crm", "description": "...",
 "tools": [{"type": "function", "name": "lookup", "parameters": {...}}]}
```

Groups function and custom tools; calls carry the group in `namespace` next to `name`.

### apply_patch
```json
{"type": "apply_patch"}
```

The model edits files with unified-diff operations (`apply_patch_call` items); the client
answers with `apply_patch_call_output`.

### tool_search (added 2026-03-05, gpt-5.4+)
```json
{"type": "tool_search", "execution": "server",
 "description": "Search for matching tools",
 "parameters": {"type": "object", "properties": {...}}}
```

`execution: "server"` or `"client"`. Combine with `defer_loading: true` on
large function sets to keep context small.

### programmatic_tool_calling (GPT-5.6, added 2026-07-09)
```json
{"type": "programmatic_tool_calling"}
```

The model writes JavaScript (a `program` output item) that invokes registered
tools instead of emitting one `function_call` item per invocation. Function,
namespace-member, `apply_patch`, shell and MCP tools opt in per tool with
`allowed_callers: ["direct", "programmatic"]`; a proxy must pass the field
through, and `tool_choice: {type: "programmatic_tool_calling"}` forces it. Item
shapes: Output Item Types §`program`. A function tool or call may also carry
`async: true` (tool response returned on the next response creation instead of
immediately). Multi-agent orchestration (beta) has no schema in the SDK.

### mcp (remote or OpenAI-hosted connector)
```json
{"type": "mcp",
 "server_label": "my-server",
 "server_description": "GitHub issues",
 "server_url": "https://mcp.example.com",
 "connector_id": "connector_gmail",
 "authorization": "Bearer OAUTH_TOKEN",
 "headers": {"X-Custom": "value"},
 "allowed_tools": ["tool1"],
 "require_approval": "never",
 "defer_loading": false}
```

**Fields:**
- `server_url` for remote/custom MCP; `connector_id` for OpenAI-hosted connector
  (8 first-party: Dropbox, Gmail, Google Calendar, Google Drive, MS Teams,
  Outlook Calendar, Outlook Email, SharePoint).
- `authorization`: OAuth bearer token. **NOT stored server-side** — resend on
  every request.
- `headers`: also **NOT stored** — resend every request.
- `require_approval`: `"always"` | `"never"` | `{always: {tool_names: [...]}}`
  | `{never: {tool_names: [...]}}`. **BUG**: empty `{never: {tool_names: []}}`
  silently disables ALL approvals — use string `"always"` when the exempt list
  is empty (community 1368778, llama-stack #3443).
- Azure OpenAI makes the outbound MCP call directly from the Azure service over
  the public internet (not from the customer tenant).

## Conversation State

Three options now (as of 2026):

**Server-side via `previous_response_id`** (original): Set `store: true`, pass
`previous_response_id`. Server concatenates `prev.input + prev.output +
new_input`. Instructions NOT carried over — re-send each turn, billed every
time. 30-day TTL.

**Server-side via `conversation`** (Conversations API): Pass `conversation:
"conv_..."`. Items survive across sessions/devices. **No 30-day TTL.** See
Conversations API section below.

**Client-side**: Accumulate `response.output` items, append to next `input`.
Works with `store: false`. Required for ZDR tenants. Must include
`reasoning.encrypted_content` items in the replayed input or GPT-5 quality
drops ~3% on SWE-bench.

**Compaction** (added 2026-02-10): opt-in server-side summarization that emits
a single opaque `compaction` output item when context exceeds
`context_management.compact_threshold`, or on demand when the last input item is
`{type: "compaction_trigger"}`. Works with `store: false` — ZDR-friendly.
Drop items preceding the most recent compaction item when chaining stateless.

**Prefix stability (GPT-6.2+)**: the Responses API drops stored reasoning items after
mid-conversation edits to earlier `developer` messages or tool calls, some model
changes (downgrades included) and changes of end user or organization; answers
degrade and the model repeats work. Keep the prefix byte-stable when changing settings.
Top-level `instructions` is appended after `input` on these models, billed uncached on
every request: move reusable instructions into the first `developer` message of `input`.
With ZDR, `store` is treated as `false`: pass prior output items back in order,
encrypted reasoning included.

Why compaction beats client-side rolling truncation (OpenAI ARC-AGI-3
publication, 2026-07-29): truncation loses the oldest observations/actions
outright, and keeps the model operating near a full context window — which
OpenAI states "can slightly impair performance" — while compaction preserves
learned state in the summary and cuts output tokens because the model stops
re-deriving context each turn. Measured effect (with retained reasoning):
~3× ARC-AGI-3 score at 6× fewer output tokens vs a truncating harness.

## Conversations API

Added 2026. Parallel to `previous_response_id` — both billing-equivalent.

```
POST   /v1/conversations                 -> returns {"id": "conv_..."}
GET    /v1/conversations/{id}
DELETE /v1/conversations/{id}
GET    /v1/conversations/{id}/items
```

To use: pass `conversation: "conv_..."` on `POST /v1/responses` (instead of or
alongside `previous_response_id`). Internally both expand to full history.
Difference: Conversations have no 30-day TTL; `store: true` responses default
to 30-day TTL.

**Assistants API migration mapping** (Assistants API shut down 2026-08-26):
- Assistants → instructions/system messages kept in application code. Do NOT
  target Prompt objects (`prompt: {id: "pmpt_..."}`): reusable prompts are
  deprecated and `v1/prompts` shut down 2026-11-30 — the official Assistants
  migration samples still pass `prompt.id`, so strip it when porting them.
- Threads → Conversations
- Runs → Responses

OpenAI explicitly states it will **not** provide an automated thread migration
tool — only a Python sample.

## Prompt Caching

Responses API benefits more than Chat Completions from caching because raw
chain-of-thought persists between turns via `previous_response_id` /
`conversation`. Chat Completions discards reasoning tokens entirely on the
next turn, so caching can't help.

Fields:
- `prompt_cache_key: string` — routing stickiness. Combines with prefix hash.
- **Pre-GPT-5.6 models:** `prompt_cache_retention: "in_memory" | "24h"` —
  default `"24h"` for non-ZDR orgs since 2026-05-29 (previously `"in_memory"`);
  gpt-5.5 accepts `"24h"` only. Pricing-neutral but 24h is ZDR-ineligible.
- **GPT-5.6 and later:** `prompt_cache_options.ttl: "30m"` (default, 1.25×
  input write rate) or `"12h"` (Responses only, 2.5×). `prompt_cache_retention`
  does not control these models. `mode: "explicit"` drops the implicit
  breakpoint; place `prompt_cache_breakpoint: {mode: "explicit", ttl?}` on
  content blocks (up to 4 written per request; lookup considers the first 2 and latest 50 explicit breakpoints).

Reporting:
- `usage.input_tokens_details.cached_tokens` — hit count.
- `usage.input_tokens_details.cache_write_tokens` — tokens written to cache.

Practical numbers (OpenAI-reported):
- 40-80% better hit rate vs Chat Completions
- 60% → 87% customer uplift after adding `prompt_cache_key`
- Flex processing through Responses: +8.5% hit rate vs Batch
- ~15 req/min per (prefix + `prompt_cache_key`) shard before cache-cold overflow

No `cache_salt` field exists. `store: true + previous_response_id` does NOT
guarantee prefix-hit — caching is best-effort, routing is key-driven.

**Stability tips:**
- Never mutate `tools` array mid-session — use `allowed_tools` to narrow.
- Compaction and summarization invalidate cache prefix.

## Transport Modes

### HTTP with SSE (default)
All endpoints above. Stream via `"stream": true` on `POST /v1/responses`.
Resumable after dropped connection:
```
GET /v1/responses/{id}?stream=true&starting_after=<sequence_number>
```

### WebSocket (added 2026-02-23)
`wss://api.openai.com/v1/responses`. Same event model as SSE. Limits:
- 60-minute connection cap
- Sequential only (one in-flight request per socket)
- `stream` and `background` flags ignored (WS is always streaming)
- Optional warm-up: `{"generate": false}` frame
- Send `response.create` frames; receive named events
- Connection-local `previous_response_id` state — proxies without sticky
  routing break multi-turn tool calls on reconnect (CLIProxyAPI #2596).

## Breaking Changes 2026

- **2026-03-05**: `computer_use_preview` → `computer` (GA). openai-python 2.26
  moved `ComputerTool` class to target the GA tool; former preview moved to
  `ComputerUsePreview`.
- **2026-03-25**: `ResponseInputMessageItem.type` is now REQUIRED. Implicit-type
  messages fail.
- **2026-03-25**: `InputAudio` removed from `ResponseInputContent`.
- **Ongoing, gpt-5.3-codex+**: `phase` field required on assistant messages.
  Dropping it silently degrades preamble quality.
- **2026-08-26**: Assistants API shut down. Migrate to Conversations +
  Responses, prompt content in application code.
- **2026-11-30**: `v1/prompts` and the reusable prompt objects that the
  `prompt` request field (`{id, version, variables}`) points at shut down. Move
  the prompt text into `instructions`/`input` built by application code.
- **2026-11-17 (GPT-6.2)**: top-level `instructions` moves after `input`; `temperature`,
  `top_p`, `top_logprobs` and `service_tier: flex` are unsupported (omit them); tool
  calling requires Responses. Map `reasoning.effort` `none`/`minimal` to `low`.

## OpenResponses Specification

Open standard at https://www.openresponses.org/ (latest spec release
**2026-04-24**; releases are date-versioned — v2.3.0 was the 2026-04-17-era
label). The 2026-04-24 release pulled **WebSocket transport, the `phase`
field, and optional `logprobs`** into the open spec (previously
OpenAI-proprietary). Apache-2.0. Backers: NVIDIA, Vercel, OpenRouter,
HuggingFace, LM Studio, Databricks, Red Hat, Ollama, OpenAI, vLLM, Llama
Stack, **AWS** (joined 2026-04-13).

Governance: TSC = Core Maintainers + Lead. Majority vote (50% quorum), 2/3 for
charter amendments, 75% to remove Lead. No single vendor may control a majority.

**Deliberately minimal scope.** The OpenResponses OpenAPI has NO MCP,
computer-use, compact, conversations, image-generation, code-interpreter, or
audio schemas. Everything beyond text/reasoning/function-calls is
OpenAI-proprietary behind provider-prefixed types.

Key additions over OpenAI's API:
- Raw reasoning traces via `response.reasoning.{delta,done}` (events), with
  raw `content`, `encrypted_content`, and `summary` all formalized as distinct
  fields. Summaries stream as `response.reasoning_summary_text.{delta,done}`,
  the same names OpenAI uses; OpenAI's raw-trace events are
  `response.reasoning_text.{delta,done}` instead.
- Provider-specific item types with prefixed `type` values (e.g.,
  `openai:web_search_call`, `acme:trace_event`). Custom items require `id`,
  `type`, `status`. Custom events require `type`, `sequence_number`.
- Tool split: externally-hosted (developer-executed) vs internally-hosted
  (provider-executed).
- `OpenResponses-Version: latest` request header.
- Stateless by default.
- Compliance runner (6 categories: Basic Text, Streaming, System Prompt, Tool
  Calling, Image Input, Multi-turn) at https://www.openresponses.org/compliance.
  Interactive, not a leaderboard — no published per-backend pass-rates.

Named collision risk during translation: OpenResponses `response.reasoning.delta`
vs OpenAI `response.reasoning_text.delta` carry the same raw trace under different names. Proxies translating OpenResponses must pass
provider-prefixed item/event types through untouched.
