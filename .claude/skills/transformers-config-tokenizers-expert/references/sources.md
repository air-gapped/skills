# Sources

Freshened: 2026-12-09 — every row probed; all 72 URLs resolve, cited issue/PR states unchanged, model-repo EOS and class fields re-read, source paths re-checked at transformers v5.27.0, vLLM v0.35.0 and sglang v1.0.0.

Dated index of every external reference this skill cites. The header stamp
is authoritative; per-row `Last verified` dates are legacy.

The stale-bot trap this file documents was reproduced on a second issue (#41870, closed `COMPLETED` by `github-actions[bot]` with no fix), confirming it is general transformers bot behaviour rather than a one-off — treat `COMPLETED` in that repo as no evidence of a fix without checking the closer.

Rows marked `<!-- ignore-freshen -->` are intentionally frozen (historical
refs).

---

## Transformers (upstream source + spec)

| URL | Purpose | Last verified |
|---|---|---|
| transformers issues #42914, #41870, #45205 (gh api issues + comments + timeline) | 2026-12-12 | #42914 closed 2026-01-12 completed: reporter confirmed it works on 5.0.0rc1, maintainer: no 4.x backport. #41870 closed 2025-12-04 and #45205 closed 2026-06-10, both after the stale bot's notice, no linked PR (on #45205 a maintainer planned docs only) |
| https://github.com/huggingface/transformers/blob/main/src/transformers/tokenization_utils_base.py | PreTrainedTokenizerBase, SPECIAL_TOKENS_ATTRIBUTES, property accessors | 2026-12-09 |
| https://github.com/huggingface/transformers/blob/main/src/transformers/tokenization_utils_tokenizers.py | TokenizersBackend + passthrough | 2026-12-09 |
| https://github.com/huggingface/transformers/blob/main/src/transformers/tokenization_python.py | PythonBackend | 2026-12-09 |
| https://github.com/huggingface/transformers/blob/v5.1.0/src/transformers/tokenization_mistral_common.py | MistralCommonBackend | 2026-12-09 |
| https://github.com/huggingface/transformers/blob/main/src/transformers/utils/chat_template_utils.py | Jinja env, globals, render_jinja_template | 2026-12-09 |
| https://github.com/huggingface/transformers/blob/main/src/transformers/generation/configuration_utils.py | GenerationConfig, eos_token_id Union[int, list[int]] | 2026-12-09 |
| https://github.com/huggingface/transformers/blob/main/src/transformers/utils/hub.py | CHAT_TEMPLATE_FILE constants | 2026-12-09 |
| https://github.com/huggingface/transformers/blob/main/src/transformers/models/auto/tokenization_auto.py | AutoTokenizer dispatcher | 2026-12-09 |
| https://github.com/huggingface/transformers/blob/main/MIGRATION_GUIDE_V5.md | v4→v5 consolidation notes | 2026-12-09 |
| https://github.com/huggingface/transformers/releases/tag/v5.0.0 | v5.0.0 GA notes | 2026-12-09 |
| https://github.com/huggingface/transformers/releases | Release cadence + latest version: **v5.27.0, 2026-12-07** (isLatest), via v5.22.0-v5.22.2 (11-06), v5.23.0 (11-13), v5.24.0/5.24.1 (11-21/24), v5.25.0/5.25.1 (12-01/02), v5.26.0 (12-04). Breaking-change sections of 5.22.0-5.27.0 carry no tokenizer, chat-template, special-token or EOS item. Chat-template items outside those sections: 5.22.2 #50431 (Jinja sandbox hardening: `TemplateDict`, `TemplateNamespace`, plain-JSON template data; absent in v5.22.1, present in v5.22.2 `chat_template_utils.py`), 5.23.0 #45422 (`None`-valued message keys dropped), 5.25.1 #51599 (`sanitize_control_tokens` from `tokenizer_config.json`) → `chat-template-contract.md`. 5.23.0 #49733 (missing `transformers_version` no longer treated as Mistral) is a tokenizer-load fix, no skill claim. 5.18.0 #49082 (Trainer collapsed a list `config.eos_token_id`, 4.56.0-5.17.x; `trainer_utils.py` at tag) → `config-files.md#eos-drift`. 5.18.0 #49116 (Qwen3.6/3.8 `Qwen2Tokenizer` regex loss; issue #49066 closed, follow-ups #49114/#49341 open; `Qwen2Tokenizer` hardcodes `PRETOKENIZE_REGEX` without `\p{M}` and `tokenization_auto.py` maps `qwen3_5`, `qwen3_5_moe`, `qwen3_5_moe_text`, `qwen3_5_text`, `qwen4_exp` to `Qwen3_5Tokenizer` at v5.27.0) → `tokenizer-classes.md#qwen-hub-class`. Repo advisory feed: newest entry 2026-09-01 (custom generation code before trust consent, no patched version listed), no tokenizer-path advisory since the three in `loading-security.md`. | 2026-12-09 |
| https://github.com/huggingface/tokenizers/tags | `tokenizers` (Rust) latest: **v0.23.3** (2026-10-09, isLatest; PyPI 0.23.3). Still no v0.24; the **v1.0.0** pre-release line is at rc.5 (2026-11-20). vLLM v0.34.0 and v0.35.0 require `tokenizers >= 0.23.3`. | 2026-12-09 |
| https://huggingface.co/blog/tokenizers | Transformers v5 tokenizer blog | 2026-12-09 |

## Transformers issues + PRs

| URL | Purpose | Last verified | Notes |
|---|---|---|---|
| https://github.com/huggingface/transformers/issues/38182 | Gemma-3 IT EOS mismatch | 2026-12-09 | — |
| https://github.com/huggingface/transformers/issues/41870 | GemmaTokenizerFast SP inconsistency | 2026-12-09 | — |
| https://github.com/huggingface/transformers/issues/42914 | chat_template.jinja not cached offline | 2026-12-09 | — |
| https://github.com/huggingface/transformers/issues/43066 | DeepSeek-R1-Distill decoder shape regression | 2026-12-09 | — |
| https://github.com/huggingface/transformers/pull/43104 | v5 decoder doc clarification | 2026-12-09 | **CLOSED unmerged** 2026-10-20 by a maintainer (diff larger than the fix needed; asked for a one-line PR instead). No replacement merged. |
| https://github.com/huggingface/transformers/issues/45205 | Gemma-4 chat_template not auto-loaded | 2026-12-09 | **Shows CLOSED 2026-06-10 with `stateReason: COMPLETED` — but the closing comment is the stale bot** ("automatically marked as stale because it has not had recent activity"). **No fix landed; the gotcha stands.** See the stale-bot warning below. |
| https://github.com/huggingface/transformers/issues/45356 | Kimi-K2.5 `</think>` decode regression 5.3→5.4 | 2026-12-09 | — |
| https://github.com/huggingface/transformers/pull/45359 | Fix for #45356 | 2026-12-09 | MERGED 2026-04-13 |
| https://github.com/huggingface/transformers/pull/50431 | Jinja sandbox hardening (`TemplateDict`, `TemplateNamespace`) | 2026-12-09 | MERGED 2026-11-06, in v5.22.2 |
| https://github.com/huggingface/transformers/pull/45422 | `apply_chat_template` drops `None`-valued message keys | 2026-12-09 | MERGED 2026-11-09, in v5.23.0 |
| https://github.com/huggingface/transformers/pull/51599 | `sanitize_control_tokens` read from `tokenizer_config.json` | 2026-12-09 | MERGED 2026-12-02, in v5.25.1 |

## vLLM

| URL | Purpose | Last verified |
|---|---|---|
| https://github.com/vllm-project/vllm/blob/main/vllm/entrypoints/common/cli_args.py | --chat-template, --trust-request-chat-template, --default-chat-template-kwargs (moved from `entrypoints/launchers/` by #62390, after v0.32.0; v0.32.0 still has the launchers path) | 2026-12-09 |
| https://github.com/vllm-project/vllm/blob/main/vllm/entrypoints/openai/chat_completion/serving.py | OpenAIServingChat init, request flow | 2026-12-09 |
| https://github.com/vllm-project/vllm/blob/main/vllm/renderers/online_renderer.py | trust_request_chat_template enforcement (`validate_chat_template`); `ChatTemplateConfig` lives in `vllm/renderers/chat_utils/chat_template.py`. `entrypoints/chat_utils.py` moved to `renderers/chat_utils.py` in #60522 (v0.32.0) and was split into a package on `main` after it | 2026-12-09 |
| https://github.com/vllm-project/vllm/blob/main/vllm/renderers/hf.py | safe_apply_chat_template, resolve_chat_template_kwargs allowlist | 2026-12-09 |
| https://github.com/vllm-project/vllm/blob/main/vllm/sampling_params.py | update_from_generation_config stop-token merge: primary EOS kept, generation_config list appended to `stop_token_ids` (Kimi-K2.6 half-fix row; identical at v0.35.0 lines 810-838 and at main 76433bbb30, 2026-11-25) | 2026-12-09 |
| https://github.com/vllm-project/vllm/blob/main/vllm/config/model.py | `generation_config: str = "auto"` default; `"vllm"` drops the model's generation_config.json (Kimi-K2.6 half-fix row; `generation_config: str = "auto"` at v0.35.0 line 377) | 2026-12-09 |
| https://github.com/vllm-project/vllm/blob/main/vllm/v1/engine/input_processor.py | generation_config EOS merge call site | 2026-12-09 |
| https://github.com/vllm-project/vllm/blob/main/vllm/v1/engine/detokenizer.py | Fast/slow incremental detokenizer | 2026-12-09 |
| https://github.com/vllm-project/vllm/blob/main/vllm/tokenizers/detokenizer_utils.py | detokenize_incrementally word-boundary logic | 2026-12-09 |
| https://github.com/vllm-project/vllm/blob/main/vllm/tokenizers/registry.py | tokenizer_mode auto-detect (mistral/hf) | 2026-12-09 |
| https://github.com/vllm-project/vllm/blob/main/vllm/tokenizers/mistral.py | MistralTokenizer + Tekkenizer | 2026-12-09 |
| https://github.com/vllm-project/vllm/blob/main/vllm/parser/abstract_parser.py | adjust_request call site (moved from serve/render/serving.py; scale-out consolidation #44512) | 2026-12-09 |
| https://github.com/vllm-project/vllm/blob/main/vllm/tool_parsers/abstract_tool_parser.py | Tool parser adjust_request contract | 2026-12-09 |
| https://github.com/vllm-project/vllm/blob/main/vllm/entrypoints/serve/tokenize/serving.py | /tokenize, /detokenize | 2026-12-09 |
| https://github.com/vllm-project/vllm/pull/27622 | chat_template_kwargs allowlist fix (v0.11.1) | 2026-12-09 |
| https://github.com/vllm-project/vllm/issues/25401 | tokenizer-mode mistral silently ignores --chat-template | 2026-12-09 |
| https://github.com/vllm-project/vllm/releases/tag/v0.11.1 | Shipped PR #27622 | 2026-12-09 |
| https://github.com/vllm-project/vllm/releases | Latest **v0.35.0, 2026-12-08** (isLatest), via v0.33.0 (PyPI 2026-11-02; tag only, no GitHub Release object), v0.34.0 (11-16). transformers requirement per tag read from `requirements/common.txt` and `requirements/test/*.txt`: v0.29.0 `>=5.10.4` (test 5.15.0), v0.30.0 `>=5.10.4` (test 5.16.1), v0.31.0 `>=5.10.4,<5.18.0` (test 5.17.0, cap #59614), v0.32.0 `>=5.16.1,<5.20.0` (test 5.19.0, floor #57387/#59762), v0.33.0 `>=5.16.1,<5.21.0`, v0.34.0 `>=5.16.1,<5.23.0` (test 5.22.0; release note cites #64049/#64529), v0.35.0 `>=5.16.1,<5.26.0` (test 5.25.1, #71120), main `>=5.18.0,<5.28.0`. v0.32.0 also fixed GHSA-4hhp-h66f-j5j7 (chat-template render timeout, #50300). At v0.35.0: `vllm/entrypoints/common/cli_args.py` exists and `launchers/cli_args.py` does not; `renderers/hf.py` `_get_hf_base_chat_template_params` reads `PythonBackend.apply_chat_template`; `vllm/tool_parsers/` holds `gemma4_engine_tool_parser.py`, `hermes_tool_parser.py`, `kimi_k2_tool_parser.py` with `adjust_request`, and no `glm4_moe_tool_parser.py` or `deepseekv32_tool_parser.py`. | 2026-12-09 |

## sglang

| URL | Purpose | Last verified |
|---|---|---|
| https://github.com/sgl-project/sglang/releases | Latest **v1.0.0, 2026-12-04** (isLatest), via v0.5.23 (11-02), v0.5.22 (10-19), v0.5.21 (10-02). v0.5.21 notes: request-supplied `chat_template` rejected by default (#28135, merged 2026-09-25). v1.0.0 `serving_chat.py`: `skip_special_tokens=False` set for gpt-oss/gemma4, requests with tools, and `_patch_reasoning_skip_special_tokens` parsers (`apertus2509`, `kimi_k3`, `xing4_0`, `inkling`, `muse`, `mistral` with `reasoning_effort`); `ModelConfig._get_hf_eos_token_id` still unions `hf_config` and `hf_generation_config` ids; `chat_template_kwargs` merged with no allowlist. v1.0.0 removes SGLang Model Gateway for `sgl-router` 0.1.0. | 2026-12-09 |
| https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/entrypoints/openai/serving_chat.py | Kwargs dict-update, skip_special_tokens overrides, delta slicing | 2026-12-09 |
| https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/managers/detokenizer_manager.py | DetokenizerManager subprocess, DecodeStatus | 2026-12-09 |
| https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/sampling/sampling_params.py | skip_special_tokens per-request | 2026-12-09 |
| https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/configs/model_config.py | _get_hf_eos_token_id union | 2026-12-09 |
| https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/speculative/spec_info.py | SpeculativeAlgorithm enum (no MTP entry) | 2026-12-09 |
| https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/parser/reasoning_parser.py | Registered reasoning parsers | 2026-12-09 |
| https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/parser/conversation.py | FastChat conversation-template registry | 2026-12-09 |
| https://github.com/sgl-project/sglang/issues/22510 | Streaming word-fragment report (red herring) | 2026-12-09 |
| https://github.com/sgl-project/sglang/pull/22549 | Fix: serving_chat.py double-slice | 2026-12-09 |
| https://github.com/sgl-project/sglang/pull/28135 | Reject `chat_template` inside `chat_template_kwargs` unless `--trust-request-chat-template` (field in `python/sglang/srt/arg_groups/fields/serving.py`, default `False`) | 2026-12-09 |
| https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/hf_transformers/tokenizer.py | `_fix_v5_tokenizer_components`, `_fix_v5_add_bos_eos_token` (moved from `srt/utils/hf_transformers/`) | 2026-12-09 |
| https://github.com/sgl-project/sglang/commit/9e7dfcc151e4ba79457851019458567eabfc2764 | Merge commit | 2026-12-09 |

## HuggingFace model repos

| URL | Purpose | Last verified |
|---|---|---|
| https://huggingface.co/moonshotai/Kimi-K2-Instruct/blob/main/tokenization_kimi.py | TikTokenTokenizer custom class | 2026-12-09 |
| https://huggingface.co/moonshotai/Kimi-K2-Instruct/blob/main/tokenizer_config.json | Kimi auto_map, EOS `[EOS]` | 2026-12-09 |
| https://huggingface.co/moonshotai/Kimi-K2-Instruct/blob/main/generation_config.json | eos_token_id 163586 | 2026-12-09 |
| https://huggingface.co/moonshotai/Kimi-K2-Instruct/discussions/31 | EOS ambiguity | 2026-12-09 |
| https://huggingface.co/moonshotai/Kimi-K2.5/discussions/7 | Slow tokenizer note | 2026-12-09 |
| https://huggingface.co/moonshotai/Kimi-K2.6/blob/main/tokenizer_config.json | Half-fix EOS split-brain | 2026-12-09 |
| https://huggingface.co/google/gemma-4-E4B/blob/main/tokenizer_config.json | GemmaTokenizer + Gemma4Processor (`processor_class` read 2026-10-27, same in 26B-A4B-it; class ships from transformers v5.5.0) | 2026-12-09 |
| https://huggingface.co/google/gemma-4-E4B/blob/main/generation_config.json | eos_token_id 1 | 2026-12-09 |
| https://huggingface.co/google/gemma-4-26B-A4B-it/blob/main/generation_config.json | eos_token_id [1, 106, 50] | 2026-12-09 |
| https://huggingface.co/zai-org/GLM-5.1/blob/main/tokenizer_config.json | TokenizersBackend + list extra_special_tokens | 2026-12-09 |
| https://huggingface.co/zai-org/GLM-5.1/blob/main/generation_config.json | Three-ID EOS [154820, 154827, 154829] | 2026-12-09 |
| https://huggingface.co/zai-org/GLM-5.1-FP8/blob/main/tokenizer_config.json | FP8 variant config | 2026-12-09 |
| https://huggingface.co/zai-org/GLM-4.6/blob/main/tokenizer_config.json | PreTrainedTokenizer + dict extra_special_tokens | 2026-12-09 |
| https://huggingface.co/Qwen/Qwen3-0.6B/blob/main/tokenizer_config.json | `<\|im_end\|>` dual role | 2026-12-09 |
| https://huggingface.co/Qwen/Qwen3.5-35B-A3B-Base/blob/main/tokenizer_config.json | Base flips EOS to `<\|endoftext\|>` | 2026-12-09 |
| https://huggingface.co/deepseek-ai/DeepSeek-V3/blob/main/tokenizer_config.json | LlamaTokenizerFast, no added_tokens_decoder | 2026-12-09 |
| https://huggingface.co/deepseek-ai/DeepSeek-V3/raw/main/tokenizer.json | 7.85 MB LFS added_tokens | 2026-12-09 |
| https://huggingface.co/deepseek-ai/DeepSeek-R1/blob/main/tokenizer_config.json | `<think>` only in chat_template | 2026-12-09 |
| https://huggingface.co/microsoft/phi-4/blob/main/tokenizer_config.json | Inverted BOS/EOS | 2026-12-09 |
| https://huggingface.co/mistralai/Mistral-Small-24B-Instruct-2501/blob/main/tokenizer_config.json | LlamaTokenizer + [INST] wrappers | 2026-12-09 |
| https://huggingface.co/nvidia/nemotron-colembed-vl-4b-v2/commit/e707da79538edf17c86abd24d42d603eaec9b3cb | extra_special_tokens list-vs-dict fix | 2026-12-09 |

## Other

| URL | Purpose | Last verified |
|---|---|---|
| https://github.com/QwenLM/Qwen3/issues/927 | config.json vs tokenizer_config EOS drift | 2026-12-09 |
| https://kaitchup.substack.com/p/qwen3-when-im_end-suddenly-becomes | Qwen3 base-vs-instruct EOS flip | 2026-12-09 |

---

## Freshen trap: `CLOSED` + `COMPLETED` can mean *stale bot*

`huggingface/transformers` runs an inactivity bot that closes issues **and the
GitHub API reports `stateReason: COMPLETED`** for them. #45205 (Gemma-4
`chat_template` not auto-loaded) is closed by exactly this route with no fix
merged — a freshen that trusted `state` + `stateReason` would delete a live
gotcha from four files.

The same behaviour was observed in `sgl-project/sglang` on the same day, so treat
it as the default assumption, not a quirk. Always read the closing comment:

```bash
gh issue view <N> -R <owner>/<repo> \
  --json state,closedAt,stateReason,comments \
  --jq '"\(.state) \(.stateReason)\n\(.comments[-1].body[0:200])"'
```

A real fix names a PR or a release. A stale close says "no recent activity".

