# Improvement backlog — postgres-operator-best-practices

Carries ceiling findings across skill-improver runs. Append-only history.

## Open

_None._ Nothing here is waiting on an absent ruling, credential, release, or
measurement nobody can run.

## Decided

- SKILL.md and `upgrade-v1-v2.md` overlap is resolved in the reference
  direction: verbatim copies were cut from the references, SKILL.md keeps the
  decision text (pins table, path table, v2 defects, traps) and the reference
  keeps mechanisms. Reason: SKILL.md is what loads on trigger, and the
  iter-8 guard below showed a SKILL.md cut costs Dim 5. Re-open when the skill
  has an `evals/` corpus that can measure a SKILL.md cut.
- SKILL.md stays above 150 lines (Dim 2 at 7). Reason: getting under 150
  needs whole responsibilities moved out of the triggered file, which no
  rubric score can show is safe. Re-open on the same `evals/` condition.

## Discard guards

- Discard (2026-08-25, iter 8): compressing the "Also dropped in v2" list in
  SKILL.md to a pointer. −4 lines gained, Dim 5 lost a point. The rename
  mapping (`init_containers` → `initContainers` and the three others) answers
  the advertised "unknown field errors after a chart bump" symptom. Do not
  re-propose compressing it.

## Resolved this pass (2026-12-09)

Blind 77 → 77 (no dimension moved); comparator 3/3 IMPROVED (slight, medium
confidence); 6 keeps, 0 discards — stopped early at the 6-iteration cap, not a
mapped ceiling.
- Kept: reference copies of SKILL.md text removed (Working method, path
  table, scram and dropped-in-v2 paragraphs).
- Kept: physical backups, PITR/clone, restore in place and standby clusters
  (WAL-G scope the description advertised).
- Kept: provenance narration cut from SKILL.md and `upgrade-v1-v2.md`.
- Kept: per-hop done checklist in SKILL.md.
- Kept: two v2 section preambles in SKILL.md shortened.
- Kept: triage procedure for a stuck `postgresql` CR; index row split.
