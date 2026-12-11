# Extended pitfalls — SMG

Beyond the top-10 in SKILL.md. Each entry: symptom → diagnosis → fix.

## 1. HTTP service discovery gives vLLM workers no gateway tokenizer

**Symptom:** `--service-discovery --selector app=vllm` enabled. Workers register and route, but `prefix_hash`, `/v1/tokenize` or gRPC fail for lack of a tokenizer, and `/workers` shows no TP size.

**Diagnosis:** vLLM serves no `/server_info` or `/model_info`. For a vLLM worker the gateway reads `/v1/models` (first card: `id` as `model_id`, `root` as `model_path`, `max_model_len`) and `/version`; TP/DP size stays unknown. The gateway loads a tokenizer from a worker only for gRPC/ZMQ workers, never for HTTP ones.

**Fix:** Pass `--tokenizer-path` explicitly when a tokenizer is needed. If `model_id` must differ from vLLM's `--served-model-name`, set `--model-id-from namespace|label:<key>|annotation:<key>` under discovery, or register with `POST /workers` and a `models` card.

## 2. Service discovery picks up workers from other models

**Symptom:** Gateway routes requests for model A to a worker actually serving model B; clients get the wrong responses or 4xx errors about unknown models.

**Diagnosis:** Selector too loose, e.g. `--selector app.kubernetes.io/name=sglang-worker` matches all SGLang workers in the namespace, regardless of model.

**Fix:** Always include the `model_id` discriminator: `--selector model_id=<the-one-model>`. `model_id` is the only label that uniquely identifies a worker pool.

## 3. Cache-aware policy gives worse hit rate than round-robin

**Symptom:** TTFT P99 is higher with `--policy cache_aware` than `--policy round_robin`.

**Diagnosis:** Three sub-causes:
- (a) Workload has no prefix sharing (uniform random prompts). Cache-aware degrades to load-based selection below `--cache-threshold`, but the radix-tree maintenance cost adds overhead with no benefit.
- (b) `--cache-threshold` set too high → falls through to load-based for most requests, so the radix tree is just dead weight.
- (c) Workers have abundant KV memory; vLLM's own prefix cache absorbs the win, and any routing imbalance hurts more than the cache win.

**Fix:**
- For uniform-random workloads, use `--policy round_robin` or `--policy power_of_two`.
- For prefix-sharing workloads with comfortable memory, lower `--cache-threshold` to 0.1 to make cache-aware kick in earlier.
- For prefix-sharing workloads with tight memory, `cache_aware` should win — verify `vllm:gpu_cache_usage_perc > 0.8` on workers.

See `sgl-project/sglang#17623` for an operator's reproduction.

## 4. Repo-ID tokenizer fetch fails in an air-gapped cluster

**Symptom:** Gateway logs DNS or connection errors for `huggingface.co` at startup or worker registration.

**Diagnosis:** `--model-path` / `--tokenizer-path` is an HF repo ID, and the `hf-hub` client has no reachable endpoint. It reads `HF_ENDPOINT`, `HF_TOKEN` and `HF_HOME`; it does not read `HF_HUB_OFFLINE` and always requests revision `main`.

**Fix:** Pass a local snapshot directory to `--model-path` / `--tokenizer-path` (mount via PVC). A repo ID with `HF_ENDPOINT` on the gateway pod is the fallback.

## 5. gRPC liveness probe fails with "named ports not supported"

**Symptom:** Pod stuck in CrashLoopBackOff, kubelet event: `gRPC probe with named port "grpc" not supported`.

**Diagnosis:** Kubernetes `kubelet` requires numeric port numbers for gRPC probes — a constraint of the gRPC probe API.

**Fix:** Use the numeric port:

```yaml
readinessProbe:
  grpc:
    port: 8080      # numeric
```

Not:

```yaml
readinessProbe:
  grpc:
    port: grpc      # named — kubelet rejects
```

Named ports work fine for `httpGet` probes.

## 6. Multi-replica gateway HA → cache hit rate drops 10-20%

**Symptom:** After scaling gateway from 1 → 2 replicas, TTFT regresses ~10-20%.

