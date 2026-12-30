# Every step

This file is generated: `petra-setup docs > docs/STEPS.md`. Edit the step modules in `petra_setup/steps/`, not this file.

Phosphor Petra Installer 0.5.0. Steps run in the order shown. A step marked **non-free** fetches software that is not free software; one marked **patents** is free software implementing formats patented in some countries. Both ask you to accept terms first, and together they make up the Add-ons edition (with what those steps need). A step marked **ERASES DATA** or **CANNOT BE UNDONE** asks you to type a word to confirm, every time, and is never ticked for you, saved in a profile or part of a preset.

Commands that say `"$PETRA_HELPERS"/NAME` run a script shipped with this program in `petra_setup/helpers/NAME`; read it there.

A Phosphor app is listed once, under Phosphor suite, and offered again on the page of every group it belongs with. An app marked **not released yet** is offered by the program only once the Phosphor repository lists it.

Every step is written for Rocky Linux 10 and RHEL 10 with GNOME, and nothing else.

## Start here

A name, updates, and room for kernels.

From the Phosphor suite, offered on this page too: Phosphor Doctor, Phosphor Rewind.

### Name this computer

`hostname` · systemd (LGPL-2.1-or-later), already installed

The live installer leaves the name 'localhost-live' behind. The name shows in your terminal, on your network and in Tailscale, so pick it once, early.

You are asked for: Name (Lower-case letters, digits and hyphens.)

```bash
# Set the name.
sudo hostnamectl set-hostname <hostname>
```

Counts as done when this succeeds:

```bash
[ "$(hostnamectl --static 2>/dev/null)" = @{hostname} ]
```

- Open a new terminal afterwards: the prompt keeps the old name until then.

What this changes for later:

- Other devices that know this computer by its old name (file shares, SSH, bookmarks) need the new one. Tailscale keeps the old name until you rename the machine in its admin console.

### Update everything

`update` · Rocky Linux packages, each under its own free licence · in Add-ons

A driver is built against the kernel that is running. If a newer kernel arrives after the driver, you rebuild; if it arrives first and you restart, the driver is built once, for the kernel you will keep using.

```bash
# Refresh the package lists and install every pending update.
sudo dnf upgrade --refresh -y
```

- If this installs a new kernel, Phosphor Petra Installer holds the driver steps until you restart, and says so.
- After any later kernel update, run `sudo dkms status` before restarting: every module should say `installed` for the new kernel.
- Rocky 10.2 shipped tmux 3.3a-13, where `tmux capture-pane -p` kills the tmux server and every session in it (RHEL-80294). This update fixes it.

### Keep at most three kernels

`kernel-cap` · dnf (GPL-2.0-or-later), already installed

Each kernel and its driver build take space on /. The installer's automatic layout makes / only 70 GiB, and a full system volume is how updates start failing. Three kernels is Rocky's own default; this makes sure it is set.

```bash
# Write the limit into /etc/dnf/dnf.conf.
sudo dnf config-manager --save --setopt=installonly_limit=3
```

Counts as done when this succeeds:

```bash
grep -Eqs '^installonly_limit *= *[23]$' /etc/dnf/dnf.conf
```

What this changes for later:

- Only the newest three kernels are kept: the oldest one you could fall back to is removed at each kernel update.

## Software sources

Every repository beyond Rocky's own. Each is optional and says what it brings.

From the Phosphor suite, offered on this page too: The Phosphor repository.

### EPEL and CRB

`epel` · EPEL and CRB packages are free software, each under its own licence · in Add-ons

EPEL (Extra Packages for Enterprise Linux) is maintained by volunteers and carries thousands of packages Rocky and RHEL leave out: GNOME Tweaks, tray icons, 7-Zip, DKMS, Snap and more. CRB (CodeReady Builder) is the system's own repository of build dependencies, which many EPEL packages need.

```bash
# The plugin that provides `dnf config-manager`.
sudo dnf install -y dnf-plugins-core
# EPEL's release package: from Rocky's own extras repository, or on RHEL from EPEL, with
# its key and signature checked first.
bash "$PETRA_HELPERS"/release-package epel-release \
  https://dl.fedoraproject.org/pub/epel/epel-release-latest-10.noarch.rpm \
  /etc/pki/rpm-gpg/RPM-GPG-KEY-EPEL-10 7D8D15CBFC4E62688591FB2633D98517E37ED158
# Check the signing key the release package installed against the fingerprint recorded
# in Phosphor Petra Installer.
key=/etc/pki/rpm-gpg/RPM-GPG-KEY-EPEL-10
got=$(gpg --show-keys --with-colons "$key" 2>/dev/null | awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}' || true)
want="7D8D15CBFC4E62688591FB2633D98517E37ED158"
if [ -z "$got" ]; then echo "No signing key could be read. Stopping."; exit 1; fi
for f in $got; do
  case " $want " in
    *" $f "*) ;;
    *) echo "The signing key $f is NOT one Phosphor Petra Installer recorded. Stopping: see this step's notes."; exit 1 ;;
  esac
done
echo "Every signing key matches a fingerprint recorded in Phosphor Petra Installer."
# Turn CRB on. EPEL's own tool knows its name on Rocky and on RHEL (where it asks
# subscription-manager).
sudo /usr/bin/crb enable
```

Counts as done when this succeeds:

```bash
rpm -q epel-release >/dev/null 2>&1 && dnf -C repolist --enabled 2>/dev/null | grep -cE '^(crb|codeready-builder|rhui-codeready|ubi-10-.*codeready)' >/dev/null
```

What this changes for later:

- EPEL and CodeReady Builder stay switched on, and `dnf upgrade` updates their packages from then on. EPEL is a community project: right after a Rocky point release (10.3 to 10.4, say) one of its packages can hold an update back for a few days until EPEL rebuilds it.

To undo:

```bash
sudo /usr/bin/crb disable
sudo dnf remove epel-release
```

### RPM Fusion free

`rpmfusion-free` · RPM Fusion free: free software only; some of it patent-encumbered · in Add-ons

Some free software implements formats covered by patents in some countries (H.264, HEVC, AAC and more), so Red Hat and Rocky leave it out. RPM Fusion carries it. Enabling the repository installs nothing by itself: the codec steps say what they take from it.

Needs first: EPEL and CRB.

```bash
# RPM Fusion's release package: from Rocky's own extras repository, or on RHEL from RPM
# Fusion, with its key and signature checked first.
bash "$PETRA_HELPERS"/release-package rpmfusion-free-release \
  https://mirrors.rpmfusion.org/free/el/rpmfusion-free-release-10.noarch.rpm \
  /etc/pki/rpm-gpg/RPM-GPG-KEY-rpmfusion-free-el-10 5FC4AE73FC2B08B9DFE7EB990C8489D8DB85DDD7
# Check the signing key the release package installed against the fingerprint recorded
# in Phosphor Petra Installer.
key=/etc/pki/rpm-gpg/RPM-GPG-KEY-rpmfusion-free-el-10
got=$(gpg --show-keys --with-colons "$key" 2>/dev/null | awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}' || true)
want="5FC4AE73FC2B08B9DFE7EB990C8489D8DB85DDD7"
if [ -z "$got" ]; then echo "No signing key could be read. Stopping."; exit 1; fi
for f in $got; do
  case " $want " in
    *" $f "*) ;;
    *) echo "The signing key $f is NOT one Phosphor Petra Installer recorded. Stopping: see this step's notes."; exit 1 ;;
  esac
done
echo "Every signing key matches a fingerprint recorded in Phosphor Petra Installer."
```

Counts as done when this succeeds:

```bash
rpm -q rpmfusion-free-release >/dev/null 2>&1
```

- RPM Fusion for Enterprise Linux builds against EPEL, so EPEL comes first.

What this changes for later:

- RPM Fusion stays switched on and its packages update with the rest. Right after a Rocky point release its builds can lag a few days, and `dnf upgrade` may report a dependency problem until they catch up.

To undo:

```bash
sudo dnf remove rpmfusion-free-release
```

### RPM Fusion nonfree

`rpmfusion-nonfree` · RPM Fusion nonfree: each package under its own, non-free, terms · in Add-ons

Some software may be shared but not changed or studied. RPM Fusion keeps it apart from the free repository so you choose it knowingly. Rocky does not carry this release package, so Phosphor Petra Installer fetches it from RPM Fusion and checks its signature against the key recorded here before installing it.

Needs first: RPM Fusion free.

```bash
# RPM Fusion nonfree's release package, from RPM Fusion: the key inside it must match
# the fingerprint recorded here, and must have signed it.
bash "$PETRA_HELPERS"/release-package rpmfusion-nonfree-release \
  https://mirrors.rpmfusion.org/nonfree/el/rpmfusion-nonfree-release-10.noarch.rpm \
  /etc/pki/rpm-gpg/RPM-GPG-KEY-rpmfusion-nonfree-el-10 06DEE60AC32C1F081BD547DBF447105D1BC7B804
# Check the signing key the release package installed against the fingerprint recorded
# in Phosphor Petra Installer.
key=/etc/pki/rpm-gpg/RPM-GPG-KEY-rpmfusion-nonfree-el-10
got=$(gpg --show-keys --with-colons "$key" 2>/dev/null | awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}' || true)
want="06DEE60AC32C1F081BD547DBF447105D1BC7B804"
if [ -z "$got" ]; then echo "No signing key could be read. Stopping."; exit 1; fi
for f in $got; do
  case " $want " in
    *" $f "*) ;;
    *) echo "The signing key $f is NOT one Phosphor Petra Installer recorded. Stopping: see this step's notes."; exit 1 ;;
  esac
done
echo "Every signing key matches a fingerprint recorded in Phosphor Petra Installer."
```

Counts as done when this succeeds:

```bash
rpm -q rpmfusion-nonfree-release >/dev/null 2>&1
```

What this changes for later:

- RPM Fusion nonfree stays switched on and updates with the rest.

To undo:

```bash
sudo dnf remove rpmfusion-nonfree-release
```

### RPM Fusion tainted

`rpmfusion-tainted` · RPM Fusion free tainted: free software whose use is restricted in some countries · in Add-ons

'Tainted' holds software whose legality depends on where you live, chiefly libdvdcss, which reads the copy protection on commercial DVDs. RPM Fusion carries the release package for it.

Needs first: RPM Fusion free.

```bash
# The tainted repository's release package.
sudo dnf install -y rpmfusion-free-release-tainted
```

Counts as done when this succeeds:

```bash
rpm -q rpmfusion-free-release-tainted >/dev/null 2>&1
```

- RPM Fusion also has a nonfree tainted repository. On Enterprise Linux 10 it holds only firmware for TV tuner cards, so it is not set up here: `sudo dnf install rpmfusion-nonfree-release-tainted` if you need it.

What this changes for later:

- RPM Fusion tainted stays switched on and updates with the rest.

To undo:

```bash
sudo dnf remove rpmfusion-free-release-tainted
```

### ELRepo

`elrepo` · ELRepo: free software, mostly GPL-2.0 drivers · in Add-ons

ELRepo builds kernel drivers (kmod packages) for Enterprise Linux, each one signed so it loads with Secure Boot once ELRepo's key is enrolled. Enable it when a device does not work out of the box; `lspci -nn` and elrepo.org's device-ID search tell you which kmod a device needs.

```bash
# ELRepo's release package: from Rocky's own extras repository, or on RHEL from ELRepo,
# with its key and signature checked first.
bash "$PETRA_HELPERS"/release-package elrepo-release \
  https://www.elrepo.org/elrepo-release-10.el10.elrepo.noarch.rpm \
  /etc/pki/rpm-gpg/RPM-GPG-KEY-v2-elrepo.org B8A755874DA240C9DAC4E71551600989EAA31D4A
# Check the signing key the release package installed against the fingerprint recorded
# in Phosphor Petra Installer.
key=/etc/pki/rpm-gpg/RPM-GPG-KEY-v2-elrepo.org
got=$(gpg --show-keys --with-colons "$key" 2>/dev/null | awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}' || true)
want="B8A755874DA240C9DAC4E71551600989EAA31D4A"
if [ -z "$got" ]; then echo "No signing key could be read. Stopping."; exit 1; fi
for f in $got; do
  case " $want " in
    *" $f "*) ;;
    *) echo "The signing key $f is NOT one Phosphor Petra Installer recorded. Stopping: see this step's notes."; exit 1 ;;
  esac
done
echo "Every signing key matches a fingerprint recorded in Phosphor Petra Installer."
```

Counts as done when this succeeds:

```bash
rpm -q elrepo-release >/dev/null 2>&1
```

- Only ELRepo's main repository is turned on. Its kernel repository (newer mainline kernels) stays off: those kernels have no NVIDIA packages, no Rocky support, and are not what this tool sets up.
- ELRepo also builds a Secure Boot-signed NVIDIA driver (kmod-nvidia). Phosphor Petra Installer uses NVIDIA's own repository instead; see docs/DECISIONS.md.

What this changes for later:

- ELRepo stays switched on. Its driver packages are built for each Rocky point release; right after a new one, a driver from ELRepo can wait a few days for its rebuild.

To undo:

```bash
sudo dnf remove elrepo-release
```

### Flathub, for your user

`flathub` · Flatpak is LGPL-2.1-or-later. Flathub is a catalogue holding both free and non-free apps · in Add-ons

Flatpak apps installed system-wide live on /, which the installer makes small. Installed for your user they live in /home. Phosphor Petra Installer uses the user scope for every Flatpak, so there is exactly one place to look.

```bash
# Install Flatpak if it is missing (Rocky Workstation has it).
command -v flatpak >/dev/null || sudo dnf install -y flatpak
# Add Flathub for your user.
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
```

Counts as done when this succeeds:

```bash
flatpak remotes --user --columns=name 2>/dev/null | grep -cx flathub >/dev/null
```

- If Flathub also exists system-wide, plain `flatpak` commands stop with 'No remote chosen ... exists in multiple installations'. Name the scope every time: `--user` or `--system`.
- A Flatpak finds its extensions (the NVIDIA libraries, say) only in its own scope. Mixing scopes is how an app ends up without the graphics card.
- GNOME Software shows these apps too, and updates them with everything else.

What this changes for later:

- Flathub is added for your user. Apps from it update with `flatpak update` or GNOME Software, not with dnf.

To undo:

```bash
flatpak remote-delete --user flathub
```

### Snap

`snap` · snapd is GPL-3.0-only. The Snap Store is a service run by Canonical; its server is not open source

A few apps ship only as snaps. EPEL packages snapd for Enterprise Linux, with an SELinux policy for it. Flathub covers almost everything else, so this is off unless you need it.

Needs first: EPEL and CRB.

```bash
# Install snapd and its SELinux policy (EPEL).
sudo dnf install -y snapd
# Start snapd when something asks for it, now and at every boot.
sudo systemctl enable --now snapd.socket
# Make /snap point where Rocky keeps snaps, for 'classic' snaps that expect it.
[ -e /snap ] || sudo ln -s /var/lib/snapd/snap /snap
```

