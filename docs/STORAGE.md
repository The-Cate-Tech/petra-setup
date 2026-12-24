# Storage

Seven steps under **Storage**, from harmless to serious:

| Step | What it does | Can it lose data? |
|---|---|---|
| See your drives clearly | GNOME Disks, drive-health tools, a `drives` command | No |
| Mount a drive that has files on it | Mounts an existing filesystem at every boot | No |
| Stop mounting a drive | Unmounts it and removes its `/etc/fstab` line | No: the drive's files stay |
| Format a drive | Erases a drive, makes one filesystem, mounts it | **Yes: erases the drive** |
| Combine drives into one | Erases two or more drives and joins them (LVM) | **Yes: erases every drive picked** |
| Take apart a storage pool | Deletes a pool, leaves its drives blank | **Yes: erases the pool** |
| Give the system volume more room | Grows `/` into free space beside it | No, but **it cannot be undone** |

## The rule

**The drive your system runs from is never offered for erasing.** Petra Setup works out
which drive that is every time it looks: every disk under `/`, `/boot`, `/boot/efi`,
`/home` and the other system folders, and under any active swap, followed down through
LVM, RAID and encryption. It also never offers a drive with anything mounted on it,
anything in use as swap, or anything belonging to a storage pool, a RAID array or an
encrypted volume.

The only step that changes the system drive is "Give the system volume more room", and
it only adds free space that is already there.

## What happens when you erase something

1. **You pick from a list** that shows each drive's model, size, serial number and what
   is on it now: `CT1000MX500SSD1 · 931.5G · SATA · serial 2101E5A0C0DE · blank`. Check
   the model and serial against the label on the drive. Never go by `sda`/`sdb`: those
   letters are handed out afresh at every boot and really do move.
2. **You type a word.** `ERASE` (or `GROW`). It is never filled in for you, and a profile
   never stores it.
3. **A last look.** Before the run starts, a window names every drive that will be
   changed, by model, size and serial, and asks once more.
4. **Each command waits for you**, even if you turned off "Ask before each command".
5. **The drive is checked again** the moment before it is erased (`petra-disk check`).
   If it changed since the list was drawn (something mounted it, a different drive is
   now at that address), nothing is erased.

All of this is done by one script, `petra_setup/helpers/petra-disk`. The window has a
button on each storage step that shows it, and an exported script contains it in full.

## Formatting

One partition across the whole drive (GPT), then one of:

- **XFS**: Rocky's own choice. Fast and robust. Cannot be shrunk later.
- **ext4**: the most widely understood Linux filesystem. Can be shrunk from a live USB.
- **exFAT**: for a drive that also goes to Windows or a Mac. No Linux permissions, no
  SELinux labels, and it cannot hold restore points.

The new filesystem is mounted at every boot under `/mnt/<name>` and you are made its
owner, so you can save to it without `sudo`.

## Mounting

Every mount Petra Setup adds to `/etc/fstab` looks like:

```
UUID=… /mnt/storage xfs defaults,nofail,x-systemd.device-timeout=90s,x-gvfs-show,x-gvfs-name=Storage 0 0
```

- `UUID=` names the filesystem itself, so it does not matter which port the drive is in.
- `nofail`: if the drive is missing, the computer still starts.
- `x-systemd.device-timeout=90s`: a slow drive gets a minute and a half to answer. Startup does
  not wait for it, because of `nofail`. Up to 0.3.1 this was 10 seconds, which a hard drive can
  miss, and then it stays unmounted until the next start. "Check everything" finds such lines
  and gives the one command that corrects them.
- `x-gvfs-show`: GNOME Files shows the drive in its sidebar.

Before `/etc/fstab` changes, the new line is tested on its own, the file is copied to
`/etc/fstab.petra-setup.bak`, and if the file does not parse afterwards the copy is put
back. Windows drives (NTFS, exFAT) are mounted with you as their owner, because they have
no Linux owners of their own.

### If the computer stops at "Cannot open access to console, the root account is locked"

A line in `/etc/fstab` points at something that is not there and has no `nofail`. From
the Rocky live USB:

```bash
sudo -i
vgchange -ay
mkdir -p /mnt/sysroot && mount /dev/rl/root /mnt/sysroot
nano /mnt/sysroot/etc/fstab          # fix or comment out the line; blkid shows real UUIDs
umount /mnt/sysroot && reboot
```

## Storage pools

A pool joins two or more drives into one (with LVM, which Rocky's installer already
uses):

| Layout | Space | If one drive dies |
|---|---|---|
| Spanned | all drives added together | everything in the pool is lost |
| Striped | all drives added together, and faster | everything in the pool is lost |
| Mirror (two drives) | the size of the smaller drive | nothing is lost; replace the drive |

**A pool is not a backup.** Even a mirror only protects against a drive dying, not
against a deleted file, a bad update, theft or fire.

Useful commands: `sudo lvs -a -o name,size,segtype,copy_percent,devices` (a mirror's
`copy_percent` should be 100), `sudo vgs`, `sudo pvs`.

## Growing the system volume

Rocky's automatic layout gives `/` 70 GiB and everything else to `/home`. Drivers,
kernels and system-wide apps live on `/`.

**If the volume group has free space** (`sudo vgs` shows `VFree` above zero), "Give the
system volume more room" grows `/` into it while the computer runs. XFS can grow but
never shrink, so the space stays with `/`.

**Petra Setup never adds another drive to the system's volume group.** It would work,
and it would make the system depend on two drives: if either died, the system would go
with it.

