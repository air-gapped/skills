# Improvement Backlog — keycloak-iam

Skill-improver carries open ceiling findings forward across runs. Items here either could not be fixed in a single iteration (multi-file restructure, requires author judgment) or were proposed and discarded.

## Resolved this pass (2026-12-08)

Blind 73 → 79; comparators 3/3 IMPROVED. Cap reached (6 iterations, 5 kept, 1 discarded).
- Kept: 26.7.0–26.8.1 breaking changes and `stateless` HA notes moved to `upgrade-and-backup.md` §8.
- Kept: "Done when" verification list in SKILL.md.
- Kept: forward-only upgrade rehearsal has a pass bar instead of "test exhaustively".
- Kept: dangling "§CVE table" pointers name §12; personal-rule citation dropped.
- Kept: Quickstart step 4 points at `assets/examples/keycloak-cr.yaml`.

## Discard guards

- **Rewording the intro's "references are written against 26.6" caveat** to point at
  `upgrade-and-backup.md` §8 and say "read the release notes for a 26.7/26.8 feature"
  (2026-12-08). Case 05 re-run against the old text: 0.58 vs 0.64, same line count, so
  it was reverted. Case 05 does not exercise the caveat; re-propose only with an eval
  case that asks about a 26.7/26.8-only feature, so the run can measure it.

## Resolved — 2026-09-15 (the "latest stable" was three security batches behind)

- **26.7.0 → 26.7.3 (2026-08-31), and every 26.7 patch since .0 is a security
  batch.** The old line was honestly dated ("as of 2026-07-21"), so it was not
  wrong — but a dated version claim in a *hardening* file ages differently from
  one in a feature file, because what lands in between is exactly the thing the
  file is about.
- **Four of the CVEs defeat controls this file recommends**, which is what turns
  this from housekeeping into a correction:
  - CVE-2026-9793 (26.7.1) — a JWE request object bypasses
    `requestObjectSignatureAlg`; the pinned algorithm is not enforced.
  - CVE-2026-4629 (26.7.1) — privilege escalation via role-mapper injection in
    `manage-clients`; a delegated-admin scope becomes a path upward.
  - CVE-2026-14613 (26.7.2) — **FGAP bypass** via the Role Groups endpoint,
    against §8, which this file calls the right answer for scoping a team.
  - CVE-2026-16093 (26.7.3) — a signed-JWT assertion policy is bypassed by
    unsigned assertion headers, removing the guarantee behind the client
    authenticator ranking.
  - Also 26.7.3: CVE-2026-35563, the bundled LDAP client not verifying the
    server certificate against the LDAP hostname.
- **§8's bypass list was incomplete in kind, not just in count.** The bypasses it
  already named are configuration-level and findable by auditing role holders.
  The added one needs no privileged role and no audit finds it — the model does
  not hold in code, while the console still renders the scoping as configured.
- Found by sweeping present-tense "latest stable is X" claims across the fleet
  against upstream. 26 claims, most either exactly right (KEDA v2.20.2) or
  honestly dated source rows. This was the one where the gap had teeth.

## Open

_None._ Nothing here is waiting on an absent ruling, credential, release, or
measurement nobody can run.

## Resolved — 2026-09-15

- **The 26.7.0 feature surface is now written up, and the version map was two
  patches behind a security-critical line.** The carried item said 26.7.0's
  headline features were recorded but the body was 26.6-era. Latest stable is
  **26.7.3** (2026-08-31): 26.7.1 fixed 12 CVEs, 26.7.3 fixed 20, and 26.7.2
  fixed two account-takeover issues. Anything on 26.7.0 is missing all of it.
- **Breaking changes recorded from the upgrading guide, not the release notes**,
  because the guide carries items the notes omit entirely. Three are silent
  lockout risks rather than errors at startup: the `view-system` admin role was
  **removed**; admin roles granted through **protocol mappers no longer grant
  Admin API access** (26.7.1); and redirect URIs containing OIDC response
  parameters are **rejected by default** (26.7.3). One is a flag rename that
  fails closed: `dynamic-scopes` became **`parameterized-scopes`**, so an
  existing `--features=dynamic-scopes` stops matching.
- **Multi-cluster HA v2 documented with its status intact.** Enabled by
  `--features=stateless`, it replaces external Infinispan with database-mediated
  invalidation via an outbox table. Two qualifiers that matter more than the
  feature: it is **preview**, and **v1 is not deprecated** — the HA overview
  lists both as current choices and only v2 carries the preview admonition.
  Recorded the documented cost (roughly double database CPU and write IOPS) and
  the 26.7.2 fix for an upgrade regression in that provider.
- **Checked and recorded as forward guidance:** Keycloak has announced it
  removes all SHA1 use in **version 27**, which does not exist yet — milestones
  put 27.0 at 2027-03-31 — and the upstream security policy effectively supports
  only the current minor, which is narrower than most deployments assume.


## Resolved — 2026-07-21 (freshen)

