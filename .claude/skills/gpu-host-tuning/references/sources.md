# Sources — dated index for `freshen` mode

Freshened: 2026-12-09 — every row probed; the three Dell PDF rows and the Dell XE9680 manual row were confirmed through search-index snippets or WebFetch only (403 to curl, no browser in this pass). No version drift since 2026-12-07; the DCGM changelog URL answered 200 (a probe 404 did not reproduce).

Authoritative refs cited across this skill, with last-verified dates so
`/skill-improver freshen gpu-host-tuning` can probe staleness.

**Verification methodology.** Rows are probed with `gh`, bare `curl` (no
`-A`), and — for pages that 403 to curl (infohub.delltechnologies.com,
dell.com support manuals) — a logged-in browser. A 403 to curl is not an
exception when the browser loads the page.

## NVIDIA tooling and docs

| URL | Topic | Last verified | Pinned | Notes |
|-----|-------|---------------|--------|-------|
| https://github.com/NVIDIA/nvbandwidth | host↔device + multinode bandwidth bench | 2026-12-09 | v1.0.0 | v1.0.0 (2026-12-03) is latest (`gh release list`, isLatest); v0.11.0 2026-11-11. Releases read v0.10.0 → v1.0.0: no testcase renamed or flag removed (`host_to_device_memcpy_ce`, `device_to_device_memcpy_write_ce`, `multinode_device_to_device_memcpy_write_ce` still in README); v0.11.0 adds CFT buffers and Rubin-local copies; v1.0.0 adds TMA host↔device tests and makes device-local tests report device memory bandwidth instead of partly L2 (older device-local numbers are not comparable). README still: CUDA Toolkit 11.x+, CMake 3.20+, argparse (no Boost). Issues since 2026-07: #68 CUDA 13.3 build failure, #70 warmup race, both closed; #74 (sm_100-only stubs on older architectures) and #71 open. NVIDIA-recommended replacement for the cuda-samples `bandwidthTest` dropped in cuda-samples v13.0 |
| https://github.com/NVIDIA/nccl-tests | NCCL all-reduce / all-gather perf tests | 2026-12-09 | v2.22.0 | Tags v2.22.0, v2.21.1, v2.21.0, v2.20.0; HEAD 2026-11-24 "bump nccl-tests version to 2.22.0"; `src/common.h` `NCCL_TESTS_VERSION "2.22.0"`. v2.21.1 → v2.22.0 adds MPI-free launch (SLURM/Kubernetes examples), CuTe DSL / GIN device-API microbenchmarks (MPI=1, NCCL 2.30.7+), a CUDA-arch default fix; `make MPI=0 -j` build unchanged. Latest NCCL v2.32.7-1 (2026-11-24). Tags exist but no GitHub Release objects — check `gh api .../tags`, not `gh release list`. The skill builds from HEAD |
| https://docs.nvidia.com/datacenter/tesla/drivers/latest/supported-drivers-and-cuda-toolkit-versions.html | Supported datacenter driver branches, EOL, max CUDA major | 2026-12-09 | page updated 2026-11-04 | Table now lists R580 LTS (EOL June 2028), R595 PB (EOL March 2027), R620 LTS (EOL September 2029), all CUDA 13; R535 left the table (EOL June 2026 passed). `https://docs.nvidia.com/datacenter/tesla/drivers/releases.json`: 620 lts (620.70.10, 2026-11-23), 615 NFB (615.71.10, 2026-10-19), 610 NFB (610.57.04), 595 = 595.112.13, 580 = 580.196.11, 535 = 535.309.01, 570 production (570.211.01), and no 555 branch at all — the skill's former "550+ baseline; 555+ for Blackwell" named an EOL branch and a non-datacenter one. |
| https://hub.docker.com/r/nvidia/dcgm/tags | DCGM container tag for `dcgmi diag` in `bringup-recipe.md` §2.2 | 2026-12-09 | 4.7.1-ubuntu24.04 | Docker Hub tags API: 4.7.1-ubuntu24.04 / -ubi10 (2026-10-28), 4.7.0-ubuntu24.04 / -ubi10 (2026-10-21), 4.6.1-1, 4.6.0-1, 4.5.3-1 on ubuntu24.04/ubi10 only; newest ubuntu22.04 and ubi9 tag is 4.5.2-1 (2026-02-17). Changelog https://docs.nvidia.com/datacenter/dcgm/latest/release-notes/changelog.html: 4.7.0 adds MIG-mode diag; 4.7.1 replaces `--debugLogFile` with `--log-filename` and makes the hostengine reject diag requests from older clients; 4.8.0 is in the changelog (health-check error thresholds file, Rubin diag SKU profiles, `diagnostic.use_memory_pcnt`) but still has no git tag or Docker Hub tag (newest tag v4.7.0; Docker 4.7.1). The changelog URL returned 200 on 2026-12-09 (a probe 404 did not reproduce, with or without a browser User-Agent). `diag --run N --fail-early` unchanged; `-g` is deprecated in favour of `-i`. Open diag issues (still open 2026-12-09): #314 (4.7.0 `dcgmi health` API version mismatch), #329 (FP8/NVFP4 coverage request). |
| https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/env.html#nccl-nvls-enable | `NCCL_NVLS_ENABLE` semantics and default | 2026-12-09 | NCCL 2.32.3 docs | "(since 2.17) … The default value is 2"; 2 ≡ 1 except 2.27–2.28, which "tried to silently fall back … could result in a hang if the allocation failed on just some of the ranks, so in 2.29 the behavior reverted". Code: `NCCL_PARAM(NvlsEnable, "NVLS_ENABLE", …)` in `src/transport/nvls.cc` is 1 at v2.17.1-1, 2 at v2.18.1-1 and v2.20.3-1 — the skill's former "default 1 since 2.20" matched neither. |
| https://docs.nvidia.com/dgx/dgx-el10-user-guide/modifying-tuned.html | DGX TuneD profile catalog: `dgx-{a100,a800,h100,h200,h800,b200,b300}-performance`, `-crashdump` for all but h800, plus `dgx-base`, `nvidia-base`, `nvidia-x86-64-performance`, `nvidia-crashdump-core`, `nvidia-no-mitigations`, `nvidia-acs-disable` | 2026-12-09 | DGX EL 10 | page last updated 2026-11-21; catalog unchanged; no `dgx-h800-crashdump`; no GB200/GB300/Rubin/Vera profiles. `dgx-h100-no-mitigations` / `dgx-h100-selective-mitigations` on the page are custom profiles the reader is told to create under `/etc/tuned/`, not shipped ones |
| https://enterprise-support.nvidia.com/s/article/bios-performance-tuning-example | NVIDIA BIOS performance tuning example | 2026-12-09 | — | curl 200; browser shows "BIOS Performance Tuning Example", dated 2026-01-24 |
| https://enterprise-support.nvidia.com/s/article/understanding-bios-configuration-for-performance-tuning | NVIDIA BIOS configuration guide | 2026-12-09 | — | curl 200; browser shows "Understanding BIOS Configuration for Performance Tuning", dated 2026-01-24 |

