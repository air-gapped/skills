# Improvement backlog — vllm-reasoning-parsers

## Open


## Discard guards

- Do not cut SKILL.md pitfall 13 to its mechanism plus a pointer to
  `pitfalls.md` §13. Tried 2026-12-09: case 04 fell from 0.83 to 0.78, and
  the assertion that the reasoning-end boundary also releases grammar
  enforcement failed 2 of 3 runs on the cut text and 0 of 3 on the old one.
  The full pitfall 13 text carries the grammar consequence. Blind scorers
  propose this cut every pass, so expect to see it again.

## Resolved this pass (2026-12-09, improve, v0.35.0)

Blind 82 → 82 (no dimension moved); comparators 4 of 4 IMPROVED (three
runs with baseline as DIR A, plus one run with the order swapped).
Stop: stopped early after 5 iterations (4 kept, 1 discarded); ceiling not mapped.
- Kept: the field-name note carries the `jq` keys check and the duplicate-field
  400; pitfall 15 points to it (case 00: old 0.89, new 1.00).
- Kept: the intro names `vllm/parser/` and the served release tag as the
  source of truth (case 06: old 0.61, new 0.78; the weak assertion did not move).
- Kept: the template-copy step runs the shim `grep` on the file first (case 06:
  old 0.67, new 0.94; the shim-test assertion went from 0 of 3 to 2 of 3).
- Kept: the description no longer names a release.
- Discard: pitfall 13 cut (see Discard guards).

## Resolved this pass (2026-10-18, improve, v0.32.0)

Blind baseline 79 at a8a15f7; final blind score and A/B comparator run by the
operator. Self 79 → 81. Stop: cap reached (5).
- Kept: pitfalls 1, 2, 15 name the response field `reasoning`; nonexistent
  `--include-reasoning-content` flag removed.
- Kept: SKILL.md pitfall 4 cut to policy + `thinking_token_budget` remedy; MRV2
  history moved to pitfalls.md §4.
- Kept: pitfalls 2 and 14 stated as current rules, not version history.
- Discard: pitfall 13 rewritten as rule + legacy-parser remedy — came out longer
  than the original and still version-heavy; no dimension moved.
- Discard: pitfall 10 split into three sub-bullets — format-only, 40 chars
  saved for +3 lines; every fact must stay in SKILL.md (eval case 05 rests on it).
- Not cut: the SKILL.md pitfall index vs `references/pitfalls.md` is
  INTENTIONAL_DETAIL (summary + repro/fix), not DUPLICATE.

## Resolved — 2026-10-03 (improve, v0.30.0)

Blind 75 → 77; comparators 3/3 IMPROVED; outcome without 0.569 / baseline
0.854 / final 0.826 (full run, before the pitfall-1 fix; case 00 re-run after
it: without 0.94 / baseline 0.78 / final 1.00). Stop: cap reached (10).
- Kept: serving-layer anchors (`prompt_is_reasoning_end_arr`, `serving.py:240`)
  replaced with the v0.30.0 `reasoning_ended` gate and `Parser` construction.
- Kept: matrix rows for `hy_v4`, `ling3`, `muse_glimmer`, `deepseek_v41`.
- Kept: shim test is `grep -l "vllm\.parser"`; `registered_adapters import`
  misses `ling3` and the Cohere pair.
- Kept: three parser shapes with v0.30.0 counts (18 / 14 / 2).
- Kept: description+when_to_use under the 1536 listing cap; mistral routing
  contradiction; CLI validation site; pitfalls 10, 11, 15 de-historied.
- Kept: pitfall 1 states that `</think>` in `content` is the signature of a
  start-tag-requiring parser (deepseek_r1 ≤ v0.7.2, custom regex parsers).
- Discard: test-harness completion criterion (`run_reasoning_extraction`
  both paths) in §Testing — Dim 4 unchanged on a cold score, +2 lines.
