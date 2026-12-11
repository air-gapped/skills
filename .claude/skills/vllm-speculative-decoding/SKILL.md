---
name: vllm-speculative-decoding
allowed-tools: Bash, Read, Write, Edit, Grep, Glob
description: |-
  Pick, configure, tune, monitor vLLM speculative decoding in production. Eleven built-in SpeculativeMethod options at v0.35.0 (ngram, ngram_gpu, draft_model, dfly, suffix, eagle, eagle3, dflash, dspark, mtp, extract_hidden_states, plus plugin-registered ones; custom_class, medusa and mlp_speculator removed), `--speculative-config` JSON schema, which methods pair with which target model family, Prometheus acceptance metric surface, version gates, composability with chunked prefill / PP / LoRA / FP8 / structured outputs, Arctic Inference (suffix on ≤ v0.33.x), where spec-dec stops paying at high batch.
when_to_use: |-
  Trigger on speculative decoding, draft model, EAGLE/EAGLE-2/EAGLE-3, MTP/multi-token prediction, deepseek_mtp, glm4_moe_mtp, qwen3_next_mtp, Medusa, MLPSpeculator, DFlash, suffix decoding, ngram speculation, acceptance rate / AL, -sc, --num-speculative-tokens, prompt_lookup_min/max, draft_tensor_parallel_size, parallel_drafting, vllm:spec_decode_num_drafts, vllm:spec_decode_num_accepted_tokens, SuffixDecodingCache, P-EAGLE, PARD, dynamic-K, rejection_sample_method. Low-acceptance troubleshooting, BS>=32 regressions, method-selection decisions, air-gapped draft-checkpoint sourcing. Also implicit — "speed up decode", "draft model for X", "audit spec dec", "deploy-memo speculative", "can we get more tokens/sec".
---

# vLLM speculative decoding — operator skill

For production vLLM operators deciding which speculative method fits a given
model + workload, configuring it correctly, wiring the acceptance metrics into
their dashboards, and diagnosing why a deployment isn't seeing the expected
speedup.

## When spec-dec wins, when it loses

Spec-dec amortises memory-bandwidth-bound decode by letting a cheap proposer
guess k tokens that a single target-model forward can verify in parallel.

