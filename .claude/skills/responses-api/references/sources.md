# Sources — responses-api skill

Freshened: 2026-12-09 — every row probed; vLLM v0.35.0 added client-executed `tool_search` on `/v1/responses`, TensorRT-LLM #10030 closed unmerged, and the version pins moved (LiteLLM v1.113.0, Bifrost transports/v2.9.0, Codex rust-v0.175.0). The openresponses.org Last-Modified bump was a rebuild: no new release or changelog entry.

The `Pinned` column records **what was examined, not what is latest**. Every actively developed engine below has released since; that is expected and is not drift.

Dated per-URL index of the external references this skill's claims rest on.
Freshen mode reads and stamps `Freshened:` here.

| Ref | URL | Last verified | Pinned |
|-----|-----|---------------|--------|
| Fact sweep 2026-12-12, latest releases | `gh release list --exclude-pre-releases` per repo | 2026-12-12: Codex rust-v0.177.3 (12-11), Pydantic AI v2.81.0 (12-11; v2.80.0 was 12-09), Goose v1.63.0 (12-10), CrewAI 1.15.52 (12-11), Ollama v0.40.22 (12-05), LiteLLM v1.113.2 (12-11), Bifrost transports/v2.9.1 (12-11), Lemonade v2026.50.10 (12-09), openai-python v3.67.0 (12-11). The backend table's "Latest version (2026-12-09)" row stays a dated snapshot: its feature cells were read at those tags |
| OpenAI API changelog | https://developers.openai.com/api/docs/changelog | 2026-12-09 | read through 2026-12-06 (Java SDK 5.0); Responses-relevant since 2026-10-26: 12h caching 10-20 (read before), Compaction `compaction.async` default 10-30 (Agents API only, not in skill), GPT-6.2 Astra/Sol and 2h/8h background windows 11-17, healthcare configs 11-24. No new stream event types |
| OpenAI Responses API reference | https://developers.openai.com/api/reference/resources/responses | 2026-12-09 | loads at this URL (200, no redirect seen); fetch returned only the cancel page, so field-level facts come from the SDK types below |
| OpenAI deprecations (Assistants shutdown 2026-08-26; reusable prompts deprecated 2026-06-03, `v1/prompts` shutdown 2026-11-30; `gpt-5`/`gpt-5-mini`/`gpt-5-nano`/`gpt-5-pro`/`o3-pro`/`o3` 2026-12-11; `gpt-5.3-codex`/`gpt-5.1`/`gpt-5.4-nano` 2027-04-01) + [prompt-object migration guide](https://developers.openai.com/api/docs/guides/prompting/migrate-from-prompt-object) | https://developers.openai.com/api/docs/deprecations | 2026-12-09 | the prompt-object guide states the date but not whether the shutdown ran; the Assistants migration guide (https://developers.openai.com/api/docs/assistants/migration) says Assistants "was officially sunset on August 26, 2026" and its full-example samples still pass `prompt: {id: ...}` |
| OpenAI prompt-caching guide (GPT-5.6+ `prompt_cache_options.ttl` `"30m"`/`"12h"`, `prewarm`, per-block `prompt_cache_breakpoint`; `prompt_cache_retention` for earlier models; GPT-6.2 appends `instructions` after `input`; `configuration_update` for effort changes) | https://developers.openai.com/api/docs/guides/prompt-caching | 2026-12-09 | guide: lookup considers the first 2 and latest 50 explicit breakpoints; openai-python v3.66.0 docstring still says latest 80 — the skill follows the guide. v3.66.0 types `ttl` as `"30m"`/`"12h"` (the SDK caught up) |
| OpenAI GPT-6.2 migration quickstart (reasoning dropped on prefix edits; `instructions` after `input`; no `temperature`/`top_p`/`top_logprobs`/flex; `prompt_cache_retention` → `ttl`) | https://developers.openai.com/api/docs/guides/latest-model | 2026-12-09 | page does not mention `phase` or `previous_response_id` chaining |
| OpenAI ARC-AGI-3 publication (retained reasoning + compaction evidence; "legacy Chat Completions" wording) | https://openai.com/index/how-two-settings-tripled-our-arc-agi-3-scores/ | 2026-12-09 | published 2026-07-29; now 200 to curl and WebFetch (earlier 403 note retired) |
| openai-python SDK (ResponseUsage, ResponseStreamEvent, request and item types) | https://github.com/openai/openai-python | 2026-12-09 | v3.66.0 — `ResponseStreamEvent` union still 59 members; `ResponseInputItem`/`ResponseOutputItem` now include `program`, `program_output`, `additional_tools`, `configuration_update`, `compaction_trigger`, `apply_patch_call`; `Tool` union adds `namespace`, `apply_patch`, `programmatic_tool_calling`; request adds `background_options`, `access_programs`, `image`, `storage_routing`, `reasoning.context/mode` |
| OpenResponses spec | https://www.openresponses.org/ | 2026-12-09 | release 2026-04-24 is newest; 12 backer logos (NVIDIA, Vercel, OpenRouter, Hugging Face, LM Studio, Databricks, Red Hat, AWS, Ollama, OpenAI, vLLM, Llama Stack); 2026-04-24 OpenAPI defines 24 streaming-event schemas (previously stated as 25) |
| OpenResponses changelog | https://www.openresponses.org/changelog | 2026-12-09 | nothing newer than 2026-04-24 |
| vLLM | https://github.com/vllm-project/vllm | 2026-12-09 | v0.35.0 (2026-12-08; the release feed has v0.33.0rc3 and no v0.33.0 stable) — store gating env var, plain-dict store and router (GET + POST `/cancel`) read at the tag; `[DONE]` string absent from the router and serving code; client-executed `tool_search` from #69211 (merged 2026-11-30) |
| llama.cpp | https://github.com/ggml-org/llama.cpp | 2026-12-09 | v1.1.1 (semver line; daily `b####` builds continue) — `tools/server` read at the tag |
| mistral.rs | https://github.com/EricLBuehler/mistral.rs | 2026-12-09 | v0.9.5 (2026-10-19) still the newest release |
| Ollama | https://github.com/ollama/ollama | 2026-12-09 | v0.40.21 — `server/routes.go`, `openai/responses_compact.go`, docs read at the tag; compact first in v0.34.0 |
| LiteLLM | https://github.com/BerriAI/litellm | 2026-12-09 | v1.113.0 (2026-12-08) — `compact_responses` raising "COMPACT responses is not supported" read at the tag; compaction items file present; patch line v1.108.x continues |
| SGLang | https://github.com/sgl-project/sglang | 2026-12-09 | v1.0.0 — `serving_responses.py` and `http_server.py` read at the tag |
| Llama Stack / OGX | https://github.com/ogx-ai/ogx | 2026-12-09 | v2.0.0 — `fastapi_routes.py` read at the tag (compact + WebSocket) |
| Bifrost | https://github.com/maximhq/bifrost | 2026-12-09 | transports/v2.9.0 (2026-12-08, HTTP line); compaction OpenAPI paths and per-provider compaction code present at the tag. Enterprise line is `ent-vX-base` |
| Lemonade (AMD) | https://github.com/lemonade-sdk/lemonade | 2026-12-09 | v2026.50.10 (2026-12-09) |
| LM Studio (Responses endpoint) | https://lmstudio.ai/docs/developer/openai-compat/responses | 2026-12-09 | documented; its API changelog lists 0.3.29 (2025-10-06) as the introduction |
| Codex CLI | https://github.com/openai/codex | 2026-12-09 | rust-v0.175.0 (stable, 2026-12-09); `client_metadata` keys last read from `codex-rs/core/src/responses_metadata.rs` at rust-v0.174.0 |
| TensorRT-LLM | https://github.com/NVIDIA/TensorRT-LLM | 2026-12-09 | v1.3.0 stable (v1.4.0rc5 pre-release); `openai_server.py` read at the tag |
| opencode | https://github.com/anomalyco/opencode | 2026-12-09 | v2.5.1 (2026-12-09) |
| Vercel AI SDK / @ai-sdk/open-responses | https://github.com/vercel/ai | 2026-12-09 | monorepo (per-package tags): @ai-sdk/open-responses@2.0.94, @ai-sdk/openai@4.0.130 |
| Pydantic AI | https://github.com/pydantic/pydantic-ai | 2026-12-09 | v2.80.0 (2026-12-08) |
| Amazon Strands SDK | https://github.com/strands-agents/harness-sdk | 2026-12-09 | tags are per-package (`python/v1.69.0`, `typescript/v1.28.0`, `harness-*`) |
| Microsoft Agent Framework | https://github.com/microsoft/agent-framework | 2026-12-09 | python-1.27.0 (2026-12-08), dotnet-1.29.0 |
| Other clients (adoption.md) | https://github.com/aaif-goose/goose, https://github.com/crewAIInc/crewAI, https://github.com/openai/openai-agents-python | 2026-12-09 | Goose v1.62.0 (unchanged) (repo moved from `block/goose`; old URL redirects; OpenAI provider calls `v1/responses`); CrewAI 1.15.51 (`api="responses"` opt-in); Agents SDK v0.27.0 stable (v1.0.0-alpha.5 pre-release); Task Master 0.43.1 unchanged since 2026-03-31 |

Probe notes: `openai.com` blog URLs returned 200 to curl and WebFetch on 2026-12-09 (a 403 note from earlier passes no longer holds).
`developers.openai.com` docs are WebFetch-reachable; the reference page returns one section per fetch.
LM Studio row: the docs page gives no version; the API changelog (https://lmstudio.ai/docs/developer/api-changelog) lists 0.3.29 (2025-10-06).

## Tracked issue/PR status (as of 2026-12-09)

| Item | Status |
|------|--------|
| vLLM #39584 (parallel tool-call crash) | closed 2026-06-19 (refactor PRs #46030/#47185); fix live-verified on v0.25.1, 2026-07-19 |
| vLLM #23218 (sequence_number -1) | fixed — live-verified proper numbering on v0.25.1, 2026-07-19 (issue itself closed `NOT_PLANNED` 2026-05-11; the evidence is the live run) |
| vLLM #38132 (truncation auto 400) | **CLOSED `NOT_PLANNED` 2026-08-11** — an inactivity closure, not a fix; it already no longer reproduced on v0.25.1 (live test 2026-07-19) |
| vLLM #39624 (DELETE endpoint) | **CLOSED `NOT_PLANNED` 2026-08-14** — inactivity closure, so the endpoint is still absent; absence openapi-confirmed on v0.25.1 and router-confirmed at v0.35.0 (2026-12-09: GET + POST `/cancel` only) |
| vLLM #36435 (tool XML leakage) | OPEN (state: reopened; re-probed 2026-12-09). **The upstream repro uses a stock parser** (`--tool-call-parser qwen3_coder`), and the maintainers attribute it to a parser-agnostic `if reasoning_parser: ... elif tool_parser:` branch in `_process_simple_streaming_events` — so it is not custom-parser-specific. Filed against 0.17.0rc1.dev; no comment confirms or denies it on v0.25+. Local run 2026-07-19 did not reproduce it, but used a custom Rust parser. Stale-bot notice 2026-08-05; last human comment 2026-05-04 |
| vLLM #39221 (Chat vs Responses tool-calling divergence) | **CLOSED `NOT_PLANNED` 2026-08-06** — inactivity closure, no fix |
| vLLM #59652 (reasoning uses standard content-part events) | merged 2026-10-01; first in v0.32.0 per its release notes |
| vLLM #69211 (client-executed `tool_search` on `/v1/responses`) | merged 2026-11-30; first in v0.35.0 (v0.34.0 was cut 2026-11-16); `additional_tools` input items on the Rust frontend #69019 merged 2026-11-20 |
| vLLM #35508 (Responses accepts incomplete assistant/reasoning history) | merged 2026-11-02; listed in v0.34.0 notes |
| vLLM store gating | `VLLM_ENABLE_RESPONSES_API_STORE=1` env var, default off, silent ignore — read from `responses/serving.py` @ v0.25.1; env var (`vllm/envs.py`) and plain-dict `response_store` code-confirmed at v0.34.0 (2026-12-07) |
| LiteLLM `/v1/responses/compact` | passthrough route since PR #18697 (merged 2026-01-06); code-verified at v1.112.3 (raises "COMPACT responses is not supported for <provider>"). The chat bridge separately answers `compaction_trigger` with a summary-only item (#53266, 2026-11-21) |
| Ollama PR #15404 (previous_response_id) | open (re-probed 2026-12-09) |
| Ollama PR #18224 (Codex compaction, `/v1/responses/compact`) | merged 2026-09-04; ancestor of v0.34.0 (compare `behind`) |
| LiteLLM #20975 (Azure passthrough strips setup events) | **CLOSED `NOT_PLANNED` 2026-08-13** by the stale bot — treat as unfixed, not resolved |
| LiteLLM #22102 (codex skips output_item.added) | stale-closed 2026-06-27, unverified |
| SGLang custom tools on `/v1/responses` | **Settled by [#38690](https://github.com/sgl-project/sglang/pull/38690), merged 2026-09-12** (commit `925e684a`). It adds custom-tool support and states the prior behaviour: `_response_tools_to_chat_tools` skipped every non-`function` tool, so a `custom` tool produced no call and `tool_choice="required"` returned HTTP 400. **First released in v0.5.20** (2026-09-18): `compare v0.5.20...925e684a` is `behind` (ahead 0), `v0.5.19...925e684a` is `diverged` (checked 2026-10-27). Earlier attempts #16806 and #20771 were abandoned 2026-06-12 in favour of #25881, which fixed request handling but not this. |
| SGLang PR #39122 (response storage opt-in) | merged 2026-09-13; v0.5.20 notes: `--enable-response-store`, default off; code at v1.0.0 returns 400 when off |
| mistral.rs #1944 | closed 2026-07-07 (~v0.9.0) |
| mistral.rs #1945, #1946 | open (re-probed 2026-12-09; last activity 2026-02-26) |
| mistral.rs #1918, #1919, #1947 | open (re-probed 2026-12-09) |
| llama.cpp #19173 (stream cancel) | open (re-probed 2026-12-09; updated 2026-07-18) |
| llama.cpp #30863 (missing `output_index` in Responses SSE) | fixed; in v0.8.0 notes |
| TensorRT-LLM #10104 (background), #10107 (list input items) | closed unmerged 2026-08-28 / closed; #10030 closed unmerged 2026-12-08; #9937 (GET/DELETE) merged 2026-01-13 |
| opencode #7793 (Chat Completions for OpenAI provider) | **CLOSED `NOT_PLANNED` 2026-07-03**; #15528 (phase) closed 2026-03-25; #15016 closed 2026-02-25 |
| vLLM PR #48098 (`parallel_tool_calls=null` crash in Responses `from_request()`) | merged 2026-07-15 (`c0302d94`); **first shipped in v0.26.0** (2026-07-27) — merge commit is not an ancestor of v0.25.1 and is an ancestor of v0.26.0, with no tag between (2026-09-15) |
