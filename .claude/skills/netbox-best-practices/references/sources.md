# Sources

Freshened: 2026-12-13 — every row probed against v4.7.7 / chart 8.4.7 (appVersion v4.7.7; 8.4.5 is the first 4.7.7 chart, 8.4.4 the last 4.7.6) and the live docs. Of the NetBox source files cited `@v4.7.6`, only `requirements.txt` changed in v4.7.7 (Django 6.1.4, redis 8.2.0; social-auth-core 5.2.0 and social-auth-app-django 6.1.0 unchanged). Branching v1.2.5, diode 2.4.2 / plugin 1.19.2, mcp-server v1.5.1, pynetbox v7.9.0, ansible_modules 3.24.0 (4.0.0-rc.2 pre-release; #1634 still open), netbox-docker 5.1.2 unchanged; all docs URLs 200.

Dated index of every external source backing this skill's claims.

How the labelled claims were checked: the 4.2–4.6 `version-deltas.md` claims by a 3-vote adversarial panel against release notes, docs and source (2026-06); the 4.7 gates by the 4.7.0–4.7.6 release notes plus one live 4.6.10 → 4.7.3 hop (2026-10-27); the SSO `[source]` claims against the NetBox 4.6 and 4.7.6 authentication code; the Keycloak worked example by a live build (2026-09-15).

## ⚠ Version-lookup trap — `releases/latest` on `netbox-chart` returns the *operator*

The `netbox-community/netbox-chart` repo publishes **two products into one
release stream**: `netbox-<chart>` and `netbox-operator-<chart>`. As of
2026-12-07 the `isLatest` release is **`netbox-operator-1.2.228`**, while the
newest NetBox chart is **`netbox-8.4.4`** (2026-12-06).

So `gh release view --repo netbox-community/netbox-chart` reports an *operator*
version that looks nothing like a chart version, and enumerating without
filtering interleaves the two. Read the Helm index instead — it separates them
cleanly and carries `appVersion`:

```bash
curl -s https://charts.netbox.oss.netboxlabs.com/index.yaml \
  | yq '.entries.netbox[0] | {version, appVersion, created}'
# chart 8.4.4 / app v4.7.6 / 2026-12-06
```

| Source | What it backs | Last verified |
|---|---|---|
| netbox `docs/release-notes/version-4.5.md`, `version-4.3.md` @v4.7.6 | SKILL.md "Jumping 4.2 → 4.7": Python 3.12+ (3.10/3.11 dropped), GraphQL `{exact:}` lookups in 4.5, `ALLOW_TOKEN_RETRIEVAL` False in 4.3 / removed 4.5, cable-terminations read-only | 2026-12-08 |
| netbox-chart release netbox-6.0.0 notes; `charts/netbox/docs/migrate.md` @netbox-8.4.4 | helm-chart-gotchas §7: valkey/tasksDatabase/cachingDatabase renames, secret-key rename, `storages`, `worker.waitForBackend`; one-minor-at-a-time order | 2026-12-08 |
| netbox-chart `charts/netbox/Chart.yaml` at netbox-8.4.5 and netbox-8.4.6 (`gh api contents?ref=`) | version-deltas chart→app table: 8.4.5 (2026-12-09) and 8.4.6 (2026-12-10) both `appVersion: "v4.7.7"`; 8.4.6 is the latest netbox chart | 2026-12-11 | — |
| ansible_modules v3.24.0 `nb_inventory.py`, v4.0.0-rc.2 `CHANGELOG.rst`; Galaxy versions API `requires_ansible` (3.23.1 >=2.15.0; 3.24.0, 4.0.0-rc.2 >=2.16.0); pynetbox v7.6.0 release notes; netbox-docker 5.1.2 `docker/super_user.py`; netbox 4.7.6 `rest-api.md`, `version-4.7.md` (token field read-only) | helm-chart-gotchas §4 bootstrap constraints, source-of-truth-git version table | 2026-12-08 |
| netbox-branching v1.2.4 `README.md` (Installation), `COMPATIBILITY.md`, `docs/netbox-docker.md`; PyPI JSON (`netboxlabs-netbox-branching` 1.2.4; `netbox-branching` 404) | source-of-truth-git §B install line | 2026-12-08 |
| https://github.com/netbox-community/netbox/releases/tag/v4.7.0 | 4.7.0 upgrade gates in SKILL.md: PostgreSQL 14 dropped (15+, upgrade script aborts — 4.6 warned only); `ltree` extension required (trusted, auto-installed, no superuser); Redis 5.x dropped (6.0+); selection custom fields return `{value,label}` on read in REST and GraphQL, writes unchanged; `ipam.Service` `protocol`/`ports` → `port_mappings` (legacy pair still accepted by REST, ORM-read-only). Published 2026-09-02. | 2026-12-07 |
| netbox `docs/release-notes/version-4.7.md` @v4.7.6 (+ `version-4.6.md`) | 4.7.0–4.7.6: netbox-community/netbox#23196 token plaintexts in job results (4.7.0–4.7.1, fixed 4.7.2, replace affected tokens); `ltree` needs `CREATE` on the DB (owner suffices); mptt → ltree migration holds `ACCESS EXCLUSIVE` while backfilling; `upgrade.sh` runs `rebuild_config_context_cache` (deferrable, on-demand fallback); `housekeeping` deprecated 4.6 (netbox-community/netbox#21304), removed 4.7 (netbox-community/netbox#21565); 11 hierarchical models | 2026-12-07 |
| netbox `docs/release-notes/version-4.7.md` @v4.7.6 (netbox-community/netbox#23288) + commit 9674a8887, `docs/integrations/rest-api.md` | `?exclude=config_context` ignored on 4.7 (4.7.0 breaking change); `omit`/`fields` are generic REST params; 4.7.3 skips the config-context annotation when it is omitted (`test_config_context_not_loaded_when_omitted`) | 2026-12-07 |
| netbox `netbox/account/views.py` @v4.7.6 (`SocialAuthBeginView.post`) | netbox-community/netbox#23112 fix: `POST /oauth/begin/<backend>/` returns the IdP URL as JSON for script navigation | 2026-12-07 |
| netbox `requirements.txt` @v4.7.6 (social-auth-app-django :37, social-auth-core :38), @v4.7.0, @v4.6.10 | social-auth-app-django 5.9.0 → 6.0.1 → 6.1.0, social-auth-core 4.8.7 → 5.1.0 → 5.2.0; 4.7.3–4.7.6 unchanged | 2026-12-07 |
| netbox `settings.py` @v4.6.0, @v4.7.6 (`LOGIN_REQUIRED` FutureWarning; default `SOCIAL_AUTH_PIPELINE`, `auth_allowed` startup warning) + `authentication/__init__.py` @v4.7.6 | `LOGIN_REQUIRED` deprecated since 4.6.0, removal 5.0; default pipeline gained `social_core.pipeline.social_auth.auth_allowed` after `social_uid` in 4.7.5 (netbox-community/netbox#23584, closed 2026-11-09, milestone v4.7.5), a custom pipeline without it logs a warning; `configure_groups` / `_is_superuser` / `_is_staff` / `user_default_groups_handler` still present (find by name) | 2026-12-07 |
| python-social-auth/social-core `open_id_connect.py` @ tag 5.2.0 | OIDC defaults unchanged from 4.8.7: `DEFAULT_USE_PKCE = False` [:101], `JWT_ALGORITHMS = ["RS256"]` [:79], `USERNAME_KEY = "preferred_username"` [:74], `ID_KEY = "sub"` [:73] | 2026-12-07 |
| python-social-auth/social-app-django `social_django/views.py:36` @ tag 6.1.0 + CHANGELOG 6.0.0 | `auth` view is `@require_POST`; "Login views now always require POST requests" (6.0.0) → GET login start = 405 | 2026-12-07 |
| netbox-community/netbox-docker `docker/docker-entrypoint.sh` @ release (5.1.2, 2026-11-13) | entrypoint runs `migrate`, `trace_paths`, `remove_stale_contenttypes`, `clearsessions`, `reindex --lazy` — no `rebuild_config_context_cache` | 2026-12-07 |
| netbox-chart `values.yaml` @netbox-8.3.77 / @netbox-8.4.4, `templates/configmap.yaml:87` | `housekeeping.enabled: false` default from 8.3.77, CronJob command `manage.py housekeeping`; `LOGIN_REQUIRED: {{ toJson .Values.loginRequired }}`, `loginRequired: false` default | 2026-12-07 |
| github.com/netboxlabs/skills @ main (2026-10-16) | official coverage: `netbox/references/netbox-version-matrix.md` covers 4.5–4.7 API changes; module type profiles only as a `profile` field in `netbox-data-modeling` model-map, port mappings only in the Diode catalog; no helm chart and no OIDC group→role pipeline in `netbox-administration` | 2026-12-07 |
| https://netboxlabs.com/docs/netbox/getting-started/planning/ | SoT definition, 16-step order | 2026-12-07 |
| https://netboxlabs.com/docs/netbox/release-notes/version-4.2 | MACAddress objects | 2026-12-07 |
| https://netboxlabs.com/docs/netbox/release-notes/version-4.3 | module profiles, Service API break | 2026-12-07 |
| https://netboxlabs.com/docs/netbox/release-notes/version-4.4 | VLAN-to-site deprecation (netbox-community/netbox#19738) | 2026-12-07 |
| https://netboxlabs.com/docs/netbox/release-notes/version-4.5 | v2 tokens (netbox-community/netbox#20210), PortMapping (netbox-community/netbox#20564), cable-terminations read-only | 2026-12-07 |
| https://github.com/netbox-community/netbox/blob/main/docs/release-notes/version-4.6.md | RackGroup (netbox-community/netbox#20961), v1 deprecation (netbox-community/netbox#22128, removal v5.0), plaintext-once (netbox-community/netbox#22062 and netbox-community/netbox#22081) | 2026-12-07 |
| https://netboxlabs.com/docs/netbox/models/dcim/moduletypeprofile/ | profile JSON schema rules | 2026-12-07 |
| https://netboxlabs.com/docs/netbox/models/dcim/devicebay/ + modulebay/ | bay distinction rule | 2026-12-07 |
| github.com/netbox-community/netbox-chart `charts/netbox/templates/` | lookup preservation, api_token generation+mount, PLUGINS toJson, secret key projections | 2026-12-07 |
| netbox-chart `templates/secret.yaml`, `templates/worker/deployment.yaml`, `templates/deployment.yaml` @netbox-8.4.4 (and 8.3.97 + two `helm template` renders) | `api_token: {{ .Values.superuser.apiToken \| default uuidv4 }}` has no `lookup`; the worker's `checksum/secret` is `sha256sum` of all of `secret.yaml` (changes per render unless `superuser.apiToken` is set), the web Deployment's uses `common.utils.checksumTemplate` (`fromYaml`, first document only — stable); netbox-docker `super_user.py` creates a token only when both `superuser_api_token` and `superuser_api_key` exist, and the chart mounts no key | 2026-12-07 |
| github.com/netbox-community/netbox-docker/wiki/Using-Netbox-Plugins | §5 plugin install: image lineage (ghcr netbox image is built by netbox-docker), plugin_requirements.txt/Dockerfile-Plugins is compose-only, PLUGINS module-name vs PyPI dist-name | 2026-12-07 |
| github.com/netbox-community/netbox-chart `values.yaml` (image.registry/repository=ghcr.io/netbox-community/netbox) | §5 chart pulls the netbox-docker-built image; §5 init-container pip path | 2026-12-07 |
| github.com/netbox-community/netbox `netbox/netbox/api/authentication.py` @v4.7.6 (`TokenAuthentication.authenticate`) | `nbt_` prefix version inference (:44), `Invalid v{version} token` (:71) — unchanged since v4.6.2; the path never moved (earlier rows shortened it) | 2026-12-07 |
| github.com/netbox-community/netbox `netbox/netbox/authentication/__init__.py` | sso-hardening: REMOTE_AUTH_SUPERUSER/GROUP_SYNC are RemoteUserBackend-only (`RemoteUserBackend` :170-265 @v4.7.6 — `configure_groups` :178, `authenticate` :209, `_is_superuser` :247, `_is_staff` :263); `user_default_groups_handler` assigns flat REMOTE_AUTH_DEFAULT_GROUPS, no flag mapping (:385-403); `AUTH_BACKEND_ATTRS.update` :56, `get_auth_backend_display` :65 | 2026-12-07 |
| netbox `docs/release-notes/version-4.2.md` @v4.7.6 (netbox-community/netbox#16136, commit c60a0f4f5) + `settings.py`/`urls.py` @v4.7.6 | Django admin UI removed in 4.2 (disabled by default since 4.0, netbox-community/netbox#12325): no `admin` route, no `django.contrib.admin`; `social_django` still in `INSTALLED_APPS` (:510), so `UserSocialAuth` rows are created from the shell | 2026-12-07 |
| github.com/netbox-community/netbox `netbox/netbox/settings.py` | sso-hardening: default SOCIAL_AUTH_PIPELINE (@v4.7.6: includes `auth_allowed` since 4.7.5), only NetBox step is user_default_groups_handler; `SOCIAL_AUTH_*` import loop; `SOCIAL_AUTH_JSONFIELD_ENABLED = True` | 2026-12-07 (v4.7.6 tag) |
| https://hull.au/blog/netbox-authentik-oidc-sso/ + social-core @5.2.0 `pipeline/user.py` (`PROTECTED_USER_FIELDS`), `strategy.py:182` (`REDIRECT_IS_HTTPS`) | sso-hardening: SOCIAL_AUTH_PROTECTED_USER_FIELDS=['groups'] sign-in workaround, SOCIAL_AUTH_REDIRECT_IS_HTTPS. The netboxlabs auth overview and the authentik page no longer mention either setting; hull.au is the only writeup left | 2026-12-07 |
| https://netboxlabs.com/docs/netbox/administration/authentication/overview/, https://integrations.goauthentik.io/documentation/netbox/ (old docs.goauthentik.io path redirects; JS-rendered, read in a browser) | sso-hardening: SOCIAL_AUTH_PIPELINE / BACKEND_ATTRS docs; groups-claim prerequisite via a custom pipeline step | 2026-12-07 |
| helm repo charts.netbox.oss.netboxlabs.com | **latest chart 8.4.4 / app v4.7.6** (2026-12-06) — 8.4.0 (2026-11-27) is a minor bump, no major | 2026-12-07 |
| github.com/netbox-community/netbox releases | **NetBox v4.7.6** (2026-11-24) is latest (4.7.4 2026-10-27, 4.7.5 2026-11-10); no 5.0 yet, so the v1-token-removal-at-v5.0 claim stands | 2026-12-07 |
| netbox-chart `charts/netbox/docs/auth.md` + `docs/extra.md` | §9 chart SSO docs exist (Keycloak/GitLab examples, pipeline-mount pattern, extraConfig `*.yaml`-key mechanics); dated-example findings (legacy /auth URLs, KeycloakOAuth2 pasted key, associate_by_email) | 2026-12-07 |
| netbox-chart `files/configuration.py` + `templates/configmap.yaml` | §9.1 extraConfig deep-merge loader (`/run/config/extra/*/*.yaml` → module globals), remoteAuth → REMOTE_AUTH_* rendering (configmap.yaml:107-108) | 2026-12-07 |
| netbox-community/netbox-chart#987 (closed 2026-01) | §9.1 maintainers declined dedicated OIDC values — extraConfig is the supported path | 2026-12-07 |
| netbox-community/netbox-chart#945 (closed 2026-01) | §9.4 Python-literal-in-extraConfig pod crash; SOCIAL_AUTH_BACKEND_ATTRS YAML shape | 2026-12-07 |
| github.com/netbox-community/netbox `netbox/netbox/urls.py` (`oauth/` include :24), `settings.py` (`SOCIAL_AUTH_JSONFIELD_ENABLED`), `requirements.txt` @v4.7.6 | §9 /oauth/ mount → redirect URI shape (`oauth/begin/<backend>/` is :23); JSONFIELD_ENABLED already set; social-auth-core pin 5.2.0 (4.8.7 on 4.6) | 2026-12-07 |
| github.com/python-social-auth/social-core `social_core/backends/open_id_connect.py` @ tag 4.8.7 | sso-hardening OIDC gotchas: `name = "oidc"`, `USERNAME_KEY = preferred_username`, `JWT_ALGORITHMS = ["RS256"]`, `OpenIdConnectAuth(BaseOAuth2PKCE)` [:48] but `DEFAULT_USE_PKCE = False` [:94] — PKCE supported, **not** on by default; opt in via `SOCIAL_AUTH_OIDC_USE_PKCE = True` [:59]. **Corrected 2026-08-18** — the previous row said `True` and read as "works out of the box", which is backwards | 2026-12-07 |
| https://python-social-auth.readthedocs.io/en/latest/backends/oidc.html | SOCIAL_AUTH_OIDC_* setting names (OIDC_ENDPOINT/KEY/SECRET/SCOPE/USERNAME_KEY). `JWT_ALGORITHMS` and `USE_PKCE` are not on this page — they rest on the `open_id_connect.py` source rows | 2026-12-07 |
| https://github.com/netbox-community/netbox/discussions/19584 (+ younsl.github.io blog, **now 404 — dropped**) | corroboration: group-mapping-needs-custom-pipeline on k8s, pipeline ConfigMap-mount pattern in the wild. The discussion is still live; the blog corroboration is gone, so the claim now rests on the discussion plus the in-tree pipeline source | 2026-12-07 |
| netbox v4.7.1 release notes + netbox-community/netbox#23112, netbox-community/netbox#23130 | 4.7.0 SSO login button broken under `form-action` CSP; 4.7.0 `pg_dump` cannot restore the ltree cascade triggers; both fixed 4.7.1 (2026-09-15) | 2026-12-07 |
| netbox `docs/release-notes/version-4.5.md` @v4.7.6 (netbox-community/netbox#16137) + commit c0e4d1c1e (netbox-community/netbox#20306) | `User.is_staff` removed in 4.5.0, together with `REMOTE_AUTH_STAFF_GROUPS`/`_STAFF_USERS` (settings.py, remote-authentication.md); `RemoteUserBackend._is_staff` returns `is_superuser` @v4.7.6; `User(AbstractUser)` still has it @v4.4.0 | 2026-12-07 |
| netbox-community/netbox#23196 (milestone v4.7.2, closed 2026-09-24) | async bulk API writes stored plaintext v2 tokens in `Job.data` on 4.7.0–4.7.1 | 2026-12-07 |
| netbox-chart Helm index (`index.yaml`, `.entries.netbox[]`) | chart→app pins: 8.3.66 → 4.6.10 (last 4.6), 8.3.67–8.3.77 → 4.7.0, 8.3.78–8.3.90 → 4.7.1, 8.3.91 → 4.7.2, 8.3.92–8.3.97 → 4.7.3, 8.3.98–8.3.102 → 4.7.4, 8.3.103–8.3.115 → 4.7.5, 8.3.116–8.3.117 and 8.4.0–8.4.4 → 4.7.6 | 2026-12-07 |
| netbox-chart release notes 8.3.98–8.4.4; netbox-community/netbox-chart#1511 (diff: `values.yaml` `granian.workers: 1`, `templates/deployment.yaml` `GRANIAN_WORKERS`) | 8.4.0 (2026-11-27) sets one Granian worker per pod, previously 4; other non-bot changes: `service.ipFamilies`, `externalIPs`/`loadBalancerSourceRanges` rendering, `ingress.pathType` for plain string paths | 2026-12-07 |
| netbox `docs/release-notes/version-4.7.md` @v4.7.6, 4.7.4–4.7.6 sections; GitHub releases v4.7.4 (2026-10-27), v4.7.5 (2026-11-10), v4.7.6 (2026-11-24) | `version-deltas.md` §4.7.4–4.7.6: GraphQL `CircuitStatusEnum` `STATUS_` prefix (netbox-community/netbox#23469), sorl-thumbnail `thumbnail clear` note, concurrent PATCH fix (#23445), system-job reschedule (#22714), `auth_allowed` in default pipeline (#23584, closed 2026-11-09), `dcim.0245` migration fix (#23260), cable-path retrace `trace_paths --force` (#21960, #23490), `MAINTENANCE_MODE` write block (#23552), `netbox.graphql.query` logger (#23656), permission-check fixes (#23467, #23585, #23407, #23235, #23364, #23199, #23398, #23583) | 2026-12-07 |
| netbox-community/netbox#23696 (closed 2026-11-14), `upgrade.sh` and `core/management/commands/upgrade.py` @v4.7.6 | `netbox upgrade` (package install) runs `rebuild_config_context_cache` from 4.7.6; the container entrypoint (row above) still does not | 2026-12-07 |
| github.com/netbox-community/netbox-docker `Dockerfile` @release, tags 4.0.0–5.1.2; wiki `Using-Netbox-Plugins` (raw `.md`) | image venv is built by `uv venv` (no `--seed`, so no `pip`), `uv` copied to `/usr/local/bin`, `VIRTUAL_ENV=/opt/netbox/venv`; the wiki installs plugins with `uv pip install` and runs `collectstatic` for plugins with static files. Container run to confirm `pip` is absent was refused by the permission system, so the absence rests on the Dockerfile | 2026-12-07 |

Refresh cadence: run `/skill-improver freshen netbox-best-practices` when a new
NetBox minor (4.8/5.0) or netbox-chart major lands — the v1-token removal
(rescheduled to v5.0) and the PortMapping template-endpoint nuance are the two
claims most likely to change.

**2026-07-21 pass: the trigger did not fire.** NetBox is still on **4.6.x**
(v4.6.8) and the chart is still **8.x** (8.3.57, 2026-08-18), so no
version-delta claim was invalidated and the v5.0-token-removal schedule stands.
What did change: 23 chart patches and 3 NetBox patches. Also documented the
`netbox-chart` two-products-one-release-stream trap above — `releases/latest`
there returns `netbox-operator`, not the chart.

## source-of-truth-git.md — checked 2026-12-08

| Source | What it backs | Last verified |
|---|---|---|
| github.com/netbox-community/ansible_modules releases | 3.24.0 latest stable (2026-11-10); 4.0.0-rc.2 pre-release (2026-12-02), no 4.0.0 final | 2026-12-08 |
| ansible_modules issue #1634 | MAC duplicate / lower-case mac_address non-idempotent on 4.0.0-rc.2; open, no comments | 2026-12-08 |
| ansible_modules tree @v3.24.0 (`tests/integration/targets/v4.0`…`v4.5`), `requirements.txt`, `plugins/doc_fragments/common.py` | 3.24 integration-tested on NetBox 4.0–4.5; deps pynetbox, packaging, pytz; `headers` dict option | 2026-12-08 |
| ansible_modules @v4.0.0-rc.2: `CHANGELOG.rst`, `plugins/module_utils/netbox_client.py` (`self.headers.update(headers)`), `netbox_runtime.py` (check_mode skips writes), `plugins/modules/netbox_cable.py`, `docs/migrating-from-3.x.md` | 4.0 needs NetBox 4.6+, no pynetbox/requests, refuses unknown fields; headers merged into every request; cable `a_terminations`/`b_terminations` shape | 2026-12-08 |
| github.com/netboxlabs/netbox-branching `COMPATIBILITY.md`, releases | 1.2.4 latest (2026-11-20); 1.2.x = NetBox 4.7.x; 1.1.x = 4.4.1–4.6.x | 2026-12-08 |
| netbox-branching `docs/rest-api.md`, `docs/best-practices.md`, `docs/using-branches/syncing-merging.md`, `docs/configuration.md` | `X-NetBox-Branch` header; `commit: false` dry run on sync/merge/revert; edit-after-delete unmergeable; squash recovers duplicates; snapshot() needed or conflict detection skips; retention-bound sync; merge permission is a separate action; no setting confines a token to branches | 2026-12-08 |
| github.com/netboxlabs/diode README, releases; diode-netbox-plugin README, releases | Diode GA; server 2.4.2 (2026-12-02); plugin 1.19.2, 1.17.0+ for NetBox 4.7; NetBox Limited Use License 1.0 | 2026-12-08 |
| github.com/netboxlabs/netbox-mcp-server README, CONTRIBUTING, releases | Read-only by design; v1.5.1 (2026-12-07); `pip install netbox-mcp-server` | 2026-12-08 |
| https://netboxlabs.com/docs/platform-mcp/ | Platform MCP Server: GA on NetBox Cloud, Enterprise "coming", not downloadable | 2026-12-08 |
| netbox @v4.7.6 `core/api/urls.py`, `core/filtersets.py` (ObjectChangeFilterSet `time` range), `netbox/filtersets.py` (`last_updated`), `users/models/tokens.py` (`write_enabled`) | `/api/core/object-changes/?time_after=`; `last_updated` filter; read-only token flag | 2026-12-08 |
| github.com/netboxlabs/skills @dba5394 (`netbox-branching`, `netbox-automation-patterns/references/gitops-workflows.md`) | Official coverage of branch lifecycle and pipeline shapes; this file avoids duplicating them | 2026-12-08 |
| github.com/netbox-community/netbox releases v4.7.7 (2026-12-08) notes | `version-deltas.md` §4.7.4–4.7.7 rows: attribute-reference permission resolution (netbox-community/netbox#23943, #23944, #23942), pagination ordering fix (#23818), concurrent prefix fix (#23817); chart index 2026-12-09: 8.4.4 still pins v4.7.6; netbox-branching v1.2.5 (2026-12-09, COMPATIBILITY 4.7.0–4.7.x, bug fixes only); pynetbox v7.9.0 (2026-10-08); diode 2.4.2, plugin 1.19.2, mcp-server 1.5.1, ansible_modules 3.24.0/4.0.0-rc.2, netbox-docker 5.1.2 unchanged | 2026-12-09 |
| Own two-way sync in daily use on one install since 2026-12-26 (NetBox 4.7, GitLab CI); `assets/netbox-git-sync/` is an exact copy of it at its commit 1350408 | §C: base, three rules, deletion proofs, limits. 81 tests without a network; a VLAN taken each way and deleted again on the live install | 2026-12-31 |
| Not verified | Ansible `headers: {X-NetBox-Branch: …}` routing writes into a branch end to end | — |
