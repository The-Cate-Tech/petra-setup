# Roadmap

Petra Setup grows by adding steps to its catalog, not by rewriting the
program (D-78). This page gathers what's next; the details live in the pages linked.

## Waiting on real hardware

These are built and tested in containers or CI. Each moves to "tested" in
[TESTING.md](TESTING.md) only after a run on a real machine or VM:

1. **Taking room from `/home`** from a real live USB on a real system drive
   (D-82). Dennis is trying it in a VM.
2. **Whole-system restores** from a real live USB onto a real drive, with LVM
   and LUKS (D-46, D-81).
3. **Wired Xbox pads** loaded with a pad plugged in (D-79).
4. **ROCm** with a real AMD card, beside an NVIDIA one (D-97).
5. **NVIDIA's driver** on both routes, on a computer with the card.

## Next systems

- **Version 11 of Rocky and RHEL.** A catalog change: version-specific sources (`rhel10`
  repositories, RPM Fusion `el-10`, EPEL 10) moved and re-checked.

## Suite apps

An app joins the list when it is in the Phosphor repository (D-90, D-101). Written and waiting
for that: Drivers, Share and Burn, which the program already knows and shows as not released.
Planned and not written: Shield, Migrate, Vault, Help, Shot and Show. Each gets a line in
`petra_setup/steps/phosphor.py` when it is written.

When Phosphor Drivers is released and proven on real cards, the NVIDIA steps here make way for
it (D-103).

Phosphor Read becomes the default PDF viewer here only after it has been
tested, proven and published (Read's D-18, Dennis, 2026-12-19).

The full list of open questions, with reasons, is the "Open questions"
section of [DECISIONS.md](DECISIONS.md).