Counts as done when this succeeds:

```bash
rpm -q snapd >/dev/null 2>&1 && systemctl is-enabled --quiet snapd.socket
```

- Log out and back in once: the snap commands and app icons join your session at the next login.
- On Ubuntu, AppArmor confines snaps. Rocky uses SELinux, so a snap here is held by snapd's own sandbox and SELinux, which is looser. Prefer the Flatpak or the RPM of an app when there is one.
- Snaps update themselves, four times a day by default.
- Try it: `snap install hello-world`, then `hello-world`.

What this changes for later:

- snapd runs all the time and updates snaps by itself in the background.

To undo:

```bash
sudo dnf remove snapd
sudo rm -f /snap
```

## Storage

See, mount, format and combine drives. The system drive is never offered for erasing. Drive health and cleanup are Phosphor Disk's.

From the Phosphor suite, offered on this page too: Phosphor Disk, Phosphor Files, Phosphor Burn, Phosphor Lin2Win.

### Mount a drive that has files on it

`mount-drive` · util-linux (GPL-2.0-or-later), ntfs-3g (GPL-2.0-or-later)

Names like /dev/sdc are handed out afresh at every boot and really do move. A UUID names the filesystem itself. `nofail` stops a missing drive from dropping the boot into emergency mode, and `x-gvfs-show` makes GNOME Files list a drive that lives under /mnt, which it otherwise hides. Windows (NTFS and exFAT) drives are mounted with you as their owner, since they have no Linux permissions of their own.

Needs first: EPEL and CRB.

You are asked for: Drive (Only filesystems that are not mounted, not already in /etc/fstab, and not on the system drive are listed.), Mount at (A folder under /mnt.), Name in Files (Optional. Letters, digits, - _ and . only.)

```bash
# A Windows NTFS drive needs ntfs-3g (from EPEL); anything else needs nothing.
fs=$(lsblk -no FSTYPE /dev/disk/by-uuid/<uuid>)
if [ "$fs" = ntfs ]; then
  rpm -q ntfs-3g >/dev/null 2>&1 || sudo dnf install -y ntfs-3g
fi
# Test the new /etc/fstab line by itself, keep a copy of fstab, add the line, check the
# whole file still parses (or put the copy back), and mount it.
sudo bash "$PETRA_HELPERS"/petra-disk mount <uuid> <mountpoint> <name>
```

Counts as done when this succeeds:

```bash
findmnt -n @{mountpoint} >/dev/null 2>&1
```

- A wrong line in /etc/fstab without `nofail` stops the boot at 'Cannot open access to console, the root account is locked'. The fix is from the live USB: mount the system volume and correct the line (docs/STORAGE.md).
- This step never formats, partitions or resizes.
- The UUID is read by Phosphor Petra Installer and written out in full. Building the line with `$(blkid ...)` writes an empty UUID if blkid prints nothing.
- `findmnt A B` does not check two mounts: it looks for device A mounted at B, and prints nothing. Check one path at a time, or use `mountpoint <path>`.

What this changes for later:

- The drive is mounted at every start from now on. If it is unplugged the computer still starts; the folder is simply empty until it is back.

To undo:

```bash
Use 'Stop mounting a drive'.
```

### Stop mounting a drive

`unmount-drive` · util-linux (GPL-2.0-or-later), already installed

Before a drive is unplugged for good, reformatted or given away, the system has to stop expecting it. This unmounts it, removes its line from /etc/fstab (keeping a copy), and removes the empty folder it was mounted on. Nothing on the drive itself changes.

