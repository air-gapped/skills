# Troubleshooting spec-dec

Load when an operator reports "spec-dec isn't paying off," "AL is low," "it
used to work and now doesn't," or "this worked in benchmarks but not prod."

## Decision tree for low-throughput spec-dec

Start with the two numbers:
- AL (mean acceptance length) — from
  `1 + rate(num_accepted_tokens_total)/rate(num_drafts_total)`
- Accepted tok/s — from `rate(num_accepted_tokens_total)`

Four regimes:

### 1. AL low (<2.0), BS small

The drafter is guessing badly. Causes, in order of likelihood:

1. **Tokenizer mismatch.** Verify drafter and target share a tokenizer — *or*
   that you are deliberately on **TLI** (v0.25.0–v0.33.x only; removed in
   v0.34.0). Otherwise a mismatch is a bug. For
   EAGLE-3, the checkpoint is tied to a specific target tokenizer — swapping
   target (e.g., an instruction-tuned variant with added chat tokens) without
   swapping checkpoint breaks it.
2. **Domain mismatch.** Stock EAGLE-3 checkpoints are chat-tuned. Production
   traffic that's code-heavy, SQL-heavy, JSON-heavy, or agentic drops AL 30%
   or more. Measure AL on a representative workload sample before deployment.
3. **Temperature drift.** Sampling with high temperature (>0.9) lowers AL
   mechanically — at high temp the target's next-token distribution is
   flatter, so the drafter's argmax less often matches target's sampled token.
   Not a bug; an inherent property.
4. **Quantization mismatch.** INT4 drafter + FP8 target usually survives;
   INT4 drafter + BF16 target or vice-versa is worse. Match where possible.
5. **Corrupt checkpoint.** Re-download and re-hash. Seen occasionally with
   partial HF cache transfers.
6. **Wrong method for model.** Model ships MTP heads but EAGLE-3 is running
   instead — the MTP path is better. Check `vllm/config/speculative.py`:
   method auto-detection in `SpeculativeConfig.__post_init__` and the per-arch
   `model_type` remap in `hf_config_override`.

### 2. AL OK (>2.5), throughput not improving

Spec-dec is accepting tokens but wall-clock isn't budging.

1. **BS too high.** The prototypical "spec-dec hurts at scale" regime. Target
   is compute-bound, drafter overhead is no longer hidden. Lower BS, or gate
   spec-dec to the low-concurrency tier.
2. **Async scheduling off.** Default since v0.14.0; can be disabled
   explicitly. Re-enable. Zero-bubble variant in v0.19.0 is further gain.
3. **`enforce_eager: true`.** Kills CUDA graphs. No spec-dec path forces it
   (the old DeepSeek-V3.2 MTP forcing is gone by v0.30.0) — remove it.
4. **Drafter CUDA graph cache miss storm.** Logs show repeated graph capture.
   Raise `--max-num-seqs` batching headroom, or set
   `-cc.cudagraph_mode=PIECEWISE` if full-graph capture is unstable.
5. **Draft TP != Target TP.** ≤ v0.33.x failed at engine start on `draft_model`
   (hard `ValueError`); v0.34.0 does not. An explicit
   `draft_tensor_parallel_size: 1` under an 8-way target makes the drafter a
   serial bottleneck — unset it.
6. **Verification bottleneck on the target** — rare, but if the target's
   sampler is unusually slow (e.g., structured output with a complex
   grammar), verification dominates. Test without structured outputs.

### 3. AL good, throughput good, but P99 latency regressed

Wall-clock gain on average, but tail worse.

