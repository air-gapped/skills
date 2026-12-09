# Freshen order, 2026-12-09

Each skill's sources were probed on 2026-12-09 and compared with the `Freshened:` date in its `references/sources.md`:

- the latest release of the skill's most-cited upstream repo (`gh release list`), counted when the skill text does not yet name it;
- the latest commit of each cited GitHub file;
- the close date of each cited issue or PR;
- each other cited page: an HTTP 404, or a `Last-Modified` header after the stamp.

Order: strong signals first (new release > changed cited file > closed cited issue > 404). Skills with only weak signals (`Last-Modified`, which a docs-site rebuild also sets) come next, then unchanged skills, oldest first.

| # | skill | rests on | signal | what changed | verified |
|---|---|---|---|---|---|
| 1 | claude-code-ci-harness | product (anthropics/claude-code), model, docs | strong | new release v2.1.341 (2026-12-09); 1 cited file(s) changed | 2026-12-07 |
| 2 | messages-api | product (vllm-project/vllm), spec, docs | strong | new release v0.35.0 (2026-12-08); 1 page(s) 404 | 2026-12-07 |
| 3 | litellm-valkey | product (BerriAI/litellm), docs | strong | new release v1.108.28 (2026-12-08) | 2026-12-07 |
| 4 | netbox-best-practices | product (netbox-community/netbox), docs | strong | new release v4.7.7 (2026-12-08) | 2026-12-07 |
| 5 | postgres-operator-best-practices | product (zalando/postgres-operator), docs | strong | 2 cited file(s) changed; 1 cited issue(s) closed | 2026-10-27 |
| 6 | vllm-benchmarking | product (vllm-project/vllm), docs | strong | 1 cited file(s) changed; 2 page(s) modified; 1 page(s) 404 | 2026-12-08 |
| 7 | nvidia-nixl | product (ai-dynamo/nixl), docs | strong | 7 cited file(s) changed; 1 page(s) modified | 2026-12-08 |
| 8 | sglang-hicache | product (sgl-project/sglang), docs | strong | 3 cited file(s) changed; 2 page(s) modified | 2026-12-07 |
| 9 | logging-operator | product (kube-logging/logging-operator), docs | strong | 2 cited file(s) changed; 2 page(s) modified | 2026-10-27 |
| 10 | vllm-caching | product (vllm-project/vllm), docs | strong | 2 cited file(s) changed; 3 page(s) modified | 2026-12-08 |
| 11 | helm | product (helm/helm), method, docs | strong | 1 cited file(s) changed; 1 page(s) modified | 2026-10-27 |
| 12 | aiperf | product (ai-dynamo/aiperf), docs | strong | 1 cited file(s) changed; 1 page(s) modified | 2026-12-07 |
| 13 | mimir-upgrade | product (grafana/mimir), docs | strong | 1 cited file(s) changed; 1 page(s) modified | 2026-12-07 |
| 14 | argo-cd-apps | product (argoproj/argo-cd), spec, docs | strong | 1 cited file(s) changed | 2026-12-07 |
| 15 | sglang-model-gateway | product (sgl-project/sglang), docs | strong | 1 cited file(s) changed | 2026-12-07 |
| 16 | openshell-best-practices | product (ai-openshell/openshell), docs | strong | 1 cited issue(s) closed | 2026-12-08 |
| 17 | k8s-components-checker | product (grafana/mimir), spec, docs | strong | 5 page(s) modified; 4 page(s) 404 | 2026-12-07 |
| 18 | vllm-nvidia-hardware | product (vllm-project/vllm), docs | strong | 2 page(s) modified; 1 page(s) 404 | 2026-12-08 |
| 19 | gpu-host-tuning | product (NVIDIA/nvbandwidth), docs | strong | 1 page(s) 404 | 2026-12-07 |
| 20 | jira-cli | product (ankitpokhrel/jira-cli), docs | strong | 1 page(s) 404 | 2026-12-07 |
| 21 | secure-boot-cert-rotation | product (harvester/harvester), spec, docs | strong | 1 page(s) 404 | 2026-12-07 |
| 22 | vllm-chat-templates | product (vllm-project/vllm), model, docs | strong | 1 page(s) 404 | 2026-12-08 |
| 23 | airgap-vetting | product (kyverno/kyverno), method, docs | strong | 1 page(s) 404 | 2026-12-09 |
| 24 | baml-expert | product (boundaryml/baml), docs | strong | 1 page(s) 404 | 2026-12-09 |
| 25 | nvidia-datacenter-bringup | product (NVIDIA/gpu-operator), docs | weak | 19 page(s) modified | 2026-10-27 |
| 26 | keycloak-iam | product (keycloak/keycloak), docs | weak | 22 page(s) modified | 2026-12-07 |
| 27 | openshift-app | docs | weak | 7 page(s) modified | 2026-12-07 |
| 28 | open-webui-valkey-websocket | docs | weak | 6 page(s) modified | 2026-12-07 |
| 29 | rancher-upgrade | product (rancher/rancher), docs | weak | 2 page(s) modified | 2026-12-07 |
| 30 | postgres-operator-cloudnative-pg-migration | product (cloudnative-pg/cloudnative-pg), docs | weak | 2 page(s) modified | 2026-12-08 |
| 31 | keda | product (kedacore/keda), docs | weak | 1 page(s) modified | 2026-12-07 |
| 32 | responses-api | product (sgl-project/sglang), spec, docs | weak | 1 page(s) modified | 2026-12-07 |
| 33 | ubuntu-netplan | product (canonical/netplan), docs | weak | 1 page(s) modified | 2026-12-07 |
| 34 | lmcache-mp | product (LMCache/LMCache), docs | weak | 1 page(s) modified | 2026-12-08 |
| 35 | vllm-performance-tuning | product (vllm-project/vllm), docs | weak | 1 page(s) modified | 2026-12-08 |
| 36 | vllm-quantization | product (vllm-project/vllm), docs | weak | 1 page(s) modified | 2026-12-08 |
| 37 | jira-confluence-mcp | product (sooperset/mcp-atlassian), docs | none | — | 2026-10-27 |
| 38 | analytical-troubleshooting | method, docs | none | — | 2026-12-07 |
| 39 | ansible-idrac-9-10 | product (dell/dellemc-openmanage-ansible-modules), docs | none | — | 2026-12-07 |
| 40 | confluence-best-practices | method, docs | none | — | 2026-12-07 |
| 41 | gitlab-best-practices | docs | none | — | 2026-12-07 |
| 42 | harvester-upgrade | docs | none | — | 2026-12-07 |
| 43 | open-webui-embeddings | product (open-webui/open-webui), docs | none | — | 2026-12-07 |
| 44 | patch | method, docs | none | — | 2026-12-07 |
| 45 | snmp-exporter | product (mrlhansen/idrac_exporter), docs | none | — | 2026-12-07 |
| 46 | traefik-hardening | product (traefik/traefik), docs | none | — | 2026-12-07 |
| 47 | ubuntu-autoinstall | product (canonical/subiquity), docs | none | — | 2026-12-07 |
| 48 | ubuntu-cloud-init | product (canonical/cloud-init), docs | none | — | 2026-12-07 |
| 49 | llm-d-best-practices | product (llm-d/llm-d-router), docs | none | — | 2026-12-08 |
| 50 | vllm-configuration | product (vllm-project/vllm), docs | none | — | 2026-12-08 |
| 51 | vllm-deployment | product (vllm-project/vllm), docs | none | — | 2026-12-08 |
| 52 | vllm-gemma-4-31b | product (vllm-project/vllm), docs | none | — | 2026-12-08 |
| 53 | vllm-input-modalities | product (vllm-project/vllm), docs | none | — | 2026-12-08 |
| 54 | vllm-observability | product (vllm-project/vllm), docs | none | — | 2026-12-08 |
| 55 | vllm-reasoning-parsers | product (vllm-project/vllm), docs | none | — | 2026-12-08 |
| 56 | vllm-speculative-decoding | product (vllm-project/vllm), docs | none | — | 2026-12-08 |
| 57 | vllm-tool-parsers | product (vllm-project/vllm), docs | none | — | 2026-12-08 |
| 58 | autoresearch | method, model, docs | none | — | 2026-12-09 |
| 59 | ceph-performance | docs | none | — | 2026-12-09 |
| 60 | ceph-s3 | product (rook/rook), docs | none | — | 2026-12-09 |
| 61 | ceph-troubleshooting | docs | none | — | 2026-12-09 |
| 62 | chat-completions-api | product (vllm-project/vllm), spec, docs | none | — | 2026-12-09 |
| 63 | jinja-expert | product (huggingface/transformers), docs | none | — | 2026-12-09 |
| 64 | jira-best-practices | product (sooperset/mcp-atlassian), method, docs | none | — | 2026-12-09 |
| 65 | litellm-api | docs | none | — | 2026-12-09 |
| 66 | makefile-best-practices | method, docs | none | — | 2026-12-09 |
| 67 | opencode-ci-harness | product (anomalyco/opencode), model, docs | none | — | 2026-12-09 |
| 68 | open-webui-api | docs | none | — | 2026-12-09 |
| 69 | otel-collector-best-practices | product (open-telemetry/opentelemetry-collector), spec, docs | none | — | 2026-12-09 |
| 70 | prometheus-mimir-grafana | product (grafana/mcp-grafana), spec, docs | none | — | 2026-12-09 |
| 71 | rancher-logging-exit | product (kube-logging/logging-operator), docs | none | — | 2026-12-09 |
| 72 | redis-to-valkey | product (valkey-io/valkey), docs | none | — | 2026-12-09 |
| 73 | rook-ceph-best-practices | product (rook/rook), docs | none | — | 2026-12-09 |
| 74 | skill-improver | method, model, docs | none | — | 2026-12-09 |
| 75 | threat-model | method, docs | none | — | 2026-12-09 |
| 76 | transformers-config-tokenizers-expert | product (huggingface/transformers), model, docs | none | — | 2026-12-09 |
| 77 | triage | method, docs | none | — | 2026-12-09 |
| 78 | vllm-omni | product (vllm-project/vllm-omni), docs | none | — | 2026-12-09 |
| 79 | vuln-scan | method, docs | none | — | 2026-12-09 |
