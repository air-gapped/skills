# Improvement backlog — vllm-chat-templates

Tracks work attempted-but-not-completed and changes the metric registered.
Append-only; carry open items forward with a `(carried <date>)` marker.

## Open

(none)

## Resolved this pass (2026-12-09)

Improve pass from 930c4f81: blind baseline 75 → final 80; self 78 → 81. A/B comparator 3 of 3 for the final text (IMPROVED, margin slight). Cap reached (6 iterations, 0 discards — stopped early, no ceiling mapped). Each change decided by a `--case --against HEAD` re-run.
- Kept: one-paragraph job statement replaces the audience line and "Why this matters" (case 00 held).
- Kept: response reasoning field named `reasoning` with its v0.16.0 gate in the scope table, triage row, pattern 15 and parser section (case 00 held; answers apply the gate to a 0.14.0 server).
- Kept: CVE and render-bound bullets moved to `debugging.md` § Rendering limits and request-supplied templates (case 07 held).
- Kept: one File | Load when reference table replaces two pointer sections and the footer (case 06 held).
- Kept: pattern 12 rules the Gemma-4 `<pad>` bug out of the parser and special-token layers, with a confirmation test (case 06: assertion a5 failed 3/3 on the old text, passed 3/3 on the new).
- Kept: `debugging.md` reasoning-null checklist starts with the v0.16.0 field check (case 00 held).

## Resolved this pass (2026-11-10)

Trigger pass on `claude-sonnet-5-5`, 7 runs/query, 33 queries (19 should, 14 should-not, 11 of them sibling-skill territory): train 21/21, test 10/12 (should 5/7, should-not 5/5). No should-not query reached the 0.5 threshold. Converged at baseline; frontmatter unchanged at 1,492 chars.
- Discard: collapsing near-synonyms in `when_to_use` — "chat template no effect", bare "tool_chat_template", "template resolution order" and "jinja check" removed together (−93 chars). Train 21/21 → 20/21: the SGLang-to-vLLM migration query with Jinja inline in Helm values fell 16/21 → 7/21 runs (N=7 and N=14 pooled); test stayed 10/12. Each phrase removed alone left that query at 9–10/14, so no single phrase carries it and the loss is cumulative. A bulk trim of the quoted trigger list needs that query re-probed at N≥14 before it is kept.

## Resolved — 2026-10-18 (improve)

Improve pass from 77e3c8f: blind baseline 77, self 77 → 82; final blind score and A/B comparator run by the operator. Cap reached (5 iterations, 0 discards — no ceiling mapped).
- Kept: transformers pin and 5.15.0 security floor moved from SKILL.md to `debugging.md` Step 4 as a per-version action table.
- Kept: SKILL.md cites source by file + symbol; line anchors stay in `sources.md`.
- Kept: patterns 1, 2, 10, 12–14, 16 restated as symptom → mechanism → fix, issue history dropped; pattern 10's contradictory "parser commits post-issue" clause removed.
- Kept: Consequences bullets for #25401 / #23015 dropped as duplicates of pattern 1.
- Kept: three second-person slips replaced; kwarg-allowlist note points at the debugging.md verification step.
- Closed (carried from 2026-09-15): DeepSeek-V3.1 #28804 client-side snippet — pattern 10 now names the exact operation (strip leading whitespace from each assistant turn); a code snippet would only restate `.lstrip()`.

## Resolved — 2026-09-15 (the transformers pin moved, and still is not a security floor)

- **The `transformers >= 5.5.3` note is correct for v0.27.0 and now incomplete.**
  v0.28.0 is unchanged; **v0.29.0 and `main` raise the pin to `>= 5.10.4`**. Added
  rather than overwritten, because the existing guard note against "modernizing"
  the `v4.44` error string is still right and the two facts sit next to each other.
