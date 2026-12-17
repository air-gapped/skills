# Sources — openshell-best-practices

Freshened: 2026-12-17 against 0.1.13 (every row re-opened; exceptions noted inline)

Authoritative external references the skill points at. The `Freshened:` stamp means every row below was verified on that date; a row that could not be verified says so inline. History: authored 2026-10-28 against OpenShell 0.1.6 and Agent Sandbox v1.0.8; freshened 2026-11-03 against 0.1.7 (tag diff v0.1.6..v0.1.7, release notes, issue states, live checks on a 0.1.7 Kubernetes gateway); re-probed 2026-12-09 (latest release still v0.1.12, no new advisories, issue and PR states re-read, NemoClaw v0.1.0 pins 0.1.10, Agent Sandbox v1.0.13 latest); freshened 2026-12-08 against 0.1.12 (release notes v0.1.8–v0.1.12, advisories, issue states and a sweep of issues touched since 2026-11-03; doc rows stay pinned at v0.1.7 — every cited path still exists at v0.1.12, contents not re-read). Freshened 2026-12-17 against 0.1.13: every row re-opened, release notes v0.1.13, five advisories (two Critical, 2026-12-16), issue states re-read, issues about agents and providers updated since 2026-11-01 swept, Agent Sandbox v1.0.14; rows for running agents added (section "Running agents in sandboxes"). Historical pins (v0.1.7 docs) still resolve; for current behaviour prefer the v0.1.13 rows. The repo moved from `NVIDIA/OpenShell` to `ai-openshell/openshell` (old URLs redirect).

## Upstream (ai-openshell/openshell, formerly NVIDIA/OpenShell)

