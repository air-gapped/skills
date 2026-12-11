# Source citations — SMG (Shepherd Model Gateway), formerly sgl-model-gateway

Freshened: 2026-12-09 — every row probed online. The subject moved: SGLang v1.0.0 (2026-12-04) removed `sgl-model-gateway/` from its repository; the gateway lives on as `smg-project/smg` (SMG, v1.15.0), and `sgl-router` 0.1.0 is a different, SGLang-only router. The skill directory and `name:` became `shepherd-model-gateway` on 2026-12-11. The `lmsysorg/sgl-model-gateway:v0.3.2` image is frozen upstream.
Frozen: 2026-12-09, facts as of this date, not maintained

Dated index of every external claim in this skill. `Last verified` is when the source was last cross-checked against upstream. `freshen` mode re-probes the rows and re-stamps them.

## Upstream project (SMG)

| Source | Claim in skill | Last verified | Pinned |
|---|---|---|---|
| https://github.com/smg-project/smg | Standalone gateway repo (was `lightseekorg/smg`; the old path redirects). Router crate in `model_gateway/`, tokenizer crate `llm-tokenizer` in `crates/tokenizer/`, mesh in `crates/mesh/`, chart in `deploy/helm/smg/`. Active, not archived. | 2026-12-09 | latest release v1.15.0 (2026-11-10); no newer release on 2026-12-09 |
| https://lightseek.org/smg/ | Versioned upstream docs: configuration reference (flags, defaults, env vars), metrics reference, high-availability, service discovery, authentication, admin API, tokenization APIs. Release notes v1.1.0 to v1.15.0 swept for breaking, removed, renamed and deprecated items. | 2026-12-09 | v1.15.0 |
| `smg-project/smg@v1.15.0` `model_gateway/src/main.rs`, `config/validation.rs` | Flag set and defaults; tokenizer path rules (local path must hold a tokenizer layout; missing path allowed only when a gRPC worker can register); `--disable-tokenizer-autoload`. | 2026-12-09 | v1.15.0 |
| `smg-project/smg@v1.15.0` `bindings/python/pyproject.toml`, `src/smg/{cli,router_args}.py` | PyPI package `smg`, CLI `smg launch` / `smg serve`, module `smg.launch_router`; image entrypoint `python3 -m smg.launch_router`; Python launcher accepts `bucket` only for `--prefill-policy`; mesh flags present. | 2026-12-09 | PyPI smg 1.15.0 |
| `smg-project/smg@v1.15.0` `docker/Dockerfile`, Docker Hub `lightseekorg/smg` | Image `lightseekorg/smg:<x.y.z>` (no `v` prefix). Tags 1.15.0 (2026-12-07), 1.14.0, 1.13.0, ...; `latest` (2026-11-03) equals 1.14.0, so it trails the newest release. Engine images under `ghcr.io/smg-project/smg`. | 2026-12-09 | 1.15.0 |
| `smg-project/smg@v1.15.0` `deploy/helm/smg/{Chart.yaml,README.md,templates/}` | OCI chart `oci://ghcr.io/smg-project/charts/smg`: router and worker Deployments, RBAC, PDB, HPA, ServiceMonitor, PrometheusRule, Grafana dashboard ConfigMap, Secrets, ingress. | 2026-12-09 | chart 1.15.0 |
| `smg-project/smg@v1.15.0` `grpc_servicer/README.md` | `smg-grpc-servicer` 0.16.0 pairs with SMG 1.15.0; Rust servicer default on vLLM, SGLang, TokenSpeed from 1.15 (`--servicer-impl python` is the deprecated Python one; TRT-LLM stays Python). | 2026-12-09 | PyPI smg-grpc-servicer 0.16.0 |
| `vllm-project/vllm` `setup.py`, `entrypoints/common/cli_args.py` | `vllm serve --grpc` (since v0.14.0); extra `grpc` pulls `smg-grpc-servicer[vllm]`. | 2026-12-09 | origin/main, v0.34.0 |
| https://lightseek.org/smg/reference/ (configuration, metrics, extension API) | `/readiness` answers 200 only while every role has enough healthy workers; `/health`, `/liveness`, `/readiness`, `/v1/models` are public; `/workers` is control-plane (control-plane key or JWT; shared `--api-key` only when none configured); `--max-concurrent-requests -1` derives 1024 per core (at least 4096); `--cb-window-duration-secs` unused; `smg_worker_cb_state` 0 closed / 1 open / 2 half-open; `smg_router_ttft_seconds` recorded on the gRPC router only; 140+ `smg_*` families. | 2026-12-09 | v1.15.0 |
| https://lightseek.org/smg/concepts/architecture/high-availability | Mesh = SWIM gossip plus CRDT; syncs worker registry and cache-tree updates (best effort); rate limits and circuit-breaker state per replica; `--router-selector`, `--mesh-advertise-host`, mesh mTLS; peers' mesh port from `sglang.ai/mesh-port` annotation. The old `crdts = "7.3"` crate pin no longer appears in any Cargo.toml (mesh crate implements its own). | 2026-12-09 | v1.15.0 |
| https://lightseek.org/smg/getting-started/service-discovery | `smg.ai/worker-ports`, `smg.ai/kv-connector` annotations, pods-only RBAC, auto-probed connection mode, IGW on automatically, `--model-id-from`, drain and auto-recovery. | 2026-12-09 | v1.15.0 |
| https://lightseek.org/smg/concepts/security/authentication | Data-plane vs control-plane keys; `SMG_API_KEY` and related env vars; gateway key not forwarded upstream since v1.14; `POST /workers` spec (`models[]`, `runtime_type`, `labels`, `api_key`). | 2026-12-09 | v1.15.0 |
| `smg-project/smg` release notes v1.13.0 to v1.15.0 | consistent_hashing no longer keys on `Authorization` (v1.13); Postgres/Oracle history stores need schema migration (v1.13+); gRPC no longer requires an HF tokenizer (v1.1.0); PD/EPD with vLLM over NIXL/Mooncake. | 2026-12-09 | v1.15.0 |
| `sgl-project/sglang@v1.0.0` `python/sglang/srt/arg_groups/serving_hook.py` | `--grpc-mode` without `--encoder-only` raises "--grpc-mode serves the encoder over gRPC and requires --encoder-only; use --grpc-port for the native gRPC server". | 2026-12-09 | v1.0.0 |
| `smg-project/smg@v1.15.0` `grpc_servicer/README.md`, `pyproject.toml`; v1.15.0 release notes | SGLang servicer: `pip install smg-grpc-servicer[sglang]` (`sglang>=0.5.21`), `sglang serve --model-path <m> --grpc-mode`; engine image `1.15.0-sglang-v0.5.21`. | 2026-12-09 | v1.15.0 |
| `smg-project/smg@v1.15.0` `model_gateway/src/workflow/steps/local/{discover_metadata,create_worker}.rs`, `endpoints/models.rs` | vLLM HTTP metadata from `/v1/models` (`id` -> served_model_name -> model_id, `root` -> model_path, `max_model_len`) and `/version`; an unknown model gets 404. | 2026-12-09 | v1.15.0 |