You are asked for: Drive (Only drives set to mount at boot are listed; the system's own (/, /boot, /home and the like) never are.)

```bash
# Unmount it (or say which programs are still using it), remove its /etc/fstab line with
# a copy kept, and remove the empty folder.
sudo bash "$PETRA_HELPERS"/petra-disk forget <mountpoint>
```

- If a program still has a file open on the drive, nothing is changed and the program is named. Close it and run this again.
- The copy of fstab is /etc/fstab.petra-setup.bak.

What this changes for later:

- Anything that keeps files on that drive (restore points, a Jellyfin library, a Steam library) stops finding them until it is mounted again. Restore points kept there are skipped, never written elsewhere.

To undo:

```bash
Use 'Mount a drive that has files on it'.
```

### Format a drive

`format-drive` · util-linux, parted, xfsprogs, e2fsprogs, exfatprogs (GPL-2.0 and later) · **ERASES DATA**

A new or reused drive needs a partition table and a filesystem before it can hold files. This makes one partition across the whole drive, formats it, mounts it permanently by UUID, shows it in Files, and makes you its owner so you can write to it without sudo.

You are asked for: Drive to erase (The system drive is never listed, nor any drive with something mounted or in use.), Filesystem, Label (Up to 11 letters, digits, - and _.), Mount at (A folder under /mnt.), Type ERASE to confirm (Everything on the drive is erased: every file, every partition. There is no undo, and file-recovery tools will not bring it back.)

```bash
# exFAT needs exfatprogs; XFS and ext4 tools are always installed.
fs=<fs>
if [ "$fs" = exfat ]; then
  rpm -q exfatprogs >/dev/null 2>&1 || sudo dnf install -y exfatprogs
fi
# Look at the drive once more, right before erasing it. Stop if it holds the system, or
# if anything on it is mounted, swap, or part of a pool.
sudo bash "$PETRA_HELPERS"/petra-disk check <disk>
# Erase every signature on it, write a new GPT partition table with one partition across
# the whole drive, and make the filesystem.
sudo bash "$PETRA_HELPERS"/petra-disk format <disk> <fs> <label>
# Mount the new filesystem at every boot, by UUID, and make you its owner.
sudo bash "$PETRA_HELPERS"/petra-disk mount-disk <disk> <mountpoint> <label>
```

- Everything on the drive is erased: every file, every partition. There is no undo, and file-recovery tools will not bring it back.
- Check the model and serial number shown against the label on the drive.
- exFAT is for a drive that also goes to Windows or a Mac. It has no Linux permissions, no SELinux labels, and cannot hold restore points.
- XFS cannot be shrunk later; ext4 can, from the live USB.

What this changes for later:

- It is mounted at every start from now on, and owned by you.

To undo:

```bash
Nothing brings the old contents back. To stop using the drive: 'Stop mounting a drive'.
```

### Combine drives into one

`create-pool` · lvm2 (GPL-2.0-only), already installed · **ERASES DATA**

Several drives under one folder are easier to fill than several folders. LVM is how Rocky itself joins disks; nothing extra is installed. Spanned and striped pools add the drives' sizes together, and losing any one drive loses everything in the pool. A mirror keeps the same data on two drives and survives either one failing, at the cost of half the space.

You are asked for: Drives to erase and combine (Pick two or more. The system drive is never listed.), Layout, Pool name (Lower-case letters, digits and _.), Filesystem, Mount at (A folder under /mnt.), Type ERASE to confirm (Everything on the drive is erased: every file, every partition. There is no undo, and file-recovery tools will not bring it back. This applies to every drive picked.)

```bash
# Look at every drive once more, right before erasing. Stop at the first that holds the
# system or has anything mounted or in use.
for d in <disks>; do
  sudo bash "$PETRA_HELPERS"/petra-disk check "$d"
done
# Give each drive one LVM partition, join them into a volume group, make one volume
# across all of it in the chosen layout, and make the filesystem.
sudo bash "$PETRA_HELPERS"/petra-disk pool-create <name> <layout> <fs> <disks>
# Mount the pool at every boot, by UUID, and make you its owner.
sudo bash "$PETRA_HELPERS"/petra-disk mount-pool <name> <mountpoint> <name>
```

- Everything on the drive is erased: every file, every partition. There is no undo, and file-recovery tools will not bring it back.
- A pool is not a backup. Even a mirror protects against a drive dying, not against a deleted file, a bad update or a burglar.
- Use drives of similar size and speed: a stripe runs at the pace of the slowest, a mirror is the size of the smallest.
- `sudo lvs -a -o name,copy_percent,devices` shows a mirror's health.

What this changes for later:

- In a spanned or striped pool, one failed drive loses everything in the pool. Only a mirror survives a failed drive. The pool is mounted at every start.

To undo:

```bash
Use 'Take apart a storage pool' (it erases the pool).
```

### Take apart a storage pool

`remove-pool` · lvm2 (GPL-2.0-only), already installed · **ERASES DATA**

To reuse the drives of a pool one by one, the pool has to go first. This removes its /etc/fstab line, its volumes, the volume group and the LVM labels, so each drive shows as blank again.

You are asked for: Pool (Only pools that are not mounted and do not hold the system are listed.), Type ERASE to confirm (Every file in the pool is erased.)

```bash
# Check again that nothing in it is mounted or holds the system, drop its /etc/fstab
# lines (keeping a copy), then remove volumes, group and labels.
sudo bash "$PETRA_HELPERS"/petra-disk pool-remove <vg>
```

- Unmount it first with 'Stop mounting a drive' if it is mounted.

### Give the system volume more room

`grow-root` · lvm2 (GPL-2.0-only), xfsprogs, e2fsprogs, already installed · **CANNOT BE UNDONE**

The installer's automatic layout makes / only 70 GiB. If the volume group that holds / has unused space, / can grow into it while the computer runs: LVM extends the volume and the filesystem grows to match. This is the only step that changes the system drive, and it adds space; it never moves or removes anything.

You are asked for: How much to add (A size such as 50G, or 'all' for every bit of free space.), Type GROW to confirm (XFS can grow but never shrink. Space given to / cannot be taken back without reinstalling.)

```bash
# Find the volume holding /, check its volume group has the space, take a copy of the
# LVM layout, then grow the volume and its filesystem together.
sudo bash "$PETRA_HELPERS"/petra-disk grow-root <size>
```

- SERIOUS: this changes the drive the computer starts from. A power cut in the middle is unlikely to hurt (LVM and XFS both write in steps that survive one), but have a backup of anything you cannot lose before you start.
- XFS cannot shrink. Whatever you add to / stays with /.
- This never adds another drive to the system volume: if that drive died, the system would die with it (docs/STORAGE.md).
- With no free space next to /, use 'Take room from /home for /', which finishes from the live USB.
- LVM keeps a copy of the layout before every change in /etc/lvm/archive.

What this changes for later:

- / can never be made smaller again (XFS does not shrink), and the space it takes is no longer free for other volumes.

### Take room from /home for /

`home-to-root` · petra-home-move (GPL-3.0-or-later, part of Phosphor Petra Installer); rsync, lvm2, xfsprogs, already installed

The installer's automatic layout gives / 70 GiB and everything else to /home, and once drivers, kernels and system apps fill /, there is nowhere to grow. XFS cannot shrink, so /home has to be removed and made again, smaller, and that cannot happen while you are logged in. This step does the half that can happen now: it copies /home to another drive and leaves a plan and a script beside the copy. The other half runs from the Rocky live USB: it copies again with nothing running, checks the copy file by file, asks you to type MOVE, then removes /home, grows /, makes a new /home with the rest and copies everything back.

> **Not yet tested on a real computer.** the whole move passes on real LVM volumes in automated tests, but has not yet run from a real live USB on a real system drive. Try it on a virtual machine or a spare computer first, and keep another backup of /home.

You are asked for: Copy /home to (A mounted drive that is not the system drive, with room for everything in /home.), New size of / (The total size / should have afterwards, in whole GiB, such as 150G. The rest goes to /home.)

```bash
# Check / and /home are volumes in one group with room to move, and that the copy drive
# is not part of it; copy /home there; write the plan and a copy of the script beside
# it. Nothing on the system drive changes.
sudo bash "$PETRA_HELPERS"/petra-home-move prepare <dest> <root_size>
```

Counts as done when this succeeds:

```bash
grep -q '^finished=' /etc/petra-home-move.conf 2>/dev/null
```

- SERIOUS: the live-USB half deletes /home. It does so only after the copy has been checked against /home file by file and you type MOVE, and it never deletes the copy, but have a second backup of anything you cannot lose.
- Run this step again just before restarting into the live USB: it only copies what changed.
- Then, from the live USB: open the copy drive in Files, and in a terminal run the two commands this step prints (the first is a dry run that changes nothing).
- If the power goes in the middle, run `finish` again: it reads from LVM where it got to and carries on.
- With an encrypted system drive, unlock it in Files on the live USB first.
- Better next time: in the installer choose Custom and give / 150 to 250 GiB.

What this changes for later:

- After the live-USB half, /home is smaller for good. Keep the copy on the other drive until you have restarted and checked your files.

## Undo and restore

Two different nets. Phosphor Rewind undoes one update and backs up your files. Restore points bring back a whole system that no longer starts.

From the Phosphor suite, offered on this page too: Phosphor Rewind.

### Restore points

`restore-points` · petra-restore-point (GPL-3.0-or-later, part of Phosphor Petra Installer); rsync (GPL-3.0-or-later), already installed

Timeshift is not available for Rocky 10, so Phosphor Petra Installer carries its own: rsync copies the system to another drive every day, and every file that did not change is a hard link to the copy before, so a restore point costs only what changed. Single files come back from the 'Your restore points' page; a whole system comes back from the live USB with one command.

You are asked for: Keep them on (A mounted drive that is not the system drive, with XFS, ext4 or Btrfs. They live in a root-only folder there.), How many to keep (The newest automatic ones are kept; older ones are removed. Ones you take by hand stay until you remove them.), Include

```bash
# Install the restore-point tool (a shell script you can read).
sudo install -m 755 "$PETRA_HELPERS"/petra-restore-point /usr/local/sbin/petra-restore-point
# Check the drive can hold restore points (owners, permissions, SELinux labels and hard
# links all survive on it) and write the settings.
sudo /usr/local/sbin/petra-restore-point configure <dest> <keep> <home>
# Take one automatically every day; a missed day is caught up at the next start.
sudo install -m 644 "$PETRA_HELPERS"/petra-restore-point.service "$PETRA_HELPERS"/petra-restore-point.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now petra-restore-point.timer
# Take the first one now. It copies the whole system once, so it is the slow one; later
# ones copy only what changed.
sudo /usr/local/sbin/petra-restore-point create 'First restore point'
```

Counts as done when this succeeds:

```bash
test -x /usr/local/sbin/petra-restore-point && test -e /etc/petra-restore-point.conf && systemctl is-enabled --quiet petra-restore-point.timer 2>/dev/null
```

- A restore point is not a backup of your files, even with 'everyone's personal files' picked: it lives in this computer, and a fire or a thief takes both. Keep a backup somewhere else as well.
- By default /home is left out, as Timeshift does: going back to Tuesday's system should not take Wednesday's documents with it.
- The folder on the drive is readable by root only. It holds a copy of /etc/shadow, among others.
- To go back a whole system: docs/RESTORE-POINTS.md, from the live USB.
- See them: 'Your restore points' in the window, or `petra-setup restore-points`.

What this changes for later:

- A restore point is taken every day and before each run, and the oldest automatic ones are deleted to keep the number you chose.
- The drive must stay connected and mounted. While it is not, restore points are skipped. Stopping its mount later stops them too.
- They are not a backup: a fire or a thief takes both drives.

To undo:

```bash
sudo systemctl disable --now petra-restore-point.timer
sudo rm /etc/systemd/system/petra-restore-point.* /etc/petra-restore-point.conf /usr/local/sbin/petra-restore-point
The restore points themselves stay on the drive until you delete them.
```

### Take a restore point now

`restore-point-now` · petra-restore-point (GPL-3.0-or-later)

The daily one may be most of a day old. Phosphor Petra Installer takes one before every run once restore points are set up; this is the same thing on demand.

Needs first: Restore points.

```bash
# Take a restore point. Only what changed since the last one is copied.
sudo /usr/local/sbin/petra-restore-point create 'Taken by hand'
```

## Graphics

Drivers for NVIDIA, compute on AMD, and hardware video decoding.

From the Phosphor suite, offered on this page too: Phosphor Drivers.

### What drivers need to build

`build-tools` · GPL-2.0 (kernel headers, DKMS, git), GPL-3.0-or-later (gcc, make) · in Add-ons

NVIDIA's driver and the Xbox controller driver are compiled on this computer. `kernel-devel-matched` always pulls the headers for the exact kernel installed, which is what a build that fails on a mismatch needs.

Needs first: EPEL and CRB.

```bash
# Install them.
sudo dnf install -y kernel-devel-matched kernel-headers dkms gcc make git
```

Counts as done when this succeeds:

```bash
rpm -q kernel-devel-matched kernel-headers dkms gcc make git >/dev/null 2>&1
```

What this changes for later:

- Each new kernel brings its headers with it from now on, so drivers can rebuild. That is about 70 MB a kernel.

### NVIDIA driver

`nvidia-driver` · NVIDIA Software License (user-space libraries); MIT/GPL-2.0 (kernel modules) · **non-free** · in Add-ons

Rocky starts on nouveau, which cannot drive a current card properly: no CUDA, no NVENC, poor Wayland. NVIDIA's repository for Enterprise Linux 10 installs the driver as ordinary packages and DKMS rebuilds it for each kernel.

Terms: <https://www.nvidia.com/en-us/drivers/nvidia-license/>

Cannot be installed alongside: NVIDIA driver, Secure Boot-ready (ELRepo).

Needs first: EPEL and CRB, What drivers need to build.

```bash
# Fetch the publisher's signing key, refuse it unless every key in it matches a
# fingerprint recorded in Phosphor Petra Installer, then trust it.
key=$(mktemp)
trap 'rm -f "$key"' EXIT
curl -fsSL -o "$key" https://developer.download.nvidia.com/compute/cuda/repos/rhel10/x86_64/CDF6BA43.pub
got=$(gpg --show-keys --with-colons "$key" 2>/dev/null | awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}' || true)
want="327FC5D76A76DC2099AEF71F7ABC4241CDF6BA43"
if [ -z "$got" ]; then echo "No signing key could be read. Stopping."; exit 1; fi
for f in $got; do
  case " $want " in
    *" $f "*) ;;
    *) echo "The signing key $f is NOT one Phosphor Petra Installer recorded. Stopping: see this step's notes."; exit 1 ;;
  esac
done
echo "Every signing key matches a fingerprint recorded in Phosphor Petra Installer."
sudo rpm --import "$key"
# Write NVIDIA's repository file, with signature checking on.
sudo tee /etc/yum.repos.d/cuda-rhel10.repo >/dev/null <<'REPO'
[cuda-rhel10-x86_64]
name=cuda-rhel10-x86_64
baseurl=https://developer.download.nvidia.com/compute/cuda/repos/rhel10/x86_64
enabled=1
gpgcheck=1
gpgkey=https://developer.download.nvidia.com/compute/cuda/repos/rhel10/x86_64/CDF6BA43.pub
REPO
# Install the driver. About 380 MB; DKMS builds the kernel module at the end.
sudo dnf install -y nvidia-open
# Confirm the module was built for the running kernel; build it if not.
sudo dkms status | grep -E '^nvidia/.*: installed' || sudo dkms autoinstall
```

Counts as done when this succeeds:

```bash
rpm -q nvidia-open >/dev/null 2>&1
```

- On Enterprise Linux 10 the driver is plain packages. Guides that say `dnf module install nvidia-driver:...` are for versions 8 and 9: do not mix them.
- The open kernel modules cover GeForce GTX 16 / RTX 20 series and newer. Older cards need NVIDIA's 580 legacy branch, which this step does not set up.
- `nvidia-smi` saying it cannot talk to the driver before the restart is normal: nouveau still holds the card until then.
- After the restart, `nvidia-smi` should list every card, `lsmod | grep nouveau` should print nothing, and /sys/module/nvidia_drm/parameters/modeset should read Y. If nouveau is still loaded: `sudo dracut --force`, then restart.
- A card that is seated but has no power cable does not appear at all, in `lspci` or anywhere else. That is not a driver problem.
- If the key check fails, NVIDIA may have rotated its key. Do not bypass it: compare against NVIDIA's documentation and update KEYS in stepkit.py.
- With Secure Boot on, use 'NVIDIA driver, Secure Boot-ready (ELRepo)' instead: this one is compiled here and is not signed.

What this changes for later:

- Every kernel update rebuilds the driver (DKMS). If a rebuild ever fails, the next start falls back to a basic display; the step's notes say how to fix it.
- From now on NVIDIA can deliver updates to this computer through `dnf upgrade`, checked against the signing key recorded in Phosphor Petra Installer.
- Switching to the ELRepo route later means removing this one first.

To undo:

```bash
sudo dnf remove 'nvidia*' 'kmod-nvidia*' 'libnvidia*'
sudo rm /etc/yum.repos.d/cuda-rhel10.repo
```

### NVIDIA driver, Secure Boot-ready (ELRepo)

`nvidia-elrepo` · NVIDIA Software License (libraries); MIT/GPL-2.0 (kernel modules); packaged by ELRepo · **non-free** · in Add-ons

A driver compiled on this computer is not signed, so with Secure Boot on the firmware refuses to load it. ELRepo builds NVIDIA's open kernel modules for Enterprise Linux 10 and signs them with its own key. Enrol that key once (a blue screen at the next restart asks for a code this step prints) and the driver loads with Secure Boot left on. Nothing is compiled here, so kernel updates need no rebuild. The trade-off: ELRepo's driver version follows ELRepo, usually a little behind NVIDIA's own repository.

Terms: <https://www.nvidia.com/en-us/drivers/nvidia-license/>

Cannot be installed alongside: NVIDIA driver.

Needs first: EPEL and CRB, ELRepo.

```bash
# Install ELRepo's signed open kernel modules and NVIDIA's libraries. ELRepo's package
# also keeps nouveau from loading.
sudo dnf install -y kmod-nvidia-open nvidia-x11-drv
# Check ELRepo's Secure Boot certificate against the SHA-256 recorded in Petra Setup.
echo "8614be58462864707824d63818f07c4d2007572aeca877faf3d92275c1440b89  /etc/pki/elrepo/SECURE-BOOT-KEY-elrepo.org.der" | sha256sum -c --quiet \
  || { echo "ELRepo's Secure Boot certificate is NOT the one Phosphor Petra Installer recorded. Stopping."; exit 1; }
# If Secure Boot is on, ask the firmware to trust ELRepo's signing key at the next
# restart, with a one-time code printed here. Otherwise nothing.
der=/etc/pki/elrepo/SECURE-BOOT-KEY-elrepo.org.der
sb=$(sudo mokutil --sb-state 2>&1 || true)
state=$(sudo mokutil --test-key "$der" 2>&1 || true)
if ! grep -q "SecureBoot enabled" <<< "$sb"; then
  echo "Secure Boot is off, so there is no key to enrol now."
elif grep -qE "already enrolled|already in db" <<< "$state"; then
  echo "The firmware already trusts ELRepo's key."
elif grep -q "already in the enrollment request" <<< "$state"; then
  if [ -s "$PETRA_WORK/mok.code" ]; then
    echo "ELRepo's key is already waiting for the next restart. The code is still: $(cat "$PETRA_WORK/mok.code")"
  else
    echo "ELRepo's key is already waiting for the next restart. Use the code you were given when it was requested. Lost it? In a terminal, sudo mokutil --list-new shows every key waiting, sudo mokutil --revoke-import cancels them all, and sudo mokutil --import FILE asks you to choose a new code for each one again."
  fi
elif grep -q "is not enrolled" <<< "$state"; then
  code=$(shuf -i 10000000-99999999 -n 1)
  sudo mokutil --generate-hash="$code" | tee "$PETRA_WORK/mok.hash" >/dev/null \
    && sudo mokutil --import "$der" --hash-file "$PETRA_WORK/mok.hash" \
    || { echo "The enrolment could not be prepared. In a terminal, run: sudo mokutil --import $der"; exit 1; }
  if [ -s "$PETRA_WORK/mok.code" ]; then
    echo "This code REPLACES the one printed earlier in this run, which no longer works."
  fi
  printf "%s\n" "$code" > "$PETRA_WORK/mok.code"
  echo
  echo "    WRITE THIS DOWN:  $code"
  echo
  echo "At the next restart a blue screen (MOK manager) appears. Choose Enroll MOK, Continue, Yes, type the code above, then Reboot."
else
  echo "mokutil says: $state"
  echo "ELRepo's key cannot be enrolled, so its modules will not load with Secure Boot on. Stopping."
  exit 1
fi
```

Counts as done when this succeeds:

```bash
rpm -q kmod-nvidia-open nvidia-x11-drv >/dev/null 2>&1
```

- Write the code down before restarting. The blue screen waits about ten seconds; if you miss it, run `sudo mokutil --import /etc/pki/elrepo/SECURE-BOOT-KEY-elrepo.org.der` in a terminal and restart again.
- Enrolling a key means the firmware trusts anything ELRepo signs. ELRepo is a long-standing Enterprise Linux project, and its packages arrive signed through Rocky's own extras repository.
- ELRepo also has the 580 legacy driver for cards older than GTX 16 / RTX 20: `sudo dnf install kmod-nvidia-580xx nvidia-x11-drv-580xx` instead.
- If you turn Secure Boot on later: `sudo mokutil --import /etc/pki/elrepo/SECURE-BOOT-KEY-elrepo.org.der`, restart, and enrol it.
- After the restart, `nvidia-smi` should list every card and `mokutil --test-key /etc/pki/elrepo/SECURE-BOOT-KEY-elrepo.org.der` should say it is enrolled.

What this changes for later:

- The firmware trusts ELRepo's signing key from now on (`mokutil --delete` removes it).
- After a Rocky point release, the driver waits for ELRepo's rebuild; until then the computer can start on a basic display.
- Switching to NVIDIA's own repository later means removing this one first.

To undo:

```bash
sudo dnf remove kmod-nvidia-open nvidia-x11-drv nvidia-x11-drv-libs
```

### Video decoding on NVIDIA

`nvidia-video` · MIT

Firefox and most players ask for hardware decoding through VA-API, which NVIDIA's driver does not speak by itself. This small translator (EPEL) passes VA-API calls to the card's decoder, so a 4K video does not keep the processor busy.

Needs first: EPEL and CRB, NVIDIA driver or NVIDIA driver, Secure Boot-ready (ELRepo).

```bash
# Install the translator and `vainfo`, which shows what the card can decode.
sudo dnf install -y libva-nvidia-driver libva-utils
```

Counts as done when this succeeds:

```bash
rpm -q libva-nvidia-driver >/dev/null 2>&1
```

- Check it: `NVD_BACKEND=direct vainfo` lists H.264, HEVC and AV1 profiles.
- Firefox needs media.ffmpeg.vaapi.enabled set to true in about:config.

To undo:

```bash
sudo dnf remove libva-nvidia-driver
```

### Video decoding on Intel

`intel-video` · MIT and BSD-3-Clause; patent-encumbered formats · **patents** · in Add-ons

Rocky's Intel video driver leaves out the patented formats. Intel's own media driver, from RPM Fusion nonfree, decodes and encodes them on the graphics chip, which saves battery and keeps fans quiet.

Terms: <https://rpmfusion.org/FAQ#Free_repository>

Needs first: RPM Fusion nonfree.

```bash
# Install Intel's media driver and `vainfo`.
sudo dnf install -y intel-media-driver libva-utils
```

Counts as done when this succeeds:

```bash
rpm -q intel-media-driver >/dev/null 2>&1
```

- Check it: `vainfo` lists the formats the chip decodes.
- Intel graphics before Broadwell (2014) use the older i965 driver instead.

To undo:

```bash
sudo dnf remove intel-media-driver
```

### AMD card for AI and compute (ROCm)

`amd-compute` · MIT and University of Illinois/NCSA (ROCm)

The kernel already drives AMD cards. What a language model or Blender needs on top is ROCm, AMD's answer to CUDA. EPEL packages it for Enterprise Linux 10, so no repository of AMD's is added and the kernel's own driver stays. It does not touch an NVIDIA driver: each program picks the card it uses.

> **Not yet tested on a real computer.** the packages install on Rocky 10.3, but no AMD card has been in the computer yet. `rocminfo` and a real model are the test.

Needs first: EPEL and CRB.

```bash
# Install ROCm's HIP runtime and the tools that show the card (EPEL).
sudo dnf install -y rocm-hip rocminfo rocm-smi
# Show which cards ROCm can use.
rocminfo 2>/dev/null | grep -E 'Marketing Name|gfx' || echo "rocminfo sees no card yet. Restart, then run rocminfo."
```

Counts as done when this succeeds:

```bash
rpm -q rocm-hip rocminfo rocm-smi >/dev/null 2>&1
```

- AMD supports ROCm on a short list of cards; many others work. `rocminfo` naming a gfx version is a good sign.
- With NVIDIA and AMD together: llama.cpp built for CUDA uses the NVIDIA card, built for ROCm the AMD one, and its Vulkan build can use both.

To undo:

```bash
sudo dnf remove rocm-hip rocminfo rocm-smi
```

## Codecs and media

Play every common format and DVDs you own, with Phosphor's player and editors.

From the Phosphor suite, offered on this page too: Phosphor Watch, Phosphor Convert, Phosphor Film, Phosphor Photo, Phosphor Mic, Phosphor React, Phosphor Burn.

### Every common audio and video format

`codecs` · GPL-2.0-or-later and LGPL-2.1-or-later; patent-encumbered formats · **patents** · in Add-ons

Rocky leaves out the codecs for patented formats (H.264, HEVC, AAC, MP3 encoding and more), so Videos, Music and many websites fail on them. FFmpeg from RPM Fusion is the full build; the GStreamer plugins are what GNOME's own apps use to play them.

Terms: <https://rpmfusion.org/FAQ#Free_repository>

Needs first: RPM Fusion free.

```bash
# If EPEL's reduced FFmpeg is installed, put the full one in its place, in one go.
if rpm -q ffmpeg-free >/dev/null 2>&1 || rpm -q libavcodec-free >/dev/null 2>&1; then
  sudo dnf install -y ffmpeg --allowerasing
fi
# Install full FFmpeg and the GStreamer plugins for the patented formats.
sudo dnf install -y ffmpeg gstreamer1-plugins-bad-freeworld gstreamer1-plugins-ugly gstreamer1-plugin-libav lame
```

Counts as done when this succeeds:

```bash
rpm -q ffmpeg gstreamer1-plugins-bad-freeworld gstreamer1-plugins-ugly gstreamer1-plugin-libav lame >/dev/null 2>&1
```

- Whether these patents bind you depends on where you live. RPM Fusion explains the situation; you decide.
- Firefox plays H.264 through FFmpeg once this is in place. Restart it.

What this changes for later:

- ffmpeg comes from RPM Fusion from now on, in place of Rocky's ffmpeg-free.

To undo:

```bash
sudo dnf remove gstreamer1-plugins-bad-freeworld gstreamer1-plugins-ugly gstreamer1-plugin-libav lame
```

### Play DVDs you own

`dvd` · GPL-2.0-or-later; restricted by law in some countries · **patents** · in Add-ons

A commercial DVD is scrambled with CSS. Players on Linux unscramble it with libdvdcss, which RPM Fusion keeps in its 'tainted' repository because anti-circumvention laws make it unlawful in some countries.

Terms: <https://rpmfusion.org/FAQ#Tainted_repositories>

Needs first: RPM Fusion tainted.

```bash
# Install libdvdcss and the DVD reading libraries.
sudo dnf install -y libdvdcss libdvdnav libdvdread
```

Counts as done when this succeeds:

```bash
rpm -q libdvdcss >/dev/null 2>&1
```

- In the United States, the DMCA's anti-circumvention rule may make using libdvdcss unlawful even for a disc you own. It is your decision; this program does not make it for you.
- It is a library: a player that plays DVDs uses it once it is in place.

To undo:

```bash
sudo dnf remove libdvdcss
```

## Desktop comfort

Tray icons, window buttons, archives and AppImages.

From the Phosphor suite, offered on this page too: Phosphor Notes, Phosphor Date, Phosphor Calculator, Phosphor Files, Phosphor Terminal.

### Tray icons

`tray-icons` · GPL-2.0-or-later

GNOME dropped the system tray years ago, and many apps still use one. Without it, an app that 'minimises to tray' simply disappears. Rocky's own GNOME carries this extension in EPEL; it is the one Ubuntu ships turned on.

Needs first: EPEL and CRB.

```bash
# Install the extension (EPEL).
sudo dnf install -y gnome-shell-extension-appindicator
# Turn it on for your user, keeping any extensions already on.
python3 - <<'PY'
import ast, subprocess
uuid = 'appindicatorsupport@rgcjonas.gmail.com'
key = ['org.gnome.shell', 'enabled-extensions']
now = subprocess.run(['gsettings', 'get', *key], capture_output=True,
                     text=True, check=True).stdout.strip()
names = [] if now.startswith('@as') else ast.literal_eval(now)
if uuid not in names:
    subprocess.run(['gsettings', 'set', *key, str(names + [uuid])], check=True)
subprocess.run(['gsettings', 'set', 'org.gnome.shell',
                'disable-user-extensions', 'false'], check=True)
print('Turned on for your user.')
PY
```

Counts as done when this succeeds:

```bash
rpm -q gnome-shell-extension-appindicator >/dev/null 2>&1 && gsettings get org.gnome.shell enabled-extensions 2>/dev/null | grep -c appindicatorsupport@rgcjonas.gmail.com >/dev/null
```

- Log out and back in once: GNOME on Wayland loads a new extension only at login.

What this changes for later:

- A major GNOME update can switch extensions off until they are updated for it.

To undo:

```bash
gnome-extensions disable appindicatorsupport@rgcjonas.gmail.com
sudo dnf remove gnome-shell-extension-appindicator
```

### GNOME Tweaks and Extensions

`gnome-tweaks` · GPL-3.0-or-later (Tweaks), GPL-2.0-or-later (Extensions)

GNOME hides settings many people look for straight away: window buttons, font scaling, apps that start at login. Tweaks shows them; the Extensions app turns extensions on and off and opens their settings.

Needs first: EPEL and CRB.

```bash
# Install both (on Rocky, Tweaks comes from EPEL).
sudo dnf install -y gnome-tweaks gnome-extensions-app
# Put minimise and maximise back next to close. Tweaks can change it back.
gsettings set org.gnome.desktop.wm.preferences button-layout 'appmenu:minimize,maximize,close'
```

Counts as done when this succeeds:

```bash
rpm -q gnome-tweaks gnome-extensions-app >/dev/null 2>&1
```

To undo:

```bash
sudo dnf remove gnome-tweaks gnome-extensions-app
gsettings reset org.gnome.desktop.wm.preferences button-layout
```

### Archives: 7z, RAR and more

`archives` · LGPL-2.1-or-later (7-Zip), GPL-2.0-or-later (unrar-free, lzip, cabextract)

GNOME Files opens .zip and .tar by itself. 7-Zip adds .7z and most other formats; unrar-free reads older RAR archives; all of it is free software from EPEL.

Needs first: EPEL and CRB.

```bash
# Install them.
sudo dnf install -y 7zip unrar-free lzip cabextract
```

Counts as done when this succeeds:

```bash
rpm -q 7zip unrar-free lzip cabextract >/dev/null 2>&1
```

- Right-click an archive in Files and choose 'Extract'. In a terminal: `7zz x file.7z`.
- unrar-free cannot open RAR5 archives (WinRAR's default since 2013). 'RAR archives, every version' adds RARLAB's own unrar, which is not free software.

To undo:

```bash
sudo dnf remove 7zip unrar-free lzip cabextract
```

### RAR archives, every version

`unrar` · Proprietary: RARLAB's unRAR licence (free of charge, not free software) · **non-free** · in Add-ons

RAR5 is WinRAR's default format, and only RARLAB's unrar opens it reliably. It may be shared but not changed, so it lives in RPM Fusion nonfree.

Terms: <https://www.rarlab.com/license.htm>

Needs first: RPM Fusion nonfree.

```bash
# Install unrar.
sudo dnf install -y unrar
```

Counts as done when this succeeds:

```bash
rpm -q unrar >/dev/null 2>&1
```

To undo:

```bash
sudo dnf remove unrar
```

### AppImage support

`appimage-support` · LGPL-2.1-or-later · in Add-ons

An AppImage mounts itself with FUSE 2, which Rocky no longer installs by default. Without it, an AppImage stops with 'dlopen(): error loading libfuse.so.2'.

```bash
# Install FUSE 2's library.
sudo dnf install -y fuse-libs
```

Counts as done when this succeeds:

```bash
rpm -q fuse-libs >/dev/null 2>&1
```

- Run an AppImage: make it executable (Properties, 'Executable as Program', or `chmod +x`), then open it.
- Only run AppImages from publishers you trust: an AppImage is not sandboxed and can do anything you can.

To undo:

```bash
sudo dnf remove fuse-libs
```

### Gear Lever

`gear-lever` · GPL-3.0-or-later

An AppImage is a loose file. Gear Lever moves it into one folder, adds it to the app menu with its icon, and checks for updates where the AppImage says how.

Needs first: Flathub, for your user, AppImage support.

```bash
# Install it for your user only, from Flathub.
flatpak install --user -y flathub it.mijorus.gearlever
```

Counts as done when this succeeds:

```bash
flatpak info --user it.mijorus.gearlever >/dev/null 2>&1
```

- Check who publishes a Flatpak before trusting it: its Flathub page shows a verified badge when the publisher is the project itself.

To undo:

```bash
flatpak uninstall --user it.mijorus.gearlever
```

### Never suspend

`no-suspend` · GNOME settings (GPL-2.0-or-later), already installed

GNOME suspends an idle desktop. A suspended computer drops off the network: streams stop, long copies die, remote sessions hang.

```bash
# No automatic suspend on mains power.
gsettings set org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type 'nothing'
# A stray press of the power button asks first.
gsettings set org.gnome.settings-daemon.plugins.power power-button-action 'interactive'
```

Counts as done when this succeeds:

```bash
[ "$(gsettings get org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type 2>/dev/null)" = "'nothing'" ]
```

- This is your user's setting and applies while you are logged in. The screen still blanks and locks as before.
- To switch a screen off, use the monitor's own button. Forcing GNOME's power-save mode over D-Bus left an NVIDIA Wayland session with no way to wake the display short of a hard reset. That command is not in this tool.

What this changes for later:

- Plugged in and idle, this computer never sleeps on its own while you are logged in, so it uses more power. The screen still locks.

To undo:

```bash
gsettings reset org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type
gsettings reset org.gnome.settings-daemon.plugins.power power-button-action
```

## Apps

Documents, PDFs, notes and local AI from the Phosphor suite; Proton, Claude and Flatseal, each from its publisher.

From the Phosphor suite, offered on this page too: Phosphor Doc-Docs, Phosphor Read, Phosphor Scan, Phosphor Notes, Phosphor Date, Phosphor Calculator, Phosphor Local AI.

### Flatseal

`flatseal` · GPL-3.0-or-later

A sandbox is only as tight as its permissions. Flatseal shows every app's file, device and network access and lets you narrow it. EPEL packages it, so it updates with the system.

Needs first: EPEL and CRB.

```bash
# Install it (EPEL).
sudo dnf install -y flatseal
```

Counts as done when this succeeds:

```bash
rpm -q flatseal >/dev/null 2>&1
```

To undo:

```bash
sudo dnf remove flatseal
```

### Proton VPN

`proton-vpn` · GPL-3.0 (the client). The VPN service is a hosted service

Proton's RPMs are built for Fedora's Python and do not install on Enterprise Linux 10, so the Flatpak is the route that works and updates itself here.

Needs first: Flathub, for your user.

```bash
# Install it for your user only, from Flathub.
flatpak install --user -y flathub com.protonvpn.www
```

Counts as done when this succeeds:

```bash
flatpak info --user com.protonvpn.www >/dev/null 2>&1
```

- With the kill switch on, the VPN can block your home network and Tailscale. Test a media server with it on before others rely on it.
- Check who publishes a Flatpak before trusting it: its Flathub page shows a verified badge when the publisher is the project itself.

To undo:

```bash
flatpak uninstall --user com.protonvpn.www
```

### Proton Pass

`proton-pass` · GPL-3.0 (the client). The service is hosted by Proton

Proton publishes an RPM but no repository for it. This fetches the newest one, checks it against the SHA-512 Proton publishes, and hands it to dnf.

```bash
# Fetch the newest release, check it against what its publisher put beside it, and hand
# it to dnf.
bash "$PETRA_HELPERS"/petra-fetch install proton-pass
```

Counts as done when this succeeds:

```bash
rpm -q proton-pass >/dev/null 2>&1 || flatpak info --user me.proton.Pass >/dev/null 2>&1
```

- Proton does not sign this RPM. The checksum shows the download is the file proton.me offers; it trusts proton.me itself.
- Updates: 'Update the apps dnf cannot' fetches newer releases.

To undo:

```bash
sudo dnf remove proton-pass
```

### Proton Mail

`proton-mail` · GPL-3.0 (the client). The service is hosted by Proton

Proton publishes an RPM but no repository for it. This fetches the newest one, checks it against the SHA-512 Proton publishes, and hands it to dnf.

```bash
# Fetch the newest release, check it against what its publisher put beside it, and hand
# it to dnf.
bash "$PETRA_HELPERS"/petra-fetch install proton-mail
```

Counts as done when this succeeds:

```bash
rpm -q proton-mail >/dev/null 2>&1 || flatpak info --user me.proton.Mail >/dev/null 2>&1
```

- Updates: 'Update the apps dnf cannot' fetches newer releases.

To undo:

```bash
sudo dnf remove proton-mail
```

### Proton Mail Bridge

`proton-bridge` · GPL-3.0

Only needed if you use a separate mail program. Needs a paid Proton plan. The RPM is signed, and its signature is checked against Proton's recorded key.

```bash
# Fetch the newest release, check it against what its publisher put beside it, and hand
# it to dnf.
bash "$PETRA_HELPERS"/petra-fetch install proton-bridge
```

Counts as done when this succeeds:

```bash
rpm -q protonmail-bridge >/dev/null 2>&1 || flatpak info --user ch.protonmail.protonmail-bridge >/dev/null 2>&1
```

- Updates: 'Update the apps dnf cannot' fetches newer releases.

To undo:

```bash
sudo dnf remove protonmail-bridge
```

### Lumo

`lumo` · GPL-3.0-only (the client). The assistant itself is a hosted service

Proton publishes Lumo for Linux on Flathub. It updates with your other apps.

Needs first: Flathub, for your user.

```bash
# Install it for your user only, from Flathub.
flatpak install --user -y flathub me.proton.Lumo
```

Counts as done when this succeeds:

```bash
flatpak info --user me.proton.Lumo >/dev/null 2>&1
```

- The app is a window onto Proton's service: your questions go to Proton's servers to be answered.
- Check who publishes a Flatpak before trusting it: its Flathub page shows a verified badge when the publisher is the project itself.

To undo:

```bash
flatpak uninstall --user me.proton.Lumo
```

### Claude

`claude-desktop` · Proprietary: Anthropic's terms. Bundles Electron (MIT) and others · **non-free** · in Add-ons

Anthropic publishes the Claude app for Linux as a signed Debian package. This step checks that package the way apt would: Anthropic's key, recorded here, signs the repository index; the index gives the package list's checksum; the list gives the package's. Only a package that passes all three is used. Its files are then packed, unchanged, into an RPM on this computer, so dnf knows the app, brings the libraries it needs, and can remove it cleanly.

> **Not supported by its publisher.** Anthropic supports the Claude app on Debian and Ubuntu only. This repacks Anthropic's own signed package for Rocky, which Anthropic does not test. If it misbehaves, claude.ai in a browser always works.

Terms: <https://www.anthropic.com/legal/consumer-terms>

```bash
# `ar` and `xz` unpack a Debian package; `rpm-build` packs an RPM.
sudo dnf install -y binutils xz rpm-build
# Verify the repository's signature, then the package list, then the package; pack it as
# an RPM and install that with dnf. A newer version replaces the old one; the same
# version is left alone.
bash "$PETRA_HELPERS"/claude-desktop.sh install
```

Counts as done when this succeeds:

```bash
rpm -q claude-desktop >/dev/null 2>&1
```

- Updates: 'Update the apps dnf cannot' fetches them. The Claude app does not update itself on Linux, and Anthropic has no dnf repository for it.
- The RPM is made for your own computers. Do not pass it on: the app belongs to Anthropic and is not free software.
- Cowork needs hardware virtualisation: `sudo dnf install qemu-kvm edk2-ovmf virtiofsd` and `sudo usermod -aG kvm $USER`, then log out and back in.
- Your sign-in is kept in GNOME's keyring, which Rocky Workstation has.
- Claude Code, the command-line tool, has a Rocky repository of its own: see 'Claude Code' under Developer tools.

What this changes for later:

- dnf knows it but has nowhere to update it from: run 'Update the apps dnf cannot' for a newer version.

To undo:

```bash
sudo dnf remove claude-desktop
```

### Update the apps dnf cannot

`refresh-apps` · Part of Phosphor Petra Installer (GPL-3.0-or-later)

Some publishers offer a package but no repository for this system, so `dnf upgrade` never hears about a new version. This looks for one for every app Phosphor Petra Installer installed that way, checks it as it did the first time, and installs it.

```bash
# Look for newer releases of the Proton apps installed here, and install them.
bash "$PETRA_HELPERS"/petra-fetch update
# The same for the Claude app, if it is installed.
if rpm -q claude-desktop >/dev/null 2>&1 || [ -d /opt/claude-desktop ]; then
  sudo dnf install -y binutils xz rpm-build
  bash "$PETRA_HELPERS"/claude-desktop.sh install
fi
```

- Everything else updates by itself: RPMs with `sudo dnf upgrade`, Flatpaks with `flatpak update`, or both in GNOME Software.

## Phosphor suite

Every Phosphor app in one place, from one signed repository that GNOME Software shows. Each is also on the page it belongs with.

### The Phosphor repository

`phosphor-repo` · GPL-3.0-or-later

One signed repository holds every Phosphor app. With it, searching for 'phosphor' in GNOME Software shows them all, and they update with the system.

Also offered under: Software sources.

```bash
# The repository's release package: the key inside it must be the one recorded here, and
# must have signed it.
bash "$PETRA_HELPERS"/release-package phosphor-repo \
  https://the-cate-tech.github.io/phosphor-packages/phosphor-repo.rpm \
  /etc/pki/rpm-gpg/RPM-GPG-KEY-phosphor C3D792DCE6E66F95487A5D27BC3F4AFEA53D7305
# Check the signing key the release package installed against the fingerprint recorded
# in Phosphor Petra Installer.
key=/etc/pki/rpm-gpg/RPM-GPG-KEY-phosphor
got=$(gpg --show-keys --with-colons "$key" 2>/dev/null | awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}' || true)
want="C3D792DCE6E66F95487A5D27BC3F4AFEA53D7305"
if [ -z "$got" ]; then echo "No signing key could be read. Stopping."; exit 1; fi
for f in $got; do
  case " $want " in
    *" $f "*) ;;
    *) echo "The signing key $f is NOT one Phosphor Petra Installer recorded. Stopping: see this step's notes."; exit 1 ;;
  esac
done
echo "Every signing key matches a fingerprint recorded in Phosphor Petra Installer."
# Fetch its list of apps now, and let dnf accept the key just checked.
sudo dnf -y makecache --repo=phosphor
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-repo >/dev/null 2>&1
```

- If GNOME Software was open, close it fully (`gnome-software --quit`) and open it again. The first time, the list can take a few minutes.
- This program and these apps come from the same person. Another person's repository deserves the same question you should ask here: do I trust them?

What this changes for later:

- From now on Cate-Tech can deliver updates to this computer through `dnf upgrade`, checked against the signing key recorded in Phosphor Petra Installer.

To undo:

```bash
sudo dnf remove phosphor-repo
The apps stay; they stop updating.
```

### Phosphor Doctor

`phosphor-doctor` · GPL-3.0-or-later

When something stops working, Doctor looks, says what it found in plain words, and shows the fix before anything runs. You decide whether it does.

Also offered under: Start here.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-doctor
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-doctor >/dev/null 2>&1
```

- It looks at more than this program's 'Check everything', which only re-checks the steps finished here.

To undo:

```bash
sudo dnf remove phosphor-doctor
```

### Phosphor Rewind

`phosphor-rewind` · GPL-3.0-or-later

A list of every update with a way back from each, a copy of the system's settings from before and after every update, and encrypted backups of your own files to another drive or a NAS, with a monthly test that they can be restored.

Also offered under: Undo and restore, Start here.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-rewind
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-rewind >/dev/null 2>&1
```

- It does not bring back a system that no longer starts. Restore points, on this page, do that. The two work side by side.
- Accounts and passwords are never put back by an undo.

To undo:

```bash
sudo dnf remove phosphor-rewind
```

### Phosphor Disk

`phosphor-disk` · GPL-3.0-or-later

It reads each drive's own health report and says what it means, draws a map of what fills a drive, and helps you clean up safely.

Also offered under: Storage.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-disk
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-disk >/dev/null 2>&1
```

- It takes the place of GNOME Disks and the `drives` command that earlier versions offered here. Formatting and mounting are on this program's Storage page.
- It is new (0.1) and has not been tried with many drives.

To undo:

```bash
sudo dnf remove phosphor-disk
```

### Phosphor Drivers

`phosphor-drivers` · GPL-3.0-or-later · **not released yet**

It lists the parts of this computer, says which ones work and which are missing a driver, and guides the NVIDIA setup, Secure Boot included, with a safe way back to a working screen.

Also offered under: Graphics.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-drivers
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-drivers >/dev/null 2>&1
```

- Until it is released, the NVIDIA steps on the Graphics page do that job.

To undo:

```bash
sudo dnf remove phosphor-drivers
```

### Phosphor Doc-Docs

`phosphor-doc-doc` · GPL-3.0-or-later, with LibreOffice's engine (MPL-2.0)

Letters, resumes, screenplays and Word files, in a program that works offline and has no account. LibreOffice's own engine works inside it, so files from other people open as they should.

Also offered under: Apps.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-doc-doc
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-doc-doc >/dev/null 2>&1
```

- It is early (0.1). It is a word processor only: there is no Phosphor spreadsheet or presentation program yet. If you need those today, LibreOffice is still one command away: flatpak install --user flathub org.libreoffice.LibreOffice

To undo:

```bash
sudo dnf remove phosphor-doc-doc
```

### Phosphor Read

`phosphor-read` · GPL-3.0-or-later

A PDF from a doctor, a bank or a school usually has to be filled in and signed. Read does that on this computer, with no account.

Also offered under: Apps.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-read
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-read >/dev/null 2>&1
```

To undo:

```bash
sudo dnf remove phosphor-read
```

### Phosphor Scan

`phosphor-scan` · GPL-3.0-or-later

It scans to a PDF whose text can be searched and copied, and sets up printers that need no driver, which most recent ones are.

Also offered under: Apps.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-scan
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-scan >/dev/null 2>&1
```

- It is new (0.1) and has not been tried with many scanners or printers.

To undo:

```bash
sudo dnf remove phosphor-scan
```

### Phosphor Notes

`phosphor-notes` · GPL-3.0-or-later

Each note is an ordinary text file in a folder of yours, so nothing is trapped in the app. A note can have a PIN.

Also offered under: Apps, Desktop comfort.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-notes
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-notes >/dev/null 2>&1
```

To undo:

```bash
sudo dnf remove phosphor-notes
```

### Phosphor Date

`phosphor-date` · GPL-3.0-or-later

No account and no server. Type a date and the results narrow with every digit.

Also offered under: Apps, Desktop comfort.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-date
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-date >/dev/null 2>&1
```

To undo:

```bash
sudo dnf remove phosphor-date
```

### Phosphor Calculator

`phosphor-calculator` · GPL-3.0-or-later

0.1 + 0.2 is 0.3, every sum goes on a tape, and 'Solve with steps' writes out how it got there, checking every line.

Also offered under: Apps, Desktop comfort.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-calculator
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-calculator >/dev/null 2>&1
```

To undo:

```bash
sudo dnf remove phosphor-calculator
```

### Phosphor Files

`phosphor-fi` · GPL-3.0-or-later

GNOME Files hides internal drives mounted under /mnt. Phosphor Files lists every drive the moment it is mounted, marks the one you start from, and finds 'Photos' when you type 'fotos'.

Also offered under: Desktop comfort, Storage.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-fi
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-fi >/dev/null 2>&1
```

- GNOME Files stays installed, and stays the default until you change it.

To undo:

```bash
sudo dnf remove phosphor-fi
```

### Phosphor Terminal

`phosphor-terminal` · GPL-3.0-or-later

A fork of Ptyxis, the terminal Enterprise Linux 10 ships, kept as a short list of changes: it can ask before pasting something with several lines, hide passwords and keys on screen, and show what the graphics card is doing.

Also offered under: Desktop comfort, Developer tools.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-terminal
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-terminal >/dev/null 2>&1
```

- The terminal you have stays installed.

To undo:

```bash
sudo dnf remove phosphor-terminal
```

### Phosphor Local AI

`phosphor-local-ai` · GPL-3.0-or-later

It runs language models on your own hardware, with a voice if you want one. Nothing you type or say is sent anywhere.

Also offered under: Apps, Developer tools.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-local-ai
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-local-ai >/dev/null 2>&1
```

- A graphics card with plenty of memory makes it far faster.
- It is about 200 MB, and the models you pick are several GB each.

To undo:

```bash
sudo dnf remove phosphor-local-ai
```

### Phosphor Watch

`phosphor-watch` · GPL-3.0-or-later

A simple player for the video and music files you have. It takes VLC's place in this list.

Also offered under: Codecs and media.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-watch
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-watch >/dev/null 2>&1
```

- H.264, HEVC and AAC files also need 'Every common audio and video format', on the Codecs and media page.

To undo:

```bash
sudo dnf remove phosphor-watch
```

### Phosphor Convert

`phosphor-convert` · GPL-3.0-or-later

It asks what you are trying to do (smaller for email, plays on any phone, make it a PDF) rather than which format you need, and does it on this computer.

Also offered under: Codecs and media.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-convert
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-convert >/dev/null 2>&1
```

- MP4 needs the full FFmpeg: run 'Every common audio and video format' too.

To undo:

```bash
sudo dnf remove phosphor-convert
```

### Phosphor Film

`phosphor-film` · GPL-3.0-or-later

A video editor for people starting out: cut, arrange and export what a camera or a phone recorded, using the graphics card where there is one.

Also offered under: Codecs and media.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-film
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-film >/dev/null 2>&1
```

- It is early (0.2).
- Camera files are nearly always H.264 or HEVC: run 'Every common audio and video format' too.

To undo:

```bash
sudo dnf remove phosphor-film
```

### Phosphor Photo

`phosphor-photo` · GPL-3.0-or-later

Open a camera's RAW files or JPEGs, correct exposure and colour, and export the result.

Also offered under: Codecs and media.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-photo
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-photo >/dev/null 2>&1
```

- It is early (0.2).

To undo:

```bash
sudo dnf remove phosphor-photo
```

### Phosphor Mic

`phosphor-mic` · GPL-3.0-or-later

It adds a 'Phosphor Mic' that any program can pick: a call in a browser, Discord, a recorder. One slider for each thing you can hear.

Also offered under: Codecs and media, Gaming.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-mic
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-mic >/dev/null 2>&1
```

To undo:

```bash
sudo dnf remove phosphor-mic
```

### Phosphor React

`phosphor-react` · GPL-3.0-or-later

A split-screen recorder with the setup already done: pick a camera, pick a window, press Record.

Also offered under: Codecs and media, Gaming.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-react
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-react >/dev/null 2>&1
```

- It is new (0.1) and has not been tried with many cameras.

To undo:

```bash
sudo dnf remove phosphor-react
```

### Phosphor Burn

`phosphor-burn` · GPL-3.0-or-later · **not released yet**

For archives meant to last: a burner for Blu-ray and M-DISC with a window instead of a command line.

Also offered under: Codecs and media, Storage.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-burn
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-burn >/dev/null 2>&1
```

To undo:

```bash
sudo dnf remove phosphor-burn
```

### Phosphor Network

`phosphor-network` · GPL-3.0-or-later

It shares a wired connection with your other devices and, if the VPN drops, cuts their internet instead of falling back to your real address.

Also offered under: Network.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-network
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-network >/dev/null 2>&1
```

- It needs a Wi-Fi adapter that can be an access point; the app tells you.

To undo:

```bash
sudo dnf remove phosphor-network
```

### Phosphor Share

`phosphor-share` · GPL-3.0-or-later · **not released yet**

It sends straight from one device to another over your home network or Tailscale, and works with LocalSend on phones.

Also offered under: Network.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-share
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-share >/dev/null 2>&1
```

To undo:

```bash
sudo dnf remove phosphor-share
```

### Phosphor Host

`phosphor-host` · GPL-3.0-or-later

An invite-only place for the people you choose, on a computer you own, instead of somebody else's platform.

Also offered under: Media server, Network.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y phosphor-host
```

Counts as done when this succeeds:

```bash
rpm -q phosphor-host >/dev/null 2>&1
```

- It is a beta (0.1). Read its own notes before you invite anyone.
- A computer that serves a site should stay on: see 'Never suspend' under Desktop comfort.

To undo:

```bash
sudo dnf remove phosphor-host
```

### Phosphor Lin2Win

`phosphor-lin2win` · GPL-3.0-or-later

A Windows ISO copied raw to a stick does not start a computer. Lin2Win does the manual method for you, checks every step, and reads the result back.

Also offered under: Storage, Developer tools.

Needs first: The Phosphor repository.

```bash
# Install it from the Phosphor repository.
sudo dnf install -y lin2win
```

Counts as done when this succeeds:

```bash
rpm -q --whatprovides lin2win >/dev/null 2>&1
```

- It erases the USB stick you pick, after asking.

To undo:

```bash
sudo dnf remove lin2win
```

## Browsers

Firefox is already here. These add the others.

### LibreWolf

`librewolf` · MPL-2.0

LibreWolf publishes an RPM repository, so it updates with `dnf upgrade` like everything else and needs no Flatpak.

```bash
# Fetch the publisher's signing key, refuse it unless every key in it matches a
# fingerprint recorded in Phosphor Petra Installer, then trust it.
key=$(mktemp)
trap 'rm -f "$key"' EXIT
curl -fsSL -o "$key" https://repo.librewolf.net/pubkey.gpg
got=$(gpg --show-keys --with-colons "$key" 2>/dev/null | awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}' || true)
want="662E3CDD6FE329002D0CA5BB40339DD82B12EF16"
if [ -z "$got" ]; then echo "No signing key could be read. Stopping."; exit 1; fi
for f in $got; do
  case " $want " in
    *" $f "*) ;;
    *) echo "The signing key $f is NOT one Phosphor Petra Installer recorded. Stopping: see this step's notes."; exit 1 ;;
  esac
