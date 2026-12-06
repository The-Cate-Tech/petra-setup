# Restore points

A restore point is a copy of your system as it was at one moment, kept on another
drive. If an update, a driver or a change breaks something, you can take back one file,
or put the whole system back as it was.

Petra Setup's restore points work the way Timeshift's do in its rsync mode (Timeshift
itself is not available for Rocky 10): each one looks like a complete copy of the
system, but every file that did not change since the one before is a hard link to it, so
a new restore point costs only the space of what changed. The first one copies
everything and takes a while; the next ones take a minute or two.

## Setting them up

Under **Restore points**, the step "Restore points" asks for:

- **Where to keep them**: a drive that is not the system drive, mounted, with XFS,
  ext4 or Btrfs on it. (If you have none, format one under Storage first.) A copy on
  the same drive as the system would be lost with it.
- **How many to keep**: the newest automatic ones are kept, seven by default. Older
  ones are removed. Ones you take by hand, and the ones taken before a Petra Setup run,
  stay until you delete them.
- **What to include**: the system only (as Timeshift does), or the system and everyone's
  personal files.

It installs `petra-restore-point` (a shell script, in `/usr/local/sbin`), a daily timer,
and takes the first restore point.

### Why the system only, by default

If Wednesday's update breaks something and you go back to Tuesday, you want Tuesday's
system and Wednesday's documents. Restore points are for undoing changes to the system;
**they are not a backup of your files**, even with personal files included, because they
live inside the same computer. A fire, a thief or a power surge takes both. Keep a
backup of your files somewhere else as well.

### What is never copied

Things the system rebuilds at every start (`/proc`, `/sys`, `/run`, `/dev`, `/tmp`),
package caches, other drives under `/mnt` and `/media`, the swap file, and container and
virtual-machine storage (`/var/lib/docker`, `/var/lib/containers`,
`/var/lib/libvirt/images`), which is large and needs a backup of its own. With personal
files included: caches, the bin, and Steam's game folders (Steam downloads games again
by itself).

## When they are taken

- Every day, by a systemd timer, at low priority. If the computer was off, the missed
  one is taken at the next start.
- Before every Petra Setup run that changes the system, once restore points are set up
  (untick "Restore point first" in the window, or pass `--no-restore-point`).
- Whenever you press "Take one now", run the step "Take a restore point now", or type
  `sudo /usr/local/sbin/petra-restore-point create "before trying something"`.

If the drive is not connected, no restore point is taken and the reason is logged. It
never writes into the empty folder an unplugged drive leaves behind.

## Getting a file back

In the window: **Your restore points** → Show them → pick one → "Get a file back…" → type the
file's full path as it was then, for example `/etc/fstab` or `/home/you/notes.txt`. It
is copied to `~/Restored/<restore point>/<path>`, owned by you, and the folder opens.
Your current file is not touched: compare the two and move the old one into place
yourself if it is the one you want.

In a terminal:

```bash
sudo /usr/local/sbin/petra-restore-point list
sudo /usr/local/sbin/petra-restore-point restore-file 2026-12-06_09-14-02 /etc/fstab
```

## Putting a whole system back

Use this when the computer no longer starts properly, or an update broke it badly.

1. Start from the Rocky Linux live USB and open a terminal.
2. Find and mount the system's volumes (`lsblk -f` shows them):

   ```bash
   sudo vgchange -ay
   sudo mkdir -p /mnt/sysroot
   sudo mount /dev/rl/root /mnt/sysroot
   sudo mount /dev/nvme0n1p2 /mnt/sysroot/boot          # the 1-2 GB xfs partition
   sudo mount /dev/nvme0n1p1 /mnt/sysroot/boot/efi      # the small vfat partition
   ```

   Your names may differ: `rl` is the volume group, and the partitions are the ones on
   the system drive.
3. Open the restore-point drive in Files (it appears under `/run/media/liveuser/`), then
   in the terminal:

   ```bash
   cd /run/media/liveuser/<drive>/petra-restore-points
   ls */                                   # one folder per computer, then restore points
   sudo bash petra-restore-point restore --from <computer>/<restore point> --to /mnt/sysroot
   ```

4. Unmount and restart. The first start relabels files for SELinux (a few minutes) and
   restarts itself once.

`restore` copies `/`, `/boot` and `/boot/efi` back as they were, deleting files that
were added since, and leaves alone everything restore points do not copy (other drives,
container storage, and `/home` unless personal files were included).

This is for the same disks. If the system drive was replaced, or Rocky was installed
again, the filesystems have new UUIDs that the restored `/etc/fstab` and boot entries
would not know, so `restore` stops and says to use `--new-install`, below.

