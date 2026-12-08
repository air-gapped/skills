# Sources — postgres-operator-cloudnative-pg-migration

Freshened: 2026-10-27 — every row probed, no exceptions. The primary isolation check had been misread from the docs since authoring (it fences on any one unreachable peer); CNPG 1.30.1, plugin v0.15.1, Zalando v2.0.3 and the in-tree Barman removal moving to 1.32.0 are recorded.

Per-URL index backing this skill's factual claims. Freshen Mode probes every
row and rewrites the stamp above; rows it could not reach carry an inline
exception note instead.

Pass history: 2026-09-22 and 2026-09-15 restamped after full probes. The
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
| CNPG repo/docs | https://github.com/cloudnative-pg/cloudnative-pg | all CNPG field/version claims (API ref, bootstrap, database_import, logical_replication, failover, instance_manager, replication, backup, postgres_upgrades, supported_releases, operator_conf, cnpg_i) | 2026-10-27 | field claims authored @ 0552b9caa (v1.30.0+51); release state re-read @ 7adba6a4a (main, 2026-10-26) and tag v1.30.1 |
| CNPG lease source | internal/cmd/manager/instance/run/lease/runnable.go | isolated-primary lease behavior (retry vs self-stop) | 2026-07-24 | same clone |
| CNPG isolation-check source | pkg/management/postgres/webserver/probes/pinger.go + liveness.go; docs/src/instance_manager.md §Primary Isolation | `ensureInstancesAreReachable` returns on the first unreachable instance (unchanged v1.27.0 → v1.30.1), `ping` checks reachability of `/failsafe` only; docs: restart is a smart shutdown bounded by `smartShutdownTimeout` (180 s). Patroni side: `dcs_failsafe_mode.rst` — replicas receiving `POST /failsafe` do not start the leader race. Open report of the docs/code mismatch: cloudnative-pg#11641 | 2026-10-27 | tags v1.27.0, v1.30.1 |
| Zalando repo/docs | https://github.com/zalando/postgres-operator | manifest reference, CRD Go types, admin docs, service/secret naming, scram default; release state (**v2.0.3 latest, 2026-10-02**; v2.0.0 and v2.0.1 both defective — see the sibling skill `postgres-operator-best-practices`); default image `spilo-18:4.1-p2` per `pkg/util/config/config.go`, `manifests/configmap.yaml` and chart values at v2.0.3 — the v2.0.3 release body's "spilo-17:4.1-p2" is a typo | 2026-10-27 | clone @ b217b458 (master 2026-10-22, v2.0.3 tagged) |
| Spilo repo | https://github.com/zalando/spilo | USE_OLD_LOCALES / Ubuntu 18.04 locale archive (Dockerfile, launch.sh), WAL-G-only (ENVIRONMENT.rst), wal_level default (configure_spilo.py) | 2026-07-24 | — |
| CNPG supported releases | https://cloudnative-pg.io/docs/devel/supported_releases | 3-month cadence, ~6-month minor life, K8s/PG windows; 1.29 EOL 2026-09-29, 1.28 EOL 2026-06-30; upcoming 1.31.0 ~Dec 2026, 1.32.0 ~Mar 2027 | 2026-10-27 | 1.30.x: K8s 1.34–1.36, PG 14–18 |
| CNPG installation_upgrade | https://cloudnative-pg.io/docs/devel/installation_upgrade | operator upgrade → fleet rolling restart; in-place update flag | 2026-07-24 | — |
| plugin-barman-cloud | https://github.com/cloudnative-pg/plugin-barman-cloud | v0.15.1 images (sidecar still base64 in the release-asset manifest Secret `SIDECAR_IMAGE`, decoded 2026-10-27), ObjectStore CRD shape, migration.md, cert-manager avoidance, CNPG ≥1.26 floor + "strongly recommend ≥1.27" (installation.mdx / intro.md at v0.15.1); go.mod targets CNPG v1.30.1; sidecar pins barman 3.20.1 (`containers/sidecar-requirements.txt`); no breaking entries in CHANGELOG since v0.13.0 | 2026-10-27 | v0.15.1 (2026-09-30) |
| plugin Helm chart | https://github.com/cloudnative-pg/charts/tree/main/charts/plugin-barman-cloud | chart **0.8.1** / appVersion **v0.15.1** (2026-09-30), kubeVersion ≥1.29; certificate.create* toggles + `issuerName` | 2026-10-27 | chart 0.8.1 |
| CNPG postgres-containers | https://github.com/cloudnative-pg/postgres-containers | operand image repo builds majors **14–18** (13 left the `docker-bake.hcl` build list on 2025-11-17; the README table still lists 13 with its 2025-11-13 EOL), plus **PG19 RC 1 "for testing purposes only"** (PG19 not GA at 2026-10-27; CNPG 1.30 *supports* only PG 14–18 per supported_releases, so a built image is not a supported one); README table gives PG14 EOL 2026-11-12, matching postgresql.org/support/versioning; minimal/standard flavors, Debian bases, system deprecated | 2026-08-25 | — |
| Instana runbook | https://www.ibm.com/docs/en/instana-observability/custom/1.0.327?topic=p-migrating-data-from-zalando-cnpg | path C sequence: same major, streaming_replica role (REPLICATION + LOGIN), pg_basebackup bootstrap in replica mode, Spilo conf-path fix (hba/ident paths, empty custom.conf + override.conf), `replica.enabled: false` to promote, REFRESH COLLATION VERSION | 2026-10-27 | Linux on Power (ppc64le) variant of the page, version-pinned path (1.0.327) — re-find it through IBM docs search when it moves; bare curl now returns the server-rendered text. The old `saas?topic=` path redirects to the docs root |
| Bartolini Recipe #5 | https://www.gabrielebartolini.it/articles/2024/03/cloudnativepg-recipe-5-how-to-migrate-your-postgresql-database-in-kubernetes-with-~0-downtime-from-anywhere/ | canonical path A recipe (schemaOnly import + pub/sub + sync-sequences) | 2026-07-24 | — |
| Patroni failsafe docs | https://github.com/patroni/patroni/blob/master/docs/dcs_failsafe_mode.rst | Patroni demote-on-lock-failure; failsafe ALL-members rule | 2026-07-24 | — |
| PG logical replication — replica identity | https://www.postgresql.org/docs/current/logical-replication-publication.html §29.1.1 | tables without a usable replica identity in a publication: UPDATE/DELETE "will result in an error on the publisher"; FULL as fallback (migration-paths.md path A) | 2026-12-08 | — |
| glibc collation break | https://wiki.postgresql.org/wiki/Locale_data_changes | glibc 2.28 ISO-14651 corruption background | 2026-07-24 | — |