done
echo "Every signing key matches a fingerprint recorded in Phosphor Petra Installer."
sudo rpm --import "$key"
# Write LibreWolf's repository file, with signature checking on.
sudo tee /etc/yum.repos.d/librewolf.repo >/dev/null <<'REPO'
[librewolf]
name=LibreWolf Software Repository
baseurl=https://repo.librewolf.net
gpgcheck=1
repo_gpgcheck=1
gpgkey=https://repo.librewolf.net/pubkey.gpg
enabled=1
REPO
# Install the browser.
sudo dnf install -y librewolf
```

Counts as done when this succeeds:

```bash
rpm -q librewolf >/dev/null 2>&1
```

- If a later update fails with 'Import of the key didn't help, wrong key?', LibreWolf rotated its key and dnf on Enterprise Linux cannot swap it. Remove the old key first, then import the new one, in that order:

  ```
  sudo rpm -e --allmatches gpg-pubkey-662e3cdd6fe329002d0ca5bb40339dd82b12ef16
  sudo rpm --import https://repo.librewolf.net/pubkey.gpg
  sudo dnf clean all
  ```

What this changes for later:

- From now on LibreWolf can deliver updates to this computer through `dnf upgrade`, checked against the signing key recorded in Phosphor Petra Installer.

To undo:

```bash
sudo dnf remove librewolf
sudo rm /etc/yum.repos.d/librewolf.repo
```

### Brave

`brave` · MPL-2.0 (the browser). Brave's optional services have their own terms

Brave publishes an RPM repository that Rocky is listed for, so it updates with the rest of the system.

```bash
# Fetch the publisher's signing key, refuse it unless every key in it matches a
# fingerprint recorded in Phosphor Petra Installer, then trust it.
key=$(mktemp)
trap 'rm -f "$key"' EXIT
curl -fsSL -o "$key" https://brave-browser-rpm-release.s3.brave.com/brave-core.asc
got=$(gpg --show-keys --with-colons "$key" 2>/dev/null | awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}' || true)
want="DBF1A116C220B8C7164F98230686B78420038257 47D32A74E9A9E013A4B4926C68D513D36A73CD96 B2A3DCA350E67256740DF904DE4EC67BE4B0DCA0"
if [ -z "$got" ]; then echo "No signing key could be read. Stopping."; exit 1; fi
for f in $got; do
  case " $want " in
    *" $f "*) ;;
    *) echo "The signing key $f is NOT one Phosphor Petra Installer recorded. Stopping: see this step's notes."; exit 1 ;;
  esac
