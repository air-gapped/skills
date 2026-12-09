# Responses API Backend Implementations

All backends listed here serve `/v1/responses`. Most use the same internal
pattern internally: convert Responses API input to Chat Completions, run
inference, convert output back. vLLM and Llama Stack have the deepest
native handling.

**Last refreshed**: 2026-12-07 (provenance: `references/sources.md`).

## Contents
- [Support Matrix](#support-matrix) — feature × backend table
- [vLLM](#vllm-most-mature) · [llama.cpp](#llamacpp-codex-focused) · [mistral.rs](#mistralrs-openresponses-spec-aligned) · [Ollama](#ollama-minimal-stateless) · [LiteLLM](#litellm-translation-layer-100-providers)
- [SGLang](#sglang-moving-again-since-june-2026) · [Llama Stack](#llama-stack-new-reference-tier-impl) · [TensorRT-LLM](#tensorrt-llm-nvidia) · [Bifrost](#bifrost-expanded) · [Lemonade](#lemonade-amd-new)
- [Not (yet) in the matrix](#not-yet-in-the-matrix) — TGI, Triton, MLX-LM, LM Studio, responses.js

## Support Matrix

Version row read from each project's release feed 2026-12-07. **llama.cpp publishes semver
releases** (`v1.1.1`) alongside the daily `b####` builds; a pin to a `b` tag is still valid, it is just
not what the feed calls latest. **Lemonade is calendar-versioned** (`v2026.50.10`). **Bifrost's** HTTP
line is `transports/vX`; enterprise tags are `ent-vX-base`. **TensorRT-LLM** tags a stable
release (v1.3.0, 2026-11-20) next to `v1.4.0rcN` pre-releases. The per-backend sections
below carry the version each was last read against.

| Feature | vLLM | llama.cpp | mistral.rs | Ollama | LiteLLM | SGLang | Llama Stack | TensorRT-LLM | Bifrost | Lemonade |
|---------|------|-----------|------------|--------|---------|--------|-------------|--------------|---------|----------|
| Latest version (2026-12-09) | v0.35.0 | v1.1.1 | v0.9.5 | v0.40.21 | v1.113.0 | v1.0.0 | v2.0.0 | v1.3.0 | transports/v2.9.0 | v2026.50.10 |
| Streaming | Full | Full | Full | Partial | Full | Partial/buggy | Full | Yes | Full | Yes |
| Tool calls (non-stream) | Yes | Yes | Yes | Yes | Yes | `function` yes; `custom` ≥ v0.5.20; built-in needs a tool server | Yes | Yes | Yes | Yes |
| Tool calls (stream) | Yes (parallel fixed ≥ v0.25; #36435 XML leak with reasoning + tool parser) | Yes + `--tools` | Yes | ? | Yes | `function_call_arguments` and custom-tool events emitted | Yes | Yes | Yes | Yes |
| Reasoning | Yes | Yes | Yes | Yes (via bridge) | Yes | ? | Yes | Yes | Yes | ? |
| `previous_response_id` | Yes (needs `VLLM_ENABLE_RESPONSES_API_STORE=1`) | No (errors) | Yes (in-memory) | No (PR #15404 open) | Yes (spend logs; 400 on chat/Messages routes) | Yes with `--enable-response-store` (400 otherwise) | Yes (+ compact) | Yes | Yes | Partial (llama.cpp recipes and router collections return 400) |
| `background` | Yes | No | Yes (stream-broken) | No | No (bridged chat models rejected up front) | Yes with `--enable-response-store` and `store=true` | Yes | No (flag ignored, runs foreground) | Yes | No |
| `store`/retrieve | Opt-in: `VLLM_ENABLE_RESPONSES_API_STORE=1` env | No | Yes (in-memory, stream-broken) | No | Yes (stream cache) | Opt-in: `--enable-response-store` (not in PD mode) | Yes | Yes (GET + DELETE; off if `TRTLLM_RESPONSES_API_DISABLE_STORE` is set) | Yes | No |
| Compaction (`/compact`) | No | No | No | **Yes** (stateless, Codex format) | Passthrough (+ bridge answers `compaction_trigger`) | No | **Yes** | No | Passthrough (OpenAI, Azure, xAI, Vertex-OpenAI) | No |
| Built-in tools | MCP, web_search, code_interpreter, shell, client-executed tool_search (≥ v0.35.0) | via `--tools all` | No | web_search (local server, not the cloud API), tool_search | web_search (param), file_search | web_search needs `EXA_API_KEY` or an MCP tool server; else rejected | Extensive | web_search (server-run) | Multi | No |
| `[DONE]` marker | Omitted | Omitted | Sent | ? | Passthrough | ? | Sent | ? | Sent | ? |
| `sequence_number` | Proper (fixed by v0.25.1) | Omitted | Proper | ? | Monkey-patched | Assigned at emit time | Proper | ? | Proper | ? |
| WebSocket transport | No | No | No | No | Yes (#22559, #22771) | No | No | No | Yes (#1748) | No |

## vLLM (most mature)

**Source**: `vllm/entrypoints/openai/responses/serving.py` (~1700 lines)
**Last read (2026-12-09)**: v0.35.0 (2026-12-08) — the store gating env var, plain-dict store, GET + POST `/cancel`
router and absent `[DONE]` are unchanged there; claims marked v0.25.1 predate it

- Full SSE streaming with proper event lifecycle
- **Streaming tool calls landed for non-Harmony models** (Qwen3/3.5, Gemma 4,
  etc.) via PR #29947 (2026-03-12). Previously tool XML leaked into
  `output_text.delta`; the existing `tool_parser_cls` now emits proper
  `response.output_item.added` + `function_call_arguments.delta`.
- MCP tools via `openai_harmony` library for multi-turn loops
- `previous_response_id` + `previous_input_messages` (vLLM extension)
- Background tasks with async processing
- Generic structured outputs for Responses (PR #33709)
- Sampling params: `presence_penalty`, `frequency_penalty` (PR #38613),
  `repetition_penalty`, `seed`, `stop`, `top_k`, `cache_salt`, `priority`,
  `kv_transfer_params` (PR #37424, PD disaggregation)
- Return token IDs (PRs #33212, #33378)
- Alias serialization (PR #38519)
- `truncation` defaults to `"disabled"` (OpenAI defaults to `"auto"`)
- No `[DONE]` marker (live-confirmed still omitted on v0.25.1, 2026-07-19);
  `sequence_number` is now proper monotonic — the `-1` placeholder (#23218)
  is fixed (live-verified v0.25.1)
- **`store: true` is silently ignored unless the server is launched with
  `VLLM_ENABLE_RESPONSES_API_STORE=1`** (env var, no CLI flag) — without it,
  GET retrieval and `previous_response_id` chaining 404 with no warning in
  the server log. The store is in-memory, volatile on restart, and never
  evicts (memory-leak FIXME in `responses/serving.py`). `background=true +
  store=true` errors explicitly, naming the env var. Live-verified v0.25.1,
  2026-07-19.
- `POST /v1/responses/{id}/cancel` endpoint exists (openapi-confirmed v0.25.1)
- **Serves the Anthropic Messages API natively**: `/v1/messages` +
  `/v1/messages/count_tokens` (openapi-confirmed v0.25.1). Anthropic-format
  clients work directly against vLLM — live-verified 2026-07-19 with
  opencode's anthropic provider, multi-step tool calling included.
- **Fixed**: Instructions leak via `previous_response_id` (PR #37727,
  2026-04-13). Prior-response system messages now stripped when chaining.
- **v0.35.0**: client-executed `tool_search` (`execution: "client"`) works: the call returns as a `tool_search_call` item (no argument delta event) and `tool_search_call`/`tool_search_output` input items replay instead of 400 (#69211); `additional_tools` input items are accepted on the Rust frontend (#69019); validation stops on the first invalid item (#68907).
- **v0.32.0–v0.34.0**: reasoning streams as `content_part` events with `part.type="reasoning_text"` (#59652);
  `chat_template` in Responses `chat_template_kwargs` is rejected; Responses `min_p`, `stop_token_ids` and
  `thinking_token_budget` (#63896) accepted; incomplete assistant/reasoning history from Codex is accepted (#35508);
  `status` reflects what happened (#59324); the Rust frontend serves a stateless `/v1/responses` (#63902).

**Responses API refactor (June 2026):** PR #46030 (2026-06-23) moved parser
state into conversation context; PR #47185 (2026-06-30) refactored Harmony
handling onto `HarmonyParser`. Closed the parallel-tool-call crash **#39584**
(2026-06-19) — upgrade to ≥ v0.25 rather than working around it.

**Known bugs (state per item):**
- **#36435**: Non-Harmony models emit tool XML as `output_text.delta` instead
  of `response.function_call_arguments.delta`. **Stock parsers are affected** —
  the upstream repro runs `--tool-call-parser qwen3_coder`, and maintainers
  place the cause in a parser-agnostic `if reasoning_parser: ... elif
  tool_parser:` branch in `_process_simple_streaming_events`, so it fires for
  any model configured with both a reasoning parser and a tool parser. Still
  open as of 2026-09-15, reopened after an earlier close; do not delete this
  warning on a state=CLOSED sighting without a confirmed fix.
- **#38132**: `truncation: "auto"` returns 400 instead of truncating — closed
  `NOT_PLANNED` without a fix, but **no longer reproduces on v0.25.1** (live test 2026-07-19
  returned HTTP 200 with `truncation: "auto"` echoed).
- **#39624**: `DELETE /v1/responses/{id}` not implemented — closed
  `NOT_PLANNED`; the router at v0.32.0 still has only GET and POST `/cancel`.
- **#39221**: Tool-calling divergence between Chat Completions and Responses
  when parser flags unset — closed `NOT_PLANNED` 2026-08-06, no fix.

## llama.cpp (Codex-focused)

**Source**: `tools/server/server-chat.cpp` (`convert_responses_to_chatcmpl`, 834 lines) +
`tools/server/server-tools.cpp` (3343 lines)
**Last read (2026-12-07)**: v1.1.1 (2026-12-04)

- Thin wrapper: converts request to Chat Completions, runs inference, converts back
- Explicitly built for Codex CLI compatibility
- Proper `event: <type>\ndata: <json>\n\n` SSE format
- Tool calls supported (streaming and non-streaming)
- Reasoning via `<|channel|>analysis` mapping to reasoning_content
- **Built-in tools scaffolding via `--tools all`** (PR #20898, 2026-03-27).
  Adds `GET /tools`. Write-enabled tools require UI permission dialog. Narrows
  the gap vs vLLM.
- Refusal content in Responses API (PR #20285)
- Merging contiguous Responses input items into single assistant message (PR #19773)
- `developer` role mapped to `system` (PR #20215)
- Gemma 4 parser (PRs #21418, #21704, #21760)
- Qwen3-coder + Nemotron Nano 3 parsers (PR #19765)
- `cached_tokens` in oaicompat responses (PR #19361)
- **Quirk**: All `output_item.done` events emitted at end of stream, not inline
- No session support (`previous_response_id` raises "llama.cpp does not support 'previous_response_id'")
- v0.9.0: `extra_params` (seed, min_p, ...) merged into the converted request; v1.0.0: Responses `text.format` JSON schemas convert to `response_format` (#26145)
- v1.1.1: shell-tool background tasks need the `X-Conversation-Id` header (`/tools/tasks` routes)
- No background mode
- `strict` defaults to `true` for tools
- Mirroring `/v1/responses` to `/responses` (PR #19873)
- **Open bug**: #19173 — cannot cancel stream to stop generation in Responses API

## mistral.rs (OpenResponses spec-aligned)

**Source**: `mistralrs-server-core/src/responses.rs` (~1818 lines)
**Last read (2026-12-07)**: v0.9.5 (2026-10-19) is still the newest release; no Responses change in releases since v0.9.0

- Implements OpenResponses specification (openresponses.org)
- Full session support via in-memory response cache
- GET/DELETE endpoints for stored responses
- POST cancel endpoint for background tasks
- 14 streaming event types with proper sequence numbers
- `reasoning` config: effort (none/low/medium/high/xhigh) + summary (concise/detailed/auto)
- Handles multimodal input (input_image, input_audio, input_file)
- Sends `[DONE]` at end of stream
- **Quirk**: `parallel_tool_calls=false` returns error (only `true` supported)
- In-memory cache only (volatile on restart)
- SSE hang on error event fixed (#1875), stream termination on channel close (#1943)

**Bug status (as of 2026-12-07):**
- **#1944** (inconsistent `output_item.id` across lifecycle events): closed
  2026-07-07, fixed around v0.9.0.
- **#1945 (OPEN)**: `background=true + stream=true` fails with "Unexpected response type".
- **#1946 (OPEN)**: Streaming OpenResponses with `store=true` are not persisted for retrieval.
- **#1918, #1919**: Security concerns around web_search / SSRF in built-in tool
  URL parsing.
- **#1947**: WebSocketTransport MCP drops in-flight responses under concurrency.

## Ollama (minimal, stateless)

**Last read (2026-12-07)**: v0.40.21 (2026-12-04)

- `/v1/responses` since v0.13.3
- **Stateless only** as of v0.40.21 — no `previous_response_id`, `conversation` or stored responses
- **`POST /v1/responses/compact` implemented by Ollama itself** (Codex compaction, PR #18224, first in v0.34.0): a model
  summarizes the transcript into a stateless `compaction` item whose `encrypted_content` is plain JSON, not encrypted;
  a trailing `compaction_trigger` input item on `POST /v1/responses` does the same. Foreign compaction items in
  history are accepted (#19003)
- v0.40.14: prior assistant refusals and readable input content preserved; v0.40.16: `truncation` honoured, no silent truncation by default
- Built-in `web_search` and `tool_search` work on the local server; the cloud API lacks stateful Responses, built-in web search and custom-tool replay
- **PR #15404 (still OPEN as of 2026-12-07)**: implements `previous_response_id`
  with in-memory store (30-min TTL, 1024 entries, LRU, 13 tests). Flip the
  matrix cell when merged.
- **PR #15406 (MERGED 2026-04-07)**: fixes fn call output arrays — unmarshal
  errors when clients send array-form output (text/image content blocks).
- zstd body decompression + codex env vars (PRs #14122, #14827) for Codex compat
- Improved error message for unknown input item types (PR #15424)
- Details otherwise sparse in documentation

## LiteLLM (translation layer, ~100+ providers)

**Source**: `litellm/responses/` (multiple files)
**Last read (2026-12-09)**: v1.113.0 (2026-12-08)

- Two modes: (1) passthrough for OpenAI/Azure, (2) Chat Completions translation
  for all other providers
- **Live-verified 2026-07-19** (`litellm/litellm:main-stable` = v1.92.0,
  against vLLM v0.25.1): the `hosted_vllm/` provider **forwards `/v1/responses`
  natively upstream** when the backend serves it (no chat-completions
  down-translation); the Anthropic `/v1/messages` adapter bridges via chat
  completions. Full lifecycle event set with correct ordering and sequence
  numbers on the Responses stream, and LiteLLM **adds the `data: [DONE]`
  terminator vLLM omits**. Quirk: emits **data-only SSE** (no `event:` field
  lines) — fine for parsers reading JSON `type`, breaks parsers keyed on the
  SSE `event:` field.
- **Exposes `POST /v1/responses/compact` as passthrough** (routes
  `/v1/responses/compact`, `/responses/compact`,
  `/openai/v1/responses/compact`; `acompact_responses` route type) since PR
  #18697 (merged 2026-01-06). The route forwards to the upstream provider and raises
  `COMPACT responses is not supported for <provider>` otherwise, so it only works against
  providers that implement compaction.
- **Chat-bridge compaction emulation**: on providers without a Responses endpoint, a trailing
  `compaction_trigger` input item is answered with a summary-only `compaction` item (#53266, 2026-11-21), and
  `compaction` items in later input are replayed to the model as summaries; Anthropic compaction blocks round-trip as
  `compaction` items (#46754). These items are summaries LiteLLM wrote, not encrypted OpenAI items.
- **State and error changes**: `previous_response_id` on chat-completions and Messages requests returns 400 (v1.112.0,
  #53038); an unknown or redacted-session `previous_response_id` on a chat-bridged follow-up returns 400 instead of a billed
  200 without history; `background: true` on bridged chat models is rejected up front; streamed spend rows are saved
  under the encrypted `resp_` id the client received (v1.110.0).
- Bridges ~100+ providers to Responses API format
- Session support via spend-log history reconstruction
- Converts streaming Chat Completions chunks to proper Responses API events
- Splits large argument deltas into 10-char chunks (mimics token-by-token streaming)
- `web_search` tools converted to `web_search_options` parameter
- Sophisticated `tool_choice` normalization (handles Cursor IDE format)
- Bedrock `completion_tokens_details` in Responses (PR #23243)
- Refusal → incomplete status mapping (PRs #25498, #24912)
- GPT-5 temperature validation (PR #24371)

**Feb-Apr 2026 additions:**
- **WebSocket transport** (PRs #22559, #22771, #25437, #25513)
- **`use_responses_api_bridge`** flag for openai/ models with custom api_base
  (PR #24783)
- **`route_all_chat_openai_to_responses`** global flag (PR #24918)
- **Stream cache replay** (PR #24580, 2026-04-07) — streamed Responses persist
  on completion and replay as synthetic SSE, preserving reasoning summaries
- **`reasoning_items` round-trip** (PR #24690) — exposes `message.reasoning_items`
  and accepts them on assistant messages next turn
- **`content_part.added`** for non-OpenAI models (PR #24445, 2026-03-31) —
  materially improves event sequence on Anthropic/Gemini
- **Responses API cache-key allow-list** (PR #25673)
- **Prompt management for Responses** (PR #23999)
- **Anthropic Responses transformation v1** (PR #22087)
- **Codex multi-turn tool-call merge fix** (PR #25618, 2026-04-13) — handles
  Codex CLI's non-standard tool definition format (`id` + `inputSchema.jsonSchema`)
- **Triton embedding cost estimation** (PR #25345)

**Bug status (2026-12-07):**
- **#20975** (stale-closed `NOT_PLANNED`, no fix — treat as broken): Setup events
  stripped on Azure passthrough. PR #24445 only fixed the non-OpenAI bridge path.
- **#22102**: gpt-5.3-codex skipping `response.output_item.added` (OpenAI-upstream
  quirk, not LiteLLM-specific, but clients see it via LiteLLM). Stale-closed
  2026-06-27 without a confirmed fix — stay resilient.

## SGLang (moving again since June 2026)

**Last read (2026-12-07)**: v1.0.0 (2026-12-04)

- Has `/v1/responses` endpoint
- **PR #25881 "Fix Responses API request handling" merged 2026-06-12**:
  binds requests to `ResponsesRequest` (FastAPI validation), normalizes
  `input_text`/`input_image` content parts, replays `previous_response_id`
  assistant output as assistant text (skips reasoning/tool/refusal items),
  fixes usage accounting, propagates stop/tool constraints.
- The long-open competing function-tool PRs **#16806 and #20771 were closed
  unmerged the same day** (2026-06-12), superseded by #25881.
- **Custom tools (`type: "custom"`) need SGLang ≥ v0.5.20.** Through v0.5.19
  every non-`function` tool was dropped during conversion: no call is produced
  and `tool_choice="required"` returns HTTP 400. Fixed by #38690, first
  released in v0.5.20.
- **Response storage is opt-in** (v0.5.20, #39122): without `--enable-response-store`, `previous_response_id`,
  `background` and retrieval return 400 "Response store is disabled". With it: in-memory dict (volatile),
  `GET /v1/responses/{id}` and `POST /v1/responses/{id}/cancel` exist, `background` needs `store=true`, and a
  chained turn restores tool calls and reasoning (not only text). The flag is rejected with PD disaggregation.
- #38690 also added: `reasoning.encrypted_content` population, `phase`, developer-tier labelling, unknown `model` → 404,
  named `tool_choice` forcing, `response.incomplete`/`response.failed` terminal events, and "previous instructions are
  not carried over" with `previous_response_id`.
- Built-in `web_search` needs `EXA_API_KEY` or a browser MCP tool server and `code_interpreter` a tool server;
  otherwise the request is rejected. Shell tools are rejected for models without tool translation.
- v1.0.0 adds an experimental Rust frontend (`sglang-server`) serving a stateless `/v1/responses`; the response store
  is not served there.
- Fixed `default_max_tokens` compute when MTP opened (PR #18932)
- Streaming session race fix (PR #21875)

## Llama Stack (new reference-tier impl)

**Last read (2026-12-07)**: v2.0.0 (2026-11-26); the compact route, Responses WebSocket and compact request schema are present.
v2.0.0 retires the `tool_runtime`/`tool_groups` APIs: web and file
search run inside the Responses API and MCP tools are served by it directly. Responses robustness fixes: 400 for oversized
prompts and incomplete `text.format`, `content_filter` → refusal.
**Rebranded "OGX"** (blog 2026-04-28; code moved to `src/ogx*`, repo name
unchanged). Source-examined 2026-07-19 (commit f05b98f): `/v1/responses` now
also served over **WebSocket** (ogx_api/responses/fastapi_routes.py:378-460),
and a full Anthropic Messages surface exists alongside (see the messages-api
skill).

Not in the matrix before 2026-04-17. Now arguably the most spec-complete
Responses implementation after vLLM.

- **`/v1/responses` renamed from `/v1/agents`** (PR #5195, breaking).
- Reasoning output (PR #5206)
- **`POST /v1/responses/compact`** with `context_management` param (PR #5327) —
  Codex-aware server-side compaction, zstd body decompression. The only
  non-OpenAI backend that *implements* compact (LiteLLM merely passes the
  route through — see LiteLLM section).
- Cancel endpoint for background responses (PR #5268)
- Compacted responses stored for `previous_response_id` chaining (PR #5507)
- Full OpenResponses conformance claim (PR #4999)
- Provider compatibility matrix across providers (PR #5113)
- Integration tests against Azure AI Foundry (#5107), WatsonX (#5120),
  Bedrock (#5254)

## TensorRT-LLM (NVIDIA)

**Last read (2026-12-07)**: v1.3.0 (2026-11-20); its notes say the Responses API was extended and still has gaps
(some input formats, streaming events, conversation continuation, Qwen3 and GPT-OSS tool calls).

Has `/v1/responses` with GET and DELETE `/v1/responses/{response_id}` (PR #9937, 2026-01-13); the store is on unless
`TRTLLM_RESPONSES_API_DISABLE_STORE` is set or postprocess workers are enabled. `background` is not supported: the
request logs a warning and runs in the foreground. Server-run `web_search` is available. v1.3.0 also serves `/v1/messages`.
PR #9946 merged 2025-12-15 added docs + examples. Harmony parser fixes (#12045, #12467).

**PRs:**
- **#10104** (background): closed unmerged 2026-08-28
- **#10107** (list input items): closed unmerged
- **#10030** (benchmark_serving integration): closed unmerged 2026-12-08

## Bifrost (expanded)

**Last read (2026-12-07)**: the repo tags per component — the HTTP-transport line is
`transports/vX`: **transports/v2.9.0** (2026-12-08); enterprise tags are a
separate line (`ent-vX-base`)

- Native Responses API support with WebSocket transport (PR #1748)
- **`POST /v1/responses/compact` route**: passthrough to providers that implement it
  (OpenAI, Azure, xAI, Vertex's OpenAI publisher — GPT-6 and later); Anthropic, Gemini, Bedrock and Fireworks return
  "unsupported operation"
- v2.6.0: custom (freeform) tools such as Codex `apply_patch` are sent as function tools to models without native
  custom-tool support and come back as custom tool calls; Codex WebSocket via ChatGPT sign-in; v2.7.0: Gemini and Vertex
  serve Responses through Google's Interactions API when `previous_response_id`, `background` or an agent is set;
  typed `prompt_cache_options.prewarm`/`comparison_response_id`, `background_options` and `access_programs`; per-key
  `service_tier`
- Anthropic Responses streaming via `NewSSEScanner` (PR #1904)
- **Native Fireworks Responses** (PR #2518) — previously chat-completions
  fallback. Preserves `previous_response_id`, `max_tool_calls`, `store`.
- Stream error capture (PR #2681)
- Gemini content-block tool outputs in Responses path (PR #2692)
- **ChatGPT OAuth passthrough** (PR #2775) — routes Codex OAuth tokens to
  `chatgpt.com/backend-api/codex/responses`
- OpenAI array-form tool_result flattening (PR #2781)
- `sanitizeResponsesToolsForChatFallback` helper for backends that can't
  handle non-function tools

## Lemonade (AMD, new)

**Last read (2026-12-07)**: v2026.50.7 (2026-12-06), calendar-versioned (`v2026.WW.N`)

- PR #945 (2026-01-29) enables `/responses` endpoint for llamacpp recipes
- PR #1505 (2026-04-06) implements Lemonade provider for Codex
- Previously returned 422 on Responses calls (PR #402)
- v2026.49.0: `POST /v1/responses` on a router collection returns 400 when given `previous_response_id`, `conversation` or
  `item_reference`; llama.cpp recipes reject `previous_response_id` too
- New entrant — limited documentation

## Not (yet) in the matrix

No `/v1/responses` endpoint observed:
- **TGI** (huggingface/text-generation-inference, v3.3.7, 2025-12-19) — no Responses code
- **Triton** inference server — no `/v1/responses` code
- **MLX-LM** (Apple) — no Responses code

**LM Studio serves `POST /v1/responses`** (since 0.3.29, 2025-10-06; documented): `previous_response_id`, SSE streaming,
`reasoning.effort`, custom tool calling and opt-in Remote MCP. It is outside the matrix: no public source to read.

**HuggingFace responses.js** exists but stagnant (maintenance commits only: Node and body-size fixes through 2026-12-03).

**HuggingFace Transformers serve**: `src/transformers/cli/serving/response.py` is maintained (last change: server and engine refactor 2026-11-27); PR #41353 (2025-10-06) added non-streaming
mode to `/v1/responses` + stream event parity.

**Ramalama** (v0.26.0, 2026-11-04): no Responses-specific work; delegates to
llama.cpp backend.

Fireworks AI, Together AI, Groq, Cerebras APIs, OpenRouter proxy, and
HuggingFace Inference Endpoints / Inference Providers: likely offer Responses
behind closed-source gateways. Bifrost's native Fireworks integration suggests
Fireworks exposes it. No OSS probing surface to verify.
