# netbox-chart (helm) deployment gotchas

Verified against netbox-chart 8.3.x–8.4.x source (`charts/netbox/templates/`). Chart repo:
`netbox-community/netbox-chart`; chart museum: `charts.netbox.oss.netboxlabs.com`.

Ordered as a pre-flight checklist for a fresh install.

Contents: §1 External PostgreSQL (naming collision, operator secrets,
one-way migrations) · §2 External Redis/Valkey sentinel wiring ·
§3 Chart-generated secrets + offline-render trap · §4 API token bootstrap ·
§5 Enabling plugins (UI catalog ≠ installer, two-part install, image lineage,
derived-image workflow, version-pin + migrations, no init-container) ·
§6 Operational defaults (housekeeping,
metrics, first boot, distroless preflight) · §7 Upgrade workflow ·
§8 Media storage: RWO-PVC-with-a-worker trap → migrate to S3 (zero-loss recipe) ·
§9 SSO/OIDC wiring (extraConfig delivery, backend choice, pipeline mount, type traps).

## 1. External PostgreSQL

- Set `postgresql.enabled: false`; configure `externalDatabase.*`.
- **Naming collision trap**: never name the cluster CR like the helm release
  fullname (e.g. release `netbox` ↔ cluster `netbox`).
  - Zalando emits a Service named after the CR → `helm install` fails:
    `Service "netbox" ... cannot be imported into the current release: invalid
    ownership metadata`.
  - CloudNativePG suffixes its Services (`-rw`/`-ro`/`-r`) but names its
    ServiceAccount, Role and RoleBinding after the CR; the chart creates all
    three under the release name.
  - Name the CR `<release>-postgres-cluster` or `<release>-pg`.
- Operator credential secrets can be consumed directly:
  `externalDatabase.existingSecretName: <operator-secret>` with
  `existingSecretKey: password`. The chart projects the key onto the
  `db_password` path the config reads — no key renaming needed. [source]
  CloudNativePG's `<cluster>-app` Secret works as-is; keep the database name
  and owner when moving the database to a new cluster, and only
  `externalDatabase.host` and `existingSecretName` change.
- Moving or restoring a 4.7 database: trigger checks in `version-deltas.md`
  §4.7 "Moving or restoring".
- The Django schema migration runs at pod startup inside `helm upgrade`.
  `helm rollback` cannot downgrade the schema — snapshot the DB before every
  upgrade.

## 2. External Redis/Valkey (sentinel)

Set `valkey.enabled: false`, then wire BOTH `tasksDatabase` (RQ, db 0) and
`cachingDatabase` (cache, db 1):

```yaml
tasksDatabase:
  sentinels:
    - my-valkey-0.my-valkey-headless:26379
    - my-valkey-1.my-valkey-headless:26379
    - my-valkey-2.my-valkey-headless:26379
  sentinelService: mymaster        # MUST equal the sentinel master group name
  existingSecretName: my-valkey-auth
  existingSecretKey: tasks-password
```

- `host`/`port` are fallback only; the sentinels list drives master discovery.
- Secret keys with hyphens are fine: the chart mounts them at underscore paths
  (`tasks-password` → `tasks_password`) matching what `configuration.py`
  reads — do not "fix" the key names. [source: deployment volumes]

## 3. Secrets the chart generates (and the offline-render trap)

