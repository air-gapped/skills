# Improvement backlog — llm-d-best-practices

## Open

- **v1.2 release: InferenceObjective v1alpha2 removal, vllmgrpc-parser timeline, Active-Active RFC outcome.**
  Re-read the upgrade table and the scaling reference against the v1.2.0 router notes.
  Blocker: llm-d v1.2.0 not released.
- **Precise routing snapshots replacing replay (router #4981).** Update
  `podDiscoveryConfig` guidance once snapshots ship in a release.
  Blocker: not merged in a release.

## Discard guards

- Do not name the WVA (Workload Variant Autoscaler) as a current autoscaling path; it is
  deprecated with no v1.1 controller image. KEDA on EPP metrics is the path.
- Do not tell readers to align `PYTHONHASHSEED` or the vLLM hash algorithm with the EPP for
  precise routing on v1.x; the index recomputes keys from tokens. Block size must still match.
- Do not describe `zmqEndpoint` as the way to receive KV events; per-pod discovery is the
  supported mode.
- Do not reference sim tags `v1.2.0`/`latest` as stable; pin by digest.
- Do not add an alpha/smoothing parameter to weighted-fair-share; it has none.

## Decided

- Standalone plugin, not part of the vllm or sglang suites: llm-d fronts both engines.
- Engine-level KV connector, NIXL, LMCache and HiCache detail stays in their own skills;
  this skill links to them.