## Onto a replacement drive

Use this when the system drive died, or you moved the system to a new one.

1. Install Rocky Linux on the new drive, the same major version as the restore point
   (10 for a Rocky 10 system), with the installer's normal layout. Any user name will
   do: your own comes back from the restore point. Start it once to see it boots.
2. Start from the live USB, mount the new install as in "Putting a whole system back",
   step 2 (`lsblk -f` shows the new drive's names), and open the restore-point drive.
3. Restore, adding `--new-install`:

   ```bash
   cd /run/media/liveuser/<drive>/petra-restore-points
   sudo bash petra-restore-point restore --from <computer>/<restore point> --to /mnt/sysroot --new-install
   ```

4. Unmount and restart. The first start relabels files for SELinux and restarts once.

What happens:

- **Kept from the new install**, because they describe the new drive: `/etc/fstab`,
  `/etc/crypttab`, the LVM devices file, the kernel command line (`/etc/kernel/cmdline`
  and `GRUB_CMDLINE_LINUX`), `/boot` with its boot loader, and the EFI partition.
- **Restored**: everything else, including the machine id, so daily restore points
  carry on in the same folder, and your users, settings and installed software.
- **Merged**: lines in the old `/etc/fstab` and `/etc/crypttab` for *other* drives come
  back as they were if the drive is connected, commented out (`# not connected when
  restored:`) if not, and commented out if the new install already uses that mount
  point. LVM disks the old system used, if connected, are added to the new devices
  file. Kernel arguments that do not name a disk (`rd.driver.blacklist=nouveau`, say)
  are kept; those that do (`root=`, `rd.lvm.lv=`, `resume=`, `rd.luks.uuid=`) are the
  new install's.
- **Rebuilt**, from inside the restored system: a boot entry and an initramfs for each
  restored kernel, with the new command line, and the newest one as the default. The
  new install's own kernel goes, because the restore replaced its modules.

It refuses a different major version, a different processor architecture, and a new
install whose `/boot` or EFI partition is not mounted. If rebuilding the boot entries
fails it says so and asks you not to restart. Network settings tied to the old network
card's name may need a look; a card with a new name gets an automatic connection.

## Managing them

The tool lives in `/usr/local/sbin`, which Rocky's `sudo` does not search, so give it its
full path (or use `petra-setup restore-points` to list them).

```bash
sudo /usr/local/sbin/petra-restore-point list                       # newest first
sudo /usr/local/sbin/petra-restore-point delete 2026-12-01_03-12-44 # files shared with others stay with them
sudo systemctl list-timers petra-restore-point      # when the next one is due
journalctl -u petra-restore-point                   # what the daily one said
```

Settings live in `/etc/petra-restore-point.conf`. To change the drive, the number kept
or what is included, run the "Restore points" step again.

The restore points live in `<drive>/petra-restore-points/<machine id>/`, readable by
root only, because they hold a copy of `/etc/shadow` and other private files. A copy of
`petra-restore-point` and a README sit beside them, so the live USB needs nothing
installed; each new restore point refreshes that copy if the tool was updated.

## How it was tested

`tests/rocky/test-restore-point.sh` runs in a Rocky Linux 10.3 container against an XFS
drive image: configure, two restore points sharing unchanged files, `/home` left out by
default, pruning to the number kept while keeping hand-made ones, getting a file back
into `~/Restored` owned by its person, refusing `..` in paths, a whole-system restore
into a scratch copy (files added later removed, `.autorelabel` set), and refusing to
write when the drive is unplugged. 36 checks, all passing on 2026-12-06.

`tests/rocky/test-restore-new-install.sh` installs a minimal Rocky 10.3 with two kernels
(dnf `--installroot`), makes its restore point, and restores it onto a "fresh install"
on three loop images with its own machine id, UUIDs, LVM devices file, command line,
boot loader, and a kernel newer than the restore point's. 42 checks, all passing on
2026-12-06: the plain restore refuses and names `--new-install`; another major version
is refused; fstab, crypttab and the devices file keep the new drive and carry over a
connected data drive and LVM disk; driver arguments are carried over and disk arguments
are not; a boot entry with the new root and a fresh initramfs (which can mount XFS) is
made for each restored kernel; the new install's own entries, kernel and rescue image
are gone; the newest restored kernel is the default; the boot loader is untouched; and
nothing is left mounted.

Not yet tested on real hardware: a full restore from a live USB onto a real installed
system, either way. The test container has no device-mapper, so a new install on LVM
or LUKS was represented by its files, not by real volumes; dracut ran in a container
and fell back to a generic initramfs, where on a live USB it builds one for the
computer's own hardware.
