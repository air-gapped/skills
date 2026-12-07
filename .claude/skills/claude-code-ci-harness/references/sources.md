Freshened: 2026-12-07

# Sources

External references backing this skill's claims. Freshen mode probes every row.

| Ref | URL | Pinned / notes |
|---|---|---|
| Claude Code environment variables (`ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN` → Bearer, `ANTHROPIC_API_KEY` → X-Api-Key, `CLAUDE_CODE_OAUTH_TOKEN`, `CLAUDE_CODE_DISABLE_1M_CONTEXT`, `ENABLE_TOOL_SEARCH` — `false` loads all tools upfront, telemetry vars, `CLAUDE_CONFIG_DIR`, `CLAUDE_CODE_SKIP_PROMPT_HISTORY`) | https://code.claude.com/docs/en/env-vars | — |
| Claude Code CLI reference (`--safe-mode`, `--strict-mcp-config`, `--no-session-persistence`, `--permission-mode dontAsk`, `--disable-slash-commands`, `--tools`, `--no-chrome`, `--bare` — never reads OAuth, `--restricted`, `setup-token`) — also checked via `claude --help`; docs: Glob and Grep are off by default on Linux/macOS unless named in `--tools`; `--bare` tool set is Bash, read, edit; `--tools` takes one value (2.1.333) | https://code.claude.com/docs/en/cli-reference | claude 2.1.337 |
| Claude Code changelog 2.1.221–2.1.337 (npm latest 2.1.337, stable 2.1.332): `--bare` added 2.1.81, MCP-only-named 2.1.286, `/login` fix 2.1.288; `--restricted` 2.1.248; `-p` default auto mode 2.1.285, reverted to `default` 2.1.302; 1M window behind a custom base URL for models that have one 2.1.285; `CLAUDE_CODE_OAUTH_TOKEN` headless 401 fix 2.1.225; tool search on by default behind a custom base URL 2.1.304, retried without it after a 400/422 from 2.1.305; unrecognized model ID assumed 1M window 2.1.323, `CLAUDE_CODE_MAX_CONTEXT_TOKENS` for it 2.1.324; `--tools` multi-value launch stop 2.1.333, bare `*` fix 2.1.337 | https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md | claude 2.1.337 |
| Claude Code headless mode (stream-json `system/init` with `tools` and `model`, final `result` event, `--include-partial-messages` → `stream_event`) | https://code.claude.com/docs/en/headless | — |
| Claude Code permissions (deny → ask → allow order; `dontAsk` auto-denies every call that would prompt) | https://code.claude.com/docs/en/permissions | — |
| Claude Code LLM gateway guidance ("doesn't support routing Claude Code to non-Claude models through any gateway") | https://code.claude.com/docs/en/llm-gateway | — |
| Local execution evidence: `claude --help`; `tests/test-offline.sh`; live smoke through a Messages-compatible gateway — 400 "Deferred custom tools are only supported on Anthropic models" with `result.subtype=success`, `is_error=true` until `ENABLE_TOOL_SEARCH=false`, then pass; planted-leak reproduction of `scan-token-leakage.sh` | n/a (local run) | claude 2.1.304; not re-run on 2.1.337 (no live endpoint). 2.1.337 live `system/init` with the runner's space-separated `--tools Read Glob` and with `Read,Glob` both list exactly `Glob`,`Read`, and an unknown model name prints the 1m-window notice; `--bare`/`--restricted` tool lists not reproduced: docs only |
