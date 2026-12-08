# LMCache MP — deployment recipes

## Contents

- [Docker](#docker) — server only, vLLM client, remote LMCache server
- [Kubernetes — DaemonSet + Deployment pattern](#kubernetes--daemonset--deployment-pattern) — DaemonSet, Deployment, why each piece matters, HTTP health check, monitoring
- [Production tuning checklist](#production-tuning-checklist)
- [Cleanup](#cleanup)

## Docker

### Server only

```bash
docker run --runtime nvidia --gpus all \
    --network host --ipc host \
    lmcache/standalone:v0.5.9 \
    /opt/venv/bin/lmcache server \
    --l1-size-gb 60 --eviction-policy LRU --max-workers 4 --port 6555
```

Expected log line:

```
LMCache INFO: LMCache cache server is running...
```

Default request port: **5555**; the transport is gRPC by default from 0.5.9 (`--transport zmq` keeps the deprecated ZMQ, the default through 0.5.8). Default HTTP frontend port (when using `lmcache server` rather than `python3 -m lmcache.v1.multiprocess.server`): **8080**.

### vLLM client

```bash
docker run --runtime nvidia --gpus all \
    --network host --ipc host \
    lmcache/vllm-openai:v0.5.9 \
    Qwen/Qwen3-14B \
    --no-enable-prefix-caching \
    --kv-transfer-config '{"kv_connector":"LMCacheMPConnector",
                           "kv_role":"kv_both",
                           "kv_connector_extra_config":{"lmcache.mp.port":6555}}'
```

vLLM-side success line:

```
LMCache INFO: Registering kv caches!
```

LMCache-side success line:

```
LMCache INFO: Registered KV cache for GPU ID <pid> with 40 layers
```

### Remote LMCache server

If LMCache is on a different host than vLLM (NUMA-isolated, dedicated cache box, etc.), pass both host and port via `kv_connector_extra_config`:

```json
{"kv_connector":"LMCacheMPConnector",
 "kv_role":"kv_both",
 "kv_connector_extra_config":{"lmcache.mp.host":"10.0.0.1","lmcache.mp.port":6555}}
```

## Kubernetes — DaemonSet + Deployment pattern

This is the canonical production shape. One LMCache server **per node** (DaemonSet), shared by N vLLM pods on that node (Deployment).

### LMCache DaemonSet

Adapted from `LMCache/LMCache/examples/multi_process/lmcache-daemonset.yaml`:

```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: lmcache-server
  namespace: multi-process
spec:
  selector:
    matchLabels:
      app: lmcache-server
  template:
    metadata:
      labels:
        app: lmcache-server
    spec:
      hostNetwork: true            # vLLM pods discover via status.hostIP
      nodeSelector:
        nvidia.com/gpu.present: "true"   # don't schedule on CPU-only nodes
      volumes:
        - name: dev-shm
          hostPath: { path: /dev/shm, type: Directory }
      containers:
        - name: lmcache-server
          image: lmcache/standalone:v0.5.9
          command:
            - /opt/venv/bin/python3
            - -m
            - lmcache.v1.multiprocess.server
            - --host
            - "$(HOST_IP)"         # node IP only; never 0.0.0.0 (unauthenticated transport)
            - --port
            - "6555"
            - --transport          # name it: the default flipped ZMQ -> gRPC in 0.5.9
            - grpc
            - --l1-size-gb
            - "60"
            - --eviction-policy
            - LRU
            - --max-workers
            - "4"
          volumeMounts:
            - { name: dev-shm, mountPath: /dev/shm }
          resources:
            requests:
              memory: "65Gi"        # l1-size-gb + ~5GB Python/server overhead
              cpu: "4"
            limits:
              memory: "120Gi"
              cpu: "8"
          env:
            - name: HOST_IP
              valueFrom: { fieldRef: { fieldPath: status.hostIP } }
            - { name: LMCACHE_LOG_LEVEL, value: "DEBUG" }
```

### vLLM Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vllm-deployment
  namespace: multi-process
spec:
  replicas: 1
  selector: { matchLabels: { app: vllm-deployment } }
  template:
    metadata: { labels: { app: vllm-deployment } }
    spec:
      volumes:
        - name: dshm
          hostPath: { path: /dev/shm, type: Directory }
      containers:
        - name: vllm
          image: lmcache/vllm-openai:v0.5.9
          volumeMounts:
            - { name: dshm, mountPath: /dev/shm }
          command:
            - /bin/bash
            - -c
            - |
              vllm serve Qwen/Qwen3-14B \
                --host 0.0.0.0 --port 8000 \
                --no-enable-prefix-caching \
                --max-model-len 32768 \
                --gpu-memory-utilization 0.85 \
                --tensor-parallel-size 4 \
                --kv-transfer-config "{\"kv_connector\":\"LMCacheMPConnector\", \"kv_role\":\"kv_both\", \"kv_connector_extra_config\": {\"lmcache.mp.host\": \"grpc://${HOST_IP}\", \"lmcache.mp.port\": 6555}}"
          env:
            - name: HOST_IP
              valueFrom: { fieldRef: { fieldPath: status.hostIP } }
            - { name: PYTHONHASHSEED, value: "0" }
            - { name: PROMETHEUS_MULTIPROC_DIR, value: "/tmp" }
          resources:
            requests: { nvidia.com/gpu: "4" }
            limits:   { nvidia.com/gpu: "4" }
          startupProbe:
            failureThreshold: 60
            httpGet: { path: /health, port: 8000 }
            initialDelaySeconds: 30
            periodSeconds: 10
```

### Why each piece matters

- **`hostNetwork: true` on the DaemonSet** — vLLM pods reach LMCache via `status.hostIP` (host's IP). Without `hostNetwork`, the LMCache port isn't exposed on the host's IP and sibling pods can't reach it.
- **`--host $(HOST_IP)`, plus a host-firewall rule dropping off-node traffic to the port** — without API keys the transport accepts unauthenticated commands; `0.0.0.0` also exposes it on every other interface. See the bind rule and the 0.5.8 API-key option in SKILL.md before switching to `127.0.0.1`.
- **Official images run as uid 1000 (0.5.7+)** — any `hostPath` or PVC an L2 adapter writes to must be writable by that uid (`securityContext.fsGroup` or a host `chown`); `/dev/shm` needs no change.
- **`/dev/shm` mounted from host on both** — CUDA IPC shared-memory transfers require both ends to share the same `/dev/shm` namespace.
- **GPU NOT requested in DaemonSet** — LMCache server doesn't run inference. The NVIDIA container runtime grants the implicit access needed for IPC. Requesting GPUs there steals them from the vLLM pods.
- **`PYTHONHASHSEED=0` on vLLM** — makes prefix hash computation deterministic across pod restarts so cached prefixes survive. **Required only on vLLM ≤ v0.28.x**: from v0.29.0 the prefix-cache `NONE_HASH` derives from a fixed default seed (#51875), so determinism no longer depends on this variable. Keeping it set is harmless and still overrides the default seed, which is the safe choice while a fleet spans both sides of that boundary.
- **`PROMETHEUS_MULTIPROC_DIR=/tmp`** — required for vLLM's multi-process Prometheus metrics.

### Health check via HTTP server variant

If you use `lmcache server` (not `python3 -m lmcache.v1.multiprocess.server`), you also get a FastAPI HTTP frontend on port 8080 with `GET /healthcheck`. On 0.5.6+ it binds `127.0.0.1` by default and serves no auth, so keep it there and point the probe at loopback — the DaemonSet is `hostNetwork`, so kubelet's `127.0.0.1` is the server's:

```yaml
livenessProbe:
  httpGet: { host: 127.0.0.1, path: /healthcheck, port: 8080 }
  initialDelaySeconds: 10
  periodSeconds: 30
readinessProbe:
  httpGet: { host: 127.0.0.1, path: /healthcheck, port: 8080 }
  initialDelaySeconds: 5
  periodSeconds: 10
```

Note the LMCache DaemonSet example uses the legacy `python3 -m lmcache.v1.multiprocess.server` entrypoint (no HTTP frontend). Switch to `lmcache server` to get health checks. `/run_script` (in-process code execution) is off by default from 0.5.6 (unauthenticated code execution on 0.5.5 and earlier); leave `--run-script-api-enabled` unset. With `--api-key-file` set, probes keep working: `/healthcheck` stays public.

### Monitoring

Prometheus scraping on port 9090 by default. Add a `ServiceMonitor` or pod scrape annotation against the DaemonSet pods. Metrics surface includes L1 cache hits/misses, eviction rates, L2 throughput (added in PR #3098, 2026-04-25), and KV-format / GPU registration events.

## Production tuning checklist

- **`--l1-size-gb`**: aim for 60–80% of free node memory after vLLM weight + activations + OS. Bigger L1 = fewer L2 round-trips.
- **`--max-workers`**: at least the number of vLLM instances sharing the cache server, so each instance has its own GPU thread. Override the GPU pool independently with `--max-gpu-workers`; CPU pool with `--max-cpu-workers`.
- **`--eviction-trigger-watermark` / `--eviction-ratio`**: lower watermark or higher ratio if you observe stutter under sustained load.
- **`LMCACHE_LOG_LEVEL=DEBUG`** during initial setup to verify L2 store/load activity. Switch to `INFO` for production.

## Cleanup

```bash
kubectl delete -f vllm-deployment.yaml
kubectl delete -f lmcache-daemonset.yaml
kubectl delete namespace multi-process
```
