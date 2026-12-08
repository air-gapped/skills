# Mechanism: what expires, the 2011→2023 map, and the trust chain

## Exact expiry dates (staggered — not one cliff)

Three Microsoft 2011 CAs expire; the 2023 replacements are valid to **2038**, except **Windows UEFI CA 2023:
2035-06-13**. **All three have passed**
(2026-06-24, 2026-06-27, 2026-10-19) with no reported boot failures.

| 2011 cert | UEFI store | Signs | Expiry | → 2023 replacement(s) |
|---|---|---|---|---|
| **Microsoft Corporation KEK CA 2011** | **KEK** | Updates to `db`/`dbx` | **2026-06-24** | **Microsoft Corporation KEK 2K CA 2023** (KEK) |
| **Microsoft Corporation UEFI CA 2011** (the "third-party CA") | **db** | Linux **shim**, 3rd-party bootloaders **and** option ROMs | **2026-06-27** | split into **Microsoft UEFI CA 2023** (bootloaders/shim) **+ Microsoft Option ROM UEFI CA 2023** (db) |
| **Microsoft Windows Production PCA 2011** | **db** | Windows boot manager | **2026-10-19** | **Windows UEFI CA 2023** (db) |

For **Linux**, the cert that matters most is the shim signer: **Microsoft UEFI CA 2011 → Microsoft UEFI CA
2023**. The single 2011 third-party CA is deliberately **split into two** 2023 certs so that trusting option
ROMs no longer forces trusting third-party OS bootloaders.

## The one load-bearing fact: firmware ignores expiry

