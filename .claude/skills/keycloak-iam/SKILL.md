---
name: keycloak-iam
description: >-
  Operate, configure, secure and upgrade Keycloak (incl. Red Hat build of
  Keycloak and old WildFly "-legacy" builds), its Operator and `Keycloak` /
  `KeycloakRealmImport` CRDs. Use for `kc.sh`, `kcadm.sh`, `keycloak.conf`,
  `KC_*` env vars, hostname/proxy/db/cache settings, Kubernetes HA and probes,
  hardening and CVEs, OIDC/SAML/IdP brokering, LDAP/AD federation, themes and
  SPIs, realm export/import, upgrade paths, `/auth` URL paths, and checking that
  realm/client settings survived a migration. In a Keycloak thread, keep firing
  on follow-up realm, client, IdP or SSO questions.
---

# Keycloak IAM — operator's reference skill

This skill covers running, configuring, deploying, and integrating with **Keycloak**, the open-source identity & access management server. It targets the modern **Quarkus-based** distribution (24.x → 26.8.x); for instances still in the field on 16.x–23.x — including the WildFly **"-legacy"** builds that ended at 19.0.3 — and for verifying realm migrations off them, route to `legacy-and-migration.md`. Versions and breaking changes are current to **Keycloak 26.8.2**; the reference files are still written against the 26.6 feature set, so treat 26.7/26.8-only features as unresearched there and read the release notes directly.

The Red Hat build of Keycloak (RHBK) is downstream of upstream Keycloak with longer support windows (minors patched about 12 months) and the same surface area; advice here applies to both unless explicitly noted.

**Siblings in the `k8s` plugin.** Keycloak is almost always deployed behind
something and packaged by something, and both are common failure sources rather
than Keycloak bugs: reverse-proxy headers, TLS termination and rate limiting in
front of it are **`traefik-hardening`** (a Keycloak that emits wrong issuer URLs
or loops on redirect is usually a proxy-header problem, not an IAM one);
authoring or fixing the chart that deploys it is **`helm`**; running it under
OpenShift's SCC and arbitrary-UID constraints is **`openshift-app`**.

## How to use this skill

Keycloak is a large product. Don't try to load everything — route to one or two reference files based on what the user is asking, then go deep.

```
references/
├── server-config.md         → CLI/env vars, kc.sh, kcadm.sh, hostname, db, cache,
│                              TLS/proxy, logging, features, bootstrap-admin, KCRAW_
├── k8s-deployment.md        → Operator install, Keycloak CR, KeycloakRealmImport,
│                              raw manifests, HA topology, probes, autoscaling
├── security-hardening.md    → Realm policies, brute force, FGAP v2, client policies
│                              (FAPI/OAuth 2.1), DPoP, redirect URI safety, recent CVEs
├── integration.md           → OIDC/SAML flows, IdP brokering, LDAP/AD federation,
│                              themes, SPIs, admin clients (Java/JS/kcadm/Terraform)
├── observability.md         → Metrics, OTLP tracing, structured logging, health
│                              probes, troubleshooting recipes
├── upgrade-and-backup.md    → Upgrade matrix, zero-downtime patches, realm
│                              export/import, DB backup, disaster recovery,
│                              26.7.0–26.8.2 breaking changes
└── legacy-and-migration.md  → Identifying/operating old versions (16.x–23.x,
                               WildFly "-legacy" builds), per-version breaking-
                               change ladder 16→current, and verifying a migrated
                               realm/clients against the pre-migration export
                               (normalize+diff recipe + expected-diffs allowlist)
```

**Routing cheatsheet:**

