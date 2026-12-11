# Sources — keycloak-iam

Freshened: 2026-12-09 — every row probed. 26.8.2 (2026-11-05) is latest and the security floor; no newer tag or release (GitHub releases/tags, keycloak-k8s-resources tags, quay.io tags, 2026-12-09). Doc pages all returned 200; their Last-Modified of 2026-12-09 07:25 GMT is a site-wide rebuild (all pages within 25 s).

Authoritative external references the skill points at. `freshen` mode probes these and stamps `Last verified:` per row. Mark a row with `<!-- ignore-freshen -->` if the URL is intentionally pinned to a historical state.

## Documentation roots

| URL | Purpose | Last verified | Pinned |
|-----|---------|---------------|--------|
| https://www.keycloak.org/server/all-config | Full CLI option index | 2026-12-09 | — |
| https://www.keycloak.org/server/configuration | Configuration concept overview, build vs runtime | 2026-12-09 | — |
| https://www.keycloak.org/observability/configuration-metrics | Metrics surface (moved from /server/configuration-metrics, which is now a meta-refresh stub) | 2026-12-09 | — |
| https://www.keycloak.org/observability/health | Health endpoints + probe semantics (moved from /server/health, now a meta-refresh stub) | 2026-12-09 | — |
| https://www.keycloak.org/observability/tracing | OTLP tracing options (moved from /server/configuration-tracing; /server/tracing also resolves) | 2026-12-09 | — |
| https://www.keycloak.org/server/logging | Structured logging, JSON output, redaction | 2026-12-09 | — |
| https://www.keycloak.org/server/importExport | `kc.sh export`/`import` modes | 2026-12-09 | — |
| https://www.keycloak.org/server/reverseproxy | Proxy headers, graceful shutdown, client cert lookup | 2026-12-09 | — |
| https://www.keycloak.org/docs/latest/upgrading/index.html | Migration changes per version | 2026-12-09 | — |
| https://www.keycloak.org/docs/latest/server_admin/ | Server admin guide (realms, clients, auth flows, FGAP, organizations, workflows) | 2026-12-09 | — |
| https://www.keycloak.org/docs/latest/server_development/ | SPI guide, theme structure, custom providers | 2026-12-09 | — |

## Operator + Kubernetes

| URL | Purpose | Last verified | Pinned |
|-----|---------|---------------|--------|
| https://www.keycloak.org/operator/installation | OLM and non-OLM install paths | 2026-12-09 | — |
| https://www.keycloak.org/operator/basic-deployment | Minimal `Keycloak` CR | 2026-12-09 | — |
| https://www.keycloak.org/operator/advanced-configuration | Full CR field reference (additionalOptions, podTemplate, scheduling); the standalone /operator/keycloak-cr page is gone (404) | 2026-12-09 | — |
| https://www.keycloak.org/operator/realm-import | `KeycloakRealmImport` CR (page renamed from /operator/realm) | 2026-12-09 | — |
| https://www.keycloak.org/operator/rolling-updates | Zero-downtime patch update strategy (26.6+) | 2026-12-09 | — |
| https://www.keycloak.org/high-availability/introduction | HA topology guide (single + multi-cluster; landing moved from /high-availability/) | 2026-12-09 | — |
| https://github.com/keycloak/keycloak-k8s-resources | Per-version-tag operator install manifests (CRDs + RBAC + Deployment); tags run to 26.8.2 (also 26.7.1–26.7.5; none for 26.6.5+); 26.8.2 `kubernetes/` file list identical to 26.8.1, 26.8.0 and 26.7.0 (only the operator image tag changes in `kubernetes.yml`; image `quay.io/keycloak/keycloak-operator:26.8.2`) | 2026-12-09 | — |

## Securing applications (developer surface)

