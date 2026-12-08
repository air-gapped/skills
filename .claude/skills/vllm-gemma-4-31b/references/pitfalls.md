# Gemma 4 31B on vLLM — pitfalls in full

Mechanism, affected versions, test and fix for every row of the SKILL.md
pitfall index. Read the section a row points to before acting on it.

## Contents

- [Tool calling and reasoning](#tool-calling-and-reasoning)
- [Speculative decoding](#speculative-decoding)
- [Memory, boot and restarts](#memory-boot-and-restarts)
- [Multimodal and online FP8](#multimodal-and-online-fp8)

## Tool calling and reasoning

### Thinking + tool use on template ≥ 68abe480: no leak on vLLM ≥ 0.24.0, but CoT is silently dropped

The 2026-07-15 canonical template adds a generation-prompt branch that
ends the prompt with an **open** `<|channel>thought\n` when the last
message is a `tool` response and `enable_thinking=true`; the model then
continues in-thought without re-emitting the opener. Stock vLLM handles
this since [#45852](https://github.com/vllm-project/vllm/pull/45852)
(fixing #45834, in v0.24.0+): `adjust_initial_state_from_prompt()`
reverse-scans the prompt token ids and pre-initialises the reasoning
parser when the prompt ends inside an open `<|channel>` block
(`vllm/parser/gemma4.py`). Measured on v0.25.1 (temp 0,
stream + non-stream, with and without tool schemas in the request):
**no CoT leaks into `content`**.

The remaining defect is the opposite one: the generated CoT is
**silently dropped** — a raw-completions bypass of the same prompt shows
real thought text before `<channel|>`, while the chat path returns
`reasoning_content: ""`. Tokens are generated and billed but never
surfaced. Harmless for most tool workloads; a problem when the client
needs CoT visibility. On vLLM ≤ 0.23 the original leak applies —
mitigate there by running tool deployments thinking-off. Either way this
shape is invisible to benchmark suites whose multi-turn fixtures always
end on a *user* message — test the tool-terminated shape explicitly
(render-probe the prompt tail, then diff bypass vs chat output).

Thinking **off** has its own tool-turn gap: the template adds no empty
thought channel after a `tool_response`. Empty `content`, or `content`
starting with a stray `thought`, on tool-turn continuations → checks and fix
candidate in `references/chat-template-drift.md`.

### A trailing `<turn|>` can leak into streamed output (≤ v0.28.x)

| Engine | Status | Action |
|---|---|---|
| ≤ v0.28.x | affected — [#49955](https://github.com/vllm-project/vllm/issues/49955) | send `enable_thinking` explicitly on **every** request |
| v0.29.0+ | root cause fixed by merged PR [#52430](https://github.com/vllm-project/vllm/pull/52430); the issue has no reporter confirmation on a release | keep sending `enable_thinking` explicitly; run the test below |

Mechanism: the template defaults `enable_thinking` to `false` while the
pre-fix `Gemma4Parser` defaulted it to `True`. With no explicit value the
parser enters the reasoning phase, the tool parser is never dispatched, and
token 106 (`<turn|>`) falls through as content. The discriminator is
**streaming** (`stream=true` leaks, `stream=false` does not); spec-decode (MTP)
amplifies it but is not required. [#50263](https://github.com/vllm-project/vllm/pull/50263)
does not fix it.

Test: temp-0 chat completions **with `stream=true`**, grep the tail for
`<turn|>`. A non-streaming probe misses it. Strict clients (e.g. Copilot)
hard-fail on the leaked token.

### Named / `required` tool_choice is silently unenforced on stock vLLM

From v0.24.0 through v0.35.0 the gemma4 tool parser sets
`supports_required_and_named = False`
(`vllm/tool_parsers/gemma4_engine_tool_parser.py`): named and `required`
`tool_choice` get **no grammar** and are parsed as `auto`. A model that
prefers prose answers in prose — HTTP 200, `finish_reason: "tool_calls"`,
`tool_calls: null` ([#50477](https://github.com/vllm-project/vllm/issues/50477);
fix PR #51524 open). Upstream: task-description system prompts trigger it.
Where a grammar *is* applied, xgrammar's stop set is tokenizer `<eos>`
only — eos ids 106 (`<turn|>`) and 50 (`<|tool_response>`) stay matchable,
so it can still end without a call. Treat forced `tool_choice` output as
unvalidated: check the tool call materialized before acting on it.
(2026-08-02 v0.25.1 happy-path probes produced correct calls; that shape
does not stress the failure — keep validating.)

### Bare tool-call openers silently dropped on < v0.30.0 (fixed)

Some checkpoints emit `<|tool_call>:name{...}` — colon directly after the
opener, no `call` prefix. Before v0.30.0 the gemma4 parser state machine had
no transition for a bare `COLON` token there, so the tool call was silently
dropped instead of parsed. Fixed by
[#53444](https://github.com/vllm-project/vllm/pull/53444)
(`vllm/parser/gemma4.py`, `gemma4_config()`), which adds the
`(TOOL_PREAMBLE, "COLON") -> TOOL_NAME` transition. No flag or config
change needed — take v0.30.0+ when serving a checkpoint that emits this
opener shape.

### Streamed string tool arguments arrive late and parse slowly on < v0.33.0 (fixed)

Before v0.33.0 the gemma4 parser holds a `<|"|>` string argument that
contains none of `,:{}[]<` and emits it as one fragment when its closing
delimiter arrives, and parser CPU grows quadratically with argument length
(32 KB value: 7.0 s, 0.15 s after the fix). Fixed by
[#61494](https://github.com/vllm-project/vllm/pull/61494). Take v0.33.0+
when clients stream long tool arguments (code, file bodies). The accumulated
arguments are byte-identical on both sides of the fix — only timing changes.

## Speculative decoding

### EAGLE3: verify acceptance rate after every engine upgrade or traffic change

Check the engine's acceptance metric against the baseline (~43% on
random, 50–72% on MT-Bench). A collapsed number has two known causes:
- **Non-English traffic.** `RedHatAI/gemma-4-31B-it-speculator.eagle3`
  has `draft_vocab_size: 32000` drawn from English data; it cannot emit
  most non-English tokens, so acceptance collapses by construction
  (~0.45/draft at K=3 on Russian). Run without spec-decode or use a
  drafter trained on the traffic's language.
- **TP ranks disagree.** [#50158](https://github.com/vllm-project/vllm/issues/50158)
  (closed unfixed by the stale bot): embed_tokens sharing is decided per-rank.
  Its only fix PR, #50280 (open), patches the MRv1 proposer that v0.34.0
  removed, and the v0.35.0 EAGLE code still compares per-rank.

### Spec-dec acceptance on random tokens is meaningless

EAGLE3 acceptance is ~22-44% on random (vs ~50-72% on MT-Bench, ~80-92%
claimed on aligned chat). When benchmarking, use a real-text dataset
(MT-Bench, ShareGPT, NuminaMath) for realistic acceptance numbers.
Random benchmarks give worst-case lower bound.

### MTP (`gemma-4-31B-it-assistant`) — 0% acceptance on quantized targets

Google's MTP drafters ("up to 3× speedup") are real, but every published
number is **BF16-target**: the drafter reads the *target model's
activations* and shares its KV cache, so pairing the BF16 assistant with
an AWQ-4bit target measured **0% acceptance at every position**
(2026-05-06 head-to-head, ~37k drafted tokens all rejected) — throughput
0.26–0.39× of EAGLE3, worse than no spec-decode at all. Gemma-4 MTP
ships in stable releases since **v0.21.0** (#41745; MRv2 since v0.23.0,
#43241). On builds before v0.29.0, MTP amplifies the trailing `<turn|>`
leak above.
**On quantized targets use EAGLE3; revisit MTP on BF16 hardware or if
Google ships a quant-matched assistant.**

DSpark (`RedHatAI/gemma-4-31B-it-speculator.dspark`) is unmeasured against
a quantized target — bench acceptance before adopting it. Use revision
`63e28773` or later: the checkpoint was replaced on 2026-10-21 (full
262144-token draft vocab) and its model card serves it on vLLM 0.31.0, BF16
target, H100, `num_speculative_tokens: 7`.
[#49475](https://github.com/vllm-project/vllm/issues/49475) (open) is a
startup CUDA OOM on v0.25.1 with the earlier checkpoint.

### `parallel_drafting:true` (P-EAGLE) is not for the EAGLE3 checkpoint

`RedHatAI/gemma-4-31B-it-speculator.eagle3` is *vanilla* EAGLE3, no
P-EAGLE prep tokens. Don't pass `parallel_drafting:true` with it on v0.30.0
or newer — engine init fails with a `ValueError`:
- v0.35.0+: `parallel_drafting is not supported by method 'eagle3'`.
- v0.34.0: `parallel_drafting is only supported by the dflash and dspark
  methods`.
- From v0.34.0 the option is deprecated with no effect (the methods that
  support it always draft in parallel).
- v0.30.0–v0.33.0: the draft `config.json` must carry one of five keys,
  checked in this order: `dflash_config.mask_token_id`, `mask_token_id`,
  `dspark_noise_token_id`, `pard_token`, `ptd_token_id`; the error names
  them (grep `parallel_drafting_token_id`).

### DFlash speculator unsupported on sm_89 (RTX 4060 Ti / Ada)

DFlash needs non-causal attention. Only `flash_attn` and
`flex_attention` declare `supports_non_causal=True` on CUDA. On Ada,
`flash_attn` is blocked by fp8 KV + multimodal; `flex_attention` is
PyTorch fallback (no Ada kernel). vLLM skill scopes DFlash to "B200
class". Use EAGLE3 instead.

## Memory, boot and restarts

### `--max-model-len 262144` will refuse to boot if KV doesn't fit

vLLM enforces `KV_cache_size ≥ max_model_len ÷ engine_concurrency_factor`
at startup. When the util/maxSeqs/spec-dec config leaves insufficient
KV, the engine errors with the **estimated maximum**. Take that number
minus 5% margin to avoid cliff-edge boot variance from CUDA fragmentation.
Worked example: on 2× H100 SXM5, vLLM said 65120 was the ceiling at
TP=1 + util=0.94 + EAGLE3; first boot at 65120 failed (KV=2.44 GiB needed
2.47), second boot succeeded by coincidence. Drop to ≤ 60000 for
reproducible boots.

### One restart = fail, not "let it retry"

Boot succeeding on retry is CUDA-fragmentation luck, not a fix. Treat
restart-1 as a config failure and drop the offending knob (max_model_len,
util, max_num_seqs). The cliff-edge boot at the previous pitfall is
exactly this scenario.

### gpu-memory-utilization=0.97 OOM on cudagraph capture

Reproducible failure on TP=2 H100 with `max-num-seqs 256
max-num-batched-tokens 16384`: cudagraph capture for the 35 default
sizes ([1,2,4,8,...,256]) needs ~336 MiB and OOMs at 0.97. Stay at 0.94.

### MRv2 capture-headroom OOM under saturating load (v0.26.0 – v0.33.0)

[#50159](https://github.com/vllm-project/vllm/issues/50159): Model Runner V2
sized the KV cache without reserving CUDA-graph memory
(`profile_cudagraph_memory()` returned 0; ~0.12 GiB held back where MRv1
holds ~0.65 GiB), so it runs out of CUDA memory under saturating load,
sooner with EAGLE, worst on large models on small cards. v0.29.0 fixes the
reservation ([#53306](https://github.com/vllm-project/vllm/pull/53306)).
#50159 was closed unfixed by the stale bot, with no re-test on a fixed release:
on v0.29.0–v0.33.0, run a saturating-load test at the chosen `--gpu-memory-utilization` after an
engine upgrade. If it OOMs, or on v0.26.0–v0.28.x, pick one:
- leave ≥0.5 GiB/GPU more margin (lower `--gpu-memory-utilization` by
  ~0.01 on 80 GB cards);
- `VLLM_USE_V2_MODEL_RUNNER=0` to force MRv1 (v0.26.0–v0.33.0 only);
- `--enforce-eager` (removes the gap, costs decode speed).

v0.34.0+ sizes the KV cache after CUDA-graph capture; this OOM does not apply
there.

## Multimodal and online FP8

### Multimodal at high util OOMs at runtime

util=0.94 on 16 GB Ada cards (RTX 4060 Ti) caused runtime CUDA OOM
on the first multimodal request — image batch all_gather needed 394 MiB,
only 337 MiB free. On 80 GB H100 with TP=2, util=0.94 is fine for text;
for multimodal traffic specifically, drop to 0.92 or 0.90.

### Encoder CUDA graph (`cudagraph_mm_encoder`) is broken for Gemma 4 before v0.33.0

Opt-in, default off: `--compilation-config '{"cudagraph_mm_encoder": true}'`.
Leave it off on v0.27.0–v0.32.0; enable it only on v0.33.0+.

| Symptom on v0.27.0–v0.32.0 | Fixed in |
|---|---|
| Startup CUDA OOM during encoder graph capture — capture buffers far larger than the token budget can fill | v0.33.0 ([#61365](https://github.com/vllm-project/vllm/pull/61365)) |
| Wrong embeddings (graph output ≠ eager) for video and for batches of 70- or 140-token images | v0.33.0 (#61365) |
| Non-default `--mm-processor-kwargs.max_soft_tokens`: `RuntimeError` size mismatch in `pad_pixel_values` on the first image | v0.33.0 ([#60687](https://github.com/vllm-project/vllm/pull/60687)) |

On v0.34.0+ a batch above `encoder_cudagraph_max_token_budget` (default 5120
tokens) runs eagerly instead of replaying a graph; set
`encoder_cudagraph_token_budgets` to cover larger batches.

### Online FP8 (`--quantization fp8`) crashes the engine on the first image or video before v0.34.0

With `--quantization fp8`, an image request to Gemma 4 returns HTTP 500 and
kills the engine core on v0.33.0 and older: the vision patch embedder casts
pixels to the FP8 storage dtype of `input_proj`. Video enabled under
`--enforce-eager` crashes at engine start for the same reason. Fixed by
[#64168](https://github.com/vllm-project/vllm/pull/64168) in v0.34.0. On older
engines keep image and video requests off an online-FP8 deployment.

### HTTP 400 on video and image requests from v0.35.0

Two new request checks return HTTP 400 instead of decoding:

- **Media byte budgets.** `VLLM_MAX_MEDIA_PREPROCESSING_BYTES` (default
  715827880, about 683 MiB; [#69098](https://github.com/vllm-project/vllm/pull/69098))
  bounds the per-prompt preprocessing estimate, and Gemma 4 video is covered.
  `VLLM_MAX_MEDIA_REQUEST_DECODE_BYTES` (same default) charges the sampled video
  frames before they are decoded ([#67314](https://github.com/vllm-project/vllm/pull/67314)).
  Raise the variable only for a trusted, legitimately large video workload.
- **Image grid with `do_resize` false.** Placeholders are counted from the
  supplied grid; unaligned dimensions and grids above the effective
  `max_soft_tokens` are rejected ([#67168](https://github.com/vllm-project/vllm/pull/67168)).
  Video frames are capped at 70 soft tokens each.
