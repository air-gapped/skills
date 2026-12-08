---
name: gpu-host-tuning
description: Audit AND tune Linux/GPU inference hosts — read-only host snapshot
  (CPU power state, C-states, NUMA topology, PCIe link state, GPU settings,
  kernel boot params, sysctl, ulimits, IRQ affinity, container runtime),
  optional pinned-host↔GPU memcpy bench (torch + numactl), and per-lever
  cheat-sheets to flip settings (governor, EPP, cpuidle, persistence, ECC,
  hugepages, intel_iommu, NCCL env, tuned-adm profiles, per-chassis Dell BIOS
  references plus Supermicro/HPE BIOS-preset and iLO power-mode pointers). Sits beneath any inference framework (vLLM, sglang,
  TensorRT-LLM) — about the host, not the framework.
when_to_use: Triggers on "tune the host", "audit this box", "snapshot
  inference host", "characterize this server", "what's missing on bare-metal",
  "host comparison", "PCIe ground truth", "pinned memcpy ceiling", "H2D
  bandwidth bench", "tuned-adm profile", "C-state mask", "governor
  performance", "BIOS tuning", "is the box tuned", "before/after retuning",
  "GPU host bring-up", "cluster bring-up", "find missing config". Use to
  surface configuration gaps that bottleneck LMCache CPU-tier throughput, KV
  offload, NCCL bandwidth, prefix-cache rebuild.
---

# gpu-host-tuning

Host-side tuning + audit for Linux GPU inference servers. Sits *beneath* any
inference framework (vLLM, sglang, TensorRT-LLM, llama.cpp).

**Assumes a working host.** Driver, `nvidia-fabricmanager`, and NVLink/NVSwitch
must already be healthy — if `nvidia-smi` doesn't list every GPU, or
fabricmanager isn't `active (running)`, that is a bring-up problem, not a
tuning one: use `nvidia-datacenter-bringup` (same `inference-host` plugin)
first. Tuning a half-initialised host produces numbers that describe the fault,
not the hardware.

Three modes:

1. **Audit** — read-only snapshot
2. **Bench** — ground-truth pinned-host↔GPU memcpy ceiling
3. **Tune** — apply individual levers from the cheat-sheet

This file is a pointer map. The actual logic lives in `scripts/` and the
authoritative references in `references/`.

## Quick start

```bash
# From the skill directory — typically ~/.claude/skills/gpu-host-tuning
# (personal) or .claude/skills/gpu-host-tuning (project install).

# Audit (read-only, ~60s)
./scripts/collect.sh

# Audit + pinned-memcpy bench (needs torch + CUDA, ~5 min)
# torch is usually in the vLLM/sglang container, not on the host — run this
# inside it if the host has no torch. collect.sh skips the bench if absent.
./scripts/collect.sh --bench
```

The script prompts for the output parent dir on first interactive run and
remembers the choice. Override via `--out <dir>` or `HOST_AUDIT_DIR=<dir>`.
Default snapshot dirname is `gpu-host-tuning-<host>-<UTC>`.

## What the snapshot captures

One file per probe, numbered by section: `00` meta, `10` system and
firmware, `20` CPU power and C-states, `30` memory and NUMA, `40` kernel and
limits, `50` PCIe, `60` GPU, `70` network, `80` storage, `90` container
runtime. [`references/probe-interpretation.md`](references/probe-interpretation.md)
decodes each file and says what value is wrong.

## Three modes — what each maps to

| Mode | What | Reference |
|---|---|---|
| **Audit** | `./scripts/collect.sh` writes the snapshot directory | `references/probe-interpretation.md` decodes each numbered file |
| **Bench** | `./scripts/collect.sh --bench` adds the pinned-memcpy CSV | `references/session-findings.md` lists baselines per chassis |
| **Tune** | No script — §Tune procedure below | `references/recommended-tunings.md` (lever-by-lever) and `references/tuned-profiles.md` (apply via `tuned-adm`) |

## Never

