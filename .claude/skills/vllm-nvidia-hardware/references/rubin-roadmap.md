# Vera Rubin roadmap — buy-or-wait inputs

**Contents:** [Shipping status](#shipping-status--checked-2026-12-08) · [Per-GPU specs](#per-gpu-specs) · [Rack products](#rack-products) · [Infrastructure delta vs GB300](#infrastructure-delta-vs-gb300--facilities-have-to-be-different) · [Pricing signals](#pricing-signals) · [Buy-or-wait](#buy-or-wait-rubin)

NVIDIA's successor to Blackwell. First HBM4 silicon; first 800 VDC HVDC racks.
Relevant to any 2026+ purchasing decision: facilities built now should be sized for
Rubin, not Blackwell, to avoid retrofit.

**Naming note (2026-04-24):** NVIDIA's own Developer Blog has settled on
"**Vera Rubin NVL72**" as the product name for the first Rubin rack, and states it
is "in full production, on track to ship in the second half of 2026". This supersedes
the earlier GTC-2025 internal codename **VR200 NVL144** used elsewhere in this
reference. When quoting NVIDIA marketing verbatim, use "Vera Rubin NVL72". When
discussing die-count (144 dies = 72 packages) in engineering context, VR200 NVL144
is still the accurate description.

## Shipping status — checked 2026-12-08

**Rubin is generally available on two hyperscalers (Oracle OCI, 2026-10-27; Amazon EC2, 2026-12-01) and in
customer production at CoreWeave (2026-09-30); no vendor has published an on-prem
delivery lead time.** Keep those apart — a cloud's allocation is not supply you can
order against, and "in production" is a fab statement, not a delivery statement.

| Evidence | Date | What it actually establishes |
|---|---|---|
| CoreWeave validated a Vera Rubin NVL72 for production use — rack supplied by **Dell**, passed NVIDIA **L11 diagnostics** and a **147-hour** test suite | arrived **2026-05-31** | Real racks exist and pass qualification. First such validation publicly claimed. |
| Jensen Huang, Tokyo developer event: *"Vera Rubin is already in production. Giant amounts of production incoming."* | **2026-07-15** | NVIDIA denying press reports of a manufacturing delay. No public transcript; no fiscal-quarter or revenue-timing statement accompanied it. |
| ~~First-cohort clouds named in coverage~~ **— does not survive a source check** | H2 2026 | The list (AWS, Azure, Google Cloud, Oracle, CoreWeave, Lambda, Nebius, Nscale; OEMs Dell, HPE, Lenovo, Supermicro) came from search-result summaries. The one article cited for it was fetched in full on 2026-09-15 and **contains none of those vendor names** — see `sources.md`. **Establishes nothing**; do not cite it as evidence of a customer roster. Broad availability reported as 2027 is likewise uncorroborated here. |
| NVIDIA Q2 FY27 results: Rubin "ramping into full production with racks running at partners including CoreWeave, Google Cloud, Microsoft Azure, Oracle Cloud Infrastructure and Nebius" | **2026-08-26** | Vendor statement of racks at partners. No delivery date, GA date or volume. |
| Supermicro IR release: "now shipping NVIDIA Vera Rubin NVL72 racks" | **2026-09-23** | First OEM shipping statement. No customers or volumes named. |
| CoreWeave: Vera Rubin NVL72 "available", Cognition "the first customer anywhere running production workloads"; cluster stood up "in early September" | **2026-09-30** | **First customer delivery in production use.** Does not establish broad supply or hyperscaler GA. |
| NVIDIA + Oracle: "general availability of NVIDIA Vera Rubin NVL72 and NVIDIA Vera CPUs on OCI" | **2026-10-27** | **Hyperscaler GA** (earliest found). Rentable capacity on one cloud; no rack volumes, no on-prem lead time. |
| NVIDIA blog: "Amazon EC2 P7 UltraServers and instances powered by the NVIDIA Vera Rubin platform, including Vera Rubin NVL72 systems, are now generally available" (P7-VeraRubin UltraServers, P7-Rubin instances) | **2026-12-01** | **Second hyperscaler GA.** Rentable capacity; no rack volumes, no on-prem lead time. |
| NVIDIA Vera Rubin NVL72 product page status: "Available Now" ("Notify Me" on 2026-08-12) | read **2026-12-08** | Orderable through NVIDIA sales. No delivery date or lead time published. |
| Reported risk | 2026-07 | A KeyBanc analyst flagged a possible **heat-lid qualification issue with SK hynix memory**. Unconfirmed; treat as rumour, not schedule. |

**Reading it for a buy-or-wait call:** "in production" does not mean partners
have finished rack assembly, cooling, and deployment validation. The signal
worth waiting for is an OEM listing NVL72 systems with **firm order dates** —
that is the first evidence that maps to a delivery you could plan around.

**The engine started catching up in v0.27.0 — but it is not there yet.** At
v0.25.1 (2026-07-14) vLLM had no Rubin code path at all. **v0.27.0** (2026-08-10)
added `sm_107` as a native build target (#49387) and wired SM107 into the custom,
symmetric-memory and FlashInfer NVLink all-reduce paths (#49647). What that does
*not* yet buy you: `sm_107` compiles only under **CUDA ≥ 13.4**, the shipped
`vllm/vllm-openai` image is built at **CUDA 13.0.3** through v0.34.0 and 13.2.1 at v0.35.0 (so a Rubin would run on
SM100-family `10.0f` code, not native SM107 cubins), and tracking issue **#49735
is still open** with the CUDA 13.4 dev-preview build and the FlashInfer sm_107
bump unchecked. Still treat day-one serving as unevidenced — but the correct
statement is now "in progress", not "absent". Re-probe #49735 before any Rubin
purchase decision; this moved within three weeks last time.

**v0.30.0 (2026-09-22) turned that gap into a documented recipe, not a
shipped default.** `INSTALL_RUBIN_PRERELEASE=true` plus `CUDA_VERSION=13.4`
build args against `docker/Dockerfile` now produce a working SM107 image —
`docs/getting_started/installation/gpu.cuda.inc.md` has the exact build-arg
set (#54640, #56545). It still depends on **PyTorch nightlies** pinned in
`requirements/rubin-prerelease.txt`, not a stable release, and the public
`vllm/vllm-openai:v0.30.0` image is unchanged at CUDA 13.0.3 with no SM107
cubins. Read this as: a team with Rubin silicon in hand can now build a
working image themselves; a team waiting on the default wheel/image still
waits.

**v0.31.0–v0.35.0: prebuilt nightlies, release images carry no SM107.** Rubin images
are published as `vllm/vllm-openai:cu135-nightly` (plus `-x86_64`/`-aarch64` and
per-commit tags; #65765; the earlier `cu134-nightly` was last pushed 2026-11-11) —
nightly only, no release-tagged Rubin image. The v0.35.0 self-build recipe is CUDA 13.5:
`CUDA_VERSION=13.5`, `FINAL_BASE_IMAGE=nvidia/cuda:13.5.0-base-ubuntu24.04`,
`NCCL_VERSION` ≥ **2.32.3** (first NCCL with SM107), torch nightlies from
`requirements/rubin-prerelease.txt` (`2.16.0.dev20261116+cu135`, which also pins
`nixl==1.5.2`), Triton 3.9.0 from PyTorch's index; `TRITON_INSTALL_FROM_SOURCE_*` and
`BUILD_NIXL` are gone. Two run-time rules: set
`TRITON_PTXAS_BLACKWELL_PATH` to Triton's bundled 13.4 `ptxas-blackwell` (CUDA 13.5.0's
ptxas 13.5.37 silently miscompiles some `sm_107a` code), and use an **R620 or newer
driver**. Full recipe: `references/vllm-platform-matrix.md` §6. The release image is
CUDA 13.2.1 at v0.35.0.
Keep the default `torch_cuda_arch_list` — R100/VR200 report CC 10.7 and use the
`10.0` family kernels. #49735 is still open.

**`sm_110` is Thor, not Rubin** — vLLM's own build comments group it with
Blackwell. See `references/vllm-platform-matrix.md`.

## Per-GPU specs

| Product | HBM | BW | FP4 | FP8 | Rack product | Rack power | Status |
|---|---:|---:|---:|---:|---|---:|---|
| **R100 (Rubin)** | 288 GB HBM4 (8 stacks) | **19.2 TB/s** | 50 PFLOPS sparse / 35 dense (NVFP4) | 17.5 PFLOPS dense | **Vera Rubin NVL72** (aka VR200 NVL144, 144 dies / 72 packages) | **180–220 kW** | Shipping; cloud GA on OCI 2026-10-27 |
| **R300 (Rubin Ultra)** | **1 TB HBM4E** (16 stacks) | TBD | 100 PFLOPS | TBD | **NVL576 Kyber** | **~600 kW** | H2 2027 |

R100 values are NVIDIA's published per-GPU spec table (FP16/BF16 dense: 4 PFLOPS;
NVLink 6: 3 TB/s per GPU). Plan against 19.2 TB/s — the 13 TB/s from GTC 2025 is
superseded. R300 values are still roadmap figures.

## Rack products

- **Vera Rubin NVL72 (VR200 NVL144, MGX rack):** 72 Rubin GPUs (144 dies) + 36 Vera
  CPUs. NVIDIA's spec table: 3.6 EFLOPS NVFP4 inference (sparse) / 2.52 EFLOPS NVFP4
  dense / 1.26 EFLOPS FP8 dense — **3.3× GB300** on the inference figure.
  **20.7 TB HBM4 at 1,400 TB/s**, up to 54 TB LPDDR5X, NVLink 6 at 216 TB/s,
  32.4 TB/s networking, 45 °C inlet.
- **Kyber NVL576:** 576 dies (144 quad-die Rubin Ultra packages). 15 EFLOPS FP4 /
  5 EFLOPS FP8 — **14× GB300**. New form factor: cable-free midplane, vertically
  rotated blades (18/chassis), NVL7 switches.

## Infrastructure delta vs GB300 — facilities have to be different

- **+60% rack power** (NVL144 at 180–220 kW vs GB300 at 135 kW).
- **Transition to 800 VDC (±400 V) HVDC** busbars; 33 kW ORv3 shelves (48/54 VDC)
  won't carry over.
- **Warmer water:** 45 °C W45 design vs 20–25 °C typical GB300 operation.
- **New MGX NVL144 mechanicals** — physically different rack spec from GB300's
  NVL72 frame.
- **Kyber is another step change** — 600 kW/rack, liquid-cooled busbar, new blade form.

A facility sized for 135 kW GB300 **will not** host NVL144 without power/cooling upgrades.

## Pricing signals

- Rubin NVL72 racks reportedly up to **$8.8M** (Tom's Hardware, citing analysts) —
  ~2–3× GB300 (~$3.7M–$6.5M).

## Buy-or-wait (Rubin)

- **Buy GB300 NVL72 if:** you need on-prem capacity before an OEM will commit a Rubin
  delivery date; your site can already
  deliver 135–155 kW + 25 °C DLC; you accept a ~24-month useful life before Rubin-era
  $/token catches up (analysts cite ~10× lower for Rubin).
- **Wait for Rubin if:** DC is greenfield anyway — spec for **800 VDC, 220 kW racks,
  45 °C water, HVDC busbars** now. Retrofitting later is expensive.
- **Hybrid play (common SemiAnalysis view):** commit to a GB300 pod now for
  revenue; concurrently spec greenfield rows for Rubin NVL144.

Sources:
[NVIDIA Vera Rubin Pod](https://developer.nvidia.com/blog/nvidia-vera-rubin-pod-seven-chips-five-rack-scale-systems-one-ai-supercomputer/),
[SemiAnalysis — Rubin Extreme Co-Design](https://newsletter.semianalysis.com/p/vera-rubin-extreme-co-design-an-evolution),
[SemiAnalysis — GTC 2025 Rubin/Kyber](https://newsletter.semianalysis.com/p/nvidia-gtc-2025-built-for-reasoning-vera-rubin-kyber-cpo-dynamo-inference-jensen-math-feynman),
[The Register — 600 kW racks, 800 VDC](https://www.theregister.com/special-features/2025/03/19/nvidias-vera-rubin-cpu-gpus-chart-course-for-600kw-racks/1125168),
[Tom's — Rubin $8.8M](https://www.tomshardware.com/tech-industry/artificial-intelligence/price-of-nvidias-vera-rubin-nvl72-racks-skyrockets-to-as-much-as-usd8-8-million-apiece-but-server-makers-margins-will-be-tight-nvidia-is-moving-closer-to-shipping-entire-full-scale-systems),
[Glenn Lockwood — Kyber architecture](https://www.glennklockwood.com/garden/kyber),
[DCD — 1 MW racks / 800 VDC](https://www.datacenterdynamics.com/en/news/nvidia-prepares-data-center-industry-for-1mw-racks-and-800-volt-dc-power-architectures/).
