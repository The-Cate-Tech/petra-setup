# Changelog

## Unreleased

- The demo computer uses a made-up network address, and its picture was drawn again.
- Removed a picture of the old Add-ons edition that no page used.

## 0.5.0 — 2026-12-30

The whole Phosphor suite, where you would look for it.

**New**
- **Every Phosphor app.** Doctor, Rewind, Disk, Read, Scan, Notes, Watch, Film, Photo, Host and
  Local AI join the ones already here. Drivers, Share and Burn are listed as not released yet
  and become available by themselves once the repository has them.
- **Each app is offered on the page it belongs with**, with the same tick as on the Phosphor
  suite page: the player and editors under Codecs and media, Disk and Files under Storage,
  Rewind under Undo and restore, and so on.
- **Search.** Type what you are after (video, backup, PDF) and tick it from the results.
- **New to Linux**, a starting point with the apps that explain a problem, undo an update and
  watch your drives. The starting points now come first on the opening page.
- An app the repository does not list says so and cannot be ticked, instead of failing halfway
  through a run.

**Changed**
- **Where the suite has an app for a job, that app is the one offered.** VLC makes way for
  Phosphor Watch, and GNOME Disks and the `drives` command for Phosphor Disk. Phosphor Local AI
  comes from the repository; the AppImage download is gone. Nothing you have installed is
  removed. A saved profile that names one of the old steps gets the app instead.
- Restore points stay: Phosphor Rewind undoes updates and backs up files, and restore points
  bring back a system that no longer starts. The page is now called Undo and restore and says
  which is which.
- The NVIDIA steps stay until Phosphor Drivers is released.

**Fixed**
- The Secure Boot-ready NVIDIA driver (ELRepo) could fail to install: it needs EPEL as well,
  and the step did not ask for it.
- Several places in the program and its documents still said "Petra Setup".


## 0.4.1 — 2026-12-24

- **A new icon** in the Phosphor suite's style: a black cog with PETRA across it in green.
- **The RPM is the only package.** The AppImage, the tarball and the separate Add-ons download
  are gone: only the RPM updates with the system, and their menu entries hid it.

## 0.4.0 — 2026-12-23

Now an RPM, for GNOME Software and `dnf`, and tested on a real Rocky Linux 10.3 install.

**New**
- The program is called **Phosphor Petra Installer** (it was Petra Setup). Searching for
  "phosphor" finds it next to the other Phosphor apps. The command is still `petra-setup`, and
  settings, profiles and file names stay.
- **An RPM** that needs nothing outside BaseOS and AppStream. It installs from the Phosphor
  repository with GNOME Software or `dnf`, and updates with the system.
- **Check everything** (first page, or `petra-setup verify`): checks every finished step again,
  then failed services, `/etc/fstab`, drivers for the newest kernel, free space, SELinux and the
  firewall. It changes nothing.
- **Phosphor suite**: Cate-Tech's signed repository, then Doc-Docs, Files, Terminal, Convert,
  Date, Calculator, Mic, React, Network and Lin2Win from it. Phosphor itself comes from there
  as soon as it is in it; until then it is the AppImage. Two new starting points: Creator and
  Everything Phosphor.
- **Android tools** (adb, fastboot), **AMD card for AI and compute** (ROCm from EPEL; not yet
  tried on a real card), and **Update the apps dnf cannot**.
- The name, version and "By Dennis Godowsky, a.k.a. Cate-Tech" along the bottom edge.

**Changed**
- **Rocky Linux 10 and RHEL 10 with GNOME are the only targets.** The partial Fedora support is
  gone.
- **RPMs first.** Proton Mail, Pass and Bridge are RPMs, checked against what Proton publishes.
  Jellyfin is RPM Fusion's RPM, with a user of its own that can read one folder and change
  nothing in it. The Claude app is packed into an RPM on your computer. Flatpaks from 0.3 keep
  working.
