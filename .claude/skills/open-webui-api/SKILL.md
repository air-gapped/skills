---
name: open-webui-api
description: |-
  Administer Open WebUI entirely via its REST API (v0.11+): user/group lifecycle, permissions, model catalog GitOps (export/import/sync), knowledge/RAG pipelines, config-as-code, SCIM provisioning, event webhooks, and backup surfaces. Covers the 580+-path surface the official docs leave ~95% undocumented, the auth bootstrapping traps (ENABLE_API_KEYS default-off, JWT 4-week expiry, one unscoped key per user), and the 0.10.0 breaking changes (access_control→access_grants with inverted public/private defaults, flat dot-keyed config) that silently break every pre-0.10 script and most LLM training-data knowledge.
when_to_use: |-
  Trigger on "open-webui api", "open-webui automation", "provision open-webui users", "open-webui api key", "access_grants", "models/sync", "configs/import", "PersistentConfig", "ConfigVar", "open-webui scim", "custom_params", "chat_template_kwargs open-webui", "open-webui webhook events", "/api/v1/", "api_type responses", or any task scripting/automating an Open WebUI instance (create users, manage groups, sync model catalog, upload knowledge, read analytics) rather than clicking the UI. Also trigger on symptoms: "API returns HTML", "403 with valid API key", "changed an env var or Helm value and the setting stays the same after restart" (any setting, RAG ones too), "custom parameter shows [object Object]", "reasoning missing from API response". NOT for choosing embedding/reranker models (open-webui-embeddings), multi-pod scaling (open-webui-valkey-websocket), or generic OpenAI-API client questions.
---

# Open WebUI REST API administration — operator reference

Target: operators who script Open WebUI (create users, reconcile model catalogs, drive RAG pipelines, export configs) instead of clicking the admin UI. The API is officially "experimental" with no versioning policy, so every claim here is version-stamped. **First step on any instance: `GET /api/version`** — never trust `openapi.json`'s `info.version` (always says "0.1.0").

## Security floor: v0.12.2 published, latest release in practice

**Run the latest release (v0.14.0 as of 2026-12-08); v0.12.2 is the published
floor.** Every claim here is checked against v0.14.0; a file:line citation in
the references names the tag it was read at, often an older one.
v0.12.0, v0.12.4, v0.12.5, v0.13.0, v0.13.1, v0.13.5 and v0.14.0 ship security
fixes their notes do not list. Re-derive the floor when new advisories appear: the highest
`vulnerable_version_range` ceiling in
`gh api repos/open-webui/open-webui/security-advisories` — not the global
advisory database (trails by weeks), not `first_patched_version` (still `null`
on some).

Four of the advisories defeat things this skill teaches, so knowing the version
comes before trusting the permission model:

| CVE | Affected | Defeats |
|-----|----------|---------|
| CVE-2026-87016 | `>= 0.6.41, < 0.11.1` | **Sign in as another user** — wildcard characters in the OAuth subject claim, **on SQLite** |
| CVE-2026-70482 | `>= 0.8.0, < 0.11.0` | **Account takeover** — OAuth token exchange accepts tokens issued to *any* client |
| CVE-2026-87998 | `>= 0.10.0, < 0.11.1` | A non-admin deletes **admin-owned** external knowledge connections — i.e. the `access_grants` model below does not hold |
| CVE-2026-87999 | `< 0.11.1` | Any authenticated user reaches an internal platform channel via server-side web fetch |

Gate every scripted task on `GET /api/version`: below `0.12.2`, upgrade
first. Below `0.11.1`, results are also invalid: user identity is not
trustworthy (first two rows), so user and group-membership reconciliation
cannot be audited, and a permissions audit against the `access_grants` section
gives the wrong answer on `0.10.0`–`0.11.0` (third row).

The largest advisory class is cross-tenant and privilege bugs: ownership checked
at the wrong granularity, or a client-supplied `knowledge_id`, folder parent or
model metadata trusted instead of re-derived server-side. Any authenticated
caller reaches them, so any API token does. `open-webui-valkey-websocket`
§"Security floor" has the breakdown and why an authenticating reverse proxy does
**not** cover most of these.

## The API in 30 seconds

Four surfaces, one Bearer header (`Authorization: Bearer <jwt-or-api-key>`):

| Surface | What lives there | Examples |
|---|---|---|
| `/api/v1/*` | Resource CRUD — 37 routers at v0.14.0 (+2 feature-gated) | users, groups, auths, configs, models, knowledge, files, retrieval, tools, functions, prompts, chats, evaluations |
| `/api/*` | Runtime endpoints in main.py | `chat/completions`, `models`, `config`, `version`, `events` (webhooks), `usage` |
| `/ollama/*`, `/openai/*` | Authenticated proxies to backends | inference = user-level; model lifecycle + config = admin |
| `/ws` | socket.io | invisible to openapi.json |

Conditional mounts (404 when off): `/api/v1/scim/v2` needs `ENABLE_SCIM=true` (+restart), `/api/v1/analytics` needs `ENABLE_ADMIN_ANALYTICS` (default on).

