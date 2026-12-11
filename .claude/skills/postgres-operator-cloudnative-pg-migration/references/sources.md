# Sources — postgres-operator-cloudnative-pg-migration

Freshened: 2026-12-09 — every row probed, no exceptions. Docs on CNPG main (2026-12-09) carry release notes for 1.31.0 and 1.30.3, both dated 2026-12-10, no tag yet: 1.30.3 adds PG 19 and fixes GHSA-725c-v6f3-3fwv (monolith import logged role password verifiers; advisory not yet public); re-check the tags next pass. CNPG 1.30.2 (PG 15–18; PG14 dropped) with 1.31.0-rc2 preview (PG 19), plugin v0.16.0 (CNPG ≥1.30 floor, chart 0.9.0), CNCF incubation passed, #10547 fixed in 1.31 RC2, Percona v3.1.1; Zalando v2.0.3 still latest.

Per-URL index backing this skill's factual claims. Freshen Mode probes every
row and rewrites the stamp above; rows it could not reach carry an inline
exception note instead.

Pass history: 2026-12-08 (full; CNPG 1.30.2, plugin v0.16.0), 2026-10-27 (full pass: isolation-check misread corrected, 1.30.1, plugin v0.15.1, removal moved to 1.32.0), 2026-09-22 and 2026-09-15 restamped after full probes. The
2026-08-25 pass, described here, was a full pass. URL liveness swept in
bulk; issue and PR states batched per repo through the GitHub API;
release lists for CNPG, Zalando and plugin-barman-cloud enumerated
**unfiltered**; local-clone rows checked
against `cloudnative-pg/cloudnative-pg` at the pinned
commit and against `origin/main`. Four drifts found and applied: Zalando
release state (and a Spilo major that was wrong when written), Crunchy #3601
open not closed, the Instana deep link retired, and a PG19 beta in the
operand-image repo. Prior passes: 2026-07-29 (Zalando v2 trigger),
2026-07-24 (initial creation; 9 agents over 2 rounds, both operator repos
read from full local clones at HEAD 2026-07-23).

Per-row `Last verified` dates below are legacy — the header stamp is
authoritative.

## Primary sources (repos, official docs, release artifacts)