- **LibreOffice is no longer offered**; Phosphor Doc-Docs takes its place. Doc-Docs is a word
  processor. There is no Phosphor spreadsheet or presentation program yet.

**Fixed**
- **A drive that is slow to wake could stay unmounted after a restart.** Storage gave it 10
  seconds; now 90, without slowing startup. If an older version set up your drives, **Check
  everything** says so and gives the one command that corrects it.
- "A fixed address" counted as done, and was skipped, when the router had already handed out the
  same address. It now checks that the address is really fixed.
- EPEL, RPM Fusion and ELRepo could not be added on RHEL, which has no "extras" repository.
- A repository whose key was never accepted could leave a step waiting for an answer nobody saw.
- Accented letters and check marks in a command's output could turn into question marks.
- `petra-setup show` broke long comments over two lines and lost the `#` on the second, so a
  copied block could run part of a sentence.
- A step whose commands succeeded but whose own check fails is now named, not called done.
- The computer's name, the fixed address and the git identity show as done once they are set.
- Opening a step from a missing value shows its top, not its middle.
- Signing in to Tailscale gives up after ten minutes instead of waiting for ever.

## 0.3.1 (2026-12-18)

A bug and capability check of the whole program.

**Warnings for what lasts**
- **"What this changes for later"**: 40 steps now say what stays changed after the run:
  repositories left switched on and how they behave at a Rocky point release, keys the
  firmware trusts, ports left open (and Docker's published ports, which go past
  firewalld), services started at every boot, sign-ins that expire, things dnf will
  never update, choices that cannot be reversed. It shows in each step's details,
  before its commands; in the text mode's `show`; in STEPS.md; and in exported scripts.
- **One look before each run**: the window and the text mode list every lasting effect
  of the run together, before anything starts, and ask once.
- A step that only became ready during a run (so its terms, typed word or lasting
  effects were never shown) now waits for the next run instead of running unasked.
- Stopping the mount of the drive that holds restore points now says that restore
  points will be skipped until it is back, and the list of mounts marks that drive.

**The AppImage and its icon**
- **A new icon**: a modern black floppy disk whose label is Phosphor's green CRT glass,
  with "P.I." glowing on it. It is drawn as shapes (no font needed), and the same icon
  is used by the window, the AppImage, the tarball install and the app menu entry.
- The icon now ships at every size (16 to 512 pixels, and the SVG) inside the AppImage,
  the tarball and the program itself, and the window uses them directly, so it is sharp
  in every panel and needs no SVG support.
- **Add to the app menu**: run from the AppImage, the first page offers to add Petra
  Setup to the app menu, with its icon, for your user only (also `app-menu`, and
  `app-menu remove`). GNOME then shows the right icon in the dash. If the AppImage is
  moved, the entry follows it at the next start.
- Each release also carries `Petra-Setup-x86_64.AppImage`, so
  `releases/latest/download/Petra-Setup-x86_64.AppImage` always gives the newest one.
- `grep -q` at the end of a pipeline can make the pipeline fail under `pipefail` when it
  finds its match early; every such check and command (in steps and helpers) now reads
  its whole input.

**Fixes**
- On Fedora, the window kept Rocky's commands: its step list was made before the
  computer was looked at and never remade. It is now remade when the platform is known.
  (The text mode was not affected.)
- A plan that would install a step over one it conflicts with (one NVIDIA driver over
  the other, including through a requirement) is refused with the reason; in the window
  it used to fail silently.
- "Fixed address" refused the computer's own current address as "already in use", the
  most common choice. It now keeps it.
- The window never said to log out and back in after steps that need it (the text mode
  did).
- "Run the rest without asking" now lasts for that run only.
- The guided text mode's "a" (all) no longer picks two steps that cannot go together.
- `petra-setup show` on Fedora showed Rocky's notes and checks.
- Run logs are kept to the newest 50.

