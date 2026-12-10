# Sources

Freshened: 2026-12-09 (exceptions: 3 rows, noted inline)

Dell manuals URLs need their `?guid=...` query parameter to resolve — a bare URL 404s because of SPA routing, which is not link rot. Dell KB pages 403 to bare curl and load through WebFetch.

Dated index of authoritative URLs and local artifacts. `freshen` mode
reads this file, probes each row, and writes the `Freshened:` header
stamp. The per-row `Last verified` column is legacy.

## Convention

Each row has `Source`, `URL`, `What it contains`, `Last verified`
(YYYY-MM-DD), `Pinned` (optional). Rows marked
`<!-- ignore-freshen -->` are intentionally not refreshed.

## Most recent freshen pass: 2026-12-09

Skill authored 2026-05-17 against a fresh local clone of
`dell/dellemc-openmanage-ansible-modules` at commit `50215ac9`
(`Merge pull request #1098 from dell/dependabot/pip/pytest-9.0.3`),
collection version `10.0.2`. All sources verified at authoring time.

## Local clones and artifacts (primary sources of truth)

| Source | Path | What it contains | Last verified | Pinned |
|--------|------|------------------|---------------|--------|
| dell/dellemc-openmanage-ansible-modules | `dell/dellemc-openmanage-ansible-modules` (typical local clone) | Full collection source — modules, module_utils, roles, docs, CHANGELOG. Cited paths in `references/*.md` are relative to repo root; access via local clone or `gh api repos/dell/dellemc-openmanage-ansible-modules/contents/<path>`. | 2026-12-09 | collections @ 50215ac9 (v10.0.2); the clone is behind v11.0.0 — v11.0.0 paths were read from the release tarball (0047b49) |
| iDRAC 10 Attribute Registry PDF (1.30.xx) | Dell support portal (search "iDRAC10 Attribute Registry 1.30") | Official Dell registry, March 2026 / Rev A01. Source of truth for Chapter 2 (Deprecated), Chapter 3 (Reorganized), Chapter 4 (Changed). **Exception:** portal-search only, no stable URL; a 2026-10-20 web search found no 1.30.xx-or-later registry URL; the dl.dell.com PDF cited in upstream #1133 returns 403 to curl and WebFetch (2026-12-07). | 2026-09-15 (unreachable 2026-12-09) | March 2026 / Rev A01 |

