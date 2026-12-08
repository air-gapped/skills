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


# Sealed case sources (cases 11-15)

Written 2026-12-08 from upstream only, without reading the skill. Versions read: NetBox v4.7.6, netbox-chart netbox-8.4.4, netbox.netbox v3.24.0, pynetbox v7.9.0.

## 11-module-type-profile-attributes

| # | Assertion | Source |
|---|---|---|
| 1 | States that module type profiles were introduced in NetBox 4.3 and are managed at /api/dcim/module-type-profiles/ | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.3.md (v4.3.0 New Features #19002; REST API Changes) |
| 2 | States that a profile's attributes are declared as a JSON Schema in the profile's schema field (string, integer, number, boolean or enum choices, with optional required keys) | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.3.md; https://github.com/netbox-community/netbox/blob/v4.7.6/docs/models/dcim/moduletypeprofile.md |
| 3 | States that a module type is linked via its profile field and its values are written in the module type's attributes field, validated against the assigned profile's schema | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/models/dcim/moduletype.md (Profile, Attributes); https://github.com/netbox-community/netbox/blob/v4.7.6/netbox/dcim/api/serializers_/devicetypes.py (attributes = AttributesField(source=attribute_data)) |
| 4 | States that module types can be filtered by attribute value with attr_<attribute> query parameters (e.g. ?attr_capacity=960) | https://github.com/netbox-community/netbox/blob/v4.7.6/netbox/netbox/filtersets.py (AttributeFiltersMixin attribute_filter_prefix = "attr_") |
| 5 | States that assigning a profile is optional, and a profile may have no schema and serve only as a classification | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/models/dcim/moduletypeprofile.md; https://github.com/netbox-community/netbox/blob/v4.7.6/docs/models/dcim/moduletype.md |
| 6 | States that NetBox ships several default profiles as examples which may be modified or removed | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.3.md (v4.3.0 Module Type Profiles: "Several profiles have been included by default ... may be modified or removed") |

## 12-front-port-mappings-4-5

| # | Assertion | Source |
|---|---|---|
| 1 | States that NetBox 4.5 removed the rear_port and rear_port_position fields from front ports, replacing them with a PortMapping model | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.5.md (v4.5.0 Advanced Port Mappings #20564) |
| 2 | States that a front port now has a positions integer and a rear_ports list, each entry giving position, rear_port and rear_port_position | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.5.md (REST API Changes, dcim.FrontPort); https://github.com/netbox-community/netbox/blob/v4.7.6/netbox/dcim/api/serializers_/device_components.py (FrontPortMappingSerializer fields position, rear_port, rear_port_position) |
| 3 | States that rear ports gained a front_ports list for the same mappings, so mappings can be many-to-many in both directions | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.5.md (REST API Changes, dcim.RearPort) |
| 4 | States that front port templates changed the same way (rear_ports mapping list), so device type and module type imports need the new shape | https://github.com/netbox-community/netbox/blob/v4.7.6/netbox/dcim/api/serializers_/devicetype_components.py (FrontPortTemplateSerializer rear_ports) |
| 5 | States that netbox.netbox 3.23.0 is the first collection release whose netbox_front_port and netbox_front_port_template modules handle the 4.5 change, so older collection versions must be upgraded | https://github.com/netbox-community/ansible_modules/blob/v3.24.0/CHANGELOG.rst (v3.23.0 Minor Changes) |
| 6 | States that cable profiles were added in 4.5 and are optional; cables without a profile trace as before | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.5.md (v4.5.0 Cable Profiles #20788) |

## 13-chart-external-sentinel-postgres

| # | Assertion | Source |
|---|---|---|
| 1 | Sets postgresql.enabled: false and valkey.enabled: false so the bundled sub-charts are not deployed | https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/values.yaml (postgresql.enabled, valkey.enabled) |
| 2 | Uses externalDatabase (host, port, database, username) with existingSecretName and existingSecretKey (default key postgresql-password) for the password | https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/values.yaml (externalDatabase) |
| 3 | Sets TLS through externalDatabase.options, e.g. sslmode: verify-full (the chart default is prefer), with the CA available in the pod | https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/values.yaml (externalDatabase.options sslmode: "prefer") |
| 4 | Configures both tasksDatabase and cachingDatabase with sentinels as host:port strings and sentinelService set to the master group name, since host/port are ignored when sentinels are given | https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/values.yaml (tasksDatabase/cachingDatabase: "host and port are not used if sentinels are given"); https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/files/configuration.py (SENTINELS split on ":"); https://github.com/netbox-community/netbox/blob/v4.7.6/docs/configuration/required-parameters.md (Using Redis Sentinel) |
| 5 | Keeps the tasks and caching databases on different database numbers (chart defaults 0 and 1), because sharing one can lose queued tasks when the cache is flushed | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/configuration/required-parameters.md (REDIS warning on separate databases); https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/values.yaml |
| 6 | Supplies the Valkey passwords via existingSecretName/existingSecretKey (default keys tasks-password and cache-password) and notes that NetBox cannot pass separate credentials to the sentinels themselves (no SENTINEL_KWARGS), so the sentinels must not require auth | https://github.com/netbox-community/netbox-chart/blob/netbox-8.4.4/charts/netbox/values.yaml (existingSecretKey tasks-password/cache-password; comment "Netbox does not support configuring SENTINEL_KWARGS"); https://github.com/netbox-community/netbox/blob/v4.7.6/netbox/netbox/settings.py (sentinel settings: SENTINELS, SENTINEL_SERVICE, SENTINEL_TIMEOUT only) |

## 14-upgrade-4-7-ltree-maintenance

| # | Assertion | Source |
|---|---|---|
| 1 | States that NetBox 4.7 requires the PostgreSQL ltree extension, which the migration installs only if the NetBox role has CREATE on the database; otherwise grant CREATE or have a DBA run CREATE EXTENSION IF NOT EXISTS ltree beforehand | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.7.md (v4.7.0 ltree warning); https://github.com/netbox-community/netbox/blob/v4.7.6/docs/installation/upgrading.md (Verify Database Permissions) |
| 2 | States that the django-mptt to ltree migration takes ACCESS EXCLUSIVE locks on hierarchical tables (blocking reads and writes) and can take minutes on large installs, so a maintenance window is needed | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.7.md (v4.7.0 migration lock warning) |
| 3 | States that these migrations are not reversible in practice, so a database backup is the rollback path | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.7.md (v4.7.0: "not reversible in practice") |
| 4 | States that RQ queues must be drained before upgrading because queued webhook jobs fail with a TypeError after the send_webhook signature change | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.7.md (v4.7.0 Breaking Changes, send_webhook) |
| 5 | States that with RQ_DEFAULT_TIMEOUT at 60 seconds or less, WEBHOOK_DEFAULT_TIMEOUT must be set lower, or NetBox 4.7 refuses to start | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.7.md (v4.7.0 Breaking Changes, WEBHOOK_DEFAULT_TIMEOUT) |
| 6 | Recommends a later 4.7.x patch rather than 4.7.0, citing a fixed 4.7.0 issue such as hierarchy triggers lost on pg_dump restore (fixed in 4.7.1) or token plaintexts in background job results (fixed in 4.7.2) | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.7.md (v4.7.1 trigger warning; v4.7.2 warning #23196) |

## 15-ci-writes-changelog-background

| # | Assertion | Source |
|---|---|---|
| 1 | States that a changelog_message field on create, update or delete requests (single or bulk, since NetBox 4.4) is attached to the resulting change records, so the MR URL can be recorded | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/integrations/rest-api.md (Changelog Messages); https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.4.md (v4.4.0 REST API Changes) |
| 2 | States that from NetBox 4.7 bulk writes can be sent with ?background=true, which returns HTTP 202 with a job ID/URL that must be polled for the final status | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/integrations/rest-api.md (Background Processing) |
| 3 | States that a background request's payload is validated only when the worker runs, so a 202 does not mean success; the job's data/error fields hold the outcome | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/integrations/rest-api.md (Background Processing) |
| 4 | States that bulk operations are all-or-none, and from 4.7 a failed bulk request returns errors with the index of each offending object | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/integrations/rest-api.md (bulk all-or-none); https://github.com/netbox-community/netbox/blob/v4.7.6/docs/release-notes/version-4.7.md (v4.7.0 Breaking Changes, structured bulk errors) |
| 5 | States that the X-Request-ID response header (or request_id) can filter /api/extras/object-changes/?request_id=... to find what one request changed | https://github.com/netbox-community/netbox/blob/v4.7.6/docs/integrations/rest-api.md (X-Request-ID) |
| 6 | States that pynetbox 7.9.0 supports changelog_message on create, save, update and delete if the pipeline uses pynetbox | https://github.com/netbox-community/pynetbox/releases/tag/v7.9.0 (#793) |

