#!/usr/bin/env python3
"""Regenerate Claude Code plugin marketplace manifest.

Writes only .claude-plugin/marketplace.json at repo root. Each plugin
entry uses strict: false so the marketplace row is the full plugin
definition — no per-skill plugin.json files needed or emitted.

Plugins are either grouped (multiple skills bundled under one plugin
name via GROUPS) or standalone (one plugin per leftover skill dir
under .claude/skills/).

Version scheme: 0.YYYYMMDD.N where
- YYYYMMDD = UTC date of the last commit touching any member skill dir
  (today while the dir has pending uncommitted changes — the version this
  commit will carry)
- N = unique commit count touching any member skill dir, plus 1 while the
  dir has changes STAGED, so the predicted bump is stable across the
  stage/commit dance and the pre-commit hook converges.
.claude-plugin/ subtree is excluded from pathspec so regenerations don't
self-bump.

Two modes:
- Default (manual / CI): writes the manifest and git-adds it.
- Check-only (`--check`, or automatically when PRE_COMMIT=1): compares and
  exits 1 with the command to run. Never writes, never stages.

Check-only under pre-commit is not a style choice, it prevents data loss.
pre-commit stashes unstaged changes before running hooks; if a hook then
modifies a tracked file, restoring that stash can conflict, and pre-commit
resolves the conflict by discarding the whole stash ("Rolling back fixes").
The blast radius is every unstaged file in the repo, not just this manifest.
A hook that writes nothing can never trigger that path.
"""

import datetime
import fnmatch
import json
import os
import pathlib
import re
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / ".claude" / "skills"
MARKETPLACE_FILE = REPO_ROOT / ".claude-plugin" / "marketplace.json"

MARKETPLACE_NAME = "air-gapped-marketplace"
OWNER_NAME = "air-gapped"
AUTHOR_NAME = "Jörgen"
LICENSE = "MIT"
MARKETPLACE_DESC = (
    "Reference skills for vLLM, Kubernetes, observability, agent "
    "workflows, and developer tooling. Grouped suites."
)
TAGLINE_CAP = 200