Checked again: every pinned vendor key (unchanged), every Flathub app, the RPM Fusion
and Phosphor downloads, and both pinned driver commits.

## 0.3.0 (2026-12-06)

The first published release. 0.2.0 was finished but never published; everything in it
is in this release too, and its notes are in CHANGELOG.md, under 0.2.0.


- **NVIDIA with Secure Boot on**: a second NVIDIA step installs ELRepo's prebuilt,
  signed open driver and enrols ELRepo's key at the next restart with a one-time code,
  so Secure Boot can stay on. The two NVIDIA steps exclude each other; steps that need
  "an NVIDIA driver" accept either (a requirement can now be `a|b`).
- **Wired Xbox controllers**: a new step builds the `xpad` driver Rocky's kernel leaves
  out (paroj/xpad, pinned), with a one-line fix for Rocky 10.3's kernel and rumble and
  the player light turned on. Not offered where the kernel has its own xpad.
- **Secure Boot keys for DKMS modules**: the Xbox steps now enrol DKMS's signing key
  when Secure Boot is on, or their modules would never load. When one run enrols more
  than one key, it says which code works at the restart.
- **Restore onto a replacement drive**: `petra-restore-point restore --new-install`
  restores a restore point onto a fresh Rocky install on a new drive, keeping the new
  drive's fstab, crypttab, LVM devices file, kernel command line and boot loader,
  carrying over other drives that are connected, and rebuilding boot entries and
  initramfs for the restored kernels. A plain `restore` onto different disks now stops
  and says to use it. Restore points record the system filesystem's UUID and the
  architecture.
