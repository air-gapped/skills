# airgap-vetting — improvement backlog

Minimal memory across improvement passes: open work + decisions that must
not be re-proposed or re-researched. Design rationale lives in
`references/maintenance.md`, not here.

## Open

(none)

## Unblocked — actionable

- **Build an eval set and measure `delta_pass_rate`** (Dim 10) — Dim 10 is
  capped at 8 (Negative-Transfer Gate, unmeasured) until the skill has
  `evals/evals.json` and a with/without-skill `benchmark.json` from the
  skill-creator plugin's eval loop. Multi-session work: author eval cases
  (e.g. the three smoke tests in `maintenance.md` §Testing as seeds), run
  the benchmark, record the delta. Not applicable in one iteration.
  (raised 2026-08-18)

## Settled — do not re-propose

- **Discard (2026-12-09): an "any `unknown` on Q1–Q7 caps the grade at
  possible-with-mirror" rule in Phase 3.** Rubric gain +1 at most, not
  reproduced; the air-gap-native criteria (every outbound feature listed,
  worse grade wins) already exclude a native grade with an unanswered
  question. Re-open only if a vet is observed grading native over an
  `unknown`.
- **No `scripts/static-sweep.sh`** (2026-10-27). A bundled grep battery would
  duplicate every pattern in the Q-files and drift from them — the drift the
  product-agnostic redesign removed. Re-open only if the pattern files are
  restructured so the script becomes their single source.
- **Pattern files stay product-agnostic** (author, 2026-07-15). No
  candidate-product examples in Q1–Q7 references; known-products.md is the
  only product log. Full redesign applied 2026-07-15.
- **No per-tool opt-out catalog** (author, 2026-07-15). Deleted
  `opt-out-catalog.env`; Q2 uses substring detection + SDK-layer grep
  (telemetry.md §Opt-out). Do not re-vendor a name list.
- **Phase-4 JSON schema stays inline in SKILL.md** (author judgment,
  2026-07-14) — it is the output contract; relocate only if SKILL.md grows
  materially past 350 lines.
- **Commits require explicit author approval** — improvement loops
  snapshot to scratchpad for revert, never commit on their own.
- **Sibling→sibling reference pointers stay** (2026-08-18 discard) —
  de-pathing cross-refs like ca-trust.md → `dynamic-harness.md step 4` was
  tried and reverted: the pointers are valid one-hop refs, SKILL.md loads
  every reference directly, and removing the path only makes the pointer
  vaguer for an agent that greps straight into a pattern file.

## Resolved this pass — 2026-12-09 (improve)

Blind 77 → 79; comparators 3/3 IMPROVED (final won every vote, slight margin).
- Kept: opening paragraph rewritten as two rules (offline flag = hypothesis;
  post-activation deny decides native vs proxy-in-disguise).
- Kept: Phase 2 names which harness steps always run (1–5, 8) and which are
  conditional (6 web UIs, 7 content feeds), and ends on a done condition
  tied to `egress_inventory`, `dynamic_confirmed` and `not_run`.
- Kept: SKILL.md Maintenance section cut to a pointer; its freshen-target
  list duplicated maintenance.md §Design notes.
- Kept: persuasion clause cut from the read-the-references rule.
- Kept: Q4 pointer renamed to the heading that exists (§Runtime downloads).

History: initial improve+freshen+trigger pass 2026-07-14 (blind 79→86);
product-agnostic redesign + catalog deletion 2026-07-15; freshen 2026-07-14
(cosign v3.1.1, grype v6, gh v2.91.0 verified, zero mutations);
improve+freshen 2026-08-18 (blind 84→86, self 85→87); improve 2026-12-09
(blind 77→79, comparator 3/3 IMPROVED).
