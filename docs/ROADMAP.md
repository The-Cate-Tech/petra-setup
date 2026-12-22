# Roadmap

Petra Setup grows by adding steps to its catalog, not by rewriting the
program (D-78). This page gathers what's next; the details live in the pages linked.

## Waiting on real hardware

These are built and tested in containers or CI. Each moves to "tested" in
[TESTING.md](TESTING.md) only after a run on a real machine or VM:

1. **Taking room from `/home`** from a real live USB on a real system drive
   (D-82). Dennis is trying it in a VM.
2. **Pools, removing pools and growing `/`** on real LVM: `lvcreate`,
   `lvextend` and `raid1` need device-mapper (CI runners have it, so these can
   move there next).
3. **Whole-system restores** from a real live USB onto a real drive, with LVM
   and LUKS (D-46, D-81).
4. **Wired Xbox pads** loaded with a pad plugged in (D-79).

## Next systems

- **Fedora (D-78, D-83).** 45 steps run on Fedora 45 in a container. RPM
  Fusion, codecs, NVIDIA, restore points and the Btrfs layout are next, then a
  Fedora VM run of the window. Progress: [FEDORA.md](FEDORA.md).
- **Rocky 11.** A catalog change: version-specific sources (`rhel10`
  repositories, RPM Fusion `el-10`, EPEL 10) moved and re-checked.

## Suite apps

Phosphor Read becomes the default PDF viewer here only after it has been
tested, proven and published (Read's D-18, Dennis, 2026-12-19).

The full list of open questions, with reasons, is the "Open questions"
section of [DECISIONS.md](DECISIONS.md).
