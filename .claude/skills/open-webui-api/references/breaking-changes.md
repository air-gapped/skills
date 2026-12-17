# Breaking-change ledger + pre-0.10 translation

The API is officially "experimental" (docs, verbatim: "this is an experimental setup and may undergo future updates for enhancement"). `/api/v1` is a namespace, not a stability contract — endpoints under it have been renamed and removed without notice. Historical rate: ~2 API-affecting breaks per quarter. **Triage step one on any instance: `GET /api/version`.**

## Ledger (verified against CHANGELOG.md + git history, v0.11.0 clone)

| Version | Date | API-affecting change |
|---|---|---|
| 0.5.0 | 2024-12-25 | folders, channels, evaluations routers added |
| 0.6.6 | 2025-05 | notes router; LICENSE gains branding clause |
| 0.6.19 | 2025-08-09 | SCIM 2.0 router (experimental); Docling moved to `/v1` (declared breaking) |
| 0.6.26 | 2025-08-28 | file upload gains `process_in_background` (async processing → poll status) |
| 0.6.34 | 2025-10-16 | **JWT default expiry: never → 4 weeks** — long-lived JWT automation dies silently |
| 0.6.35 | 2025-11-06 | `GET /api/v1/models/` → `/api/v1/models/list` (collision with OpenAI-compat alias) |
| 0.6.37 | 2025-11-24 | **`ENABLE_API_KEY` → `ENABLE_API_KEYS`, default flipped to OFF, no fallback for the old name**; key creation permission-gated; restriction vars renamed (those DO fall back); SCIM covered by key restrictions |
| 0.6.39 | 2025-11-25 | Docling envs consolidated into `DOCLING_PARAMS` (declared breaking) |
| 0.6.41 | 2025-12-02 | API keys → dedicated table (migration failures open-webui/open-webui#19797); signin rate limiter added |
| 0.6.42 | 2025-12-21 | legacy pre-KB document/tag collections removed |
| 0.8.0 | 2026-02-12 | analytics + skills routers |
| 0.8.6 | 2026-03-01 | terminals router |
| 0.9.0 | 2026-04-20 | automations + calendars routers; key endpoint-restrictions enforced on cookie + `x-api-key` transports (bypasses start 403ing); LICENSE contributor exemption dropped |
| 0.9.2 | 2026-04-24 | `CUSTOM_API_KEY_HEADER` added |
| 0.9.5 | 2026-05-09 | unauthenticated `GET /api/v1/retrieval/` removed |
| 0.9.6 | 2026-06-01 | key allowlist matched against routed path (another tightening) |
| 0.10.0 | 2026-06-29 | **`access_control` → `access_grants` (inverted defaults); config storage → flat dot-keys; filter `outlet()` runs on direct API calls by default (open-webui/open-webui#25650)** — API response bodies change; new 403s from permission enforcement on api-key view/delete, speech, image-edit; `ENABLE_RAG_LOCAL_WEB_FETCH`→`ENABLE_LOCAL_WEB_FETCH` (alias kept) |
| 0.11.0 | 2026-07-27 | **two new permission keys (`sharing.open_chats`, `access_grants.allow_groups`) that a hard-coded permissions POST silently revokes** (below); `X-Process-Time` header format changed; LDAP server-config gained 3 fields that an old-shaped PUT resets; `notifications` router added; `POST /api/v1/tasks/active/chats` removed; new `ENABLE_PLUGINS` kill switch makes function/tool lists return `200 []` |
| 0.11.4 | 2026-09-21 | Workspace model `id` must match `^\S+$` — whitespace/tabs refused on create, update and import (`ModelForm`/`ModelAccessGrantsForm`, `models/models.py`); an already-stored whitespace id keeps answering but can't be re-saved until renamed. `GET /images/config/url/verify` **removed**; image-connection tests now `POST /images/verify` with `{engine,url,key}` in the body, not the saved config (`routers/images.py`, commit `64bbdf7a`). A failure mid-stream on `/api/chat/completions` now closes with `data: {"error":{"message":"Chat completion stream failed"}}` + `data: [DONE]` instead of leaving the client hanging on an unfinished stream (`utils/middleware.py`, commit `c0fb36c9`). A tool call streamed with a JSON `null` function name is normalized to `""` and fails immediately as an unknown tool, instead of being persisted and resent to the endpoint on the next turn where a `null` name is invalid (open-webui/open-webui#29690). |
| 0.12.0 | 2026-10-10 | **Session JWTs bound to a per-account `session_stamp`** — password change and `POST /users/{id}/sessions/revoke` invalidate every JWT without Redis; out-of-band minted tokens must carry the stamp. **`ENABLE_MFA`**: signin returns a TOTP challenge, `/auths/add` stops returning a token, `/auths/mfa/*` router added. Rolling upgrades unsupported (schema changes, also 0.12.1). |
| 0.12.4 | 2026-10-25 | **Resource `update` endpoints ignore `access_grants`** — grants change only via `…/access/update` (models, knowledge, prompts, tools, skills, notes, folders, channels, calendars, shared chats); a disallowed audience there is a 403, no longer silently dropped. A ≤0.12.3 script that shares through `update` 200s and changes nothing. |
| 0.12.5 | 2026-10-29 | **Knowledge mutation responses trimmed** — `/{id}/update` (rename), `/{id}/access/update` and `/file/remove` return `files: []`; `/file/add` and `/file/update` only that file; `/files/batch/add` only the files that succeeded. A script reading the KB's file list from them must call the paginated `GET /knowledge/{id}/files`. New admin key routes: `POST /users/{id}/api_key/rotate` (returns the key once) and `DELETE /users/{id}/api_key`. Personal notification event `automation.run_failed` added. No migrations. |
| 0.13.0 | 2026-11-03 | **`GET /api/v1/tools/` lists only active tools** (new `tool.is_active`); `/tools/list` and `/tools/export` still include disabled ones, but `ToolForm` has no `is_active`, so re-importing an export brings disabled tools back as active. `POST /tools/id/{id}/toggle` takes no body and **flips** the state. Knowledge uploads can now 400/413 on admin or per-KB file-count/size limits (`POST /knowledge/{id}/files/validate` preflights). `/configs/subagents` limits are `int \| null` (null = unlimited, the new env default). Personal notification targets can no longer subscribe to `retrieval.content.process_failed` (the event itself still exists). Deleting a user also deletes their comments and inbox items. Rolling upgrades unsupported (3 migrations). |
| 0.13.4 | 2026-11-17 | **Image settings → `images.connections`**: `POST /images/config/update` takes a new body, and a ≤0.13.3 body returns 200 and **deletes every image connection**; the old per-engine config keys and env vars are no longer read; `POST /images/verify` → `POST /images/connections/verify` (`endpoint-map.md`, `config-system.md`). **Direct connections removed** (`direct.enable`, `direct.integrations.enable`, `features.direct_tool_servers`). `POST /configs/terminal_servers/{policy,lifecycle,refresh}` removed; Terminals server must be 0.4.0+. Chat responses: `share_mode` is now the saved sharing mode, reply permission moved to new `write_access`. Socket events for notes, comments, inbox and access changes moved from `events:note`-style names to typed messages on `events`. `GET /users/` now fills each user's `groups`. |
| 0.13.5 | 2026-11-25 | **Terminals → Machines**: `/api/v1/terminals/*` → `/api/v1/machines/*`, `/configs/terminal_servers` → `/configs/machines` (response key `MACHINE_CONNECTIONS`), no alias; old env names still read. Chat messages move to a `chat_message` table (batched, resumable migration; back up first, no rolling upgrade). Pin/move/archive/share responses no longer repeat the conversation: read `chat.history`. Files listed with `content=false` omit processing status (`/files/{id}/process/status`). `/analytics/messages` and `/analytics/models/{id}/chats` need `ENABLE_ADMIN_CHAT_ACCESS`. `GET /chats/` takes `limit` (≤60). `/health/db` answers 503 when the DB is down. |
| 0.14.0 | 2026-12-07 | **API keys stored hashed, shown once** (one-way migration `3b7e1c9a5f20_hash_api_keys`): `GET /auths/api_key` returns a hint `sk-…abcd`; existing keys keep working. **`/api/v1/tasks/*` → `/api/v1/system_model/*`**, config keys `task.*` → `system_model.*` (moved at startup); `/api/v1/tasks` is now folder tasks. **`/api/tasks*` removed** → `/api/v1/runs`, `/api/v1/chats/{id}/runs`. **Webhook and notification events renamed to past tense** (`auth.logged_in`, `chat.response_completed`; old names accepted on subscribe, never delivered). Arena → routers (`/evaluations/config` removed, `/configs/router_models`, env `ROUTER_MODELS`; `evaluation.arena.*` keys dropped). `POST /knowledge/reindex` admin-only. `team` principal type in `access_grants` (permission `access_grants.allow_teams`). Tool servers called Connectors (`/configs/connectors`, old path kept). Retrieval env vars drop `RAG_` (old names still read, keys unchanged). Automation API: `action` moves inside `data` with a `triggers` list (existing automations migrated). Workspace tool/function methods must be `async def`. New routers: teams, tasks, mcp, activity; three token-in-URL public routes (`endpoint-map.md`). Ollama models honour API request params only from here (open-webui/open-webui#35607). Rolling upgrades unsupported (9 migrations). |
| 0.14.1 | 2026-12-17 | **`GET /folders/shared` removed**: `GET /folders/` returns own and shared folders together; each item carries `write_access` (bool) where `permission` was. **`POST /utils/code/format` removed.** **Archived users**: `POST /users/{id}/archive` and `/restore` [admin]; an archived account's JWT and `sk-` key give 401, sign-in 403, and `GET /users/?archived=true|false` filters (omitted = both). SCIM `active:false` now archives a non-admin and keeps its role (was role `pending`); events `user.archived`, `user.restored`. OpenAI-proxy embeddings and Responses 404 on a model id no connection lists (no first-connection fallback). ColBERT rerankers need `colbert-ai==0.2.22` installed by hand. Machine headers `X-Terminal-*` → `X-Machine-*`; built-in tools merged (`create_tool` → `manage_tool` with `method`, `view_note` → `manage_note` `method=view`, `generate_video` takes `image_urls` list; `manage_automation` `folder_id` → boolean `folder`). `usage` reports `input_tokens_details`/`output_tokens_details`. New routers: `canvases`, `artifacts`, `pins`, `runtimes` (gated), SAML (gated). Database migrations; rolling upgrades unsupported. |

## Translating a ≤0.9.x script to 0.10.x

**ACLs.** Old: `"access_control": null` (public-read) / `{}` (private) / `{read:{group_ids:[...],user_ids:[...]}, write:{...}}`. New:

```json
"access_grants": [
  {"principal_type": "group", "principal_id": "<gid>", "permission": "read"},
  {"principal_type": "user",  "principal_id": "*",     "permission": "read"}   ← this IS "public"
]
```

Mapping: `null` → `[{user, *, read}]`; `{}` → `[]`; each `read.group_ids[i]` → `{group, gid, read}`, etc. **Defaults inverted**: omitted grants now mean *private*, where omitted `access_control` meant *public*. Files migrate to private regardless. Old-shape payloads are silently ignored (`extra='ignore'`) — the request 200s and does nothing to ACLs; that's the failure signature.

**Config.** Old export: nested blob. New: flat `{"ui.default_models": ...}` dict; import is a partial upsert. No API-level translation — re-derive keys from a fresh `configs/export`.

**Group membership.** Old habit: update group with replacement `user_ids`. New: `GroupUpdateForm` has no `user_ids`; use incremental `POST /groups/id/{id}/users/add` / `/users/remove`.

**Community content warning.** Blogs/scripts (and LLM prior knowledge) overwhelmingly teach the ≤0.6.x shapes, and some community accounts are outright backwards (e.g. claims that `/api/v1/chat/completions` was renamed to `/api/chat/completions` — in reality `/api/chat/completions` is primary and the `/api/v1` form is a later alias). When in doubt, the router source for the running version is the only authority.

## Translating a 0.10.x script to 0.11.0

**Permissions — read-modify-write, never POST a literal.** 0.11.0 adds `sharing.open_chats` (default false) and `access_grants.allow_groups` (default true) to the default-permissions dict (`config.py:1950,1955`). `has_permission` **denies on any missing path segment** (`utils/access_control/__init__.py:87-89`), so a script that POSTs a hard-coded 0.10-shaped body to `/api/v1/users/default/permissions` silently revokes group-based access grants for every non-admin. Always `GET`, mutate the returned dict, then `POST` it back.

**`sharing.open_chats` cannot survive an API save on 0.11.0 only (upstream bug, verified live; fixed in v0.11.1 — upgrade rather than work around).** `config.py:1950` defines the key and `routers/chats.py:2041` enforces it, but the server-side `SharingPermissions` model has no `open_chats` field (`routers/users.py:191-205`). Every `POST /api/v1/users/default/permissions` — including saves from the admin UI — drops the key, after which open chat sharing reads as denied. A live `GET` returns a `sharing` block with no `open_chats` at all. There is no API-side workaround; the value has to be restored in config storage directly.

**`X-Process-Time` is now fractional seconds** — was `str(int(elapsed))` (nearly always `"0"`), now `f'{elapsed:.6f}'` (`utils/asgi_middleware.py:174-177`). `int(resp.headers['X-Process-Time'])` raises `ValueError`.

**LDAP server config gained fields.** `LdapServerConfig` added `enable_group_management`, `enable_group_creation`, `attribute_for_groups` (`routers/auths.py:1256-1261`) and the handler upserts the full `model_dump()`. A 0.10-shaped PUT silently resets group management/creation to false. Same read-modify-write rule. Likewise `POST /auths/admin/config` gained `CHANNEL_MODEL_RESPONSE_MODE` (defaults back to `thread` when omitted).

**Read endpoints now redact by access level — back up with an admin token or lose data.** Three responses silently drop fields for callers without *write* access:

| Endpoint | Dropped | Condition |
|---|---|---|
| `GET /models/list` | `params` → `{}` (incl. the system prompt) | `not write_access`, i.e. not owner, no `write` grant, and not (admin ∧ `BYPASS_ADMIN_ACCESS_CONTROL`) — `models.py:197-200` |
| `GET /tools/id/{id}` | `content` (the tool source) | no write access — `tools.py:463` |
| `/api/models`, `/models/list`, `/models/id/{id}` | `meta.knowledge[].data.content` | always; a `field_validator` strips it **and `Models.get_*` rewrites `model.meta` in the DB** — not reversible by downgrading (open-webui/open-webui#27287) |

This is the dangerous shape for GitOps: a read-only service account exports, gets `params: {}`, and a later `import`/`sync` writes the emptied catalog back. Export with an admin token, and diff before syncing. `GET /models/export` is *not* stripped (`models.py:333`) — prefer it over `/models/list` for backups.

**Token accounting inverted.** `usage.prompt_tokens` / `completion_tokens` were cumulative across all model calls in a turn; they now report the **last call only**, while `input_tokens`/`output_tokens`/`total_tokens` stay cumulative (`utils/response.py`, open-webui/open-webui#27031). A 6-round tool loop bills as round 6 — silent undercount for any metering script.

**`updated_at` no longer moves on background writes.** `Chats.update_chat_by_id` gained `touch: bool = True`, and ~14 call sites pass `touch=False` (title generation, tags, sources, status, compaction, variables, note-chats). A chat can change materially without its timestamp moving — breaks `updated_at`-based incremental sync.

**Chat queries hide "internal" chats.** ~25 query sites add `WHERE meta->>'internal' IS NOT TRUE`; note-chats and sub-agent chats are stored as chats with `meta.internal=true`. List/search/export/count endpoints won't show them, so API counts will disagree with `SELECT count(*)` against the DB.

**Admins lost access to other users' automations.** The `user.role != 'admin'` exemption was removed — non-owners now get **404, not 403** (`routers/automations.py`), so fleet-wide automation management via an admin token reads as "deleted" rather than "forbidden".

**Upgrade-blocking, not API:** 0.11.0 adds a case-insensitive unique index on user email (`uq_user_email_lower`); the migration **raises `RuntimeError` and aborts startup** if `A@x.com` and `a@x.com` both exist — dedupe before upgrading, and stop provisioning scripts from creating case-variant duplicates. The release also declares **rolling upgrades unsupported** (schema changes; all instances must move at once), which breaks blue/green and rolling k8s deploys.

**Sockets/terminals accept JWTs only.** The new `get_verified_user_by_token` (`utils/auth.py:503-513`) calls `decode_token`, so `sk-` API keys do **not** authenticate socket.io or terminal handshakes — only JWTs do.

## Recurring upgrade-failure themes (GitHub, for triage matching)

- API keys break after upgrade: open-webui/open-webui#20673 (`ENABLE_API_KEYS=true` "doesn't work" — check permission gate too), open-webui/open-webui#20942 (keys → 500), the 0.6.37 rename+default-flip itself
- Migration failures on upgrade: open-webui/open-webui#19797 (missing user.api_key), open-webui/open-webui#21843 / open-webui/open-webui#21851 (0.7→0.8), open-webui/open-webui#24253 (Alembic multiple heads)
- Postgres-specific: open-webui/open-webui#21467 (groups 500 on GROUP BY); `utils/db/download` 400s by design
- SCIM: open-webui/open-webui#17964 / open-webui/open-webui#18039 (filter case-sensitivity), open-webui/open-webui#21280 (externalId, fixed 0.8.1), open-webui/open-webui#24501 (deactivate-on-deprovision request, closed with no fix — DELETE still hard-deletes)
- Streaming behind buffering proxies (IIS/ARR): open-webui/open-webui#24579; `CHAT_STREAM_RESPONSE_BUFFER` exists since 0.6.37

## 0.11.0 issues — triage status (re-checked 2026-11-04)

All closed; match a symptom to the version that fixed it before reporting.

- **open-webui/open-webui#27662 — SCIM deletes non-SCIM users**; a reporter's primary admin was pruned by their IdP. Scoped to directory-sourced accounts in v0.11.1; admin deletes refused in v0.12.2. See `events-scim.md`.
- **open-webui/open-webui#27595 — `/api/v1/messages` 502** (`AttributeError: ... AIOHTTP_CLIENT_TIMEOUT`) — fixed by PR open-webui/open-webui#27675 (merged 2026-08-24, v0.11.1). Still 502 on ≥ v0.11.1 = upstream connectivity, not this bug.
- **open-webui/open-webui#27607 — "Open Sharing" cannot be enabled** — the `sharing.open_chats` model gap; fixed in v0.11.1 by PR open-webui/open-webui#27609.
- **open-webui/open-webui#27655 — skill ids containing `/` are permanently unreachable** (405; UNIQUE on `skill.name` blocks recreation) — v0.11.1+ rejects non-path-safe ids at create (PR open-webui/open-webui#27660); ids stored earlier still need DB surgery.
- **open-webui/open-webui#27618 — writing to an older message makes it the branch tip and truncates visible history** (`POST /chats/{id}/messages/{message_id}`) — write side fixed after 0.11.0; the repair PR for chats already cut off was not merged, so those stay truncated.
- Also closed: **open-webui/open-webui#27641** agentic knowledge search with user-info header forwarding · **open-webui/open-webui#27622** idle timer polling · **open-webui/open-webui#27602** Tavily `fetch_url` `api_base_url` · **open-webui/open-webui#27610** torch import with all-remote engines (slim image drops torch in v0.11.4) · **open-webui/open-webui#27651** `runAsNonRoot: true` (k8s).
- Closed but useful for triage: **open-webui/open-webui#27645** docker restart loop on 10.2→11.0 was an empty `WEBUI_SECRET_KEY=` in the shipped compose file, **not** the migrations; **open-webui/open-webui#27581** connections with no access grants locked admins out when `BYPASS_ADMIN_ACCESS_CONTROL=false`.
