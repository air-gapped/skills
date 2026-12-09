# sources.md — external references for `threat-model` (freshen index)

Freshened: 2026-12-09 — every row probed; all URLs 200, neither cited repo archived; the Visa harness is at v1.6.0 and its baseline tables are byte-identical to v1.5.1.

One section per external reference this skill depends on. `skill-improver
freshen` probes every row; the header stamp records the pass.

Re-run `/skill-improver freshen threat-model` quarterly or when the threat-model
frameworks or upstream harnesses change.

## Shostack four-question framework (interview mode)

- URL: https://shostack.org/files/papers/The_Four_Question_Framework.pdf
- Probe: `WebFetch` — expect HTTP 200 (2026-12-09: 200). Interview mode walks the four questions.
- Cover (pdftotext, 2026-10-27): "Understanding The Four-Question Framework for
  Threat Modeling", Shostack + Associates White Paper 5, November 2024, by Adam
  Shostack. The four questions match interview.md word for word.

## OWASP Threat Modeling Cheat Sheet

- URL: https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html
- Probe: `WebFetch` — expect HTTP 200. Cross-reference for STRIDE gap-fill.
- 2026-12-09: HTTP 200 (2026-10-27: covers STRIDE and the four questions).

## GitHub Security Advisories API (bootstrap advisory fetcher)

- URL: https://docs.github.com/en/rest/security-advisories
- Probe: `gh api /repos/{owner}/{repo}/security-advisories` (used by the Stage-1 swarm).
- Note: the bootstrap mode's Advisory fetcher relies on this endpoint when the
  target has a GitHub remote and `gh` is on PATH.
- Global advisories: https://docs.github.com/en/rest/security-advisories/global-advisories
  — `GET /advisories`, `affects` = "only return advisories that affect any of
  package or package@version"; `ecosystem` enum (from the 422 error, re-run 2026-12-09, unchanged):
  rubygems, npm, pip, maven, nuget, composer, go, rust, erlang, actions, pub,
  other, swift. Default `type` is `reviewed`.
- Why the fetcher queries both (2026-10-27): `pallets/jinja` repo advisories = 5;
  global `ecosystem=pip affects=jinja2` = 10, five of them with
  `repository_advisory_url: null` (e.g. CVE-2020-28493, CVE-2019-10906).
  `mackron/dr_libs` repo advisories = 0 while CVE-2026-29022 and CVE-2025-14369
  exist only as `type: unreviewed` global records with no package mapping
  (`vulnerabilities: []`), so no GitHub query by repo or package finds them.

## NVD CVE API 2.0 keyword search (bootstrap advisory fetcher, no-package targets)

- URL: https://services.nvd.nist.gov/rest/json/cves/2.0?keywordSearch=<term>
- Probe: `curl -sS "https://services.nvd.nist.gov/rest/json/cves/2.0?keywordSearch=dr_libs"` — expect
  `totalResults` > 0 (the human-facing nvd.nist.gov pages sit behind Cloudflare
  and refuse curl; the API host does not).
- 2026-12-09 (re-probed, same result): `keywordSearch=dr_libs` → 6 CVEs, including CVE-2026-29022 and
  CVE-2025-14369 that no GitHub query finds; `keywordSearch=dr_wav` → 3.
- Rate limit: https://nvd.nist.gov/developers/start-here — "The public rate
  limit (without an API key) is 5 requests in a rolling 30 second window"
  (read via the Brave index, 2026-12-09; the page refuses curl).

## Worked-example CVEs (schema.md example table, bootstrap.md Stage 2)

- CVE-2026-29022 — https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2026-29022 — dr_libs
  `dr_wav.h` ≤ 0.14.4, heap buffer overflow in
  `drwav__read_smpl_to_metadata_obj()` via crafted WAV (CWE-122/787), fixed in
  commit 8a7258c. Published 2026-03-03.
- CVE-2025-14369 — https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2025-14369 — dr_libs
  `dr_flac`, integer overflow from trusting `totalPCMFrameCount` before sizing a
  buffer; NVD states DoS. Published 2026-01-20.