| URL | Purpose | Pinned |
|-----|---------|--------|
| https://github.com/ai-openshell/openshell/releases | Release list and per-version upgrade notes (0.1.0–0.1.13; v0.1.13 latest, 2026-12-16) | — |
| https://github.com/ai-openshell/openshell/releases/tag/v0.1.13 | Critical L7 fixes #6462/#6544, Linux packages dropped #6423/#6463, sandbox updates always on #6351, discovery #6364, node topology #6074, named-host precedence #5088, ephemeral workspace #4473, signed artifacts #5451 | v0.1.13 (2026-12-16) |
| https://github.com/ai-openshell/openshell/releases/tag/v0.1.8 | Credential placement enforced (#4886), REST 403 on upgrades (#5336), OCSF attribution (#5048), symlink policy paths (#5278), Go/Python SDK moves, CLI client-credentials renewal (#4389) | v0.1.8 (2026-11-10) |
| https://github.com/ai-openshell/openshell/releases/tag/v0.1.9 | Wildcard private IPs (#5522), migration 010 blocking index build (#5506), `metrics.enabled` (#5478), OIDC CA scoped (#3673), OCSF write events (#5606), startup timeouts (#5321, #5545) | v0.1.9 (2026-11-17) |
| https://github.com/ai-openshell/openshell/releases/tag/v0.1.10 | quay.io/ai-openshell images and chart (#5822, #5823), Helm service routing off (#5672), app listener `base_url` (#4956), `@ai-openshell/sdk` (#5685), K8s 1.33 minimum (#5646), `policy lint` (#5358) | v0.1.10 (2026-11-24) |
| https://github.com/ai-openshell/openshell/releases/tag/v0.1.11 | SSH host-key verification (#5703), SSH tokens out of argv (#5944), chart resource defaults (#6018), read-only gateway root (#6011), driver binaries (#5914), create retry (#5745), connections kept across reloads (#5361), EIO on kernels < 6.4 fixed (#6076, issue #6069) | v0.1.11 (2026-12-01) |
| https://github.com/ai-openshell/openshell/releases/tag/v0.1.12 | Gateway + supervisor pairing for route reports (#6183), `gateway.d` drop-ins (#5489), chart resource defaults removed (#6161), `firewall_rule.name` meaning (#6244), `python3-openshell` RPM dropped (#6197), process OCSF events (#5252), warm pools (#5518), `enable_gateway_service_auth` (#4963) | v0.1.12 (2026-12-08) |
| https://github.com/ai-openshell/openshell/security/advisories | Five advisories: two Critical 2026-12-16 (GHSA-g344-x5pr-jph6, GHSA-3wpq-8cfx-pc7f, fixed 0.1.13) and three moderate (GHSA-94c7-w546-2p4f, GHSA-ph5m-9489-x9qm, GHSA-rh98-cmrc-mr4w); none carries a CVE | — |
| https://github.com/ai-openshell/openshell/blob/v0.1.12/providers/claude-code.yaml | Stock Claude Code profile declares `auth_style: header`, `header_name: x-api-key` | v0.1.12 |
| https://github.com/ai-openshell/openshell/blob/v0.1.12/docs/kubernetes/setup.mdx | Chart at `oci://quay.io/ai-openshell/charts/openshell` and `.../openshell-workspace` | v0.1.12 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/upgrade/0-1-0.mdx | 0.0.x → 0.1.0 breaking changes | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/kubernetes/setup.mdx | Helm install, Agent Sandbox, values table (0.1.7: `server.serviceHostnameFormat`, larger namespaced Role) | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/kubernetes/migrate-gateway-config.mdx | gatewayConfig schema v2, deprecated `server.*` aliases | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/kubernetes/access-control.mdx | OIDC, RBAC mode, trusted proxy | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/kubernetes/high-availability.mdx | PostgreSQL, replicas, connection sizing, shared supervisor (still experimental); 0.1.7 adds "Activate Sandbox Updates" | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/how-it-works/gateways/authentication.mdx | CLI login flows, token refresh, client credentials; 0.1.7 adds "Browser Login Callbacks" | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/how-it-works/policies/network-rules.mdx | Binary matching, MCP rules | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/how-it-works/policies/advisor.mdx | Proposals, approval modes, policy.local | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/how-it-works/sandboxes/overview.mdx | Session model, detach, exec, upload, suspend; 0.1.7 adds "Update the Image of a Stopped Sandbox" and stop on Completed/Error | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/about/installation.mdx | install.sh, packages, uninstall | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/observability/telemetry.mdx | Telemetry default and opt-out | v0.1.7 |
| https://github.com/ai-openshell/openshell/tree/v0.1.7/providers | Example provider profiles | v0.1.7 |
| https://github.com/ai-openshell/openshell/tree/v0.1.7/scripts/agents | Gator manifest-driven agent harness (0.1.7: Kubernetes gateways via image push, sandbox-scoped settings) | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/how-it-works/policies/schema.mdx | Every policy and endpoint field, defaults | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/how-it-works/policies/manage-policies.mdx | Live vs startup sections, 300 s admission window, error codes | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/how-it-works/providers/profiles.mdx | Profile schema, token grants, refresh strategies | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/how-it-works/gateways/configuration.mdx | gateway.toml reference, upstream proxy, driver keys; 0.1.7 adds Additional Destination CAs, Sandbox Updates, Service Routing, OTLP transport/TLS, agent trace relay, supervisor app listener | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/security/best-practices.mdx | Private-IP defaults, `allowed_ips`, hostAliases | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/crates/openshell-core/src/net.rs | Internal / always-blocked address ranges | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/crates/openshell-supervisor-network/src/proxy/destination.rs | Address authorization modes (exact host, `allowed_ips`, default public-only) | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/deploy/helm/openshell/values.yaml | Chart values (still no `values.schema.json` in 0.1.7; adds `supervisor.network.additionalCaConfigMapName`, `server.serviceHostnameFormat`; `server.ocsfLog.schemaVersion` ignored) | v0.1.7 |
| https://github.com/ai-openshell/openshell/pull/3292 | Additional destination CAs: merged 2026-10-27T18:45Z, after the v0.1.6 tag, first released in 0.1.7. Lifecycle (startup-only read, restart + stop/start), Helm key `ca.crt`, RBAC: v0.1.7 `docs/how-it-works/gateways/configuration.mdx` "Additional Destination CAs" | v0.1.7 |
| https://github.com/ai-openshell/openshell/blob/v0.1.7/docs/kubernetes/ingress.mdx | "Route Sandbox Service Traffic", hashed hostnames for multiple gateways (#4842) | v0.1.7 |
| https://github.com/ai-openshell/openshell/pull/5065 | `OPENSHELL_CALLBACK_PORT` / `OPENSHELL_CALLBACK_BIND_ADDRESS` for CLI browser login from a container; v0.1.7 `docs/how-it-works/gateways/authentication.mdx` "Browser Login Callbacks" | v0.1.7 |
| https://github.com/ai-openshell/openshell/pull/5036 | OCSF native 1.8.0 only; schema-version downgrade settings deprecated and ignored (v0.1.7 breaking upgrade note; `docs/observability/ocsf-json-export.mdx` drops the downgrade section) | v0.1.7 |
| https://github.com/ai-openshell/openshell/pull/4873 | Stopped-sandbox image/command/env updates (from issue #4623), `enable_sandbox_updates`; v0.1.7 `docs/how-it-works/sandboxes/overview.mdx` "Update the Image of a Stopped Sandbox", `docs/kubernetes/high-availability.mdx` "Activate Sandbox Updates", `crates/openshell-driver-kubernetes/README.md` (pods must be gone). Verified live on a 0.1.7 gateway 2026-11-03: protoc-encoded request over curl, `grpc-status: 0`, image swapped, PVC data intact; `grpc.reflection.v1` lists `openshell.v1.SandboxUpdates` | v0.1.7 |
| https://github.com/ai-openshell/openshell/pull/5155 | Podman `[openshell.drivers.podman] additional_ca_bundle` kept as a deprecated alias of `[openshell.supervisor.network]` | v0.1.7 |
| https://github.com/ai-openshell/openshell/issues/4218 | Enterprise deployment blockers tracker (closed not planned 2026-12-16; do not read as resolved) | — |
| https://github.com/NVIDIA/OpenShell-Community | Archived 2026-10-07 (community images) | — |
| https://raw.githubusercontent.com/NVIDIA/product-security/main/2026/5872/5872.md | Aug 2026 CVE bulletin (0.0.x); still the only bulletin naming OpenShell (CVE index checked 2026-11-03) | — |

