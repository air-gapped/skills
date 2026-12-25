---
name: renovate
description: |-
  Self-hosted Renovate (the dependency-update bot) and the mogenius renovate-operator on Kubernetes: where each setting belongs (admin config, inherited config, presets, renovate.json), RenovateJob and operator security, when to automerge and when to only propose (Dependency Dashboard approval, compatibility checks), dependency extraction for Helm, Argo CD and Makefile pins, and air-gapped dry runs.
when_to_use: |-
  Use for any self-hosted Renovate task, even a short one: writing or reviewing renovate.json, a setting that has no effect, RenovateJob discovery or token safety, conflicting presets and rules, missing Helm or Argo CD updates, Makefile version pins, pip-compile files, skipping one bad release, automerge or approval gates, noisy PRs, mirrors and air-gapped dry runs. Not for the Mend-hosted app or Mend's commercial editions.
---

# Self-hosted Renovate

For a single question, open the file for it. For a new setup or a full review,
follow the steps below.

| Question | File |
|---|---|
| A setting has no effect, or where it belongs | [layers](references/layers.md) |
| A missing or duplicate update: Helm, Argo CD, manifests, Makefile, pip-compile | [managers](references/managers.md) |
| Automerge, approval, grouping, skipping one bad release, pending releases | [policy](references/policy.md) |
| RenovateJob, permissions, suspend, triggers, operator upgrade | [operator](references/operator.md) |
| Air-gapped use, mirrors, dry run, trying a config locally | [first run](references/first-run.md) |

Start with one expected update. Record the runner and Renovate image version,
the repository and base branch, the file that owns the version, the expected
lookup source and who can approve a merge. Check the actual image against the
[versions and sources](references/sources.md) before relying on defaults.

1. **Establish the runner boundary.** For Kubernetes, trace the
   [operator](references/operator.md) from job permissions through discovery to
   the executor. For a standalone runner, start with its admin file, environment
   and arguments. For restricted networks, plan [egress](references/first-run.md)
   before starting either runner.
2. **Trace the effective setting.** Use [config layers](references/layers.md)
   to separate repository selection from file selection. Identify the winning
   value and any matching rules before adding another override.
3. **Choose the gate per dependency.** For an application with a reliable
   pre-merge test or canary, consider automerge for a narrow class of changes.
   For coupled platform components, propose updates and check compatibility
   before approving them. See [update policy](references/policy.md) for both
   paths, including mixed repositories.
4. **Prove extraction.** For a missing or duplicate update, follow
   [manager checks](references/managers.md) from the authoritative file to
   the extracted name, current value and datasource. Check lookup results
   before troubleshooting schedules.
5. **Verify the change.** Use the [first-run checks](references/first-run.md)
   on a representative target. Report the smallest config change by layer,
   expected and observed proposals, excluded files, remaining risks and how
   to pause. Distinguish a static review from a run. Keep activation separate
   from a request to draft or review.