# Group definitions. Each group becomes one plugin bundling multiple
# skills. A group matches skills via `glob` (fnmatch on dir name) or
# `members` (explicit dir-name list). Skills matching no group become
# standalone plugins.
#
# `members` ORDER IS SIGNIFICANT: it is the order the skills appear in
# marketplace.json and in the README table (see member_rank). Suites that
# model a workflow rely on it — defending-code reads threat-model ->
# vuln-scan -> triage -> patch, inference-host is bring-up-then-tune. Add a
# new member at its right position, not at the end. `glob` groups have no
# authored order and stay alphabetical.
GROUPS: dict[str, dict] = {
    "bitnami-exit": {
        # Migrations off dead-ended Bitnami charts/images after the
        # Broadcom lockdown. One skill per replacement target; more
        # siblings planned (postgresql, keycloak, minio, ...).
        "members": ["redis-to-valkey"],
        "description": (
            "Bitnami-exit suite — migrate off dead-ended Bitnami "
            "charts/images. First member: redis-to-valkey (Sentinel HA "
            "migration to Valkey: the RDB-version wall, RedisShake/"
            "rdb-cli logical replay, chart selection and values "
            "translation, consumer-app reconnection, air-gap mirroring, "
            "Argo CD source rewiring away from charts.bitnami.com)."
        ),
        "category": "kubernetes",
        "tags": [
            "bitnami",
            "valkey",
            "redis",
            "helm",
            "migration",
            "sentinel",
            "air-gap",
            "argocd",
            "kubernetes",
        ],
    },
    "inference-apis": {
        # The three open LLM serving protocols documented as third-party
        # compatibility surfaces: OpenAI Chat Completions (+ legacy
        # completions), OpenAI Responses, Anthropic Messages. The skills
        # cross-reference each other, so they ship as one suite.
        "members": ["chat-completions-api", "responses-api", "messages-api"],
        "description": (
            "Inference-API compatibility suite — the three open LLM "
            "serving protocols as third-party surfaces: OpenAI Chat "
            "Completions + legacy /v1/completions (7 local servers, "
            "gateways, 10 cloud compat endpoints, reasoning-field schism, "
            "client wire behavior), OpenAI Responses (spec, streaming "
            "events, store/previous_response_id semantics, translation), "
            "and Anthropic Messages (7 native server implementations, "
            "thinking-signature seam, stop_reason divergences, Claude "
            "Code/opencode integration). Source-examined at pinned "
            "commits with live-verification logs."
        ),
        "category": "inference",
        "tags": [
            "chat-completions",
            "responses-api",
            "anthropic-messages",
            "openai-compatible",
            "vllm",
            "sglang",
            "llama-cpp",
            "ollama",
            "litellm",
            "claude-code",
            "opencode",
        ],
    },
    "inference-cache": {
        # Engine-agnostic KV-cache + transport siblings: separate-pod
        # LMCache MP server and NIXL transport used by Dynamo/vLLM/
        # SGLang. SGLang-side caching (HiCache) lives in the `sglang`
        # suite. vllm-caching stays in the `vllm` suite.
        "members": ["lmcache-mp", "nvidia-nixl"],
        "description": (
            "Inference KV-cache and transport suite — LMCache multiprocess "
            "(MP) standalone-server mode (DaemonSet + Deployment K8s "
            "pattern, ZMQ connector, L1 + L2 NIXL/POSIX/GDS/HF3FS/fs/s3/"
            "mooncake adapters) and NVIDIA NIXL transfer library "
            "(UCX/GDS/Mooncake/libfabric/HF3FS/S3 plugins, agent API, "
            "telemetry) used by Dynamo/vLLM/SGLang. Pairs with the "
            "vllm-caching skill in the `vllm` suite and sglang-hicache "
            "in the `sglang` suite."
        ),
        "category": "inference",
        "tags": [
            "kv-cache",
            "lmcache",
            "nixl",
            "vllm",
            "sglang",
            "dynamo",
            "offload",
            "prefix-caching",
            "disaggregated-prefill",
            "kubernetes",
        ],
    },
    "inference-host": {
        # Host-level (below-the-framework) bring-up + tuning suite.
        # Sits beneath any inference engine (vLLM, sglang, TensorRT-
        # LLM) — about the Linux/GPU host, not the framework. Two
        # phases: nvidia-datacenter-bringup gets the host from a
        # clean OS install to a usable driver state; gpu-host-tuning
        # tunes the working host. Room for future siblings: NIC/
        # fabric tuning, NUMA pinning, IRQ affinity, BIOS audit.
        "members": ["nvidia-datacenter-bringup", "gpu-host-tuning"],
        "description": (
            "Inference host bring-up + tuning suite — Linux/GPU "
            "bare-metal host work that sits beneath any inference "
            "framework (vLLM, sglang, TensorRT-LLM). Two phases. "
            "Bring-up (nvidia-datacenter-bringup): Ubuntu 24.04 LTS "
            "from clean OS to gpu-operator cuda-validator passing — "
            "B300/B200/H100/A100/L40S/L4 driver + fabricmanager + "
            "NVLSM + DOCA-OFED install order, NVIDIA CUDA repo + DOCA "
            "repo + air-gap mirror, MOK + DKMS sign-on-build under "
            "Secure Boot, Dell PowerEdge XE9780/XE9785 baseboard "
            "firmware via iDRAC Redfish DellOemChassis.ExtendedReset, "
            "gpu-operator pre-installed-driver-mode integration. "
            "Tuning (gpu-host-tuning): read-only snapshot of CPU "
            "power state, C-states, NUMA topology, PCIe link state, "
            "GPU settings, kernel boot params, sysctl, ulimits, IRQ "
            "affinity, container runtime; optional pinned-host↔GPU "
            "memcpy bench (torch + numactl); per-lever cheat-sheets "
            "to flip settings (governor, EPP, cpuidle, persistence, "
            "ECC, hugepages, intel_iommu, NCCL env, tuned-adm "
            "profiles, BIOS guidance for Dell XE / SMC / HPE). "
            "Surfaces config gaps that bottleneck LMCache CPU-tier "
            "throughput, KV offload, NCCL bandwidth, prefix-cache "
            "rebuild."
        ),
        "category": "inference",
        "tags": [
            "gpu",
            "host-tuning",
            "nvidia",
            "hgx",
            "dgx",
            "b300",
            "blackwell",
            "fabricmanager",
            "nvlsm",
            "doca-ofed",
            "secure-boot",
            "mok",
            "dkms",
            "ubuntu-24.04",
            "air-gap",
            "dell-poweredge",
            "idrac",
            "numa",
            "pcie",
            "bios",
            "nccl",
            "tuned-adm",
            "performance",
            "bare-metal",
        ],
    },
    "sglang": {
        # SGLang operator suite — SGLang-side reference for HiCache
        # (hierarchical KV cache) and the Model Gateway (Rust router
        # fronting vLLM/SGLang workers on K8s). Mirrors the `vllm`
        # suite pattern.
        "members": ["sglang-hicache", "shepherd-model-gateway"],
        "description": (
            "SGLang operator reference suite — HiCache (three-tier "
            "hierarchical prefix cache: GPU HBM → host DRAM → "
            "distributed L3 via Mooncake/3FS/NIXL/AIBrix/EIC/SiMM/"
            "file/LMCache) and the SGLang Model Gateway "
            "(`sgl-model-gateway`, formerly `sgl-router`) — Rust "
            "router fronting vLLM/SGLang inference workers on "
            "Kubernetes with cache-aware/prefix-hash/consistent-hash "
            "routing, K8s label-selector service discovery, "
            "PD-disaggregation, and `--enable-mesh` CRDT sync between "
            "gateway replicas. Pairs with the `vllm` suite for vLLM-"
            "side reference and `inference-cache` for engine-agnostic "
            "KV-cache transport."
        ),
        "category": "inference",
        "tags": [
            "sglang",
            "llm",
            "inference",
            "kubernetes",
            "router",
            "model-gateway",
            "kv-cache",
            "hicache",
            "cache-aware",
            "prefix-caching",
        ],
    },
    "vllm": {
        "glob": "vllm-*",
        # Not vllm-* by name, but it is the HuggingFace snapshot preflight
        # vLLM and sglang read (config, tokenizer, chat template).
        "members": ["transformers-config-tokenizers-expert"],
        "description": (
            "vLLM operator reference suite — deployment, configuration, "
            "quantization, caching, KV, tool parsers, reasoning parsers, "
            "chat templates, benchmarking, performance tuning, "
            "observability, omni, input modalities, speculative decoding, "
            "NVIDIA hardware, a Gemma 4 31B operating-point serve recipe, and "
            "HuggingFace transformers config/tokenizer preflight."
        ),
        "category": "inference",
        "tags": [
            "vllm",
            "llm",
            "inference",
            "kubernetes",
            "nvidia",
            "gpu",
            "quantization",
            "kv-cache",
        ],
    },
    "k8s": {
        "members": [
            "argo-cd-apps",
            "helm",
            "k8s-components-checker",
            "keda",
            "keycloak-iam",
            "openshift-app",
            "postgres-operator-cloudnative-pg-migration",
            "rancher-upgrade",
            "traefik-hardening",
        ],
        "description": (
            "Kubernetes suite — Argo CD application authoring (GitOps "
            "Application/ApplicationSet manifests, sync policies, "
            "AppProjects), Helm chart authoring, KEDA event-driven "
            "autoscaling, Keycloak IAM (Operator + CRDs, realm/client "
            "configuration, OIDC/SAML integration, security hardening), "
            "OpenShift application packaging, and k8s-components-checker "
            "(cross-component compatibility registry for RKE2 community "
            "stacks — kubectl/helm/pluto cluster survey, structured "
            "verdict + pre-upgrade report wrapper, skill-improver freshen "
            "and operator floor-override flows; covers 19 components: "
            "RKE2, Rancher, Harvester, Cilium, Tetragon, cert-manager, Kyverno, "
            "KEDA, Argo CD, Harbor, Traefik, Rook, Ceph, OpenEBS, GitLab, "
            "ECK, Zalando postgres-operator, Grafana Mimir, NVIDIA GPU "
            "Operator), plus rancher-upgrade — community Rancher fleet "
            "upgrade methodology (KDM downstream support matrix, "
            "CAPI→Turtles migration, Fleet, air-gapped upgrade procedure, "
            "per-minor 2.11→2.14 runbook), companion to k8s-components-checker. "
            "Harvester HCI upgrades live in the separate `harvester` suite. "
            "Also traefik-hardening — cap abusive/unwanted traffic at a Traefik "
            "2.x/3.x ingress (per-identity rate + concurrency limiting, IPAllowList, "
            "buffering, middleware chaining, JWT-claim/header keying, air-gapped "
            "plugin loading, detection/response) on the principle of capping "
            "per-identity resource use rather than trying to classify good vs bad clients. "
            "Also postgres-operator-cloudnative-pg-migration — migrate PostgreSQL "
            "clusters off the Zalando postgres-operator (Spilo/Patroni) onto "
            "CloudNativePG: the glibc/collation and WAL-G↔Barman walls, three "
            "migration paths (logical replication default), full acid.zalan.do→"
            "Cluster manifest field map, barman-cloud plugin backup re-plumbing, "
            "consumer cutover, air-gap mirroring."
        ),
        "category": "kubernetes",
        "tags": [
            "kubernetes",
            "argo-cd",
            "argocd",
            "gitops",
            "applicationset",
            "helm",
            "keda",
            "keycloak",
            "iam",
            "oidc",
            "saml",
            "postgresql",
            "cloudnative-pg",
            "postgres-operator",
            "openshift",
            "autoscaling",
            "ocp",
            "rke2",
            "rancher",
            "harvester",
            "rook",
            "ceph",
            "cilium",
            "cert-manager",
            "compatibility",
            "upgrade-planning",
            "version-skew",
            "drift-review",
            "pluto",
            "traefik",
            "ingress",
            "hardening",
            "rate-limiting",
            "middleware",
            "abuse-mitigation",
        ],
    },
    "ceph": {
        # Rook-managed Ceph. Order is operate-then-diagnose-then-tune,
        # with RGW last.
        "members": [
            "rook-ceph-best-practices",
            "ceph-troubleshooting",
            "ceph-performance",
            "ceph-s3",
        ],
        "description": (
            "Rook-managed Ceph suite — Rook/Ceph upgrade order and version "
            "gates, the CVE-2025-30156 AES256K CephX key rotation, the "
            "Rook v1.20 ceph-csi-operator move; troubleshooting (mClock-"
            "locked recovery, PG states, OSD OOM sizing, restore-quorum, "
            "OSD removal, stuck RBD PVCs); performance (mClock NVMe "
            "capacity trap, memory sizing, PG autoscaler, networking, "
            "Tentacle Fast EC, krbd vs rbd-nbd); and RGW/S3 (SigV4 "
            "hardening fallout, AWS SDK checksums, sharding, Rook object "
            "CRDs). Squid 19.2 and Tentacle 20.2."
        ),
        "category": "infrastructure",
        "tags": [
            "ceph",
            "rook",
            "kubernetes",
            "storage",
            "rgw",
            "s3",
            "ceph-csi",
            "cephx",
        ],
    },
    "harvester": {
        # Harvester HCI operator suite. Room for siblings: networking
        # (cluster-network / VLAN / storage-network), storage (Longhorn /
        # 3rd-party CSI), VM + template management, backup/DR, GPU
        # passthrough / vGPU, guest-cluster (CCM/CSI) integration.
        "members": ["harvester-upgrade"],
        "description": (
            "Harvester HCI operator suite — controlled, community-edition "
            "Harvester upgrades off an EOL line up to latest stable: the "
            "no-skip minor ladder (1.5→1.6→1.7→1.8 carrying embedded RKE2 / "
            "KubeVirt / Longhorn / SLE-Micro together), external-Rancher + "
            "Harvester UI-extension pairing and ordering, air-gapped version "
            "detection, controlling the node-by-node upgrade flow (serial "
            "interlock, the v1.7+ pause-map, and the PodDisruptionBudget + "
            "VMI-readinessProbe native gate for 1.5/1.6), keeping VM-hosted "
            "self-managed RKE2 control planes quorate via anti-affinity spread "
            "and live-migration-vs-clean-shutdown tradeoffs (busy-etcd "
            "non-convergence, auto-converge, dedicated migration network), "
            "per-hop breaking changes (wicked→NetworkManager, Intel NIC "
            "rename, DHCP churn), the enforced pre-flight health gates, and "
            "the no-downgrade backup/rollback reality. Companion to the k8s "
            "suite's k8s-components-checker (Harvester↔Rancher↔RKE2 pairing "
            "registry) and rancher-upgrade (the external Rancher's own chain)."
        ),
        "category": "virtualization",
        "tags": [
            "harvester",
            "hci",
            "kubevirt",
            "rke2",
            "rancher",
            "longhorn",
            "live-migration",
            "etcd",
            "upgrade-planning",
            "air-gap",
            "kubernetes",
            "virtualization",
        ],
    },
    "agent": {
        "members": ["autoresearch", "skill-improver"],
        # Custom agent definitions shipped with the plugin (installed as
        # `agent:<name>`). Version bumps still track member SKILL dirs only,
        # so bump an agent file together with a member-skill edit.
        "agents": [
            "./.claude/agents/blind-scorer.md",
            "./.claude/agents/deep-researcher.md",
            "./.claude/agents/web-searcher.md",
        ],
        "description": (
            "Agent workflow suite — Karpathy-pattern autoresearch "
            "(hill-climbing, multi-agent research) and skill-improver "
            "(Claude Code skill optimization loop)."
        ),
        "category": "ai-workflow",
        "tags": [
            "autoresearch",
            "agents",
            "claude-code",
            "skills",
            "hill-climbing",
            "optimization",
        ],
    },
    "dell": {
        # Dell hardware operator suite — iDRAC BMC automation and
        # PowerEdge server tooling. Room for siblings: iDRAC RACADM,
        # PowerEdge BIOS attribute reference, OpenManage Enterprise,
        # Dell DUP catalog tooling, Dell Repository Manager, etc.
        "members": ["ansible-idrac-9-10"],
        "description": (
            "Dell hardware suite — Ansible automation against Dell "
            "PowerEdge iDRAC 9 (14G–16G) and iDRAC 10 (17G) BMCs via "
            "the `dellemc.openmanage` collection. Covers the iDRAC 10 "
            "/ iDRAC 9 ≥ 7.30.10.50 `BasicAuthState: Unadvertised` "
            "default that silently 401s `ansible.builtin.uri`, the "
            "canonical `idrac_session` + `x_auth_token` lifecycle, "
            "iDRAC 10 attribute registry deltas (renamed groups, "
            "deprecated `vFlashSD*`/`Telemetry*`/`GroupManager`, the "
            "BIOS→`System.ServerPwr.*` move), iDRAC 9-only modules to "
            "avoid on 17G, WS-MAN removal on 17G, and the upstream "
            "bug catalog. Room for sibling skills covering RACADM, "
            "OpenManage Enterprise, DUP catalogs, and PowerEdge BIOS "
            "tuning."
        ),
        "category": "infrastructure",
        "tags": [
            "dell",
            "poweredge",
            "idrac",
            "idrac9",
            "idrac10",
            "17g",
            "bmc",
            "redfish",
            "racadm",
            "ansible",
            "dellemc-openmanage",
        ],
    },
    "ubuntu": {
        # Ubuntu Server provisioning suite — the three layers of an
        # unattended on-premise / air-gapped Ubuntu Server bring-up that
        # cross-reference each other: autoinstall (Subiquity installer
        # schema) carries a netplan v2 `network:` block and a cloud-config
        # `user-data:` block, so the three skills are authored as siblings.
        # Room for siblings: MAAS, PXE/iPXE netboot, custom-ISO build
        # tooling, apt-mirror / local-repo construction.
        "members": [
            "ubuntu-autoinstall",
            "ubuntu-cloud-init",
            "ubuntu-netplan",
        ],
        "description": (
            "Ubuntu Server provisioning suite — the three configuration "
            "layers of an unattended on-premise / air-gapped Ubuntu "
            "Server LTS 24.04 / 26.04 bring-up: ubuntu-autoinstall (the "
            "Subiquity `autoinstall:` v1 schema — identity, storage "
            "LVM/ZFS/RAID/encryption, apt mirror + proxy + offline "
            "fallback, early/late-commands, NoCloud zero-touch delivery), "
            "ubuntu-cloud-init (NoCloud-datasource `#cloud-config` "
            "user-data — users, ssh, write_files, runcmd, local apt "
            "mirrors, internal-CA ca_certs, seed ISO / SMBIOS serial / "
            "`ds=nocloud` cmdline, boot stages, `datasource_list` "
            "pinning), and ubuntu-netplan (the `/etc/netplan/*.yaml` v2 "
            "network substrate both share — static addressing, bonds, "
            "bridges, VLANs, VRFs, policy routing, predictable interface "
            "naming, systemd-networkd renderer). The installer's "
            "`network:` block is netplan and its `user-data:` block is "
            "cloud-config, so the three are designed to be used together."
        ),
        "category": "infrastructure",
        "tags": [
            "ubuntu",
            "ubuntu-server",
            "autoinstall",
            "subiquity",
            "cloud-init",
            "nocloud",
            "netplan",
            "systemd-networkd",
            "unattended-install",
            "air-gap",
            "provisioning",
            "24.04",
            "26.04",
        ],
    },
    "dev": {
        "members": [
            "baml-expert",
            "jinja-expert",
            "makefile-best-practices",
        ],
        "description": (
            "Developer tooling suite — BAML (typed LLM functions), Jinja2 "
            "templates (HuggingFace chat templates, Ansible), GNU Make "
            "best practices."
        ),
        "category": "developer-tools",
        "tags": [
            "baml",
            "jinja",
            "makefile",
            "gnu-make",
            "chat-templates",
            "huggingface",
            "ansible",
            "typed-prompts",
        ],
    },
    "jira": {
        # Atlassian Jira CLI suite — terminal-driven Jira via
        # ankitpokhrel/jira-cli. Instance-agnostic (Cloud + on-prem/DC),
        # no account-specific content. Room for siblings: a Confluence
        # CLI, Jira REST/automation helpers, JSM-specific workflows.
        "members": ["jira-cli"],
        "description": (
            "Jira suite — drive Atlassian Jira from the terminal with "
            "`jira` (ankitpokhrel/jira-cli, v1.7.0) against ANY Jira (Cloud "
            "or on-premise/Data Center). Covers the full command surface "
            "(issue / epic / sprint / board / project / release), the "
            "non-interactive automation contract (`--no-input` + "
            "`--plain`/`--raw`/`--csv` for agent-safe, parseable runs), JQL "
            "filtering and the date/negation idioms, GitHub- and "
            "Jira-flavored markdown → Atlassian Document Format (ADF) "
            "conversion and its lossy edges, authentication for every "
            "backend (Cloud API token, on-prem basic, PAT/bearer, mTLS), "
            "and live-discovery of instance-specific values (project keys, "
            "issue types, statuses, priorities, resolutions, link types, "
            "custom field IDs) instead of hardcoding them. Instance-agnostic "
            "— no account-specific content."
        ),
        "category": "developer-tools",
        "tags": [
            "jira",
            "atlassian",
            "jira-cli",
            "cli",
            "issue-tracking",
            "jql",
            "adf",
            "agile",
            "sprint",
            "automation",
            "cloud",
            "data-center",
        ],
    },
    "observability": {
        # The metrics half (querying + upgrading Grafana Mimir, plus SNMP
        # hardware collection via snmp_exporter) and the logs half
        # (configuring the kube-logging logging-operator + exiting the
        # frozen Rancher-bundled chart), plus the OpenTelemetry Collector that
        # ships all three signals. Paired skills route to each other.
        "members": [
            "prometheus-mimir-grafana",
            "mimir-upgrade",
            "snmp-exporter",
            "logging-operator",
            "rancher-logging-exit",
            "otel-collector-best-practices",
        ],
        "description": (
            "Observability suite — metrics: Prometheus, Grafana Mimir, and "
            "Grafana reference for agents querying metrics, writing PromQL, "
            "building and fixing dashboards, and reasoning about SLOs, "
            "KPIs, and burn-rate alerting, plus the community, air-gapped "
            "mimir-distributed Helm upgrade methodology (chart↔app co-pinned "
            "ladder, the classic-vs-ingest-storage/Kafka decision, the "
            "nginx→gateway rename that silently moves the proxy's DNS name, "
            "rollout-operator sequencing and abort levers, per-hop "
            "verification, and air-gap image/CRD/egress staging); and logs: "
            "the kube-logging logging-operator (16-CRD Fluent Bit→fluentd/"
            "syslog-ng pipeline, JSON/CRI parsing, routing, buffers, upgrade "
            "floor 6.7.0) plus rancher-logging-exit — the air-gap-first "
            "migration off Rancher's frozen bundled rancher-logging chart "
            "(CVE-2026-54680, release-secret cutover, CR compatibility); "
            "and hardware metrics: snmp-exporter — Prometheus snmp_exporter "
            "v0.30.x best practices (generator.yml module curation, the "
            "never-walk-a-whole-enterprise-subtree rule, SNMPv2c/v3 auth, "
            "timeout math, Kubernetes Probe/ScrapeConfig deployment, local "
            "docker testing, worked device references for Dell iDRAC 9/10, "
            "Cisco CBS/Catalyst, NVIDIA/Mellanox Onyx, Ubiquiti UniFi); "
            "and collection: otel-collector-best-practices — OpenTelemetry "
            "Collector configs, Helm chart and operator deployments, exporter "
            "queues and data-loss traps, OTTL, upgrades and supply chain."
        ),
        "category": "observability",
        "tags": [
            "prometheus",
            "mimir",
            "grafana",
            "promql",
            "observability",
            "metrics",
            "logging",
            "logging-operator",
            "fluentd",
            "fluent-bit",
            "rancher",
            "snmp",
            "snmp-exporter",
            "opentelemetry",
            "otel-collector",
            "network-monitoring",
            "slo",
            "sre",
            "upgrade",
            "helm",
            "air-gap",
        ],
    },
    "litellm": {
        # LiteLLM proxy operator suite. Sibling of open-webui (which
        # fronts LiteLLM in our stacks) and inference-apis (the wire
        # protocols LiteLLM serves). Both skills are grounded in a
        # pinned source clone + issue-tracker sweep, not the docs —
        # LiteLLM's docs/OpenAPI lag the code badly in both areas.
        "members": ["litellm-valkey", "litellm-api"],
        "description": (
            "LiteLLM proxy operator suite — multi-pod Redis/Valkey "
            "coordination (the silent per-pod-fallback failure mode, the "
            "4-way coordination-Redis resolution order incl. the "
            "undocumented general_settings.coordination_redis block since "
            "v1.93.0, Sentinel/Cluster support matrix with fix versions, "
            "per-pod-vs-shared truth table with real staleness bounds, "
            "no-op documented knobs, open-issue catalog) and the "
            "management REST API (447-path control plane, ~63% "
            "undocumented; the four 'empty means unlimited' footguns, "
            "budget semantics traps, presence-sensitive updates that "
            "trigger spurious enterprise 403s, config-vs-DB precedence, "
            "recon-first protocol via GET /routes)."
        ),
        "category": "inference",
        "tags": [
            "litellm",
            "proxy",
            "valkey",
            "redis",
            "sentinel",
            "redis-cluster",
            "multi-pod",
            "kubernetes",
            "helm",
            "rate-limiting",
            "budgets",
            "spend-tracking",
            "rest-api",
            "key-management",
            "administration",
            "gitops",
        ],
    },
    "open-webui": {
        "members": [
            "open-webui-api",
            "open-webui-embeddings",
            "open-webui-valkey-websocket",
        ],
        "description": (
            "Open WebUI operator suite — REST API administration "
            "(v0.10.x: user/group lifecycle, model catalog GitOps via "
            "models/sync, config-as-code, SCIM, event webhooks, the "
            "0.10.0 access_control→access_grants break, auth traps), "
            "RAG pipeline wiring "
            "(HuggingFace embedding + reranker via LiteLLM in front of "
            "HuggingFace Text Embeddings Inference; exact wire shapes, "
            "LiteLLM ↔ TEI gotchas, TEI configuration cliffs, end-to-end "
            "production config; BGE-M3 + BGE-Reranker-v2-m3 worked "
            "examples) and multi-pod deployment with WebSockets + Valkey "
            "Sentinel at 1000+ user scale (the structural Socket.IO + "
            "Redis frame-amplification bug #23733 and the "
            "CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE mitigation, all "
            "multi-pod env vars, custom-model-icon perf history, helm "
            "chart gaps, full known-issues catalog with fix status)."
        ),
        "category": "ai-workflow",
        "tags": [
            "open-webui",
            "rest-api",
            "administration",
            "scim",
            "gitops",
            "rag",
            "embeddings",
            "reranker",
            "litellm",
            "tei",
            "huggingface",
            "bge-m3",
            "websocket",
            "valkey",
            "redis",
            "sentinel",
            "multi-pod",
            "kubernetes",
            "socket-io",
            "scaling",
        ],
    },
    "defending-code": {
        # Security find-and-fix loop — the static/interactive half of
        # anthropics/defending-code-reference-harness (Apache-2.0), genericised
        # to all vuln classes and decoupled from that repo's C/C++ ASAN
        # pipeline. threat-model -> vuln-scan -> triage -> patch, all
        # read/write-only (no target-code execution). The autonomous
        # execution harness itself is NOT bundled; vuln-scan/HARNESS.md points
        # at it. checkpoint.py is vendored per-skill (threat-model, triage,
        # patch).
        "members": ["threat-model", "vuln-scan", "triage", "patch"],
        # Subagent definitions for the fan-out phases (installed as
        # `defending-code:<name>`): review/score briefs and verifier/ranker/
        # author/reviewer instructions live in the agent bodies so every
        # spawn in a batch shares one cached system prompt and read-only
        # tools are enforced structurally.
        "agents": [
            "./.claude/agents/vuln-area-reviewer.md",
            "./.claude/agents/vuln-confidence-scorer.md",
            "./.claude/agents/triage-verifier.md",
            "./.claude/agents/triage-ranker.md",
            "./.claude/agents/patch-author.md",
            "./.claude/agents/patch-reviewer.md",
        ],
        "description": (
            "Security find-and-fix loop — adapted (Apache-2.0) from "
            "anthropics/defending-code-reference-harness and generalised to "
            "all vulnerability classes. Four read/write-only skills (no "
            "target-code execution): threat-model (bootstrap from "
            "code+CVEs+git-history, or interview an owner via Shostack's four "
            "questions, or both -> THREAT_MODEL.md), vuln-scan (static "
            "source review, parallel per-focus-area subagents -> "
            "VULN-FINDINGS.json), triage (adversarial N-vote verification, "
            "16 false-positive exclusion rules, root-cause dedup, "
            "impact-on-asset x exploitability severity with stated "
            "deployment conditions, owner routing, checkpoint/resume "
            "-> TRIAGE.json), and patch (root-cause candidate diffs + "
            "independent reviewer, fix-first priority for deployment-"
            "conditional dangerous primitives, never auto-applied -> "
            "PATCHES/). The "
            "autonomous C/C++ + AddressSanitizer execution pipeline this was "
            "extracted from is referenced, not bundled (vuln-scan/HARNESS.md)."
        ),
        "category": "security",
        "tags": [
            "security",
            "vulnerability",
            "threat-model",
            "vuln-scan",
            "triage",
            "patch",
            "sast",
            "static-analysis",
            "exploitability",
            "false-positive-reduction",
            "secure-code",
            "defending-code",
            "anthropic",
        ],
    },
}