## Issues the gotchas cite (state at 2026-12-17)

| URL | Topic | Pinned |
|-----|---------|--------|
| https://github.com/ai-openshell/openshell/issues/3880 | Sandboxes never Ready on WSL 2 + Docker Desktop (open; PR #3924 unmerged) | — |
| https://github.com/ai-openshell/openshell/issues/4467 | Community base image `tls: terminate`: stale-bot closed NOT_PLANNED 2026-12-03, no fix | — |
| https://github.com/ai-openshell/openshell/issues/4834 | K8s symlink binaries matched literally: closed 2026-10-22 (stateReason COMPLETED, but no fix: maintainer said to add a symlink in the images) | — |
| https://github.com/ai-openshell/openshell/issues/4287 | CLI client-credentials expiry: fixed by PR #4389 (merged 2026-11-10), released in 0.1.8 | — |
| https://github.com/ai-openshell/openshell/issues/4910 | Gateway restart → sandboxes Error (open) | — |
| https://github.com/ai-openshell/openshell/issues/4290 | readOnlyRootFilesystem admission: stale-bot closed NOT_PLANNED 2026-11-06, no fix | — |
| https://github.com/ai-openshell/openshell/issues/3415 | Supervisor BestEffort QoS: stale-bot closed NOT_PLANNED 2026-10-30, no fix or PR; 2026-12-09: v0.1.12 driver code, driver README and chart values show no per-sandbox supervisor resource setting, but no pod was rendered (exception: BestEffort claim not confirmed on a live pod) | — |
| https://github.com/ai-openshell/openshell/issues/4102 | Make setresuid denial (open) | — |
| https://github.com/ai-openshell/openshell/issues/4098 | Chromium sandbox (open) | — |
| https://github.com/ai-openshell/openshell/issues/4949 | Access after main program exits (open) | — |
| https://github.com/ai-openshell/openshell/issues/4515 | Go SDK caches edge token (TUI analogue) | — |
| https://github.com/ai-openshell/openshell/issues/4662 | `allowed_ips` across overlapping endpoints: closed COMPLETED 2026-12-09 by PR #5088, **released in 0.1.13** (a named host's own `allowed_ips` take precedence over hostless rules; equally specific matches still need consistent settings) | — |
| https://github.com/ai-openshell/openshell/issues/3672 | OIDC CA scoped to the OIDC client: fixed by PR #3673 (merged 2026-11-14), released in 0.1.9 | — |
| https://github.com/ai-openshell/openshell/issues/4364 | 5-minute provisioning deadlines; 0.1.9 adds the timeout settings (#5321) and `sandbox create --timeout` (#5545) | — |
| https://github.com/ai-openshell/openshell/issues/4475 | L7 parser-differential harness: stale-bot closed NOT_PLANNED 2026-11-25, no fix | — |
| https://github.com/ai-openshell/openshell/issues/3902 | `%3B` decoded before `;params` stripping: stale-bot closed NOT_PLANNED 2026-12-05, no fix | — |
| https://github.com/ai-openshell/openshell/issues/6362 | Ready sandbox and workspace PVC deleted after an early node or gateway failure (open; PR #6368 unmerged) | — |
| https://github.com/ai-openshell/openshell/issues/6254 | Gateway rejects all OIDC tokens after a failed JWKS refresh (open; PR #6266 unmerged) | — |
| https://github.com/ai-openshell/openshell/issues/4295 | `--no-keep` discards audit logs (open) | — |

