# Pod shape — the minimum viable vLLM Deployment manifest

This is a pointer-map companion to the "Minimum viable pod shape" block in `SKILL.md`. Its job is to explain **why each field is there** and **where the authoritative reference lives**, enabling adaptation to a non-default cluster without cargo-culting.

## Table of Contents

- [The complete annotated template](#the-complete-annotated-template)
- [Why each load-bearing field is there](#why-each-load-bearing-field-is-there)
- [The env-var surface worth tuning](#the-env-var-surface-worth-tuning)
- [Serve-args review (deploy layer)](#serve-args-review-deploy-layer)
- [Custom tool/reasoning parser via ConfigMap](#custom-toolreasoning-parser-via-configmap)
- [nodeSelector matrix (per GPU SKU)](#nodeselector-matrix-per-gpu-sku)
- [Model weights: PVC vs ModelCar vs in-image](#model-weights-pvc-vs-modelcar-vs-in-image)
- [Startup probe (recommended over long initialDelay)](#startup-probe-recommended-over-long-initialdelay)
- [Endpoints the probes see](#endpoints-the-probes-see)
- [Image tag discipline](#image-tag-discipline)
- [Gotchas not yet covered](#gotchas-not-yet-covered)
- [Next](#next)

---

## The complete annotated template

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vllm
  labels: {app: vllm}
spec:
  replicas: 1
  strategy:
    type: Recreate          # GPU pods can't overlap on the same node; rolling update will fail on resource pressure
  selector: {matchLabels: {app: vllm}}
  template:
    metadata:
      labels: {app: vllm}
      annotations:
        # Optional: prefer local SSD for model cache
        cluster-autoscaler.kubernetes.io/safe-to-evict: "false"
    spec:
      terminationGracePeriodSeconds: 150  # > --shutdown-timeout + teardown
      runtimeClassName: nvidia            # if using nvidia-container-runtime via RuntimeClass
      nodeSelector:
        # Match the SKU; see vllm-nvidia-hardware skill for per-SM guidance
        nvidia.com/gpu.product: NVIDIA-H200         # or NVIDIA-B200, NVIDIA-B300, NVIDIA-H100-80GB-HBM3
      tolerations:
        - {key: nvidia.com/gpu, operator: Exists, effect: NoSchedule}
      containers:
      - name: vllm
        image: vllm/vllm-openai:<pinned-tag>        # NEVER :latest
        imagePullPolicy: IfNotPresent
        command: ["vllm", "serve"]                   # or omit to use image ENTRYPOINT
        args:
          - "$(MODEL)"
          - "--tensor-parallel-size=8"
          - "--served-model-name=$(SERVED_NAME)"
          - "--disable-access-log-for-endpoints=/health,/metrics,/ping"
          - "--shutdown-timeout=120"          # drain in-flight on SIGTERM; default 0 aborts
        env:
          - {name: MODEL,        value: "Qwen/Qwen3-235B-A22B-Instruct"}
          - {name: SERVED_NAME,  value: "qwen3-235b"}
          - {name: VLLM_HOST_IP, valueFrom: {fieldRef: {fieldPath: status.podIP}}}
          - {name: HF_HOME,      value: "/models/.cache"}
          - {name: HUGGING_FACE_HUB_TOKEN, valueFrom: {secretKeyRef: {name: hf-token, key: token, optional: true}}}
          # Telemetry opt-out (especially for air-gapped / regulated)
          - {name: VLLM_NO_USAGE_STATS, value: "1"}
          - {name: VLLM_DO_NOT_TRACK,   value: "1"}
          # Multi-NIC NCCL pinning (see references/multi-node.md)
          # - {name: NCCL_SOCKET_IFNAME, value: "eth0"}
          # - {name: NCCL_IB_HCA,         value: "mlx5_*"}
          # - {name: NCCL_IB_DISABLE,     value: "0"}
        ports:
          - {containerPort: 8000, name: http}
        readinessProbe:
          httpGet: {path: /health, port: http}
          periodSeconds: 5
          failureThreshold: 3
          timeoutSeconds: 2
        livenessProbe:
          httpGet: {path: /health, port: http}
          periodSeconds: 10
          failureThreshold: 3
          initialDelaySeconds: 600              # LOAD-BEARING: matches VLLM_ENGINE_READY_TIMEOUT_S default
          timeoutSeconds: 2
        # startupProbe is the cleaner pattern on k8s 1.20+:
        # startupProbe: {httpGet: {path: /health, port: http}, periodSeconds: 10, failureThreshold: 90}
        resources:
          limits:
            nvidia.com/gpu: "8"
            cpu: "16"
            memory: 256Gi
          requests:
            nvidia.com/gpu: "8"
            cpu: "16"
            memory: 256Gi
        volumeMounts:
          - {name: dshm,   mountPath: /dev/shm}          # LOAD-BEARING
          - {name: models, mountPath: /models}
          - {name: cache,  mountPath: /root/.cache}       # compile cache; avoid repeat JIT on restart
        securityContext:
          allowPrivilegeEscalation: false
          capabilities: {drop: ["ALL"]}
          # NOTE: upstream vllm/vllm-openai runs as root (UID 0) by default.
          # Non-root: the built-in `vllm` user below — then mount the
          # cache volumes under /home/vllm, not /root. OpenShift: references/openshift.md.
          # runAsNonRoot: true
          # runAsUser: 2000
          # runAsGroup: 0
      volumes:
        - name: dshm
          emptyDir: {medium: Memory, sizeLimit: 10Gi}   # LOAD-BEARING — no k8s `--ipc=host`
        - name: models
          persistentVolumeClaim: {claimName: vllm-model-cache}
        - name: cache
          emptyDir: {sizeLimit: 20Gi}
---
apiVersion: v1
kind: Service
metadata: {name: vllm}
spec:
  type: ClusterIP
  ports: [{port: 8000, targetPort: http, name: http}]
  selector: {app: vllm}
```

## Why each load-bearing field is there

### `/dev/shm` emptyDir (LOAD-BEARING)

Kubernetes has no equivalent of Docker's `--ipc=host`. The in-cluster default `/dev/shm` is a tmpfs of 64 MiB (OpenShift's SCC enforces even smaller on some profiles). `torch.distributed` uses shared memory for the bootstrap + IPC; any TP>1 pod without a real-sized `/dev/shm` will segfault on the first all-reduce. The vLLM docs call this out directly at:

- `docs/deployment/k8s.md` in the vLLM repo
- `docs/getting_started/installation/gpu.cuda.inc.md` (vLLM repo)
- `docs/deployment/nginx.md` (vLLM repo)

Size at 2–10 GiB. Backed by host memory (`medium: Memory`), capped at `sizeLimit` so a runaway process can't OOM the node.

**A too-small `/dev/shm` does not fail at boot — it fails hours later.** tmpfs allocation
is lazy, so `SharedMemory(create=True, size=...)` succeeds on the 64 MiB default and
pages only fault in under load; when usage crosses the tmpfs limit the worker takes an
uncatchable `SIGBUS` that surfaces as an opaque `EngineDeadError: EngineCore encountered
an issue`. The pod serves text-only traffic fine and dies on multimodal traffic, because
image payloads broadcast to the TP workers are what fill the ring buffer. Sizing math:
`MessageQueue` allocates `max_chunk_bytes` (24 MiB) × `max_chunks` (10) ≈ **240 MiB** by
default at TP ≥ 2 — already 3.75× the 64 MiB default. `check_shm_free_space()` in
`vllm/distributed/device_communicators/shm_broadcast.py` fails fast with
`Insufficient space in /dev/shm: N MiB required, M MiB free.`
**`--enable-shm-tensor-arena` (v0.32.0, opt-in in the code despite the release note
calling it default-on)** reserves a further 8 × 256 MiB = **2 GiB** of `/dev/shm`
(`ShmTensorArena`, same fail-fast check) — size the emptyDir ≥ 4 GiB before enabling it.

### `VLLM_HOST_IP` via `status.podIP` (LOAD-BEARING on multi-node)

On multi-NIC pods, vLLM may auto-select the wrong interface for the engine-core process's gRPC bind. Feeding `status.podIP` guarantees the pod's primary CNI IP. Source: `vllm/envs.py`. This interacts with `NCCL_SOCKET_IFNAME` — see `references/multi-node.md`.

### Liveness `initialDelaySeconds: 600` (LOAD-BEARING)

Cold model load for large models (405B FP8, DeepSeek-V3, Qwen3-235B) takes 8–12 minutes:

- PVC-backed weights with default storage-class IOPS: 6–15 min
- First run: FlashInfer / DeepGEMM JIT compile (1–3 min), CUDA graph warmup (30–120 s)
- TP>1 NCCL bootstrap (10–30 s)

The default k8s liveness `initialDelaySeconds: 0` + `periodSeconds: 10` + `failureThreshold: 3` kills the pod at 30 s. It never becomes ready. The vLLM env `VLLM_ENGINE_READY_TIMEOUT_S` defaults to 600 s for exactly this reason. Match it.

Cleaner alternative: use `startupProbe` (k8s 1.20+) with `failureThreshold: 90, periodSeconds: 10` (15 min budget), and leave `livenessProbe` at normal settings once it's past startup.

### `--disable-access-log-for-endpoints=/health,/metrics,/ping`

Probes hit `/health` every 5–10 s, Prometheus hits `/metrics` every 15–30 s. Left enabled, the stdout log is 99% probe noise and the real signal drowns. Added in vLLM PR #30011 (`6ee7f18f3` in git log). The in-tree chart does not set it — add it to `args:` yourself.

### `strategy: Recreate`

GPU pods bind the GPU exclusively. A `RollingUpdate` tries to stand up the new replica before tearing down the old, which either fails on resource pressure or accidentally occupies 2× GPU budget during roll. Use `Recreate` unless spare capacity exists and the overlap is intentional.

### Telemetry opt-out

By default vLLM POSTs anonymous usage stats to `https://stats.vllm.ai` on first start. In regulated / air-gapped clusters this fails visibly (confuses operators) or leaks metadata. Both `VLLM_NO_USAGE_STATS=1` and `VLLM_DO_NOT_TRACK=1` are honoured — only as the string `1` (`value: "true"` leaves telemetry on with no warning). Source: `vllm/envs.py`.

### Compile-cache survival across restarts (`/root/.cache` mount)

"Do we have caches saved?" — the `cache` emptyDir at `/root/.cache` is what makes
restarts skip the 1–3 min JIT recompile. Mechanism: vLLM sets
`TORCHINDUCTOR_CACHE_DIR` and `TRITON_CACHE_DIR` itself, redirecting both under
`VLLM_CACHE_ROOT` (default `~/.cache/vllm` — `vllm/compilation/compiler_interface.py:29-42`,
`vllm/envs.py:35`). On the root-UID upstream image that resolves to `/root/.cache/vllm`,
so mounting `/root/.cache` captures everything (as the `vllm` user: `/home/vllm/.cache`). Do NOT set `TORCHINDUCTOR_CACHE_DIR` —
vLLM overrides it per model hash. An explicit `TRITON_CACHE_DIR` is honoured from
v0.31.0 (#58474) and shared across models (intended reuse); before v0.31.0 vLLM
overwrote it. On
arbitrary-UID images (`$HOME` ≠ `/root`, e.g. RHAIIS/OpenShift) set `VLLM_CACHE_ROOT`
explicitly to a mounted path instead. An emptyDir only survives container restarts —
use a PVC when cold-boot reduction must survive pod rescheduling.

### Fast Start weight-cache daemon (`--load-format ipc_cache`, v0.30.0+)

A further cold-boot lever beyond compile-cache survival: a per-GPU daemon
holds post-quantized, TP-sharded weights resident in GPU memory and hands them
to restarting engines over CUDA IPC, skipping the disk reload entirely (#54921).
Launch with `vllm preload --model <m> --tensor-parallel-size N` (v0.31.0+,
#56680), then `vllm serve <m> ... --load-format ipc_cache`. Deploy-layer
implications:

- Daemon and engine must run on the same node as the **same UID** and see the
  same GPUs. Sockets are `vllm_weight_cache_{uid}/vllm_weight_cache_{gpu_uuid}.sock`
  in the temp dir (`weight_cache/protocol.py`); move them with
  `--weight-cache-socket-dir` on `vllm preload` and
  `--model-loader-extra-config '{"socket_dir": ...}'` on the engine. The GPU
  device plugin gives a GPU to one container, so the default shape is both
  processes in the **one GPU container** — weights survive engine-process
  restarts, not container or pod restarts. A separate sidecar container needs GPU
  visibility arranged outside the device plugin; test that before relying on it.
- Supports TP, DP (v0.31.0, #57386), PP (v0.32.0, #55477) and EP (v0.33.0,
  #55490); multi-node needs `--weight-cache-master-port` distinct from the
  engine's `--master-port`. On v0.30.x, PP and DP are rejected at daemon launch.
  `--enable-eplb` is rejected by daemon and engine (`does not support EPLB`) —
  drop one of the two.
- `vllm preload --weight-cache-backend vmm_ipc` (v0.35.0; default `torch_ipc`) shares weights through CUDA/HIP VMM allocations and POSIX file descriptors.
- `--weight-cache-health-port <p>` exposes `/health` (200 once every daemon is
  loaded, 503 otherwise; off by default) — gate the engine start on it (#58552).
- From v0.32.0 the engine charges daemon-held weights against its
  `--gpu-memory-utilization` budget (#57298): set it as for a normal engine.
- Errors clearly on non-CUDA/non-ROCm platforms rather than silently falling
  back (#56010).

## The env-var surface worth tuning

| Var | Default | When to change |
|---|---|---|
| `VLLM_HOST_IP` | auto | Always on multi-node; feed from `status.podIP` |
| `VLLM_PORT` | 8000 | Only on collision with istio-sidecar (15001, 15006) |
| `VLLM_NO_USAGE_STATS` | unset | Always in regulated/air-gapped |
| `VLLM_DO_NOT_TRACK` | unset | Belt-and-braces with `VLLM_NO_USAGE_STATS` |
| `VLLM_ENGINE_READY_TIMEOUT_S` | 600 | Raise if cold load > 10 min (405B FP8 from slow PVC) |
| `VLLM_NCCL_SO_PATH` | auto | Only for custom NCCL builds |
| `VLLM_CACHE_ROOT` | `~/.cache/vllm` | Arbitrary-UID images only — point at a mounted path (see §Compile-cache survival) |
| `HF_HOME` | `~/.cache/huggingface` | Point at PVC mount for pre-warmed cache |
| `HF_HUB_OFFLINE` | unset | Set `1` in air-gapped; see `vllm-configuration` skill |
| `HF_ENDPOINT` | HuggingFace | Internal mirror URL in air-gapped |
| `NCCL_SOCKET_IFNAME` | auto | Multi-NIC pods; see `references/multi-node.md` |

Full env-var surface: `vllm/envs.py` in the vLLM repo. Ensure `vllm-configuration` skill is consulted for anything deeper than runtime wiring.

## Serve-args review (deploy layer)

The flags an operator most often asks about when cross-checking a manifest's `args:` against a deploy-memo:

- **`--enforce-eager`** — disables torch.compile and CUDA-graph capture, and from v0.31.0
  also JIT kernel warmup unless fault tolerance is on (#58197, #58593). Cold boot drops by
  the 30–120 s graph-warmup and memory headroom frees up, but the first requests pay the
  kernel JIT and decode throughput suffers on every request thereafter. Correct during bring-up/debug and OOM triage; remove it for
  production serving. Deep capture-mode tuning (`FULL_AND_PIECEWISE` etc.) →
  `vllm-performance-tuning`.
- **`--gpu-memory-utilization`** — from v0.34.0 leave it unset: the KV cache is sized
  from memory measured after warmup (unset resolves to 1.0), and an explicit value
  withholds memory from it. Set it when another process shares the GPU. With
  `--no-enable-extensible-kv-cache`, or a KV connector that disables the feature, the
  unset default is 0.92. Details: `references/upgrading.md`.
- **MoE models (`--enable-expert-parallel`)** — expert layers shard across GPUs (EP)
  instead of pure TP. Shorthand like "ep2 dp2" describes the EP×DP layout; the product
  of the parallel sizes must equal the pod's GPU count — a mismatched `nvidia.com/gpu`
  limit is the deploy-layer bug to catch in review. Choosing between TP/EP/DP and
  sizing them → `vllm-performance-tuning`; this file owns whether the manifest's flags,
  GPU limits, and nodeSelector agree.
  - **DeepEPv2 is an image-only capability.** The `vllm/vllm-openai` image pins the
    NCCL DeepEPv2 needs: ≥ 2.30.4 for the GIN backend (2.30.7 from v0.27.0, #45321),
    ≥ 2.31 for DeepEPv2 over EFA (`ARG NCCL_VERSION=2.31.2` at v0.35.0).
    The PyPI wheel is unchanged because DeepEP is not shipped in it — a pip-installed
    vLLM in a custom image does not get DeepEPv2 by bumping the version alone.
  - **DP+EP on an external load balancer can hang the whole cluster.** When one DP rank
    dies the EP all-to-all on surviving ranks blocks indefinitely. v0.27.0 (#44428) adds
    an opt-in fault-tolerance framework for the external-LB topology that detects the
    fault, aborts in-flight requests, and exposes `POST /v1/fault_tolerance/apply` (`/fault_tolerance/apply` before v0.34.0) for an
    external orchestrator to drive recovery. External-LB mode only.

## Custom tool/reasoning parser via ConfigMap

Custom parser plugins ship as a single `.py` the server loads at boot — the pod-layer
wiring is a ConfigMap mount plus one flag (`--tool-parser-plugin`, `vllm/entrypoints/common/cli_args.py`,
`docs/features/tool_calling.md`):

```yaml
args: [..., "--tool-call-parser", "my_parser", "--tool-parser-plugin", "/parsers/my_parser.py"]
volumeMounts:
- {name: parsers, mountPath: /parsers, readOnly: true}
volumes:
- name: parsers
  configMap: {name: vllm-parser-plugins}
```

`kubectl create configmap vllm-parser-plugins --from-file=my_parser.py`. The plugin
registers the name that `--tool-call-parser` selects. Writing the parser itself →
`vllm-tool-parsers` / `vllm-reasoning-parsers` skills.

## nodeSelector matrix (per GPU SKU)

The NVIDIA GPU Operator labels every node with `nvidia.com/gpu.product`. Pin pods explicitly so a B200 model doesn't schedule onto an H100:

| GPU | Label |
|---|---|
| H100 80 GB SXM | `NVIDIA-H100-80GB-HBM3` |
| H100 NVL | `NVIDIA-H100-NVL` |
| H200 141 GB | `NVIDIA-H200` |
| B200 180 GB | `NVIDIA-B200` |
| B300 270 GB (HGX) | `NVIDIA-B300` |
| B300 288 GB (DGX/Superchip) | `NVIDIA-B300-HBM3E` (check the cluster's label discovery) |
| GB200 NVL72 Grace+Blackwell | `NVIDIA-GB200` |
| MI300X 192 GB | `AMD-MI300X` |

See `vllm-nvidia-hardware` skill for the B300 SKU split (the HGX 270 GB vs DGX/Superchip 288 GB trap).

## Model weights: PVC vs ModelCar vs in-image

Three patterns:

1. **PVC**: cluster-wide `ReadOnlyMany` PVC populated by a one-shot download Job. Pro: model lives once in the cluster, pods start fast (with prefetch). Con: storage-class IOPS dominates cold-start. Needs RWX storage (NFS, CephFS, ODF).
2. **ModelCar** (Red Hat pattern): model weights shipped as an OCI image; k8s pulls it like any container; weights appear at `/mnt/models`. Pro: same distribution mechanism as the runtime image, signable and attestable. Con: image registry bandwidth. Canonical docs: https://redhat-ai-services.github.io/vllm-showroom/modules/deployment/modelcar/01c-deploy-modelcar.html
3. **In-image**: bake weights into the `vllm/vllm-openai` image. Only viable for small models or tightly-controlled fleets — large images have their own ops headaches.

Air-gapped clusters tend to prefer ModelCar (single distribution path) or PVC populated via `oc-mirror v2` and a pre-seeded registry.

## Startup probe (recommended over long initialDelay)

```yaml
startupProbe:
  httpGet: {path: /health, port: http}
  periodSeconds: 10
  failureThreshold: 90         # 90 * 10 = 15 min budget
livenessProbe:
  httpGet: {path: /health, port: http}
  periodSeconds: 10
  failureThreshold: 3          # once started, quick to catch hangs
readinessProbe:
  httpGet: {path: /health, port: http}
  periodSeconds: 5
  failureThreshold: 3
```

Cleaner than `initialDelaySeconds: 600`. Available since k8s 1.20, stable since 1.20.

## Endpoints the probes see

| Endpoint | Returns | Source |
|---|---|---|
| `/health` | 200 healthy, 503 `EngineDeadError` | `vllm/entrypoints/serve/instrumentator/health.py:22-33` |
| `/health_generate` (v0.35.0) | 200 when every engine rank can run the model; 503 with a JSON `reason` for a dead, sleeping or probe-timed-out rank. Idle ranks run a forward probe, `?timeout_s=` (default 20) bounds the wait. A readiness option; keep liveness on `/health` | same file |
| `/v1/models` | Lists served model names | OpenAI-compatible router |
| `/metrics` | Prometheus text (see `vllm-observability` skill) | ditto |
| `/ping` | Alias for `/health` |   |
| `/version` | Build metadata |   |

Don't probe `/v1/models` — it is a router endpoint that requires the engine fully up and tokenizer loaded; `/health` reports the engine state more directly and earlier.

## Image tag discipline

- Never `:latest` — every vLLM release is a breaking change in some dimension.
- Use the SemVer tag (`v0.35.0`) and bump deliberately.
- Pin by digest (`@sha256:...`) for reproducibility + image-signature gate (cosign verify).
- Suffixes from v0.34.0: none = CUDA 13.2 (13.0 up to v0.34.0) and Python 3.14 (3.12 up to v0.34.0) on Ubuntu 24.04 with the AWS EFA userspace
  already installed; `-efa` = adds DeepEP built for EFA and routes NCCL over EFA by
  default (`NCCL_NET_PLUGIN=ofi`), for EFA-enabled EC2 — on a non-EFA host override with
  `-e NCCL_NET_PLUGIN= -e NCCL_TUNER_PLUGIN=`; `-x86_64-zstd` = zstd layers (≈7.9 GB vs
  10.0 GB for `-x86_64`; the runtime must support zstd). Every tag also exists as
  `vllm/vllm:<tag>`; ROCm is `vllm/vllm-openai-rocm:<tag>` (`vllm/vllm:<tag>-rocm`, ROCm 10.1 from v0.35.0); `vllm/vllm-rocm` and `vllm/vllm-xpu` are further short aliases.
- No CUDA 12.9 image from v0.33.0 and no `-rocm72` image from v0.34.0: `references/upgrading.md`.
- Red Hat image tags are independently versioned and trail upstream: `rhaii/vllm-cuda-rhel9:3.5.1` is upstream `v0.24.0`, `rhaii/vllm-cuda-rhel9:3.4.1` is `v0.18.0`, `rhaiis/vllm-cuda-rhel9:3.3.0` is `v0.13.0`.

## Gotchas not yet covered

- **Istio sidecar + streaming**: the Envoy sidecar buffers SSE by default; streaming replies show up all-at-once. Either disable sidecar on the vLLM pod, or set `proxy.istio.io/config: { ... holdApplicationUntilProxyStarts: true }` and ensure streaming is not buffered.
- **Pod Security Admission**: the upstream image defaults to root, which `restricted` rejects. Set `runAsNonRoot: true`, `runAsUser: 2000`, `runAsGroup: 0` and move the cache mounts to `/home/vllm/.cache`.
- **Termination grace period**: the grace alone drains nothing — vLLM aborts in-flight requests on SIGTERM unless `--shutdown-timeout N` (default `0`) is set. Pass `--shutdown-timeout 120` and `terminationGracePeriodSeconds` ≥ N + 30.
- **CPU requests**: 16+ is sane for TP=8. Low CPU requests starve the Python engine and show up as mystery TPOT spikes under high concurrency.

## Next

- Multi-node (TP across pods): `references/multi-node.md`
- Autoscaling: `references/autoscaling.md`
- OpenShift-specific adaptations: `references/openshift.md`
- Docker/Podman single-node: `references/docker-lab.md`
