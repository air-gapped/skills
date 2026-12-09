---
name: netbox-best-practices
description: >-
  NetBox 4.2-4.7 deployment and upgrade knowledge the official netboxlabs/skills marketplace does not cover — deploying or upgrading NetBox on Kubernetes with the netbox-community helm chart (netbox-chart), external PostgreSQL/valkey wiring, API token bootstrap on 4.5+ (nbt_ v2 tokens), plugin installation in the official image, version-migration planning across 4.2-4.7, module type profiles, front/rear port (patch panel) API changes, OIDC/SSO group-to-role mapping, and NetBox with git as source of truth (one owner per object type, netbox-branching, two-way sync, YAML layout, GitLab CI with Ansible netbox.netbox, safe agent edits). Gap-filler only: for general NetBox data modeling, IPAM design, Diode, validation, or turning an auth backend on in the first place, prefer the official netbox-administration skill.
when_to_use: >-
  Trigger on "netbox helm", "netbox chart", "netbox kubernetes", "netbox upgrade", "netbox plugin install", "netbox api token bootstrap", "netbox 4.x breaking changes", "netbox oidc/sso group mapping", "netbox sso hardening", "netbox keycloak", OIDC via the helm chart (extraConfig wiring), or seeding/automation that must survive a NetBox version bump. Also on "netbox git", "netbox gitops", "netbox source of truth git", "netbox yaml repo", "export netbox to git", "netbox ansible ci", "netbox.netbox collection version", "netbox branching review", "agent edits netbox", "netbox mcp server", or "cables in yaml".
---

# NetBox Best Practices (helm, version deltas, SSO, git source of truth)

This skill COMPLEMENTS the official `netboxlabs/skills` marketplace
(`/plugin marketplace add netboxlabs/skills`). For data modeling, IPAM design,
API patterns, Diode ingestion, or validation, consult those skills first —
they are maintained upstream and authoritative. This skill covers five areas
they do not:

