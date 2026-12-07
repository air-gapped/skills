# Known Gaps

| Symptom | Cause | Check |
|---|---|---|
| `No such tool available: X` although `--tools` lists it, or `Glob`/`Grep` missing from `system/init` | `--bare` was added, or `--tools` does not name the tool (`Glob` and `Grep` are off by default on Linux and macOS) | Remove `--bare`. Name the tool in `--tools`. Check the `tools` array in `system/init`. |
| 401 in subscription mode | The `setup-token` token expired or was revoked | Regenerate it with `claude setup-token` outside the agent session. |
| 401/403 from an endpoint | Wrong `--token-var`, or the endpoint expects `X-Api-Key` | Check the key name. Retry with `--x-api-key`. |
| `400 Deferred custom tools are only supported on Anthropic models` (`result.is_error=true`) | Tool search was on, so tools went out with `defer_loading`. From 2.1.305 Claude Code retries a 400/422 without tool search, so the error surfaces only when the retry fails too | Keep `ENABLE_TOOL_SEARCH=false` in the runner's endpoint env: the first request is then never rejected. |
| `model not found` | The served name does not match `--model` | Compare `system/init.model` with the endpoint's model list. |
| No events at all | The endpoint is unreachable, or auth was rejected before streaming | `curl` the model list with the same auth header. |
| The gateway rejects prompts near 200K tokens | Behind `ANTHROPIC_BASE_URL`, a model with a 1M window gets it, and from 2.1.323 so does any model ID Claude Code does not recognize (the notice says it assumes a context window of 1m tokens) | Add `CLAUDE_CODE_DISABLE_1M_CONTEXT=1` to the runner's `env -i` list. For an unrecognized ID without `[1m]`, `CLAUDE_CODE_MAX_CONTEXT_TOKENS=N` (2.1.324+) sets the real window. |
| The model repeats the same tool call | The tool error does not steer the model, or the argument schema is wrong | Read the `tool_result` the model received. |
| `result.subtype=error_during_execution` with `stop_reason=tool_use` | The stream ended in the middle of a tool call | Inspect the partial input JSON in the last `assistant` event. |
| Tool arguments arrive as `{}` | The server's chat template drops `tojson(arguments)` | Run the same prompt on a second endpoint to tell server from CLI. |

## Limits

- Exit status is not evidence. Assert on `result.subtype`, `result.is_error` and the error events. An API error ends with `subtype=success` and `is_error=true`.
- The runner does not capture raw HTTP bodies. For wire-level evidence, use the endpoint's server log.
- Record `claude --version` with every CI result. The `stream-json` fields change between releases.