| URL | Purpose | Last verified | Pinned |
|-----|---------|---------------|--------|
| https://www.keycloak.org/securing-apps/oidc-layers | OIDC integration patterns | 2026-12-09 | — |
| https://www.keycloak.org/securing-apps/dpop | DPoP-bound tokens (RFC 9449) | 2026-12-09 | — |
| https://www.keycloak.org/securing-apps/jwt-authorization-grant | RFC 7523 JWT-Authz-Grant (GA in 26.6) | 2026-12-09 | — |
| https://www.keycloak.org/securing-apps/mcp-authz-server | MCP authorization server (CIMD experimental) | 2026-12-09 | — |
| keycloak/keycloak `docs/documentation/upgrading/topics/changes/changes-26_0_0.adoc`, `changes-25_0_0.adoc`, `changes-26_2_0.adoc`; `common/src/main/java/org/keycloak/common/Profile.java` at tag 26.8.2; `QuarkusKeycloakApplication.createTemporaryAdmin` (main) | 26.0: `proxy` option and hostname v1 removed, `KEYCLOAK_ADMIN`/`_PASSWORD` deprecated (still read as fallback in `createTemporaryAdmin`). 25.0: Argon2 default (24 had pbkdf2-sha512 210k). 26.2: standard token exchange supported, `token-exchange-standard:v2` and `admin-fine-grained-authz:v2` `Type.DEFAULT`; legacy `token-exchange` `Type.PREVIEW`. Corrected 2026-12-11 (skill had 26.4 for the removals, "removed" for KEYCLOAK_ADMIN, 24.x for Argon2, 26.5 for token exchange, FGAP v2 off). Repo advisories now carry `patched_versions` (CVE-2026-18963: 26.4.15/26.6.6/26.7.2; 26.6.6 has no release and no quay.io tag) | 2026-12-11 | — |
| https://www.keycloak.org/securing-apps/token-exchange | RFC 8693 standard token exchange | 2026-12-09 | — |

## Source code + releases

| URL | Purpose | Last verified | Pinned |
|-----|---------|---------------|--------|
| https://github.com/keycloak/keycloak/releases/tag/26.8.2 | Keycloak 26.8.2 release + upgrading notes (`docs/documentation/upgrading/topics/changes/changes-26_8_2.adoc` at tag 26.8.2). Latest (`isLatest`), 2026-11-05. 36 distinct CVE ids in the body. Breaking: Admin REST audience check (`kc-admin-api` scope), protocol-mapper restrictions for client admins and DCR, DCR policy migration (no rolling upgrade), SAML broker bearer/ProxyRestriction checks, token-exchange `exp` cap, auto-link needs trusted email. quay.io tags 26.8.2 and 26.8.2-4 present (re-pushed 2026-12-07; the base image is rebuilt, the tag moves). No 26.7.6, so 26.8.2 is the floor. 26.8.2 does not contain the JGroups `close_notify` suppression (keycloak/keycloak#54025, merged to `main` 2026-10-23; checked against the 26.8.2 commit list). The `release/26.8` branch is 112 commits ahead of tag 26.8.2 (2026-12-09), carries the suppression and further unreleased security fixes (e.g. CVE-2026-116468, CVE-2026-118030); a 26.8.3 is pending, not yet tagged. | 2026-12-09 | 26.8.2 |
| https://github.com/keycloak/keycloak/releases/tag/26.8.1 | Keycloak 26.8.1 release + upgrading notes (`docs/documentation/upgrading/topics/changes/changes-26_8_1.adoc` at tag 26.8.1). Latest (`isLatest`), 2026-10-13. 22 distinct CVE ids in the body (incl. CVE-2026-94000 `manage-users` → `realm-admin` via group, CVE-2026-97846 token exchange skips mTLS binding, CVE-2026-96446 PAR single-use bypass, CVE-2026-107121 SMTP STARTTLS downgrade). Superseded by 26.8.2 (2026-11-05). quay.io tag 26.8.1 present. | 2026-12-09 | 26.8.1 |
| https://github.com/keycloak/keycloak/releases/tag/26.8.0 | Keycloak 26.8.0 release + upgrading notes — (`docs/documentation/upgrading/topics/changes/changes-26_8_0.adoc` at tag 26.8.0). 2026-10-01. 7 CVEs (CVE-2026-12388 IdP-mapper admin-role escalation, CVE-2026-14781, CVE-2026-19608, CVE-2026-4633 + 3 dependency). Quarkus 3.33 → 3.40. | 2026-12-09 | |
| https://github.com/keycloak/keycloak/releases/tag/26.7.5 | Keycloak 26.7.5 release. 2026-09-30, 15 CVEs (incl. CVE-2026-89298 client secret via Client Registration GET to `view-clients`, CVE-2026-93999). 26.7.4 (2026-09-16): 6 CVEs incl. CVE-2026-17526; advisory GHSA-xpwp-2pcm-8xq3 / CVE-2026-90997 (high) `>= 26.7.0, < 26.7.4`. Git tags 26.6.5–26.6.9 (and 26.6.9-redhat2) exist with no GitHub Release and no quay.io image (quay tag API, 2026-12-07). | 2026-12-09 | |
| https://github.com/keycloak/keycloak | Upstream source — option mappers, operator code, themes | 2026-12-09 | — |
| https://github.com/keycloak/keycloak/releases/tag/26.7.0 | 26.7.0 (2026-07-09), first 26.7 release. Line ran to 26.7.5 (2026-09-30); every patch a security batch. Superseded by 26.8.0 (2026-10-01). | 2026-12-09 | 26.7.0 |
| https://github.com/keycloak/keycloak/releases/tag/26.6.4 | 26.6.4 (2026-06-26) — last community 26.6 release (git tags 26.6.5–26.6.7 exist without a Release or quay image); 8 CVEs incl. security fix for CVE-2026-9099 (group-admin → realm-admin escalation, HIGH) | 2026-12-09 | 26.6.4 |
| https://github.com/keycloak/keycloak/releases/tag/26.6.3 | 26.6.3 (2026-06-04) — security batch. **The release notes now credit 16 distinct CVE ids to this tag, not the 3 this row used to list** (counted from the release body 2026-09-15); 26.7.3 now credits 22, 26.7.2 credits 8 (counted 2026-12-07). The three named here — lodash template injection in account/ui, SSRF via the OIDC token endpoint, CORS reflection from an unverified `azp` — are a sample, not the set. Read the release body before scoping a patch window; a release's advisory list can grow after publication | 2026-12-09 | 26.6.3 |
| https://github.com/keycloak/keycloak/releases/tag/26.6.2 | 26.6.2 release notes (2026-05-19) — security-fix batch | 2026-12-09 | 26.6.2 |
| https://github.com/keycloak/keycloak/releases/tag/26.6.1 | 26.6.1 release notes (2026-04-15) | 2026-12-09 | 26.6.1 |
| https://github.com/keycloak/keycloak/releases/tag/26.6.0 | 26.6.0 release notes (highlights: Workflows, JWT-Authz-Grant, zero-downtime updates) | 2026-12-09 | 26.6.0 |
| https://github.com/keycloak/keycloak/security/advisories | Security advisories — canonical CVE list (probe before quoting any CVE ID). 2026-12-07: newest is GHSA-6qm4-x97f-55fh / CVE-2026-18963 (critical, reset-credentials account takeover, published 2026-11-19; patched 26.4.15, 26.6.6, 26.7.2; RHBK 26.4 fixed from operator bundle 26.4.15-1); before it GHSA-xpwp-2pcm-8xq3 / CVE-2026-90997 (high, `>= 26.7.0, < 26.7.4`); the 26.7.5, 26.8.0, 26.8.1 and 26.8.2 CVEs are not in the feed, read the release notes | 2026-12-09 | — |
| https://github.com/keycloak/keycloak-benchmark | Gatling-based load harness (not archived) | 2026-12-09 | — |