With `superuser.password`, `secretKey`, and `apiTokenPeppers` left empty, the
chart generates them and **preserves them across upgrades via helm `lookup`**
[source: templates/_helpers.tpl — comment reads "Existing secret value
(preserved across upgrades via lookup)"].

`superuser.apiToken` is the exception: left empty it is a fresh `uuidv4` on
every render, real upgrades included, and the worker's `checksum/secret`
hashes that Secret — so every `helm upgrade` rolls the worker, even a no-op.
Pin `superuser.apiToken` to any fixed UUID (4.5+ never seeds it, §4) or set
`superuser.existingSecret`. [source: templates/secret.yaml,
templates/worker/deployment.yaml @netbox-8.4.4]

Consequences:

- `lookup` only works against a LIVE cluster. Offline `helm template`
  regenerates all of them on every render → rendered manifests contain
  secret-shaped random material and churn on every diff. **Gitignore rendered
  templates**; treat secret churn in offline template-diffs as expected noise,
  not a finding.
- `api_token_peppers` is auto-generated (one pepper, key "1") and preserved;
  rotating means ADDING a higher-numbered pepper, never removing old ones
  (existing tokens break otherwise). [docs]

## 4. API token bootstrap {#api-token-bootstrap}

The chart's `netbox-superuser` secret contains an `api_token` key
(`uuidv4`-generated [source: templates/secret.yaml]) and mounts it at
`/run/secrets/superuser_api_token` [source: templates/deployment.yaml] — but
**the NetBox 4.5+ image entrypoint never seeds it into the database**. Boot log says so
explicitly: `No API token was created for the superuser as SUPERUSER_API_TOKEN
and SUPERUSER_API_KEY are not set`. v2 peppered tokens cannot be pre-seeded
(the server stores only an HMAC).

For the generic v2 token mechanics (peppers, rotation, client libraries),
defer to the official `netbox-labs:netbox-api-integration` skill if installed;
the wire format itself is in `version-deltas.md` §4.5. The chart-specific
bootstrap, runnable end-to-end:

```bash
# provision password comes from the chart-generated secret:
PW=$(kubectl -n <ns> get secret netbox-superuser -o jsonpath='{.data.password}' | base64 -d)
RESP=$(curl -s -X POST https://netbox.example.com/api/users/tokens/provision/ \
  -H 'Content-Type: application/json' \
  -d "{\"username\":\"admin\",\"password\":\"$PW\",\"description\":\"bootstrap\"}")
CRED="nbt_$(echo "$RESP" | jq -r .key).$(echo "$RESP" | jq -r .token)"
kubectl -n <ns> create secret generic netbox-api-token --from-literal=token="$CRED"
# .token is shown exactly once — if the secret isn't captured here, re-provision
```

- Bootstrap constraints [docs, source]: v2 tokens need `API_TOKEN_PEPPERS` (chart: `apiTokenPeppers`, or the
  `api_token_peppers` key of an `existingSecret`); never remove or change a pepper once tokens exist.
  The plaintext cannot be read back after creation (`ALLOW_TOKEN_RETRIEVAL` is gone), and on 4.7 a client
  cannot choose the token string (the `token` field is read-only), so a fixed predefined token cannot be
  imposed: capture the provision response.
- Chart 8.4.4 puts only `superuser_api_token` in the superuser secret. The image creates a v2 superuser token
  only when **both** `SUPERUSER_API_TOKEN` and `SUPERUSER_API_KEY` are set and `API_TOKEN_PEPPERS` is non-empty,
  so `superuser.apiToken` alone yields no usable token on 4.5+.
- Clients: `pynetbox` 7.6.0+ for v2 tokens (7.5 sends the v1 `Token` prefix); `nb_inventory` in
  `netbox.netbox` 3.x defaults to the `Token` prefix, so give `token: {type: Bearer, value: nbt_<key>.<token>}`.
- Failure signature worth knowing: a bare 40-char token WITHOUT the `nbt_`
  prefix is parsed as a v1 token and rejected with `Invalid v1 token` — the
  prefix, not the auth keyword, selects the version.
  [source: netbox/netbox/api/authentication.py @v4.7.6]
- Read-only tokens for MCP/automation: authenticated
  `POST /api/users/tokens/` with `"write_enabled": false`.

## 5. Enabling plugins (custom image)

### 5.0 The UI catalog is discovery, not an installer

NetBox's **Plugins** page (`/plugins/`) lists hundreds of community plugins
pulled from the public netboxlabs registry. It is a *catalog* — there is **no
enable toggle**, and seeing a plugin there does NOT mean it is installed or
installable from the UI. A stock install shows the full catalog with zero
installed; that is the expected state, not a misconfiguration. Plugins are never
enabled from the web UI. [docs: netbox plugins catalog]

### 5.1 Every plugin needs TWO things — missing either is the usual failure

1. **The Python package present in the running venv** — pip-installed into the
   image NetBox actually runs.
2. **The plugin's name listed in `PLUGINS`** (helm `plugins:`). Per-plugin
   settings go in `PLUGINS_CONFIG` (helm `pluginsConfig:`).

Failure modes:
- In `PLUGINS` but package NOT installed → pod **crashloops** at startup
  (`ModuleNotFoundError`). This is the most common "I enabled it and NetBox
  died" report.
- Package installed but NOT in `PLUGINS` → silently **inert**, no error.

The chart values only ever render *configuration*, never code
[source: templates/configmap.yaml → `PLUGINS: {{ toJson .Values.plugins }}`,
`PLUGINS_CONFIG: {{ toJson .Values.pluginsConfig }}`]. The stock image carries
zero plugin code, so `plugins:` alone can never turn anything on.

### 5.2 Image lineage — why the netbox-docker wiki only half-applies

The chart pulls `ghcr.io/netbox-community/netbox`
[source: values.yaml `image.registry/repository`], and **that image is built by
the `netbox-community/netbox-docker` repo** (same artifact published to
ghcr.io and docker.io/netboxcommunity/netbox). So plugin READMEs that link the
[netbox-docker "Using NetBox Plugins" wiki](https://github.com/netbox-community/netbox-docker/wiki/Using-Netbox-Plugins)
*are* describing the base image — but that wiki's `plugin_requirements.txt` +
`docker-compose build` / `Dockerfile-Plugins` flow is for running netbox-docker's
**compose stack**, which a helm deployment does NOT use. The chart has no build
step; it pulls a finished image. Apply the wiki's *principle* (extend the image),
not its compose mechanics.

### 5.3 The chart-native workflow: derived image → registry → values

Build a thin image FROM the exact base tag, pinned per plugin:

```dockerfile
FROM ghcr.io/netbox-community/netbox:v4.7.6
# the image venv is created by `uv venv`: it has no pip; `uv` is on PATH and VIRTUAL_ENV is set
RUN uv pip install \
      netbox-topology-views==<ver> \
      <other-plugin>==<ver>
```

Push to a **private registry** (air-gap: Harbor is ideal — pull the base
through the proxy/cache, build, push the derived tag), then point the chart at
it AND list the plugins:

```yaml
image:
  registry: harbor.example.com
  repository: netbox/netbox-plugins
  tag: v4.7.6-plugins-1          # rev the suffix on every plugin/base change
plugins:
  - netbox_topology_views        # the PYTHON module name, not the PyPI dist name
pluginsConfig:
  netbox_topology_views: {}      # plugin-specific settings
```

A plugin that ships static files needs one more build step after the install:
`RUN DEBUG=true SECRET_KEY=<any 50+ character dummy> /opt/netbox/venv/bin/python /opt/netbox/netbox/manage.py collectstatic --no-input`.

Then `make diff` → `make upgrade`. Note `plugins:` wants the importable **module
name** (underscores, e.g. `netbox_topology_views`), which often differs from the
PyPI distribution name passed to `uv pip install` (hyphens, e.g. `netbox-topology-views`);
each plugin's README states its `PLUGINS` entry — use that verbatim.

### 5.4 Version pinning and migrations

- **Pin every plugin to the NetBox version.** Each plugin declares a compatible
  NetBox range in its metadata; a mismatch crashloops on boot. Rebuild
  the derived image on every NetBox minor bump — treat the plugin set as part of
  the upgrade, not a one-time step. [docs]
- **Plugins with models run Django migrations at pod startup**, exactly like a
  NetBox upgrade, inside the `helm upgrade` rollout. `helm rollback` cannot undo
  them → **`make db-backup` first** (same one-way rule as §1). Adding a plugin
  to a running instance is therefore a DB-mutating change, not just a config
  edit.

### 5.5 Don't use the init-container pip path in prod

The chart can pip-install at pod start via an init container, but that needs
internet (or a reachable PyPI mirror) on **every** pod start and makes the
running code non-deterministic — wrong for air-gapped or reproducible
deployments. Bake plugins into the image (§5.3) so the artifact is immutable and
pull-once.

## 6. Operational defaults worth flipping

- `housekeeping:` CronJob — keep it **off** on NetBox ≥4.6 (chart default
  since 8.3.77). It runs `manage.py housekeeping`: deprecated in 4.6 (NetBox
  runs those tasks itself), removed in 4.7, where an enabled CronJob fails. [source]
- `metrics.enabled: true` + `metrics.serviceMonitor.enabled: true` for
  prometheus-operator stacks; note there is a SECOND ServiceMonitor block
  under `metrics.granian.*` for the app-server's own metrics. [source]
- Chart ≥8.4.0 runs **one** Granian worker per pod (`granian.workers: 1`; 8.3.x ran 4). Memory per pod drops and per-pod request concurrency with it: scale with `replicaCount` (RWX media storage, §8) or set `granian.workers` back up. Sizing carried over from 8.3.x needs a recheck.
- First boot runs every Django migration before readiness — expect several
  minutes and startup-probe noise on a fresh install; it is not a crashloop.
- The release's image set includes `docker.io/rancher/kubectl` (hook) — it is
  DISTROLESS (no shell/sleep). When pre-pulling images with an idle-container
  DaemonSet, gate on every container having a non-empty `.imageID` instead of
  pod Ready; the kubectl container can never idle and crashloops by design.

## 7. Upgrade workflow notes

- **Chart 6.0.0 (NetBox 4.3) value renames** — an old values file silently loses these:
  `redis.*` → `valkey.*` (Bitnami Redis sub-chart replaced by Valkey); `tasksRedis.*` →
  `tasksDatabase.*`; `cachingRedis.*` → `cachingDatabase.*`; default secret keys
  `redis-password` → `tasks-password` and `cache-password` (set `existingSecretKey` when an
  `existingSecret` still has the old key); `storageBackend`/`storageConfig` dropped for
  `storages`; the worker waits for the backend via an init container that needs RBAC
  (`worker.waitForBackend`, `rbac`).
- The latest chart deploys NetBox 4.7, which needs PostgreSQL 15+: upgrade an external
  PostgreSQL 14 first. Step through the minors (4.2 → 4.3 → … → 4.7) one chart bump at a time.

- Vet chart bumps in layers: default-values diff → site-values diff →
  rendered-template diff (offline) → `kubectl diff` (live). The template
  layer is the only one that catches chart-side default flips on keys
  never set in the values file.
- Remember §3: secret churn in offline template diffs is expected; the
  lookup-preserved keys are stable across REAL upgrades, `api_token` only once
  `superuser.apiToken` is pinned.
- DB snapshot before `helm upgrade` (see §1 — migrations are one-way).

## 8. Media storage: the RWO-PVC-with-a-worker trap → use S3

By default the chart stores uploaded media (image attachments, device-type
images) on a **single ReadWriteOnce** PVC (`persistence.enabled: true`,
`accessMode: ReadWriteOnce`) that is mounted by **both** the web Deployment AND
the worker Deployment. This works only while both pods are co-scheduled on one
node. A node reboot/drain that reschedules them onto **different** nodes
deadlocks — RWO can't multi-attach, so the pod on the node without the volume
hangs in `Init:0/1` forever (volumes mount before init containers, so even a
trivial `mkdir` init never starts). "Pods should just recover" does NOT hold
here; there is no co-scheduling rule by default. The chart's own values comment
admits it: *"ReadWriteMany PVC(s) are required if replicaCount > 1."*

What's actually on that PVC: **only uploaded files** (`image-attachments/`,
`devicetype-images/`, regenerable `cache/`) — a few MB. ALL real data
(devices, IPAM, cables) is in **Postgres**, which has no such problem (each
replica owns its own RWO volume). So the whole headache is over a photo folder.

**Fix — move media to object storage; do NOT reach for CephFS/RWX.** NetBox
supports S3 natively (the official image already ships `django-storages` +
`boto3`). Point it at any S3 (Ceph RGW / MinIO / AWS); web+worker become
stateless and reschedule anywhere. Chart wiring:
```yaml
storages:                       # merged as DEFAULT_STORAGES | STORAGES, so only override default
  default:
    BACKEND: storages.backends.s3.S3Storage
    OPTIONS:
      bucket_name: netbox-media
      endpoint_url: https://s3.example.com   # PUBLIC/browser-reachable host — NetBox mints presigned image URLs the browser must load
      region_name: <rgw-zonegroup-api_name>  # Ceph RGW: `radosgw-admin zonegroup get | .api_name`
      addressing_style: path                 # REQUIRED for custom endpoints — virtual-host style becomes bucket.host, which a SAN-scoped cert won't cover
extraEnvVarsSecret: "netbox-media"  # AWS_ACCESS_KEY_ID/AWS_SECRET_ACCESS_KEY → boto3 reads from env; keep keys out of values
worker:      { extraEnvVarsSecret: "netbox-media" }
housekeeping:{ extraEnvVarsSecret: "netbox-media" }   # only while the housekeeping CronJob is enabled (§6)
persistence: { enabled: false }     # drops the shared RWO PVC; media volume falls back to per-pod emptyDir
```
Gotchas learned the hard way:
- **Don't bother with an ObjectBucketClaim if the RGW cert is Let's Encrypt.**
  The rook operator provisions OBC buckets via the RGW admin API over the
  internal `*.svc` name; an LE cert only covers public names and can't carry an
  internal SAN, so the admin call fails TLS verification and the OBC stays
  `Pending`. Provision the bucket+user with `radosgw-admin` instead.
- **Migrate with zero loss:** tar the media dir off-cluster FIRST, `mc mirror`
  it into the bucket preserving relative paths (DB stores those paths), set the
  PV `reclaimPolicy: Retain` before disabling persistence, THEN upgrade and
  verify an image returns HTTP 200 from S3 before trusting it.
- The media `STORAGES` config rides in the **netbox-config Secret**, so `make
  diff`/`kubectl diff` masks it (`***`); verify the change in the rendered
  `template-*.yaml` (unmasked) instead — and remember the secret_key/peppers
  churn in that diff is the §3 offline-render false positive, preserved on the
  real upgrade.

## 9. SSO / OIDC wiring via the chart

The chart ships its own SSO docs — `charts/netbox/docs/auth.md` (worked
Keycloak + GitLab examples incl. the pipeline-mount pattern) and
`charts/netbox/docs/extra.md` (extraConfig mechanics). Read those first; this
section is the corrections and deltas. Group→role mapping and hardening live in
`sso-hardening.md`.

### 9.1 There is no dedicated OIDC value — extraConfig IS the supported path

Maintainers explicitly declined adding `remoteAuth.oidc.*` preset values
("to keep the chart as simple as possible… as soon as one is implemented,
others must as well") [source: netbox-community/netbox-chart#987, closed 2026-01]. The
wiring is:

- `remoteAuth.enabled` + `remoteAuth.backends` render
  `REMOTE_AUTH_ENABLED`/`REMOTE_AUTH_BACKEND` [source: templates/configmap.yaml:107-108].
- ALL `SOCIAL_AUTH_*` settings ride in `extraConfig`. The chart's
  `files/configuration.py` deep-merges `/run/config/netbox/netbox.yaml` plus
  every extraConfig mount's `*.yaml` files into the config module's globals
  [source: files/configuration.py `_load_yaml`], and NetBox imports every
  `SOCIAL_AUTH_*` name from the configuration module
  [source: netbox/netbox/settings.py `SOCIAL_AUTH_*` import loop @v4.7.6].
- Secrets/ConfigMaps referenced by `extraConfig` must expose their data under
  keys ending in `.yaml` (the loader globs `*/*.yaml`); the filename itself is
  arbitrary. The `values:` entry renders into the release's
  own ConfigMap as key `extra-0.yaml`, mounted at `/run/config/extra/0`; each
  `secret:`/`configMap:` entry mounts as the next index (`/run/config/extra/1`
  …) on the web and worker pods (and the housekeeping CronJob when enabled) —
  so a syntax error in one `.yaml` key stops all of them at boot.

Minimal Keycloak values with the generic OIDC backend (see 9.2 for why this
backend and not the chart docs' `KeycloakOAuth2`):

```yaml
remoteAuth:
  enabled: true
  backends:
    - social_core.backends.open_id_connect.OpenIdConnectAuth
  autoCreateUser: true

extraConfig:
  - values:
      SOCIAL_AUTH_OIDC_OIDC_ENDPOINT: https://keycloak.example.com/realms/<realm>
      SOCIAL_AUTH_OIDC_KEY: netbox          # client ID
      SOCIAL_AUTH_OIDC_SCOPE: ["groups"]    # when mapping groups (sso-hardening.md)
  - secret:
      secretName: netbox-oidc
```

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: netbox-oidc
stringData:
  oidc.yaml: |
    SOCIAL_AUTH_OIDC_SECRET: "<client secret>"
```

Redirect URI registered at the IdP: `https://<host>/oauth/complete/oidc/` —
social_django is mounted under `/oauth/` [source: netbox/netbox/urls.py `oauth/` include @v4.7.6],
the last path segment is the backend's `name` (`oidc` for OpenIdConnectAuth,
`keycloak` for KeycloakOAuth2), and the trailing slash is required.

### 9.2 Prefer OpenIdConnectAuth over the chart docs' KeycloakOAuth2 example

The `docs/auth.md` Keycloak example (unchanged since chart-docs restructure
netbox-community/netbox-chart#661) is dated in four ways:

- It uses `social_core.backends.keycloak.KeycloakOAuth2`, which requires the
  realm's RS256 public key pasted into config
  (`SOCIAL_AUTH_KEYCLOAK_PUBLIC_KEY`) plus hand-written authorization/token
  URLs — a realm key rotation silently breaks login. The generic
  `OpenIdConnectAuth` backend discovers everything from
  `SOCIAL_AUTH_OIDC_OIDC_ENDPOINT` (`<server>/realms/<realm>`, reads
  `/.well-known/openid-configuration`) and survives rotation.
- Its example URLs carry the legacy `/auth/realms/...` prefix — Keycloak ≥17
  (Quarkus) serves `/realms/...` with no `/auth` by default. But an install
  can keep `/auth` deliberately (the operator's `spec.hostname.hostname:
  https://kc.example/auth`, or `KC_HTTP_RELATIVE_PATH`), and then
  `/auth/realms/<realm>` IS the issuer. Never guess the
  prefix from the version: fetch `<candidate>/.well-known/openid-configuration`
  and copy its `issuer` into `SOCIAL_AUTH_OIDC_OIDC_ENDPOINT` verbatim.
- It sets `SOCIAL_AUTH_JSONFIELD_ENABLED: true` — redundant; NetBox always
  sets it [source: netbox/netbox/settings.py `SOCIAL_AUTH_JSONFIELD_ENABLED` @v4.7.6].
- Its pipeline inserts `social_core.pipeline.social_auth.associate_by_email` —
  an account-linking risk; see sso-hardening.md hardening rule 7.

PKCE and JWT algorithms both need explicit opt-in on social-auth-core 4.8.7
(NetBox 4.6) and 5.2.0 (NetBox 4.7.3–4.7.6) [source: requirements.txt @v4.7.6] — set
`SOCIAL_AUTH_OIDC_USE_PKCE: true` and, for an IdP signing with ES256/EdDSA,
`SOCIAL_AUTH_OIDC_JWT_ALGORITHMS: ["RS256", "ES256"]`. Both defaults, the
source lines behind them, and why "no PKCE support" and "PKCE out of the box"
are each wrong: sso-hardening.md §"OIDC backend gotchas".

### 9.3 Custom pipeline code cannot ride in extraConfig

extraConfig delivers YAML → settings; it can set `SOCIAL_AUTH_PIPELINE` (a
list of dotted strings) but can never carry the function itself. Ship the
module via `extraVolumes`/`extraVolumeMounts` (ConfigMap + subPath) to
`/opt/netbox/netbox/netbox/<name>.py` and reference it as
`netbox.<name>.<func>` — this is the pattern `docs/auth.md` shows
(`sso_pipeline_roles.py` → `netbox.sso_pipeline_roles.set_role`). Note
`sso-hardening.md`'s `configuration.map_groups` snippet applies to installs
that own `configuration.py` (VM / netbox-docker); on the chart,
`configuration.py` is the chart-managed loader — use the mount pattern.
Only the web Deployment needs the mount (the pipeline imports lazily at login),
but adding it to `worker` too is harmless and avoids surprises.

Self-check the module BEFORE `helm upgrade` — a syntax error only surfaces as
a 500 on `/oauth/complete/oidc/` after the roll:

```bash
python3 -c "import yaml; src=yaml.safe_load(open('configmap-netbox-sso-pipeline.yaml'))['data']['sso_pipeline.py']; compile(src,'sso_pipeline.py','exec'); print('ok')"
```

and exercise the function with stub `backend`/`user` objects (promote,
demote, missing claim) — three asserts, no Django needed. Guard the function
with `if backend.name != "oidc": return` so a later second backend cannot
inherit the mapping by accident.

### 9.4 extraConfig type trap: YAML in, Python literals never

Values pass YAML → helm render → YAML → Python. Pasting a Python literal as a
string does not evaluate — `SOCIAL_AUTH_BACKEND_ATTRS: '{"keycloak": ("Name",
"login")}'` arrives as a *string* where a dict is expected and crashes the pod
[source: netbox-community/netbox-chart#945, closed 2026-01]. Express it as plain YAML; a
two-element list unpacks the same as the tuple NetBox expects
[source: netbox/netbox/authentication/__init__.py `AUTH_BACKEND_ATTRS`, `get_auth_backend_display` @v4.7.6]:

```yaml
extraConfig:
  - values:
      SOCIAL_AUTH_BACKEND_ATTRS:
        oidc: ["Our SSO", "login"]   # [display name, MDI icon or URL]
```

### 9.5 Verify from outside, without logging in

On NetBox ≥4.7 the login start is POST-only (social-auth-app-django 6): a GET
on `/oauth/login/oidc/` returns **405 by design**, not a fault. POST it with
the CSRF cookie and token from `/login/`:

```bash
J=$(mktemp -d); H=https://<host>
curl -s -c $J/c -b $J/c $H/login/ -o /dev/null
T=$(awk '$6=="csrftoken"{print $7}' $J/c)
curl -s -c $J/c -b $J/c -X POST -H "Referer: $H/login/" -H "X-CSRFToken: $T" \
  -d "csrfmiddlewaretoken=$T" "$H/oauth/login/oidc/?next=/" \
  -o /dev/null -w '%{http_code} %{redirect_url}\n'
rm -rf $J
```

On ≤4.6, `curl -sI $H/oauth/login/oidc/ | grep -i ^location` does the same.
Either way the answer must be a 302 to the IdP's `/protocol/openid-connect/auth` carrying
`client_id=<yours>`, `redirect_uri=https://<host>/oauth/complete/oidc/`
(https, trailing slash) and, if PKCE is on, `code_challenge_method=S256`. Then confirm the running pod loaded the backend — the
values file is not the truth, the process is:

```bash
kubectl -n <ns> exec -i deploy/<release> -- python /opt/netbox/netbox/manage.py shell <<'EOF'
from django.conf import settings
print(settings.AUTHENTICATION_BACKENDS, settings.REMOTE_AUTH_ENABLED, settings.SOCIAL_AUTH_OIDC_OIDC_ENDPOINT)
EOF
```

Feed Django code to the pod **on stdin** like this. On the 4.6.10 image,
`manage.py shell -c "..."` and `manage.py nbshell --command "..."` ran but
their `print()` output never came back through `kubectl exec`; a script on
stdin (and `manage.py dumpdata`) did.

### 9.6 Two revisions, not one

Land the version hop as one values revision and the SSO switch as the next
(`-a` = hop, `-b` = hop + SSO), each with its own `kubectl diff` and DB
snapshot. The hop's diff must be labels + image tag only; the SSO diff must be
the auth ConfigMap keys plus the mounts and nothing else. A single combined
roll cannot tell a migration failure from a pipeline failure.
