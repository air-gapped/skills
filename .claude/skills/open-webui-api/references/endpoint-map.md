# Endpoint map with auth levels — v0.11.0 (mounts and deltas re-checked at v0.13.4)

Roles: **[admin]** = `get_admin_user`, **[user]** = `get_verified_user` (role user/admin; resource ACLs apply on top), **[current]** = any authenticated identity incl. `pending`, **[public]** = no auth. API keys pass wherever JWTs do (key inherits owner's role), except routes marked [human session JWT] and the JWT-only websockets; SCIM uses its own bearer token.

Mounts come from `backend/open_webui/main.py` `include_router` calls; auth levels from each route's `Depends()`. Live-instance surface may differ only by feature flags (SCIM, analytics, channels) — diff the instance's `openapi.json` (needs `ENV=dev`) against this map, never assume version drift first.

## Mount table (main.py)

| Prefix | Router | Notes |
|---|---|---|
| `/api/v1/{pipelines,system_model,images,audio,retrieval,configs,auths,users,channels,chats,notes,models,knowledge,prompts,tools,skills,memories,folders,groups,files,functions,evaluations,utils,machines,automations,calendars}` | routers/*.py | calendar mounts at plural `/calendars`. v0.14.0: `system_model` was `tasks` (≤0.13.x); `machines` was `terminals` (≤0.13.4, renamed v0.13.5), no alias |
| `/api/v1/{teams,tasks,mcp,activity,runs}` | teams.py, tasks.py, mcp.py, activity.py, main.py | new in 0.14.0. `tasks` = folder tasks (14 routes [user]), not the old task-model router; `teams` 16 routes (`/teams/all` [admin], rest [user]); `mcp` = Open WebUI as an MCP server, [user], so API keys reach it; `runs`: `GET /api/v1/runs` [admin] → `{runs}`, `POST /api/v1/runs/{run_id}/cancel` [admin] |
| `/api/v1/{canvases,artifacts,pins}` | canvases.py, artifacts.py, pins.py | new in 0.14.1, unconditional, [user]. `canvases` and `artifacts` 403 when `canvas.enable` / `artifacts.enable` (env `ENABLE_CANVAS`, `ENABLE_ARTIFACTS`, default true) or the `features.canvas` / `features.artifacts` permission is off; both have `/{id}/access/update`. `pins`: `GET|POST /`, `DELETE /{resource_type}/{resource_id}` |
| `/api/v1/runtimes` | runtimes.py | new in 0.14.1, all [admin], only if `ENABLE_RUNTIMES` (default true, false under `OFFLINE_MODE`): install, update, restart, logs of Ollama / llama.cpp runtimes |
| `/oauth/saml/{login,metadata,acs}` | saml.py | new in 0.14.1, only if `SAML_IDP_METADATA_URL` is set (needs OAuth enabled; reuses the OAuth claim mappings) |
| `/api/v1/notifications` | notifications.py | new in 0.11.0; unconditional mount (`main.py:844` at v0.13.0); inbox routes added in 0.13.0 |
| `/api/v1/{auths/mfa,apps,search}` | mfa.py, apps.py, search.py | mfa from 0.12.0; apps and search present by 0.12.4 |
| `/api/v1/comments` | comments.py | new in 0.13.0; mounted unconditionally, but every route 403s "Comments are disabled" until `comments.enable` (env `ENABLE_COMMENTS`, default false) |
| `/api/v1/{videos,tether}` | videos.py, tether.py | new in 0.13.4, unconditional. Nested, not in main.py: `/api/v1/auths/sessions` (sessions.py, 0.13.1), `/api/v1/terminals/templates` (templates.py, 0.13.4; `/api/v1/machines/templates` from 0.13.5; grants must be read-only, else 400) |
| `/api/v1/analytics` | analytics.py | only if `ENABLE_ADMIN_ANALYTICS` (default true) |
| `/api/v1/scim/v2` | scim.py | only if `ENABLE_SCIM` (default false); toggle needs restart |
| `/ollama`, `/openai` | proxies | not under /api/v1 |
| `/ws` | socket.io | channels + streaming events |
| app-level `/api/*`, `/oauth/*`, `/health*` | main.py | see below |

## Auth character per domain

- **Admin-only routers** (every endpoint): pipelines, analytics.
- **Admin-heavy**: configs (23 admin / 2 user), functions (13 admin / 4 user — arbitrary server-side Python; note `GET /functions/` itself is [user]), auths admin-config block, groups (CRUD admin, listing user), evaluations config/feedback-admin/leaderboard, ollama model lifecycle, retrieval config/reset.
- **User-level routers** (0 admin endpoints): channels, calendars, memories, folders, notes, skills, prompts, automations, notifications, machines (terminals ≤0.13.4), teams (except `/all`), tasks (0.14.0 folder tasks).
- **User with admin escape hatches**: chats (admin: `/list/user/{id}`, `/all/db`, config), files (admin: `DELETE /all`), tools (admin: `/load/url`), models (admin: `/base`, `/sync`, `DELETE /delete/all`), knowledge (admin: `/external/*`, `/metadata/reindex`, `/reindex` from 0.14.0, `/{id}/export`), system_model (admin: `/config/update`; `tasks` ≤0.13.x).

## Key admin groups (prefix /api/v1 unless noted)

### users
- `GET /users/?query=&order_by=&direction=&page=` [admin] — 30/page fixed, returns `{users:[...incl group_ids], total}`
- `GET /users/all` [admin]; `GET /users/search` [user]
- `POST /users/{id}/archive`, `POST /users/{id}/restore` [admin] (0.14.1) — blocks sign-in and API keys, keeps data and groups, frees the seat; 403 on yourself and on the primary admin; `GET /users/?archived=true|false` filters
- `GET|POST /users/default/permissions` [admin] — global permission template (see config-system.md for shape)
- `GET /users/{id}`, `/{id}/groups`, `/{id}/oauth/sessions` [admin]
- ⚠️ `GET /users/{id}/info` and `/{id}/active` are **[user], not [admin]** (`routers/users.py:765,852`) — any verified user can read any other account's name, email, role, group memberships and online status by id. Treat as an info-disclosure surface when reviewing a deployment.
- `GET /users/{id}/preview` [admin] — enumerates every resource that user can reach across all their groups; the per-user twin of `/groups/id/{id}/preview` and the best "what can this account actually see?" audit call.
- `GET /users/default/permissions/defaults` [admin] — the shipped `DEFAULT_USER_PERMISSIONS` baseline (not live config); diff live against it to see what was customised.
- `POST /users/{id}/update` [admin] — partial: `{role?, name?, email?, password?, profile_image_url?}`; role change disconnects user's websockets. No separate role endpoint.
- `DELETE /users/{id}` [admin]. Primary admin (first user) is immutable to other admins.
- Deactivation = role `pending` (no active flag).

### groups
- `GET /groups/` [user, own groups for non-admins]; `POST /groups/create` [admin] `{name, description, permissions?, data?}` — **no members at create**
- `POST /groups/id/{id}/users/add|remove` [admin] `{user_ids:[...]}` — incremental, not replacement; invalid ids silently filtered
- `POST /groups/id/{id}/users` (list members), `GET .../export` (incl. user_ids), `GET .../preview` (audit reachable resources) [admin]
- `POST /groups/id/{id}/update` [admin] (no user_ids field); `DELETE .../delete` [admin]

### auths
- [public]: `POST /auths/signin|signup|signout|ldap` (signin rate-limited 15/3min/email w/ Redis; from 0.14.0 a browser with a known-device cookie is counted per device)
- `GET /auths/` [human session JWT from v0.12.0; `sk-` keys get 403] — session probe; key probe is `GET /users/user/status` [current]; `POST /auths/add` [admin] — create user, **returns a login token for the new user**
- `GET|POST /auths/admin/config` [admin] — ENABLE_SIGNUP, DEFAULT_USER_ROLE, JWT_EXPIRES_IN, ENABLE_API_KEYS, API_KEYS_ALLOWED_ENDPOINTS, feature toggles; invalid values silently dropped
- `GET|POST /auths/admin/config/ldap` + `/ldap/server`; `GET|POST /auths/admin/config/oauth` [admin]
- `POST|GET|DELETE /auths/api_key` [current] — self-service key (gated: ENABLE_API_KEYS + permission). From 0.14.0 keys are stored as SHA-256 hashes (migration `3b7e1c9a5f20_hash_api_keys`, one-way): only the POST response shows the key, `GET` returns a hint `sk-…abcd`
- v0.12.0+: `/auths/mfa/{status,challenge,enroll/start,enroll/confirm,verify,replace,recovery/codes,recover}` — TOTP enrolment and sign-in completion; the account-scoped ones need a human session JWT (`get_human_user` → API keys 403). `POST /users/{id}/sessions/revoke` [admin] — invalidates every JWT of the user, not its API key; refused (403) on the primary admin unless self.
- v0.13.1+: `/auths/sessions` — renewable sign-in sessions (used by the Tether desktop app). `POST /auths/sessions` [human session JWT] creates one and returns a refresh token plus a 15-min access token; `POST /auths/sessions/refresh` [public, takes the refresh token] rotates it and moves the idle expiry forward by `SESSION_EXPIRES_IN` (default `90d`, DB key `auth.session_expiry`), so a client that refreshes in time never expires. Also `POST /auths/sessions/{requests,exchange}` (loopback PKCE flow, `redirect_uri` must be `http://127.0.0.1:<port>`), `GET /auths/sessions`, `GET /auths/sessions/{id}/request`, `POST /auths/sessions/{id}/authorize`. Rate-limited 30/60 s per IP. No setting turns the endpoint off. Admin `sessions/revoke` and a password change end these sessions too.

### configs
- `GET /configs/export` [admin] — flat dot-keyed dump of ALL config; `POST /configs/import` `{config:{...}}` — partial upsert, no key validation; v0.12.0+ 403s for an API key when the payload has an `auth.mfa.*` key (`config-system.md`)
- `GET /configs/namespace/{ns}` [admin]
- `GET|POST /configs/connections`, `/configs/tool_servers` (+`/verify`; primary name `/configs/connectors` from 0.14.0, old path kept), `/configs/machines` (+`/verify`; `/configs/terminal_servers` ≤0.13.4, removed), `/configs/router_models` (0.14.0, Arena settings), `/configs/code_execution`, `/configs/models`; `POST /configs/suggestions` [admin]. `/configs/banners`: **POST is [admin], GET is [user]**.
- `POST /configs/terminal_servers/{policy,lifecycle,refresh}` [admin] — **removed at v0.13.4** (Terminals 0.4.0 has no policies). Server-side proxies that call an operator-supplied `{url}` with an operator-supplied bearer from inside the cluster (SSRF-shaped outbound surface). `refresh` with `reset: true` destroys running terminal sessions for a user or a whole policy.
- `POST /configs/oauth/clients/register` [admin] — RFC 7591 client registration toward OAuth-protected tool servers

### models (workspace presets)
- `GET /models/list` [user] (NOT bare `/models` — OpenAI-compat alias)
- `POST /models/create`, `GET /model?id=`, `POST /model/update` (grant handling is version-dependent; v0.12.4+ ignores `access_grants` — see SKILL.md gotchas), `POST /model/toggle?id=`, `POST /model/delete` [user+ACL]
- `POST /models/model/access/update` `{id, access_grants:[...]}` [user+perm] — the only grant writer on v0.12.4+; replace-all; 403 for a disallowed audience. Siblings: `/knowledge/{id}/access/update`, `/prompts/id/{id}/access/update`, `/tools/id/{id}/access/update`, `/skills/id/{id}/access/update`, `/notes/{id}/access/update`, `/folders/{id}/access/update`, `/channels/{id}/access/update`, `/calendars/{calendar_id}/access/update`, `/chats/shared/{id}/access/update`, `/automations/{id}/access/update` (0.14.0)
- GitOps: `GET /models/export` → `POST /models/import` (additive) → `POST /models/sync` — **only `/sync` is [admin]** (`models.py:488`); export/import are [user] plus an in-body `workspace.models_export` / `models_import` permission check (`models.py:315,347`), so a non-admin service account holding those permissions can dump and load the catalog. `/sync` is **declarative — it deletes models absent from the payload**.
- app-level: `GET /api/models` (effective list) [user], `GET /api/models/base` [admin], `GET /models/base/tags` [admin] — sorted distinct tags; the `tag` filter on `/models/base` is unusable without it, `POST /api/models/unload` [admin]

### knowledge + files + retrieval (RAG)
- `POST /knowledge/create` `{name, description, access_grants?}`; `GET /knowledge/{id}` (returns `files: null` since 0.11.0 — list files with `GET /knowledge/{id}/files?page=`, 30 per page); `/update`, `/delete`, `/reset` [user+ACL]
- `POST /files/` [user] multipart, `?process=true&process_in_background=true` → **poll `GET /files/{id}/process/status` until `completed`** before attaching (else 400)
- `POST /knowledge/{id}/file/add|update|remove` `{file_id}`; batch `/files/batch/add`; diff `/sync/diff`; `GET /{id}/export` [admin]
- `POST /knowledge/reindex` [user-perm; admin from 0.14.0], `/metadata/reindex` [admin]; 0.14.0 progress/stop: `GET|POST /retrieval/reindex`, `POST /retrieval/reindex/stop` [admin]
- `GET|POST /retrieval/config(/update)` [admin] — hybrid search, rerankers, extraction engines; `GET|POST /retrieval/embedding(/update)` [admin] — embedding engine switch (unloads old model)
- `POST /retrieval/delete` [admin] `{collection_name, file_id}` — the **only surgical vector-DB delete**; removes one file's entries instead of nuking the collection. Refuses a null-hash filter to avoid over-deleting (`retrieval.py:2895`).
- Danger [admin]: `POST /retrieval/reset/db`, `/reset/uploads`, `DELETE /files/all`

### audio + images (config — both hold provider secrets)

Neither router appears elsewhere in this map; a config-backup or secret-audit script that follows only the sections above silently skips both.

- `GET|POST /audio/config(/update)` [admin] (`audio.py:279,287`) — all TTS+STT settings **including engine API keys**; the update path reloads the faster-whisper model in-process (synchronous load on the pod).
- `GET|POST /images/config(/update)` [admin] (`images.py:271,276`) — through v0.13.3: image-generation config **including `AUTOMATIC1111_API_AUTH` and ComfyUI base URLs/keys**; validates size/steps (400 on bad `IMAGE_SIZE`), calls `set_image_model()`, emits `EVENTS.CONFIG_UPDATED`.
- `POST /images/verify` [admin] `{engine, url, key}` — reachability preflight before saving a broken image backend (v0.11.4–v0.13.3; the older `GET /images/config/url/verify` tested the *saved* config and is gone).
- **v0.13.4+ replaces the image config shape.** `GET /images/config` and `POST /images/config/update` carry `{ENABLE_IMAGE_GENERATION, ENABLE_IMAGE_PROMPT_GENERATION, ENABLE_IMAGE_EDIT, IMAGE_GENERATION_DEFAULT_MODEL, IMAGE_EDIT_DEFAULT_MODEL, IMAGE_CONNECTIONS: [{id, name, type, url, key, config}]}`; `IMAGE_CONNECTIONS` replaces the stored list and the two default models default to `''`, so always GET, modify, POST the whole object. **A ≤0.13.3 body (`IMAGE_GENERATION_ENGINE`, `IMAGE_SIZE`, …) returns 200 and deletes every image connection** — its old fields are ignored and the missing list is read as empty. Preflight is `POST /images/connections/verify` with one connection object (returns its models); `GET /images/connections/models` [admin] lists every model of the enabled connections, `GET /images/models` [user] those the caller may use. `/images/generations` and `/images/edit` reject a `model` that is not one of the caller's image models (a `<connection id>:<model id>` reference or a bare model id).

### functions / tools / pipelines
- functions [all admin — arbitrary server-side Python]: `/functions/create` `{id,name,content,meta}`, `/id/{id}/toggle`, `/toggle/global`, `/sync`, valves
- tools [user+ACL]: CRUD + valves; `POST /tools/load/url` [admin]
- pipelines [all admin, proxied to a pipelines server]: `/pipelines/list`, `/add` `{url, urlIdx}`, `/upload`, `/delete`, valves

### observability + ops
- analytics [admin]: `/analytics/{summary,daily,tokens,users,messages,models}`, `/analytics/models/{id}/chats|overview`. From 0.13.5 `/analytics/messages` and `/analytics/models/{id}/chats` also 403 unless `ENABLE_ADMIN_CHAT_ACCESS` (open-webui/open-webui#34720)
- events (app-level, [admin]): `GET /api/events` (catalog), `GET|POST /api/events/webhooks`, `PUT|DELETE /api/events/webhooks/{id}` — outbound event webhooks
- `GET /api/usage` [user]; `GET /api/tasks` [admin], `POST /api/tasks/stop/{id}` [admin] — **removed in 0.14.0**: use `GET /api/v1/runs`, `POST /api/v1/runs/{run_id}/cancel` [admin], per chat `GET /api/v1/chats/{id}/runs` → `{run_ids}`, `POST /api/v1/chats/{id}/runs/cancel|resume` [user]
- `GET /utils/db/download` [admin, `ENABLE_ADMIN_EXPORT`, SQLite only — 400 on Postgres]; `POST /utils/code/execute` [**user**]. `POST /utils/code/format` was removed in 0.14.1 (the editor formats in the browser). From 0.14.1 `db/download` streams a consistent SQLite snapshot, not the live file.
- chats admin: `GET /chats/list/user/{id}?page=` (needs `ENABLE_ADMIN_CHAT_ACCESS`), `GET /chats/all/db` (needs `ENABLE_ADMIN_EXPORT`); own export `GET /chats/all` (NDJSON stream)
- evaluations [admin]: `/evaluations/config` (removed 0.14.0 → `/configs/router_models`), `/feedbacks/list`, `/feedbacks/all/export`, `DELETE /feedbacks/all`; plus `GET /evaluations/leaderboard?query=` (Elo over all feedback), `GET /evaluations/leaderboard/{model_id}/history?days=` (default 30d), `GET /evaluations/feedbacks/models` (distinct model ids — cheap discovery before paging), `GET /evaluations/feedbacks/all/ids` (ids only, for diffing backups without pulling bodies)

### Inference surfaces (for completeness)
- `POST /api/chat/completions` (alias `/api/v1/chat/completions`) [user] — OpenAI shape + extras: `files:[{type:'file'|'collection',id}]` (RAG), `tool_ids:["server:mcp:<id>"]`, `params:{...}` per-request
- `POST /api/embeddings` (alias `/api/v1/embeddings`) [user]; `POST /api/message` / `/api/v1/messages` — Anthropic Messages-compatible [user]
- `/ollama/*`: inference [user], model lifecycle `api/pull|create|copy|delete|push|unload|ps` [admin], `GET /ollama/` [public], `api/version` [**user** since 0.11.0]. Also [admin]: `POST /ollama/verify` (probe a URL+key before saving — the ollama twin of `/openai/verify`), `GET /ollama/config` (reads the connection back, keys included, same trick as `GET /openai/config`), and `POST /ollama/models/download|upload` (+`/{url_idx}`) — **unbounded disk writes to `UPLOAD_DIR`**; download streams a GGUF from an allowlist of exactly HuggingFace and GitHub (`ollama.py:1588,1616`). **`GET /ollama/api/tags/{url_idx}` and `GET /ollama/api/version/{url_idx}` are [admin]-only** — the bare (no-index) forms stay [user] (v0.11.4, open-webui/open-webui#29619, `ollama.py:478-559`).
- `/openai/*`: `config(/update)`, `verify` [admin]; models/chat/completions/responses/audio [user]; `/{path}` catch-all passthrough gated by `ENABLE_OPENAI_API_PASSTHROUGH`. **`GET /openai/v1/models/{url_idx}` is [admin]-only**, same v0.11.4 fix (open-webui/open-webui#29619, `openai.py:1485-1496`) — script against the bare `/openai/v1/models` (or `/models/list`) for a non-admin service account.

## New in 0.11.0 (delta from 0.10.2: +21 routes, −1)

Only one addition is admin-gated; the rest are user-level. Route set diffed AST-wise across `v0.10.2..v0.11.0`, auth levels read from each handler's `Depends()`.

- **`GET|POST /configs/subagents` [admin]** — the only new admin surface. `SubagentsConfigForm`: `ENABLE_SUBAGENTS`, `SUBAGENTS_BACKGROUND_ENABLED`, `SUBAGENTS_MAX_CONCURRENT|MAX_ASYNC|MAX_ITERATIONS|MAX_OUTPUT` (from 0.13.0 `int | null`, `gt=0`; `''` and `0` save as null = unlimited, the new env default, and so does `-1` for CONCURRENT and ASYNC only), `SUBAGENTS_SYSTEM_PROMPT`. POST emits `EVENTS.CONFIG_UPDATED` (`routers/configs.py:778,786`).
- **`/notifications/*` [user]** — per-user outbound webhook targets, stored in `user.settings['notifications']`, not a table. `GET /events` (catalog), `GET|POST /targets`, `PUT|DELETE /targets/{id}`, `PUT /targets/{id}/default`, `POST /targets/{id}/test`. Double-gated: **404** if config `ui.enable_user_webhooks` (env `ENABLE_USER_WEBHOOKS`) is falsy, **403** for non-admins lacking the `features.webhooks` permission. Subscribable events (v0.11.0): `chat.finished`, `chat.failed`, `channel.message`, `calendar.alert` (0.14.0 names: `chat.response_completed`, `chat.response_failed`, `channel.message_posted`, `calendar.alert_triggered`; old names still accepted, payloads carry the new ones); `retrieval.content.process_failed` was offered until 0.12.5 and removed in 0.13.0, `automation.run_failed` added in 0.12.5 — read `GET /notifications/events` rather than hardcoding. Responses mask the URL (`config.url_masked`) — secrets never round-trip, so a GET cannot be used to back up a target's URL.
- `GET /users/usage` [user] — own token/message stats; query `days` (7–732) or `start_date`/`end_date` epoch-seconds.
- `GET /users/user/variables`, `POST /users/user/variables/update` [user] — chat variables; update **replaces** the whole dict and validates key regex / value length (400 on violation).
- `GET /folders/` [user] — own and shared folders in one list; each item has `write_access` (0.14.1; `GET /folders/shared` and the `permission` field are gone). `GET /folders/{id}/library` returns the folder's notes, canvases and artifacts.
- `POST /chats/read`, `POST /chats/{id}/unread`, `POST /folders/{id}/read` [user] — unread tracking; responses carry `folder_unread_counts`.
- `POST /chats/{id}/fork` [user] — needs the `chat.import` permission; 409 if the chat has active tasks or an unfinished assistant message.
- `GET|POST /notes/{id}/chat`, `GET /notes/{id}/chats` [user] — hidden note-attached chats (`internal_meta.type='note'`).
- `POST /ollama/v1/embeddings[/{url_idx}]` [user] — OpenAI-shaped embeddings proxy.
- **Removed**: `POST /api/v1/tasks/active/chats` (present in 0.10.2, gone in 0.11.0).

## New in 0.12.5 and 0.13.0 (+41 routes, −0 against 0.12.4)

AST route diff `v0.12.4..v0.13.0` (614 → 655 method+path routes; 0.12.5 alone +8). No surviving route changed its auth dependency.

- **0.12.5:** `POST /users/{id}/api_key/rotate` and `DELETE /users/{id}/api_key` [admin] — rotate returns the new key once (`Cache-Control: no-store`), 403s while API keys are off or when a non-admin target lacks `features.api_keys`, and only the primary admin may rotate the primary admin's key; delete works even with API keys off. `GET /analytics/sessions`, `/sessions/{chat_id}`, `…/messages/{message_id}/events`, `…/trace` [admin, and 403 unless `ENABLE_ADMIN_CHAT_ACCESS`]. `GET /chats/{id}/search/snippet`, `POST /notes/{id}/pages/update` [user].
- **0.13.0:** `/comments/*` (11 routes) [user]; `GET /notifications/inbox`, `/inbox/count`, `POST /inbox/open`, `PATCH /inbox/{id}` [user] (404 when `ENABLE_NOTIFICATIONS` is off); `POST /tools/id/{id}/toggle` [user + write access] and `POST /tools/id/{id}/mcp/app/rpc` [user]; `POST /knowledge/{id}/files/validate` [user + write access]; `GET /automations/{id}/runs/{run_id}` [user]; `POST /api/tasks/chat/{chat_id}/resume` [user].
- **0.13.0 terminals:** `…/terminals/{server_id}/browser/view/{sid}/{browser_token}/{path}` (all methods, plus a websocket; the segment was `{ticket}` before 0.13.4) has **no auth dependency** — a signed token in the URL authenticates it. The websockets `…/terminals/{server_id}/events`, `/desktop/stream`, `/desktop/audio`, `/execute`, `/execute/{process_id}/status` read a JWT from the first message, so **`sk-` API keys do not work there**.

### Public (no auth) — complete list, v0.11.0 (24 routes)

`/auths/signin|signup|signout|ldap`, `POST /auths/oauth/{provider}/token/exchange`, oauth login/callback/backchannel-logout, SCIM discovery trio (ServiceProviderConfig/ResourceTypes/Schemas), `GET|HEAD /ollama/`, channels inbound webhook `POST /api/v1/channels/webhooks/{webhook_id}/{token}`, `/health` (always 200), `/health/db` (503 `Database not ready`), `/ready` (503 until startup finished, or when the DB or configured Redis does not answer; use it as the readiness probe), `/api/config`, `/api/version`, `/api/changelog`, `/manifest.json`, `/opensearch.xml`.

v0.14.0 adds three public routes authenticated by a token in the URL: `GET|HEAD /api/v1/calendars/{calendar_id}/publish/{token}.ics` (published calendar), `GET|POST /api/v1/automations/hooks/{id}/{token}` (automation trigger; rotate with `POST /automations/{id}/token/regenerate`), and `GET /oauth/clients/{client_id}/metadata` (OAuth client metadata document).

Two that need calling out:

- **`GET /ollama/api/version` is NO LONGER public** — it gained `get_verified_user` in 0.11.0 (`routers/ollama.py:538`) and 401s anonymously (verified live). Unauthenticated liveness probes pointed at it break on upgrade. `GET /ollama/` itself is still public — use that instead.
- **`GET /chats/share/{share_id}` is now anonymously readable** when the share is "open" — 0.11.0 swapped `get_verified_user` for `get_optional_verified_user` (`routers/chats.py:1188-1193`). In 0.10.2 a share link still required a logged-in account. Security-posture change; audit existing share links after upgrading.

**Below v0.12.4, `ENV=dev` adds an unauthenticated 25th route.** `GET /api/v1/retrieval/ef/{text}` is registered only under `if ENV == 'dev'` and carries **no auth dependency at all** — anyone who can reach the instance can drive the embedding model with arbitrary text. On those versions do not set `ENV=dev` (the only way to expose `/openapi.json` and `/docs`) on a reachable deployment. v0.12.4 removed the route.