UEFI firmware does **not** check a certificate's `notAfter` date when validating Secure Boot signatures. EDK2
sets `NO_CHECK_TIME` on PKCS#7 verification because there is no trustworthy clock at boot (the RTC drifts and
is attacker-controllable; enforcing expiry would be a self-inflicted brick/DoS vector and would break option
ROMs). Stated independently by Canonical ("UEFI firmware does not check the expiry date of CAs when validating
signatures"), Red Hat ("the certificate expiration affects the ability to sign new boot components, not the ability to boot with already trusted ones"), fwupd ("will not stop booting"), and LWN.

**Therefore: expiry ≠ revocation.** An already-signed, already-trusted binary keeps validating forever. Only
*signing new binaries* moves to the 2023 certs. The "machines won't boot in June 2026" headline is FUD for
running systems.

## What actually breaks (slow fuse, two failure modes)

1. **Forward-compat.** When a distro cuts over to shipping shim/bootloaders signed *only* by the Microsoft UEFI
   CA 2023, a firmware `db` lacking that 2023 cert can't validate the new binary. On Linux: "package-management
   failures / inability to install updates" once the boot-stack update chain stalls. New installs/PXE on such
   firmware also fail. Distros mitigate by shipping **dual-signed** shim (2011 **and** 2023) until cutover.

   **Where the cutover actually stands (verified 2026-12-07):**

   | Distro | Shim status | Evidence |
   |---|---|---|
   | **RHEL 8 / 9 / 10, x86_64** | **dual-signed, shipped 2026-06-10** — `shim-x64` 16.1-2 / 16.1-7 / 16.1-4 | access.redhat.com/articles/7128933 |
   | **RHEL 9.7 / 10.0, aarch64** | ⚠️ **2023-ONLY signed** — the cliff, already here | AlmaLinux wiki (states same holds for RHEL) |
   | **SUSE SLES 15 SP6** | shim **16.1** shipped 2026-06-16 (same upstream release RHEL dual-signs; advisory does not say "dual-signed" verbatim) | SUSE-SU-2026:0741-2 |
   | **Ubuntu (all LTS)** | **no new shim at all** — `shim-signed` is still `1.59+15.8-0ubuntu2` (first published 2024-10-02; rebuilt unchanged into newer series) | Launchpad published binaries |

   Two consequences. **(a) The cliff is real and has already landed on aarch64** — an ARM RHEL/AlmaLinux host
   whose `db` lacks the 2023 CA cannot validate its current shim. On **x86_64 no distro has dropped the 2011
   signature yet**, and none has published a date. **(b) Canonical took a different route**: rather than a new
   shim, it pushed the **2023 certs themselves via fwupd** in June 2026 (rollout 06-08, paused 06-11 for MTD
   LP#2156479 and BitLocker/TPM-FDE dual-boot LP#2156480, completed 06-23), pre-staging firmware trust so a
   future shim update won't strand systems. Ubuntu 26.04 point releases and new cloud images are stated to
   require the 2023 CA *later* — planned, not shipped.
2. **Revocation freeze — partial, and widening (verified 2026-12-07).** No valid 2023 KEK → the machine can
   only enroll `dbx` content Microsoft still signs with the 2011 KEK. `microsoft/secureboot_objects` now
   publishes two trees (parse the signer before applying — House Rule #4):

   | Path under `PostSignedObjects/` | Signed by | Carries |
   |---|---|---|
   | `SignedByKEK2023/dbx_<arch>.efiauth2`, `dbx_SVN.efiauth2` (`SignedByKEKLatest` points here) | KEK 2K CA 2023 | full consolidated dbx + **all** SVNs (bootmgr, cdboot, wdsmgfw) |
   | `SignedByKEK2011/dbx_<arch>_Legacy/` (legacy list + one file per new hash), `dbx_SVN_Legacy/dbx_SVN_bootmgfw_v<N>.efiauth2` | KEK CA 2011 | new hashes + **bootmgr SVN only** |
   | `DBX/<arch>/DBXUpdate.bin` | KEK CA 2011 | frozen, no longer updated; **deleted in 2027** — don't reference it |

   So a 2011-KEK-only machine is already missing the cdboot/wdsmgfw SVN revocations — enroll the 2023 KEK
   wherever the platform offers a path. On **Linux** the risk is lower regardless: revocation rides **SBAT**
   (generation-number, self-healing in shim), not `dbx`. The 2023 cert transition does **not** change SBAT
   handling — it's an orthogonal axis (trust/expiry of signing CAs, not revocation).

## The PK → KEK → db trust chain (why the fix needs no fwupd and no new KEK)

- A **db** (or dbx) update must be signed by something already in the **KEK**.
- A **KEK** update must be signed by the **PK** (the OEM platform key).

**The key enabler (verified by byte-parsing the actual payloads):** Microsoft's pre-signed 2023 **db** updates
are signed by the **old 2011 KEK**, not the 2023 KEK. They are `EFI_VARIABLE_AUTHENTICATION_2` (time-based
authenticated PKCS#7) blobs. So they **self-authenticate against the 2011 KEK every machine already has**,
append with a plain `efi-updatevar -a` / `sbkeysync`, and need **no Setup Mode and no 2023 KEK first**. fwupd
maintainer, confirming: "it's actually signed by the old KEK… now it can apply on many more systems."

**The catch — no generic Microsoft 2023 KEK payload.** In `microsoft/secureboot_objects`, `PostSignedObjects/
KEK/` is organized **per-OEM**: each `KEKUpdate_<OEM>_PK*.bin` is signed by *that vendor's PK* and only enrolls
on that vendor's firmware. The 2023 KEK ships only as a **raw cert**. So the 2023 KEK arrives via: (a) OEM BIOS
update (Dell), (b) Windows Update servicing, (c) fwupd's per-hardware LVFS KEK update, or (d) self-sign with
a local PK in Setup Mode. For VMs, `virt-fw-vars` injects it offline (acting as the platform owner).

**Practical consequence:** the **db cert** (required to *boot* future 2023-signed bootloaders) is trivially
enrollable everywhere, fwupd-free. The **2023 KEK** (required to keep *receiving* future db/dbx updates) is
the OEM/firmware-dependent part — prioritize db first; do KEK wherever the platform offers a path.

## Deployment ordering (Microsoft's documented sequence)

Microsoft applies, in order: Windows UEFI CA 2023 → db; Microsoft UEFI CA 2023 + Option ROM 2023 → db; then
the KEK 2K CA 2023 → KEK **last**. This confirms the existing 2011 KEK authorizes the first round of 2023 db
certs; the 2023 KEK is only needed to authorize *future* db/dbx payloads signed by the 2023 KEK after the 2011
KEK is retired. Never push a 2023-only-signed bootloader before `db` has the 2023 CA (the canonical out-of-order
trap — see `gotchas-and-decisions.md`).