## Kubernetes prerequisite

| URL | Purpose | Pinned |
|-----|---------|--------|
| https://github.com/kubernetes-sigs/agent-sandbox/releases | Agent Sandbox releases (v1.0.14 latest, 2026-12-10: Services select by sandbox UID; check selector parsers and Cilium rules before upgrading) | — |

## Field reports and ecosystem

| URL | Purpose | Pinned |
|-----|---------|--------|
| https://news.ycombinator.com/item?id=50198675 | HN launch thread: critiques (exfiltration, telemetry, shared kernel) | — |
| https://www.ssdnodes.com/learn/nvidia-openshell-sandbox-agents-on-a-vps | Practitioner walkthrough on 0.1.2 (page now dated 2026-11-28) | — |
| https://github.com/QuietFlare/openshell-claude | Claude Code image + policy on 0.1.2 | — |
| https://github.com/jlaska/agent-sandbox/pull/42 | Agent images for 0.1.4 (real binary paths, non-root) | — |
| https://github.com/nirmata/demo-openshell-prompt-injection | Prompt-injection containment demo on 0.1.2 | — |
| https://www.redhat.com/en/blog/bringing-claude-self-hosted-sandboxes-to-openshell-on-red-hat-ai | Claude Managed Agents worker in OpenShell sandboxes (2026-05-20) | — |
| https://platform.claude.com/docs/en/managed-agents/self-hosted-sandboxes | Anthropic self-hosted environment worker model | — |
| https://github.com/NVIDIA/NemoClaw | Pinned OpenShell 0.0.116 (blueprint.yaml min and max) through tag v0.0.140; v0.1.0 (2026-12-04, Rust rewrite) pins 0.1.10 in `versions.json` | — |
| https://infrazen.io/blog/ai-agent-sandboxes-compared-2026 | Comparison vs E2B/Daytona/Modal/Kata (2026-10-25) | — |
| https://code.claude.com/docs/en/authentication | `claude setup-token` one-year token, `CLAUDE_CODE_OAUTH_TOKEN`, auth precedence, `--bare` ignores the token (read 2026-12-16). Subscription token through a custom bearer profile, git Basic auth with the placeholder, and GitLab's 401 on Bearer: operator lab install on 0.1.12 | — |
| https://github.com/ai-openshell/openshell/blob/v0.1.12/crates/openshell-core/src/resource_admission.rs | RuntimeClass label `openshell.ai/sandbox-attachable: "true"`; `crates/openshell-cli/src/main.rs` `--oidc-scopes` on `gateway add`; `docs/how-it-works/policies/schema.mdx` `request_body_credential_rewrite`; `crates/openshell-policy-cedar` TCP host must be a DNS name (read 2026-12-16) | v0.1.12 |
| https://github.com/ai-openshell/openshell/issues/6051 | gVisor: #6051 (open) sandbox aborts "missing CapAmb" under runsc; #3361 (closed) measured Landlock ENOSYS and seccomp NEW_LISTENER EINVAL under gVisor; #5690 (open) gVisor support request. 0.1.12 needs Landlock ABI >= 3 and seccomp user-notify (read 2026-12-11) | 0.1.12 |

