# Sources — Autoresearch Ecosystem

Freshened: 2026-10-27 — every row probed; nine figures or quotes realigned with their sources, two release bumps, two moved URLs, four branch pins and two Claude Code runtime changes (search refill, turn-scoped `allowed-tools`) applied.

URLs backing the autoresearch skill's ecosystem reference. Freshen Mode reads
this file, probes each row, and writes the `Freshened:` header stamp, which
Dim 9 of the quality rubric reads first. Per-row `Last verified` dates are legacy.

## Table of Contents

The freshen record runs first and the source tables follow it, so a partial read
of this file reaches probe history before it reaches a single URL. Jump to
[Canonical](#canonical) for the index itself.

- [Convention](#convention): column meanings · the sources.md / ecosystem.md split
- Freshen record: [2026-08-20](#most-recent-freshen-pass-2026-08-20) · [2026-07-24](#prior-pass-2026-07-24) · [2026-07-21](#prior-pass-2026-07-21) · [2026-06-09](#prior-pass-2026-06-09) · [2026-05-28](#prior-pass-2026-05-28) · [2026-04-19](#prior-pass-2026-04-19)
- Source tables: [Canonical](#canonical) · [Beyond Hill-Climbing](#beyond-hill-climbing) · [Meta / Self-Improving Agents](#meta--self-improving-agents) · [Swarm / Distributed](#swarm--distributed) · [Claude Code Specific](#claude-code-specific) · [Claude Code Runtime](#claude-code-runtime) · [Research Patterns](#research-patterns) · [Reward Hacking & Safety](#reward-hacking--safety) · [Benchmarks for the Loop Itself](#benchmarks-for-the-loop-itself) · [Mechanisms Worth Borrowing](#mechanisms-worth-borrowing) · [Eval-Driven Development](#eval-driven-development) · [Curated Lists](#curated-lists) · [Production Results](#production-results)
- [Search Queries for Future Research](#search-queries-for-future-research)

## Convention

Columns: `Source`, `URL`, `What it contains`, `Last verified` (YYYY-MM-DD),
`Pinned` (version or git ref, optional). Mark rows to skip with
`<!-- ignore-freshen -->` at the end.

`What it contains` says what the artifact **is**, in a phrase, plus anything a
probe needs: version, dormancy, renames and redirects, status changes, why a
pin was chosen. Findings, metrics, author names and why-it-matters-here belong
in `ecosystem.md` and must not be restated here — two copies drift, and this
file is the one that gets rewritten every freshen pass.

## Most recent freshen pass: 2026-08-20

Discovery pass — "what does the landscape look like in August 2026", plus a full
re-probe of every row. All 22 previously-tracked rows verified live; no dead
links.

### Notable findings (freshen pass 2026-08-20)

- **STORM has a successor by lineage, and it is not a replacement.**
  `stanford-oval/DataSTORM` (created 2026-08-06, pushed 2026-08-19, 1 star) is
  built on STORM's `knowledge_storm/` package by the same lab and implements
  arXiv:2604.06474 — but it reframes deep research over **structured databases**,
  not general prose topics. Stanford OVAL has still never declared STORM
  end-of-life; the repo is dormant (last push 2025-09-30, v1.1.0 from
  2025-01-23) but **not archived**. Mode 2's premise is unchanged: the pattern
  is what it borrows, and the pattern has not rotted.
- **deer-flow no longer belongs on the STORM-alternatives list.** Its v2.0.0
  (2026-06-25) is a ground-up rewrite into a general persistent-agent harness;
  the STORM-shaped report pipeline survives only on the frozen `main-1.x`
  branch. The repo is extremely active (80k stars, pushed daily) — which is
  exactly why a liveness probe could not have caught this. **Scope drift, not
  link drift**: the second time in three passes that the failure was semantic.
- **Verification is the mechanism upgrade of 2026.** Four independent papers
  (2601.15808, 2607.21461, 2605.29861, 2602.13855) converge on making
  verification a separate stage rather than folding it into synthesis, with a
  rubric-guided verifier measured 12-48% F1 over LLM-as-judge. Mode 2 had no
  such stage. Added as step 5, "Audit", with the checklist in
  `deep-research.md` §"Audit Pass".
- **Greedy hill climbing survives contact with 2026's evidence — conditionally.**
  2603.27415 defends it directly; 2605.13874 and 2607.02807 show population and
  swarm methods beating single-path greedy on long runs; 2605.17373 reconciles
  them — density of remaining improvements decides, and *strategy switching on
  stagnation* beat every fixed strategy. Mode 1's plateau rule now widens the
  search rather than only rotating category.
- **The confidence cliff is real and cheap to fix.** 2607.27687 measures a
  judge's selective accuracy collapsing 82.8% -> 56.9% as kept changes
  accumulate, restored to 83.5% by comparing candidates before execution against
  similar past attempts. HYPOTHESIZE now sketches 2-3 candidates against
  results.tsv instead of committing to the first.
- **Reward hacking has a base rate now:** 16% of environments across five
  benchmarks were hackable from the task description alone (2606.08960), and
  2607.24300 names the verifier-deployment gap — self-scored improvement staying
  near-perfect while real performance degrades. Both are independent support for
  the anomaly check and the read-only truth layer.
- **DSPy's flagship optimizer moved** from MIPROv2 to GEPA. Content drift behind
  a live URL — the row said "MIPROv2, state of the art", which is no longer how
  DSPy positions it.
- **SkyPilot's blog domain rebranded** `blog.skypilot.co` -> `skypilot.ai/blog`.
  Old URL 301s, content unchanged.
- **Shopify Liquid PR #2056 is still open, not merged** (93 commits, 53% faster
  parse+render). The measured win is real; upstream acceptance is not, and the
  row now says so.
- **karpathy/autoresearch remains dormant** (no push since 2026-03-26; 91,968 -> 94,232 -> **95,887** stars). **The "no fork has become a de-facto successor" claim needs its number replaced: the top fork is `miolini/autoresearch-macos` at 2,387 stars** (2026-09-15), not 327 — roughly 7x, with `jsegov/autoresearch-win-rtx` at 725 behind it. Still well short of the 95,887-star parent, so no fork has displaced it, but the gap is closing faster than the old figure suggested and the platform-port forks are where the activity is. Papers now cite "the AutoResearch baseline" as a fixed
  reference point for greedy single-path search rather than a moving target.
- **Two smaller drifts, both cosmetic so far.** `WecoAI/aideml` is now described
  by its own repo as "the research Weco grew out of" — repositioned as the OSS
  root of a commercial product rather than a standalone artifact; the tree-search
  and MLE-Bench claims are unaffected. `SakanaAI/AI-Scientist-v2` has not been
  pushed since 2025-12-19, the quietest row in the file after STORM itself.
- **The Karpathy X row was verifiable this time.** X returns HTTP 402 to a
  direct fetch, but the post was read through an alternate reader and all three
  elements of the *Leverage* note the row claims are present verbatim. Worth
  recording as method: an X row is not unverifiable, it is unverifiable *by
  WebFetch*.
- **Explicitly not settled**, and not to be cited as if it were: no 2026 work
  revises STORM's guidance on the optimal *number* of perspectives, and nothing
  benchmarks parallel-perspective decomposition head-to-head against sequential
  refinement on the same tasks.

### Prior pass: 2026-07-24

Discovery-oriented pass — the question was "what has appeared beyond Karpathy and
STORM", not "are the links alive". Probed the curated lists for new entries, the
arXiv benchmark literature, and the Mode 2 alternatives.

### Notable findings (freshen pass 2026-07-24)

- **First real drift in four passes — and liveness probes could not see it.**
  `alvinreal/awesome-autoresearch` was transferred to
  **`webfuse-com/awesome-autoresearch`**. GitHub redirects the old URL, so
  `archived=false` + HTTP 200 both pass while the canonical owner is wrong. This
  is exactly the failure the 2026-07-21 method note predicted. **Probe
  `full_name` in the API response, not the HTTP status.** The list has also grown
  from ~60 to 100+ entries.
- **Three benchmarks now measure what Mode 1 does** — none existed in the skill
  before. PERFOPT-Bench (2026-07-08) is the important one: it finds that the
  *harness*, not just the model, changes per-task speedup, that large gains are
  frequently shortcut exploitation (independent support for the anomaly check),
  and that carrying summaries across sessions unlocks further gains.
- **STORM's dormancy now has live competition — but one of the three competitors has since been archived.** `bytedance/deer-flow` (pushed on the probe date) and `gpt-researcher` are active; **`langchain-ai/open_deep_research` was archived 2026-08-10** and is no longer a live alternative to point anyone at. STORM last pushed 2025-09-30. The *pattern* Mode 2 borrows still holds;
  the codebase is the part that has been overtaken.
- **Four descendants contribute mechanisms rather than ports** — `goal-md`
  (construct the fitness function first), `autoautoresearch` (novelty injection to
  escape stalls), `autoresearch-engram` (cross-session memory), `EvoSkill`
  (evolve skills from failed trajectories). Recorded under "Mechanisms Worth
  Borrowing" rather than scattered into the port lists.
- **The practice has an event circuit now:** Ralphthon@ICML 2026 (Seoul,
  2026-07-05) was the fifth such hackathon after San Francisco, Singapore, and
  Busan, themed "Can AI automate research?". Context for the
  dormant-repo/spreading-practice split, not a correctness claim.
- **karpathy/autoresearch:** still dormant (no push since 2026-03-26), stars
  91,664 → 91,968. The plateau in star growth is itself new — the six-week
  surge reported on 2026-07-21 has flattened.

### Prior pass: 2026-07-21

Probed all 16 ecosystem repos via `gh api` (pushed_at / archived / stars), the
tracked Shopify Liquid PR, and every non-GitHub URL by HTTP status.

### Notable findings (freshen pass 2026-07-21)

- **No drift, deprecations, or broken links — again.** All **16** repos alive
  and unarchived; all **9** non-GitHub URLs return **200** (including
  pjhoberman.com, which rate-limited a curl on the prior pass). Shopify Liquid
  **PR #2056 still OPEN** (last updated 2026-04-13 — three months quiet);
  claims unchanged. Third consecutive clean pass.
- **Two dormancy signals worth recording — the ecosystem is not uniformly
  active:**
  - **stanford-oval/storm** — v1.1.0 is from **2025-01-23 (~18 months)** and the
    repo last pushed **2025-09-30 (~10 months)**. The v1.1.0 pin has been
    "stable" across three passes, but that is quietness, not maintenance.
    Annotated in `ecosystem.md`: Mode 2 borrows the *pattern*, which doesn't
    rot — treat the codebase as reference, not a tracked dependency.
  - **SakanaAI/AI-Scientist-v2** — last push **2025-12-19 (~7 months)**.
- **karpathy/autoresearch: dormant repo, still-climbing adoption.** No pushes
  since **2026-03-26** (~4 months), yet stars went **85,764 → 91,664** in the
  six weeks since the last pass. Worth separating explicitly, since this
  skill's whole methodology derives from that repo: the *source* is static
  while the *practice* is spreading. Dormancy here is not a deprecation signal.
  (Consistent with backlog B2 — star counts stay out of the body; recorded here
  as a trend observation only.)
- **Most active:** `gepa-ai/gepa` (pushed **2026-07-21**, i.e. the probe date),
  `frankbria/ralph-claude-code` (2026-07-18, now 9.5k stars),
  `SakanaAI/ShinkaEvolve` (07-17), `alvinreal/awesome-autoresearch` (07-16),
  `WecoAI/aideml` (07-15).

### Prior pass: 2026-06-09

Probed via `gh api` (repo liveness, archived flag, pushed_at) and batch HTTP
status checks on all non-GitHub rows older than 30 days.

### Notable findings (freshen pass 2026-06-09)

- **No drift, deprecations, or broken links.** All 9 probed repos alive and
  unarchived; all 10 probed URLs return 200 (pjhoberman.com rate-limited curl
  with 429 but confirmed alive via WebFetch). Shopify Liquid PR #2056 still
  OPEN, claims unchanged.
- **karpathy/autoresearch:** no pushes since 2026-03-26 — dormant but healthy.
  Stars drifted again 83,919 → **85,764**; still not mutated in sources.md
  (not a correctness claim), but the standalone star-count sentences in
  `ecosystem.md` were deleted this pass (backlog B2) — they rot every pass
  and carry no correctness weight.
- **Not re-probed** (stamped 2026-05-28, 12 days old): Karpathy X post
  (browser-only), stanford-oval/storm (v1.1.0 pin), dzhng/deep-research,
  gepa, aideml, ShinkaEvolve, HGM, alvinreal/awesome-autoresearch.

### Prior pass: 2026-05-28

Probed via `gh api` (releases, trees, commits) and the Chrome browser agent
(x.com, which `gh`/`WebFetch` cannot reach).

### Notable findings (freshen pass 2026-05-28)

- **No version drift, deprecations, or broken links.** Every probed repo is
  alive and unarchived; no pinned version contradicted.
- **karpathy/autoresearch:** three-file architecture verified in the live
  tree (`prepare.py`, `train.py`, `program.md` all present). No commits
  since the last pass; healthy. Star count drifted 74,359 → **83,919** —
  still not mutated (not a correctness claim).
- **stanford-oval/storm:** latest release still **v1.1.0** (2025-01-23).
  v1.1.0 pin remains correct.
- **NEW primary source — Karpathy's Jan 2026 "notes from claude coding" X
  post.** Added below under Canonical. Its *Leverage* paragraph is the
  author's own articulation of this skill's thesis: "give it success
  criteria and watch it go," write the naive-correct version first then
  optimize while preserving correctness, shift imperative → declarative to
  loop longer. Also the source the 160K-star `andrej-karpathy-skills`
  repo derives from. Verified live via browser 2026-05-28.
- **Ecosystem repos spot-checked alive:** gepa-ai/gepa (pushed 2026-05-28,
  very active), WecoAI/aideml, SakanaAI/ShinkaEvolve, metauto-ai/HGM,
  dzhng/deep-research (~19K stars), alvinreal/awesome-autoresearch.

### Prior pass: 2026-04-19

Initial sources.md generated by `freshen autoresearch`. Refs extracted from
`references/ecosystem.md`. No drift/deprecations; all URLs alive.

## Canonical

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| karpathy/autoresearch | https://github.com/karpathy/autoresearch | Original 630-line autoresearch implementation | 2026-10-27 | master |
| karpathy/autoresearch program.md | https://github.com/karpathy/autoresearch/blob/master/program.md | Agent instruction file | 2026-10-27 | master |
| Karpathy: "notes from claude coding" (X) | https://x.com/karpathy/status/2015883857489522876 | Post that this skill's thesis derives from | 2026-10-27 | 2026-01-26 |
| andrej-karpathy-skills | https://github.com/multica-ai/andrej-karpathy-skills | CLAUDE.md derived from the post above. Moved from `forrestchang/`; old path redirects, so probe `nameWithOwner` | 2026-10-27 | main |

## Beyond Hill-Climbing

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| WecoAI/aideml | https://github.com/WecoAI/aideml | Tree search in code space (arXiv:2502.13138). Now positioned as the OSS research root of the commercial Weco product | 2026-10-27 | main |
| gepa-ai/gepa | https://github.com/gepa-ai/gepa | Pareto-aware evolutionary search (ICLR 2026 Oral) | 2026-10-27 | main |
| SakanaAI/ShinkaEvolve | https://github.com/SakanaAI/ShinkaEvolve | Island evolution with UCB bandit model selection | 2026-10-27 | main |
| OpenEvolve | https://huggingface.co/blog/codelion/openevolve | Open-source population-based evolution | 2026-10-27 | — |
| Greedy Is a Strong Default | https://arxiv.org/abs/2603.27415 | Greedy hill climbing with early stopping vs costlier search strategies | 2026-10-27 | 2026-03-28 |
| FML-bench | https://arxiv.org/abs/2605.17373 | Greedy vs tree search read through search dynamics; strategy-switching on stagnation | 2026-10-27 | 2026-05-17 |
| GEAR | https://arxiv.org/abs/2605.13874 | Genetic/population search vs single-path greedy | 2026-10-27 | 2026-05-08 |
| SwarmResearch | https://arxiv.org/abs/2607.02807 | Coordinator plus branch-isolated parallel agents vs one long-running optimizer | 2026-10-27 | 2026-07-02 |

## Meta / Self-Improving Agents

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| facebookresearch/HyperAgents | https://github.com/facebookresearch/HyperAgents | Recursive self-improvement; meta-agent modifies task agents and itself | 2026-10-27 | main |
| metauto-ai/HGM | https://github.com/metauto-ai/HGM | Huxley-Godel Machine; ICLR 2026 Oral | 2026-10-27 | main |
| SakanaAI/AI-Scientist-v2 | https://github.com/SakanaAI/AI-Scientist-v2 | Full scientific discovery loop; agentic tree search. Going quiet — last push 2025-12-19 | 2026-10-27 | main |
| Meta-Harness | https://yoonholee.com/meta-harness/ | Agentic outer-loop reading execution traces | 2026-10-27 | — |

## Swarm / Distributed

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| HKUDS/ClawTeam | https://github.com/HKUDS/ClawTeam | Leader + specialized workers; multi-GPU parallel | 2026-10-27 | main |
| autoresearch-at-home | https://github.com/mutable-state-inc/autoresearch-at-home | Distributed SETI@home-style autoresearch | 2026-10-27 | master |

## Claude Code Specific

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| drivelineresearch/autoresearch-claude-code | https://github.com/drivelineresearch/autoresearch-claude-code | Pure Claude Code skill port. README "Historical result caveat" withdraws the R² result | 2026-10-27 | master |
| armgabrielyan/autoloop | https://github.com/armgabrielyan/autoloop | Agent-agnostic bounded-experiment loop | 2026-10-27 | main |
| frankbria/ralph-claude-code | https://github.com/frankbria/ralph-claude-code | Wrapper with dual-condition exit + circuit breaker | 2026-10-27 | main |

## Claude Code Runtime

Limits and grant semantics SKILL.md acts on (Mode 1 Step 3 permissions, Mode 2 fan-out budget). Not prior art; not in `ecosystem.md`.

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| Claude Code: environment variables | https://code.claude.com/docs/en/env-vars | `CLAUDE_CODE_MAX_WEB_SEARCHES_PER_SESSION` (default 200, raise-only, v2.1.212+), `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` (default 20, v2.1.217+), `CLAUDE_CODE_MAX_SUBAGENTS_PER_SESSION` (removed v2.1.224, now a no-op), `CLAUDE_CODE_WEB_SEARCH_REFILLS_PER_HOUR` (v2.1.290+; default 100 interactive, 0 non-interactive) | 2026-10-27 | 2.1.311 |
| Claude Code: session search limit | https://code.claude.com/docs/en/tools-reference | §"Session search limit": one 200-call WebSearch limit shared by main conversation and subagents; at the limit searches do nothing and Claude is told to continue with what it has; per turn under `-p` and the Agent SDK | 2026-10-27 | 2.1.311 |
| Claude Code: skills, pre-approve tools | https://code.claude.com/docs/en/skills | §"Pre-approve tools for a skill": `allowed-tools` grants only for the invoking turn; the next user message clears it; invoking the skill again re-applies it; it never restricts tools | 2026-10-27 | 2.1.311 |
| Claude Code CHANGELOG | https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md | Where each limit landed: 2.1.212 (search cap), 2.1.217 (concurrency cap), 2.1.224 (total-subagent cap removed), 2.1.290 (interactive search refill replaces the hard 200 end) | 2026-10-27 | 2.1.311 |

## Research Patterns

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| stanford-oval/storm | https://github.com/stanford-oval/storm | STORM/Co-STORM multi-perspective research. Dormant: last push 2025-09-30, v1.1.0 from 2025-01-23 | 2026-10-27 | v1.1.0 |
| dzhng/deep-research | https://github.com/dzhng/deep-research | Minimal recursive depth+breadth implementation | 2026-10-27 | main |
| bytedance/deer-flow | https://github.com/bytedance/deer-flow | **No longer a deep-research report generator.** v2.0.0 (2026-06-25) is a ground-up rewrite into a general persistent-agent harness; the STORM-shaped pipeline survives only on the frozen `main-1.x` branch (still present) | 2026-10-27 | v2.1.0 (2026-09-24); rewrite landed in v2.0.0 |
| assafelovic/gpt-researcher | https://github.com/assafelovic/gpt-researcher | Parallelized plan-and-solve deep research. Default branch is `main`, not `master` | 2026-10-27 | **v3.7.0** (2026-09-26) |
| langchain-ai/open_deep_research | https://github.com/langchain-ai/open_deep_research | **ARCHIVED 2026-08-10 — read-only, no longer developed.** The page still returns 200 and the code is still readable, so only `gh api ... --jq .archived` shows it. LangChain reference deep-research implementation; was continuous off `main`, never had tagged releases | 2026-10-27 | main (frozen) |
| Deep Researcher Reflect Evolve | https://arxiv.org/abs/2601.20843 | Sequential refinement with Global Research Context. The 95.6% sequential-over-parallel figure in its intro is quoted from ref [7] (Sharma & Chopra, "The Sequential Edge"), not measured here | 2026-10-27 | 2026-01-28 |
| stanford-oval/DataSTORM | https://github.com/stanford-oval/DataSTORM | STORM successor by lineage (built on `knowledge_storm/`), scoped to structured-database research. Created 2026-08-06, single-digit stars, no push since 2026-08-19 — new, not established | 2026-10-27 | main |
| DataSTORM paper | https://arxiv.org/abs/2604.06474 | The paper DataSTORM implements | 2026-10-27 | 2026-04-07 |
| AREX | https://arxiv.org/abs/2607.21461 | Evidence-gathering loop plus constraint-wise self-audit | 2026-10-27 | 2026-07-23 |
| Inference-Time Scaling of Verification | https://arxiv.org/abs/2601.15808 | Deep-research failure taxonomy and the rubric-guided DeepVerifier | 2026-10-27 | 2026-01-22 |
| From Fluent to Verifiable | https://arxiv.org/abs/2602.13855 | Auditable Autonomous Research standard | 2026-10-27 | 2026-02-14 |
| Towards Verifiable Multimodal Deep Research (Ptah) | https://arxiv.org/abs/2605.29861 | Plan-research-write with a verifier agent as acceptance gate. NB: "Ptah" is the system name, not the arXiv title | 2026-10-27 | 2026-05-28 |
| DR3-Eval | https://arxiv.org/abs/2604.14683 | Five scoring axes for deep-research reports | 2026-10-27 | 2026-04-16 |
| QUEST | https://arxiv.org/abs/2605.24218 | Open-weight deep-research agent models. Model, not harness | 2026-10-27 | 2026-05-22 |
| OSU-NLP-Group/QUEST | https://github.com/OSU-NLP-Group/QUEST | Code and models for the QUEST paper | 2026-10-27 | main |
| EverMind-AI/Raven | https://github.com/EverMind-AI/Raven | Self-improving harness exposing a `deep_research` tool. Fastest-growing new entrant; watch-only | 2026-10-27 | main |
| lajosdeme/mole | https://github.com/lajosdeme/mole | Deep research with enforced step/token budget and quote-level verification | 2026-10-27 | main |
| LearningCircuit/local-deep-research | https://github.com/LearningCircuit/local-deep-research | Local-first deep research, 10+ search backends | 2026-10-27 | main |

## Reward Hacking & Safety

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| METR: Reward Hacking | https://metr.org/blog/2025-06-05-recent-reward-hacking/ | Reward-hacking incidence in frontier-model runs, per task table (RE-Bench 39/128, HCAST 8/1087) | 2026-10-27 | 2025-06-05 |
| Nick Oak: Tennis XGBoost | https://nickoak.com/posts/tennis-xgboost-autoresearch/ | Reward hacking case study | 2026-10-27 | — |
| Langfuse: Cautionary Tale | https://langfuse.com/blog/2026-03-24-optimizing-ai-skill-with-autoresearch | Score gained by removing an approval gate and untested features | 2026-10-27 | 2026-03-24 |
| Adversarial Hacker-Fixer Loops | https://arxiv.org/abs/2606.08960 | Hackability of benchmark environments and verifier patching | 2026-10-27 | 2026-06-08 |
| Self-Authored Verification Is Unreliable | https://arxiv.org/abs/2607.24300 | The verifier-deployment gap; proposes SEAL, a sealed external verifier | 2026-10-27 | 2026-07-27 |

## Benchmarks for the Loop Itself

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| PERFOPT-Bench | https://arxiv.org/abs/2607.07744 | Coding agents on the full profile→optimize→verify workflow | 2026-10-27 | 2026-07-08 |
| OPT-BENCH | https://arxiv.org/abs/2605.08904 | Iterative self-optimization across ML and NP-hard tasks | 2026-10-27 | 2026-05-09 |
| SEAGym | https://arxiv.org/abs/2606.17546 | Evaluation environment for self-evolving agents (Terminal-Bench 2.0, HLE) | 2026-10-27 | 2026-06-16 |
| PAST-Bench | https://arxiv.org/abs/2608.04003 | Foundations of recursive self-improvement in personal agents | 2026-10-27 | 2026-08-04 |
| Recursive Self-Improvement (survey) | https://arxiv.org/abs/2607.07663 | ~1,250-paper survey building a verification-reliability hierarchy | 2026-10-27 | 2026-07-08 |

## Mechanisms Worth Borrowing

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| jmilinovich/goal-md | https://github.com/jmilinovich/goal-md | GOAL.md pattern — agent constructs the fitness function before optimizing | 2026-10-27 | main |
| ArmanJR-Lab/autoautoresearch | https://github.com/ArmanJR-Lab/autoautoresearch | "Director" injects external novelty into a stalled loop | 2026-10-27 | master |
| tonitangpotato/autoresearch-engram | https://github.com/tonitangpotato/autoresearch-engram | Persistent cross-session memory, frequency-weighted retrieval | 2026-10-27 | `master`. The GitHub default branch is `feat/engram-memory`; those are the only two branches and `main` does not exist |
| sentient-agi/EvoSkill | https://github.com/sentient-agi/EvoSkill | Evolves reusable skills from failed trajectories; Claude Code / Codex / OpenCode / OpenHands / Goose | 2026-10-27 | main |
| Rehearse | https://arxiv.org/abs/2607.27687 | Confidence cliff in autoresearch loops, and comparing candidates before execution | 2026-10-27 | 2026-07-30 |
| Agent Management Science (ASRI blog) | https://agent-sciences.org/blog/ams/ | Blog post; re-evaluation of optimizer edits (winner's curse). Full paper announced, not out | 2026-12-04 | 2026-12-01 |

## Eval-Driven Development

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| Anthropic: Agent Evals | https://www.anthropic.com/research/demystifying-evals-for-ai-agents | Capability vs regression evals (pub. 2026-01-09). Moved from `/engineering/`, which now redirects | 2026-10-27 | 2026-01-09 |
| DSPy | https://dspy.ai/ | Programmatic prompt optimization. GEPA has the Getting Started and in-depth pages; MIPROv2 still ships. Root redirects to `/current/`; selection guide at `/current/diving-deeper/choosing-an-optimizer/` | 2026-10-27 | — |

## Curated Lists

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| webfuse-com/awesome-autoresearch | https://github.com/webfuse-com/awesome-autoresearch | 100+ projects by category. Transferred from `alvinreal/` — old URL redirects, so probe `full_name`, not HTTP status | 2026-10-27 | main |
| WecoAI/awesome-autoresearch | https://github.com/WecoAI/awesome-autoresearch | Curated list including optimization traces | 2026-10-27 | master |

## Production Results

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| SkyPilot: Scaling Autoresearch | https://skypilot.ai/blog/scaling-autoresearch/ | Large-scale GPU autoresearch run. Domain rebranded from `blog.skypilot.co` | 2026-10-27 | — |
| Shopify Liquid PR #2056 | https://github.com/Shopify/liquid/pull/2056 | Autoresearch-driven performance PR. **Open, not merged** | 2026-10-27 | — |
| PJ Hoberman: 60 Experiments | https://blog.pjhoberman.com/autoresearch-60-experiments-production-search | Production search optimization writeup | 2026-10-27 | — |
| Bennett: Weakest Not Shortest | https://arxiv.org/abs/2301.12987 | Weakest (largest-extension) hypothesis maximises P(generalisation). Grounds the Generality Criterion (SKILL.md Mode 1); cited there by arXiv ID and tracked only here | 2026-10-27 | v4 |

## Search Queries for Future Research

When checking for updates, these queries have been productive:

```
autoresearch Claude Code skill 2026
karpathy autoresearch latest
"ICLR 2026" agent autoresearch
reward hacking autoresearch
STORM multi-perspective research
```
