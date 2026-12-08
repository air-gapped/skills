# gpu-host-tuning — improvement backlog

Carries findings across `/skill-improver` runs. Open = work the loop
attempted but couldn't apply atomically; Resolved = mutations the loop
made and the metric registered.

## Resolved — 2026-09-15 (all four carried items; none named an absent thing)

- **Item 1 (Supermicro / HPE chassis coverage) — FIXED, and not the way the item
  proposed.** The entry offered either authoring `smc-*.md` / `hpe-*.md` (needs
  vendor BIOS-menu access — a genuine blocker) or trimming the description to
  "Dell BIOS guidance" only. **Option (b) would have deleted real coverage:**
  `tuned-profiles.md` already carries Supermicro's "Maximum Performance" BIOS
  preset equivalence and HPE's iLO "OS Control" vs "Static High" power-mode
  guidance. The defect was never missing content, it was the description
  implying *parity* with Dell. Now precise: per-chassis Dell references, plus
  Supermicro/HPE BIOS-preset and iLO pointers. Keeps triggering on all three
  vendors, promises only what exists. The chassis files stay genuinely blocked
  on hardware access and are not re-filed — nothing is missing that this skill
  can supply.
- **Item 3 (`--bench` torch caveat) — DONE.** Its own text said "atomic enough
  but cosmetic — bumped to backlog for reviewer attention", which is not a
  blocker; it is a one-line edit that was filed instead of made. The Quick start
  now says torch usually lives in the serving container rather than on the host,
  and that `collect.sh` skips the bench when torch is absent.
- **Item 2 (`bringup-recipe.md` compression) — DROPPED.** Its stated concern was
  the "strict workflow scaffolding" cap, and the entry itself notes the cap does
  **not** trigger because the file lives in `references/`. Reference files cost
  nothing until something reads them, so 322 lines of procedural detail are in
  exactly the right place. The proposed unblock — "measure whether the full
  recipe is referenced often enough" — is not a measurement anyone can run.
  There is no defect here to fix.
- **Item 4 (2nd-person slips in 5 reference files) — DROPPED.** Same shape as the
  one dropped from `argo-cd-apps` this pass: the blocker was "diminishing
  returns", a judgement. Making it — the remaining slips are in BIOS tables and
  shell comments where `"# adjust to your HCAs"` is idiomatic, and converting
  them fights the convention. Not worth the churn.

## Resolved — 2026-12-07 (improve)

Six keeps, no discards; stopped at the pass's six-iteration cap, so no
ceiling was mapped. SKILL.md 113 -> 132 lines.

- Tune mode: four-step procedure with an exhaustive done condition.
- `## Never`: seven prohibitions for the risky levers, pointing at the
  references that hold the detail.
- Contents lists on the seven reference files over 100 lines.
- Snapshot section table folded into one sentence (the decoder covers it).
- Tune done condition carries the 80% / 70% H2D threshold.
- session-findings: a dangling home-directory path and a machine name removed.

## Open

_None._ Nothing here is waiting on an absent ruling, credential, release, or
measurement nobody can run.

## Resolved — 2026-07-21 (freshen)

Probed 16 refs. Three drifted, five re-verified fresh, one produced a
correction to a claim about the *world* rather than about a version.

- **`nccl-tests` 2.18.3 → 2.19.6** (HEAD 2026-07-09). The repo publishes no
  tags or releases at all — the version is a `#define` in `src/common.h`,
  bumped four times between 2026-07-02 and 2026-07-09. Row now says so, so a
  future pass stops looking for a tag to pin.
- **`gpu-burn` HEAD 2025-11-04 → 2026-05-31** (a Windows build tidy-up; the
  CUDA 13+ support the row cared about still dates to 2025-11-04, and the row
  now separates the two facts).
- **DGX TuneD row scope text corrected.** The page (last updated 2026-07-15)
  lists `dgx-a800-*` and six `nvidia-*` common profiles that the row omitted —
  `tuned-profiles.md` had them all along, so this was a sources.md-only
  understatement, not a skill error. No Rubin/Vera profiles yet.
- **SLES 16.0 is GA and has no tuning guide.** `documentation.suse.com/sles/`
  now 301s to `/sles/16.0/`, which would tempt a future freshen to "upgrade"
  the 15-SP7 TuneD citation. It cannot: `16.0/.../cha-tuning-tuned.html` and
  `book-tuning.html` are both 404, and 15-SP8 does not exist. Recorded in the
  row and in `tuned-profiles.md` §Sources, with the `man tuned-adm` fallback
  for operators actually on 16.0.
- **`nvbandwidth` v0.9 still latest** (2026-04-08) — fresh, re-stamped.
- **All five NVIDIA BaseOS repo rows fresh**, counts unchanged: jammy
  `Release` still dated 2026-04-03, noble still 8 `dgx` metapackages
  (Hopper+ *still* gated, 2.5 months on), EL 10 repomd revision untouched
  since 2025-11-12.
