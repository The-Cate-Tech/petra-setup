# What was tested, and what was not

Phosphor Petra Installer runs commands as root, and some of its steps erase drives. You should know
exactly how much of it has been proven, so here it is without rounding up. Status as of
0.5.0, 2026-12-30.

## 1. Automated, on every change

`python3 -m pytest`: **244 tests**, all passing (3 more are skipped when run as root).

- **The catalog's rules**: unique ids; groups in order; prerequisites before the steps
  that need them; an explanation, licence and a note on every command; terms exactly on
  the non-free and patent-encumbered steps (both lists pinned); the Add-ons edition's
  exact contents; no check uses sudo; every key in `KEYS` is used and every repository
  file's key was checked first; no step turns signature checking off; every Flatpak is
  installed `--user`.
- **Erasing is fenced**: exactly four steps carry `danger`, each with a typed
  confirmation word; none is recommended, repeatable or in a preset; no step command
  anywhere contains `mkfs`, `wipefs`, `parted`, `lvremove` or the like, and every erasing
  step starts with `petra-disk check`.
- **Shell**: every command and check of every step parses (`bash -n`); every helper
  parses and passes `shellcheck -S warning`; the exported script for both editions,
  with the helpers embedded, passes `shellcheck`.
- **Values**: hostile input (`; rm -rf /`, `$(reboot)`, backticks, quotes, newlines)
  is rejected or reaches the shell as one literal word. Multi-drive picks render one
  quoted word per drive and refuse duplicates, the system drive, and anything not offered.
  Sizes, typed confirmations (exact, capitals), mirror = two drives, pool names in use.
- **Drive detection**: from real `lsblk -J -b` output, the system drive is found
  through LVM and through swap; device-mapper names with doubled dashes are split right;
  optical drives and loop devices are ignored; in a container no drive is offered.
- **Keys**: a made-up key, and a missing key file, are refused with "Stopping" and never
  imported.
- **Profiles** drop dangerous steps and their values on save and refuse them on load.
- **Presets** tick only what applies (no NVIDIA steps without an NVIDIA card).
- **Restore point first**: added before a plan that uses sudo, only when set up, never in
  demo mode.
- **The window**, off-screen: opens with the recommended steps; a step that erases opens
  its warning when ticked, never lists the system drive, and becomes ready only with the
  exact word; one checkbox per drive for a pool; presets never tick a dangerous step; the
  Add-ons edition shows exactly its steps; a real run of stand-in steps asks before each
  command, redraws progress lines, stops at a failure and logs it.
- **The shell session**: output, exit codes, strict mode, Stop, helper staging, and that
  its private folder is removed.

## What 0.5.0 was tested on (2026-12-30)

0.5.0 changes which steps are offered and how the window shows them. The steps it did not touch
were not run again; their record is in the sections below.

**A Rocky Linux 10.3 container with systemd, as an ordinary account, against the real Phosphor
repository:**

| What | Result |
|---|---|
| The Phosphor repository step | passed; key checked, list fetched |
| Reading the repository's list | The first version asked dnf, which wanted the key accepted again for the account and gave no list. Rewritten to read dnf's own copy; correct after that |
| Every app the repository listed that day (20: Doctor, Rewind, Doc-Docs, Read, Scan, Notes, Date, Calculator, Files, Terminal, Local AI, Watch, Convert, Film, Photo, Mic, React, Network, Host, Lin2Win), in one run | all installed; each step's own check passes; `petra-setup verify` finds all of them in place |
| Phosphor Disk | signed that day but not yet on the repository's public site: shown as not available yet and skipped with the reason, as it should be. **Its install was not tested** |
| Drivers, Share, Burn | shown as not available yet; cannot be ticked or run |
| An old step name on the command line (`vlc`, `drive-tools`) | replaced by the Phosphor app, with a line saying so |
| The exported script of every starting point | parses (`bash -n`), and shellcheck finds nothing |

