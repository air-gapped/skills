# Sources — llm-d-best-practices

Freshened: 2026-12-08

Facts were read at the release tags (llm-d v1.1.0 umbrella, llm-d-router v1.1.0,
llm-d-kv-cache v1.1.0, llm-d-inference-sim v1.1.0) and at v1.0.0 for the 1.0 column,
from local clones and GitHub release pages. Issue states as of 2026-12-07.

| Ref | URL | Last verified | Notes |
|---|---|---|---|
| llm-d v1.1.0 release notes | https://github.com/llm-d/llm-d/releases/tag/v1.1.0 | 2026-12-07 | version table, image table, guides |
| llm-d v1.0.0 release notes | https://github.com/llm-d/llm-d/releases/tag/v1.0.0 | 2026-12-07 | 1.0 pins, 0.x→1.0 renames |
| llm-d-router v1.1.0 release notes | https://github.com/llm-d/llm-d-router/releases/tag/v1.1.0 | 2026-12-07 | "Upgrade Steps & Deprecations": zmqEndpoint, profile validation, vllmgrpc-parser, use_openai_format, endpoint subsetting, decode-chunk-size |
| llm-d-router v1.0.0 release notes | https://github.com/llm-d/llm-d-router/releases/tag/v1.0.0 | 2026-12-07 | renames, removed config keys, metric renames |
| guides/env.sh | https://github.com/llm-d/llm-d/blob/v1.1.0/guides/env.sh | 2026-12-07 | pins, chart names |
| guides (release-1.1) | https://github.com/llm-d/llm-d/tree/v1.1.0/guides | 2026-12-07 | optimized-baseline, precise-prefix-cache-routing, pd-disaggregation, tiered-prefix-cache, flow-control, workload-autoscaling, thunder-agent configs |
| router recipes values | https://github.com/llm-d/llm-d/blob/v1.1.0/guides/recipes/router/base.values.yaml | 2026-12-07 | EPP resources |
| routerlib chart values | https://github.com/llm-d/llm-d-router/tree/v1.1.0/config/charts | 2026-12-07 | router.epp.*, proxy, tokenizer, monitoring, watchConfigFile, digest |
| EPP config API | https://github.com/llm-d/llm-d-router/tree/v1.1.0/pkg/epp/config | 2026-12-07 | schema, default injection, hot reload rules |
| Plugin docs | https://github.com/llm-d/llm-d-router/tree/v1.1.0/docs | 2026-12-07 | plugin catalog, stability levels, flow control, saturation detectors |
| Hot reload | https://github.com/llm-d/llm-d-router/blob/v1.1.0/config/charts/README.md and https://github.com/llm-d/llm-d-router/blob/v1.1.0/docs/architecture.md | 2026-12-07 | what reloads, chart values, metrics |
| Flow control docs | https://github.com/llm-d/llm-d-router/tree/v1.1.0/pkg/epp/flowcontrol | 2026-12-07 | bands, per-flow bounds, Retry-After, dropped reasons |
| weighted-fair-share plugin | https://github.com/llm-d/llm-d-router/blob/v1.1.0/pkg/epp/framework/plugins/flowcontrol/fairness/weightedfairshare/README.md | 2026-12-07 | params and defaults |
| qos-contract plugin | https://github.com/llm-d/llm-d-router/blob/v1.1.0/pkg/epp/framework/plugins/requesthandling/requestheader/qoscontract/README.md | 2026-12-07 | classes, modes, metrics |
| InferenceObjective CRD | https://github.com/llm-d/llm-d-router/tree/v1.1.0/apix | 2026-12-07 | v1 poolRefs/poolSelector; v1alpha2 deprecation |
| Disagg sidecar | https://github.com/llm-d/llm-d-router/tree/v1.1.0/cmd/pd-sidecar | 2026-12-07 | flags, connectors, headers |
| p2p-syncer / redis-syncer | https://github.com/llm-d/llm-d-router/tree/v1.1.0/pkg/epp/datalayer | 2026-12-07 | config, limits |
| Active-active EPP | https://github.com/llm-d/llm-d/blob/v1.1.0/docs/operations/components/router.md | 2026-12-07 | HA modes, scaling factors, RFC status |
| llm-d-kv-cache v1.1.0 | https://github.com/llm-d/llm-d-kv-cache/releases/tag/v1.1.0 | 2026-12-07 | kvEventsConfig, pod discovery, dual-key index, tiers |
| KV events docs | https://github.com/llm-d/llm-d-kv-cache/tree/v1.1.0/docs | 2026-12-07 | topic format, replay, engine flags |
| llm-d-inference-sim v1.1.0 | https://github.com/llm-d/llm-d-inference-sim/releases/tag/v1.1.0 | 2026-12-07 | renumbering, flags, limits |
| sim README | https://github.com/llm-d/llm-d-inference-sim/blob/v1.1.0/README.md | 2026-12-07 | flags, fake metrics, failure injection |
| llm-d-autoscaling | https://github.com/llm-d/llm-d-autoscaling | 2026-12-07 | KEDA blueprints; WVA deprecation |
| Workload autoscaling guide | https://github.com/llm-d/llm-d/tree/v1.1.0/guides/workload-autoscaling | 2026-12-07 | keda-epp paths, token-aware, uncached-concurrency |
| Observability recipes | https://github.com/llm-d/llm-d/tree/v1.1.0/guides/recipes/observability | 2026-12-07 | dashboards, alerts |
| doctor tool | https://github.com/llm-d/llm-d-router/tree/v1.1.0/tools/doctor | 2026-12-07 | analyze |
| Docs site | https://llm-d.ai/docs | 2026-12-07 | architecture, guides |
| Open issues (router) | https://github.com/llm-d/llm-d-router/issues | 2026-12-07 | #5047 #5029 #4992 #4936 #4938 #4877 #4996 #5003 #4644 #4844 #4970 #4998 #4208 #4999 #4611 #4662 #4646 #5012 #4909 #4794 #4842 #4650 #4981 #4903 |
| Open issues (llm-d) | https://github.com/llm-d/llm-d/issues | 2026-12-07 | #3249 #3196 |
| Open issues (kv-cache) | https://github.com/llm-d/llm-d-kv-cache/issues | 2026-12-07 | #768 |
| vLLM LMCache pin | https://github.com/vllm-project/vllm/issues/69358 | 2026-12-07 | why the LMCache overlay lags |
| KV-events ZMQ guard: router `pkg/kvevents/pool.go`, `preciseprefixcache/{producer,extractor}.go`, producer README | https://github.com/llm-d/llm-d-router/tree/v1.1.0/pkg/kvevents (tag v1.1.0 = `16d145f3078621f2ed4a7b795259be4692c58505`; v1.0.0 = `b9393d1a`) | 2026-12-08 | startup error text pool.go:358-361, deprecation log producer.go:272-275, defaults (discoverPods true, socketPort 5557), both-modes path extractor.go:37-44, bind/connect zmq_subscriber.go:175-190 |
| PR #4106 (guard) | https://github.com/llm-d/llm-d-router/pull/4106 (merge `1c10042f2915a6e099afb0ccb7bfc0c0c06f1f04`) | 2026-12-08 | refuse non-loopback global bind; ipc/inproc/loopback allowed |
| Issue #4105 | https://github.com/llm-d/llm-d-router/issues/4105 | 2026-12-08 | open; spoofing rationale, N+2 removal plan, measured push-mode failures (sim, kind) in comments |
| PR #4250 (`kv@<model>` topic) | https://github.com/llm-d/llm-d-router/pull/4250 (merge `eb805784`) | 2026-12-08 | in v1.1.0; per-pod subscriptions only |
| PR #4258 (default endpoint-notification registration) | https://github.com/llm-d/llm-d-router/pull/4258 (`7ad29f1f`) | 2026-12-08 | in v1.1.0; v1.0 needs explicit dataLayer wiring |
| Router governance policy (N+2) | https://github.com/llm-d/llm-d-router/blob/v1.1.0/docs/review/rules/governance_and_compatibility_policy.md | 2026-12-08 | basis for "v1.3.0 at the earliest" (inferred) |
| Precise-prefix guide + `patch-vllm.yaml` | https://github.com/llm-d/llm-d/tree/v1.1.0/guides/precise-prefix-cache-routing (tag v1.1.0 = `733f17d8e3c8ebaa25ef7cc4fbda199afe420000`) | 2026-12-08 | engine binds tcp://*:5556 / 5559, socketPort 5556, dataLayer wiring, metrics; no NetworkPolicy example |
| llm-d release lists (umbrella, router, kv-cache, inference-sim) | https://github.com/llm-d/llm-d/releases | 2026-12-08 | no release after v1.1.0 in any of the four; v1.1.0 overlays pin vLLM v0.34.0 (`guides/recipes/modelserver/components/images/*-vllm/release`) |
| vLLM v0.35.0 release notes | https://github.com/vllm-project/vllm/releases/tag/v0.35.0 (tag = `4cc0dd4c`; v0.34.0 = `62d4bc3c`) | 2026-12-08 | only release after v0.34.0; removed flags, Python 3.14 images, scale-out default, lookahead-only |
| vLLM KV events diff v0.34.0..v0.35.0 | https://github.com/vllm-project/vllm/compare/v0.34.0...v0.35.0 (`vllm/distributed/kv_events.py`, `vllm/config/kv_events.py`, `vllm/config/ec_events.py`) | 2026-12-08 | publisher/config refactor only; event classes and bind rule unchanged; EC events default tcp://*:6558 |
| vLLM PR #66234 (lookahead-only) | https://github.com/vllm-project/vllm/pull/66234 | 2026-12-08 | merged 2026-11-20, in v0.35.0; removed options fail validation; v0.34.0 docstring of `disable_lookahead_block_hashes` says KV-event consumers must use the same setting |
| vLLM PR #66478 / #67008 / #63830 | https://github.com/vllm-project/vllm/pull/66478, /pull/67008, /pull/63830 | 2026-12-08 | scale-out default = dev mode; X-Vllm-Priority on scale-out generate; `--mamba-cache-mode` removed |
| vLLM issue #72865 | https://github.com/vllm-project/vllm/issues/72865 | 2026-12-08 | open; NIXL pull lease regression since #69701 (in v0.35.0) |
| Router issues #5003, #5093 | https://github.com/llm-d/llm-d-router/issues/5003, /issues/5093 | 2026-12-08 | open; lookahead not decoded; engine block not a multiple of blockSizeTokens |
| Issue sweep | llm-d-router, llm-d, llm-d-kv-cache issues created ≥ 2026-12-06; vLLM issues created ≥ 2026-12-08T11:07Z | 2026-12-08 | all issues cited in this skill still open (#5047 … #4105, llm-d #3249 #3196, kv-cache #768, vLLM #69358) |
| vLLM `vllm/distributed/kv_events.py`, `vllm/config/kv_events.py` | https://github.com/vllm-project/vllm/blob/v0.34.0/vllm/distributed/kv_events.py (tag v0.34.0 = `62d4bc3c7e33b1b6c906e233e6af2d3506c482ca`) | 2026-12-08 | PUB binds only on `*`, `::`, ipc, inproc (else connects); replay always binds; default endpoint tcp://*:5557 |

Sizing figures (EPP CPU/memory per req/s, Envoy cores, active-active scaling factors) come
from the router's performance docs and the Active-Active RFC at v1.1.0. The
`peakPrefillThroughput` values are the guides' own and apply only to their model/GPU.
