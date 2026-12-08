# Testing the patch skill

Smoke tests for a maintainer after editing the skill. Not needed during a run.

Static mode against any repo with known findings — run the loop end to end:

```
/vuln-scan <target-dir>
/triage <target-dir>/VULN-FINDINGS.json --repo <target-dir> --auto
/patch TRIAGE.json --repo <target-dir> --top 3
```

Expected: one diff per top finding under `PATCHES/bug_NN/`, each
`verified: "static_review_only"` with a `review` ACCEPT/REJECT verdict and a
style score. Spot-check that ACCEPTed diffs are minimal, root-cause fixes that
match surrounding style.

Execution-verified mode requires an external harness (see
`../../vuln-scan/HARNESS.md`). Point `/patch` at a harness `results/<target>/<ts>/`
directory; it delegates to `vuln-pipeline patch`, surfaces
`verified: "ladder_passed"` per bug, and copies diffs into `./PATCHES/`.
