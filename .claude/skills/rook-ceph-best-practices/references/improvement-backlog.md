# Improvement backlog — rook-ceph-best-practices

## Open

- **Userspace mounters and AES256K on pre-7.0 kernels.** Whether rbd-nbd /
  ceph-fuse (librados in the cephcsi image) accept AES256K CSI keys on a
  kernel older than 7.0 is stated nowhere upstream (checked 2026-12-09: Rook
  cephx-key-rotation.md at v1.21.3, ceph-csi v3.17.2 and v3.18.2 notes,
  rook/rook and ceph/ceph-csi issues). Blocked on: a test cluster with a
  pre-7.0 node using the rbd-nbd or fuse mounter, or an upstream statement.

## Resolved this pass (2026-09-23)

Created. Blind 87 → 89; A/B comparators 3/3 IMPROVED (one flagged
regression, the monitoring trim, reverted in part). Outcome benchmark
(9 cases, sonnet): with skill 100% / 97% (iteration 2), without 36%.
Stopped with zero full discards — ceiling not mapped.