## Official Dell documentation

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| Dell KB 000437501 — iDRAC HTTP basic authentication changes | https://www.dell.com/support/kbdoc/en-us/000437501/idrac-http-basic-authentication-changes | The canonical reference on the `Enabled`/`Unadvertised`/`Disabled` tri-state, version cutovers (iDRAC 9 ≥ 7.30.10.50, iDRAC 10 ≥ 1.30.10.50). 14G systems cut over at 7.00.00.184, where 'Configuration through the iDRAC Web UI is not supported' (RACADM / Redfish only). Names `ansible.builtin.uri` + `force_basic_auth: true` as the client fix for Unadvertised. GUI path given is still `iDRAC Settings -> Services -> Redfish -> HTTP Basic Authentication`. WebFetch OK; bare curl 403. | 2026-12-09 | KB v8, last modified 2026-09-24 |
| Dell KB 000305325 — iDRAC10 releases and release notes | https://www.dell.com/support/kbdoc/en-us/000305325/idrac10-versions-and-release-notes | Master tracking page for iDRAC 10 firmware versions. **The ceiling has moved past the `1.30.10.50` this row used to name** — read the page for the current figure rather than quoting one from here. Dell serves `curl` a block page; WebFetch reads it. 2026-10-20: page v12 (modified 2026-07-08) lists 1.30.10.50 (2026-03-16), 1.30.30.50 (Jun 15), 1.30.33.10 (Jun 23), 1.30.31.10 (Jun 26); no 1.40.x line. | 2026-12-09 | — |
| Dell KB 000356005 — 17G recommended BIOS + iDRAC10 | https://www.dell.com/support/kbdoc/en-us/000356005/poweredge-recommended-bios-and-idrac10-upgrades-for-17th-gen | BIOS + iDRAC10 upgrade guidance for 17G. Lists no per-platform iDRAC10 versions (affected: 1.20.xx series; R470/R570/R670/R770/R6715/R6725/R7715/R7725) and points to Dell's separate 'Minimum, Recommended, and Latest Code Versions' article. Page v8, modified 2026-05-23. | 2026-12-09 | — |
| Dell KB 000348267 — iDRAC 10 platform support list | https://www.dell.com/support/kbdoc/en-us/000348267/poweredge-support-for-integrated-dell-remote-access-controller-10-idrac10 | iDRAC 10 support statement (affected versions 1.10.xx / 1.20.xx / 1.30.xx, '17th Generation Servers'). Carries **no** platform list — use KB 000137343 for models. Page v14, modified 2026-09-03. | 2026-12-09 | — |
| Dell KB 000132986 — Dell catalog endpoints | https://www.dell.com/support/kbdoc/en-us/000132986/dell-emc-catalog-links-for-poweredge-servers | downloads.dell.com catalog URIs (v17, modified 2026-06-12) (`Catalog.gz`, `Catalog.xml.gz`) for Dell Repository Manager / OpenManage Enterprise / idrac_firmware updates. Unchanged on 17G. | 2026-12-09 | — |
| Dell KB 000137343 — Identifying server generation | https://www.dell.com/support/kbdoc/en-us/000137343/how-to-identify-which-generation-your-dell-poweredge-server-belongs-to | 'PowerEdge: Servers by generation' — 17G model table (R470, R570, R670, R770, R770AP, R6715, R6725, R7715, R7725, R7725xd, M7701, M7725, XE7740, XE7745, XE9780, XE9785, XE9785L, XR8720t, plus 'Dell Server 8712' (formerly XE8712), 'Dell Server 9712a/9712b'; R670/R770 'iDRAC10 or Open Server Manager'; full listing: M7701 is an Enclosure and it and Dell Server 9712a/9712b show remote management N/A, M7725 iDRAC10; re-read 2026-12-10). No R170/R270/R370, R870/R970, C6715/C7715 (v38, modified 2026-06-03), plus generation detection from model number, dmidecode, racadm, OS files. | 2026-12-09 | — |
| Dell KB 000240160 — OSM → iDRAC 10 conversion | https://www.dell.com/support/kbdoc/en-us/000240160/conversion-from-open-server-manager-to-idrac10 | R670/R770 conversion path; explains the intermediate `bmc` manager-ID anomaly. | 2026-12-09 | — |
| iDRAC 10 Attribute Registry (HTML) | https://www.dell.com/support/manuals/en-us/poweredge-r770/idrac10_ar_guide_1.10.05.00/idrac-attributes | Web-rendered version of the registry (1.10.05.00). PDF version 1.30.xx is the local-clone source. | 2026-09-15 (403 to curl 2026-12-09) | 1.10.05.00 |
| Dell community — "iDRAC DCIM roadmap" (WS-MAN removal) | https://www.dell.com/community/en/conversations/systems-management-general/idrac-dcim-roadmap/647fa2b6f4ccf8a8de852b92 | Dell employee (ajay_shenoy, 2023-02-28): "WSMAN will be 'removed' in iDRAC10/17th Generation. You will not be able to use WSMAN and WMI." — plus "DCIM view classes will not be supported… use the Redfish equivalent properties in the OEM sections." Corroborates the Attribute-Registry-sourced WS-MAN claim in `troubleshooting.md` #13 with a second, on-the-record Dell source. Caveat: a forward-looking roadmap post, not a shipped-product statement; treat as strong-but-not-definitive. | 2026-12-09 | — |
| iDRAC 10 Security Configuration Guide — Redfish session login | https://www.dell.com/support/manuals/en-us/poweredge-r6715/idrac10_1.xx_scg/redfish-session-login-authentication | Dell's official documentation of the Redfish session-token flow (section present in the guide's table of contents). | 2026-09-15 (403 to curl 2026-12-09) | 1.xx |

## Ansible documentation

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| `dellemc.openmanage.idrac_session` | https://docs.ansible.com/ansible/latest/collections/dellemc/openmanage/idrac_session_module.html | Module reference — params, return values, examples. `version_added: 9.2.0`. | 2026-12-09 | latest |
| `dellemc.openmanage.idrac_attributes` | https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/idrac_attributes_module.html | Module reference — `x_auth_token` `added_in: 9.3.0`, env fallback `IDRAC_X_AUTH_TOKEN`. | 2026-12-09 | latest |
| `dellemc.openmanage` collection (Galaxy) | https://galaxy.ansible.com/dellemc/openmanage | Galaxy listing — version, install command. Galaxy v3 API `highest_version` = 11.0.0. | 2026-12-09 | 11.0.0 |
| `ansible.builtin.uri` | https://docs.ansible.com/ansible/latest/collections/ansible/builtin/uri_module.html | Stock URI module — `force_basic_auth` parameter for the iDRAC 10 BasicAuth-Unadvertised fallback. | 2026-12-09 | latest |