done
echo "Every signing key matches a fingerprint recorded in Phosphor Petra Installer."
sudo rpm --import "$key"
# Write Brave's repository file, with signature checking on.
sudo tee /etc/yum.repos.d/brave-browser.repo >/dev/null <<'REPO'
[brave-browser]
name=Brave Browser
enabled=1
gpgcheck=1
gpgkey=https://brave-browser-rpm-release.s3.brave.com/brave-core.asc
baseurl=https://brave-browser-rpm-release.s3.brave.com/$basearch
REPO
# Install the browser.
sudo dnf install -y brave-browser
```

Counts as done when this succeeds:

```bash
rpm -q brave-browser >/dev/null 2>&1
```

- Brave's key file holds three keys, for its release, beta and nightly channels; all three were recorded.
- Brave Rewards, Wallet, VPN and Leo are off until you turn them on.

What this changes for later:

- From now on Brave can deliver updates to this computer through `dnf upgrade`, checked against the signing key recorded in Phosphor Petra Installer.

To undo:

```bash
sudo dnf remove brave-browser
sudo rm /etc/yum.repos.d/brave-browser.repo
```

### Google Chrome

`chrome` · Proprietary: Google Chrome Terms of Service · **non-free** · in Add-ons

Some sites and work tools are only tested on Chrome. Google's RPM repository keeps it updated with `dnf upgrade`.

Terms: <https://www.google.com/chrome/terms/>

```bash
# Fetch the publisher's signing key, refuse it unless every key in it matches a
# fingerprint recorded in Phosphor Petra Installer, then trust it.
key=$(mktemp)
trap 'rm -f "$key"' EXIT
curl -fsSL -o "$key" https://dl.google.com/linux/linux_signing_key.pub
got=$(gpg --show-keys --with-colons "$key" 2>/dev/null | awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}' || true)
want="EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796"
if [ -z "$got" ]; then echo "No signing key could be read. Stopping."; exit 1; fi
for f in $got; do
  case " $want " in
    *" $f "*) ;;
    *) echo "The signing key $f is NOT one Phosphor Petra Installer recorded. Stopping: see this step's notes."; exit 1 ;;
  esac
