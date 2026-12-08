# `vllm bench` command reference

Load when configuring or debugging a specific bench subcommand. Covers flags, defaults, and gotchas for each of the seven subcommands.

## Table of contents
- [`vllm bench serve`](#vllm-bench-serve)
- [`vllm bench throughput`](#vllm-bench-throughput)
- [`vllm bench latency`](#vllm-bench-latency)
- [`vllm bench sweep`](#vllm-bench-sweep)
- [`vllm bench startup`](#vllm-bench-startup)
- [`vllm bench mm-processor`](#vllm-bench-mm-processor)
- [`vllm bench forward`](#vllm-bench-forward)

## `vllm bench serve`

HTTP-level online serving benchmark. The one operators use most.

**Which implementation runs (v0.27.0+).** A native Rust port of the benchmark client shipped in the `vllm-rs` binary (#48107, #48930), but **the Python implementation is still the default** — #50081 made Rust delegation opt-in after the two diverged on accepted arguments, underscore aliases, defaults, and help output (Python accepts `--result_filename`; Rust only `--result-filename`). Set `VLLM_USE_RUST_BENCH=1` to opt in; `vllm bench serve` then `execv`s the `vllm-rs` binary resolved from `VLLM_RUST_FRONTEND_PATH` (default `auto` = the binary packaged with vllm). Only `bench serve` delegates — the other subcommands are Python either way. Treat the switch as a **re-baseline trigger**: do not compare Rust-client numbers against Python-client numbers in the same series. **Do not opt in on ≤ v0.33.0 for numbers that must hold up:** there the Rust client benchmarks `random` prompts when `--dataset-path` is given without a matching `--dataset-name` (Python raises), ignores `--output-len` for `sharegpt` and `hf`, and saves ramp-up runs as fixed-rate results. v0.34.0 fixes these three (#64551, #64946, #64308). Through v0.35.0 the Rust client still sends some `random` text prompts shorter than `--random-input-len` (#66359, fix PR #66360 unmerged): run `random` on the Python client. From v0.35.0 the Rust result JSON follows the Python layout more closely (resolved `model_id`, unconditional `latencies`/`queue_times`, `client_queue_time` and `e2el_including_client_queue` metrics, Python-style result filenames, `spec_decode_verified_tokens`), and sweeps or `--num-runs` with `--save-result` write one file per point (`-run<N>` / `-<point>` suffix) unless `--append-result` is set; re-baseline Rust-client series across v0.34.0 → v0.35.0.

**Connection:**
- `--base-url <url>` — full URL to the vLLM server. Overrides host/port.
- `--host 127.0.0.1 --port 8000` — fallback when `--base-url` isn't set.
- `--endpoint /v1/completions` — default. Use `/v1/chat/completions` for chat-tuned flows.
- `--backend openai` — default. Other values (`ASYNC_REQUEST_FUNCS` at v0.35.0, 15 entries): `openai-chat`, `openai-responses`, `openai-audio`, `openai-embeddings`, `openai-embeddings-chat`, `openai-embeddings-clip`, `openai-embeddings-vlm2vec`, `vllm`, `vllm-pooling`, `vllm-rerank`, `infinity-embeddings`, `infinity-embeddings-clip`, `vllm-systemone`, `openai-decisions`. `vllm-chat` is **not** among them — that value belongs to `bench throughput`. **`--endpoint-type` is removed (v0.11.0+) — use `--backend` instead.**
- `--backend vllm-systemone --endpoint /v1/systemone` and `--backend openai-decisions --endpoint /v1/decisions` (v0.35.0+) — benchmark the structured-decisions endpoints with three fixed questions per request. One text prompt per request (`--random-batch-size > 1` raises), the endpoint must end in `systemone` / `decisions`, and results are reported like pooling runs (E2EL only, no TTFT/ITL). The client never renders the chat template for them.
- `--endpoint` may carry a query string or fragment from v0.35.0 (#55719); only the URL path is checked against the backend's expected suffix. Earlier clients reject such URLs.
- `--backend openai-audio` takes input-token counts from the server's `usage.prompt_tokens` from v0.35.0 (#62791); earlier clients counted the text prompt the request never sends, so input tokens and total token throughput read far too low for audio. Do not compare audio token throughput across that boundary.
- `--backend openai-responses --endpoint /v1/responses` (v0.31.0+) — benchmarks the Responses API, one streamed text request per prompt (no built-in tools, MCP or `previous_response_id`). Reasoning deltas count toward TTFT/ITL; a stream without `response.completed` counts as failed. Do not pass `--extra-body '{"include_reasoning": false}'` on a reasoning model — the hidden reasoning phase lands in TTFT. `--min-p` raises `ValueError` with this backend on v0.31.x; accepted from v0.32.0.
- `--header KEY=VALUE` — arbitrary HTTP headers. Repeatable.
- Auth: `OPENAI_API_KEY` env var auto-injects as Bearer token.

**Load shape:**
- `--num-prompts <N>` — total requests to send. ≥500 for steady-state; ≥2000 for health checks.
- `--request-rate <rps|inf>` — Poisson-arrival rate. `inf` = fire-as-fast-as-possible.
- `--max-concurrency <N>` — cap on in-flight requests. Combine with `--request-rate` for a bounded Poisson; use alone for closed-loop test. **v0.30.0+:** non-positive values (`0` or negative) raise `ValueError` before setup (#54887) — previously `0` was silently accepted and treated as unlimited concurrency while the run reported a limit of zero. Unset (`None`) still means unlimited.
- `--burstiness <float>` — gamma-distribution shape for inter-arrival times. Default 1.0 = Poisson. <1 = bursty spikes, >1 = smoother-than-Poisson.
- `--ramp-up-strategy linear|exponential` + `--ramp-up-start-rps <a>` + `--ramp-up-end-rps <b>` — gradually scale load over the run, useful for finding the breaking point.
- `--num-warmups <N>` — pre-flight requests before measurement. Default 0. Honors `--max-concurrency` during warmup. Sends the **first sampled prompt N times**: it warms CUDA graphs and compile caches for one shape. From v0.35.0 (#66701) each warmup and the `--ready-check-timeout-sec` check carries a unique `cache_salt`, so neither primes the prefix cache and the first measured request is a cache miss; a server that answers HTTP 400/422 to `cache_salt` gets an unsalted retry with a printed warning, and in that case request 0 can hit the cache. On v0.34.0 and earlier the warmups and the ready check cache the first prompt, so request 0 reads a cache hit (its TTFT far too low) — re-baseline prefix-cache runs across that boundary. For shape-diverse warmup run a separate short `bench serve` on the same dataset, then reset the prefix cache (`scripts/bench-sweep.sh` does both).
- `--probe-request-rate <rps>` (v0.27.0, PR #49611, merged 2026-08-01). Default `0.0` = off. Sends single-token text-only probes at this rate **alongside** the main workload, **bypassing `--max-concurrency`**, and reports their latency separately. This is the measurement for "how badly does my heavy workload stall an unrelated small request" — e.g. large-image VLM batches inflating a text request's median. Adds `probe_completed`, `probe_failed`, `probe_median_e2el_ms`, `probe_p99_e2el_ms`, `probe_max_e2el_ms` to the output JSON. **Run probes from a v0.33.0+ client.** On v0.27–v0.32 with `--max-concurrency` set, probes queued for a connection in the main pool, so `probe_*_e2el_ms` include client-side wait and far fewer probes complete; the run duration also counted the last probe sleep, lowering every throughput figure. Discard probe numbers from those versions (#60511). Through v0.35.0 probes also inherit `--extra-body`: a `max_tokens` / `max_completion_tokens` / `max_output_tokens` there overrides the probe's one-token limit, so the probe times its own generation (#66246, open; fix PR #66260 unmerged). On probe runs set output length with dataset flags, not `--extra-body`.
- **Reasoning/thinking benchmarking** (v0.23+, PR #44244, merged 2026-06-03): `--chat-template-kwargs '{"thinking": true}'` forwards kwargs to the tokenizer's `apply_chat_template` **for datasets that render prompts client-side** (`custom`, `speed_bench`). **Do not confuse it with `--extra-body '{"chat_template_kwargs":{"enable_thinking":false}}'`**, which ships the kwargs to the *server* in the request body. Two near-identically-named knobs on opposite sides of the wire: the first only bites when the client renders the prompt, the second only when the server does. Picking the wrong one silently benchmarks the wrong mode. From v0.34.0 chat backends (`openai-chat`, `openai-responses`) never render client-side, so on them only `--extra-body` takes effect.
- **Client/server tokenizer-mismatch auto-correction** (v0.23+, PR #44708, merged 2026-06-08): for the `random` and `prefix_repetition` datasets, `vllm bench serve` detects a client-vs-server tokenizer mismatch and re-aligns the prompts. Before that it was a silent input-length skew — generated token counts did not match what the server saw. Re-baseline before comparing numbers on either dataset across this boundary. A `skipping alignment` warning means it did not run (`troubleshooting.md`).
- **BFCL dataset** (PR #42457, merged 2026-06-10): tool-calling workloads for `vllm bench serve`.
- **Timed trace replay** (v0.21+, vLLM PR #39795 adding Moonshot/Alibaba trace support, merged 2026-05-28): replay a recorded production workload trace with its original inter-arrival timing instead of a synthetic Poisson rate. Highest-fidelity load shape when a real trace is available — preferable to `--request-rate` for reproducing observed traffic.

**Metrics & output:**
- `--percentile-metrics ttft,tpot,itl,e2el` — which metrics to compute percentiles over. Default `ttft,tpot,itl` for generative; `e2el` only for pooling/embedding. **v0.30.0+ (#54136):** also accepts `client_queue_time` and `e2el_including_client_queue`, computed straight from per-request samples rather than the engine metrics object. Both require `--max-concurrency` to be set (they measure semaphore wait — nothing to report otherwise); `e2el_including_client_queue` additionally requires `--request-rate` to be finite (omitted when `--request-rate inf`). Neither is in the default set — request them explicitly.
- **v0.30.0+ credential redaction (#56662):** the printed argument namespace and the `--output-json` PyTorch-benchmark-format metadata now redact `--header` values to `***` before logging. Earlier versions printed `--header` (and, in the multi-turn benchmark, `--api-key`) in full — treat any pre-v0.30.0 CI log or saved JSON that used `--header` as a potential credential leak.
- `--metric-percentiles 50,95,99` — which percentiles. **Default is `99` only** — always pass the list explicitly.
- `--goodput KEY:VALUE ...` — SLO budgets in ms (e.g. `ttft:500 itl:50`). Reports fraction of requests meeting all budgets.
- `--save-result --output-json <file>` — dump structured output.
- `--save-detailed` — include per-request records. Large files; use for forensic analysis.

**Dataset selection:** see `datasets.md` for the full catalog. Common: `--dataset-name sharegpt --dataset-path <file>`, `--dataset-name random --random-input-len 1024 --random-output-len 128`, `--dataset-name custom --dataset-path prod-replay.jsonl`.

**Gotcha:** `--max-concurrency` + `--request-rate` together = bounded Poisson. Actual RPS drops below target if server can't keep up. For a fair saturation measurement, use `--request-rate inf` and observe the concurrency that the server achieves.

## `vllm bench throughput`

Offline batch throughput. No HTTP — spins up the engine in-process and submits all prompts at once. Fast iteration for "does this compile flag help."

**Key flags:**
- `--model <name-or-path>` — required; model to load.
- `--num-prompts 1000` — batch size submitted.
- `--dataset-name sharegpt` — default. See `datasets.md`. The old `--dataset <path>` alias was removed in v0.32.0 — use `--dataset-path`.
- `--random-input-len`, `--random-output-len`, `--random-prefix-len` — lengths for the `random` dataset (defaults 1024 / 128 / 0), which is what runs when no `--dataset-path` is given. From v0.34.0 `--input-len` / `--output-len` / `--prefix-len` apply there again and `--random-*` wins when both are given (#64227). Through v0.33.0 they are silently ignored — the run uses the defaults and only warns "Both --input-len and --random-input-len are specified". `--output-len` applies to `sharegpt` and `hf` on every version, and to `custom`, `custom_audio` and `prefix_repetition` from v0.35.0 (#67288). On v0.28.0–v0.34.0, `--dataset-name prefix_repetition` without all four `--prefix-repetition-*` flags crashes with `TypeError` (they default to numbers from v0.35.0), `--output-len` is ignored on `custom_audio`, and the BlazeEdit HF datasets crash with `AttributeError` (#65583, fixed in v0.35.0).
- `--backend vllm` — default. `hf` / `mii` / `vllm-chat` also available.
- `--async-engine` — use the async engine path for measurement.
- `--lora-path <path>` — measure throughput with a LoRA adapter loaded.
- `--disable-detokenize` — skip detokenization cost, isolates raw generate throughput.
- `--output-json <file>` — structured output. Includes `model_id` from v0.31.0 (same for `bench latency`).

## `vllm bench latency`

Single-batch repeated-measurement latency. Used for kernel-level regression detection.

**Defaults:** `--batch-size 8 --input-len 32 --output-len 128 --num-iters 30 --num-iters-warmup 10`.

**Important gotcha:** **prefix caching is explicitly disabled** in this subcommand to keep latency numbers clean across runs. Do NOT use `latency` to benchmark prefix-cache wins — use `serve` with `--dataset-name prefix_repetition` instead.

**Extra flags:**
- `--profile` — enable PyTorch profiler; writes chrome traces.
- `--disable-detokenize` — as above.

## `vllm bench sweep`

Parameter sweep + SLO-constrained auto-tune. Five sub-modes:

- `sweep serve` — run `bench serve` repeatedly across a parameter grid.
- `sweep serve_workload` — sweep across workload variants (different datasets / lengths).
- `sweep startup` — startup time across configurations.
- `sweep plot` — render results to plots.
- `sweep plot_pareto` — find the Pareto frontier (throughput vs latency).

Typical use: "find the max `--max-concurrency` such that P99 TTFT < 500 ms."

Sub-mode names use underscores — `serve-workload` / `plot-pareto` are rejected. **v0.32.0+:** `sweep serve` and `sweep serve_workload` take `--warmup-num-prompts N` (default `0`: one unmeasured warmup run per parameter combination, saved as `warmup.json`, excluded from the summary — set it) and `--continue-on-error` (record a failed combination in a `.failure.json` and keep sweeping).

## `vllm bench startup`

Measures time from process launch to first-token-ready. Relevant for cold-start latency in autoscaling / serverless deployments. Takes the full set of engine args normally passed to `vllm serve`; it builds the engine in-process, so it excludes the API server, engine-core and worker processes and the first request.

**`--serve-cmd '<vllm serve ...>'` (v0.35.0+, #69076)** times a real server instead: launch → `/health` ready (`ready_time`) and launch → first non-empty text of a streamed `/v1/completions` request (`first_token_time`), for the cold, warmup and warm phases (`--num-iters-cold`, `--num-iters-warmup`, `--num-iters-warm`). Put every engine argument inside the quoted command — an engine flag outside it raises `ValueError`. `--server-ready-timeout` defaults to 1800 s. A start is accepted only when its completion text (and token IDs) match the first start's; any rejected start makes the command exit 1, and an error during a start (server exit, readiness timeout, forced kill) also stops further launches. The port must be free (an already-answering address aborts the run). With `--output-json`, per-start server logs go to a sibling `<name>-logs-*` directory.

## `vllm bench mm-processor`

Multimodal preprocessing latency (image/video/audio encoding before decode starts). Dataset-driven. Counts MM tokens per worker separately and aggregates max latency across workers.

## `vllm bench forward`

v0.33.0+. Times the model forward of an exact batch shape, captured as a one-shot CUDA graph. No server, no scheduler; CPU step overhead is not measured. From v0.35.0 target sampling (rejection sampling for verify rows) is timed by default (#66483) — pass `--exclude-sampler` for the v0.34.0 scope, and re-baseline spec-decode forward numbers across that boundary. Requests use the model's default sampling parameters (`generation_config.json`, overridable with `--generation-config` / `--override-generation-config`); each JSON row records them as `sampling_params`. CUDA only. Use it for a kernel, attention-backend or parallelism A/B at a fixed shape — never report it as a serving number.

- `--case NAME=REQS` (repeatable) — `REQS` is a comma list of `[N*]Q[@K][c][:D]`: `N` requests, query length `Q`, KV length `K` including the query (default `Q`), `c` = chunked prefill (otherwise the prefix counts as a prefix-cache hit), `D` draft tokens. Examples: `decode=32*1@8192`, `prefill=8192`, `mix=8192,32*1@8192`, `verify=16*4@4096:3`. `--shapes <file>` reads cases from JSON or YAML.
- Defaults: `--load-format dummy` (no real weights; load real weights when timing a MoE drafter), `--kv-len-jitter 0.5` (prefix lengths vary ±50%; `0` keeps exact lengths), `--iters 20 --samples 5`.
- `--routing auto` (default): with dummy weights the MoE router is replaced by a synthetic fixture — Zipf-skewed from v0.34.0, equal load per EP rank in v0.33.0 — so re-baseline MoE forward numbers across that boundary, or pass `--routing balanced` to match v0.33.0. `--routing real` uses the model's own gate, and `auto` falls back to it when the model or layout cannot take the fixture (grouped top-k; Zipf also PCP).
- Multi-GPU (DP/TP/EP/PCP/PP): `torchrun --nproc-per-node=N -m vllm.entrypoints.cli.main bench forward ...`, one process per GPU. Reported latency is the maximum across ranks.
- `--speculative-config` adds the drafter (MTP, EAGLE, DSpark, DFlash) to the timing, assuming every draft token is accepted; `--exclude-drafter` drops the drafter from the timing.
- `--output-json <file>` — per-case `median_us`. Rerun any case that logs `unstable timing` (sample medians spread > 0.5%). `--profile-dir DIR` writes a Perfetto trace and per-kernel GPU time for each case; compare two runs with `python -m vllm.benchmarks.forward.profile A.kernels.json B.kernels.json`.
