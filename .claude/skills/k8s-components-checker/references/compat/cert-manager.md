# cert-manager — compat (sifted from published_matrix)

- **Primary source:** https://cert-manager.io/docs/releases/
- **Secondary sources:** https://github.com/cert-manager/cert-manager/releases
- **Truth source type:** `published_matrix`
- **Axis type:** `single`
- **min_tracked_version:** 1.17
- **Last sifted:** 2026-11-25 — support table (website `content/docs/releases/README.md`, live page identical): matrix unchanged. New patch **v1.20.5** (2026-10-28): base images move to Debian 13 and drop the compromised eMudhra "emSign ECC Root CA - G3" root, Go 1.26.10 (crypto/x509 CVE), `golang.org/x/net` v0.60.0 / v0.62.0 (five reachable HTTP/2 CVEs in v1.20.4), `golang.org/x/crypto` v0.57.0, go-jose v4.1.6. **Security floors: 1.21.3 / 1.20.5** (v1.21.3 carries the same eMudhra + Go fixes, an ACME ARI renewal-loop fix, and stops the controller copying a private key from a Secret the Certificate does not own). 1.22 has only `v1.22.0-alpha.0` (2026-11-24); the page still lists 1.22 as `~Nov 2026`, k8s window TBD. Earlier sift 2026-10-27 — v1.21.3 (2026-10-23). Previous: 2026-09-24 — matrix unchanged (1.21 → k8s 1.33–1.36 / OpenShift 4.20–4.22, 1.20 → 1.32–1.35 / OpenShift 4.19–4.21, EOL triggers unchanged). Patch ceilings: **1.21.3** (2026-10-23), **1.20.5** (2026-10-28), **1.19.6** (2026-06-25), **1.18.6** (2026-02-24). Upcoming: **1.22 ~Nov 2026, not GA** (alpha only; EOL: release of 1.24; k8s window TBD).
- **Last release-verified:** 2026-11-25 — `gh release list`; no repo security advisories published since 2026-09-01.
- Policy verbatim: *"All cert-manager releases are supported at least until the release of a second subsequent version"*, and *"Only the last patch release of each branch is supported."* — the patch ceilings above are the actionable figure, not the minor.