# Per-skill overrides for standalone plugins (skills not matched by any
# GROUPS entry). Optional keys: `description` (used verbatim instead of the
# tagline() of the SKILL.md description — set this when the auto-tagline
# truncates badly, e.g. cuts at the first " — "), `category`, `tags`.
STANDALONE_META: dict[str, dict] = {
    "llm-d-best-practices": {
        "description": (
            "llm-d operations — deploy, configure, operate and upgrade the "
            "Kubernetes inference stack whose router (EPP) fronts vLLM and "
            "SGLang pods: scheduling profiles, approximate and precise "
            "prefix-cache routing with KV events, flow control (priority "
            "bands, fairness, per-flow bounds, Retry-After, admitters), P/D "
            "disaggregation, active-active EPP, hot reload, KEDA autoscaling, "
            "observability, air-gapped install, 1.0→1.1 upgrade, and routing "
            "tests on llm-d-inference-sim."
        ),
        "category": "inference",
        "tags": [
            "llm-d",
            "inference-gateway",
            "epp",
            "kubernetes",
            "vllm",
            "sglang",
            "prefix-cache",
            "kv-cache",
            "flow-control",
            "disaggregation",
            "keda",
        ],
    },
    "aiperf": {
        "description": (
            "NVIDIA AIPerf — vendor-neutral generative-AI inference "
            "benchmarking (the genai-perf successor): `aiperf profile` with "
            "concurrency / request-rate / fixed-schedule trace-replay / "
            "user-centric / multi-run-confidence load, 15 endpoint types and "
            "6 custom dataset formats, goodput SLOs, GPU + Prometheus "
            "telemetry, and the reasoning-token TTFT/TTFO split — benchmarks "
            "vLLM / SGLang / TensorRT-LLM / Dynamo / NIM / Triton / Ollama."
        ),
        "category": "inference",
        "tags": [
            "aiperf",
            "benchmarking",
            "genai-perf",
            "nvidia",
            "vllm",
            "sglang",
            "tensorrt-llm",
            "dynamo",
            "nim",
            "triton",
            "goodput",
            "telemetry",
        ],
    },
    "secure-boot-cert-rotation": {
        "description": (
            "Secure Boot certificate-rotation suite — triage and remediate "
            "the Microsoft Secure Boot 2011→2023 UEFI CA rotation (CAs "
            "expiring 2026) across Dell PowerEdge / iDRAC9 bare metal, "
            "Ubuntu/Linux servers, and Harvester HCI / KubeVirt guest VMs: "
            "the PK→KEK→db trust chain, per-platform fixes (iDRAC "
            "BIOS-staged keys applied on reboot, self-authenticating manual "
            "`db` append via the existing 2011 KEK, the Harvester OVMF "
            "v1.6.0 floor with ephemeral-vs-persistent NVRAM triage), and "
            "audit via mokutil / efi-readvar / racadm bioscert / Redfish."
        ),
        "category": "infrastructure",
        "tags": [
            "secure-boot",
            "uefi",
            "certificate-rotation",
            "microsoft-uefi-ca",
            "dell-poweredge",
            "idrac",
            "harvester",
            "ovmf",
            "mokutil",
            "dbx",
            "2026",
        ],
    },
}


