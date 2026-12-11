# SMG CLI flag reference

Grouped by category. Defaults are those of SMG 1.15 (`smg launch`). For canonical answers, run:

```bash
smg launch --help
# or
docker run --rm lightseekorg/smg:<x.y.z> --help
```

If `--help` and this document disagree, trust `--help`. The Python launcher (`smg launch`, image entrypoint) and the Rust binary differ in a few flags; the `smg` command from `pip install smg` needs the `launch` or `serve` subcommand. Flags with a trailing bootstrap port (`--prefill URL [PORT]`, `--encode URL [PORT]`) take the space form, never `--prefill=URL`. List flags (`--worker-urls`, `--selector`, `--router-selector`, `--mesh-peer-urls`, `--ca-cert-paths`) take space-separated values after one flag; `--prefill`, `--decode`, `--model-alias`, `--control-plane-api-keys` repeat the flag per value.

## HA / mesh sync (gateway-replica state sharing)

Present in the Python launcher and the image.

| Flag | Default | Notes |
|---|---|---|
| `--enable-mesh` | `false` | SWIM gossip plus CRDT sync of the worker registry and cache-tree updates across gateway replicas. Rate limits, sticky state and circuit-breaker state stay per replica. |
| `--mesh-peer-urls IP:PORT [...]` | empty | Literal `IP:port` only; later routers join through the first. |
| `--router-selector key=value [...]` | empty | Kubernetes discovery of sibling router pods (needs `--service-discovery`). Each peer's mesh port is read from its `sglang.ai/mesh-port` annotation, else this router's `--mesh-port`. |
| `--mesh-port` | `39527` | Mesh listener port. |
| `--mesh-host` | `0.0.0.0` | Bind IP (an IP literal, never a hostname). |
| `--mesh-advertise-host` | unset | Routable IP peers dial; required when `--mesh-host` is `0.0.0.0`. |
| `--mesh-server-name` | random `Mesh_xxxx` | Unique per pod, non-empty, no `:`. |
| `--mesh-tls-ca-cert`, `--mesh-tls-cert`, `--mesh-tls-key` | unset | Mesh mTLS; all three or startup fails. |

## Network / binding

| Flag | Default | Notes |
|---|---|---|
| `--host` | `0.0.0.0` | Bind address. |
| `--port` | `30000` | HTTP/gRPC port. |
| `--health-check-port` | unset | Dedicated probe listener (`/liveness`, `/readiness`, `/health`) that a saturated gateway cannot starve. |
| `--prometheus-host` | `0.0.0.0` | Metrics bind. |
| `--prometheus-port` | `29000` | Metrics port. |

## Worker registration

| Flag | Default | Notes |
|---|---|---|
| `--worker-urls URL [URL ...]` | empty | Static worker list. |
| `--service-discovery` | `false` | Legacy spelling of `--discovery-provider kubernetes`; give one. Turns IGW mode on automatically. |
| `--discovery-provider` | none | `kubernetes`, `file`, `slurm`, `consul`. |
| `--model-id-from` | unset | Set each discovered worker's model id from `namespace`, `label:<key>` or `annotation:<key>`. |
| `--backend` | auto-detect | `sglang`, `vllm`, `trtllm`, `tokenspeed`, `openai`, `anthropic`, `gemini`. `--runtime` is an alias. |
| `--selector key=value` | empty | Repeatable. AND semantics. |
| `--service-discovery-port` | `80` | Port for pods without a `smg.ai/worker-ports` annotation. Set this to your worker's container port. |
| `--service-discovery-namespace` | unset = all namespaces | Unset watches cluster-wide and needs a ClusterRole; set it for a namespaced Role. |

## Routing policy

| Flag | Default | Notes |
|---|---|---|
| `--policy` | `cache_aware` | One of: `random`, `round_robin`, `passthrough`, `cache_aware`, `power_of_two`, `least_load`, `prefix_hash`, `consistent_hashing`, `manual`, `bucket`. The Python launcher accepts `bucket` only for `--prefill-policy`. |
| `--cache-threshold` | `0.3` | Min match rate to count as cache hit (0.0-1.0). |
| `--balance-abs-threshold` | `64` | Load-balance absolute threshold for cache_aware fall-through. |

## PD disaggregation

| Flag | Default | Notes |
|---|---|---|
| `--pd-disaggregation` | `false` | Enable PD mode. |
| `--prefill URL [bootstrap_port]` | empty | Repeatable; prefill workers. |
| `--decode URL` | empty | Repeatable; decode workers. |
| `--prefill-policy` | inherits `--policy` | Specific policy for prefill pool. |
| `--decode-policy` | inherits `--policy` | Specific policy for decode pool. |
| `--prefill-selector key=value` | empty | K8s SD for prefill. |
| `--decode-selector key=value` | empty | K8s SD for decode. |
| `--bootstrap-port-annotation` | `sglang.ai/bootstrap-port` | Pod annotation key. |