- **Take room from /home for /**: a new step copies `/home` to another drive and leaves
  a plan and `petra-home-move` beside it; from the live USB, `finish` checks the copy
  file by file, waits for MOVE, then removes and remakes `/home` smaller, grows `/`,
  updates `/etc/fstab`, copies everything back and checks again. It carries on after a
  power cut and never deletes the copy. Tested on real LVM in CI; marked as not yet run
  on a real computer.
- **Fedora, started**: every step now says which systems it is written for. 45 steps
  run on Fedora 45 too (tested in a container), some with their own Fedora commands
  (dnf 5, Docker's and Tailscale's Fedora repositories); the rest are shown as "not for
  Fedora yet", and EPEL falls away on Fedora. Rocky and Enterprise Linux 10 stay the
  focus. See docs/FEDORA.md.
- The Secure Boot warning now points NVIDIA users to the ELRepo route.
- Steps can now say plainly that they have not yet run on a real computer; the window,
  the text mode and STEPS.md show it.
- xpadneo's done-check now asks DKMS whether the module is installed for the running
  kernel, so a half-finished build is not reported as done.

## 0.2.0 (2026-12-06)

Petra Setup is now a tool for anyone making Rocky Linux 10 with GNOME desktop-ready, not
the first-boot screen of a derivative (docs/DECISIONS.md, D-01). 30 steps became 63, in
13 groups. Every decision is recorded and numbered in docs/DECISIONS.md.

**Software sources, each optional.** RPM Fusion free, nonfree and tainted; ELRepo; Snap;
plus EPEL, CRB and Flathub as before. Release packages Rocky ships in its own `extras`
repository are installed from there; RPM Fusion nonfree is fetched, its embedded key
checked and its signature verified before installing, instead of RPM Fusion's own
`--nogpgcheck` instruction.

**Vendor repositories, each key pinned.** Google Chrome, Brave, Visual Studio Code,
Docker Engine, Claude Code; LibreWolf, NVIDIA and Tailscale moved to the same pattern.
A key download that holds any key not recorded is refused. Repository files are written
from the catalog, never downloaded. Tailscale's key is now pinned (it was trusted on
first use in 0.1).

**Desktop-ready steps.** Codecs (full FFmpeg and GStreamer plugins), DVDs, VLC, hardware
video decoding on NVIDIA and Intel, tray icons, GNOME Tweaks with minimise and maximise,
archives (7z, RAR), AppImage support and Gear Lever, LibreOffice (Red Hat removed it from
Enterprise Linux 10), Lumo, Distrobox.

**The Claude app** on Rocky, from Anthropic's signed Debian repository, checked the way
apt would and unpacked into /opt (marked as not supported by Anthropic). **Phosphor**,
the newest release, checked against its published checksums.

**Storage became a guarded disk manager.** Format a drive (XFS, ext4, exFAT), mount a
drive with files on it (now including NTFS and exFAT), stop mounting a drive, combine
drives into an LVM pool (spanned, striped, mirror), take a pool apart, and grow `/` into
free space beside it. The system drive is never offered for erasing; every erase needs a
typed word and a last-look dialog, and the drive is checked again immediately before.
All of it runs through one reviewed script, `helpers/petra-disk`, which the window shows.
Disk work is refused inside containers.

**Restore points**, Timeshift's idea rebuilt with rsync and hard links (Timeshift is not
available for Rocky 10): daily, before every run, single files back from the window, a
whole system back from the live USB.

**Patent-encumbered software** is told apart from non-free software and asks for its own
acceptance, worded for what it is.

**Presets**: Everyday desktop, Gaming, Privacy, Developer, Home media server.

**Editions**: "Proprietary Add-ons" is now "Add-ons", and holds every step that is not
free software or is patent-encumbered (12) and what they need (20 in all).

Smaller changes:

- `steam-devices` comes from EPEL now, at the same commit 0.1 pinned. Remove 0.1's hand
  copies with `sudo rm /etc/udev/rules.d/60-steam-*.rules`.
- Flatseal comes from EPEL.
- `petra-setup` accepts steps and options in any order, and has `presets` and
  `restore-points` commands, `--preset` and `--no-restore-point`.
- Profiles never hold a step that erases data; loading one that does is refused.
- Filesystem types of mounted drives are read from the kernel when udev has none.
- The text mode prints its own lines before a command's output, not after.
- docs/PETRAOS-FIRSTBOOT.md became docs/FIRST-LOGIN.md.
- New: docs/PURPOSE.md (why an installer and not a fork, which systems) and
  docs/FEATURES.md (every feature: what it is for, what it does, why it is built that
  way).
- Releases build themselves: a `v*` tag, or Actions → release → Run workflow, runs
  `.github/workflows/release.yml`.

Known gaps, all in docs/TESTING.md: the window has not been seen on a real GNOME
display; LVM pools and growing `/` could not run in the test container (no
device-mapper); NVIDIA steps need real NVIDIA hardware; a whole-system restore has been
tested into a scratch copy, not onto a real installed system.

## 0.1.0 (2026-11-15)

First release. Written straight after rebuilding a Rocky Linux 10.2 workstation by hand
(Ryzen 5900X, RTX 4070 Ti Super, GNOME), from the commands that worked and the notes on
the ones that did not.

- Thirty steps in eight groups, as data in one file, in the order they should run.
- A window in Phosphor's Modern look and a text mode, drawn from the same catalog.
- Each command is shown and waits for you; Preview runs nothing; a plan exports as a
  bash script.
- Read-only "already done" checks, so a second run carries on.
- Two editions from one source: full, and Proprietary Add-ons (the three non-free steps
  and the four they need).
- Per-step licence, with terms acceptance for non-free software.
- Key fingerprints recorded for NVIDIA and LibreWolf. Valve's udev rules and xpadneo
  pinned to commits.
- Profiles for setting up several machines.
- Storage is helpers only: mount an existing drive by UUID. Nothing formats or resizes.
- AppImage and tarball for each edition.

Known gaps, all in `docs/TESTING.md`: the program has not been run end to end on a real
Rocky machine; Tailscale's key is not pinned; wired Xbox controllers, Secure Boot key
enrolment, DaVinci Resolve and growing the root volume are documented, not automated.
