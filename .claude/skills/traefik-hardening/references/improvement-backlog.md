# Improvement backlog — traefik-hardening

## Resolved — 2026-09-15 (a deliberate choice was filed as an open defect)

- **JWT-plugin version placeholder — CLOSED, decided, not blocked.** The entry
  says `identity-keying.md` "**intentionally** does not pin a version (operator
  picks the plugin and pins at install)" and then argues that making it concrete
  would mean hardcoding a number that goes stale. That is the current behaviour
  being correct, described as though it were a gap. An Open item whose own text
  argues against acting on it is a decision already made.
- Re-open only if the skill ever settles on one specific plugin, at which point
  pinning becomes meaningful rather than arbitrary.

## Resolved — 2026-09-15 (the advisory feed was load-bearing and unsourced)

- **`sources.md` had no advisory row.** All 15 rows were documentation links, all
  dated 2026-07-22, while the skill's patch floor and its two criticals came from
  the advisory feed. A source that decides a load-bearing claim has to be in the
  index or nothing re-probes it.
- Consequence beyond the missing row: the fleet lag sweep reads the oldest row
  when a skill has no `Freshened:` stamp, so this skill reported as 16 advisories
  behind with two criticals **after** those 16 had already been applied. The
  investigation was repeated from scratch. Marking that proxy is fixed in
  `skill-improver/scripts/advisory-lag.py`; the missing row is fixed here.
- **Traefik ships advisories faster than its docs change** — 30 in 2026, 16 in
  the seven weeks after the doc rows were last checked. A row-date tracking
  documentation does not move when the thing that matters does, so the header now
  says to re-probe the advisory row every pass regardless of what else looks
  stale.
- Re-verified 2026-09-15: latest stable **v3.7.13** (2026-09-04), legacy
  **v2.11.57** (2026-09-04). GHSA-5w68-77r2-r64c (`digestAuth` complete auth
  bypass, no CVE assigned) and GHSA-qqjf-53cj-pwvv / CVE-2026-88007 (HTTP/3
  backend NTLM reuse) are the two 2026 criticals. All five 2026-09-07 advisories
  cap at `<= v3.7.12`, so v3.7.13 clears them — it shipped three days before they
  were published.

## Open

_None._

## Resolved this pass (2026-12-07)

Blind 79 → 79; comparators 3/3 IMPROVED (all three cite the Buffering correction); stopped at the 6-iteration cap, 2 discards.
- Buffering on SSE routes: the middleware always buffers the response; `disableResponseBuffer` (v3.8+) is the only opt-out. SKILL.md step 5, quick map, middleware-primitives, known-products, eval case 5 assertions corrected.
- Patch-first section: narration and tallies cut; floor, criticals and advisory classes kept.
- sources.md: one `Freshened:` stamp; the 2026-09-15 paragraph relabelled as the previous pass.
- Outcome evals of this skill need scratch copies of both versions with `disable-model-invocation` removed: with the flag set, the eval harness cannot load the skill and the with arm answers from the bare model.

## Discard guards

- Discard (2026-12-07): replacing "How to use this skill" with an exhaustive "Done when" checklist (version read, per-path router, key/period/topology per limit, verify probes, named owners). Cases 00 and 06 scored 1.00 with both texts; the checklist added 8 lines for no measured gain. Re-propose only with an eval case that the old text fails on completeness.
- Discard (2026-12-07): switching the identity-keying.md JWT-plugin install example from catalog `experimental.plugins` to `localPlugins`. Case 01 moved 0.89 → 0.94 on one vote with no answer moment: old-text answers already used `localPlugins` for the JWT plugin via air-gapped-plugins.md. Re-propose only if an answer installs a plugin in catalog mode on an air-gapped prompt.

## Decided — 2026-10-27

- **No floor cut (2026-12-11).** Haiku states 3 of 20 extracted claims bare and
  does not know 16. The known facts are one-liners inside steps;
  nothing standalone to cut.

- **Dim 6 topology-caveat repetition across 4 files — KEEP, not a duplicate.**
  `deployment.md` already holds the canonical treatment (counting-trap section
  with the check command); every other mention is a one- or two-line consequence
  in a different role: SKILL.md decision step 4 (the branch to take), the quick
  map (the per-middleware gotcha), the cannot-do list (where the cap must move),
  `middleware-primitives.md` (the `amount` sizing rule next to the config), and
  the dated known-products instance facts. References load independently, so an
  agent that reads only `middleware-primitives.md` must still meet the caveat.
  Classified `INTENTIONAL_DETAIL` / `RELATED_BUT_DISTINCT`; cutting to pointers
  would save under 10 lines and lose the per-context action. Re-open only if a
  mention grows past two lines or starts restating the check command.

