# Writing a custom `--tool-parser-plugin` (navigation)

Goal: ship as a plugin, not an upstream PR — unless the format is broadly useful.

## Read these first (in order)

1. `vllm/tool_parsers/abstract_tool_parser.py` — `ToolParser` base class + `ToolParserManager`. Everything needed to subclass is here.
2. `vllm/tool_parsers/utils.py` — helpers (`partial_json_loads`, `find_common_prefix`, `make_valid_python`, `compute_tool_delta`, `handle_single_tool`, `partial_tag_overlap`).
3. One existing parser closest to the target format:
   - JSON-in-tags → `vllm/tool_parsers/hermes_tool_parser.py`
   - JSON array in one sentinel → `vllm/tool_parsers/apertus_tool_parser.py`
   - Pythonic `[fn(a=1)]` → `vllm/tool_parsers/pythonic_tool_parser.py`
   - XML grammar → `vllm/tool_parsers/dots_tool_parser.py` (standalone `<invoke>`/`<parameter>` streaming; `step3p5_tool_parser.py` is an engine stub at v0.32.0+)
   - Harmony/channel-based → `vllm/tool_parsers/gptoss_tool_parser.py`
4. `vllm/parser/abstract_parser.py` — `DelegatingParser`, which wraps a `ToolParser` and calls `extract_tool_calls_streaming` per delta plus the end-of-stream flush. Serving only calls `parser.parse(...)` (`chat_completion/serving.py`) and `parser.parse_delta(...)` (`chat_completion/stream_processor.py` on v0.33.0+, `serving.py` before).
5. `vllm/entrypoints/common/cli_args.py` — `init_parser_plugin` (v0.33.0+) shows how `--tool-parser-plugin` loads the file; on v0.29.0–v0.32.0 grep `import_tool_parser` in `vllm/entrypoints/launchers/api_server/entry.py` and `vllm/entrypoints/launchers/launcher.py`. (`vllm/entrypoints/openai/api_server.py` became a deprecated re-export shim at v0.29.0.) Since v0.30.0, `import_plugin()` (`vllm/utils/import_utils.py`) tries `importlib.import_module(value)` first — so the flag value can be a dotted module name from an installed package, not just a file path — and only falls back to `import_from_path` on `ModuleNotFoundError` ([#45241](https://github.com/vllm-project/vllm/pull/45241)). There is no separate entry-points registry.
6. `tests/tool_parsers/common_tests.py` + `tests/tool_parsers/test_<name>_tool_parser.py` — the executable spec. Reviewers expect this harness.
7. `AGENTS.md` at repo root — duplicate-work policy, PR-description requirements. For in-tree work also `vllm/tool_parsers/AGENTS.md` and `vllm/parser/AGENTS.md` (v0.32.0+): new models go in `vllm/parser/` first; `ToolParser` stays for plugins.

## Minimum skeleton

```python
# v0.32.0-v0.33.0 module paths — copy the import block of the parser you started from
# if these fail on your version (vllm.entrypoints.openai.protocol does not exist).
# make_tool_call_id: vllm.renderers.chat_utils on v0.32.0+ (vllm.entrypoints.chat_utils
# was removed with no shim -- a plugin copied from an older parser fails to import).
from vllm.entrypoints.generate.base.protocol import (
    DeltaMessage, ExtractedToolCallInformation, FunctionCall, ToolCall,
)
from vllm.entrypoints.openai.chat_completion.protocol import ChatCompletionRequest
from vllm.tool_parsers.abstract_tool_parser import ToolParser, ToolParserManager


@ToolParserManager.register_module(["your_name"])
class YourParser(ToolParser):
    # Base class inits: prev_tool_call_arr, current_tool_id=-1,
    # current_tool_name_sent=False, streamed_args_for_tool=[].

    def adjust_request(self, request):
        # Flip if sentinels are special tokens.
        # request.skip_special_tokens = False
        return super().adjust_request(request)

    def extract_tool_calls(self, model_output, request):
        ...  # non-streaming, stateless
        return ExtractedToolCallInformation(
            tools_called=bool(...), tool_calls=[...], content=None,
        )

    def extract_tool_calls_streaming(
        self, previous_text, current_text, delta_text,
        previous_token_ids, current_token_ids, delta_token_ids, request,
    ):
        ...  # stateful; update self.prev_tool_call_arr + self.streamed_args_for_tool
        # Returns None | DeltaMessage(content=...) | DeltaMessage(tool_calls=[...])
```

Launch:

```bash
vllm serve <model> --enable-auto-tool-choice \
  --tool-call-parser your_name \
  --tool-parser-plugin /abs/path/to/your_parser.py \
  --chat-template /abs/path/to/your_template.jinja
# v0.30.0+: --tool-parser-plugin your_installed_pkg.your_module also works
# (any dotted name importlib.import_module can resolve)
```

## Checklist before shipping

- [ ] Respects `current_text == previous_text + delta_text` invariant.
- [ ] Handles multi-token deltas (scheduler may coalesce).
- [ ] `prev_tool_call_arr[-1]["arguments"]` reflects full accumulated args at stream end.
- [ ] Every emitted argument fragment is also appended to `streamed_args_for_tool[i]`, so the end-of-stream flush neither re-sends nor drops text.
- [ ] At least one returned `DeltaMessage` carries `tool_calls` when a call is parsed — otherwise streaming `finish_reason` is `stop`.
- [ ] `adjust_request` sets `skip_special_tokens=False` if sentinels are special tokens.
- [ ] `supports_required_and_named = False` if the output shape breaks guided JSON.
- [ ] Test file added at `tests/tool_parsers/test_<name>_tool_parser.py` using `common_tests.py` harness.
- [ ] Reference Jinja at `examples/tool_chat_template_<name>.jinja` if upstreaming.
- [ ] If upstreaming (v0.32.0+): rewritten as a unified `Parser` in `vllm/parser/` plus a thin adapter — `ToolParser` is legacy upstream, not the base for new in-tree parsers.

## Before upstreaming

```bash
# Duplicate-work checks per AGENTS.md
gh pr list --repo vllm-project/vllm --state open --search "<relevant-keywords>"
gh issue list --repo vllm-project/vllm --search "<relevant-keywords>"
gh search issues --repo vllm-project/vllm "tool parser <shape>" --state open
```

If the format is single-consumer (internal fine-tune), stay a plugin. The plugin path is a first-class supported extension — no fork needed.

## When NOT to write a plugin

Check first:
- Is this actually a chat-template problem? (Verify via `/v1/completions` raw-bytes inspection.)
- Does an existing parser accept a superset of the target format? (`xlam` accepts multiple, `hermes` is generic JSON-in-tags.)
- Can the fine-tune trainer emit a shape that matches an existing parser?

Most "we need a custom parser" questions are chat-template or shape-selection problems.