done
echo "Every signing key matches a fingerprint recorded in Phosphor Petra Installer."
sudo rpm --import "$key"
# Write Google Chrome's repository file, with signature checking on.
sudo tee /etc/yum.repos.d/google-chrome.repo >/dev/null <<'REPO'
[google-chrome]
name=google-chrome
baseurl=https://dl.google.com/linux/chrome/rpm/stable/x86_64
enabled=1
gpgcheck=1
gpgkey=https://dl.google.com/linux/linux_signing_key.pub
REPO
# Install the browser.
sudo dnf install -y google-chrome-stable
```

Counts as done when this succeeds:

```bash
rpm -q google-chrome-stable >/dev/null 2>&1
```

- Chrome sends usage statistics to Google unless you untick that on its first start.
- Its package rewrites /etc/yum.repos.d/google-chrome.repo when it updates. The file it writes is the same as this one.

What this changes for later:

- From now on Google can deliver updates to this computer through `dnf upgrade`, checked against the signing key recorded in Phosphor Petra Installer.
- Chrome's package also rewrites its repository file when it updates.

To undo:

```bash
sudo dnf remove google-chrome-stable
sudo rm /etc/yum.repos.d/google-chrome.repo
```

## Developer tools

git, editors, containers and Claude Code.

From the Phosphor suite, offered on this page too: Phosphor Terminal, Phosphor Local AI, Phosphor Lin2Win.

### Set your git name and address

`git-identity` · git (GPL-2.0), already installed

With no identity set, git invents one from your login and the computer's host name and writes it into every commit, permanently. An alias and a throwaway address work as well as real ones.

You are asked for: Name, Address

```bash
# Install git if it is missing.
command -v git >/dev/null || sudo dnf install -y git
# New repositories start on `main`.
git config --global init.defaultBranch main
# Your name, or an alias.
git config --global user.name <git_name>
# Your address, or an alias.
git config --global user.email <git_email>
```

Counts as done when this succeeds:

```bash
[ "$(git config --global user.name)" = @{git_name} ] && [ "$(git config --global user.email)" = @{git_email} ]
```

What this changes for later:

- Your name and e-mail go into every commit you make from now on, and are public wherever you push.

To undo:

```bash
git config --global --unset user.name
git config --global --unset user.email
```

### Visual Studio Code

`vscode` · Proprietary: Microsoft Software License Terms (the build); the source is MIT · **non-free** · in Add-ons

Microsoft publishes VS Code as an RPM repository, so it updates with `dnf upgrade`. Microsoft's build adds its extension marketplace and telemetry to the open-source code.

Terms: <https://code.visualstudio.com/license>

```bash
# Fetch the publisher's signing key, refuse it unless every key in it matches a
# fingerprint recorded in Phosphor Petra Installer, then trust it.
key=$(mktemp)
trap 'rm -f "$key"' EXIT
curl -fsSL -o "$key" https://packages.microsoft.com/keys/microsoft.asc
got=$(gpg --show-keys --with-colons "$key" 2>/dev/null | awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}' || true)
want="BC528686B50D79E339D3721CEB3E94ADBE1229CF"
if [ -z "$got" ]; then echo "No signing key could be read. Stopping."; exit 1; fi
for f in $got; do
  case " $want " in
    *" $f "*) ;;
    *) echo "The signing key $f is NOT one Phosphor Petra Installer recorded. Stopping: see this step's notes."; exit 1 ;;
  esac
done
echo "Every signing key matches a fingerprint recorded in Phosphor Petra Installer."
sudo rpm --import "$key"
# Write Visual Studio Code's repository file, with signature checking on.
sudo tee /etc/yum.repos.d/vscode.repo >/dev/null <<'REPO'
[code]
name=Visual Studio Code
baseurl=https://packages.microsoft.com/yumrepos/vscode
enabled=1
autorefresh=1
type=rpm-md
gpgcheck=1
gpgkey=https://packages.microsoft.com/keys/microsoft.asc
REPO
# Install it.
sudo dnf install -y code
```

Counts as done when this succeeds:

```bash
rpm -q code >/dev/null 2>&1
```

- Telemetry: File, Preferences, Settings, search 'telemetry', set it to off.
- VSCodium is the same editor built without Microsoft's licence and telemetry; Flathub has it as com.vscodium.codium.

What this changes for later:

- From now on Microsoft can deliver updates to this computer through `dnf upgrade`, checked against the signing key recorded in Phosphor Petra Installer.

To undo:

```bash
sudo dnf remove code
sudo rm /etc/yum.repos.d/vscode.repo
```

### Docker Engine

`docker` · Apache-2.0 (Docker Engine, CLI, Compose, Buildx, containerd)

Rocky ships Podman, which runs most containers the same way. Some projects need Docker itself: Compose files that rely on Docker's behaviour, or tools that talk to the Docker socket. Docker publishes a repository for Enterprise Linux 10, and Docker and Podman can live side by side.

```bash
# Remove podman-docker if present: it is Podman pretending to be the `docker` command,
# and would collide with the real one. Podman stays.
if rpm -q podman-docker >/dev/null 2>&1; then
  sudo dnf remove -y podman-docker
fi
# Fetch the publisher's signing key, refuse it unless every key in it matches a
# fingerprint recorded in Phosphor Petra Installer, then trust it.
key=$(mktemp)
trap 'rm -f "$key"' EXIT
curl -fsSL -o "$key" https://download.docker.com/linux/rhel/gpg
got=$(gpg --show-keys --with-colons "$key" 2>/dev/null | awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}' || true)
want="060A61C51B558A7F742B77AAC52FEB6B621E9F35"
if [ -z "$got" ]; then echo "No signing key could be read. Stopping."; exit 1; fi
for f in $got; do
  case " $want " in
    *" $f "*) ;;
    *) echo "The signing key $f is NOT one Phosphor Petra Installer recorded. Stopping: see this step's notes."; exit 1 ;;
  esac
done
echo "Every signing key matches a fingerprint recorded in Phosphor Petra Installer."
sudo rpm --import "$key"
# Write Docker's repository file, with signature checking on.
sudo tee /etc/yum.repos.d/docker-ce.repo >/dev/null <<'REPO'
[docker-ce-stable]
name=Docker CE Stable - $basearch
baseurl=https://download.docker.com/linux/rhel/$releasever/$basearch/stable
enabled=1
gpgcheck=1
gpgkey=https://download.docker.com/linux/rhel/gpg
REPO
# Install the engine, its command, containerd, Buildx and Compose.
sudo dnf install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
# Start Docker now and at every boot.
sudo systemctl enable --now docker
# Check it works.
sudo docker run --rm hello-world
```

Counts as done when this succeeds:

```bash
rpm -q docker-ce >/dev/null 2>&1 && systemctl is-enabled --quiet docker
```

- Phosphor Petra Installer does not add you to the `docker` group: membership is the same as having root, without a password. Use `sudo docker`, or Docker's rootless mode (`dockerd-rootless-setuptool.sh install`, docs.docker.com/engine/security/rootless/).
- If dnf reports a conflict with `runc`, something installed needs runc, which containerd.io replaces. Remove that first, or use Podman.
- Docker adds its own firewalld zone and rules for published ports.

What this changes for later:

- Ports a container publishes (`-p 8080:80`) are opened by Docker itself, past firewalld's rules for your network: to keep one private, publish it as `-p 127.0.0.1:8080:80`.
- podman-docker (Podman's `docker` command) is removed; Podman stays.
- From now on Docker can deliver updates to this computer through `dnf upgrade`, checked against the signing key recorded in Phosphor Petra Installer.

To undo:

```bash
sudo dnf remove docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo rm /etc/yum.repos.d/docker-ce.repo
Images and volumes stay in /var/lib/docker until you delete it.
```

### Distrobox

`distrobox` · GPL-3.0-only

Some software is only packaged for one distribution. Distrobox runs that distribution in a Podman container that shares your home folder, devices and desktop, so its apps feel native and nothing touches Rocky itself.

Needs first: EPEL and CRB.

```bash
# Install Distrobox and Podman (Distrobox comes from EPEL).
sudo dnf install -y distrobox podman
```

Counts as done when this succeeds:

```bash
rpm -q distrobox >/dev/null 2>&1
```

- Try: `distrobox create -i ubuntu:24.04 -n ubuntu`, then `distrobox enter ubuntu`. `distrobox-export --app NAME` puts an app from inside it in your menu.
- A container shares your home folder: it is convenience, not a sandbox.

To undo:

```bash
sudo dnf remove distrobox
```

### Android tools: adb and fastboot

`android-tools` · Apache-2.0 (the tools); Google's download is under the Android SDK terms · **non-free** · in Add-ons

adb and fastboot are how a computer talks to an Android phone, and nobody packages them for Enterprise Linux 10. This takes Google's newest stable release, checks it against the checksum in Google's own list, and lets you open a phone without root.

Terms: <https://developer.android.com/studio/terms>

```bash
# Fetch and check the tools, link them into ~/.local/bin, and add the udev rule for
# phones.
bash "$PETRA_HELPERS"/android-tools install
```

Counts as done when this succeeds:

```bash
test -x ~/.local/share/android/platform-tools/adb && test -e /etc/udev/rules.d/70-petra-android.rules
```

- On the phone: turn on Developer options, then USB debugging, plug it in, run `adb devices`, and accept the question on the phone's screen.
- Google's checksum is a SHA-1. It shows the download is whole; what makes it Google's is the encrypted connection to dl.google.com.
- To update them, delete ~/.local/share/android and run this step again.

To undo:

```bash
rm -r ~/.local/share/android ~/.local/bin/adb ~/.local/bin/fastboot
sudo rm /etc/udev/rules.d/70-petra-android.rules
```

### Claude Code

`claude-code` · Proprietary: Anthropic's Commercial or Consumer Terms · **non-free** · in Add-ons

Anthropic publishes a signed dnf repository for RHEL, which covers Rocky. Installed from it, Claude Code updates with `dnf upgrade` and lives where every other program does, instead of in a script-managed folder.

Terms: <https://www.anthropic.com/legal/consumer-terms>

```bash
# Fetch the publisher's signing key, refuse it unless every key in it matches a
# fingerprint recorded in Phosphor Petra Installer, then trust it.
key=$(mktemp)
trap 'rm -f "$key"' EXIT
curl -fsSL -o "$key" https://downloads.claude.ai/keys/claude-code.asc
got=$(gpg --show-keys --with-colons "$key" 2>/dev/null | awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}' || true)
want="31DDDE24DDFAB679F42D7BD2BAA929FF1A7ECACE"
if [ -z "$got" ]; then echo "No signing key could be read. Stopping."; exit 1; fi
for f in $got; do
  case " $want " in
    *" $f "*) ;;
    *) echo "The signing key $f is NOT one Phosphor Petra Installer recorded. Stopping: see this step's notes."; exit 1 ;;
  esac
