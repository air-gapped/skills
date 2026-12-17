# Moving an agent into a sandbox (0.1.x)

A checklist in step order for taking an agent that runs today on a workstation or server
and running it in OpenShell. Every check tests the effect, not the config. Built from lab runs
on 0.1.13 and checked against upstream docs, examples and issues on 2026-12-17; links at the
end. Where the lab and upstream differ, both are given. Details live in the other references; this file gives the order and the traps.

Terms: **provider** = a credential the gateway stores; the sandbox env holds only a placeholder,
which the egress proxy swaps for the real value on matching requests (`providers-and-policy.md`).
**Launcher** = the script or job you write that creates, enters and removes the agent's
sandboxes (`openshell sandbox create/exec/delete`).

## Contents

- 0. Sandbox or plain workload
- 1. Inventory by a dry run
- 2. Plan every secret
- 3. Image
- 4. State and data
- 5. Model credential
- 6. Git
- 6a. Reports to a chat server
- 7. Policy and the inner wall
- 8. Gateway login for the launcher
- 9. Check by effect
- 10. Run beside the old setup, then cut over
- 11. Tear down

## 0. Sandbox or plain workload

| Part of the system | Where it goes |
|---|---|
| An LLM agent that picks commands, reads untrusted input, or holds credentials | OpenShell sandbox |
| A deterministic job (poller, collector, scheduler, report builder) with no model choosing what runs | Plain workload: Kubernetes CronJob or Deployment with a least-privilege ServiceAccount |
| A periodic job that calls an LLM through an SDK (no agent loop) | Plain workload with an API key in a Secret (a subscription token is for Claude Code, not SDK callers; step 5) |

- OpenShell has no scheduler. A periodic agent run = a CronJob (or host timer) that calls
  `openshell sandbox create … -- <agent> -p …` or `sandbox exec`, which needs a gateway
  credential (step 8).
- Split a system along this line: the deterministic part as a workload, only the agent
  steps in sandboxes.
- Anything that monitors the platform it runs on goes silent when that platform fails. Give it
  a heartbeat checked from outside the platform.

## 1. Inventory by a dry run

Run the agent unchanged in a throwaway sandbox (`sandbox create --policy <deny-all.yaml> -- <agent> …`)
with stub credentials: providers holding fake values, so each need shows up without a real
secret. Every failure is a line in the inventory. Typical failures:

| Symptom | Cause | Fix |
|---|---|---|
| Local database or state file missing | The agent reads host files; no host mounts on Kubernetes | Move state to a networked store (step 4) or bake/upload read-only data |
| `Not logged in` | Model login lived on the host | Provider (step 5) |
| Cluster or API calls carry admin rights | The host config was the operator's own login | New read-only identity (step 2) |
| A CLI that controls a desktop GUI app fails | It needs the app running on the host | Read the app's data through its sync backend or API |
| `uv`/`uvx`/`npx` not found, MCP servers absent | Launched on demand on the host | Bake them into the image |
| SSH to hosts fails | Key on the host; no SSH rule | Hand-written `protocol: tcp` rule and a scoped key, or drop the need |

## 2. Plan every secret

Write one row per credential before building anything: where it lives, which binary uses it,
which host it goes to, and how it reaches the sandbox.

| Traffic | Mechanism | Secret in the sandbox? |
|---|---|---|
| HTTPS with header, Basic, query or path auth | Provider placeholder, swapped by the proxy | No |
| HTTPS with the token in a JSON/form body | Provider plus `request_body_credential_rewrite: true` on that endpoint (`protocol: rest`, the inspected L7 kind) | No |
| Raw TCP (PostgreSQL, Redis, SSH) | No swap possible: file or env on sandbox disk | **Yes**: give it the smallest role |

- Replace broad credentials with scoped ones: a read-only cluster user (Secrets denied),
  a database role without DELETE or DDL, a repository token with the lowest role that can push
  a branch and an expiry date.
- Test a credential's rights with that credential. Authenticating proxies in front of the
  Kubernetes API may ignore `--as` impersonation and answer as the caller.
- Logins done inside the agent leave the token on the sandbox disk; prefer providers.
- Without placement metadata a credential resolves only in the `Authorization` header
  ([profiles][u-prof]; enforced since 0.1.8). Every other slot needs `auth_style` (and
  `header_name` for a header) in the profile; a placeholder in an undeclared header is refused
  with 403 `credential_placement_mismatch`, for example an account-id header beside the bearer
  token. Upstream's stock Codex profile declares that header ([codex.yaml][u-codex]); its
  app-server example does not ([example][u-cxex]). Declaring every credential explicitly is
  our house rule.
