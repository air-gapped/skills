# Claude Code, Codex, OpenCode and Pi in a sandbox (0.1.x)

How to run each of the four agent CLIs inside an OpenShell sandbox: which credential, which
provider, which host, which settings, and the traps found by running them. Verified with
OpenShell 0.1.13, Claude Code 2.1.348, Codex 0.177.4, OpenCode 2.5.1 and Pi 1.10.0
(2026-12). Newer versions may differ: check with the smoke test at the end. Each claim is
marked **lab** (seen in our own runs) or cited to the vendor's docs or source, read 2026-12-17
against Claude Code 2.1.350, Codex 0.178.0, OpenCode 2.5.1 and Pi 1.10.0. Where they disagree,
both are given.

Terms: **provider** = a credential the gateway stores; the sandbox sees only a placeholder,
which the proxy swaps for the real value on matching requests (`providers-and-policy.md`).
**Profile** = the provider type: credentials, their placement, endpoints and binaries.

## Contents

- One image or one per agent
- The four agents at a glance
- Claude Code
- Codex
- OpenCode
- Pi
- Smoke test for every agent
- Patterns for three uses

## One image or one per agent

**Verdict: one image with all four agents**, as an operational choice, not a security
boundary. Reasons and limits:

- What an agent can reach is decided by the network policy and the providers attached to the
  sandbox, not by the binaries in the image. Attach only the agent's own provider: a CLI whose
  provider is not attached has no rule for that host under a deny-all policy.
- Inside one sandbox the binary list does **not** fence a credential. Static placeholder
  resolution is endpoint-scoped; binary-scoped injection is a roadmap item ([profiles][u-prof]).
  Any binary another rule admits to the same endpoint gets the credential too, and processes a
  listed binary starts inherit its rules ([network rules][u-net]). Review the effective policy
  of the whole sandbox and test unrelated binaries against each credentialed host, in one image
  or many.
- One build, one test, one scan, one tag to roll out. In a measured build the four agents
  took about 1 GB of 1.8 GB; per-agent images would each still carry the shared rest (OS, git,
  language runtimes, project tools).
- A launcher can switch the agent of a project by one setting, with no new image.

**Upstream differs:** the Agent Sandbox Claude Code example and other public setups build one
image per agent ([agent-sandbox example][u-asex]). That is the simpler default when the
sandbox attaches every provider; our verdict rests on attaching only the agent's own provider.

Build one image per agent instead when a security review requires the smallest possible
surface per workload, when the agents need conflicting runtimes, or when they must be
updated on different schedules.

## The four agents at a glance

| | Claude Code | Codex | OpenCode | Pi |
|---|---|---|---|---|
| Billing in the tested setup | Claude subscription | ChatGPT subscription | OpenCode Go subscription | Any OpenAI-compatible endpoint (an LLM proxy) |
| Credential env var (placeholder) | `CLAUDE_CODE_OAUTH_TOKEN` | `CODEX_AUTH_ACCESS_TOKEN` | `OPENCODE_API_KEY` | your choice, e.g. `LITELLM_API_KEY` |
| Placement | bearer, `authorization` | bearer, `authorization` | bearer, `authorization` | bearer, `authorization` |
| Host | `api.anthropic.com:443` | `chatgpt.com:443` | `opencode.ai:443` | the proxy's host |
| Refresh | none (token lasts one year) | gateway refreshes (`oauth2_refresh_token`) | none | none |
| Seeded file in the image | `~/.claude.json` onboarding | `~/.codex/auth.json` from the placeholder | `opencode.json` (model) | `~/.pi/agent/models.json` |
| Model check (tested form) | `claude -p '<ask>'` | `codex exec --skip-git-repo-check '<ask>'` | `opencode run --model opencode-go/<model> '<ask>'` | `pi --provider <name> --model <id> -p '<ask>'` |

These are the custom profiles we tested. For every one: `protocol: rest` with `access` or
L7 `rules`, `enforcement: enforce`, `binaries` = the real path of that CLI (`readlink -f`), and nothing else on that
host. Upstream's stock profiles also list optional hosts (telemetry and error reporting for
Claude Code; `auth.openai.com` and an experiments host for Codex) ([claude-code.yaml][u-ccy],
[codex.yaml][u-codex]); with the switches below those are not needed.

## Claude Code

- Credential: `claude setup-token` (one year, no refresh), made by the subscription owner and
  passed to `provider create --credential CLAUDE_CODE_OAUTH_TOKEN` without printing it.
