# Bound outbound access and prove the first run

## Air-gapped operation

The OSS CLI has no routine phone-home or telemetry requirement. Dependency
lookups still generate traffic. Merge Confidence badges load external
resources and its API is a separate integration. Audit the operator's own
`telemetry.enabled` and `telemetry.forwardToJobs` separately (both default
false).

1. Inventory required destinations per actor. Include image pulls, platform
   API and clone endpoints, preset sources, package and chart indexes,
   OCI authentication and blobs, redirects, lockfile tools, cache, identity
   and webhook delivery where used. Record purpose, credential scope and
   allowed destination. Enforce default-deny egress outside Renovate.
2. Mirror the executor and required tools. Consider admin
   `binarySource: "global"` with preinstalled tools instead of dynamic
   installation. Configure native package managers for the same mirrors.
3. Direct lookups to approved registries via source declarations or
   `registryUrls` rules. For container images and OCI Helm charts use
   `registryAliases`, for example
   `{"ghcr.io": "registry.example.com/ghcr", "docker.io": "registry.example.com/hub"}`.
   It changes the lookup and leaves the name in the file as it is. It matches
   the registry as written, so `nginx:1.29` without a registry still goes to
   Docker Hub: write `docker.io/library/nginx`, or set `overridePackageName`
   in a package rule.
   Apply admin `hostRules` for access and credentials. A credential match
   does not redirect a request. Scope `matchHost` to an HTTPS base URL
   including a trailing slash and use the applicable `hostType` such as
   `helm` for an index or `docker` for OCI. Inject credentials from a secret.
4. Review experimental `internalHostAccess` before changing its default
   `warn` to `block`. This governs internal HTTP destinations, with exceptions
   including the platform endpoint and admin host grants. Existing admin
   host rules can implicitly grant internal lookup access. Audit them first.
   For an internal HTTP preset explicitly grant `allowInternal: true` on
   a narrowly scoped admin URL rule. Repository rules cannot grant access,
   and inherited rules need `inheritConfigTrusted` (default false).
5. Disable changelog fetching and check every preset and matching package
   rule. Avoid Merge Confidence credentials, API-dependent rules and badge
   presets. Prefer an audited internal preset. For repositories extending
   `config:recommended` directly, this example removes its included badge
   preset and excludes the full badge preset as well.

```json
{
  "extends": ["config:recommended"],
  "ignorePresets": [
    "mergeConfidence:age-confidence-badges",
    "mergeConfidence:all-badges"
  ],
  "fetchChangeLogs": "off"
}
```

The default onboarding proposal also extends `config:recommended`. Check
`onboardingConfig` and remove inherited badges at their source. The option merges
with its default, so set `"extends": []` there to drop the preset. Inspect
rendered PR content for external images and links as well as worker traffic.
A warm cache can mask missing routes. Repeat with an isolated cold cache.

## First-run checklist

1. Use a trusted disposable repository with one known stale pin and an
   out-of-scope fixture. Check the default branch contains the intended config.
   Review admin config, scripts, credentials and network restrictions before
   executing. Use the same Renovate version for validation and execution.
   With the bundled validator run the applicable commands in a trusted
   directory. Explicit filenames default to global validation.

   ```sh
   renovate-config-validator --strict config.json
   renovate-config-validator --strict --no-global renovate.json
   ```

   To try a repository config before anything is pushed, run
   `renovate --platform=local` in the checkout. It needs no platform token, does
   lookups and creates nothing. It cannot resolve `local>` presets, and
   `--dry-run=full` falls back to `lookup`.

2. Scope the credential and discovery to the test target. Keep webhook sync
   and unrelated triggers out of the test. On the operator, create the job
   suspended with the [job fragment](operator.md), inspect it, then resume it
   with the dry run still set. A suspended job runs nothing, not even discovery.
   For standalone use an explicit admin repository list. Confirm that an
   admin `RENOVATE_DRY_RUN` is in effect before releasing a run. `full` logs
   every planned write and is the normal choice. To narrow a fault, set it to
   `extract` (file detection only) or `lookup` (candidate versions as well).
   None of the three writes to the platform. Use `LOG_LEVEL=debug` temporarily and restrict log access.
3. Observe one discovery and execution cycle. Full dry run logs intended
   branch and PR operations. It still permits network activity and is no
   sandbox for repository code or operator actions. Pause further dispatch
   and account for active runs. Compare expected projects, paths, extracted
   values, lookup targets, groups and approval gates with redacted logs.
4. Independently compare platform branches, PRs, issues and webhooks before
   and after. Inspect denied connections and unexpected destinations. Stop
   on writes, leaked secrets, unexplained omissions or scope expansion.
   Isolate exposed credentials and correct the owning layer before retrying.
5. For an authorized rollout, remove dry run only on the pilot, verify one
   real proposal and exercise required checks before widening selection.
   To halt, pause the scheduler, inspect running jobs and queued work, and
   restore the last reviewed configuration with admin dry run enabled.