done
echo "Every signing key matches a fingerprint recorded in Phosphor Petra Installer."
sudo rpm --import "$key"
# Write Claude Code's repository file, with signature checking on.
sudo tee /etc/yum.repos.d/claude-code.repo >/dev/null <<'REPO'
[claude-code]
name=Claude Code
baseurl=https://downloads.claude.ai/claude-code/rpm/stable
enabled=1
gpgcheck=1
gpgkey=https://downloads.claude.ai/keys/claude-code.asc
REPO
# Install it.
sudo dnf install -y claude-code
# Check it runs.
claude --version
```

Counts as done when this succeeds:

```bash
rpm -q claude-code >/dev/null 2>&1
```

- Run `claude` in a project folder and sign in in the browser it opens. It needs a Pro, Max, Team, Enterprise or Console account.
- This is the 'stable' channel, about a week behind the newest release. For the newest: change `stable` to `latest` in /etc/yum.repos.d/claude-code.repo.
- Installed from dnf, it does not update itself: `sudo dnf upgrade` does.

What this changes for later:

- From now on Anthropic can deliver updates to this computer through `dnf upgrade`, checked against the signing key recorded in Phosphor Petra Installer.

To undo:

```bash
sudo dnf remove claude-code
sudo rm /etc/yum.repos.d/claude-code.repo
```

## Network

Tailscale, and a fixed address on your home network.

From the Phosphor suite, offered on this page too: Phosphor Network, Phosphor Share, Phosphor Host.

### Tailscale

`tailscale` · BSD-3-Clause (the client). Tailscale's coordination service is hosted and not open source

Tailscale builds a private WireGuard network between your own devices. A media server or SSH becomes reachable from your phone anywhere, while nothing is exposed to the internet.

```bash
# Fetch the publisher's signing key, refuse it unless every key in it matches a
# fingerprint recorded in Phosphor Petra Installer, then trust it.
key=$(mktemp)
trap 'rm -f "$key"' EXIT
curl -fsSL -o "$key" https://pkgs.tailscale.com/stable/rhel/10/repo.gpg
got=$(gpg --show-keys --with-colons "$key" 2>/dev/null | awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}' || true)
want="2596A99EAAB33821893C0A79458CA832957F5868"
if [ -z "$got" ]; then echo "No signing key could be read. Stopping."; exit 1; fi
for f in $got; do
  case " $want " in
    *" $f "*) ;;
    *) echo "The signing key $f is NOT one Phosphor Petra Installer recorded. Stopping: see this step's notes."; exit 1 ;;
  esac
done
echo "Every signing key matches a fingerprint recorded in Phosphor Petra Installer."
sudo rpm --import "$key"
# Write Tailscale's repository file, with signature checking on.
sudo tee /etc/yum.repos.d/tailscale.repo >/dev/null <<'REPO'
[tailscale-stable]
name=Tailscale stable
baseurl=https://pkgs.tailscale.com/stable/rhel/10/$basearch
enabled=1
type=rpm
repo_gpgcheck=1
gpgcheck=1
gpgkey=https://pkgs.tailscale.com/stable/rhel/10/repo.gpg
REPO
# Install it.
sudo dnf install -y tailscale
# Start the service now and at every boot.
sudo systemctl enable --now tailscaled
# Sign this computer in. It prints a link: open it in a browser and approve the device.
# --operator lets you run `tailscale` without sudo afterwards.
sudo tailscale up --timeout=10m --operator="$USER"
```

Counts as done when this succeeds:

```bash
rpm -q tailscale >/dev/null 2>&1 && systemctl is-enabled --quiet tailscaled
```

- In the Tailscale admin console, turn on key expiry and device approval, so a lost or stolen computer cannot stay on your tailnet.
- A VPN kill switch (Proton VPN's, for one) can block tailnet traffic.
- With 'Tray icons' on, `tailscale systray` puts a Tailscale menu in the top bar. Add it to Tweaks' startup apps to have it every time.

What this changes for later:

- This computer stays on your tailnet, with tailscaled started at every boot.
- Its sign-in expires after 180 days unless you turn off key expiry for it in Tailscale's admin console; then it drops off the tailnet until you run `sudo tailscale up` again.
- From now on Tailscale can deliver updates to this computer through `dnf upgrade`, checked against the signing key recorded in Phosphor Petra Installer.

To undo:

```bash
sudo tailscale logout
sudo dnf remove tailscale
sudo rm /etc/yum.repos.d/tailscale.repo
```

### Fixed address on your home network

`static-ip` · NetworkManager (GPL-2.0-or-later), already installed

A server whose address moves breaks every app that remembers it. A router reservation does the same job, but an ISP's router is often managed from the ISP's cloud app, which then learns this computer's name and hardware address. Setting it here tells the router nothing.

You are asked for: Connection (The NetworkManager connection to change.), Address (With its prefix. Pick one high in the range, outside what the router hands out.), Router, DNS server (The router's address keeps lookups as they are now.)

```bash
# Make sure no other device has the address (this computer's own current one is fine).
if ip -4 -o addr show | awk '{print $4}' | cut -d/ -f1 | grep -cxF <ip_only> >/dev/null; then
  echo "That is this computer's own address now: keeping it."
elif ping -c 2 -W 1 <ip_only> >/dev/null 2>&1; then
  echo "Something already answers on that address. Pick another."; exit 1
fi
# Store the fixed address in the connection.
sudo nmcli connection modify <connection> ipv4.method manual ipv4.addresses <address> ipv4.gateway <gateway> ipv4.dns <dns>
# Apply it. The link drops for a second.
sudo nmcli connection up <connection>
# Show the new address and check the router still answers.
ip -4 -brief addr show && ping -c 2 <gateway>
```

Counts as done when this succeeds:

```bash
ip -4 -o addr show | awk '{print $4}' | grep -cxF @{address} >/dev/null && nmcli -g ipv4.method connection show @{connection} | grep -cx manual >/dev/null
```

- The router does not know about this address, so it could hand the same one to another device. Choosing one near the top of the range makes that unlikely.
- Do not run this over SSH on the connection you are changing.
- Every app that stored the old address needs the new one.

What this changes for later:

- The address is fixed on this one connection; others still use DHCP. Reserve it in your router, or another device may be handed the same one.
- Taking this connection to another network means setting it back: `nmcli connection modify NAME ipv4.method auto`.

To undo:

```bash
sudo nmcli connection modify "<connection>" ipv4.method auto ipv4.addresses "" ipv4.gateway "" ipv4.dns ""
sudo nmcli connection up "<connection>"
```

## Gaming

Steam as a Flatpak, controllers, Proton builds, overlays.

From the Phosphor suite, offered on this page too: Phosphor Mic, Phosphor React.

### Steam

`steam` · Proprietary: Steam Subscriber Agreement · **non-free** · in Add-ons

Enterprise Linux 10 dropped every 32-bit package, and Steam needs 32-bit libraries, so the RPM route is closed. The Flatpak carries its own 32-bit runtime inside the sandbox and touches nothing on the system.

Terms: <https://store.steampowered.com/subscriber_agreement/>

Needs first: Flathub, for your user.

```bash
# Install it for your user only, from Flathub.
flatpak install --user -y flathub com.valvesoftware.Steam
```

Counts as done when this succeeds:

```bash
flatpak info --user com.valvesoftware.Steam >/dev/null 2>&1
```

- Start Steam once after installing. It builds its folder (~/.var/app/com.valvesoftware.Steam) on the first start, and tools that add Proton builds have nowhere to put them before that.
- On its first start Steam may print 'Failed to load module canberra-gtk-module' and similar. Those are harmless.
- In Steam: Settings, Compatibility, enable Steam Play for all titles.
- With an NVIDIA card, also run 'NVIDIA libraries for Flatpak apps'.
- RPM Fusion nonfree has a `steam` package, but it needs the 32-bit libraries Enterprise Linux 10 no longer has. Use this one.
- Check who publishes a Flatpak before trusting it: its Flathub page shows a verified badge when the publisher is the project itself.

What this changes for later:

- Games and saves live in ~/.var/app/com.valvesoftware.Steam. Moving to another Steam later means moving that folder.

To undo:

```bash
flatpak uninstall --user com.valvesoftware.Steam
```

### NVIDIA libraries for Flatpak apps

`nvidia-flatpak` · NVIDIA Software License · **non-free** · in Add-ons

A Flatpak cannot see the system's NVIDIA libraries. It needs its own copy, the same version as the driver, or it silently falls back to software rendering. Flatpak usually fetches the 64-bit one by itself and misses the 32-bit one that Steam needs.

Terms: <https://www.nvidia.com/en-us/drivers/nvidia-license/>

Needs first: Flathub, for your user, NVIDIA driver or NVIDIA driver, Secure Boot-ready (ELRepo).

```bash
# Read the driver's version, ask Flathub for the runtime with exactly that version, and
# install what it lists.
v=$(tr . - < /sys/module/nvidia/version)
refs=$(flatpak remote-ls --user --runtime --columns=ref flathub | grep -E "Platform\.GL(32)?\.nvidia-$v/" || true)
if [ -z "$refs" ]; then echo "Flathub has no NVIDIA runtime for driver $v yet."; exit 1; fi
echo "$refs"
# shellcheck disable=SC2086  # one ref per word, on purpose
flatpak install --user -y flathub $refs
```

Counts as done when this succeeds:

```bash
v=$(tr . - < /sys/module/nvidia/version 2>/dev/null) && [ -n "$v" ] && flatpak info --user "org.freedesktop.Platform.GL.nvidia-$v" >/dev/null 2>&1 && flatpak info --user "org.freedesktop.Platform.GL32.nvidia-$v" >/dev/null 2>&1
```

- The branch is read from Flathub, never guessed. These runtimes sit on branch 1.4 whatever runtime the app uses, and Steam's own warning suggests a branch (its runtime's) that does not exist.
- Run this again after a driver update, or run `flatpak update --user`.
- A brand-new driver can reach NVIDIA's repository days before Flathub has the matching runtime. Until then Flatpak apps render in software.
- To test: start a game, and `nvidia-smi` should list it as a process.

What this changes for later:

- These runtimes match the driver version exactly. After a driver update, run this step again (or `flatpak update`), or Flatpak games lose the graphics card.

### Controller access for Steam

`steam-devices` · MIT

Steam Input talks to controllers directly and creates a virtual gamepad through /dev/uinput. A Flatpak cannot install rules on the system, so without these Steam warns and gamepads misbehave. EPEL packages Valve's rules.

Needs first: EPEL and CRB.

```bash
# Install Valve's rules (EPEL).
sudo dnf install -y steam-devices
# Make udev apply them now.
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Counts as done when this succeeds:

```bash
rpm -q steam-devices >/dev/null 2>&1
```

- The rules grant `uaccess`: the person at the keyboard, and nobody else, may open the listed controllers. They add no group and open nothing wider.
- Unplug and replug the controller, then restart Steam.
- Phosphor Petra Installer 0.1 copied these rules from Valve's git by hand. EPEL now carries them, at the same commit; remove the old copies with `sudo rm /etc/udev/rules.d/60-steam-*.rules` if you have them.

To undo:

```bash
sudo dnf remove steam-devices
```

### Xbox controllers over Bluetooth

`xpadneo` · GPL-3.0

Over Bluetooth these controllers need xpadneo for correct buttons, rumble and battery level. It is a kernel module built here by DKMS.

Needs first: What drivers need to build.

```bash
# Bluetooth tools (GNOME already has them).
sudo dnf install -y bluez
# Fetch xpadneo at the commit that was read and built on Rocky 10, and run its
# installer, which registers the module with DKMS.
src=$(mktemp -d) && git clone -q https://github.com/atar-axis/xpadneo.git "$src" && git -C "$src" checkout -q 56b538d951300bf804f6631738603c5eb14c04f0
(cd "$src" && sudo ./install.sh)
sudo rm -rf "$src"
# Confirm it built.
sudo dkms status | grep hid-xpadneo
# If Secure Boot is on, ask the firmware to trust DKMS's signing key at the next
# restart, with a one-time code printed here. Otherwise nothing.
der=/var/lib/dkms/mok.pub
sb=$(sudo mokutil --sb-state 2>&1 || true)
state=$(sudo mokutil --test-key "$der" 2>&1 || true)
if ! grep -q "SecureBoot enabled" <<< "$sb"; then
  echo "Secure Boot is off, so there is no key to enrol now."
elif grep -qE "already enrolled|already in db" <<< "$state"; then
  echo "The firmware already trusts DKMS's key."
elif grep -q "already in the enrollment request" <<< "$state"; then
  if [ -s "$PETRA_WORK/mok.code" ]; then
    echo "DKMS's key is already waiting for the next restart. The code is still: $(cat "$PETRA_WORK/mok.code")"
  else
    echo "DKMS's key is already waiting for the next restart. Use the code you were given when it was requested. Lost it? In a terminal, sudo mokutil --list-new shows every key waiting, sudo mokutil --revoke-import cancels them all, and sudo mokutil --import FILE asks you to choose a new code for each one again."
  fi
elif grep -q "is not enrolled" <<< "$state"; then
  code=$(shuf -i 10000000-99999999 -n 1)
  sudo mokutil --generate-hash="$code" | tee "$PETRA_WORK/mok.hash" >/dev/null \
    && sudo mokutil --import "$der" --hash-file "$PETRA_WORK/mok.hash" \
    || { echo "The enrolment could not be prepared. In a terminal, run: sudo mokutil --import $der"; exit 1; }
  if [ -s "$PETRA_WORK/mok.code" ]; then
    echo "This code REPLACES the one printed earlier in this run, which no longer works."
  fi
  printf "%s\n" "$code" > "$PETRA_WORK/mok.code"
  echo
  echo "    WRITE THIS DOWN:  $code"
  echo
  echo "At the next restart a blue screen (MOK manager) appears. Choose Enroll MOK, Continue, Yes, type the code above, then Reboot."
else
  echo "mokutil says: $state"
  echo "DKMS's key cannot be enrolled, so its modules will not load with Secure Boot on. Stopping."
  exit 1
fi
```

Counts as done when this succeeds:

```bash
dkms status -m hid-xpadneo -k "$(uname -r)" 2>/dev/null | grep -c ": installed" >/dev/null
```

- The installer's warning 'Kernel uhid module not found' only means uhid is not loaded at that moment. `modinfo uhid` shows the kernel has it.
- Running the installer twice prints 'DKMS tree already contains'. That is the first run having worked, not a failure. Do not run its uninstall hint.
- Pair in Settings, Bluetooth: hold the pair button until the logo blinks fast.
- Wired USB is a different driver: see 'Xbox controllers over USB'.
- DKMS signs what it builds with its own key. With Secure Boot on, that key has to be enrolled once (this step does it) or the module will not load.
- A kernel module is one more thing DKMS rebuilds at every kernel update.

What this changes for later:

- Every kernel update rebuilds it (DKMS). It is pinned to a commit that was read and built; a much newer kernel may need a newer commit, which comes with an update to Phosphor Petra Installer. With Secure Boot on, the firmware trusts DKMS's own signing key from now on.

To undo:

```bash
sudo dkms remove hid-xpadneo --all
```

### Xbox controllers over USB (wired)

`xpad` · GPL-2.0-or-later

Red Hat builds Enterprise Linux 10's kernel without `xpad`, so an Xbox pad plugged in by cable gets no driver at all: no buttons, no rumble, nothing in Steam. paroj/xpad is the maintained copy of the kernel's own driver, with newer devices added, and DKMS rebuilds it for every kernel update.

Needs first: What drivers need to build.

```bash
# Fetch paroj/xpad at the commit that was read and built on Rocky 10.3, make the
# one-line fix this kernel needs, turn rumble and the player light on, and put it where
# DKMS looks.
src=$(mktemp -d)
git clone -q https://github.com/paroj/xpad.git "$src"
git -C "$src" checkout -q 574ae4ee61f5b460eec5238c874228f4d55211f4
# Red Hat's 6.12 kernel already has 6.16's timer_container_of; xpad's shim,
# which goes by the version number, would turn it back into from_timer,
# which this kernel no longer has. Only when the kernel lacks it:
line='#if LINUX_VERSION_CODE < KERNEL_VERSION(6,16,0)'
[ "$(grep -cxF "$line" "$src/xpad.c")" = 1 ] \
  || { echo "xpad.c is not the reviewed version. Stopping."; exit 1; }
sed -i 's/^#if LINUX_VERSION_CODE < KERNEL_VERSION(6,16,0)$/& \&\& !defined(timer_container_of)/' "$src/xpad.c"
grep -qxF "$line && !defined(timer_container_of)" "$src/xpad.c"
# Rocky's kernel has no joystick options at all, so the two that give xpad
# rumble and the player light are unset. Turn them on for this module only:
echo 'ccflags-y += -DCONFIG_JOYSTICK_XPAD_FF=1 -DCONFIG_JOYSTICK_XPAD_LEDS=1' >> "$src/Makefile"
rm -rf "$src/.git"
sudo rm -rf /usr/src/xpad-0.4
sudo install -d -m 755 /usr/src/xpad-0.4
sudo cp -r "$src"/. /usr/src/xpad-0.4/
sudo chmod -R u=rwX,go=rX /usr/src/xpad-0.4
rm -rf "$src"
# Build it for the running kernel and register it, so DKMS rebuilds it after every
# kernel update.
sudo dkms install -m xpad -v 0.4
# Load it now, if Secure Boot allows.
sudo modprobe xpad || echo "It will load after the restart below."
# If Secure Boot is on, ask the firmware to trust DKMS's signing key at the next
# restart, with a one-time code printed here. Otherwise nothing.
der=/var/lib/dkms/mok.pub
sb=$(sudo mokutil --sb-state 2>&1 || true)
state=$(sudo mokutil --test-key "$der" 2>&1 || true)
if ! grep -q "SecureBoot enabled" <<< "$sb"; then
  echo "Secure Boot is off, so there is no key to enrol now."
elif grep -qE "already enrolled|already in db" <<< "$state"; then
  echo "The firmware already trusts DKMS's key."
elif grep -q "already in the enrollment request" <<< "$state"; then
  if [ -s "$PETRA_WORK/mok.code" ]; then
    echo "DKMS's key is already waiting for the next restart. The code is still: $(cat "$PETRA_WORK/mok.code")"
  else
    echo "DKMS's key is already waiting for the next restart. Use the code you were given when it was requested. Lost it? In a terminal, sudo mokutil --list-new shows every key waiting, sudo mokutil --revoke-import cancels them all, and sudo mokutil --import FILE asks you to choose a new code for each one again."
  fi
elif grep -q "is not enrolled" <<< "$state"; then
  code=$(shuf -i 10000000-99999999 -n 1)
  sudo mokutil --generate-hash="$code" | tee "$PETRA_WORK/mok.hash" >/dev/null \
    && sudo mokutil --import "$der" --hash-file "$PETRA_WORK/mok.hash" \
    || { echo "The enrolment could not be prepared. In a terminal, run: sudo mokutil --import $der"; exit 1; }
  if [ -s "$PETRA_WORK/mok.code" ]; then
    echo "This code REPLACES the one printed earlier in this run, which no longer works."
  fi
  printf "%s\n" "$code" > "$PETRA_WORK/mok.code"
  echo
  echo "    WRITE THIS DOWN:  $code"
  echo
  echo "At the next restart a blue screen (MOK manager) appears. Choose Enroll MOK, Continue, Yes, type the code above, then Reboot."
else
  echo "mokutil says: $state"
  echo "DKMS's key cannot be enrolled, so its modules will not load with Secure Boot on. Stopping."
  exit 1
fi
```

Counts as done when this succeeds:

```bash
dkms status -m xpad -k "$(uname -r)" 2>/dev/null | grep -c ": installed" >/dev/null
```

- Plug the pad in by cable; `sudo dmesg | grep -i xpad` should name it, and Steam's controller settings should see it.
- Over Bluetooth a pad does not use this driver: see 'Xbox controllers over Bluetooth'. Microsoft's own wireless USB adapter needs yet another driver (xone), which is not set up here.
- The fix applied to xpad.c changes one `#if`, and only when the kernel already has the newer timer API. It belongs upstream in paroj/xpad.
- Rumble needs the kernel's ff-memless module, which Rocky installs by default. The compiler's 'may fall through' warnings are xpad's own and harmless.
- With Secure Boot on, DKMS's signing key must be enrolled once (this step does it, with a code it prints) or the module will not load.

What this changes for later:

- Every kernel update rebuilds it (DKMS). It is pinned to a commit that was read and built; a much newer kernel may need a newer commit, which comes with an update to Phosphor Petra Installer. With Secure Boot on, the firmware trusts DKMS's own signing key from now on.

To undo:

```bash
sudo dkms remove -m xpad -v 0.4 --all
sudo rm -rf /usr/src/xpad-0.4
```

### ProtonPlus

`protonplus` · GPL-3.0

Some games need a newer or patched Proton than Steam ships. ProtonPlus downloads those builds into Steam's own folder.

Needs first: Flathub, for your user, Steam.

```bash
# Install it for your user only, from Flathub.
flatpak install --user -y flathub com.vysp3r.ProtonPlus
```

Counts as done when this succeeds:

```bash
flatpak info --user com.vysp3r.ProtonPlus >/dev/null 2>&1
```

- Start Steam once first, or ProtonPlus finds nowhere to install to.
- Use this or Flathub's Proton-GE extension, not both: two copies.
- Check who publishes a Flatpak before trusting it: its Flathub page shows a verified badge when the publisher is the project itself.

To undo:

```bash
flatpak uninstall --user com.vysp3r.ProtonPlus
```

### MangoHud and gamescope for Steam

`steam-overlays` · MIT (MangoHud), BSD-2-Clause (gamescope)

Inside the sandbox these are Vulkan layers, and a layer loads only if its branch matches the runtime Steam itself runs on.

Needs first: Flathub, for your user, Steam.

```bash
# Ask Steam which runtime it uses and install both layers on that branch.
branch=$(flatpak info --user --show-runtime com.valvesoftware.Steam | cut -d/ -f3)
echo "Steam runs on runtime $branch"
flatpak install --user -y flathub "org.freedesktop.Platform.VulkanLayer.MangoHud//$branch" "org.freedesktop.Platform.VulkanLayer.gamescope//$branch"
```

Counts as done when this succeeds:

```bash
flatpak list --user --runtime --columns=application 2>/dev/null | grep -c VulkanLayer.MangoHud >/dev/null
```

- These follow Steam's runtime branch (26.08, say). The NVIDIA runtime does not: it stays on 1.4. Those are the only two numbers to keep apart.
- To use the overlay, set a game's launch options to: MANGOHUD=1 %command%

### Heroic Games Launcher

`heroic` · GPL-3.0

An open launcher for the stores that have no Linux client of their own.

Needs first: Flathub, for your user.

```bash
# Install it for your user only, from Flathub.
flatpak install --user -y flathub com.heroicgameslauncher.hgl
```

Counts as done when this succeeds:

```bash
flatpak info --user com.heroicgameslauncher.hgl >/dev/null 2>&1
```

- Check who publishes a Flatpak before trusting it: its Flathub page shows a verified badge when the publisher is the project itself.

To undo:

```bash
flatpak uninstall --user com.heroicgameslauncher.hgl
```

## Media server

Jellyfin serving one folder to your home network.

From the Phosphor suite, offered on this page too: Phosphor Host.

### Jellyfin server

`jellyfin` · GPL-2.0-only (Jellyfin); its FFmpeg decodes patent-encumbered formats · **patents** · in Add-ons

Jellyfin streams your films, shows and music to every screen in the house, with no account anywhere. RPM Fusion packages it for Enterprise Linux 10: it runs as a system service, as a user of its own that cannot see your files until you say so, uses the graphics card directly, and updates with `dnf upgrade`.

Terms: <https://rpmfusion.org/FAQ#Free_repository>

Needs first: RPM Fusion free.

```bash
# If EPEL's reduced FFmpeg is installed, put the full one in its place, in one go.
if rpm -q ffmpeg-free >/dev/null 2>&1 || rpm -q libavcodec-free >/dev/null 2>&1; then
  sudo dnf install -y ffmpeg --allowerasing
fi
# Install the server and its web page.
sudo dnf install -y jellyfin
# The package lets Jellyfin's user mount and unmount anything as root, with no password.
# Nothing here needs that, so those two lines are switched off.
if sudo test -f /etc/sudoers.d/jellyfin-sudoers; then
  sudo sed -i -E 's#^(jellyfin ALL=.*NOPASSWD: /bin/u?mount)$#\# off (Phosphor Petra Installer): \1#' /etc/sudoers.d/jellyfin-sudoers
  sudo visudo -cf /etc/sudoers.d/jellyfin-sudoers
fi
# Start it now and at every boot.
sudo systemctl enable --now jellyfin
# Wait until it says it is healthy, for up to three minutes. The first start builds its
# database and must not be interrupted.
for _ in $(seq 90); do
  state=$(curl -fsS -m 2 http://localhost:8096/health 2>/dev/null || true)
  if [ "$state" = Healthy ]; then break; fi
  sleep 2
done
echo "Jellyfin: ${state:-no answer}"
[ "$state" = Healthy ]
```

Counts as done when this succeeds:

```bash
rpm -q jellyfin-server jellyfin-web >/dev/null 2>&1 && systemctl is-enabled --quiet jellyfin
```

- Then open http://localhost:8096, make your account, and add libraries by their real paths (after 'Give Jellyfin its media folder'). Paths are case-sensitive.
- Its state is in /var/lib/jellyfin and /etc/jellyfin: users, watch history, metadata. Back those up; they are not stored with the media.
- For hardware transcoding on NVIDIA: with the driver installed, Dashboard, Playback, Transcoding, NVENC. The RPM needs no separate NVIDIA runtime.
- Also run 'Never suspend', or the server sleeps with the desktop.

What this changes for later:

- Jellyfin starts at every boot and runs with nobody logged in. Until the firewall step, only this computer can reach it.
- ffmpeg comes from RPM Fusion from now on, in place of ffmpeg-free.

To undo:

```bash
sudo systemctl disable --now jellyfin
sudo dnf remove jellyfin jellyfin-server jellyfin-web
Its state stays in /var/lib/jellyfin and /etc/jellyfin until you delete it.
```

### Give Jellyfin its media folder

`jellyfin-access` · acl (GPL-2.0-or-later), systemd (LGPL-2.1-or-later)

Jellyfin runs as a user of its own that cannot see your drives. This lets that user read one folder, and has systemd show it to the service read-only, so a bug or a bad plugin cannot change or delete your library.

Needs first: Jellyfin server.

You are asked for: Media folder (The folder holding your library.)

```bash
# Let Jellyfin's user read that folder, now and for files added later, and make it
# read-only for the service.
sudo bash "$PETRA_HELPERS"/jellyfin-folder allow <media_path>
```

Counts as done when this succeeds:

```bash
grep -qsxF -- @{media_line} /etc/systemd/system/jellyfin.service.d/petra-media.conf
```

- Run it again with another path for a second folder.
- Read-only means Jellyfin cannot save artwork next to your files; it keeps artwork in its own folder instead.
- A big library takes a minute: every file gets the access rule.

What this changes for later:

- Every file in that folder gets an access rule that lets Jellyfin's user read it, and files added later inherit it.

To undo:

```bash
Delete /etc/systemd/system/jellyfin.service.d/petra-media.conf, then:
sudo setfacl -R -x u:jellyfin -x d:u:jellyfin FOLDER
sudo systemctl daemon-reload && sudo systemctl restart jellyfin
```

### Open Jellyfin to your home network

`jellyfin-firewall` · firewalld (GPL-2.0-or-later), already installed

Rocky's firewall blocks the port, so the server answers on the computer itself and nowhere else: phones and TVs just time out. This rule admits your home network and still refuses everything else.

You are asked for: Home network (Addresses allowed to connect.)

```bash
# Check the firewall is on.
systemctl is-active --quiet firewalld \
  || { echo "The firewall is not running, so there is no port to open."; exit 1; }
# Allow TCP 8096 from that network, permanently.
sudo firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="192.168.1.0/24" port port="8096" protocol="tcp" accept'
# Apply it and show the rules now in force.
sudo firewall-cmd --reload && sudo firewall-cmd --list-rich-rules
```

- Test from a phone's browser first, on Wi-Fi: http://<this computer>:8096. A phone on mobile data is outside your network and will always fail.
- A device on a guest network or a second router has an address in a different range, and this rule does not cover it.
- Remote access belongs to Tailscale, not to a port opened on your router.

What this changes for later:

- The port stays open to the addresses you gave, at every boot, until the rule is removed (see To undo).

To undo:

```bash
sudo firewall-cmd --permanent --remove-rich-rule='<the rule shown above>'
sudo firewall-cmd --reload
```