- **Counting trap documented.** `Packages.gz` holds one stanza per version,
  so `grep -c '^Package:'` reads 33 where noble has 8 packages (`dgx-repo`
  appears 11 times). The section header now mandates `sort -u` — without it
  the next pass "discovers" a 4× package-count increase that never happened.

Not probed this pass: the eight Dell/Intel/NVIDIA-SPA rows behind anti-bot
walls (403 / SPA-only), unchanged since authoring and still marked
`unverifiable` per the file's stated methodology.

## Resolved — 2026-05-28

Run: 2026-05-28 — 1 keep (currency precision), 1 freshen stamp. Self 85 → 86/100.

- **Iter 1 (KEEP, Dim 5/9):** `probe-interpretation.md:87` — refined the
  `amd_pstate.status = active or guided (kernel 6.3+)` parenthetical. The old
  wording attached `6.3+` to `active`, implying active/EPP needs 6.3, which is
  wrong: the base `amd_pstate` driver shipped in 5.17, `active` (EPP) landed in
  6.1, `guided` and default-on arrived in 6.3. New text states each milestone
  precisely. (`recommended-tunings.md:71` says "guided EPP mode (kernel 6.3+)"
  which is correct — left unchanged.)
- **Freshen (sources.md:17):** re-confirmed `github.com/NVIDIA/nvbandwidth` is
  the NVIDIA-recommended bandwidth tool today; stamped Last verified 2026-05-28
  and added the cuda-samples `bandwidthTest` removal (v13.0) context to Notes.

### Recon/layout mismatch note (2026-05-28)

The RECON for this pass was generated against an imagined reference-file layout
(`verification-and-benchmarks.md`, `cpu-governor-and-pstate.md`,
`nccl-and-fabric.md`) that does NOT exist in this skill. Its headline
hypotheses were already satisfied by the real files and required no action:
- "swap bandwidthTest → nvbandwidth": already done — the skill uses
  `nvbandwidth` everywhere (`bringup-recipe.md:116-128`, `collect.sh:461-468`,
  `sources.md:17`); no `bandwidthTest`/`cuda-samples`/`demo_suite` reference
  exists anywhere in the skill.
- "fix amd_pstate=active >=5.17 gate": the skill never claimed `>=5.17`; it said
  `(kernel 6.3+)`. Addressed precisely in Iter 1 above.
- "add nvbandwidth source row" / "add 8xH100 busbw citation": both already
  present (`sources.md:17`; `bringup-recipe.md:143` cites Cisco/NVIDIA MLPerf
  for ~480 GB/s on H200 8×, `:130` cites Together.ai for H100 ~389 GB/s).
Future passes: ground hypotheses against the actual `references/` listing, not
the recon's assumed filenames.

---

Run: 2026-05-04 — 9 keeps, 1 discard, score 74 → 85/100 (self), 80 → 96/100 (blind).

- **Iter 1:** Split `description` (1079 chars, **violated 1024-char Agent
  Skills hard cap** — `skills-ref validate` would reject) into compliant
  `description` (548c) + `when_to_use` (535c). Cleared the Dim 9 hard-fail
  cap (3) and lifted Dim 1 listing scannability.
- **Iter 2:** Created `references/sources.md` with 17 dated entries,
  probing 8 URLs live (3 GitHub repos, NVIDIA DGX TuneD docs, SLES TuneD
  docs, Dell XE9780L product page, StorageReview, Dell XE9780 PDF) and
  marking 4 anti-bot-walled URLs as live-but-unverifiable. Lifted Dim 9
  staleness cap (was 6 from absence) to no cap (oldest 2026-05-04).
- **Iter 3-4:** Replaced `/tmp/gpu-host-tuning/scripts/collect.sh` and
  `./collect.sh` paths with `./scripts/collect.sh` in `bringup-recipe.md`.
  Resolved Quick-start vs bringup-recipe path inconsistency.
- **Iter 5:** Replaced 2nd-person table header `| You want to | Read |`
  with `| Goal | Read |` in SKILL.md (only 2nd-person slip in SKILL.md
  body).
- **Iter 6:** 6 prose 2nd-person → imperative conversions in
  `recommended-tunings.md` (worst offender, 11 hits → 5 acceptable
  shell-comment slips remaining).
- **Iter 7:** 4 prose 2nd-person → imperative conversions in
  `probe-interpretation.md`.
- **Iter 8:** Quick-start install-location agnostic — replaced absolute
  path `cd ~/.claude/skills/gpu-host-tuning` with comment naming both
  personal and project-install paths.
- **Iter 9:** Added 14-line section TOC to top of `recommended-tunings.md`
  (576 lines). Lifted Dim 2 partial-read previews.
- **Iter 10 (DISCARD):** Tried removing the "Three modes: Audit / Bench /
  Tune" preamble in SKILL.md as redundant with the later table.
  Discarded — the preamble is glance-level orientation that the table
  doesn't substitute (table maps modes to scripts; preamble defines what
  the modes ARE). Score stayed at 85; cold rescore confirmed Dim 6 didn't
  lift +1 and Dim 4 risked a fraction-point drop. Ceiling evidence:
  pure-deletion simplicity moves no longer pay back at this score level.