Support policy: each release is supported until two subsequent minors ship, so
exactly two minors are "current" at any time. Minors cadence ~4 months. Current
matrix at sift time: **1.21 (current, GA 2026-07-08)**, **1.20 (current)**,
**1.19 EOL as of 2026-07-08** when 1.21 shipped (kept in scope per the
registry's "current + prior 2 minors" floor). 1.21 EOLs at the release of 1.23.

| Minor | Released | k8s range | Status |
|---|---|---|---|
| 1.21 | 2026-07-08 | **1.33 – 1.36** | current |
| 1.20 | 2026-03-10 | 1.32 – 1.35 | current |
| 1.19 | 2025-10-07 | 1.31 – 1.35 | EOL 2026-07-08 |

**k8s floor moved to 1.33 in 1.21** — a cluster on 1.32 can run 1.20 but not 1.21. **When 1.22 GAs, 1.20 reaches EOL** (support table: 1.20 EOL = release of 1.22) — a 1.20 landing is temporary. 1.22 is GA: `v1.22.0` released 2026-12-17, with `v1.21.4` the same day (`gh release list -R cert-manager/cert-manager`, checked 2026-12-20). So 1.20 is now EOL: land on 1.21.4 or 1.22.0, not 1.20.5. Re-check the k8s floor of 1.22 against its release notes before relying on this. Vendor-only: Palo Alto Networks sells a **1.17 LTS** (EOL 2027-02-03); the community 1.17 line is EOL (2025-10-07) and the matrix gives it no k8s 1.34+ overlap.

## 1.21.0 (2026-07-08)

- **k8s floor:** 1.33 – 1.36 (latest patch: v1.21.3, 2026-10-23; OpenShift 4.20 – 4.22). **Security floor: v1.21.3** (eMudhra root removed, Go 1.26.10, x/net v0.60.0, private-key-copy fix; header).
- **Known issue — controller crash-loop (#9031), fixed in v1.21.1 (#9038):** on
  1.21.0, setting `spec.renewal.policy: Disabled` on any Certificate caused a
  nil-pointer panic in the trigger controller, crash-looping the controller
  process for the whole cluster. Resolved — upgrade to ≥1.21.1 (now 1.21.3)
  rather than avoiding the field.
- **Known issue — Issuer stuck at `InvalidSolver` (#9036), fixed in v1.21.1
  (#9083):** on 1.21.0, eager validation of ACME solver Secrets meant an Issuer
  referencing a not-yet-created Secret went `Ready: False` and did not
  self-correct when the Secret appeared. Resolved in 1.21.1+.
- **1.21.2 (2026-09-11):** a namespaced Vault `Issuer` no longer authenticates
  to Vault using the controller's ambient AWS credentials for IAM auth unless
  `--issuer-ambient-credentials` is set explicitly (`ClusterIssuer` and
  explicit `serviceAccountRef`/IRSA are unaffected) — review namespaced Vault
  Issuers relying on ambient creds before upgrading. The validating webhook now
  also enforces identity/approval/resource checks on equivalent-converted
  non-v1 API version requests, which previously could skip validation — a
  request silently admitted before may now be denied.
- **1.21.3 (2026-10-23):** removes the compromised eMudhra root from the base
  images (Go 1.26.10 also rejects chains through its intermediates); fixes an
  ACME ARI renewal loop (stale ARI window re-issuing until the CA rate limit —
  new `status.acme.ari.certID`); the `requestmanager` / `issuing` controllers
  consume `status.nextPrivateKeySecretName` only for a labelled Secret the
  Certificate owns (closes a private-key copy by a writer of
  `certificates/status`); Helm chart quotes `http_proxy` / `https_proxy` /
  `no_proxy`. **Security floor for 1.21.**
- **Breaking (Helm chart):**
  - Default `tokenrequest` RBAC removed — the chart no longer grants the
    controller `serviceaccounts/token: create` on its own ServiceAccount. If
    `serviceAccountRef.name` points at the controller SA, create the
    Role/RoleBinding yourself or move to a dedicated SA.
  - `prometheus.servicemonitor.targetPort`, `prometheus.servicemonitor.path`,
    and `prometheus.podmonitor.path` **removed**; metrics port renamed
    `tcp-prometheus-servicemonitor` → `http-metrics`. The values schema is
    `additionalProperties: false`, so a leftover key fails the upgrade with a
    schema validation error — strip them from overrides *before* upgrading.
  - `cert-manager-edit` aggregate ClusterRole no longer grants `create` on
    Challenges or `create`/`patch`/`update` on Orders
    (GHSA-8rvj-mm4h-c258). Already shipped in 1.20.3 / 1.19.6, so it is not a
    new break if coming from those patches.
- **Deprecations:** `enableGatewayAPI` / `enableGatewayAPIListenerSet` →
  `gatewayAPI.enabled` / `gatewayAPI.enableListenerSet` (old fields still work).
- **Notable:** ACME Renewal Information (ARI, RFC 9773) behind the `ACMEUseARI`
  feature gate; AWS IAM auth (IRSA / EKS Pod Identity) for the Vault issuer;
  `Modern2026` FIPS 140-3 PKCS#12 profile.

## 1.20.0 (2026-03-10)

- **k8s floor:** 1.32 – 1.35 (latest patch: v1.20.5, 2026-10-28; OpenShift 4.19 – 4.21).
- **Breaking:** Default container UID changed from 1000 → 65532, GID 0 → 65532
  (PR #8408). PodSecurityPolicy / SecurityContextConstraints / RunAsUser pinning
  in operator overlays will reject the new pod spec; review chart values
  `securityContext.runAsUser/runAsGroup` before upgrading. `DefaultPrivateKey
  RotationPolicyAlways` feature gate is now GA and **cannot be disabled** —
  every Certificate without an explicit `rotationPolicy` rotates the private
  key on every renewal (this was already the 1.18 default but is now locked).
- **CRD migrations:** None. CRDs ship in `cert-manager.crds.yaml` alongside the
  bundle; `helm upgrade --set crds.enabled=true` continues to manage them.
- **Upgrade ordering:** Apply new CRDs before the controller (standard cert-
  manager upgrade rule; the Helm chart does this automatically when
  `crds.enabled=true`). No special pre-bump ordering for k8s itself.
- **Deprecations:** None new at the API surface. `XListenerSets` feature gate
  promoted to `ListenerSets` (rename, not removal).
- **Notable:** Adds Azure Private DNS support, Gateway-API `parentRef` no
  longer required for ACME, `OtherNames` SAN type promoted to Beta. New
  `extraContainers` Helm value for sidecars (e.g. AWS IAM Roles Anywhere).
  1.20.0 already carries the DNS-response DoS fix (CVE-2026-25518, PR #8469)
  and the Go 1.25.5 fix for CVE-2025-61727 / CVE-2025-61729. **Security
  floor: 1.20.5** — CVE-2026-62290 (GHSA-8rvj-mm4h-c258, high: a direct ACME
  Challenge bypasses the Issuer's DNS01 solver policy) affects ≤ 1.20.2 (fixed
  1.20.3); 1.20.4 had five reachable HTTP/2 CVEs in `golang.org/x/net`, and
  **1.20.5** (2026-10-28) fixes them, bumps `golang.org/x/crypto` to v0.57.0
  (CVE-2026-56855, CVE-2026-78662) and removes trust in the compromised eMudhra
  "emSign ECC Root CA - G3" (base images move to Debian 13; Go 1.26.10
  `crypto/x509` also rejects chains through the compromised intermediates).
  1.20.4 also fixed an ingress-shim applyset-label regression (#9315). Scanners
  still flag GO-2026-5932 (`x/crypto/openpgp` unmaintained, not imported by
  cert-manager, no fixed version). Building 1.20 from source now needs Go 1.26
  (`go.mod` directive); released binaries are unchanged.
  The EOL 1.19 / 1.18 lines have **no** eMudhra or HTTP/2 fix — 1.19.6 /
  1.18.6 are their last releases.

## 1.19.0 (2025-10-07)

- **k8s floor:** 1.31 – 1.35 (latest patch: v1.19.6, 2026-06-25 — GHSA-8rvj-mm4h-c258
  fix, same as 1.20.3/1.21.0's `cert-manager-edit` ClusterRole tightening).
- **Breaking:** API defaults added for Certificate `issuerRef.kind` (`Issuer`)
  and `issuerRef.group` (`cert-manager.io`). Per release-note bug item #8160,
  Certificates created on ≤1.18 with omitted kind/group were unnecessarily
  renewed once on upgrade to 1.19.x; mitigated in 1.19.1+. Plan for a
  re-issuance burst on the LE / step-CA / Vault path if jumping straight from
  1.17→1.19.0; use 1.19.5 or later to avoid this.
- **CRD migrations:** None — schema-additive only.
- **Upgrade ordering:** Apply CRDs before controller. From 1.18: no extra step.
- **Deprecations:** ACME client core metrics drop the `path` label
  (PR #8109) — Grafana dashboards / Prometheus alerts grouping on `path` will
  go empty. Reverted: `global.rbac.disableHTTPChallengesRole` Helm option
  introduced in 1.18 was rolled back here (#7836) — if a chart values file
  references it, the upgrade will warn but not fail.
- **Notable:** `CAInjectorMerging` feature gate promoted to Beta and on by
  default. Server-side-apply `applyconfigurations` generated for all CRDs.
  IPv6 rules added to default network policy. `certmanager_certificate
  _challenge_status` metric added.

## 1.18.0 (2025-06-10, EOL 2026-03-10)

- **k8s floor:** 1.29 – 1.33 (latest patch: v1.18.6, 2026-02-24 — fixes
  CVE-2025-68121; the same controller-panic-via-DNS-cache DoS fixed for 1.20 at
  1.20.2 landed here at v1.18.5, GHSA-gx3x-vq4p-mhhv).
- **Breaking:**
  - Default `Certificate.spec.privateKey.rotationPolicy` flipped `Never` →
    `Always` (#7723). Every renewal now rotates the private key by default;
    HPKP / certificate-pinning consumers must explicitly set `rotationPolicy:
    Never` or break clients.
  - Default `Certificate.spec.revisionHistoryLimit` set to `1` (#7758).
    Prior behaviour kept unbounded `CertificateRequest` history; rollback
    workflows that read older CR revisions need to set this explicitly.
  - HTTP-01 ingress `pathType` default flipped `ImplementationSpecific` →
    `Exact` (#7767). With ingress-nginx as of 1.18 release time, this hit a
    known issue (#7791) where the validating webhook rejected the path —
    pinned `pathType: ImplementationSpecific` via the new feature gate
    `ACMEHTTP01IngressPathTypeExact` (1.19 adds the gate to flip back).
- **CRD migrations:** None. CRD schema is additive.
- **Upgrade ordering:** Apply CRDs before controller. From 1.17: standard
  Helm upgrade path.
- **Deprecations:** `ValidateCAA` feature gate removed (was deprecated; setting
  it now logs a warning and does nothing — #7553). `UseDomainQualifiedFinalizer`
  promoted to GA. `AdditionalCertificateOutputFormats` promoted to GA (always
  on).
- **Notable:** Adds ACME profiles extension support (draft RFC). New `iss` /
  `ciss` short names for `kubectl get`. Vault issuer gains `serverName` for SNI
  validation. Venafi issuer rebranded internally to CyberArk (no API change).

## 1.17.0 (2025-02-03, EOL 2025-10-07)

- **k8s floor:** 1.29 – 1.33 (latest patch: 1.17.4, 2025-07-02). **Floor jumped
  from 1.25 (1.16) → 1.29 here** — operators on k8s 1.25–1.28 cannot land on
  1.17; must bump k8s first or stay on 1.16.x.
- **Breaking:**
  - CA / SelfSigned issuers now use SHA-384 for RSA ≥ 3072-bit and SHA-512 for
    RSA ≥ 4096-bit signatures (#7368). Previously always SHA-256. Validate
    downstream verifiers (legacy HSMs, older Java truststores) accept the new
    hash before upgrade if you mint large RSA CAs.
  - Unstructured controller log lines replaced with structured logs (#7461) —
    log-scrapers / Loki / Splunk alerts that grep raw strings will go silent.
- **CRD migrations:** None. Schema additive — adds literal `keystores.jks
  .password` / `keystores.pkcs12.password` fields, mutually exclusive with the
  existing `passwordSecretRef`.
- **Upgrade ordering:** Apply CRDs before controller. From 1.16: standard Helm
  upgrade path — but k8s floor jump (see above) is the gating constraint.
- **Deprecations:** `ValidateCAA` feature gate deprecated, scheduled for removal
  in 1.18 (carried through — see 1.18 section). Enabling it in 1.17 only logs a
  warning.
- **Notable:** `NameConstraints` and `UseDomainQualifiedFinalizer` feature gates
  promoted to Beta (on by default). New `CAInjectorMerging` feature gate added
  (alpha, off by default — promoted to Beta in 1.19). Helm gains
  `webhook.extraEnv` / `cainjector.extraEnv` / `startupapicheck.extraEnv`. New
  Azure DNS `tenantID` field for managed-identity + service-principal combos.
  Security fix GHSA-r4pg-vg54-wxx4 (low: PEM-size DoS in controller) shipped in
  1.17.0; later patches 1.17.1–1.17.4 are bug-only (no compat impact).

## Matrix vs release-notes discrepancy

The matrix page lists 1.18 as "Recently EOL'd" (EOL 2026-03-10 when 1.20
shipped) but supports k8s 1.29–1.33, which means **1.18 has no overlap with
k8s 1.34 or 1.35**. If operators are still on 1.18 in 2026-05-28, any plan
to bump k8s past 1.33 requires bumping cert-manager to ≥1.19 (k8s 1.31–1.35)
first. Verdict-relevant: 1.18 on k8s 1.34+ is unsupported by the matrix
even though the release-notes never call it out — matrix is authoritative.

1.17 sits below the floor entirely: 1.29–1.33 means **1.17 has no overlap
with k8s 1.34+**, and at 2026-05-28 1.17 has been EOL since 2025-10-07. Any
cluster still on 1.17 is unsupported regardless of the k8s minor — citation:
matrix row "1.17 → 1.29 → 1.33" (cert-manager.io/docs/releases) cross-checked
against v1.17.0 / v1.17.4 release notes (no contradicting floor signal).