def parse_frontmatter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return {}
    lines = m.group(1).splitlines()
    result: dict[str, str] = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        kv = re.match(r"^([A-Za-z][A-Za-z0-9_-]*):\s*(.*)$", line)
        if not kv:
            i += 1
            continue
        key, val = kv.group(1), kv.group(2).strip()
        if val in {">-", ">", "|-", "|"}:
            buf = []
            i += 1
            while i < len(lines) and (lines[i].startswith(" ") or lines[i] == ""):
                buf.append(lines[i].strip())
                i += 1
            result[key] = " ".join(b for b in buf if b)
        else:
            if (val.startswith('"') and val.endswith('"')) or (
                val.startswith("'") and val.endswith("'")
            ):
                val = val[1:-1]
            result[key] = val
            i += 1
    return result


def tagline(desc: str) -> str:
    desc = re.sub(r"\s+", " ", desc.strip())
    m = re.search(r"(\. |\? |! | — | - Triggers )", desc)
    if m:
        desc = desc[: m.start()].rstrip(" .")
    if len(desc) <= TAGLINE_CAP:
        return desc
    return desc[:TAGLINE_CAP].rsplit(" ", 1)[0] + "…"


def run_git(*args: str) -> str:
    r = subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        check=False,
    )
    return r.stdout


