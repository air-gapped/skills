# Sources

Freshened: 2026-12-09 — every row probed. 26.2 still latest (releases listed unfiltered; no 26.2.x or 26.3 tag); `breaking_changes.rst` still tops out at 26.1 (last touched 2026-01-17, docs only; version headings unchanged). Both LTS releases run 26.2 in Updates. No claim changed.

Authoritative references behind this skill's factual claims, with verification dates.
Re-probe with `skill-improver freshen ubuntu-cloud-init`. Claims verified against the
**canonical/cloud-init** source repo (authoritative implementation) + GitHub releases.

| Ref | URL / location | Pinned | Last verified | Verified claim |
|---|---|---|---|---|
| cloud-init 26.2.1 (gh release view 26.2.1; ChangeLog at tag) | 2026-12-12 | published 2026-12-10: "redact 'ds' key from instance-data.json for non-root users. Avoid potential leak of sensitive data such as admin_pass on config-drive (CVE-2026-122155)", GHSA-wc3f-vmp9-4rp3. Ubuntu changelogs (changelogs.ubuntu.com) for 26.2-0ubuntu1~24.04.3 (noble-security) and ~26.04.3 (resolute-security) cherry-pick the fix and redact the key on package upgrade (d/postinst) |
| cloud-init repo | https://github.com/canonical/cloud-init | `main` | 2026-12-09 | Live (**pushed 2026-12-04**), not archived, default branch `main`. |
| Latest release | https://github.com/canonical/cloud-init/releases | `26.2` | 2026-12-09 | **`26.2`** (2026-07-29), up from `26.1` (2026-02-28). **Adds no breaking-changes entry** — `breaking_changes.rst` still tops out at 26.1, re-read on current `main` this pass (2026-12-07, still no 26.2 entry). Highlights are additive (NetworkManager `route-metric`, Azure and BSD options). "26.04 LTS ≈ 26.1" still describes the LTS pairing. |
| Ubuntu package versions | Launchpad `getPublishedSources` (source `cloud-init`, series noble / resolute) | — | 2026-12-09 | noble: `26.2-0ubuntu1~24.04.2` in **Updates** (2026-10-23), `25.1.4-0ubuntu0~24.04.1` in Security, release pocket `24.1.3-0ubuntu3`. resolute: `26.2-0ubuntu1~26.04.2` in **Updates** and Security (2026-11-18), release pocket `26.1-0ubuntu2`. So an updated 24.04 or 26.04 runs 26.2 (previously 26.1). |
| 24.04 packaging patches | `debian/patches/series` on branch `ubuntu/noble` (vs `ubuntu/resolute`, whose series is empty) | `ubuntu/noble` | 2026-12-09 | series unchanged by the 26.2 SRU. noble series: `deprecation-version-boundary` (`DEPRECATION_INFO_BOUNDARY="24.1"`; upstream `"devel"` — `features.py` says DEPRECATED-level logs make `cloud-init status` return 2), `no-single-process` (restores `cloud-init.service`, deletes `cloud-init-main`/`cloud-init-network` units), `no-nocloud-network`, `grub-dpkg-support`, `no-remove-networkd-online` (`MANUAL_NETWORK_WAIT=False`), `strip-invalid-mtu`, `retain-setuptools`, revert of bond names, revert of an Ec2 DNS change. No patch touches `ds-identify`; noble-security shipped `25.1.4-0ubuntu0~24.04.1`, so the 25.1.4 strict identity applies on 24.04. `breaking_changes.rst` itself links `ubuntu/noble/debian/patches/no-single-process.patch`. |
| netplan render target | `cloudinit/net/netplan.py` **L23** | `main` | 2026-12-09 | Re-read: `CLOUDINIT_NETPLAN_FILE = "/etc/netplan/50-cloud-init.yaml"`. Unchanged. |
| NoCloud `network-config` | `cloudinit/sources/DataSourceNoCloud.py` **L102**, L187–196; `ubuntu/noble` `debian/patches/no-nocloud-network.patch`; issue canonical/cloud-init#7087 | `main` | 2026-12-09 | L102 `"optional": ["vendor-data", "network-config"]` applies to seed dirs and `cidata` devices (`pathprefix2dict`). The `seedfrom` branch takes `network` from `util.read_seeded()` (L187) — the 24.3 addition. The noble patch ("Don't allow network-config … may add a new wait time … on existing series") drops `network_url` from `read_seeded` and the `mydata["network-config"] = network` assignment, so 24.04 never reads network-config from a `seedfrom`. #7087 (still open, last update 2026-10-13) is the field report: `ds=nocloud;s=file:///…` applies user-data/meta-data but not network-config, while the same files on CIDATA media work. Fallback when no network config is found: DHCP on the first NIC (`doc/rtd/reference/network-config.rst`, which also lists system config `network:` and cmdline `network-config=` as sources). |
| Service rename (24.3) | `doc/rtd/reference/breaking_changes.rst` | `main` | 2026-12-09 | `cloud-init.service` → `cloud-init-network.service`. |
| `datasource_list` None (24.1) | `doc/rtd/reference/breaking_changes.rst` | `main` | 2026-12-09 | ds-identify no longer auto-appends `None` to a single-entry list. |
| ntp → ntpsec (26.1) | `ChangeLog` #6684 | `26.1` | 2026-12-09 | "migrate from ntp client package installed from ntp to ntpsec". |
| deb822 apt sources (23.4) | `cloudinit/config/cc_apt_configure.py` | `main` | 2026-12-09 | deb822 `sources_list` → `/etc/apt/sources.list.d/ubuntu.sources`. |
| cloud-init docs | https://docs.cloud-init.io/en/latest/reference/datasources/nocloud.html | — | 2026-12-09 | Authoritative NoCloud reference; repo `doc/rtd/reference/` is the source. **Docs moved to `docs.cloud-init.io`** — the old `cloudinit.readthedocs.io` URL 302s here and still resolves, but cite the new host. |
| **Breaking changes (full sweep)** | `doc/rtd/reference/breaking_changes.rst` | `main` | 2026-12-09 | **Read end-to-end this pass, not just the two entries previously cited.** The doc carries entries for 26.1, 25.3, **25.1.4**, 25.1, 24.4, 24.3, 24.1, 23.4, 23.2. Five were undocumented here; now summarised in SKILL.md § Upstream breaking changes. The doc's own caveat is worth repeating: *"These changes may not be present in all distributions … many operating system vendors patch out breaking changes"* — so confirm against the actual image. |
| 24.1 snapd.seeded ordering removed | `doc/rtd/reference/breaking_changes.rst` (24.1, "Removed Ubuntu's ordering dependency on snapd.seeded") | `main` | 2026-12-09 | "If a user-provided script relies on a snap, it must now be prefixed with `snap wait system seed.loaded`"; example `runcmd: [[snap, wait, system, seed.loaded], [snap, install, …]]`. Not in the noble patch series, so it applies on both LTS releases. |
| **25.1.4 strict datasource identity** | `doc/rtd/reference/breaking_changes.rst` (25.1.4) | `main` | 2026-12-09 | `ds-identify` now requires strict identification via DMI / kernel cmdline / explicit `datasource_list:`; the old late-discovery mode (bring up networking, probe well-known link-local IPs) was removed to stop a local bad actor answering provisioning requests. Affects **Ec2 / OpenStack / AltCloud on non-x86** without DMI. If nothing is identified, **cloud-init stays disabled and configures nothing at boot**. Mitigations: `--config-drive true`, or pin `datasource_list:`. |