## Issues / discussions (state-sensitive — re-check on freshen)

| Ref | URL | Grounds | Last verified | State |
|---|---|---|---|---|
| Zalando #2921 | https://github.com/zalando/postgres-operator/issues/2921 | maintainer "idle state" statement, internal scale, "will keep maintaining" | 2026-08-25 | closed 2026-01-08 — statement is historical fact; "will keep maintaining" borne out by the v2 line |
| Zalando #3170 | https://github.com/zalando/postgres-operator/issues/3170 | scram source-side verifier re-salted every sync cycle; breaks pgbouncer `auth_query` verifier caching but not the password — pitfalls.md §7b | 2026-08-25 | closed — fixed by #3171 in v2.0.2; reproduces on v1.15.1 and master |
| Spilo #1131 | https://github.com/zalando/spilo/issues/1131 | Spilo aliveness, internal fork, migration testimonials both directions | 2026-07-29 | open |
| CNPG #5736 (+#5568) | https://github.com/cloudnative-pg/cloudnative-pg/issues/5736 | "should not use physical replication from Zalando"; SSL required | 2026-07-24 | closed |
| CNPG #7407 / disc #7462 | https://github.com/cloudnative-pg/cloudnative-pg/discussions/7462 | split-brain history; closed 2025-12-31 citing 1.27 isolation + 1.28 quorum | 2026-07-24 | closed |
| CNPG #10807 / PR #10627 | https://github.com/cloudnative-pg/cloudnative-pg/issues/10807 | primary lease design intent (gate not fence) | 2026-07-24 | merged 1.30 |
| CNPG #8902 | https://github.com/cloudnative-pg/cloudnative-pg/issues/8902 | backup-metrics rename regression after plugin migration | 2026-07-29 | closed 2025-10-27 — NOT fixed: maintainer confirms rename is intentional, punted to plugin#473 (docs, also closed). The metrics warning in backup-chain.md stays valid |
| plugin #652 | https://github.com/cloudnative-pg/plugin-barman-cloud/issues/652 | first backup unrestorable on idle DBs | 2026-07-29 | open |
| CNPG #3788 / PR #11337 | https://github.com/cloudnative-pg/cloudnative-pg/pull/11337 | no password generation for extra roles through 1.30; `DatabaseRole` `password` stanza (generate, optional rotation) on main for 1.31; field lives in `DatabaseRoleSpec` only, so `managed.roles` stays without it | 2026-10-27 | #3788 closed 2026-10-23 by PR #11337 (merged to main, "do not backport"; not in v1.30.1) |
| CNPG disc #3723 | https://github.com/cloudnative-pg/cloudnative-pg/discussions/3723 | import fails on Spilo extension deps | 2026-07-24 | — |
| HA bugs #10430 #10287 #11202 #10547 #11110 | github.com/cloudnative-pg/cloudnative-pg/issues/… | unfixed HA-adjacent bugs listed in pitfalls | 2026-10-27 | #11202 #10547 #11110 open; #10430 (2026-10-20) and #10287 (2026-09-29) closed NOT_PLANNED by github-actions stale bot, last comment the stale notice, no linked fix — still live |
| PR #11357 | https://github.com/cloudnative-pg/cloudnative-pg/pull/11357 | 1.31 lease-age fence: shutdown 10–13 s after last renewal (defaults) when a peer is unreachable or `/failsafe` reports another target primary; liveness probe no longer fences | 2026-10-27 | merged to main 2026-10-17 (eff1a2152); not on release-1.30, not in v1.30.1 |
| PR #11148 | https://github.com/cloudnative-pg/cloudnative-pg/pull/11148 | multi-instance-no-sync warning is 1.31 material ("do not backport") | 2026-07-24 | merged, unreleased |
| CNCF incubation | https://github.com/cncf/toc/issues/1961 | CNPG incubation application (2025-11-12) | 2026-07-29 | open |
| Crunchy #3601 | https://github.com/CrunchyData/postgres-operator/issues/3601 | Developer Program image revocation incident (alternatives assessment) | 2026-08-25 | **open** — filed 2023-03-08, never closed; prior passes recorded "closed", which was wrong |