1. **Stale tree-speculation config.** Tree attention was removed in v0.21.0
   (#42121); a leftover `speculative_token_tree` key is now rejected by config
   validation (extra fields forbidden). Delete it — chain drafting is the only mode.
2. **Drafter graph capture on the critical path.** First N requests after
   restart pay the graph-compile cost. Send warm-up traffic before
   production cutover (`vllm serve` has no warm-up-requests flag).
3. **Rejection tail on position-k tokens.** High k amplifies tail. Drop
   `num_speculative_tokens`.
4. **Chunked-prefill interaction with EAGLE edge case** (historical, fixed in
   v0.11.1 #26263). Upgrade if pinned to an older build.
5. **LoRA + EAGLE without the CUDA-graph specialisation** (pre-v0.11.1
   #28318). Upgrade.

### 4. AL zero, no spec-dec happening

Metrics show `num_drafts_total` stuck at 0 despite `--speculative-config`
passed.

1. **Config validation silently disabled spec-dec.** Check engine start log
   for `SpeculativeConfig` warnings. Pre-v0.14.0 some unsupported param
   combinations silently turned spec-dec off; v0.14.0 (PR #31982) changed
   this to hard-error. Upgrade.
2. **Method detection failed.** Local checkpoint dir renamed to drop the
   `"eagle3"` / `"dflash"` substring → auto-detection fails. Set `method:`
   explicitly.
3. **Attention backend mismatch.** DFlash requires `flash_attn`; on Triton,
   DFlash silently can't schedule. Log should reveal this.
4. **Plugin missing (≤ v0.33.x).** `method: "suffix"` without `pip install
   arctic-inference` fails clearly at engine start. Check base-image build.
   v0.34.0 needs no package.

Drafts counted but acceptance ≈ 0 with a DFlash-family draft on v0.32.0–v0.33.x:
the draft reads a stale kernel block table under FULL CUDA graphs when the KV
block is split into smaller kernel blocks (hybrid attention + recurrent
targets). Upgrade to v0.34.0 (#64059) or set `cudagraph_mode` to `PIECEWISE`.

## Silent regressions after upgrade

Map symptom → likely cause:

| Symptom | Upgrade that likely caused it | Recourse |
|---|---|---|
| Engine hard-fails on startup where it used to succeed | v0.14.0 unsupported-params-now-error (PR #31982) | Remove the offending sampling param or update the config |
| AL dropped after upgrade | Stale checkpoint vs method renames (#25232 unified MTP aliases) | Switch to `method: "mtp"`; old names still work but log deprecation |
| "Multimodal not supported" error that didn't fire before | Strict MM / drafter compatibility checks in v0.15+ | Disable MM on drafter or use a MM-capable variant |
| Throughput dropped after v0.16 (≤ v0.33.x) | Default changes to `parallel_drafting` or unified parallel drafting (#32887) | Re-benchmark with explicit `parallel_drafting: true/false` to find best |
| After upgrading to v0.34.0 startup fails on `parallel_drafting`, `use_heterogeneous_vocab`, `disable_padded_drafter_batch`, `method: "custom_class"`, `VLLM_USE_V2_MODEL_RUNNER=0`, or a P-EAGLE (`peagle`) checkpoint | Model Runner V1 and its features removed (#63373) | Delete the keys; pin ≤ v0.33.x if P-EAGLE, PARD or TLI is required |
| After upgrading to v0.34.0 `suffix` with `num_speculative_tokens: 32` is slower than before | Drafts are always full length and fully verified; the old per-request dynamic length is gone | Set N ≈ 8, or enable `enable_adaptive_verification` |
| After upgrading to v0.35.0 startup rejects `disable_lookahead_block_hashes` or `disable_eagle_block_drop` | Both keys were removed; lookahead block hashes are the only `eagle`/`eagle3`/`mtp` prefix-cache mode (#66234) | Delete the keys; make KV-event consumers hash with `BlockStored.lookahead_token_ids`. A warning that acceptance may drop means the KV connector matches by token IDs |
| Multimodal target + Llama 4 / Mistral Large 3 EAGLE drafter fails in the first draft prefill (startup profile run) | v0.28.0–v0.31.x regression (#50417), fixed v0.32.0 (#57633) | Upgrade to v0.32.0 |
| ModelOpt NVFP4 DeepSeek-V4/V4.1 + DSpark/MTP: AL exactly 1.00, no error; only hint is `w1_weight_scale_2 must match w3_weight_scale_2` after draft load | Ignored MTP/DSpark experts not kept on MXFP4 — fixed v0.32.0 (#59655) | Upgrade to v0.32.0, or use the non-NVFP4 checkpoint |
| n-gram drafting on a hybrid recurrent-state target (GDN / Mamba2 / KDA layers): some requests return wrong tokens at temperature 0, no error | Present through v0.31.x; fixed v0.32.0 (#56531) | Upgrade to ≥ v0.32.0 |
| `draft_model` + `use_heterogeneous_vocab: true` dies with a device-side assert | v0.31.x put TLI on MRV2, which has no vocab mapping; fixed v0.32.0 (#59541); TLI removed v0.34.0 | Upgrade to v0.32.0–v0.33.x, or `VLLM_USE_V2_MODEL_RUNNER=0` on v0.31.x |
| `method: "medusa"` / `"mlp_speculator"`, or a Medusa / MLP-speculator draft checkpoint, rejected by config validation | v0.33.0 removed both methods (#61701) | Retrain as EAGLE-3, or pin ≤ v0.32.x |
| After upgrading to v0.33.0 the served `max_model_len` is lower than configured, with a warning naming the draft | MRV2 now lowers it to the drafter's limit when the drafter's rotary cache cannot be extended (`draft_model`, or RoPE types other than default / linear / llama3 / ntk / proportional) (#63251) | Use a drafter trained for the target's context, or accept the lower limit — on ≤ v0.32.x the same setup crashed |
| Pipeline-parallel spec-dec broken (≤ v0.33.x) | PP + spec-dec only on MRV2 (v0.17+ #33960); the V1 runner turns spec-dec off under PP | Switch to MRV2, upgrade to v0.34.0, or disable PP |

## Interpreting engine log lines

On startup:
```
INFO ... SpeculativeConfig(method='eagle3', model='yuhuili/EAGLE3-LLaMA3.1-Instruct-8B', num_speculative_tokens=3, ...)
```
If absent, spec-dec wasn't enabled. Check the flag parsing.

During serve (every `log-stats-interval`):
```
SpecDecoding metrics: Mean acceptance length: 2.73, Accepted throughput: 12.40 tokens/s,
Drafted throughput: 15.10 tokens/s, Accepted: 744 tokens, Drafted: 906 tokens,
Per-position acceptance rate: 0.890, 0.760, 0.610, Avg Draft acceptance rate: 82.1%
```
AL 2.73 on k=3 chain is healthy for EAGLE-3 on chat. Mentally reconstruct
`positions_accepted / drafts` from the per-position list — 0.890, 0.760, 0.610
averages to 0.75, which matches `AL - 1 = 1.73` (the `+1` is the bonus
target token that always gets accepted).

## When to disable spec-dec

Not every workload benefits. Consider disabling (or gating to a replica
subset) when:

- Prefill-dominated SLO (long prompts, short outputs)
- Single-token endpoints (classification, yes/no tool routing)
- Embedding / reward scoring (no autoregressive decode)
- Sustained BS ≥ 32 on all traffic with no low-concurrency tier
- Reproducibility-critical evals (logprob stability not guaranteed with
  spec-dec)

## Known issues on v0.35.0 (as of 2026-12-10)

Recheck with `gh issue view <N> -R vllm-project/vllm --json state` before quoting.

- **[#72748](https://github.com/vllm-project/vllm/issues/72748) — `IndexError: list index out of range` in `find_longest_cache_hit`.** Trigger: prefix caching with a speculator whose hash lookahead L is 2 or more (multi-module MTP sets L to `num_speculative_tokens`) and a prompt whose length n has 1 ≤ n mod block_size ≤ L−1, even on an empty cache. Raised from `Scheduler.schedule()` when the only KV group is sliding-window or Mamba, or for full attention + Mamba behind a connector with divergent hybrid hits (NixlConnector). Workaround: L = 1 (`num_speculative_tokens: 1`) does not fail, or turn prefix caching off. State: open; fix PRs [PR #72749](https://github.com/vllm-project/vllm/pull/72749), [PR #72929](https://github.com/vllm-project/vllm/pull/72929) open. Confirmed by reading the code at the v0.35.0 tag: hashes cover n−L tokens, the lookup reaches block (n−1)//block_size.
- **[#72390](https://github.com/vllm-project/vllm/issues/72390) — startup never finishes** with TP > 1 + PP > 1 + `--attention-backend FLASHINFER` + any speculative config, hung in the FlashInfer attention warmup. Dropping any one of the four starts normally. State: open; fix [PR #72545](https://github.com/vllm-project/vllm/pull/72545) (load every XQA decode variant during JIT warmup) open, the reporter's retest started 3/3 with it; the PR applies cleanly to the v0.35.0 tag.
- **[#72719](https://github.com/vllm-project/vllm/issues/72719) — NaN logits, `grammar rejected tokens [0]` (HTTP 500) with decode context parallel (`--decode-context-parallel-size` 2) + MTP**, on a build just before v0.35.0. Occurs only when the DCP attention is captured in a full decode graph (`FULL_DECODE_ONLY`, the default graph mode); `cudagraph_mode: NONE` and `PIECEWISE` are clean, and `num_speculative_tokens: 1` still fails. Workaround: `cudagraph_mode: PIECEWISE`, or `--attention-config '{"flash_attn_max_num_splits_for_cuda_graph": 1}'`, which removed the NaN in the reporter's runs at about 13% lower DCP decode throughput. State: open, no merged fix.
- **[#72991](https://github.com/vllm-project/vllm/issues/72991) — stray, duplicated or dropped tokens with `enable_adaptive_verification: true`** on MTP and DFlash (reported on v0.34.0, GB200, sparse-MLA target; ~2 points of accuracy lost). Turning off only that option removes it. On sparse-MLA targets also try `--attention-config '{"sparse_mla_shard_q": false}'` (ShardQ, default since v0.34.0) as a possible cause. Until fixed, compare outputs with the option off before enabling it on an MTP or DFlash deployment. State: open.
- **[#73166](https://github.com/vllm-project/vllm/issues/73166) — acceptance collapses on ROCm with `VLLM_ROCM_QUICK_REDUCE_QUANTIZATION` set** (DSpark mean acceptance length 6.7 to 1.4, throughput down 71%, accuracy unchanged because rejection sampling keeps target outputs). The BF16-to-FP16 cast QuickReduce enables saturates the draft's all-reduce inputs. Workaround: `VLLM_ROCM_QUICK_REDUCE_CAST_BF16_TO_FP16=0`. State: open.

## When the bug is not yours

Spec-dec has shipped a flurry of bugfixes through v0.19. On a build older
than v0.18.x, upgrade is usually the answer to an unexpected bug before
deeper debugging. See `references/version-gates.md` for
the minimum-version-per-feature table.

If a new bug appears on the latest release, reproduce with
`examples/features/speculative_decoding/spec_decode_offline.py` (the canonical minimal repro the
maintainers trust) and file against `vllm-project/vllm` with that script.
