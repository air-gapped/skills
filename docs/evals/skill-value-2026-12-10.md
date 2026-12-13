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

Result: 41 skills — 29 clearly help, 10 show no measured help, 2 show no help. One case scores below no skill.

| skill | cases | with | without | gap | spread | verdict |
|---|---|---|---|---|---|---|
| openshell-best-practices ¹ | 6 | 0.91 | 0.13 | 0.79 | 0.13 | clearly helps |
| llm-d-best-practices ² | 10 | 0.92 | 0.13 | 0.79 | 0.06 | clearly helps |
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

² Measured 2026-12-12 on the text at 36d96631 (skill text last changed in
3945ef3f).

## Primary-source cases (added 2026-12-11)

Five skills showed a gap under the 0.2 bar while Haiku, asked bare, knew only
1–4 of 20 of their claims. The existing cases mostly tested judgement, not the
dated facts the skills carry. Two cases per skill were added (08 and 09), written by a separate
agent from primary sources only (release notes, advisories, vendor docs; each
fact cited with URL and date read in the commit message), never from the
skill's text. Old cases 00–07 are unchanged and reported apart; the verdict
table above still uses only the old cases.

| skill | old gap (spread), cases 00–07 | new cases, with / without | new gap (spread), cases 08–09 |
|---|---|---|---|
| jira-best-practices | 0.19 (0.14) | 08: 0.83 / 0.10; 09: 0.37 / 0.17 | 0.47 (0.53) |
| argo-cd-apps | 0.18 (0.15) | 08: 0.57 / 0.13; 09: 0.67 / 0.27 | 0.42 (0.03) |
| keycloak-iam | 0.15 (0.09) | 08: 0.93 / 0.17; 09: 0.60 / 0.47 | 0.45 (0.63) |
| vllm-deployment | 0.15 (0.07) | 08: 0.76 / 0.32; 09: 0.70 / 0.23 | 0.45 (0.03) |
| traefik-hardening | 0.19 (0.08) | 08: 0.17 / 0.17; 09: 0.53 / 0.23 | 0.15 (0.30) |

Same method as above (Haiku answers and judge, Sonnet second opinion on weak
cases, 5 runs, both arms). By the same bar (gap > spread), 2 of 5 are clear on
the new cases: argo-cd-apps and vllm-deployment. jira-best-practices and
keycloak-iam swing too much between their two cases to call, and
traefik-hardening is not shown (partly the case-08 wording below). Two cases
per skill is a small sample.

- **jira-best-practices: the skill was wrong, not the case.** It said Jira DC
  10.3 left support on 2026-12-05 and 11.3 LTS ends 2027-12-03. Atlassian's
  end-of-life policy page gives 2027-03-31 and 2028-03-31. Case 08 was written
  from that page with the right dates. The skill was corrected before its eval
  (4510e5b1), with the mcp-atlassian floor raised to v0.24.9.
- **argo-cd-apps:** out of date, not wrong: newer patch releases and a Helm 4.3.3 schema `$ref`
  change, freshened in 4407e3b9.
- **vllm-deployment:** the case-writing agent read only the Red Hat AI 3.4 docs and
  called 3.4 current; the skill's 3.5.1 was right (3.5 release notes). The case
  was corrected from those notes before its run.
- **traefik-hardening case 08** scores 0.17 both ways. The with-skill answers
  name the advisories and give the stricter overall floor (v3.7.21 / v3.8.1 /
  v2.11.65), but the assertions ask for each advisory's own minimum (3.7.18),
  so the case measures that wording. It was left as written, not tuned after
  the run. On 2026-12-13 assertion 3 was widened to accept 3.7.21 / 2.11.65
  when tied to the 2026-12-09 Kubernetes-provider advisories (GHSA-wggr-xpvg-397w,
  GHSA-h422-c34x-hh7w), the wording a fresh judge proposed on 2026-12-11.
  Re-run (Haiku answers, Sonnet second opinion, 5 runs): 0.40 with, 0.17
  without (was 0.33 / 0.17). Still failing: the digestAuth fix version
  3.7.11 / 2.11.55 and the GHSA-hrpp fix version 3.7.16 / 2.11.60, which the
  skill does not state, and the 3.8.0-rc.2 fix point. After those three facts were added to the
  skill the same day: 0.80 with, 0.17 without.