## SGLang-side rows

| Source | Claim in skill | Last verified | Pinned |
|---|---|---|---|
| https://github.com/sgl-project/sglang/releases/tag/v1.0.0 | `sgl-model-gateway/` removed (#50076, #49727, #50643, #50671, #50732); `sgl-router` 0.1.0 replaces it (PyPI `sgl-router`, `lmsysorg/sgl-router:v0.1.0`, shipped in SGLang images); the router in the v1.0.0 images rejects gateway-only flags with their replacement, the PyPI 0.1.0 package does not; not every gateway feature exists in it. | 2026-12-09 | v1.0.0 published 2026-12-04 |
| https://github.com/sgl-project/sglang/tree/main/sgl-router | Slim router: one model per router, policies `power_of_two` / `cache_aware` / `session_aware`, `sgl_router_*` metrics on the serving port, `--enable-mesh` and other mesh flags marked unsupported. `sgl-model-gateway/` returns 404 on main. 2026-12-09: the README now also covers bucketed (length-tier) deployments, an external KV indexer, EndpointSlice discovery and its own semver track; `--model-id` still required, default `--policy power_of_two`; none of the skill's claims changed. | 2026-12-09 | main |
| PyPI `sglang-router` | Last release 0.3.2; Docker `lmsysorg/sgl-model-gateway` tags: `latest` and `v0.3.2` (2026-05-27), `v0.3.1`, `v0.3.0`; no newer tag. `lmsysorg/sgl-router` tags: `v0.1.0`, `latest` (2026-11-18), `nightly` (rebuilt daily, 2026-12-09). | 2026-12-09 | sglang-router 0.3.2 |
| https://docs.sglang.io/docs/advanced_features/sgl_model_gateway.md | **Redirects to the DP/DPA router guide**; the gateway page is gone. Cite lightseek.org/smg instead. | 2026-12-09 | redirect to `dp_dpa_router_guide.md` |
| https://github.com/sgl-project/sglang/pull/14283 | Crate rename `sglang-router` to `sgl-model-gateway` (history only). | 2026-12-09 | merged 2025-12-02 |
| https://github.com/sgl-project/sglang/pull/14312 | Source dir rename `sgl-router/` to `sgl-model-gateway/` (history only; the name `sgl-router` was later reused). | 2026-12-09 | merged 2025-12-05 |
| https://github.com/sgl-project/sglang/pull/13120 | First-class vLLM gRPC backend in the router (history only). | 2026-12-09 | merged 2025-11-12 |
| https://github.com/sgl-project/sglang/issues/20184 | Multi-port discovery request against the removed gateway. SMG supports it through `smg.ai/worker-ports`. | 2026-12-09 | Closed 2026-05-10 by the stale bot, not by a fix |
| https://github.com/sgl-project/sglang/issues/17623 | Operator repro: cache_aware about equal to k8s round-robin with abundant KV memory. Kept as a measurement. | 2026-12-09 | Closed 2026-04-14 by the stale bot |
| https://github.com/sgl-project/sglang/issues/37554 | Worker with failed metadata discovery registered permanently as `model_id: "unknown"` (removed in-tree gateway). Not reproduced on SMG; skill tells operators to compare registered `model_id` values with the expected set. | 2026-12-09 | Closed 2026-10-20 not_planned by the reporter, who moved to SMG |
| https://github.com/sgl-project/sglang/issues/39400 | Unauthenticated `PUT /route` on the PD bootstrap service (SGLang engine). | 2026-12-09 | Closed 2026-11-16 by the stale bot, no fix |