| Ref | URL | Grounds | Last verified | Pinned |
|---|---|---|---|---|
| CNPG repo/docs | https://github.com/cloudnative-pg/cloudnative-pg | all CNPG field/version claims (API ref, bootstrap, database_import, logical_replication, failover, instance_manager, replication, backup, postgres_upgrades, supported_releases, operator_conf, cnpg_i) | 2026-12-08 | field claims authored @ 0552b9caa (v1.30.0+51); release state re-read from releases v1.30.2 (2026-11-17), v1.31.0-rc1 (2026-11-25), v1.31.0-rc2 (2026-12-04) |
| CNPG lease source | internal/cmd/manager/instance/run/lease/runnable.go | isolated-primary lease behavior (retry vs self-stop) | 2026-07-24 | same clone |
| CNPG isolation-check source | pkg/management/postgres/webserver/probes/pinger.go + liveness.go; docs/src/instance_manager.md §Primary Isolation | `ensureInstancesAreReachable` returns on the first unreachable instance (unchanged v1.27.0 → v1.30.1), `ping` checks reachability of `/failsafe` only; docs: restart is a smart shutdown bounded by `smartShutdownTimeout` (180 s). Patroni side: `dcs_failsafe_mode.rst` — replicas receiving `POST /failsafe` do not start the leader race. Open report of the docs/code mismatch: cloudnative-pg#11641 | 2026-12-08 | tags v1.27.0, v1.30.1; 1.31 rc1 release notes: isolation check moved onto the primary Lease (#11357, #11805) |
| Zalando repo/docs | https://github.com/zalando/postgres-operator | manifest reference, CRD Go types, admin docs, service/secret naming, scram default; release state (**v2.0.3 latest, 2026-10-02**; v2.0.0 and v2.0.1 both defective — see the sibling skill `postgres-operator-best-practices`); default image `spilo-18:4.1-p2` per `pkg/util/config/config.go` on master (2026-12-08) and at v2.0.3 — the v2.0.3 release body's "spilo-17:4.1-p2" is a typo; master active through 2026-12-04, no v2.0.4 | 2026-12-08 | master 2026-12-08, v2.0.3 tagged |
| Spilo repo | https://github.com/zalando/spilo | USE_OLD_LOCALES / Ubuntu 18.04 locale archive (Dockerfile, launch.sh), WAL-G-only (ENVIRONMENT.rst), wal_level default (configure_spilo.py) | 2026-07-24 | — |
| CNPG supported releases | https://cloudnative-pg.io/docs/devel/supported_releases | 3-month cadence, ~6-month minor life, K8s/PG windows; 1.29 EOL 2026-09-29, 1.28 EOL 2026-06-30; upcoming 1.31.0 ~Dec 2026, 1.32.0 ~Mar 2027 | 2026-12-08 | 1.30.x: K8s 1.34–1.36, PG 15–18 (PG14 removed from the 1.30 row; 1.31 listed "preview (RC)": K8s 1.35–1.37, PG 15–19) |
| CNPG installation_upgrade | https://cloudnative-pg.io/docs/devel/installation_upgrade | operator upgrade → fleet rolling restart; in-place update flag | 2026-07-24 | — |
| plugin-barman-cloud | https://github.com/cloudnative-pg/plugin-barman-cloud | v0.16.0 images (sidecar still base64 in the release-asset manifest Secret `SIDECAR_IMAGE`, decoded 2026-12-08 to `…-sidecar:v0.16.0`; images.md: air-gap mirror via the plugin Deployment's `SIDECAR_IMAGE` env; `sidecarImage` parameter debug-only), ObjectStore CRD shape, migration.md, cert-manager avoidance, CNPG "1.30 or later" floor (intro.md / installation.mdx at v0.16.0; v0.15.1 said ≥1.26); go.mod targets CNPG v1.30.1; sidecar pins barman 3.20.1 (`containers/sidecar-requirements.txt`); v0.16.0 adds zstd base backups, `s3AddressingStyle`, SSE-C, multi-replica plugin, WATCH_NAMESPACE; no breaking entries in CHANGELOG since v0.13.0 | 2026-12-08 | v0.16.0 (2026-11-09) |
| plugin Helm chart | https://github.com/cloudnative-pg/charts/tree/main/charts/plugin-barman-cloud | chart **0.9.0** / appVersion **v0.16.0**, kubeVersion ≥1.29 (Chart.yaml on main); certificate.create* toggles + `issuerName` | 2026-12-08 | chart 0.9.0 |
| CNPG postgres-containers | https://github.com/cloudnative-pg/postgres-containers | operand image repo builds majors **14–18** (`docker-bake.hcl` at 2026-12-08 lists 15.20, 16.16, 17.12, 18.7, 19.0; 14 and 13 left the build list), PG19.0 GA 2026-11-19 per postgresql.org/support/versioning (PG14 EOL 2026-11-12, PG15 2027-11-11); CNPG 1.30 *supports* PG 15–18, 1.31 adds 19, so a built image is not always a supported one; minimal/standard flavors, Debian bases, system deprecated | 2026-12-08 | — |
| Instana runbook | https://www.ibm.com/docs/en/instana-observability/custom/1.0.327?topic=p-migrating-data-from-zalando-cnpg | path C sequence: same major, streaming_replica role (REPLICATION + LOGIN), pg_basebackup bootstrap in replica mode, Spilo conf-path fix (hba/ident paths, empty custom.conf + override.conf), `replica.enabled: false` to promote, REFRESH COLLATION VERSION | 2026-10-27 | Linux on Power (ppc64le) variant of the page, version-pinned path (1.0.327) — re-find it through IBM docs search when it moves; bare curl now returns the server-rendered text. The old `saas?topic=` path redirects to the docs root |
| Bartolini Recipe #5 | https://www.gabrielebartolini.it/articles/2024/03/cloudnativepg-recipe-5-how-to-migrate-your-postgresql-database-in-kubernetes-with-~0-downtime-from-anywhere/ | canonical path A recipe (schemaOnly import + pub/sub + sync-sequences) | 2026-07-24 | — |
| Patroni failsafe docs | https://github.com/patroni/patroni/blob/master/docs/dcs_failsafe_mode.rst | Patroni demote-on-lock-failure; failsafe ALL-members rule | 2026-07-24 | — |
| PG logical replication — replica identity | https://www.postgresql.org/docs/current/logical-replication-publication.html §29.1.1 | tables without a usable replica identity in a publication: UPDATE/DELETE "will result in an error on the publisher"; FULL as fallback (migration-paths.md path A) | 2026-12-08 | — |
| glibc collation break | https://wiki.postgresql.org/wiki/Locale_data_changes | glibc 2.28 ISO-14651 corruption background | 2026-12-09 | last page revision 2026-03-31 (MediaWiki API); the newer Last-Modified header was a rebuild |

## Issues / discussions (state-sensitive — re-check on freshen)

