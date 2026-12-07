# Sources — llm-d-best-practices

Freshened: 2026-12-07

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

Sizing figures (EPP CPU/memory per req/s, Envoy cores, active-active scaling factors) come
from the router's performance docs and the Active-Active RFC at v1.1.0. The
`peakPrefillThroughput` values are the guides' own and apply only to their model/GPU.
