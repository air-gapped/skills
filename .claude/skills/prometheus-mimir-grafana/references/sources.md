# Sources

Freshened: 2026-12-09 — all 39 rows probed (HTTP 200, final URL compared); row 26 repointed after the repo moved to prometheus-community. Text reflects Grafana 13.4, Prometheus 3.16, Mimir 3.2.7 and mcp-grafana v2.6.0. Testing only, not written into the skill: Prometheus v3.17.0-rc.1, Mimir 3.3.0-rc.0.

<!-- Freshened: 2026-09-15 — all 34 rows probed. Every GitHub project row is live and unarchived; both content-bearing pinned rows re-read against live page text rather than just status (Grafana's /api -> /apis deprecation, and remote-write 2.0 still "2.0-rc.4, Experimental"). **Five URLs 301 to a different final path and were repointed** — Grafana is mid docs-nav reorg: the Mimir config reference moved under `configure/`, three Grafana pages gained a `visualizations/` prefix, and the blog dropped its date segments. All five still returned 200 at the old address, so only comparing %{url_effective} found them. The cited `mimir-3.0.0` release is valid as a 3.0-specific citation, but current Mimir is 3.2.1 (2026-09-10) — do not read that row as "latest". -->

Per-URL index of upstream documentation this skill sources from. Freshen mode stamps `Last verified:` on successful probes. `Pinned:` carries a version or path pin when the skill's guidance depends on a specific release.

| # | Title | URL | Last verified | Pinned |
|---|---|---|---|---|
| 1 | Prometheus — Querying basics | https://prometheus.io/docs/prometheus/latest/querying/basics/ | 2026-12-09 | latest |
| 2 | Prometheus — Querying operators | https://prometheus.io/docs/prometheus/latest/querying/operators/ | 2026-12-09 | latest |
| 3 | Prometheus — Querying functions | https://prometheus.io/docs/prometheus/latest/querying/functions/ | 2026-12-09 | latest |
| 4 | Prometheus — Querying examples | https://prometheus.io/docs/prometheus/latest/querying/examples/ | 2026-12-09 | latest |
| 5 | Prometheus — HTTP API | https://prometheus.io/docs/prometheus/latest/querying/api/ | 2026-12-09 | latest |
| 6 | Grafana Mimir — HTTP API | https://grafana.com/docs/mimir/latest/references/http-api/ | 2026-12-09 | latest |
| 7 | Grafana Mimir — Authentication & authorization | https://grafana.com/docs/mimir/latest/manage/secure/authentication-and-authorization/ | 2026-12-09 | latest |
| 8 | Grafana Mimir — Configuration parameters | https://grafana.com/docs/mimir/latest/configure/configuration-parameters/ | 2026-12-09 | latest |
| 9 | Grafana — Dashboard JSON model | https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/view-dashboard-json-model/ | 2026-12-09 | latest |
| 10 | Grafana — Template variables | https://grafana.com/docs/grafana/latest/visualizations/dashboards/variables/add-template-variables/ | 2026-12-09 | latest |
| 11 | Grafana — Transformations | https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/query-transform-data/transform-data/ | 2026-12-09 | latest |
| 12 | Grafana — Dashboard HTTP API (now documents the `/apis` API at `v1`; grafana/grafana `apps/dashboard/pkg/apis/dashboard/` has only `v1beta1`/`v2alpha1`/`v2beta1` through v12.4.0, adds `v1`/`v2` at v13.0.0, still registers `v1beta1`; unchanged at v13.2.8, v13.3.3 and v13.4.0 — dirs `v1 v1beta1 v2 v2alpha1 v2beta1`) | https://grafana.com/docs/grafana/latest/developer-resources/api-reference/http-api/dashboard/ | 2026-12-09 | latest |
| 13 | Grafana Labs — RED Method | https://grafana.com/blog/the-red-method-how-to-instrument-your-services/ | 2026-12-09 | — |
| 14 | Brendan Gregg — USE Method | https://www.brendangregg.com/usemethod.html | 2026-12-09 | — |
| 15 | Google SRE Book — Monitoring Distributed Systems (Ch. 6) | https://sre.google/sre-book/monitoring-distributed-systems/ | 2026-12-09 | — |
| 16 | Google SRE Workbook — Alerting on SLOs (Ch. 5) | https://sre.google/workbook/alerting-on-slos/ | 2026-12-09 | — |
| 17 | OpenTelemetry — Semantic conventions for metrics | https://opentelemetry.io/docs/specs/semconv/general/metrics/ | 2026-12-09 | v1.30+ |
| 18 | node_exporter | https://github.com/prometheus/node_exporter | 2026-12-09 | — |
| 19 | kube-state-metrics | https://github.com/kubernetes/kube-state-metrics | 2026-12-09 | — |
| 20 | cAdvisor | https://github.com/google/cadvisor | 2026-12-09 | — |
| 21 | blackbox_exporter | https://github.com/prometheus/blackbox_exporter | 2026-12-09 | — |
| 22 | postgres_exporter | https://github.com/prometheus-community/postgres_exporter | 2026-12-09 | — |
| 23 | kafka_exporter | https://github.com/danielqsj/kafka_exporter | 2026-12-09 | — |
| 24 | NVIDIA DCGM Exporter | https://github.com/NVIDIA/dcgm-exporter | 2026-12-09 | — |
| 25 | sloth — Prometheus SLO generator | https://github.com/slok/sloth | 2026-12-09 | — |
| 26 | pyrra — Kubernetes-native SLO controller | https://github.com/prometheus-community/pyrra | 2026-12-09 | — |
| 27 | grafana/mcp-grafana — official MCP server | https://github.com/grafana/mcp-grafana | 2026-12-09 | v2 |
| 28 | pab1it0/prometheus-mcp-server — community MCP server | https://github.com/pab1it0/prometheus-mcp-server | 2026-12-09 | — |
| 29 | cortex-tenant — label → X-Scope-OrgID proxy | https://github.com/blind-oracle/cortex-tenant | 2026-12-09 | — |
| 30 | Grafana Alloy — `mimir.rules.kubernetes` component | https://grafana.com/docs/alloy/latest/reference/components/mimir/mimir.rules.kubernetes/ | 2026-12-09 | latest |
| 31 | Grafana — What's new in v13.0 (`/api` → `/apis` deprecation; the v13.2, v13.3 and v13.4 pages say nothing about removing `/api`; latest release v13.4.0 2026-12-08, with v13.3.3 the same day) | https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v13/whats-new-in-v13-0/ | 2026-12-09 | v13 |
| 32 | Prometheus — Remote-Write 2.0 spec (EXPERIMENTAL) | https://prometheus.io/docs/specs/prw/remote_write_spec_2_0/ | 2026-12-09 | 2.0-experimental |
| 33 | Grafana Mimir 3.0 release notes (3.0-specific citation; latest stable is mimir-3.2.7, 2026-11-30; 3.1.x still patched, 3.1.11 on 2026-11-18; mimir-3.3.0-rc.0 on 2026-12-08 is testing only) | https://github.com/grafana/mimir/releases/tag/mimir-3.0.0 | 2026-12-09 | 3.0 |
| 34 | Prometheus — feature flags (`promql-duration-expr` no longer listed: a no-op since 3.14.0, #19033; Mimir enables duration expressions unconditionally since 2.17.0, #11344. Prometheus 3.16.0 (2026-11-04, #19697) made `anchored`/`smoothed` range modifiers stable and always on, `promql-extended-range-selectors` is a no-op; Mimir 3.3.0-rc.0 does the same. `native-histograms` is a no-op since 3.9.0, #17528 — native histograms stable since 3.8.0 but scraped only with `scrape_native_histograms`, default `false` in configuration.md) | https://prometheus.io/docs/prometheus/latest/feature_flags/ | 2026-12-09 | latest |
| 35 | Grafana — Dashboard JSON model (Classic / V1 / V2 schemas) | https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/view-dashboard-json-model/ | 2026-12-09 | latest |
| 36 | mcp-grafana v2.0.0 release (tool renames, SSE header change) | https://github.com/grafana/mcp-grafana/releases/tag/v2.0.0 | 2026-12-09 | v2.0.0 |
| 37 | mcp-grafana #1286 — `run_panel_query` fails on schema-v2 dashboards | https://github.com/grafana/mcp-grafana/issues/1286 | 2026-12-09 | closed by PR #1287 (merged 2026-10-05), shipped in v2.0.1 |
| 38 | mcp-grafana v2.0.1 / v2.1.0 / v2.1.1 releases — v2 dashboard read/write fixes (#1275, #1287, #1357, #1369) | https://github.com/grafana/mcp-grafana/releases/tag/v2.1.1 | 2026-12-09 | v2.1.1 |
| 39 | mcp-grafana v2.4.0 release — `alerting_rules_read` list returns `{rules, truncated, next_cursor}` (#1591); v2.6.0 is latest (2026-12-08) | https://github.com/grafana/mcp-grafana/releases/tag/v2.4.0 | 2026-12-09 | v2.4.0 |
