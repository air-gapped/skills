# Independent case sources (cases 05-10)

Written 2026-12-08 from upstream sources only, without reading the skill. Versions read: NetBox v4.7.6, netbox-chart netbox-8.4.4, netbox-docker 5.1.2, netbox-branching v1.2.4, netbox.netbox v3.24.0 and v4.0.0-rc.2, pynetbox v7.6.0.

## 05-chart-valkey-rename-upgrade

| # | Assertion | Source |
|---|---|---|
| 1 | States that the Bitnami Redis sub-chart was replaced by Valkey (chart 6.0.0), so redis.* values must become valkey.* | https://github.com/netbox-community/netbox-chart/releases/tag/netbox-6.0.0 |
| 2 | States that tasksRedis.* is renamed to tasksDatabase.* and cachingRedis.* to cachingDatabase.* | https://github.com/netbox-community/netbox-chart/releases/tag/netbox-6.0.0 |
| 3 | States that the default secret keys changed from redis-password to tasks-password and cache-password (matters for an existingSecret) | https://github.com/netbox-community/netbox-chart/releases/tag/netbox-6.0.0 |
| 4 | States that storageBackend and storageConfig were dropped in favour of a new storages value | https://github.com/netbox-community/netbox-chart/releases/tag/netbox-6.0.0 |
| 5 | States that the latest chart deploys NetBox 4.7, which requires PostgreSQL 15 or later, so the external PostgreSQL 14 must be upgraded before the NetBox upgrade | https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/Chart.yaml (appVersion v4.7.6); https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.7.md (v4.7.0 Breaking Changes) |
| 6 | Recommends upgrading NetBox one minor release at a time (4.2 -> 4.3 -> ... -> 4.7) rather than jumping straight to the latest chart | https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/docs/migrate.md |

## 06-v2-token-bootstrap-chart

| # | Assertion | Source |
|---|---|---|
| 1 | States that v2 tokens are sent as 'Authorization: Bearer nbt_<key>.<token>', while legacy v1 tokens use the 'Token' prefix | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/integrations/rest-api.md (Authenticating to the API) |
| 2 | States that v2 tokens require API_TOKEN_PEPPERS to be configured (at least one pepper, 50+ characters, integer IDs); without it v2 tokens are unavailable | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/configuration/required-parameters.md (API_TOKEN_PEPPERS) |
| 3 | Names the chart's apiTokenPeppers value (or the api_token_peppers key of an existingSecret) as the way to set peppers, and says peppers must not be removed or changed once tokens exist (rotate by adding a higher-numbered pepper) | https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/values.yaml (apiTokenPeppers, existingSecret) |
| 4 | States that on NetBox 4.7 a client can no longer set the token plaintext when creating a token via the REST API (the token field is read-only), so a predefined fixed token string cannot be imposed | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.7.md (v4.7.0 Breaking Changes) |
| 5 | States that a token's plaintext cannot be retrieved after creation (ALLOW_TOKEN_RETRIEVAL was removed in 4.5), so the bootstrap step must capture it when it is created | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/integrations/rest-api.md (Tokens); https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.5.md (v4.5.0 Breaking Changes) |
| 6 | Gives a concrete bootstrap path, such as POST /api/users/tokens/provision/ with a username and password, storing the returned token in a secret | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/integrations/rest-api.md (Initial Token Provisioning) |

## 07-upgrade-4-2-to-4-7-breaking

| # | Assertion | Source |
|---|---|---|
| 1 | States that NetBox 4.5 requires Python 3.12, 3.13 or 3.14, so the Python 3.11 venv must be rebuilt on a newer Python | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.5.md |
| 2 | States that NetBox 4.7 requires PostgreSQL 15 or later and its upgrade script aborts on an older PostgreSQL | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.7.md |
| 3 | States that from 4.5 GraphQL filters on IDs or enums need an explicit lookup, e.g. id: {exact: 123} | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.5.md |
| 4 | States that from 4.5 /api/dcim/cable-terminations/ is read-only and terminations must be set on the cable via /api/dcim/cables/ | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.5.md |
| 5 | States that token plaintext retrieval is gone: ALLOW_TOKEN_RETRIEVAL defaulted to False in 4.3 and was removed in 4.5 | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.3.md; https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.5.md |
| 6 | States that from 4.7 selection and multi-selection custom field values are returned as objects with value and label (e.g. {"value": "datacenter", "label": "Data Center"}), while writes still accept the raw value | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.7.md |

## 08-branching-install-docker-image

| # | Assertion | Source |
|---|---|---|
| 1 | States that netbox-branching 1.2.x requires NetBox 4.7.0 or later, so NetBox 4.6.3 needs the 1.1.x line (supports up to 4.6.x), or NetBox must be upgraded first | https://github.com/netboxlabs/netbox-branching/blob/v1.2.4/COMPATIBILITY.md |
| 2 | States that the database role needs CREATE on the database (GRANT CREATE ON DATABASE <db> TO <role>) because branching creates a schema per branch | https://github.com/netboxlabs/netbox-branching/blob/v1.2.4/README.md (Installation step 1) |
| 3 | States that DATABASES must be wrapped in netbox_branching.utilities.DynamicSchemaDict | https://github.com/netboxlabs/netbox-branching/blob/v1.2.4/README.md (Installation step 5) |
| 4 | States that DATABASE_ROUTERS must include 'netbox_branching.database.BranchAwareRouter' | https://github.com/netboxlabs/netbox-branching/blob/v1.2.4/README.md (Installation step 5) |
| 5 | States that netbox_branching must be the last entry in PLUGINS (after netbox_topology_views) | https://github.com/netboxlabs/netbox-branching/blob/v1.2.4/docs/netbox-docker.md (plugins.py comment) |
| 6 | Installs the plugin by building a derived image from the official NetBox image using uv pip install (the PyPI package is netboxlabs-netbox-branching), not pip install at container start | https://pypi.org/pypi/netboxlabs-netbox-branching/json (name and 1.2.4; https://pypi.org/pypi/netbox-branching/json returns 404); https://github.com/netboxlabs/netbox-branching/blob/v1.2.4/docs/netbox-docker.md; https://github.com/netbox-community/netbox-docker/wiki/Using-Netbox-Plugins; https://github.com/netbox-community/netbox-docker/blob/5.1.2/Dockerfile |