- Profile: the custom subscription profile in `moving-an-agent-into-a-sandbox.md` step 5
  (bearer, `api.anthropic.com`). A Console API key uses the stock `claude-code` profile
  instead (`ANTHROPIC_API_KEY` as `x-api-key`).
- Settings that cut its non-essential traffic: `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`,
  `DISABLE_AUTOUPDATER=1`, `DISABLE_TELEMETRY=1`, `DISABLE_ERROR_REPORTING=1` ([env vars][a-env],
  [dev containers][a-dc]). They are switches, not an egress policy: the sandbox policy limits
  the hosts. The network docs also list claude.ai for account login ([network][a-net]); **lab**:
  a run on a `setup-token` token needed only `api.anthropic.com`.
- Seeding `hasCompletedOnboarding` in `~/.claude.json` skips the first-run screens (**lab**; not
  a documented interface, so check it after each upgrade). Default model and permission mode go
  in managed settings, `/etc/claude-code/managed-settings.json` on Linux (`model`,
  `permissions.defaultMode`, `permissions.disableBypassPermissionsMode: "disable"`;
  [settings reference][a-set]).
- Headless `claude -p` can run the checkout's project hooks and connect its MCP servers without
  a trust prompt ([headless][a-hl]): an agent working on an untrusted repo should start with
  those reviewed or disabled. `setup-token` sessions cannot use Remote Control or claude.ai
  connectors ([authentication][a-auth]).
- Traps: `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, `apiKeyHelper` and the
  Bedrock/Vertex/Foundry switches outrank the OAuth token; `--bare` ignores it
  ([authentication][a-auth], [headless][a-hl]). Template env
  may not reach SSH shells: write per-sandbox values into the shell profile.

## Codex

- Credential: a ChatGPT login made outside the sandbox (`codex login --device-auth` in a
  private, temporary `CODEX_HOME`, file store), whose access token goes into the provider and
  whose refresh token goes into the gateway's refresh configuration. The profile must declare
  the refresh (`refresh.strategy: oauth2_refresh_token`, `refresh.token_url:
  https://auth.openai.com/oauth/token`); refresh configuration cannot set the token URL
  ([profiles][u-prof]; the stock `codex.yaml` has no such block). Then
  `provider refresh configure <name> --credential-key CODEX_AUTH_ACCESS_TOKEN --strategy
  oauth2-refresh-token --material client_id=<Codex OAuth client id> --secret-material-env
  refresh_token=<VAR>`, `provider refresh rotate <name>`, and `provider refresh status
  <name>` to confirm. Check one automatic refresh across an expiry before relying on it. The gateway talks to
  `auth.openai.com`; the sandbox does not (**lab**, following OpenShell's
  `examples/codex-app-server`). Never let two refreshers use the same login: a reused refresh
  token can end the session ([CI auth][c-ci], [manager.rs][c-man]). Codex's own documented
  ways to run unattended differ: write the refreshed `auth.json` back after each run, with one
  owner at a time ([CI auth][c-ci]), or let a host app refresh through the app-server
  external-auth API ([app server][c-app]). The gateway refresh replaces both.
- Inside the sandbox: a seeder writes `~/.codex/auth.json` (mode 600, never overwriting) with
  `auth_mode: chatgptAuthTokens`, the access placeholder, an empty refresh token and a
  locally made, unsigned stand-in ID token. This seeder is a **lab** workaround for the Codex
  version tested, not a documented Codex interface; recheck it on every Codex upgrade. Point
  `CODEX_HOME` at a directory only the seeder writes. OpenShell's JWT-shaped placeholder
  aliases are an option for clients that parse token claims ([overview][u-pov]).
- **Account id trap.** Codex compares `tokens.account_id` with the workspace list the server
  returns and rejects zero or several matches ([workspace_routing.rs][c-route]). A placeholder
  never matches: `selected workspace missing from routing discovery`. Two ways out:
  - **Upstream's way:** give Codex the **real** account id. Codex's external-auth API expects
    the host to supply it with the access token ([app server][c-app]), and OpenShell's own
    Codex harness requires a literal `CODEX_ACCOUNT_ID` ([prepare-auth.sh][u-gator]). It is an identifier,
    not a credential, so a launcher can write it into `auth.json` as plain metadata. Prefer
    this; it is required for a login with several workspaces.
  - **Lab:** leave `account_id` out of `auth.json`. Codex then skips the lookup, and a login
    with one workspace answered from a sandbox. No document promises this; recheck it after
    each Codex upgrade.
