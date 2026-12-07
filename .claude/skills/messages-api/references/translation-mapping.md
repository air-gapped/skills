# Messages ↔ Chat Completions Translation & Cross-Backend Divergences

The gotchas that bite when Anthropic-format clients talk to non-Anthropic
backends, across 7 servers and 3 gateways (provenance: `sources.md`).

## Contents
- [Symptom → fix](#symptom--fix)
- [Canonical field mapping](#canonical-field-mapping)
- [stop_reason divergence table](#stop_reason-divergence-table)
- [The thinking-signature seam](#the-thinking-signature-seam)
- [Streaming divergences](#streaming-divergences)
- [count_tokens approaches](#count_tokens-approaches)
- [Client-side requirements (what servers must tolerate)](#client-side-requirements)
- [Claude Code-specific hacks in the wild](#claude-code-specific-hacks)

## Symptom → fix

| Symptom | Cause | Fix |
|---|---|---|
| Claude Code's first turn rejected for length on a <52k-context backend | 32000-token output reservation + ~18k prompt | `CLAUDE_CODE_MAX_OUTPUT_TOKENS=8192` |
| 400 `Unexpected value(s)` on `anthropic-beta`, or `Extra inputs are not permitted` | backend validates beta headers / beta tool-schema fields | `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS=1` |
| A new Claude Code session misses the warm system+tools prefix on turn 1 | attribution-block fingerprint at the start of `system` differs per conversation | `CLAUDE_CODE_ATTRIBUTION_HEADER=0` (vLLM and llama.cpp handle it already) |
| Real Anthropic API rejects replayed history | thinking from a local backend or bridge carries a fake or empty signature | strip thinking blocks before crossing to the real API |
| vLLM or SGLang validation error | `document` block (vLLM); `thinking.type: "between_tools"` (SGLang, vLLM before v0.34.0); a tool with an Anthropic-defined `type` such as `web_search_*` (vLLM v0.34.0+) | send documents as text; rewrite the type to `adaptive`; drop Anthropic-defined server tools |
| vLLM usage has no cache fields | `message_start` never carries them; absent from `message_delta` too means `--enable-prompt-tokens-details` is off | read cache usage from `message_delta`; add the flag |
| 404 on `/v1/v1/messages` or `/messages` | base-URL convention mismatch | official Anthropic SDKs and Claude Code: origin only; AI SDK anthropic provider (opencode): `http://host/v1`; Bifrost: `/anthropic` prefix |
| Claude Code turn 1 → vLLM 400 `Unexpected reasoning effort high` | Claude Code sends `output_config.effort` (default `high`); vLLM passes it verbatim as the chat template's `reasoning_effort`, and the template's effort set excludes it | `CLAUDE_CODE_EFFORT_LEVEL` or `--effort` set to a level the template accepts (llama.cpp v1.1.0+ also forwards the effort and answers 400 for a level the template rejects) |
| Thinking budget has no effect | vLLM <0.31 ignores `thinking`; vLLM, llama.cpp and Lemonade ignore `adaptive`; SGLang runs `adaptive` as `enabled` and does not enforce `budget_tokens` | send `enabled` + `budget_tokens` to vLLM 0.31+ / llama.cpp; cap length with `max_tokens` elsewhere |

## Canonical field mapping

| Messages API | Chat Completions |
|---|---|
| `system` (string or text blocks) | system message, prepended (blocks flattened to text) |
| `messages[].content` blocks | role messages; tool_result→`role:"tool"`, images→image_url parts |
| `tools[].input_schema` | `tools[].function.parameters` (+`type:"object"` default) |
| `tool_choice: auto/any/none/tool` | `auto/required/none/named-function` |
| `tool_use` block | `tool_calls[]` entry (ids fabricated when upstream omits) |
| `max_tokens` (required) | `max_tokens`/`max_completion_tokens` |
| `stop_sequences` | `stop` |
| `thinking` param | `reasoning_effort` (budget→effort heuristics) or dropped — varies |
| thinking blocks | `reasoning_content` (vLLM/SGLang parsers) / `thinking_blocks` (LiteLLM) |
| `stream_options.include_usage` | injected by every bridge (usage needed for message_delta) |

Universal bridge caveats: tool names >64 chars break OpenAI backends (LiteLLM
truncates with restore mapping); images inside tool_result can't ride
`role:"tool"` messages — relayed as a trailing user message (Superagent,
vLLM); assistant-side tool_result blocks get flattened to text (SGLang, vLLM).

## stop_reason divergence table

Anthropic defines end_turn / max_tokens / stop_sequence / tool_use (+
pause_turn, refusal, model_context_window_exceeded — treat the last as
truncated output). Clients must accept unknown values. What implementations
actually emit:

| Implementation | stop_sequence emitted? | Unknown finish_reason → | refusal/pause_turn |
|---|---|---|---|
| vLLM | v0.29.0+ yes (matched string); earlier never | null | never |
| SGLang (Python server) | Never | end_turn + WARNING | never |
| sgl-router (SGLang 1.0) | Yes (when the matched stop is a requested one) | — | never |
| llama.cpp | **Yes** (carries matched stop word) | — (default max_tokens) | never |
| Ollama | Yes (any other non-empty reason) | stop_sequence | never |
| mistral.rs | **Yes (proper)** | end_turn | never |
| OGX translation path | Never (passthrough forwards upstream's) | end_turn | refusal (from content_filter, v2.0.0+); never pause_turn |
| LiteLLM bridge | Never | end_turn | refusal (from content_filter); never pause_turn |
| Superagent Gateway | Never | end_turn | never |
| Bifrost | stop_sequence→stop (outbound) | pass through | compaction mapped |

**Rule for clients**: never key logic on `stop_sequence` against third-party
backends; treat end_turn/max_tokens/tool_use as the reliable subset.
(opencode maps pause_turn/refusal and surfaces refusal as a session error —
only the LiteLLM bridge and OGX's translation path produce refusal, so that
path is dead against other local serving.)

## The thinking-signature seam

Anthropic's real API signs thinking blocks; replayed thinking is validated.
Third-party implementations fabricate or omit signatures:

| Implementation | Signature on emitted thinking |
|---|---|
| vLLM | **fabricated uuid4** (not verifiable) |
| llama.cpp | empty-string signature_delta |
| SGLang | omitted (signature_delta only when the backend supplies a real one) |
| Ollama | omitted (no signature_delta) |
| LiteLLM bridge | empty string (v1.112.0+; `None` before) |
| Superagent Gateway, OGX translation path | empty string |
| Bifrost (Claude Code → Claude model passthrough) | **real** (bytes forwarded) |

Consequences:
- **Mixed-backend replay breaks**: thinking synthesized by a bridge/local
  backend fails signature validation if the conversation is later replayed to
  the real Anthropic API. Keep conversations on one side of the boundary, or
  strip thinking blocks when crossing it.
- Clients must tolerate absent/empty signatures (opencode does).
- Input-side handling also diverges: vLLM maps thinking→`reasoning` field and
  drops redacted_thinking; SGLang 400s on redacted_thinking in history;
  mistral.rs drops ALL input thinking before v0.9.3, then keeps assistant
  thinking (as `reasoning_content`) and drops redacted_thinking.

## Streaming divergences

All examined servers emit correct `event: X\ndata: {json}` framing (LiteLLM
bridge synthesizes it too). Differences that matter:

- **ping**: only mistral.rs (keep-alive) and OGX's translation path emit
  pings (Ollama's docs list `ping` but the server never sends one). Anthropic's real API
  sends ping — clients must not require it; proxies must not choke on it.
- **tool_use argument streaming**: mistral.rs emits one complete
  start/delta/stop triple per call (args arrive at once); others stream
  incremental `input_json_delta`.
- **message_start id**: vLLM uses `chatcmpl-…`, not `msg_…`. Bifrost emits
  `content: []` in message_start (strict-SDK compatible).
- **signature_delta** before thinking-block close: vLLM (uuid4), llama.cpp,
  Superagent and the LiteLLM bridge v1.112.0+ (empty string); SGLang only when the backend supplied a real
  signature; Ollama never.
- **usage in message_start**: Ollama estimates input tokens; vLLM computes;
  cache-token fields only appear where the server supports them (vLLM needs
  `--enable-prompt-tokens-details`; mistral.rs before v0.9.3 has none).
  vLLM's `message_start` usage omits the cache fields and counts the whole
  prompt as `input_tokens`; each turn's `message_delta` carries
  `cache_read_input_tokens` and `cache_creation_input_tokens`, with
  `input_tokens` reduced to the uncached remainder. Read per-turn cache usage
  from `message_delta`. Counts are whole KV blocks: a prompt shorter than one
  block reports 0 even with prefix caching on.
- LiteLLM's bridge holds/merges the final `message_delta` to attach usage and
  splits fake-streamed single chunks.

## count_tokens approaches

| Implementation | /v1/messages/count_tokens |
|---|---|
| vLLM | Real chat-template tokenization (+ non-standard `context_management.original_input_tokens`) |
| SGLang (and sgl-router), llama.cpp, mistral.rs, OGX | Served |
| Ollama, Lemonade | **Not served** |
| LiteLLM | Provider counting API else tokenizer approximation; `{"input_tokens": N}` only |
| Superagent Gateway | Native on Anthropic routes; **chars/4 estimate** on OpenAI routes |

opencode never calls count_tokens. Claude Code uses it when served and
otherwise falls back to a character-based estimate of context usage.

## Client-side requirements

What a third-party `/v1/messages` server must tolerate from real clients
(opencode source; Claude Code behaves similarly):

- `anthropic-beta: interleaved-thinking-2025-05-14,fine-grained-tool-streaming-2025-05-14`
  **always sent** by opencode v1's anthropic provider (v2: interleaved-thinking
  plus conditional betas) → unknown betas must be
  no-ops (SGLang no-ops; Lemonade accepts `?beta=true`), never 400s.
- `cache_control: {type: "ephemeral"}` blocks on up to 2 system + last 2
  non-system messages → must be ignored gracefully if unsupported.
- A `thinking` body param — `{type:"adaptive", display:"summarized"}` +
  `effort` for newer Claude models, `{type:"enabled", budgetTokens: …}` for
  older → vLLM ignores `adaptive` (and everything before v0.31.0); SGLang
  accepts-not-enforces. Claude Code v2.1.304 sends
  `{type:"adaptive", display:"updates"}` plus `output_config.effort`
  (default `high`) to custom model ids too.
- The official `thinking.type` set is `enabled` / `adaptive` / `disabled` /
  `between_tools`; Claude 4.7+ reject `enabled` with 400. SGLang and vLLM
  before v0.34.0 validate `type` against enabled/disabled/adaptive only, so a
  gateway relaying `between_tools` to them gets a validation error — rewrite
  it to `adaptive` or drop it.
- Always `stream: true`; SSE parser tolerates missing optional event fields.
- `cache_creation_input_tokens`/`cache_read_input_tokens` may be absent/null.
- baseURL convention: the official Anthropic SDKs append `/v1/messages`
  (configure the origin); the AI SDK anthropic provider appends only
  `/messages` (**configure `http://host/v1`**). Either way the server must
  serve `POST /v1/messages`.
- opencode retry: SDK maxRetries=0; session layer retries 429+5xx honoring
  `retry-after`, exponential from 2s, max 5 retries.

## Claude Code-specific hacks

- **Attribution block (billing header)**: Claude Code's FIRST `system[]` text
  block, no `cache_control`, of the form
  `x-anthropic-billing-header: cc_version=<version>.<fingerprint>; cc_entrypoint=…;`
  — the fingerprint is the 3-character suffix of `cc_version` (llama.cpp also
  normalizes a `cch` section). It stays constant across one conversation's
  requests and differs between conversations, so a backend that renders the
  block still caches within a session but loses the system+tools prefix
  shared across sessions. vLLM strips it; llama.cpp normalizes it;
  api.anthropic.com strips it itself. Every other backend or gateway, and any
  gateway that reshapes system content: set `CLAUDE_CODE_ATTRIBUTION_HEADER=0`
  — it removes the block and leaves the rest of the body unchanged.
- **Error-wording preservation**: Superagent forwards non-retryable upstream
  errors byte-for-byte because Claude Code keys retry behavior off message
  wording.
- **Model discovery**: Superagent fabricates `claude-<name>` twins so Claude
  Code's /model picker shows custom models; Ollama (`ollama launch claude`)
  and Lemonade ship launchers that set `ANTHROPIC_BASE_URL`.
- **relax_thinking**: Ollama sets it specifically "to connect to tools like
  claude code".
- OGX runs integration tests driving the real Claude Code CLI + Claude Agent
  SDK against its `/v1/messages`.