**Advisory-feed caveat, observed 2026-07-21.** Eight advisories carry
`published_at: 2026-06-26`, but only one of them (CVE-2026-9099) is credited in
the 26.6.4 release notes published the same day. The feed's
`first_patched_version` is **empty on every one of them**, so the feed alone
cannot tell you which release closes a given CVE. Cross-read the release notes
of each candidate version — do not infer a fix version from the disclosure date.
The ranges can be stale too: the global advisory for CVE-2026-9793
(GHSA-p3v8-fm5p-v84h) lists `<= 26.6.4` with no patched version, while the
26.7.1 release notes credit the fix (checked 2026-10-27).

RHBK lifecycle: https://access.redhat.com/support/policy/updates/red_hat_build_of_keycloak_notes (probed 2026-12-07): 26.x major at least 2 years; minors follow upstream even releases and are patched until the second following minor (~12 months); no "LTS" term. RHBK 26.4 errata seen up to 26.4.18 (RHSA-2026:96038, undated in search).

## Specs referenced

<!-- ignore-freshen --> RFCs and standards don't drift; pinning is intentional.

| URL | Purpose | Pinned |
|-----|---------|--------|
| https://datatracker.ietf.org/doc/html/rfc7523 | JWT Bearer / Authorization Grant | RFC |
| https://datatracker.ietf.org/doc/html/rfc8693 | OAuth 2.0 Token Exchange | RFC |
| https://datatracker.ietf.org/doc/html/rfc9449 | DPoP | RFC |
| https://datatracker.ietf.org/doc/html/rfc7636 | PKCE | RFC |
| https://datatracker.ietf.org/doc/html/rfc8252 | OAuth 2.0 for Native Apps | RFC |
| https://datatracker.ietf.org/doc/html/rfc8414 | OAuth 2.0 Authorization Server Metadata | RFC |
| https://datatracker.ietf.org/doc/html/rfc8707 | OAuth 2.0 Resource Indicators | RFC |
| https://datatracker.ietf.org/doc/html/rfc7591 | OAuth 2.0 Dynamic Client Registration | RFC |
