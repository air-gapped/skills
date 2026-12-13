# Sources

Freshened: 2026-12-13 — every row probed at v0.24.10 (latest; fastmcp 3.4.11 in its `uv.lock`) (exceptions: the in-container CA test stays blocked; Dockerfile and the 98-tool count carried from the 2026-12-12 fact sweep at v0.24.10).

External claims in this skill, with source and tier. The `Freshened:` stamp above dates every row. Re-verify volatile facts (latest image tag/digest, the toolset default, env-var names) before relying on them.

Tiers: **A** = primary (project README / official docs site / repo files) · **B** = derived/secondary.

| Source | Tier | Supports |
|---|---|---|
| fastmcp advisories 2026-12-12 (`gh api repos/PrefectHQ/fastmcp/security-advisories/<id>`) | A | 2026-12-12: GHSA-8wrm-97hg-3347 (high, loopback `run()` accepts any Host/Origin, ≥3.4.3 <3.4.14), GHSA-j4mm-jcg5-fw93 (high, URI-template ReDoS, <3.4.14), GHSA-6gh9-rqmj-453h (medium, OpenAPI tools); all fixed 3.4.14 / 4.2.9. mcp-atlassian v0.24.10 `uv.lock` carries fastmcp 3.4.11. Reachability through mcp-atlassian's resources not assessed |
| GHSA-97m6-p7v2-w9h7 (`gh api repos/PrefectHQ/fastmcp/security-advisories/GHSA-97m6-p7v2-w9h7`); mcp-atlassian `git grep -E "as_proxy|FastMCPProxy|create_proxy|ProxyClient|from_client" v0.24.10 -- src` | A | 2026-12-13: published 2026-12-12T23:18Z, high: authenticated proxies forwarded the client's `Authorization` header to HTTP/SSE backends; fixed fastmcp 3.4.15 / 4.2.8; stdio backends and unauthenticated proxies unaffected. No proxy construction in mcp-atlassian v0.24.10 `src/` |
| mcp-atlassian v0.24.10 release (gh release view; skopeo) | A | 2026-12-12: published 2026-12-10T00:27Z, Latest; no new advisory; notes add `decode_text` on `jira_download_attachments`, `ATLASSIAN_OAUTH_ENABLE_CIMD`, double-SIGTERM stdio exit fix, OAuth refresh adopting rotated tokens, and the DC attachment login-page fix (#1937, #1634). Tool count 98 / 40 write and the unset-`TOOLSETS` behaviour unchanged from v0.24.9 (fact sweep). Image `ghcr.io/sooperset/mcp-atlassian:0.24.10` digest `sha256:e8e3f1be949f…` |
| github.com/sooperset/mcp-atlassian (README) | A | MCP server for Jira+Confluence; **DC supported (Jira v8.14+, PAT)**; key tools; **98 tools** (was 72 at the 2026-06-07 pass) ; `uvx`/Docker quick start |
| github.com/sooperset/mcp-atlassian `pyproject.toml` (tag v0.23.1; re-read at v0.24.9 2026-12-09: same `requires-python`, `atlassian-python-api>=4.0.0,<5.0.0`, `fastmcp>=3.4.7,<4.0.0`, `uv.lock` fastmcp 3.4.11) | A | `requires-python>=3.10`; 26 runtime deps (+ Windows-only `tzdata`); optional `wpad` extra = `pypac`; build backend `hatchling` + `uv-dynamic-versioning` (version from git tags); entry point `mcp-atlassian` |
| github.com/sooperset/mcp-atlassian `Dockerfile` (tag v0.23.1; unchanged at v0.24.9, checked 2026-12-09) | A | Build pulls deps via `uv lock` + `uv sync --frozen --extra wpad` (PyPI; `wpad` extra = `pypac`, added by PR #1367, first tag v0.23.0); base images `ghcr.io/astral-sh/uv:python3.13-alpine` + `python:3.13-alpine`; `.venv` baked into final image; final stage `USER app` (non-root); `ENTRYPOINT mcp-atlassian` |
| github.com/sooperset/mcp-atlassian releases + tags (gh) | A | Re-probed 2026-12-09: latest release **v0.24.9** (2026-12-09 03:52Z); 0.24.0 (2026-11-08) to 0.24.8 (11-23) in between; `main` pushed 2026-12-09. Release notes v0.24.0–v0.24.9 read in full: v0.24.0 (HTTPS listener, `*_COMMAND` credentials, bounded retries, `REQUESTS_CA_BUNDLE` honoured, Cloud-only tools hidden on DC, `legacy` toolset), v0.24.1 (security batch: SSE/message-endpoint auth, header-URL SSRF, filters on every tool, `MCP_ATLASSIAN_FILES_DIR`, exact-origin credentials), v0.24.2 (epic/parent filter leak), v0.24.5 (filter path-ID bypass, Origin/Host checks), v0.24.6 (concurrency fix for 0.24.5), v0.24.8 (session binding, `content_format`), v0.24.9 (path-segment encoding, `project` field filter). Image 0.24.9 exists on ghcr (digest `sha256:79ea54946fb3…`). Earlier: v0.23.1 (2026-08-19) is the security release for **GHSA-5j8j-256g-vvp5** (CRITICAL, published 2026-08-19, affected `<= 0.23.0`, patched 0.23.1): `--transport sse` executed tools as the operator with no per-request auth. It also pins `atlassian-python-api>=4.0.0,<5.0.0` (#1585 / PR #1589). Earlier: v0.23.0 (07-18), v0.22.1 (07-11), v0.22.0 (07-10, 37-advisory audit batch — no mcp-atlassian advisory since 2026-08-19) |
| mcp-atlassian.soomiles.com/docs/installation | A | uvx (recommended) / Docker / pip / uv / source install methods |
| mcp-atlassian.soomiles.com/docs/authentication | A | API token (Cloud), **PAT (Server/DC)**, OAuth 2.0, BYOT, multi-cloud, OAuth proxy; PAT-vs-token env vars; SSL note |
| mcp-atlassian.soomiles.com/docs/configuration | A | Env-var catalog (connection, filtering, server, proxy, custom headers); IDE configs; tool filtering; v0.22 toolset-default warning |
| mcp-atlassian.soomiles.com/docs/compatibility | A | Cloud-vs-DC matrix: auth methods, tool availability (Cloud-only changelogs/forms/page-views), content format (ADF vs wiki markup), accountId vs username, ~100 req/min Cloud rate limit |
| mcp-atlassian.soomiles.com/docs/tools-reference | A | Docs pages (installation, authentication, configuration, compatibility, tools-reference, troubleshooting, advanced/docker-production, http-transport, llms-full.txt) all HTTP 200 on 2026-12-09; tools-reference still says 98 tools. Re-counted at tag v0.24.9: 63 Jira + 35 Confluence = 98, 40 tagged write; `toolsets.py` holds 16 Jira + 8 Confluence + `legacy` = 25 and an unset `TOOLSETS` still returns all of them (warning text unchanged). `legacy` first appears at v0.24.0, absent at v0.23.1. Re-read 2026-10-27: **98 tools; 16 Jira + 8 Confluence toolsets** plus a "Migration Toolsets" table listing `legacy` — present on `main` (`utils/toolsets.py`, `docs/migration-v1.md`, empty mapping table) and absent from every release tag. Tool count cross-checked against the `@…_mcp.tool` registrations at tag v0.23.1 (63 + 35 = 98; 25 + 15 = 40 tagged write); the toolsets.py docstring's "95" is stale. `TOOLSETS`/`ENABLED_TOOLS`/`READ_ONLY_MODE` mechanics |
| mcp-atlassian.soomiles.com/docs/troubleshooting | A | 401/403, OAuth-expired, SSL (truststore + `JIRA_SSL_VERIFY=false` + `MCP_ATLASSIAN_USE_SYSTEM_TRUSTSTORE`), mTLS, field-not-found→`jira_search_fields`, 50 MB attachment cap, 429→batch tools, timeout (75s default), MCP Inspector, custom-header format |
| mcp-atlassian.soomiles.com/docs/advanced/docker-production | A | Docker Compose / production deployment + read-only mode + Kubernetes notes |
| mcp-atlassian.soomiles.com/llms-full.txt | A | The complete LLM-readable docs bundle (this skill points users here for tool/JQL/CQL depth rather than duplicating it) |
| confluence.atlassian.com/enterprise/using-personal-access-tokens-1026032365.html | A | DC PAT system properties: `atlassian.pats.max.tokens.per.user` default **10**, "regardless if the tokens are expired or not"; `atlassian.pats.max.tokens.expiry.days` default 365 |
| Claude Code `claude mcp add` (code.claude.com/docs/en/mcp + `claude mcp add --help`) | A | Adding a stdio MCP server with `-e KEY=val -- <command>`; the docs page shows the long form `--env`, `--help` lists `-e, --env <env...>` (upstream mcp-atlassian docs only show Claude-Desktop/Cursor JSON) |
| ghcr.io/sooperset/mcp-atlassian image tags (`skopeo list-tags`) + `.github/workflows/docker-publish.yml` @ v0.23.1 | A | Image tags are `docker/metadata-action` `type=semver,pattern={{version}}` / `{{major}}.{{minor}}` + `latest`, so they carry **no `v`**: `0.23.1`, `0.23`, `latest`. `:v0.23.1` → "manifest unknown" (checked 2026-10-27; 0.23.1 manifest-list digest `sha256:5b7c9b64d4eb…`) |
| Image `ghcr.io/sooperset/mcp-atlassian:0.23.1` — in-container CA trust, tested 2026-10-27 (podman, throwaway CA + `localhost` HTTPS server inside the container, request made after `import mcp_atlassian` so truststore is injected as in production) | A | Runs as uid 1000 `app`; OpenSSL defaults `/etc/ssl/cert.pem` + `/etc/ssl/certs`. CA mounted into `/usr/local/share/ca-certificates/` only → `CERTIFICATE_VERIFY_FAILED`. Same mount + `update-ca-certificates` as root → 200. `SSL_CERT_FILE=<ca>` → 200. `REQUESTS_CA_BUNDLE=<ca>` → 200. No CA → fails (control) |
| skopeo / OCI digest pinning (supply-chain practice) | B | `skopeo copy --all` to mirror an image by digest into an internal registry; `@sha256:` pin over mutable tags |
| github.com/sooperset/mcp-atlassian/issues — tracked set | A | States re-probed 2026-12-09 (GraphQL). Changed since 2026-10-27: #1311 closed 2026-11-13 as duplicate of #1566 (open: read-path bracket stripping); #1341 closed 2026-11-13 as not reproducible (maintainer: edit and add convert alike since v0.21.1). Still open: #1274 (last update 2026-05-01), #1279 (last comment 2026-09-06), #1340. States on 2026-10-27: **Fixed, with the fix located in a tag:** #1262 → PR #1355 `8547789` (Cloud transitions POST to REST v3), first tag **v0.23.0**; #1343 → PR #1379 `cc6c9b9`, first tag **v0.22.0**; #1234 → v0.23.0 pins `fastmcp>=3.2.4`. **Open then:** #1274 (`jira_create_issue_link` direction swapped), #1279 (DC-behind-WAF 403; last "same issue" report 2026-09-06, after PR #1326 `4d6e983` set `User-Agent: mcp-atlassian/<version>` in v0.22.0), #1311 (`[~username]` stripped on DC), #1340 (underscores in inline code → wiki bold), #1341 (`jira_edit_comment` strips Markdown) |
| GitHub Security Advisories — mcp-atlassian (`gh api repos/sooperset/mcp-atlassian/security-advisories`, 2026-12-09) | A | 30+ advisories published 2026-11-08 to 2026-12-09 for v0.24.x. Operationally: GHSA-2w5r-h8v2-c9cx (medium) "SSE auth gate in v0.23.1 misses most of the message endpoint", GHSA-rh5v-38gg-q3jj (high, unauthenticated SSRF via `X-Atlassian-*-Url` headers), GHSA-cf68-pxw7-c8fr (critical, Confluence `download_attachment` `attachment_id`), GHSA-qh7q-jmc7-rc7j (high, upload guard boundary is the process CWD on remote transports), GHSA-f5qp-f5cw-2r8f (high, tool IDs outside project/space allowlists, fixed 0.24.5), GHSA-v86x-v63q-987r / GHSA-7cp7-gqfv-hg7x / GHSA-pxv4-r367-pv88 (fixed 0.24.9). Fix versions from the v0.24.x release notes |
| GitHub Security Advisories — `fastmcp` + mcp-atlassian `pyproject.toml` per tag | A | 2026-12-09: fastmcp GHSA-cvvj-vqcj-pr6v (2026-12-02, required_scopes dropped with a custom token_verifier; fixed 3.4.12) and GHSA-53cj-f5h2-r9x2 (2026-12-04; fixed 3.4.13) postdate the v0.24.9 lock (3.4.11); `OAuthProxy` + `AtlassianOpaqueTokenVerifier(required_scopes=…)` in `servers/main.py` at v0.24.9, no `AuthCheck`. Pins: v0.24.0/v0.24.1 `>=3.4.4`; v0.24.4+ `>=3.4.7`. Older rows:  `<3.2.0` CVEs scoped to OpenAPI-provider / OAuth-proxy+client / Windows-installer paths — none reached by local stdio+PAT. Pins: v0.21.1 `>=2.13.0,<2.15.0`; v0.22.0/v0.22.1 `>=2.14.0,<2.15.0`; v0.23.0/v0.23.1 `>=3.2.4,<4.0.0`. New 2026-10-23: GHSA-7xgj-8392-5q4r (medium; 3.0.0–3.4.9, 4.0.0–4.1.1; post-transform component authorization skipped) — `0.23.1` image ships fastmcp 3.4.4 (read from the image 2026-10-27); `git grep` at v0.23.1 finds no `AuthCheck`/`require_scopes`/transforms, only `OAuthProxy` + `TokenVerifier`. GHSA-vqqp-x5qm-5qp4 is 4.x-only, outside the `<4.0.0` pin |
| mcp-atlassian `src/mcp_atlassian/jira/transitions.py` + `jira/client.py` (local clone, tags v0.21.1 and v0.23.1) | A | #1262 mechanism: `_markdown_to_jira` already returned ADF on Cloud at v0.21.1; the transition POST used the v2 endpoint. At v0.23.1 `transition_issue` calls `_post_api3` when `is_cloud`, else v2 with wiki markup |


## 2026-07-21 freshen — the v0.22 warning came true, plus a critical transport fix

_Superseded on 2026-09-15: the toolset-default flip described below never shipped — see `hardening.md`._

The 2026-06-07 header said "the project moves fast" and flagged a *forecast*
v0.22 default change. Three releases landed since: **v0.22.0 (2026-07-10),
v0.22.1 (07-11), v0.23.0 (07-18)**, after a ~3-month gap.

**v0.22.0 — a 37-advisory security audit.** Two items change behaviour for
operators regardless of CVE interest:

1. **Unauthenticated `streamable-http` no longer falls back to the operator's
   global credentials** (rated critical upstream). Pre-0.22, anyone who could
   reach the transport effectively acted as the operator. Now rejected with
   **401**; old behaviour opt-in via **`ALLOW_GLOBAL_CRED_FALLBACK`** (default
   off). **stdio deployments — the `claude mcp add` default — were never
   exposed.** The trap to warn about: setting that variable to silence a
   post-upgrade 401 re-opens the hole.
2. **Attachment / `content_file` paths are confined to the working directory**
   via `validate_safe_path` (closes arbitrary file read/exfiltration and an
   intra-CWD overwrite RCE variant). **Absolute paths now fail.** v0.22.0 adds
   **`content_base64`** for `upload_attachment` (#1366) as the intended route
   when the server can't read host paths.

Both recorded in `hardening.md`, with the toolset-default section rewritten from
forecast to shipped fact.

**v0.23.0 — new capability surface** worth knowing before answering "can the MCP
do X": JSM customer-request tools (`jira_get_request_types`,
`jira_get_request_type_fields`, `jira_create_customer_request`, #1241), epic
hierarchy and cross-project dependency mapping (`jira_get_project_epic_hierarchy`,
`jira_get_cross_project_dependencies`, #1286), `use_display_names` so custom
fields return `Story Points` rather than `customfield_10243` (#1156), `browse_url`
on issues and search results (#1471), plus **PAC/WPAD proxy and mTLS
connectivity** and external auth passthrough — the last two directly relevant to
the corporate-proxy and internal-CA scenarios this skill covers.

**Cross-check without calling anything:** this session's own MCP tool surface
includes `jira_get_request_types`, `jira_get_request_type_fields`,
`jira_create_customer_request`, `jira_get_project_epic_hierarchy` and
`jira_get_cross_project_dependencies` — all **v0.23.0-only** tools. That is
direct evidence the connected server is already at **≥ v0.23.0**, established
from the advertised tool list rather than by invoking a live Atlassian call.

**Not re-probed:** the docs-site pages (installation / authentication /
configuration / compatibility / tools-reference / troubleshooting). The tool
count and toolset tables they back are very likely stale after two feature
releases — see the backlog item.