**Diagnosis:** Each gateway replica owns an independent radix tree. Two same-prefix requests landing on different gateway replicas are routed independently, so worker selection diverges → split prefix cache → lower hit rate.

**Fix:** Two options:
- Run **single-replica with PDB** — accept brief unavailability during restarts. Best cache hit rate.
- Run **N replicas with `sessionAffinity: ClientIP`** on the gateway Service — clients pin to one gateway, so same-prefix requests stay on the same gateway. Trades hot-spot risk for cache hit rate.
- Run **N replicas with `--enable-mesh`** — cache-tree updates replicate between replicas (best effort); see `references/kubernetes.md`.

The "10-20%" doc claim refers to multi-replica *gateway* — not multi-replica *worker*. Don't conflate.

## 7. `POST /workers` rejected with 401

**Symptom:** Dynamic worker registration via `/workers` REST returns 401 Unauthorized.

**Diagnosis:** `/workers` is a control-plane route. With `--control-plane-api-keys` or JWT configured it needs a control-plane credential (admin role to write); otherwise only the shared `--api-key` is accepted, and a gateway with tenant keys but no `--api-key` answers 401 to everything. `--worker-urls` at startup bypasses auth. The `api_key` field in the body is the key the gateway uses toward that worker, not a gateway credential.

**Fix:** Send `Authorization: Bearer <control-plane-key>`:

```bash
curl -X POST http://gateway:8080/workers \
  -H "Authorization: Bearer <control-plane-key>" \
  -H "Content-Type: application/json" \
  -d '{"url":"http://vllm-3:8000","models":[{"id":"llama-3-8b"}]}'
```

## 8. Grafana dashboard goes silent after a gateway swap or upgrade

**Symptom:** After moving from the old `sgl_router_*` metrics to SMG, or from a 0.3.x gateway to SMG 1.x, dashboards and alerts show "no data" or never fire.

**Diagnosis:** The prefix changed `sgl_router_*` → `smg_*` (Dec 2025), and many `smg_*` families were renamed again in 1.x (for example `smg_http_*` request metrics, `smg_worker_*` gauges, the circuit-breaker state gauge `smg_worker_cb_state`). SGLang's separate slim `sgl-router` emits `sgl_router_*`, so a dashboard on that prefix works only with that router.

**Fix:** Rebuild panels from the live list; do not search-and-replace. Dump current metric list:

```bash
kubectl exec -n sglang gateway-pod -- curl -s http://localhost:29000/metrics | grep '^# TYPE smg_'
```

## 9. PD-disagg pools: connector and bootstrap mismatches

**Symptom:** Gateway in PD mode (`--pd-disaggregation`) with `--prefill-selector` / `--decode-selector`. Requests fail with KV-transfer or bootstrap errors.

**Diagnosis:** Prefill and decode pools must use one KV connector. SGLang pools use the bootstrap port (`sglang.ai/bootstrap-port` pod annotation, `--bootstrap-port-annotation`). vLLM pools work with NIXL or Mooncake connectors; HTTP vLLM pods cannot report their connector, so annotate them with `smg.ai/kv-connector`, while gRPC vLLM workers report it themselves. Mixing connectors across the two pools fails.

**Fix:** Run one engine and one connector per PD pair; set the connector annotation on HTTP vLLM pods. Or run a non-PD gateway and let workers handle the full pipeline. The bootstrap service of SGLang PD workers is unauthenticated: restrict it with a NetworkPolicy.

## 10. Gateway eats memory because tokenizer cache is unbounded

**Symptom:** Gateway pod OOMs after a few hours. Memory grows steadily.

**Diagnosis:** `--tokenizer-cache-enable-l1` was enabled with default `--tokenizer-cache-l1-max-memory 52428800` (50 MiB), but actual memory usage exceeds this — likely a leak or accounting bug — or you mistakenly set L1 to a huge value.

