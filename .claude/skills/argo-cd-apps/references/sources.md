# Sources — Argo CD application authoring

Freshened: 2026-12-09 — every row probed; no release or advisory newer than 2026-12-07 (v3.6.4 latest, v3.5.10, v3.4.16; last advisory batch 2026-11-24); the cited `gitops-engine/` change is performance work only.

Dated index of authoritative URLs and the local clone the skill cites. Freshen
Mode reads this file, probes each row, and stamps `Last verified` (and
`Pinned` where applicable). The oldest `Last verified:` caps Dim 9 of the
quality rubric.

## Convention

Each row has `Source`, `URL`, `What it contains`, `Last verified` (YYYY-MM-DD),
`Pinned` (version, git ref, or commit SHA — optional). Rows the author wants
freshen to skip get `<!-- ignore-freshen -->` at the end.

## Partial fact pass: 2026-12-28

Read at tag v3.6.6 in a local clone; the stamp above is kept. Corrected:

- **AppProject matching.** `isDestinationMatched` and `IsSourcePermitted`
  (`pkg/apis/application/v1alpha1/app_project_types.go`): `server` and `name`
  are ORed, and a `!` entry counts as an allow for everything it does not match.
  A copy of the source check permits an unrelated host with
  `[team-alpha/*, !team-alpha/secret-repo]` and refuses it without the `!` entry.
- **Git generator parameters.** `buildPathParameters`
  (`applicationset/generators/repo_path_utils.go`) sets `path.*` only.
- **Merge under goTemplate.** `list.go` returns the element as is, so
  `values.redis` stays a flat key. ClusterDecisionResource (`duck_type.go`) sets
  `name` and `server` from the matched cluster.
- **jq timeout key.** `controller.ignore.normalizer.jq.timeout` in
  `manifests/base/application-controller/` at v3.6.6, v3.5.12 and v3.4.18;
  `docs/user-guide/diffing.md` has the short key.
- **Hydrator** does not clean its path (`docs/user-guide/source-hydrator.md`,
  "Application Path Cleaning Behavior", v3.4.18 to v3.6.6).
- **`skip-reconcile`** is the cluster Secret annotation
  (`docs/operator-manual/cluster-management.md`); `deletion-approved` is read from
  the Application (`types.go`).
- **`bearerToken`** exists on repositories, "for Git BitBucket Data Center auth"
  (`repository_types.go`), and is sent as a Bearer header (`util/git/creds.go`).
- **`scm-creds`** is checked only with `--token-ref-strict-mode` (default false).

## Freshen pass: 2026-12-09

Every row re-probed; 29 dated cells restamped. No finding changed skill text.

- **Releases and advisories unchanged.** `gh release list` top is still v3.6.4
  (2026-12-02), v3.5.10 and v3.4.16 (2026-12-01); the advisory list has nothing
  published after 2026-11-24. Floors in SKILL.md stay valid.
