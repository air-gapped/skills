# Place and trace configuration

For a normal conflict read from low to high priority.

1. Renovate defaults.
2. Global (robot/admin) file → additional file → environment → CLI.
3. Inherited configuration, if enabled.
4. Presets resolved for the repository.
5. Explicit repository settings, typically `renovate.json` on the default branch.
6. Forced settings: `force`, and by default every CLI argument (`forceCli`).

Later values replace earlier ones unless the option is mergeable. For
example, `packageRules` accumulate. Inspect all matching rules in order.
A preset resolved within a layer contributes defaults below that layer's
explicit keys.

| Put it here | Decision |
|---|---|
| Robot | Choose `platform`, `endpoint`, secret-backed `token`, `repositories` or `autodiscoverFilter`, `internalHostAccess` and `dryRun`. Repository config cannot disable admin dry run. Self-hosted-only keys there are ignored and may cause a config issue. |
| Inherited | Enable `inheritConfig` on the robot for organization defaults even without an explicit preset reference. It defaults off. Inherited config accepts repository keys and selected admin options including `onboarding` and `requireConfig`. Neither belongs in a repository file. |
| Shared preset | Prefer a visible `extends` in each repository for common grouping, schedules and policy. Seed that reference via `onboardingConfig` when onboarding. Review changes against representative consumers. |
| Repository | Keep local paths, file patterns and exceptions here. `includePaths` is a repo or manager option even though `RENOVATE_INCLUDE_PATHS` exists. `fetchChangeLogs` works at the root or in package rules. |

For a small fleet one option is to keep just credentials, selection and
run controls on the robot and all update policy in each repository. With
`onboarding: false` and `requireConfig: "required"`, unconfigured repositories
are skipped. With the defaults (true and required) expect onboarding PRs.
With onboarding off, `optional` processes repositories even without config,
and `ignored` bypasses repository config altogether.

## When the apparent winner loses

- Check `force` and CLI arguments first. `forceCli` defaults to true, moving
  CLI settings into forced config. Reserve `force` for deliberate overrides.
  Inspect matching objects in `repositories` for per-repository overrides.
- `globalExtends` resolves immediately in global config. Ordinary global
  `extends` travels to repository resolution, where `ignorePresets` can
  exclude presets. Inherited presets have already resolved and cannot be
  excluded that way.
- Admin `allowedEnv` limits names a repository can set via `env`.
  `hostRules` merge, but an admin decision on `enabled` for a host wins.
  Internal access grants have [separate restrictions](first-run.md).
- For environment settings use the documented `RENOVATE_*` names,
  comma-separated simple lists and JSON for objects or lists of objects.
  Compare redacted file, environment, CLI and final config in debug logs.

**Example.** If the bot scans unrelated charts, check whether the intended
repository file is on the default branch and loaded. Put
`"includePaths": ["apps/catalog/**"]` there if only that tree is in scope.
A robot-wide path default would also affect other repositories. A discovery
filter selects repositories and cannot narrow the files inside one.
