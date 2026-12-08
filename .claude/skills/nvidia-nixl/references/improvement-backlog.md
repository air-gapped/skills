# Improvement backlog — nvidia-nixl

Tracks ceiling findings from `skill-improver` runs that need multi-file
restructure or author judgment. Updated by skill-improver Phase 6.

## Resolved — 2026-09-15 (a bundling floor read as a deployment floor)

- **"NIXL is bundled into vLLM images since v0.14.0" is true and was being read as
  a blessing.** It answers "from which tag is NIXL present", not "which tag is
  safe to run". vLLM's security floor is higher: **v0.22.0** clears
  CVE-2026-48746, a critical bypass of `--api-key` via the `Host:` header.
- The statement now says which question it answers, and points at
  `vllm-configuration` § Server auth for the floor. Same correction applied in
  `vllm-caching`, which had the same conflation in its known-good tag list — one
  ambiguity, two skills, worth fixing in both rather than only where it was found.

## Discard guards

- **Do not add a blanket "vLLM `NixlConnector` ignores ETCD/TCPStore, fix
  the side channel instead" rule to the SKILL.md metadata section.** The
  fact is true (vLLM `kv_connector/v1/nixl` at v0.32.0 and main handshakes
  over its own ZMQ side channel and `add_remote_agent`; peers arrive in
  `kv_transfer_params`), but stated as a decision it made every answer to
  eval case 06 reject ETCD for application-created agents too: case 06 fell
  0.67 → 0.50 against the old text (2026-12-07). A re-proposal must scope the
  fact to vLLM-created agents and keep ETCD as the answer for agents the
  application creates with `nixl_agent`, and must re-run case 06.

## Resolved this pass (2026-12-08, freshen for vLLM v0.35.0)

- NIXL v1.5.2 is latest; vLLM v0.34.0/v0.35.0 pin `nixl == 1.5.2`; the
  NixlConnector needs NIXL >= 1.5 from vLLM v0.33.0. Snapshot, pin example
  and integrations bullets updated.