## NVIDIA BaseOS package repos

Apt/dnf repos are public. Directory listings 404; specific Release /
Packages.gz / repomd.xml / individual `.deb` / `.rpm` files all return 200.
Decoded in `nvidia-dgx-config-decoder.md`.

**Count `Packages.gz` entries with `sort -u`.** The index carries one stanza
per *version*, not per package, so a raw `grep -c '^Package:'` inflates the
number. Counts below are unique package names, stanzas in brackets. NVIDIA
pruned jammy between 2026-07-21 and 2026-09-15 (`common` 99 → 86 unique,
`dgx` 35 → 8, noble `dgx` 8 → 3); earlier counts are not drift to restore.

| URL | Topic | Last verified | Pinned | Notes |
|-----|-------|---------------|--------|-------|
| https://repo.download.nvidia.com/baseos/ubuntu/jammy/x86_64/dists/jammy/Release | Ubuntu 22.04 BaseOS apt index | 2026-12-09 | jammy 2026-07-24 | `Date: Fri, 24 Jul 2026`; components common dcs dgx egx preview c2 |
| https://repo.download.nvidia.com/baseos/ubuntu/jammy/x86_64/dists/jammy/common/binary-amd64/Packages.gz | Ubuntu 22.04 `common` package list | 2026-12-09 | — | 86 unique (88). Absent: `nvidia-acs-disable`, `nvidia-relaxed-ordering-gpu`, `nvidia-relaxed-ordering-nvme`, `nv-common-apis` — the decoder's bulk recipe no longer lists them |
| https://repo.download.nvidia.com/baseos/ubuntu/jammy/x86_64/dists/jammy/dgx/binary-amd64/Packages.gz | Ubuntu 22.04 `dgx` package list | 2026-12-09 | — | 8 unique (8): dgx-kvm-guest-utils, dgx-repo, dgx-server-grub, dgxstation-a100/a800-ota-update-meta, dgxstation-desktop, dgxstation-grub, dgxstation-ota-update-meta |
| https://repo.download.nvidia.com/baseos/ubuntu/noble/x86_64/dists/noble/Release | Ubuntu 24.04 BaseOS apt index | 2026-12-09 | noble 2026-11-23 | `Date: Mon, 23 Nov 2026`; components common dgx egx preview |
| https://repo.download.nvidia.com/baseos/ubuntu/noble/x86_64/dists/noble/common/binary-amd64/Packages.gz | Ubuntu 24.04 `common` package list | 2026-12-09 | — | 63 unique (65); carries `nvidia-acs-disable`; no `nvidia-relaxed-ordering-*`, no `nv-common-apis` |
| https://repo.download.nvidia.com/baseos/ubuntu/noble/x86_64/dists/noble/dgx/binary-amd64/Packages.gz | Ubuntu 24.04 `dgx` package list | 2026-12-09 | — | 3 unique (12): dgx-a100-ota-update-meta, dgx-kvm-guest-utils, dgx-repo-keys |
| https://repo.download.nvidia.com/baseos/el/10/x86_64/dgx/repodata/repomd.xml | RHEL 10 BaseOS dnf index | 2026-12-09 | EL 10 | repomd `revision` 1762989347 (2025-11-12, unchanged since authoring); primary is `*-primary.xml.zst` (`zstd -dc`, not gunzip); 19 RPMs incl. `nv-common-apis-25.10-1.el.noarch.rpm` (only public source of it) and `nvidia-acs-disable-25.08-1.el.noarch.rpm` |

