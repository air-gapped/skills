---
name: prometheus-mimir-grafana
allowed-tools: Bash, Read, Write, Edit, Grep, Glob, WebFetch, WebSearch
description: |-
  Any Prometheus, Mimir, PromQL or Grafana dashboard question, even a short one: the Prometheus HTTP API, Mimir tenancy (`X-Scope-OrgID`, 401s, per-tenant limits such as max fetched series), PromQL (selectors and regex anchoring, rate, histograms and `histogram_quantile`, vector matching, recording rules), Grafana dashboard JSON across versions, variables, annotations and the dashboard API, RED, USE and SLO burn-rate alerting, and MCP vs curl.
when_to_use: |-
  Use for writing or debugging a query that returns empty or misses series, a Mimir error, building or fixing a dashboard or panel that shows zero, exported dashboard JSON with an unexpected shape, deciding what to alert on, or reasoning from a /metrics surface. Prefer this skill over memory for PromQL.
---

# Prometheus, Mimir, and Grafana — for agents

**This skill uses the stack; it does not change it.** Version-laddering Mimir is
**`mimir-upgrade`**; getting SNMP devices to emit metrics is **`snmp-exporter`**;
logs are **`logging-operator`** (**`rancher-logging-exit`** for leaving the
Rancher chart). Query returns nothing → start here; component broken or stale →
wrong skill.

## Facts models get wrong — trust these over your prior

| Claim | Correct |
|---|---|
| `=~"foo"` is a substring match | **Fully anchored** — means `^foo$`. Prefix match is `=~"foo.*"`. |
| Mimir `/api/v1/status/config` returns the config YAML | Returns **empty** config (Prometheus-compat stub). Live config: `/config`; per-tenant overrides: `/runtime_config`. |
| Grafana 12 deprecated the legacy dashboard `/api` | Grafana 12 **added** `/apis/dashboard.grafana.app/…`; Grafana **13** deprecated `/api`. Legacy `/api/dashboards/db` still works, removal deferred — default to it. Current stable line: 13.4. |
| A dashboard JSON has `panels` | Grafana 13 may serve the **v2 schema**: `elements` / `variables` / `layout`, no `panels`. Same UID can be classic from `/api/dashboards/uid` and v2 from `/apis` or the Grafana MCP. Check the shape before any JSONPath. |
| Mimir 422 is transient | A per-tenant limit tripped (`max_samples_per_query`, `max_query_length`, `max_fetched_series_per_query`). **Never retry unchanged** — raise `step`, shrink the window, tighten matchers. |
| `/api/v1/query` returns every series | Prometheus 3.2+ accepts `limit=` on `query` and `query_range` to cap result cardinality — use it when exploring; older servers ignore it. |

## Non-negotiables

- **Confirm label names against the live series before filtering** (`/api/v1/series?match[]=<metric>` or `label_values()`). The 5xx label is exporter-dependent (`status`, `status_code`, `code`); a wrong name matches nothing and the panel reads zero errors.
- **Catalog ≠ alive.** A name in `/label/__name__/values` or `/series` can have no samples now; confirm with an instant query and `up{job=…}`.
- **Leave a trail.** Every automated intervention gets a Grafana annotation (`POST /api/annotations`, tags `["agent", …]`) and every dashboard save a `message`.

## Connect first

| Shape | Base URL | Auth | Tenant |
|---|---|---|---|
| Prometheus direct | `http://prometheus:9090` | none / Basic | n/a |
| Self-hosted Mimir gateway | `https://mimir.example.com/prometheus` | `Bearer` | `X-Scope-OrgID: <tenant>`; federate `a\|b\|c` |
| Grafana Cloud Mimir | `https://prometheus-prod-XX.grafana.net/api/prom` | Basic `instance_id:access_token` **or** `Bearer access_token` | in token |
| Grafana datasource proxy | `${GRAFANA}/api/datasources/proxy/uid/<ds-uid>` | Grafana SA token | datasource-configured |
| In-cluster via apiserver | `https://kubernetes.default.svc/…/services/prometheus-k8s:web/proxy` | SA token + CA | n/a |

Missing `X-Scope-OrgID` on Mimir → 401/403 mentioning "org id". Recipes: [references/mimir-api.md](references/mimir-api.md).

## Grafana MCP

Its tools describe themselves. What they don't say — dead metrics without a time window, the histogram helper collapsing dimensions, server versions below v2.1.1 that break or silently rewrite v2 dashboards, v2 JSONPaths and bracket quoting — is in [references/agent-workflow.md §3a](references/agent-workflow.md#3a-grafanamcp-grafana--official-grafana-mcp-server). Read it before the first MCP call.

## Reference map

| Need | File |
|---|---|
| Discovery loop, triage PromQL by symptom, first 10 queries on an unfamiliar cluster, MCP gotchas, query cost, auth | [references/agent-workflow.md](references/agent-workflow.md) |
| PromQL surface, HTTP API, canonical `group_left` join, agent pitfall list | [references/promql.md](references/promql.md) |
| Mimir architecture, endpoints, per-tenant limits, curl recipes | [references/mimir-api.md](references/mimir-api.md) |
| Dashboard JSON (classic + v2), variables, transformations, both dashboard APIs, bug-fix catalog | [references/grafana-dashboards.md](references/grafana-dashboards.md) |
| What to measure: RED / USE / Golden Signals, SLO burn-rate tiers, exporter catalogs, dashboard recipes | [references/kpis-frameworks.md](references/kpis-frameworks.md) |
| Upstream sources and verification dates | [references/sources.md](references/sources.md) |