Preflight before any scripted work (`$B` = base URL, `$T` = token):

```bash
curl -s $B/api/version | jq -e .version          # real version; jq failing = HTML came back (SPA trap — check the path)
curl -s -H "Authorization: Bearer $T" $B/api/v1/users/user/status | jq -e .role   # expect "admin" for admin endpoints; 401 = key disabled/expired; 403 = ENABLE_USER_STATUS off
```

Never probe an `sk-` key with `GET /api/v1/auths/`: from v0.12.0 it answers 403 `A human session is required.` to every API key, as do `/auths/mfa/{status,replace,recovery/codes}` and `/auths/sessions*`.

For multi-call scripts, source `scripts/owui-curl.sh`: `owui <METHOD> <path> [json]` wraps every call with the HTTP-2xx and JSON-content-type checks (the HTML-200 trap detector), and `owui_preflight [role]` runs the probes above.

Full endpoint inventory with per-route auth levels: `references/endpoint-map.md`.

## Auth — the trap zone (read before first request)

1. **API keys are off by default** since 0.6.37: `ENABLE_API_KEYS=true` required (the old `ENABLE_API_KEY` name is **silently ignored** — no fallback), plus admin role or `features.api_keys` permission (also default false). One unnamed, non-expiring `sk-` key per user; regenerate replaces it. **From v0.14.0 keys are stored hashed and shown once**: copy the key from the `POST /api/v1/auths/api_key` (or admin rotate) response; `GET` then returns only a hint (`sk-…abcd`), so a lost key is rotated, never read back. `DELETE /api/v1/auths/api_key` revokes the key outright with no replacement. From v0.12.5 an admin can rotate or revoke another user's key: `POST /api/v1/users/{id}/api_key/rotate` (returns the new key once) and `DELETE /api/v1/users/{id}/api_key`. Keys inherit the owner's full power — an admin's key can do everything, no scoping. Best practice: dedicated non-admin service accounts + `API_KEYS_ALLOWED_ENDPOINTS` allowlist (warning: restrictions on + empty list = keys can reach *nothing*).
2. **JWTs expire after 4 weeks** by default since 0.6.34 (was: never). Long-lived automation on a captured session token dies silently mid-quarter. **v0.12.0+: a password change or admin `POST /api/v1/users/{id}/sessions/revoke` kills every JWT of that account** (per-account `session_stamp`, no Redis needed) while its `sk-` key keeps working, so automation should run on an API key, not a session token. Single-session signout still revokes only when Redis is present — and **as of v0.11.4, a Redis error during that check fails open**: the token is accepted rather than the request failing, so a sign-out or password change may not actually cut access until Redis is reachable again. Don't treat "signed out" as enforced during a Redis outage.
3. **Headless bootstrap**: `WEBUI_ADMIN_EMAIL` + `WEBUI_ADMIN_PASSWORD` create the first admin at startup; or the first signup auto-promotes to admin and disables signup. **With `ENABLE_MFA` (v0.12.0+)** `POST /auths/signin` returns an authenticator challenge instead of a token and `POST /auths/add` returns no token — mint service-account API keys before turning MFA on, or enroll the account in TOTP via `/api/v1/auths/mfa/*` (human session only; API keys get 403).
4. SCIM is a separate universe: static `SCIM_TOKEN` bearer, not a JWT/API key.
5. Behind proxies that eat `Authorization`: send the key in `x-api-key` (`CUSTOM_API_KEY_HEADER`).

## The 0.10.0 break — unlearn the old shapes

Everything the community (and LLM training data) teaches about two core shapes died in 0.10.0 (2026-06-29). Old payloads are **silently ignored** (pydantic `extra='ignore'`) — scripts appear to succeed while doing nothing:

| Concept | Dead (≤0.9.x) | Current (0.10.0+) |
|---|---|---|
| Resource ACLs | `access_control: {read:{group_ids,user_ids},...}`, `null`=public, `{}`=private | `access_grants: [{principal_type:"user"\|"group"\|"team" (0.14.0+), principal_id:"<id>"\|"*", permission:"read"\|"write"}]` — **absent = private; public needs explicit `user:*` read grant** |
| Config export | one nested JSON blob | flat dot-keyed dict (`{"ui.default_models": ...}`); import = partial upsert |

0.11.0 adds a second break class — responses that **silently redact fields by access level** (`models/list` drops `params`, `tools` drops `content`), which can round-trip an emptied model catalog back through `import`/`sync`. Full ledger 0.6.19→0.14.0 with dates, issue numbers and both translation guides: `references/breaking-changes.md`.

## Task → reference routing

| Task | Read |
|---|---|
| Find an endpoint, check required role | `references/endpoint-map.md` |
| User/group lifecycle, model GitOps (`models/sync`), knowledge upload pipeline, backups | `references/admin-workflows.md` (verified curl sequences) |
| Config-as-code, applying config from a CI pipeline (import + verify), env-vs-DB precedence (docs: `ConfigVar`), connections, per-model request params | `references/config-system.md` |
| Which credential a CI job uses (API key vs password sign-in, OIDC sites) | `references/admin-workflows.md` |
| "Worked before upgrade, broken now" | `references/breaking-changes.md` |
| IdP provisioning (SCIM), audit/event webhooks | `references/events-scim.md` |
| Verify a claim / freshen | `references/sources.md` |

