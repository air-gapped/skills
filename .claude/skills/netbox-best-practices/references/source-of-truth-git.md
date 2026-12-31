# NetBox and git as source of truth

For an agent (or a team) that wants git history, review or GitOps on top of
NetBox. The official `netbox-branching` skill covers the branch lifecycle and
API; the official `netbox-automation-patterns` skill (`gitops-workflows.md`)
covers webhook/export/Terraform pipeline shapes. This file covers what they
leave out: who owns which object, how deletes and conflicts are handled, a
YAML layout, the CI wiring, and how an agent edits safely.

Contents: The rule: one owner per object type · Pick a pattern (A ownership
per type, B netbox-branching, C full two-way sync) · Git → NetBox: GitLab CI
with Ansible · NetBox → git: scheduled export · YAML layout · Agent-first
editing (MCP servers) · Versions and air gap.

## The rule: one owner per object type

In patterns A and B every object type has exactly one owner: **git** or **NetBox**. The owner is
where edits happen; the other side only receives copies. Pattern C is the exception: both sides may
edit the types it carries, and a person settles what conflicts.

Two cases have no safe automatic answer. Design so they cannot happen, and stop
the run when they do (pattern C asks a person instead):

| Unresolvable case | Why |
|---|---|
| The same object edited on both sides since the last sync | Without a record of the last agreed value, either side's edit is lost |
| An object deleted on one side and edited on the other | Re-creating loses the delete; deleting loses the edit |

Write the ownership map down (a `README` in the data repo) before writing any
pipeline. An object type nobody owns is the first drift.

## Pick a pattern

| | A. Ownership per object type | B. netbox-branching | C. Full two-way sync |
|---|---|---|---|
| Edits happen | Git for slow types; NetBox for fast types | In a NetBox branch, merged after review | Either side |
| Git holds | Slow types as source; everything as a nightly export | Export of main after each merge | Both directions |
| Review before change | Merge request (git types only) | Branch diff ("Changes Ahead") | Optional, git side only: a push to main is written at once |
| Use when | Most sites. Racks, sites and IP plans change by plan; cables and IPs change daily | Review is wanted for every type, and people prefer the NetBox UI | People must be able to edit the same type on both sides |
| Main risk | Someone edits a git-owned type in the UI; the next apply overwrites it | Branch goes stale or unmergeable; a token writes to main when the branch header is missing | Conflicts, renames and partial failures; the hardest to make reliable |
| Delete handling | Git types: prune step (below). NetBox types: delete in NetBox; the export shows the removal | Deletes merge like any change. Edit-after-delete between branch and main makes an iterative merge fail | A deletion needs proof (merge request or change log); edited on the other side = ask |
| Cleanup | Prune git-owned objects missing from git, only if tagged `git-managed` | Archive merged branches; delete abandoned ones before changelog retention (default 90 days) expires their sync window | None after a stopped run; protect the branch that holds the base |

Default to **A**. Add **B** for the NetBox-owned types when review is wanted
there too. Choose **C** only with an explicit owner for its failures.

### A. Ownership per object type

| Owner | Object types (typical) |
|---|---|
| Git | sites, locations, racks, manufacturers, device types, device roles, platforms, VLAN groups, VLANs, VRFs, prefixes |
| Git or NetBox (choose per site) | devices: git when they are planned before install; NetBox when they are onboarded from the hardware |
| NetBox | interfaces, IP addresses, MAC addresses, cables |
| Neither (generated) | config contexts and templates: NetBox **Data Source** of type git reads them natively (Operations → Data Sources, sync job or auto sync) |

- Lock git-owned types in NetBox: give people view-only object permissions on
  them; only the CI token has add/change/delete.
- Tag every object the apply step creates with `git-managed`. The prune step
  deletes only tagged objects, so an object created by hand is reported, never
  deleted.
