---
name: vllm-gemma-4-31b
allowed-tools: Bash, Read, Write, Edit, Grep, Glob
description: |-
  Operating-point reference for serving Gemma 4 31B on vLLM — TP sizing, max_model_len, max_num_seqs, gpu_memory_utilization, kv_cache_dtype, EAGLE3 spec-dec, chat_template choice.
when_to_use: |-
  When the user mentions Gemma 4 31B in the context of vLLM deployment, tuning, or performance.
---

# Gemma 4 31B on vLLM — operating-point reference

> **Frozen 2026-12-09:** facts as of that date (vLLM v0.35.0), not maintained. Re-check flags and versions against the current vLLM release before reusing this operating point.

**One model, measured.** This is a worked operating point, not the general
method. The reusable machinery lives in the `vllm` plugin: flag and env
semantics in **`vllm-configuration`**, the K8s/container manifest in
**`vllm-deployment`**, reproducing or re-measuring these numbers in
**`vllm-benchmarking`**, and the prompt-side template in
**`vllm-chat-templates`**. Deploying a *different* model? Use those, not this.


For platform engineers deploying `google/gemma-4-31B-it` (BF16, FP8) or its
community quants (e.g. `cyankiwi/gemma-4-31B-it-AWQ-4bit`,
`RedHatAI/*-Gemma-4-31B-*`) on vLLM 0.29.0+ (version gates below).
Pulls together measurements from a 2× H100 SXM5 80GB (NVLink) audit on
2026-04-30 — **taken on vLLM 0.20.0
and not re-run since** (see `references/bench-numbers.md`; the shape of the
curves has held, but treat the absolute figures as 0.20.0 observations) — and
the upstream constraints that shape the answer.

## Engine version gates

Run vLLM 0.29.0 or newer. Set no upper bound.