## Tokenizer crate

| Source | Claim in skill | Last verified | Pinned |
|---|---|---|---|
| https://crates.io/crates/llm-tokenizer | Latest 2.0.0 (sparse index `index.crates.io`); workspace dependency in smg v1.15.0. The crates.io HTML page returns 403 to curl. | 2026-12-09 | 2.0.0 |
| `smg-project/smg@v1.15.0` `crates/tokenizer/src/factory.rs` | Directory scan order: `tekken.json`, `tokenizer.json`, `vocab.json` + `merges.txt`, `tiktoken.model` / `*.tiktoken`; SentencePiece and GGUF return "not yet supported"; `is_likely_openai_model` names use built-in tiktoken. | 2026-12-09 | v1.15.0 |
| `smg-project/smg@v1.15.0` `crates/tokenizer/src/{tiktoken,kimi_k2_tokenizer,hub}.rs` | `cl100k_base` split pattern is the default, Kimi K2 family gets `KIMI_K2_PATTERN`; hub fetch uses `hf-hub` 0.5.0 whose `from_env` reads `HF_ENDPOINT`, `HF_TOKEN`, `HF_HOME`; no `HF_HUB_OFFLINE` handling; revision `main`. | 2026-12-09 | v1.15.0 |

## vLLM cross-references

| Source | Claim in skill | Last verified | Pinned |
|---|---|---|---|
| `vllm/entrypoints/cli/serve.py` (`is_external_lb`, `is_hybrid_lb`) | DP load-balancer modes: internal (default), external (`--data-parallel-external-lb`), hybrid. | 2026-12-09 | origin/main |
| `vllm/config/parallel.py` (`data_parallel_external_lb` docstring) | "useful for a 'one-pod-per-rank' wide-EP setup in Kubernetes". | 2026-12-09 | origin/main |
| `vllm/entrypoints/common/cli_args.py` | `--disable-log-requests` no longer exists (`--enable-log-requests`, default off); `--enable-server-load-tracking` and `--enable-prompt-tokens-details` exist; `/server_info` gated by `VLLM_SERVER_DEV_MODE`. | 2026-12-09 | origin/main |

## HuggingFace model references

| Source | Claim in skill | Last verified | Pinned |
|---|---|---|---|
| https://huggingface.co/moonshotai/Kimi-K2.6 | Ships `tiktoken.model`, `tokenizer_config.json`, `chat_template.jinja`, `tokenization_kimi.py`, `kimi_k25_processor.py`, `kimi_k25_vision_processing.py`, `media_utils.py`, `preprocessor_config.json`, `configuration_*.py`, `modeling_*.py`, `tool_declaration_ts.py`. No `tokenizer.json`. | 2026-12-09 | repo sha 7eb5002f6aad (2026-05-19) |
| https://huggingface.co/moonshotai/Kimi-K2-Instruct | Reference: same tiktoken-only file shape. | 2026-12-09 | repo sha fd1984e2b7a3 (2026-04-23) |

## Metric and naming history

| Source | Claim in skill | Last verified | Pinned |
|---|---|---|---|
| Dec 2025 rename | `sgl_router_*` to `smg_*` Prometheus prefix; binary names `sgl-model-gateway` / `smg` / `amg`; release tags `gateway-vX.Y.Z` (SMG tags are `vX.Y.Z`). Python launcher module was `sglang_router`, now `smg.launch_router`. | 2026-12-09 | event date Dec 2025 |

## Freshen trap: sglang's stale bot closes issues as COMPLETED

**In `sgl-project/sglang`, `state: CLOSED` does not mean fixed.** Issues #20184, #17623 and #39400 were closed by the inactivity bot (*"This issue has been automatically closed due to inactivity"*) and GitHub reports `stateReason: COMPLETED`. A freshen that reads only `state` and `stateReason` would conclude the limitations were resolved. Read the closing comment:

```bash
gh issue view <N> -R sgl-project/sglang \
  --json state,closedAt,stateReason,comments \
  --jq '"\(.state) \(.stateReason)\n\(.comments[-1].body[0:200])"'
```

## How to refresh

Run `skill-improver freshen shepherd-model-gateway` to re-probe these references and stamp fresh `Last verified` dates. Release notes of `smg-project/smg` since the pinned tag are the first thing to read.