def _pathspec(
    skill_dirs: list[pathlib.Path], extra_files: list[pathlib.Path] = ()
) -> list[str]:
    """Pathspec covering the given skill dirs, excluding each
    `.claude-plugin/` subtree so generator runs don't self-bump, plus the
    plugin's other member files (its agents). Without the agent files, a
    commit that changes only an agent never bumps the version, and
    installed copies never update."""
    specs: list[str] = []
    for d in skill_dirs:
        rel = str(d.relative_to(REPO_ROOT))
        specs.append(rel)
        specs.append(f":(exclude){rel}/.claude-plugin")
    for f in extra_files:
        specs.append(str(f.relative_to(REPO_ROOT)))
    return specs


def commit_count(
    skill_dirs: list[pathlib.Path], extra_files: list[pathlib.Path] = ()
) -> int:
    out = run_git("log", "--oneline", "--", *_pathspec(skill_dirs, extra_files))
    return sum(1 for line in out.splitlines() if line.strip())


def last_commit_date(
    skill_dirs: list[pathlib.Path], extra_files: list[pathlib.Path] = ()
) -> str | None:
    out = run_git(
        "log",
        "-1",
        "--format=%cd",
        "--date=format-local:%Y%m%d",
        "--",
        *_pathspec(skill_dirs, extra_files),
    ).strip()
    return out or None