- **Keycloak 26.6.2 → 26.7.0** (2026-07-09) as latest stable, and the 26.6 line
  carried on to **26.6.4** (2026-06-26). The skill claimed 26.6.2 was current in
  13 places; every "latest stable" assertion, the version-feature table, the
  frontmatter range (24.x–26.6.x → 24.x–26.7.x) and the pinned example tags
  (`quay.io/keycloak/keycloak:`, `keycloak-k8s-resources/<tag>`, `KC_VERSION`)
  now read 26.7.0.
- **Two additional security batches recorded.** 26.6.3 (2026-06-04, 3 CVEs) and
  26.6.4 (2026-06-26, CVE-2026-9099 group-admin → realm-admin escalation, HIGH).
  The skill previously said only "26.6.2 is a security-fix batch", which read as
  though 26.6.2 were the safe floor. It is not.
- **The advisory feed cannot be used to determine fix versions — documented.**
  Every advisory probed had an **empty `first_patched_version`**, and eight
  advisories share `published_at: 2026-06-26` while only one appears in that
  day's 26.6.4 notes. Disclosure date is not fix version. `security-hardening.md`
  §CVE and `SKILL.md` §Version now both say to cross-read candidate release
  bodies rather than trusting the feed's metadata — which matters because the
  2026-05-28 pass deliberately replaced a fabricated CVE table with a
  "point at the live feed" procedure, and that procedure was under-specified.
- **No CVE table re-introduced.** The 2026-05-28 pass removed invented CVE IDs
  and chose a live-feed procedure over a static list; this pass names CVE-2026-9099
  only because it is quoted verbatim from the 26.6.4 release body, and adds no
  table.
- `keycloak-k8s-resources` tags confirmed to track server releases 1:1 through
  26.7.0.

| # | Title | Dim | Files | Why deferred |
|---|-------|-----|-------|--------------|
| 1 | Reference-file second-person sweep (carried 2026-05-28) | Dim 3 (9→10) | `references/security-hardening.md` (~15 remaining hits), `k8s-deployment.md` (17), `upgrade-and-backup.md` (14), `integration.md` (11), `observability.md` (~9), `server-config.md` (~8) | Volume (~70 remaining occurrences across 6 files) makes single-iteration completion impractical under the one-atomic-change-per-iteration rule. Each occurrence is a minor reader-addressing slip ("if you have", "your hostname", "you can", "if you must") — convertible mechanically to imperative/third-person. Not advanced on 2026-05-28: the iteration budget was spent on the higher-value Dim 9 fabricated-CVE removal and the Dim 8 version propagation, which are correctness fixes that outrank a cosmetic Dim-3 polish. Best tackled one file per iteration in a future `improve` pass. Estimated +1 to Dim 3 if completed. |

## Resolved this pass

Run date: 2026-05-28 — modes: `improve` + `freshen`.

