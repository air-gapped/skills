# Versions, upgrade notes and outdated patterns

Snapshot: 0.1.13 (released 2026-12-16, reviewed 2026-12-17). OpenShell ships roughly weekly; re-list releases before acting
(`gh release list --repo ai-openshell/openshell`; the repo moved from `NVIDIA/OpenShell` in
November 2026, old URLs redirect) and read every note between installed and target.
From 0.1.5 on, upgrade notes live in the release notes, not in `docs/upgrade/` (#4398).

## Contents

- Release timeline
- Security history and support policy
- Outdated patterns (0.0.x) still in circulation
- Ecosystem version lag

## Release timeline

| Version | Date | What matters when upgrading |
|---|---|---|
| 0.0.x | –2026-08-28 (last 0.0.116) | Old model: managed inference routes, built-in profiles, config v1. Not upgradable in place |
| **0.1.0** | 2026-09-25 | Breaking cutover (`docs/upgrade/0-1-0.mdx`): recreate every sandbox; config schema v2; no built-in profiles (export/import); `--from` no longer builds Dockerfiles or expands aliases; default image `nvcr.io/nvidia/base/ubuntu:24.04` with no agents; trailing command no longer infers a provider; `inference.local` removed; unknown policy fields rejected; `tls: terminate/passthrough` removed; images without `USER` run as 1000:1000; chart split (gateway + workspace); sandbox templates; workspace selection explicit in APIs |
| 0.1.1 / 0.1.2 | 09-26 / 09-28 | Homebrew `post_install` gateway.toml crash fixed (0.1.2) |
| 0.1.3 | 10-09 | Ctrl-D detach; `sandbox upload` fails closed when Git filtering fails (`--no-git-ignore`); exec streams stdin without waiting for EOF; L7 hardening (HTTP framing, refuse upgrades on JSON-RPC/MCP); prover fails closed; install without cluster-admin; OCSF also to stderr |
| 0.1.4 | 10-13 | Stable credential placeholders; stale bootstrap image after gateway upgrade fixed (#4376); SSH connection sharing disabled; operator-only credential retrieval (mTLS `OU=operator`); provider labels |
| **0.1.5** | 10-20 | OCSF files `.log` → `.jsonl` (collect history first); Kubernetes template annotations/labels need operator allowlists; reserved `internal.openshell.ai/` keys rejected; **hostname policy bound to supervisor-controlled DNS** (private security review, #4602); Restricted PSA for chart; Docker `supervisor_network_mode = "bridge"`; Error sandboxes can be restarted; `--env-from`; snap no longer enables the user gateway for every user |
| **0.1.6** | 10-27 | Gateway **refuses to start without user auth** (`allow_unauthenticated_users = true` opt-out; earlier 0.1.x gave unauthenticated callers an admin-level dev principal, #4814); control connection now sandbox → supervisor: **upgrade supervisor and sandbox runtime together**; `sandbox suspend/resume` (CLI/SDK; no built-in driver implements it yet — use stop/start); experimental shared supervisor on Kubernetes; OCSF audit events for auth denials and credential misuse; `server.extraEnv`, `pkiInitJob.podLabels/podAnnotations`; webpki emSign distrust (CVE-2026-111943), russh GHSA-4wc5-f2rc-q74m |
| **0.1.7** | 11-03 | OCSF is **native 1.8.0 only**: `ocsf_schema_version`, `server.ocsfLog.schemaVersion` and `OPENSHELL_OTLP_OCSF_SCHEMA_VERSION` are ignored with a warning — collectors parsing 1.1/1.3 must adapt (#5036); private destination CAs for every driver: `[openshell.supervisor.network] additional_ca_bundle`, chart `supervisor.network.additionalCaConfigMapName` (#3292; Podman's driver-level `additional_ca_bundle` deprecated, #5155); in-place image/command/env update of a **stopped** Kubernetes sandbox, off until `enable_sandbox_updates`, gRPC only (#4873); stopping a Completed/Error sandbox now moves it to `Stopped`; `[openshell.gateway.supervisor_pool]` rejected when the driver has no shared supervision (#4988); MicroVM sandboxes run as the image's `sandbox` user (#5131); `service_hostname_format = "hashed"` (#4842); OTLP over HTTP, headers, private CA/mTLS, agent trace relay; `OPENSHELL_CALLBACK_PORT` / `OPENSHELL_CALLBACK_BIND_ADDRESS` for CLI browser login from a container (#5065); `zip`, `russh` dependency fixes |
| **0.1.8** | 11-10 | **Credential placement enforced**: a static credential without placement metadata resolves only in `Authorization`; custom headers (`x-api-key`), query and path slots need a declaration — re-import changed profiles, upgrade gateway before supervisor (#4886, GHSA-ph5m-9489-x9qm); REST endpoints return `403` to HTTP upgrades, WebSocket needs `protocol: websocket` (#5336); OCSF sandbox attribution moved off top-level `container.uid`/`container.name` (#5048); a filesystem-policy path through a symlink in a writable workspace fails the launch — use the target path (#5278); `::ffff:` IPv4-mapped hosts match as IPv4 (#5101); Go SDK moves to `ai-openshell/sdk-go`, Python SDK published from `ai-openshell/sdk-python`; CLI renews client-credentials tokens (#4389); per-sandbox SSH/service connection limits (default 20); metrics over TLS; gateway memory leak per deleted sandbox fixed (#5428) |
| **0.1.9** | 11-17 | Wildcard endpoints no longer allow private IP literals alone — exact endpoint or `allowed_ips` (#5522); Postgres migration `010` builds indexes with a plain `CREATE INDEX` that **blocks writes** to `objects` while it runs — plan a window on large installs (#5506); chart `metrics.enabled` replaces `service.metricsPort: 0` (which now fails to render) (#5478); OIDC CA no longer process-wide `SSL_CERT_FILE` (#3673); middleware selectors with a port fail validation, legacy HTTP middleware hooks deprecated for 0.2.0 (#4359); every write is an OCSF API Activity event, select denials by `class_uid: 6003` + `status_id: 2` (#5606); startup-timeout settings and `sandbox create --timeout` (#5321, #5545); russh GHSA-9264-jvgf-6w2f / GHSA-736f-c93q-9fwx |
| **0.1.10** | 11-24 | Repo, images and chart move to `ai-openshell`: images `quay.io/ai-openshell/*`, mirrors pull `<mirror>/ai-openshell/<name>`, chart renamed `openshell` at `oci://quay.io/ai-openshell/charts/openshell` (old releases upgrade in place) (#5822, #5823); **Helm turns off gateway service routing** — set `enable_gateway_service_routing: true` first if you use sandbox service URLs (#5672); app listener `domain` → `base_url`, recreate dedicated sandbox pods (#4956); TypeScript SDK is `@ai-openshell/sdk` on npmjs (#5685); Kubernetes 1.33 minimum tested; `openshell policy lint`, workspace secrets (`enable_workspace_secrets`), GitHub App token minting, audit records name touched resources. Regression: egress EIO on kernels < 6.4 (RHEL 9, RHCOS 9.6), fixed in 0.1.11 (#6076) |
| **0.1.11** | 12-01 | **Clients verify the sandbox SSH host key** and refuse unverifiable ones: regenerate old `ssh-config` entries, restart `openshell`/`openshell term` processes, stop/start sandboxes without a fingerprint; `OPENSHELL_SSH_REQUIRE_HOST_KEY=0` opts out (#5703); SSH tokens leave process arguments — regenerate custom proxy commands (#5944); chart sets gateway/shared-supervisor resources (2Gi gateway memory limit; a requests-only override gets the Pod rejected) (#6018); gateway `readOnlyRootFilesystem` by default (#6011); Docker/Podman/VM drivers become separate binaries, `gateway_port`/`guest_tls_ca` rejected in driver tables, `driver_dir` moves to `[openshell.gateway]` (#5914); supervisor image defaults to UID/GID 65534 (#6014); `sandbox create` retries up to 60 s on a busy lock (`--no-create-retry`) (#5745); policy reloads no longer drop every open connection (#5361); Rust 1.95 to build |
| **0.1.13** | 12-16 | **Fixes two Critical L7 advisories** (GHSA-g344-x5pr-jph6, GHSA-3wpq-8cfx-pc7f: ambiguous or repeated JSON-RPC/MCP/GraphQL fields, GraphQL POST parameters; #6462, #6544): upgrade before relying on MCP or GraphQL rules. **Linux packages dropped from `install.sh`** and the standalone Docker/Podman/VM driver binaries removed (#6423, #6463): use the signed OCI chart on Kubernetes. Stopped-sandbox updates **always enabled**; `enable_sandbox_updates = false` no longer disables them (#6351). Discovery needs shared supervision and a coordinated gateway + driver upgrade; recreate sandboxes for per-sandbox endpoint resolution (#6364); Kubernetes node topology (#6074). A named host's own `allowed_ips` now take precedence over a hostless rule (#5088, closes #4662). OTLP endpoints must be http(s) without credentials (#6473). Helm rolling upgrades drain relays (#6506). Images and charts signed (#5451). Optional ephemeral workspace `workspace_volume = "empty_dir"` (#4473). |
| **0.1.12** | 12-08 | Application ingress and service discovery use route reports: **upgrade gateways and supervisors together**; rollback needs the new records removed first (#6183); gateway merges `gateway.d/*.toml` drop-ins next to `--config` (#5489); chart **drops** the 0.1.11 default resources again — set `resources` and `supervisor.resources` yourself (#6161); `firewall_rule.name` on HTTP decisions now names the request's deciding policy, plus `unmapped.matched_policies` (#6244); `python3-openshell` RPM gone (#6197); warm-pool templates `--ready-within` / `--max-burst` (#5518); `enable_gateway_service_auth` (#4963); `--gw` / `--ws` aliases |

## Security history and support policy

- NVIDIA bulletin 2026-08-25 (`github.com/NVIDIA/product-security`, 2026/5872): six OpenShell
  CVEs (sandbox escape CVE-2026-65093 9.9, provisioning denylist CVE-2026-65083 9.9, command
  injection via malicious gateway, L7 path traversal, exec handler injection, inference proxy
  escaping) — all `0 to 0.0.33`, fixed in 0.0.34. No CVE published against 0.1.x so far (advisories
  below carry none).
- **2026-12-16, two Critical** GitHub advisories, both fixed first in 0.1.13 with no 0.0.x
  backport: GHSA-g344-x5pr-jph6 (L7 field ambiguity in GraphQL HTTP from 0.0.37, GraphQL
  WebSocket from 0.0.39, JSON-RPC/MCP from 0.0.72, through 0.1.12) and GHSA-3wpq-8cfx-pc7f
  (GraphQL POST parameter interpretation, 0.0.37–0.1.12).
- Earlier GitHub Security Advisories on `ai-openshell/openshell` (published from 2026-11-24,
  moderate, no CVE IDs): GHSA-94c7-w546-2p4f (Landlock follows a planted workdir symlink,
  0.1.0–0.1.7, fixed 0.1.8); GHSA-ph5m-9489-x9qm (provider secret resolved outside its
  declared location and reflected back, supervisor 0.1.5–0.1.7, fixed 0.1.8 — upgrading the
  gateway alone leaves the runtime exposed); GHSA-rh98-cmrc-mr4w (policy DNS destination
  authorization, 0.1.6 only, fixed 0.1.7). Still read release notes too: many security fixes
  ship as ordinary "bug fixes" (e.g. #4602).
- Support: newest patch of the latest minor; backports to N-1 only when affected. Stay current.
- Unfixed L7 parser-differential concerns (both stale-bot closed, no fix): #4475 (harness request), #3902 (`%3B` decoded before
  `;params` stripping retargets the path).

## Outdated patterns (0.0.x) still in circulation

Blog posts and AI answers written before 2026-09-25 (and some after, copied from them) use:

| Outdated | Current (0.1.x) |
|---|---|
| `openshell inference set`, `https://inference.local` | Provider attached to the sandbox; agent calls the real endpoint |
| `sandbox create -- claude` relying on a preinstalled agent | `--from <your image with the agent>`; default image has none |
| `--from base` / `--from ollama` / `--from ./Dockerfile` | Build and push yourself; pass a full image reference |
| Built-in profiles, aliases `claude`, `gh` | `profile import` first; IDs `claude-code`, `github` |
| `--provider` inferred from the command | `--provider <name>` explicit (or `--auto-providers`) |
| gateway.toml `version = 1`, `compute_drivers = [..]` | `version = 2`, `compute_driver = ".."`, driver tables `[openshell.drivers.<name>]` |
| `tls: terminate` / `tls: passthrough` in policies | Omit `tls` (automatic inspection); `skip` disables inspection |
| `openshell gateway start/stop`, `uv tool install openshell` | The Helm chart (signed OCI) on Kubernetes; from 0.1.13 `install.sh` has no Linux deb/rpm (#6423, #6463) — check packages per platform |
| `policy update` without `--rule-name`/`--binary` | Both mandatory (or `--any-binary`) |
| Offset pagination, scalar time fields, `deleted` booleans in SDKs | Page tokens, protobuf Timestamp/Duration, `DeletionOutcome` |
| `ghcr.io/nvidia/openshell-community/sandboxes/*` images | Archived 2026-10-07; `base` ships a policy with `tls: terminate` → `ConfigurationInvalid` (#4467) |
| Chart values `supervisor.topology`, `supervisor.sidecar.*`, AppArmor | Removed by RFC 0012 |

## Ecosystem version lag

- **NemoClaw** (OpenClaw/Hermes/Deep Agents on OpenShell): through tag v0.0.140 it pinned
  OpenShell **0.0.116** and pulled archived `openshell-community` images; docs and posts from
  that line describe 0.0.x. NemoClaw v0.1.0 (2026-12-04, a Rust rewrite) pins OpenShell
  **0.1.10** in `versions.json` — check that pin before mixing it with a newer gateway.
- OpenClaw's OpenShell backend docs use bare `from: "openclaw"` (0.0.x).
- `langchain-ai/openshell-deepagent` archived 2026-10-16 (0.0.x CLI).
- The Python SDK (PyPI `openshell`) and TypeScript SDK (`@ai-openshell/sdk`) release from
  their own repos and can trail the core release (both 0.1.11 when 0.1.12 shipped).
- In-repo drift on main: `examples/local-inference` still mentions built-in profiles;
  `examples/multi-agent-notepad/demo.sh` creates providers without importing profiles first;
  an overview.mdx TypeScript example uses `image: 'base'`. Trust `docs/upgrade/0-1-0.mdx`.
