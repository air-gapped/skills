# sources.md — canonical sources + staleness index

Freshened: 2026-12-09 — every row probed; v2.16.0 GA 2026-11-30 (community), 2.15 community ceiling v2.15.3 (v2.15.4 not community), advisories through 2026-11-25 across the rancher, fleet and webhook feeds, KDM `release-v2.16` serves 1.35–1.37, CAAPF unsupported at 2.16, Rancher chart cert-manager handling and the startupapicheck image name corrected.

Per-source provenance for every version/matrix claim in this skill. `freshen` reads and re-stamps
the **Last verified** column; at use time, treat any row older than ~90 days as suspect and
re-ground per House Rule #3 (`lifecycle.md` § Grounding). All rows below were `gh`/doc-grounded in
one pass when the skill was authored.

Community editions only — Prime-branded sources are tagged and used only to corroborate, never as
the primary for a community claim.

| Source | URL | Last verified | Tier |
|--------|-----|---------------|------|
| Rancher releases + issues (versions, EOL, breaking changes, issue numbers). Newest release v2.16.0 (2026-11-30, self-declares Community, `isLatest`, 17 assets); v2.15.3 community (2026-10-29); v2.15.4 / v2.14.8 / v2.13.12 / v2.12.16 (2026-11-25) empty body, 0 assets, absent from the chart index; v2.14.7 / v2.13.11 / v2.12.15 / v2.11.19 (2026-10-29) Prime-docs redirect. #57078 OPEN (ms v2.17.0; known issue in the 2.16.0 notes; #58028 fixed in v2.15.3 via #58029; remainder's backport #57913 ms v2.15.6); #58320 OPEN (ms v2.17.0; backports v2.15.5 / v2.16.1); #57196 OPEN (backlog); #57240 OPEN; #57050 fixed v2.15.2; #58290 OPEN (ms v2.17.0). v2.16.1 milestone open: #59181 + #59160 (release-blockers), #59207, #58745 (#59193 closed 2026-12-09, fixed for 2.16.1) (#58066 OPEN). v2.13.0 / v2.14.0 / v2.15.0 / v2.16.0 notes each restate Helm ≥ 3.18; v2.16.0 notes: `rancher/rancher-server` production image (#57653), `ui-sql-cache` removed, K8s 1.37 added / 1.34 removed | https://github.com/rancher/rancher/releases | 2026-12-09 | community |
| Rancher security advisories — per-minor floors (critical top: CVE-2026-88804 / GHSA-992f-xh8r-jg2f, 2026-09-23, `<v2.15.2 / <v2.14.6 / <v2.13.10 / <v2.12.14 / <v2.11.18`; newest batch 2026-10-29: CVE-2026-88809 + CVE-2026-88811 high, CVE-2026-104623 medium, `<2.15.3 / <2.14.7 / <2.13.11 / <2.12.15 / <2.11.19`; no range covers 2.16; none published since 2026-10-29; community-patch flip to Prime on the successor's GA checked across every 2.11–2.15 release) | https://github.com/rancher/rancher/security/advisories | 2026-12-09 | community |
| Fleet + webhook security advisories (Fleet: CVE-2026-88808 critical `0.16.2 / 0.15.7 / 0.14.11`; CVE-2026-94290 critical, 2026-10-29, `0.16.3 / 0.15.8 / 0.14.12 / 0.13.17`; CVE-2026-104615 high, 2026-10-29; CVE-2026-104616 high, 2026-11-25, Fleet ≤ 0.16.3 default install, fixed 0.16.4 / 0.17.0 / 0.15.9 / 0.14.13 = Rancher 2.15.4 / 2.16.0 / 2.14.8 / 2.13.12; CVE-2026-93537/93538/93540 high, 93539 medium, 2026-09-23; CVE-2026-144836 critical, -144837 and -144838 high, published 2026-12-17, `0.13.19 / 0.14.14 / 0.15.10 / 0.16.5 / 0.17.1`, probed 2026-12-24, in no community Rancher release. Webhook: CVE-2026-88810 medium `0.11.4 / 0.12.1`. Feeds for turtles, backup-restore-operator, dashboard, CAPRKE2, rke2: none since 2026-09-01) + Rancher-pinned versions per tag (`build.yaml`: Fleet v2.14.3 → 0.15.4, v2.15.2 → 0.16.2, v2.15.3 → 0.16.3, v2.15.4 → 0.16.4, v2.16.0 → 0.17.0; Turtles v2.14.3 → 0.26.3, v2.15.2 → 0.27.2, v2.15.3 → 0.27.4, v2.16.0 → 0.28.0) | https://github.com/rancher/fleet/security/advisories | 2026-12-09 | community |
| Rancher per-release assets — 17 on v2.14.3, v2.15.3 and v2.16.0 (same names); `rancher-data.json` (KDM bundle; 1.76 / 1.94 / 2.01 MB, 177 / 189 / 194 rke2 entries); `rancher-mirror-to-rancher-org.sh` (v2.16.0: fleet v0.17.0, backup-restore-operator v12.0.0, turtles v0.28.0, rancher-webhook v0.12.1, cluster-api-controller v1.14.4_turtles.3; v2.15.3: fleet v0.16.3, backup-restore-operator v11.0.4, turtles v0.27.4, controller v1.13.3); chart default `image.repository` `rancher/rancher-server` at v2.16.0, `rancher/rancher` at v2.15.3; chart `kubeVersion` `< 1.38.0-0` (2.16) / `< 1.37.0-0` (2.15) | https://github.com/rancher/rancher/releases/tag/v2.16.0 | 2026-12-09 | community |
| Rancher chart cert-manager handling (`chart/templates/_helpers.tpl` `rancher.certmanager.notes`: required 1.15.0, warning only; `issuer-rancher.yaml` fixed `cert-manager.io/v1` from 2.14, per-version apiVersion fallbacks at v2.13.3) + cert-manager chart (`startupapicheck.image.name` `cert-manager-startupapicheck` at v1.21.3; quay `cert-manager-ctl` last tag v1.14.7) | https://github.com/rancher/rancher/tree/v2.16.0/chart | 2026-12-09 | community |
| Kontainer Driver Metadata — live downstream channel windows (`release-v2.14`: 1.33–1.35, RKE2 max v1.33.13 / v1.34.13 / v1.35.10; `release-v2.15`: 1.34–1.36, max v1.34.13 / v1.35.10 / v1.36.6; `release-v2.16`: 1.35–1.37, max v1.35.10 / v1.36.6 / v1.37.2, 1.34 capped at `v2.15.99`; `release-v2.11`–`2.13` windows unchanged; `minChannelServerVersion` carries `-alpha1`) | https://releases.rancher.com/kontainer-driver-metadata/release-v2.16/data.json | 2026-12-09 | community |
| KDM repo (branches `release-v2.11` through `release-v2.16`, `data/data.json`) | https://github.com/rancher/kontainer-driver-metadata | 2026-12-09 | community |
| rancher/charts — Fleet / Turtles / rancher-backup chart versions per `release-v2.X` (`index.yaml` read: v2.11 backup 106.0.13+up7.0.12; v2.12 107.1.11+up8.1.11; v2.13 108.0.10+up9.0.10; v2.14 fleet 0.15.9, turtles 0.26.8, backup 109.0.11+up10.0.12; v2.15 fleet 0.16.4, turtles 0.27.4, backup 110.0.4+up11.0.5, `rancher-version >= 2.15.0-0 < 2.16.0-0`; v2.16 fleet 111.0.1+up0.17.0, turtles 111.0.0+up0.28.0, backup 111.0.0+up12.0.0, `kube-version >= 1.35.0-0 < 1.38.0-0`, `rancher-version >= 2.16.0-0 < 2.17.0-0`; `rancher-provisioning-capi` absent v2.14–v2.16) | https://github.com/rancher/charts | 2026-12-09 | community |
| Rancher Turtles releases (v0.28.0 2026-11-20 `isLatest`; v0.27.4 / v0.26.8 / v0.25.10, 2026-10-27; `-rc` / `-rc.0` tags v0.28.0-rc.1, v0.28.0-rc.6, v0.26.7-rc.0, v0.25.9-rc.0 still `isPrerelease=false`) + CAPRKE2 pinned in `charts/rancher-turtles-providers/values.yaml` (v0.25.4 → v0.21.1, v0.26.3 → v0.24.4, v0.26.8 → v0.24.6, v0.27.4 → v0.25.3, v0.28.0 → v0.27.2); v0.28.0 notes: CAAPF unsupported, CAPI 1.14 EKS/GKE "updating" caveat | https://github.com/rancher/turtles/releases | 2026-12-09 | community |
| Fleet releases (v0.17.0 `isLatest` / v0.16.4 / v0.15.9 / v0.14.13 / v0.13.18, 2026-11-20; v0.17.1-alpha.x and v0.18.0-alpha.x prerelease; Helm v4 at 0.15 per the v2.14.0 notes; v0.17.0 breaking changes: Policy / registration / valuesFiles / `getHostByName`) | https://github.com/rancher/fleet/releases | 2026-12-09 | community |
| backup-restore-operator releases + restore-quirk issues (#844 open, workaround restated in the 2.16.0 notes; #916 closed 2026-03-23 with a workaround, ms v2.14.0; v12.0.0 `Latest` / v11.0.5 / v10.0.12 / v9.0.10 / v8.1.11, all 2026-11-23, now in the rancher/charts indexes) | https://github.com/rancher/backup-restore-operator | 2026-12-09 | community |
| CAPRKE2 `v1alpha1` removal (PR #798, merged 2026-01-16, fixes #797; shipped v0.22.0, 2026-01-28 — `bootstrap/api` serves v1beta1 and v1beta2 only; latest release v0.27.4, 2026-12-04) | https://github.com/rancher/cluster-api-provider-rke2 | 2026-12-09 | community |
| Community Helm chart index — **decisive test for the per-minor community ceiling** (`latest` and `stable` both: 2.11.3 / 2.12.3 / 2.13.3 / 2.14.3 / 2.15.3 / 2.16.0; no 2.15.4) | https://releases.rancher.com/server-charts/latest/index.yaml | 2026-12-09 | community |
| Rancher Manager docs — upgrades, rollbacks, publish-images, helm-chart-options, tls-settings, upgrade-kubernetes-without-upgrading-rancher, helm-version-requirements, air-gapped install-rancher-ha (all 200 under `/v2.15/` and `/v2.16/`; `agent-tls-mode` default text unchanged; the air-gap doc still names the `cert-manager-ctl` image) | https://ranchermanager.docs.rancher.com | 2026-12-09 | community |
| RKE2 docs — air-gap, etcd backup/restore (scheduled snapshots 00:00 and 12:00, 5 kept; `--cluster-reset-restore-path`), automated SUC upgrades (page moved to `/upgrades/automated`; imported and Rancher-provisioned clusters are not to follow it) | https://docs.rke2.io | 2026-12-09 | community |
| Rancher EOL dates (cross-check; `support` = stabilized GA + 6 months, `eol` = `support` + ~12 months; 2.15 EOL 2028-02-27, 2.14 2027-10-10, 2.13 2027-06-17, 2.12 2027-02-28, 2.11 2026-10-24 passed; **no 2.16 entry**; `latest` column = Prime tags) | https://endoflife.date/rancher | 2026-12-09 | community |
| SUSE lifecycle / support matrix (2.15.x GA 2026-08-27, EOL 2028-02-27, matching endoflife.date; no 2.16 row; EOM→EOL = critical-security fixes on request only) | https://www.suse.com/lifecycle | 2026-12-09 | Prime (corroboration only) |
| Companion: mgmt-cluster k8s window and cert-manager k8s windows (single source of truth — cited, not restated); agrees on the v2.15.3 ceiling, v2.16.0 and the 1.35–1.37 window | k8s-components-checker/references/compat/rancher.md | 2026-12-09 | community/local |

Not restated here: the Harvester ↔ Rancher pairing (owned by `harvester-upgrade`; the Harvester docs integration page names no Rancher 2.16 pairing).

## Freshen history — observed state

**Where the narrative lives:** the per-pass findings write-up (what was probed, what changed, what
was deliberately not changed, and the lessons) is in `improvement-backlog.md`. This file stays a
provenance index: the table above is the authoritative per-source staleness record, and the digest
below is the minimum an operator needs before citing anything.

### 2026-12-09 (latest)

- Full re-probe, no skill-text drift except #59193 (closed, fixed for 2.16.1). Still no 2.16.1; v2.15.4 / v2.14.8 empty body, 0 assets, absent from chart index (`latest` and `stable`: 2.15.3, 2.16.0). KDM windows, chart pairings, advisories (none after 2026-11-25) unchanged. New Fleet / Turtles tags since 11-20 are rc/beta only.

### 2026-12-07

- **v2.16.0 GA 2026-11-30, community** — ladder, KDM matrix, ceiling and advisory tables extended to
  2.16; 2.15 community ceiling moved v2.15.2 → v2.15.3 (v2.15.4 empty body, absent from the chart index).
- **Advisories moved the floors:** Rancher feed `<2.15.3 / <2.14.7 / …`; Fleet feed gained CVE-2026-94290
  (critical) and CVE-2026-104616 (fixed only by 2.16.0 on community); a third feed (`rancher/webhook`) exists.
- **Corrected claims:** cert-manager handling at 2.14+ is a chart warning below 1.15.0, not an
  admission failure at a fixed window; the startupapicheck air-gap image is `cert-manager-startupapicheck`;
  the #844 workaround follows the 2.16.0 notes.
- **New hazards recorded:** #58320 (v2prov rolling restart at 2.14→2.15), #59181 / #59160 (2.16.0
  regressions), CAAPF unsupported at 2.16, Fleet 0.17 Policy changes, `rancher-server` image.
- **Not re-probed beyond state:** per-minor breaking-change lists for 2.11–2.14 (issue states only).

### 2026-07-25

Grounded per the § Grounding protocol (enumerate-and-derive, no candidate named in any query).

- **2026-09-15: v2.15 HAS SHIPPED — this file said "still RC, do NOT plan onto it" while `SKILL.md` already carried the correct v2.15.1 ceiling.** An internal contradiction inside one skill, and the sources file was the wrong half. v2.15.0 (2026-07-30) and **v2.15.1 (2026-08-28)** both self-declare "This is a Community version release", and v2.15.1 is `isLatest`. Nuance that matters for the ceiling: the community chart index at `releases.rancher.com/server-charts/latest` carries **2.15.1 but not 2.15.0** — 2.15.0 appears there only as rc1–rc5. So the reachable community ceiling is **2.15.1**, and the chart index, not the GitHub release list, is what settles it.
- Three further monthly patch cycles landed (07-30, 08-26, 08-28) across every active minor; `releases/latest` is **v2.15.1**, not v2.14.3. Historically, stable patch state was 2.11.15 / 2.12.11 / 2.13.7 / **2.14.3**, all 2026-06-29.
- **EOL moved:** endoflife.date now reports 2.10 as **actually EOL** (passed 2026-06-19), and 2.11's EOL falls **2026-10-24 — next month**. Re-check any EOL claim dated to the 2026-07-25 pass.
- `release-v2.16` branches now exist in rancher/charts while KDM has none yet — charts runs ahead of KDM, so a branch in one is not evidence of a release in the other.
- **KDM 2.15 window: 1.34 / 1.35 / 1.36**, k8s **1.33 drops out** — `kdm-downstream-matrix.md`.
- **The community-vs-Prime `head -1` classifier was broken** (matched 0 of 4 probed releases) and has
  been replaced — `lifecycle.md` § Community vs Prime.
- **BRO #916 closed with a workaround, not a fix** — `prereqs-and-ordering.md` § Backup & rollback.
- **Not re-probed** (still stamped 2026-07-21): docs.rke2.io, SUSE lifecycle, companion
  `compat/rancher.md`, per-minor breaking-change lists.

**Correction applied later the same day — community ceilings, not top tags.** An agent using the
skill hit the trap the edition rule exists to prevent: `sort -V | tail -1` returns a **Prime-only**
patch for every non-current minor, so the ladder targets recorded above as "latest patch per minor"
(2.11.15 / 2.12.11 / 2.13.7) were not installable by this skill's own audience. Real community
ceilings, confirmed by **two independent sources** — the release-notes edition markers (Prime uses
*two* forms: a self-declaration line and a docs-redirect stub) and the community Helm chart index at
`releases.rancher.com/server-charts/{latest,stable}/index.yaml`, which is decisive because it is what
`helm upgrade` pulls:

| Minor | Newest tag | Community ceiling | Released |
|---|---|---|---|
| 2.11 | v2.11.15 | **v2.11.3** | 2025-06-25 |
| 2.12 | v2.12.11 | **v2.12.3** | 2025-10-22 |
| 2.13 | v2.13.7 | **v2.13.3** | 2026-02-25 |
| 2.14 | v2.14.3 | **v2.14.3** | 2026-06-29 |

Corroborated by the skill's own field reports (validated hops 2.12.3→2.13.3 and 2.13.3→2.14.2).
`k8s-components-checker` § Edition discrimination owns the protocol and is now cited from
`lifecycle.md` § Grounding. **2.15 re-checked 2026-09-15: no longer RC — v2.15.1 is the current community release and `releases/latest`.**

### 2026-07-21

Superseded by the above on two points and retained only as a caution, both written up in
`lifecycle.md` § Grounding: v2.15 was recorded as *alpha* (it reached RC the same day), and
Fleet/Turtles/BRO were recorded as having *no recent stable tag* (Fleet and Turtles both cut stable
tags 2026-07-21–22). **The `isPrerelease`-lies-on-`rancher/turtles` trap from that pass is still
live and re-confirmed 2026-07-25.** Full prior text: `git log -p references/sources.md`.
