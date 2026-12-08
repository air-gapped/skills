# Improvement backlog

Carries open quality findings across `/skill-improver` runs. Items here are ceiling-hit issues that require multi-file restructure, mode switching, online re-probing, or author judgment — not single-iteration `improve` mutations.

## Resolved this pass (2026-12-07)

Blind 71 → 76; comparators 3/3 IMPROVED; stopped at the 6-iteration cap (5 kept, 1 discarded), not a mapped ceiling.
- Kept: release-fix narrative → `references/version-floors.md` table; SKILL.md keeps a three-floor summary.
- Kept: code-location line numbers and the slim Evidence column out of SKILL.md (anchors live in `sources.md`).
- Kept: `## Done when` checklist with runnable embed/rerank checks against the stored values.
- Kept: second-person and self-describing phrases in the SKILL.md opening made directive.
- Kept: ingestion env vars and the extraction-check explanation → `references/ingestion.md`.

## Discard guards

- Discard (2026-12-07): a `## Never` bullet list restating seven traps already stated in place (prefix field name, rerank URL, HF driver, re-embed, reranker max-batch-tokens, stored settings, v0.11.0). Re-scored Δ0 or below: every bullet repeats a rule with its mechanism one screen away, so it cost Dim 6 more than it added to Dim 5. Re-propose only as a replacement for the in-place statements, never alongside them.

## Resolved — 2026-09-15 (two floors the file already half-implied)

- **v0.11.1 was already recommended, for a functional reason only.** The section
  pins off 0.11.0 because of the silent empty-knowledge regression; it is also
  the **security** floor. Both now stated, with the note that the two move
  independently — the coincidence is not something to rely on next pass.
- **LiteLLM had no floor here despite being load-bearing.** The TEI rerank path
  *requires* LiteLLM for shape translation, so it is not droppable. Below
  **v1.94.0** the proxy carries three critical authentication bypasses, and
  CVE-2026-84377 exfiltrates **provider credentials** — on this path those are
  the API keys for the embedding and rerank backends, so remediation is rotating
  them, not only upgrading. That consequence is specific to this skill's
  topology, which is why it is stated here rather than left to the pointer.
- Derivations deliberately not copied: `open-webui-valkey-websocket` §"Security
  floor" for the Open WebUI count and the all-null `first_patched_version`
  problem, `litellm-api` §"Security floor" for the eight-advisory table. Both
  say re-derive rather than reuse the number.

## Resolved — 2026-09-15 (the v0.11.0 RAG regression)

- **v0.11.0 answers as though the knowledge base were empty, and v0.11.1 fixes
  it.** Knowledge search and shared files in chat "had failed since 0.11.0 and
  quietly answered as though the knowledge were empty, affecting instances that
  forward user details to their embedding service". That is the worst shape a
  retrieval bug takes: no error, no empty-result signal, just a confident answer
  with no context. The skill now says outright not to pin at exactly v0.11.0.
- **A cross-tenant retrieval bug was fixed in the same release**: the caller's
  allowed-collection list "was handed to the vector store and silently
  discarded, so results could include material from knowledge bases you have no
  access to". On a multi-tenant instance that is data disclosure, not relevance.
- Two further silent-corruption fixes recorded: saving one provider's embedding
  settings **overwrote the stored address and key of the other two**, and an
  embedding server behind HTTP basic auth was sent a rejected empty
  `Authorization` header.
- **69 advisories in a 3.5-month window, and the advisory feed cannot give you
  the floor.** Every one of those 69 (2026-06-01 to 2026-09-15) has
  `first_patched_version` set to **null** — not most, all. Tooling that reads
  that field concludes nothing is fixed. The floor has to be derived from
  `vulnerable_version_range` ceilings, the highest being `< 0.11.1` and
  `<= 0.11.0`, giving **v0.11.1**. Upstream additionally states some security
  fixes are withheld from the enumerated notes for a period, so that list is a
  lower bound.

## Resolved — 2026-07-29 (freshen mode, → v0.11.0)

- **Line-number re-resolution DONE** (closes the long-standing Open item below, which had been carried since it was written against v0.9.5). Re-resolved against v0.11.0: `generate_openai_batch_embeddings` 677→**862**, `get_embedding_function` 905→**1090**, `ExternalReranker` 14→**13**, `predict` 27→**26**. The last two were off by one and pointed at `__init__`, not the class/method claimed.
- **Found and fixed an internal inconsistency the previous pass created:** the 2026-07-21 run recorded the corrected 0.10.2 line numbers in `sources.md` but never updated `SKILL.md`, so the body kept citing the stale 677/905 while its own sources file contradicted it. Both now agree.
- All wire shapes and env defaults re-verified **unchanged** on 0.11.0 — 0.11.0's retrieval churn (+462/−248) landed almost entirely in `retrieval/web/`, not the embedding core. Recorded as verified rather than rewritten.
- Added: `top_n` is always `len(documents)` (not a caller-chosen N); `RAG_EMBEDDING_OPENAI_BATCH_SIZE` legacy alias; §Verifying ingestion for 0.11.0's column-only knowledge file listing (`models/knowledge.py:684-694`) which no longer returns extracted text, so an empty listing no longer distinguishes extraction failure from a field that simply is not selected.

