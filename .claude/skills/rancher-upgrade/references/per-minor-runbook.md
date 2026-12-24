# per-minor-runbook.md — breaking changes 2.11→2.15 + the ordered runbook

**Grounded via `gh` release notes/issues + ranchermanager docs: 2026-05-30; issue states re-read
2026-12-07 (every cited issue; the 2.15 and 2.16 sections re-derived from the 2.15.3 and 2.16.0 notes).** Community-relevant items only; Prime-gated content excluded. **The 2.11–2.14
breaking-change lists were checked for issue state only, not re-derived from release notes** —
cross-check at use time.

**Contents:** [Per-minor breaking changes](#per-minor-breaking-changes--known-issues) (2.11 · 2.11→2.12
· 2.12 · 2.13 · 2.14 · 2.15 · 2.16) · [The runbook — once per minor step](#the-runbook--iterate-once-per-minor-step-211212213214)
(PRE-FLIGHT · UPGRADE · POST-FLIGHT) The
mgmt-cluster k8s window per minor is NOT restated — cite `compat/rancher.md`.

## Per-minor breaking changes & known issues

### 2.11 (GA 2025-03-31)
- **k8s 1.28 & 1.29 removed** (#48628) — clusters must be on k8s ≥1.30 before landing on 2.11.
- **Restricted Admin role removed** (#47875) — affected users lose privileges on upgrade; audit
  bindings first.
- **Multi-Cluster Apps removed** (#39525); legacy CLI + `globaldns` subcommand removed; telemetry /
  opt-out setting removed.
- Imperative API Extension / agg-layer default-on (#47010) — origin of the "agg-layer required" rule.
- **Deprecations *announced* here, enforced in 2.12:** RKE1 EOL (2025-07-31) and Rancher-Istio.

### 2.11 → 2.12 (the first hard wall)
- **RKE1 resource sweep first bites** (#50286) — a gating pre-upgrade check fails the helm upgrade if
  RKE1 leftovers remain. Many 2.11 clusters still carry them. Clean while Rancher is live.
- k8s floor moves 1.30→1.31 (#49679) — lift mgmt + hand-managed downstreams off 1.30 first.
- Helm client must be **≥3.18**.
- **ui-sql-cache disk audit** (see 2.12).

### 2.12 (GA 2025-07-31)
- **RKE1 EOL sweep** is gating (#50286).
- **Server-Side Pagination (`ui-sql-cache`) on by default** (#48691) → ephemeral-disk growth on
  Rancher server + `cattle-cluster-agent` pods → **DiskPressure / pod eviction** risk. Audit node
  ephemeral storage before upgrading.
- Helm **≥3.18** required.
- Rancher-Istio deprecated (community has no Rancher-managed Istio path forward).
- **CIS Benchmarks → Rancher Compliance App** (`cis.cattle.io` → `compliance.cattle.io`, #50795);
  scan history not migrated.
- k8s 1.30 removed (#49679). Imported-cluster reconnect issue on 2.11.x→2.12.0 (#51066).

### 2.13 (GA 2025-11-25)
- **Rancher Provisioning CAPI chart auto-replaced by Rancher Turtles** (#52254) — see
  `capi-turtles-fleet.md`.
- **OIDC Auth Provider settings may be lost** on 2.12.x→2.13.x (#53995, now CLOSED/fixed) — back up
  the OIDC AuthConfig anyway before upgrading.
- k8s 1.31 removed (#51253).
- **Air-gapped CAPI `capi-controller-manager` may fail to go Active**, blocking provisioning post-
  upgrade (#52816) — pre-stage CAPI controller images in the mirror; watch the pod after upgrade.
- *2.12.3→2.13.3 field-validated 2026-05-30 (standalone mgmt cluster):* Turtles auto-swap (#52254)
  ran exactly as described — CAPI relocated to the new Turtles namespaces, the old provisioning-capi
  namespace emptied; Fleet 0.13→0.14 rode the chart; OIDC survived (the #53995 backup was correct
  insurance, not needed). All post-upgrade errors were startup-transient.

### 2.14 (GA 2026-03-26; community line CLOSED at **v2.14.3** — 2.14.4+ are Prime-only — grounded 2026-09-15)
- **Embedded Cluster API removed** (#53291); **CAPI → v1beta2** (#52034/#53334) — one-way rollback
  boundary. See `capi-turtles-fleet.md`.
- **cert-manager compat shims removed** (#52922) — out-of-window cert-manager fails admission; bump
  cert-manager first.
- **Fleet → Helm v4** (v0.15.0); drift-correction issue **#4878 fixed in 2.14.1** — target 2.14.1+ if
  using Fleet drift correction.
- **Google OAuth broken in 2.14.0, fixed in 2.14.1** (#54387 main + #54416 v2.14 backport, both
  CLOSED) — if using Google OAuth, install 2.14.1+, skip the 2.14.0 GA.
- **CAAPF disabled by default at 2.14.1** (turtles#2176).
- Ingress proxy-timeout annotations dropped by default (#53272) — set explicitly if a custom proxy
  relied on them. 2.13.2→2.14 CrashLoop (#53854, CLOSED — fixed at 2.14.0 GA).
- *2.13.3→2.14.2 field-validated 2026-05-30 (standalone mgmt cluster) — completes the 2.12→2.14 path
  end-to-end:* CAPI v1beta1→v1beta2 **did** cross (served + stored), just lagging the helm return —
  the fresh pre-step etcd snapshot was correct discipline. Fleet 0.14→0.15 + Helm v3→v4 migrated clean
  (#4878 did not bite). cert-manager shim removal (#52922) a non-event with cert-manager already
  in-window. Embedded-CAPI removal (#53291) had no separate effect (Turtles owned CAPI from 2.13).
- **2.14 values gotchas:** `includeDefaultExtraAnnotations` default flips **`true→false`**
  (ingress-nginx retiring) — keep `false` for non-nginx ingress (Traefik); it drops nginx-only default
  annotations from the rendered Ingress. A new `gateway.gatewayClass.tls` block also carries a
  `source:` key, so when porting an ingress `tls.source` customization, disambiguate by indent (the
  ingress `source` is shallower) or the edit lands in the wrong block.

### 2.15 (GA 2026-07-30; community line closed at **v2.15.3** — 2.15.4 is not community)
- **k8s 1.34 – 1.36** (adds 1.36 #54303; removes 1.33 #55306). Only **1.34 and 1.35 overlap** with
  2.14's 1.33–1.35, so a mgmt cluster still on 1.33 must move k8s **before** this hop, not after —
  the narrowest overlap on the whole ladder.
- **Target v2.15.3**, the community ceiling, then continue to 2.16. 2.15.2 and 2.15.1 sit below the
  advisory floors (`lifecycle.md` § Security advisories), and never the 2.15.0 GA: 2.15.0 carries two release-blocker regressions that the
  published notes do not mention: local principal search stopped matching `displayName`, making
  **OIDC/SAML-provisioned users unassignable** to projects and clusters (#56392, fixed pre-2.15.1),
  and Rancher **crashloops with "setting is read only"** when `--no-cacerts` has to clear an
  existing `cacerts` Setting (#56522, milestone v2.15.1) — that one blocks migrating TLS source off
  the self-signed CA. Both are invisible in the release notes; read the tracker on this line.
- **Ember-based UI plugins removed** for cluster/node drivers, deprecated since 2.11
  (rancher/dashboard#14005). No shim — migrate to the UI Extensions Framework **before** the hop.
- **`ui-sql-cache` can no longer be disabled** (rancher/dashboard#16822), ahead of 2.16 where it is
  always on. If the flag is currently off, the hop turns it on and there is no way back.
- **Native CAPI infra providers in v2prov: Tech Preview → GA** (#53777); CAPI to **v1.13.2**
  (#54304). Standard-user and create-clusters roles now allow creating/updating CAPI infra objects
  in `fleet-default` — a permission widening: re-check it against the cluster's RBAC before the hop.
- **Rancher chart-repo retention cut to the 7 most recent minors** (~2.5 years). Existing installs
  keep running, but re-deploying an app from a pinned older chart version may find it gone —
  confirm the pin still resolves, or upgrade the app first.
- **2.15.2 can stop Fleet deployments that pin a ServiceAccount** (Fleet 0.16.2, CVE-2026-88808
  fix). The agent now creates the target namespace and copies `downstreamResources` Secrets /
  ConfigMaps with the pinned ServiceAccount's own RBAC, not its own. A pinned SA without those
  rights leaves the deployment "not ready", retrying. Before the hop, list GitRepos/Bundles with
  `serviceAccount` set; grant namespace create + Secret/ConfigMap write, or pre-create the namespace.
  Unpinned deployments are unchanged.
- **Security: v2.15.3 carries the newest batch** — CVE-2026-88809 and CVE-2026-88811 (high) and
  CVE-2026-104623 (medium) on Rancher; CVE-2026-94290 (critical) and CVE-2026-104615 (high) on Fleet
  0.16.3; CVE-2026-88810 on webhook 0.11.4. The Fleet and webhook items live in the
  **`rancher/fleet` and `rancher/webhook` advisory feeds** — a Rancher-only sweep does not see them.
  Fleet 0.16.3 is still inside CVE-2026-104616 (fixed only by 2.15.4, not community, or 2.16.0),
  and inside CVE-2026-144836 (critical), -144837 and -144838 (fixed in Fleet 0.16.5; 2.16.0's Fleet
  0.17.0 is inside them too). See `lifecycle.md`.
- **Open on this line — re-check state before committing to the hop:**
  - **#57078 (OPEN)** — after 2.14.2 → 2.15.1, downstream clusters stuck `Provisioning` with
    "Failed to get token secret … crt-token-system not found". The reporter rolled back to 2.14.2
    and restored a pre-upgrade backup; even after re-upgrading, most clusters needed their
    registration command re-run by hand. **The single biggest reason to take a fresh etcd snapshot
    before this hop** on a fleet with many long-lived downstream clusters. One cause — the cluster
    agent redeployed with an empty registration token (#58028) — is fixed in **2.15.3**
    (#58029); the remainder is milestoned v2.17.0 (its 2.15 backport #57913 targets v2.15.6, not
    community). The 2.16.0 notes carry it as a known issue: imported clusters whose registration token
    rotates while they are disconnected cannot reconnect once the grace period ends — re-run the
    registration command from the cluster's Registration tab, or raise `crt-default-grace-period-minutes`
    / disable the `crt-token-ttl-rotation` feature flag beforehand. Keep each downstream's registration
    command at hand.
  - **#57050 (fixed in v2.15.2)** — on 2.15.0–2.15.1, `inheritedFleetWorkspacePermissions` on a
    GlobalRole drives an endless ClusterRole create/delete loop that floods the logs.
  - **#57196 (OPEN, backlog — no fix scheduled)** — downstream cluster stuck `Unavailable` after
    upgrade despite a working agent tunnel; Ready/Connected stops tracking session state once
    `cattle-credentials` is regenerated during the upgrade.
  - **#57240 (OPEN)** — `CATTLE_SYSTEM_DEFAULT_REGISTRY` ignored on the 2.15.1 single-node Docker
    install, CoreDNS falling back to `docker.io`. **Air-gap relevant.**
  - **#58320 (OPEN, ms v2.17.0; backports v2.15.5 and v2.16.1)** — after 2.14.3 → 2.15.x the planner
    adds `plan.cattle.io/*` node labels, so every node of every v2prov cluster is cordoned, drained
    and has `rke2-agent` restarted, one node at a time, with no spec change. Community 2.15.3 has no
    fix: budget the rolling restart (PodDisruptionBudgets, VM-hosted control-plane quorum) before the hop.
- **No minimum source version is stated** for upgrading to 2.15. That is an absence in the notes,
  not permission to skip a minor — the no-skip rule below still governs.

### 2.16 (GA 2026-11-30; current community line, **v2.16.0**)
- **k8s 1.35 – 1.37** (adds 1.37 #55781; removes 1.34 #57345). Only **1.35 and 1.36 overlap** with
  2.15's 1.34–1.36: a mgmt cluster still on 1.34 must move k8s **before** this hop, and every
  downstream on 1.34 must be lifted to ≥1.35 before it (`kdm-downstream-matrix.md`).
- **Target v2.16.0, after checking the open regressions.** No 2.16.1 exists; issues milestoned v2.16.1
  are open — re-read that milestone before the hop. #59181 (release-blocker): a downstream cluster
  whose registry differs from the global `system-default-registry` gets a double-prefixed
  `rancher-assets` image and its cattle-cluster-agent sticks in ImagePullBackOff — **air-gap
  relevant**. #59160 (release-blocker): Entra ID users in very many groups hit HTTP 431. #59207
  (open, v2.16.1) and #59193 (fixed on the 2.16.1 line, not in 2.16.0; allowlist setting
  `tls-internal-cn-allowed-services`): Rancher embedded in Harvester. #58745: `rancher-save-images.sh` under Podman archives one
  image, not the list — check the tarball size.
- **Production image is `rancher/rancher-server`** (chart default `image.repository`, #57653);
  `rancher/rancher` stays for single-node Docker. Air-gap: mirror from the 2.16 `rancher-images.txt`
  and drop any `image.repository: rancher/rancher` override from the values file.
- **`ui-sql-cache` flag and the CLI `--sql-cache` flag are removed**; server-side pagination and the
  SQLite cache are always on (#53985, #53996). Audit node ephemeral disk first (2.12 note).
- **Turtles v0.28 (CAPI v1.14): CAAPF is unsupported.** Provider install is removed from the
  `rancher-turtles-providers` chart; migrate CAAPF-managed clusters per Turtles' CAAPF migration guide
  before the hop. CAPA EKS and CAPG GKE clusters show "updating" under CAPI 1.14 (upstream CAPI#14086).
- **Fleet 0.17.0 breaking changes** (multi-tenant `Policy` with `requireServiceAccount`): Helm
  namespace creation is off unless `allowNamespaceCreation: true`; `downstreamResources` Secrets and
  ConfigMaps are copied only if listed in the new `allowedDownstreamResources` (empty list = none);
  deployment ServiceAccounts need namespace `patch`, not `update`; cross-namespace kubeconfig Secrets
  need the `fleet.cattle.io/kubeconfig-referenceable-from` label; registrations bind to their token;
  `valuesFiles` paths are limited to the checkout root; `getHostByName` is gone from templates.
  `GitRepoRestriction` is deprecated — migrate to `Policy` before 2.17. Before the hop, list
  GitRepos/Bundles with `serviceAccount` set (extends the 2.15.2 check).
- **Webhook GET check:** adding or changing a `machineSelectorFiles` entry, creating a cluster, or
  relabeling a cluster needs GET on each referenced Secret/ConfigMap.
- **Standard `user` and `clusters-create` roles can read `capiproviders`**, whose `.spec.variables`
  show in plain text: keep credentials in `.spec.credentials`.
- **BRO resource set adds CAPI provider resources** (Turtles native and plug-and-play clusters, with
  caveats in the BRO usage guide); the chart (`111.x+up12.0.0`) needs k8s ≥1.35.
- **#58290 (OPEN, ms v2.17.0):** after 2.13 → 2.14/2.15 an old `rke2-machineconfig-cleanup` CronJob,
  ServiceAccount and ConfigMap stay in `fleet-default` (old agent image, a copy of the local
  registration token). Delete those three after the upgrade; keep the shared ClusterRole/Binding.
- The 2.15 known issue #57078 carries over (token-rotation reconnect, above).
- **No minimum source version is stated** for upgrading to 2.16; the no-skip rule still governs.

## The runbook — iterate ONCE PER MINOR STEP (2.11→2.12→2.13→2.14→2.15→2.16)

The supported path is one minor at a time on the latest **community** patch of each minor; run this
whole block per step. Only the newest minor still receives community patches, so every hop below
2.16 lands on a frozen ceiling that sits under its advisory floors — see SKILL.md House Rule #4.

**Execution model (field-validated 2026-05-30).** Treat each step as `MANDATORY`, `CONDITIONAL`
(predicate stated — verify, then skip silently if it doesn't apply), or `MAY-NOT-APPLY`. Evaluate
each against the live cluster and drop the inapplicable ones in one line — don't re-litigate them as
open questions (image mirroring is air-gap-only; re-grounding is stale-date-only; BRO is if-installed).
The prep → port-values → template → diff → upgrade → verify chain is **reversible up to the
`helm upgrade`** — execute it continuously, no per-step sign-off. The one genuinely irreversible fork
is the **etcd-snapshot-then-CAPI-v1beta2 migration at 2.14**; stop and confirm there, nowhere else.

**PRE-FLIGHT**
0. **Kubeconfig not Rancher-proxied** (`server` ∌ `/k8s/clusters/`) — else switch to the RKE2/RKE
   admin kubeconfig FIRST; upgrading through the proxy severs the API mid-apply
   (`prereqs-and-ordering.md` § Pre-flight). Also silence any pre-existing reconcile-error loop now
   (e.g. an orphaned cloud credential whose token was deleted), so post-upgrade logs are clean signal.
1. Confirm the cluster is on the **community ceiling of the current minor** — NOT the newest tag,
   which is Prime-only for every non-current minor (`lifecycle.md` § Latest patch per minor).
2. **Back up:** BRO backup **and** an RKE2 etcd snapshot of the mgmt cluster (`prereqs-and-ordering.md`).
3. **k8s floor:** get the mgmt cluster (and hand-managed downstreams) onto the target minor's k8s
   floor (cite `compat/rancher.md`).
4. **Helm client ≥3.18** (2.12+).
5. **cert-manager** in the supported window (mandatory before 2.14 — shims are gone).
6. **Downstream coordination:** lift any *trailing* downstream cluster into the target Rancher's KDM
   window NOW (`kdm-downstream-matrix.md`), before the host upgrade.
7. **Step-specific gates:**
   - → 2.12: delete RKE1 leftovers (#50286); audit ui-sql-cache ephemeral disk (#48691); audit
     Restricted-Admin / MCA usage.
   - → 2.13: back up the OIDC AuthConfig (#53995); air-gap — pre-stage CAPI controller images (#52816).
   - → 2.14: re-enable Turtles if it was disabled (else v2prov breaks); target **2.14.1+** if Google
     OAuth or Fleet drift correction is in use; set Ingress timeout annotations explicitly (#53272);
     set `features.use-caapf.enabled: true` first if CAAPF was in use; move CAPRKE2 `v1alpha1`
     manifests to `v1beta1` (`capi-turtles-fleet.md`).
   - → 2.15: mgmt k8s ≥1.34; migrate Ember UI plugins; list Fleet GitRepos/Bundles that pin a
     `serviceAccount`; budget the rolling v2prov node restart (#58320); fresh etcd snapshot (#57078).
   - → 2.16: mgmt k8s ≥1.35 and every downstream ≥1.35; migrate CAAPF-managed clusters; check Fleet
     `Policy` gates; mirror the `rancher-server` image and drop a `rancher/rancher` `image.repository`
     override; re-read the v2.16.1 milestone (#59181, #59160).

**UPGRADE**
8. Upgrade the **management Rancher chart FIRST** (air-gap variant + `--set` flags from
   `air-gap-procedure.md`), to the **latest patch** of the target minor (avoid a `.0` with a known
   regression, e.g. 2.14.0; 2.16 has only its `.0`, so gate it on the open-regression check in § 2.16).
9. Let CAPI/Turtles + CRD migrations reconcile before touching downstream.

**POST-FLIGHT**

> **Verify on the SETTLED state — never "correct" the plan from an unsettled snapshot.** After
> `helm upgrade` returns, the Fleet version bump, the Fleet **Helm v3→v4** migration, and the CAPI
> CRD version change are Rancher-driven ASYNC reconciliations that settle **~5–15 min later**, not in
> the helm output. Read them from durable truth — the **`fleet-version` setting**, CRD
> **`storedVersions`**, and **Job/helm-operation completion** — NOT the transient mid-reconcile pod
> image. Snapshotting too early reports **false negatives** ("Fleet didn't bump", "CAPI stayed
> v1beta1"); if such an observation contradicts this runbook, **re-check after settling — do not write
> the contradiction back into the plan.** (field-validated 2026-05-30: both transitions lagged the
> helm return, then completed exactly as predicted.) The values re-port between minors is usually
> trivial — a straight copy of the site's customizations if no keys moved.

10. Rancher pods healthy (watch CrashLoop @2.14, DiskPressure @2.12).
11. Auth intact — OIDC (@2.13), Google OAuth (@2.14).
12. CRD migrations landed — `compliance.cattle.io` replacing `cis.cattle.io` (@2.12); CAPI CRDs at
    v1beta2 with no orphaned v1beta1 (@2.14).
13. Imported/downstream clusters reconnected (@2.12 #51066); v2prov works (Turtles enabled, @2.14).
14. Fleet healthy (drift correction, #4878 @2.14).
15. **Now** bump downstream k8s minors that the new KDM unlocked.
16. Proceed to the next minor step (back to PRE-FLIGHT #1).
