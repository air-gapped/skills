# Improvement backlog — netbox-best-practices

## Resolved this pass (2026-12-08)

Blind 78 → 80; comparators 3/3 IMPROVED (slight). 6 iterations, 4 kept, 2 discarded; cap reached.
- Kept: chart pin map moved from the SKILL.md 4.7 gate cell to `version-deltas.md` §4.7 "Chart pins".
- Kept: check provenance (panel, live hop, live build dates) moved from SKILL.md to `sources.md`.
- Kept: token-seeding rule scoped to 4.5+ in SKILL.md rule 3 and helm §4.
- Kept: contents lines on `sso-hardening.md`, `source-of-truth-git.md`, `version-deltas.md`.

## Discard guards

- Discard (2026-12-08): deleting the five-item reference list at the top of SKILL.md and routing only
  through the "When …" sections (modeling-gaps gaining its own section). Net 0 lines, and the top-of-file
  map an agent reads first was lost; judged a Dim 2 regression for no Dim 6 gain.
- Discard (2026-12-08): widening rule 5 to list the 4.7 REST breaks (selection custom fields as
  `{value, label}`, `?exclude=config_context` ignored). Repeats the 4.7 gate table a few lines up;
  +1 line, no defect fixed.

## Decided

- Dim 10 stays at the unmeasured cap of 8 (2026-12-08). The five `evals/evals.json` cases were keyed
  from the skill's own source-of-truth text, so a with/without delta on them does not count as
  independent evidence. Re-open when cases keyed from upstream docs (NetBox, netbox-chart,
  netbox-branching, netbox.netbox), written by an agent that has not read the skill, are added.

## Resolved — 2026-10-27 (4.7 coverage)