| Ref | URL | Grounds | Last verified | State |
|---|---|---|---|---|
| Zalando #2921 | https://github.com/zalando/postgres-operator/issues/2921 | maintainer "idle state" statement, internal scale, "will keep maintaining" | 2026-08-25 | closed 2026-01-08 — statement is historical fact; "will keep maintaining" borne out by the v2 line |
| Zalando #3170 | https://github.com/zalando/postgres-operator/issues/3170 | scram source-side verifier re-salted every sync cycle; breaks pgbouncer `auth_query` verifier caching but not the password — pitfalls.md §7b | 2026-08-25 | closed — fixed by #3171 in v2.0.2; reproduces on v1.15.1 and master |
| Spilo #1131 | https://github.com/zalando/spilo/issues/1131 | Spilo aliveness, internal fork, migration testimonials both directions | 2026-12-08 | open |
| CNPG #5736 (+#5568) | https://github.com/cloudnative-pg/cloudnative-pg/issues/5736 | "should not use physical replication from Zalando"; SSL required | 2026-07-24 | closed |
| CNPG #7407 / disc #7462 | https://github.com/cloudnative-pg/cloudnative-pg/discussions/7462 | split-brain history; closed 2025-12-31 citing 1.27 isolation + 1.28 quorum | 2026-07-24 | closed |
| CNPG #10807 / PR #10627 | https://github.com/cloudnative-pg/cloudnative-pg/issues/10807 | primary lease design intent (gate not fence) | 2026-07-24 | merged 1.30 |
| CNPG #8902 | https://github.com/cloudnative-pg/cloudnative-pg/issues/8902 | backup-metrics rename regression after plugin migration | 2026-07-29 | closed 2025-10-27 — NOT fixed: maintainer confirms rename is intentional, punted to plugin#473 (docs, also closed). The metrics warning in backup-chain.md stays valid |
| plugin #652 | https://github.com/cloudnative-pg/plugin-barman-cloud/issues/652 | first backup unrestorable on idle DBs | 2026-12-08 | open (updated 2026-12-05) |
| CNPG #3788 / PR #11337 | https://github.com/cloudnative-pg/cloudnative-pg/pull/11337 | no password generation for extra roles through 1.30; `DatabaseRole` `password` stanza (generate, optional rotation) on main for 1.31; field lives in `DatabaseRoleSpec` only, so `managed.roles` stays without it | 2026-10-27 | #3788 closed 2026-10-23 by PR #11337 (merged to main, "do not backport"; in v1.31.0-rc1 notes; not in v1.30.2) |
| CNPG disc #3723 | https://github.com/cloudnative-pg/cloudnative-pg/discussions/3723 | import fails on Spilo extension deps | 2026-07-24 | — |
| HA bugs #10430 #10287 #11202 #10547 #11110 | github.com/cloudnative-pg/cloudnative-pg/issues/… | unfixed HA-adjacent bugs listed in pitfalls | 2026-12-08 | #11202 #11641 open; #10547 closed completed 2026-12-01 by PR #12039 (in 1.31.0-rc2, not in 1.30.2); #11110 (2026-12-01), #10430 (2026-10-20) and #10287 (2026-09-29) closed NOT_PLANNED by the github-actions stale bot, last comment the stale notice, no linked fix — still live |
| PR #11357 | https://github.com/cloudnative-pg/cloudnative-pg/pull/11357 | 1.31 lease-age fence: shutdown 10–13 s after last renewal (defaults) when a peer is unreachable or `/failsafe` reports another target primary; liveness probe no longer fences | 2026-12-08 | merged to main 2026-10-17 (eff1a2152); in v1.31.0-rc1 notes; not in v1.30.2 |
| PR #11148 | https://github.com/cloudnative-pg/cloudnative-pg/pull/11148 | multi-instance-no-sync warning is 1.31 material ("do not backport") | 2026-12-08 | merged; listed in v1.31.0-rc1 notes, not GA |
| CNCF incubation | https://github.com/cncf/toc/issues/1961 | CNPG incubation application (2025-11-12) | 2026-12-08 | closed 2026-11-02 — TOC vote passed; cncf.io project page shows Incubating |
| Crunchy #3601 | https://github.com/CrunchyData/postgres-operator/issues/3601 | Developer Program image revocation incident (alternatives assessment) | 2026-12-08 | **open** — filed 2023-03-08, never closed; prior passes recorded "closed", which was wrong |

## Secondary (practitioner / vendor — bias noted)