- **Cited file changed (`gitops-engine/` tree).** Four commits 2026-12-07 to
  2026-12-09 (#31518, #31527, #31543, #31634): controller and validator
  performance, no behavior change. `pkg/sync/sync_tasks.go` on `master` is
  272 lines, last commit 2026-07-22; its kind list and phase order match
  `references/sync.md` exactly.
- **Issues.** #29644, #29068, #29069 still OPEN, fix PR #29646 open; #29058
  CLOSED 2026-11-03; #27136 merged 2026-06-29.
- **Unreleased on `master`, not recorded** (not in any tag): Helm value files
  from OCI repositories (#28574), AWS CodeCommit IAM auth (#31327), opt-in
  case-insensitive RBAC subject matching (#30989), HPA metric-failure health
  grace window (#31114).
- **Blog.** Direct fetch still 403; Brave's index returns the v3.6 RC1 post and
  no GA post.
- All 24 URLs in this file: 200 except the blog (403).

## Prior freshen pass: 2026-12-07

Every row re-probed. Read the unfiltered `gh release list`, the advisory list,
the docs at tags v3.6.4 / v3.5.10 / v3.4.16 in a local clone, and the closing
evidence of each cited issue.

- **v3.6 GA.** v3.6.0 2026-11-03, latest **v3.6.4** (2026-12-02, isLatest);
  v3.5.10 and v3.4.16 (both 2026-12-01); v3.3.19 (2026-11-02) is the last 3.3.
  Docs say only the three newest minors get patch releases
  (`developer-guide/release-process-and-cadence`), so v3.3 is EOL. `stable`
  now resolves to v3.6.x; `/en/stable/.../upgrading/3.5-3.6/` returns 200 and
  the row was moved off `/en/latest/`.
- **Security: two new batches.** 2026-11-24, seven advisories, patched only in
  3.6.3 / 3.5.9 / 3.4.15 (3.3 listed affected, no patch): GHSA-w7rw-fg89-2cjf
  (high, unauthenticated API-server crash), GHSA-rxm8-qc6h-3c8h (high, Helm chart
  `home` XSS), GHSA-mfgm-4p7x-3ccr (high, repository upsert overwrite),
  GHSA-rvmf-gjc9-wjgq (high, ApplicationSet delete ignores namespaces),
  GHSA-v2hj-322q-6cg4 (medium, `helm.releaseName` templated; workarounds read from
  the advisory), GHSA-q4f6-wc8m-r246 (medium, Bitbucket webhook credential
  forward), GHSA-8cfq-7w4v-ggm3 (medium, world-readable Dex config). 2026-11-20
  backfill: GHSA-jj8j-82j2-7ph7 (incomplete CVE-2026-45737 fix; fixed 3.6.0 /
  3.5.1 / 3.4.7 / 3.3.14), GHSA-hr74-g9pw-j38m (Cluster generator credentials via
  `last-applied-configuration`; fixed 3.6.0 / 3.5.7 / 3.4.13 / 3.3.19),
  GHSA-rq7v-q562-vwcq (tar symlink escape; fixed 3.6.0 / 3.5.5 / 3.4.11 /
  3.3.16), GHSA-h67h-99w8-xf8r (fixed 3.1.0), and four 2.x-only entries.
- **Maturity claims that were wrong, corrected.** The skill said impersonation
  was Beta in v3.4 and ApplicationSet-in-any-namespace Stable in v3.4.
  `feature-maturity.md` at v3.4.16 lists impersonation Alpha and AppSets in any
  Namespace Beta; at v3.5.0 both are promoted (the docs commits `3c233ccda` and
  `04fa70c4a` and the server-operations change #26898 are first contained in
  v3.5.0). Source Hydrator reads Beta in the v3.5.0+ docs; two reference files
  still said Alpha. Impersonation, Hydrator, Progressive Sync, Proxy Extensions
  remain Beta on v3.6.4; ApplicationSet Web UI is Alpha (v3.5.0).
- **Issue states.** #29644 still OPEN, fix PR #29646 open; #27136 is contained in
  v3.6.0-rc1 and was cherry-picked to 3.3 / 3.4 / 3.5 (#28505–#28507), so all
  four lines carry the regression. #29068 still OPEN: a maintainer found two Helm
  changes (4.2.0 drops a `null` chart default; 4.1.3, backported to Helm 3.20.1,
  keeps a `null` set over a `null` default) and that Argo CD drops explicit
  `null`s of known kinds before diffing, so the effect is an OutOfSync that one
  sync clears; the 3.4-3.5 upgrade guide at v3.6.4 says the same. #29058
  CLOSED 2026-11-03 "Fixed by #28518"; #28518 is contained in v3.6.0 and in no
  3.5.x release (3.5.2 carried the sibling #28904). #29069 still OPEN with one
  reporter and no repro; `reposerver/repository/repository.go` at v3.5.10 expands
  glob `valueFiles` for local and ref-source paths via doublestar, so the
  "stopped matching" claim was softened to an unconfirmed report.
- **New in v3.6.** OCI ApplicationSet generator (`Generators-OCI.md` at v3.6.4;
  the intro there still says "nine generators" while listing ten); `resource.selectors`
  exclusion (v3.6.4, `fix(controller)!`); `application.sync.impersonation.enforced`;
  hydrated-commit GPG signing (Alpha, `source-hydrator.md` line 690); bundled
  Helm 4.3.2 / Kustomize 5.8.3 (`hack/tool-versions.sh` at v3.6.4; v3.5.10 stays
  Helm 4.2.1 / Kustomize 5.8.1). `SyncWindow` → `InlineSyncWindow` (#29152) is a Go
  type rename, no manifest change.
- **Fixed behavior worth knowing.** v3.6.2 / v3.5.8 / v3.4.14: an AppProject
  `destinations` entry denying one identifier while allowing the other was
  permitted (#30884); v3.5.7 / v3.4.13 / v3.3.19: Cluster generator no longer
  exposes reserved cluster annotations.
- **Blog.** `blog.argoproj.io` still 403 to curl and WebFetch; WebSearch surfaces
  the v3.6 RC1 post (2026-09-16) and no GA post. Left unreachable by tool; not
  re-tested in a browser.
- **Script floors.** `scripts/check-serversidediff-exposure.py` floors moved to
  the GHSA-jj8j fix versions (3.5.1 / 3.4.7 / 3.3.14; 3.2 unpatched; 3.6.0
  clean); selfcheck, a planted annotation and a bad version string all behave.

## Prior freshen pass: 2026-10-27

Re-baselined to v3.5.6 / v3.4.12 / v3.3.18 with v3.6.0-rc4, raised the security
floor to v3.5.4 / v3.4.10 / v3.3.15 after the 2026-10-07 batch, recorded that
Server-Side Diff went Stable in v3.2.0, moved the gitops-engine citation into the
argo-cd repo, and repointed the hooks page to sync-waves.

## Prior freshen pass: 2026-09-15

- **v3.5 GA'd**: latest stable **v3.5.3** (2026-09-14; v3.5.0 GA 2026-08-04, then v3.5.1
  2026-08-12 and v3.5.2 2026-08-27); maintenance **v3.4.9** (2026-09-14) and
  **v3.3.14** (2026-08-12, no newer v3.3.x). **No new security advisory since
  2026-05-13** — re-checked this pass across the whole advisory list.
  **The `Pinned: v3.3.9` value on every readthedocs row below is wrong and has been
  for at least two passes.** Those URLs use `/en/stable/`, which is a *moving alias*,
  not a pin — it currently resolves to v3.5.3. A pin column cannot describe a moving
  target; read those rows as "whatever `stable` is today". The v3.5 breaking
  changes recorded below at rc2 shipped unchanged (re-read via the live
  `upgrading/3.4-3.5/` page): Helm 4.2.1, React 19 UI-extension rebuilds,
  gRPC EventList type, **impersonation now server-wide** (extra RBAC for
  `destinationServiceAccounts`), SSH known_hosts behavior, GnuPG verification
  deprecated for Source Integrity, `--repo-server-strict-tls` deprecated.
- **Security: no change** — advisory list still tops out at the two
  2026-05-13 entries.
- **Docs URLs**: readthedocs dropped `.md`-suffix redirects — every
  `*.md` doc URL in this file 404'd and is rewritten to the `…/` form.

## Prior freshen pass: 2026-07-21

Re-probed releases, security advisories, and the shipped upgrade docs via `gh`.

- **Releases moved (2026-09-15):** latest stable **v3.5.3** (2026-09-14), with maintenance lines v3.4.9 (2026-09-14) and v3.3.14 (2026-08-12). Docs `stable` now resolves to v3.5.3. No security advisory newer than 2026-05-13. Historically, v3.4.5 (2026-07-09, was v3.4.3);
  maintenance **v3.3.12** (2026-06-18, was v3.3.11); v3.2.12 and v3.1.16 also
  active. **v3.5 entered RC** — v3.5.0-rc1 (2026-06-16), v3.5.0-rc2
  (2026-07-01), not GA.
- **Security: no change.** `gh api repos/argoproj/argo-cd/security-advisories`
  returns nothing newer than the two 2026-05-13 entries already recorded
  (CVE-2026-45737 / GHSA-rg3g-4rw9-gqrp medium, CVE-2026-45738 /
  GHSA-h98r-wv3h-fr38 high). The advisory rows are current as written.
- **v3.5 breaking changes captured** from
  `docs/operator-manual/upgrading/3.4-3.5.md` read at tag **v3.5.0-rc2** — a
  release artifact rather than `main`, which is what the 2026-05-06 authoring
  pass had. Headline: **Helm upgraded to 4.2.0**, so plain-HTTP OCI registries
  now need `--insecure-oci-force-http`, OCI *dependency* repos must be
  registered explicitly (transparent under Helm v3), and setting both
  `--insecure-skip-server-verification` and `--insecure-oci-force-http` makes
  Helm v4 silently drop `--plain-http` with **no workaround**. Also React 19 for
  UI extensions, an `EventList` gRPC type change, impersonation extended to all
  server operations, and SSH `known_hosts` now read from
  `argocd-ssh-known-hosts-cm` for credential-less repos.
- **Resolved a recorded ambiguity.** The "Note on conflicting sources" entry
  said to treat impersonation-on-server-operations as 3.4 "unless GA notes say
  otherwise". Checked both shipped docs: `3.3-3.4.md` at v3.4.5 does not mention
  impersonation at all; `3.4-3.5.md` at v3.5.0-rc2 documents it with an RBAC
  table. **It is a 3.5 change.**
- **Method note:** enumerate `gh release list`, don't read `releases/latest` —
  GitHub marks latest by recency, so a patch on an older line can outrank a
  newer minor.

## Prior freshen pass: 2026-05-29

The skill was authored on 2026-05-06 against a fresh local clone of
`argoproj/argo-cd` at commit `4d02fc2f5` (2026-05-05). Freshen pass on
2026-05-29 re-probed releases and security advisories via `gh`: v3.4 has
GA'd (latest stable **v3.4.3**, 2026-05-28; v3.3 maintenance latest
**v3.3.11**), CVE-2026-42880 patched in **v3.3.9 / v3.2.11**
(GHSA-3v3m-wc6v-x4x3, advisory 2026-05-01, NOT the previously recorded
v3.3.8), and two new advisories landed 2026-05-13 (CVE-2026-45737 medium /
GHSA-rg3g-4rw9-gqrp, CVE-2026-45738 high / GHSA-h98r-wv3h-fr38). Rows
re-confirmed online this pass carry `Last verified: 2026-05-29`; rows not
re-probed (readthedocs doc pages, adjacent skills) keep their 2026-05-06
stamp.

## Local clone (primary source of truth)

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| argoproj/argo-cd | https://github.com/argoproj/argo-cd | Full Argo CD source + docs/ tree (user-guide, operator-manual, applicationset/) — primary source for every cited file path in references/. Cited paths are relative to repo root (e.g. `docs/user-guide/best_practices.md`); access via local clone or `gh api repos/argoproj/argo-cd/contents/<path>`. | 2026-12-09 | default branch is `master` (@ b8e254411, 2026-12-09); claims read at tags v3.6.4 / v3.5.10 / v3.4.16 |

## Official documentation

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| Argo CD docs (stable) | https://argo-cd.readthedocs.io/en/stable/ | User guide, operator manual, upgrading guides — same content as local clone's docs/ tree | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| Application spec | https://argo-cd.readthedocs.io/en/stable/operator-manual/application.yaml | Canonical Application CR YAML — every spec field with comments | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| ApplicationSet spec | https://argo-cd.readthedocs.io/en/stable/operator-manual/applicationset.yaml | Canonical ApplicationSet CR YAML | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| AppProject spec | https://argo-cd.readthedocs.io/en/stable/operator-manual/project.yaml | Canonical AppProject CR YAML | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| Best practices | https://argo-cd.readthedocs.io/en/stable/user-guide/best_practices/ | Argo's own 5-reason config-vs-source repo split, immutable-revision rule, replicas/HPA pattern | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| Sync options | https://argo-cd.readthedocs.io/en/stable/user-guide/sync-options/ | Every `syncPolicy.syncOptions` value | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| Sync waves | https://argo-cd.readthedocs.io/en/stable/user-guide/sync-waves/ | Wave annotation, phase ordering | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| Resource hooks | https://argo-cd.readthedocs.io/en/stable/user-guide/sync-waves/ | All 7 hook types, all 3 delete policies | 2026-12-09 | v3.5.3 — **URL repointed: the old `resource_hooks/` page still returns 200 but its whole body is now "This page has moved". The content merged into the sync-waves page**, which this table already cites separately (re-checked 2026-12-07: the old URL still returns 200 and still says "This page has moved"). A status check alone would have called this row healthy. |
| Cluster bootstrapping | https://argo-cd.readthedocs.io/en/stable/operator-manual/cluster-bootstrapping/ | App-of-apps pattern; line 7 explicitly recommends ApplicationSets first | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| ApplicationSet generators | https://argo-cd.readthedocs.io/en/stable/operator-manual/applicationset/Generators-Git/ | Git generator (and siblings: List, Cluster, Matrix, Merge, SCMProvider, PullRequest, ClusterDecisionResource, Plugin) | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| Progressive Sync | https://argo-cd.readthedocs.io/en/stable/operator-manual/applicationset/Progressive-Syncs/ | RollingSync strategy, formal Beta in v3.3 | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| Source Hydrator | https://argo-cd.readthedocs.io/en/stable/user-guide/source-hydrator/ | DRY/HYDRATED source flow — **Beta since v3.5.0** (Alpha through v3.4: feature-maturity.md at v3.4.16 and v3.3.19 lists it Alpha since v2.14.0). Promoted by PR #28229 (merged 2026-06-11), not backported. v3.5+: DRY-source verification via project `sourceIntegrity` (Alpha); v3.6: GPG signing of hydrated commits via `commitserver.signing.key.path` (Alpha, line 690) | 2026-12-09 | v3.6.4 (feature-maturity.md at tag: Beta) |
| AppProject specification | https://argo-cd.readthedocs.io/en/stable/operator-manual/project-specification/ | AppProject field-level reference | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| Sync impersonation | https://argo-cd.readthedocs.io/en/stable/operator-manual/app-sync-using-impersonation/ | `destinationServiceAccounts` — Alpha through v3.4 (feature-maturity.md at v3.4.16), Beta from v3.5.0 (#27576, #26898 first contained in v3.5.0); v3.6 adds `application.sync.impersonation.enforced` | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| Application in any namespace | https://argo-cd.readthedocs.io/en/stable/operator-manual/app-any-namespace/ | Tenant-namespace Applications | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| Feature maturity | https://argo-cd.readthedocs.io/en/stable/operator-manual/feature-maturity/ | Alpha / Beta / Stable status per feature. At v3.6.4: Beta — Progressive Sync, Proxy Extensions, Impersonation, Source Hydrator; Alpha — Skip Reconcile, sharding, Dynamic Cluster Distribution, ApplicationSet Web UI (v3.5.0). AppSets in any Namespace is Beta at v3.4.16 and absent (stable) from v3.5.0 | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| Upgrading 3.2 → 3.3 | https://argo-cd.readthedocs.io/en/stable/operator-manual/upgrading/3.2-3.3/ | Breaking changes in v3.3 | 2026-12-09 | stable (moving alias; v3.6.4 on 2026-12-07) |
| Upgrading 3.3 → 3.4 | https://argo-cd.readthedocs.io/en/stable/operator-manual/upgrading/3.3-3.4/ | Breaking changes in v3.4 (now GA). Confirmed 2026-07-21 at tag v3.4.5: **does not mention impersonation** | 2026-12-09 | v3.4.5 |
| Upgrading 3.4 → 3.5 | https://argo-cd.readthedocs.io/en/stable/operator-manual/upgrading/3.4-3.5/ | Breaking changes in v3.5 (GA). Helm 4.2.x + plain-HTTP OCI, React 19 UI extensions, `EventList` gRPC type, impersonation on all server operations, SSH known_hosts from ConfigMap. Re-read at tag v3.6.4 on 2026-12-07: same sections; its Breaking heading still says Helm `4.2.0`, its "Helm Upgraded" section says `4.2.1` (the bundled version); still says the Helm 4 rendering diff clears on first sync and that `helm.version` is ignored | 2026-12-09 | v3.6.4 |
| Upgrading 3.5 → 3.6 | https://argo-cd.readthedocs.io/en/stable/operator-manual/upgrading/3.5-3.6/ | v3.6 changes (GA). Read at tag v3.6.4 on 2026-12-07: SSA implies Server-Side Diff and Structured-Merge Diff removed; `--local-include` default adds `*.tpl` / `Chart.lock` and an explicit list replaces it; Progressive Sync refresh-and-wait; deletion health + `deletionMessage`; health events `(Caused by …)`; Promoter health; CNPG `Database` health. Also `resource.selectors` exclusion (v3.6.4), OTLP header rename / sampler / TLS, Progressive Sync annotations. Bundled Helm 4.3.2 / Kustomize 5.8.3 per `hack/tool-versions.sh` at v3.6.4. Blog RC post "Argo CD v3.6 Less Memory, Faster UI, Better Rollout Visibility" (2026-09-16) | 2026-12-09 | v3.6.4 |
| Argo CD v3.6.6 / v3.5.12 / v3.4.18 releases | https://github.com/argoproj/argo-cd/releases/tag/v3.6.6 | Read 2026-12-11 (gh release list/view): v3.6.6 2026-12-10, v3.5.12 and v3.4.18 2026-12-09; v3.6.5, v3.5.11, v3.4.17 tagged but never published (release notes NOTE). v3.6.6 notes: bundled Helm 4.3.2 → 4.3.3 (GHSA-93vf-7wpc-3qjq), external `$ref` in values.schema.json refused, `skipSchemaValidation` fallback (#31663). No new Argo CD advisories after 2026-11-24 in `gh api repos/argoproj/argo-cd/security-advisories`. | 2026-12-11 | v3.6.6 |
| Argo CD issues #29644, #29068, #29069; v3.6.6 / v3.5.12 / v3.4.18 release bodies | https://github.com/argoproj/argo-cd/issues/29644 | All three OPEN on 2026-12-11; none named in the v3.6.6, v3.5.12 or v3.4.18 notes, so the three upgrade hazards still apply on those releases. v3.6.6 notes: bundled Helm 4.3.2 → 4.3.3 (#31526). | 2026-12-11 | v3.6.6 |

## GitHub

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| argoproj/argo-cd | https://github.com/argoproj/argo-cd | Source repo (not archived; pushed 2026-12-07) | 2026-12-09 | master @ 0467aaf43 |
| Releases | https://github.com/argoproj/argo-cd/releases | Canonical changelog (the in-repo `CHANGELOG.md` is stale, last entry v2.4.8 from 2022). Read 2026-12-07 via unfiltered `gh release list --limit 60`: **v3.6.4** (2026-12-02, isLatest), v3.6.3 11-24, v3.6.2 11-18, v3.6.1 11-04, **v3.6.0** (2026-11-03); **v3.5.10** (2026-12-01), v3.5.9 11-24, v3.5.8 11-18, v3.5.7 11-02; **v3.4.16** (2026-12-01), v3.4.15 11-24, v3.4.14 11-18, v3.4.13 11-02; **v3.3.19** (2026-11-02, last 3.3). No 3.2/3.1 release since v3.2.12 (2026-05-13) / v3.1.16 (2026-05-05). A `v3.4.0` git tag exists (f082e49f6, 2026-05-05) with no Release object; v3.4.1's notes call itself the first 3.4 release. `hack/tool-versions.sh`: v3.6.4 Helm 4.3.2 / Kustomize 5.8.3; v3.5.10 Helm 4.2.1 / Kustomize 5.8.1 | 2026-12-09 | v3.6.4 |
| Security advisories | https://github.com/argoproj/argo-cd/security/advisories | CVE-2026-42880 Secret leak patched v3.3.9/v3.2.11 (GHSA-3v3m-wc6v-x4x3, 2026-05-01); CVE-2026-45737 medium SSD Secret extraction (GHSA-rg3g-4rw9-gqrp, 2026-05-13); CVE-2026-45738 high stored XSS dev→admin (GHSA-h98r-wv3h-fr38, 2026-05-13); CVE-2025-55190; CVE-2024-31990. **2026-10-07 batch (8 advisories, read 2026-10-27):** GHSA-fmxq-cgp8-87wp / CVE-2026-77459, GHSA-9v9p-x54c-58gc / CVE-2026-113708, GHSA-fw5c-w8rc-j7fx / CVE-2026-113709, GHSA-m3vr-7329-44ww / CVE-2026-113672 (all critical); GHSA-j6cw-g6p4-7hch / CVE-2026-55797 and GHSA-4439-h7jw-5cjj / CVE-2025-61560 (high); GHSA-w996-f2wq-x9c6 and GHSA-g3ff-q88g-chrj (medium, no CVE). All eight: v3 affected `<3.3.15`, `3.4.0–<3.4.10`, `3.5.0–<3.5.4`, `=3.6.0-rc1`; patched 3.3.15 / 3.4.10 / 3.5.4 / 3.6.0-rc2; v2 ranges list no patched version, and the advisory text says 2.x and 3.0–3.2 are out of support. Containment workarounds taken from each advisory's Workarounds section. **2026-11-24 batch (7, read 2026-12-07):** GHSA-w7rw-fg89-2cjf, GHSA-rxm8-qc6h-3c8h, GHSA-mfgm-4p7x-3ccr, GHSA-rvmf-gjc9-wjgq (high); GHSA-v2hj-322q-6cg4, GHSA-q4f6-wc8m-r246, GHSA-8cfq-7w4v-ggm3 (medium); none has a CVE id; v3 affected `<3.4.15`, `3.5.0–<3.5.9`, `3.6.0–<3.6.3`, patched 3.4.15 / 3.5.9 / 3.6.3, 3.3 listed affected with no patch. **2026-11-20 backfill:** GHSA-jj8j-82j2-7ph7 (fixed 3.3.14 / 3.4.7 / 3.5.1 / 3.6.0), GHSA-hr74-g9pw-j38m (fixed 3.3.19 / 3.4.13 / 3.5.7 / 3.6.0), GHSA-rq7v-q562-vwcq (fixed 3.3.16 / 3.4.11 / 3.5.5 / 3.6.0-rc3), GHSA-h67h-99w8-xf8r (fixed 3.1.0), plus 2.x-only GHSA-9mrf-wvv5-62p9, GHSA-8f76-vwjj-hxgq, GHSA-94mc-2ch7-r5r5, GHSA-v9xr-fwqf-mgq4, GHSA-86m4-q4hw-93p2 | 2026-12-09 | — |
| gitops-engine | https://github.com/argoproj/argo-cd/tree/master/gitops-engine | Sync engine library, now living in the argo-cd repo under `gitops-engine/` (tags `gitops-engine/v3.6.0-rc*`); the standalone `argoproj/gitops-engine` repo is **archived** (last push 2026-05-12, re-checked 2026-12-09; `gitops-engine/` on `master` took four performance commits 2026-12-07 to 2026-12-09, none touching `pkg/sync/sync_tasks.go`). `gitops-engine/pkg/sync/sync_tasks.go` (276 lines at v3.5.10, 272 at v3.6.4 and on `master` 2026-12-09; last changed 2026-07-22, linter only) carries the canonical kind-ordering for sync waves — the path references/sync.md cites resolves in an argo-cd clone. Old gitops-engine PR links in version-changes.md still resolve on the archived repo | 2026-12-09 | v3.6.4 |

## Blog & community

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| blog.argoproj.io | https://blog.argoproj.io/ | Official Argo project blog (a Medium publication; medium.com/argo-project redirects here) with release announcements. **403 to curl and to WebFetch** (2026-12-07) — a bot block, not a TLS problem. Loads in a logged-in browser (not re-tested this pass, no browser tool). A plain WebSearch query (no `site:`) surfaces the RC post. Latest Argo CD posts on 2026-12-07: "Argo CD v3.6 Less Memory, Faster UI, Better Rollout Visibility" (3.6 RC, 2026-09-16) and "Argo CD v3.5 Release Candidate" (2026-06-16); no 3.5 or 3.6 GA post | 2026-12-09 | — |

## Adjacent skills referenced

| Source | What it contains | Last verified |
|--------|------------------|---------------|
| `helm` skill | Helm chart authoring (Helm 4 SSA, OCI digest, helpers) — this skill assumes Helm authoring competence. Ships in this marketplace (`.claude/skills/helm`) | 2026-12-09 |
| `kubefwd` | Bulk Kubernetes service port-forwarding for Argo CD UI/API access. **Not a skill in this marketplace** (checked 2026-12-07) — SKILL.md names the CLI and says "if installed" | 2026-12-09 |
| `gh` / `gh-cli` | GitHub CLI for fetching argo-cd releases, security advisories, PRs (canonical changelog source). **No `gh-cli` skill in this marketplace** (checked 2026-12-07) — SKILL.md names the CLI and says "if installed" | 2026-12-09 |

## Search queries for future research

When freshening Argo CD specifics, these queries are productive:

```
gh release view <tag> --repo argoproj/argo-cd --json body
gh api repos/argoproj/argo-cd/security-advisories
site:blog.argoproj.io argo cd <year>
site:argo-cd.readthedocs.io <feature>
"argo cd" "<feature>" beta promotion
```