## Resolved — 2026-09-15 (the frontmatter already fits)

- **Dim 1 listing-cutoff item closed: nothing is truncated.** The entry described a
  combined `description` + `when_to_use` of ~1,934 chars with the JA3/air-gap phrases
  and the "choose where to cap" clause pushed past the 1,536 cutoff, and called for an
  author decision about which triggers to sacrifice. Measured today with
  `skill-improver/scripts/frontmatter-lengths.py`: **1,517 chars, overrun 0** — 19
  under the cap, with both named phrases present and inside the boundary.
- **The decision it asked for was never needed.** Some later pass trimmed the
  frontmatter under the cap without closing the item, so it survived as a question
  about a trade-off that had already stopped existing.

## Resolved — 2026-09-15 (freshen to v3.7.13)

- **The skill was 16 security advisories behind, two of them critical.** Traefik
  published **30 advisories in 2026**, and 16 of those landed after this skill's
  2026-07-22 verification date. The two criticals are **GHSA-5w68-77r2-r64c**,
  a *complete authentication bypass in the `digestAuth` middleware*
  (2026-08-21), and **GHSA-qqjf-53cj-pwvv**, HTTP/3 backend NTLM connection
  reuse (2026-09-07). A new "patch first, tune second" section leads the skill,
  because several of this year's advisories are auth bypasses **in the very
  middlewares this skill configures** — tuning an unpatched build is wasted
  effort. The recurring classes are named: path normalization defeating
  route-scoped auth, TLS-option confusion bypassing mTLS, and Kubernetes
  cross-namespace reference checks failing open.
- **`aliasHeadersStrategy` (v3.7.12) is now documented as a control, not a
  default.** It deprecates `underscoreHeadersStrategy`, and the widening matters:
  underscores were one case, but HTTP permits thirteen other characters that can
  each alias a header a middleware trusts. That is the mechanism behind the
  ForwardAuth dot-form and BasicAuth/DigestAuth underscore spoofing advisories.
  Traefik logs a startup warning for every entry point that leaves it unset.
- **Two v3.7.13 breaking changes recorded**: `Upgrade: h2c` / `HTTP2-Settings`
  headers are no longer forwarded, and a rootless request target is rejected
  with 400 with no configuration option.

### Checked and found CORRECT — do not "fix" these

- **Redis-backed `RateLimit` at v3.4+ is real and open-source.** A doc-page
  fetch returned an empty shell and appeared to show zero Redis mentions, which
  would have suggested the feature was commercial-only. The source settles it:
  `pkg/middlewares/ratelimiter/redis_limiter.go` is present at tag **v3.4.0** and
  absent at **v3.3.0**, so the skill's version gate is exactly right. The
  near-miss is the lesson — an empty fetch is not evidence of absence.
- **`RateLimit` and `InFlightReq` remain per-instance in open-source Traefik.**
  The skill's single-leader-versus-fan-out caveat still holds; nothing in the
  2026-07-01 onward window changed it. Traefik Hub's "Distributed RateLimit" is
  a separate commercial middleware and is now called out by name so the two do
  not get conflated.

## Resolved this pass — 2026-07-22 (baseline 75/76 → 88)

- Dim 9 hard-fail: `description` was 1,671 chars (> 1,024 spec cap) → rebalanced to 842, triggers moved to `when_to_use` (iter 1).
- Dim 9 staleness: added `references/sources.md` with per-row `Last verified: 2026-07-22` stamps → cap lifted (iter 2).
- Dim 3: eliminated all second-person across SKILL.md + references, including 2 capitalized "You" a case-sensitive grep missed (iters 3, 4, 10).
- Dim 6: de-duplicated the period-default / streaming / per-pod gotchas (already in the quick-map) so Load-bearing = cross-cutting traps only (iter 5).
- Dim 4: added a "Verify the limits actually fire" section (curl concurrency/rate probes, fairness + false-positive checks, the 429-metric alert) — the skill previously had no validation step (iter 9).
- Dim 1: split description/when_to_use and reordered so symptoms + the "Do NOT" negative guard fall within the 1,536 listing cutoff (iters 1, 11).
- Discards (ceiling-mapping): iter 7 (trim when_to_use to fit 1,536 — stays over while losing coverage); iter 8 (remove "How to use" section — carried a unique product-quarantine instruction, wash/loss).
