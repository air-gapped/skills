# Day-2 operations

Holds at upstream tag `v2.0.3` (`docs/administrator.md`); issue states and
check dates in `sources.md`.

- [What triggers a rolling update of Spilo pods](#what-triggers-a-rolling-update-of-spilo-pods)
- [In-place major version upgrades](#in-place-major-version-upgrades)
- [Maintenance windows](#maintenance-windows)
- [Pod Disruption Budgets](#pod-disruption-budgets)
- [Delete protection](#delete-protection)
- [Password rotation in K8s secrets](#password-rotation-in-k8s-secrets)
- [Physical backups, clones and standby clusters](#physical-backups-clones-and-standby-clusters)
- [Logical backups](#logical-backups)
- [Connection pooler](#connection-pooler)
- [Configuration hygiene worth auditing](#configuration-hygiene-worth-auditing)
- [Triage a stuck or failing `postgresql` CR](#triage-a-stuck-or-failing-postgresql-cr)
- [Open issues worth knowing](#open-issues-worth-knowing)

## What triggers a rolling update of Spilo pods

The StatefulSet is **replaced** when annotations, `volumeClaimTemplates`, or
template volumes change. It is replaced **and rolled** when any of these
differ:

- container: name, ports, image, resources, env, envFrom, securityContext, volumeMounts
- pod template: labels, annotations, service account, securityContext, affinity, priority class, termination grace period

Changes to `SPILO_CONFIGURATION` under `bootstrap.dcs` are **excluded** from
the diff — they go through Patroni's REST API after a restart of all
instances.

The operator logs the *reason* for a rolling update at `info` and the full
StatefulSet spec diff at `debug` (view with `echo -e`; expect noise, since the
operator's PodTemplate is not defaulted the way Kubernetes will default it).

The `docker_image` blast radius and the blast-radius count command are in
SKILL.md §"The four things that cause unplanned downtime", item 3. One nuance
belongs here rather than there: `enable_lazy_spilo_upgrade: true` is worth
enabling when nodes rotate on their own schedule, because the deferred
switchover then happens during a reboot that was going to occur anyway.

## In-place major version upgrades

- Requires `PGVERSION` in the pod env — `enable_pgversion_env_var`, default on
  since v1.6.0.
- `major_version_upgrade_mode`: `manual` (default — editing `version` in the
  manifest triggers it), `full` (the operator auto-upgrades anything below
  `minimal_major_version` up to `target_major_version`), `off`.
- **`full` creates drift**: the operator does not patch the version back into
  the manifest, so desired and actual state diverge.
- With `off`, upgrade by hand from inside the primary pod:
  `python3 /scripts/inplace_upgrade.py N`, where N is `numberOfInstances`.
  Usually well under a minute. **Irreversible once `pg_upgrade` is called.**
- The outcome is recorded as an annotation on the PostgreSQL resource:
  `last-major-upgrade-success` or `last-major-upgrade-failure`, valued with a
  timestamp. **A failure annotation blocks all retries on subsequent syncs** —
  clear it by reverting the manifest `version` back to the current version.
- Minor version upgrades mean a new Spilo image, hence a rolling update with a
  switchover (planned failover) — normally under 5s, but clients must
  reconnect.

## Maintenance windows

If `maintenanceWindows` are set (per-manifest, or globally from v2),
major-version-related pod rotation is deferred to those windows. They must be
**at least twice `resync_period`** (default 30m, so a 60m minimum window) or
the operator may never get a chance to act.

Note that `enable_maintenance_windows` becoming `true` constrains nothing on
its own — without defined `maintenance_windows` it is an empty switch.

## Pod Disruption Budgets

Two PDBs by default:

- **Primary PDB** — `MinAvailable: 1`, selector includes `spilo-role=master`
  when `pdb_master_label_selector` is on. Stops the last running instance
  being evicted.
- **Critical-operations PDB** — `MaxUnavailable: 0`, selector
  `critical-operation=true`. The operator labels all Spilo pods with this
  during a major version upgrade. Because the labelled set is usually empty,
  `MaxUnavailable: 0` expresses "freeze" without leaving an unsatisfiable
  budget — which used to keep `KubePdbNotEnoughHealthyPods` firing forever.
  Added in v1.15.0.

Both relax only when a cluster is scaled to 0 instances, or when
`enable_pod_disruption_budget` is off. Disabling avoids blocking managed-K8s
node upgrades, at the cost of longer database downtime.

Cordon first and let the primaries move before draining. Once a node is
unschedulable (and lacks any `node_readiness_label`), the operator moves its
primaries off within `master_pod_move_timeout` (20m). A cluster with a
replica gets a switchover; a single-instance cluster gets its pod recreated
elsewhere, with downtime. Before v2.0.3 the first failed attempt (for example,
no synced standby yet) ended the move for good, so the primary stays and holds
the drain (#3179). Uncordon and re-cordon to retry, or switch over by hand.

## Delete protection

`delete_annotation_name_key` and `delete_annotation_date_key` (date in
`YYYY-MM-DD` form). **Unset by default, which means no delete protection at
all** — any `kubectl delete postgresql` takes the cluster. Either or both keys
can be used. Turn this on before it is needed, not after.

## Password rotation in K8s secrets

Off by default. `enable_password_rotation: true` makes the operator refresh
credentials in the K8s secrets of `LOGIN` roles that have one — manifest roles
and the default users from `preparedDatabases`. Interval:
`password_rotation_interval`, default `90` days, minimum 1.

**Rotation creates a new role, it does not change the old one's password.** On
each rotation the secret's username *and* password are replaced, pointing at a
freshly created user named after the original role plus the rotation date in
`YYMMDD` form. Privileges are inherited, which is the trap: **migration scripts
must still grant and revoke against the original role**, never the dated one.
The next rotation timestamp (RFC 3339, UTC) is written into the secret too.

Four categories are deliberately excluded — infrastructure role secrets
(rotation belongs to the infrastructure), Team API roles using OAuth2/JWT (no
secret exists), database owners (object ownership cannot be inherited), and the
system users `postgres`, `standby` and `pooler`.

Shortening the interval does not take effect immediately: it only applies once
the already-scheduled next rotation date is further away than the new interval.

## Physical backups, clones and standby clusters

Spilo ships WAL-E and WAL-G. Out of the box WAL-E pushes WAL and backups
(`USE_WALG_BACKUP: true` only on Azure and SSH), WAL-G restores on S3, Azure
and SSH (`USE_WALG_RESTORE`); a basebackup runs nightly at 01:00 UTC
(`BACKUP_SCHEDULE`) and 5 are kept (`BACKUP_NUM_TO_RETAIN`). Configure the
archive in `configuration.aws_or_gcp`: `wal_s3_bucket`, `aws_region`, and
`kube_iam_role` or, on EKS, `irsa_role_arn` (both may coexist while pods
rotate).

Two S3 settings that break backup or restore without an error at apply time:

- **`WAL_S3_BUCKET` overridden in `pod_environment_configmap`** — also set
  `WAL_BUCKET_SCOPE_PREFIX: ""`, or restores and clones cannot find the
  basebackups.
- **`AWS_REGION` together with `AWS_ENDPOINT` or `WALE_S3_ENDPOINT`** — WAL-E
  backups fail. Set `USE_WALG_BACKUP: "true"`.

Prove the archive works from inside a Spilo pod before relying on it:

```bash
envdir /run/etc/wal-e.d/env wal-g backup-list   # basebackups Spilo can see
envdir /run/etc/wal-e.d/env /scripts/postgres_backup.sh /home/postgres/pgdata/pgroot/data  # push one now
```

**Point-in-time recovery is a clone.** Create a new `postgresql` (new name)
with `spec.clone`: `cluster` (source name), `uid` (the source CR's
`metadata.uid` — the archive path is keyed on it) and `timestamp` with an
explicit offset (`2026-12-01T12:00:00+00:00`). Non-AWS S3 adds
`s3_wal_path`, `s3_endpoint`, `s3_access_key_id`, `s3_secret_access_key`,
`s3_force_path_style` under `clone`. Without `timestamp` the operator
instead runs `pg_basebackup` against the source's Service: same namespace
only, and it loads the source. Credentials passed through custom pod env need
a `CLONE_` copy of each variable (`STANDBY_` for standby clusters).

**Restore in place** (same name, so clients need no change) means stopping
writes, deleting the `postgresql` CR, and re-creating it with a `clone`
section naming itself and its *original* UID. The old archive stays under the
original UID, so a retry is possible — but restore to a temporary clone first
to find the right timestamp.

**Standby clusters** need the same Postgres major as the source.
`spec.standby` takes `s3_wal_path` or `gs_wal_path` (mutually exclusive)
and/or `standby_host` (+ `standby_port`, default 5432). With `standby_host`,
or with standby replicas, copy the source's credentials into the standby's
secrets first, or users cannot log in and the sync fails. Promote by removing
the `standby` section (rolling update, then Patroni promotes). Never add
`standby` to a running cluster: it goes read-only and does not resync —
delete and re-create instead.

## Logical backups

Per-cluster, off by default — set `enableLogicalBackup: true` in the cluster
manifest. The operator manages a K8s CronJob that spawns a batch job running a
single pod; it updates the CronJob during Sync when the schedule changes, using
the job name as the identifier.

**These are not a substitute for basebackups and WAL archiving.** The operator
cannot restore them automatically and they give no point-in-time recovery —
treat them as SQL snapshots for reloading into an empty test cluster. The
stock image runs `pg_dumpall` (which needs superuser, and runs on a replica
where possible) and uploads compressed, encrypted output to S3.

Four operational consequences worth planning for:

- **The operator never removes old backups.** Retention is somebody else's job.
- **Monitor the CronJob separately.** K8s cron jobs can miss runs, and upstream
  states explicitly that such monitoring is outside operator responsibility.
- **RBAC must allow `cronjobs` in the `batch` API group** for the operator
  service account, or the feature silently does nothing.
- A custom image must tolerate pod restarts and simultaneous invocations of the
  cron job. Pod-template resources default to the Spilo pod values when unset.

## Connection pooler

Off by default. Two independent flags, either usable alone:

```yaml
spec:
  enableConnectionPooler: true          # pooler in front of the master
  enableReplicaConnectionPooler: true   # pooler in front of the replicas
```

The master pooler is reachable on its own service, `{cluster-name}-pooler`.
Per-cluster tuning goes under `spec.connectionPooler` (`numberOfInstances`,
`mode: session|transaction`, `schema`, `user`, `resources`); the default
configuration is adequate for most deployments.

Two behaviours that surprise: the `connectionPooler` section alone is enough —
`enableConnectionPooler` is not required when it is present — but the flag
still works as an on/off switch that **removes the pooler while keeping its
configuration**. And in v2 the pooler image moved off
`registry.opensource.zalan.do` to
`ghcr.io/zalando/postgres-operator/pgbouncer:<ver>`, so any pinned pooler image
from a v1 values file must be re-pointed.

Note the pooler interacts with the scram bug in `upgrade-v1-v2.md` (#3170):
pgbouncer doing SCRAM pass-through with `auth_query` breaks when the operator
rewrites role passwords every sync cycle.

From v2.0.3 the pooler's pgbouncer `auth_type` is the cluster's
`password_encryption` (unset or unrecognised -> `scram-sha-256`); earlier
releases hard-code `md5`. To keep md5-only clients working behind the pooler,
set `password_encryption: md5` under `spec.postgresql.parameters`, then
restart the operator so the database passwords follow.

## Configuration hygiene worth auditing

Four defaults that commonly sit wrong in long-lived deployments:

- **No delete protection.** See above. The single highest-value flag most
  deployments leave off.
- **`enable_patroni_failsafe_mode: false`.** With it off, a DCS outage can
  demote a healthy primary. Enable it *before* a DCS migration, not after.
- **Plaintext S3 credentials in values files.** `logical_backup_s3_access_key_id`
  and `logical_backup_s3_secret_access_key` are frequently pasted into values
  files (and again as env in the UI chart's values). Upstream supports
  `logical_backup_cronjob_environment_secret` instead. Related: **#3161 (open)**
  — credentials are exposed as env vars rather than read-only mounts.
- **`workers` below the cluster count.** See `upgrade-v1-v2.md` — this turns a
  routine upgrade into a repeated-rolling cascade.

## Triage a stuck or failing `postgresql` CR

1. `kubectl get postgresql -A` — the STATUS column is
   `.status.PostgresClusterStatus`: `Creating`, `Updating`, `Running`,
   `CreateFailed`, `UpdateFailed`, `SyncFailed`, `Invalid`, or empty
   (the operator has not processed it).
2. `kubectl describe postgresql <name>` — the operator posts the failing
   error as a Warning event (reason `Create`, `Sync` or `Delete`), and
   every switchover as a `Switchover` event (`... FAILED: <err>` on failure).
3. The operator log, filtered to the cluster:
   `kubectl logs deploy/postgres-operator | grep '<ns>/<name>'` (the
   `cluster-name` field).

`Invalid` means creation stopped: either the name failed validation — it
must be `<spec.teamId>-<name>` (prefix compared case-insensitively), at most
58 characters, DNS-1035, and nothing is created until it is fixed — or
creation errored, with the text in the `Create` Warning event. A
`SyncFailed` cluster is retried on the next `resync_period` (30m); fix the
cause from the event text, then confirm `Running` after that sync.

## Open issues worth knowing

- **#3163 (open)** — the v2 upgrade cascade: slow `/readyz`, concurrent
  operators, worker starvation. Covered in `upgrade-v1-v2.md`.
- **#3161 (open)** — credentials exposed as env vars rather than read-only
  mounts.
- **#3151 (closed on master, not in any release; v2.0.3 still has it)** — the
  operator queues nothing when a cluster's controller ID changes to its own;
  the cluster waits for the next `resync_period`. Matters for the per-cluster
  DCS migration path.
- **#3157 (open)** — the UI cannot select a namespace for new clusters and
  does not display clusters from other namespaces.
- **#3168 (open)** — proposal to protect operator CRDs with a finalizer.
- **#3162 (closed)** — secrets were still deleted with
  `enable_secrets_deletion: false` combined with `enable_owner_references:
  true`. Worth knowing if that combination is ever adopted.

The most-discussed open issues are all long-standing feature requests
(monitoring #264 from 2018, Vault integration #847, custom collation #375);
none bear on upgrades or day-2 operations.