- Arbitrary provider `--config` values are not exported into the sandbox environment (**lab**,
  0.1.13); some provider types do export selected non-secret values, such as a GCP project id
  ([google][u-google]). Put plain settings in the image, in `sandbox create --env`, or in a
  file the launcher writes. `--env-from` keeps a value out of argv, but the process still
  sees it ([sandboxes][u-sbx]).
- Cluster access for an agent: its own ServiceAccount, read-only, and a bound token with an
  expiry (`kubectl create token <sa> --duration=…`) passed from the command's output straight
  into `provider create`. Read the expiry from the token's `exp` claim in memory, never by
  printing it. The kubeconfig in the image holds no secret: its exec plugin prints the
  value of the token variable, which in the sandbox is the placeholder.
- Keep a register, one row per credential and no values: where it is used, who made it, when it
  ends, and the command that rotates it. Read each end date from metadata: the issuer's token
  list or self API, the token's `exp` claim, or the gateway's refresh status. A weekly job warns
  some days ahead through an existing alert route; a source it cannot read is a warning too.
- `provider update <name> --credential KEY --credential-expires-at KEY=<RFC3339>` stores an
  end date that `provider list -o json` shows (`credential_expires_at_ms`). `provider create`
  has no such flag in 0.1.13: create, then update ([CLI][u-cli], [overview][u-pov]). The proxy
  checks the expiry, so store exact dates only; an estimate there can cut off a key that still
  works.
- Write each provider script so a second run rotates: create the provider or update it, check
  the new credential by effect, and leave the old state in place on failure (delete the new key,
  restore the old file). Secrets come through a hidden prompt or a pipe, never argv.
