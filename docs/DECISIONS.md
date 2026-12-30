# Every decision, and why

Petra Setup turns a fresh Rocky Linux 10 install with GNOME into a computer an ordinary
person can use for everything: browsing, office work, video, music, games, a home media
server, development. Legally, with every licence named, and with as little friction as
possible.

This file records each decision that shapes the program: what was decided, what else
was considered, and what settled it. Many come from rebuilding a real workstation by
hand (Ryzen 5900X, RTX 4070 Ti Super, one NVMe for the system, SATA SSDs, an 8 TB disk),
including the mistakes, because the mistakes are why the steps look the way they do.
Entries are numbered so code and other documents can point at them (`D-20`); there are
85. Numbers never move: a later decision keeps its number even where it sits in an
earlier section.

Why the project exists at all, and why it is an installer rather than a distribution:
[PURPOSE.md](PURPOSE.md). A friendlier tour of each feature: [FEATURES.md](FEATURES.md).

Contents: [Purpose](#purpose-and-shape) · [Safety](#safety-rails) ·
[Editions](#editions-terms-and-presets) · [Start here](#start-here) ·
[Sources](#software-sources) · [Storage](#storage) · [Restore points](#restore-points) ·
[Graphics](#graphics) · [Media](#codecs-and-media) · [Desktop](#desktop-comfort) ·
[Apps](#apps) · [Browsers](#browsers) · [Developer tools](#developer-tools) ·
[Network](#network) · [Gaming](#gaming) · [Media server](#media-server) ·
[Packaging](#packaging) · [Scope](#scope) · [Open questions](#open-questions)

## Purpose and shape

**D-01. An installer, not a fork.** Petra Setup began as the first-boot program of a
planned Rocky derivative, "PetraOS", and replaced it. The reasons, in short (the long
version is [PURPOSE.md](PURPOSE.md#why-an-installer-not-a-fork)):
- The market is saturated with "forks" that are spins (a theme, some packages, a new
  name), often with poor licensing: marks kept that should go, non-free drivers and
  codecs redistributed without the right, sources not offered. Another would add little.
- An installer keeps the person on real Rocky, with Rocky's security updates, ten-year
  life cycle and support. A small fork has to rebuild every fix and falls behind.
- An installer redistributes nothing but its own GPL code. Non-free and
  patent-encumbered software is fetched by the person's computer, from the publisher,
  after the person accepts the terms. No redistribution rights are needed, and Rocky's
  trademarks are never touched.
- It is far less to maintain, and it works on computers people already have.

Consequences for the program: it never rebrands anything; it works on stock Rocky (and
AlmaLinux and RHEL 10, which share the platform); its defaults aim at "an everyday
person's computer", not a server or a lab; and its measure of success is that the person
does not have to tinker.

**D-02. Nothing runs unseen.** Every command is on screen before it starts, with a line
saying what it does, and by default the program stops before each one. Alternatives
were a one-button "do everything" or a hidden script. Both are faster and both teach
nothing and hide mistakes. A person who wants speed unticks "Ask before each command";
a person who wants to learn reads the commands. Preview walks a whole plan without
running any of it.

**D-03. One catalog, four faces.** Each step is data (title, why, licence, commands,
"already done" check, notes, undo) in `petra_setup/steps/`. The window, the text mode,
exported scripts and [STEPS.md](STEPS.md) are all drawn from it, so they cannot
disagree. Tests enforce the rules for writing a step (top of `stepkit.py`).

**D-04. Your user, with sudo per command, in one terminal.** Steps that belong to a user
(Flatpaks, GNOME settings, user services) go wrong as root, so the program refuses to
run as root and calls `sudo` only where a command needs it. Every command runs in one
shell on one pseudo-terminal, so sudo asks once and then follows its own timeout, as in
a real terminal. `sudo -A` starts Petra Setup's own password box; the password goes from
that box to sudo and is never read, held or logged by the program.

**D-05. Refuse to run where it would do harm.** In the live installer session (anything
installed is gone at restart), as root, or on anything but Enterprise Linux 10 on
x86_64, the program still opens, explains every step and exports scripts, but runs
nothing. The live session check came from typing commands into the wrong one, twice.

**D-06. Check before changing.** Each step has a read-only, sudo-free test for "already
done". Running again after a restart, or on a half-set-up machine, simply carries on.
A step that only takes effect after a restart (the NVIDIA driver) has a second test for
"in effect", so the window can say "restart needed" instead of "done".

**D-07. Stop at the first failure.** A run stops at the first command that fails and
nothing after it runs. Each command runs under `bash -e -o pipefail`.

**D-08. A log of every run, never a password.** One plain-text file per run in
`~/.local/state/petra-setup/`: commands, output, exit codes.

**D-09. No network of its own.** No telemetry, no update check, no "phone home". The only
traffic comes from the commands a person runs.

## Safety rails

**D-10. Values are validated, then quoted.** A value a person types reaches a command
only through a validator for its kind (host name, address, path under `/mnt`, a size, a
choice from a list the computer produced) and then `shlex.quote`. Tests feed it
`; rm -rf /`, `$(reboot)` and worse and check each arrives as one literal word.

**D-11. Pinned and fingerprinted.** Code fetched from git is pinned to a commit that was
read (xpadneo, xpad). Every repository signing key is compared with a fingerprint recorded in
`stepkit.KEYS` before it is trusted (D-20).

## Editions, terms and presets

**D-12. Two editions from one source.** *Petra Setup* has every step. *Petra Setup:
Add-ons* has only the steps whose software is not free software or is patent-encumbered,
plus what those steps need first. One line (`BUILT` in `edition.py`) differs. The
Add-ons edition exists for anyone who wants that boundary drawn for them: an
administrator handing the free edition to everyone and the add-ons to those who ask, a
person who wants to see exactly what goes beyond free software, a school with rules
about it. It was called "Proprietary Add-ons" while it was meant for a derivative's
first boot (D-01); "Add-ons" is accurate now that it also carries patent-encumbered free
software. [EDITIONS.md](EDITIONS.md).

**D-13. Non-free and patent-encumbered are different, and both ask first.** A step is
`nonfree` when its software may not be studied, changed or shared freely (NVIDIA's
libraries, Chrome, Steam). It is `encumbered` when it is free software implementing
formats patented in some countries (H.264, HEVC, AAC), or, for DVDs, circumventing copy
protection that some laws forbid. Either way the person sees the licence and a link and
must say yes: a tick in the window, typing `accept` in the terminal, or `--accept-terms`.
The two get different wording, because "this is proprietary" and "this may be
restricted where you live" are different statements. Acceptance is never saved.

**D-14. Presets are starting points, never shortcuts past a decision.** Everyday
desktop, Gaming, Privacy, Developer, Home media server. Each adds ticks for the steps
that apply to this computer and are not done; nothing runs until Run. No preset can
contain a step that erases data (a test enforces it).

**D-15. What "recommended" means.** The steps ticked on a fresh machine are the ones
almost everybody wants and nobody regrets: updates, the kernel cap, EPEL, RPM Fusion
free, Flathub, codecs, tray icons, Tweaks, archives, AppImage support, Flatseal,
LibreOffice, GNOME Disks, and restore points when there is a second drive for them.
Codecs are recommended even though they need terms accepted: video that will not play
is the single most common "Linux is broken" moment, and the terms dialog still asks.

## Start here

**D-16. Update, restart, then build drivers.** DKMS builds for the running kernel. If an
update installs a newer kernel and the driver is built before restarting, it is built
for a kernel about to be left. Every step that compiles a module is held until the
running kernel is the newest installed.

**D-17. At most three kernels.** Each kernel and its driver build take space on `/`,
which the installer's automatic layout makes 70 GiB. Three is Rocky's default; the step
makes sure.

**D-18. The tmux note stays.** Rocky 10.2 shipped tmux 3.3a-13, in which
`tmux capture-pane -p` kills the tmux server (RHEL-80294). The update fixes it. For a
job that must survive a terminal crash, `systemd-run --user --unit=job …` is sturdier.

## Software sources

**D-19. EPEL and CRB, recommended.** EPEL carries most of what makes Rocky comfortable
(Tweaks, tray icons, 7-Zip, VLC, DKMS, snapd, Flatseal, steam-devices). CRB is Rocky's
own build-dependency repository, which EPEL needs.

**D-20. How each source is trusted.**
- A release package that **Rocky itself ships** in its `extras` repository is installed
  from there, signed by Rocky: `epel-release`, `rpmfusion-free-release`,
  `rpmfusion-free-release-tainted`, `elrepo-release`. The key it installs is then
  compared with the fingerprint recorded in Petra Setup.
- **RPM Fusion nonfree** is not in Rocky's extras. Its release package is fetched from
  RPM Fusion, the key inside it is unpacked and compared with the recorded fingerprint,
  that key is trusted, the package's signature is verified with it (`rpm -K`), and only
  then is it installed. This replaces RPM Fusion's own instruction, which uses
  `--nogpgcheck`.
- **Vendor repositories** (NVIDIA, LibreWolf, Brave, Google, Microsoft, Docker,
  Tailscale, Anthropic): the key is downloaded, **every** key in the download must match
  a recorded fingerprint (a file with one extra, unknown key is refused), then
  `rpm --import`. The `.repo` file is written from text in the catalog, with
  `gpgcheck=1`, rather than downloaded: a downloaded file could point anywhere or turn
  checking off.
- Fingerprints were recorded on 2026-12-06 and compared with a second source where one
  exists; [THIRD-PARTY.md](../THIRD-PARTY.md) lists both. No step ever uses
  `--nogpgcheck`, `gpgcheck=0` or `curl -k` (a test enforces it).

**D-21. RPM Fusion free is recommended; nonfree and tainted are not.** Free is where the
codecs come from (D-50). Nonfree only matters for unrar, Intel's full media driver and
firmware, so it is offered, not ticked. Tainted on Enterprise Linux 10 holds libdvdcss
(free) and TV-tuner firmware (nonfree); only the free tainted repository is set up, for
DVDs, and the nonfree one is a one-line note.

**D-22. ELRepo, optional, main repository only.** ELRepo signs its kernel modules for
Secure Boot and is where an unsupported Wi-Fi card or RAID controller gets a driver. Its
`kernel` repository (mainline kernels) stays off: no NVIDIA packages, no Rocky support.

**D-23. Flathub for the user, never system-wide.** Three problems in the rebuild came
from mixing scopes: system Flatpaks fill the small `/`; Flathub in both scopes makes
every plain `flatpak` command stop with "No remote chosen"; an app sees extensions only
in its own scope (Jellyfin had no GPU until the NVIDIA runtime was installed a second
time). One scope, named in every command, removes all three. A test enforces `--user`.

**D-24. Snap is offered, off by default, with the caveat said plainly.** Dennis asked for
every optional source. EPEL packages snapd with an SELinux policy. On Ubuntu, AppArmor
confines snaps; Rocky uses SELinux, so a snap here is held by snapd's own sandbox and
SELinux, which is looser. The step links `/snap` for classic snaps and notes the login
needed for the PATH. Flathub covers almost everything, so Snap is for the few apps that
exist only there.

**D-25. What a vendor package does after install is the vendor's.** Chromium-based
packages (Chrome, Brave) run a script that imports their publisher's keys into rpm on
every install, which is how they survive key rotations. Brave's adds its pre-release
keys this way. Petra Setup checks the keys that let the first package in; after that the
publisher is trusted, which is what installing their browser means. Chrome's script
also prints `can't create transaction lock … key 1 import failed` because dnf holds the
rpm lock at that moment; that message is harmless and the step says so.

## Storage

**D-26. From "helpers only" to a guarded disk manager.** Version 0.1 refused to format
anything, because the rebuild's danger was all in disk work. Dennis asked for a disk
manager that can format, mount permanently and stop mounting, and a pool builder, but
that never touches the boot drive except to extend `/`, with serious warnings. The rest
of this section is how that is made safe enough for an average person.
[STORAGE.md](STORAGE.md) is the user-facing version.

**D-27. "The system drive" is worked out, never assumed.** It is every whole disk under
`/`, `/boot`, `/boot/efi`, `/home`, `/usr`, `/var` and the other system mount points,
and under every active swap, followed down through LVM, RAID and encryption. That disk
is never offered for erasing by any step, and `petra-disk` refuses it again at run time.
A disk is also not offered while anything on it is mounted, is swap, is an LVM, RAID or
LUKS member, is read-only or has no medium.

**D-28. Look again immediately before erasing.** Drive letters move between boots (the
8 TB disk was `sdc`, `sdd` and `sdi` on one day). The list a person picks from is built
by model, size, serial number and contents, addressed by `/dev/disk/by-id`, and the
first command of every erasing step is `petra-disk check`, which repeats every rule of
D-27 at that moment. A drive plugged in, mounted or changed since the list was drawn is
refused.

**D-29. Four locks on every erase.** (1) A typed word, `ERASE` (or `GROW` for the root
step), never pre-filled. (2) A last-look dialog naming each drive by model, size and
serial, with a Go ahead / Cancel choice. (3) Every command of a dangerous step waits for
its own Run, even with "Ask before each command" off. (4) Such steps are never ticked for
anyone, never in a preset, never in "tick all" in the text mode, never saved in a
profile, and `--yes` cannot confirm them: the word must come from `--set` or the prompt.

**D-30. Storage runs through one reviewed script.** The same checks must run immediately
before every destructive command, in six steps. Repeating them inline would make the
shown commands long and the checks easy to get subtly different. So those steps call
`petra_setup/helpers/petra-disk`, a commented shell script. The rule "nothing runs
unseen" (D-02) is kept by showing the script: each step that uses a helper has a button
that opens it, exported scripts embed it byte for byte, and STEPS.md names it. Helpers
are copied into the run's private folder before use, because inside a running AppImage
they sit on a FUSE mount that root cannot read, so `sudo bash <helper>` would fail.
A test forbids `mkfs`, `wipefs`, `parted`, `lvremove` and friends anywhere in step
commands, so erasing can only happen through the helper. A helper that refuses says why in one
sentence and exits 3; any other failure is reported with its line number, so a helper
never stops silently.

**D-31. Format: one partition, three filesystem choices.** GPT, one partition from 1 MiB
to the end. XFS (Rocky's own), ext4 (most widely understood, can shrink from a live
USB), or exFAT (for a drive shared with Windows or a Mac; its partition is typed
Microsoft basic data so Windows offers it). Labels are limited to 11 characters, which
every one of the three accepts. NTFS formatting is not offered: Rocky's kernel has no
NTFS driver of its own, and a drive for Windows is better served by exFAT.

**D-32. Mounts: by UUID, `nofail`, ninety seconds, visible, yours.** A UUID names the
filesystem, not the port. `nofail` stops a missing drive from dropping the boot to
emergency mode (it happened: "Cannot open access to console, the root account is
locked", in a loop). It also means startup does not wait for the drive at all:
measured on Rocky 10.3 with a drive missing, startup was finished 39 seconds before the
90-second wait ran out. Up to 0.3.1 the wait was 10 seconds, in the mistaken belief that a
longer one slowed every boot; a drive that answered late then stayed unmounted. `x-gvfs-show` makes GNOME Files list a drive under `/mnt`.
A filesystem Petra Setup just made is given to the person who ran it (otherwise only
root could write to it); a filesystem with files keeps its owners. exFAT, FAT and NTFS
have no Linux owners, so they are mounted with the person's uid and gid. NTFS uses
ntfs-3g from EPEL. ext4 gets fsck pass 2; XFS does not use one.

**D-33. `/etc/fstab` is changed carefully.** The new line is tested alone with
`findmnt --verify` before the file is touched; the file is copied to
`/etc/fstab.petra-setup.bak`; the line is appended; if the whole file no longer parses,
the copy is put back. `findmnt --verify` also counts "source not attached" as an
error, which is correct for a `nofail` drive, so its summary line is read rather than its
exit code. The UUID is read by Petra Setup and written literally: building the line
with `$(blkid …)` writes an empty UUID if blkid prints nothing. A mount point must be
empty and under `/mnt`.

**D-34. Profiles never hold a step that erases.** A drive's name on one computer means
nothing on another, and a file that could erase disks when loaded is a trap. Saving
drops those steps and their values; loading a profile that lists one is refused.

**D-35. "Stop mounting" removes the line, never the data.** It unmounts (or names the
programs holding the drive and stops), removes the drive's line with a copy kept, and
removes the empty mount folder. The system's own mounts are never offered.

**D-36. Pools are LVM.** Rocky's installer already uses LVM, so nothing extra is
installed, and `lvs` explains a pool to anyone who searches for it. Btrfs pools were
rejected because Red Hat's kernel has no Btrfs; mdadm because LVM covers the three
layouts an ordinary person asks for:
- *Spanned* (sizes add up, drives fill in turn),
- *Striped* (sizes add up, faster, any failure loses everything),
- *Mirror* (exactly two drives with the same data; LVM's `raid1`).
Each drive gets a GPT partition typed for LVM rather than being used whole: a disk
without a partition table looks empty to other tools and to Windows, and empty-looking
disks get wiped. A mirror is limited to two drives because that is what "mirror" means
to most people; more copies are one `lvconvert` away for someone who knows they want
them. Every step says a pool is not a backup.

**D-37. Taking a pool apart leaves blank disks.** Only pools with nothing mounted and no
system mount are offered. Their fstab lines go first (with a copy), then volumes, group
and LVM labels; a disk whose only partition was the pool's is wiped back to blank.

**D-38. Growing `/`: only into free space beside it, while running.** The default layout
gives `/` 70 GiB. If the volume group holding `/` has free space, `lvextend -r` grows the
volume and the filesystem together, online, with LVM's own layout backup taken first.
The step needs the word `GROW` and says XFS can never shrink. Two things are refused on
purpose: adding another drive to the system's volume group (if that drive died, the
system would die with it), and taking space from `/home` while running (XFS cannot
shrink; it means copying `/home` away, recreating it smaller, and copying back, which
must happen from the live USB). The second now has a step of its own (D-82).

**D-82. Taking room from `/home`: a step now, a script on the live USB, MOVE typed.**
Dennis asked for a guided script he could try in a VM rather than a page of commands.
"Take room from /home for /" does what can be done while running: it checks the layout
(`/` and `/home` XFS or ext4 volumes in one group), the sizes (the new `/home` must hold
its files, a tenth more and 1 GiB), and the copy drive (mounted, XFS/ext4/Btrfs, not on
any disk of that group, with room), copies `/home` there, and leaves a plan and the
script beside the copy. `petra-home-move finish` on the live USB does the rest: it
refuses unless the system volume's UUID and machine id match the plan, no volume of the
group is mounted, and the copy is off the group's disks; it copies again with nothing
running, compares file by file, checks the room again, waits for MOVE typed at the
keyboard, removes `/home`, grows `/`, makes the new `/home` (tagged `petra_home_move`),
puts its UUID in `/etc/fstab` (the only line changed, the old file kept), copies back,
compares again and sets `.autorelabel`. Every phase is read from LVM, not from a note,
so after a power cut `finish` carries on; a `/home` that is neither the planned one nor
tagged is refused. The plan is parsed, never sourced, and every value in it must be
plain. On the live USB LVM is told to ignore any devices file, so it sees the
computer's own disks. The copy is never deleted by it. Considered: one script run
entirely from the live USB (the first, long copy would then happen with the computer
unusable, and the live USB would need the copy drive chosen by name, which is where
mistakes happen); shrinking ext4 in place (XFS, Rocky's default, cannot, and one path
for both is simpler to trust). The whole move passes on real LVM in CI; it has not yet
run from a real live USB on a real system drive, and the step says so.

**D-39. `findmnt A B` is not two checks.** It looks for device A mounted at B and prints
nothing. That silence was once read as "both unmounted". Check one path at a time.

## Restore points

**D-40. Build our own, because Timeshift is not here.** Timeshift is not packaged for
Enterprise Linux 10, and on XFS it works in rsync mode anyway. `petra-restore-point`
does the same with rsync alone: each restore point is a folder that looks like a full
copy, in which every unchanged file is a hard link to the previous one, so only changes
cost space. `-aAXH` keeps owners, ACLs, SELinux labels and hard links. Snapper (Btrfs or
thin LVM snapshots) was rejected: Rocky's root is XFS on a plain LV.
[RESTORE-POINTS.md](RESTORE-POINTS.md).

**D-41. On another drive, mounted, never the system's.** A copy on the same drive dies
with it. The destination must be a mounted XFS, ext4 or Btrfs filesystem (permissions,
labels and hard links survive there; exFAT is refused) on a different filesystem from
`/`. Every run checks the drive is actually mounted: an unplugged drive leaves `/mnt/x`
as a plain folder on `/`, and filling that would fill the system. The folder is
readable by root only, because it holds a copy of `/etc/shadow`.

**D-42. The system, not your files, by default.** As Timeshift does: going back to
Tuesday's system should not take Wednesday's documents with it. "System and personal
files" is one choice away; caches, the bin and Steam's game folders are left out even
then (games download again). Restore points also leave out what is rebuilt at boot
(`/proc`, `/run`, …), package caches, other drives, and container and VM storage
(`/var/lib/docker`, `/var/lib/containers`, `/var/lib/libvirt/images`), which are large
and need a real backup of their own.

**D-43. Daily, plus before every run.** A systemd timer takes one a day (`Persistent`,
so a missed day is caught up; low CPU and I/O priority). Once they are set up, the
window and the text mode take one before any run that uses sudo, unless the person
unticks it or passes `--no-restore-point`.

**D-44. Keep the newest N automatic ones; keep hand-made ones.** N is asked for (7 by
default). Ones taken by hand or before a run are kept until deleted. If the drive has
less than 10 GB free, older automatic ones are removed first; if that is not enough, no
restore point is taken and the reason is given.

**D-45. Getting a file back never overwrites.** The 'Your restore points' page copies a file or
folder to `~/Restored/<restore point>/<its path>`, owned by the person, and opens the
folder. Putting it in place is the person's own move.

**D-46. A whole system back, from the live USB.** The tool copies itself onto the drive
beside the restore points, so the live USB needs nothing installed. `restore` puts `/`,
`/boot` and `/boot/efi` back onto the mounted system with `--delete`, leaves alone what
restore points leave out, and touches `/.autorelabel` so SELinux labels are rebuilt at
the first start. It is for the same disks: from 0.3 each restore point records the
system filesystem's UUID and the processor architecture, and `restore` refuses a target
whose UUID differs, naming `--new-install` (D-81).

**D-81. Onto a replacement drive: keep the new install's half, restore the rest.** A
fresh install on the new drive already knows its disks and how to boot from them; a
restore point knows everything else. `restore --new-install` keeps the new install's
`/etc/fstab`, `/etc/crypttab`, LVM devices file, kernel command line, `/boot` and EFI
partition, restores the rest (machine id included, so restore points carry on), then
merges: other drives' fstab and crypttab lines come back if connected and commented if
not (or if the new install uses that mount point); connected LVM disks join the devices
file; kernel arguments that name no disk are carried over. It then rebuilds, in a
chroot of the restored system, a boot entry and initramfs for every restored kernel with
`kernel-install add` (Rocky's own plugins: grub BLS entry, dracut), removes the new
install's entries and its kernel (its modules were replaced), and sets the newest
restored kernel as default. `/etc/default/grub` is written before `/etc/kernel/cmdline`
because Rocky's kernel-install plugin reruns `grub2-mkconfig` when the command line is
older. The boot loader is never restored: the new install's is known to start on this
machine, and an older shim or GRUB from the restore point could be refused by SBAT
revocations the newer one already applied. Considered: editing UUIDs in the restored
files (fragile: LVM names, LUKS, swap and resume all differ), restoring `/boot` and
reinstalling GRUB (more to go wrong, and needs the firmware boot entries touched), and
cloning the old disk layout before restoring (the installer does that better).
Tested end to end in a container on loop devices; not yet on real hardware.

## Graphics

**D-47. NVIDIA's own repository, plain packages, open modules.** On Enterprise Linux 10
the driver is `nvidia-open` from NVIDIA's `rhel10` repository; the `dnf module` recipes
for 8 and 9 do not apply. The open kernel modules cover GTX 16 / RTX 20 and newer; older
cards need the 580 legacy branch, which is not set up. Before the restart,
"cannot communicate with the NVIDIA driver" is normal: nouveau still holds the card.

**D-48. Two NVIDIA routes, and Secure Boot picks between them.** A driver DKMS
compiles on the computer is unsigned, so with Secure Boot on it installs and then never
loads. Two routes are offered, and they exclude each other (ticking one unticks the
other; a plan with both is refused):
- *NVIDIA driver* (NVIDIA's own repository): newest version, compiled here by DKMS.
  Blocked while Secure Boot is on, with the reason.
- *NVIDIA driver, Secure Boot-ready (ELRepo)*: the same open kernel modules, prebuilt
  for Enterprise Linux 10 and signed by ELRepo. Its certificate arrives with
  `elrepo-release` from Rocky's extras repository and is checked against a recorded
  SHA-256 before use. If Secure Boot is on and the key is not yet enrolled, the step asks
  the firmware to enrol it at the next restart with `mokutil --import --hash-file`, using
  a one-time code it prints: the run pane has no keyboard input, so `mokutil`'s own
  password prompt cannot be used. Its version follows ELRepo, usually a little behind
  NVIDIA's. ELRepo's 580 legacy branch for older cards is one command away and named in
  the notes.
Steps that need "an NVIDIA driver" (video decoding, the Flatpak libraries) accept either:
a requirement written `a|b` is met by whichever is installed, and a plan adds the first
one this computer can use. With Secure Boot on, that is ELRepo's. Dennis chose to offer
both and let the person pick, over defaulting everyone to either.

**D-49. Hardware video decoding.** NVIDIA's driver does not speak VA-API, which browsers
and players use; `libva-nvidia-driver` (EPEL, MIT) translates. Intel's full media driver
(RPM Fusion nonfree, MIT licensed but for patented formats) decodes H.264, HEVC and AV1
on the chip. AMD has no equivalent here: the `freeworld` Mesa drivers that Fedora users
use are not built for Enterprise Linux 10.

## Codecs and media

**D-50. Full FFmpeg and GStreamer's plugins, from RPM Fusion.** Rocky leaves out the
patented formats, so GNOME Videos, Music and many sites fail on them. The step installs
RPM Fusion's `ffmpeg` (swapping EPEL's reduced `ffmpeg-free` in one transaction if it is
there), `gstreamer1-plugins-bad-freeworld`, `gstreamer1-plugins-ugly`, `gstreamer1-plugin-libav`
and `lame`. Firefox picks up H.264 through FFmpeg.

**D-51. DVDs: libdvdcss, with the law stated.** Commercial DVDs need libdvdcss to be
read. In the United States the DMCA's anti-circumvention rule may make using it unlawful
even for a disc one owns; elsewhere the law differs. The step says so and leaves the
decision to the person.

**D-52. VLC from EPEL plus RPM Fusion's plugins.** Packages, not a Flatpak, so it shares
the system's codecs and updates with dnf.

## Desktop comfort

**D-53. Tray icons, recommended.** GNOME has no system tray, and apps that "minimise to
tray" (Steam, Proton VPN, Discord, Tailscale) simply vanish without one. The
AppIndicator extension is in EPEL and is what Ubuntu ships turned on. It is turned on by
adding it to the user's `enabled-extensions` setting (keeping any already there),
because `gnome-extensions enable` fails for an extension the running shell has not
loaded yet; on Wayland that happens at the next login, which the step says.

**D-54. GNOME Tweaks, and minimise/maximise put back.** Most people arriving from
Windows or macOS look for window buttons first. The step installs Tweaks and the
Extensions app and sets the button layout to minimise, maximise, close; Tweaks can
change it back. This is the only setting the step changes, and its undo resets it.

**D-55. Archives.** Files opens zip and tar by itself. 7-Zip and `unrar-free` (EPEL, free)
cover nearly everything else. RAR5 needs RARLAB's own `unrar`, which is not free
software, so it is a separate step in RPM Fusion nonfree. File Roller is not packaged
for Enterprise Linux 10.

**D-56. AppImages.** A type-2 AppImage needs FUSE 2's library, `fuse-libs`, which Rocky
no longer installs by default. Gear Lever (Flathub) adds AppImages to the menu and
updates them. The step warns that AppImages are not sandboxed.

**D-57. No "screen off" command; never suspend, and only that.** Forcing GNOME's power
save over D-Bus blanked an NVIDIA Wayland session that nothing could wake; the hard
reset killed a 260 GB copy. The command is not in this tool. For a machine that serves
others, automatic suspend is the one setting that matters; screen lock is left alone.

## Apps

**D-58. Flatseal from EPEL** now that EPEL packages it: one less Flatpak, updated by dnf.

**D-59. LibreOffice as a Flatpak.** *Removed in 0.4 (Dennis, 2026-12-22): Phosphor Doc-Docs
takes its place. It is a word processor only, and its step says so.* Red Hat removed LibreOffice from Enterprise Linux 10.
The Flatpak is published by The Document Foundation itself (Flathub's verified badge).

**D-60. Proton's apps and Lumo as Flatpaks.** *Since 0.4 only Proton VPN and Lumo; see D-88.* Proton has no repository for Enterprise
Linux (its RPMs target Fedora). Proton publishes VPN, Pass, Mail, Bridge and Lumo on
Flathub. Lumo's step says plainly that questions go to Proton's servers.

**D-61. The Claude app: Anthropic's signed package, on an unsupported platform.**
Anthropic publishes the Claude desktop app for Debian and Ubuntu only, as a signed apt
repository, and no RPM. Dennis asked for "the latest Claude app" on Rocky. The step does
what apt would: checks Anthropic's key against the fingerprint Anthropic publishes
(`31DD DE24 … 1A7E CACE`), verifies the repository's `Release` signature and that it is
not stale, checks the package list against `Release`, checks the package against the
list, and only then unpacks it into `/opt/claude-desktop`, with a menu entry, icons and
MIME types under `/usr/local`. Electron's sandbox helper keeps the setuid bit the Debian
package gives it. The libraries the binary needs were found with `ldd` on a bare Rocky
10.3 and are installed by name. It is marked **not supported by its publisher**; the
app does not update itself on Linux, so re-running the step (or
`sudo /usr/local/sbin/petra-claude-desktop install`) updates it and leaves an up-to-date copy alone.
Unpacking a `.deb` was chosen over `alien` (not packaged for Enterprise Linux) and over
a community repackaging (another party in the trust chain).

**D-62. Claude Code from Anthropic's dnf repository.** Anthropic publishes signed dnf
repositories for Fedora and RHEL. Installed from the `stable` channel it updates with
`dnf upgrade`. The `curl … | bash` installer was rejected: it bypasses the package
manager and its signatures.

**D-63. Phosphor: the newest release, checked against its checksums.** *Until it has an RPM;
see D-90.* The step fetches
`releases/latest/download/Phosphor-x86_64.AppImage` and `SHA256SUMS` from the
Cate-Tech repository, compares them, and keeps the file only if they match. That proves
the download is the file GitHub published for that release; it is not a signature, and
the step says so. Phosphor adds itself to the menu on its first start, so the step does
not.

## Browsers

**D-64. Each browser from its publisher's repository.** LibreWolf (MPL-2.0), Brave
(MPL-2.0; its key file holds three keys, for release, beta and nightly, and all three
were recorded) and Google Chrome (proprietary, terms asked). Firefox is already
installed. Flatpak browsers were not chosen: their sandbox fights with password managers,
smart cards and native messaging, which ordinary people use.

## Developer tools

**D-65. VS Code is non-free; VSCodium is mentioned.** Microsoft's build carries
Microsoft's licence and telemetry. The step says how to turn telemetry off and points to
VSCodium on Flathub for anyone who wants the same editor as free software.

**D-66. Docker beside Podman, never instead of it.** Tested on Rocky 10.3: Docker CE
installs next to Podman without removing it. Only `podman-docker` (Podman answering to
the `docker` command) is removed, because two `docker` commands would confuse everyone.
The person is not added to the `docker` group: membership is root without a password.
The step says how to use `sudo docker` or Docker's rootless mode.

**D-67. Distrobox** for software built only for Ubuntu, Fedora or Arch: it shares the
home folder (convenience, not a sandbox), and the step says so.

**D-68. git's name and address** are set because git otherwise writes the login and host
name into every commit, permanently.

## Network

**D-69. Tailscale, with its key now pinned.** 0.1 trusted Tailscale's key on first use.
Its fingerprint is now recorded like every other vendor's. `--operator=$USER` lets the
person run `tailscale` without sudo afterwards. `tailscale systray` gives it a tray icon
with D-53.

**D-70. A fixed address, set on the machine.** An ISP's router was managed only through
the ISP's cloud app, which would have learned the machine's name and hardware address.
NetworkManager sets the address locally and tells the router nothing; the step checks
the address is free first.

## Gaming

**D-71. Steam as a Flatpak.** Enterprise Linux 10 has no 32-bit packages and Steam
needs 32-bit libraries. RPM Fusion nonfree has a `steam` package, but it needs those
same libraries. The Flatpak carries its own.

**D-72. Read the NVIDIA runtime's branch from Flathub; never guess it.** The NVIDIA
runtime extensions sit on branch `1.4`; Steam's warning names a branch that does not
exist. Following it cost three attempts. The Vulkan layers (MangoHud, gamescope) do
follow Steam's runtime branch, so that step asks Steam.

**D-73. Controller rules from EPEL.** 0.1 copied Valve's udev rules from git, pinned.
EPEL now packages them (`steam-devices`, at the same commit), so they update with the
system. The step tells 0.1 users how to remove the old copies.

**D-74. xpadneo pinned.** xpadneo commit `56b538d` built on 6.12.0-211.74.1.el10_2. It
drives Xbox pads over Bluetooth only. Its done-check asks DKMS whether the module is
*installed* for the running kernel, not merely registered, so a build that failed half
way is not reported as done.

**D-79. Wired Xbox pads: paroj/xpad, pinned, one guarded fix, rumble turned on.** Red
Hat builds the Enterprise Linux 10 kernel with `# CONFIG_INPUT_JOYSTICK is not set`, so
there is no `xpad` at all and a pad on a cable gets no driver. paroj/xpad is the kernel's
own driver kept up to date out of tree (GPL-2.0-or-later); it is pinned to `574ae4e`
(2026-11-30), which was read in full: one C file, a Makefile, a DKMS file, nothing that
runs at install time. Upstream does not build on Rocky 10.3's kernel
(6.12.0-264.22.1.el10_3): Red Hat backported 6.16's rename of `from_timer` to
`timer_container_of`, and xpad's compatibility shim, which goes by the version number,
renames it back to a function this kernel no longer has. The step changes that one
`#if` to also require that the kernel lacks `timer_container_of`, and first checks the
line appears exactly once, so a different upstream file stops the step instead of being
edited blindly. With no joystick options in the kernel, the two that give xpad rumble
and the player-number light are also unset, and the module would build without them;
the step turns both on for this module only (`ccflags-y`), which pulls in `ff-memless`
(in Rocky's `kernel-modules-core`, installed everywhere). Built with DKMS and signed
with DKMS's key: 128 device IDs, depends on ff-memless. Not yet loaded with a real pad.
The step is not offered where the running kernel was built with its own xpad (Fedora).
Both changes are small enough to offer upstream, which is the right home for the first.
Considered: `xone` (for Microsoft's wireless adapter, a different device, not set up);
building xpad from the kernel source tree (Red Hat's tree has the file but no Kconfig
entry to build it, so it would be the same patch work with less maintenance upstream).

**D-80. One code per restart for Secure Boot keys.** Modules DKMS builds here (xpadneo,
xpad) are signed with DKMS's own key, `/var/lib/dkms/mok.pub`; with Secure Boot on they
load only once that key is enrolled, so both steps enrol it the same way the ELRepo route
enrols ELRepo's (D-48). One restart can enrol several keys, but mokutil keeps only the
code given with the *last* request, and a key already waiting is skipped without
changing the code (read in mokutil's source and tested against a stand-in that behaves
the same way). So a run keeps its latest code in its private work folder and says which
one counts: a second key's code says it replaces the first; a key already waiting
repeats the code that still works; a key waiting from an earlier run never gets a
made-up code, only how to start over (`mokutil --list-new`, `--revoke-import`). A key
the firmware blocks stops the step.

## Media server

**D-75. Jellyfin as a Flatpak, one read-only folder, at boot, home network only.** *An RPM
since 0.4; see D-96.* No
Enterprise Linux 10 repository exists. Read-only access means a bad plugin cannot delete
a library. A user service plus linger starts it at boot with nobody logged in. The
firewall rule admits the home network's range and nothing else; remote access belongs to
Tailscale.

## Packaging

**D-76. Two ways to get it.** An AppImage (CPython from python-build-standalone and
PySide6-Essentials inside; nothing to install) and a tarball whose `install.sh` installs
for the user only and fetches PySide6 from PyPI, or nothing with `--cli-only`. The text
mode needs only Python's standard library.

**D-77. Reproducible tarballs.** Fixed owner, order and times, so the same source always
gives the same tarball; `SHA256SUMS` beside every release.

**D-86. The name starts with "Phosphor".** Dennis, 2026-12-23: every app in the suite does, so
one search finds all of them. Shown name: Phosphor Petra Installer, which he may shorten to
"Phosphor Installer" later. Unchanged: the command `petra-setup`, the repository, the file
names, saved settings. Older entries here and in the changelog say "Petra Setup". An RPM, once
there is one, is called `phosphor-petra-installer`.

## Scope

**D-78. Rocky Linux 10.x now; Fedora-based systems later, in part.** *Replaced by D-92.* The program runs
steps only on `platform:el10` on x86_64 (Rocky, AlmaLinux, RHEL 10, every point
release), because many steps name version-specific sources (`rhel10` repositories,
RPM Fusion's `el-10` packages, EPEL 10). Rocky 11 will need those sources moved and
re-checked: a catalog change, not a program change. Fedora-based systems share much of
the catalog (Flatpaks, RPM Fusion, the vendor repositories, storage, restore points) but
differ in the rest (no EPEL or CRB, dnf 5, other package names, Steam as an RPM). Each
step already declares when it applies, so Fedora support means adding and adjusting
steps, not rewriting the program. Not attempted in 0.2, so nothing claims to work there
that was never tested there.

**D-85. The AppImage adds itself to the app menu only when asked, and only for the
user.** An AppImage is one file: GNOME knows nothing of it, so it shows a generic icon
and no menu entry. Rather than writing a menu entry on every start (what some AppImages
do, unasked), the first page offers it, and `app-menu` does it in the text mode. It
writes one .desktop file and the icon sizes under `~/.local/share`, marked as its own,
and removes exactly those; an entry it did not write is never touched. When the
AppImage moves, the next start points the entry at the new place. Considered:
AppImageLauncher (unmaintained, needs root) and leaving it to Gear Lever (fine for those
who have it; Petra Setup still installs Gear Lever as a step).

**D-84. Lasting effects are said before the run, not only in the notes.** Notes explain;
they are read after deciding, if at all. Anything a step leaves changed for later (a
repository that stays on, a key the firmware trusts, a port left open, a service at every
boot, a sign-in that expires, software dnf will never update, space that cannot be taken
back) is now a field of its own, `Step.afterwards`, kept in one dictionary in catalog.py
so the whole list can be read and checked together. It shows in the step's details
above the commands, and every run lists all of them at once and asks before anything
starts. A step that becomes ready only during a run never got that question (nor its
terms or typed word), so it waits for the next run. Considered: a badge on every card
(40 badges say nothing), and asking per step (one question per run is enough to be read).

**D-83. Fedora, started in parallel: each step says where it runs.** *Withdrawn by D-92.* Dennis asked to
start Fedora now, with Rocky and RHEL staying the focus. Every step now lists the
platforms it is written and tested for (`el10` always; `fedora` for 45 steps after a
run on Fedora 45), and a step whose commands differ carries its Fedora form itself
(`on("fedora", commands=...)`): dnf 5's `config-manager setopt` for the kernel limit,
Docker's and Tailscale's Fedora repositories and key files (the same keys, checked
against the pinned fingerprints). The planner swaps in a step's Fedora form on Fedora,
shows Rocky-only steps as not applicable with the reason, and drops requirements on
EPEL, which only brings to Enterprise Linux what Fedora has; a test forbids a Fedora
step from needing any other Rocky-only step, so nothing falls away silently. The list
of Fedora steps is in one place (`catalog.FEDORA_TOO`) so it is easy to audit.
Considered: a separate Fedora catalog (two of everything to keep in step), and
per-command platform switches in shell (`if [ -e /etc/fedora-release ]`), which would
put untested branches into every exported script. RPM Fusion, codecs and NVIDIA wait
for each Fedora release's RPM Fusion keys to be recorded.

## Version 0.4

**D-87. Repository packages on RHEL.** Rocky's "extras" repository carries the release
packages of EPEL, RPM Fusion and ELRepo; RHEL has no such repository, so those steps could not
work there. `helpers/release-package` asks dnf first and otherwise fetches the package from its
publisher, checks the key inside it against the recorded fingerprint, and checks the package's
signature against a key ring holding only that key, all before dnf sees it. CRB is switched on
with EPEL's own `crb` tool, which knows its name on both systems. Considered: a second set of
steps for RHEL (two of everything to keep in step).

**D-88. RPMs wherever a trustworthy one exists.** Dennis: "RPMs where possible throughout
fetching". Proton Mail and Pass are checked against the SHA-512 on proton.me, Bridge against
Proton's signing key (recorded 2026-12-23), by `helpers/petra-fetch`. Neither is in a
repository, so one step updates them. The honest limit: a checksum from the same server as the
file proves the download is whole and is what the server offers; it trusts proton.me. What
stays a Flatpak, and why:

| Flatpak | Why no RPM |
|---|---|
| Steam, NVIDIA's Flatpak libraries, MangoHud and gamescope for it | Enterprise Linux 10 has no 32-bit libraries |
| Heroic | it has an RPM, but the games it starts need the same 32-bit libraries |
| ProtonPlus, Gear Lever, Lumo | published only as Flatpaks for this system |
| Proton VPN | its RPMs are for Fedora's Python version |

**D-89. The Claude app becomes a local RPM.** The checks of D-61 are unchanged; the files are
then packed, unmodified, into an RPM built on this computer, instead of being copied to `/opt`.
dnf then knows the app, resolves its libraries and removes it. The RPM is not passed on: the app
is Anthropic's. A copy from 0.3 in `/opt` is taken out once the RPM is in.

**D-90. The Phosphor apps come from the Phosphor repository.** Dennis's rule for everything he
builds (2026-12-23): it is installable and updatable as an RPM from one signed repository,
through GNOME Software and dnf. So an app is offered here when it is there, and not before; a
test holds the list to that shape. The repository's key is recorded here like any vendor's.
Phosphor itself is the one exception until it has an RPM.

**D-91. "Did it all hold?"** Finished steps are noted in
`~/.local/state/petra-setup/completed.json` with the values their check needs (never a typed
confirmation), so they can be checked again any time. The rest of the look asks only questions
whose answer decides whether the next start goes well. Read-only, no root, nothing sent.

**D-92. Rocky Linux 10 and RHEL 10 with GNOME are the only targets.** Dennis, 2026-12-22. The
Fedora layer of D-83 is removed rather than left to rot: per-step platforms, override commands
and their tests. Relatives with the same platform ID run with a note; other desktops get one
too; everything else is refused with a sentence that says nothing will change.

**D-93. The RPM carries its own Qt and uses the system's Python.** PySide6 is only in EPEL on
Enterprise Linux, and this program is what sets EPEL up, so requiring it would mean nobody could
install the installer. Qt is pinned by hash, trimmed to what the window loads and never edited;
Python is the system's 3.12, so its security fixes arrive with the system's. Everything the RPM
requires is in BaseOS or AppStream. The menu entry and icon keep the name `petra-setup`.

**D-94. A Flatpak that says it is not a sandbox.** Built and tested, then dropped before release: D-98.

**D-95. Android tools from Google, checked against Google's list.** No package exists for
Enterprise Linux 10. The list gives a SHA-1, which shows the file is whole; what makes it
Google's is the connection to dl.google.com, and the step says that. The udev rule matches the
adb and fastboot interfaces rather than vendors, and uses `uaccess`: the person at the keyboard,
not every user.

**D-96. Jellyfin from RPM Fusion.** It runs as its own user, so it is let into one folder by an
access rule for that user, and systemd shows it the folder read-only on top. The package ships a
sudo rule that lets that user mount and unmount anything without a password; the step switches
those lines off, because nothing here needs them. Someone who already runs the Flatpak keeps it:
both want port 8096.

**D-97. ROCm from EPEL, not from AMD.** The kernel already drives AMD cards, and EPEL 10 packages
ROCm's libraries, so mixing an AMD card with an NVIDIA one needs no AMD repository and no
out-of-tree AMD driver. Untested on a real card, and marked so in the step.

**D-98. The RPM is the only package.** Dennis, 2026-12-24. The targets are Rocky and RHEL, where
an RPM updates with the system and the others do not. Every other format was one more thing to
build, test and explain, and an old AppImage's menu entry hides the RPM's. The code that knows
such an entry stays, to clear it away.

**D-99. The icon is a cog.** Black on the suite's tile, PETRA across it in phosphor green; at 24
pixels and below the word drops out and the hub glows. One script draws every size
(`packaging/icons/make_icons.py`). The letters are Inter's shapes (OFL-1.1), as paths. It replaces
the floppy disk of 0.3.1.

## Version 0.5

**D-100. Where the suite has an app for a job, that app is the one offered.** Dennis, 2026-12-30.
VLC makes way for Phosphor Watch, GNOME Disks and the `drives` command for Phosphor Disk, and
the AppImage of Phosphor for the Phosphor Local AI RPM, as LibreOffice did for Doc-Docs (D-59).
Two programs for one job is a question a newcomer cannot answer. Nothing installed is removed:
the step leaves the list, the program stays on the computer. A saved profile or a command line
that names a step that left gets the app instead and is told (`catalog.RETIRED`).

**D-101. An app is offered only where dnf could install it.** The program reads the copy of the
Phosphor repository's list that dnf keeps under /var/cache/dnf, which any account may read. It
does not ask dnf: as an ordinary account dnf would want the repository's key accepted a second
time, and this program answers no key prompt for anyone. It does not fetch the list itself
either: looking at the computer stays local. The cost is that the copy can be hours old, so the
step says to run 'Update everything'. Apps written but not published are in the catalogue as
`released=False`; they turn available the day the list has them, with no new version here.

**D-102. A Phosphor app is listed once and shown where it belongs.** Its card is under Phosphor
suite; every page it belongs with shows a line for it with the same tick (`Step.shown_in`).
Search results are the same lines. One step, one tick, one place in the run order: a second
card would have been a second step.

**D-103. Not replaced: restore points, and for now the NVIDIA steps.** Dennis asked for
everything the suite does, or will do, to leave the list. Two things stayed, and why:
restore points copy the whole system to another drive and bring it back from a live USB;
Phosphor Rewind undoes an update, puts a settings file back and backs up personal files, and
says itself that it does not bring back a system that no longer starts. They are two nets, and
the page says which is which. Phosphor Drivers is written and not released; taking the NVIDIA
steps out before it is would leave an NVIDIA owner with nothing. They go when it is released
and proven on real cards.

**D-104. The ELRepo driver needs EPEL.** Its packages depend on EPEL's EGL libraries; the step
asked for ELRepo alone and could fail. Found while building Phosphor Drivers.

## Open questions

Things decided "not yet", each waiting on a choice or on testing this program could not
do in its own test container:

1. **Taking room from `/home` on a real computer** (D-82): passes on real LVM in CI,
   not yet from a real live USB on a real system drive. Dennis is trying it in a VM.
2. ~~Pools, removing pools and growing `/` on real LVM.~~ Done in a VM for 0.4
   ([TESTING.md](TESTING.md)).
3. **Restoring on real hardware** (D-46, D-81): both whole-system restores are tested in
   a container on loop devices, not yet from a real live USB onto a real drive, with LVM
   and LUKS volumes.
4. **The name.** Phosphor Petra Installer is 24 characters; stores may cut it after 20.
   Dennis may shorten it to Phosphor Installer (D-86).
5. **Wired Xbox pads on real hardware** (D-79): built and signed on Rocky 10.3's kernel,
   not yet loaded with a pad plugged in.