| Engine | What changes for Gemma 4 31B | Action |
|---|---|---|
| ≤ v0.28.x | Trailing `<turn\|>` / `enable_thinking` leak ([#49955](https://github.com/vllm-project/vllm/issues/49955), fixed by [#52430](https://github.com/vllm-project/vllm/pull/52430) in v0.29.0); no multimodal-prefix Triton fix (#53147, v0.30.0, fact #1) | Do not pin |
| v0.29.0 – v0.33.0 | MRv2 reserves CUDA-graph memory ([#53306](https://github.com/vllm-project/vllm/pull/53306)); [#50159](https://github.com/vllm-project/vllm/issues/50159) closed unfixed by the stale bot | After each engine upgrade, run a saturating-load test at the chosen `--gpu-memory-utilization`; on OOM, pitfall index row "OOM under saturating load" |
| v0.34.0+ | Model Runner V1 removed; KV cache sized after CUDA-graph capture and warmup (extensible KV cache, on by default); default `--block-size` 64 | Unset `VLLM_USE_V2_MODEL_RUNNER` (any value but `1` fails at startup). Drop `--gpu-memory-utilization` from the recipes unless other processes share the GPU (unset resolves to 1.0; an explicit value caps the KV cache). Leave `--block-size` unset: the FP8-KV FA4 path for the 512-dim layers on H100/H200 needs a multiple of 64 |
| v0.35.0+ | Official images move to Python 3.14 and CUDA 13.2.1 | Rebuild custom layers or mounts that carry Python 3.12 packages |

The 0.94 util cliff, the 0.97 capture OOM and the boot ceiling in this skill
hold for v0.33.0 and older, or with `--no-enable-extensible-kv-cache`.

## Three load-bearing facts

1. **Gemma 4 has heterogeneous head_dim (256 sliding / 512 global)**, so
   vLLM picks the attention backend itself (`Gemma4Config` in
   `vllm/model_executor/models/config.py`). Leave `--attention-backend`
   unset and read the startup log line `Gemma4 model has heterogeneous head
   dimensions …`:
   - `FA4 not available, forcing TRITON_ATTN backend` (v0.35.0+: `FA4 is
     unavailable for this configuration, forcing TRITON_ATTN backend`) — every
     layer on Triton. This is the path the v0.20.0 audit and its numbers ran
     on. v0.35.0+ also lands here under `VLLM_BATCH_INVARIANT=1`; an NVFP4 KV
     cache gets FLASHINFER instead.
   - `Using FA4 for all layers …` — FA4 available, not the SM90 + FP8-KV case.
   - **v0.31.0+, H100/H200 with `--kv-cache-dtype fp8`** (both recipes):
     `Using per-layer FA3/FA4 selection for FP8 KV cache on SM90` — causal
     text runs FA3 (256) / FA4 (512); multimodal-prefix requests run
     TRITON_ATTN (#53175). A different kernel path: re-bench, do not reuse
     these numbers. v0.34.0 runs the 512-dim layers with FA4 FP8 MMA (#60372)
     — another path change. The Triton path gained the multimodal-prefix
     sliding-window fix in v0.30.0 (#53147, up to 3-4x E2E) and the FP8-KV
     softmax-underflow fix in v0.32.0 (#60156) — automatic, no flag.
2. **Throughput plateaus at batch=64 on H100, batch=128 on H200.** This is
   *not* a hardcoded vLLM cap — it's HBM-bandwidth-bound saturation. H100
   SXM5 has ~3.35 TB/s HBM3, H200 has ~4.8 TB/s HBM3e (~43% more). The
   bandwidth ratio approximately matches the batch ratio. See
   `references/hbm-saturation.md` for the source-code investigation
   (`get_batch_defaults()` in vllm/engine/arg_utils.py is the only
   hardware-aware batch default in the engine; H100 and H200 take the
   *same* code path through v0.35.0). **Don't set
   `max_num_seqs` above the bandwidth knee** — it just inflates TPOT and
   TTFT without moving throughput.
3. **Serve Google's canonical chat template via `--chat-template`; never the
   one bundled in the cyankiwi quant.** That bundled file is frozen at the
   2026-04-30 canonical (`94899c0f…`), 114 lines behind, and silently drops
   `preserve_thinking`, the turn-closure fix and the thought re-open after
   `tool_response`. Pin google revision `68abe480` (sha256 `ae53464b…8de4c6d4`);
   treat a hash change on `main` as a re-vet trigger, not an auto-adopt. Do NOT
   strip the `\n` before `<channel|>` (7%+ tool-calling regression). A
   pre-2026-07-21 `--revision` pin of a cyankiwi repo 404s (history squashed) —
   re-pin to `6f1b616c` (AWQ-4bit) / `e0814036` (qat-AWQ-INT4). Defect list,
   hash chain, re-vet commands and watched template PRs:
   `references/chat-template-drift.md`. Do NOT add
   `--trust-request-chat-template` unless every client is trusted: a
   request-supplied `chat_template` replaces the `--chat-template` pin, and
   below v0.32.0 rendering is unbounded, so one hostile template blocks every
   chat endpoint until restart (CVE-2026-115911).

## Decision guide — which TP for which workload

| Prod traffic shape | Deploy | Why |
|---|---|---|
| Short chat (≤4K input), many concurrent users | **2× TP=1 LIGHT**, one per H100 | 408 tok/s/H100 × 2 = 816 tok/s aggregate vs TP=2's 745 (per-H100 TP=2 has ~9% TP communication overhead) |
| Long context (≥16K input), document summarization, RAG | **1× TP=2 PUSH** | Same long-ctx aggregate throughput (~284 tok/s) but **2-3× faster TTFT** (58-137s vs 200-319s), single endpoint, can serve documents up to 256K. **TP=1 cannot serve docs >100K** at all (per-card KV is only ~102K) |
| Mixed (chat + occasional long doc) | **1× TP=2 PUSH** | Versatile; small short-ctx penalty (~10%) acceptable for long-doc capability |
| Per-H100 cost-efficiency only | **TP=1 LIGHT** | Best $/tok at short context |
| Latency-sensitive single-user | **TP=2** | Always lower TPOT (78–193 ms vs 141–201 ms) |

## Operating-point recipes — copy-paste ready

### LIGHT — short-mostly chat, max throughput per H100

Run **2 replicas** on a 2-H100 box, one pinned per GPU via
`--gpus device=N`. Two endpoints (port 8000 + 8001 for example).

```bash
vllm serve cyankiwi/gemma-4-31B-it-AWQ-4bit \
  --tensor-parallel-size 1 \
  --max-model-len 32768 \
  --gpu-memory-utilization 0.85 \
  --max-num-seqs 64 \
  --max-num-batched-tokens 8192 \
  --kv-cache-dtype fp8 \
  --chat-template /path/to/google-31b-chat-template.jinja \
  --enable-auto-tool-choice \
  --reasoning-parser gemma4 --tool-call-parser gemma4 \
  --speculative-config '{"method":"eagle3","model":"RedHatAI/gemma-4-31B-it-speculator.eagle3","num_speculative_tokens":3}' \
  --no-scheduler-reserve-full-isl
```

Headline numbers per H100 (random 4K input / 512 output, EAGLE3 acceptance ~43%
on random — would be 50–80% on real chat):
- **408 tok/s output** (3688 tok/s total)
- **TPOT mean 141 ms** at concurrency 64-80
- KV cache size: ~85K tokens at fp8

### PUSH — long-context RAG / document summarization

Run **1 replica** spanning both H100s. Single endpoint. Accepts any
prompt up to the architectural max (262144 tokens).

```bash
vllm serve cyankiwi/gemma-4-31B-it-AWQ-4bit \
  --tensor-parallel-size 2 \
  --max-model-len 262144 \
  --gpu-memory-utilization 0.94 \
  --max-num-seqs 256 \
  --max-num-batched-tokens 16384 \
  --kv-cache-dtype fp8 \
  --chat-template /path/to/google-31b-chat-template.jinja \
  --enable-auto-tool-choice \
  --reasoning-parser gemma4 --tool-call-parser gemma4 \
  --speculative-config '{"method":"eagle3","model":"RedHatAI/gemma-4-31B-it-speculator.eagle3","num_speculative_tokens":3}' \
  --no-scheduler-reserve-full-isl
```

**Why these specific values:**

- `gpu-memory-utilization 0.94` — measured cliff. **0.95+ runtime-OOMs**
  during cudagraph capture for the 35 default capture sizes × max_num_seqs=256.
  0.94 leaves ~1.8 GB headroom per card.
- `max-model-len 262144` — Gemma 4 architectural max (`text_config.max_position_embeddings`).
  Engine reports `Maximum concurrency for 262,144 tokens per request: 6.11x`
  meaning ~6 simultaneous full-context requests fit. Real prod will see
  more concurrency since few prompts hit the full max.
- `max-num-seqs 256` — past the HBM-bandwidth knee (~128 on H100 effective
  for TP=2), but the chunked-prefill scheduler caps actual in-flight at
  ~100 anyway. Keep this high; it's headroom, not a binding constraint.

Headline numbers (TP=2 PUSH):
- Short ctx (4K/512): **729 tok/s output, ~144 ms TPOT** @ c=128 — ~2% below
  TP=2 at the LIGHT flags (741 tok/s, 78 ms TPOT); the larger max-model-len and
  max-num-seqs double TPOT
- Long ctx (16K/1K): **284 tok/s output @ c=128, ~193 ms TPOT, ~137s TTFT**
- KV cache: 244K tokens at fp8 / 0.94 util
- Saturation point: c=128 (engine self-caps in-flight at ~100)

### H200 141GB — start point, not a measured recipe

No H200 run backs a recipe here. Start from the H100 recipe for the workload,
set `--max-num-seqs 128` (the H200 knee, fact #2), then find the knee and the
util cliff on the target box — do not reuse the H100 values:

```bash
for c in 64 96 128 192; do
  vllm bench serve --backend openai-chat --endpoint /v1/chat/completions \
    --model cyankiwi/gemma-4-31B-it-AWQ-4bit --dataset-name random \
    --random-input-len 4096 --random-output-len 512 \
    --num-prompts 400 --num-warmups 5 --max-concurrency "$c"
done
```

Keep the smallest `max_num_seqs` past which output tok/s stays flat while TPOT
keeps rising. Raise `--gpu-memory-utilization` in 0.01 steps from 0.90 and stop
at the first boot or capture OOM minus 0.01 (pitfall index).

## Coming from gemma-3-27B-fp8

Do not port a gemma-3-27B-fp8 TP choice. Where that model favours TP=2 on
H100/H200, Gemma 4 31B AWQ-4bit favours TP=1 on short context (table above).
Re-bench on the target hardware. Candidate mechanisms (unmeasured) and the
open bench questions: `references/open-questions.md`.

## Pitfalls — index

Each row is a failure that has already burned a deploy. Act on the row; read
the named section of `references/pitfalls.md` for mechanism, test and source
before changing a deploy on it.

| Symptom | Affected | Action | Section |
|---|---|---|---|
| `reasoning_content: ""` on tool-turn continuations, thinking on (template ≥ `68abe480`) | v0.24.0+ (CoT leaks into `content` on ≤ 0.23) | Accept, or test the tool-terminated prompt shape when the client needs CoT | Tool calling |
| Trailing `<turn\|>` in streamed output | ≤ v0.28.x; root cause fixed in v0.29.0 | Send `enable_thinking` explicitly on every request; probe with `stream=true` | Tool calling |
| Named / `required` `tool_choice` answered in prose, `tool_calls: null` | v0.24.0 – v0.35.0 | Validate that the tool call exists before acting on it | Tool calling |
| Tool call dropped when the model emits `<\|tool_call>:name{…}` | < v0.30.0 | Take v0.30.0+ | Tool calling |
| Long streamed string tool arguments arrive in one late fragment, parser CPU quadratic | < v0.33.0 | Take v0.33.0+ | Tool calling |
| EAGLE3 acceptance collapses | any; non-English traffic or TP rank disagreement | Compare to ~43 % random / 50–72 % MT-Bench after every upgrade; no spec-dec for non-English | Speculative decoding |
| Acceptance looks low in a benchmark | random dataset | Bench acceptance on MT-Bench / ShareGPT, never random | Speculative decoding |
| MTP drafter, 0 % acceptance | AWQ / any quantized target | Use EAGLE3 on quantized targets | Speculative decoding |
| `ValueError` at init with `parallel_drafting:true` | v0.30.0+ with the EAGLE3 checkpoint | Do not pass `parallel_drafting` | Speculative decoding |
| DFlash fails on sm_89 (Ada) | Ada | Use EAGLE3 | Speculative decoding |
| Boot refused at `--max-model-len`, "estimated maximum" in the error | any | Set max-model-len to that maximum minus 5 % | Memory, boot |
| Boot succeeds only on retry | any | Treat restart-1 as a config failure; lower max-model-len, util or max-num-seqs | Memory, boot |
| OOM in CUDA-graph capture at util 0.97 (TP=2, max-num-seqs 256) | ≤ v0.33.0 sizing | Stay at 0.94 | Memory, boot |
| OOM under saturating load after an engine upgrade (MRv2 capture headroom) | v0.26.0 – v0.33.0 | Lower util by ~0.01 (≥0.5 GiB/GPU), `VLLM_USE_V2_MODEL_RUNNER=0`, or `--enforce-eager` | Memory, boot |
| OOM on the first image request at util 0.94 | 16 GB cards; any multimodal traffic | Util 0.90–0.92 for multimodal | Multimodal |
| Encoder CUDA graph: capture OOM, wrong embeddings, `pad_pixel_values` size mismatch | v0.27.0 – v0.32.0 | Leave `cudagraph_mm_encoder` off below v0.33.0 | Multimodal |
| HTTP 500 and dead engine core on the first image with `--quantization fp8` | ≤ v0.33.0 | Take v0.34.0+, or keep images and video off online-FP8 | Multimodal |
| HTTP 400 on a video or image request | v0.35.0+ | Raise `VLLM_MAX_MEDIA_PREPROCESSING_BYTES` (default 715827880) only for a trusted large video; with `do_resize` false send aligned dimensions and a grid within `max_soft_tokens` | Multimodal |

## Stock parsers vs an out-of-tree Rust parser plugin

**Use the stock `gemma4` reasoning and tool parsers on vLLM ≥ 0.24.0** unless
the client needs CoT visibility or hard forced-`tool_choice` guarantees. Stock
caveats, both in the pitfall index: CoT is silently dropped on tool-turn
continuations (no leak), and named/`required` `tool_choice` is parsed as
`auto` with no grammar.

Head-to-head on 2× H100 (vLLM 0.20.0, canonical template; thinking + tools and
happy-path forced `tool_choice` re-checked on v0.25.1):

| Measure | Result |
|---|---|
| Correctness | stock passes every lane the plugin passes (`xgrammar_schema_enforce`, `image_token_in_output`, 6 parser-suite + 9 multimodal lanes) |
| Throughput, TPOT mean | identical within noise (<1%) |
| TPOT P99 | plugin ~8-11% lower in 3 of 3 runs (no Python GIL/GC pauses) |

## References

- `references/hbm-saturation.md` — vLLM source-code investigation, GH issues, the bandwidth-bound saturation explanation
- `references/chat-template-drift.md` — canonical vs bundled template: defect list, vetted pins, re-vet commands, hash chain
- `references/open-questions.md` — unmeasured mechanisms (gemma-3 vs gemma-4 TP curve) and bench questions still open
- `references/pitfalls.md` — every pitfall in the index: mechanism, affected versions, test, fix
- `references/bench-numbers.md` — full benchmark table from the 2026-04-30 2× H100 audit, all 12+ data points
- `references/sources.md` — index of upstream URLs (HF model + chat_template, vLLM source paths, GH issues / PRs) with pins and one `Freshened:` date; provenance only, not needed mid-task
