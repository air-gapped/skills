# Skill value on Haiku, 2026-12-10

Does a skill make Haiku's answers better? For each skill with eval cases,
`outcome-eval.py` ran every case 5 times with the skill and 5 times without
(`--model haiku --judge-model haiku --runs 5 --reasons`). A case weak under
the Haiku judge was re-judged by Sonnet (second opinion). A run's score is the
share of assertion graders (`a0`…`aN`) passed; the separate `skill` grader
(did the skill fire) is excluded. No skill
text was changed for this measurement.

- **gap** = mean of the per-case (with − without) differences.
- **spread** = 2 · SD(case gaps) / √n, n = cases.
- **clearly helps**: gap ≥ 0.2 and gap > spread.
- **no help**: gap < 0.1 and gap + spread < 0.2.
- **no measured help**: everything else (not shown to help; not shown not to).
- ⚠ marks a case whose gap is −0.2 or lower: the skill scored clearly below no skill.

Result: 40 skills — 28 clearly help, 10 show no measured help, 2 show no help. One case scores below no skill.

| skill | cases | with | without | gap | spread | verdict |
|---|---|---|---|---|---|---|
| openshell-best-practices ¹ | 6 | 0.91 | 0.13 | 0.79 | 0.13 | clearly helps |
| rook-ceph-best-practices | 9 | 0.92 | 0.27 | 0.65 | 0.14 | clearly helps |
| netbox-best-practices | 16 | 0.65 | 0.12 | 0.53 | 0.12 | clearly helps |
| rancher-logging-exit | 8 | 0.83 | 0.30 | 0.53 | 0.13 | clearly helps |
| redis-to-valkey | 8 | 0.74 | 0.24 | 0.50 | 0.14 | clearly helps |
| otel-collector-best-practices ¹ | 4 | 0.96 | 0.46 | 0.49 | 0.17 | clearly helps |
| ceph-s3 | 9 | 0.92 | 0.49 | 0.43 | 0.22 | clearly helps |
| ceph-performance | 9 | 0.92 | 0.53 | 0.39 | 0.16 | clearly helps |
| aiperf ¹ | 8 | 0.90 | 0.53 | 0.38 | 0.18 | clearly helps |
| sglang-hicache | 8 | 0.80 | 0.43 | 0.37 | 0.12 | clearly helps |
| vllm-reasoning-parsers | 8 | 0.87 | 0.50 | 0.37 | 0.11 | clearly helps |
| vllm-quantization | 8 | 0.85 | 0.48 | 0.36 | 0.12 | clearly helps |
| litellm-valkey | 8 | 0.90 | 0.55 | 0.35 | 0.17 | clearly helps |
| jira-cli | 8 | 0.78 | 0.43 | 0.35 | 0.13 | clearly helps |
| rancher-upgrade | 8 | 0.80 | 0.47 | 0.33 | 0.18 | clearly helps |
| baml-expert | 10 | 0.82 | 0.49 | 0.33 | 0.19 | clearly helps |
| open-webui-api | 9 | 0.77 | 0.44 | 0.33 | 0.15 | clearly helps |
| litellm-api | 8 | 0.94 | 0.61 | 0.33 | 0.22 | clearly helps |
| vllm-chat-templates | 8 | 0.79 | 0.48 | 0.31 | 0.10 | clearly helps |
| vllm-tool-parsers | 8 | 0.70 | 0.40 | 0.31 | 0.12 | clearly helps |
| nvidia-nixl | 8 | 0.79 | 0.48 | 0.30 | 0.14 | clearly helps |
| logging-operator | 8 | 0.80 | 0.51 | 0.29 | 0.08 | clearly helps |
| sglang-model-gateway | 8 | 0.77 | 0.50 | 0.27 | 0.09 | clearly helps |
| claude-code-ci-harness | 8 | 0.77 | 0.50 | 0.26 | 0.15 | clearly helps |
| postgres-operator-cloudnative-pg-migration | 8 | 0.83 | 0.58 | 0.26 | 0.15 | clearly helps |
| helm | 8 | 0.95 | 0.73 | 0.22 | 0.14 | clearly helps |
| ceph-troubleshooting | 9 | 0.98 | 0.76 | 0.22 | 0.16 | clearly helps |
| confluence-best-practices | 8 | 0.81 | 0.61 | 0.20 | 0.12 | clearly helps |
| jira-best-practices | 8 | 0.79 | 0.60 | 0.19 | 0.14 | no measured help |
| traefik-hardening | 8 | 0.85 | 0.67 | 0.19 | 0.08 | no measured help |
| skill-improver | 13 | 0.73 | 0.55 | 0.18 | 0.12 | no measured help ⚠ `02-one-change-iteration` below no-skill |
| argo-cd-apps ¹ | 8 | 0.79 | 0.62 | 0.18 | 0.15 | no measured help |
| vllm-deployment | 8 | 0.92 | 0.77 | 0.15 | 0.07 | no measured help |
| keycloak-iam | 8 | 0.79 | 0.65 | 0.15 | 0.09 | no measured help |
| jinja-expert | 8 | 0.83 | 0.69 | 0.14 | 0.08 | no measured help |
| prometheus-mimir-grafana | 8 | 0.94 | 0.81 | 0.13 | 0.15 | no measured help |
| analytical-troubleshooting ¹ | 8 | 0.77 | 0.64 | 0.12 | 0.09 | no measured help |
| autoresearch | 8 | 0.80 | 0.69 | 0.10 | 0.05 | no measured help |
| triage | 8 | 0.85 | 0.76 | 0.09 | 0.11 | no help |
| keda | 8 | 0.85 | 0.79 | 0.06 | 0.06 | no help |

¹ Measured on the text at 40ad39ce (2026-12-09), before that night's freshen and
trim commits. All other skills were measured on the text at 3faca89d.
