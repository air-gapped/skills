# Sources

Freshened: 2026-12-07 — every row probed at v0.14.0 (latest release; PyPI 0.14.0). Enum counts re-derived from `docs/cli-options.md` at the tag: 19 endpoint types, 14 custom dataset formats (21 `--custom-dataset-type` values with the SPEED-Bench ones), 80 public datasets (SPEED-Bench now public). Issue tracker swept from 2026-10-20. DeepWiki returned 429 to curl and WebFetch on 2026-12-07: unprobed, carried from 2026-10-20.

Per-row `Last verified:` dates for the external claims in this skill. `freshen` mode reads + updates this file. The header stamp is authoritative: every row above was probed on that date.

| Source | URL | Last verified | Pinned |
|---|---|---|---|
| AIPerf repo | https://github.com/ai-dynamo/aiperf | 2026-12-07 | |
| AIPerf releases | https://github.com/ai-dynamo/aiperf/releases | 2026-12-07 | latest stable **v0.14.0 (2026-11-20)**, up from v0.13.0; no newer tag on 2026-12-07 |
| AIPerf v0.14.0 release notes | https://github.com/ai-dynamo/aiperf/releases/tag/v0.14.0 | 2026-12-07 | v0.14.0 — SigV4 (#771) + SageMaker transport (#1461), TRT-LLM (#1433) / SGLang (#1600) spec-decode adapters, SPEED-Bench public + per-category matrix (#1387, #1410, v1.1 #1669), remote `--input-file` (#1566), `mooncake_hf` (#1561), `h_cua_perf` (#1449), `e2e_normalized_interactivity` (#1270), `--allow-empty-content`, full-response ITL, benchmark-suite full pass (#1632), end multi-turn after truncation (#1634), `--export-level raw` implies outputs.json (#1365), `crick` optional (#1320), stall watchdog `AIPERF_RECORD_PROGRESS_STALL_TIMEOUT` (#1501) |
| AIPerf v0.9.0 release notes | https://github.com/ai-dynamo/aiperf/releases/tag/v0.9.0 | 2026-12-07 | v0.9.0 |
| AIPerf v0.10.0 release notes | https://github.com/ai-dynamo/aiperf/releases/tag/v0.10.0 | 2026-12-07 | v0.10.0 |
| AIPerf v0.11.0 release notes | https://github.com/ai-dynamo/aiperf/releases/tag/v0.11.0 | 2026-12-07 | v0.11.0 |
| AIPerf v0.12.0 release notes | https://github.com/ai-dynamo/aiperf/releases/tag/v0.12.0 | 2026-12-07 | v0.12.0 |
| AIPerf v0.13.0 release notes | https://github.com/ai-dynamo/aiperf/releases/tag/v0.13.0 | 2026-12-07 | v0.13.0 — kube (beta, PR #1379), `--per-chunk-usage` (#1279), `--reset-kv-cache` / `--server-profiler` (#1163), `--system-prompt[-file]` (#1268), `--random-range-ratio` (#850), `tracelab` (#1262), `audio_transcription` (#1247), session-affinity header default (#1312) |
| AWS flags + SageMaker transport | https://github.com/ai-dynamo/aiperf/blob/v0.14.0/docs/cli-options.md | 2026-12-07 | `--auth-type sigv4`, `--aws-region`, `--aws-service`, `--sagemaker-endpoint-name`; `transport` choices `http`, `sagemaker`; `request_signer` plugin category in `plugins.yaml`; `aws` extra in `pyproject.toml` |
| Session-affinity env vars | https://github.com/ai-dynamo/aiperf/blob/v0.13.0/docs/environment-variables.md | 2026-12-07 | `AIPERF_HTTP_X_SESSION_AFFINITY_FROM_CORRELATION_ID` default `True`; Dynamo / SMG / X-Session-ID variants default `False` (PR #1312 sends `X-Session-Affinity`) |
| AIPerf on PyPI | https://pypi.org/project/aiperf/ | 2026-12-07 | latest **0.14.0**, `requires-python` **>=3.11**,<3.14 (floor moved 3.10 → 3.11 at v0.12.0, PR #1107); extras `aws`, `tdigest`, `mlflow`, `wandb`, `otel` |
| AIPerf docs index (Fern) | https://github.com/ai-dynamo/aiperf/blob/main/docs/index.md | 2026-12-07 | |
| CLI options doc | https://github.com/ai-dynamo/aiperf/blob/main/docs/cli-options.md | 2026-12-07 | read at tag `v0.13.0` — authoritative for subcommands (adds `kube *`, `proxy`) and the `--endpoint-type` (19, `audio_transcription` added), `--custom-dataset-type` (13 core + SPEED-Bench, `tracelab` added) and `--public-dataset` (80 at v0.14.0; SPEED-Bench, `mooncake_hf`, `h_cua_perf` added) enum values; v0.14.0 `--custom-dataset-type` keeps 14 core + `speed_bench_qualitative` + `speed_bench_throughput_{1k..100k}` |
| `synthesize` command source | https://github.com/ai-dynamo/aiperf/blob/v0.13.0/src/aiperf/cli_commands/synthesize.py | 2026-12-07 | `target: Literal["agentic-code"]` — the only target; no trace input |
| Prefix-synthesis tutorial | https://github.com/ai-dynamo/aiperf/blob/v0.13.0/docs/tutorials/prefix-synthesis.md | 2026-12-07 | trace scaling runs inside `aiperf profile` with `--synthesis-*` flags |
| Endpoint registry (`plugins.yaml`) | https://github.com/ai-dynamo/aiperf/blob/v0.13.0/src/aiperf/plugin/plugins.yaml | 2026-12-07 | `audio_transcription`: `/v1/audio/transcriptions`, non-streaming, multipart (PR #1247) |
| Synthetic audio vs real speech | https://github.com/ai-dynamo/aiperf/issues/1524 | 2026-12-07 | open on 2026-12-07 — white-noise default audio gives unrealistic latency/RTFx for ASR |
| TraceLab tutorial | https://github.com/ai-dynamo/aiperf/blob/v0.13.0/docs/tutorials/tracelab-trace.md | 2026-12-07 | `tracelab` type (PR #1262); corpus at uw-syfi/TraceLab release v0.0.2; auto fixed-schedule, `--no-fixed-schedule` for capped pauses |
| Synthetic prompt reuse across runs | https://github.com/ai-dynamo/aiperf/issues/1579 | 2026-12-07 | closed not_planned by the stale bot on 2026-11-22 (no maintainer fix); mechanism unchanged at v0.14.0 — default `--num-dataset-entries 100` + fixed seed → prefix-cache hits (SGLang 1024/1024 cached tokens, vLLM 91% hit rate). Mechanism confirmed in `docs/cli-options.md` v0.13.0 (`--num-dataset-entries` default 100, reused; `--set-consistent-seed` default True; `--vary-seed-per-trial` default False) |
| Watchdog reaps services during raw export | https://github.com/ai-dynamo/aiperf/issues/1467 | 2026-12-07 | open, 0.13.0 regression (dead-component detection, PR #1325); fix PR #1468 still open and unmerged on 2026-12-07; v0.14.0 notes list no fix, `AIPERF_SERVICE_HEARTBEAT_MISSED_THRESHOLD` default still 3 |
| Truncated raw export with exit 0 | https://github.com/ai-dynamo/aiperf/issues/1532 | 2026-12-07 | open on 2026-12-07; second report on 0.13.0 (Windows, 28 records, exit 0); observed 0.12.0, force-kill path still in 0.13.0; reporter's 0.13.0 run with `AIPERF_SERVICE_HEARTBEAT_MISSED_THRESHOLD=24` exited 0 with a complete file. Env var documented in docs/environment-variables.md at v0.13.0 (default 3, range 1–100) |
| Throughput denominator | https://github.com/ai-dynamo/aiperf/issues/1492 | 2026-12-07 | open on 2026-12-07; reproduced on main by a second reporter (200 req: 7.89 s phase window vs 7.79 s benchmark_duration) |
| GenAI-Perf feature comparison | https://github.com/ai-dynamo/aiperf/blob/v0.13.0/docs/genai-perf-feature-comparison.md | 2026-12-07 | analyze → profile sweeps; config → `profile -f`; create-template → `config init`; process-export-files N/A |
| Exporter flags + extras | https://github.com/ai-dynamo/aiperf/blob/v0.13.0/pyproject.toml | 2026-12-07 | `[project.optional-dependencies]` mlflow / wandb / otel; flags from docs/cli-options.md at v0.13.0 |
| Endpoint base classes | https://github.com/ai-dynamo/aiperf/tree/v0.13.0/src/aiperf/endpoints | 2026-12-07 | `BaseEndpoint`, `BaseRankingsEndpoint` (abstract `build_payload`, `extract_rankings`); concrete `EmbeddingsEndpoint` / `ChatEndpoint` / `CompletionsEndpoint`; no `BaseEmbeddingsEndpoint` (code search empty) |
| `--isl-block-size` semantics | https://github.com/ai-dynamo/aiperf/blob/v0.13.0/docs/cli-options.md | 2026-12-07 | overrides loader `default_block_size` (16 `bailian_trace`, 512 `mooncake_trace`); no effect on `baseten_trace`; set for traces recorded at another size |
| Native sweeps + search recipes | https://github.com/ai-dynamo/aiperf/blob/v0.13.0/docs/tutorials/sweeps.md | 2026-12-07 | comma-list `--concurrency` promotes to a sweep; `--parameter-sweep-same-seed` default false → seed `base + variation.index`; recipes max-throughput-ttft-sla / max-throughput-itl-sla / max-concurrency-under-sla / max-goodput-under-slo / concurrency-ramp / prefill-ttft-curve / decode-itl-curve / pareto-sweep. `aiperf plot` discovers run dirs recursively (src/aiperf/plot/core/mode_detector.py) |
| Metrics reference | https://github.com/ai-dynamo/aiperf/blob/main/docs/metrics-reference.md | 2026-12-07 | |
| Architecture | https://github.com/ai-dynamo/aiperf/blob/main/docs/architecture.md | 2026-12-07 | |
| Migrating from GenAI-Perf | https://github.com/ai-dynamo/aiperf/blob/main/docs/migrating.md | 2026-12-07 | |
| Plugin system doc | https://github.com/ai-dynamo/aiperf/blob/main/docs/plugins/plugin-system.md | 2026-12-07 | |
| Environment variables | https://github.com/ai-dynamo/aiperf/blob/main/docs/environment-variables.md | 2026-12-07 | |
| Comprehensive LLM benchmarking | https://github.com/ai-dynamo/aiperf/blob/main/docs/comprehensive-llm-benchmarking.md | 2026-12-07 | |
| Timing modes reference | https://github.com/ai-dynamo/aiperf/blob/main/docs/benchmark-modes/timing-modes-reference.md | 2026-12-07 | |
| Working with profile exports | https://github.com/ai-dynamo/aiperf/blob/main/docs/tutorials/working-with-profile-exports.md | 2026-12-07 | |
| Mooncake KV-cache traces | https://github.com/kvcache-ai/Mooncake | 2026-12-07 | FAST25-release |
| Mooncake arxiv trace JSONL | https://raw.githubusercontent.com/kvcache-ai/Mooncake/refs/heads/main/FAST25-release/arxiv-trace/mooncake_trace.jsonl | 2026-12-07 | |
| BurstGPT trace paper | https://arxiv.org/abs/2401.17644 | 2026-12-07 | "BurstGPT: A Real-world Workload Dataset to Optimize LLM Serving Systems" (title confirmed on the abs page). The ID previously cited here, 2401.17286, is an unrelated astrophysics paper. |
| DistServe / goodput paper | https://arxiv.org/pdf/2401.09670 | 2026-12-07 | |
| Hao-AI DistServe blog | https://hao-ai-lab.github.io/blogs/distserve | 2026-12-07 | |
| GenAI-Perf (predecessor) | https://github.com/triton-inference-server/perf_analyzer/tree/main/genai-perf | 2026-12-07 | |
| AIPerf DeepWiki | https://deepwiki.com/ai-dynamo/aiperf | 2026-10-20 (exception: 429 to curl and WebFetch on 2026-12-07) | 429 Vercel checkpoint to curl; read via browser (indexed 2026-09-20, e34f7e) |
| AIPerf Discord | https://discord.gg/D92uqZRjCZ | 2026-12-07 | invite still resolves and is still linked from the aiperf README, but the server is now named "NVIDIA Dynamo (closed)" — not a support channel |
