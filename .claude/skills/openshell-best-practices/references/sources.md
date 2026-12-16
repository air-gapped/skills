# Sources — openshell-best-practices

Freshened: 2026-12-09 (exceptions: 1 row, noted inline)

Authoritative external references the skill points at. The `Freshened:` stamp means every row below was verified on that date; a row that could not be verified says so inline. History: authored 2026-10-28 against OpenShell 0.1.6 and Agent Sandbox v1.0.8; freshened 2026-11-03 against 0.1.7 (tag diff v0.1.6..v0.1.7, release notes, issue states, live checks on a 0.1.7 Kubernetes gateway); re-probed 2026-12-09 (latest release still v0.1.12, no new advisories, issue and PR states re-read, NemoClaw v0.1.0 pins 0.1.10, Agent Sandbox v1.0.13 latest); freshened 2026-12-08 against 0.1.12 (release notes v0.1.8–v0.1.12, advisories, issue states and a sweep of issues touched since 2026-11-03; doc rows stay pinned at v0.1.7 — every cited path still exists at v0.1.12, contents not re-read). The repo moved from `NVIDIA/OpenShell` to `ai-openshell/openshell` (old URLs redirect).

## Upstream (ai-openshell/openshell, formerly NVIDIA/OpenShell)

| URL | Purpose | Pinned |
|-----|---------|--------|
| https://github.com/ai-openshell/openshell/releases | Release list and per-version upgrade notes (0.1.0–0.1.12; v0.1.12 latest on 2026-12-08) | — |
| https://github.com/ai-openshell/openshell/releases/tag/v0.1.8 | Credential placement enforced (#4886), REST 403 on upgrades (#5336), OCSF attribution (#5048), symlink policy paths (#5278), Go/Python SDK moves, CLI client-credentials renewal (#4389) | v0.1.8 (2026-11-10) |
| https://github.com/ai-openshell/openshell/releases/tag/v0.1.9 | Wildcard private IPs (#5522), migration 010 blocking index build (#5506), `metrics.enabled` (#5478), OIDC CA scoped (#3673), OCSF write events (#5606), startup timeouts (#5321, #5545) | v0.1.9 (2026-11-17) |
| https://github.com/ai-openshell/openshell/releases/tag/v0.1.10 | quay.io/ai-openshell images and chart (#5822, #5823), Helm service routing off (#5672), app listener `base_url` (#4956), `@ai-openshell/sdk` (#5685), K8s 1.33 minimum (#5646), `policy lint` (#5358) | v0.1.10 (2026-11-24) |
| https://github.com/ai-openshell/openshell/releases/tag/v0.1.11 | SSH host-key verification (#5703), SSH tokens out of argv (#5944), chart resource defaults (#6018), read-only gateway root (#6011), driver binaries (#5914), create retry (#5745), connections kept across reloads (#5361), EIO on kernels < 6.4 fixed (#6076, issue #6069) | v0.1.11 (2026-12-01) |
| https://github.com/ai-openshell/openshell/releases/tag/v0.1.12 | Gateway + supervisor pairing for route reports (#6183), `gateway.d` drop-ins (#5489), chart resource defaults removed (#6161), `firewall_rule.name` meaning (#6244), `python3-openshell` RPM dropped (#6197), process OCSF events (#5252), warm pools (#5518), `enable_gateway_service_auth` (#4963) | v0.1.12 (2026-12-08) |
| https://github.com/ai-openshell/openshell/security/advisories | GHSA-94c7-w546-2p4f (2026-11-24), GHSA-ph5m-9489-x9qm and GHSA-rh98-cmrc-mr4w (2026-11-27); all medium, no CVE; the global advisory database lists none | — |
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
| https://github.com/ai-openshell/openshell/issues/4218 | Enterprise deployment blockers tracker | — |
| https://github.com/NVIDIA/OpenShell-Community | Archived 2026-10-07 (community images) | — |
| https://raw.githubusercontent.com/NVIDIA/product-security/main/2026/5872/5872.md | Aug 2026 CVE bulletin (0.0.x); still the only bulletin naming OpenShell (CVE index checked 2026-11-03) | — |

## Issues the gotchas cite (state at 2026-12-09)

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
| https://github.com/ai-openshell/openshell/issues/4662 | `allowed_ips` must agree across overlapping endpoints: closed COMPLETED 2026-12-09 by PR #5088 (host-naming endpoints take precedence over hostless `allowed_ips` rules; merged to main after v0.1.12, no tag contains it yet, v0.1.13-pre.* tags exist) | — |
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
| https://github.com/kubernetes-sigs/agent-sandbox/releases | Agent Sandbox releases (v1.0.13 latest, 2026-12-03) | — |

## Field reports and ecosystem

| URL | Purpose | Pinned |
|-----|---------|--------|
| https://news.ycombinator.com/item?id=50198675 | HN launch thread: critiques (exfiltration, telemetry, shared kernel) | — |
| https://www.ssdnodes.com/learn/nvidia-openshell-sandbox-agents-on-a-vps | Practitioner walkthrough on 0.1.2 (2026-10-16) | — |
| https://github.com/QuietFlare/openshell-claude | Claude Code image + policy on 0.1.2 | — |
| https://github.com/jlaska/agent-sandbox/pull/42 | Agent images for 0.1.4 (real binary paths, non-root) | — |
| https://github.com/nirmata/demo-openshell-prompt-injection | Prompt-injection containment demo on 0.1.2 | — |
| https://www.redhat.com/en/blog/bringing-claude-self-hosted-sandboxes-to-openshell-on-red-hat-ai | Claude Managed Agents worker in OpenShell sandboxes (bare curl works; fetch tools get 404) | — |
| https://platform.claude.com/docs/en/managed-agents/self-hosted-sandboxes | Anthropic self-hosted environment worker model | — |
| https://github.com/NVIDIA/NemoClaw | Pinned OpenShell 0.0.116 (blueprint.yaml min and max) through tag v0.0.140; v0.1.0 (2026-12-04, Rust rewrite) pins 0.1.10 in `versions.json` | — |
| https://infrazen.io/blog/ai-agent-sandboxes-compared-2026 | Comparison vs E2B/Daytona/Modal/Kata (2026-10-25) | — |
| https://code.claude.com/docs/en/authentication | `claude setup-token` one-year token, `CLAUDE_CODE_OAUTH_TOKEN`, auth precedence, `--bare` ignores the token (read 2026-12-16). Subscription token through a custom bearer profile, git Basic auth with the placeholder, and GitLab's 401 on Bearer: operator lab install on 0.1.12 | — |
| https://github.com/ai-openshell/openshell/blob/v0.1.12/crates/openshell-core/src/resource_admission.rs | RuntimeClass label `openshell.ai/sandbox-attachable: "true"`; `crates/openshell-cli/src/main.rs` `--oidc-scopes` on `gateway add`; `docs/how-it-works/policies/schema.mdx` `request_body_credential_rewrite`; `crates/openshell-policy-cedar` TCP host must be a DNS name (read 2026-12-16) | v0.1.12 |
| https://github.com/ai-openshell/openshell/issues/6051 | gVisor: #6051 (open) sandbox aborts "missing CapAmb" under runsc; #3361 (closed) measured Landlock ENOSYS and seccomp NEW_LISTENER EINVAL under gVisor; #5690 (open) gVisor support request. 0.1.12 needs Landlock ABI >= 3 and seccomp user-notify (read 2026-12-11) | 0.1.12 |
