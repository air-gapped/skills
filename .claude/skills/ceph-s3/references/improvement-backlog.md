# Improvement backlog — ceph-s3

## Open

- **Which Squid point release first accepted AWS SDK trailing CRC32
  checksums.** (carried 2026-10-03) Not established; only CRC64NVME
  (Tentacle-only) is sourced. Blocked on: a primary source (tracker or
  release note) naming the release, or a test against a Squid RGW with a
  current AWS SDK. Re-checked 2026-12-09 (unchanged since 2026-10-27): Squid backports 70736 and 71682
  still New; the 19.2.7 notes carry no checksum entry.

## Resolved — fix pass 2026-12-09 (case 03 follow-up)

Case 03, 5 runs, sonnet judge. Every a0 failure buried the 200 000-key
threshold after a "What to do" list, the order of the old bullet
("= a shard over the key threshold: `bucket limit check`, then reshard").
The bullet now states the cause first. Same run vs the old text: new 1.00,
old 0.87, without 0.87; 5 of 5 new answers open with the cause, 5 of 5 old
answers open with "What to do". Held-out 00, 05, 06: 1.00 on both texts.
- Kept: the large-omap bullet names the cause before the fix (attributed by
  the answer moment, which the discard below lacked).

## Resolved — fix pass 2026-12-09

Benchmark (9 cases × 3, sonnet judge): with 0.907, without 0.469. Weak:
03 and 08, both stale assertions, corrected with source evidence (03: the
judge read "identifies a shard" as naming one; 08: tracker 73348's fix
makes bypass-gc refcount-safe from 19.2.4). Re-run vs the pre-pass text:
03 0.67 → 0.78, 08 0.50 → 1.00. Held-out 01, 02, 07: 1.00 on both texts.
- Discard: SKILL.md large-omap bullet naming the 200 000-key mechanism —
  case 03 reached 1.00, but the pre-edit text and the without arm also
  scored 1.00 in the same run, so the rise is not attributable.

## Resolved this pass (2026-10-03)

Blind 81 → 82; comparators 3/3 IMPROVED (slight); outcome (9 cases × 3,
sonnet) final 0.951 / baseline 0.963 / without 0.469 — final vs baseline is
noise (one case-01 run omitted the forwarding mechanism).
Stopped at the 3-iteration cap (1 discard), not a mapped ceiling.
- Kept: `argument-hint` focus areas mapped to sections.
- Kept: §Multisite sync status (behind vs recovery shards, `sync error
  list`, never promote a lagging zone to metadata master).
- Discard: shard-count rule (peak objects / 100 000, prime) plus
  `reshard status` done-check in §Bucket index — Dim 4 +1 cancelled by
  Dim 2 −1 as SKILL.md crossed 150 lines.

## Resolved — 2026-09-23

Created. Blind 84 → 86; A/B comparators 2/3 REGRESSED on the lifecycle
cut, which was reverted (one discard: symptom-to-cause sentences carry
value even when the model knows the defaults). Kept: STS trigger dropped,
single SigV4 revert caveat. Outcome benchmark (9 cases, sonnet): with
skill 100% (and 24/24 on re-run), without 52%.