- Probe: the NVD API URLs above (the nvd.nist.gov/vuln/detail pages return 403 to curl).
- 2026-12-09: both `cveId` queries return the published dates and descriptions above.

## Visa vulnerability agentic harness (interview §Q2 baseline + STRIDE-by-kind)

- URL: https://github.com/visa/visa-vulnerability-agentic-harness
- Probe: local clone, `git grep -n "BASELINES\|STRIDE_BY_KIND" -- vvaharness`;
  `gh repo view visa/visa-vulnerability-agentic-harness --json pushedAt,isArchived`.
- 2026-12-09: v1.6.0 (2026-11-20 changelog, released 2026-11-21), not archived;
  LICENSE is Apache-2.0 (GitHub's detector reports "Other" because of the Visa
  copyright header). v1.5.1→v1.6.0 notes read (CHANGELOG.md `[1.6.0]`): opt-in
  Docker sandbox (Beta), S10 remediate hardening, git-config/symlink hardening of
  scan targets, `context_graph_sdk` moved under `vvaharness.`, S2 `max_model_calls`
  4→12. `git diff v1.5.1 v1.6.0 -- vvaharness/rules` is empty, so `BASELINES`,
  `STRIDE_BY_KIND`, `repo_kind()` and the `web-template` kind are unchanged;
  s2 `prompts.py` still carries "EVERY item; silent omission is a contract
  violation". No change to this skill's adapted content.
- 2026-10-27: v1.5.1 (2026-10-22).
- Location: through v1.4.0 `vvaharness/pipeline/stages/s2_threatmodel.py`
  `_BASELINES` / `_STRIDE_BY_KIND`; from v1.5.0 (2026-10-09)
  `vvaharness/rules/repo_kinds.py` `BASELINES` / `STRIDE_BY_KIND`.
- Omission rule: through v1.2.0 the s2 prompt said a baseline item with no
  surface is omitted silently; from v1.3.0 (2026-09-04) "A disposition is
  REQUIRED for EVERY item; silent omission is a contract violation" — either a
  threat (low likelihood allowed) or an `open_questions` entry `<ID>: <reason>`.
- Kinds: v1.5.0 added `web-template` (BL-TPL-XSS, -SSTI, -CSRF, -SECRET),
  chosen when the tree is template-dominated and no `web-api` signal fires
  (`repo_kind()`); `web-api`, `mobile`, `native`, `iac`, `library` unchanged
  since v1.4.0.

## defending-code reference harness (provenance)

- URL: https://github.com/anthropics/defending-code-reference-harness
- Probe: `gh repo view anthropics/defending-code-reference-harness --json pushedAt,isArchived`
- Note: this skill is adapted (Apache-2.0) from that repo's `threat-model` skill.
- 2026-12-09: not archived; last push still 2026-08-06 (no commits since); the
  upstream threat-model paths last changed 2026-07-16 (`gh api commits?path=`).
- 2026-10-27: same state. LICENSE is Apache-2.0
  (GitHub's detector reports "Other").

  **This skill's adapted surface is unchanged.** Only two threat-model paths
  moved upstream in the window — `.claude/skills/threat-model/README.md` and
  `docs/threat-model.md` — and **not** the upstream `SKILL.md`. Both changes
  came from the 2026-07-16 detection-&-response-track commit (adding the new
  track's cross-references) and the same-day docs pass that folded per-skill
  `Status` sections into prose. The bootstrap/interview methodology this skill
  adapts is untouched.

  **Harness-wide deltas that apply here too** (shared upstream with `patch`,
  `triage`, `vuln-scan` — full detail in `../patch/references/sources.md`):
  outbound agent API requests now carry a declared usage marker
  (`anthropic-cyber-runbook: pipeline` + a `cyber-runbook/<version>` User-Agent,
  first-party callers only — Bedrock/Vertex rewrite it); and the harness gained
  a **detection & response track** (`dnr-pipeline`, `dnrcanary` target, skills),
  so it is no longer only scan→triage→patch.

---

## Markers

- `Pinned: <ref>` under a row tells freshen not to advance past that ref.