**The RPM**: built on a clean Rocky Linux 10, held to the Phosphor store's standards with
nothing to fix, and installed as an upgrade over the published 0.4.1 (`rpm -V` clean, the
window's code loads).

**The window**, on Ubuntu without a desktop (Qt's offscreen mode), in demo mode: every page
looked at as a picture; ticks shared between an app's card and its lines on other pages;
search; no page wider than the window. These are also automated tests.

**Not tested for 0.5.0:**
- Whether the installed apps start. Only that they install was checked; each app has its own
  testing record.
- The window in a real GNOME session, with a mouse.
- Phosphor Disk's install, and anything about Drivers, Share and Burn, which are not released.
- The NVIDIA ELRepo step with EPEL added: the requirement is in place and tested as a rule,
  the install was not run on a card.
- An upgrade from 0.4.1 on a computer that used VLC or GNOME Disks steps: by design nothing is
  removed, and the old entries in the finished-steps record are ignored.

## 2. What 0.4.0 was tested on (2026-12-22 and 23)

**A Rocky Linux 10.3 virtual machine**: a real kernel, SELinux enforcing, real LVM, four
virtual drives, and restarts. It had no desktop.

| Step | Result |
|---|---|
| hostname, kernel-cap, epel, rpmfusion-free, phosphor-repo, drive-tools, android-tools | passed |
| format-drive | passed. After a restart the drive did **not** mount: it was given 10 seconds to answer. Now 90; mounted at the next restart |
| grow-root | passed, on the running `/` |
| create-pool, as a mirror | passed; both copies complete, healthy after restarts |
| restore-points | first copy made in five minutes, daily timer on; one file brought back intact |
| restore point with a nearly full drive | refuses and changes nothing, as it should |
| jellyfin, jellyfin-access | passed: the server is healthy, reads the folder and cannot write to it |
| jellyfin-firewall | stopped with a clear message: this small Rocky image has no firewalld |
| `petra-setup verify`, before and after restarts | correct each time; it is what found the drive |
| SELinux | nothing denied during any of it |

**A Rocky Linux 10.3 container with systemd**: archives, unrar, codecs, dvd, vlc, jellyfin and its
folder and firewall rule, the Claude app's RPM, git-identity, Proton Pass, Mail and Bridge,
distrobox, flathub, every Phosphor app from the repository, the update step, drive-tools,
tray-icons, gnome-tweaks and no-suspend passed. Docker stopped on what a container cannot do.
Tailscale stops at its sign-in, as it must.

**RHEL 10.3**, Red Hat's free base image (UBI): EPEL, RPM Fusion, ELRepo and the Phosphor
repository are added correctly. Apps with a window could not be installed there, because that
image leaves out the desktop libraries.

**The RPM**: built on a clean Rocky 10, installed with only BaseOS and AppStream switched on, and
held to the Phosphor store's standards with nothing to fix. In a rehearsal with a throwaway
signing key, GNOME Software 47.5 on Rocky found it by searching "phosphor", and its window opened.

**Debian 13 and Arch Linux**: the program starts, says it is made for Rocky and RHEL, and runs
nothing (tried with a test AppImage, which is not released).

## 3. On Rocky Linux 10.3, in a container (0.3 and older)

A privileged `rockylinux/rockylinux:10` container (Rocky 10.3, dnf 4.20), as an ordinary
user with sudo. What a container cannot have: systemd as PID 1, udev, device-mapper (so
no LVM volumes), a GPU, a GNOME session, Secure Boot. Everything below ran for real.

**Repositories and installs, through `petra-setup run --yes --accept-terms`:**

| Steps | Result |
|---|---|
| kernel-cap, epel, rpmfusion-free, rpmfusion-nonfree (fetched, key checked, `rpm -K`, installed), rpmfusion-tainted, elrepo | all ran; repositories enabled |
| codecs, dvd, vlc, archives, unrar, appimage-support, flatseal | all packages installed (FFmpeg 7.1 and GStreamer plugins from RPM Fusion; libdvdcss 1.5.0 from tainted) |
| librewolf, brave, chrome, vscode, claude-code, distrobox, steam-devices | key checked, repository written, package installed; `claude --version` runs |
| docker, tailscale | key, repository and packages installed (Docker beside Podman, which stayed); stopped at `systemctl enable`, as expected without systemd |
| flathub, git-identity, phosphor | ran as the user; Phosphor's AppImage downloaded and matched its checksums |
| claude-desktop (0.3) | the helper verified Anthropic's key, the `Release` signature and date, the package list and the package; installed 18.35363.2 under /opt; every library it links resolved after the step's package list; `--version` runs; a second run leaves the same version alone |

**All twelve recorded key fingerprints** were checked against the live keys, and a
made-up key, alone and hidden beside EPEL's, was refused.

**`tests/rocky/test-petra-disk.sh`: 46 checks, all passing**, on loop devices: a
computer whose swap is a file rather than a partition; format
XFS, ext4 and exFAT (exFAT's partition typed for Windows); mount at boot by UUID with
`nofail`, ownership for the person on a new filesystem and not on one with files; refuse
a mounted drive, a partition, a made-up path, a bad label or filesystem, a mount point
outside `/mnt` or with `..`, the same filesystem twice, a system mount, a drive in use
(naming what holds it); stop mounting removes the line and the empty folder and leaves
the files; a drive mounted at `/boot` is refused as the system drive; an LVM member is
refused; pool arguments are checked (two drives, mirror of exactly two, no duplicates,
valid name); `/etc/fstab` ends up exactly as it started.

The swap-file check exists because GitHub's first CI run caught a real bug: on a
computer with a swap *file*, the system-disk lookup failed under `pipefail` and
`petra-disk` stopped before every check without a word. It failed safe (nothing was
erased), but it would have blocked every storage step there. The helpers now stop with
exit code 3 and one sentence when they refuse something on purpose, and print the line
number for anything unexpected.

**`tests/rocky/test-restore-point.sh`: 36 checks, all passing**, against a 7.4 GB system:
configure refuses an unmounted folder and bad numbers; root-only folder and a copy of the
tool for the live USB; unchanged files shared by hard link between restore points;
owners kept; `/home`, `/proc` and the restore drive itself left out; `list --json`;
pruning to the number kept while keeping hand-made ones; a file back into `~/Restored`
owned by its person, the live file untouched; `..` and bad names refused; a whole-system
restore into a scratch system (later files removed, `.autorelabel` set); delete;
nothing written to the empty folder of an unplugged drive; each restore point records
the architecture and the system filesystem's UUID; a new restore point refreshes a stale
live-USB copy of the tool.

**`tests/rocky/test-home-move.sh`: 19 checks, all passing** (added after 0.2.0): every
refusal `petra-home-move` makes before touching a volume: sizes that are not whole GiB
or are a command, a copy drive that is not mounted, a `/home` that is not its own
volume, no plan, a plan with shell or spaces in a value, an unknown line, a missing
value, an unhandled filesystem, the installed system for `finish` and the live USB for
`prepare`, no copy, and a volume group that is not there (naming encryption).

**`tests/rocky/test-home-move-lvm.sh`: 31 checks, all passing in CI** on 2026-12-06. It
runs the whole move on real LVM volumes, so it needs device-mapper: it runs in CI
(GitHub's runners have it) and says SKIP in the container the project is built in. A volume group on a loop disk plays the system
drive, with awkward files in `/home`. It checks: a mounted volume, another machine id
and a copy inside the group are refused; the dry run and a wrong word change nothing;
after MOVE, `/` and its filesystem grew, `/home` is new, tagged and has the rest of the
space, fstab's `/home` line (only) points at it, and every file came back byte for byte
with hard links, symbolic links, ACLs, extended attributes, owners and modes; running
again only re-checks; a run cut off after removing `/home` carries on and gets every
file back; a `/home` it neither planned nor made is refused.

**`tests/rocky/test-restore-new-install.sh`: 42 checks, all passing** (added after
0.2.0): a minimal Rocky 10.3 with two real kernels is restored with `--new-install` onto
a "fresh install" on three loop images with a newer kernel of its own. The checks are
listed in [RESTORE-POINTS.md](RESTORE-POINTS.md#how-it-was-tested). Run it with
`PETRA_TEST_BASE=<folder>` to reuse a minimal Rocky made earlier, and `PETRA_TEST_KEEP=1`
to leave everything in place to look at.

**End to end through the program**: format and mount a loop drive with
`petra-setup run format-drive` (and refused without the typed word), set up restore
points with `petra-setup run restore-points` (stopped at `systemctl`, as expected), and
the same format-and-unmount through the **built AppImage**. `systemd-analyze verify`
passes the restore-point service and timer.

**The built releases** (0.3.0): checksums verify; both AppImages start on Rocky 10.3 and
report the right edition and step count (66 and 22); the window opens inside the
AppImage off-screen with its bundled Qt and stays open.

## 4. Not tested

- **A real Rocky desktop, end to end.** The window opened on Rocky with GNOME's window manager
  in a container, and the steps ran in a VM without a desktop; nobody has yet clicked through it
  on a real GNOME session with the password box. First run on a real machine: Preview first,
  keep "Ask before each command" on, one group at a time.
- **RHEL 10 as an installed desktop.** Red Hat's free base image was used (section 2). It has none of
  the desktop libraries, and no subscription was available.
- **Taking room from /home** on a real computer from a real live USB (it passes on real
  LVM in CI). It is marked in the window as not yet tested on a real computer.
- **A striped pool, and taking one apart**, on real LVM. A mirror was made for real.
- **GNOME-only steps** changed the right settings (tray icons, Tweaks' buttons, never suspend)
  but were not seen in a session. Snap was not run.
- **ROCm** with an AMD card, **adb** with a phone, **Tailscale's** sign-in.
- **The ELRepo NVIDIA route**: its packages resolve on Rocky 10.3 (`kmod-nvidia-open`
  and `nvidia-x11-drv` 595.112.07, 53 packages in all), its certificate's SHA-256 was
  recorded, and the enrolment command is shell-checked. Installing it, enrolling the key
  at the blue MOK screen and booting with Secure Boot on need a real NVIDIA machine.
- **Wired Xbox pads**: the step's own commands fetched the pinned source, applied the
  fix, and DKMS built and signed `xpad.ko` for 6.12.0-264.22.1.el10_3 (128 device IDs,
  depends on ff-memless); its done-check said "not done" while only registered and
  "done" once installed; undo removed it. Loading it with a pad plugged in, rumble, and
  the enrolment screen need real hardware.
- **Key enrolment** (D-80): run against a stand-in mokutil with mokutil's own messages
  and rules (tests/test_enrol_key.py); not yet at a real blue MOK screen.
- **Graphics**: the NVIDIA driver, its Flatpak runtime, hardware video decoding, and
  xpadneo need real hardware. They are unchanged from 0.1, where they were typed by hand
  on a real RTX 4070 Ti Super machine, except that the NVIDIA repository file is now
  written by the step rather than added with `config-manager`.
- **A whole-system restore onto a real installed system from the live USB**, either onto
  the same disks or with `--new-install` onto a replacement drive (both pass in a
  container: tests/rocky/test-restore-point.sh, test-restore-new-install.sh), and the
  daily timer firing.
- **The Claude app's window on a real desktop** (it installs and reports its version;
  sign-in, Cowork and the GNOME search provider were not tried).
- **Steam, Heroic and the other Flatpaks** this release (unchanged from 0.1).
- **AlmaLinux 10**, and anything but x86_64.

## Before calling a step tested

Run it on real hardware from a clean state, run it a second time (it must say "Already
in place"), restart, and confirm the check still passes. Then add the machine and the
date to the pull request.
