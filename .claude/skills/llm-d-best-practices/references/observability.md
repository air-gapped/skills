# Observability

## Contents
- [Names changed](#names-changed)
- [Metrics to watch](#metrics-to-watch)
- [Scrape](#scrape)
- [Dashboards and alerts](#dashboards-and-alerts)
- [Tracing](#tracing)
- [OpenTelemetry GenAI names](#opentelemetry-genai-names)
- [doctor analyze](#doctor-analyze)

## Names changed

EPP series are `llm_d_epp_*`, sidecar `llm_d_disagg_sidecar_*`, coordinator
`llm_d_coordinator_*`. No longer emitted: `inference_extension_*`,
`llm_d_inference_scheduler_*` (e.g. `llm_d_inference_scheduler_disagg_decision_total` → `llm_d_epp_disagg_decision_total`),
`kvcache_index_*`, `kvcache_kvevents_dedup_*`. v1.1 also swapped `model_name` /
`target_model_name` on predicted-latency metrics (now `model_name` = incoming model) and
added label `endpoint_role` to the prefix token histograms. Rewrite dashboards, recording
rules and KEDA queries when upgrading from 0.x.

## Metrics to watch

| Question | Metric |
|---|---|
| Pool alive | `llm_d_epp_ready_endpoints` |
| Errors, latency | `llm_d_epp_request_total`, `_request_error_total`, `_request_duration_seconds`, `_request_ttft_seconds{streaming}`, `_request_streaming_itl_seconds` |
| Load | `llm_d_epp_inflight_requests`, `_inflight_tokens`, `_request_running`, `_average_queue_size`, `_average_kv_cache_utilization`, `_per_endpoint_queue_size` |
| Scheduler cost | `llm_d_epp_scheduler_e2e_duration_seconds`, `_plugin_duration_seconds` |
| P/D | `llm_d_epp_disagg_decision_total`, `llm_d_epp_per_endpoint_nixl_failed_transfers_total` |
| Flow control | `references/flow-control.md` |
| Prefix cache | `references/prefix-cache-routing.md` |
| Hot reload | `llm_d_epp_config_reload_total{result}` |
| Data layer | `llm_d_epp_datalayer_poll_errors_total`, `_extract_errors_total`, `_plugin_data_scope_violations_total` |
| ext_proc streams | `llm_d_epp_extproc_streams_*` (needs `--enable-grpc-stream-metrics`) |

Engine metrics the EPP scrapes: vLLM `vllm:num_requests_running`, `vllm:num_requests_waiting`,
`vllm:kv_cache_usage_perc`, `vllm:cache_config_info`, `vllm:lora_requests_info`; SGLang
`sglang:num_running_reqs`, `sglang:num_queue_reqs`, `sglang:token_usage`. Do not run SGLang
with `--enable-metrics-for-all-schedulers`: queue sizes are summed over TP ranks (router #5029).

## Scrape

- Port 9090, auth on: the Prometheus service account needs a ClusterRole with `get` on
  non-resource URL `/metrics`. `router.monitoring.prometheus.auth.enabled: false` drops it.
- Keep the chart's metrics port at 9090: changing `router.epp.flags.metrics-port` breaks the
  Service/ServiceMonitor (router #4644).
- Exemplars on `llm_d_epp_request_duration_seconds`: Prometheus
  `--enable-feature=exemplar-storage`; tail sampling in the collector breaks exemplar links.
- Sidecar metrics only with `--metrics-port`; coordinator needs a PodMonitor on port
  `metrics` (9090) or `CoordinatorMetricsAbsent` fires forever.

## Dashboards and alerts

`guides/recipes/observability/grafana/dashboards/`, loaded by
`load-llm-d-dashboards.sh` (ConfigMaps labelled `grafana_dashboard=1`): `llm-d-router`,
`llm-d-vllm-overview`, `llm-d-sglang-overview`, `llm-d-failure-saturation-dashboard`,
`llm-d-diagnostic-drilldown-dashboard`, `llm-d-performance-kv-cache`; new in v1.1:
`llm-d-kv-cache-index`, `llm-d-coordinator`, `llm-d-router-fairness-ids`,
`llm-d-single-model-overview`.

Alerts (PrometheusRule): `EPPHighErrorRatio` (> 5% 10m), `EPPCriticalErrorRatio` (> 20% 5m),
`EPPNoReadyEndpoints` (0 for 2m), `EPPMetricsAbsent`, `EPPDataLayerPollErrors`,
`EPPDataLayerExtractErrors`, `EPPExtProcStreamErrors`; v1.1 coordinator rules in
`guides/recipes/observability/alerts/coordinator-alerting-rules.yaml`. `absent()` misses one
dead pool among many: alert on `llm_d_epp_ready_endpoints offset 15m unless llm_d_epp_ready_endpoints`.
Add: `llm_d_epp_kv_cache_events_zmq_errors_total` rising, pool saturation pinned at 1.0
with stale endpoints. `llm_d_epp_kv_cache_events_missed_total` over-counts during replay
cooldown (router #4844): do not page on it alone.

## Tracing

```yaml
router:
  tracing:
    enabled: true
    otelExporterEndpoint: "http://otel-collector:4317"
    sampling: {sampler: parentbased_traceidratio, samplerArg: "0.05"}
```

vLLM: `--otlp-traces-endpoint=http://otel-collector:4317 --collect-detailed-traces=all` with
`OTEL_SERVICE_NAME`, `OTEL_TRACES_SAMPLER=parentbased_traceidratio`. Sidecar `--tracing=true`
+ `OTEL_*` env; coordinator `tracing: true`. EPP spans carry scorer scores, picker choice,
admission decision, fairness ID and P/D decision (`llm_d.epp.*` attributes). KV-event
spans are opt-in (`kvEventsConfig.tracing`). Multiple `baggage` headers: only the last
survives (router #4650).

## OpenTelemetry GenAI names

v1.1 ships an OTel Collector config (`config/observability/otel-collector/genai-metrics.yaml`
in llm-d-router; otelcol-contrib ≥ v0.146.0) that scrapes the EPP and re-exports
`gen_ai.client.inference.duration`, `.time_to_first_chunk`, `.time_per_output_chunk`,
token usage, cache-read tokens. It is a collector pipeline, not an EPP flag.

## doctor analyze

`doctor analyze --fleet-kv-blocks N [--profile NAME] CAPTURE.ndjson ...` (llm-d-router
`tools/doctor`, v1.1) reads router profiler captures of all replicas and prints the hit-rate
ladder: reuse the workload allows → what fleet KV capacity keeps → what perfect routing keeps
→ what the router's picks keep → predicted vs engine-reported. `--profile` is required
when a capture holds several profiles (prefill, decode); `--fleet-kv-blocks` counts blocks in
the capture's block size. Use it to tell a routing problem from a capacity problem.
