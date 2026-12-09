# Sources — logging-operator

Freshened: 2026-10-27 — every row probed. 6.9.0 (2026-09-17) is still the latest release; 6.8.0's four breaking changes and its gated `raw` Flow filter now sit in the agent-facing files, not only here.

Dated per-URL index backing this skill's factual claims. Freshen Mode probes each
row and stamps `Last verified` (and `Pinned` where applicable).

## Most recent freshen pass: 2026-07-22

Initial creation. Every row probed live 2026-07-22 (research pass: 9 agents over 2
rounds + local clones of kube-logging/logging-operator and kube-logging.github.io
at Oct-2025 snapshots, currency cross-checked via gh at tags/master), same day the
skill was authored.

## Primary sources

| Ref | URL | Grounds | Last verified | Pinned |
|---|---|---|---|---|
| releases | https://github.com/kube-logging/logging-operator/releases | timeline 4.0→**6.9.0** (2026-09-17, latest as of 2026-10-27; notes list no breaking section and no CRD change), breaking changes, component versions | 2026-10-27 | **6.8.0 carries four breaking changes** (now in `upgrades.md` timeline + big-jump step 6). The one that bites this skill: it ships Fluent Bit **5.1.0**, where a **duplicate parser name is now fatal** — a `customParsers` entry reusing a built-in name (`json`, `docker`, `cri`, `kube-custom`) **crash-loops the DaemonSet**, where 5.0 logged a warning and carried on. The operator's own generated parser does not collide. Rename the colliding parser before upgrading, or pin Fluent Bit to `5.0.5`. **Upstream states this is not in the Fluent Bit release notes** — they found it while testing the bump, so it is invisible to anyone reading only the dependency's changelog. The other three: sidecars older than custom-runner 1.0.0 no longer start (explicit `-metrics-port`), syslog-ng image-tag defaulting, and syslog-ng metrics-service overrides now actually applied. |
| GHSA-mjqf-28ph-426h | https://github.com/kube-logging/logging-operator/security/advisories/GHSA-mjqf-28ph-426h | CVE-2026-54680: CVSS 9.9, ≤6.5.2 affected, 6.6.0 hardened | 2026-10-27 | still the repo's only published advisory (security-advisories API, 2026-10-27) |
| output_types.go | https://github.com/kube-logging/logging-operator/blob/6.7.0/pkg/sdk/logging/api/v1beta1/output_types.go | 31 output fields | 2026-10-27 | tag 6.7.0; re-counted at 6.9.0 (32 json fields incl. `loggingRef`; 6.7.0→6.9.0 diff is cosmetic) |
| syslogng_output_types.go | https://github.com/kube-logging/logging-operator/blob/6.7.0/pkg/sdk/logging/api/v1beta1/syslogng_output_types.go | 17 syslog-ng output fields + driver names | 2026-10-27 | tag 6.7.0, re-counted at 6.9.0: 17 `syslog-ng:"dest-drv"` fields at both tags; the old "18" counted `loggingRef`, which the fluentd "31" excludes. |
| logging_types.go | https://github.com/kube-logging/logging-operator/blob/6.7.0/pkg/sdk/logging/api/v1beta1/logging_types.go | Logging spec keys, configCheck strategies (DryRun/StartWithTimeout, timeout 10), default images | 2026-10-27 | tag 6.7.0; 6.9.0 adds only `enableRawFluentdFilter`; default image constants read at 6.9.0 (fluent-bit 5.1.2, pause 3.10.2) |
| raw filter | https://github.com/kube-logging/logging-operator/blob/6.9.0/pkg/sdk/logging/model/filter/raw.go | `raw` Flow filter + `Logging.spec.enableRawFluentdFilter` gate (default false), upstream security warning (any Flow author → arbitrary code in the aggregator; disabling does not remove rendered config), `raw filter is disabled` problem text (`plugins/plugin.go`) | 2026-10-27 | tag 6.9.0; added in 6.8.0 (PRs #2274, #2289) |
| fluentd_types.go / fluentbit_types.go | https://github.com/kube-logging/logging-operator/tree/6.7.0/pkg/sdk/logging/api/v1beta1 | UID 100/101 defaults, 20Gi buffer PVC, Merge_Log default On, resources, no direct fluentbit outputs | 2026-10-27 | tag 6.7.0; 6.9.0 re-read: 20Gi, readiness 90%/5000 unchanged; additive fields only (`enableServiceLinks`, `configCheckPod`, `storage.backlog.flush_on_shutdown`) |
| fluentd image Dockerfile+Gemfiles | https://github.com/kube-logging/logging-operator/tree/6.7.0/images/fluentd | -base/-filters/-full variant contents; awsElasticsearch/logdna gems commented out; forked es+syslog gems | 2026-10-27 | tag 6.7.0; Gemfiles live in `filters/` and `outputs/` subdirs. At 6.9.0 `outputs/Gemfile` still comments out both gems; Dockerfile still `specific_install`s the kube-logging forks of syslog_rfc5424 and elasticsearch |
| chart | https://github.com/kube-logging/logging-operator/tree/6.7.0/charts/logging-operator | crds/ + logging-operator-crds subchart duality, `--skip-crds` guidance, kubeVersion ≥1.22, telemetry-controller conditional | 2026-10-27 | tag 6.7.0; at 6.9.0 Chart.yaml `kubeVersion: ">=1.22.0-0"`, README still pairs the subchart with `--skip-crds`, 16 CRD files (none added/removed since 6.7.0) |
| config/samples | https://github.com/kube-logging/logging-operator/tree/6.7.0/config/samples | containerd-merge-log CRI workaround, all-to-file, syslog-ng-otlp, configcheck-timeout | 2026-10-27 | tag 6.7.0 |
| buffer.go / fluentd statefulset.go | https://github.com/kube-logging/logging-operator/blob/master/pkg/sdk/logging/model/output/buffer.go , …/pkg/resources/fluentd/statefulset.go | per-Output buffer path `/buffers/<output-id>.*.buffer`; readiness buffer script counts every `*.buffer` under the buffer path (orphaned chunks of a removed Output still count) | 2026-12-09 | master bfcea64f (2026-12-08), after 6.9.0 |
| LoggingRoute doc | https://kube-logging.dev/docs/configuration/loggingroute/ | targets may be fluentd or syslog-ng Loggings (example pairs one of each), filtered by each target's watchNamespaces; grounds the two-mode split in SKILL.md; `pkg/resources/fluentbit/tenants.go` renders a syslog-ng target | 2026-12-09 | — |
| syslogng_flow_types.go / flow_types.go | https://github.com/kube-logging/logging-operator/tree/master/pkg/sdk/logging/api/v1beta1 | Flow `match` is a list of select/exclude; SyslogNGFlow `match` is one expression tree — no CR converts between modes | 2026-12-09 | master bfcea64f |
| design docs | https://github.com/kube-logging/logging-operator/tree/master/docs (multi-tenancy, logging-route, fluentbit-flow-control, volume-drainer, scaling, multi-worker) | isolation ladder, LoggingRoute, backpressure chain, drainer, HPA-replicas rule | 2026-10-27 | — |
| docs site | https://kube-logging.dev/docs/ (quickstarts/single, configuration/log-routing, **configuration/**plugins/filters/parser, operation/troubleshooting, whats-new, image-versions, install) | quickstart chain + record shapes, match semantics, parser flags, rendered-secret debugging, support statements | 2026-10-27 | Six of seven resolve; the parser page needs the `configuration/` segment this list dropped — `docs/plugins/filters/parser/` is a bare 404 while `docs/configuration/plugins/filters/parser/` serves. No version-redirect drift. whats-new (source `content/docs/whats-new/_index.md`, line added 2025-06-11): "5.4.0 remains officially supported until October 6" beside "6.0.0 (scheduled for July 14)" — the year is **2025**; whats-new still ends at 6.5 (docs repo HEAD 2026-10-13). |
| telemetry-controller | https://github.com/kube-logging/telemetry-controller | 0.6.0, v1alpha1, 6 outputs, OTel-operator dependency | 2026-10-27 | tag 0.6.0 (2026-09-17, latest on 2026-10-27): notes are five dependency bumps, no API change; `api/telemetry/` holds only `v1alpha1`; CRD types bridge/collector/output/subscription/tenant; `OutputSpec` still carries otlp, otlphttp, fluentforward, file, elasticsearch, awss3. |

