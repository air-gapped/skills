# The version ladder, the edition reality, the target, and version detection

## Contents
1. The ladder (no minor skipping) + per-minor bundled stack
2. Release state
3. Security advisories on the ladder
4. Editions — community vs Prime
5. Choosing the target ("latest stable")
6. Version detection on an air-gapped cluster (kubectl-only)

## The ladder (no minor skipping)

Authoritative: Harvester docs `docs.harvesterhci.io/v1.9/upgrade/index` (source file `upgrade/automatic.md`; unversioned docs URLs 404 — use `/latest/` or a `/v1.N/` path) (supported-paths table + component table + the k8s
version-skew note). The only supported paths are one minor at a time:

```
1.5.x → 1.6.x → 1.7.x → 1.8.x → 1.9.x
```

- No `1.5→1.7`, `1.6→1.8` or `1.7→1.9` row exists. Each Harvester minor bumps embedded RKE2 exactly one k8s minor, and
  skipping a k8s minor is unsupported upstream (version-skew policy).
- Intermediate **patches** within a jump **may** be skipped: `1.5.2 → 1.6.1` directly is supported and is the
  recommended way (land on each minor's latest patch). Any `1.5.x` goes to `1.6.x` — no need to install
  1.5.1/1.5.2 first.
- **Never hand-edit embedded RKE2** — it is locked to the Harvester version and rides with the bundle.
  Hand-editing bricks the node (`compat/harvester.md` ordering rule).

### Per-minor bundled stack (`automatic.md` component table)

| Component | 1.5.x | 1.6.x | 1.7.x | 1.8.x | 1.9.x |
|---|---|---|---|---|---|
| KubeVirt | v1.4 | v1.5 | v1.6 | v1.7 | v1.8 |
| Longhorn | v1.8 | v1.9 | v1.10 | v1.11 | v1.12 |
| **Rancher (pair)** | **v2.11** | **v2.12** | **v2.13** | **v2.14** | **v2.15** |
| RKE2 (embedded) | v1.32 | v1.33 | v1.34 | v1.35 | v1.36 |
| **SUSE Linux Micro** | 5.5 | **5.5** | **6.1** | **6.2** | 6.2 |

The OS base bump lands at **1.7 (5.5→6.1)** and again at **1.8 (6.1→6.2)** — none at 1.5→1.6 or 1.8→1.9. The Rancher pair
is what couples this to the external Rancher (`external-rancher-coupling.md`).

## Release state — verified 2026-12-09

| Line | Latest GA | Published |
|---|---|---|
| 1.9 | **v1.9.1** — the 1.9 target; v1.9.0 (2026-09-16) is superseded, never land on it (`per-hop-runbook.md` § Hop 1.8.x → 1.9.x) | 2026-11-10 |
| **1.8** | **v1.8.3** — kernel IPv4 RCE fix; HTTP/2 off by default in `rke2-ingress-nginx` | 2026-12-08 |
| 1.7 | **v1.7.3** | 2026-08-07 |
| 1.6 | **v1.6.1** | 2025-10-16 |

v1.10.0 is a release candidate: not a ladder target.

**⚠ `releases/latest` ranks by publish date, not version.** Harvester patches
several minors in parallel, so it can name a **lower minor** (v1.7.3 shipped a
day after v1.8.2 and held "latest" until v1.9.0) or a superseded
release (v1.9.0). Enumerate and reason per minor line; never take `latest`
as the target. Never plan a hop against an RC or a `prime-v…` build tag.

## Security advisories on the ladder

Re-run per campaign: `gh api repos/harvester/harvester/security-advisories`.

| Advisory | Severity | Affected → patched | Action on the ladder |
|---|---|---|---|
| **CVE-2025-62877** / GHSA-6g8q-hp2j-gvwv | **CRITICAL** | installer `1.5.0 – 1.5.2`, `1.6.0 – 1.6.1` → no patch on those lines | The interactive installer **exposes the OS default SSH login password**. A node built by an affected installer stays exposed after any upgrade — rotate the password on every such node, including nodes added mid-campaign. |
| **CVE-2025-71261** / GHSA-pgh9-mpwc-8jjf | HIGH | `< 1.8.0` → **1.8.0** (the advisory's extra `<= 1.7.1`/`<= 1.6.1`/`<= 1.5.2` entries do not make 1.7.2+ fixed — it names 1.8.0+ only) | Registration client skips TLS verification (MITM/DoS). Until on ≥ 1.8.0, let only cluster admins modify the `cluster-registration-url` setting. |
| **CVE-2026-109910** / GHSA-8p3v-4qq4-6rgf | HIGH | `1.9.0` → **1.9.1** | VM action API enforced only read-level authorization: a read-only user could stop, migrate, reconfigure or roll back VMs. Land the 1.9 rung on 1.9.1. |
| **CVE-2026-94289** / GHSA-p8xv-g9x4-cfxj | HIGH | `>= 1.9.0, < 1.9.1` → **1.9.1** | Image-clone webhook skipped the source-image read check (cross-project image copy, decrypted when encrypted). Land the 1.9 rung on 1.9.1. |

Aim each hop at the minor's latest patch for its bug fixes, but advisory exposure ends only at 1.8.0. Land 1.8 on
1.8.3, never 1.8.1 (1.8.1 was withheld from the upgrade responder for a virt-handler privilege-escalation CVE fixed
in 1.8.2).

## Editions — community vs Prime (corrected; House Rule #1)

**Patch releases are community.** SUSE's "SUSE Virtualization" / Prime is a **paid support subscription on the
same bits** — not a separate, paywalled artifact set. Evidence (verify the real artifact, never infer):

- Every patch ISO downloads publicly: `curl -I releases.rancher.com/harvester/<tag>/harvester-<tag>-amd64.iso`
  → **HTTP 200**, multi-GB, for v1.5.2 / v1.6.1 / v1.7.1 / v1.8.0. Re-verified 2026-12-09 on the
  current patches: **v1.9.1**, **v1.8.2**, **v1.7.3**, **v1.6.1 → 200**; v1.8.3 → 200 on 2026-12-11.
- All are real GA releases (`gh release ... --json isPrerelease` → `prerelease=false`).
- Zero Prime-gating language in patch release notes. The only edition-ish line is v1.5.2's advisory: *"Only
  SUSE Virtualization customers affected by issues listed in the Bug Fixes section must install this patch"* —
  i.e. patches are *optional unless a listed bug is hit*, not paywalled.
- The official lifecycle doc (`automatic.md`): *"Four-month minor cadence (Apr/Aug/Dec); two-month patch
  cadence (best effort)"*, and the upgrade-path table literally uses **"from v1.5.2 to v1.6.1"** as the
  canonical community hop.

→ A community operator **can and should run the latest patch of each minor**. The path is **not `.0`-only**:
`1.5.x → 1.6.1 → 1.7.3`, not `1.5.0 → 1.6.0 → 1.7.0`.

## Choosing the target ("latest stable")

"Latest stable" usually means the **newest minor that already has a patch released** and a settled Rancher
pair — **not** a fresh `.0`. For a controlled upgrade off EOL hardware hosting control planes:

- A first-of-minor `.0` (no patch yet, possibly experimental subsystems) is the early-adopter slot — avoid it.
- Landing one minor lower often **also** keeps the external Rancher one minor lower, dodging the newest Rancher
  minor's churn (e.g. a Rancher minor that removes embedded CAPI / flips CRDs one-way / bumps Fleet to Helm v4).
- Ground the actual latest patch of each minor via `gh` (House Rule #2, anti-confirmation), and apply
  look-ahead (House Rule #3): pick the target that also covers the next planned hop; re-evaluate a fresh `.0`
  once its `.1` ships.

State the chosen target with its grounded GA/patch evidence; do not assert a patch number from memory.

## Version detection on an air-gapped cluster (kubectl-only)

Do not assume the starting patch — read it.

```bash
# --- Harvester server version (authoritative running version) ---
kubectl get settings.harvesterhci.io server-version -o jsonpath='{.value}'; echo
kubectl get managedchart harvester -n fleet-local -o jsonpath='{.spec.version}'; echo   # deployed chart

# --- embedded RKE2 / Kubernetes (maps to the Harvester minor) ---
kubectl get nodes -o wide
kubectl get nodes -o jsonpath='{range .items[*]}{.status.nodeInfo.kubeletVersion}{"\n"}{end}'
#   v1.32.x → Harvester 1.5.x · 1.33 → 1.6.x · 1.34 → 1.7.x · 1.35 → 1.8.x · 1.36 → 1.9.x

# --- bundled stack (sanity vs the component table above) ---
kubectl get kubevirt -n harvester-system -o jsonpath='{.items[*].status.observedKubeVirtVersion}'; echo
kubectl get settings.longhorn.io current-longhorn-version -n longhorn-system -o jsonpath='{.value}'; echo
#   fallback for any of these: kubectl get <res> -A -o yaml | grep -i version

# --- on the EXTERNAL Rancher (its local cluster): Rancher + harvester UI-extension ---
helm list -n cattle-system | grep rancher
kubectl get uiplugins.catalog.cattle.io -A \
  -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.spec.plugin.version}{"\n"}{end}'
```

The exact 1.5 patch does not change the path (any 1.5.x → 1.6.x) but confirms the floor and whether a
patch-specific note applies. Map the result onto the ladder, then read `per-hop-runbook.md` for the first hop.