- Not cut on floor grounds: the `reasoning` field name and
  `enable_in_reasoning` are known to opus but carry the input/output
  asymmetry and gating mechanism; cut only if an eval shows no loss.

## Resolved — 2026-08-11 (freshen, v0.25.1 -> v0.27.0)

- **The prior pass's method was the bug.** 2026-07-21 detected unified-engine
  membership by matching `*_engine_reasoning_parser.py` filenames and concluded
  "8 of 27", explicitly noting that `kimi_k2`/`minimax_m2`/`mistral` reasoning
  entries "still point at the legacy files". Diffing by *import* shows
  `kimi_k2` and `minimax_m2` were already adapter shims **at v0.25.1** — the
  claim was wrong when written, and the matrix sent readers to 8-line files for
  behavioural detail. Replaced with an import test
  (`grep -l "registered_adapters import" vllm/reasoning/*.py`) stated in both
  the matrix and SKILL.md, so the next pass cannot repeat the filename
  inference. Real v0.27.0 additions to the path: `mistral` (#48947),
  `inkling`. Now **12 of 29**.
- **`openai_gptoss` gutted by #45560** (merged 2026-08-01). `is_reasoning_end`
  returns `True` unconditionally; `extract_reasoning`,
  `extract_reasoning_streaming`, `extract_content_ids` raise
  `NotImplementedError` → `HarmonyParser`. `reasoning_end_token_ids_prefix`,
  `reasoning_max_num_between_tokens = 20` and `eom_token_id` are deleted
  (`git grep` empty at v0.27.0, 4 hits at v0.25.1). Rewrote the matrix Harmony
  section, the `openai_gptoss` row and pitfalls.md §10, and repointed pitfall
  8's multi-token worked example at `kimi_k3_reasoning_parser.py`.
- **`mistral` unified with the tool parser** (#48947, merged 2026-07-30). CLI
  name unchanged. Pitfall 11 documented a hard
  `ValueError: The tokenizer must be an instance of MistralTokenizer.` — that
  raise no longer exists at v0.27.0. Rewritten rather than deleted: the
  `--tokenizer-mode mistral` recommendation stands, because the mistral-common
  grammar path is what enforces `tool_choice`; the failure mode changed from
  loud to silent-degradation.
- **`include_reasoning` reached the parser layer** (#44301, v0.26.0) — matrix
  line "Irrelevant for parser logic" corrected; engine-path `parse_delta` sees
  the flag, legacy `ReasoningParser` still does not.
- **29 names** (27 → 29): `kimi_k3` (legacy shape, 3-token XTML markers) and
  `inkling` (adapter path, typed content blocks) added to the matrix, the
  SKILL.md inline list and the description.
- **Not changed, deliberately:** the response field is still `reasoning` (not
  `reasoning_content`) — re-verified at `chat_completion/protocol.py:71` on
  v0.27.0. The sibling `vllm-chat-templates` skill claimed the reverse; fixed
  there, not here.

## Resolved — 2026-07-21 (freshen, v0.25.1)

- **Closed both carried Open items.**
  - *Dim 9 staleness cap:* re-probed every row still stamped 2026-04-24 —
    `abs_reasoning_parsers.py` (374 lines), `basic_parsers.py` (201),
    `hy_v3_reasoning_parser.py` (143), and issues #23429 / #20227 — and stamped
    them 2026-07-21. The oldest-row cap should now clear.
  - *Cohere columns:* fetched `cohere_command_reasoning_parser.py` (571 lines).
    Delimiters are the vocab tokens `<|START_THINKING|>` / `<|END_THINKING|>`
    (with `<|CHATBOT_TOKEN|>` also resolved), both classes derive from
    `BaseCohereCommandReasoningParser`, and **the two subclasses differ only by
    a filter profile** — `PyFilterOptions().cmd3()` vs `.cmd4()`. Neither adds a
    thinking-disable switch. "See file" placeholders replaced.
- **The structural finding: a unified reasoning+tool parser has landed.** A new
  top-level **`vllm/parser/`** package implements RFC #32713 —
  `make_adapters(XParser)` derives both `XParserReasoningAdapter` and
  `XParserToolAdapter` from one per-model class, and the
  `vllm/reasoning/*_engine_reasoning_parser.py` files are now three-line
  re-export shims. **8 of 27 registry names are on this path** (`deepseek_v4`,
  `gemma4`, `glm45`, `glm47`, `mimo`, `nemotron_v3`, `qwen3`, `seed_oss`), and
  their matrix rows named both the wrong class and the wrong file. Documented
  the two paths in the matrix intro and warned in SKILL.md against copying an
  adapter-path parser as a template for a custom one.
- **Two behavioural corrections, not just path renames:**
  - `deepseek_v4` **is no longer an alias of `deepseek_v3`** — it has its own
    `DeepSeekV4Parser`.
  - `glm45` and `holo2` **have diverged**. They shared a matrix row as
    `DeepSeekV3ReasoningWithThinkingParser`; `glm45` moved to the adapter path
    with `glm47`, and only `holo2` still uses the DeepSeek-V3 thinking variant.
    Row split, and the SKILL.md pitfall-2 sentence that grouped them corrected.
- **Count 25 → 27**; new names `glm47` and `minimax_m3` added to the matrix and
  to the SKILL.md inline list.
- **RFC #32713 is OPEN and stale-bot-marked while its implementation ships.**
  Recorded in `sources.md` as the counterpart to freshen-patterns §3.0: a
  tracker's state says nothing about whether the work landed, in either
  direction. Read the tree.
- **#20227 re-classified.** It was recorded as "CLOSED (resolved)". It is
  `NOT_PLANNED` — closed without an upstream change. The custom-parser recipe
  this skill teaches comes from a *workaround comment* on that issue, which is
  still the right recipe, but the issue is not evidence of first-class support.

**Caveat on the note below.** The 2026-05-28 "Resolved" entry claiming
`glm45`/`holo2`/`mimo` were "split into their own rows (`Glm45ReasoningParser` /
`Holo2ReasoningParser` / `MiMoReasoningParser`, own files)" records an
**intermediate claim that was retracted within that same session** — see the
`sources.md` sweep log, which notes "an earlier draft of this sweep wrongly
claimed they had been split out; corrected same-session". Those classes never
existed. Left in place as history, flagged here so a future pass doesn't treat
it as a prior observation contradicting today's finding.

## Resolved — 2026-05-28

- Reconciled built-in parser count to **25** across SKILL.md description, SKILL.md matrix intro (inline name list), and `sources.md` — removed the 22-vs-21-vs-25 three-way mismatch (Dim 8 6→9).
- Added the four missing parser rows (`deepseek_v4`, `poolside_v1`, `cohere_command3`, `cohere_command4`) to `parser-matrix.md`; matrix now enumerates all 25 names (Dim 5 8→9).
- Corrected stale class groupings in `parser-matrix.md`: split `glm45`/`holo2` into their own rows (`Glm45ReasoningParser` / `Holo2ReasoningParser`, own files) and split `mimo` from `qwen3` (`MiMoReasoningParser`, own file) — matches `main`.
- Replaced the SKILL.md "Router" block (restated matrix routing, and had begun to drift from the corrected matrix) with a one-line pointer to the matrix `Family` column plus the genuinely non-obvious cases (Dim 6 8→9, single source of truth for routing).
- Fixed the response-message class anchor `ChatCompletionResponseMessage` → `ChatMessage` in the SKILL.md field-name note and pitfall 15 (matches `protocol.py` on `main`).
- Clarified in pitfall 15 that the `reasoning_content` → `reasoning` rename is **response-only**: `reasoning_content` is still accepted request-side via backward-compat normalization (RFC vllm#27755); added the RFC anchor to `sources.md`.
