# Event webhooks + SCIM provisioning (v0.11.0)

## Outbound event webhooks (new in 0.10.x)

Nearly every admin-relevant action publishes a typed event; webhooks push them to a configured endpoint — the closest thing to a *domain-event* feed the API offers. For per-HTTP-request forensics (who/what/where/which client) use the audit log instead — see **Audit log** below; it has no read API but can stream to stdout.

```bash
curl $B/api/events -H "Authorization: Bearer $T"          # event catalog for this version
curl -X POST $B/api/events/webhooks -H "Authorization: Bearer $T" -H "Content-Type: application/json" \
  -d '{"name":"audit-sink","url":"https://collector.example.com/owui","enabled":true,
       "events":["auth.logged_in","auth.signed_up","auth.api_key.created","chat.all_deleted"],"targets":[]}'
# PUT /api/events/webhooks/{id} to edit, DELETE to remove
```

Event names are dot-namespaced strings (registry: `backend/open_webui/events.py`). Families as of 0.10.2: `auth.*` (login, logout, signup, password_changed, api_key.created/deleted, oauth_session.deleted), `chat.*` (created, deleted, deleted_all, imported, shared, archived, pinned, cloned, compacted, tag_added/removed, folder_updated), `channel.*` (+member/webhook subevents), `automation.*` (created/updated/deleted, run_started/completed/failed, enabled/disabled), `calendar.*` (+event subevents), plus model/config/user families; 0.13.0 adds `comment.created`, `comment.updated`, `tool.enabled`, `tool.disabled`. Pull the live catalog from `GET /api/events` rather than hardcoding — the registry grows per release. **v0.14.1 adds `user.archived` and `user.restored`** (admin archive and SCIM `active`). **v0.14.0 renamed events to past tense** (`auth.login` → `auth.logged_in`, `auth.logout` → `auth.logged_out`, `auth.signup` → `auth.signed_up`, `chat.deleted_all` → `chat.all_deleted`, `chat.finished` → `chat.response_completed`, `chat.failed` → `chat.response_failed`, `channel.message` → `channel.message_posted`, `calendar.alert` → `calendar.alert_triggered`, `config.terminal_servers.updated` → `config.machines.updated`, among others; map: `LEGACY_EVENT_NAMES` in `events.py`). Old names are still accepted when subscribing and stored subscriptions are migrated, but **payloads carry the new names**, so a receiver that matches on the event name must change. New families: `team.*`, `auth.mfa.*`.

Inbound (different feature): channels accept unauthenticated posts at `POST /api/v1/channels/webhooks/{webhook_id}/{token}` (token-in-URL).

## Audit log (per-request metadata)

Per-HTTP-request trail with the OWUI **user identity attached** — the one thing a front proxy's access log (Traefik) can't give you, since it can't decode the session cookie. No read API; it's a log stream. `AUDIT_LOG_LEVEL` (env, default `NONE`): `METADATA` = metadata only, `REQUEST`/`REQUEST_RESPONSE` add bodies. Entry JSON:

```
id, timestamp, user{id,email,role,name}, audit_level, verb,
request_uri, response_status_code, source_ip, user_agent, request_object, response_object, extra
```

Default sink is **file-only** (`AUDIT_LOGS_FILE_PATH`, default `DATA_DIR/audit.log`) — lost on a stateless pod with no PVC, and OWUI's chart has no sidecar to tail it. Stream it out instead (verified in `utils/logger.py` `audit_filter`):

```
ENABLE_AUDIT_STDOUT=True      # default False — audit records → container stdout (cluster log pipeline collects them)
LOG_FORMAT=json               # structured lines
ENABLE_AUDIT_LOGS_FILE=False  # optional: skip the ephemeral file
```

All audit vars are env-only (not DB-backed config).

## SCIM 2.0 (experimental, 0.6.19+)

The clean path for IdP-driven user/group lifecycle (Entra, Okta, Keycloak). Community edition — env-gated, not license-gated.

Enable (env-only, restart required — the router is mounted at startup):

```
ENABLE_SCIM=true          # legacy alias SCIM_ENABLED still read
SCIM_TOKEN=<long-random>  # static shared bearer; compared with hmac.compare_digest
SCIM_AUTH_PROVIDER=<oauth-provider-name>   # e.g. "oidc" — where externalId is stored; warning logged if unset
```

Base URL `/api/v1/scim/v2`, auth `Authorization: Bearer $SCIM_TOKEN` — **outside** the JWT/API-key system entirely (user tokens don't work here, SCIM token works nowhere else). 403 = SCIM disabled; 401 = bad token.

| Endpoint | Notes |
|---|---|
| `GET /ServiceProviderConfig`, `/ResourceTypes`, `/Schemas` | discovery, unauthenticated |
| `GET /Users?filter=...` | eq/ne/co/sw/ew/pr operators, incl. externalId; case-sensitivity is non-compliant (open-webui/open-webui#17964 / open-webui/open-webui#18039) |
| `POST|GET|PUT|PATCH /Users(/{id})` | create/read/replace/patch |
| `DELETE /Users/{id}` | **hard-deletes** the account, its chats and group memberships (from v0.13.0 also its comments and inbox notifications) — irreversible; v0.12.2+ answers 403 for admins. To deactivate, `PATCH` `active: false` (role → pending) |
| same set for `/Groups` | group membership sync |

Semantics that surprise IdP admins:
- `active: false` **archives** a non-admin account (v0.14.1+; role kept, sign-in and API keys blocked, data kept); `active: true` restores it and turns a role-`pending` account left by an older deactivation back into `user`. Below v0.14.1 `active: false` set role `pending` instead. SCIM **never touches an admin's `active`** (guard in scim.py) — archive or demote admins by hand.
- Since 0.6.37, API-key endpoint restrictions also cover SCIM paths (open-webui/open-webui#19168) — irrelevant for the SCIM token itself, but a restricted `sk-` key cannot probe SCIM endpoints.
- No soft-delete on deprovision: configure the IdP to **disable** (PATCH `active: false`) on unassign, not delete — a DELETE destroys the account and its chats.
- ⚠️ **SCIM scope = every account with an OAuth or SCIM link (v0.11.1+); password-only local accounts are invisible.** Below v0.11.1 `GET /Users` listed *every* account. OAuth-signup accounts are still in scope, so an IdP that prunes "users present in Open WebUI but not in the directory" deletes them — on < v0.12.2 including the **primary admin**. Before pointing an IdP at a populated instance, confirm the sync is additive-only, or that every OAuth-linked account exists in the directory.

Alternative without SCIM: trusted-header auth (`WEBUI_AUTH_TRUSTED_EMAIL_HEADER`, `..._GROUPS_HEADER` for group sync) auto-provisions at signin — pick one mechanism, not both.