def dir_has_pending_changes(
    skill_dirs: list[pathlib.Path], extra_files: list[pathlib.Path] = ()
) -> bool:
    """True if any member skill dir has changes STAGED for commit.

    Index-based on purpose, and this is the opposite of what it used to be.
    Reading the working tree (`git status`) looks more thorough but is
    actively wrong here: pre-commit stashes unstaged changes before running
    hooks, so a working-tree read returns a different answer inside the hook
    than outside it. The version then flipped mid-commit, the manifest was
    rewritten, and the commit failed on "files were modified by this hook".

    The index is never touched by the stash and is exactly what the commit
    will contain, so it is both the stable input and the semantically
    correct one — the version this commit will carry.
    """
    out = run_git(
        "diff", "--cached", "--name-only", "--", *_pathspec(skill_dirs, extra_files)
    )
    return any(line.strip() for line in out.splitlines())


def today_utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d")


def version_for(
    skill_dirs: list[pathlib.Path], extra_files: list[pathlib.Path] = ()
) -> str:
    count = commit_count(skill_dirs, extra_files)
    date = last_commit_date(skill_dirs, extra_files) or today_utc()
    if dir_has_pending_changes(skill_dirs, extra_files):
        count += 1
        date = today_utc()
    if count == 0:
        count = 1
    return f"0.{date}.{count}"