- **Placement trap.** Every header the provider fills needs `auth_style` and `header_name` in
  the profile. An account-id header without a placement is refused with 403
  `credential_placement_mismatch`.
- System config: `analytics.enabled = false` in `/etc/codex/config.toml` (requirements have no
  analytics section); `check_for_update_on_startup = false`, `feedback.enabled = false` and
  `otel.metrics_exporter = "none"` in `/etc/codex/requirements.toml`, which users cannot
  override ([config reference][c-cfg], [config_requirements.rs][c-req]). Turning analytics off
  alone does not stop an explicitly configured OTLP metrics exporter.
- `codex exec` runs read-only by default; writing needs `--sandbox workspace-write` and an
  approval policy ([sandbox][c-sbx], [non-interactive][c-exec]). Managed requirements can
  limit both. **Lab:** inside an OpenShell sandbox Codex's own sandbox printed a bubblewrap
  warning; the OpenShell sandbox stays the outer wall.
- **Network:** Codex needs HTTPS to `chatgpt.com`, paths `/backend-api/codex/**`. It first
  tries a WebSocket upgrade to the responses path; a `rest` endpoint refuses it (403
  `unsupported_l7_protocol`) and Codex falls back to HTTPS for the rest of the session with the
  same answers, losing only the WebSocket prewarm and connection reuse ([client.rs][c-client],
  [responses_retry.rs][c-retry]). OpenAI's network guide lists `wss://chatgpt.com/` for Codex
  ([network recommendations][oai-net]), but leave the upgrade denied: **lab** on 0.1.13, a
  `protocol: websocket` endpoint beside the `rest` endpoint on the same host is refused, and
  allowing the upgrade means giving up L7 inspection of the whole host. Upstream reports a case
  where the fallback did not save the run (#6408): judge the run by its final answer, not by
  the absence of the warning.
- Each denied upgrade also puts `Boundary gRPC exchange failed` warnings in the sandbox's
  boundary log, in bursts of 1–3 within milliseconds (**lab**). Ignore them when the run
  answered; the log line drops the error text (#6318, fix #6482 open).
- Turn plugins off: `[features] plugins = false` in `/etc/codex/config.toml` (default on,
  [features][c-feat]). With plugins on, Codex requests plugin bundles from
  `*.oaiusercontent.com`, which no profile allows (#4885); **lab:** turning plugins off took
  the denied requests per start from 21 to 0 with no loss for tasks. Do this instead of
  allowing the host.
- `codex exec` prints the prompt on stderr and the final answer on stdout
  ([exec output][c-out]): a check on the combined streams that greps for a word from the
  prompt passes with no answer (see the smoke test). Read stdout only, or use `-o`/`--json`.

## OpenCode

- Credential: an OpenCode Go key, typed by its owner at a hidden prompt and passed to
  `provider create --credential OPENCODE_API_KEY`. Keys belong to one workspace; for
  automation OpenCode recommends a service-account key with its own usage and budget
  ([console API][o-api]).
- Endpoints: `opencode.ai`, paths `/inference/go/**` (model calls; OpenAI-compatible base
  `https://opencode.ai/inference/go/openai/v1`; [Go][o-go]) **and** `/zen/go/**` (OpenCode
  2.5.1 reads usage at `/zen/go/v1/usage` with GET, [usage-limits.ts][o-usage]; the public
  docs show `/inference/go/v1/usage`). **Lab:** without `/zen/go` the client failed. The source
  needs only `GET /zen/go/v1/usage`; allow that one route (our wider `/zen/go/**` with POST
  was more than needed; the narrow rule is not yet tested).
- Settings: global `opencode.json` with `"update": "disable"` (update checks are read from the
  global config, [config][o-cfg]) and `"model": "opencode-go/<model>"`; env
  `OPENCODE_DISABLE_AUTOUPDATE=1`, `OPENCODE_DISABLE_MODELS_FETCH=1` set before OpenCode starts;
  leave `OTEL_EXPORTER_OTLP_ENDPOINT` unset ([updater.ts][o-upd], [server-process.ts][o-srv]).
  For scripts: `opencode run --format json`; `--standalone` for a private server ([CLI][o-cli]).
- Traps: free model variants carry their own data terms, some allowing training
  ([Go privacy][o-go]); check the terms of the exact model before using it for work.
- **Lab vs docs, region:** the Go docs say some models (DeepSeek V4.1 Flash 1214 among them)
  need the workspace region set to Global, and that Europe & United States is the default
  ([Go][o-go]). **Lab:** a workspace left on Europe & United States got answers from that model.
  Read the saved workspace policy and the model's current terms before relying on either.
- **Lab:** with only the `opencode-go` provider configured, `opencode models` failed until the
  key variable was set (a placeholder is enough). OpenCode can list public models without a
  key ([opencode.ts][o-prov]), so this depends on the setup.
- **Lab:** a script that checked a key against `opencode.ai` with Python's default User-Agent got
  403 from the CDN before the API saw the key; a named User-Agent fixed it. Not documented
  upstream; the docs give 401 for a bad key and 403 for an ineligible one ([Go][o-go]).

## Pi

- Pi documents OpenShell itself: `openshell sandbox create --name pi-sandbox --from pi -- pi`,
  with inference routed through the gateway ([Pi containerization][p-cont]). The provider and
  `models.json` route below is the alternative when Pi talks to your own LLM proxy.
- Pi reads `~/.pi/agent/models.json`, and `apiKey: "$VAR"` there is read from the environment
  at run time ([models][p-models]), so the file holds no secret and the variable holds the
  placeholder. `models.json` also accepts values starting with `!` that run a command: treat
  the file as code and bake it read-only.

```json
{"providers": {"proxy": {"baseUrl": "https://llm-proxy.example.internal/v1",
  "api": "openai-completions", "apiKey": "$LLM_PROXY_KEY",
  "models": [{"id": "<model id>"}]}}}
```

- Profile: bearer on the proxy host, L7 rule `POST /v1/chat/completions` (a static `models.json`
  needs no model listing; we also allowed `GET /v1/models`), binary = the process that opens
  the socket. **Lab:** Pi's own launcher path worked; OpenShell's Pi tutorial lists the Node
  binary instead ([Pi tutorial][u-pitut]): check which one connects in your build. An in-cluster
  proxy needs its exact FQDN; `allowed_ips` there is optional pinning ([schema][u-schema]).
- Give Pi its own proxy key, limited to the models it may use; do not reuse a broader key.
- `PI_OFFLINE=1` stops version and model-catalog checks (`PI_SKIP_VERSION_CHECK=1` alone
  does not stop the catalog; [environment][p-env]). Offline, Pi also skips downloading `fd`
  and `rg` and runs without them ([tools-manager.ts][p-tools]): bake both into the image.
- Unattended runs: `pi -p` with `--no-session --no-extensions --no-mcp` and a narrow
  `--tools` list ([CLI][p-cli], [security][p-sec]).

## Smoke test for every agent

**Lab procedure** (no vendor publishes one for sandboxes).

One script per agent kind: a throwaway sandbox with only that agent's provider, one prompt,
then delete. Ask for a value that is not in the prompt, for example "Reply with only the
product of 6 and 7, written in digits, then the letters OK, no space", and expect `42OK`.
Agents that echo the prompt cannot pass by accident. Run it after every image or provider
change; it takes seconds.

## Patterns for three uses

### Repo work

- A launcher starts N sandboxes per project from one template. Each clones the repo, works on
  its own branch (`agent/<name>`), and pushes through a git provider whose token has the
  lowest role that can push a branch and an expiry date. The default branch is protected
  above that role; a person or a reviewing agent merges.
- Dependencies are installed in a separate setup step that has no model, git-write, chat or
  cluster credentials: a lockfile picks versions but install scripts still run code, and a
  package manager's children inherit its network rules. Use `npm ci --ignore-scripts` where the
  project allows; allow the package index for the package manager's binary only, and remove
  that rule before the agent starts.
- Each agent reports to a chat channel of its project through its own bot
  (`moving-an-agent-into-a-sandbox.md` step 6a).

### Continuous monitoring

- Keep the loop deterministic and outside the sandbox: a scheduled workload collects data with
  a read-only identity. A sandboxed agent runs only for the step that needs judgment, with
  read-only access of its own (a bound ServiceAccount token, Secrets and exec denied).
- Alerts go through a route outside the watched platform, and the watcher has a heartbeat
  checked from outside (step 0 of `moving-an-agent-into-a-sandbox.md`).
- Start in shadow mode beside the old setup; cut over on numbers (step 10).

### Agents that help web services

- The web service is a plain workload. It starts or reuses sandboxes through the gateway with
  a client-credentials identity of its own (`auth.md`), never a person's login.
- Treat the request text as untrusted input: the sandbox gets only the narrow API the task
  needs (one provider, L7 rules for the exact routes), no write credentials it does not need,
  and the agent's own permission system is set to restrict (see step 7 of
  `moving-an-agent-into-a-sandbox.md`; Pi and OpenCode allow most actions by default).
- One sandbox per task or per tenant, deleted after use or after an idle time; results come
  back as output the service checks, not as side effects the agent makes directly.
- This pattern combines pieces verified above; it was not run end to end as one system.

## Sources (read 2026-12-17)

Issue numbers refer to https://github.com/ai-openshell/openshell/issues.

[a-auth]: https://code.claude.com/docs/en/authentication
[a-net]: https://code.claude.com/docs/en/network-config
[a-hl]: https://code.claude.com/docs/en/headless
[a-dc]: https://code.claude.com/docs/en/devcontainer
[a-env]: https://code.claude.com/docs/en/env-vars
[a-set]: https://code.claude.com/docs/en/settings-reference
[c-ci]: https://learn.chatgpt.com/docs/auth/ci-cd-auth
[c-app]: https://developers.openai.com/codex/app-server
[c-cfg]: https://developers.openai.com/codex/config-reference
[c-sbx]: https://developers.openai.com/codex/sandbox
[c-exec]: https://developers.openai.com/codex/noninteractive
[c-man]: https://github.com/openai/codex/blob/rust-v0.178.0/codex-rs/login/src/auth/manager.rs
[c-route]: https://github.com/openai/codex/blob/rust-v0.178.0/codex-rs/app-server/src/request_processors/account_processor/workspace_routing.rs
[c-req]: https://github.com/openai/codex/blob/rust-v0.178.0/codex-rs/config/src/config_requirements.rs
[c-client]: https://github.com/openai/codex/blob/rust-v0.178.0/codex-rs/core/src/client.rs
[c-retry]: https://github.com/openai/codex/blob/rust-v0.178.0/codex-rs/core/src/responses_retry.rs
[c-feat]: https://github.com/openai/codex/blob/rust-v0.178.0/codex-rs/features/src/lib.rs
[oai-net]: https://help.openai.com/en/articles/9247338
[c-out]: https://github.com/openai/codex/blob/rust-v0.178.0/codex-rs/exec/src/event_processor_with_human_output.rs
[o-go]: https://opencode.ai/docs/console/go/
[o-api]: https://opencode.ai/docs/console/api
[o-cfg]: https://opencode.ai/docs/config/
[o-cli]: https://opencode.ai/docs/cli/
[o-usage]: https://github.com/anomalyco/opencode/blob/v2.5.1/packages/core/src/usage-limits.ts
[o-upd]: https://github.com/anomalyco/opencode/blob/v2.5.1/packages/cli/src/services/updater.ts
[o-srv]: https://github.com/anomalyco/opencode/blob/v2.5.1/packages/cli/src/server-process.ts
[o-prov]: https://github.com/anomalyco/opencode/blob/v2.5.1/packages/core/src/plugin/provider/opencode.ts
[p-cont]: https://docs.pi.dev/latest/containerization
[p-models]: https://github.com/earendil-works/pi/blob/v1.10.0/packages/coding-agent/docs/models.md
[p-env]: https://docs.pi.dev/latest/environment-variables
[p-tools]: https://github.com/earendil-works/pi/blob/v1.10.0/packages/coding-agent/src/utils/tools-manager.ts
[p-cli]: https://docs.pi.dev/latest/cli
[p-sec]: https://docs.pi.dev/latest/security
[u-prof]: https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/providers/profiles.mdx
[u-pov]: https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/providers/overview.mdx
[u-net]: https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/policies/network-rules.mdx
[u-schema]: https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/policies/schema.mdx
[u-ccy]: https://github.com/ai-openshell/openshell/blob/v0.1.13/providers/claude-code.yaml
[u-codex]: https://github.com/ai-openshell/openshell/blob/v0.1.13/providers/codex.yaml
[u-gator]: https://github.com/ai-openshell/openshell/blob/v0.1.13/scripts/agents/runtime/harnesses/codex/prepare-auth.sh
[u-pitut]: https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/tutorials/run-pi-with-openrouter.mdx
[u-asex]: https://github.com/kubernetes-sigs/agent-sandbox/blob/v1.0.14/examples/claude-code-sandbox/README.md
