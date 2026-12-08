# Improvement backlog — harvester-upgrade

Carries ceiling findings across `skill-improver` runs. Read in Phase 0; updated in Phase 6.

## Resolved this pass (2026-12-07, improve)

- **Stray `</content>` closing line removed from all nine Markdown files** (tool residue after the last section).
- **SKILL.md gained exhaustive done criteria** — what a plan names per hop, and the four checks that close a
  hop (pre-flight passed, every node `Succeeded` + `server-version` at target, guest etcd quorum, guest RKE2 in
  the next hop's range). Lifted Dim 4 (blind baseline 7 → 8).
- **Advisory table moved from SKILL.md fact 1 to `version-ladder-and-detection.md` § Security advisories**;
  SKILL.md keeps the two actions and the per-campaign `gh api` command, without the dated latest-stable list.
- **Stale maintainer note dropped** from `version-ladder-and-detection.md`: `compat/harvester.md` now states
  the corrected edition rule.
- **`releases/latest` warning** in workflow step 2 states the rule; the dated example stays in the reference.
- **House rules 3, 4, 6 dropped** (restated facts 2, 3–4, 5); remaining rules renumbered, pointers updated.

Blind (Sonnet 5.5) 76 → 76; self 79 → 83; A/B comparator 3 of 3 for the final text (slight margin).
SKILL.md 180 → 175 lines. Stop: **stopped early** — 6-iteration cap of this pass, zero discards; no ceiling
mapped. Remaining blind flag: Dim 6 (load-bearing facts vs workflow overlap; description density). After the loop,
outside the score accounting: `version-ladder-and-detection.md` (now over 100 lines) got a contents list.

## Resolved — 2026-09-15 (advisory-derived patch floors on the ladder)

- **The skill's own patch-skipping example landed on a vulnerable release.**
  Load-bearing fact #1 illustrated skippable patches with `1.5.2 → 1.6.1`.
  Both endpoints of that example are inside **CVE-2025-71261** (`<= 1.5.2`,
  `<= 1.6.1`), and `1.6.1` is also inside **CVE-2025-62877**, which is
  **critical**. The example has been removed and replaced with the floors.
- **The critical one does not end at the upgrade.** CVE-2025-62877 is the
  interactive installer **exposing the OS default SSH login password**
  (`1.5.0–1.5.2`, `1.6.0–1.6.1`). A node built by an affected installer stays
  exposed after you move the version — the remediation is rotation, not just
  the hop. That distinction is why it is in the skill body rather than a
  footnote.
- **Both advisories express a floor per minor, not a single fixed version** —
  CVE-2025-71261 lists `< 1.8`, `<= 1.7.1`, `<= 1.6.1`, `<= 1.5.2`. Same shape
  as the Rancher advisories handled earlier in this pass, and the same trap: a
  ladder aiming at "a recent 1.6" can still land inside the range.
- `first_patched_version` is **null on both**, so the floors are derived from
  `vulnerable_version_range`. Latest stables recorded at this check: 1.8.2
  (2026-08-06) and 1.7.3 (2026-08-07).
- Found via the fleet advisory-lag sweep, which surfaced `harvester/harvester`
  carrying an unseen critical against a skill whose entire job is planning hops
  across exactly those versions.

## Resolved — 2026-07-21 (freshen)

- **Release state re-grounded.** Latest GA per line is now **v1.8.1**
  (2026-06-29) and **v1.7.2** (2026-07-07); the skill previously recorded
  v1.8.0. **Still no 1.9.0 GA** — the prior pass's claim holds — but v1.9.0 has
  entered **RC** (rc1 2026-07-08, rc2 2026-07-15) alongside a stream of
  `v1.9.0-dev-<date>` tags. The ladder still tops out at 1.8.
- **Found the recency-vs-rank trap live in this repo.** `releases/latest` for
  `harvester/harvester` currently resolves to **v1.7.2** — a *lower* minor than
  v1.8.1 — because Harvester patches several minors in parallel and GitHub
  ranks "latest" by publish date. Anyone anchoring on `releases/latest` here
  gets told 1.7 is newest. Added the enumerate-per-minor-line command to
  SKILL.md § 2 (target selection) and a warning block to
  `version-ladder-and-detection.md`. This is the same failure mode as the
  Harbor 2.15 incident and the `rancher/turtles` prerelease-flag trap found in
  the same freshen run — different mechanism, same wrong answer.
- **Edition correction re-verified against real artifacts, not inference.**
  `curl -I` on the *current* patch ISOs returns HTTP 200 for **v1.8.1** and
  **v1.7.2**, so patches remain community-downloadable and the "Prime = paid
  support on the same bits" correction still stands. Re-checked deliberately
  rather than carried: this claim contradicts `compat/harvester.md`, so it
  needs live evidence each pass.


## Open

_None._ Nothing here is waiting on an absent ruling, credential, release, or
measurement nobody can run.

## Decided — do not re-propose

- **Dim 7 (Resource Quality, ~7 — neutral ceiling) — no bundled scripts, by design.** The skill points at the
  upstream `harvester/upgrade-helpers pre-check/v1.x/check.sh` rather than reinventing a pre-flight script, and
  the detection/gate commands are short kubectl one-liners. Adding a bespoke script to lift Dim 7 would
  duplicate upstream + add maintenance burden (House Rule spirit: use the real artifact). Attempted as an
  iteration hypothesis and rejected — lifting Dim 7 needs author judgment on whether a genuinely additive
  script (e.g. a guest-etcd-quorum watcher to pair with the 1.7 pause-map) is worth bundling. Not mechanical.
- **Dim 9 (Domain Accuracy, 9 not 10) — volatile leaf numbers are re-grounded, not static.** The skill
  deliberately tells the model to re-ground latest-patch numbers / GA dates / "fixed in vX" via `gh` (House
  Rule #2), so it cannot read as a frozen authoritative reference doc (the rubric's 10). This is correct design,
  not a defect — the cap is inherent and should not be "fixed."
- **Dim 4 (Actionability, 8 per blind) — version-targeting defers to `gh`-grounding.** A few steps (pick the
  target patch, confirm latest GA) intentionally defer to live `gh` grounding rather than hardcoding volatile
  versions. Correct per House Rule #2; means the skill alone isn't 100% turnkey. Not fixable without violating
  the anti-fabrication rule.

## Resolved this pass (2026-06-02)

- **Dim 3 (Writing Style) 7 → 9** — converted 16 second-person (`you`/`your`) occurrences across the reference
  files to imperative/declarative (controlled-flow 6, guest-rke2 4, external-rancher 1, version-ladder 2,
  landmines 1, per-hop 1). One verbatim doc quote (`"you must upgrade Rancher…"` in external-rancher-coupling.md)
  left intact as a source citation. SKILL.md body was already 0 second-person.
- **Dim 2 (Progressive Disclosure) 8 → 9** — added a Contents/TOC to `guest-rke2-survivability.md` (157 lines);
  both >100-line references now have one (controlled-flow already did).
- **Dim 6 (Simplicity) 7 → 8** — trimmed the three SKILL.md house rules (Rancher-leads, structural-safety,
  no-downgrade) that restated the load-bearing facts down to crisp pointers (`fact 2`, `facts 3–4`, `fact 5`),
  keeping only their incremental content. Addressed the baseline blind agent's top simplicity finding.
- **Freshen (2026-06-02)** — re-probed the most volatile claim: `gh release list -R harvester/harvester`
  confirms **v1.8.0 still latest GA, no 1.9.0 GA, prerelease flags unchanged**. All sources 1–2 days old → no
  staleness cap; no content mutations needed. Stamped the releases ledger row.

### Tried-and-discarded this pass (ceiling evidence)
- **Simplification (iter 4):** moving the inline pre-flight gate list fully into the reference left a hollow
  "Pre-flight gates" heading and removed the run-every-hop at-a-glance checklist — net D6 +1 but D4/D5 −1.
  Reverted: the inline quick-ref + full-table-in-reference is correctly-applied Pattern 2.1, not redundancy.
- **Frontmatter (iter 5):** evaluated `allowed-tools` (would constrain this advisory skill's diverse
  Read/Grep/Bash work; peer `rancher-upgrade` omits it), `effort: high` (speculative; forces max reasoning on
  every trigger incl. trivial version questions), `disable-model-invocation`/`user-invocable:false` (wrong —
  must auto-trigger), `paths`/`context:fork` (N/A). None improves the rubric; not applied.

Self-score 84 → ~89; baseline blind 86. Stop: **ceiling mapped** (2 discards across 2 categories). Remaining
headroom (Dim 7 no-scripts, Dim 9 volatile-leaves, Dim 4 version-deferral) is structural-by-design — changing
it would make the skill worse, not better.