## Community / issue-tracker (gotcha grounding)

| Ref | URL | Grounds | Last verified |
|---|---|---|---|
| #890 | https://github.com/kube-logging/logging-operator/issues/890 | JSON-parsing doc pain (verbatim), Loki label extraction | 2026-10-27 |
| #1784 / #1007 / #1353 | …/issues/1784 etc. | CRI message-vs-log confusion class | 2026-10-27 |
| #2013 | …/issues/2013 | one dead Output stalls all; StartWithTimeout limits | 2026-10-27 — CLOSED 2026-01-05 with "Closing as upstream ticket was also closed" (rancher/rancher#50982, "Add timeout to config check in `rancher-logging`" — i.e. the StartWithTimeout knob, which only checks at apply time); no fix PR or release; maintainer's answer in-thread is per-tenant aggregators. Treat as live. |
| #2131 | …/issues/2131 | mem-buf overlimit intermittent loss; filesystem-buffer tuning | 2026-10-27 |
| #1490 / #1023 | …/issues/1490, 1023 | detectExceptions + configcheck broken multi-worker (open) | 2026-10-27 |
| #674 / #661 | …/issues/674, 661 | Loki ordering, uneven forward LB across replicas | 2026-10-27 |
| #2153 / #2145 / #2254 | …/issues/2153 etc. | 6.2.1 ES 8.x break; bufferVolumeMetrics nil; 6.6.0 newline-password regression | 2026-10-27 |
| #1251 / #1716 | …/issues/1251, 1716 | gem-conflict history → forked es + syslog_rfc5424 gems | 2026-10-27 |
| #1908 / #1954 / #1993 / #2191 / #1556 | assorted | non-root PVC ownership; fluentbit disk full; eventrouter leak; protected-for-Flows ask; missing runbooks | 2026-10-27 — #1993 OPEN (reopened): maintainer suggested eventrouter 0.5.0 (2026-01-05), a user reported the same growth on 0.5.0 (2026-05-19); eventrouter 1.0.0/1.0.1 notes name no leak fix (1.0.0 dropped the unbounded `involved_object_name` metric label). #2191, #1556 OPEN; #1908, #1954 closed. |
| Axoflow TC blog | https://axoflow.com/blog/kubernetes-logging-telemetry-controller-logging-operator | TC+operator architecture guidance (2024-07, still canonical) | 2026-10-27 |
| CNCF listing | https://www.cncf.io/projects/logging-operator-kube-logging/ | Sandbox since 2023-09 | 2026-10-27 |
