# Hardening — scope the tools deliberately

The server registers **98 tools at v0.24.9, 40 of them tagged write** (create/update/delete/transition issues, edit pages, etc.) — the live list is authoritative. Default-on for everything is rarely what you want for an agent. Three layered controls, plus the announced-but-unshipped default change.

## 1. Read-only mode (the blunt, safe default)

```bash
READ_ONLY_MODE=true
```
Disables **all write operations regardless of `ENABLED_TOOLS`/`TOOLSETS`**. Use for reporting/analysis agents, demos, or any context where the agent should never mutate Jira/Confluence. A 403 on a write while this is set is expected, not a bug.

## 2. Toolsets (group-level)

`TOOLSETS` enables whole groups. `TOOLSETS=default` = the 6 core toolsets; add extras comma-separated; `TOOLSETS=all` = all **25** toolsets. Counted from the toolset dicts in `src/mcp_atlassian/utils/toolsets.py` at tag **v0.24.9**: **16 Jira + 8 Confluence**, plus a `legacy` toolset (deprecated tools kept for migration) that shipped in v0.24.0; on v0.23.1 and earlier `TOOLSETS=legacy` is an unknown name (see fail-closed below). The `@…_mcp.tool` registrations number 98 (63 Jira + 35 Confluence) at v0.23.1 and v0.24.9; the module docstring's count is stale, so trust the toolset names and the live list.

```bash
TOOLSETS=default,jira_agile,jira_attachments     # core + two extras
TOOLSETS=all                                     # everything (current implicit default)
```

**Jira toolsets (16)** — `core` marked ✔:
| Toolset | Core | Representative tools |
|---|:--:|---|
| `jira_issues` | ✔ | get/search/create/update/delete/batch-create issues, batch changelogs |
| `jira_fields` | ✔ | `jira_search_fields`, `jira_get_field_options` |
| `jira_comments` | ✔ | add/edit comment |
| `jira_transitions` | ✔ | `jira_get_transitions`, `jira_transition_issue` |
| `jira_projects` | | projects, versions, components, create version |
| `jira_agile` | | boards, sprints, board/sprint issues, create/update sprint |
| `jira_links` | | link types, link-to-epic, issue links, remote links |
| `jira_worklog` | | get/add worklog |
| `jira_attachments` | | download attachments, render images |
| `jira_users` | | user profile |
| `jira_watchers` | | get/add/remove watchers |
| `jira_service_desk` | | service-desk queues + queue issues |
| `jira_forms` | | ProForma forms (Cloud-only) |
| `jira_metrics` | | issue dates, SLA |
| `jira_development` | | development info (commits/PRs) |
| `jira_project_analysis` | | project analysis (absent from the generated docs table, present in the source dict) |

**Confluence toolsets (8)** — core: `confluence_pages`, `confluence_comments`. Extras: `confluence_labels`, `confluence_users`, `confluence_analytics` (Cloud-only page views), `confluence_attachments`, `confluence_templates`, `confluence_permissions`.

## 3. Enabled-tools (individual allow-list)

```bash
ENABLED_TOOLS="jira_search,jira_get_issue,jira_get_transitions,jira_transition_issue"
```
When **both** `TOOLSETS` and `ENABLED_TOOLS` are set they **intersect** — a tool must pass both. Command-line equivalents: `--toolsets`, `--enabled-tools`.

## 4. Scope filters (blast radius)

`JIRA_PROJECTS_FILTER=PROJ,DEV` and `CONFLUENCE_SPACES_FILTER=DEV,DOC` restrict which projects/spaces the tools touch — orthogonal to tool filtering, and worth setting so an agent can't wander the whole instance.

## The announced v0.22.0 default change — never shipped

**The flip was announced and never shipped.** Upstream has emitted "In v0.22.0, the default will change to 6 core toolsets only. Set `TOOLSETS=all` explicitly to preserve current behavior" since before v0.22.0, and at **v0.24.9** — two minors later — the code still reads:

```python
toolsets_str = os.getenv("TOOLSETS")
if not toolsets_str:
    logger.warning("... In v0.22.0, the default will change to 6 core toolsets only. ...")
    return set(ALL_TOOLSETS.keys())        # still ALL
```

So an unset `TOOLSETS` still enables all 25 toolsets, and the upstream docs contradict themselves about it. Consequences:
- Nobody lost `jira_agile`/`jira_links` by upgrading to 0.22, 0.23 or 0.24. If tools went missing, look elsewhere — a `TOOLSETS` typo (see fail-closed below) or `READ_ONLY_MODE`.
- Setting **`TOOLSETS=all` explicitly is still the right thing to do**: it is harmless today and survives the flip whenever it lands. Set it because it pins intent, not because the default changed.
- **Unknown toolset names are silently ignored**; if *every* name is unknown, **zero tools** are enabled (fail-closed) — a typo in `TOOLSETS` can silently disable the server.

## Recommended baselines

