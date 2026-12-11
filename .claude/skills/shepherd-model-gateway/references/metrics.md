# `smg_*` Prometheus surface

SMG exposes 140+ metric families under the `smg_*` prefix on `--prometheus-host:--prometheus-port` (default `0.0.0.0:29000`), separate from the serving port. The prefix replaced `sgl_router_*` in Dec 2025; many families were renamed again in 1.x. SGLang's separate slim `sgl-router` emits `sgl_router_*` on its serving port and is a different metric set.

Dump the live list rather than trusting any catalog:

```bash
curl -s http://localhost:29000/metrics | grep -E '^# (TYPE|HELP) smg_'
```

## Families by layer

| Layer | Families (labels) |
|---|---|
| HTTP edge | `smg_http_requests_total{method,path}`, `smg_http_responses_total{path,status_code,error_code}`, `smg_http_request_duration_seconds{method,path}` (head only; streamed body excluded), `smg_http_connections_active` (in-flight requests, not TCP connections), `smg_http_inflight_request_age_count{gt,le}`, `smg_http_rate_limit_total{result}` |
| Admission | `smg_admission_inflight`, `smg_admission_queue_depth`, `smg_admission_queue_rejected_total{reason}` (`full` 429, `timeout` 503, `selection_timeout` 503) |
| Router (gRPC pipeline) | `smg_router_requests_total`, `smg_router_request_duration_seconds`, `smg_router_request_errors_total`, `smg_router_ttft_seconds`, `smg_router_time_to_first_token_seconds`, `smg_router_tpot_seconds`, `smg_router_tokens_total{token_type=input\|output\|cached}` |
| Workers | `smg_worker_pool_size{worker_type,connection_mode,model}`, `smg_worker_requests_active{worker}`, `smg_worker_requests_total{worker,model}`, `smg_worker_health{worker}` (1 = Ready), `smg_worker_state{worker,state,reason}`, `smg_worker_selection_total`, `smg_worker_errors_total` |
| Circuit breaker | `smg_worker_cb_state{worker}` (0 = closed, 1 = open, 2 = half-open), `smg_worker_cb_transitions_total{worker,from,to}`, `smg_worker_cb_outcomes_total`, `smg_worker_cb_consecutive_failures` |
| Retries | `smg_worker_retries_total{worker_type,endpoint}`, `smg_worker_retries_exhausted_total`, `smg_worker_retry_backoff_seconds{attempt}` |
| Overload | `smg_workers_overloaded`, `smg_worker_overload_shed_total{stage}`, `smg_worker_stalled` |
| Discovery | `smg_discovery_workers_discovered`, `smg_discovery_registrations_total`, `smg_discovery_deregistrations_total`, `smg_discovery_sync_duration_seconds`, `smg_discovery_snapshot_errors_total`, `smg_discovery_skipped_total` |
| Cache-aware | `smg_cache_aware_policy_branch_total`, `smg_cache_aware_match_ratio`, `smg_cache_tree_chars`, `smg_cache_tree_tokens`, `smg_cache_placement_entries` |
| KV events | `smg_kv_event_*` (subscriptions, batches, gaps, resyncs, lag), `smg_kv_block_size_tokens`, `smg_kv_index_lookup_seconds` |
| PD | `smg_pd_ttft_seconds`, `smg_pd_prefill_duration_seconds`, `smg_pd_kv_transfer_duration_seconds`, `smg_pd_*_failures_total`, `smg_pd_admission_*` |
| Tokenizer, MM, MCP, history | `smg_tokenizer_cache_*`, `smg_mm_*`, `smg_mcp_tool_*`, `smg_history_memory_records`, `smg_responses_*` |

TTFT, TPOT and token counters come from the gRPC pipeline. An HTTP-only gateway has no gateway-side TTFT; measure TTFT on the workers (`vllm:time_to_first_token_seconds`) or at the client.

## Useful PromQL recipes

### Request rate and error ratio

```promql
sum by (path) (rate(smg_http_requests_total[5m]))
sum(rate(smg_http_responses_total{status_code=~"5.."}[5m])) / sum(rate(smg_http_responses_total[5m]))
sum by (error_code) (rate(smg_http_responses_total{error_code!=""}[5m]))
```

### Per-worker in-flight load

```promql
smg_worker_requests_active
```

### Cache hit share (gRPC pipeline)

```promql
sum by (model) (rate(smg_router_tokens_total{token_type="cached"}[5m])) /
sum by (model) (rate(smg_router_tokens_total{token_type="input"}[5m]))
```

### TTFT P99 by model (gRPC pipeline)

```promql
histogram_quantile(0.99, sum by (le, model) (rate(smg_router_ttft_seconds_bucket[5m])))
```

### Circuit breaker open

```promql
max by (worker) (smg_worker_cb_state) == 1
```

### Admission queue pressure

```promql
smg_admission_queue_depth / <queue-size> > 0.8
rate(smg_admission_queue_rejected_total[5m]) > 0
```

### Discovery flapping

```promql
rate(smg_discovery_registrations_total[15m]) + rate(smg_discovery_deregistrations_total[15m]) > 0.05
```

## Joining gateway and worker metrics

Workers emit `vllm:*` (or `sglang:*`). Join on `model_id`, added through ServiceMonitor relabeling (see `references/kubernetes.md`). Gateway-reported in-flight requests staying high while worker-reported running count drops means requests queue in the gateway; a growing worker queue with steady gateway rate means the worker is the bottleneck.

```promql
sum by (model_id) (smg_worker_requests_active)
sum by (model_id) (vllm:num_requests_running)
```

## Alerts worth shipping

The Helm chart can render a PrometheusRule and a Grafana dashboard ConfigMap; start from those. Hand-written starting points:

```yaml
groups:
  - name: smg
    rules:
      - alert: GatewayCircuitBreakerOpen
        expr: max by (worker) (smg_worker_cb_state) == 1
        for: 2m
      - alert: GatewayQueueRejecting
        expr: rate(smg_admission_queue_rejected_total[5m]) > 0
        for: 5m
        labels: {severity: warning}
      - alert: GatewayDiscoveryFlapping
        expr: rate(smg_discovery_registrations_total[15m]) + rate(smg_discovery_deregistrations_total[15m]) > 0.1
        for: 10m
      - alert: GatewayRetriesExhausted
        expr: rate(smg_worker_retries_exhausted_total[5m]) > 0.5
        for: 5m
        labels: {severity: critical}
      - alert: GatewayNoHealthyWorker
        expr: count(smg_worker_health == 1) == 0
        for: 2m
        labels: {severity: critical}
```

Tune thresholds per your SLOs.

## Grafana dashboards

The chart ships an optional dashboard ConfigMap (`smg_*` names). Dashboard variables `model_id`, `pod`, `node` come from ServiceMonitor relabeling (see `references/kubernetes.md`).

## OTel traces

`--enable-trace` with `--otlp-traces-endpoint <host>:<port>` (default `localhost:4317`) emits spans for HTTP entry/exit, worker selection, the upstream call, tokenization and retry/circuit-breaker decisions. Pair with worker-side OTel for end-to-end traces.