## Distro / OS docs

| URL | Topic | Last verified | Pinned | Notes |
|-----|-------|---------------|--------|-------|
| https://documentation.suse.com/sles/15-SP7/html/SLES-all/cha-tuning-tuned.html | SLES 15 SP7 — TuneD chapter | 2026-12-09 | SLES 15 SP7 | live (200). **SP7 is still the newest SLES carrying this chapter.** `16.0/` and `16.1/` `cha-tuning-tuned.html`, `16.0/` and `16.1/` `book-tuning.html` all 404; `documentation.suse.com/sles/` now redirects to `16.1/`, whose "Tuning & performance" entry is SAP saptune only. Do not "upgrade" this citation to a 16.x URL; it does not exist. |

## Linux kernel

| URL | Topic | Last verified | Pinned | Notes |
|-----|-------|---------------|--------|-------|
| https://github.com/torvalds/linux/blob/master/drivers/cpufreq/amd-pstate.c | amd-pstate mode timeline + server default | 2026-12-09 | v6.13 | Read at tags: base driver v5.17; `amd_pstate_epp_driver` first in v6.3; `AMD_PSTATE_GUIDED` first in v6.4; `X86_AMD_PSTATE_DEFAULT_MODE` (default 3 = active) first in v6.5, but `amd_pstate_init` skips server ACPI PM profiles. Commit 54ab7d7c59c9 ("Switch to amd-pstate by default on some Server platforms") adds the `boot_cpu_data.x86 < 0x1A` exception — absent at v6.12, present at v6.13 and on master. Pre-Zen-5 EPYC servers therefore stay on acpi-cpufreq unless booted with `amd_pstate=`. |

## Dell PowerEdge XE chassis docs

