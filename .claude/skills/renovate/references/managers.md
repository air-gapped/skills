# Find the file that owns the version

Trace the build from input to rendered artifact. For each expected edit
record path, manager, dependency name, current value, datasource and registry.
If extraction is empty check `includePaths`, `enabledManagers` and
`managerFilePatterns`. If extraction succeeds, check the selected registry,
credentials, version format and policy before writing another matcher.

## Helm and Argo CD

| Input | Check |
|---|---|
| Chart dependency | `helmv3` looks for `Chart.yaml` or `Chart.yml`. Inspect the dependency repository and aliases. Check `Chart.lock` with the same Helm tooling used in CI. |
| Image in values | `helm-values` looks for `values.yaml` or `values.yml` and conventional structures such as `image.repository` with `image.tag`, using the Docker datasource. Add patterns for overlays. Matching a file alone cannot teach the extractor a custom key layout. |
| Argo CD application | `argocd` has no default file patterns. Trace each source's `repoURL`, `chart` and `targetRevision`. An HTTP Helm chart uses the Helm datasource, OCI charts use Docker, and a Git source uses Git tags. A tracking branch is a poor candidate for a chart version rule. |
| Image in a plain manifest | `kubernetes` has no default file patterns. It also proposes `apiVersion` changes. |
| `requirements.txt` with hashes | `pip-compile` has no default file patterns. See [below](#compiled-python-requirements). |

For example, extend file discovery with narrow paths.

```json
{
  "helm-values": {"managerFilePatterns": ["/^apps/[^/]+/values-prod\\.ya?ml$/"]},
  "argocd": {"managerFilePatterns": ["/^applications/.+\\.ya?ml$/"]}
}
```

Check one matched overlay and one excluded fixture. Confirm a chart bump
changes the chart reference and a separate image bump changes the intended
tag. If both tools and generated manifests repeat the same version, establish
which input survives regeneration.

## Makefile-driven charts

If the build fetches a chart using a Make variable, update that variable.
For a root Makefile with a single literal assignment such as
`CATALOG_CHART_VERSION := 1.2.3`, use this example for a classic Helm index.
Replace the chart name and registry URL placeholder before use.

```json
{
  "customManagers": [
    {
      "customType": "regex",
      "managerFilePatterns": ["/^Makefile$/"],
      "matchStrings": [
        "(?:^|\\n)CATALOG_CHART_VERSION[ \\t]*:=[ \\t]*(?<currentValue>[0-9]+\\.[0-9]+\\.[0-9]+)[ \\t]*(?:\\r?\\n|$)"
      ],
      "depNameTemplate": "catalog",
      "datasourceTemplate": "helm",
      "registryUrlTemplate": "<absolute-helm-index-base-url>"
    }
  ]
}
```

The regex manager scans a whole file. Use explicit line boundaries, double
escapes in JSON and RE2-compatible expressions without lookahead or
backreferences. Include `custom.regex` if restricting `enabledManagers`.
The manager reads raw text and expands no Make variable. If the chart
reference is built from variables, write the full name in `depNameTemplate`.
One expression follows one order of assignments. Add a manager entry per order.
For a different format, capture the current value and supply dependency
name and datasource through captures or templates. Revisit versioning for
nonstandard tags.

Check the sample extracts exactly once and ignores commented assignments,
other variables and prerelease suffixes. Run the existing trusted render
step in isolated CI. Compare generated files, chart lock and checksums as
applicable. If the assignment changes but the rendered artifact does not,
trace overrides before approving. Avoid granting the bot broad command
execution just to regenerate files.

## Compiled Python requirements

`pip-compile` covers both `pip-compile` and `uv pip compile`. Point its
`managerFilePatterns` at the compiled `.txt` file, never the `.in` file.
Renovate re-runs the command it reads from the file's header, so the header
decides whether the file is supported:

- Join each option and its value with `=`. `--output-file requirements.txt`
  is refused, `--output-file=requirements.txt` works.
- Use only options on the manager's allowlist. `--no-annotate` and
  `--no-header` are refused, although both tools accept them.
- Name every source file. Keep the `.in` file in the repository.

```text
#    uv pip compile requirements.in --generate-hashes --python-version=3.13 --output-file=requirements.txt
```

A refused option appears only as a `pip-compile error` warning in the log, and
the file yields no dependencies. Regenerate the file
with a corrected command and check that the pins are unchanged. The
`pip_requirements` manager matches the same file by default. Turn it off for
that file only:

```json
{
  "pip-compile": {"managerFilePatterns": ["/^services/api/requirements\\.txt$/"]},
  "packageRules": [
    {
      "matchManagers": ["pip_requirements"],
      "matchFileNames": ["services/api/requirements.txt"],
      "enabled": false
    }
  ]
}
```
