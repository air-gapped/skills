# Improvement backlog — vllm-deployment

Work-not-done log for the skill-improver loop. `## Open` lists issues attempted as
hypotheses that could not be applied (or safely verified) in a single iteration.
`## Resolved this pass` lists changes the metric actually registered.

## Open

None.

## Decided

- **No floor cut (2026-12-11).** Haiku states 4 of 20 extracted claims bare and
  does not know 14; 1 CONFLICTS. The known facts are one-liners inside steps;
  nothing standalone to cut.

- **No boundary clause for benchmarking or KV-cache queries.** A `vllm bench
  serve` SLO sweep and an LMCache KV-offload question fire here only when this
  is the sole skill installed (4/7 and 3/7; 5/7 and 1/7 after the trim). With
  the 14 `vllm-*` siblings installed both read 0/7, before and after. Reason: a
  "do NOT use for" clause adds the very words it excludes. Re-open if either
  fires with the siblings installed.
- **No change for the "without restarting" pair with
  `vllm-speculative-decoding`.** The spec-decode flag question does not fire
  here (0/7). The rollout question that mentions spec decode in passing fires
  7/7 alone; with the sibling installed, 6/7 before the trim and 7/7 after.
  Both queries are in
  `trigger-evals.json`. Re-open if the rollout question falls below 4/7 with
  the siblings installed.

## Discard guards

- **No SKILL.md pitfall for a stuck `RollingUpdate` on a fully allocated GPU
  fleet** (2026-12-08). Tried a pitfall 13 plus a "Rollout" review row (Recreate,
  or `maxSurge: 0, maxUnavailable: 1`, capacity cost per step). Case
  05-rollout-stuck-no-spare-gpus scored 1.00 with it, 0.94 on the old text and
  0.94 without the skill; the one failed vote was a judge split on an answer
  that did state the point. The model already solves the case, and
  `references/pod-shape.md` §`strategy: Recreate` covers it. Re-open if
  case 05 drops below 0.8 with the skill.

## Resolved this pass (2026-12-08 — improve)

Blind 84 → 75 (the final scorer marked unchanged dimensions down too: Dims 1, 9,
10); comparators 3/3 IMPROVED. SKILL.md 180 → 152 lines. Cases 03 and 07 on the
final text vs the pass baseline: 1.00 vs 1.00, 0.83 vs 0.83 (without skill 1.00,
0.67).
- Kept: in-repo artifacts table moved to `references/ecosystem.md`.
- Kept: "Structure of this skill" folded into decision-guide rows.
- Kept: malformed ```vllm` repo: <path>` citations repaired across the skill.
- Kept: audience and pointer-map preamble cut.
- Kept: minimum pod carries `HF_TOKEN` secretKeyRef, `--shutdown-timeout`,
  `terminationGracePeriodSeconds`.