- **Read/report agent:** `READ_ONLY_MODE=true` (+ project filter).
- **Scoped write agent (typical):** `TOOLSETS=default` (+ `jira_agile`/`jira_links` if needed) + `JIRA_PROJECTS_FILTER` + `ENABLED_TOOLS` if you want a tight allow-list.
- **Full access (power use):** `TOOLSETS=all` — advisable as an explicit statement of intent. It is *not* currently required: through v0.24.9 an unset `TOOLSETS` already enables everything.

## ⚠ v0.22.0 security hardening — two changes that alter behaviour

v0.22.0 resolved a **37-advisory security audit**. Two items matter operationally
even if you never read a CVE:

**1. Unauthenticated HTTP transport no longer borrows the operator's credentials
(critical).** Before v0.22.0, an unauthenticated `streamable-http` request **fell
back to the server's own global credentials** — i.e. anyone who could reach the
transport acted as the operator. From v0.22.0 such requests are **rejected with
401**, and the old behaviour is opt-in via **`ALLOW_GLOBAL_CRED_FALLBACK`
(default off)**.

- If you run **stdio only** (the default for `claude mcp add`), you were never
  exposed — there is no listening transport.
- If you run **streamable-http**, treat any pre-0.22 deployment that was
  network-reachable as having had an **unauthenticated credential-proxy hole**,
  and do not re-enable `ALLOW_GLOBAL_CRED_FALLBACK` to "fix" a 401 after
  upgrading — that restores the vulnerability.

**2. Attachment/content paths are now confined to the working directory.**
`upload_attachment` / `download_attachment` (Jira and Confluence) and the new
`content_file` page input validate every caller-supplied path via
`validate_safe_path`. **Paths must now resolve inside the server's working
directory** (on `sse`/`streamable-http`, `MCP_ATLASSIAN_FILES_DIR` since v0.24.1) — this closes arbitrary-file-read/exfiltration and an intra-CWD
overwrite RCE variant, and it **breaks workflows that passed absolute paths**.
v0.22.0 also adds **`content_base64`** for `upload_attachment` precisely for the
case where the server cannot read host file paths (#1366) — that is the intended
replacement, not a path workaround.

## HTTP-transport and filter changes since v0.23.1 (v0.24.x)

- **SSE auth was incomplete in v0.23.1.** v0.24.1 authenticates every method on `/mcp`, `/sse` and `/messages/` (GHSA-2w5r-h8v2-c9cx); v0.24.1 also stopped trusting `X-Atlassian-*-Url` request headers like operator URLs (unauthenticated SSRF, GHSA-rh5v-38gg-q3jj). Run ≥ v0.24.1 on any HTTP transport.
- **File directory.** On `sse`/`streamable-http`, tools read and write files only under `MCP_ATLASSIAN_FILES_DIR` (default `~/.mcp-atlassian/files`); the server will not start if it is `/` or the home directory. stdio keeps using the working directory (v0.24.8 logs a warning if that is `/` or home).
- **Credentials go to the configured origin only.** Scheme, host and port must match `JIRA_URL` / `CONFLUENCE_URL`; a mismatch (for example `http://` vs `https://`, `:8080`) makes attachment downloads return 401 — add the host to `MCP_ALLOWED_URL_DOMAINS`. HTTP transports warn when it is unset; it becomes required in v0.25. Attachment URLs on such a host must be https (v0.24.9). `JIRA_SSL_VERIFY=false` applies to the configured origin only.
- **Origin / Host checks.** With `ALLOW_GLOBAL_CRED_FALLBACK` or `IGNORE_HEADER_AUTH`, a request with a non-local `Origin` gets 403 unless listed in `FASTMCP_HTTP_ALLOWED_ORIGINS`; a loopback request with a foreign `Host` gets 421 unless listed in `FASTMCP_HTTP_ALLOWED_HOSTS` (v0.24.5).
- **Sessions are bound to the credential that opened them** (v0.24.8): a changed Bearer token gets 404 and must open a new session.
- **Filters.** `JIRA_PROJECTS_FILTER` / `CONFLUENCE_SPACES_FILTER` apply to every tool (v0.24.1), including epic/parent/link references (v0.24.2), path-segment IDs and empty arguments (v0.24.5), JQL naming other projects, rendered links and `jira_edit_comment` (v0.24.8), and `project` fields in create/update/transition payloads (v0.24.9). `jira_get_issue` costs one extra API call per epic link and `jira_edit_comment` two extra GETs when a filter is set.
- **Comment tools:** `confluence_add_comment` / `reply_to_comment` / `add_inline_comment` take `content_format` (`markdown` default, `storage` sent as is); a body starting with `<` is no longer treated as storage (v0.24.8).
- **Retries:** GET/HEAD/OPTIONS retry up to 3 times on 429/502/503/504 (`Retry-After` capped at 60 s via `ATLASSIAN_RETRY_MAX_RETRY_AFTER`); `ATLASSIAN_RETRY_TOTAL=0` disables (v0.24.0).

## Sources
See `references/sources.md`. Anchors: Tools Reference (toolset tables), Configuration (tool filtering + the v0.22 warning), HTTP Transport (file directory, URL allow-list).