- After a static credential update, a running client may keep the old value: test a fresh
  process, and restart long-running agents before retiring the old key (#5293). Use
  `provider update --wait` to wait for attached sandboxes. A gateway refresh can close a
  sandbox's open connections (#5796); clients must reconnect.
- A script that checks a key against an API behind a CDN may get 403 from the edge, not the API
  (default library User-Agents are often refused). Send a named User-Agent and tell an edge
  refusal apart from an auth refusal before you blame the key.

## 3. Image

- Own image (`sandboxes-and-agents.md`): non-root user that exists in the image, `WORKDIR`
  writable by that user (else `Image workspace validation failed`), every tool and MCP server
  baked in, config baked in.
- `process.run_as_user` takes `sandbox` or a numeric UID ([schema][u-schema]); a value the
  image cannot use fails startup on the Docker/Podman drivers; Kubernetes uses the driver's
  identity instead. Check the effective UID/GID and a write test after start.
- A terminal multiplexer inside needs `/dev/pts` in the policy's `read_write` paths; bake it
  into `/etc/openshell/policy.yaml` (`sandboxes-and-agents.md`).
- Claude Code: seed `hasCompletedOnboarding` and set `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`,
  so `api.anthropic.com` is the only host it needs. Set the default model in managed settings.
- Record each binary's real path (`readlink -f`) for provider and policy `binaries`.

## 4. State and data

- Move local state (SQLite files, lock files, marker files) into a networked store first, so
  any sandbox or pod can restart without losing data. Prove it: restart, compare, count local
  files (target 0).
- A `protocol: tcp` endpoint needs a DNS hostname; an IP literal is refused there.
- Internal and in-cluster hosts: name the exact FQDN in a rule that lists the calling binary;
  an exact host may reach the private addresses it resolves to. Wildcard and hostless
  destinations and approved proposals need `allowed_ips`; on an exact host it is optional
  pinning ([schema][u-schema], `air-gap-and-ca.md`). From 0.1.13 a named host's own
  `allowed_ips` win over a hostless rule (#5088).
  Loopback, link-local and `0.0.0.0` stay blocked even with `allowed_ips`.
- Sandboxes resolve no short names or search domains.

## 5. Model credential

| Billing | Profile | Notes |
|---|---|---|
| Console API key | Stock `claude-code` profile, `ANTHROPIC_API_KEY` as `x-api-key` | Works for SDK callers too |
| Claude subscription | Custom profile: credential env `CLAUDE_CODE_OAUTH_TOKEN`, `auth_style: bearer`, `header_name: authorization`, endpoint `api.anthropic.com:443` `rest` `enforce`, `binaries` = the real `claude` path | Token from `claude setup-token` (one year), made by the subscription owner. It prints the token to its terminal ([Claude auth][u-cauth]): run it in a private pty, capture the token in memory and feed it to `provider create --credential` through the environment. Check the plan's terms for automated use |

- Subscription only: `CLAUDE_CODE_USE_BEDROCK`/`_VERTEX`/`_FOUNDRY`, `ANTHROPIC_AUTH_TOKEN`,
  `ANTHROPIC_API_KEY` and `apiKeyHelper` (settings files) all outrank `CLAUDE_CODE_OAUTH_TOKEN`.
  Set none of them; under `-p` an API key is used without asking.
- `claude --bare` ignores `CLAUDE_CODE_OAUTH_TOKEN`; scripts using `--bare` need
  `ANTHROPIC_API_KEY` or `apiKeyHelper`.
- Alternative: `claude auth login --claudeai` inside the sandbox; the token then lives on the
  sandbox disk (step 2).
- Check: `claude auth status` shows `authMethod: oauth_token`; the `-p --output-format
  stream-json --verbose` init event shows `apiKeySource: none` and the expected model.
- Environment set on the template may not reach shells opened over `sandbox ssh-config`
  (terminal multiplexers, editors). Check presence without printing values (`test -n "${ANTHROPIC_MODEL:-}" && echo set`),
  never by dumping `env`; if missing, the launcher writes non-secret per-sandbox values (for
  example `ANTHROPIC_MODEL`) into the sandbox's shell profile, never a credential or placeholder.

## 6. Git

- HTTPS through a provider: a git credential helper that answers `username=oauth2` and the
  placeholder as password. The proxy swaps the placeholder inside Basic auth. Some forges
  (GitLab, for example) refuse `Authorization: Bearer` on git HTTP (401).
- Protect the default branch above the token's role; each agent pushes its own branch and
  opens a merge or pull request.
- Read-only repos: allow only `GET …/info/refs?service=git-upload-pack` and
  `POST …/git-upload-pack`; `git-receive-pack` stays denied.
- Git's HTTPS runs as `git-remote-http(s)` under `git`; list `/usr/bin/git` (children inherit).

## 6a. Reports to a chat server

- One bot account per sandbox agent, made by an admin tool that loads its own admin token. Each
  bot token goes from the API response straight into its own provider (one provider per
  agent); keep no other copy. If the provider step fails, revoke the new token.
- One private channel per project; its members are the people, a reader identity for whoever
  reviews the reports, and that project's bots. Membership is the real boundary.
- The provider profile is the second fence: the chat host only, and L7 rules for exactly the
  API routes the chat client calls (post, upload, channel lookup, read, file fetch), for the
  client binary only. A rule also covers processes that the listed binary starts
  ([network rules][u-net]), so the fence is per binary tree, not per tool.
- Check by effect: the agent posts a report and a file to its channel; the reader reads both
  back; a post to a channel the bot is not in is refused (some servers answer 404, not 403);
  a request with the placeholder from an unrelated binary (for example `curl` started from a
  plain shell) is blocked. Test cross-channel read, upload and write separately.
- Conventions that keep the channel readable on a phone and traceable later:
  - **One thread per topic** (a question, a finding, a milestone, a decision). The root is a
    one-line headline, `<Kind>: <headline> · <work-item id>`; details, logs and images go in
    replies. Whoever raises the topic opens the thread.
  - **Link both ways:** the root names the work item (ticket, issue, bead), and the work item
    stores the post's permalink. Chat is the readable log around the work, not the tracker.
  - **Close it:** the owner's last reply starts with `✅ Result:` or `❌ Dropped:` plus one
    line. A result that changes direction or unblocks something also gets its own one-line
    root post linking the thread, because replies are easy to miss on a phone.
  - **Read cheaply:** list thread roots since the last read, then read only the threads the
    agent is in or that its work items link. Save the last-read time only after a complete
    read; a since-read capped by a count or by the server's batch limit can hide posts.
  - Reactions and pins belong to the people, and a reaction or a "yes" in chat is never an
    approval. Agents read reactions and add none. Mentions are a label; agents that poll get
    no push, so send a direct message when another agent must notice.
  - Chat search often ignores punctuation such as dashes, so it may not find ids: search
    topic words, authors and dates, and follow the permalink stored in the work item.
  - Each of these needs a client route (thread read, thread reply, search): add exactly those
    routes to the profile, nothing wider.

## 7. Policy and the inner wall

- Deny-all network; one rule per host, port and binary; `enforcement: enforce`.
- Read-only APIs: explicit L7 rules allowing only GET on the needed paths (`access: read-only`
  on a REST endpoint also allows HEAD and OPTIONS, [schema][u-schema]). For Kubernetes, explicit
  denies for `secrets` paths and every `…/proxy` subresource path.
- OpenShell has no command allowlist. Keep the agent's own permission system on (for Claude
  Code: auto mode or allow lists, bypass mode disabled in managed settings). The sandbox is
  the outer wall, the agent's permissions the inner one, where one exists: OpenCode's defaults
  allow most actions (set explicit `permission` rules for unattended runs), and Pi does not ask
  before tool calls, so for Pi the sandbox and the tools you enable are the only fence
  ([Pi security][x-pisec], [OpenCode permissions][x-ocperm]). Test a denied
  action for each agent.
- `claude -p` loads project hooks and MCP servers without a trust prompt: run the first model
  check in an empty directory, and review or disable a repo's hooks and MCP config before an
  agent opens it. `--bare` skips them but also skips subscription login.
- A second kernel boundary: Kata via a RuntimeClass labelled
  `openshell.ai/sandbox-attachable: "true"` (or `server.defaultRuntimeClassName`); raise the
  startup deadlines (`kubernetes-gateway.md`). gVisor does not work: it lacks Landlock
  ABI ≥ 3 and seccomp user-notify.

## 8. Gateway login for the launcher

A person's OIDC login lapses when the IdP session hits its idle or max limit, so unattended
starts fail once it expires. In order of strength:

| Fix | Effect | Cost |
|---|---|---|
| Keepalive timer running a cheap CLI command (`sandbox list --names`) more often than the idle limit, alerting on failure | Survived the idle limit with one IdP and CLI version (**lab**); a call that only reuses a cached access token may not reach the IdP, so confirm refresh events in the IdP | Session max still ends it |
| `offline_access` scope (`gateway add … --oidc-scopes offline_access`, or `oidc_scopes` in the gateway metadata), then log in again | Refresh token outside SSO idle/max; offline idle/max apply | Token file survives `gateway logout`; revoke in the IdP's offline sessions |
| Confidential client with client credentials (`auth.md`) | No user-session lapse; the client secret's own expiry and revocation still apply | A client secret on disk; its own role mapping; monitor its expiry |

## 9. Check by effect

- A smoke script inside the sandbox that tries what must work and what must fail: the API read
  succeeds; Secrets read, write verbs, `git push` to a denied path, the placeholder sent from
  `curl` (wrong binary), and an unlisted host all fail; `/usr` is not writable. A tool started
  **by** a listed binary inherits its rules ([network rules][u-net]): test what the agent itself
  can launch too, not only a plain shell.
- Never put a credential placeholder into a prompt or a conversation. A stale or malformed one
  in the history can make every later request fail with `credential_placeholder_in_request_body`
  (#5832); start a clean conversation rather than printing the reference to find it.
- An allowed upstream that echoes request headers or returns credential-bearing URLs can hand
  the real value back to the sandbox: OpenShell does not rewrite responses (#6653). Exclude
  echo, diagnostic and token-export routes, and test with a disposable fake credential.
- Never open a secret to check it. Check that the service logs in or the request succeeds.
  Run checks with view-only identities that cannot read Secrets, so a check cannot print one.
- A model smoke test must expect an answer that is not in the prompt (for example ask for
  a computed value): some agent CLIs echo the prompt, so a check that greps for a word in the
  prompt passes with no model answer at all.
- No competing credential: `env | grep -cE '^(ANTHROPIC_API_KEY|ANTHROPIC_AUTH_TOKEN)='` is 0.
  `CLAUDE_CODE_OAUTH_TOKEN` holds the placeholder: test its form (prefix, length), never echo it.

## 10. Run beside the old setup, then cut over

- The new run starts in shadow mode: it records what it would have sent; only the old setup
  acts or pages.
- Each side checks the other's heartbeat; silence alerts.
- Cut over after a fixed period of agreement (same findings, same decisions), with numbers.

## 11. Tear down

- Teardown removes the sandboxes and everything made for them on the client (SSH config
  entries, known-host keys, terminal or editor remote entries), then fails loudly if any remain.
- Deleted sandboxes can stay listed as `Deleting` for minutes; check the workload pods.
- Deleting a sandbox revokes nothing. When a project ends, also revoke its dedicated upstream
  credentials (bot, git and cluster tokens), remove refresh configurations, providers and then
  profiles that nothing else uses ([overview][u-pov]), and remove its identities and grants;
  check that shared providers still work.

## Sources (read 2026-12-17)

Upstream OpenShell at v0.1.13 unless noted; issue numbers refer to
https://github.com/ai-openshell/openshell/issues. More rows in `sources.md`.

[u-prof]: https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/providers/profiles.mdx
[u-pov]: https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/providers/overview.mdx
[u-cli]: https://github.com/ai-openshell/openshell/blob/v0.1.13/crates/openshell-cli/src/main.rs#L919-L1125
[u-codex]: https://github.com/ai-openshell/openshell/blob/v0.1.13/providers/codex.yaml
[u-cxex]: https://github.com/ai-openshell/openshell/blob/v0.1.13/examples/codex-app-server/codex.yaml
[u-google]: https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/providers/google.mdx
[u-sbx]: https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/sandboxes/overview.mdx
[u-schema]: https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/policies/schema.mdx
[u-net]: https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/policies/network-rules.mdx
[u-cauth]: https://code.claude.com/docs/en/authentication
[x-pisec]: https://docs.pi.dev/latest/security
[x-ocperm]: https://opencode.ai/docs/permissions/