**Fix:** Either disable L1 (it's `false` by default; only enable for very high tokenization throughput), or cap aggressively:

```bash
--tokenizer-cache-enable-l0 \
--tokenizer-cache-l0-max-entries 5000 \
--tokenizer-cache-enable-l1 \
--tokenizer-cache-l1-max-memory 104857600   # 100 MiB
```

Watch `container_memory_working_set_bytes` for the gateway pod and confirm it plateaus.

## 11. Service discovery with cluster-wide selector hits API server rate limits

**Symptom:** Gateway logs show repeated "kube watch closed by server" with 429 status. Discovery flaps.

**Diagnosis:** Using `ClusterRole` for cluster-wide pod watching, in a large cluster (10k+ pods), can hit kube-apiserver rate limits on the watch.

**Fix:** Scope to a single namespace via `Role` + `RoleBinding` + `--service-discovery-namespace <ns>`. If you genuinely need cross-namespace, scope the `ClusterRole` to a label selector via `resourceSelector` (Kubernetes 1.31+).

## 12. Request body too large

**Symptom:** Long-context requests (~100k token prompts) get 413 Request Entity Too Large from the gateway.

**Diagnosis:** Default body size limit. Each layer in the path (gateway, optional Ingress, vLLM) has a body cap.

**Fix:** Bump on all hops. The gateway caps bodies at `--max-payload-size` (default 512 MiB). For Nginx Ingress: `nginx.ingress.kubernetes.io/proxy-body-size: "100m"`. For vLLM: `--max-model-len` must accommodate the request, no separate body limit.

## 13. Streaming response stalls when worker is slow

**Symptom:** SSE stream from `/v1/chat/completions?stream=true` hangs, then disconnects after 60-180s.

**Diagnosis:** Idle-timeout on a long-thinking model. The gateway forwards SSE chunks as they arrive; if the worker is slow on first token (cold cache, long prompt processing), the gateway's idle timeout may fire before the first chunk.

**Fix:**
- Bump `--retry-max-backoff-ms` and check streaming-specific timeouts (vary by version).
- Set `--cb-failure-threshold` higher (15-20) so a single slow request doesn't open the breaker.
- If using K8s Ingress in front, bump `proxy-read-timeout` to 600s.
- For very long prompts, prefer chunked input or non-streaming endpoints.

## 14. Worker registration race during gateway startup

**Symptom:** Gateway starts faster than workers; first requests return 503 "no healthy workers" before workers register.

**Diagnosis:** With service discovery, gateway has to wait for kube-apiserver `watch` to deliver Pod events and complete probing.

**Fix:**
- Point the gateway `readinessProbe` at `/readiness`, which answers 200 only while every role has enough healthy workers. `/health` returns 200 regardless of workers.
- Or accept the brief startup window and rely on client retries.

## 15. Mixing different `--served-model-name` values across replicas

**Symptom:** `/v1/models` flickers between two model IDs every few seconds.

**Diagnosis:** vLLM workers behind the gateway have different `--served-model-name` values. The gateway reports whichever it last queried. vLLM falls back to the `--model` value when `--served-model-name` is absent.

**Fix:** Ensure all replicas pass the same `--served-model-name`. Even in dev: pin it explicitly.

## 16. Reasoning parser silently swallows the entire response

**Symptom:** Some chat completion responses come back with empty content; only the chain-of-thought is visible (or vice versa).

**Diagnosis:** `--reasoning-parser deepseek_r1` (etc.; the gateway auto-detects when unset) splits the response into `reasoning` and `content` fields. If the model didn't emit the expected delimiter (e.g., `</think>`), the parser fails open or shut depending on the model and may keep the entire response in one field.

**Fix:** Either match the parser to the exact model variant (DeepSeek-R1 vs distilled vs non-reasoning fine-tunes), or omit `--reasoning-parser` and pass the raw text to the client.

For the parser × model matrix, see the `vllm-reasoning-parsers` skill.

## 17. Tool-call parser corrupts JSON tool calls

**Symptom:** Tool calls return malformed JSON or string-escaped output.

**Diagnosis:** `--tool-call-parser json` (etc.) tries to extract structured tool calls. If the model emits a slightly different format than the parser expects (e.g., trailing commas, different escape conventions), parsing degrades.

**Fix:** Match parser to model exactly (`smg launch --help` lists the names; `qwen_coder`, `pythonic`, `llama`, `deepseek_v4` and others exist), or leave it unset for auto-detection. `--parser legacy` selects the per-model parsers instead of the default Symphony registry. See `vllm-tool-parsers` skill for the matrix.

## 18. mTLS handshake fails with "unknown CA"

**Symptom:** Gateway logs `tls handshake error: unknown CA` when connecting to upstream workers.

**Diagnosis:** `--ca-cert-paths` not set, or set to a CA that doesn't sign the worker certs.

**Fix:** Mount the CA bundle and pass `--ca-cert-paths /etc/tls/ca.crt`. For Istio mesh, use SPIRE/cert-manager-issued certs and align the trust roots between gateway and workers.

## 19. Init container pulls tokenizer files from S3 for cache_aware (which never reads them)

**Symptom:** Gateway pod has an init container fetching `tokenizer.json` / `tiktoken.model` / `tokenizer_config.json` from S3 onto an emptyDir, then `--tokenizer-path /shared/tokenizer/` on the main container. Pod boots in 30–60 seconds because the init container runs first; intermittent pod failures whenever S3 latency spikes or IRSA tokens expire.

**Diagnosis:** The deployment uses `--policy cache_aware` (default) over HTTP workers, no `prefix_hash`, no `/v1/tokenize` clients, no gRPC workers. The HTTP cache_aware string tree matches **raw text** in the request body. The loaded tokenizer is parked in the registry and never queried by the routing path. The entire init-container → emptyDir → `--tokenizer-path` chain is functionally a no-op.

This pattern usually arrives by analogy from the worker pod, where the snapshot really is required (the worker reads weights, tokenizer, chat template). Operators copy the worker's mount setup into the gateway pod manifest and don't realise it's unnecessary.

**Fix:** Three changes to the gateway Deployment:

1. Remove the init container that pulls from S3.
2. Remove the volume + volumeMount that backed `/shared/tokenizer/`.
3. Remove `--tokenizer-path` from the gateway args.

Verify the gateway still routes correctly: `smg_worker_selection_total` increments and `/v1/models` / `/v1/chat/completions` work. Boot log will no longer show *"Successfully loaded tokenizer 'X' (id: Y) with vocab_size: Some(Z)"* — that's expected.

**Keep the pipeline only if any of the following is true:**
- You run `--policy prefix_hash`.
- Clients call `/v1/tokenize` or `/v1/detokenize`.
- You run gRPC or ZMQ workers (the tokenizer is loaded from the path, or from the first worker when the host holds the model; see pitfall #20).

For the full tokenizer-vs-policy matrix, see `references/tokenizers.md`.

## 20. Tiktoken-only models (Kimi K2/K2.6, DeepSeek-V3-style) over gRPC

**Symptom:** gRPC worker for a tiktoken-only model registers but chat requests fail, or the tokenizer is missing at registration.

**Diagnosis:** The gateway applies the chat template and tokenizes on the gRPC path. Tiktoken-format directories load through the tiktoken path and no longer need an HF tokenizer. The tokenizer must still be resolvable: `--model-path` / `--tokenizer-path` pointing at a directory with `tiktoken.model`, `tokenizer_config.json` and `chat_template.jinja`, or the worker host holding the model so the gateway loads from the first registered gRPC worker. A local path that does not exist and cannot fall back to a gRPC worker fails config validation.

**Fix:** Point `--tokenizer-path` at the complete snapshot directory. HTTP + `cache_aware` needs no tokenizer at all and stays the simplest shape for these models. If a directory ships both `tokenizer.json` and `tiktoken.model`, the loader picks `tokenizer.json` first.

**Verify which path you're on:** `--worker-urls http://...` is HTTP mode; `grpc://` is gRPC. Connection mode under discovery is probed automatically and HTTP wins when both answer; pin the URL scheme to be explicit.

For full format dispatch and the cl100k_base regex caveat for Chinese-script models, see `references/tokenizers.md`.