- Export everything (both owners) nightly to `export/` in the same repo, never
  over the hand-written source files. The source files hold only git-owned
  types; a git-owned device lists no `interfaces:` when NetBox owns
  interfaces (the device type's templates create them), and the export shows
  them nested.

### B. netbox-branching

- Changes go into a branch; reviewers read "Changes Ahead"; merge; the export
  job writes main to git.
- Sync the branch from main immediately before merging. Use the iterative
  merge by default; squash recovers duplicate-object conflicts.
- A branch whose last sync is older than `CHANGELOG_RETENTION` can no longer
  be synced. Keep branches short.
- Custom scripts, `nbshell` and plugin jobs that change an object without
  calling `obj.snapshot()` first leave no before-image; conflict detection
  silently skips that object at merge.
- Install on the official image: build a derived image `FROM` the official NetBox image with
  `RUN uv pip install netboxlabs-netbox-branching` (PyPI name is `netboxlabs-netbox-branching`;
  `netbox-branching` does not exist on PyPI; no `pip`, no install at container start). Release 1.2.x
  needs NetBox 4.7.0+; NetBox 4.6.x needs the 1.1.x line, or upgrade NetBox first.
  Config: `GRANT CREATE ON DATABASE <db> TO <role>;` (a schema per branch);
  `DATABASES = DynamicSchemaDict({...})` from `netbox_branching.utilities`;
  `DATABASE_ROUTERS = ['netbox_branching.database.BranchAwareRouter']`;
  `netbox_branching` is the **last** entry in `PLUGINS`.
- Withhold the "Merge branch changes into main" permission from agents and
  automation; a human merges.
- No plugin setting confines a token to branches. A token with write
  permission that omits `X-NetBox-Branch` writes to main.
- Version lines: see [Versions](#versions-and-air-gap).

### C. Full two-way sync

Worked example, in daily use on one install: `assets/netbox-git-sync/` (Python,
GitLab CI, tests that need no network; its `README.md` has the set-up). It
carries **VLANs, prefixes and cables** both ways and `devices.yml` as a
read-only copy. It does not carry tags, tenant, comments, custom fields, VRF or
the rest of `left_out` in `netbox.py`; its log names the ones that are filled in. Needs NetBox 4.6+ (the `ETag` header).

**Keep a third copy: the base**, what both sides held when they were last
equal, on a branch only the job should write. It turns "they differ" into "who
changed what", field by field:

| Since the base | The job |
|---|---|
| One side changed the field | carries it to the other |
| Both changed it, to the same value | moves the base |
| Both changed it, to different values | writes nothing to that object; opens a merge request: merge = NetBox's value, close = git's. Until then the two differ, on purpose |
| Gone from git through a merge request with a green pipeline, untouched in NetBox | deletes in NetBox |
| Gone from git by a plain push | deletes nothing, asks |
| Gone from NetBox, deletion in its change log, unchanged in git | removes it from git |
| Gone on one side, changed on the other | asks |
| Gone from NetBox, no deletion in the log | stops: the job's user may have lost its view permission |

Match by NetBox id, stored in the YAML, so a rename is one change and not a
delete and a create. An entry without an id is new, unless NetBox already has
one with the same natural key. If the base is lost, an object deleted on one
side comes back: protect that branch.

**Three rules. Nearly every silent fault found in review and testing broke one:**

1. **Read who wrote a value from the change log; never infer it from today's
   value.** A run that dies after a write and before moving the base otherwise
   takes its own write for a person's, or the reverse. The job writes as a user
   of its own and names the fields it updated in `changelog_message`. A reference
   proves nothing by itself: the VLAN a prefix points at may have been
   renumbered since.
2. **Ask when it cannot be shown.** A field with no known base value is a
   question, not a guess.
3. **Every deletion needs its own proof, each time:** the merge request that
   took that id out of the parsed file, or the deletion in NetBox's change log.
   An old approval never covers a new deletion.

Also: one run at a time (`resource_group`); a limit on objects changed in
NetBox, or deleted on either side, per run (5 in the example); after writing, read NetBox again before moving the base; a
webhook starts the run and a schedule catches a lost webhook. Known gap: the
job checks the object just before it deletes, but an edit in that last moment
goes with it.

**Add an object type** to the example:

1. A `Kind` in `KINDS` in `netbox.py`: API path, title, natural key, sort order,
   one `Field` per attribute, and `left_out` for what the YAML does not carry.
   Add its type to the map in `Kind.__init__`. Order is write order: place it
   after the types it points at. When another synced type points at it, extend
   the places in `sync.py` and `Tables` that treat VLANs that way (written
   first, deleted last, names that are coming).
2. A field that points at another object: a `table`, `read=named(...)`, and its
   lookup in `Tables.rows`. A type-plus-id reference also needs its own branch in
   `Field.to_netbox`.
3. In `set_rights.py` the type in `WRITES` and what it points at in `READS`; in
   `make_webhook.py` the type in `object_types`. Run both again; `set_rights.py`
   makes one more token each time, so take it into use or `drop` it.
4. Rows in the tests and an empty data file. The dry run on an empty file says
   nothing about lookups: put one new entry in the branch, read the dry run, take
   it out before the merge.

## Git → NetBox: GitLab CI with Ansible `netbox.netbox`

```yaml
# .gitlab-ci.yml in the data repo
stages: [plan, apply]
variables:
  NETBOX_API: https://netbox.example.com
plan:
  stage: plan
  rules: [{ if: '$CI_PIPELINE_SOURCE == "merge_request_event"' }]
  script:
    - ansible-playbook apply.yml --check --diff     # check mode only reads; a read-only token is enough
apply:
  stage: apply
  rules: [{ if: '$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH' }]
  resource_group: netbox            # one apply at a time
  script:
    - ansible-playbook apply.yml
```

- Two masked CI variables: the write token is protected (default branch only);
  the MR pipeline gets a read-only token (`write_enabled: false`). A merge
  request from a fork or feature branch can never reach the write token.
- `apply.yml` loads the files in dependency order and loops each over its
  module (`netbox_site`, `netbox_rack`, `netbox_device`, `netbox_cable`, …).
- Modules are idempotent and not declarative: a line removed from YAML leaves
  the object in NetBox. Deletes need the prune step.
- **Prune step** (git-owned types only): list the type in NetBox filtered by
  `tag=git-managed`; every object not in the file is deleted with
  `state: absent` in apply and listed in plan. Run prune in reverse
  dependency order (cables before devices before racks before sites).

## NetBox → git: scheduled export

- GitLab scheduled pipeline; token with `write_enabled: false` and view
  permissions only.
- Write the same YAML layout as the git → NetBox side, so a diff reads the same
  either way. Sort lists by natural key, drop `id`, `url`, `created`,
  `last_updated` and computed fields (`_occupied`, `cable` on an interface,
  `count_*`); otherwise every run produces noise.
- On 4.7, add `?omit=config_context` to device and VM reads.
- Commit only on change: `git add -A && git diff --cached --quiet || git commit`.
  Put the changelog's users and object names for the window in the commit
  message, so the commit says who changed what.
- The export never feeds back into NetBox in pattern A or B.

## YAML layout (patterns A and B)

Pattern C keeps ids and has its own layout: see its `README.md`.

One file per object type, applied in dependency order. The export writes the
same layout under `export/`; the source tree holds only the git-owned files.

```
netbox-data/
├── 01-sites.yml
├── 02-racks.yml
├── 03-device-roles.yml
├── 04-device-types/        # devicetype-library YAML, one file per model
├── 05-devices.yml          # interfaces nested under each device
├── 06-vlans.yml
├── 07-prefixes.yml
├── 08-ip-addresses.yml
└── 09-cables.yml
```

```yaml
# 05-devices.yml — references by name, never by NetBox ID
- name: sw-core-01
  site: dc1
  rack: dc1-r01
  position: 40
  face: front
  device_type: ex4400-48t
  role: core-switch
  status: active
  primary_ip4: 10.0.0.2/24          # must exist in 08-ip-addresses.yml
  interfaces:
    - { name: et-0/0/0, type: 100gbase-x-qsfp28 }
    - { name: ae0, type: lag }
    - { name: et-0/0/1, type: 100gbase-x-qsfp28, lag: ae0 }
- name: pp-dc1-r01-01
  site: dc1
  rack: dc1-r01
  position: 42
  device_type: patch-panel-24-rj45  # front/rear port pairing comes from this device type
  role: patch-panel

# 08-ip-addresses.yml — attached to device + interface
- { address: 10.0.0.2/24, device: sw-core-01, interface: ae0, dns_name: sw-core-01.example.net }

# 09-cables.yml — physical cables only; each end is device + port
- a: { device: srv-01, interface: eth0 }
  b: { device: pp-dc1-r01-01, rear_port: "12" }
  type: cat6a
- a: { device: pp-dc1-r01-01, front_port: "12" }
  b: { device: sw-core-01, interface: ge-0/0/12 }
  type: cat6a
```

- Do not write the patch panel's internal front↔rear link as a cable. NetBox
  takes it from the device type and traces end to end through it.
- A rename changes every line that references the name; make it one commit.
- Interface and port names in cables are quoted strings (`"12"`); unquoted
  digits become integers.
- `09-cables.yml` becomes the largest file. Keep one cable per entry.
- Map the file to the 4.0 module shape:
  `a_terminations: [{object_type: dcim.interface, device: srv-01, name: eth0}]`
  (`dcim.rearport`, `dcim.frontport`, `dcim.powerport`, `dcim.poweroutlet`
  for the other end kinds).

## Agent-first editing

Pick the write path by the owner of the object type:

| Path | For | Guard |
|---|---|---|
| YAML in git → MR → CI plan → human merge → apply | Git-owned types; bulk cable work | The agent never holds the CI token |
| NetBox branch via REST (`X-NetBox-Branch: <schema_id>`) | NetBox-owned types when review is wanted | Agent token lacks the merge permission; a human merges. Send every write through one wrapper that sets the header: without it the same token writes to main |
| YAML in git, or NetBox itself, with the two-way job between them | Types that pattern C carries | Either side reaches the other within minutes and without review, unless main takes merge requests only. Never write as the job's own user: the job would take the edit for its own |
| REST or Ansible on main with a scoped token | Small NetBox-owned fixes with no review | Object permissions limited to the types and actions the task needs; `write_enabled` tokens only for that agent |

- **Never give an agent a superuser token.** Create a user per agent with
  object permissions for exactly the types it edits; NetBox records that user
  in the changelog. Run NetBox 4.7.7 or later: 4.7.4–4.7.7 fixed several paths
  (bulk component creation, virtual-chassis member adds, delete 409 listings)
  that skipped the user's object permissions.
- **Dry run before every write.** Ansible: `--check --diff`. Branching:
  `POST …/branches/<id>/merge/` with `{"commit": false}` (also `sync/`,
  `revert/`). Plain REST has no dry run; read the current object first and
  show the diff.
- **Cables:** an agent writes YAML cables reliably: two ends, each device +
  port. Before writing, check both ports exist and have no cable (NetBox
  rejects a second cable on a port). After apply, trace the path
  (`GET /api/dcim/interfaces/<id>/trace/`) and compare with the intended path.
- **Interfaces from a live host:** read burned-in MACs (`ethtool -P`), not the
  current MAC; a bond member reports the bond's MAC. Model the bond as a
  `lag` interface and parent VLAN interfaces to it.
- **Ansible into a branch:** both 3.24 and 4.0 modules take a `headers` dict
  that is merged into every request; set
  `headers: {X-NetBox-Branch: <schema_id>}` on each task. Before the first real
  use, run one task against a staging branch and confirm the object exists in
  the branch and not in main.

### MCP servers

| Server | Writes | Runs where | Use |
|---|---|---|---|
| `netboxlabs/netbox-mcp-server` (community, Apache-2.0) | No, read-only by design | Local stdio or HTTP; `pip install netbox-mcp-server`; works air-gapped with a carried wheel | Agent reads, changelog queries, free-prefix lookups |
| NetBox Labs Platform MCP Server | Yes | NetBox Cloud only; not downloadable; Enterprise "coming" | Not an option for self-hosted or air-gapped NetBox |

An agent on self-hosted NetBox reads through the community MCP server and
writes through one of the paths above.

## Versions and air gap

| Component | Version to use | Notes |
|---|---|---|
| `netbox.netbox` 3.24.0 | Reads (`nb_inventory`, `nb_lookup`) on any 4.x; needs ansible-core 2.16+ (3.23.1 is the last for 2.15); `pynetbox` 7.6.0+ for v2 tokens, with `nb_inventory` `token: {type: Bearer, value: nbt_…}` | Integration tests cover NetBox 4.0–4.5 only; on 4.6+ fields newer than 4.5 are dropped silently. Needs `pynetbox`, `packaging`, `pytz` |
| `netbox.netbox` 4.0.0 | Writes on NetBox 4.6/4.7, once final; needs NetBox 4.6+ and ansible-core 2.16+; a NetBox 4.5 instance stays on `netbox.netbox:<4.0.0` | Only rc.2 exists; `ansible-galaxy` skips pre-releases unless the version is explicit (`netbox.netbox:==4.0.0-rc.2`) or `--pre` is given. Open bug ansible_modules#1634: assigning an existing MAC creates a duplicate; lower-case `mac_address` on an interface reports a change every run. No Python dependencies beyond ansible-core |
| `netbox-branching` 1.2.x | NetBox 4.7.x only | 1.1.x for NetBox 4.4.1–4.6.x; neither line loads on the other's NetBox |
| Diode (server 2.4.x, plugin 1.17.0+ for NetBox 4.7) | Automated ingest (discovery agent, SDKs), not reviewed edits | GA; NetBox Limited Use License 1.0, not open source |

**Air gap:** pin exact versions and carry the artifacts in.

```bash
# outside
ansible-galaxy collection download netbox.netbox:==3.24.0 -p ./bundle
pip download pynetbox packaging pytz -d ./bundle/wheels   # 3.x only
pip download netbox-mcp-server -d ./bundle/wheels
# inside
ansible-galaxy collection install ./bundle/netbox-netbox-3.24.0.tar.gz
pip install --no-index --find-links ./bundle/wheels pynetbox packaging pytz netbox-mcp-server
```

Run `pip download` with the same Python minor version and platform as the
inside host (`--python-version`, `--platform`, `--only-binary=:all:`), or the wheels will not install.
Pin the collection in `requirements.yml` (`version: ==3.24.0`) so CI never
resolves a newer one from a mirror.