## Reliability

| Flag | Default | Notes |
|---|---|---|
| `--retry-max-retries` | `5` | Max retries per request. |
| `--retry-initial-backoff-ms` | `50` | Initial backoff. |
| `--retry-max-backoff-ms` | `30000` | Max backoff. |
| `--retry-backoff-multiplier` | `1.5` | Exponential factor. |
| `--retry-jitter-factor` | `0.2` | Jitter. |
| `--disable-retries` | `false` | Disable entirely. |
| `--cb-failure-threshold` | `10` | Open after N consecutive failures. |
| `--cb-success-threshold` | `3` | Close after N consecutive successes. |
| `--cb-timeout-duration-secs` | `60` | Half-open delay. |
| `--cb-window-duration-secs` | `120` | Accepted, currently unused. |
| `--disable-circuit-breaker` | `false` | Disable entirely. |
| `--health-failure-threshold` | `3` | Mark unhealthy after N. |
| `--health-success-threshold` | `2` | Mark healthy after N. |
| `--health-check-timeout-secs` | `5` | Per-probe timeout. |
| `--health-check-interval-secs` | `60` | Active probe interval. |
| `--health-check-endpoint` | `/health` | Probe path. |
| `--disable-health-check` | `false` | Disable active probing. |

## Concurrency / rate-limiting

| Flag | Default | Notes |
|---|---|---|
| `--max-concurrent-requests` | `-1` | `-1` derives 1024 per core (at least 4096); `0` is unbounded. |
| `--queue-size` | `100` | Requests that may wait for a permit; overflow gets 429 `admission_queue_full`. |
| `--rate-limit-tokens-per-second` | `--max-concurrent-requests` | Token-bucket refill rate. |

## Security

| Flag | Default | Notes |
|---|---|---|
| `--api-key STR` (env `SMG_API_KEY`) | empty | Data-plane key for clients; also the control-plane credential when no control-plane auth is configured. Not forwarded to workers. |
| `--control-plane-api-keys id:name:role:key` | none | Repeatable; guards `/workers` and other admin routes. JWT is the alternative. |
| `--max-payload-size` | `536870912` | Request body cap in bytes. |
| `--tls-cert-path PATH` | empty | Server certificate. |
| `--tls-key-path PATH` | empty | Server key. |
| `--client-cert-path PATH` | empty | mTLS — client cert for upstream calls. |
| `--client-key-path PATH` | empty | mTLS — client key. |
| `--ca-cert-paths PATH [...]` | empty | mTLS — trust roots for upstream. |

## Tokenization

| Flag | Default | Notes |
|---|---|---|
| `--model-path STR` | none | HF repo ID (fetched lazily) **or** local directory (alias `--model`). A local path must hold a tokenizer layout. Local directory recommended for air-gapped. |
| `--tokenizer-path STR` | derived from `--model-path` | Override. |
| `--chat-template PATH` | none | Non-empty template file. |
| `--disable-tokenizer-autoload` | `false` | No tokenizer load at startup or worker registration. |
| `--tokenizer-cache-enable-l0` | `false` | In-memory tokenizer cache. |
| `--tokenizer-cache-l0-max-entries` | `10000` | L0 cap. |
| `--tokenizer-cache-enable-l1` | `false` | Larger memory cache. |
| `--tokenizer-cache-l1-max-memory` | `52428800` (50 MiB) | L1 cap in bytes. |

## Observability

| Flag | Default | Notes |
|---|---|---|
| `--log-level` | `info` | `debug`, `info`, `warn`, `error`. `--log-json` for JSON lines. |
| `--enable-trace` | `false` | OTel tracing. |
| `--otlp-traces-endpoint` | empty | OTLP endpoint, e.g. `localhost:4317`. |

## Parsers

| Flag | Default | Notes |
|---|---|---|
| `--parser` | `symphony` | `symphony` (registry-driven) or `legacy` (per-model parsers). |
| `--reasoning-parser` | auto-detect | Underscore names: `deepseek_r1`, `qwen3`, `glm45`, `kimi_k25`, ... |
| `--tool-call-parser` | auto-detect | Names such as `json`, `pythonic`, `qwen_coder`, `llama`, `deepseek_v4`, `glm47_moe`; `smg launch --help` lists them. |

## History / storage

