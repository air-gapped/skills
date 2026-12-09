# Improvement backlog — ceph-troubleshooting

## Open


## Decided

- Mon nofile-limit item and the `lvs` hang stay in SKILL.md, not
  field-reports.md: both have a confirmed mechanism and a fix or workaround in
  the cited Rook issues. Re-open if either issue is closed as not reproducible.

## Discard guards

- Discard (2026-12-09): "Done when" checks on OSD removal (`ceph osd tree`,
  `ceph auth ls`, `active+clean`) and PVC attach (pod Running, `rbd status`
  shows only the new node). Cases 05/06 against the old text in the same run:
  0.83/1.00 vs 0.83/0.92, the only gap a split judge vote on an unrelated
  assertion; +2 lines for no measured effect.
- Discard (2026-12-09): rewording OSD-removal step 4 to "scale the operator
  back up only after the old disk is wiped or physically replaced, even when
  the replacement comes later" (Rook ceph-osd-mgmt.md wording). Case 05
  assertion a2 is judge-flaky: the old text scored 0.83 in one run and 1.00
  in the next; the new text 0.92 against 1.00 in the same run.
- Discard (2026-12-09): a pass-level done condition in First moves (HEALTH_OK
  plus undoing mClock profile/override, full ratios, min_size, each with its
  check command). Cases 00/01/02/08: 0.979 vs old text 1.00; no case rewards
  the revert checklist, and the model already reverts these unprompted.

## Resolved this pass (2026-12-09)

Blind 79 → 83; comparators 3/3 prefer final (all slight). Six iterations
(cap), three kept, three discarded; ceiling not mapped. Final-text re-run
against the pass baseline, cases 04/07: 1.00/1.00 with, 1.00/1.00 old text,
0.89/0.78 without.
- Kept: unresolved field reports moved to `references/field-reports.md`
  behind a symptom-keyed pointer; versions-to-avoid stays in SKILL.md.
- Kept: provenance asides replaced with version facts (BLUESTORE_SLOW_OP_ALERT
  from 18.2.5; mkfs warning keeps the 20.2.4 crash signature).
- Kept: intro states the version range instead of source tags.
- Kept (after the cap): field-report rows link their threads.

## Resolved this pass (2026-09-23)

Created. Blind 87 → 86 (within scorer noise); A/B comparators 3/3 prefer
final (all margin slight: two sourced correctness fixes vs a capacity-cut
regression, since restored). Outcome benchmark (9 cases, sonnet): with
skill 100%, without 68.5%. Evals 0, 1, 2, 8 do not discriminate — the
model already handles mClock, capacity and EC-incomplete cases; value is
in the Rook-specific procedures. Zero full discards — ceiling not mapped.
