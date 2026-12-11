# Sources (primary / high-credibility)

Freshened: 2026-12-09 — every row probed (unreachable pages carry an inline exception). Nothing changed since 2026-12-07: Harvester 1.9.1 (GA 2026-11-10) is still latest GA (v1.8.3, 2026-12-08, is a pre-release), the dbx freeze is still partial (release v1.7.2, no payload commits since), Ubuntu still has no new shim, fwupd upstream and snap stable are 2.1.10.

Grounded 2026-06-01; re-probed 2026-08-18 (first freshen, ~8 weeks after the June expiries). Re-verify volatile
leaf numbers (Dell BIOS minimums, Ubuntu fwupd pockets, Harvester release dates / virt-launcher OVMF) against
these at use time — methodology is durable, version numbers are not.

- [Freshness ledger](#freshness-ledger)
- [The mechanism](#the-mechanism-dates-cert-map-firmware-ignores-expiry)
- [Post-expiry distro status](#post-expiry-distro-status-checked-2026-12-07)
- [The signed payloads](#the-signed-payloads)
- [Dell PowerEdge / iDRAC9](#dell-poweredge-idrac9)
- [Ubuntu / Linux](#ubuntu-linux)
- [Harvester / KubeVirt](#harvester-kubevirt-guest-ovmf-floor-v160)
- [Recovery / rollback](#recovery-rollback-the-backup-and-back-out-path)

## Freshness ledger

Per-source verification dates (run `freshen secure-boot-cert-rotation` to re-probe and re-stamp).

| Source | Last verified | Note |
|---|---|---|
| `PreSignedObjects/*/Certificates/*.der` (cert bytes) | 2026-12-09 | re-run at release v1.7.2 (2011 files are named `MicCorKEKCA2011_2011-06-24.der`, `MicCorUEFCA2011_2011-06-27.der`, `MicWinProPCA2011_2011-10-19.der`); `openssl x509 -enddate` on Microsoft's published certs: KEK CA 2011 2026-06-24, UEFI CA 2011 2026-06-27, Windows Production PCA 2011 2026-10-19 18:51:42 GMT; KEK 2K CA 2023 2038-03-02, Microsoft UEFI CA 2023 2038-06-13, Option ROM UEFI CA 2023 2038-10-26, **Windows UEFI CA 2023 2035-06-13** |
| Microsoft cert-rotation topic `7ff40d33…` | 2026-12-09 | all three expiry dates unchanged; page last edited 2026-05-18 (now served at support.microsoft.com/en-us/servicing/os/secure-boot/2025/06/windows-secure-boot-certificate-expiration-and-ca-updates). **PCA 2011 expiry has passed (2026-10-19):** no Microsoft or LWN post-expiry statement yet; no boot failure reported anywhere searched. Pre-expiry, Microsoft (quoted by Windows Latest, 2026-10-17): a PC without the new certs "will still start and operate normally" — windowslatest.com/2026/10/17/windows-11s-last-secure-boot-deadline-hits-monday-microsoft-reveals-what-happens-to-your-pc/; KB 5079373 (`c83b6afd…`) says the same; **exception 2026-12-07:** its page was not re-opened (no resolvable URL found; the topic page and Windows Latest carry the same quote). |
| Microsoft IT-pro guidance `e2b43f9f…` | 2026-12-09 | db→KEK deployment order unchanged (change log tops out 2026-05-05) |
| Microsoft known issues `5813673d…` | 2026-12-09 | now at support.microsoft.com/en-us/servicing/os/secure-boot/2026/03/known-issues-and-resolutions-for-secure-boot-certificates-updates; Hyper-V 1795 resolved; Azure Trusted Launch 1795 still open (last updated 2026-07-14) |
| Microsoft DB/DBX update events `37e47cf8…` | 2026-12-09 | change log tops out 2026-06-02; now at support.microsoft.com/en-us/servicing/os/windows/2022/06/secure-boot-db-and-dbx-variable-update-events; **the** source for event IDs 1795/1796 (not the known-issues page) |
| Microsoft registry-key article `a7be69c9…` | 2026-12-09 | last change 2026-03-20; now at support.microsoft.com/en-us/servicing/os/secure-boot/2025/09/registry-key-updates-for-secure-boot-windows-devices-with-it-managed-updates; `MicrosoftUpdateManagedOptIn` still opt-in; separately `HighConfidenceOptOut` defaults to opt-in, so High-Confidence-bucket devices get the 2023 update via the monthly cumulative update unless opted out. Nothing mandatory |
| HP advisory `ish_14914515-14914500-16` (BitLocker loop after April 2026 BIOS) | 2026-12-07 | page times out for WebFetch; text read through Brave (document version 1, step 5 "enable all four certificate settings"). Original probe note: support.hp.com/us-en/document/ish_14914515-14914500-16, effective 2026-05-11: BIOS updates released early April 2026 on commercial notebooks/desktops/workstations; fix = enable "all four certificate settings", optionally disable Option ROM UEFI CA 2023 / UEFI CA 2023 / Enable MS UEFI CA Key if no third-party loaders. The "v01.04.05 Rev A" version string appears only in secondary reports, not on HP's page. |
| LWN 1079808 — post-expiry retrospective | 2026-12-09 | expiry passed cleanly; forced updates damaged some machines; names the UEFI CA 2011 expiry 2026-06-26 (06-27 in some time zones) |
| Dell KB 000402373 (PowerEdge BIOS minimums) | 2026-12-09 | Bot-blocks curl; WebFetch reads it. "Last Modified: 23 Jun 2026, Version: 11". Every minimum in `dell-poweredge.md` matches (29 models re-checked row by row; 17G still absent), plus R7425/R7415/R6415 1.23.0, R6625/R7625/R6615/R7615 1.15.3, C6615 1.10.3, XR4510c/XR4520c 1.21.1. Scope: "Physical servers, including 14th, 15th, and 16th generations" — 17G not mentioned. Steps: per-generation script packages, "Reboot the server when prompted", BIOS update, Windows updates — no second reboot. Generation labels follow Dell's model numbering (Rx4x/Rx4xx = 14G, Rx5x/Rx5xx = 15G, Rx6x/Rx6xx = 16G). |
| Dell KB 000390990 (Transition FAQ) | 2026-12-09 | Version 4 (2026-05-24). EoSL cutoff confirmed: EoSL before 2026-01-01 = no BIOS remediation; Expert Key Mode warning present. KB 000362511 live (Version 3) |
| Red Hat 2026-02-04 RHEL guidance + article 7128933 | 2026-12-09 | dual-signed shim shipped 2026-06-10 (8/9/10, x86_64; shim-x64 16.1-2 / 16.1-7 / 16.1-4); 7128933 now "Updated 2026-12-03", no 2023-only x86_64 shim announced; guidance article last updated 2026-05-21 |
| AlmaLinux Secure Boot 2023 wiki | 2026-12-09 | page dated 2026-06-11; aarch64 shim is **2023-only** signed on 8/9/10 (states same for RHEL); x86_64 dual-signed |
| Ubuntu Discourse 82652 + `shim-signed` publishing history | 2026-12-09 | no new shim (Launchpad published binaries: `1.59+15.8-0ubuntu2` is still newest, first published 2024-10-02, re-published unchanged in later series, last 2026-10-15); the archive pool directory listing now returns 403; Discourse last updated 2026-06-23; certs delivered via fwupd instead; LP#2156479/2156480 Fix Released |
| fwupd releases (`uefi-db`/`uefi-kek`) | 2026-12-09 | floor still ≥ 2.0.8 (2.0.8 notes: "two new plugins that can update the UEFI Signature Database and KEK"); latest 2.1.10 (2026-11-16; 2.0.21 on the 2.0 branch 2026-06-23); snap ≥ 2.1.6 for KEK (2.1.6 notes: "Fix installing KEK updates when using snapd"); 2.1.7–2.1.10 notes change dbx handling only, nothing for db/KEK |
| Ubuntu fwupd pockets (Launchpad / Snap) | 2026-12-09 | 2.0.20 in jammy/noble `-updates` (published 2026-07-09; noble-proposed already holds `~24.04.3`); resolute-updates `2.1.6-3ubuntu4~26.04.1` (2026-11-17, was 2.1.1); snap stable 2.1.10 (2026-11-16; query header is `Snap-Device-Series: 16`) |
| Harvester releases (`gh release list harvester/harvester`) | 2026-12-09 | **v1.9.1 latest GA** (community tag 2026-11-10; the "SUSE Virtualization v1.9.1" `prime-v1.9.1` build 2026-11-19); v1.8.3 (2026-12-08) and v1.10.0-rc4 are pre-releases; newest GA per line 1.8.2 (2026-08-06), 1.7.3 (2026-08-07), 1.6.1, 1.5.2. **v1.9.1 virt-launcher = `sles/16.0/virt-launcher:1.8.4-11.23` = `qemu-ovmf-x86_64-202502-160000.9.1`** (rpm db read from the image layers); all three `-ms` varstores (`ovmf-x86_64-ms-vars.bin`, `-smm-ms-`, `-ms-4m-`) parsed for cert CNs — KEK 2K CA 2023 + UEFI CA 2023 + Windows UEFI CA 2023 present. 1.9.0 (`1.8.4-9.1`, `…160000.6.1`) parsed 2026-10-27. Per-release `harvester-images-list-amd64.txt` re-read for 1.5.2 (15.6), 1.6.0/1.6.1 (15.7), 1.7.3, 1.8.2 (15.7). v1.6.0 floor unchanged; v1.9 upgrades only from 1.8.x |
| harvester/harvester#7343 (installer SBAT) | 2026-12-09 | fixed in v1.8.0 GA; close is a real QA verification, not stale-bot |
| `microsoft/secureboot_objects` payloads | 2026-12-09 | **release v1.7.2 (2026-11-02)**, no repo change affecting payloads since (newest commit 2026-12-01 is dependency bumps); three DB payloads still 2011-KEK-signed (embedded signer chain names "Microsoft Corporation KEK CA 2011"). Earlier note (2026-10-27: release v1.7.1, 2026-10-20). Earlier note (2026-09-15): three DB payloads unchanged; KEK still per-OEM; **release now v1.7.0 (2026-09-03)**, up from v1.6.5 — its changelog reads "New DBX hashes and new pk-signed keks" |
| `secureboot_objects` DBX payload signer | 2026-12-09 | **Partial freeze, both trees still present at v1.7.2.** The 2011 tree gained `dbx_SVN_bootmgfw_v12.efiauth2` (#479, 2026-10-20), first released in v1.7.2 (the v1.7.1 notes do not list it); `PostSignedObjects/DBX/README.md` still says the old folder "will be deleted in 2027". Detail from 2026-10-27: microsoft/secureboot_objects#448 (2026-09-01) split dbx into `PostSignedObjects/SignedByKEK2023/` (consolidated `dbx_<arch>.efiauth2` + `dbx_SVN.efiauth2`; signer cert chains to `Microsoft Corporation KEK 2K CA 2023`) and `SignedByKEK2011/*_Legacy/` (the microsoft/secureboot_objects#448 hashes as per-hash files + `dbx_SVN_bootmgfw_v12.efiauth2` from microsoft/secureboot_objects#479, 2026-10-20; signer chains to `Microsoft Corporation KEK CA 2011`). microsoft/secureboot_objects#469 / release v1.7.1 notes: the KEK-2011 SVN file "has bootmgr v11 SVN", the KEK-2023 `dbx_SVN.efiauth2` "has all the latest SVN values (bootmgr v11, cdboot v3, wdsmgfw v3)". microsoft/secureboot_objects#468 (2026-09-09) restored the old `DBX/<arch>/DBXUpdate.bin` paths; `DBX/README.md`: "will be deleted in 2027". The June 2026 2011-signed push (commit `a728996`, bootmgfw SVN v9, CVE-2026-45654) is in that legacy path. |
| SUSE-RU-2026:1157-1 (node-OS OVMF backport) | 2026-12-09 | released 2026-03-31; separate path, NOT the guest fix |
| SUSE-SU-2026:0741-2 (shim 16.1) | 2026-12-09 | 2026-06-16, SLES 15 SP6 / SP6 LTSS / SAP SP6, `shim-16.1-150300.4.31.3`; -1 (2026-03-02) covers 15 SP4/SP5/SP7 and Micro 5.2-5.5; neither says "dual-signed" or names the 2023 CA |
| KubeVirt persistent TPM/UEFI state docs | 2026-12-09 | page reachable; no documented varstore reset-to-template path exists; KubeVirt v1.10.0 GA 2026-11-18 (`PathForNVram` in `pkg/util/util.go` at v1.8.0, v1.9.1, v1.10.0; `rendervolumes.go` at v1.7.0; `persistent-state-for` / `HasPersistentEFI` still in `backend-storage.go` at v1.10.0) |
| `virt-firmware` (virt-fw-vars) | 2026-12-09 | PyPI **26.10 (2026-10-13)** still latest; wheel `vars.py` read: `--microsoft-kek {none,2011,2023,all}` and `--microsoft-db {none,win11,win23,win+rom23,…}` unchanged |
| Harvester v1.8.3 (https://github.com/harvester/harvester/releases/tag/v1.8.3) | 2026-12-11 | GA (`isPrerelease=false`) 2026-12-08; 1.8.x row now ends at 1.8.3. Patch release on the 1.8 line; virt-launcher base not re-inspected for 1.8.3 |

## The mechanism (dates, cert map, firmware-ignores-expiry)
- Microsoft — "Windows Secure Boot certificate expiration and CA updates" (support.microsoft.com topic
  7ff40d33…): authoritative cert names, KEK-vs-db placement, exact expiry dates, "continue to start and operate
  normally."
- Microsoft — "Secure Boot certificate updates: guidance for IT pros and organizations" (e2b43f9f…): the
  documented db→KEK deployment order. Registry-key updates (a7be69c9…); known issues 1795/1796 (5813673d…);
  "when certificates expire" (c83b6afd…).
- Canonical — Ubuntu Discourse "Microsoft UEFI CA rotation: what it means for Ubuntu users and vendors" (82652):
  "UEFI firmware does not check the expiry date of CAs"; per-release readiness; dual-sign plan.
- Red Hat — access.redhat.com/articles/7128933 and developers.redhat.com/articles/2026/02/04/secure-boot-
  certificate-changes-2026-guidance-rhel-environments: keeps-booting-after-2026, DB/firmware updates stay vendor-controlled,
  HP/Fujitsu standalone-DB block, edk2-ovmf as the new-VM baseline (libvirt `--reset-nvram`), `mokutil --sb-state` / `--db`.
- fwupd/LVFS — fwupd.github.io/libfwupdplugin/uefi-db.html; plugins/uefi-db,uefi-kek,uefi-sbat READMEs; HSI
  `org.fwupd.hsi.Uefi.Db`; release 2.0.8 (added uefi-db/uefi-kek plugins); LVFS com.microsoft.db-uefi-3p.firmware (fwupd.org/lvfs/devices/com.microsoft.db-uefi-3p.firmware — 403 to curl, read in the
  browser 2026-10-27; **exception 2026-12-07:** 403 to curl and WebFetch, not re-read: "Microsoft Secure Boot Signature Database", "updates the 3rd Party UEFI Signature Database",
  only version "2023", 2025-06-20). The "signed by the old KEK…
  now it can apply on many more systems" quote in `mechanism.md` is hughsie in fwupd/fwupd#9056 (2025-07-24), not LWN.
- LWN — lwn.net/Articles/1029767/: maintainer commentary (Jones, Hoffmann, Hughes), EDK2 `NO_CHECK_TIME`,
  success rates, FUD-vs-reality framing.
- LWN — lwn.net/Articles/1079808/ **"Secure Boot certificate expiration is here"** (2026-07-01, Brian
  Exelbierd/Microsoft): the post-expiry retrospective. Confirms nothing stopped booting, *and* is the source
  for the forced-update damage warning ("recovery requires physical access… systems were permanently
  damaged") and the reframing of the real trigger as the next CVE-driven shim respin.
- Microsoft — "Secure Boot DB and DBX variable update events" (`37e47cf8…`): verbatim definitions of event IDs
  **1795** and **1796**. These are *not* on the known-issues page — cite this article for them.

## Post-expiry distro status (checked 2026-12-07)
- Red Hat — access.redhat.com/articles/7128933 (upd. 2026-12-03): dual-signed shim shipped **2026-06-10** for
  RHEL 8/9/10 **x86_64** (`shim-x64` 16.1-2 / 16.1-7 / 16.1-4).
- AlmaLinux — wiki.almalinux.org/documentation/secure-boot-2023-certificates: **aarch64 shim is 2023-only
  signed** on 9.7/10.0, and states the same holds for RHEL. The one architecture where the cliff has landed.
- SUSE — SUSE-SU-2026:0741-2 (2026-06-16): shim 16.1 for SLES 15 SP6 / LTSS. Same upstream release RHEL
  dual-signs, but the advisory text does not use the word "dual-signed" — do not assert it.
- Canonical — discourse.ubuntu.com topic 82652 + Launchpad `shim-signed` published binaries (the archive pool listing
  now returns 403): **no new shim build** (still `1.59+15.8-0ubuntu2`, first published 2024-10-02). Canonical shipped the **2023 certs via fwupd** instead
  (06-08 rollout, 06-11 pause for LP#2156479 MTD / LP#2156480 BitLocker-TPM-FDE, 06-23 complete).
- Microsoft — **"High Confidence Buckets"** in `microsoft/secureboot_objects`: telemetry-derived device
  configurations where the 2023 db update is confirmed safe. Check hardware against it before any force-push.

## The signed payloads
- microsoft/secureboot_objects (GitHub) — **no `amd64/` level under `Optional/DB` since microsoft/secureboot_objects#448 (merged 2026-09-01)**, which moved `Optional/DB/amd64/*.bin` up one level and deleted the `arm`/`arm64`/`x86` copies (drift, not an authoring error — older clones still show the per-arch dirs). Raw URLs re-checked 2026-10-27: no-prefix path 200, `amd64/` path 404, in every file of this skill. PostSignedObjects/Optional/DB/{DBUpdate3P2023, DBUpdate2024,
  DBUpdateOROM2023}.bin (EFI_VARIABLE_AUTHENTICATION_2, signed by the 2011 KEK); PostSignedObjects/KEK/ is
  per-OEM (no generic 2023 KEK payload); PreSignedObjects/KEK/Certificates/microsoft corporation kek 2k ca
  2023.der (raw cert only).

## Dell PowerEdge / iDRAC9
- Dell KB 000402373 (PowerEdge BIOS update guidelines for MS Secure Boot certs — per-generation minimum BIOS
  versions, prerequisites, mandated reboot sequence); KB 000362511 (impact); KB 000390990 (Secure Boot
  Transition FAQ — per-CA dates, EoSL cutoff, Expert-Key-Mode warning).
- Dell iDRAC-Redfish-Scripting `SecureBootResetKeysREDFISH.py` (ResetKeys endpoint, Custom-policy prereq,
  staged-job + reboot semantics, allowable values); RACADM `bioscert` guide (dell.com/support/manuals/en-us/idrac9-lifecycle-controller-v6.x-series/idrac9_6.xx_racadm_pub/bioscert
  — `bioscert view --all` (syntax re-read through Brave 2026-12-07; the WebFetch copy is the landing page only); `bioscert import -t <keyType> -k <KeySubType> -f <file>`, `-t` 0 PK / 1 KEK / 2 DB / 3 DBX,
  `-k` 0 certificate / 1-3 SHA-256/384/512 hash); `dellemc.openmanage.idrac_secure_boot`
  Ansible module. (Companion skill: `ansible-idrac-9-10` for the dellemc.openmanage auth lifecycle.)
- Broadcom/VMware KB 423893 (PK-before-KEK dependency; re-read through Brave 2026-12-07 — the page itself is JS-only for WebFetch: VMs created before ESXi 9.0 carry a NULL PK that blocks KEK updates, while DB updates need no PK). HPE / Lenovo (OEM comparison) — the BIOS update
  only stages the 2023 certs in the default key set; activation is a reset to defaults. HPE advisory a00156355en_us
  (support.hpe.com/hpesc/public/docDisplay?docId=a00156355en_us, rev 5, 2026-07-02, re-read through Brave 2026-12-07): '"Reset All Keys to Platform
  Defaults" is required to activate these digital certificates after the minimum BIOS version ... is installed'.
  Lenovo Press LP2441 (lenovopress.lenovo.com/lp2441, updated 2026-06-25; quote is in the linked PDF): after the firmware update "CA 2023 certificates are included
  in dbDefault ... may not automatically be present in the active Secure Boot key list, db"; activate with Restore
  Factory Keys. Neither page attributes delivery to iLO or XCC.

## Ubuntu / Linux
- Launchpad `launchpad.net/ubuntu/+source/fwupd` and packages.ubuntu.com (per-series/pocket fwupd versions);
  Snap Store fwupd (api.snapcraft.io/v2/snaps/info/fwupd — channels, Canonical-maintained). Debian wiki
  SecureBoot (`mokutil --sb-state`; page edited 2026-11-08). Google Cloud "Update KEK and db certificates" (docs.cloud.google.com/compute/docs/security/ms-secure-boot-certificates-update:
  efi-updatevar / sbkeysync commands, "Linux immediately writes updates to the NVRAM"; the sibling expiration page carries only
  verification commands); Microsoft "Secure Boot certificate updates for Linux on Azure virtual machines" (same commands;
  its `amd64/` payload path is stale, 404 on main).

## Harvester / KubeVirt (guest OVMF floor = v1.6.0)
- `gh release list/view -R harvester/harvester` (GA dates) + per-release `harvester-images-list-amd64.txt`
  (pinned virt-launcher image); `docker run registry.suse.com/suse/sles/15.X/virt-launcher:<ver> rpm -q
  qemu-ovmf-x86_64`; **direct `openssl x509` parse of `ovmf-x86_64-smm-ms-vars.bin`** from each virt-launcher
  (1.6.0/1.7.x/1.8.x = ovmf-202408, 2023 present; 1.9.0/1.9.1 = SLES 16.0 `ovmf-202502`, 2023 present; 1.5.2 =
  ovmf-202308, 2011-only) — the artifact-level proof. The image path moves with the base (`sles/15.7/` → `sles/16.0/`).
- Harvester wiki Base-Operating-System (Harvester→SL Micro mapping); `github.com/harvester/harvester/issues/7343`
  (host ISO SBAT bug, install SB-off workaround); SUSE support matrix (1.5.x EOM 2025-12-30 / EOL 2026-12-30);
  SUSE shim chain — the original SUSE blog post (path /c/uefi-secure-boot-details/ on suse.com) returns 404 (re-probed 2026-12-09); archived copy
  web.archive.org/web/20251112072220/https://www.suse.com/c/uefi-secure-boot-details/ (200).
- KubeVirt source (pinned tags) — `pkg/storage/backend-storage/backend-storage.go` (`persistent-state-for`
  PVC prefix, `HasPersistentEFI`), `PathForNVram` (`pkg/util/util.go` from v1.8.0; `pkg/virt-controller/services/rendervolumes.go`
  through v1.7.x — checked at v1.7.0/v1.8.0/v1.9.1/v1.10.0 2026-12-07), `staging/.../v1/schema.go` (EFI
  SecureBoot "defaults true" / Persistent "defaults false"); KubeVirt docs persistent_tpm_and_uefi_state.
  harvester-ui-extension `index.js` (UI defaults secureBoot/efiPersistent = false).
- virt-fw-vars man page (`--microsoft-kek {none,2011,2023,all}`, `--microsoft-db`).
- SUSE node-OS OVMF backport (separate path, NOT the guest fix) — OBS `SUSE:SLE-15-SP5:Update/ovmf/*` (build.opensuse.org/package/show/SUSE:SLE-15-SP5:Update/ovmf — 403 to curl,
  read in the browser 2026-10-27 (**exception 2026-12-07:** still 403, not re-read): package present, edk2-stable202208 source, revision 5 linked to ovmf.43309 ~March 2026;
  the 2023-cert backport itself is evidenced by the advisory changelog, not page 1 of the OBS file list);
  advisory SUSE-RU-2026:1157-1 (SLE Micro 5.5, `qemu-ovmf-x86_64-202208-150500.6.15.1`, bsc#1257019).

## Recovery / rollback (the backup-and-back-out path)
- `dellemc.openmanage.idrac_secure_boot` module docs — `export_certificates` (PK/KEK/db/dbx dump to a
  directory) and `import_certificates`; the citable PowerEdge backup path. `reset_keys` is the only action
  supported on iDRAC8; export/import needs iDRAC9+.
- `efi-updatevar(1)` / `efi-readvar(1)` man pages — the `.esl` dump, and the rule that a write must be signed
  by the next-higher key (db needs KEK, KEK needs PK), which is why an OEM-keyed dump is not replayable.
- KubeVirt — kubevirt.io/user-guide/compute/persistent_tpm_and_uefi_state/: persistence is opt-in, and
  snapshot-restore-into-the-same-VM is the **only** documented restore. No reset-to-template path is
  documented — do not invent one (PVC deletion is not supported guidance).
- Dell — firmware rollback: KB 000491465 (dell.com/support/kbdoc/en-us/000491465, modified 2026-09-17): "The iDRAC
  retains two firmware version images for devices that support rollback feature (BIOS, ...)"; KB 000491465 re-read 2026-12-07: the rollback partition is static and
  iDRAC deletes rollback images to make room (Lifecycle log RED032 = rollback no longer possible for that component);
  KB 000213056 (modified 2026-10-07) is the iDRAC9 *firmware* GUI rollback, not BIOS. Neither mentions Secure Boot keys. KB 000115696
  (corrupt/interrupted BIOS flash recovery) was withdrawn ("not currently available", 2026-10-27) and now returns 404/403
  (2026-12-07); no replacement cited. Whether a BIOS rollback reverts key databases is
  **undocumented**; the skill says so rather than guessing.
