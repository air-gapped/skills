# OCR / document parsing — operator reference

Load when the question is about DeepSeek-OCR, dots-OCR, GLM-OCR,
Nemotron-Parse, LightOnOCR, or serving any VLM for document-image
extraction.

## 1. Mental model

OCR in vLLM is not a separate runner or endpoint. It's a **multimodal
generate** workload served through `/v1/chat/completions`, with the model
doing the heavy lifting. The "OCR" models below are VLMs whose training
biases them hard toward transcription of document images.

```
--runner generate            # implicit; don't set it
# NO /v1/ocr endpoint exists — use /v1/chat/completions with image inputs
```

## 2. The dedicated OCR-purpose models

| Model | vLLM class | File | Notes |
|---|---|---|---|
| `deepseek-ai/DeepSeek-OCR` | `DeepseekOCRForCausalLM` | `vllm/model_executor/models/deepseek_ocr.py` | 3B, the reference OCR model since Oct 2025 |
| `deepseek-ai/DeepSeek-OCR-2` | `DeepseekOCR2ForCausalLM` | `deepseek_ocr2.py` | v2, wider layout support. TTFT optimisation in v0.27.0 (#49531) |
| `THUDM/glm-ocr-*` | `GlmOcrForConditionalGeneration` | `glm_ocr.py` | `model_type=glm_ocr` inside glm4_1v family |
| `glm-ocr-mtp-*` | `GlmOcrMTP` (arch `GlmOcrMTPModel`) | `glm_ocr_mtp.py` | multi-token prediction variant |
| `rednote-hilab/dots.ocr` (family) | `DotsOCRForCausalLM` | `dots_ocr.py` | dense layout + table handling |
| `nvidia/Nemotron-Parse-*` | `NemotronParseForConditionalGeneration` | `nemotron_parse.py` | layout parsing + structure |
| `Lighton/Ocr-*` | `LightOnOCRForConditionalGeneration` | `lightonocr.py` | lightweight |
| Qianfan-OCR | `QianfanOCRForConditionalGeneration` | `qianfan_ocr.py` | added v0.21.0 (#40136) |
| `baidu/Unlimited-OCR` | `UnlimitedOCRForCausalLM` | `unlimited_ocr.py` | added v0.25.0 (#46564); Triton R-SWA backend #47102. Benchmarked on OmniDocBench |
| `baidu/Unlimited-OCR-2` | `UnlimitedOCR2TextForCausalLM` | `unlimited_ocr.py` | added v0.34.0 (#64016); DASH sparse attention, 16 crops |
| `nvidia/Nemotron-3.5-Parse` | `RadioMBartPrefixForCausalLM` | `nemotron_parse3_5.py` | added v0.33.0 (#61651); `--trust-remote-code` |
| `openbmb/MiniCPM-OCR-1.0` | `MiniCPMOcrForConditionalGeneration` | `minicpm_ocr.py` | added v0.33.0 (#63095). Send `chat_template_kwargs={"enable_thinking": false}` for plain transcription — otherwise the output opens with `<think>` |
| `ibm-granite/granite-docling-v2-2b` | `GraniteDoclingForConditionalGeneration` | Transformers modeling backend (no dedicated file) | added v0.35.0 (#66581); the vLLM docs name it `ibm-granite/granite-for-docling-2b`, which the Hub redirects here. Checkpoints with `vision_config.use_fine_route` take `fine_route=True` in `--mm-processor-kwargs` or per request for four times as many image tokens per tile |
| `PaddlePaddle/PaddleOCR-VL` | `PaddleOCRVLForConditionalGeneration` | `paddleocr_vl.py` | vision encoder batched across images from v0.33.0 (#61458) |

Plus: any general VLM (Qwen2.5-VL, InternVL, GLM-4.1V, MiniCPM-V) handles
OCR reasonably well via chat completion — just not as efficiently or
accurately as the purpose-built models on dense document images.

## 3. DeepSeek-OCR — canonical recipe

Recipe: <https://recipes.vllm.ai/deepseek-ai/DeepSeek-OCR> (source:
`recipes/models/deepseek-ai/DeepSeek-OCR.yaml` in the vLLM repo). **The recipe
and the in-repo `recipes/` files still carry the v0.33.0-era
`--logits-processors` line; it fails on v0.34.0 and later.**

```bash
# v0.34.0 and later
vllm serve deepseek-ai/DeepSeek-OCR \
  --no-enable-prefix-caching \
  --mm-processor-cache-gb 0

# v0.31.0 – v0.33.0
VLLM_USE_V2_MODEL_RUNNER=0 \
vllm serve deepseek-ai/DeepSeek-OCR \
  --logits-processors vllm.model_executor.models.deepseek_ocr:NGramPerReqLogitsProcessor \
  --no-enable-prefix-caching \
  --mm-processor-cache-gb 0
```

**What changed on v0.34.0.** Model Runner V1 and the V1 logits-processor API
are removed (#63373), and `NGramPerReqLogitsProcessor` was deleted with them
from `deepseek_ocr.py` and `unlimited_ocr.py`. `--logits-processors
…:NGramPerReqLogitsProcessor` now raises `AttributeError` at load,
`VLLM_USE_V2_MODEL_RUNNER=0` aborts startup, and the `ngram_size` /
`window_size` / `whitelist_token_ids` request fields (§4) have no consumer. No
in-tree V2 port exists; PR #57540 (native GPU no-repeat n-gram masking) is
open. Choices until one lands:

1. Stay on v0.33.0 with `VLLM_USE_V2_MODEL_RUNNER=0` and the recipe above.
2. Run v0.34.0 without a processor and bound runaway output with
   `max_tokens`; long pages can loop and dense tables degrade.
3. Subclass `vllm.v1.worker.gpu.sample.logits_processor.LogitsProcessor`
   (V2 interface), ship it in an importable module and pass it as
   `--logits-processors <module>:<Class>`. A V1-interface class is rejected.

| Running version | Result with the recipe's `--logits-processors` line |
|---|---|
| v0.28.x and below | V1 is the default — works |
| v0.29.x–v0.30.x | vLLM logs `Model Runner V2 does not yet support custom logits processors; using the V1 model runner instead.` — works |
| v0.31.0–v0.33.0 | startup fails without `VLLM_USE_V2_MODEL_RUNNER=0`: `ValueError: NGramPerReqLogitsProcessor is not a subclass of vllm.v1.worker.gpu.sample.logits_processor.LogitsProcessor` |
| v0.34.0 and later | processor removed — load fails |

Three non-obvious flags. Only the first changes output (v0.31.0–v0.33.0 only —
removed in v0.34.0); the other two remove overhead:

1. **`--logits-processors ...NGramPerReqLogitsProcessor`** — applies the
   table-token whitelist (`{128821, 128822}`) with `ngram_size=30`,
   `window_size=90`. Without it, dense tables regress badly. Note the class
   does not hard-code those numbers: it reads `whitelist_token_ids`,
   `ngram_size` and `window_size` from each request's `extra_args`
   (`deepseek_ocr.py` at v0.33.0). A request without `ngram_size` gets
   **no processor at all** — every client must send the §4 request shape.
2. **`--no-enable-prefix-caching`** — OCR requests don't share prefixes;
   the cache is pure bookkeeping overhead. Keep this spelling: upstream docs
   from v0.33.0 write `--disable-prefix-caching`, which v0.32.x and older
   reject as an unknown argument; `--no-enable-…` parses on every version.
3. **`--mm-processor-cache-gb 0`** — multimodal processor caching targets
   repeated images (which OCR doesn't do) and wastes RAM.

**Mode is hard-coded to GUNDAM** (base=1024, image=640, crop=True). The
upstream repo's Tiny/Small/Base/Large modes are not yet switchable via env
vars in vLLM; follow the upstream tracker if a deployment needs a different
resolution profile.

Published throughput: ~2500 tok/s on a single A100-40 GB, ~200 k pages/day.

## 4. Request format

OpenAI chat-completions with images. On v0.31.0–v0.33.0 the `extra_body`
block is mandatory for DeepSeek-OCR and Unlimited-OCR — it is what switches the
logits processor on. On v0.34.0 and later drop `vllm_xargs`; only
`skip_special_tokens` still matters:

```python
from openai import OpenAI
client = OpenAI(base_url="http://localhost:8000/v1", api_key="unused")

r = client.chat.completions.create(
    model="deepseek-ai/DeepSeek-OCR",
    messages=[{
        "role": "user",
        "content": [
            {"type": "image_url",
             "image_url": {"url": "data:image/png;base64," + b64}},
            {"type": "text", "text": "Free OCR."},
        ],
    }],
    max_tokens=4096,
    temperature=0,
    extra_body={
        "skip_special_tokens": False,
        "vllm_xargs": {                 # -> SamplingParams.extra_args
            "ngram_size": 30,
            "window_size": 90,
            "whitelist_token_ids": [128821, 128822],   # <td>, </td>
        },
    },
)
print(r.choices[0].message.content)
```

Offline (`LLM.generate`): prompt `"<image>\nFree OCR."` and
`SamplingParams(temperature=0.0, max_tokens=8192, skip_special_tokens=False,
extra_args=dict(ngram_size=30, window_size=90, whitelist_token_ids={128821, 128822}))`.

Prompt conventions per model:

| Model | Prompt style | Output |
|---|---|---|
| DeepSeek-OCR | `"Free OCR."` | plain text, no layout |
| DeepSeek-OCR | `"<\|grounding\|>Convert the document to markdown."` | markdown with layout boxes (tables as HTML `<td>`) |
| DeepSeek-OCR | `"<\|grounding\|>OCR this image."` / `"Parse the figure."` | non-document image / figure |
| dots.ocr | `"请识别图像内容"` | raw text (model is Chinese-first) |
| GLM-OCR | standard VLM prompt | varies |
| Nemotron-Parse | structure-aware prompt per model card | JSON / structured |

Check the model card for exact prompt tokens. Prompts matter more for OCR
than for general chat — the model was trained on specific instruction
templates. DeepSeek-OCR wants its short fixed prompts, not free-form
instructions; offline, prefix them with `<image>\n`.

## 5. Image-input specifics

- **Base64 data URLs** work out of the box. Large images (>1 MB base64)
  add request-parsing cost; prefer URL references for scanned documents
  when possible.
- **Raster formats only from v0.32.0** (#60022). Request images are opened
  against `ALLOWED_IMAGE_FORMATS`; EPS/PostScript and WMF are refused.
  Rasterize vector scans (PDF/EPS/WMF) to PNG client-side.
- **Undecodable images return 400 from v0.34.0** — decompression bombs
  (Pillow's check), corrupt AVIF/BLP files and disabled local-media access
  (#60308, #63433, #64032); below v0.34.0 these surfaced as HTTP 500.
- **Multi-page documents** — split client-side into one image per page.
  vLLM handles one image per message cleanly; some VLMs accept multiple
  images per message (see per-model docs for limit).
- **Per-request media budget from v0.33.0** (#61226). Every image, audio
  clip and video frame in one chat request (from v0.35.0 also a batched chat
  request, and a pooling or scoring request, #68249) draws on one decoded-size budget,
  `VLLM_MAX_MEDIA_REQUEST_DECODE_BYTES` (default 715,827,880; an image costs
  width × height × 4 bytes, so ~179 MP in total — about 21 letter pages at
  300 DPI), and all URL downloads on `VLLM_MAX_MEDIA_REQUEST_DOWNLOAD_SIZE_MB`
  (default 256). Over either, the request fails with `Request decoded media
  exceeds VLLM_MAX_MEDIA_REQUEST_DECODE_BYTES` / `Request media downloads
  exceed …`. Send one page per request, or raise the variables (`0` disables
  a budget). The per-item limits (`VLLM_MAX_IMAGE_PIXELS`, 256 MB per
  download) still apply.
- **Per-prompt preprocessing budget from v0.35.0** (#69098).
  `VLLM_MAX_MEDIA_PREPROCESSING_BYTES` (default 715,827,880; `0` disables)
  bounds the pixel tensors a processor builds for one prompt. The DeepSeek-OCR
  and DeepSeek-VL2 image processors enforce it: a prompt with many pages or
  crops fails with `Image preprocessing exceeds
  VLLM_MAX_MEDIA_PREPROCESSING_BYTES=…`. Send fewer pages per prompt or
  raise it.
- **Opt-in TorchCodec image decoding from v0.35.0** (#63369):
  `--media-io-kwargs '{"image": {"image_backend": "torchcodec"}}'`
  (`torchcodec >= 0.16`; default `pil`) decodes JPEG, PNG, WebP and AVIF to
  CHW uint8 tensors; leave it off for OCR unless a profile shows decode time.
- **Encoder CUDA graphs (off by default).** `--compilation-config
  '{"cudagraph_mm_encoder": true}'` captures the vision encoder; DeepSeek-OCR-2
  (#64311, release notes: 20 to 24 percent lower latency) and dots.ocr
  (#63074) support it from v0.35.0. Other OCR models fall back to eager.
- **Image resolution** — server does resizing per model's
  `MultiModalConfig`. For DeepSeek-OCR, the GUNDAM mode crops + tiles
  up to 1024 px base, 640 px per crop. A 300 DPI letter-size page
  (~2550×3300) gets tiled into ~12 crops.
- **Batching** — vLLM batches multiple OCR requests in a single engine
  step. Throughput scales roughly linearly with batch up to the encoder
  bottleneck (~8 concurrent images on A100).

## 6. Known sharp edges

1. **`--enable-prefix-caching` left on** — doesn't crash, but costs memory
   and the cache never helps. Always disable for OCR traffic.
2. **General VLMs as "OCR"** — works for short text on images (signs,
   screenshots) but degrades fast on dense documents, tables, and handwriting.
   If OCR is the primary workload, use a purpose-built model.
3. **Nemotron-Parse JSON schema** — the model card spells out the schema.
   Free-form prompts produce less structured output; stick to the
   documented instruction templates.
4. **Tensor parallelism** — works on the purpose-built OCR models but
   rarely worth it below 7B. These models are already encoder-bottlenecked
   on single-GPU setups. **Exception — dots.ocr / dots.mocr through v0.33.0:**
   with `--tensor-parallel-size` > 1 every region comes back as the same
   "does not contain any text … blurry image" sentence (vision-tower QKV split,
   #64541; fixed in v0.34.0 by #64543). Below v0.34.0 run TP=1 or add
   `--mm-encoder-tp-mode data`.
5. **GLM-OCR model_type quirk** — it's `glm_ocr` inside the `glm4_1v`
   family. If auto-detection picks the plain `glm4_1v` class, the model
   runs but without OCR-specific preprocessing; pin via
   `--hf-overrides '{"model_type": "glm_ocr"}'` if needed.
6. **EngineCore dies on a half-black / half-white page (DeepSeek-OCR, OCR-2,
   Unlimited-OCR, below v0.32.0).** A normalized pixel tensor summing to
   exactly zero was treated as "no image" and tripped the encoder-output
   check (#59417). Upgrade to ≥v0.32.0 for any public-facing OCR endpoint.
7. **Startup fails with `triton.compiler.errors.CompilationError … Cannot
   access global variable LOG2E from within @jit'ed function`, then `Engine
   core initialization failed`** (DeepSeek-OCR, DeepSeek-OCR-2, Unlimited-OCR —
   the shared DeepEncoder attention kernel). Reported on v0.32.0; the kernel
   code is identical in v0.30.0–v0.33.0 and the upstream issue (#62848) is
   still open. v0.34.0 declares the constant `tl.constexpr` (#64016), which
   Triton accepts as a global. On v0.30.0–v0.33.0 set
   `TRITON_ALLOW_NON_CONSTEXPR_GLOBALS=1` in the server environment.
   No attention backend and no `--enforce-eager` avoids it — the failing
   kernel is the vision encoder's.

## 7. Pairing OCR + a language model

Common pattern: use a fast OCR model (DeepSeek-OCR) to extract text, then
feed text to a general LLM for reasoning. Two approaches:

- **Two-serve**: deploy DeepSeek-OCR on one vLLM port, a general LLM on
  another. Client orchestrates.
- **One-serve**: use a strong general VLM (Qwen2.5-VL-72B, InternVL3-78B)
  that does OCR + reasoning in a single chat turn. Lower latency, higher
  cost per token.

Pick based on throughput vs latency requirements. OCR-then-LLM is cheaper
per page; single-VLM is lower-latency for interactive use.

## 8. Source anchors (v0.35.0)

- `vllm/model_executor/models/deepseek_ocr.py` — `DeepseekOCRForCausalLM`
  (`NGramPerReqLogitsProcessor`, is removed)
- `vllm/model_executor/models/deepseek_ocr2.py` — v2
- `vllm/model_executor/models/glm_ocr.py`, `glm_ocr_mtp.py`
- `vllm/model_executor/models/dots_ocr.py`
- `vllm/model_executor/models/lightonocr.py`
- `vllm/transformers_utils/processors/image_budget.py` — per-prompt
  preprocessing budget
- `vllm/multimodal/parse.py` — image-input parsing
- Recipe: `recipes/models/deepseek-ai/DeepSeek-OCR.yaml`, rendered at
  <https://recipes.vllm.ai/deepseek-ai/DeepSeek-OCR>

## 9. Related skills

- `vllm-nvidia-hardware` — VLM HBM sizing; multi-image VLMs eat memory fast
  on long documents.
- `vllm-caching` — KV offload isn't useful for OCR (no prefix reuse), so
  most of that skill's advice doesn't apply; this is the one place where
  turning KV features off is correct.