### Taking space from /home

With no free space, space has to come from `/home`, and XFS cannot shrink, so `/home`
has to be copied somewhere, removed, made again smaller, and copied back. That cannot
be done while you are logged in, so **"Take room from /home for /"** does it in two
halves, with a second drive (XFS, ext4 or Btrfs, not part of the system's volume group)
holding the copy in between.

**On the running system**, the step (or `petra-home-move prepare DEST SIZE`) checks
that `/` and `/home` are XFS or ext4 volumes in one LVM group, that the new size leaves
`/home` room for its files plus a tenth plus 1 GiB, and that the copy drive has room;
then copies `/home` there and leaves, beside the copy, a `plan` file and a copy of the
script. Nothing on the system drive changes. Run it again just before restarting: it
copies only what changed. `petra-home-move plan DEST SIZE` shows the sizes and changes
nothing.

**From the Rocky live USB**, open the copy drive in Files and run the two commands the
step printed:

```bash
sudo bash /run/media/liveuser/<drive>/petra-home-move/petra-home-move finish --dry-run
sudo bash /run/media/liveuser/<drive>/petra-home-move/petra-home-move finish
```

`finish` refuses to start unless: it is on the live USB; the plan is complete and every
value in it is plain (it is read, never run); the system volume has the UUID and machine
id the plan recorded; no volume of the group is mounted; and the copy is not on a disk
of that group. Then it:

1. mounts the old `/home` read-only, copies what changed since `prepare`, and compares
   the copy with `/home` file by file (rsync finds nothing to change, and the counts
   match). Any difference stops it with nothing changed;
2. checks the new `/home` will hold the files, shows the plan, and waits for **MOVE**
   typed at the keyboard (not piped);
3. saves the LVM layout beside the copy (`lvm-before.vg`), removes the old `/home`
   volume, grows `/` and its filesystem, and makes a new `/home` volume from the rest,
   tagged `petra_home_move`, with the same filesystem as before;
4. puts the new `/home` UUID into `/etc/fstab` (the old file is kept as
   `/etc/fstab.before-petra-home-move`; only the `/home` line changes);
5. copies everything back, compares again file by file, and sets `/.autorelabel`.

If the power goes or something stops it, run `finish` again: it reads from LVM where
it got to (old `/home` still there, removed, or the tagged new one) and carries on. A
`/home` volume that is neither the planned one nor tagged is refused, not guessed at.
The copy is never deleted: remove it yourself once you have restarted and checked.

With an encrypted system drive, unlock it in Files on the live USB first.

**Not yet run on a real computer.** The whole move passes on real LVM volumes in CI
(tests/rocky/test-home-move-lvm.sh: files byte for byte, hard and symbolic links,
ACLs, extended attributes, owners, carrying on after a cut), but not yet from a real
live USB on a real system drive.

#### Trying it on a virtual machine first

1. Make a VM (GNOME Boxes or virt-manager) with a 100 GB disk and a second 20 GB disk,
   and install Rocky Linux 10 with the automatic layout (`/` 70 GiB, `/home` the rest).
2. Log in, put some files in your home folder, and note `df -h / /home`.
3. Format and mount the second disk with Petra Setup ("Format a drive", "Mount a
   drive"), then run "Take room from /home for /" with, say, `90G`.
4. Attach the Rocky live ISO, start from it, open the second disk in Files, and run the
   dry run, then `finish`. Type MOVE.
5. Restart from the disk. Expect a relabel and one automatic restart, then check
   `df -h / /home`, your files, and `cat /etc/petra-home-move.conf`.
6. To test carrying on: start again from the live ISO and run the same "Take room"
   step to a larger size, and switch the VM off during `finish` right after "Removing
   the old /home volume"; start the live ISO again and run `finish` once more.

#### Doing it by hand

The same procedure, as it was done by hand on the machine Petra Setup was written on:

1. On the running system, copy `/home` to another drive:
   `sudo rsync -aAXH --info=progress2 /home/ /mnt/other/home-copy/`
2. Start from the Rocky live USB. `hostname` must say `localhost-live`. `sudo -i`.
3. `vgchange -ay rl`. Mount `/` at `/mnt/sysroot`, the old `/home` read-only at
   `/mnt/oldhome`, and the drive with the copy (find it by model in `lsblk`, not by
   letter) at `/mnt/other`.
4. Copy once more, now that nothing is changing, then check: this must print **nothing**:
   `rsync -aAXHn --itemize-changes /mnt/oldhome/ /mnt/other/home-copy/`
5. Point of no return: `umount /mnt/oldhome`, then `lvremove /dev/rl/home`.
6. `lvextend -L 150G /dev/rl/root` (the new total size) and `xfs_growfs /mnt/sysroot`.
7. `lvcreate -l 100%FREE -n home -Wy -y rl`, then `mkfs.xfs -f /dev/rl/home`.
8. **Put the new `/home` UUID (`blkid /dev/rl/home`) into `/mnt/sysroot/etc/fstab`.**
   Skipping this is what causes the "root account is locked" loop above.
9. Mount the new home at `/mnt/sysroot/home`, copy back with
   `rsync -aAXH --numeric-ids /mnt/other/home-copy/ /mnt/sysroot/home/`, run
   `touch /mnt/sysroot/.autorelabel`, unmount everything and restart. The first start
   relabels files for SELinux and restarts once by itself.

Better still, next time: in the installer choose **Custom** and give `/` 150 to 250 GiB
yourself. A bare number in the size box means megabytes; write `150 GiB`.