- Never apply the `recommended-tunings.md` §B.1 cmdline set as one block:
  `pci=realloc=off`, `iommu=pt` and GPU Relaxed Ordering differ per platform
  (§B.1.1; Grace-Blackwell needs `pci=realloc` on and no `iommu=pt`).
- Never set `mitigations=off`, `selinux=0` or `apparmor=0` without the
  host owner's security sign-off; the last two buy no inference speed.
- Never disable ECC (`nvidia-smi -e 0`) on a production host. A cloud GPU
  shipped with ECC off reads 6-12% higher HBM bandwidth: note it, do not copy it.
- Never lock GPU clocks (`nvidia-smi -lgc`) on thermally marginal cooling.
- Never toggle ECC, MIG or kernel cmdline on a host serving traffic: drain it
  first (they need a reboot or no active CUDA contexts).
- Never run `dcgmi diag --run 4` at boot; maintenance windows only.
- Never act on an empty cpufreq/cpuidle surface inside a VM: it is a
  hypervisor artifact (`references/virt-and-cloud-quirks.md`).

## When to use which reference

| Goal | Read |
|---|---|
| Apply NVIDIA's stock DGX tunings | [`references/tuned-profiles.md`](references/tuned-profiles.md) |
| See exactly what NVIDIA's settings packages flip (per-platform JSON, GRUB drop-ins, sysctl, units) | [`references/nvidia-dgx-config-decoder.md`](references/nvidia-dgx-config-decoder.md) |
| Run a proper bring-up flow | [`references/bringup-recipe.md`](references/bringup-recipe.md) |
| Find the lever the audit flagged | [`references/recommended-tunings.md`](references/recommended-tunings.md) |
| Decode an audit output file | [`references/probe-interpretation.md`](references/probe-interpretation.md) |
| Tune a Dell XE9680 (H100/H200, SPR/EMR) | [`references/dell-xe9680.md`](references/dell-xe9680.md) |
| Tune a Dell XE9780 / XE9780L (B200/B300, Granite Rapids) | [`references/dell-xe9780.md`](references/dell-xe9780.md) |
| Understand why cpufreq/cpuidle is empty inside a cloud VM | [`references/virt-and-cloud-quirks.md`](references/virt-and-cloud-quirks.md) |
| See measured baselines from real boxes | [`references/session-findings.md`](references/session-findings.md) |

## Tune procedure

1. Take a pre-tune snapshot (`./scripts/collect.sh`, add `--bench` when
   the change targets host↔GPU bandwidth). List every lever it flags, using
   `references/probe-interpretation.md`.
2. Apply levers in the order of `references/recommended-tunings.md`
   §Order of operations: kernel cmdline and BIOS first (one planned reboot),
   then `tuned-adm`, then per-lever runtime fixes, then driver state, then
   container runtime.
3. Persist every runtime lever (tuned profile, systemd unit, sysctl.d,
   modprobe.d); a sysfs `echo` alone is lost at reboot.
4. Reboot, take a post-tune snapshot, compare: `diff -ruN snap_pre/ snap_post/`.

Done when every flagged lever is either visible in the post-reboot snapshot
or recorded as declined with its reason (security posture, platform
divergence, power budget), and a `--bench` run's 1024 MB H2D mean is 80% or
more of the expected effective ceiling for the link's PCIe gen and width
(`references/session-findings.md` §Per-chassis expected H2D ceilings; Gen5
x16: 50-57 GB/s). Under 70%: a host bottleneck remains; re-check
`recommended-tunings.md` §A CPU power, §B boot args, §F NVIDIA state, §K BIOS.

## Companion skills

- [`vllm-nvidia-hardware`](../vllm-nvidia-hardware/) — per-SKU specs (HBM, TDP, NVLink, PCIe gen)
- [`vllm-deployment`](../vllm-deployment/) — K8s manifest authoring, cache mounts, probes
- [`vllm-performance-tuning`](../vllm-performance-tuning/) — vLLM-side knobs (above this skill's layer)