- **Wins at low concurrency (BS 1–8)**: decode is bandwidth-bound, k verified
  tokens per target step → 1.5–3× throughput on a well-matched target+drafter.
  EAGLE-3 on Llama-3.1-8B: +32% TPOT over EAGLE-1 at BS=4 (vLLM v0.11.1+, PR
  #25916). DFlash on Qwen3-8B: 3.5× at BS=1, 1.6× at BS=32 (PR #36847).
- **Hurts at high concurrency (BS ≥ 32)**: target becomes compute-bound, draft
  latency is no longer hidden, rejections waste GPU time. Red Hat, Snowflake
  and the P-EAGLE author all report this. Gate spec-dec to the low-concurrency
  tier of a disagg or multi-tenant deployment, or step K down with batch size:
  `"num_speculative_tokens_per_batch_size": [[1,16,3],[17,32,1],[33,512,0]]`
  (v0.24.0+; K=0 turns drafting off in that range; dropped for MoE targets
  with `--data-parallel-size > 1`, kept for dense targets from v0.35.0). There is
  no `disable_by_batch_size` key.
- **Domain mismatch sinks acceptance**: stock EAGLE-3 checkpoints are chat-tuned.
  Code / agentic / RL-rollout workloads see AL drop from ~3 to ~2. Measure on
  actual traffic before trusting vendor numbers.

## Method selection

Pick once by target-model family and workload shape. Full per-method detail in
`references/methods.md`; MTP in `references/mtp.md`; EAGLE-3 specifics including
P-EAGLE in `references/eagle3.md`; DFlash in `references/dflash.md`; Arctic
plugin and suffix in `references/arctic-inference.md`. **To train a custom
EAGLE-3 / DFlash drafter (vs. picking a published one), see
`references/training-data-recipes.md` for the recipe families published
drafters use, by target family.**

| Situation | Pick | Why |
|---|---|---|
| Target ships MTP heads (DeepSeek V3/R1/V3.2, GLM-4.5/4.6 MoE, Qwen3-Next, Qwen3.5, Nemotron-H, MiMo, ERNIE 4.5, EXAONE-MoE, LongCat-Flash, Pangu-Ultra-MoE, Step-3.5, Step-5, **Kimi K3**, **Inkling**, MiniMax-M3, Bailing-hybrid, Gemma 4, Nemotron Shortcut, HY4) | `mtp` | Heads trained during pretraining, no second checkpoint, best AL. Authoritative list: `MTPModelTypes` in `vllm/config/speculative.py` — 30 entries (incl. `mtp`) at v0.35.0. **DeepSeek V4.1 uses `dspark`, not `mtp`** (`mtp` raises a ValueError) |
| Qwen3 / Llama / DeepSeek / gpt-oss / Kimi K2 / Minimax M2 / Gemma 4 / Nemotron-H target on B200 class | `dflash` | Block-diffusion parallel drafter, 2.5–4.6× at BS=1, v0.20+ |
| Tencent HY4 / HY4 Flash checkpoint that ships DFly weights | `dfly` | Checkpoint-native drafter (hidden states + sparse-attention indices + shared KV); v0.35.0+, NVIDIA or AMD gfx950, no LoRA. `references/methods.md` §7b |
| Qwen target with a DSpine checkpoint | `dflash` | DSpine serves on the DFlash path; checkpoint metadata selects it; `draft_tensor_parallel_size` must equal the target's; v0.35.0+ |
| Same list above, want mature / pre-trained head | `eagle3` | Current SOTA model-based method for listed families (v0.11.1+) |
| Agentic / code-editing / RL-rollout workload with repetition | `suffix` | Model-free suffix matching, 1.8–4.5× on SWE-Bench (published numbers, Arctic-based). Built in on GPU from v0.34.0; ≤ v0.33.x needs `pip install arctic-inference` |
| No pre-trained head, have a good tiny model (≤2B) in same family | `draft_model` | Runs full LM as drafter; TP must match target |
| Quick win, no drafter of any kind | `ngram_gpu` (v0.18+) or `ngram` | Prefix-matching only; fine for repetitive prompts, skip for open chat |
| Medusa or MLP-speculator checkpoint, P-EAGLE or PARD drafter | none on ≥ v0.33.0 (P-EAGLE/PARD: ≥ v0.34.0) | Config validation rejects them. Retrain as `eagle3`, or pin ≤ v0.32.x (≤ v0.33.x for P-EAGLE/PARD) |

**EAGLE-3 / DFlash target support is a capability interface, not a name list.**
To answer "is my model supported?", grep the target's model class for `SupportsEagle3`
(`vllm/model_executor/models/interfaces.py`); do not look for the model name in
`vllm/config/speculative.py`. Without the interface, load fails with
`RuntimeError("Model does not support EAGLE3 interface")`
(`vllm/v1/worker/gpu/spec_decode/eagle/eagle3_utils.py`). Models pick their aux layers
via `get_eagle3_default_aux_hidden_state_layers()` / `set_aux_hidden_state_layers()`.

## Canonical `--speculative-config` shapes

Single source of truth: **`--speculative-config` JSON** (or `-sc` alias, v0.19+).
Legacy `--speculative-model` / `--num-speculative-tokens` CLI is deprecated.

```bash
# EAGLE-3 (the default "give me more tokens" choice in 2026)
vllm serve meta-llama/Llama-3.1-8B-Instruct \
  --speculative-config '{"method":"eagle3","model":"yuhuili/EAGLE3-LLaMA3.1-Instruct-8B","num_speculative_tokens":3}'

# MTP (target model has native heads — model field not set)
vllm serve deepseek-ai/DeepSeek-V3 \
  --speculative-config '{"method":"mtp","num_speculative_tokens":1}'

# DFlash (Qwen3 on B200)
vllm serve Qwen/Qwen3-8B \
  --attention-backend flash_attn \
  --speculative-config '{"method":"dflash","model":"<dflash-checkpoint>","num_speculative_tokens":15}'

# Suffix decoding (agentic / code workloads). v0.34.0+: GPU, no extra package.
# Every draft slot is verified, so keep N small (default 8); ≤ v0.33.x: pip install arctic-inference, N up to 32
vllm serve <target> \
  --speculative-config '{"method":"suffix","num_speculative_tokens":8}'

# N-gram GPU (v0.18+, model-free, repetitive prompts)
vllm serve <target> \
  --speculative-config '{"method":"ngram_gpu","num_speculative_tokens":5,"prompt_lookup_min":2,"prompt_lookup_max":5}'

# Draft model (own tiny same-family LM, TP must match target)
vllm serve <target> \
  --speculative-config '{"method":"draft_model","model":"<tiny-model>","num_speculative_tokens":4}'
```

`num_speculative_tokens` tuning guidance in `references/methods.md`. `n_predict`
interaction for MTP (multiples-of-N rule) in `references/mtp.md`.

## Acceptance-rate metric surface

vLLM emits six spec-dec metrics on `/metrics` from v0.35.0 (four before;
`vllm/v1/spec_decode/metrics.py`). Every production spec-dec deployment
should scrape and dashboard all of them:

| Metric | Type | Purpose |
|---|---|---|
| `vllm:spec_decode_num_drafts` | Counter | Spec-dec invocations |
| `vllm:spec_decode_num_draft_tokens` | Counter | Tokens proposed by drafter |
| `vllm:spec_decode_num_accepted_tokens` | Counter | Tokens accepted after verification |
| `vllm:spec_decode_num_accepted_tokens_per_pos` | Counter (label: position) | Per-position acceptance (position 0 to num_speculative_tokens-1) |
| `vllm:spec_decode_num_verified_tokens` (v0.35.0+) | Counter | Draft tokens the target forward actually checked; below `num_draft_tokens` when adaptive verification skips slots |
| `vllm:spec_decode_num_verified_tokens_per_pos` (v0.35.0+) | Counter (label: position) | Per-position verified count |

Counters export with `_total` suffix (prometheus_client convention).

**Per-request acceptance, v0.29.0+.** Those counters are server-wide, so they
cannot tell one bad workload from a uniformly bad drafter — which is the first
question low acceptance raises. From **v0.29.0**
([#48915](https://github.com/vllm-project/vllm/pull/48915), not in v0.28.0), start the server with
`--per-request-spec-decode-metrics summary` (or `detailed`) and each response
carries its own stats in the top-level `metrics` object under
`speculative_decoding`, including `mean_acceptance_length` (and, from v0.35.0, `num_verified_draft_tokens`) — on the OpenAI
endpoints, and from v0.31.0 also on `/inference/v1/generate` (#43310; streaming:
final usage chunk only, with `stream_options.include_usage`). On v0.29.0–v0.31.x
streaming responses intermittently omit it (#55708) — attribute per request
only on ≥ v0.32.0. **Off by default and
the response is byte-identical when off**, so turning it on is safe to trial and
has to be turned on deliberately — it is a server-start flag, not per-request.
Use it to attribute acceptance before tuning anything global.

**PromQL recipes (from the `SpecDecodingProm` docstring, `metrics.py:177-196`):**

```promql
# Acceptance rate
rate(vllm:spec_decode_num_accepted_tokens_total[5m]) /
rate(vllm:spec_decode_num_draft_tokens_total[5m])

# Mean acceptance length (+1 for the bonus target token)
1 + (
  rate(vllm:spec_decode_num_accepted_tokens_total[5m]) /
  rate(vllm:spec_decode_num_drafts_total[5m])
)

# Per-position acceptance — watch the tail falloff
rate(vllm:spec_decode_num_accepted_tokens_per_pos_total[5m]) /
rate(vllm:spec_decode_num_drafts_total[5m])

# v0.35.0+, adaptive verification on: judge the drafter on tokens that were
# actually verified, not on everything proposed
rate(vllm:spec_decode_num_accepted_tokens_total[5m]) /
rate(vllm:spec_decode_num_verified_tokens_total[5m])
```

**Expected steady-state acceptance** (rough bands — measure actuals):
- EAGLE-3 / MTP: 0.75–0.92
- DFlash: 0.80–0.90
- Draft model (well-matched): 0.70–0.85
- ngram / ngram_gpu: 0.30–0.60 (higher on repetitive prompts)
- **Alert if below 0.50** — drafter divergence, tokenizer mismatch, or temperature drift.

Alertmanager templates, Grafana-panel layout, and cross-metric diagnostics
(AL-falling-while-KV-growing, acceptance-stable-but-throughput-flat, etc.) in
`references/metrics.md`.

Smoke-check a live endpoint with `${CLAUDE_SKILL_DIR}/scripts/check-spec-decode.sh <base-url>`.

## Version floors

Full per-release gate table (v0.11.1 → v0.35.0, with PR numbers):
`references/version-gates.md` — load it before pinning or upgrading an image.
Floors that change what to deploy today:

| Running | Symptom | Action |
|---|---|---|
| < v0.24.0 | Remote DoS via invalid recovered-token reinjection (#44744) | Upgrade any internet-reachable spec-dec endpoint to ≥ v0.24.0 |
| < v0.30.0 | `eagle3` + `pipeline_parallel_size > 1` rejected; MRV2 silently ignores the drafter's own `moe_backend` / `attention_backend` | Upgrade to ≥ v0.30.0 |
| v0.30.x | Dense drafter + EP-enabled MoE target fails startup: *"Number of experts in the model must be greater than 0 when expert parallelism is enabled"* | Upgrade to ≥ v0.31.0 |
| < v0.31.0 | P/D (KV connector) deployment with MTP stalls under KV pressure (#57104) | Upgrade to ≥ v0.31.0 |
| < v0.32.0 | `ngram` / `ngram_gpu` on a hybrid recurrent-state target (GDN, Mamba2 or KDA layers) silently corrupts output — wrong tokens at temperature 0, no error (#56531) | Upgrade to ≥ v0.32.0; until then use no n-gram drafting on those targets |
| < v0.33.0 | Drafter published for a shorter context than the target is served with (`dflash`, `dspark`, `mtp`, `draft_model` on MRV2): engine dies with `CUDA error: an illegal memory access` on the first request past the drafter's limit | Upgrade to v0.33.0, or cap `--max-model-len` at the drafter's `max_position_embeddings` |
| < v0.34.0 | Remote DoS via speculative-token padding to -1 (GHSA-55m4-88pw-2875, high) | Upgrade any internet-reachable spec-dec endpoint to ≥ v0.34.0 |
| v0.32.x | `method: "ngram"` silently runs with async scheduling off (log: *"Async scheduling not supported with ngram-based speculative decoding and will be disabled"*) | Use `ngram_gpu`, or upgrade to v0.33.0 |
| v0.32.0–v0.33.x | DFlash-family draft (`dflash`, DFlash2, LiLiCorr) on a hybrid attention + recurrent target: acceptance ≈ 0 under the default `FULL_AND_PIECEWISE` CUDA graphs, output still correct, throughput below no-spec (#64059) | Upgrade to ≥ v0.34.0, or `--compilation-config '{"cudagraph_mode":"PIECEWISE"}'` |
| ≥ v0.33.0 | Serving a Speculators checkpoint directly fails when its metadata names a local verifier (#61587) | Serve the verifier as the model and pass the checkpoint in `--speculative-config` (§Air-gapped operation) |
| ≥ v0.33.0 | `method: "medusa"` / `"mlp_speculator"`, or a Medusa / MLP-speculator draft checkpoint, fails config validation | Move the deployment to `eagle3` before upgrading |
| ≥ v0.34.0 | Model Runner V1 is gone: `VLLM_USE_V2_MODEL_RUNNER` set to anything but `1` fails startup. Rejected configs: `method: "custom_class"` (use a plugin-registered method), `use_heterogeneous_vocab` (TLI), `disable_padded_drafter_batch`, `parallel_drafting: true` on anything but `dflash`/`dspark` (P-EAGLE, PARD). `parallel_drafting` is deprecated and a no-op | Delete the keys; pin ≤ v0.33.x if the deployment needs TLI, P-EAGLE or PARD |
| ≥ v0.35.0 | `disable_lookahead_block_hashes` / `disable_eagle_block_drop` removed; `eagle`/`eagle3`/`mtp` prefix hits always use lookahead hashes | Delete both keys; make KV-event consumers hash with `lookahead_token_ids` |
| ≥ v0.34.0 | `suffix` drafts are verified in every slot (no per-request dynamic length) and the corpus of finished responses is shared across tenants, `cache_salt` and LoRA adapters | `num_speculative_tokens` ≈ 8, or `enable_adaptive_verification`; `suffix_decoding_corpus_tokens: 0` where requests must not influence each other |

## Critical pitfalls

The "wins/loses" section above covers BS regime and domain mismatch. The
method-selection matrix covers TP constraints. The items below are the silent-behaviour and version-specific
traps not captured by those.

1. **Leave `draft_tensor_parallel_size` unset for `draft_model`** so it equals
   the target TP. ≤ v0.33.x raised a hard `ValueError` on a mismatch (torch.compile
   cache collision between ranks); v0.34.0 has no such check. Every method
   defaults the draft TP to the target TP; an explicit value must be 1 or the
   target TP (`speculative.py::_verify_and_get_draft_tp`).
2. **MTP `num_speculative_tokens` > model's native `n_predict`** must be a
   *multiple* of `n_predict` — hard `ValueError` *"must be divisible by
   n_predict"* (`SpeculatorConfig.resolve_num_speculative_tokens`); vLLM re-runs the MTP
   layer. Any value > 1 also logs *"will run multiple times of forward on same
   MTP layer, which may result in lower acceptance rate"* (not for
   `step3p5_mtp`/`step5_mtp`/`inkling_mtp`). DeepSeek-V3 ships `n_predict=1` so asking for
   5 runs the layer 5× sequentially.
3. **DeepSeek-V3.2 MTP no longer forces `enforce_eager=True`** (gone from
   `config/speculative.py` since v0.30.0). Remove any
   `--enforce-eager` a runbook added for V3.2 MTP; it now only costs CUDA graphs.
4. **DFlash requires `--attention-backend flash_attn`** — Triton and
   FlashInfer-TRTLLM don't support the non-causal cross-attention path.
5. **MTP model-specific method names are deprecated.** `deepseek_mtp`,
   `glm4_moe_mtp`, `qwen3_next_mtp`, etc. all unified under `method: "mtp"`
   (PR #25232). Old names still work but log deprecation.
6. **Logprob stability is not guaranteed** with spec-dec. If downstream eval
   requires reproducible logprobs, disable spec-dec. Lossless *token*
   guarantee holds "up to hardware numerics" — and only with
   `rejection_sample_method` `standard`, or `block` on ≥ v0.33.0 (earlier
   MRV2 builds bias block-verified sampling, #61161). `"fly"` (v0.33.0+) and
   `"synthetic"` commit draft tokens the target rejected: never set them where
   output must match the target, and never with `suffix` on a shared endpoint
   (suffix drafts are other requests' responses, so they can be emitted
   verbatim to another tenant). `suffix_decoding_corpus_tokens: 0` (v0.34.0+, or
   `suffix_decoding_max_cached_requests: 0`; ≤ v0.33.x only the latter) removes the shared
   corpus; v0.34.0 and v0.35.0 do not isolate it per `cache_salt` or LoRA adapter, and
   adds no guard against combining it with these methods (#66629, open).
7. **Draft/target tokenizer mismatch destroys acceptance.** The `draft_model`
   validator checks vocab size, not token-id alignment: pick a drafter from the
   target's tokenizer family. v0.34.0 rejects a draft whose vocabulary size
   differs from the target's. Different-but-overlapping vocabularies (TLI,
   `"use_heterogeneous_vocab": true`) work only on v0.25.0–v0.33.x
   (`method: "draft_model"`, greedy draft sampling); v0.34.0 removed it.
   Detail: `references/methods.md`.
8. **Quantization mismatch**: drafter in FP16 + target in FP8 is fine;
   drafter in INT4 + target in FP8 causes AL collapse. Align where possible,
   or measure before adopting. **DSpark exception (v0.27.1+):** the Markov head
   is a separate quantizable surface — `DSparkMarkovHead.markov_w2` only honours
   the checkpoint's quantization from [#50424](https://github.com/vllm-project/vllm/pull/50424)
   onward. On ≤ v0.27.0 it silently loads unquantized, so a W4A16 DSpark
   checkpoint uses more drafter VRAM than its card implies.

## Composability

State on ≥ v0.31.0. Which release enabled each combination, with PR numbers:
`references/version-gates.md` §"Composability history".

| Combined with | Status | Constraint |
|---|---|---|
| Chunked prefill | Supported | — |
| Prefix caching | Supported | v0.35.0+: full hits under every method; `eagle`/`eagle3`/`mtp` always use lookahead block hashes (`disable_lookahead_block_hashes` and `disable_eagle_block_drop` are gone: delete them). A consumer of KV cache events must hash with `BlockStored.lookahead_token_ids`. Connectors that match by token IDs (example, HF3FS, LMCache, FlexKV) log a warning that acceptance may drop. v0.33.x–v0.34.x: lookahead hashes only without a KV connector, opt out with `"disable_lookahead_block_hashes": true`. ≤ v0.32.x: every hit loses its last matched block under `eagle`/`eagle3`/`mtp`/`dflash`/`dspark` |
| Async scheduling | Default ON | Zero-bubble variant included |
| LoRA | Supported | EAGLE + LoRA CUDA graphs specialised; Nemotron-H MTP + LoRA supported |
| Pipeline parallel | Supported (v0.17.0+) | The draft runs as one whole model on the last stage. `eagle3`/`dflash`/`dspark` need a target that supports it (Llama, Qwen2, dense Qwen3, Qwen3-VL, gpt-oss, Gemma 4, MiniMax-M3; DeepSeek-V4 and Kimi-K3 on NVIDIA); others fail at startup. Adaptive verification rejects PP |
| FP8 KV | Supported | Drafter KV dtype via `kv_cache_dtype` inside `--speculative-config`; unset inherits `--kv-cache-dtype` |
| Structured outputs | Supported | — |
| Disaggregated serving (P/D) | Supported (incl. NixlConnector + EAGLE-3) | v0.35.0+: `prefill_context_kv_only: true` on the prefill instance (MRV2, DFlash-based drafters) stores only the drafter's context K/V, with no drafts; keep the rest of the config identical on both sides. `dfly`: NixlConnector or MooncakeConnector only |
| Watermarking | `dual_key_gumbel` native | Other algorithms need `"allow_target_only_watermarking": true` in `--watermark-config` (dilutes the signal), and only with probabilistic draft sampling, standard rejection sampling, and `eagle`/`eagle3`/`mtp`/`dspark` — plus `dflash` from v0.33.0, except DFlash2 / LiLiCorr checkpoints |
| Multimodal | Spotty — check the target family | EAGLE/EAGLE3 on Qwen2.5-VL; text-only drafters auto-disabled for MM inputs on mismatch |

## Air-gapped operation

Spec-dec checkpoints (EAGLE-3 heads, LSTM speculators, DFlash / DSpark
adapters) live on Hugging Face. Treat them like any other HF model per the
`vllm-configuration` skill's air-gap patterns (`HF_ENDPOINT` mirror,
`HF_HUB_OFFLINE=1`, or `VLLM_USE_MODELSCOPE=True`). Specific gotchas:

- EAGLE-3 auto-detection fires on `"eagle3"` substring in `model` field —
  renaming a locally-cached dir can break detection; keep the upstream name.
- Arctic Inference LSTM-speculator checkpoints (Llama-3.1-8B/70B, Llama-3.3-70B,
  Qwen2.5-32B) are for the plugin on old vLLM builds only; v0.33.0 removed the
  MLP-speculator path and v0.34.0 the V1 spec-dec modules, so do not plan on them.
- MTP heads ship *inside* the target model checkpoint — no separate artefact.
  Air-gap story is the same as the base model.
- v0.33.0+: `vllm serve <speculators-checkpoint>` fails startup when the
  checkpoint's `speculators_config.verifier.name_or_path` is a local path, or a
  repo ID that also exists as a local directory. Serve the local verifier
  explicitly instead:
  `vllm serve /path/to/verifier --speculative-config '{"model":"/path/to/speculator","method":"eagle3","num_speculative_tokens":3}'`.
- ≤ v0.33.x (fixed in v0.34.0, #66012) with `HF_HUB_OFFLINE=1` and the draft given as a Hub ID: each
  worker logs two `ERROR ... Error retrieving safetensors: ... offline mode is
  enabled` lines and sleeps 2 s, then loads the draft from the local cache and
  serves normally. Not a failed download; pass the local snapshot path as
  `model` in `--speculative-config` to avoid it.

## When spec-dec is the wrong lever

- Workload is embedding / classification / reward-model scoring — no autoregressive
  decode, spec-dec does nothing.
- Single-token generation (tool-call decision, yes/no classification) — overhead
  without benefit.
- Prefill-dominated traffic (TTFT SLO, long prompts, short outputs) — spec-dec
  helps decode only. Chunked prefill and prefix cache matter more.
- Already-fast model (small <1B, or quantised to where decode is compute-bound)
  — headroom for spec-dec is minimal.

See `references/troubleshooting.md` for diagnostic flow on low acceptance,
silent regressions after upgrade, and metric-interpretation pitfalls.

## External references

Source claims are probed against **v0.35.0**. Per-row provenance, check dates
and the re-verification recipe: `references/sources.md`.

- Main docs: <https://docs.vllm.ai/en/latest/features/speculative_decoding/>
- Per-method docs: `/features/speculative_decoding/{eagle,mtp,dfly,draft_model,n_gram,suffix,lilicorr,fly,speculators,adaptive_verification}/`
- P-EAGLE blog (2026-03-13): <https://vllm.ai/blog/p-eagle>
- Speculators v0.3 (2025-12-13): <https://vllm.ai/blog/speculators-v030>
- Red Hat EAGLE-3 (Jul 2025): <https://developers.redhat.com/articles/2025/07/01/fly-eagle3-fly-faster-inference-vllm-speculative-decoding>
- Snowflake Arctic Inference: <https://www.snowflake.com/en/blog/engineering/fast-speculative-decoding-vllm-arctic/>
- SuffixDecoding (NeurIPS 2025): <https://arxiv.org/abs/2411.04975>
- EAGLE-3 paper: <https://arxiv.org/abs/2503.01840>
- DeepSeek V3 (MTP §2.2): <https://arxiv.org/abs/2412.19437>
- Spec-Bench: <https://github.com/hemingkx/Spec-Bench>
- SPEED-Bench (NVIDIA): <https://huggingface.co/blog/nvidia/speed-bench>