def gather_skills() -> list[pathlib.Path]:
    return sorted(p.parent for p in SKILLS_DIR.glob("*/SKILL.md"))


def plugin_entry(
    name: str,
    description: str,
    skill_dirs: list[pathlib.Path],
    category: str | None,
    tags: list[str],
    agents: list[str] | None = None,
) -> dict:
    entry = {
        "name": name,
        "source": "./",
        "description": description,
        "version": version_for(
            skill_dirs, [REPO_ROOT / a.removeprefix("./") for a in agents or []]
        ),
        "author": {"name": AUTHOR_NAME},
        "license": LICENSE,
        "skills": ["./" + str(d.relative_to(REPO_ROOT)) for d in skill_dirs],
        "strict": False,
    }
    if agents:
        entry["agents"] = list(agents)
    if category:
        entry["category"] = category
    if tags:
        entry["tags"] = list(tags)
    return entry


def member_rank(gname: str, dir_name: str) -> int:
    """Position of a skill within its group's declared `members` list.

    An explicit `members` list is authored order, and for suites that model a
    pipeline that order carries meaning: `defending-code` is
    threat-model -> vuln-scan -> triage -> patch, and listing `patch` first
    because "p" sorts before "t" hides the one fact a reader most needs.
    Glob-matched groups have no authored order, so they fall through to the
    sentinel and stay alphabetical.
    """
    members = GROUPS.get(gname, {}).get("members") or []
    try:
        return members.index(dir_name)
    except ValueError:
        return len(members) + 1_000_000


