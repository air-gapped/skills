# Upgrade

## Contents
- [1.0 → 1.1 checklist](#10--11-checklist)
- [Upgrading 1.0 → 1.1: KV-events ZMQ (breaking)](#upgrading-10--11-kv-events-zmq-breaking)
- [Changes that need action](#changes-that-need-action)
- [Model servers on vLLM 0.35.0](#model-servers-on-vllm-0350)
- [0.x → 1.0 renames and removals](#0x--10-renames-and-removals)
- [Open issues after the 1.1 release](#open-issues-after-the-11-release)

## 1.0 → 1.1 checklist

1. Read the router v1.1.0 release notes ("Upgrade Steps & Deprecations") and the
   umbrella v1.1.0 notes; component deprecations live in the router notes only.
2. Mirror new images and charts (`references/install-and-operate.md`); bump guide pins:
   `ROUTER_CHART_VERSION=v1.1.0`, Gateway API v1.7.0, LWS 1.1.0, vLLM v0.34.0.
3. Apply CRDs first: router `manifests.yaml` (InferenceObjective/InferenceModelRewrite),
   GAIE v1.6.2 (unchanged). Helm does not upgrade CRDs.
4. Edit the EPP config for every row in the next table; run
   `epp --validate-config --config-file <file> --pool-name <pool>` with the v1.1.0 image.
5. Upgrade the EPP, then sidecars/coordinator, then model servers. Watch
   `llm_d_epp_ready_endpoints`, error ratio, prefix hit rate.
6. Rollback: `helm rollback` the router release together with the v1.0 EPP config; a
   v1.0 EPP refuses config keys it does not know.

## Upgrading 1.0 → 1.1: KV-events ZMQ (breaking)

Applies when precise prefix routing (`precise-prefix-cache-producer`) has
`kvEventsConfig.zmqEndpoint` set. Without `zmqEndpoint`, nothing here changes.
Sources: llm-d-router v1.1.0 (`16d145f3`), PR #4106 (`1c10042f`), issue #4105,
llm-d v1.1.0 guides (`733f17d8`), vLLM v0.34.0 (`62d4bc3c`); details in `sources.md`.

### The two modes

| | Per-pod (pull) mode | Global (push) mode |
|---|---|---|
| Config | `discoverPods: true` (default since v1.0), no `zmqEndpoint` | `zmqEndpoint` set |
| Binds | each vLLM pod: PUB on `tcp://*:5556`, replay ROUTER on `tcp://*:5559` (guide ports) | the EPP: one SUB socket, e.g. `tcp://*:5557` |
| Connects | the EPP, to every discovered pod (`<podIP>:socketPort`, + DP rank) | every vLLM pod, to the EPP Service |
| Pod identity | the endpoint the EPP dialed | the topic `kv@<pod>@<model>` |
| Replay after EPP restart | yes (`replaySocketPort`) | no |
| Status in v1.1 | supported, unchanged | deprecated; non-loopback bind refused |

`podDiscoveryConfig.socketPort` defaults to **5557** in code; the guides bind
5556 and set `socketPort: 5556`. Set it to whatever the engine binds.

### What v1.1 does with your 1.0 config

| `zmqEndpoint` | `allowUntrustedPublishers` | v1.1 result |
|---|---|---|
| non-loopback: `tcp://*:…`, `tcp://0.0.0.0:…`, `tcp://[::]:…`, `tcp://:…`, a pod IP, a hostname or Service name | unset/false | **EPP refuses to start** |
| any non-loopback | `true` | starts; Info-level deprecation log |
| `tcp://127.0.0.1:…`, `tcp://localhost:…`, `tcp://[::1]:…`, `ipc://…`, `inproc://…` | any | starts; Info-level deprecation log |
| unset (per-pod mode) | n/a | unchanged |

Startup error, from `pkg/kvevents/pool.go`, wrapped by the producer:

```
failed to create KV-events pool: kvEventsConfig.zmqEndpoint "tcp://*:5557" binds a non-loopback address, so any network peer can publish KV events under any pod's identity; drop zmqEndpoint and have each engine bind its own PUB socket, which the EPP subscribes to by default, or set kvEventsConfig.allowUntrustedPublishers
```

Deprecation log, Info level, at every start with `zmqEndpoint` set
(`preciseprefixcache/producer.go`):

```
kvEventsConfig.zmqEndpoint is deprecated: the bound socket takes the pod identity from the topic; drop zmqEndpoint and have each engine bind its own PUB socket, which the EPP subscribes to by default
```

with the structured keys `zmqEndpoint` and `allowUntrustedPublishers`.

### Why (issue #4105)

- **Spoofing.** The bound socket cannot tell publishers apart, so the pod
  identity comes from the topic. Any peer that reaches the port can publish
  `kv@<victim-pod>@<model>`: fake stores steer matching requests to a pod of
  its choice, fake removals evict real entries. No auth exists on the socket,
  and vLLM's publisher has no CURVE support, so it cannot be fixed in place.
- **Measured failures, push mode only** (issue comment, kind + llm-d-inference-sim,
  not vLLM; 5 deletions and 1 rolling restart per mode):
  - one publisher pod leaving stopped events from **all** pods for about 5 s
    (0/5 predicted vs 5/5 in pull mode);
  - during an EPP rolling restart, the new EPP received **no** events until the
    old EPP pod exited (0/3 vs 3/3 in pull mode); the old pod may live for the
    whole `terminationGracePeriodSeconds`.

### Before (1.0, global mode) and after (per-pod mode)

EPP plugin config:

```diff
 - type: precise-prefix-cache-producer
   parameters:
     kvEventsConfig:
       engineType: vllm
       topicFilter: "kv@"
-      zmqEndpoint: "tcp://*:5557"
-      allowUntrustedPublishers: true     # if you added the 1.1 stopgap
+      discoverPods: true                 # default; write it down
+      podDiscoveryConfig:
+        socketPort: 5556                 # code default is 5557
+        replaySocketPort: 5559           # vLLM only; omit for SGLang
+        # podLabelSelector: llm-d.ai/role=prefill   # P/D: only pods that publish
+dataLayer:
+  sources:
+  - pluginRef: endpoint-notification-source
+    extractors: [{pluginRef: precise-prefix-cache-producer}]
```

Keep the `dataLayer` wiring: v1.0 has no default registration (added in v1.1 by
#4258), so a v1.0 EPP without it opens no per-pod subscribers and logs nothing.
Also remove any EPP `containerPort`/Service port you opened for 5557.

vLLM `--kv-events-config` and pod spec (guide `patch-vllm.yaml`):

```diff
 args:
 - "--kv-events-config"
 - '{"enable_kv_cache_events":true,"publisher":"zmq","endpoint":"$(KV_EVENTS_ENDPOINT)","replay_endpoint":"$(KV_EVENTS_REPLAY_ENDPOINT)","topic":"kv@$(POD_IP):$(POD_PORT)@<model>"}'
 env:
 - {name: POD_IP, valueFrom: {fieldRef: {fieldPath: status.podIP}}}
 - {name: POD_PORT, value: "8000"}
-- {name: KV_EVENTS_ENDPOINT, value: "tcp://<epp-service>.<ns>.svc:5557"}   # connects to the EPP
+- {name: KV_EVENTS_ENDPOINT, value: "tcp://*:5556"}                         # binds on the pod
+- {name: KV_EVENTS_REPLAY_ENDPOINT, value: "tcp://*:5559"}
+ports:
+- {containerPort: 5556, name: kv-events, protocol: TCP}
+- {containerPort: 5559, name: kv-replay, protocol: TCP}
```

The vLLM endpoint flips from **connecting to the EPP** to **binding its own
port**. vLLM decides by the string (`vllm/distributed/kv_events.py`): it binds only when
the endpoint contains `*` or `::`, or is `ipc://`/`inproc://`, and connects
otherwise. `tcp://0.0.0.0:5556` therefore *connects*; write `tcp://*:5556`.
The replay endpoint is always bound. DP rank *i* uses port + *i*.

Topic: keep `kv@$(POD_IP):$(POD_PORT)@<model>`. Since #4250 (in v1.1) a
per-pod subscriber also accepts `kv@<model>`, because the dialed endpoint
already names the pod; global mode still needs the pod in the topic.
SGLang: same endpoint change, no replay socket, topic must end in `@<model>`.

### NetworkPolicy (inferred: no upstream example exists)

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: allow-epp-kv-events, namespace: <ns>}
spec:
  podSelector:
    matchLabels: {llm-d.ai/inference-serving: "true"}   # your model-server pod labels
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector:
        matchLabels: {llm-d-router-gateway: <router-name>}   # the EPP pods' labels; check with --show-labels
    ports:
    - {protocol: TCP, port: 5556}
    - {protocol: TCP, port: 5559}
```

Under a default-deny ingress policy this is required, or every dial times out.
The chart labels EPP pods `llm-d-router-gateway: <name>` (gateway chart) or
`llm-d-router-standalone: <name>`; read the real labels before copying.

### Gotcha: a 1.0 config may already run both modes

`discoverPods` defaults to true and a `kvEventsConfig` block is decoded over
the defaults, so a config that only adds `zmqEndpoint` still has
`discoverPods: true, socketPort: 5557`. With the guide's `dataLayer` wiring
(`endpoint-notification-source` → `precise-prefix-cache-producer`), the EPP
binds the global socket **and** dials every pod on `<podIP>:5557`. The pods
connect instead of binding, so those dials fail and retry:
`zmq_errors_total{operation="connect"}` and reconnections climb, and
`active_subscribers` is pods + 1. Without the wiring, v1.1 skips per-pod mode
when `zmqEndpoint` is set.

### Stopgap: `allowUntrustedPublishers: true`

Restores 1.0 behaviour on v1.1 to unblock an upgrade. Acceptable only while a
NetworkPolicy limits who can reach the EPP's bound port (producer README:
"Set it only when a network policy limits who can reach the port, and prefer
per-pod subscriptions"). It keeps the spoofing risk inside the allowed set and
both #4105 failures. Plan its removal: `zmqEndpoint` and the bind path are to be
removed N+2 releases after the deprecation (router governance policy; #4105
step 2), so **v1.3.0 at the earliest** (inferred; no release has announced it).

### Migration steps

1. **Read the current state.**
   `kubectl get cm -n <ns> -o yaml | grep -n -A12 kvEventsConfig` (or the Helm
   values): note `zmqEndpoint`, `discoverPods`, `podDiscoveryConfig`, the
   `dataLayer` wiring. On the vLLM pods: `KV_EVENTS_ENDPOINT`, the topic,
   `replay_endpoint`, ports. List NetworkPolicies in the namespace.
2. **Change vLLM** to bind (`tcp://*:5556`, replay `tcp://*:5559`), add the
   container ports. This rolls the model-server pods.
3. **Change the EPP config**: drop `zmqEndpoint` (and any
   `allowUntrustedPublishers`), set `podDiscoveryConfig.socketPort: 5556`,
   `replaySocketPort: 5559`, keep the `dataLayer` wiring. Validate with the
   v1.1.0 image: `epp --validate-config --config-file <file> --pool-name <pool>`.
4. **Open the ports**: apply the NetworkPolicy above; remove the EPP's 5557 port.
5. **Roll out.** Simple path: steps 2 and 3 in one window; the index rebuilds
   from live events and replay. No-gap path (inferred from source, not run on a
   cluster): first deploy the EPP with `zmqEndpoint` *plus* `socketPort: 5556`,
   `replaySocketPort: 5559` and the wiring (on v1.0, or v1.1 with the
   stopgap); roll vLLM, each pod moves from the global socket to its own
   subscriber under the same `<podIP>:<port>` identity; then drop
   `zmqEndpoint`. Upgrade the router to v1.1 after this, so the upgrade itself
   carries no ZMQ change.
6. **Verify.**
   - EPP log, once per pod at Info: `Connected subscriber socket` with
     `endpoint=tcp://<podIP>:5556`, and with replay set,
     `Requesting proactive replay on connect` then `Replay complete`.
     No `Bound subscriber socket` and no `kvEventsConfig.zmqEndpoint is deprecated`.
   - `llm_d_epp_kv_cache_events_messages_received_total{pod_identifier}`: a
     rising series per pod (`pod_identifier` = `<ns>/<pod>`), and no growing
     `pod_identifier="local-subscriber"` series (the global socket).
   - `llm_d_epp_kv_cache_events_zmq_errors_total{operation="connect"}` flat;
     `active_subscribers` = number of pods running `--kv-events-config`
     (equal by construction, so it alone proves nothing).
   - Prefix hit rate: `llm_d_epp_prefix_predicted_cached_tokens_sum /
     llm_d_epp_prefix_prompt_tokens_sum` tracks vLLM
     `vllm:prefix_cache_hits_total / vllm:prefix_cache_queries_total`.

## Changes that need action

| Change | Action |
|---|---|
| `kvEventsConfig.zmqEndpoint` deprecated; non-loopback bind fails startup | see [KV-events ZMQ](#upgrading-10--11-kv-events-zmq-breaking) above |
| Startup fails on undefined `profileName` (`session-affinity-filter/scorer`, `multicluster-session-affinity-filter`, `topology-stamp-handler`) | fix the name |
| Startup fails when peer discovery namespace ≠ pool namespace | align namespaces |
| Legacy keys `inference.networking.k8s.io/active-ports` and `/engine-type` no longer read | relabel/annotate pods with `llm-d.ai/active-ports`, `llm-d.ai/engine-type` |
| `vllmgrpc-parser` deprecated (removal v1.3.0) | `vllminference-parser` |
| Coordinator `use_openai_format` deprecated | `worker_format: passthrough` (was true) / `tokens` (was false; needs a `render` step); never both |
| Coordinator `server.write_timeout` removed | delete it |
| Endpoint subsetting (`envoy.lb.subset_hint`, `x-gateway-destination-endpoint-subset`, `--disable-endpoint-subset-filter`) deprecated (conflicts with flow control) | select pods with `label-selector-filter` or separate pools |
| Sidecar `--decode-chunk-size` deprecated | remove |
| Body-field sanitization on by default | clients that sent `prompt_token_ids`/`kv_transfer_params` lose them; `trustCaller` only behind the coordinator |
| `InferenceObjective` v1alpha2 removed in v1.2 | move to `llm-d.ai/v1` + `poolRefs` now |
| Guides: tokenizer pool replaces render-on-model-servers (precise guide) | add the render pool or keep `vllm.endpointDiscovery` deliberately |
| Guides: `optimized-baseline` uses producers + `prefix-cache-affinity-filter` + `token-load-scorer` | optional; calibrate `peakPrefillThroughput` before adopting |
| `flow_id` and `target_model_name` metric labels bounded; predicted-latency label swap | adjust dashboards |
| `llm-d-inference-sim` releases renumbered | re-pin (`references/testing-with-sim.md`) |
| WVA references removed | migrate to KEDA (`references/scaling-and-ha.md`) |
| TPU P/D overlays: `kv_ip` removed from `--kv-transfer-config` (vLLM dropped the field) | remove it from custom overlays |
| ROCm: upstream `docker.io/vllm/vllm-openai-rocm`; `ghcr.io/llm-d/llm-d-rocm` deprecated | switch images |

## Model servers on vLLM 0.35.0

llm-d v1.1.0 guides pin vLLM v0.34.0 (released images and kustomize overlays).
vLLM v0.35.0 (2026-12-08) runs under the 1.1 router, with these differences:

- **KV events: unchanged.** Wire format, bind-or-connect rule and default endpoint
  (`tcp://*:5557`) are the same as v0.34.0. The new encoder-cache events use their
  own publisher (`ECEventsConfig`, `tcp://*:6558`, off by default).
- **EAGLE/EAGLE3/MTP + precise routing: the opt-out is gone.** Lookahead block hashes
  are now the only mode; `speculative_config.disable_lookahead_block_hashes` and
  `disable_eagle_block_drop` were removed and fail config validation. The router does
  not decode `lookahead_token_ids` (router #5003): multimodal prompts miss from the
  image's block on, and evicting one lookahead alias drops a block the pod still
  holds. On v0.34.0, `disable_lookahead_block_hashes: true` on every engine was the
  way out; on v0.35.0 there is none until #5003 is fixed.
- **Removed flags fail startup:** `--mamba-cache-mode` (the 1.1 TPU hybrid overlays
  pass `--mamba-cache-mode=align`: delete it; prefix caching on is the same thing),
  `--disable-cascade-attn`, `--log-config-file`. Grep custom overlays before the bump.
- **`--enable-scale-out` defaults to `VLLM_SERVER_DEV_MODE`.** Without dev mode
  nothing changes: keep the flag on servers that serve render. With dev mode set the
  scale-out routes (`/v1/*/render`, `/inference/v1/generate`) are on without it.
  `X-Vllm-Priority` is now honoured on scale-out generate too (rule 12 still applies).
- **Images are Python 3.14.** Rebuild custom extensions or site-packages mounted into
  model-server or render images.
- Keep the render pool on the same vLLM release as the servers (`vllm-openai-cpu:v0.35.0`).
- P/D: open NIXL regression since v0.35.0, vLLM #72865 (pull producer frees KV before
  a queued heartbeat renews the lease); detail in `nvidia-nixl`.

New opt-ins worth reviewing after the upgrade: hot reload, `--validate-config`, ext_proc
mTLS, per-flow queue bounds and Retry-After, weighted fair share, prefix-cache-aware
admitter, qos-contract, p2p-syncer, `endpoint-health-filter`, image digest pinning, PDBs.

## 0.x → 1.0 renames and removals

| Old | New |
|---|---|
| repo/images `llm-d-inference-scheduler` | `llm-d-router`; images `llm-d-router-endpoint-picker`, `-disagg-sidecar`, `-coordinator`; charts `llm-d-router-{standalone,gateway}` |
| GAIE Helm chart | router charts; GAIE CRDs only |
| `InferencePool` `inference.networking.x-k8s.io` | `inference.networking.k8s.io/v1` only (migrate pools before upgrading) |
| InferenceObjective group `inference.networking.x-k8s.io` | `llm-d.ai` |
| EPP config `llm-d.ai/v1alpha1` | `llm-d.ai/v1` |
| `dataLayer.crossReplicaSyncerPluginRef` / `crossReplicaSyncInterval` / `crossReplicaPublishTimeout` | `dataLayer.crossReplica.{syncerPluginRef,syncInterval,publishTimeout}` |
| `dataLayer.discovery.pluginRef` | `dataLayer.discovery.endpoints.pluginRef` |
| top-level `saturationDetector`, `parser` | `flowControl.saturationDetector`, `requestHandler.parsers` |
| `pd-profile-handler` | `disagg-profile-handler` |
| `data-parallel-profile-handler` | `single-profile-handler` |
| `precise-prefix-cache-scorer` | `precise-prefix-cache-producer` + `prefix-cache-scorer` with `prefixMatchInfoProducerName` |
| `by-label`, `by-label-selector` | `label-selector-filter`, `decode-filter`/`prefill-filter`/`encode-filter` |
| `tokenizer` plugin; `udsTokenizerConfig`; `indexerConfig.tokenizersPoolConfig`; `kvBlockScorerConfig` | `token-producer`; removed (unknown field fails startup) |
| annotation `inference.networking.k8s.io/active-ports`, label `inference.networking.k8s.io/engine-type` | `llm-d.ai/active-ports`, `llm-d.ai/engine-type` (old keys still read in v1.0, ignored in v1.1) |
| role label `both` | `prefill-decode` |
| sidecar `--vllm-port` | `--model-server-port` (8200) |
| coordinator headers `EPP-Profile`, `X-AP-Mode`, `X-Team`, `X-Request-Timeout-Seconds` | `x-llm-d-epp-profile`, `x-llm-d-async-mode`, `x-llm-d-tenant`, `x-llm-d-request-timeout-seconds` |
| `x-prefiller-host-port` | `x-llm-d-prefiller-host-port` (EPP first, then sidecars) |
| metrics `inference_extension_*`, `llm_d_inference_scheduler_*`, `kvcache_*` | `llm_d_epp_*` |
| WVA | KEDA on EPP metrics |

Behaviour changes in 1.0: precise producer requires a `token-producer` with backend
`vllm`; approximate `blockSizeTokens` default 64; prefix hashes changed (mixed-version
EPP replicas disagree until all upgraded); error bodies are JSON envelopes; plugins must
declare the request attributes they read/write (undeclared writes fail the request).

## Open issues after the 1.1 release

| Repo # | Impact | Workaround |
|---|---|---|
| router #5047 | `X-Vllm-Priority` from clients overrides EPP priority (vLLM) | strip at the gateway |
| router #5029 | SGLang queue sizes inflated with `--enable-metrics-for-all-schedulers` | do not set it |
| router #4992 | WebSocket upgrades bypass scheduling (random decode pod) | route realtime traffic separately |
| router #4936/#4938 | Mooncake sidecar 502 with `--data-parallel-start-rank > 0` | avoid that layout |
| router #4877 | precise producer silently replaced by approximate when consumers lack the producer name | set `prefixMatchInfoProducerName` everywhere |
| router #4996 | `truncate_prompt_tokens` pollutes the approximate index | — |
| router #5003 | vLLM EAGLE/MTP lookahead hashing not modelled → precise misses (multimodal), evictions drop live blocks | vLLM v0.34.0: `disable_lookahead_block_hashes: true`; removed in v0.35.0, none there |
| router #5093 | engine block not a multiple of `blockSizeTokens` (e.g. hybrid models raised to 528) → child stores indexed under wrong keys, near-zero hits | set `--block-size` to a multiple of `blockSizeTokens` (guides: 64) |
| router #4644 | changing the EPP metrics port breaks Service/ServiceMonitor | keep 9090 |
| router #4844 | `kv_cache_events_missed_total` over-counts during replay cooldown | don't page on it alone |
| router #4970 | predicted-latency TPOT divided by chunks, not tokens | — |
| llm-d #3249 | uncached-concurrency autoscaler scales decode to max on 404s | fix model names; cap `maxReplicaCount` |
| llm-d #3196 | prefix hit rate 97% → 80% after switching servers to a fast third-party tokenizer | back to the default HF tokenizer |
| kv-cache #768 | OBJ offload backend raises TypeError on every offload/load | don't use OBJ |

Re-check states with `gh issue view <n> -R llm-d/<repo>` before quoting them.