## Gotchas that cost hours (v0.11.0 through v0.14.0)

- **HTML-200 trap**: the SPA catch-all serves `index.html` with HTTP 200 for any unknown path. A typo'd endpoint "succeeds" with HTML. Always check `Content-Type: application/json`.
- **`/docs` and `/openapi.json` need `ENV=dev`** — the Docker image ships `ENV=prod`, so production instances return the SPA for both. Flipping to `dev` also skips the prod-only default `OLLAMA_BASE_URL` Docker rewrite — safe on external-connection setups, breaking on default-Ollama containers.
- **`configs/import` has no schema and two silent traps.** Unknown keys are stored and ignored. On v0.12.0+ a payload containing any `auth.mfa.*` key — every full export — sent with an `sk-` key is a 403 and imports nothing: strip those keys first. On v0.13.4+ the old image keys (`image_generation.engine`, `.openai.*`, …) import with a 200 and do nothing; image backends live in `images.connections`, and a pre-0.13.4 body sent to `POST /images/config/update` deletes them all. Commands: `references/config-system.md`.
- **Env vars only seed DB-backed settings** (the docs call them `ConfigVar` variables; `PersistentConfig` is the class name from before v0.9.6, still common in old posts): an env var seeds the DB when its key has no row yet; thereafter the DB value wins and env changes are silently ignored (`ENABLE_PERSISTENT_CONFIG=true` default). Exception: `oauth.*` stays env-driven unless `ENABLE_OAUTH_PERSISTENT_CONFIG=true`. With it on, provider settings saved through the API are used only from v0.13.0, and only after **every** worker restarts (providers load once per worker); before v0.13.0 the sign-in providers were built from env at import time whatever was saved. Change runtime config via the API, not the deployment env.
- **Connection `api_type: "responses"` changes the whole wire contract**: Open WebUI converts requests to the Responses API. vLLM-recipe knobs like `chat_template_kwargs` get dropped by the upstream (LiteLLM `/v1/responses` drops them); use the Responses-native `reasoning: {"effort": ...}` param instead. Also: `convert_responses_result()` discards reasoning items for **non-streaming** API callers — test reasoning with `stream: true`.
- **`custom_params` values must be JSON strings**, not nested objects: `{"custom_params": {"reasoning": "{\"effort\": \"medium\"}"}}`. The backend `json.loads`es strings; raw dicts work on the wire but render as `[object Object]` in the UI editor and get corrupted on UI save.
- **Change sharing only through the resource's access endpoint.** On v0.12.4+ `POST /api/v1/models/model/update` (and every other resource's update) **ignores `access_grants`**, so a grant change sent there 200s and does nothing. Use `POST /api/v1/models/model/access/update` `{id, access_grants}`, or the matching `…/access/update` route for knowledge, prompts, tools, skills, notes, folders, channels, calendars and (v0.14.0+) automations (`references/endpoint-map.md`). There, an audience the caller may not share with gets a **403**; on create it is silently stripped. Older versions: v0.11.2–v0.12.3 `update` replaces grants when the field is present (`[]` = private, omitted = kept), and v0.11.0–v0.11.1 return 500 when it is omitted.
- **v0.13.5/v0.14.0 moved routes and keys; an old path now answers GET with the HTML-200 page and POST with `405`.** `/api/v1/tasks/*` → `/api/v1/system_model/*` (config keys `task.*` → `system_model.*`); `/api/tasks*` → `GET /api/v1/runs` and `/api/v1/chats/{id}/runs`; Terminals → Machines (`/api/v1/machines`, `/configs/machines`); webhook events renamed to past tense (`auth.login` → `auth.logged_in`). A config export from ≤0.13.x replays the renamed keys with a 200 and no effect: re-export after upgrading. Full list: `references/breaking-changes.md`.
- **Pagination is inconsistent**: `/api/v1/users/` is hard-capped 30/page with no `limit` param; `/api/v1/chats/?page=` is 60/page, lowered by `limit` from v0.13.5; `GET /api/v1/chats/` **without `page` returns everything unbounded**.
- **Workspace-model list**: use `GET /api/v1/models/list` — bare `/api/v1/models` is the OpenAI-compat alias (collision, renamed 0.6.35).
- No general rate limiting (only signin: 15/3min/email). `CORS_ALLOW_ORIGIN` defaults `*`.
- Filter `outlet()` hooks run on direct API calls (streaming included) **since 0.10.0, on by default** — API response bodies can be rewritten by installed filter functions.

## Debugging pattern that works

When a parameter "doesn't arrive" at the backend, bisect the chain with an error probe: send the parameter with an **invalid type** (e.g. a string where a dict belongs) at each hop — direct to the upstream, then through Open WebUI. A hop that errors is forwarding; a hop that succeeds silently is dropping.