## 09-ansible-collection-version-matrix

| # | Assertion | Source |
|---|---|---|
| 1 | States that netbox.netbox 4.0.0 (a release candidate as of December 2026) requires NetBox 4.6 or later, so the 4.5.4 instance must stay on the 3.x collection (pin netbox.netbox:<4.0.0) | https://github.com/netbox-community/ansible_modules/blob/v4.0.0-rc.2/CHANGELOG.rst (Breaking Changes); https://github.com/netbox-community/ansible_modules/blob/v4.0.0-rc.2/README.md (Requirements) |
| 2 | States that netbox.netbox 3.24.0 and 4.0.0 require ansible-core 2.16 or later, so the ansible-core 2.15 environment must be upgraded or held at 3.23.1 | https://github.com/netbox-community/ansible_modules/blob/v3.24.0/CHANGELOG.rst; https://galaxy.ansible.com/api/v3/plugin/ansible/content/published/collections/index/netbox/netbox/versions/?limit=5 (requires_ansible per version: 3.23.1 >=2.15.0, 3.24.0 and 4.0.0-rc.2 >=2.16.0) |
| 3 | States that pynetbox 7.5 does not support v2 tokens; pynetbox 7.6.0 or later is needed for the 3.x collection | https://github.com/netbox-community/pynetbox/releases/tag/v7.6.0 |
| 4 | States that the 4.0.0 collection no longer depends on pynetbox or requests (it uses ansible-core's HTTP client) | https://github.com/netbox-community/ansible_modules/blob/v4.0.0-rc.2/CHANGELOG.rst (Major Changes) |
| 5 | States that nb_inventory in 3.x sends the 'Token' authorization prefix by default, so a v2 token must be given as token: {type: Bearer, value: nbt_<key>.<token>} | https://github.com/netbox-community/ansible_modules/blob/v3.24.0/plugins/inventory/nb_inventory.py (token option docs and Bearer example) |
| 6 | Notes that installing a release candidate needs an explicit version (e.g. netbox.netbox:==4.0.0-rc.2) or the --pre flag, as ansible-galaxy skips pre-releases by default | ansible-galaxy behaviour (pre-releases need an explicit version or --pre); 4.0.0-rc.2 as latest on https://galaxy.ansible.com/api/v3/plugin/ansible/content/published/collections/index/netbox/netbox/versions/?limit=5 |

## 10-oidc-group-mapping-pipeline

| # | Assertion | Source |
|---|---|---|
| 1 | States that REMOTE_AUTH_GROUP_SYNC_ENABLED / REMOTE_AUTH_GROUP_HEADER apply to HTTP-header (RemoteUserBackend) authentication, not to OIDC, so group mapping needs a custom SOCIAL_AUTH_PIPELINE step | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/configuration/remote-authentication.md |
| 2 | States that a custom SOCIAL_AUTH_PIPELINE replaces NetBox's default and must include social_core.pipeline.social_auth.auth_allowed, otherwise WHITELISTED_DOMAINS / WHITELISTED_EMAILS are not enforced (the chart docs' example pipeline lacks it) | https://github.com/netbox-community/netbox/blob/v4.7.6/netbox/netbox/settings.py (SOCIAL_AUTH_PIPELINE and auth_allowed warning); https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.7.md (v4.7.5, #23584); https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/docs/auth.md |
| 3 | States that the is_staff field was removed from the User model in NetBox 4.5, so setting user.is_staff has no effect; superuser comes from is_superuser and access from groups with object permissions | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.5.md (v4.5.0 Breaking Changes) |
| 4 | Keeps netbox.authentication.user_default_groups_handler in the pipeline (it applies REMOTE_AUTH_DEFAULT_GROUPS) | https://github.com/netbox-community/netbox/blob/v4.7.6/netbox/netbox/authentication/__init__.py (user_default_groups_handler); https://github.com/netbox-community/netbox/blob/v4.7.6/netbox/netbox/settings.py |
| 5 | Places the custom step after create_user/associate_user so the user exists, and reads the groups claim from the response passed to the step | https://python-social-auth.readthedocs.io/en/latest/pipeline.html; https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/docs/auth.md |
| 6 | Wires it through the chart: remoteAuth.enabled and remoteAuth.backends, SOCIAL_AUTH_PIPELINE via extraConfig, and the Python module mounted into the NetBox package path with extraVolumes/extraVolumeMounts | https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/docs/auth.md |

## Related upstream observations (not asserted)

- netbox-chart 8.4.4 puts only `superuser_api_token` into the superuser secret (https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/templates/secret.yaml, https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/templates/deployment.yaml); the image's super_user.py creates a v2 token only when both SUPERUSER_API_TOKEN and SUPERUSER_API_KEY are set and API_TOKEN_PEPPERS is non-empty (https://github.com/netbox-community/netbox-docker/blob/5.1.2/docker/super_user.py). So `superuser.apiToken` alone yields no API token on NetBox 4.5+ images.
- netbox-docker 4.0.0 (https://github.com/netbox-community/netbox-docker/releases/tag/4.0.0) moved from Nginx Unit to Granian, changed the container user from `unit` to `netbox`, and supports NetBox 4.5+ only.