## GitHub repo

| Source | URL | What it contains | Last verified | Pinned |
|--------|-----|------------------|---------------|--------|
| dell/dellemc-openmanage-ansible-modules | https://github.com/dell/dellemc-openmanage-ansible-modules | Source repo for the collection. Per-module token support (`auth-and-session.md` table) read from each `plugins/modules/*.py` `main()` at v10.0.2 and v11.0.0: `IdracAnsibleModule`/`RedfishAnsibleModule` add `x_auth_token`; `AnsibleModule(idrac_auth_params)` has no `x_auth_token` and requires `idrac_user`+`idrac_password`. `idrac_server_config_profile` is `IdracAnsibleModule` (token-capable) at both tags. | 2026-12-09 | v11.0.0 (tag 0047b49) |
| CHANGELOG.rst (collections branch) | https://github.com/dell/dellemc-openmanage-ansible-modules/blob/collections/CHANGELOG.rst | The authoritative version-by-version log of iDRAC 10 enablement (v9.2.0 idrac_session, v9.3.0 x_auth_token, v9.8–v10.0.0 per-module enablement, v10.0.1+ known issues, v11.0.0 OMSDK + module removals). | 2026-12-09 | v11.0.0 |
| Releases | https://github.com/dell/dellemc-openmanage-ansible-modules/releases | Per-tag release notes. Latest tag v11.0.0 published 2026-09-29: removed OMSDK dependency and 8 modules (`dellemc_configure_idrac_eventing`, `dellemc_configure_idrac_services`, `dellemc_idrac_lc_attributes`, `dellemc_system_lockdown_mode`, `idrac_network`, `idrac_timezone_ntp`, `dellemc_idrac_storage_volume`, `idrac_syslog`); removed `idrac_bios` share_*/`boot_sources` params; added `idrac_bios_registry_info`, `idrac_network_attributes_info`, `idrac_network_info`, `idrac_session_info`; `idrac_session` self-session protection. No bugfix entries. v10.0.3 (2026-06-23) was maintenance only. | 2026-12-09 | v11.0.0 |
| docs/README.md (collections branch) | https://github.com/dell/dellemc-openmanage-ansible-modules/blob/collections/docs/README.md | Per-module iDRAC 9 / iDRAC 10 support matrix (11.0.0: every listed module ✓ on both). Top-level README.md at v11.0.0: 'Ansible Core >= 2.19.0 and 2.18.8 for iDRAC Modules', 'Ansible Core = 2.20.0 and 2.19.0 for OME modules', 'Python >= 3.11.0', iDRAC9 firmware ≥ 7.10.90.00, iDRAC10 ≥ 1.20.50.50. `meta/runtime.yml` says `requires_ansible: >=2.16.0` (looser than the README). ansible-core latest 2.22.1 (2026-11-30); README requirements unchanged on the collections branch (head 16345e5, 2026-10-08, after the v11.0.0 tag). | 2026-12-09 | v11.0.0 |
| Open issue #1103 — `redfish_powerstate` `oem_reset_type` on iDRAC 10 | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/1103 | Module gates the virtual AC power-cycle on an iDRAC 9 firmware string (`7.00.60`), so every iDRAC 10 (`1.xx`) box is *skipped*, not failed. Source of `troubleshooting.md` #17. Filed 2026-06-09; still OPEN with 0 comments on 2026-10-20; `MINIMUM_SUPPORTED_FIRMWARE_VERSION = "7.00.60"` and the `skipped=True` exit still present in `plugins/modules/redfish_powerstate.py` at v11.0.0. | 2026-12-09 | unfixed in 11.0.0 |
| Open issue #1133 — R770 AC power recovery on iDRAC 10 | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/1133 | Reporter: `ServerPwr.1.AcPwrRcvryDelay` via `idrac_attributes` returns `PropertyUnknown` on 1.30.30.50/.55; open, 0 comments on 2026-12-07. Source of the caveat in `idrac-10-deltas.md` §4. | 2026-12-09 | — |
| Issue #1146 — `idrac_bios` ignores `job_wait` with Immediate | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/1146 | CLOSED; fix PR #1151 merged 2026-09-30 on the collections branch, not in a release (latest v11.0.0). Source of `troubleshooting.md` #18. | 2026-12-09 | unreleased |
| Issue #1149 — `ConvertToRAID` KeyError on iDRAC 10 disk | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/1149 | CLOSED; fix PR #1150 merged 2026-09-30, unreleased. `troubleshooting.md` #18. | 2026-12-09 | unreleased |
| Open issue #1156 — `idrac_lifecycle_controller_logs` filtered network-share export | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/1156 | Reported against 11.0.0; open (still open 2026-12-09). Seen and not adopted 2026-12-09: #1153 (OME-only `enforce_validate_certs` KeyError, closed, fixed on branch), #1155 (11.0.0 release lacks signed tarball), #1157 (`idrac_secure_boot` ssh error: missing `connection: local`, user error), #1158 (gzip catalog feature request). `troubleshooting.md` #18. | 2026-12-09 | open |
| Open issue #1102 — OIDC workload identity | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/1102 | Feature request for OIDC/workload-identity auth (zero-trust / sovereign cloud). Out of scope for this skill today — logged so a future freshen notices if it ships. | 2026-12-09 | — |
| Open issue #1007 — easy way to get iDRAC generation | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/1007 | Open feature request — the reason `troubleshooting.md` #11 has a workaround section. | 2026-12-09 | — |
| Issue #1054 — `idrac_user` writes fail on iDRAC 10 with misleading TLS error | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/1054 | Source of `troubleshooting.md` #1. | 2026-12-09 | — |
| Issue #1038 — `idrac_network` fails on 17G (iDRAC 10) | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/1038 | Co-cited with #1054 in `troubleshooting.md` #1 and SKILL.md ("things that break") for the `idrac_network` → `idrac_network_attributes` rename. CLOSED. | 2026-12-09 | — |
| Issue #1053 — `idrac_system_info` SystemBoardInletTemp→InletTemp rename | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/1053 | Source of `troubleshooting.md` #2. | 2026-12-09 | — |
| Issue #947 — `idrac_user` privilege regression on iDRAC 10 | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/947 | Source of `troubleshooting.md` #3. | 2026-12-09 | — |
| Issue #959 — SCP export fails on iDRAC 10 | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/959 | Source of `troubleshooting.md` #5. CLOSED 2025-08-05; CHANGELOG v10.0.0 lists it as a bugfix and adds iDRAC10 support to `idrac_server_config_profile` (Major Changes). The SCP revert-with-new-user known issue is listed in the v10.0.0, v10.0.2 and v10.0.3 sections. | 2026-12-09 | fixed in 10.0.0 |
| Issue #1058 — `idrac_os_deployment` rejects `/` in iso_image | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/1058 | Source of `troubleshooting.md` #6. | 2026-12-09 | — |
| Issue #1008 — collection 10.0.0 dropped iDRAC 8 | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/1008 | Source of `troubleshooting.md` #7. | 2026-12-09 | — |
| Issue #1046 — ansible-core 2.18+ TypeError on `_configure_auth` | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/1046 | Source of `troubleshooting.md` #10. | 2026-12-09 | — |
| Issue #1101 — `idrac_system_info` missing VirtualDisk on iDRAC 10 | https://github.com/dell/dellemc-openmanage-ansible-modules/issues/1101 | Source of `troubleshooting.md` #8. | 2026-12-09 | — |
| PR #865 — `[Module][idrac_session] - 17G support` | https://github.com/dell/dellemc-openmanage-ansible-modules/pull/865 | Token-auth foundation for iDRAC 10. | 2026-12-09 | merged 2025-05-13 |
| PR #1069 — `idrac_user` / `custom_privilege` fix | https://github.com/dell/dellemc-openmanage-ansible-modules/pull/1069 | Fix for `custom_privilege:` bitmap collapse (`troubleshooting.md` #4). MERGED 2025-12-19, shipped in collection 10.0.2 (published 2026-04-01). | 2026-12-09 | merged 2025-12-19 |
| PR #1061 — sensor URI rename fix | https://github.com/dell/dellemc-openmanage-ansible-modules/pull/1061 | Iterate SensorCollection, only fetch listed sensors. | 2026-12-09 | merged 2025-11-12 |
| PR #1034 — defensive sensor check | https://github.com/dell/dellemc-openmanage-ansible-modules/pull/1034 | Companion to #1061. | 2026-12-09 | merged 2025-09-23 |