- New silent-data gotcha: LIBFABRIC same-host EFA READ reports DONE early on
  node libfabric < 2.7.0 (nixl#2838); v1.5.2 EFA write-completion fix noted.
- vLLM v0.35.0 NixlConnector lease races (#72865, #72713) noted as
  connector-side and pointed at `vllm-caching`; UCX SGL default on NIXL
  `main` (vllm#68671) goes to the drift watch, not the body (unreleased).

## Resolved this pass (2026-12-07, improve)

- Version snapshot and body release narrative moved out of SKILL.md
  (history to `sources.md`, port-type and vLLM NIXL-EP PR detail to
  `architecture.md` / `integrations.md`; the Infinia wheel note was a
  duplicate of `plugins.md`).
- `check_install.py` coverage line no longer claims gotcha #2.
- Quick start handles `ERR` and tears down explicitly.
- Upgrade-regression diagnostic step works for any version pair.
- Case 06 stays weak in both arms (0.5–0.67): answers split between ETCD
  and side-channel. See the discard guard above.

## Open

_None._ Nothing here is waiting on an absent ruling, credential, release, or
measurement nobody can run.

## Resolved — 2026-09-15 (per-plugin re-read finished)

All 15 plugin entries checked against their upstream README at tag v1.4.1, and
against the plugin source where the README is silent. Ten had findings; every claim
below was read off upstream at that tag, not inferred.

- **One entry was wrong, not merely thin: `uccl`.** The matrix said
  `supportsLocal: no (yet)` and the section said "internode only, intra-node on the
  roadmap". Upstream ships intranode (GPU↔GPU and GPU↔CPU over IPC) and ticks it off
  its own roadmap; what remains open there is the progress thread and telemetry. A
  reader would have ruled the backend out for a single-node topology it supports.
- **The Prometheus telemetry endpoint binds publicly by default.**
  `NIXL_TELEMETRY_PROMETHEUS_LOCAL` is what restricts it to localhost and is not set
  by default. The skill documented the exporter without either that or the port
  variable. A third exporter (DOCA) existed and was entirely absent, with the same
  public-bind default.
- **`libfabric` had no runtime-config surface at all** — `num_threads` (default 0,
  serial), `split_batch_size` (default 1024, inert unless `num_threads` > 0), and
  `max_bw_per_dram_seg` with its env-var override.
- **The `posix` entry sent operators hunting for a package that is vendored.**
  liburing is built from the Meson wrap when pkg-config finds no system copy.
- Smaller gaps closed: `obj` `throughput_target_gbps` (default 10, sizes CRT
  parallelism), `gpunetio` `cuda_streams` defaulting to `DOCA_POST_STREAM_NUM`, and
  the `gusli` per-iteration request lifetime, which NIXLBench hides and a direct
  caller does not.

## Resolved — 2026-09-15 (file registration, written once)

- **Shared `## File registration: fd mode vs path mode` section added** to
  `plugins.md`, covering all four file-aware plugins instead of repeating a line in
  each. Filed hours earlier the same day with "nothing external blocks this", which
  by this repo's own rule means do it rather than file it.
- **The fallback is the part worth knowing.** Path-mode parsing is fail-loud on a bad
  token, but a `metaInfo` that does not match the grammar at all is not an error — it
  silently falls through to fd mode and the backend reads `devId`. So a typo in the
  mode string does not raise; it fails later, further from the cause.
- **`cuda_gds` batching params documented from source.** `batch_pool_size` (16),
  `batch_limit` (128) and `max_request_size` (16 MiB) are read in `gds_backend.cpp`
  and appear in no README.

## Resolved — 2026-09-15

- **`infinia` had no entry at all** (Dim 5/9) — now documented in
  `references/plugins.md` from its upstream README at v1.4.1: deps, the
  `-Dinfinia_path=` build, segment types, the full param table with defaults,
  and the `RED_*` env vars. The load-bearing detail is the **precedence
  order — env vars beat backend params** — which is the reverse of
  `azure_blob` in the same tree, so a stale `RED_*` in a pod environment
  silently overrides what the code passes to `createBackend`.
- **AMD ROCm/HIP build path documented** (Dim 5) — `references/deployment.md`.
  The skill named ROCm support in its facts table but carried no build
  instructions and no per-plugin behaviour on a ROCm host.
- **A stale upstream README was about to be trusted.** The `README.md` frozen
  into tag **v1.4.1** still lists `nixlbench` under "Known gaps" as needing
  CUDA-to-HIP translation work before it builds on ROCm, and recommends an
  etcd-example workaround. v1.3.0's release notes say ROCm support was added
  "including `nixlbench`" and list #1647 (merged 2026-06-05) doing exactly
  that; the README was fixed on `main` only on 2026-08-27, which is not an
  ancestor of v1.4.1. `deployment.md` now records the contradiction and which
  side to believe. **The newest tag's own README is not automatically the
  freshest statement in a repo.**
- **Release and plugin count re-checked at v1.4.1** (2026-09-01, superseding
  v1.4.0): `src/plugins/` still holds exactly 15 directories.

## Resolved this pass (2026-07-21)

Freshen pass — evidence via `gh release list`, `gh release view` on v1.2.0/v1.3.0/v1.3.1,
`gh api contents/...` for `pyproject.toml` and `src/plugins`, and `git show v0.25.1:...`
in a local vLLM clone:

- **Version drift (Dim 9)**: latest release v1.1.0 → **v1.3.1** (2026-07-08); HEAD
  pyproject 1.2.0 → **1.4.0**. Added v1.2.0 and v1.3.0 rows to the version snapshot
  and to `sources.md`.
- **Plugin count**: 13 → **15** (`infinia` DDN object storage added in v1.3.0 #1569,
  plus `tracing`). Updated the snapshot table, the frontmatter `description`, the
  backend decision tree, and the `plugins.md` header; noted that manylinux wheels
  bundle `libplugin_INFINIA.so` from v1.3.1 while the proprietary DDN runtime is not
  vendored.
- **New API/build constraints surfaced as gotchas**: telemetry `category` field
  removed (#1649); path-mode `FILE_SEG` unique-`devId` enforcement (#1790); C++20
  required for source builds (#1571) with the `nixl_cuda_arch_list` escape hatch;
  OS-assigned listener port via `listen_port=0` (#1439); NIXL-EP rank/expert
  semantics refactor with the legacy mask-clean API removed (#1693).
- **vLLM pin**: `nixl >= 1.1.0` → **`nixl == 1.3.0`** (exact) at vLLM v0.25.1.
  Added the v0.22.1 dual-CUDA-wheel `ImportError: libcudart.so.12` note, the
  `kv_both` deprecation cycle (#43874), and the v0.24.0 NIXL KV-push topology.
- **Drift-watch list extended** with the "NIXL minors can be source-breaking"
  observation and the AMD/HIP churn warning; marked the local-clone and PyPI rows as
  not re-probed this pass rather than silently re-stamping them.

## Resolved earlier (2026-05-28)

- 2026-05-28: SKILL.md version snapshot stale — bumped Latest release v1.0.1→**v1.1.0**
  (2026-05-12), demoted v1.0.1 to a "Previous releases" row, and HEAD pyproject
  **1.1.0→1.2.0**. Verified by `gh release list` + `gh api contents/pyproject.toml`
  on main. Dim 9.
- 2026-05-28: vLLM-pin narrative obsolete — `integrations.md` L84-85 and
  `sources.md` vLLM-pin row rewritten from `nixl <= 0.10.1` / "vLLM not yet on
  ≥1.0.0" to `nixl >= 1.1.0` (verified in `vllm-project/vllm`
  `requirements/kv_connectors.txt`); removed the now-resolved drift-watch bullet.
  Dim 9.
- 2026-05-28: `sources.md` re-stamped to 2026-05-28 — NIXL repo HEAD
  `6cbbfc6`→`3009db5d` (#1630, 2026-05-26), release list (v1.1.0 isLatest),
  pyproject 1.2.0, PyPI nixl-cu12/cu13/meta all 1.1.0; probe-budget note rewritten
  for this pass. Dim 9 freshness restored (oldest date 34 days → 0).
- 2026-05-28: `deployment.md` pin example `nixl-cu12==1.0.1`→`1.1.0` for currency
  (latest released wheel). Dim 9.
- 2026-05-28: **Backlog item #2 (C++/Rust scope-vs-refs) resolved** — chose the
  trim path: SKILL.md audience line + frontmatter `description` no longer promise a
  C++/Rust agent-API reference; C++/Rust demoted to a one-line "consult `src/api/cpp/`
  headers and `examples/{cpp,rust}/` upstream" pointer. Description stays < 1024 chars,
  combined desc+when_to_use stays < 1536. Dim 5 + Dim 8.
- 2026-05-28: **Backlog item #1 (Dynamo TRT-LLM 404) resolved** — the page was
  renamed, not deleted; located the current source at
  `ai-dynamo/dynamo` `docs/backends/trtllm/trtllm-kv-cache-transfer.md` (confirmed
  via repo tree listing). Updated `sources.md` row + `integrations.md` (TensorRT-LLM
  section and the backend-list citation) to the live path; removed the drift-watch
  bullet. Dim 9.
- 2026-05-28: removed untracked `scripts/__pycache__/check_install.cpython-314.pyc`
  build artifact (already gitignored; local cleanup, no committed-tree change). Dim 7.

## Run history

| Date | Mode | Baseline | Final | Delta | Notes |
|---|---|---|---|---|---|
| 2026-04-25 | improve + freshen | 85 (blind) | 93 (blind) | +8 | 4 iterations kept, 0 discards. Stopped at ceiling. |
| 2026-05-28 | improve + freshen | 86 (cold) | 93 (cold self) | +7 | Freshen-led: v1.1.0/1.2.0 bumps, vLLM-pin rewrite, sources re-stamp, C++/Rust trim, Dynamo-doc relocation, pyc cleanup. Backlog #1 + #2 both closed. |
| 2026-12-07 | improve | 76 (blind, Sonnet 5.5) | 72 (blind, Sonnet 5.5) | -4 (inside scorer spread) | 6 iterations kept, 1 post-cap discard. A/B comparator 3/3 for the final text (slight margin). Cap reached (6, set for this pass). |
