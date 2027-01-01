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

## Next update: 0.6.0

Asked for by Dennis on 2027-01-01. The mission: one program that takes a fresh Rocky or RHEL 10
desktop to a computer that's ready for everything, with the Phosphor suite first wherever it has an
app for the job.

**Every Phosphor app**

- [ ] Phosphor Doc-Docs is now **Phosphor Docs** (package `phosphor-docs`). Use the new name,
      accept the old package as installed, and keep old saved profiles working (`RETIRED`).
- [ ] Add the released apps that are missing: Sheets, Show, Text, Image, Shot, Search, Shield,
      Monitor, Traffic, Help, Vault, Climb and U Desktop (package `phosphor-u`).
- [ ] Drivers, Share and Burn are released: drop "not released yet".
- [ ] Migrate and Remote are listed as not released until they are in the repository.
- [ ] Each app stays on the Phosphor suite page and also shows on every page it belongs with
      (D-102). Docs, Sheets and Show get an **Office and productivity** page.

**No second program for the same job (D-100)**

- [ ] Drop the LibreOffice advice in the word processor's notes: Sheets and Show exist now.
- [ ] Go through every other step against the full suite, and write down why each one stays.
- [ ] The NVIDIA steps stay until Phosphor Drivers is proven on real cards (D-103).

**GNOME and KDE alike**

- [ ] KDE Plasma becomes a target next to GNOME (replaces D-92). Steps that only change GNOME
      get a KDE counterpart, or aren't offered on KDE.

**Software sources, explained**

- [ ] EPEL, RPM Fusion and Flathub are steps here already. Give each a plain notice before it is
      switched on: who runs it, what it may contain (patents, non-free software), that it isn't
      supported by Rocky, Red Hat or Phosphor, and how to undo it. Nothing is added without a tick.

**The Phosphor repository, always**

- [ ] The first Phosphor app somebody ticks brings the repository with it (it does today). An older
      `phosphor-repo` is updated to the newest; one that is current is left alone.

**An offline edition with the apps inside**

- [ ] A second download that carries the signed RPMs of the whole suite, installs the ones you
      pick, and sets up the Phosphor repository so they get updates afterwards. The normal
      installer stays small. On 2027-01-01 the suite was about 1.4 GB to download and 5.3 GB
      installed, so it can't be the same package.

When Phosphor Drivers is proven on real cards, the NVIDIA steps here make way for it (D-103).

Phosphor Read becomes the default PDF viewer here only after it has been
tested, proven and published (Read's D-18, Dennis, 2026-12-19).

The full list of open questions, with reasons, is the "Open questions"
section of [DECISIONS.md](DECISIONS.md).