| 26.2 default-user merge order | `ChangeLog` 26.2 "prioritize user-data.users over the default user config" (#6860, fixes #6703); `cloudinit/distros/ug_util.py` | `26.2` | 2026-12-09 | `mergemanydict` order flipped from `[def_user_cfg, def_config, parsed_config]` to `[parsed_config, def_config, def_user_cfg]` (`_normalize_users`), so keys on the user-data entry for the default user now win. Reported case: `users: [default, {name: ubuntu, hashed_passwd, lock_passwd: false}]` left the account locked (`!hash`). New integration test: a hashed `passwd` without `lock_passwd` override stays locked. Both LTS releases ship 26.2; no noble patch touches it. |
| 26.2 Jinja sandbox | `ChangeLog` 26.2 "Harden Jinja template rendering with sandboxing" (#6888); `cloudinit/templater.py` (`SandboxedEnvironment`, L138 at 26.2) | `26.2` | 2026-12-09 | `SandboxedEnvironment` replaces `jinja2.Template`; `SecurityError` is caught in the payload handler, which ignores the template with a warning. Not in `breaking_changes.rst`. |
| 26.2 fstab escaping | `ChangeLog` 26.2 (#6911, GH-3603) | `26.2` | 2026-12-09 | Mount points with space, tab, newline or backslash are octal-escaped (`\040`, `\011`, `\012`, `\134`) in `/etc/fstab`; directories are created with the real characters. |


<!-- Grounding note: authored 2026-07-21 against a local checkout of canonical/cloud-init
@ main (26.1, June 2026). network-config v2 == netplan format (see ubuntu-netplan); the
installer path (autoinstall: key in NoCloud user-data) is owned by ubuntu-autoinstall.
Both siblings carry their own sources.md. The `99-disable-network-config.cfg` filename is
a documented convention, not a repo constant — the mechanism is `network: {config: disabled}`. -->


## 2026-07-21 freshen

Same shape as the sibling `ubuntu-autoinstall` pass: **`main` is active
(pushed 2026-07-17) while the latest release is ~5 months old (26.1,
2026-02-28)**. A release-tag check would have reported "nothing to do"; the
source and docs were re-read instead.

**Verified unchanged:** the netplan render target (`netplan.py` L23), the
NoCloud optional-seed list (`DataSourceNoCloud.py` L102), and the 26.1
ntp→ntpsec migration.

**Gap found and closed:** the skill cited only *two* entries from
`breaking_changes.rst` (24.3 service rename, 24.1 `datasource_list` None). The
doc actually carries nine, and **five were undocumented** — 26.1, 25.3, 25.1.4,
25.1, 24.4. The important one is **25.1.4 strict datasource identity**, which is
a security hardening that can leave cloud-init **silently disabled** on non-x86
Ec2/OpenStack/AltCloud images, and which strengthens the rationale for the
`datasource_list:` pin this skill already recommends for air-gapped use.

**Method note:** citing individual entries from a changelog-style doc leaves no
signal when new entries appear above them. Read the whole file and diff the
version headings (`grep -nE '^[0-9]+\.[0-9]+' breaking_changes.rst`) rather than
re-checking the two rows already quoted.