def build_plugins() -> list[dict]:
    all_skills = gather_skills()

    group_members: dict[str, list[pathlib.Path]] = {g: [] for g in GROUPS}
    standalone: list[pathlib.Path] = []
    for skill_dir in all_skills:
        for gname, gcfg in GROUPS.items():
            glob = gcfg.get("glob")
            members = gcfg.get("members")
            if glob and fnmatch.fnmatch(skill_dir.name, glob):
                group_members[gname].append(skill_dir)
                break
            if members and skill_dir.name in members:
                group_members[gname].append(skill_dir)
                break
        else:
            standalone.append(skill_dir)

    plugins: list[dict] = []

    for gname in sorted(GROUPS):
        members = group_members[gname]
        if not members:
            continue
        members.sort(key=lambda d, g=gname: (member_rank(g, d.name), d.name))
        gcfg = GROUPS[gname]
        plugins.append(
            plugin_entry(
                name=gname,
                description=gcfg["description"],
                skill_dirs=members,
                category=gcfg.get("category"),
                tags=gcfg.get("tags", []),
                agents=gcfg.get("agents"),
            )
        )

    for skill_dir in standalone:
        fm = parse_frontmatter((skill_dir / "SKILL.md").read_text())
        meta = STANDALONE_META.get(skill_dir.name, {})
        plugins.append(
            plugin_entry(
                name=fm.get("name", skill_dir.name),
                description=meta.get("description")
                or tagline(fm.get("description", "")),
                skill_dirs=[skill_dir],
                category=meta.get("category"),
                tags=meta.get("tags", []),
            )
        )

    return plugins


def write_marketplace(plugins: list[dict], check_only: bool = False) -> bool:
    """Return True if the manifest on disk differs from what it should be.

    With check_only, report the difference without touching the file.
    """
    data = {
        "name": MARKETPLACE_NAME,
        "owner": {"name": OWNER_NAME},
        "metadata": {"description": MARKETPLACE_DESC},
        "plugins": plugins,
    }
    new = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if MARKETPLACE_FILE.exists() and MARKETPLACE_FILE.read_text() == new:
        return False
    if check_only:
        return True
    MARKETPLACE_FILE.parent.mkdir(parents=True, exist_ok=True)
    MARKETPLACE_FILE.write_text(new)
    return True


def remove_legacy_plugin_jsons() -> int:
    count = 0
    for pj in SKILLS_DIR.glob("*/.claude-plugin/plugin.json"):
        pj.unlink()
        parent = pj.parent
        try:
            parent.rmdir()
        except OSError:
            pass
        count += 1
    return count


def main() -> int:
    # Never mutate the tree from inside a pre-commit hook: pre-commit has
    # stashed the unstaged changes, and a hook that modifies a tracked file
    # can make restoring that stash conflict, at which point pre-commit
    # discards it. See the module docstring.
    check_only = "--check" in sys.argv or os.environ.get("PRE_COMMIT") == "1"

    plugins = build_plugins()
    if not plugins:
        print("error: no plugins", file=sys.stderr)
        return 2

    legacy = sorted(SKILLS_DIR.glob("*/.claude-plugin/plugin.json"))
    changed = write_marketplace(plugins, check_only=check_only)

    if check_only:
        if not changed and not legacy:
            return 0
        if changed:
            print("marketplace.json is out of date.")
        if legacy:
            print(f"{len(legacy)} legacy plugin.json file(s) need removing.")
        print(
            "\nRun this, then commit again:\n"
            "    python3 scripts/gen-plugin-manifests.py "
            "&& git add .claude-plugin/marketplace.json\n"
        )
        return 1

    removed = remove_legacy_plugin_jsons()
    if changed:
        run_git("add", "--", str(MARKETPLACE_FILE.relative_to(REPO_ROOT)))
    if removed:
        print(f"removed {removed} legacy plugin.json files")
    if changed:
        print(f"regenerated marketplace for {len(plugins)} plugins")
    return 0


if __name__ == "__main__":
    sys.exit(main())
