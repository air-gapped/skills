# Skill value on Haiku, 2026-12-10

Does a skill make Haiku's answers better? For each skill with eval cases,
`outcome-eval.py` ran every case 5 times with the skill and 5 times without
(`--model haiku --judge-model haiku --runs 5 --reasons`). A case weak under
the Haiku judge was re-judged by Sonnet (second opinion). A run's score is the
share of assertion graders passed, the skill-fired grader excluded. No skill
text was changed for this measurement.

- **gap** = mean of the per-case (with − without) differences.
- **spread** = 2 · SD(case gaps) / √n, n = cases.
- **clearly helps**: gap ≥ 0.2 and gap > spread.
- **no help**: gap < 0.1 and gap + spread < 0.2.
- **no measured help**: everything else (not shown to help; not shown not to).
- ⚠ marks a case whose gap is −0.2 or lower: the skill scored clearly below no skill.

Result: 40 skills — 25 clearly help, 13 show no measured help, 2 show no help. One case scores below no skill.

| skill | cases | with | without | gap | spread | verdict |
|---|---|---|---|---|---|---|
| openshell-best-practices ¹ | 6 | 0.91 | 0.13 | 0.79 | 0.13 | clearly helps |
| rook-ceph-best-practices | 9 | 0.89 | 0.32 | 0.57 | 0.19 | clearly helps |
| rancher-logging-exit | 8 | 0.82 | 0.29 | 0.53 | 0.14 | clearly helps |
| netbox-best-practices | 16 | 0.62 | 0.11 | 0.52 | 0.13 | clearly helps |
| otel-collector-best-practices ¹ | 4 | 0.96 | 0.46 | 0.49 | 0.17 | clearly helps |
| redis-to-valkey | 8 | 0.74 | 0.27 | 0.47 | 0.15 | clearly helps |
| ceph-s3 | 9 | 0.91 | 0.48 | 0.43 | 0.28 | clearly helps |
| ceph-performance | 9 | 0.91 | 0.48 | 0.43 | 0.18 | clearly helps |
| vllm-reasoning-parsers | 8 | 0.89 | 0.51 | 0.39 | 0.11 | clearly helps |
| aiperf ¹ | 8 | 0.90 | 0.53 | 0.38 | 0.18 | clearly helps |
| litellm-valkey | 8 | 0.90 | 0.53 | 0.37 | 0.16 | clearly helps |
| rancher-upgrade | 8 | 0.79 | 0.45 | 0.34 | 0.14 | clearly helps |
| jira-cli | 8 | 0.76 | 0.41 | 0.34 | 0.17 | clearly helps |
| baml-expert | 10 | 0.83 | 0.49 | 0.34 | 0.19 | clearly helps |
| litellm-api | 8 | 0.93 | 0.61 | 0.32 | 0.23 | clearly helps |
| open-webui-api | 9 | 0.77 | 0.45 | 0.32 | 0.15 | clearly helps |
| vllm-tool-parsers | 8 | 0.69 | 0.38 | 0.31 | 0.11 | clearly helps |
| vllm-quantization | 8 | 0.81 | 0.51 | 0.31 | 0.14 | clearly helps |
| sglang-hicache | 8 | 0.80 | 0.50 | 0.30 | 0.12 | clearly helps |
| vllm-chat-templates | 8 | 0.78 | 0.49 | 0.30 | 0.11 | clearly helps |
| logging-operator | 8 | 0.80 | 0.51 | 0.30 | 0.10 | clearly helps |
| nvidia-nixl | 8 | 0.76 | 0.47 | 0.29 | 0.16 | clearly helps |
| claude-code-ci-harness | 8 | 0.78 | 0.52 | 0.26 | 0.17 | clearly helps |
| postgres-operator-cloudnative-pg-migration | 8 | 0.81 | 0.57 | 0.24 | 0.18 | clearly helps |
| sglang-model-gateway | 8 | 0.75 | 0.55 | 0.21 | 0.08 | clearly helps |
| helm | 8 | 0.96 | 0.76 | 0.20 | 0.10 | no measured help |
| argo-cd-apps ¹ | 8 | 0.79 | 0.62 | 0.18 | 0.15 | no measured help |
| traefik-hardening | 8 | 0.83 | 0.66 | 0.17 | 0.08 | no measured help |
| vllm-deployment | 8 | 0.92 | 0.75 | 0.17 | 0.09 | no measured help |
| ceph-troubleshooting | 9 | 0.97 | 0.80 | 0.17 | 0.14 | no measured help |
| keycloak-iam | 8 | 0.79 | 0.63 | 0.16 | 0.09 | no measured help |
| jira-best-practices | 8 | 0.80 | 0.65 | 0.16 | 0.14 | no measured help |
| skill-improver | 13 | 0.72 | 0.57 | 0.15 | 0.12 | no measured help ⚠ `02-one-change-iteration` below no-skill |
| confluence-best-practices | 8 | 0.78 | 0.64 | 0.15 | 0.10 | no measured help |
| triage | 8 | 0.87 | 0.74 | 0.14 | 0.10 | no measured help |
| analytical-troubleshooting ¹ | 8 | 0.77 | 0.64 | 0.12 | 0.09 | no measured help |
| prometheus-mimir-grafana | 8 | 0.93 | 0.81 | 0.12 | 0.16 | no measured help |
| jinja-expert | 8 | 0.81 | 0.69 | 0.12 | 0.07 | no measured help |
| autoresearch | 8 | 0.78 | 0.68 | 0.10 | 0.03 | no help |
| keda | 8 | 0.82 | 0.77 | 0.05 | 0.05 | no help |

¹ Measured on the text at 40ad39ce (2026-12-09), before that night's freshen and
trim commits. All other skills were measured on the text at 3faca89d.