- **Neither pin reaches 5.15.0**, the floor that clears all three 2026 fixes in
  the tokenizer-loading path. One of those is directly this skill's subject: a
  hostile repo's **chat-template names** become `<name>.jinja` paths, so
  `save_pretrained` writes outside the target directory. A skill about chat
  templates should say that template *names* are an attack surface, not only
  template *bodies*.
- Consequence stated plainly: satisfying vLLM's requirement is not the same as
  being patched — pin `transformers` explicitly. Per-fix detail is left in
  `transformers-config-tokenizers-expert`, which owns that surface.

## Resolved — 2026-08-11 (freshen, v0.25.1 -> v0.27.0)

- **Pattern 15 was inverted and contradicted the sibling skill.** It read "vLLM
  settled on `reasoning_content` (#28472)". The response field is `reasoning`
  (`ChatMessage.reasoning`, `protocol.py:71` at v0.27.0); `reasoning_content` is
  the *deprecated request-side* alias. `vllm-reasoning-parsers` has had this
  right since 2026-05-28, so the two skills were telling operators opposite
  things about the field a client must read. Rewritten with the probe and the
  `jq '.choices[0].message | keys'` check.
- **`--reasoning-parser gpt_oss` in `flags-matrix.md` is not a registered
  name** — it is `openai_gptoss`, at v0.25.1, v0.26.0 and v0.27.0 alike. The
  GPT-OSS copy-paste recipe would have failed at server startup. This is a
  pre-existing error, not drift, and the highest-severity one found: the file's
  entire purpose is copy-pasteable serve commands.
- **Code-locations section re-anchored at v0.27.0.** `serving_chat.py` no
  longer exists (→ `chat_completion/serving.py`); all four `hf.py` ranges were
  stale, with the `ChatTemplateResolutionError` anchor at `477` now pointing at
  unrelated code (real line: 718).
- **Two counts corrected, both wrong before this window:** shipped tool
  templates are **26**, not 27 (identical at v0.25.1 and v0.27.0); the bundled
  fallback registry has **13 model types over 7 jinja files**, has lost `fuyu`
  (model removed in v0.26.0, #48096) and never had a `qwen` entry.
- **`continue_final_message` (#47844, v0.26.0)** — three lines noting that the
  kwarg is a near-no-op on the Python renderer (few HF templates read it) while
  the Rust frontend implements Transformers-v5 sentinel semantics, and that the
  Rust Harmony renderer rejects it outright.
- **Deliberately NOT changed: the "As of transformers v4.44" quote.** vLLM
  raises that string verbatim on v0.27.0; it names the transformers release that
  removed default templates, not a requirement. Added a guard note plus the real
  runtime floor (`transformers >= 5.5.3`, unchanged since v0.25.1) in
  `debugging.md`, so the next pass does not "fix" a correct quotation.

## Resolved — 2026-05-28

- (2026-05-28) GLM #39614 reclassified OPEN → CLOSED/COMPLETED 2026-04-25 in SKILL.md
  pattern #13, sources.md, and model-families.md GLM bugs table — Dim 9 freshen.
- (2026-05-28) GLM #39611 reclassified to CLOSED/COMPLETED 2026-04-12, mislabel GLM-4.7
  → GLM-5.1 corrected, in SKILL.md patterns #14 + triage table L61 and model-families.md;
  added a dedicated sources.md row and removed it from the not-re-probed bucket — Dim 8 + Dim 9.
- (2026-05-28) Standardized GLM section in model-families.md to note both documented bugs
  are GLM-5.1-FP8 — Dim 8 naming consistency.
- (2026-05-28) Collapsed the redundant per-layer re-definition block under the Triage table
  (5 lines → 1 line) while preserving the "diagnose one at a time" discipline and all three
  layer names — Dim 6 simplification.
- (2026-05-28) Re-stamped re-confirmed sources.md rows (PR #27622, #39392, #38855) and the
  SKILL.md footer to Last verified 2026-05-28; updated sweep header — Dim 9 staleness clock reset.