| URL | Topic | Last verified | Pinned | Notes |
|-----|-------|---------------|--------|-------|
| https://www.delltechnologies.com/asset/en-ca/products/servers/technical-support/poweredge-xe9680-technical-guide.pdf | XE9680 Technical Guide | 2026-12-09 | E90S, Rev. A09, July 2025 | PDF, 68 pages; 2026-12-09: 403 to curl and WebFetch, no browser; revision A09 / July 2025 confirmed from search-index snippets only (page count not re-checked) |
| https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe9780-technical-guide.pdf | XE9780 Technical Guide | 2026-12-09 | E125S, Rev. A03, August 2026 | PDF, 58 pages (2026-12-09: 403 to curl and WebFetch; Rev. A03 / August 2026 confirmed from search-index snippets only); height/depth, 163.2 kg and the B300/B200 GPU options match `dell-xe9780.md`; the guide text says "B300 288 GB" while the Dell XE AI spec sheet says "B300 NVL8 270 GB" (the skill uses 270 GB, the usable bin) |
| https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe-ai-spec-sheet.pdf | XE AI spec sheet (XE9680/XE9780/XE9785/XE9712 cross-comparison) | 2026-12-09 | — | PDF, 9 pages (2026-12-09: 403 to curl and WebFetch; title and XE9780/XE9785/XE9780L/XE9785L coverage confirmed from search-index snippets only), "Dell PowerEdge XE series Spec Sheet", created 2026-10-09 |
| https://www.dell.com/support/manuals/en-us/poweredge-xe9680/xe9680_ism_pub/ | XE9680 Installation and Service Manual | 2026-12-09 | — | 403 to curl; WebFetch loads "Dell PowerEdge XE9680 Installation and Service Manual" (table of contents only) |
| https://www.dell.com/en-us/shop/ipovw/poweredge-xe9780l | XE9780L product page (liquid variant) | 2026-12-09 | — | curl 200; browser loads the "PowerEdge XE9780L" Dell USA page |
| https://infohub.delltechnologies.com/en-us/l/poweredge-bios-performance-and-workload-tuning-guide-for-16g/ | 16G BIOS Performance & Workload Tuning Guide | 2026-12-09 (gone: browser lands on the Info Hub home page, twice) | 16G | No longer cited in the skill; the guide's subpages still load — cite the Intel-section row below |
| https://infohub.delltechnologies.com/en-us/l/poweredge-bios-performance-and-workload-tuning-guide-for-16g/detailed-settings-for-intel-bios-profile/ | 16G BIOS Tuning — Intel detailed settings | 2026-12-09 | 16G | 403 to curl; browser loads it after a self-clearing bot interstitial |
| https://infohub.delltechnologies.com/en-us/p/16g-poweredge-platform-bios-characterization-for-hpc-with-intel-sapphire-rapids/ | 16G HPC BIOS characterization (Sapphire Rapids; methodology applies to Granite Rapids) | 2026-12-09 | SPR baseline | 403 to curl; browser loads it, dated 2023-06-30 |

## Third-party reviews and tools

| URL | Topic | Last verified | Pinned | Notes |
|-----|-------|---------------|--------|-------|
| https://github.com/wilicc/gpu-burn | gpu-burn stress tool | 2026-12-09 | — | maintenance project; HEAD 2026-10-02 "Docker: restore CMD so ./gpu_burn options work again (#149)". No releases or tags; CUDA 13+ support landed 2025-11-04 |
| https://hub.docker.com/r/oguzpastirmaci/gpu-burn/tags | gpu-burn container used in `bringup-recipe.md` §4.1 | 2026-12-09 | latest | Docker Hub tags API: `latest` updated 2026-10-26; also cuda13.4.3, cuda12.9.2, cuda11.8.0, cuda11.1.1 |
| https://www.intel.com/content/www/us/en/download/736633/intel-memory-latency-checker-intel-mlc.html | Intel MLC bandwidth/latency tool | 2026-12-09 | MLC v3.13 | curl 200; browser shows Version 3.13 (Latest), 2026-08-18, `mlc_v3.13.tgz` |
| https://www.storagereview.com/review/dell-poweredge-xe9680-the-ultimate-ai-powerhouse | XE9680 third-party review | 2026-12-09 | — | live (200); published 2024-11-16 |
| https://www.dell.com/en-us/shop/ipovw/poweredge-xe9780 | XE9780 weight | 2026-12-11 | — | "Weight: Up to 343.92 pounds (156 kg)" (Brave index of the shop page; the XE series spec sheet gives the same maximum). XE9780L shop page: 92.6 kg. Replaces 163.2 kg |