1. **netbox-chart (helm) deployment gotchas** → `references/helm-chart-gotchas.md`
2. **NetBox 4.2→4.7 version-delta cheat sheet** → `references/version-deltas.md`
   (the official `netbox` skill's version matrix covers 4.5–4.7 at API level)
3. **Modeling gaps**: module type profiles (4.3+), port-mapping rework (4.5) → `references/modeling-gaps.md`
4. **SSO/OIDC group→role mapping + hardening** → `references/sso-hardening.md`
5. **NetBox + git as source of truth, agent-first** → `references/source-of-truth-git.md`

Evidence labels: `[source]` = chart or NetBox source code (file cited);
`[docs]` = official docs or release notes; `[live]` = observed on a running install.

## Upgrading to 4.7 — gates [docs + live]

| Gate | What it means for a Kubernetes install |
|---|---|
| **Target 4.7.7 (floor 4.7.2)** | 4.7.0 breaks the SSO button under a restrictive `form-action` CSP ([#23112](https://github.com/netbox-community/netbox/issues/23112)) and its `pg_dump` restores without the hierarchy cascade triggers ([#23130](https://github.com/netbox-community/netbox/issues/23130)). 4.7.0–4.7.1 write the plaintext of tokens created by background bulk API requests into job results, readable by anyone who can view jobs ([#23196](https://github.com/netbox-community/netbox/issues/23196)) — replace any token created that way. Chart **8.3.116+ or 8.4.x = 4.7.6**: a chart pins one patch behind, so set `image.tag` to the 4.7.7 tag to run it; 8.3.66 is the last 4.6 chart; every chart→app pin: `references/version-deltas.md` §4.7 "Chart pins". Chart 8.4.0 changed the default to one Granian worker per pod ([helm-chart-gotchas.md](references/helm-chart-gotchas.md) §6). 4.7.4–4.7.7 behaviour changes (GraphQL circuit status enum, `auth_allowed` in the default SSO pipeline, cable-path retrace, permission fixes, REST writes that reference related objects by attribute now need the requesting user): `references/version-deltas.md` §4.7.4–4.7.7. |
| **PostgreSQL 15+ required; 14 dropped** | The upgrade script **aborts** on 14 — 4.6 only warned, so a cluster that upgraded cleanly to 4.6 can hard-fail here. Check the external DB's major version before bumping the image tag. |
| **The `ltree` extension must be available** | Trusted: the migration creates it as the NetBox DB user, which needs `CREATE` on the database (owning it is enough) — no superuser. A managed DB that restricts extension creation blocks it. |
| **Redis 6.0+ required; 5.x dropped** | Applies to the external valkey/Redis wiring. Valkey is 7.x-derived and unaffected; a pinned legacy Redis 5 sidecar is not. |
| **Selection custom fields change shape on read** | REST *and* GraphQL now return `{"value": "...", "label": "..."}` instead of the bare value. Writes still accept the raw value. Any seeding or reconciliation script that reads a selection custom field back breaks silently — it gets a dict where it expected a string. |
| **The mptt → ltree migration locks hierarchical tables** | `ACCESS EXCLUSIVE` on each hierarchical table (reads block too) while it backfills; minutes on a large install. Plan a window. |

**After the 4.7 roll**, run the steps in `references/version-deltas.md` §4.7
"After the roll": config-context cache rebuild (the image entrypoint skips it),
`housekeeping` CronJob off, POST-based SSO check, hierarchy-path check. Before
moving or restoring a 4.7 database, read §4.7 "Moving or restoring".

## Jumping 4.2 → 4.7: state these in the plan

| Gate | Fact |
|---|---|
| Order | Upgrade one minor at a time (4.2 → 4.3 → … → 4.7), never straight to the newest chart/image. |
| Chart values | Chart 6.0.0 renamed `redis.*` → `valkey.*`, `tasksRedis`/`cachingRedis` → `tasksDatabase`/`cachingDatabase`, secret keys `redis-password` → `tasks-password`/`cache-password`, `storageBackend`/`storageConfig` → `storages`: `helm-chart-gotchas.md` §7. |
| 4.5: Python | NetBox 4.5+ needs Python 3.12, 3.13 or 3.14; 3.10/3.11 are dropped. Rebuild a bare-metal venv or image on a newer Python. |
| 4.5: GraphQL | Filters on IDs or enums need an explicit lookup: `id: 123` becomes `id: {exact: 123}`. Arrived in **4.5**, not 4.3. |
| 4.5: REST | `/api/dcim/cable-terminations/` is read-only (set terminations via `/api/dcim/cables/`); token plaintext retrieval is gone (`ALLOW_TOKEN_RETRIEVAL` defaulted to False in 4.3, removed in 4.5). |
| 4.7: PostgreSQL | 15+ required; the upgrade script aborts on 14. |
| 4.7: custom fields | Selection values read back as `{"value","label"}`; writes still take the raw value. |

## The five rules that prevent the worst failures

1. **Never commit rendered helm templates.** With `superuser.password`,
   `secretKey`, and `apiTokenPeppers` left empty, every OFFLINE render
   regenerates them (`lookup` returns nothing without a live cluster), so
   `helm template` output contains fresh random secret material every time.
   Gitignore `template-*.yaml`. During a real `helm upgrade` the chart
   preserves existing values via `lookup`. [source: templates/_helpers.tpl]

2. **Name external Postgres clusters differently from the helm release.**
   Zalando names a Service after the cluster CR, so a CR named like the
   release fullname makes `helm install` fail with "invalid ownership
   metadata". CloudNativePG suffixes its Services (`-rw`/`-ro`/`-r`)
   but names its ServiceAccount, Role and RoleBinding after the cluster, and
   the chart creates all three under the release name. Use `<release>-postgres-cluster` or `<release>-pg`.

3. **Don't trust the chart's superuser `api_token`.** The chart generates one
   and mounts it, but the NetBox 4.5+ image entrypoint never seeds it (v2 peppered
   tokens can't be pre-seeded; it needs both `SUPERUSER_API_TOKEN` and `SUPERUSER_API_KEY`, and the chart sets only the first). v2 tokens also need `apiTokenPeppers`, `pynetbox` 7.6.0+, and `Bearer` in `nb_inventory`. Bootstrap real tokens via
   `POST /api/users/tokens/provision/`. Details + wire format in
   `references/helm-chart-gotchas.md#api-token-bootstrap`. [source+live]

4. **Plugins need a custom image.** `plugins:`/`pluginsConfig:` values are
   config-only (rendered into PLUGINS json); the official image ships zero
   plugin code. Build `FROM ghcr.io/netbox-community/netbox:<tag>` +
   `RUN uv pip install <plugin>` (the image venv has no `pip`). [source: configmap.yaml]

5. **Check the version-delta sheet before writing API automation.** The REST
   API broke meaningfully at 4.3 (services), 4.5 (tokens, port mappings) —
   code that worked on 4.2 fails on 4.6 in non-obvious ways. See
   `references/version-deltas.md`.

## When deploying fresh

Read `references/helm-chart-gotchas.md` end-to-end first — it is ordered as a
pre-flight checklist (external DB, valkey sentinel wiring, secrets layout,
first-boot expectations, metrics). First boot runs all Django migrations and
takes several minutes before the pod goes Ready; that is normal.

## When upgrading NetBox or writing automation against it

Read `references/version-deltas.md` — it lists what changed in each minor
release 4.2→4.7 with dates and PR numbers, plus two "anti-facts" (plausible
claims that are FALSE) to avoid repeating common misinformation.

## When putting NetBox data in git, or letting an agent edit NetBox

Read `references/source-of-truth-git.md`. The rule: every object type has
exactly one owner, git or NetBox; an edit on both sides, or a delete on one
side and an edit on the other, cannot be resolved automatically. Default to
ownership per object type (git owns sites, racks, device types, VLANs,
prefixes; NetBox owns interfaces, IPs, cables; everything exported to git
nightly). It has the pattern decision table with delete handling, the YAML
layout, GitLab CI plan/apply, safe agent write paths, MCP server choice, and
the `netbox.netbox` / `netbox-branching` version pins.

## When wiring SSO/OIDC (after the official skill gets it turned on)

Read `references/sso-hardening.md`. The official `netbox-administration` skill
covers enabling each backend; this file covers the gap it leaves: that the
`REMOTE_AUTH_SUPERUSER_GROUPS`/group-sync settings work ONLY with the
header/proxy backend — native OIDC/SAML ignores them and needs a custom
`SOCIAL_AUTH_PIPELINE` function to map IdP groups to NetBox roles — plus OIDC
backend gotchas (redirect URI shape, RS256-only default, PKCE off by default) and the
break-glass / header-spoofing / SSO≠API-token / associate_by_email hardening
rules. [source]

**Deploying SSO on the helm chart** (Keycloak etc.): start from the **worked
example at the end of `references/sso-hardening.md`** — the complete Keycloak
wiring [live] (client, mapper, values, pipeline module,
self-check, verification) — and read `references/helm-chart-gotchas.md` §9 — there are no dedicated OIDC chart
values (maintainers declined, netbox-community/netbox-chart#987); everything rides in `extraConfig`, custom
pipeline code must be volume-mounted as a `netbox.*` module, and the chart's
own `docs/auth.md` examples carry a dated KeycloakOAuth2 config (legacy /auth
URLs, pasted realm key) and a risky `associate_by_email` pipeline step.