| Ref | URL | Grounds | Last verified |
|---|---|---|---|
| Wilsher migration writeup | https://shawnwilsher.com/2026/01/migrating-from-zalados-postgres-operator-to-cloudnativepg/ | clone-cluster import pattern, extension + search_path traps, 1.15.0 trigger | 2026-07-24 |
| Bartolini 2025 year-in-review | https://www.gabrielebartolini.it/articles/2025/12/cloudnativepg-in-2025-cncf-sandbox-postgresql-18-and-a-new-era-for-extensions/ | CNPG metrics, extension_control_path (insider, factual) | 2026-07-24 |
| EDB survey blog | https://www.enterprisedb.com/blog/cloudnativepg-the-most-popular-postgres-operator-in-2023 | 2023 share numbers (vendor-published; no neutral 2025/26 survey exists) | 2026-12-09 (body unchanged: 27.6% / Stackgres 13.2% / Zalando 7.9%; the newer Last-Modified header was a rebuild) |
| Percona PG Operator releases | https://github.com/percona/percona-postgresql-operator/releases | decision.md alternatives row: v3.0.0 2026-05-22, v3.1.0 2026-09-09, v3.1.1 2026-12-01 (isLatest at 2026-12-08) | 2026-12-08 |
| GitHub star counts | `gh api repos/<o>/<r> --jq .stargazers_count` | decision.md CNPG-vs-Zalando stars (9,721 / 5,275 on 2026-12-08; 9,029 / 5,208 at authoring) | 2026-12-08 |
| Crunchy glibc blog | https://www.crunchydata.com/blog/glibc-collations-and-data-corruption | collation-corruption mechanics | 2026-07-24 |
| CNPG v1.31.0 / v1.30.3 releases | https://github.com/cloudnative-pg/cloudnative-pg/releases/tag/v1.31.0 | Both published 2026-12-10 (v1.31.0 Latest). 1.31.0: one-time rolling update of every cluster on upgrade; `CONNECT` revoked from `PUBLIC` on operator-created databases (#11976) with `initdb.allowPublicConnectToPostgres`; `automountServiceAccountToken: false` (#11115); `smartShutdownTimeout` default 0; lease fence #11357; #11148. 1.30.3: PG 19 supported, `19.0-system-trixie` default image (#11936, #12166); #12023 and #12039 backported; GHSA-725c-v6f3-3fwv fixed | 2026-12-11 | 1.30.3, 1.31.0 |
| CNPG supported releases | https://github.com/cloudnative-pg/cloudnative-pg/blob/main/docs/src/supported_releases.md | 1.31.x: K8s 1.35–1.37, PG 15–19, EOL ~Jun 2027; 1.30.x: K8s 1.34–1.36, PG 15–19, EOL 10 Mar 2027 | 2026-12-11 | |

## Volatile facts to re-verify on every freshen

- In-tree barmanObjectStore removal version: **1.32.0**, 1.31 the last minor shipping it (slipped 5×) — announced in docs by PR #11702 (merged 2026-10-21, backported to release-1.30); the 1.30.1 admission warning says 1.31.0, 1.30.2 says 1.32.0 (source at both tags). Upcoming-releases table: 1.31.0 ~Dec 2026, 1.32.0 ~Mar 2027, both marked uncertain.
- Latest plugin-barman-cloud release and its CNPG module target: **v0.16.0** (2026-11-09, CNPG v1.30.1 modules, barman 3.20.1, CNPG ≥1.30 floor); chart **0.9.0** / appVersion **v0.16.0**.
- Zalando release state (**v2.0.3 latest, 2026-10-02**; v2.0.2 2026-08-20; Spilo-18 4.1-p2 still the default; PG 14–18). Open issues opened since v2.0.3 (sweep 2026-12-08) are feature requests and pooler/logical-backup/PVC bugs; none reports a v2.0.3 upgrade-path regression.
- CNPG latest minors + K8s window; PG major support floor: **1.30.2** (2026-11-17; 1.30.1 and 1.29.3 were 2026-09-23, 12 weeks after the 2026-06-29 train against a prior 5–8); 1.28.4 was the last 1.28 and 1.29.3 the last 1.29; **1.31.0-rc1 (2026-11-25) and rc2 (2026-12-04)** are pre-releases, GA not tagged at 2026-12-08.
- **Enumerate release lists unfiltered.** A `test()` pattern built from expected versions hid an entire release line during the 2026-08-25 probe; list everything, then narrow by reading.
- CNCF incubation: vote passed 2026-11-02 (cncf/toc#1961 closed); cncf.io lists CloudNativePG as Incubating. Next change is graduation, not in view.
- Open-bug states listed above (esp. #8902, #652, and the HA set including stale-closed #10430/#10287). #3788 is closed: check whether the running minor carries PR #11337 (1.31+).
