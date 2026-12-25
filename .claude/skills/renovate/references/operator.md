# Run Renovate through the mogenius operator

## Choose the boundary

Match the chart and CRDs. With external CRD management, set `crd.install=false`
and use the same release's `crds.yaml`. Pin the executor image independently.
For operator 7.2.0 the API is `renovate-operator.mogenius.com/v1alpha1`.
Upgrading from an older major: see [below](#upgrade-across-a-major).

| Resource | When to use it |
|---|---|
| `RenovateJob` | Define discovery, credentials, schedule and execution limits. |
| `RenovateProject` | Inspect an individual discovered project's state and run results. |
| `RenovateJobTemplate` / `ClusterRenovateJobTemplate` | Share job settings within a namespace or across namespaces. Review the effective template along with the job. |
| `GitHubAppInstallationSet` | Generate a job per GitHub App installation. Review the generated scope before allowing runs. |

Use separate jobs and credentials for different trust domains. The operator
acts with its own permissions. Restrict create, update and patch access to jobs,
templates and their deployment sources. A writer could redirect the provider
endpoint to receive a token, change webhook delivery or supply executable config.

- By default (`rbac.ownNamespaceOnly: false`) a ClusterRole lets the operator
  get, create, update and delete Secrets by name in every namespace. Set it to
  true to limit this to a Role in one namespace. That also disables cluster
  templates. Use the wider scope only when jobs must live in several namespaces.
- On shared installations enable `policy.enabled` (default false). Replace
  `policy.allowedHosts` with exact trusted bare names for provider and webhook
  destinations. Ports are ignored. Check the webhook host the chart adds.
  Limit `policy.allowedImages` and `policy.allowedServiceAccounts`. An image
  entry matches one repository literally, without tag or prefix matching. Add
  the full mirror path of the executor, or its job is refused with
  `ImageNotAllowed`.
- Keep `policy.requireSecretRefOptIn` enabled. Like every `policy.*` check it
  only acts while `policy.enabled` is true. Label only intended Secrets
  for keyed webhook and GitHub App references with
  `renovate-operator.mogenius.com/allow-ref: "true"`. Ordinary `spec.secretRef`
  is exempt. Dedicate that Secret to the job because its keys enter pod env.
- Inspect the `Accepted` condition and reason. An accepted job shows
  `PolicySatisfied`, or `PolicyDisabled` while enforcement is off. A refused job
  shows a reason such as `DestinationNotAllowed`: investigate it before expanding trust.
  Policy cannot sandbox JavaScript, arbitrary environment settings or mounted
  secrets. Keep pod permissions and outbound access narrow.

## Trace a scheduled run

Discovery uses `spec.discoveryFilters` to select projects. Without filters it
takes every repository the token can reach. Each newly found project is queued
at once, so a discovery also starts Renovate runs, up to `spec.parallelism` at
a time.

First run, in this order:

1. Scope the token to one test repository and name it in the filters.
2. Create the job with the fragment below, suspended and in dry run. Inspect it.
3. Set `suspend: false`. This registers the cron and starts nothing by itself.
4. Add the `discovery` annotation, or wait for the cron. The project is found
   and its first run starts.
5. For later runs use `schedule-all` or `schedule`.

This **fragment** assumes a reviewed `spec.provider.name`, endpoint, image and
filters.

```yaml
spec:
  suspend: true
  schedule: "0 2 * * *"
  parallelism: 1
  secretRef: renovate-credentials
  renovateConfig:
    fileName: config.json
    inline: |
      {"onboarding":false,"requireConfig":"required"}
  extraEnv:
    - name: RENOVATE_DRY_RUN
      value: "full"
```

For token authentication supply the platform's expected Secret keys, for
example `RENOVATE_TOKEN`, in the job namespace. With `spec.provider` the
operator sets `RENOVATE_PLATFORM` and `RENOVATE_ENDPOINT`. Avoid duplicates.

Use `spec.extraEnv` alone for a few scalars. For structured admin settings,
`spec.renovateConfig` mounts one read-only file under `/etc/renovate/` in both
pod types and sets `RENOVATE_CONFIG_FILE`. Choose exactly one source when used.

- `inline` creates an operator-owned ConfigMap collected with the job.
  `fileName` defaults to `config.js`. Select `config.json` for JSON.
- `configMapRef` selects `name` and `key` in a separately managed same-namespace
  ConfigMap. Keep credentials out of both forms.

For duplicate names, `extraEnv` beats the entries the operator sets itself.
Options chosen for a single run in the UI (dry run, debug, base branch) beat
both. They can switch a dry run on, never off, so `RENOVATE_DRY_RUN` in
`extraEnv` holds. Then apply [Renovate precedence](layers.md). Inspect both
pod specs with secret values redacted. The operator sets `RENOVATE_PR_FOOTER`, so `prFooter`
in the mounted file has no effect. Set it in `extraEnv` or per repository.

To run without waiting for the cron, annotate the `RenovateJob`. The operator
removes the annotation when it has acted, within about a minute.

| Annotation (prefix `renovate-operator.mogenius.com/`) | Effect |
|---|---|
| `discovery: "true"` | Refresh the project list and run each new project. Needed first: only discovered projects can be scheduled. |
| `schedule-all: "true"` | Queue every project that is not running. |
| `schedule: "group/a,group/b"` | Queue the named projects. |

## Operate without surprise runs

- Keep the UI private. Port-forward the chart's service on port 8081; its name
  follows the release name (`kubectl -n renovate-operator port-forward
  svc/renovate-operator 8081:8081` for a release named `renovate-operator`).
  Configure authentication such as OIDC before sharing. Without an auth
  provider every request has admin access even with authorization enabled.
- For on-demand runs enable chart `webhook.enabled` and job
  `spec.webhook.enabled`. Protect the generic trigger with TLS and a bearer
  token. Set `spec.webhook.authentication.enabled` to true and supply
  `spec.webhook.authentication.secretRef` with `name` and `key`. Label that
  Secret `renovate-operator.mogenius.com/allow-ref: "true"`, or deliveries are
  rejected while the policy engine is on. Audit webhook sync
  separately because it can change platform delivery destinations.
- `spec.suspend: true` stops discovery and new dispatch. Active runs finish.
  Webhook, UI and `schedule` annotation triggers queue while paused. A
  `discovery` annotation is held until resume, and discovery from the UI is
  refused, so a job created suspended finds no project until it is resumed.
  Inspect the queue before resuming. Missed cron ticks are skipped. Persist the
  intended state in the deployment source if a reconciler manages it.
- For repeated metadata lookups consider Valkey (`config.forwardCacheToJobs`).
  For repository cache consider S3 (`config.forwardS3CacheToJobs`). Both
  switches default on but need their backends. Check which credentials reach
  executors and isolate cache access by trust domain. S3 logs and cache can
  share credentials. Avoid exposing raw logs via the UI.

## Upgrade across a major

Apply the new release's CRDs, compare the old and new default values and pass
a reviewed values file. Avoid `--reuse-values`: it carries removed keys along.

Work through every row that applies, oldest first.

| Coming from | Change as part of the upgrade |
|---|---|
| Below 6.0.0 | Remove `hostPath` volumes, `privileged` and `allowPrivilegeEscalation` from jobs: the CRD rejects them. With UI login on, plan `spec.access` or `authorization.defaults` for each job, or it is hidden from everyone. Set `policy.enabled: true` yourself, it arrives off. |
| Below 7.0.0 | `spec.allowedGroups` is gone and the API server drops it. Set `spec.access.adminGroups`, or the job is hidden in the UI. Replace `auth.defaultAllowedGroups` with `authorization.defaults.adminGroups`. |
| Below 7.0.0 | `valkey.existingSecret` and `valkey.existingSecretKey` stop the render. Use `externalKeyValueStore.existingSecret.name` and `.urlKey`. |
| Below 7.0.0 with `valkey.enabled: true` | The bundled Valkey subchart moved to 1.x. Migrate `valkey.*` overrides by its upgrade guide. |
