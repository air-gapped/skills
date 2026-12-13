# Troubleshooting mcp-atlassian

Symptom → cause → fix. Most failures are auth, TLS, field, or rate-limit. The server's own error text plus verbose logging usually pinpoints it.

## Tools missing (one product absent)

| Symptom | Cause | Fix |
|---|---|---|
| **`confluence_*` tools don't appear** though the server is ✓ Connected and `jira_*` work (or the reverse) | Only one product's env is set — mcp-atlassian runs a **separate client per product**, and `JIRA_*` vars do **not** carry over to Confluence. Missing creds ⇒ that product's tools silently don't register (no error). | Add `CONFLUENCE_URL` (**ends `/wiki` on Cloud**; DC = Confluence's own host/context path) + `CONFLUENCE_USERNAME` + `CONFLUENCE_API_TOKEN` (Cloud: **same email + token as Jira**). **Reconnect** (`/mcp` → reconnect, or restart Claude Code — env is read only at spawn). Verify with `claude mcp list` ✓ and the now-present `confluence_*` tools. |

`TOOLSETS=all`/default already includes both products' core tools, so absent tools point to **credentials, not toolset config**.

## Authentication

| Symptom | Cause | Fix |
|---|---|---|
| **401 — Cloud** | Wrong/expired API token, or `JIRA_USERNAME` isn't the email | Use an API token (not the account password); confirm username = email; test `curl -u "you@co:token" https://co.atlassian.net/rest/api/2/myself` |
| **401 — PAT (DC)** | Invalid/expired PAT or missing perms; can't create a new one because the 10-PAT cap counts expired tokens | Revoke expired PATs, then a new PAT with sufficient perms; test `curl -H "Authorization: Bearer <pat>" https://jira.internal/rest/api/2/myself` |
| **403 Forbidden** | Account lacks permission for the op; **or `READ_ONLY_MODE=true` is blocking a write** | Check project perms / admin rights for admin-only fields; if it's a write, confirm `READ_ONLY_MODE` isn't set |
| **OAuth token expired** | Access token expired, refresh failed | Re-run `mcp-atlassian --oauth-setup`; ensure `offline_access` scope; confirm the OAuth app is still active |

## TLS / connection (self-hosted)

| Symptom | Cause | Fix |
|---|---|---|
| **SSL verification failed** | Internal-CA / self-signed cert not trusted (esp. inside the container) | Mount the CA file and set `SSL_CERT_FILE` to its in-container path (a mount into `/usr/local/share/ca-certificates/` alone is not trusted), or `JIRA_SSL_VERIFY=false` / `CONFLUENCE_SSL_VERIFY=false`; `MCP_ATLASSIAN_USE_SYSTEM_TRUSTSTORE=false` to use certifi. See `references/air-gapped.md` |
| **mTLS required** | Instance demands client cert | `JIRA_CLIENT_CERT=/path/cert.pem` + `JIRA_CLIENT_KEY=/path/key.pem` |
| **Connection timeout** | Slow/unreachable instance, or proxy needed | Raise `JIRA_TIMEOUT=120`; set `HTTPS_PROXY=…` if a proxy is required |
| **Copilot: "Retrieved 0 tools"** | Old version / protocol mismatch | Use `mcp-atlassian >= 0.16.0` |

## Field & data

| Symptom | Cause | Fix |
|---|---|---|
| **`Field 'customfield_XXXXX' not found`** | Field ID wrong, not on that issue type's screen, or **differs Cloud↔DC** | `jira_search_fields {"keyword":"story points"}` to get the real ID; verify the field is on the target screen |
| **Issue type not found** | Type absent in project / case mismatch | `jira_get_all_projects` for available types; names are **case-sensitive**; "Epic" may need specific project config |
| **Attachment download on Data Center with a PAT saves an HTML login page, or fails with only `Fetch failed`** | Jira DC answers `/secure/attachment` with its login page or a redirect to it; before v0.24.10 the page was kept as the file, or the redirect was blocked on a private network | Upgrade to ≥ v0.24.10 (follows same-host redirects, reports an authentication error) |
| **Attachment too large** | > 50 MB inline limit | Access via web UI / compress; the MCP caps inline downloads at 50 MB per tool call |

## Rate limiting

**429 Too Many Requests** — Cloud ≈ 100 req/min/user (varies), DC instance-dependent. Since v0.24.0 the server already retries GET/HEAD/OPTIONS up to 3 times on 429/502/503/504 (never 401/403). Fixes: add delays between bulk ops; use **batch tools** (`jira_batch_create_issues`, `jira_batch_get_changelogs`) instead of N single calls; trim available tools with `ENABLED_TOOLS` so the agent does fewer round-trips.

## Known upstream bugs & version notes (verified against the tracker and tag v0.24.9, 2026-12-09)

Issues in `sooperset/mcp-atlassian` that bite agent use. Open unless a fixed release is named — check the tracker before relying on a workaround.

- **`jira_transition_issue` + inline `comment` fails on Jira Cloud — fixed in v0.23.0** ([#1262](https://github.com/sooperset/mcp-atlassian/issues/1262)). Through v0.22.1 the transition POST went to the v2 API, which rejects the ADF comment → *"Operation value must be an Atlassian Document."* v0.23.0 sends Cloud transitions to REST v3. **On ≤ v0.22.1:** transition **without** the `comment` param, then `jira_add_comment`; if the transition *screen* makes Comment required, no parameter combo completes it (omit → "Field Comment is required"; in `fields` → "does not support update 'comment'") — upgrade. Jira **DC (v2 API) is unaffected**.
- **`jira_create_issue_link` inward/outward are swapped** ([#1274](https://github.com/sooperset/mcp-atlassian/issues/1274)). The link is created reversed (e.g. `Duplicate`'s "duplicates" ↔ "is duplicated by"). Verify direction after creating, or swap the two issue-key args.
- **DC behind a WAF/reverse proxy: every call 403 despite a valid PAT** ([#1279](https://github.com/sooperset/mcp-atlassian/issues/1279)). The MCP's HTTP client sends headers (User-Agent, etc.) the WAF rejects, while `curl`/`urllib` `/myself` succeed from the same host — so **a passing curl test does NOT prove the MCP will work through the same proxy**. Since v0.22.0 the client sends `User-Agent: mcp-atlassian/<version>` (before: `python-requests/X.Y`), and a report on a newer build is still open. Mitigate: allow-list `mcp-atlassian/*` at the WAF, or override the UA / add required headers via `JIRA_CUSTOM_HEADERS` (custom headers win over the default UA).
- **Markdown → wiki/ADF conversion is lossy** — still open: [#1340](https://github.com/sooperset/mcp-atlassian/issues/1340) (underscores in inline code → wiki bold) and [#1566](https://github.com/sooperset/mcp-atlassian/issues/1566) (reading Jira text strips `[...]` brackets that are not bare links, e.g. `[~user]` mentions on DC; #1311 was closed as its duplicate). [#1343](https://github.com/sooperset/mcp-atlassian/issues/1343) pipe tables were fixed in v0.22.0. [#1341](https://github.com/sooperset/mcp-atlassian/issues/1341) (`jira_edit_comment` strips formatting) was closed as not reproducible: edit and add convert alike; v0.24.4 made Cloud comment edits keep existing images and files. Keep comment/description markdown simple and **verify the rendered result**.

**FastMCP advisories — check the mcp-atlassian version first.** Through v0.22.1 it pins `fastmcp>=2.14.0,<2.15.0`; v0.23.x pins `>=3.2.4` (closes the `<3.2.0` set, [#1234](https://github.com/sooperset/mcp-atlassian/issues/1234)); v0.24.0 pins `>=3.4.4`, v0.24.4 raised the floor to `>=3.4.7` (a `private_key_jwt` audience bug), and the v0.24.9 lock file carries fastmcp 3.4.11. **GHSA-7xgj-8392-5q4r** (fastmcp 3.0.0–3.4.9, fixed 3.4.10; the `0.23.1` image ships 3.4.4) skips authorization on *transformed* components — mcp-atlassian defines no FastMCP component auth checks or transforms, so a scanner hit on a `0.23.x` image is not reachable through this server, and `0.24.9` ships a fixed version. Advisories published 2026-12-02 and 2026-12-04 (fixed in fastmcp 3.4.12 / 3.4.13, e.g. GHSA-cvvj-vqcj-pr6v `required_scopes` dropped when a custom `token_verifier` is passed) postdate the `0.24.9` lock; mcp-atlassian's OAuth proxy does pass a custom verifier, so they matter only to HTTP OAuth-proxy deployments — local stdio + PAT reaches none of them. Advisories published 2026-12-12 are fixed in fastmcp 3.4.14, and v0.24.10 still locks 3.4.11: **GHSA-8wrm-97hg-3347** (high; ≥ 3.4.3) — an HTTP transport bound to a loopback address accepts any Host and Origin, so a web page can reach it by DNS rebinding; **GHSA-j4mm-jcg5-fw93** (high) — ReDoS in URI-template resource matching; GHSA-6gh9-rqmj-453h — OpenAPI provider only. **GHSA-97m6-p7v2-w9h7** (high, fixed fastmcp 3.4.15) — an authenticated FastMCP *proxy* forwards the client's bearer token to its backend; mcp-atlassian builds no FastMCP proxy, so a scanner hit is not reachable through this server. stdio binds no port and is outside the rebinding one. For `--transport streamable-http`/`sse` on 127.0.0.1, rebuild the image with `fastmcp>=3.4.14` or run a release whose `uv.lock` carries it. **The `<3.2.0` CVEs (≤ v0.22.1) are deployment-mode-dependent, NOT applicable to local stdio:** every CVE lives in a path this server doesn't run in a local setup — the **OpenAPI provider** (CVE-2026-32871, *critical* — mcp-atlassian never instantiates it), the **OAuth proxy / client** (CVE-2026-27124, -2025-69196, -62800 — HTTP/remote only), and the **Windows `fastmcp install` CLI** (CVE-2025-64340, -62801). They become relevant **only if the server is exposed over HTTP** (`--transport streamable-http` + OAuth proxy as a shared multi-user service) — then run ≥ v0.24.1 (see `references/hardening.md`).

## Debugging

```bash
MCP_VERBOSE=true            # standard verbose
MCP_VERY_VERBOSE=true       # request-level detail (header values masked)
MCP_LOGGING_STDOUT=true     # log to stdout instead of stderr
```
Logs: macOS `~/Library/Logs/Claude/mcp*.log`; Claude Code surfaces MCP server stderr in its logs. Test the config interactively, outside any client, with the MCP Inspector:
```bash
npx @modelcontextprotocol/inspector uvx mcp-atlassian
# local build:
npx @modelcontextprotocol/inspector uv --directory /path/to/mcp-atlassian run mcp-atlassian
```

Custom-header format errors are common: `JIRA_CUSTOM_HEADERS=X-Custom=value` — **no surrounding quotes, `=` not `:`, no spaces around `=`**.

## Sources
See `references/sources.md`. Anchor: Troubleshooting doc + the per-tool references for tool-specific limits.