## Running agents in sandboxes (added 2026-12-17)

Cited by `moving-an-agent-into-a-sandbox.md` and `agent-kinds.md`. Vendor docs for each agent CLI are listed at the end of `agent-kinds.md`.

| URL | Purpose | Pinned |
|-----|---------|--------|
| https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/providers/overview.mdx | Provider list/update, `--credential-expires-at`, JWT-shaped aliases, endpoint restrictions | v0.1.13 |
| https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/providers/profiles.mdx | Placement (default `Authorization` only), refresh, `stable_placeholder`, readiness, endpoint binding | v0.1.13 |
| https://github.com/ai-openshell/openshell/blob/v0.1.13/crates/openshell-cli/src/main.rs#L919-L1125 | `provider create` vs `update` flags: `--credential-expires-at` on update only | v0.1.13 |
| https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/providers/google.mdx | A provider type that exports selected non-secret config to the workload | v0.1.13 |
| https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/policies/network-rules.mdx | Binary matching includes processes a listed binary starts | v0.1.13 |
| https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/policies/schema.mdx | REST `read-only` = GET, HEAD, OPTIONS; WebSocket needs its own protocol; exact hosts may reach private addresses they resolve to | v0.1.13 |
| https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/how-it-works/sandboxes/overview.mdx | Lifecycle, `--env` / `--env-from`, updates, deletion | v0.1.13 |
| https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/security/best-practices.mdx | Binary pins, private address boundaries, least privilege | v0.1.13 |
| https://github.com/ai-openshell/openshell/blob/v0.1.13/providers/claude-code.yaml | Stock Claude Code profile: API key as `x-api-key`, optional extra hosts | v0.1.13 |
| https://github.com/ai-openshell/openshell/blob/v0.1.13/providers/codex.yaml | Stock Codex profile: `chatgpt-account-id` header placement, refresh credential | v0.1.13 |
| https://github.com/ai-openshell/openshell/blob/v0.1.13/examples/codex-app-server/README.md | Codex app server with gateway-owned refresh (read #5875 first) | v0.1.13 |
| https://github.com/ai-openshell/openshell/blob/v0.1.13/examples/codex-app-server/codex.yaml | Example profile: account handle without header placement | v0.1.13 |
| https://github.com/ai-openshell/openshell/blob/v0.1.13/scripts/agents/runtime/harnesses/codex/prepare-auth.sh | Upstream harness requires a literal `CODEX_ACCOUNT_ID` | v0.1.13 |
| https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/tutorials/github-push-access.mdx | Claude Code: deny, then allow push to one repository | v0.1.13 |
| https://github.com/ai-openshell/openshell/blob/v0.1.13/docs/tutorials/run-pi-with-openrouter.mdx | Pi in a sandbox: Node binary, writable agent dir, OpenRouter | v0.1.13 |
| https://github.com/ai-openshell/openshell/issues/5875 | Codex app-server example not runnable or image-safe (open 2026-12-17) | — |
| https://github.com/ai-openshell/openshell/issues/6408 | Codex Responses WebSocket upgrades denied on REST endpoints (open) | — |
| https://github.com/ai-openshell/openshell/issues/4885 | Codex policy blocks oaiusercontent.com (open 2026-12-17) | — |
| https://github.com/ai-openshell/openshell/issues/6318 | Shorthand log line drops the error field of `Boundary gRPC exchange failed` (open 2026-12-17; warning at `crates/openshell-sandbox/src/boundary_server.rs` v0.1.13) | v0.1.13 |
| https://github.com/ai-openshell/openshell/pull/6482 | Fix for #6318 (open 2026-12-17) | — |
| https://github.com/openai/codex/blob/rust-v0.178.0/codex-rs/features/src/lib.rs | Feature key `plugins` (Stable, default on), same at rust-v0.177.4; `remote_plugin` also default on | rust-v0.177.4, rust-v0.178.0 |
| https://github.com/openai/codex/blob/rust-v0.177.4/codex-rs/core/src/client.rs | `force_http_fallback` disables WebSockets for the session; module doc: prewarm and connection reuse are WebSocket-only | rust-v0.177.4 |
| https://help.openai.com/en/articles/9247338 | OpenAI network recommendations: `wss://chatgpt.com/` for Codex sampling and streaming; `*.oaiusercontent.com` for file uploads (read 2026-12-17) | — |
| (lab, 2026-12-17) | OpenShell 0.1.13 refused a `protocol: websocket` endpoint beside the `rest` endpoint on the same host; Codex 0.177.4 with `[features] plugins = false`: denied requests per start 21 → 0; `Boundary gRPC exchange failed` bursts of 1–3 per denied upgrade | — |
| https://github.com/ai-openshell/openshell/issues/5293 | Restart needed after static provider credential updates (open) | — |
| https://github.com/ai-openshell/openshell/issues/5796 | A credential refresh closes the sandbox's open connections (open) | — |
| https://github.com/ai-openshell/openshell/issues/5832 | A credential placeholder in a conversation breaks the session (open) | — |
| https://github.com/ai-openshell/openshell/issues/6173 | Provider-side server tools reach the web outside sandbox policy (open) | — |
| https://github.com/ai-openshell/openshell/issues/6653 | Injected credentials echoed in response headers (open) | — |
| https://github.com/kubernetes-sigs/agent-sandbox/blob/v1.0.14/examples/claude-code-sandbox/README.md | Agent Sandbox example: one image per agent, Secret-injected env (value visible to the process), PVCs | v1.0.14 |
| https://github.com/kubernetes-sigs/agent-sandbox/blob/v1.0.14/docs/security/threat_model.md | Tenant isolation; managed network policy does not apply to OpenShell's core Sandbox use | v1.0.14 |
| https://dev.classmethod.jp/en/articles/reona-openshell-claude-code-codex/ | Practitioner: subscription Claude and Codex in OpenShell 0.1.7, literal account id, gateway refresh (2026-11-13) | — |
| https://developers.redhat.com/articles/2026/12/01/openshell-enforceable-boundaries-ai-agents | Policy walkthrough (2026-12-01) | — |
| https://medium.com/google-cloud/getting-started-with-agent-substrate-and-agent-executor-ax-on-gke-9eafd784ea84 | Setup-only egress, then runtime denial probes, on GKE (2026-12-01) | — |