Not re-probed this pass (still carrying 2026-07-21 states): LiteLLM PRs 25395/25698, issue 25388, TEI v1.9.3 CLI-default line numbers.

## Open

None.

## Resolved — 2026-07-21 (freshen)

Nine refs re-probed. One upstream minor jump, one confirmed-still-broken
upstream bug, and one file that quietly got restructured.

- **open-webui v0.9.5 → v0.10.2** (2026-07-01, via v0.9.6/v0.10.0/v0.10.1). All
  cited line numbers **re-resolved against the v0.10.2 tag** rather than carried
  forward with a warning: `generate_openai_batch_embeddings` 677→845,
  `get_embedding_function` 905→1073, `asyncio.gather` fan-out 963→1138,
  `ExternalReranker` 14→13, `predict` 27→26, `requests.post` 50→49.
- **`config.py` was restructured, not appended to.** Every RAG key moved *down*
  by roughly two thousand lines (RAG_EMBEDDING_BATCH_SIZE 2948→994,
  CONCURRENT_REQUESTS 2960→1000, RERANKING_ENGINE 2972→1008,
  EXTERNAL_RERANKER_URL 3001→1023) in a file that is still 3136 lines long. A
  line number that moves *backwards* by that much is the signature of a
  reorganisation, and it is why the version note now says to resolve by symbol
  name and never by remembered line.
- **Defaults re-read and unchanged**: `RAG_EMBEDDING_CONCURRENT_REQUESTS` still
  defaults to `0`, and both reranker keys still default to empty strings — so
  the skill's "you must set these explicitly" framing holds.
- **`external.py` still uses synchronous `requests.post`**, not httpx, at 69
  lines. The blocking-reranker characterisation the skill builds on survives the
  0.10 jump intact.
- **The `encoding_format: None` gotcha is still live.** PR 25395 (fix) and 25698
  (revert two days later) are unchanged, issue 25388 is still closed-but-broken,
  and the general fix — **PR #24277, still OPEN** — has not merged. So the
  per-model `encoding_format` pin remains *necessary*, not merely defensive.
  Recorded #24277 in both `sources.md` and `gotchas.md` as the single tell for
  when the workaround can be retired.
- **TEI is unchanged at v1.9.3** (2026-03-23, no release in ~4 months), and its
  two CLI defaults re-resolved to lines **60 and 82 exactly** as claimed. The
  Blackwell image-tag row was not re-probed and is left stamped 2026-05-28
  rather than given a date it did not earn.

## Resolved — 2026-05-28

- **Spec hard-fail fixed: `description` 1036 → 1010 chars** (Dim 9 cap at 3
  lifted). The frontmatter `description` exceeded the 1024-char spec cap;
  trimmed wording ("as a proxy in front of" → "proxying"; "↔" → "-";
  shortened the closing clause) without dropping any trigger phrase.
- **Listing budget restored: combined description+when_to_use 2151 → 1531
  chars** (under the 1536 truncation budget, +5 headroom) (Dim 1). Trimmed
  `when_to_use` 1115 → 521 by removing trigger phrases already implied by
  `description` (kept the highest-signal distinctive ones + the NOT-for
  boundary), so trailing triggers and the exclusion clause no longer
  truncate.
- **Blackwell GPU-arch rows made concrete** (Dim 5). Replaced the
  "check current TEI release tags" placeholder in gotchas.md §5 with the
  three real image tags from the TEI README (verified 2026-05-28):
  `100-1.9.x` (B200/GB200, SM 10.0), `120-1.9.x` (RTX 50xx/PRO 6000,
  SM 12.0), `121-1.9.x` (DGX Spark GB10, SM 12.1, multi-arch).
- **Freshen**: re-stamped sources.md rows 1-10 `Last verified: 2026-05-28`
  after `gh`-re-confirming every pin (open-webui v0.9.2 / commit
  8dae237a0bfd, litellm 934ecdca78, TEI 5bc4d88, PRs 25395/25698, issue
  25388). Added a version note recording that open-webui latest is now
  v0.9.5 (benign drift) and that TEI latest release is v1.9.3. Added a new
  sources row for the TEI Blackwell image-tag table.

## Resolved (pass 3, 2026-05-01)

Freshen pass. All 11 sources verified against fresh local clones (open-webui
v0.9.2, litellm @934ecdca78, text-embeddings-inference @5bc4d88) plus `gh`
for PR/issue state plus WebFetch for the HF discussion.

- **Dim 9 cap lifted: 6 → 9-10** — sources.md gained `Last verified` +
  `Pinned` on every row.
- **Open WebUI line numbers updated** (single version-drift, multi-site fix):
  utils.py 560-639 → 677; utils.py 858-913 → 905 + asyncio.gather 963;
  external.py 38-79 → 14 (predict 27); gotchas utils.py:584 → 698,
  external.py:49 → 50.
- **Verified fresh, no content change:** LiteLLM PR #25395 (MERGED 2026-04-12),
  PR #25698 (revert, MERGED 2026-04-14), issue #25388 (CLOSED 2026-04-14);
  TEI defaults 32/512; TEI routes present; HF disc #9 max_length=1024 claim.

Pass 1 (2026-05-01, restructure) and Pass 2 (2026-05-01, 5-iter improve loop,
blind 90/100) — see git history if tracked.
