---
name: ceph-s3
description: |-
  Run Ceph RGW as an S3 endpoint under Rook (CephObjectStore, CephObjectStoreUser, ObjectBucketClaim vs COSI, CephBucketTopic, multisite realms and zones): the RGW security fixes and their fallout (SigV4 hardening rejecting presigned PUTs and multisite forwarding, `rgw_sigv4_insecure`, `rgw_s3_client_max_sig_ver`), AWS SDK default checksums vs RGW (CRC64NVME), bucket index sharding and large-omap warnings, two-phase reshard, RGW accounts, and newer S3 behaviour changes.
when_to_use: |-
  Use for any radosgw or S3-on-Ceph task: reviewing an ObjectBucketClaim or bucket StorageClass, 403 AccessDenied or SignatureDoesNotMatch after an upgrade, presigned URLs failing, restic or AWS SDK checksum errors, bucket notifications, multisite sync status, reshard, lifecycle not running, radosgw-admin, or IAM on Ceph. Not for S3 against AWS itself; upgrades and CephX are `rook-ceph-best-practices`; RADOS health is `ceph-troubleshooting`.
---

# ceph-s3

Defaults read from `src/common/options/rgw.yaml.in` at v19.2.8, v20.2.6 and
v21.2.2; Rook docs at v1.21.3; tracker as cited. Check dates: `references/sources.md`.

Focus argument → section: `security` → §19.2.6 / 20.2.4 fixes;
`compat` → §AWS SDK checksums and §Tentacle S3 behaviour changes;
`sharding` → §Bucket index and resharding; `multisite` → SigV4 item 2, §Multisite sync status and
the Multisite row of §Rook object CRDs; `rook` → §Rook object CRDs. No
argument: match the symptom to a section heading.

## 19.2.6 / 20.2.4 RGW security fixes and their fallout

| CVE | What | Fixed |
|---|---|---|
| CVE-2026-54330 | SigV4 did not check that added `x-amz-*` headers on a presigned request were signed | 19.2.6, 20.2.4 |
| CVE-2026-39944 | STS session-token fields (`is_admin`, account type) could be bit-flipped → RGW admin | 19.2.6, 20.2.4 |
| CVE-2026-50152 | Any CephX key with `mon allow r` reads the whole mon config-key store (gateway credentials, certificates, LUKS keys) — after upgrading, rotate secrets kept there | 19.2.6, 20.2.4 |
| CVE-2025-30156 | CephX (cluster-wide, not RGW-only) — see rook-ceph-best-practices | 19.2.6, 20.2.4 |
| GHSA-hx7p-2crw-hxhc | Swift TempURL: a user with a write grant reads another user's objects by adding `X-Copy-From` (both URLs made with `radosgw-admin`, shared anonymous tenant) | 19.2.8, 20.2.6, 21.2.2 |

The SigV4 fix breaks two things:

1. **Clients sending an unsigned `Content-Type` or `x-amz-content-sha256`**
   (boto3 presigned PUTs with a content type, aws-sdk-php, minio-go — so
   restic, Thanos, Loki, Mimir): bare `403 AccessDenied`, `debug_rgw` 5 logs
   `Signature rejected` (trackers 79674, 79803). Fixed in 19.2.7,
   20.2.5 (pr#71364) and 21.2.0 (pr#71363): upgrade straight to 19.2.8, 20.2.6 or
   21.2.2, which also hold every fix above. Until then:
   `ceph config set client.rgw rgw_sigv4_insecure true`, runtime, no restart.
   Other unsigned `x-amz-*` headers fail on AWS too: fix the client.
   Mimir: per-version verdict and symptoms → `k8s-components-checker` → `compat/mimir.md`
   § Object storage; procedure → `mimir-upgrade`.
2. **Multisite.** Pre-fix zones sign forwarded requests improperly: set
   `rgw_sigv4_insecure: "true"` in every zone **before** upgrading. If
   forwarded requests (non-master → master, e.g. bucket create) still get
   `403 AccessDenied`, also set `rgw_s3_client_max_sig_ver: "2"` — Squid
   19.2.6 breaks forwarding even between all-19.2.6 zones (tracker 79698 →
   74579); fixed in 19.2.7, in Tentacle since 20.2.2 and in
   Umbrella 21.2.0, but Rook docs set both options on 20.2.4 too. Under Rook, put
   them in the CephObjectStore `gateway.rgwConfig` or `rook-config-override`.

Mons older than 19.2.6 / 20.2.4 do not know `rgw_sigv4_insecure`. To set it before
the upgrade use `rook-config-override` (`gateway.rgwConfig` fails with `failed to
set keys`) or `ceph config set … --force`.

Both workarounds re-open CVE-2026-54330: scope them to the affected
clients/zones and revert (`"false"` / `"-1"`) once everything runs a fixed
release.

## AWS SDK checksums

AWS SDKs released from early 2025 send checksums on every supported request
by default (`x-amz-checksum-*`, often trailing CRC32/CRC64NVME). RGW learned
CRC64NVME only in **Tentacle 20.2.0** (tracker 70040, ceph/ceph#61878); the
Squid backport (tracker 70736) is still **not shipped**.

On Squid, set the client to send checksums only when required:
`AWS_REQUEST_CHECKSUM_CALCULATION=when_required` and
`AWS_RESPONSE_CHECKSUM_VALIDATION=when_required` (env or SDK config), or
pin the SDK/tool to a version before the change.

## Bucket index and resharding

| Option | Default |
|---|---|
| `rgw_dynamic_resharding` | true |
| `rgw_max_objs_per_shard` | 100 000 |
| `rgw_max_dynamic_shards` | 1999 |
| `osd_deep_scrub_large_omap_object_key_threshold` | 200 000 keys |

- `LARGE_OMAP_OBJECTS` on an index pool means a deep scrub found a bucket
  index shard object holding more omap keys (about one per object) than
  `osd_deep_scrub_large_omap_object_key_threshold` (200 000). State that
  cause before the fix. Fix: `radosgw-admin bucket limit check`, then
  `radosgw-admin bucket reshard --bucket <b> --num-shards <n>`. The warning
  clears only after the next deep scrub of that PG.
- Squid: resharding a very large bucket blocks writes for minutes (clients
  see 5xx). Tentacle's two-phase reshard does the heavy copy before
  blocking. On Squid, reshard large buckets in a quiet window or pre-shard
  at creation.
- Multisite: never run `radosgw-admin reshard stale-instances rm` — the
  docs forbid stale-instance cleanup in multisite deployments.

## Multisite sync status

- `radosgw-admin sync status` on the non-master zone. "behind on N shards"
  still needs sync; "recovery" shards hit an error and are retried (usually
  transient lock contention). Persisting errors: `radosgw-admin sync error
  list`.
- 403 on forwarded requests (bucket create from a secondary) is the SigV4
  fallout above, not a sync fault.
- Never promote a zone to metadata master while its `sync status` shows
  metadata behind: the unsynced metadata changes are lost.

## Lifecycle and GC

- Lifecycle runs only in `rgw_lifecycle_work_time` (default `00:00-06:00`)
  with `rgw_lc_max_worker` 3. "Lifecycle not running" at midday is usually
  the window. Check `radosgw-admin lc list`; `radosgw-admin lc process` runs
  it now.
- Deleted objects' tail data waits `rgw_gc_obj_min_wait` (2 h) before GC;
  pool usage drops late by design. `radosgw-admin gc list --include-all`.
- Never `radosgw-admin bucket rm --bypass-gc` on a bucket whose objects
  were server-side copied (CopyObject) on releases before 19.2.4 / 20.2.1
  (Reef 18.2.8): silent corruption of the shared tail objects (tracker
  73348).

## Tentacle S3 behaviour changes

- `LastModified` is truncated to the second for AWS parity — timestamps on
  existing objects can appear to move backwards after the upgrade; sync
  tools comparing mtimes may re-copy.
- `GetObjectAttributes` is supported.
- Tenant-level IAM APIs (CreateRole, PutRolePolicy, PutUserPolicy) and
  STS Lite / `GetSessionToken` are deprecated in favour of RGW accounts.
- New EC pools default to ISA-L — relevant for EC data pools.
- Umbrella 21.2.1+: S3 Select (`SelectObjectContent`) is disabled and
  deprecated; move the filtering to the client before the upgrade.
- Squid → Tentacle under Rook before v1.20.8 / v1.19.12: RGW rolls before
  the OSDs finish, breaking multipart uploads in the window (rook#18367) —
  upgrade Rook first; see rook-ceph-best-practices.

## Rook object CRDs

| Need | Use | Status (v1.21.3) |
|---|---|---|
| Bucket for an app | `ObjectBucketClaim` + StorageClass | Stable, documented default |
| Kubernetes-native buckets | COSI (`CephCOSIDriver`, `BucketClaim`) | **Experimental**; the COSI controller repo has moved — take the URL from the current Rook `cosi.md` |
| Users and keys | `CephObjectStoreUser` (`spec.keys` to supply keys) | Stable; since v1.17 undeclared extra keys are purged |
| RGW accounts / IAM | `CephObjectStoreAccount`, `accountRef` on users | **Experimental — only works with `quay.ceph.io/ceph-ci/ceph:main`**, no released Ceph |
| Notifications | `CephBucketTopic` + `CephBucketNotification` | Kafka SASL via `mechanism` + secret refs; topics are owned by their creating user. Below Rook v1.21.5 whoever creates an ObjectBucketClaim can change notifications on another namespace's bucket (GHSA-j2pg-5qw9-w5c6): no tenant claims there |
| Multisite | `CephObjectRealm` / `ZoneGroup` / `Zone` | Set the multisite SigV4 workaround above before upgrading to 19.2.6+ / 20.2.4+ |

## References

- `references/sources.md` — every source with its verification stamp.
- Sibling skills: `rook-ceph-best-practices`, `ceph-troubleshooting`,
  `ceph-performance`.