| User question                                                              | Read first                            |
|----------------------------------------------------------------------------|---------------------------------------|
| "How do I set the hostname / proxy / DB?"                                  | `server-config.md`                    |
| "Why is my login redirecting in a loop?"                                   | `server-config.md` (hostname/proxy)   |
| "How do I deploy Keycloak on Kubernetes?" / "Operator vs raw manifests"    | `k8s-deployment.md`                   |
| "Show me a Keycloak CR" / "What goes in `spec.*`?"                         | `k8s-deployment.md` + `assets/examples/` |
| "How do I do zero-downtime upgrades?"                                      | `k8s-deployment.md` + `upgrade-and-backup.md` |
| "Harden my realm" / "FAPI / OAuth 2.1 / DPoP / FGAP"                       | `security-hardening.md`               |
| "Recent CVEs?" / "Is 26.x.y vulnerable?"                                   | `security-hardening.md` §12           |
| "Wire my SPA / mobile app / service to Keycloak"                           | `integration.md`                      |
| "Configure SAML / OIDC IdP / LDAP / social login"                          | `integration.md`                      |
| "Custom theme / authenticator / event listener / mapper"                   | `integration.md` §SPIs / §Themes      |
| "What metrics / Grafana dashboard / Prometheus / OTLP"                     | `observability.md`                    |
| "Realm export gotchas" / "How do I back up?" / "Liquibase migration stuck" | `upgrade-and-backup.md`               |
| "What breaks going to 26.7 / 26.8?" / `stateless` multi-cluster HA         | `upgrade-and-backup.md` §8            |
| "What version is this old instance?" / anything on WildFly / `-legacy` / `/auth` paths / 16.x–23.x | `legacy-and-migration.md` §1–2 |
| "We're on 1x.x — what breaks if we upgrade?"                               | `legacy-and-migration.md` §3          |
| "Did the migration keep all realm/client settings?" / compare realm before vs after | `legacy-and-migration.md` §4 + `assets/compare/` |

**When in doubt about a CLI flag**, the source of truth is `https://www.keycloak.org/server/all-config` (full option index). When in doubt about a CR field, the source of truth is the CRD YAML in `keycloak-k8s-resources` at the version tag (see §"Authoritative sources" below).

## Version map

Latest stable: **Keycloak 26.8.2** (2026-11-05). **Minimum safe: 26.8.2** — it
closes 36 CVE ids and there is no 26.7.6, so no 26.7 build carries those fixes.
Every 26.7 patch was a security batch — 26.7.1 (12 CVEs), 26.7.2 (two
account-takeover class), 26.7.3 (22), 26.7.4 (6, incl. CVE-2026-17526: impersonation
role → realm admin), 26.7.5 (15) — and 26.8.0 (7), 26.8.1 (22) and 26.8.2 (36) continued it.
Anything below 26.8.2 is missing some of them. The 26.6 line ended at **26.6.4** (2026-06-26) for community users —
later `26.6.x` git tags ship no GitHub Release and no quay.io image.

**There is no 27.x**; 26.x is the current line. Plan for one thing now though:
Keycloak has announced it **removes all uses of SHA1 in version 27**.

**Support window is narrower than most people assume.** The project's security
policy fixes issues "in the current `major.minor` release … or for lower
severity vulnerabilities or hardening in the following `major.minor` release".
That is effectively the current minor only — there is no N-minors-back window.
Long-term support is the commercial Red Hat build, not upstream. Do **not** quote specific CVE IDs from memory; pull the authoritative list with `gh api repos/keycloak/keycloak/security-advisories` and `gh release view <version> --repo keycloak/keycloak --json body`. **The feed alone is not enough** — its `first_patched_version` fields are empty, so read the candidate releases' notes to learn which version actually closes a CVE. See `security-hardening.md` §12 (Recent CVEs) for how to surface the current set.

Notable changes through the 26.x line:

| Version  | Key changes (operator-relevant)                                                                |
|----------|------------------------------------------------------------------------------------------------|
| 26.8.x   | Breaking in 26.8.2 (a patch): Admin REST API requires the `kc-admin-api` client scope on tokens (custom automation clients get `401`), and DCR policy migration forbids a rolling upgrade. `stateless` (multi-cluster v2) **supported**; `multi-site` (v1) deprecated, `clusterless` to be removed; login failures stored in the DB; Client Secret Rotation and SCIM API on by default; Realm Operator EOL; Quarkus 3.40. Breaking changes: `upgrade-and-backup.md` §8 |
| 26.7.x   | SCIM user provisioning (**preview**), multi-cluster HA **without external caches** (preview — supersedes the external-Infinispan topology this skill documents), OpenID Shared Signals Framework (experimental), Identity Brokering API **V2** (V1 deprecated, still default-on), step-up auth for SAML clients, HAProxy + Traefik reverse-proxy blueprints. *Not yet researched at reference depth — read the release notes* |
| 26.6.x   | Workflows, JWT Authorization Grant, Federated client auth, **Zero-downtime patch updates**, KCRAW_ env prefix, automatic K8s truststore, graceful HTTP shutdown, configurable Service name/port in Operator, organization groups, sensitive-info redaction in HTTP access logs. **26.6.2, 26.6.3 and 26.6.4 are all security batches**; 26.6.4 (2026-06-26) is the last 26.6 patch seen — see the advisory feed for the CVE sets they close |
| 26.5.x   | declarative-user-profile GA, FIPS via Bouncy Castle, ECC keys default for new realms, Java 25 added (server image still on JDK 21 for FIPS) |
| 26.4.x   | Quarkus 3.20 LTS |
| 26.3.x   | Organizations GA, Account Console v3 GA, Admin UI on PatternFly React |
| 26.2.x   | OIDC client policies v2, persistent user sessions GA; standard token exchange (`token-exchange-standard:v2`) and FGAP v2 (`admin-fine-grained-authz:v2`) supported and on by default |
| 26.0.0   | `KEYCLOAK_ADMIN` deprecated → `KC_BOOTSTRAP_ADMIN_*`; `--proxy` removed (use `--proxy-headers`) and hostname v1 removed (hostname v2 only); persistent user sessions on by default |

Always cross-check with the release-notes body via `gh release view <tag> --repo keycloak/keycloak --json body --jq '.body'`. Do not rely solely on this table — bump the date and verify.

**Before an upgrade into 26.7 or 26.8, read `references/upgrade-and-backup.md` §8** — the per-release breaking changes from the upgrading guide (several are silent lockouts: admin roles via protocol mappers, `view-system` removed, masked IdP secrets, IdP mappers no longer granting admin roles) and the status of `stateless` multi-cluster HA.

## Authoritative sources

When the user asks about something specific, prefer these sources over generic recall. Cited paths are relative to repo root — access via a local clone, or fetch via `gh api repos/<owner>/<repo>/contents/<path>`.

- **Upstream source** (`keycloak/keycloak`)
  - CLI option mappers: `quarkus/runtime/src/main/java/org/keycloak/quarkus/runtime/configuration/mappers/*PropertyMappers.java`
  - Option definitions (descriptions, defaults): `quarkus/config-api/src/main/java/org/keycloak/config/*Options.java`
  - Operator Java code + CRD generators: `operator/src/main/java/org/keycloak/operator/`
  - Themes (login/email/account/admin): `themes/src/main/resources/theme/` + `js/apps/{account-ui,admin-ui}/`
  - asciidoc guides operators rarely think to read: `docs/guides/server/*.adoc`, `docs/guides/operator/*.adoc`, `docs/guides/high-availability/*.adoc`