| Flag | Default | Notes |
|---|---|---|
| `--history-backend` | `memory` | One of: `memory`, `none`, `oracle`, `postgres`, `redis`. |
| (env) `SMG_POSTGRES_DB_URL` | — | For `postgres`. |
| (env) `ATP_DSN` | — | For `oracle` (with `ATP_USER`, `ATP_PASSWORD`, or wallet path plus TNS alias). |
| (env) `SMG_REDIS_URL` | — | For `redis`. |

## MCP

| Flag | Default | Notes |
|---|---|---|
| `--mcp-config-path PATH` | empty | YAML config of MCP servers. |

## Multi-model gateway (IGW)

| Flag | Default | Notes |
|---|---|---|
| `--enable-igw` | `false` | Inference Gateway mode (multi-model); service discovery turns it on. |

## Common multi-flag recipes

### Cache-aware HTTP gateway in front of static vLLM workers

```bash
smg launch \
  --worker-urls http://vllm-0:8000 http://vllm-1:8000 http://vllm-2:8000 \
  --policy cache_aware \
  --cache-threshold 0.3 \
  --tokenizer-path /models/huggingface/hub/models--meta-llama--Llama-3.1-8B-Instruct/snapshots/<sha>/ \
  --host 0.0.0.0 --port 8080 \
  --prometheus-host 0.0.0.0 --prometheus-port 29000 \
  --max-concurrent-requests 256 \
  --retry-max-retries 3 \
  --cb-failure-threshold 10 \
  --log-level info
```

### K8s service discovery for SGLang workers

```bash
smg launch \
  --service-discovery \
  --selector model_id=gemma-3-4b \
  --service-discovery-namespace sglang \
  --service-discovery-port 30000 \
  --model-path /models/huggingface/hub/models--RedHatAI--gemma-3-4b-it-FP8-dynamic/snapshots/<sha>/ \
  --policy cache_aware \
  --host 0.0.0.0 --port 8080 \
  --prometheus-host 0.0.0.0 --prometheus-port 29000 \
  --max-concurrent-requests 128 \
  --queue-size 64 \
  --retry-max-retries 3
```

### PD disaggregation with selectors

```bash
smg launch \
  --pd-disaggregation \
  --service-discovery \
  --prefill-selector model_id=llama-3-405b,role=prefill \
  --decode-selector model_id=llama-3-405b,role=decode \
  --service-discovery-namespace sglang \
  --service-discovery-port 30000 \
  --prefill-policy cache_aware \
  --decode-policy power_of_two \
  --tokenizer-path /models/.../snapshots/<sha>/ \
  --host 0.0.0.0 --port 8080
```

### gRPC mode with mTLS

```bash
smg launch \
  --worker-urls grpc://worker-0:50051 grpc://worker-1:50051 \
  --policy cache_aware \
  --tokenizer-path /models/.../snapshots/<sha>/ \
  --host 0.0.0.0 --port 50050 \
  --tls-cert-path /etc/tls/server.crt \
  --tls-key-path /etc/tls/server.key \
  --client-cert-path /etc/tls/client.crt \
  --client-key-path /etc/tls/client.key \
  --ca-cert-paths /etc/tls/ca.crt
```

## Entrypoints

```bash
smg launch --worker-urls http://worker:8000 --policy cache_aware
python3 -m smg.launch_router --worker-urls http://worker:8000 --policy cache_aware   # image entrypoint
```

`smg launch` and `smg.launch_router` are the Python launcher over the Rust core. `smg serve` starts backend workers plus the router. The Rust binary (`cargo install smg`; `smg` and `amg` are the same source) takes the flags without a subcommand and differs in a few places; trust `--help` of the entrypoint you deploy.

## Env vars

The gateway reads:

- `RUST_LOG` — replaces the `--log-level` filter when valid.
- `SMG_API_KEY`, `SMG_TENANT_API_KEYS`, `CONTROL_PLANE_API_KEYS` (each with a `*_FILE` companion) — keys.
- `SMG_POSTGRES_DB_URL`, `SMG_REDIS_URL` (with `*_FILE`), `ATP_*` — the matching `--history-backend`. The Python launcher also reads `POSTGRES_DB_URL` and `REDIS_URL`.
- `JWT_ISSUER`, `JWT_AUDIENCE`, `JWT_JWKS_URI` — JWT control-plane auth.
- `CONSUL_HTTP_ADDR` — for `--consul-address`.
- `HF_ENDPOINT`, `HF_TOKEN`, `HF_HOME` — read by the `hf-hub` client when `--model-path` / `--tokenizer-path` is a repo ID. `HF_HUB_OFFLINE` and `TRANSFORMERS_OFFLINE` are not read; set them on workers.