| # | Iteration | What changed | Score impact |
|---|-----------|--------------|--------------|
| 1 | iter (Dim 9) | **Removed fabricated CVE content.** Deleted the invented `CVE-2026-4366` / `CVE-2026-4633` detailed subsections (§9), the `CVE-2026-4633` reference in §4 flows, the unverifiable `#47776` claim in §3, and the whole §12 CVE table (which mixed fabricated 2026 IDs with un-re-verified older IDs). Verified via `gh api .../security-advisories` (recon, 84KB parsed 3 ways) that none of `CVE-2026-4366/4633/3429` exist in the feed. | Dim 9 5→8 (removes actively-misleading invented security identifiers) |
| 2 | iter (Dim 9) | **Replaced §12 with a live-feed procedure** — `gh api repos/keycloak/keycloak/security-advisories` + `gh release view` commands, severity/patched-version cross-check, and section-mapping guidance, instead of asserting any specific CVE IDs. The live 26.6.2 release body (CVE-2026-7504 redirect-URI bypass, CVE-2026-7507 OIDC session fixation, CVE-2026-7571, CVE-2026-37982, CVE-2026-7307, CVE-2026-6856, CVE-2026-37978/79/80/81, CVE-2026-4628/4630, CVE-2026-5588/0636/3505/5598 BouncyCastle, CVE-2026-33870/33871) was confirmed this pass, but encoding a static table re-introduces the staleness/fabrication risk just removed — so the skill points at the feed instead. Preserves Dim 10 differentiation without restating drift-prone IDs. | Dim 9 (supports 5→8), Dim 10 preserved |
| 3 | iter (Dim 9) | **Version bump 26.6.1 → 26.6.2.** Independently confirmed this pass via `gh release list` + `gh api releases/latest` (tag 26.6.2, isLatest:true, published 2026-05-19T12:41:03Z; 26.6.1 published 2026-04-15). Updated SKILL.md L9 intro, L54 latest-stable callout, and version-table 26.6.x row (noting 26.6.2 is a security-fix batch). | Dim 9 (currency) |
| 4 | iter (Dim 8) | **Propagated 26.6.2 across install/image references:** SKILL.md (guardrail #5 image tag, #10 operator pin, Quickstart image + 3 raw-manifest URLs, tag-example L81; softened 2 operator-pitfall lines to "fixed in 26.6.1 … use latest 26.6.x"); k8s-deployment.md (official image tag, 2 Dockerfile FROMs, custom-image-tag suffix, `KC_VERSION`, operator-pin prose, "spec fields in 26.6.x"); assets keycloak-cr.yaml, realm-import-cr.yaml, Dockerfile.optimized (all FROM/tag lines). All Edits returned success. Deliberately LEFT unchanged: accurate "fixed in 26.6.1" history (observability.md, integration.md), generic "26.6.0 → 26.6.1" patch-upgrade examples and feature-version labels in upgrade-and-backup.md/server-config.md, and the historical 26.6.1 release row in sources.md — bumping accurate history would introduce errors. | Dim 8 8→9 (no install-reference drift) |
| 5 | iter (Dim 1) | **Tightened the trailing trigger clause** — replaced the broad "Triggers on IAM/SSO/realm questions … even when Keycloak isn't repeated" with a Keycloak-context-anchored version plus an explicit negative ("do NOT trigger on generic IAM/SSO/OIDC with no Keycloak context — Auth0, Okta, Entra ID, Cognito, from-scratch OAuth"). Frontmatter re-validated: name=keycloak-iam matches dir, description unchanged and <1024 chars, no XML tags. | Dim 1 9→10 |
| 6 | freshen | Re-stamped `sources.md` rows for upstream repo, releases (added 26.6.2 row, demoted 26.6.1 to historical), advisory feed, and k8s-resources to `Last verified: 2026-05-28`. | Dim 9 staleness window reset |

## Resolved 2026-05-06

Run date: 2026-05-06 — modes: `improve` + `freshen`.

| # | Iteration | What changed | Score impact |
|---|-----------|--------------|--------------|
| 1 | iter 1 | **Pattern 1.5** — split frontmatter into `description` (250 chars, was 1466) + `when_to_use` (819 chars). Resolved the Dim 9 hard-fail spec violation (description > 1024 char cap). | Dim 1 6→8, Dim 9 3→6 |
| 2 | iter 2 | Created `references/sources.md` with `Last verified: 2026-05-06` on all major URLs. Resolved Dim 9 staleness cap. | Dim 9 6→9 |
| 3 | iter 3 | **Pattern 3.1** — removed 4 second-person slips in `SKILL.md` (lines 115, 139, 167, 168). | Dim 3 7→9 |
| 4 | iter 4 | Pattern 3.1 partial — converted 2 reader-addressing rows in `security-hardening.md`. Full sweep deferred (see Open #1). | (none on the metric, but progress toward Dim 3 ceiling) |
| 5 | freshen | Probed critical refs: 26.6.1 still latest stable (`gh release list`), `/operator/rolling-updates` alive (HTTP 200), `keycloak-k8s-resources` tag 26.6.1 contains expected manifests (`kubernetes.yml`, both CRDs). Classified all probed refs as `fresh`; no mutations. | (none — sources.md `Last verified:` already 2026-05-06) |

## Final scores

- Self-final: **90/100** (stop condition: ≥90 total, all dims ≥7)
- Blind agent final (Opus): **93/100** — no dimensions with 2+ gap → scores aligned, self conservative

| # | Dim                    | Self | Blind |
|---|------------------------|------|-------|
| 1 | Trigger Precision      |  8   |   9   |
| 2 | Progressive Disclosure |  9   |  10   |
| 3 | Writing Style          |  9   |   9   |
| 4 | Actionability          |  9   |   9   |
| 5 | Completeness           |  9   |   9   |
| 6 | Simplicity             |  9   |   9   |
| 7 | Resource Quality       |  9   |   9   |
| 8 | Internal Consistency   |  9   |   9   |
| 9 | Domain Accuracy        |  9   |  10   |
|10 | Differentiation        | 10   |  10   |

Boris Alignment Check: NO caps trigger. Pro-pattern flagged: routing cheatsheet + "source of truth" pointer (goal+tool-pointer shape).

## Notes for future runs

- Re-run `freshen` quarterly or after Keycloak minor releases (current 26.6.1 → next is 26.7.x sometime in summer 2026). The Dim 9 staleness cap kicks in after 90 days from `Last verified:` (2026-05-06).
- The trigger-mode loop (`/skill-improver trigger keycloak-iam`) was attempted via the `skill-creator`'s description optimizer in a prior session and blocked by (a) no `ANTHROPIC_API_KEY` and (b) the eval mechanism not detecting triggers when the skill is already installed under its real name. Manual `claude -p` testing confirmed the skill triggers correctly on representative queries. If trigger drift is suspected after this run, run `philosophy` mode first to spot scaffolding decay before reaching for the full trigger probe.

## Decided — do not re-propose

- **No floor cut (2026-12-11).** Haiku states 1 of 20 extracted claims bare and
  does not know 19. The known facts are one-liners inside steps;
  nothing standalone to cut.