- **Operator install manifests** (`keycloak/keycloak-k8s-resources`)
  - Each Keycloak version has a git tag (e.g. `26.7.0`) with the manifests under `kubernetes/`. Through 26.6 that was three files; **26.7+ has more, and the operator crash-loops (`Couldn't start informer for keycloaksamlclients...`) if the extra CRDs aren't applied** — vendor the whole directory listing, not a remembered file list:
    - `keycloaks.k8s.keycloak.org-v1.yml` — the `Keycloak` CRD. Write CRs as **`k8s.keycloak.org/v2beta1`** (storage version since 26.6); `v2alpha1` is deprecated but served with an identical schema, so migrating is an `apiVersion` edit
    - `keycloakrealmimports.k8s.keycloak.org-v1.yml` — the `KeycloakRealmImport` CRD
    - `keycloakoidcclients…`/`keycloaksamlclients….yml` (26.7+) — client CRDs, required by the operator even if unused
    - `kubernetes.yml` — Operator Deployment + RBAC + ServiceAccount (assumes install namespace `keycloak`; one hardcoded ClusterRoleBinding subject — use the docs' kustomize-overlay approach for other namespaces)
    - `kustomization.yml`, `cluster-wide/` (26.7+). **Don't copy `kustomization.yml` into a directory that has its own `kustomization.yaml`** — kustomize then fails with `Found multiple kustomization files`. Either apply upstream's directory as-is (`kubectl apply --server-side -k`), or vendor only the four CRD files plus `kubernetes.yml` into your own overlay; a `cp *.yml` loop picks up both.
  - The repo's `main` branch has only the README + LICENSE; the actual manifests live in tags. Use `git checkout <tag>` against a clone, or `gh api repos/keycloak/keycloak-k8s-resources/contents/kubernetes?ref=<tag>` to fetch raw. (Do NOT assume the repo is stale just because `main` looks empty.)

- **Online docs**: `https://www.keycloak.org/`
  - `/server/all-config` — every CLI option, every default
  - `/server/configuration` — concept overview, build-time vs runtime
  - `/operator/installation`, `/operator/basic-deployment`, `/operator/advanced-configuration` (also the CR field reference), `/operator/realm-import`, `/operator/rolling-updates`
  - `/high-availability/introduction` — multi-cluster, external Infinispan, CloudNativePG recipe
  - `/securing-apps/overview` — OIDC layers, SAML, DPoP, JWT-Authz-Grant, MCP authorization server (CIMD)
  - `/docs/<version>/server_admin/` and `/docs/<version>/server_development/` — admin and SPI guides

- **gh CLI**:
  - Release notes: `gh release view <tag> --repo keycloak/keycloak --json body --jq '.body'`
  - Issues: `gh issue view <N> --repo keycloak/keycloak`
  - Search: `gh search issues --repo keycloak/keycloak "<query>"`
  - Security advisories: `gh api repos/keycloak/keycloak/security-advisories`

When the user references a specific behavior, *check the source clone or CRD YAML before answering* — option names, defaults, and JSON field names get renamed across releases (e.g. `--proxy edge|reencrypt|passthrough` → `--proxy-headers xforwarded|forwarded` in 26.0; `KEYCLOAK_ADMIN` → `KC_BOOTSTRAP_ADMIN_*` in 26.0; the `hostname-v2` rewrite). Stale answers are worse than "let me check."

## Production guardrails (the checklist that matters)

These are the things that bite operators most. Don't suggest a Keycloak deployment that violates them without a stated reason.

1. **Run `kc.sh build` before `start --optimized`** in a custom image, or set `spec.startOptimized: true` only after baking the build. Otherwise startup pays the auto-build cost on every pod start.
2. **`--hostname` must be a real, externally-resolvable URL** in production, with `--hostname-strict=true` (default). Do not run with `hostname-strict=false` outside of dev — it lets clients dictate the issuer.
3. **`--proxy-headers=xforwarded|forwarded` is required** when behind any reverse proxy that does TLS termination or rewrites the Host header. Pair with `--proxy-trusted-addresses` to a CIDR that covers the proxy. Without this, login redirects loop.
4. **Use `--db postgres` (or another supported vendor)**. The default `dev-file` H2 is **not** for production and silently disables clustering. Postgres is the only DB that gets tested under load by upstream.
5. **Use a real container image registry / pin a tag** (`quay.io/keycloak/keycloak:26.8.2`), never `latest`. The `nightly` tag is for CI only.
6. **Probes go to the management port (default 9000)**: `/health/started`, `/health/live`, `/health/ready` — not the main HTTP port. As of 26.6, probes return UP during DB migrations so Liquibase can finish without K8s killing the pod.
7. **HPA on Keycloak is a trap.** Sessions live in clustered Infinispan caches; scaling out and back in churns the cache. Run a fixed number of replicas (≥3 for HA) with a `PodDisruptionBudget`, not an HPA.
8. **Realm exports are NOT backups.** They omit secrets, federated users, and event history. The Postgres database is the source of truth — back that up with WAL archiving (CloudNativePG, Crunchy, RDS automated backups).
9. **Bootstrap admin is temporary.** `KC_BOOTSTRAP_ADMIN_USERNAME`/`PASSWORD` exists only to create the first real admin via `kcadm.sh`, then should be removed. The bootstrap admin auto-expires after 120 minutes.
10. **Pin Keycloak ↔ Operator versions together.** The operator at tag `26.8.2` is meant to manage Keycloak `26.8.2`. Mixing major.minor versions across the operator/server boundary is unsupported and often breaks the CRD schema.
11. **Public clients (SPA, mobile, CLI) keep PKCE `S256` and exact redirect URIs — refuse to relax either, even when asked.** Set `pkce.code.challenge.method=S256`; never clear it or set `plain` (RFC 9700: public clients MUST use PKCE, and S256 is the only method that does not expose the verifier). A client library that can only do `plain` is the thing to upgrade (`keycloak-js` and oidc-client-ts do S256). Never `redirectUris`/`webOrigins` `*` on a production client: any site then receives the authorization code. Ephemeral preview URLs get a separate preview client or realm with a host-scoped pattern, or per-PR registration from CI via `kcadm.sh`.

## Done when — verify every change before reporting it

A server, CR, proxy or realm change is done only when every check that applies passes:

1. **Issuer**: `curl -s https://<host>/realms/<realm>/.well-known/openid-configuration | jq -r .issuer` prints the external HTTPS URL — no internal hostname, no `http://`, no port. Run it from outside the cluster.
2. **Health on every pod**: `curl -s http://<pod-ip>:9000/health/ready` returns `"status": "UP"` (management port, not 8080/8443).
3. **Operator-managed**: `kubectl get keycloak <name> -n <ns> -o jsonpath='{.status.conditions}'` shows `Ready` true and `HasErrors` false; same for each `KeycloakRealmImport`.
4. **Cluster formed**: each pod's log carries a `Received new cluster view` line listing all replicas.
5. **After an upgrade**: `kcadm.sh get serverinfo | jq -r .systemInfo.version` equals the target version, and one login through a real client completes.
6. **Realm or client edit**: re-read it (`kcadm.sh get clients -r <realm> -q clientId=<id>`) and confirm the changed attribute, not just a `2xx` on the write.

## Quickstart: the smallest production-shaped Keycloak

When the user says "just stand one up so I can play," **don't** point them at `kc.sh start-dev` if they care about production fidelity — show them this instead. It's a Keycloak CR + Postgres + Ingress, no extra moving parts:

```yaml
# 1. Install the operator (do this once per cluster)
# kubectl apply -f https://raw.githubusercontent.com/keycloak/keycloak-k8s-resources/26.8.2/kubernetes/keycloaks.k8s.keycloak.org-v1.yml
# kubectl apply -f https://raw.githubusercontent.com/keycloak/keycloak-k8s-resources/26.8.2/kubernetes/keycloakrealmimports.k8s.keycloak.org-v1.yml
# kubectl apply -f https://raw.githubusercontent.com/keycloak/keycloak-k8s-resources/26.8.2/kubernetes/keycloakoidcclients.k8s.keycloak.org-v1.yml
# kubectl apply -f https://raw.githubusercontent.com/keycloak/keycloak-k8s-resources/26.8.2/kubernetes/keycloaksamlclients.k8s.keycloak.org-v1.yml   # 26.7+: operator crash-loops without both client CRDs
# kubectl apply -f https://raw.githubusercontent.com/keycloak/keycloak-k8s-resources/26.8.2/kubernetes/kubernetes.yml

# 2. Create a TLS secret (cert-manager / hand-roll / etc.)
# 3. Create DB credentials secret (keys: username, password)
# 4. Deploy Keycloak: apply assets/examples/keycloak-cr.yaml after editing hostname,
#    image tag and Secret names. For a first stand-up drop `cache`, `tracing`,
#    `telemetry` and `scheduling`; with TLS terminated at the ingress, remove
#    `http.tlsSecret` and set `http.httpEnabled: true`.
```

See `assets/examples/` for fuller examples (with HA tuning, `KeycloakRealmImport`, raw-manifest deployment without the operator, network policies).

## Common operator pitfalls

- **"What version am I running?" from inside a realm** — deliberately absent from every UI except master's *Server info* page (version disclosure = hardening). Non-master admins with `manage-realm` get the version from `GET /admin/serverinfo` (26.5.4+): `kcadm.sh get serverinfo | jq -r .systemInfo.version` — note kcadm's `--fields` is useless here (it trims `systemInfo` but still dumps the ~0.5 MB remainder of the document); the `view-system` workaround was removed in 26.7. Infra-side: image tag, boot log line, or `kcadm.sh help | head -1` in the pod.
- **"What's the admin URL for realm X?"** — not discoverable in the UI. Pattern: `/admin/{login-realm}/console/#/{managed-realm}` — the first segment picks which realm *authenticates* you (its `security-admin-console` client), the fragment picks the realm being *edited*. Realm-local admins: `/admin/<their-realm>/console/` (no realm dropdown, their realm only). Master admins: `/admin/master/console/#/<realm>`. End-user self-service: `/realms/<realm>/account/`. Prefix all with the server's relative path (`/auth` on legacy-layout installs).

- **`hostname-strict=false` "fixes" my login** → No, it papers over a proxy/headers misconfig. Set `--proxy-headers` correctly instead.
- **"Why is my custom theme not appearing?"** → The theme must be baked into a custom image and `kc.sh build` re-run; dropping a theme jar into a stock image at runtime no longer works. Themes are packaged into the optimized server jar.
- **"Operator pod logs are flooded with warnings"** → On 26.6.0 exactly, that's keycloak/keycloak#47872, fixed in 26.6.1. Upgrade to the minimum safe release (§Version map), not to a later 26.6.x.
- **"Realm import keeps failing on existing realm"** → `KeycloakRealmImport` is *create-or-replace*; it won't merge. Use `kcadm.sh` for incremental edits, or accept the realm-as-config GitOps trade-off.
- **"My JS admin client is broken on 26.6.0"** → 26.6.0 shipped a broken `@keycloak/keycloak-admin-client` package, fixed in 26.6.1. Upgrade to the minimum safe release (§Version map).
- **JGroups ERROR "closing inbound before receiving peer's close_notify" while a pod shuts down** (TCP + mTLS, 26.7.x–26.8.2, typically during a rolling update) → benign: the cluster still forms and maintainers found no production impact (keycloak/keycloak#53482). Releases that carry keycloak/keycloak#54025 (merged to `main`; not in 26.8.2) suppress the message. Don't roll back over it; check the cluster view and `/health/ready` instead.
- **"Liquibase changelock stuck"** → A previous migration crashed mid-flight. `DELETE FROM DATABASECHANGELOGLOCK WHERE ID=1` (after confirming no other instance is migrating). See `observability.md` §troubleshooting for the safe procedure.
- **"I'm getting `KC_*` substitution surprises with `$` in passwords"** → Use the new `KCRAW_*` prefix (26.6+) instead of `KC_*` for any value that contains `$`.

## Style

- When citing options, give the **exact** flag *and* the env var: ``--proxy-headers / `KC_PROXY_HEADERS` ``. Operators copy-paste; getting it half right costs them an hour.
- Prefer linking to the source file or release-notes URL the user can verify, over restating from memory. Releases between 26.0 and 26.6 renamed flags and removed others; "I'm pretty sure" is wrong about half the time.
- When the user is on a pre-26 version, surface the upgrade urgency *briefly* (a one-liner pointing at the upgrade guide). Don't lecture.
- The user is sophisticated — skip the "Keycloak is an open-source IAM solution from Red Hat" preamble. Get to the answer.

