# Improvement backlog — secure-boot-cert-rotation

Carries ceiling findings across `skill-improver` runs. Read in Phase 0; updated in Phase 6.

## Resolved — 2026-09-15 (a judgement recorded as an open item)

- **House Rules ↔ routing overlap — CLOSED, decided against.** The entry's own
  text says the judgement is *unchanged* from the previous pass, that **both**
  blind agents call these "standing instructions, not waste", and that they carry
  the lessons driving Dim 10. Two independent blind reads endorsing the current
  structure is a settled question, not a ceiling waiting on an author.

## Open

None.

## Decided — do not re-propose

- **Watch item: the end of 2011-KEK-signed dbx.** The dbx cutover trigger fired (2023-KEK tree from
  2026-09-01); the 2011 tree still gets new hashes and the bootmgr SVN. When a dbx release ships with no
  2011-signed counterpart, `mechanism.md` and `gotchas-and-decisions.md` move from "partial" to "full freeze".
  Re-probe both trees' commit history on the next freshen.
- **Second watch item: the first x86_64 2023-only shim.** aarch64 already crossed. No x86_64 distro has dropped
  the 2011 signature and none has published a date; Ubuntu has not shipped a new shim at all. The next
  CVE-driven shim respin is the event to catch.

- **Do not shorten the expiry-record bullet in "The one load-bearing fact" to a pointer at House Rule 1**
  (tried 2026-12-08, discarded): it splits the claim from its dates across two sections (Dim 8 scattering) and
  removes no repetition, only length. The description / bullet / House Rule 1 restatement stays unless an author
  ruling moves the dates to one place.

## Unblocked — actionable

- **Dim 10 (Differentiation) hard-capped at 8 by the Negative-Transfer Gate.** No `evals/evals.json`, no
  `benchmark.json`, so net value over no-skill is unmeasured. Highest-value remaining action per two
  independent blind scorers. Needs an eval set (audit-triage cases across the three surfaces) and a
  with-skill/without-skill `delta_pass_rate`, not more prose.

## Resolved this pass (2026-12-08 — improve)

Blind **77 → 82**; A/B comparator **IMPROVED, 3 of 3** for the final text. Cap reached (6 iterations): 5 kept,
1 discarded.

- Intro rewritten as directives; it still said the CAs "expire in 2026". Provenance lines left SKILL.md (the
  NO_CHECK_TIME confirmers stay in `mechanism.md`, the floor-pinning account in `harvester-vms.md`).
- Workflow gained an exhaustive done condition (every in-scope machine/VM has a verdict or a named blocker).
- One verdict table shared with `audit-secureboot.sh`: the old prose called a db-only host GOOD, the script
  calls it NEEDS UPDATE (KEK).
- Audit script called through `${CLAUDE_SKILL_DIR}`.
- Harvester floor proof method is runnable (`docker create`/`cp` + `strings | grep`), replacing `openssl ...`.

## Ceiling analysis (2026-08-18) — read this before starting another improve loop

**Three independent blind scores this pass all returned 84/100** (baseline, post-freshen, post-fix). The
composition moved but the total did not, and that is the finding: **the rubric scores the text, not whether
its claims are true.** This pass corrected a wrong safety claim, retired stale tooling advice, and re-verified
twenty sources — none of which the rubric can see. Do not read "84 → 84" as a wasted pass, and do not chase
the number with prose churn.

Per-dimension movement across the three runs (baseline → post-freshen → post-fix):
`1: 8→9→8 · 2: 9→9→9 · 3: 8→7→9 · 4: 9→9→8 · 5: 8→8→8 · 6: 8→8→7 · 7: 8→8→9 · 8: 9→9→9 · 9: 9→9→9 · 10: 8→8→8`

Dims 1, 4 and 6 swing ±1 between scorers on unchanged text — that is scorer variance, not signal. **Only the
Dim 3 move (7→9) was a real, verified fix**, and it corrected a regression this pass introduced. Treat single
±1 dimension changes as noise; require two runs agreeing before acting.

Two structural caps hold the total at 84 and neither is fixable by editing prose:
- **Dim 10 capped at 8** by the Negative-Transfer Gate (no evals — see Open).
- **Dim 6 vs Dim 2 are in genuine tension.** Scorers flag the "firmware ignores expiry" argument appearing in
  both SKILL.md and `mechanism.md`, and the in-guest append block duplicated between `linux-bare-metal.md` and
  `harvester-vms.md`. Both duplications are deliberate: SKILL.md states the fact because it is load-bearing
  before any routing decision, and each reference is self-contained by design so a runbook can be followed
  without cross-loading. Deduping would raise Dim 6 and lower Dim 2/4. **Two prior blind agents called the
  House Rules "standing instructions, not waste."** Do not dedup without an author ruling — this is the third
  pass to reach the same conclusion.

## Resolved this pass (2026-08-18 — freshen + improve, ~11 weeks after the previous pass)

Twelve changes kept, one per commit. Baseline blind **84/100** → final **84/100** (see ceiling analysis).

Freshen (evidence-driven):
- **Forced db updates have permanently damaged some machines** — SKILL.md said the real risk was transient
  unbootability "not hardware damage". Corrected against the LWN post-expiry retrospective, scoped to the
  forced-update path, with the High Confidence Buckets dataset as the pre-force-push check.
- **The June expiries passed with no incident** — the skill's central reassurance moved from forecast to
  dated, evidenced record; PCA 2011 (2026-10-19) still ahead.
- **The revocation freeze has not started** — the June 2026 dbx payload parses as 2011-KEK-signed, so machines
  without the 2023 KEK are not missing revocations. Abstract risk replaced with an artifact-level proof and a
  named trigger.
- **The 2023-only shim cliff arrived on aarch64** — resolved the skill's own "verify it has landed" hedge with
  a per-distro status table; Red Hat shipped dual-signed 2026-06-10, Ubuntu shipped no shim at all.
- **Stock Ubuntu fwupd cleared the 2.0.8 floor** — 2.0.20 is in both LTS `-updates` pockets, so the
  "too old, install the snap" advice was retired and the coverage-vs-version confusion untangled.
- **Harvester GA is 1.8.2**; issue harvester/harvester#7343 confirmed fixed in 1.8.0 GA (close checked against freshen rule 3.0 —
  genuine QA verification, not a stale-bot close).
- **Event ID citation corrected** — "media is write protected" was not Microsoft's wording for 1795, and
  neither ID lives on the known-issues page; repointed to the DB/DBX update events article.
- **sources.md re-stamped** 2026-06-01 → 2026-08-18, 8 rows → 21, with Dell KB 000402373 deliberately left
  stale-and-flagged rather than updated from an unreliable read.

Improve (blind-flagged):
- **Dim 5** — added the backup + recovery ladder for a failed enrollment, including the `efi-readvar`
  next-higher-key caveat, and two gaps recorded rather than filled (Dell BIOS-rollback semantics; resetting a
  persistent KubeVirt varstore).
- **Dim 2** — TOCs for the three references now over 100 lines, resolving the prior pass's deferred item.
- **Dim 1** — frontmatter rewritten from "CAs expiring" to the actual post-expiry state, funded by trimming
  mechanism narration (combined listing 1486 → 1510 of 1536).

Boris alignment: clean on all three probes (no model-compensation language, 3 scaffold items against a
threshold of 8, no section over 30 lines).
