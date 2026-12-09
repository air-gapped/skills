# Streaming pitfalls (navigation)

Cross-parser footguns. For each, the remedy is to **go read the cited file or run the cited command** — don't trust a paraphrase.

## The `prev_tool_call_arr` flush contract

**Read**: `vllm/tool_parsers/abstract_tool_parser.py` — `get_remaining_unstreamed_args()`; its caller `vllm/parser/abstract_parser.py` — grep `_append_unstreamed_tool_args`. Serving (`chat_completion/serving.py`) no longer touches either field.

At stream end the parser layer takes `prev_tool_call_arr[-1]["arguments"]`, strips the prefix already in `streamed_args_for_tool[-1]`, and appends the remainder to the final delta's last tool call. Implications for every custom parser:

- `prev_tool_call_arr[-1]["arguments"]` must reflect the full accumulated args at stream end.
- Every argument fragment emitted for tool `i` must also be appended to `streamed_args_for_tool[i]`. A missed append → the end-of-stream flush re-sends argument text the client already has; an entry that is not a prefix of the full args → the tail is dropped (no error).
- The tail is appended only when the final delta itself carries `tool_calls`.
- `finish_reason="tool_calls"` fires iff some streamed delta carried `tool_calls` (serving's `tools_streamed`) and, v0.31.0+, the engine stopped on `stop`; a `max_tokens` cut keeps `length`. The `= [{"arguments": {}}]` HACK several parsers carry no longer affects it.

## Top production footguns

1. **Full-width vs ASCII punctuation.** DeepSeek V3/V3.1/V3.2 and Step-3 use `｜` (U+FF5C) and `▁` (U+2581) — not ASCII `|` / `_`. Grep the Jinja template for bytes:
   ```bash
   python3 -c "import sys; b=open(sys.argv[1],'rb').read(); \
     print('U+FF5C:', b.count('｜'.encode())); print('U+2581:', b.count('▁'.encode())); \
     print('ASCII |:', b.count(b'|')); print('ASCII _:', b.count(b'_'))" <template>
   ```

2. **`skip_special_tokens=False` requirement.** Parsers whose sentinels are special tokens must override `adjust_request`. Check:
   ```bash
   grep -l "skip_special_tokens" vllm/tool_parsers/
   ```

3. **Sentinel-in-vocab check.** v0.32.0+: `vllm serve` fails at startup with `--tool-call-parser X cannot be used with the tokenizer of '<model>'` when the tokenizer lacks the parser's sentinels. Before v0.32.0 the server came up and every chat request returned 500.

4. **Empty-args stalls.** DeepSeek V3/V3.1 need `"}` literally in `delta_text` to close. Different parsers handle `{}` differently. Read the specific parser's close-path.

5. **Parallel calls support varies.** Only some parsers handle multiple tool calls in streaming. Grep the parser file for `current_tool_id > 0` to see rejection behavior.

6. **Pythonic re-parse is O(n²).** `pythonic`/`llama4_pythonic`/`olmo3` re-`ast.parse` the whole buffer per delta. Long arg strings spike TTFT. Before v0.33.0 the engine parsers for `glm45`/`glm47`, `gemma4`, `qwen3_coder`/`qwen3_xml` and `minimax_m2` also re-converted the whole argument per chunk — seconds of parser CPU for one 10 KB+ argument (a file-write tool). Fix: upgrade to v0.33.0, where argument values stream incrementally. v0.35.0 also makes the GLM-4.7 argument scan and the engine's incremental lexer linear-time, and `kimi_k3` streams string arguments instead of emitting each call whole.

7. **Apostrophe bug in `compute_tool_delta`.** Naive `'`→`"` substitution. Strings containing `'` (e.g. `"it's"`) corrupt. Check `vllm/tool_parsers/utils.py` before relying on this helper.

8. **Non-streaming parsers.** `phi4_mini_json.extract_tool_calls_streaming` returns `None` unconditionally. `openai` raises `NotImplementedError` — Harmony goes through `HarmonyParser` (`vllm/parser/harmony.py`) instead.

9. **Stream-interval > 1 regressions.** Several parsers have had fixes for `--stream-interval > 1`. If setting that flag, grep the merged PRs:
   ```bash
   gh search prs --repo vllm-project/vllm "stream-interval tool parser" --state merged --limit 20
   ```

10. **Serving calls `parser.parse_delta(...)` on a unified `Parser`.** A plugin `ToolParser` is wrapped by `DelegatingParser`; a new in-tree parser is written as a `Parser` in `vllm/parser/` (v0.32.0+). Neither carries the HACK pattern older parsers still do.

11. **Non-streaming now matches streaming on truncated tool-call markup (v0.30.0+).** For engine-based parsers, `DelegatingParser._extract_tool_calls` (`vllm/parser/abstract_parser.py`) drops incomplete tool-call markup (e.g. a `<tool_call>` opener truncated by `max_tokens` or a stop string) from the non-streaming response, same as streaming already did — instead of returning it as raw content ([#47562](https://github.com/vllm-project/vllm/pull/47562)). Legacy (non-engine) parsers are unchanged: they still return the raw truncated markup as content in non-streaming.

## Known issues on v0.35.0 (as of 2026-12-09)

- **`deepseek_v3` streaming truncates the last argument** ([#72484](https://github.com/vllm-project/vllm/issues/72484)): when the argument tail and `<｜tool▁call▁end｜>` arrive in one multi-token delta (`--stream-interval` > 1, MTP / speculative decoding), the close branch keeps text only up to a literal `"}`; pretty-printed JSON (`"\n}`) or a non-string last value (`3}`) loses its tail and the client gets invalid JSON. Non-streaming is correct. `deepseek_v31` has the same `rindex('"}')` code, not verified. State: open; fix [PR #72536](https://github.com/vllm-project/vllm/pull/72536) open; the parser file is identical at the v0.35.0 tag.
- **`poolside_v1` non-streaming wipes arguments to `{}`** ([#72306](https://github.com/vllm-project/vllm/issues/72306)) when a string `<arg_value>` contains `</tool_call>` (code or shell commands that mention it); HTTP 200, no error. Streaming is correct. State: open; fix [PR #72324](https://github.com/vllm-project/vllm/pull/72324) open; the parser file is identical at the v0.35.0 tag.
- **A closing sentinel inside a string argument ends the call early in `dots` and `granite4`** ([#73102](https://github.com/vllm-project/vllm/issues/73102), [#73103](https://github.com/vllm-project/vllm/issues/73103)): an argument containing the literal `</dots_function_call>` (`dots`) or `</tool_call>` (`granite4`) is cut at the inner tag. Non-streaming returns the raw markup as `content` with no `tool_calls`; streaming emits the tail plus the outer closing tag as `content` and drops the call. `granite4` also assigns `self.start_in_tc` where `self.in_tc` is meant (same-chunk start and end). Same class as the `poolside_v1` item; workaround is to keep such text out of arguments or use another parser. State: open; fixes [PR #73164](https://github.com/vllm-project/vllm/pull/73164) and [PR #73122](https://github.com/vllm-project/vllm/pull/73122) open; both parser files carry the cited code at the v0.35.0 tag.
- **Responses API custom tools leak the `{"input": …}` shim** ([#72315](https://github.com/vllm-project/vllm/issues/72315)): non-Harmony `/v1/responses` with a `{"type": "custom"}` tool (e.g. Codex `apply_patch`) that stops at `max_output_tokens` mid-call streams the internal JSON wrapper as the tool input. State: open; fix [PR #72392](https://github.com/vllm-project/vllm/pull/72392) open and applies cleanly to the v0.35.0 tag.

## Reasoning-parser pairing

Several tool parsers gate on a reasoning-end sentinel. The canonical list is in `SKILL.md`. Verify by grepping:

```bash
grep -l "is_reasoning_end\|</think>\|</seed:think>" vllm/tool_parsers/
```

## Diagnostic flow

The canonical step-by-step playbook lives in `SKILL.md` ("Diagnostic playbook"). Don't duplicate it here — the streaming-specific footguns above feed steps 5–9 of that playbook (streaming support, `finish_reason`/`prev_tool_call_arr`, template-vs-parser isolation, version-vs-fix-PR checks).

## When to recommend vs not

- **Recommend reading the source** over copying guidance from this skill whenever the operator's question is about specific parser behavior.
- **Recommend upgrading** when a specific issue is referenced — verify its status first (`gh issue view N --repo vllm-project/vllm`).
- **Recommend the plugin path** over upstreaming for private / single-consumer formats (per `AGENTS.md` fail-closed policy).