## Secondary (practitioner / vendor — bias noted)

| Ref | URL | Grounds | Last verified |
|---|---|---|---|
| Wilsher migration writeup | https://shawnwilsher.com/2026/01/migrating-from-zalados-postgres-operator-to-cloudnativepg/ | clone-cluster import pattern, extension + search_path traps, 1.15.0 trigger | 2026-07-24 |
| Bartolini 2025 year-in-review | https://www.gabrielebartolini.it/articles/2025/12/cloudnativepg-in-2025-cncf-sandbox-postgresql-18-and-a-new-era-for-extensions/ | CNPG metrics, extension_control_path (insider, factual) | 2026-07-24 |
| EDB survey blog | https://www.enterprisedb.com/blog/cloudnativepg-the-most-popular-postgres-operator-in-2023 | 2023 share numbers (vendor-published; no neutral 2025/26 survey exists) | 2026-07-24 |
| Percona PG Operator releases | https://github.com/percona/percona-postgresql-operator/releases | decision.md alternatives row: v3.0.0 2026-05-22, v3.1.0 2026-09-09 (isLatest at 2026-10-27) | 2026-10-27 |
| GitHub star counts | `gh api repos/<o>/<r> --jq .stargazers_count` | decision.md CNPG-vs-Zalando stars (9,490 / 5,265 on 2026-10-27; 9,029 / 5,208 at authoring) | 2026-10-27 |
| Crunchy glibc blog | https://www.crunchydata.com/blog/glibc-collations-and-data-corruption | collation-corruption mechanics | 2026-07-24 |

## Volatile facts to re-verify on every freshen

- In-tree barmanObjectStore removal version: **1.32.0**, 1.31 the last minor shipping it (slipped 5×) — announced in docs by PR #11702 (merged 2026-10-21, backported to release-1.30); the 1.30.1 admission warning still says 1.31.0. Upcoming-releases table: 1.31.0 ~Dec 2026, 1.32.0 ~Mar 2027, both marked uncertain.
- Latest plugin-barman-cloud release and its CNPG module target: **v0.15.1** (2026-09-30, CNPG v1.30.1 modules, barman 3.20.1); chart **0.8.1** / appVersion **v0.15.1** (2026-09-30).
- Zalando release state (**v2.0.3 latest, 2026-10-02**; v2.0.2 2026-08-20; Spilo-18 4.1-p2 still the default; PG 14–18). No regression reports in issues opened since v2.0.3 (sweep 2026-10-27).
- CNPG latest minors + K8s window; PG major support floor: **1.30.1 / 1.29.3** (both 2026-09-23, 12 weeks after the 2026-06-29 train against a prior 5–8); 1.28.4 was the last 1.28; no 1.31 tag or rc at 2026-10-27.
- **Enumerate release lists unfiltered.** A `test()` pattern built from expected versions hid an entire release line during the 2026-08-25 probe; list everything, then narrow by reading.
- CNCF incubation outcome (cncf/toc#1961 — still open at 2026-10-27; cncf.io still lists the project at **Sandbox** maturity, so the application has not landed).
- Open-bug states listed above (esp. #8902, #652, and the HA set including stale-closed #10430/#10287). #3788 is closed: check whether the running minor carries PR #11337 (1.31+).
