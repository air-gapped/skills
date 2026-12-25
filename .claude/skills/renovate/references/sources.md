# Sources — self-hosted Renovate

Freshened: 2026-12-25

Each section specifies the version for every row. The Renovate documentation
links are live. Check the version footer before applying these findings to
another release. The operator links are pinned. Policy choices, sample names,
schedules, age thresholds, isolation steps and acceptance tests are recommendations.

## Renovate OSS 45.51.3

Checked the [release](https://github.com/renovatebot/renovate/releases/tag/45.51.3),
the documentation footers and the [repository](https://docs.renovatebot.com/renovate-schema.json)
and [global](https://docs.renovatebot.com/renovate-global-schema.json) schemas.
The global [parser](https://github.com/renovatebot/renovate/blob/45.51.3/lib/workers/global/config/parse/index.ts#L109-L145)
confirms file, additional file, environment and CLI merge order.

### Configuration layers

| Verified behavior | Documentation |
|---|---|
| Defaults → global → inherited → resolved presets → repository. Mergeable settings combine. Raw settings beat same-layer presets. | [renovate-configuration-overview](https://docs.renovatebot.com/config-overview/#renovate-configuration-overview) · [config-precedence](https://docs.renovatebot.com/config-overview/#config-precedence) |
| Global files, RENOVATE_ environment syntax, simple lists, JSON and CLI priority. | [file-config](https://docs.renovatebot.com/config-overview/#file-config) · [additional-file-config](https://docs.renovatebot.com/config-overview/#additional-file-config) · [environment-config](https://docs.renovatebot.com/config-overview/#environment-config) · [cli-config](https://docs.renovatebot.com/config-overview/#cli-config) |
| Admin-only keys in repositories are ignored with possible config issues. Platform identity, token and repository selection belong on the runner. | [self-hosted-configuration-options](https://docs.renovatebot.com/self-hosted-configuration/#self-hosted-configuration-options) · [platform](https://docs.renovatebot.com/self-hosted-configuration/#platform) · [endpoint](https://docs.renovatebot.com/self-hosted-configuration/#endpoint) · [token](https://docs.renovatebot.com/self-hosted-configuration/#token) · [autodiscoverFilter](https://docs.renovatebot.com/self-hosted-configuration/#autodiscoverfilter) · [repositories](https://docs.renovatebot.com/self-hosted-configuration/#repositories) |
| Inherited config defaults off. Permitted keys include onboarding and requireConfig. Default onboarding is on and config required. See the skip, optional and ignored combinations. | [inheritConfig](https://docs.renovatebot.com/self-hosted-configuration/#inheritconfig) · [onboarding](https://docs.renovatebot.com/self-hosted-configuration/#onboarding) · [requireConfig](https://docs.renovatebot.com/self-hosted-configuration/#requireconfig) |
| Default branch, inherited preset resolution and repository visibility of centralized settings. | [onboarding](https://docs.renovatebot.com/config-overview/#onboarding) · [presets-handling](https://docs.renovatebot.com/config-overview/#presets-handling) · [using-a-centralized-config](https://docs.renovatebot.com/config-overview/#using-a-centralized-config) |
| Immediate globalExtends versus deferred global extends and ignorePresets. Avoid forcing ordinary defaults. | [globalExtends](https://docs.renovatebot.com/config-overview/#globalextends) · [extends](https://docs.renovatebot.com/config-overview/#extends) · [force-config](https://docs.renovatebot.com/config-overview/#force-config) |
| Forced settings, forceCli default true, repository-specific objects and allowedEnv restrictions. | [force](https://docs.renovatebot.com/self-hosted-configuration/#force) · [forceCli](https://docs.renovatebot.com/self-hosted-configuration/#forcecli) · [repositories](https://docs.renovatebot.com/self-hosted-configuration/#repositories) · [allowedEnv](https://docs.renovatebot.com/self-hosted-configuration/#allowedenv) |
| Root or manager file scope, environment name and root or package rule changelog control including off. | [includePaths](https://docs.renovatebot.com/configuration-options/#includepaths) · [fetchChangeLogs](https://docs.renovatebot.com/configuration-options/#fetchchangelogs) |
| Host rules merge. Admin enabled decisions take priority. Cache can hide missing connectivity. | [hostRules](https://docs.renovatebot.com/configuration-options/#hostrules) |

### Update policy and timing

| Verified behavior | Documentation |
|---|---|
| Negated `allowedVersions` expressions, and no `matchUpdateTypes` beside it. | [allowedVersions](https://docs.renovatebot.com/configuration-options/#packagerulesallowedversions) |
| Docker tag suffixes mean compatibility and are never changed. Regex versioning can accept several forms. | [version-compatibility](https://docs.renovatebot.com/docker/#version-compatibility) · [regex versioning](https://docs.renovatebot.com/modules/versioning/regex/) |
| `groupName` is compiled as a template, with `parentDir` available. | [branch-name.ts](https://github.com/renovatebot/renovate/blob/45.51.3/lib/workers/repository/updates/branch-name.ts) · [templates](https://docs.renovatebot.com/templates/) |
| GitLab lists only issues created by the token's own user, unless `ignorePrAuthor` is set. | [gitlab/index.ts](https://github.com/renovatebot/renovate/blob/45.51.3/lib/modules/platform/gitlab/index.ts) |
| Matching rules combine in order. Matchers within one rule all apply. Group by name. | [packageRules](https://docs.renovatebot.com/configuration-options/#packagerules) · [groupName](https://docs.renovatebot.com/configuration-options/#groupname) |
| Manager, package, update type and path matchers including patch and major. | [packageRulesMatchManagers](https://docs.renovatebot.com/configuration-options/#packagerulesmatchmanagers) · [packageRulesMatchPackageNames](https://docs.renovatebot.com/configuration-options/#packagerulesmatchpackagenames) · [packageRulesMatchUpdateTypes](https://docs.renovatebot.com/configuration-options/#packagerulesmatchupdatetypes) · [packageRulesMatchFileNames](https://docs.renovatebot.com/configuration-options/#packagerulesmatchfilenames) |
| Automerge defaults off, native platform handling defaults on where supported. Required checks and Renovate-controlled merge windows. | [automerge](https://docs.renovatebot.com/configuration-options/#automerge) · [platformAutomerge](https://docs.renovatebot.com/configuration-options/#platformautomerge) · [automergeSchedule](https://docs.renovatebot.com/configuration-options/#automergeschedule) |
| Dashboard approval enables the issue and gates PR creation. GitHub alert overrides include no group, empty schedule, no approval or minimum age. | [dependencyDashboardApproval](https://docs.renovatebot.com/configuration-options/#dependencydashboardapproval) · [vulnerabilityAlerts](https://docs.renovatebot.com/configuration-options/#vulnerabilityalerts) |
| Branch creation window, wildcard minutes, IANA timezone and out-of-window updates enabled by default. | [schedule](https://docs.renovatebot.com/configuration-options/#schedule) · [timezone](https://docs.renovatebot.com/configuration-options/#timezone) · [updateNotScheduled](https://docs.renovatebot.com/configuration-options/#updatenotscheduled) |
| Limits on open and hourly PRs, 0 means none, and the order: vulnerability fix, `prPriority`, then pin, digest, patch, minor, major. | [prConcurrentLimit](https://docs.renovatebot.com/configuration-options/#prconcurrentlimit) · [prHourlyLimit](https://docs.renovatebot.com/configuration-options/#prhourlylimit) · [sort.ts](https://github.com/renovatebot/renovate/blob/45.51.3/lib/workers/repository/process/sort.ts) |
| Release-specific age, pending checks, timestamp-required default versus timestamp-optional and default 30-minute buffer. | [minimumReleaseAge](https://docs.renovatebot.com/configuration-options/#minimumreleaseage) · [minimumReleaseAgeBehaviour](https://docs.renovatebot.com/configuration-options/#minimumreleaseagebehaviour) · [minimumReleaseAgeBuffer](https://docs.renovatebot.com/configuration-options/#minimumreleaseagebuffer) |

See also [automerge prerequisites](https://docs.renovatebot.com/key-concepts/automerge/)
and [Dashboard review and security exceptions](https://docs.renovatebot.com/key-concepts/dashboard/).

### Managers and extraction

| Verified behavior | Documentation |
|---|---|
| Manager allowlist, additive file patterns and customManagers. | [enabledManagers](https://docs.renovatebot.com/configuration-options/#enabledmanagers) · [managerFilePatterns](https://docs.renovatebot.com/configuration-options/#managerfilepatterns) · [customManagers](https://docs.renovatebot.com/configuration-options/#custommanagers) |
| Chart file names, dependencies, Chart.lock tooling, aliases and OCI versus index credentials. | [helmv3](https://docs.renovatebot.com/modules/manager/helmv3/) |
| Values file names, image structures and Docker lookup. | [helm-values](https://docs.renovatebot.com/modules/manager/helm-values/) |
| Empty default patterns, repoURL, chart and targetRevision handling for HTTP Helm, OCI and Git tags. | [argocd](https://docs.renovatebot.com/modules/manager/argocd/) · [tagged extractor](https://github.com/renovatebot/renovate/blob/45.51.3/lib/modules/manager/argocd/extract.ts#L54-L110) |
| Empty default patterns, compiled file as input, header limits, allowed options and the required `=`. | [pip-compile](https://docs.renovatebot.com/modules/manager/pip-compile/) · [common.ts](https://github.com/renovatebot/renovate/blob/45.51.3/lib/modules/manager/pip-compile/common.ts) · [extract.ts](https://github.com/renovatebot/renovate/blob/45.51.3/lib/modules/manager/pip-compile/extract.ts) |
| Empty default patterns, images and apiVersion updates in plain manifests. | [kubernetes](https://docs.renovatebot.com/modules/manager/kubernetes/) |
| custom.regex, customType, matchStrings, currentValue, depNameTemplate, datasourceTemplate, registryUrlTemplate, versioning, whole-file RE2 limitations and JSON escapes. | [regex manager](https://docs.renovatebot.com/modules/manager/regex/) |

### Outbound access and first run

| Verified behavior | Documentation |
|---|---|
| No routine CLI telemetry, badge exception, registry queries, execution and log exposure. | [self-hosted-renovate-oss-cli-mend-renovate-on-premises](https://docs.renovatebot.com/security-and-permissions/#self-hosted-renovate-oss-cli-mend-renovate-on-premises) · [security-awareness-for-self-hosted-renovate-instances](https://docs.renovatebot.com/security-and-permissions/#security-awareness-for-self-hosted-renovate-instances) |
| Dynamic tool installation versus preinstalled tools. Merge Confidence API controls. | [binarySource](https://docs.renovatebot.com/self-hosted-configuration/#binarysource) · [mergeConfidenceEndpoint](https://docs.renovatebot.com/self-hosted-configuration/#mergeconfidenceendpoint) · [mergeConfidenceDatasources](https://docs.renovatebot.com/self-hosted-configuration/#mergeconfidencedatasources) |
| Default onboarding extends config:recommended since 45.0.0, and the option merges with its default. | [onboardingConfig](https://docs.renovatebot.com/self-hosted-configuration/#onboardingconfig) · [45.0.0](https://github.com/renovatebot/renovate/releases/tag/45.0.0) |
| Local platform: no writes, lookup by default, no local presets. | [local](https://docs.renovatebot.com/modules/platform/local/) |
| Recommended preset includes age and confidence badges. | [configrecommended](https://docs.renovatebot.com/presets-config/#configrecommended) |
| Full and partial badge presets and exclusion. | [enabling-and-disabling](https://docs.renovatebot.com/merge-confidence/#enabling-and-disabling) |
| Nested exclusions, registry selection and aliases. | [extends](https://docs.renovatebot.com/configuration-options/#extends) · [ignorePresets](https://docs.renovatebot.com/configuration-options/#ignorepresets) · [registryUrls](https://docs.renovatebot.com/configuration-options/#registryurls) · [registryAliases](https://docs.renovatebot.com/configuration-options/#registryaliases) |
| Image aliases change the lookup name, keep the file's name and match only the written prefix. | [dockerfile/extract.ts](https://github.com/renovatebot/renovate/blob/45.51.3/lib/modules/manager/dockerfile/extract.ts) · [overridePackageName](https://docs.renovatebot.com/configuration-options/#packagerulesoverridepackagename) |
| URL prefix matching, types and authentication. | [hostRules](https://docs.renovatebot.com/configuration-options/#hostrules) · [hostRulesMatchHost](https://docs.renovatebot.com/configuration-options/#hostrulesmatchhost) · [hostRulesHostType](https://docs.renovatebot.com/configuration-options/#hostruleshosttype) |
| Experimental warn default, block exceptions, implicit grants, explicit grants for config and inherited trust off by default. | [internalHostAccess](https://docs.renovatebot.com/self-hosted-configuration/#internalhostaccess) · [hostRulesAllowInternal](https://docs.renovatebot.com/self-hosted-configuration/#hostrulesallowinternal) · [inheritConfigTrusted](https://docs.renovatebot.com/self-hosted-configuration/#inheritconfigtrusted) |
| RENOVATE_DRY_RUN extract, lookup and full behavior. | [dryRun](https://docs.renovatebot.com/self-hosted-configuration/#dryrun) |
| Bundled validator, strict migrations, file arguments and --no-global. | [strict-mode](https://docs.renovatebot.com/config-validation/#strict-mode) · [pass-file-to-check-as-cli-arguments](https://docs.renovatebot.com/config-validation/#pass-file-to-check-as-cli-arguments) |
| LOG_LEVEL=debug and log inspection. | [self-hosted](https://docs.renovatebot.com/troubleshooting/#self-hosted) |

## Mogenius renovate-operator 7.2.0

Checked the [release](https://github.com/mogenius/renovate-operator/releases/tag/7.2.0)
and its [CRD bundle](https://github.com/mogenius/renovate-operator/releases/download/7.2.0/crds.yaml)
for the API group, version, five kinds and example fields. The plural
`discoveryFilters` follows the CRD even where documentation prose uses singular.

| Verified behavior | Tagged sources |
|---|---|
| Chart CRD switch, UI port-forward, same-namespace token Secret, provider, image, schedule and parallelism. | [getting-started.md](https://github.com/mogenius/renovate-operator/blob/7.2.0/docs/getting-started.md) · [README.md](https://github.com/mogenius/renovate-operator/blob/7.2.0/README.md) |
| Discovery and scheduling, job fields including discoveryFilters, project identity and state. | [renovatejob_types.go](https://github.com/mogenius/renovate-operator/blob/7.2.0/src/api/v1alpha1/renovatejob_types.go) · [renovateproject_types.go](https://github.com/mogenius/renovate-operator/blob/7.2.0/src/api/v1alpha1/renovateproject_types.go) · [autodiscovery.md](https://github.com/mogenius/renovate-operator/blob/7.2.0/docs/configuration/autodiscovery.md) |
| Template scopes and generation per GitHub App installation. | [renovatejobtemplate_types.go](https://github.com/mogenius/renovate-operator/blob/7.2.0/src/api/v1alpha1/renovatejobtemplate_types.go) · [githubappinstallationset_types.go](https://github.com/mogenius/renovate-operator/blob/7.2.0/src/api/v1alpha1/githubappinstallationset_types.go) |
| Global file mount in both pod types, mutually exclusive sources, ownership, config.js default, JSON and ConfigMap name/key. | [renovate-config.md](https://github.com/mogenius/renovate-operator/blob/7.2.0/docs/configuration/renovate-config.md) · [renovatejob_types.go#L123-L139](https://github.com/mogenius/renovate-operator/blob/7.2.0/src/api/v1alpha1/renovatejob_types.go#L123-L139) |
| Secret env sources, executor override order, config path, platform and endpoint, dry-run trigger and extraEnv priority. | [jobDefinitions.go#L76-L119](https://github.com/mogenius/renovate-operator/blob/7.2.0/src/internal/renovate/jobDefinitions.go#L76-L119) · [jobDefinitions.go#L162-L203](https://github.com/mogenius/renovate-operator/blob/7.2.0/src/internal/renovate/jobDefinitions.go#L162-L203) · [jobDefinitions.go#L297-L314](https://github.com/mogenius/renovate-operator/blob/7.2.0/src/internal/renovate/jobDefinitions.go#L297-L314) · [jobDefinitions.go#L551-L600](https://github.com/mogenius/renovate-operator/blob/7.2.0/src/internal/renovate/jobDefinitions.go#L551-L600) |
| Default ClusterRole and its Secret verbs. | [clusterrole.yaml](https://github.com/mogenius/renovate-operator/blob/7.2.0/charts/renovate-operator/templates/clusterrole/clusterrole.yaml) |
| RBAC scope, policy defaults, image and service account lists, authentication, authorization, cache forwarding and telemetry switches. | [values.yaml](https://github.com/mogenius/renovate-operator/blob/7.2.0/charts/renovate-operator/values.yaml) |
| Operator credentials, token and webhook risks, exact host checks, chart-added host, opt-in label and exceptions, Accepted reasons and limits. | [security.md](https://github.com/mogenius/renovate-operator/blob/7.2.0/docs/security/security.md) |
| Generic trigger, enabled fields, bearer authentication and sync changes to repositories. | [webhook.md](https://github.com/mogenius/renovate-operator/blob/7.2.0/docs/webhooks/webhook.md) · [sync.md](https://github.com/mogenius/renovate-operator/blob/7.2.0/docs/webhooks/sync.md) |
| A project found for the first time is created as scheduled. Discovery without filters takes everything. | [renovateJobManager.go](https://github.com/mogenius/renovate-operator/blob/7.2.0/src/internal/crdManager/renovateJobManager.go) · [autodiscovery.md](https://github.com/mogenius/renovate-operator/blob/7.2.0/docs/configuration/autodiscovery.md) |
| Annotation triggers, their removal and the discovered-first condition. | [annotation-triggers.md](https://github.com/mogenius/renovate-operator/blob/7.2.0/docs/self-service/annotation-triggers.md) |
| Breaking changes of 7.0.0 and 6.0.0. | [7.0.0](https://github.com/mogenius/renovate-operator/releases/tag/7.0.0) · [migration-v5-to-v6.md](https://github.com/mogenius/renovate-operator/blob/7.2.0/docs/migration/migration-v5-to-v6.md) · [validations.yaml](https://github.com/mogenius/renovate-operator/blob/7.2.0/charts/renovate-operator/templates/validations.yaml) |
| Suspend, active runs, pending triggers, missed ticks and reconciliation. | [suspend.md](https://github.com/mogenius/renovate-operator/blob/7.2.0/docs/operations/suspend.md) |
| Valkey metadata and S3 repository cache, forwarding prerequisites, logs and shared credentials. | [valkey.md](https://github.com/mogenius/renovate-operator/blob/7.2.0/docs/operations/valkey.md) · [s3.md](https://github.com/mogenius/renovate-operator/blob/7.2.0/docs/operations/s3.md) |

## Second check (2026-12-19)

Re-read at the tags with `gh api`: `forceCli` default true (`lib/config/options/index.ts` l.706, 45.43.3); `minimumReleaseAgeBuffer` default `30 minutes`, added by PR #45577, first listed in the 44.96.0 release notes; `minimumReleaseAgeBehaviour` values; argocd OCI/Helm/git-tags datasources and empty `managerFilePatterns`; `vulnerabilityAlerts` defaults (`supportedPlatforms: ['github']`); validator `--strict`/`--no-global`. Operator 7.2.0: `values.yaml` l.96, 98, 363, 375, 410; `templates/service.yaml` (service name from the release fullname, port 8081); `docs/configuration/auth.md` l.220-221; `src/internal/policy/policy.go` l.29, 41 (`DestinationNotAllowed` is a refusal reason); `docs/operations/suspend.md`. Latest Renovate on 2026-12-19: 45.43.8.

## Third check (2026-12-25)

- Renovate 45.43.3 to 45.51.3: all commits other than dependency bumps, and the diffs of `lib/config/options`,
  the config parser and validator, `docs/usage` and the managers named here were
  read. No option, default or documented behaviour used in this skill changed.
- Operator 6.4.0 to 7.2.0: release notes read. 7.2.0 is the newest release.
- Every link and anchor in this file resolved. The Renovate pages showed 45.51.3.
- Seen in practice as well as in the source, on GitLab with the operator:
  the header limits of `pip-compile`, a suspended job that held its discovery
  annotation, a second dashboard after a token change, a dropped tag suffix, and
  a negated `allowedVersions` rule.

## Local inputs and verification limits

- The `k8s-components-checker` skill in this repository (read 2026-12-19)
  informs the optional survey, community scope, evidence checks, chart mapping,
  warnings, unknown inputs and planned upgrade comparisons. No component
  compatibility verdict or version recommendation is assumed.
- **Seen working** on Renovate 45.51.1 with operator 7.2.0 on GitLab (2026-12-25):
  a full dry run and one real run, the config validator, repository
  `includePaths`, `RENOVATE_` environment settings and `force`; the regex
  manager on a Makefile, OCI charts, `argocd`, `kubernetes` and `helm-values` with
  own patterns; a schedule that holds and releases a branch, grouping, and a
  rule with `prConcurrentLimit` 0; discovery and triggers by annotation.
- **From documentation and source only**: automerge, dashboard approval,
  `minimumReleaseAge`, inherited config, `globalExtends`, `helmv3` and index
  charts, mirrors, an air-gapped run, actual egress, `internalHostAccess`,
  webhooks, Valkey, S3, templates, the UI and its login, branch protection, and
  an operator upgrade across a major. Test these on a pilot first.
