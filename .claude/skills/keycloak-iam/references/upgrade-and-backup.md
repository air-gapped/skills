# Keycloak: upgrade strategy, backup, and disaster recovery

Written for 26.6.x; the matrix covers through 26.8.2. The official upgrade guide is at `https://www.keycloak.org/docs/latest/upgrading/index.html` — that's the source of truth for breaking changes per version.

## TOC
1. [Upgrade matrix](#matrix)
2. [Zero-downtime patch updates](#zdt)
3. [Pre-upgrade checklist](#prechecks)
4. [Realm export/import](#export-import)
5. [Database backup (the actual backup)](#db-backup)
6. [Disaster recovery](#dr)
7. [Rollback](#rollback)
8. [Breaking changes 26.7.0 – 26.8.2](#breaking)

---

## <a id="matrix"></a>1. Upgrade matrix

Keycloak's stated support: each minor release supersedes the previous within ~3 months. **Skip-version upgrades are not supported** for normal upgrades — go one minor at a time (26.4 → 26.5 → 26.6, not 26.4 → 26.6 directly). The DB migrations assume sequential application.

For RHBK (Red Hat build of Keycloak): minors follow the upstream even-numbered releases (26.0, 26.2, 26.4, …) and get patches until the second following minor (about 12 months); the 26.x major has at least 2 years of support. Red Hat does not use the term LTS. If you can't track upstream's cadence, run the current RHBK minor and apply every RHSA patch image; for the critical reset-credentials CVE-2026-18963 the 26.4 line needs 26.4.15 or later.

| From      | To        | Path                                                               |
|-----------|-----------|--------------------------------------------------------------------|
| 26.y.z    | 26.y.(z+n) | Patch — Auto strategy, zero-downtime.                             |
| 26.7.x    | 26.8.x    | Minor — read §8 (26.8.0, 26.8.1 and 26.8.2 breaking changes) first. Upgrading from earlier 26.8.x to 26.8.2 needs `Recreate` (or a full cluster stop), not `Auto`. `Auto` recreates across a minor (the version check accepts only a newer patch in the same major.minor): schedule the downtime. |
| 26.x      | 26.8.x    | One minor at a time. Confirm each interim version comes up clean.   |
| 25.x      | 26.x      | Cross-major — `Recreate` strategy. Brief downtime. Read the migration guide carefully — the major removed `--proxy edge` and hostname v1 and deprecated `KEYCLOAK_ADMIN`. |
| 24.x      | 25.x → 26.x | Don't try to leap. Step through 25.x first.                       |
| < 24.x    | 26.x       | These ran the legacy WildFly distribution. Migration is non-trivial: re-architect, don't migrate in place. |

The release-notes body for each version (`gh release view <tag> --repo keycloak/keycloak --json body --jq '.body'`) lists "Migration Changes" inline — read those before you upgrade, not after.

---

## <a id="zdt"></a>2. Zero-downtime patch updates

Promoted to supported in 26.6 (`spec.update.strategy: Auto`). The mechanism:

- The operator probes the new image's protocol version against the running pods.
- If wire-compatible, it does a rolling update (pods leave the JGroups cluster gracefully, new pods join, sessions migrate).
- If not, falls back to `Recreate` (downtime). You'll see this in the operator logs.

**Patch upgrades within a minor stream** (26.6.0 → 26.6.1): always wire-compatible, always rolling. Use Auto.

**Minor upgrades** (26.5.x → 26.6.x, 26.7.x → 26.8.x): never rolling — the version check accepts only a newer patch in the same major.minor, so `Auto` recreates. Schedule downtime. Under `Explicit`, change `spec.update.revision` with the image bump, or the operator rolls the minor anyway. The verdict is in the operator log: `Compatible changes detected.` → rolling, `Incompatible changes detected. Check update job for details.` → recreate.

**Major upgrades** (25.x → 26.x): generally not wire-compatible. Plan for downtime.

`spec.update.strategy: Explicit` does not gate updates: every CR change is applied at once. It only picks the method — `spec.update.revision` unchanged → rolling, changed → recreate — and runs no compatibility check, so a change with an unchanged revision rolls even when that is unsupported.

---

## <a id="prechecks"></a>3. Pre-upgrade checklist

1. **Read the migration guide for every minor version you're crossing.** Not optional. Things like option renames, default-value changes, and feature-flag promotions live there.
2. **Back up the Postgres database** with WAL archiving, not just a `pg_dump`. CloudNativePG handles this; if you're on RDS, snapshot + enable PITR.
3. **Realm export for portability**, NOT as a backup (see §4). `kc.sh export --dir /tmp/export --users different_files` per realm.
4. **Run a dry-run upgrade in staging** with realistic data. Specifically check:
   - Liquibase migration completes
   - Existing client policies still apply
   - Users can log in
   - Refresh tokens issued before the upgrade still work
   - Federated IdPs still work (sync hash signatures, etc.)
5. **Take note of cache topology** — if you have external Infinispan, the Infinispan version must be compatible with the new Keycloak version. The HA guide documents the matrix.
6. **Plan the rollback story** before starting (see §7). It's harder than the upgrade.
7. **For 26.5 → 26.6 specifically**: review usage of `KEYCLOAK_ADMIN` (deprecated since 26.0, still read as a fallback) and any `--proxy edge|reencrypt|passthrough` (removed in 26.0). If you've been on 26.x for a while, this should already be clean.

---

## <a id="export-import"></a>4. Realm export/import

`kc.sh export` writes realm config to JSON. Useful for:
- Migrating between deployments (dev → staging → prod)
- Versioning realm config in git
- Pre-upgrade snapshot for portability

Modes:

```bash
# Single realm to a single file
kc.sh export --realm myrealm --file /tmp/myrealm.json

# All realms to a directory, with users in separate per-chunk files
kc.sh export --dir /tmp/export --users different_files

# Skip users entirely
kc.sh export --dir /tmp/export --users skip
```

`--users` modes:
- `skip` — no users
- `realm_file` — users in the realm JSON file (only OK for tiny realms)
- `same_file` — users in same files as realm but separated
- `different_files` — separate user-chunk files (`realm-users-N.json`). **Use this for production realms.**
- `same_files_per_user` — one file per user (rarely useful)

### What's NOT in a realm export

- **Federated users** (LDAP, custom UserStorageProvider). Those live in the upstream system.
- **Event history** (login events, admin events).
- **Sessions** (active sessions are runtime state, not realm config).
- **Realm signing keys' private material** — the JWKS public keys are exported, but the operator needs to set up keys after import.
- **Database-resident secrets in plain form** — exported in encrypted form using the realm master encryption key. If you import to a different deployment with a different master key, secrets become un-decryptable. Plan key migration if moving across deployments.

### Importing

```bash
kc.sh import --dir /tmp/export
```

Or via the operator's `KeycloakRealmImport` CR. Either way, **import is destructive** for the target realm: existing config is replaced. There's no merge mode.

For operational changes after deployment, use `kcadm.sh` or terraform-provider-keycloak — both edit incrementally without blowing away existing state.

---

## <a id="db-backup"></a>5. Database backup (the actual backup)

The Postgres database is the source of truth. This is what you back up.

Tools by environment:

| Environment              | Tool                                       | Notes                                                                  |
|--------------------------|--------------------------------------------|-------------------------------------------------------------------------|
| Kubernetes / CloudNativePG | `cnpg backup` + S3 WAL archive             | Recommended K8s pattern. PITR within retention window.                 |
| Kubernetes / Crunchy Postgres | pgBackRest (built-in)                      | Continuous WAL + scheduled full backups.                               |
| RDS / Aurora             | Automated backups + manual snapshots       | PITR window configurable; 35 days max for automated.                   |
| Self-managed Postgres    | pgBackRest, WAL-G, or Barman               | All do continuous WAL archiving + PITR.                                |
| Last resort              | `pg_dump` cron                             | Restore-only; loses anything since last dump. **Not real backup.**     |

**Minimum**: daily full backup + continuous WAL archiving. Retention: 30+ days for compliance. Test restoration quarterly — a backup that has never been restored is not a backup.

### Database data-at-rest encryption (26.6.1)

The new application-layer encryption (`--db-data-encryption-*`) encrypts a subset of stored secrets. This complicates restore: the master encryption key must be available to the restored instance, otherwise stored secrets become un-decryptable. Treat the master encryption key as critical material — back it up separately, store in a HSM/KMS, rotate per your compliance schedule.

---

## <a id="dr"></a>6. Disaster recovery

Failure scenarios and what handles each:

| Failure                           | Handled by                                                |
|-----------------------------------|-----------------------------------------------------------|
| Single pod crash                  | K8s restart + JGroups peer re-sync; bounded session loss for users on that pod. |
| Node failure                      | PodDisruptionBudget + podAntiAffinity ensure other pods on other nodes survive. |
| AZ failure                        | Multi-AZ Postgres + multi-AZ K8s (3 replicas across 3 AZs); session loss bounded to AZ. |
| Region failure                    | Multi-region active-passive (DB cross-region replication; warm Keycloak in the second region) or active-active (external Infinispan + cross-site replication). |
| Database corruption / accidental DROP | PITR to a point before the corruption; replay events from there. |
| Cluster compromise                | Restore DB to a clean point + rotate all signing keys + force re-login. |

**Test your DR runbook.** A common pattern: quarterly game-day exercise — restore a snapshot of prod into an isolated staging cluster, validate users can log in, validate clients still work. If you can't do this, your DR plan isn't real.

---

## <a id="rollback"></a>7. Rollback

Rolling back across DB schema migrations is the hard part. Liquibase doesn't generate down-migrations automatically.

For patch upgrades (26.6.0 → 26.6.1 → rollback to 26.6.0): usually safe; patches don't change schema. Roll back the image.

For minor/major upgrades that ran a schema migration: **forward-only** is the default operational stance. To roll back you'd need to:
1. Restore the DB from a pre-upgrade backup.
2. Roll back the image.
3. Lose all changes (user creations, login events, …) made since the upgrade.

Plan accordingly: always have a pre-upgrade snapshot, decide upfront how much data loss is acceptable for a rollback, and do the upgrade during a maintenance window so the loss window is small.

If forward-only is mandatory (e.g. compliance forbids losing audit events): rehearse the upgrade in staging on a restore of the production database, and pass it only when Liquibase completes, a login succeeds for every client type in use (public, confidential, SAML, brokered IdP), and the admin automation that calls the Admin API runs clean. Keep a "fix-forward" plan (apply patches, work around bugs in production, communicate downtime if needed) instead of a rollback plan.

---

## <a id="breaking"></a>8. Breaking changes 26.7.0 – 26.8.2

Read the table of every version crossed before the upgrade, not after.

### 26.8.0 breaking changes (upgrading guide)

Do these **before** the upgrade unless the row says otherwise:

| Change | Action |
|---|---|
| `view-clients` no longer sees client secrets (masked `**********`) | Automation that reads secrets needs `manage-clients`. |
| IdP mappers can no longer grant admin roles, directly or via group (CVE-2026-12388) | Default `allowAdminRoleMapping=false`, existing IdPs included; a `manage-realm` admin enables it per IdP. Earlier grants are not removed. |
| Operator: Secrets behind `KeycloakOIDCClient` `spec.client.auth.secretRef` need label `operator.keycloak.org/kind=KeycloakOIDCClient` | Label them first, or the CR goes `HasErrors`. |
| `--features=preview` no longer enables `stateless` | Set `--features=stateless` explicitly, plus `--cache-embedded-cluster-name=<unique>` (not `ISPN`) — without it the server refuses to start. |
| Login failures stored in the DB by default (`login-failures` v2) | Expect more DB connections/CPU; `--features=login-failures:v1` restores in-memory (deprecated, incompatible with `stateless`). |
| Token-exchange delegation needs FGAP v2; scope `delegation` → `delegation:user` | Update clients requesting the old scope. |
| `initiating_idp` logout param ignored; upstream IdP always logged out | Temporary: `allow-initiating-idp-logout-param` (deprecated). |
| X.509 *user* authenticators need "CA subject DN" | Set it per authenticator; old configs still work until the next major. |
| Offline-session indexes rebuilt | Tables > 300 000 rows: index creation is skipped at migration and done in the background after startup (PostgreSQL, Oracle, MySQL/MariaDB, MSSQL Enterprise); otherwise run the logged SQL by hand. |
| Async commit now also on MSSQL/Oracle (ephemeral tables) | MSSQL: DBA runs `ALTER DATABASE … SET DELAYED_DURABILITY = ALLOWED`, or opt out with `--spi-connections-jpa--quarkus--async-commit=false`. |
| Disabled clients dropped from `aud`; Authorization Services resource URIs normalized | Review policies that relied on either. |

Also: the Realm Operator (`KeycloakRealm`/`KeycloakClient`) reached end of life —
use `KeycloakRealmImport` plus the preview `KeycloakOIDCClient`/`KeycloakSAMLClient`.
Extensions using Quarkus internals or the Vert.x HTTP client need retesting (Quarkus 3.40).

### 26.8.1 breaking changes (upgrading guide)

A patch release that changes behaviour automation and federation depend on:

| Change | Action |
|---|---|
| IdP update that changes `clientId`, `clientAuthMethod`, `tokenUrl`, `tokenIntrospectionUrl`, `baseUrl`, `tenantId` or `sandbox` while sending the masked secret → `400`; `providerId` is immutable | Scripts must send the real secret with such changes: `kcadm.sh update identity-provider/instances/<alias> -s config.tokenUrl=… -s config.clientSecret=…`. A `${vault.…}` secret is exempt. |
| OIDC IdP backchannel logout tokens are always signature-checked, even with *Validate Signatures* off | Before upgrading, give such IdPs a `JWKS URL` or `Validating Public Key`, or their backchannel logouts fail. |
| Realm SMTP with *Enable StartTLS* requires a successful STARTTLS — no plaintext fallback | Mail failing after upgrade means the SMTP server lacks STARTTLS: fix it, or turn StartTLS off on purpose. |
| X.509 user authenticators check key usage / extended key usage even on non-critical extensions; CRL files load only from inside `conf/`; CRL/OCSP responses capped at 10 MB | Move CRL files under `conf/` and use a path relative to it. Old KU behaviour: `--spi-authenticator--auth-x509-client-username-form--legacy-critical-behavior true` (and `--spi-authenticator--direct-grant-auth-x509-username--…`). Larger CRLs: `--spi-connections-http-client-default-max-consumed-response-size=<bytes>`. |
| Conditional OTP *Skip OTP for Header* is ignored unless `--proxy-headers` is set and the request came through a trusted proxy | Set `--proxy-headers`; also set `--proxy-trusted-addresses`, since with it unset every peer counts as trusted. |
| `;` is no longer a query-parameter delimiter | Clients sending `a=1;b=2` must switch to `&`. |
| Kerberos username/password login adds a service-ticket round trip against the local keytab | Revert with `--spi-storage--ldap--disable-kerberos-authentication-round-trip true` / `--spi-storage--kerberos--…`. |
| Client-registration update/delete with another protocol's registration token → `400 invalid_client` | Use `clients-registrations/default` or the Admin REST API. |

### 26.8.2 breaking changes (upgrading guide)

A patch release with security-driven behaviour changes. **Not rolling-upgradable from earlier 26.8.x** (new client-registration policy provider): stop all nodes, or set `spec.update.strategy: Recreate`. Admin tokens issued by old nodes get `401` on upgraded nodes during any mixed state.

| Change | Action |
|---|---|
| Admin REST API requires tokens carrying the audience and the `kc-admin-api` client scope | New built-in scope, added by migration as default to `admin-cli` and `security-admin-console`. Assign it (default or optional) to every own client and service account that calls the Admin API, or it gets `401`. Off-switch (discouraged): `--spi-admin--audience-check-enabled=false`. |
| Protocol mapper create/update/delete on clients and client scopes needs realm-management permission | Client-only delegated admins lose it. Allow specific mapper types in Realm settings, *Allowed protocol mapper types for client administrators* (empty by default = none). |
| DCR: allowed mapper types = intersection of that realm option and the Client Registration Policy list | New DCR clients cannot carry mappers until the realm option is filled; list only mapper types you need. |
| DCR cannot change `defaultRoles` or enable `fullScopeAllowed` (authenticated); policies added by migration | `403`. Manage default roles and full scope through the Admin REST API; removing the policies restores the old behaviour. |
| Standard token exchange: access and ID token `exp` capped at the `subject_token` `exp` | Chained exchanges shorten. Per-client switch *Allow exchange token expiration after subject token expiration* restores it; keep it off. |
| SAML identity broker needs a valid `bearer` SubjectConfirmation with SubjectConfirmationData, and rejects `ProxyRestriction` | Fix the upstream IdP, or turn off the IdP's *Reject proxy restriction* switch. |
| IdP auto-linking blocked when the IdP does not mark the email verified and *Trust Email* is off | Enable *Trust Email* only on IdPs that prove email ownership (SAML or custom IdPs that send no `email_verified`). |
| Domain-based organization membership requires a verified email, even with realm *Verify email* off | Test realm SMTP first; users cannot onboard without mail delivery. Review memberships granted earlier. |
| SAML back-channel SLO by `SessionIndex` requires *Client signature required* on the client | Enable it and sign `LogoutRequest`, or use front-channel logout. Imported realms often have it off. |
| SAML SOAP request body capped at 120000 bytes; SAML 1.1 parsing off by default | Raise with `--spi-login-protocol--saml--max-soap-message-request-size=<bytes>`; SAML 1.1: `--spi-login-protocol--saml--enable-saml11=true` (stop using it). |
| SAML adapter checks the Issuer against `entityID` in `keycloak-saml.xml` | Replace `entityID="idp"` with the realm URL (`https://<host>/realms/<realm>`), e.g. by re-downloading the adapter config. |
| CIBA rejects reserved names (`sub`, `iss`, `aud`, `azp`, `jti`, `exp`, `iat`, `nbf`, `typ`, `auth_result_id`) as form parameters | Rename application parameters that use them. |
| `admin-permissions` client (FGAP v2) is internal | Updates and deletes return `403`. |
| `kcadm`/`kcreg` with a custom truststore accept a self-signed server cert only if it is in that truststore | Import the server cert into the truststore. |
| `client-session-stats` returns only clients the caller may view | Callers with only `view-realm` see fewer or no entries. |
| User-storage periodic sync runs at the configured period again (was doubled) | Revisit `fullSyncPeriod` / `changedSyncPeriod` values lowered to compensate. |

### 26.7.x breaking changes (upgrading guide, verified 2026-09-15)

These bite on upgrade and several are silent. Sourced from the upgrading guide,
which carries items the release notes do not.

**26.7.0**

| Change | Action |
|---|---|
| Feature renamed `dynamic-scopes` → **`parameterized-scopes`** | `--features=dynamic-scopes` no longer matches. Switch the flag. The DB attribute `is.dynamic.scope` auto-migrates. Parameterized scopes now also need `parameterized.scope.type`; a `custom` type additionally needs `parameterized.scope.regexp`. |
| **`view-system` admin role removed** | Introduced in 26.5.4 and deprecated immediately; removed for security. Full server information now needs a `master`-realm user with `manage-realm`. |
| Identity Provider alias is immutable | Changing an alias via the Admin REST API after creation returns `400`. |
| X.509 client auth: "Certificate Authority subject DN" is **compulsory** | "Allow regex pattern comparison" is deprecated. New client policy executor `tls-client-auth-ca-subject-dn`. |
| Client secrets always 86 characters | Length no longer varies with signing algorithm; existing secrets unaffected. |
| `shutdown-timeout` default 1s → **10s** | Caches now rebalance before shutdown. Restore with `shutdown-timeout=1s`. |
| Session cookies hashed with SHA-384 | `KC_AUTH_SESSION_HASH` and `KEYCLOAK_SESSION` replaced on next request; no config needed. |
| Removed config keys | `spi-user-sessions--infinispan--use-batches`, `spi-user-sessions--infinispan--max-batch-size`. |

**26.7.1** — Admin API access tightened twice, and both can lock people out:
admin roles granted **via protocol mappers no longer grant Admin API access**
(only directly-assigned roles do), and client-scope assignment endpoints now
require `manage` on client scopes. A regression where a custom realm role named
`admin` could not be updated in non-master realms was fixed in the same release.

**26.7.2** — the legacy client-initiated account-linking endpoint
`/realms/{realm}/broker/{provider}/link` is **disabled by default**. Migrate to
AIA `kc_action=idp_link`; `allow-client-initiated-account-linking` restores it
temporarily and is itself deprecated.

**26.7.3** — redirect URIs containing OIDC response parameters (`state`, `code`,
`session_state`, …) are **rejected by default**. The escape hatch
`allow-oidc-params-in-redirect-uris` is deprecated with removal planned for 27,
and `allow.oidc.params.in.redirect.uris` allows per-client migration. Separately,
Authorization Services now reserve the **`kc.` claim prefix** for server-controlled
attributes and filter user-supplied claims carrying it.

**26.7.5** — the `client-updater-source-groups` client-policy condition matches
the **full group path**. A value without a leading slash means a top-level group
(`topGroup` → `/topGroup`, unchanged); a subgroup configured by simple name must
become its full path (`/topGroup/level2group`).

**Feature status moved too.** `step-up-authentication-saml` went preview →
**supported**. SCIM is now **preview** (`--features=scim-api`). Identity
Brokering API **V2** is supported but off by default while V1 is deprecated and
still on by default. The experimental `token-exchange-external-internal:v2` was
removed.

#### Multi-cluster HA without external Infinispan (`stateless`, multi-cluster v2)

**On 26.8+ it is supported and v1 is deprecated:** `multi-site` (v1, external
Infinispan) is deprecated for removal in a future major, `clusterless` will be
removed — migrate both to `stateless` (keycloak.org/high-availability/multi-cluster-v2/migrate-from-v1-to-v2).
The bullets below describe **26.7**, where it was still preview.

Enable with **`--features=stateless`** (26.8+: plus `--cache-embedded-cluster-name`). It connects clusters through their
embedded Infinispan caches and propagates invalidation **through the database**
using an outbox table that other sites poll, which is what removes the external
Infinispan requirement and the Kubernetes/AWS-specific assumptions with it.

On 26.7:

- **It is preview**, stated as such on the introduction and concepts pages.
- **v1 is not deprecated** (it is from 26.8). The HA overview lists single-cluster, multi-cluster
  v1 and multi-cluster v2 side by side as current choices; only v2 carries the
  preview admonition. v1 remains the non-preview path.
- The documented cost is roughly **twice the database CPU and write IOPS**,
  since session data lives in the database and less is cached.
- 26.7.2 fixed an upgrade regression specific to this provider: upgrading to
  26.7.0 with preview features on failed when the stateless cluster provider
  captured a null `NodeInfo` before `postInit`.
