# Data transfer: Redis → Valkey

Facts verified 2026-12-09. Version-gate everything here against the actual
source/target versions before running.

## Table of Contents
- [Decision tree](#decision-tree) — pick method by source version + data class
- [Physical: REPLICAOF live cutover](#physical-replicaof-live-cutover-source--72x-only) (≤ 7.2.x only)
- [Physical: RDB file copy](#physical-rdb-file-copy-source--72x-only) (≤ 7.2.x only)
- [Logical: RedisShake](#logical-redisshake-any-redis-version--any-valkey) — any version, incl. air-gap delivery
- [Logical: rdb-cli](#logical-rdb-cli-offline-any-rdb-version) — offline, any RDB version
- [Verification checklist](#verification-checklist-any-method)

## Decision tree

```
Source Redis version?
├── ≤ 7.2.x ──► physical methods OK (REPLICAOF live, or RDB copy offline)
└── 7.4 / 8.x ──► logical replay only (RedisShake live, rdb-cli offline)
                  — REPLICAOF/DUMP/RESTORE/MIGRATE WILL FAIL (RDB v12)

Data class?
├── cache ────────► fresh start; skip transfer entirely
├── sessions ─────► fresh start acceptable (users re-auth once)
└── queues/state ─► transfer required, OR drain queues to empty first
                    (maintenance mode + wait for workers) then fresh start
```

Target Valkey major matters too: Valkey 9 writes RDB v80 (9.2: v81) — once data lands
on 9.x there is no path back to Redis or Valkey 8 (archive the last Redis
RDB as the rollback artifact). Choosing Valkey 8.1.x as an intermediate
target keeps snapshots at v11 (Redis-7.2-compatible) if a rollback window
matters more than 9.x features. A physical method into the 9.1 line needs
**9.1.3+**: 9.1.0–9.1.2 reject or misparse Redis-written listpack entries of
exactly 16383 / 2097151 / 268435455 bytes (pitfall 1).

## Physical: REPLICAOF live cutover (source ≤ 7.2.x only)

On the (empty!) Valkey target:

```
valkey-cli REPLICAOF <redis-host> 6379
valkey-cli CONFIG SET masterauth <password>     # if source requires auth
valkey-cli INFO replication                     # wait: master_link_status:up
# compare master_repl_offset on both sides until converged
```

Cutover: quiesce writers → confirm offsets equal → `REPLICAOF NO ONE` →
repoint apps. Danger reminders:

- The replica **flushes itself before validating** the incoming RDB
  (valkey-io/valkey#2588) — never run this against a Valkey that already
  holds data, and never "just try it" from a 7.4+ source.
- TLS must match on both sides if the source uses it.
- If the source is Sentinel-managed, replicate from the *current master*
  and quiesce failovers (or Sentinel may repoint the source mid-sync).

## Physical: RDB file copy (source ≤ 7.2.x only)

```
redis-cli BGSAVE
redis-cli LASTSAVE          # poll until timestamp advances
# stop Redis (or stop writes), copy dump.rdb into the Valkey data dir
```

**Critical**: start Valkey with AOF **disabled** for the first boot
(`appendonly no`) — if AOF is enabled, the (empty) AOF takes precedence and
the RDB is silently ignored. Re-enable AOF after verifying data, on the
running server, then persist the setting:

```
valkey-cli CONFIG SET appendonly yes   # AOF rewrite from the loaded dataset
valkey-cli INFO persistence            # wait: aof_rewrite_in_progress:0,
                                       # aof_rewrite_scheduled:0,
                                       # aof_last_bgrewrite_status:ok
# only now set appendonly yes in the chart values / valkey.conf
```

Changing the config and restarting instead starts from an empty AOF and
loses the data.

**An instance that booted empty overwrites `dump.rdb` when it stops.**
`SHUTDOWN` and SIGTERM perform a blocking SAVE if any save point is
configured, and the built-in default is `save 3600 1 300 100 60 10000`.
Before scaling down or restarting a pod that came up empty, copy
`dump.rdb` out of the PVC (or keep the source Redis PVC untouched) and
check its size after the pod stops.

## Logical: RedisShake (any Redis version → any Valkey)

RedisShake decodes source data itself and re-issues plain commands, so RDB
version is irrelevant. v4.9.0 supports Redis 2.8–8.12.x and Valkey 8.x–9.2.x,
standalone / master-replica / Sentinel / cluster on both ends; use v4.9.0 or
newer for a Redis 8.6+ source or a Valkey 9.2 target.

Three readers (pick one in `shake.toml`):

| Reader | Mode | Use for |
|---|---|---|
| `sync_reader` | attaches like a replica (PSYNC), parses the RDB stream itself, then replays incremental commands continuously | near-zero-downtime: keep the target in sync while repointing apps one at a time |
| `rdb_reader` | reads a dump.rdb file | offline window, file in hand |
| `scan_reader` | SCAN + read + rewrite | when PSYNC is not permitted (managed services) |

Minimal live-sync config:

```toml
[sync_reader]
address = "<redis-master>:6379"      # current master, not the sentinel port
password = "<source-password>"

[redis_writer]
address = "<valkey-master>:6379"     # resolve via SENTINEL get-master-addr-by-name first
password = "<target-password>"
```

**Redis 8.x source: rewrite every key as commands.** Redis 8 and Valkey 9 use
different RDB type ids (type 22/23, streams), so RESTORE across engines fails
with `ERR Bad data format`. Set in `shake.toml`:

```toml
[advanced]
target_redis_proto_max_bulk_len = 0   # default 512000000; 0 = no RESTORE, all keys as plain commands
```

This sends more commands (slower full sync) and overwrites existing target
keys. Redis-only types have no Valkey equivalent and cannot be copied: set
member expiry (8.12), sparse arrays (8.8+), roaring bitmaps, vector sets,
unknown modules. Inventory them on the source before the cutover and filter out the
engine-specific commands from the incremental stream.

Operational caveats (from the maintainers):
- **No resume** — a restart means a full re-copy. Size the window accordingly.
- **Panics on topology change** (failover, resharding) on either end mid-run
  — quiesce Sentinel failovers for the duration (e.g. `SENTINEL SET <group>
  down-after-milliseconds 3600000` temporarily, restore after; or simply
  accept the re-run risk on small datasets).
- One-shot migration tool, not a permanent replication bridge.
- Verify after: `DBSIZE` both sides, sample keys incl. TTLs (`TTL`,
  `PTTL`), type spot-checks (`TYPE`, `HGETALL`, `LRANGE`).

### Air-gap delivery

- **Static binaries**: GitHub releases publish per-platform tarballs
  (`redis-shake-vX.Y.Z-linux-amd64.tar.gz`, also arm64) — a single Go
  binary + example configs. One file to carry across the gap; no runtime
  deps. (Present on v4.9.0.)
- **Container image**: `ghcr.io/tair-opensource/redisshake` — mirror it to
  run the transfer as a Job/Pod inside the cluster (often the
  only place with network reach to both Redis and Valkey services).
- Typical in-cluster pattern: a one-off Pod/Job mounting `shake.toml` from
  a ConfigMap, running in the same namespace as source or target.

## Logical: rdb-cli (offline, any RDB version)

From redis/librdb (C library; build from source — releases carry no
prebuilt binaries; latest tag v3.0.0; v17 dumps from Redis 8.12 need ≥ 3.0.0):

```
git clone https://github.com/redis/librdb && cd librdb && make
# air-gap: build on a connected machine of the same arch/libc, carry the
# rdb-cli binary (or vendor the source tarball and build inside)
```

Replay any dump.rdb (including Redis 7.4/8.x v12) into Valkey:

```
./bin/rdb-cli /path/dump.rdb redis -h <valkey-host> -p 6379
# add -a <password> as needed; supports filtering by key/db if required
```

Sequence: `BGSAVE` on source → stop writes → copy dump.rdb → replay →
verify → repoint. Simpler than RedisShake when a window exists and the
dataset fits comfortably in the window.

## Verification checklist (any method)

```
# counts
redis-cli -h <old> DBSIZE ; valkey-cli -h <new> DBSIZE     # per logical DB (-n N) if multiplexed
# sampled integrity
valkey-cli RANDOMKEY → TYPE/TTL/value spot-checks against source
# TTL preservation matters: logical tools must carry PTTL — spot-check keys known to expire
# app-level probe after repoint (login flow, queue drain, cache hit)
```

For multiplexed deployments (several logical DBs on one server): iterate
`-n <db>` for every index in use — a transfer that silently covered only
db0 looks complete on DBSIZE of db0 alone.
