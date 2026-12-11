# Reasoning parser pitfalls

Every item has a repro condition, observed symptom, root cause, and fix.

## 1. `reasoning: null` on DeepSeek-R1 (start token eaten by template)

**Repro.** Serve DeepSeek-R1 with `--reasoning-parser deepseek_r1`, call `/v1/chat/completions` non-streaming. Response has filled `content` (with `</think>` in it) but `reasoning` is null. If `content` is clean and `</think>` is stripped, it is §15 instead.

**Symptom.** Chat template appends `<think>\n` to the prompt after `add_generation_prompt`. The model therefore only emits `...</think>answer` — no `<think>` in its output. A naive parser that requires a matched `<think>...</think>` pair fails.

**Root cause.** The base `BaseThinkingReasoningParser.extract_reasoning` uses `partition`, which already tolerates missing start tokens. But several older/third-party parsers matched on a regex requiring both sides — those see no match and fall through to `(None, model_output)`.

**Fix.** Use / inherit `BaseThinkingReasoningParser`. For custom parsers, always design for "start token may or may not appear; end token delimits". See `BaseThinkingReasoningParser.extract_reasoning` in `basic_parsers.py` for the canonical pattern: partition on the start token if present, then split on the end token.

**Upstream.** [HF discussion](https://huggingface.co/deepseek-ai/DeepSeek-R1/discussions/144), [#13125](https://github.com/vllm-project/vllm/issues/13125).

## 2. CoT leaks into `reasoning` with `enable_thinking=False`

**Repro.** Qwen3 with `chat_template_kwargs={"enable_thinking": False}`. Expected: all output in `content`, `reasoning` null. Actual: `content` empty, everything in `reasoning`.

**Root cause.** The Qwen3 chat template (thinking-disabled path) injects `<think>\n\n</think>\n\n` into the prompt itself, so the model's output never emits `</think>`. The parser sees no `</think>` in generated tokens and — with `thinking_enabled=True` (its default) — returns `(model_output, None)`.

**Fix.** Parser must branch on `chat_template_kwargs`. Current Qwen3 parser reads `chat_kwargs.get("enable_thinking", True)` at init time and switches truncation policy. If your parser doesn't, xgrammar also stays gated → see pitfall #3.

**Upstream.** [#19222](https://github.com/vllm-project/vllm/issues/19222) (DeepSeek-R1 variant with same root cause), [#23429](https://github.com/vllm-project/vllm/issues/23429) (DeepSeek-V3.1 `thinking: false` mis-routing — fixed by `DeepSeekV3ReasoningParser` delegating to `IdentityReasoningParser`).

## 3. `guided_json` produces gibberish with `enable_thinking=False`

**Repro.** `--reasoning-parser qwen3 --guided-decoding-backend xgrammar`, request with `response_format={"type":"json_object"}` and `chat_template_kwargs={"enable_thinking": False}`. Output is valid-adjacent JSON with extra tokens, or total gibberish.

**Root cause.** xgrammar waits for `is_reasoning_end(prompt_token_ids)` before enforcing the grammar. With thinking-disabled, the Qwen3 chat template injects `<think>\n\n</think>\n\n` into the prompt. If the parser's `is_reasoning_end` recognizes this and returns True, xgrammar enforces from token 0. If it doesn't (because the template omits the fake think block, or uses an older 2507-style template, or because `chat_template_kwargs` got filtered by the allowlist — see `vllm-chat-templates`), xgrammar waits for a `</think>` that never comes, and the model emits free-form text before the JSON.

`BaseThinkingReasoningParser.is_reasoning_end` does a reverse scan and returns True when `end_token_id` is seen before any `start_token_id` in the prompt — which is exactly the `<think>\n\n</think>\n\n` shape. So Qwen3 *should* gate correctly on a standard thinking-disabled template. Custom templates that drop the block break this silently.

**Fixes (in order of preference).**

1. **Fix the chat template** so it emits the `<think>…</think>` sandwich when `enable_thinking` is false. Render it locally with `tokenizer.apply_chat_template(..., enable_thinking=False)` and confirm the sandwich is present.
2. **Bypass the gate**: `--structured-outputs-config.enable_in_reasoning=true`. Grammar then enforces from token 0 whether reasoning is "on" or not. **The mechanism changed at v0.30.0**: `should_fill_bitmask` no longer exists — [#55223](https://github.com/vllm-project/vllm/pull/55223) and [#56200](https://github.com/vllm-project/vllm/pull/56200) eliminated the full-history reasoning scan and derive `is_reasoning_end` from the grammar, replacing the boolean gate with `_get_constraint_start`, which returns an index; v0.32.0 renamed it `_get_constraint_bounds`, which returns `(grammar_start, constraint_start)`. The `enable_in_reasoning` flag itself is unchanged (`vllm/config/structured_outputs.py`). Useful when you want structured output during CoT (emerging pattern) or when you can't control the chat template.
3. **Drop `--reasoning-parser` entirely** if the model is a non-thinking SKU (e.g. `Qwen3-235B-A22B-Instruct-2507`). With no reasoner attached, xgrammar short-circuits to always-enabled.
4. **Set a server-side default** `--default-chat-template-kwargs '{"enable_thinking": false}'` so every request gets the correct template rendering without relying on client cooperation.

**Upstream.** [#18819](https://github.com/vllm-project/vllm/issues/18819), [#39130](https://github.com/vllm-project/vllm/issues/39130) (silently disabled xgrammar on gemma4).

## 4. Truncated output = everything in wrong field

**Repro.** Any R1-style parser. Request with `max_tokens` small enough that the model stops mid-CoT, before emitting `</think>`.

**Symptom per parser.**

- `qwen3` (`enable_thinking=True`, default): `(model_output, None)` — all reasoning, no content.
- `qwen3` (`enable_thinking=False`): `(None, model_output)` — all content.
- `deepseek_r1`: `(model_output, None)` — all reasoning.
- `k2_horizon`: all reasoning from v0.35.0 ([#60969](https://github.com/vllm-project/vllm/pull/60969)); through v0.34.x the unfinished reasoning came back as `content`.
- `nemotron_v3` with `enable_thinking=False` OR `force_nonempty_content=True`: fields swapped if content ended up None — ensures at least one field non-empty.
- `granite`: if "Here is my response:" never appeared, `(None, model_output)` — all content.
- `mistral`: depends on which of BOT/EOT appeared. If only `[THINK]`: `(post_bot, prev_bot if non-empty else None)`. If neither: `(None, model_output)`.

**Takeaway.** There is no universal policy. Document the policy choice in the parser docstring and test it explicitly.

**Fix.** Bound the reasoning segment, not the response: set `thinking_token_budget` in the request body to cap reasoning tokens, so the run leaves reasoning through the parser's normal path instead of being cut mid-CoT ([#46727](https://github.com/vllm-project/vllm/pull/46727)). It is a port to Model Runner V2 from v0.28.0; MRV2 is the default for all models from v0.29.0 and the only runner from v0.34.0 ([#63373](https://github.com/vllm-project/vllm/pull/63373) removed V1), so on an older build confirm which runner is live before relying on it. `/v1/responses` accepts the field from v0.34.0 ([#63896](https://github.com/vllm-project/vllm/pull/63896)). It matters most on quantized checkpoints, whose long reasoning traces are the PR's stated motivation.

**Where the budget silently does nothing (open at v0.35.0).**

- `--reasoning-parser mistral` with `--tokenizer-mode mistral` on a `[THINK]`/`[/THINK]` model: the budget's start/end ids come from `tokenizer.encode("[THINK]")`, which the Mistral tokenizer encodes as literal text (several ids), not the control token the model emits. The budget never sees a reasoning start and never forces the end; the request is accepted without a warning ([#64309](https://github.com/vllm-project/vllm/issues/64309)). Bound these models with `max_tokens` instead.

**Where the budget turns reasoning off (open at v0.35.0).** A system, user or tool message containing the literal text `<think>` (an instruction such as "think inside `<think>` tags", a pasted transcript) tokenizes to the reasoning-start id. The budget takes the *last* start marker anywhere in the prompt as still-open reasoning and charges every prompt token after it; once that count reaches `thinking_token_budget`, `</think>` is forced as the first generated token — `reasoning` comes back empty with no error ([#66055](https://github.com/vllm-project/vllm/issues/66055)). `/v1/messages` `thinking.budget_tokens` maps to the same field. Not affected: `enable_thinking=False`. Fix: keep the literal tag out of earlier messages (reword or escape it), or raise the budget above the token count that follows it.

## 5. Nested `<think>` in output splits wrong

**Repro.** Some distilled DeepSeek-R1 variants occasionally emit `<think>outer <think>inner</think> outer</think>` in certain edge cases (prompt bleed-through).

**Symptom.** `extract_reasoning` returns `(outer_before_inner, "outer</think>final")` because `partition` stops at the first `</think>`. Content now contains a stray `</think>`.

**Fix for counting.** `count_reasoning_tokens` in `BaseThinkingReasoningParser` uses a depth counter and handles this correctly.

**Fix for split.** No general fix — at the split level, the first `</think>` is authoritative. Filter the content for stray end tokens if downstream tooling chokes.

**Adapter path, non-streaming (open at v0.35.0).** `DelegatingParser.parse` receives `model_output_token_ids` and ignores them: it runs `extract_reasoning` and tool extraction on the decoded text. A marker the model wrote with ordinary tokens — quoting `</think>` or a `<tool_call>` block, or echoing one from the prompt — decodes to the same string as the special token and is parsed as structure. Affects every adapter-path name (`glm45`/`glm47`, `qwen3`, `deepseek_v4`, `kimi_k2`, `minimax_m2`, …). Streaming feeds token ids to the engine and gets the reasoning boundary right, so the same output splits differently by `stream`. No fixed release ([#64326](https://github.com/vllm-project/vllm/issues/64326)); use streaming where the split must be exact.

**Upstream.** [Discussion #12708](https://github.com/vllm-project/vllm/discussions/12708).

## 6. Tool calls empty when reasoning parser is on

**Repro.** `--reasoning-parser deepseek_r1 --tool-call-parser hermes --enable-auto-tool-choice`. Model emits `<think>…</think><tool_call>…</tool_call>`. Non-streaming response has reasoning but `tool_calls: []`.

**Root cause.** `OpenAIServingChat` runs tool parser on the **content** half of the reasoning split — see the `parser.parse()` call sites in `vllm/entrypoints/openai/chat_completion/serving.py` (around 901–995 at v0.27.1; grep rather than trusting line numbers). If the reasoning parser returned `(everything, None)` (e.g. because model didn't emit `</think>` due to training drift), tool parser sees an empty content string.

**Fix.**
- Ensure the model actually emits `</think>` before tool calls (chat-template job).
- If the model stops reasoning implicitly at a tool-call sentinel (Kimi K2), the parser must recognize that sentinel — `KimiK2ReasoningParser.is_reasoning_end` checks `<|tool_calls_section_begin|>`.
- For models where reasoning and tool-call interleave (rare), consider a specialized parser.

**Upstream.** [#17655](https://github.com/vllm-project/vllm/issues/17655), [#19051](https://github.com/vllm-project/vllm/issues/19051).

## 7. Hunyuan stateful parser corruption under concurrency

**Repro.** Monkey-patch vLLM to cache the `HunyuanA13BReasoningParser` instance across requests. Fire 4 concurrent streaming requests.

**Symptom.** Reasoning/content boundaries interleave across requests. `current_state = "think"` from request A carries into request B.

**Root cause.** Instance state on `self`: `current_state`, `sequence_index`, `token_buffer`, `text_buffer`.

**Fix.** Don't cache. vLLM's `OpenAIServingChat` already instantiates fresh per request (`self.parser_cls(...)` in `chat_completion/serving.py`). If writing a custom parser with state, do the same: no class-level mutable state, no global caches.

## 8. Multi-token delimiter can't use `BaseThinkingReasoningParser`

**Repro.** Model uses `<|analysis|>` as think-start, but the tokenizer encodes it as `["<|analysis", "|>"]` (two tokens).

**Symptom.** `BaseThinkingReasoningParser.__init__` calls `self.vocab.get("<|analysis|>")` → `None` → `RuntimeError("could not locate think start/end tokens")`. From v0.32.0 this stops `vllm serve` at startup (`TypeError: --reasoning-parser X cannot be used with the tokenizer of ...`); through v0.31.x it surfaced as a 500 on every chat request.

**Fix.** Inherit `ReasoningParser` directly. Resolve IDs with `tokenizer.encode("<|analysis|>", add_special_tokens=False)` → list of IDs. Use sequence matching in `is_reasoning_end` — `kimi_k3_reasoning_parser.py` (legacy shape) and `Plamo3Parser.is_reasoning_end` in `vllm/parser/plamo3.py` (backward subsequence scan for the end sequence, stopping at the start sequence) are the in-tree patterns.

For `ReasoningConfig.initialize_token_ids` to work (which derives IDs automatically for structured-output lookahead), expose `reasoning_start_str` / `reasoning_end_str` properties; the config will call `tokenizer.encode(...)` itself.

## 9. Streaming emits empty delta (single-token start/end)

**Repro.** Custom parser doesn't skip single-token start/end deltas.

**Symptom.** Client receives `data: {"choices":[{"delta":{"content":""}}]}` chunk — technically valid, but noisy and some clients choke.

**Fix.** Standard guard at the top of `extract_reasoning_streaming`:

```python
if len(delta_token_ids) == 1 and delta_token_ids[0] in (self.start_token_id, self.end_token_id):
    return None
```

All built-in parsers do this.

## 10. Harmony model parsed as `<think>` model

**Repro.** Serve GPT-OSS with `--reasoning-parser deepseek_r1` (wrong parser selected).

**Symptom.** `RuntimeError: ... could not locate think start/end tokens in the tokenizer!` — at first request through v0.31.x, at startup (wrapped in `TypeError: --reasoning-parser deepseek_r1 cannot be used with the tokenizer of ...`) from v0.32.0. Harmony uses `<|channel|>analysis<|message|>` — no `<think>` token exists in GPT-OSS vocab.

**Fix.** `--reasoning-parser openai_gptoss`. Note its quirks:
- `extract_reasoning` (non-streaming) raises `NotImplementedError` — `HarmonyParser` (`vllm/parser/harmony.py`) does both streaming and non-streaming splits. Chat Completions and Responses serving select it when `hf_config.model_type == "gpt_oss"` and any reasoning or tool parser is set (`ParserManager._compose_parser`); `openai_gptoss` is filled in as the default for `gpt_oss` (`GptOssForCausalLMConfig.verify_and_update_config`), and `HarmonyParser.__init__` raises `ValueError` unless the reasoning parser is `GptOssReasoningParser` and the tool parser is `GptOssToolParser`.
- The stub's `NotImplementedError` reaches a client only when the request bypasses `HarmonyParser` — the generic `DelegatingParser` calls `extract_reasoning` directly. Cause: `model_type` is not `gpt_oss` (edited or re-exported `config.json`), or out-of-tree code calls the stub.
- Structured outputs: the stub's `is_reasoning_end` is always `True`, so `StructuredOutputManager` constrains from the first token. `HarmonyParser.adjust_request` → `_adjust_output_format` turns `response_format` / `structured_outputs` into a `structural_tag` that allows the analysis channel and constrains only `<|channel|>final`. The stub has no `prepare_structured_tag`; the base one passes the tag through.
- **At v0.27.0 (#45560) `is_reasoning_end` and `is_reasoning_end_streaming` simply `return True`**, and `extract_content_ids` also raises. The old backward scan for `<|channel|>final<|message|>` with up to `reasoning_max_num_between_tokens = 20` interposed special tokens is deleted. Boundary detection moved into `HarmonyParser` (`vllm/parser/harmony.py`).

## 11. Mistral parser and the HF tokenizer

**Repro.** `--reasoning-parser mistral` on a Magistral model served with `--tokenizer-mode auto` (HF tokenizer, not Mistral tokenizer).

**Symptom (through v0.25.1).** `ValueError: The tokenizer must be an instance of MistralTokenizer.` raised at parser init (`vllm/reasoning/mistral_reasoning_parser.py:32`).

**Changed at v0.27.0 (#48947).** That raise is **gone** — `git grep "instance of MistralTokenizer"` finds nothing at v0.27.0. The unified `MistralParser` (`vllm/parser/mistral.py`) calls `is_mistral_tokenizer()` to *select a path*: with a non-Mistral tokenizer, or one whose `supports_grammar` is False, it falls back to the base `adjust_request` and detects pre-v11 format by probing the vocab for the `[ARGS]` token instead of reading `tokenizer.version`.

**Fix, still.** Use `--tokenizer-mode mistral`. The failure is now quieter, not absent: the mistral-common grammar path is what enforces `tool_choice` (auto/none/required/named) for Mistral, and without a Mistral tokenizer you lose it and fall back to generic structured outputs. From v0.34.0 the parser builds that grammar through `mistral_common >= 1.13.0` ([#64169](https://github.com/vllm-project/vllm/pull/64169)); pin `mistral_common` at or above that in an offline image.

## 12. Granite streaming swallows the first part of reasoning

**Repro.** `--reasoning-parser granite` streaming. Client sees empty delta, empty delta, empty delta, then suddenly a big chunk of reasoning.

**Root cause.** `_get_delta_message_with_no_reasoning_bounds` returns `DeltaMessage(reasoning=None, content=None)` while the phrase "Here is my thought process:" is being built character by character across deltas (`"Here"`, `" is"`, `" my"`, …). When the phrase completes, the deferred content is emitted at once.

**Takeaway.** This is by design — without it, the phrase itself would leak into the output. But it's surprising for clients expecting smooth token streams. Measure TTFT carefully on Granite-style models.

## 13. Implicit reasoning-end not recognized → xgrammar gates wrong

**Repro.** Kimi K2 with tool calls, `--reasoning-parser kimi_k2 --enable-auto-tool-choice`. Model emits `<think>…<|tool_calls_section_begin|>…` (no explicit `</think>`).

**Behavior.** `KimiK2ReasoningParser.is_reasoning_end` explicitly checks `_tool_section_start_token_id`, so xgrammar correctly un-gates. Stream-side `is_reasoning_end_streaming` also checks the delta for that token.

**Known failure through v0.31.x.** When the implicit end token is also content (`<tool_call>` with no `</think>` before it — GLM `glm47`, `qwen3` + `hermes`), structured output skipped that token, the grammar then forced a *second* `<tool_call>`, and `tool_choice="required"`/named calls were lost. v0.32.0 feeds the token to the grammar for adapter-path parsers ([#59627](https://github.com/vllm-project/vllm/pull/59627)); legacy `ReasoningParser` subclasses are unchanged — on those, make the model emit `</think>` before tool calls.

**Known failure on v0.32.x.** Adapter-path parser + a grammar that cannot *start* with the implicit end token (JSON-schema `response_format`, `tool_choice="none"` with `response_format`): the model samples `<tool_call>` while reasoning, the token is fed to the grammar, and the request fails with HTTP 500, `grammar rejected tokens` in the server log. v0.33.0 masks grammar-rejected implicit ends while the request reasons ([#61574](https://github.com/vllm-project/vllm/pull/61574)); `</think>` and implicit ends the grammar accepts (`required`, named, `auto` with tools) stay allowed.

**Takeaway.** If you're authoring a parser for a model that has implicit end markers (tool calls, answer sections, channel changes), encode them explicitly. Single-token `</think>` is the exception, not the rule.

## 14. `--enable-reasoning` is dead

**Repro.** Copy a Stack Overflow answer that uses `--enable-reasoning --reasoning-parser deepseek_r1`.

**Symptom.** `vllm serve: error: unrecognized arguments: --enable-reasoning`.

**Fix.** The `--enable-reasoning` flag was deprecated in v0.9.0 and removed in v0.10.0 once `--reasoning-parser` became self-enabling. If a parser is specified, reasoning is on. To turn it off, omit the flag. Some vendor docs still reference the old flag — ignore them.

## 15. `reasoning_content` is always null — but parser worked

**Repro.** vLLM v0.16.0 or newer. Client reads `response.choices[0].message.reasoning_content`, always null. `content` looks correct, `</think>` is already stripped from it.

**Root cause.** The response field was renamed from `reasoning_content` to `reasoning` (RFC [vllm#27755](https://github.com/vllm-project/vllm/issues/27755)) — `vllm/entrypoints/openai/chat_completion/protocol.py` now declares `ChatMessage.reasoning: str | None = None`, same for `DeltaMessage.reasoning`. The rename is **response-only**: `reasoning_content` is still accepted on the *request* side via backward-compat normalization (the request validator maps a deprecated `reasoning_content` key to `reasoning`), so only clients *reading* the response field see null. Clients (including many OpenAI-SDK-compatible libraries, many tutorials, and older vLLM docs) still read `reasoning_content` off the response, so they see null.

**Fix.**
- Update client to read `.reasoning`. `curl ... | jq '.choices[0].message.reasoning'`.
- If you can't change the client, pin vLLM below v0.16.0, where the response still carried `reasoning_content`.
- There is no `--include-reasoning-content` flag. The request field `include_reasoning` (default `true`) controls whether `reasoning` is returned at all.

**Do not echo both names back (Rust frontend, through v0.33.x).** With `VLLM_USE_RUST_FRONTEND=1`, an assistant message in `messages` that carries both `reasoning` and `reasoning_content` is rejected: `400 … duplicate field \`reasoning\``, and every later turn fails too because the message stays in history. The Python frontend accepts both (non-null `reasoning` wins). Send one key, or strip `reasoning_content` in the client; fixed in v0.34.0 ([#63137](https://github.com/vllm-project/vllm/pull/63137)).

**Takeaway.** When someone asks "why is reasoning_content null" — before diving into parser debugging, first run `jq '.choices[0].message | keys'` to see what fields actually exist. If `reasoning` is there, the parser ran fine and this is purely a client-side name mismatch.

## Bonus: `include_reasoning=False` does not disable the parser

Setting `include_reasoning: false` on the request null-ifies the `reasoning` field in the response, but `extract_reasoning` / `extract_reasoning_streaming` still run. This matters because:
- The tool parser still receives the *post-reasoning* content (not the full output).
- Structured output does **not** wait for `is_reasoning_end`: `resolve_reasoning_ended` returns `True`, so the grammar applies from token 0 and constrains the reasoning too.

So `include_reasoning: false` is a display-only toggle, not a performance win.

## Bonus: continued answer returned as reasoning (`continue_final_message`)

**Repro.** Thinking-on parser, request with `continue_final_message: true` whose final assistant message already contains the closed `<think>…</think>` block.

**Symptom.** Non-streaming returns the continuation in `reasoning` with `content: null`; `usage` counts every generated token as a reasoning token (streaming too). Streaming content is correct.

**Fix.** Upgrade to v0.33.0 ([#61857](https://github.com/vllm-project/vllm/pull/61857)) for adapter-path parsers that declare turn boundaries — the GLM family (`glm45`, `glm47`, `ling3`) and the Qwen3 family (`qwen3`, `mimo`, `minicpmv`, `nemotron_v3`, `granite_thinking_parser`, `step3p5`, `seed_oss`, and `zaya` from v0.34.0) — or to v0.34.0 for `deepseek_v41` ([#62729](https://github.com/vllm-project/vllm/pull/62729)). Not covered: `deepseek_v4`, `kimi_k2`, `minimax_m2` (no turn boundaries) and every legacy `ReasoningParser`, whose `set_prompt_token_ids` is a no-op — in a custom parser, override it and start in content when `is_reasoning_end(prompt_token_ids)` is true for the current turn.

## Bonus: streamed answer loses the text right after `</think>` (through v0.31.x)

**Repro.** Adapter-path reasoning parser (e.g. `qwen3`) with **no** `--tool-call-parser`, streaming, and a delta that carries several tokens around `</think>` (`--stream-interval 2`, speculative decoding).

**Symptom.** Non-streaming returns `"\n\n<b>hello</b>"`, streaming returns `"<b>hello</b>"` — text the engine held back at the reasoning boundary is dropped.

**Fix.** Upgrade to v0.32.0 ([#58911](https://github.com/vllm-project/vllm/pull/58911) emits it as content), or configure a tool parser, which already received the held-back text.

## Bonus: special tokens in `content` on adapter-path parsers (open at v0.35.0)

**Repro.** Adapter-path parser (reported on `qwen3` with `chat_template_kwargs={"enable_thinking": false}`) and a generation that continues past the end-of-turn token (`ignore_eos: true`, or a model that keeps sampling after `<|im_end|>`).

**Symptom.** `content` contains the text of special tokens (`<|im_end|>`, `<|endoftext|>`), streaming and non-streaming, even with `skip_special_tokens: true`. The same request without `--reasoning-parser` is clean.

**Cause.** `ParserEngine.adjust_request` sets `request.skip_special_tokens = False` for every request, over an explicit `true`; with thinking off, `qwen3` returns the output unchanged, so nothing removes them.

**Fix.** Leave `ignore_eos` off, or strip the special-token strings client-side. No fix in a release ([#70373](https://github.com/vllm-project/vllm/issues/70373); PR [#70405](https://github.com/vllm-project/vllm/pull/70405) open).

## Bonus: `force_nonempty_content` ignored when set server-wide (open at v0.35.0)

**Symptom.** `nemotron_v3` and `granite_thinking_parser`: with `--default-chat-template-kwargs '{"force_nonempty_content": true}'`, a reasoning block cut by `max_tokens` still returns `content: null` and the whole trace in `reasoning`. The same flag in the request's `chat_template_kwargs` swaps the fields.

**Cause.** `NemotronV3Parser._should_force_content` reads only `request.chat_template_kwargs`, while `enable_thinking` is read from the merged server-plus-request kwargs at construction.

**Fix.** Send `force_nonempty_content` in every request's `chat_template_kwargs` ([#70398](https://github.com/vllm-project/vllm/issues/70398)).

## Bonus: `ernie45` streaming leaks `<response>` tags (open at v0.35.0)

**Symptom.** `stream: true` returns `<response>…</response>` raw in `content` after `</think>`, because the serving layer stops calling the reasoning parser once reasoning has ended; non-streaming strips the tags. When `</think>`, `<response>` and `</response>` arrive in one delta (speculative decoding, MTP), a `</response` stub remains.

**Fix.** Use `stream: false`, or strip the tags client-side ([#72305](https://github.com/vllm-project/vllm/issues/72305), reported on v0.32.0; `ernie45_reasoning_parser.py` is unchanged at v0.35.0).