- **4.7 coverage** (Open since 2026-09-15) — closed from the 4.7.3 release
  notes and source at v4.7.3. `version-deltas.md` §4.7
  rewritten (post-roll steps, trigger-checked dump/restore, API and
  dependency changes); gates re-targeted to 4.7.2+ (netbox-community/netbox#23196); chart pin map
  rebuilt (4.7.0 starts at 8.3.67, not 8.3.70); auth `[source]` claims
  re-checked by symbol name at v4.7.3.
- **Wrong on 4.7, corrected:** "keep the housekeeping CronJob" (§6), the
  GET-based SSO check (§9.5 — 405 on 4.7), social-auth pin text.
- **Rule 2 / §1** scoped per operator: CloudNativePG collides on
  ServiceAccount/Role/RoleBinding, not Service (object names observed; the
  collision itself was not exercised).
- First human IdP login (pending in the 2026-09-15 entry) was done that
  evening; the 4.7.3 SSO check covers the login start only.

## Resolved — 2026-09-15 (Keycloak SSO build)

The helm SSO design (§9 + `sso-hardening.md`) was built end to end: Keycloak
login via the generic `OpenIdConnectAuth`, mounted pipeline module,
`readers` default group. What the build corrected or added:

- **§9.2 `/auth` claim was too strong.** A Keycloak that keeps the legacy
  prefix on purpose (operator `spec.hostname` with `/auth`) has
  `/auth/realms/<realm>` as its issuer; the rule is now "copy the discovery
  `issuer`", not "Quarkus has no `/auth`".
- **Fifth 4.7 gate.** 4.7.0 breaks the SSO login button (netbox-community/netbox#23112) and its
  `pg_dump` loses cascade triggers (netbox-community/netbox#23130); 4.7.1 fixes both, no chart pins
  it yet. Recorded in `SKILL.md` and `version-deltas.md`; 8.3.66 named as the
  last 4.6 chart.
- **Worked example** appended to `sso-hardening.md`: Keycloak client JSON +
  groups mapper, complete values, the smaller flags-only pipeline variant,
  the read-only-group script, and what the redirect/pod look like when right.
- **§9.1/9.3/9.5/9.6** gained the mount paths, a compile + stub
  self-check for the module, the from-outside verification recipe, the
  "feed Django code on stdin" observation (`shell -c` output did not come
  back through `kubectl exec` on the 4.6.10 image), and the two-revision
  pattern (hop, then SSO).

- **`is_staff` does not exist on NetBox 4.x** — both the skill's original
  `map_groups` snippet and the first live module set it; the first real
  login 500ed with `ValueError: … non-concrete fields: is_staff`. Corrected
  in both examples; the stub self-check cannot catch this class of error.

## Resolved — 2026-07-21 (freshen)

**The skill's own refresh trigger did not fire — and that is the finding.**
NetBox is still **4.6.x** (v4.6.5, 2026-07-14) and the chart is still **8.x**
(8.3.37, 2026-07-15). No new minor, no chart major, so every `version-deltas.md`
claim and the v1-token-removal-at-**v5.0** schedule stand unchanged.

- **Version-lookup trap documented.** `netbox-community/netbox-chart` publishes
  **two products into one release stream** — `netbox-<chart>` and
  `netbox-operator-<chart>`. As of 2026-07-21 `isLatest` is
  **`netbox-operator-1.2.128`**, so `gh release view -R
  netbox-community/netbox-chart` returns an *operator* version, not a chart
  version. Recorded the Helm-index query as the correct lookup, since it
  separates the two entries and carries `appVersion`.
  (Fourth distinct shape of this failure found in one freshen run — after
  date-ranked `latest`, RC tags flagged non-prerelease, and parallel-minor
  patching. "How do I find the newest version" is a per-repo question.)
- **Pinned versions annotated** in `SKILL.md`, `helm-chart-gotchas.md` and
  `sources.md` with the upstream delta plus the explicit "no delta invalidated"
  conclusion, so a future reader can tell *checked-and-unchanged* from
  *not-checked*.


## Open

- **Ansible writes into a netbox-branching branch** — `source-of-truth-git.md`
  says `headers: {X-NetBox-Branch: …}` should work (the option is merged into
  every request) but marks it unverified. Run one `netbox_device` task with the
  header against a branch, confirm the object exists only in the branch.
  Blocker: needs a NetBox 4.7 with netbox-branching 1.2.x installed; none is
  available (checked 2026-12-08).
- **netbox.netbox 4.0.0 final** — when released, re-check ansible_modules#1634
  and move the "writes" row in `source-of-truth-git.md` from "once final" to
  the released version. Blocker: 4.0.0 not released (rc.2 only, 2026-12-08).

- **HA/replicas/media-persistence coverage** (Dim 5) — netbox-chart replicas >1
  requires RWX media storage (or S3-style media backend); chart issues track
  upgrade-path and securityContext recurrences. Needs researched, verified
  content (chart issues sweep + a live multi-replica test) — not a
  single-iteration mutation. Source candidates: netbox-community/netbox-chart
  issues; deep-research run 2026-06-12 flagged this as its open question.
## Resolved this pass — 2026-08-20

- **`when_to_use` field split** (Dim 1 + Dim 9) — RESOLVED. The June note called
  this "cosmetic today, do it next description edit" at 866 chars. It stopped
  being cosmetic: `description` had drifted to **1,070 chars, past the 1,024
  spec hard max**, hard-capping Dim 9 at 3. Split into `description` 654 +
  `when_to_use` 351 (combined 1,005, inside the 1,536 listing cap). Self Dim 9
  3→9, Dim 1 6→8. Both blind scorers independently named this the single
  highest-impact fix, each having measured the length with
  `skill-improver/scripts/frontmatter-lengths.py` rather than estimating it.
  Lesson worth carrying: a "cosmetic" frontmatter item can silently cross a
  hard cap as the field grows — it is worth re-measuring, not re-reading.
- **Intro said "three areas" and listed four** (Dim 8 8→9). Kept under the
  noise-zone rule: a bare +1 with no simplification, re-checked cold on the
  affected dimension, where it reproduced.
- **Second-person prose in references** (Dim 3, the final blind's lowest at 7
  and its own recommended next fix) — 21 instances across `sso-hardening.md`
  (12) and `helm-chart-gotchas.md` (9) converted to imperative. Now 0 in both.
- **PKCE-off-by-default duplicated near-verbatim** (Dim 6) across
  `helm-chart-gotchas.md` and `sso-hardening.md` — merged to one source of
  truth in `sso-hardening.md`, with the helm file carrying the two settings a
  chart operator needs plus a pointer. helm-chart-gotchas.md 400 → 394 lines.

**Pass record (2026-08-20, commit d7da2e5).** 2 iterations, 2 keeps, 0
discards. Self 73 → 83 cold; blind 78 → 86. Anomaly gate fired on iteration 1
(+8 ≥ +5): cold rescore of all ten dims gave 83 against delta-math 82, inside
the 2-point tolerance, so the delta stood. Scorer was Sonnet 5 (pinned in the
`blind-scorer` agent frontmatter as of 2026-08-20). **Stopped on operator
scope, not on a rubric stop condition** — no ceiling was mapped and zero
discards were logged, so this pass has NOT established that the skill is near
its ceiling.

## Resolved this pass — 2026-06-12

- sources.md created, all rows stamped 2026-06-12 (Dim 9 cap 6 → 9).
- Token section deduplicated against official netbox-labs:netbox-api-integration,
  then made runnable again per final blind feedback (curl + credential assembly).
- Overbroad description catch-all ("any NetBox deployment/bootstrap/CI
  question") narrowed.
- Second-person occurrences → 0; ToC added to helm-chart-gotchas.md.
- Cross-skill deferral given an internal fallback (version-deltas.md §4.5).
- Scores: self baseline 78 → blind baseline 83 → blind final **91/100**
  (no self-vs-blind dimension gap ≥2 at baseline; final issues all addressed
  or backlogged).
