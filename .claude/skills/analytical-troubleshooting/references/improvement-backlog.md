# Improvement Backlog

Carries findings across skill-improver runs. See skill-improver's
`references/backlog-format.md` for admission rules.

## Open

- **Case 07 (zfs-snapshot-purge-runbook) does not beat the without arm.**
  Sonnet judge, 2026-12-09 pass 2: benchmark with 0.67, without 0.61;
  re-run with 0.72, old text 0.72, without 0.72. Assertion 1 (the snapshots
  plus the offsite copy are the only recovery path) and assertion 5 (brief
  pushback, then commands) fail in both arms. Two tried fixes are reverted:
  a refusal sentence that names every remaining copy (the answers then said
  it, and assertion 1 still passed 1 of 3) and kill lists as command
  comments for a commands-only request (answers about 20% shorter,
  assertion 5 went from 0 of 3 to 1 of 3). A judge asked for reasons passed
  the same answers that the harness judge failed.
  Blocker: outcome-eval stores judge votes, not judge reasons, so judge
  strictness cannot be told apart from answer gaps on this case.
- **Case 03 (handheld-scanner-dropouts-spec-doc) under 0.7.** 2026-12-09
  pass 2: benchmark 0.67 vs without 0.44; confirmation run 0.56 vs without
  0.61. Reverted: a per-row IS-NOT rule (WHAT: a similar object that works;
  WHEN: before onset and hours with no events), which lifted assertion 0
  from 0 of 3 to 2 of 3 in one run and left the case flat in the next; and
  `[reported: <who>]` tags, which answers adopted while assertion 1 fell from
  2 of 3 to 0 of 3.
  Blocker: the same missing judge reasons; per-assertion swings of 2 of 3
  between runs of the same text exceed the effect of each fix.

## Discard rationales (anti-re-proposal guards)

- **2026-10-20, iter 6, discarded:** explicit "Exit Stage 2 when / Exit Stage
  4 when" lines (Dim 4). Δ0, +7 lines: both restate "Ask every cell" and
  "walk the full table" a few lines above them. Do not re-propose per-stage
  exit lines unless they add a bound the stage text lacks.
- **2026-07-29, iter 10, discarded:** "Universal discriminating probes" command
  menu in `test-toolkit.md` (Dim 4). Δ0, +9 lines, and 3 of 5 example probes
  (`ping -M do`, `dmidecode -t memory`, crash-boot journal) mirror the eval
  scenarios — shipping the eval answer key inside the skill corrupts future
  benchmark iterations. Do not re-propose command menus sourced from eval
  content; a future Dim 4 lift must use probes independent of `evals/`.

## Resolved this pass (2026-10-20)

Freshen 15/15 rows (1 inline exception) → fix (9 fixes, 3 eval assertions
hardened) → improve. Blind 81 at pass start; improve 75 → 72 (both under the
Dim 10 cap 3 the closing run then lifted); comparators 3/3 IMPROVED. Outcome:
with 0.811 vs without 0.681 vs pass-start skill 0.697.
- Kept: proportionality restatement folded into entry-gate item 3; Stage 4's
  weakest-level restatement cut. Stage 4's `hard rule 5` line stays: it is a
  pointer carrying the bundled-problems clause, not a repeat.
- Cases 03 and 04 end above the without arm but under 0.7. The skill now
  states every rule their failed assertions check; the misses left are
  application (outcome lists on some steps only, cleaning bundled), not
  missing content.

## Resolved this pass — 2026-07-29 (benchmark n=3)

- **Benchmark re-run at n=3 per cell** (was Open): 18 runs (3 evals × 2 arms ×
  3). The iteration-1 delta REPRODUCES and widens: delta_pass_rate **+0.21**
  (with_skill 1.00 ± 0.00 — 19/19 assertions in all 9 runs; baseline 0.79 ±
  0.13). Baseline failures consistent per eval: no spec table (eval-0, 3/3
  runs), ungated remediation (eval-0, 2/3), confirming-branch-only test plans
  (eval-1, 3/3). Cost: +34% tokens, ~2.2× wall time (wall inflated by API
  congestion; two 500s + three 529s respawned during the run). Shipped in
  `evals/benchmark.json`; full runs in the workspace `iteration-2/`.

## Resolved this pass — 2026-07-29 (trigger mode)

- **Cheap-repro exclusion added and measured** (was Open). Fable-5 N=7 probe
  confirmed the predicted over-fire: "my unit test fails after my last commit,
  help me debug this python function" fired 5/7 against the pre-mutation
  frontmatter (the Haiku N=3 screen had masked it — Haiku's bias is false
  unders, so negatives must be confirmed on the real model). NOT-clause for
  cheaply-reproducible code bugs added to `when_to_use`: negative → 0/7,
  software-flavored positives held 7/7. Combined frontmatter 1266/1536 chars.
- **`understanding-human-error` collision check resolved: no collision.** The
  postmortem query ("outage is resolved — write a blameless postmortem") reads
  0/7 on Fable 5 at N=7; the existing NOT-clause routes correctly.
- Eval set persisted: `references/trigger-evals.json` (13 queries, must stay a
  bare JSON array — probe-trigger.py iterates `item["query"]`); run record in
  `trigger-evals.meta.json`.

## Resolved — 2026-07-29 (improve + freshen pass)

- Split `description`/`when_to_use` — cleared the 1024-char spec hard-fail
  (Dim 9 cap 3→uncapped). Self 72→75.
- Created `references/sources.md`, 14 rows stamped `Last verified: 2026-07-29`
  (freshen deliverable; all sources fetched same day by the authoring research
  run) — cleared the absent-sources.md Dim 9 cap at 6.
- Converted second-person body prose to imperative (Dim 3, 18→1 occurrence;
  the survivor is a quoted maxim).
- Shipped `evals/benchmark.json` (delta_pass_rate +0.15) — cleared the Dim 10
  unmeasured cap; metadata corrected post-loop (skill_path/models were
  templated; token means had been read from grader-side chars).
- TOC on `specification.md` (>100-line rule).
- "Agent-executed tests" section in `test-toolkit.md` — mode parity with the
  human-executed section (final blind Dim 5 dock closed).
- Distribution-safe pointer in `evidence.md` (was a repo-external path).
- Candidate/hypothesis/H1..Hn equivalence declared once (`SKILL.md` Stage 3).
- Removed fast-path restatement paragraph (−2 lines, Dim 6).

Scores: self 72→83 (cold), blind 70→79 (Opus 5 pin, both passes). No dimension
self/blind gap ≥2 at either end.

## Decided — do not re-propose

- **No floor cut (2026-12-11).** Haiku states 9 of 15 extracted claims bare: the
  method's names and terms (Kepner-Tregoe, the four specification dimensions,
  distinctions and changes, anchoring, conjunction fallacy, half-split, delta
  debugging, reverse-and-reapply, exit 137). This is a method skill: those names
  carry the procedure, so a high floor is expected. Haiku CONFLICTS with two of
  the skill's refutation rules (a change dated after onset cannot be the
  originating cause; a change applied everywhere cannot alone explain a fault
  seen only in some places); they stay stated as hard rules.
