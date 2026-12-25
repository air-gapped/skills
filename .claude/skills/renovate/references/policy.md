# Choose the update gate

Decide which failure the gate must catch. Start from the effective preset
and rules, including exceptions for vulnerability alerts. A single repository
can use both paths below. Keep their matches disjoint.

## Application with a reliable pre-merge signal

Require a passing test suite or isolated canary on the candidate commit.
For a canary, compare health and errors with a baseline for a defined interval.
Report failure or missing data as a blocking check. Prove a failing change
cannot merge and that the bot cannot bypass protection. A canary that only
starts after merge cannot provide this gate.

This example opts in only a pair of related application libraries for patch
updates. Replace the illustrative names with verified package names.

```json
{
  "automerge": false,
  "packageRules": [
    {
      "matchManagers": ["npm"],
      "matchPackageNames": ["@sample/client", "@sample/types"],
      "matchUpdateTypes": ["patch"],
      "groupName": "client and types",
      "minimumReleaseAge": "3 days",
      "automerge": true
    }
  ]
}
```

Group changes that must pass and roll back together. Split unrelated updates
when failures would be hard to attribute. All matchers in a rule must pass.
Multiple matching rules merge and later ones can override earlier settings.
Check the entire group and test a negative case such as a major update.
`groupName` accepts templates: `"groupName": "{{parentDir}}"` gives one group
per directory without a rule for each. Packages that only install together
also need `"separateMajorMinor": false`, or their majors arrive apart.

`automerge` defaults to false. With `platformAutomerge` (default true on
supported platforms), configure actual required checks on the target branch.
To enforce a merge window via `automergeSchedule`, set `platformAutomerge`
to false and ensure the runner visits during that window.

## Coupled platform components

For a platform-only repository consider this policy. In a mixed repository
move the two keys into a rule limited by `matchFileNames` to the platform tree.

```json
{
  "dependencyDashboardApproval": true,
  "automerge": false
}
```

Approval automatically enables the Dependency Dashboard issue. Provide issue
access and assign a regular review cadence. On GitLab, Renovate finds only
issues its own user created unless `ignorePrAuthor` is set. After a change of
token identity it opens a second dashboard: close the old one. The checkbox releases the PR for
creation. Keep a separate merge review. GitHub vulnerability remediation PRs can
bypass this wait, grouping, schedules and age under `vulnerabilityAlerts`
defaults. Triage them promptly through the same compatibility review.

1. Capture the running Kubernetes version, planned next minor, component
   editions and versions, chart-to-application mapping and actual image pins.
2. Compare the candidate with vendor support matrices, chart `kubeVersion`
   constraints and release notes. Check dependent controllers, API removals,
   CRD migrations, mandatory intermediate stops and rollback constraints.
3. Where available, use `k8s-components-checker` for a supported community
   stack survey. Check its evidence dates. Read warnings against the component
   notes and treat unknown inputs as unevaluated. Otherwise do the same
   comparison manually with current or mirrored evidence.
4. Record the supported intersection across current and planned versions,
   sources, upgrade order and blockers. Hold on conflicts or missing evidence.
   Approve a compatible proposal, then verify the exact PR diff and test the
   upgrade order before a human merge. Recheck if the candidate changes.

## Skip a bad release, keep the next

`"enabled": false` hides every later fix as well. Exclude the one version with a
negated expression, and note in `description` when to remove the rule.

```json
{
  "packageRules": [
    {
      "description": "2.0.0 loses data; remove after 2.0.1 is in",
      "matchPackageNames": ["registry.example.com/team/app"],
      "allowedVersions": "!/^v?2\\.0\\.0(-|$)/"
    }
  ]
}
```

A rule cannot hold both `allowedVersions` and `matchUpdateTypes`.

For container tags Renovate reads the text after the first hyphen as a
compatibility suffix and never changes it. If the publisher drops or renames
the suffix (`1.4.0-cuda` to `1.5.0`), no update is proposed and nothing looks
wrong. Compare the registry's newest tag with the proposal, and let `versioning`
accept both forms, for example
`regex:^v?(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)(-cuda)?$`.

## Control timing independently

Operator cron starts discovery. Repository `schedule` limits branch creation
when Renovate actually runs. For example, `"timezone": "Etc/UTC"` and
`"schedule": ["* 0-4 * * 1-5"]` allow weekday creation from 00:00 until
05:00 UTC. Use a wildcard minute and allow for queue delays. Existing branches
can still update outside the window unless `updateNotScheduled` is false.

A narrow schedule and the limit on open PRs can starve an update. When
`prConcurrentLimit` (default 10) is reached, the run holds the rest, and an
update that is only due once a week waits another week. Patches sort before
minors, so the same update can lose every time, and no PR says so. Give
the weekly rule `"prConcurrentLimit": 0` and `"prHourlyLimit": 0` (0 means no
limit) or a higher `prPriority`, and look for held branches in the log or the
Dependency Dashboard.

`minimumReleaseAge` evaluates each release timestamp. From 44.96.0
`minimumReleaseAgeBuffer` adds 30 minutes by default. If a candidate stays
pending, inspect timestamp availability at the mirror. With the default
`minimumReleaseAgeBehaviour` of `timestamp-required`, missing timestamps
cannot establish stability. Only choose `timestamp-optional` if accepting
undated releases is intentional. Use schedules to control frequency.
