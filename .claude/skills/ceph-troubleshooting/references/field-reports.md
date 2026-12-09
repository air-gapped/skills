# Field reports — unresolved failures (2026)

Load when the cluster's version and symptom match a row. These are operator
reports with no confirmed root cause or fix; read the source thread for later
replies before acting on one.

| Report | Source |
|---|---|
| ~1000–1500-OSD clusters (18.2.8 → 19.2.6, 17.2.8 → 19.2.6, and plain reboots on 18.2.8): mon restarts spike `mon.X has slow ops` into the tens of thousands; restarting the affected mon, sometimes repeatedly, clears it; staging and smaller clusters did not reproduce; unresolved | ceph-users 2026-09-14, https://lists.ceph.io/hyperkitty/list/ceph-users@ceph.io/thread/KMWFC6RLKXJMPPXRTWR6ZJNXHFAVKYXA/ |
| 18.2.4 → 20.2.1 on RGW multi-site clusters: client PUT latency 3–4×, GET/HEAD worse, persisting for months; a single-site cluster did not show it; unresolved | ceph-users 2026-07-09, https://lists.ceph.io/hyperkitty/list/ceph-users@ceph.io/thread/BBVZPK7Y3YXKKM33XXYCJX6PE2AKPAL4/ |
| Tentacle 20.2.0: enabling `allow_ec_optimizations` on an EC pool that already had `ec_overwrites` crash-looped OSDs (assert in `interval_set.h`) | https://github.com/ceph/ceph.io/issues/1009 (no tracker id) |
