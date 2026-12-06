# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Storage: see, mount, format, pool, stop mounting, and grow the system volume.

The rule every step here follows (docs/STORAGE.md): the drive holding the running system
is never offered for erasing. The only step that touches it is "Give the system volume
more room", which adds free space that is already next to the system volume and nothing
else. Every destructive command goes through helpers/petra-disk, which looks at the drive
again immediately before it acts and refuses if anything changed.
"""

from ..stepkit import FS_CHOICES, OK, Cmd, Param, Step
from ..system import GIB, SysInfo, human

MOUNTPOINT = r"/mnt/[A-Za-z0-9][A-Za-z0-9_.-]{0,40}"
NAME = r"([A-Za-z0-9][A-Za-z0-9_.-]{0,30})?"
LABEL = r"[A-Za-z0-9][A-Za-z0-9_-]{0,10}"
DISK = "sudo bash @{helper:petra-disk}"
ERASE_WARNING = ("Everything on the drive is erased: every file, every partition. There "
                 "is no undo, and file-recovery tools will not bring it back.")


def _has_mountable(info: SysInfo) -> tuple[str, str]:
    if not info.mountable():
        return ("na", "No unmounted drive with a filesystem on it was found. A blank drive "
                      "is not listed here: use 'Format a drive' for that.")
    return OK


def _has_erasable(count: int):
    def check(info: SysInfo) -> tuple[str, str]:
        if len(info.erasable()) < count:
            what = "a drive" if count == 1 else f"{count} drives"
            return ("na", f"This needs {what} that nothing is using. The system drive is "
                          "never offered, nor is anything mounted or in use.")
        return OK
    return check


def _has_fstab_mounts(info: SysInfo) -> tuple[str, str]:
    if not info.fstab_mounts():
        return ("na", "No drive besides the system's own is set to mount at boot.")
    return OK


def _has_pools(info: SysInfo) -> tuple[str, str]:
    if not info.pools():
        return ("na", "No storage pool was found that is unmounted and not the system's.")
    return OK


def _root_has_room(info: SysInfo) -> tuple[str, str]:
    root = info.root_lvm()
    if not root:
        return ("na", "The system volume is not an LVM volume, so this step cannot grow it.")
    if root["root_fs"] not in ("xfs", "ext4"):
        return ("na", f"The system volume is {root['root_fs'] or 'unknown'}, which this "
                      "step does not grow.")
    if root["free_bytes"] < GIB:
        return ("na", "There is no free space next to the system volume: the installer "
                      "gave it all to /home. docs/STORAGE.md explains how to move space "
                      "from /home, which has to be done from the live USB.")
    return OK


def _home_movable(info: SysInfo) -> tuple[str, str]:
    root = info.root_lvm()
    if not root:
        return ("na", "The system volume is not an LVM volume.")
    if not root["home_lv"]:
        return ("na", "/home is not a volume of its own beside /, so there is no space to "
                      "move.")
    if root["root_fs"] not in ("xfs", "ext4") or root["home_fs"] not in ("xfs", "ext4"):
        return ("na", "Only XFS and ext4 are handled.")
    if not info.storage_targets():
        return ("blocked", "/home is copied to another drive first, and none is mounted. "
                           "Mount or format one (XFS, ext4 or Btrfs) under Storage.")
    return OK


def _home_move_values(values: dict, info: SysInfo) -> dict:
    root = info.root_lvm()
    if not root:
        return {}
    wanted = int(values["root_size"][:-1]) * GIB
    total = root["root_bytes"] + root["home_bytes"] + root["free_bytes"]
    used = int(info.home_used_gb * GIB)
    if wanted <= root["root_bytes"]:
        raise ValueError(f"/ is already {human(root['root_bytes'])}. Give a larger size.")
    if total - wanted < used + used // 10 + GIB:
        raise ValueError(f"That would leave /home {human(max(0, total - wanted))}, but its "
                         f"files take {human(used)}. Choose a smaller size.")
    free = info.free_bytes.get(values["dest"])
    if free is not None and free < used + used // 20:
        raise ValueError(f"{values['dest']} has {human(free)} free; the copy of /home needs "
                         f"{human(used)}.")
    return {}


def _pool_values(values: dict, info: SysInfo) -> dict:
    disks = values["disks"]
    if values["layout"] == "mirror" and len(disks) != 2:
        raise ValueError("A mirror is made of exactly two drives.")
    if values["name"] in info.vg_names():
        raise ValueError(f"There is already a volume group called {values['name']}.")
    return {}


def _grow_values(values: dict, info: SysInfo) -> dict:
    root = info.root_lvm()
    size = values["size"]
    if size != "all":
        number, unit = float(size[:-1]), size[-1]
        wanted = number * (GIB if unit == "G" else GIB * 1024)
        if root and wanted > root["free_bytes"]:
            raise ValueError(f"Only {human(root['free_bytes'])} is free next to the "
                             "system volume.")
    return {}


STEPS = (
    Step(
        id="drive-tools", group="storage", title="See your drives clearly",
        summary="GNOME Disks, drive health, and a `drives` command that maps every disk.",
        why="GNOME Files never shows device names, and a storage pool can make a disk "
            "seem to vanish. Disks shows each drive, its partitions and where they are "
            "mounted; `drives` prints the same map in a terminal, with serial numbers; "
            "smartctl reads a drive's own health report.",
        license="GPL-2.0-or-later (GNOME Disks, smartmontools)",
        check="rpm -q gnome-disk-utility smartmontools >/dev/null 2>&1 && "
              "grep -qs 'alias drives=' ~/.bashrc",
        commands=(
            Cmd("sudo dnf install -y gnome-disk-utility smartmontools",
                "Install GNOME Disks and the drive-health tools."),
            Cmd("grep -qs 'alias drives=' ~/.bashrc || printf '%s\\n' "
                "\"alias drives='lsblk -o NAME,SIZE,MODEL,SERIAL,FSTYPE,MOUNTPOINTS'\" "
                ">> ~/.bashrc",
                "Add the `drives` command to your shell. Open a new terminal to use it."),
        ),
        notes=("Disks can format and delete. Before anything destructive, identify the "
               "drive by model and serial number, never by its sdX letter.",
               "`sudo smartctl -H /dev/sdX` says whether a drive thinks it is failing."),
        undo=("sudo dnf remove gnome-disk-utility smartmontools",
              "sed -i '/alias drives=/d' ~/.bashrc"),
        recommended=True,
    ),
    Step(
        id="mount-drive", group="storage", title="Mount a drive that has files on it",
        summary="Mount an existing filesystem at every boot, by UUID, and show it in Files.",
        why="Names like /dev/sdc are handed out afresh at every boot and really do move. A "
            "UUID names the filesystem itself. `nofail` stops a missing drive from dropping "
            "the boot into emergency mode, and `x-gvfs-show` makes GNOME Files list a "
            "drive that lives under /mnt, which it otherwise hides. Windows (NTFS and "
            "exFAT) drives are mounted with you as their owner, since they have no Linux "
            "permissions of their own.",
        license="util-linux (GPL-2.0-or-later), ntfs-3g (GPL-2.0-or-later)",
        params=(
            Param("uuid", "Drive", "Only filesystems that are not mounted, not already in "
                  "/etc/fstab, and not on the system drive are listed.", kind="choice",
                  choices_from="mountable"),
            Param("mountpoint", "Mount at", "A folder under /mnt.", pattern=MOUNTPOINT,
                  example="/mnt/storage"),
            Param("name", "Name in Files", "Optional. Letters, digits, - _ and . only.",
                  pattern=NAME, example="Storage-8TB"),
        ),
        check="findmnt -n @{mountpoint} >/dev/null 2>&1",
        commands=(
            Cmd("fs=$(lsblk -no FSTYPE /dev/disk/by-uuid/@{uuid})\n"
                "if [ \"$fs\" = ntfs ]; then\n"
                "  rpm -q ntfs-3g >/dev/null 2>&1 || sudo dnf install -y ntfs-3g\n"
                "fi",
                "A Windows NTFS drive needs ntfs-3g (from EPEL on Rocky; Fedora has it); anything else needs nothing."),
            Cmd(f"{DISK} mount @{{uuid}} @{{mountpoint}} @{{name}}",
                "Test the new /etc/fstab line by itself, keep a copy of fstab, add the line, "
                "check the whole file still parses (or put the copy back), and mount it."),
        ),
        requires=("epel",), when=_has_mountable,
        notes=(
            "A wrong line in /etc/fstab without `nofail` stops the boot at 'Cannot open "
            "access to console, the root account is locked'. The fix is from the live "
            "USB: mount the system volume and correct the line (docs/STORAGE.md).",
            "This step never formats, partitions or resizes.",
            "The UUID is read by Petra Setup and written out in full. Building the line with "
            "`$(blkid ...)` writes an empty UUID if blkid prints nothing.",
            "`findmnt A B` does not check two mounts: it looks for device A mounted at B, "
            "and prints nothing. Check one path at a time, or use `mountpoint <path>`.",
        ),
        undo=("Use 'Stop mounting a drive'.",),
    ),
    Step(
        id="unmount-drive", group="storage", title="Stop mounting a drive",
        summary="Unmount a drive and take it out of /etc/fstab. Its files stay on it.",
        why="Before a drive is unplugged for good, reformatted or given away, the system "
            "has to stop expecting it. This unmounts it, removes its line from /etc/fstab "
            "(keeping a copy), and removes the empty folder it was mounted on. Nothing on "
            "the drive itself changes.",
        license="util-linux (GPL-2.0-or-later), already installed",
        params=(Param("mountpoint", "Drive", "Only drives set to mount at boot are listed; "
                      "the system's own (/, /boot, /home and the like) never are.",
                      kind="choice", choices_from="fstab_mounts"),),
        commands=(
            Cmd(f"{DISK} forget @{{mountpoint}}",
                "Unmount it (or say which programs are still using it), remove its "
                "/etc/fstab line with a copy kept, and remove the empty folder."),
        ),
        when=_has_fstab_mounts, repeatable=True,
        notes=("If a program still has a file open on the drive, nothing is changed and "
               "the program is named. Close it and run this again.",
               "The copy of fstab is /etc/fstab.petra-setup.bak."),
        undo=("Use 'Mount a drive that has files on it'.",),
    ),
    Step(
        id="format-drive", group="storage", title="Format a drive",
        summary="Erase a drive, give it one new filesystem, and mount it at every boot.",
        why="A new or reused drive needs a partition table and a filesystem before it can "
            "hold files. This makes one partition across the whole drive, formats it, "
            "mounts it permanently by UUID, shows it in Files, and makes you its owner so "
            "you can write to it without sudo.",
        license="util-linux, parted, xfsprogs, e2fsprogs, exfatprogs (GPL-2.0 and later)",
        danger="erases",
        params=(
            Param("disk", "Drive to erase", "The system drive is never listed, nor any "
                  "drive with something mounted or in use.", kind="choice",
                  choices_from="erasable"),
            Param("fs", "Filesystem", kind="choice", choices=FS_CHOICES, default="xfs"),
            Param("label", "Label", "Up to 11 letters, digits, - and _.", pattern=LABEL,
                  example="Storage"),
            Param("mountpoint", "Mount at", "A folder under /mnt.", pattern=MOUNTPOINT,
                  example="/mnt/storage"),
            Param("confirm", "Type ERASE to confirm", ERASE_WARNING, kind="confirm",
                  pattern="ERASE"),
        ),
        commands=(
            Cmd("fs=@{fs}\n"
                "if [ \"$fs\" = exfat ]; then\n"
                "  rpm -q exfatprogs >/dev/null 2>&1 || sudo dnf install -y exfatprogs\n"
                "fi",
                "exFAT needs exfatprogs; XFS and ext4 tools are always installed."),
            Cmd(f"{DISK} check @{{disk}}",
                "Look at the drive once more, right before erasing it. Stop if it holds the "
                "system, or if anything on it is mounted, swap, or part of a pool."),
            Cmd(f"{DISK} format @{{disk}} @{{fs}} @{{label}}",
                "Erase every signature on it, write a new GPT partition table with one "
                "partition across the whole drive, and make the filesystem."),
            Cmd(f"{DISK} mount-disk @{{disk}} @{{mountpoint}} @{{label}}",
                "Mount the new filesystem at every boot, by UUID, and make you its owner."),
        ),
        when=_has_erasable(1),
        notes=(ERASE_WARNING,
               "Check the model and serial number shown against the label on the drive.",
               "exFAT is for a drive that also goes to Windows or a Mac. It has no Linux "
               "permissions, no SELinux labels, and cannot hold restore points.",
               "XFS cannot be shrunk later; ext4 can, from the live USB."),
        undo=("Nothing brings the old contents back. To stop using the drive: 'Stop "
              "mounting a drive'.",),
    ),
    Step(
        id="create-pool", group="storage", title="Combine drives into one",
        summary="Make two or more empty drives act as one big drive (an LVM storage pool).",
        why="Several drives under one folder are easier to fill than several folders. LVM is "
            "how Rocky itself joins disks; nothing extra is installed. Spanned and striped "
            "pools add the drives' sizes together, and losing any one drive loses "
            "everything in the pool. A mirror keeps the same data on two drives and "
            "survives either one failing, at the cost of half the space.",
        license="lvm2 (GPL-2.0-only), already installed",
        danger="erases",
        params=(
            Param("disks", "Drives to erase and combine", "Pick two or more. The system "
                  "drive is never listed.", kind="multichoice", choices_from="erasable",
                  min_count=2),
            Param("layout", "Layout", kind="choice", default="span", choices=(
                ("span", "Spanned: sizes add up, drives fill one after another"),
                ("stripe", "Striped: sizes add up, faster, any failure loses all"),
                ("mirror", "Mirror: two drives, same data, survives one failure"))),
            Param("name", "Pool name", "Lower-case letters, digits and _.",
                  pattern=r"[a-z][a-z0-9_]{0,15}", example="pool"),
            Param("fs", "Filesystem", kind="choice", choices=FS_CHOICES[:2], default="xfs"),
            Param("mountpoint", "Mount at", "A folder under /mnt.", pattern=MOUNTPOINT,
                  example="/mnt/pool"),
            Param("confirm", "Type ERASE to confirm", ERASE_WARNING + " This applies to "
                  "every drive picked.", kind="confirm", pattern="ERASE"),
        ),
        commands=(
            Cmd("for d in @{disks}; do\n"
                f"  {DISK} check \"$d\"\n"
                "done",
                "Look at every drive once more, right before erasing. Stop at the first "
                "that holds the system or has anything mounted or in use."),
            Cmd(f"{DISK} pool-create @{{name}} @{{layout}} @{{fs}} @{{disks}}",
                "Give each drive one LVM partition, join them into a volume group, make one "
                "volume across all of it in the chosen layout, and make the filesystem."),
            Cmd(f"{DISK} mount-pool @{{name}} @{{mountpoint}} @{{name}}",
                "Mount the pool at every boot, by UUID, and make you its owner."),
        ),
        derive=_pool_values, when=_has_erasable(2),
        notes=(ERASE_WARNING,
               "A pool is not a backup. Even a mirror protects against a drive dying, not "
               "against a deleted file, a bad update or a burglar.",
               "Use drives of similar size and speed: a stripe runs at the pace of the "
               "slowest, a mirror is the size of the smallest.",
               "`sudo lvs -a -o name,copy_percent,devices` shows a mirror's health."),
        undo=("Use 'Take apart a storage pool' (it erases the pool).",),
    ),
    Step(
        id="remove-pool", group="storage", title="Take apart a storage pool",
        summary="Delete a storage pool and leave its drives blank.",
        why="To reuse the drives of a pool one by one, the pool has to go first. This "
            "removes its /etc/fstab line, its volumes, the volume group and the LVM "
            "labels, so each drive shows as blank again.",
        license="lvm2 (GPL-2.0-only), already installed",
        danger="erases",
        params=(
            Param("vg", "Pool", "Only pools that are not mounted and do not hold the "
                  "system are listed.", kind="choice", choices_from="pools"),
            Param("confirm", "Type ERASE to confirm", "Every file in the pool is erased.",
                  kind="confirm", pattern="ERASE"),
        ),
        commands=(
            Cmd(f"{DISK} pool-remove @{{vg}}",
                "Check again that nothing in it is mounted or holds the system, drop its "
                "/etc/fstab lines (keeping a copy), then remove volumes, group and labels."),
        ),
        when=_has_pools,
        notes=("Unmount it first with 'Stop mounting a drive' if it is mounted.",),
    ),
    Step(
        id="grow-root", group="storage", title="Give the system volume more room",
        summary="Grow / into free space already next to it, on the drive the system runs from.",
        why="The installer's automatic layout makes / only 70 GiB. If the volume group that "
            "holds / has unused space, / can grow into it while the computer runs: LVM "
            "extends the volume and the filesystem grows to match. This is the only step "
            "that changes the system drive, and it adds space; it never moves or removes "
            "anything.",
        license="lvm2 (GPL-2.0-only), xfsprogs, e2fsprogs, already installed",
        danger="permanent",
        params=(
            Param("size", "How much to add", "A size such as 50G, or 'all' for every bit "
                  "of free space.", kind="size", default="all", example="50G"),
            Param("confirm", "Type GROW to confirm", "XFS can grow but never shrink. Space "
                  "given to / cannot be taken back without reinstalling.", kind="confirm",
                  pattern="GROW"),
        ),
        commands=(
            Cmd(f"{DISK} grow-root @{{size}}",
                "Find the volume holding /, check its volume group has the space, take a "
                "copy of the LVM layout, then grow the volume and its filesystem together."),
        ),
        derive=_grow_values, when=_root_has_room,
        notes=(
            "SERIOUS: this changes the drive the computer starts from. A power cut in the "
            "middle is unlikely to hurt (LVM and XFS both write in steps that survive "
            "one), but have a backup of anything you cannot lose before you start.",
            "XFS cannot shrink. Whatever you add to / stays with /.",
            "This never adds another drive to the system volume: if that drive died, the "
            "system would die with it (docs/STORAGE.md).",
            "With no free space next to /, use 'Take room from /home for /', which "
            "finishes from the live USB.",
            "LVM keeps a copy of the layout before every change in /etc/lvm/archive.",
        ),
    ),
    Step(
        id="home-to-root", group="storage", title="Take room from /home for /",
        summary="Copy /home to another drive now; then, from the live USB, make / bigger "
                "and /home smaller, and copy it back.",
        why="The installer's automatic layout gives / 70 GiB and everything else to /home, "
            "and once drivers, kernels and system apps fill /, there is nowhere to grow. "
            "XFS cannot shrink, so /home has to be removed and made again, smaller, and "
            "that cannot happen while you are logged in. This step does the half that can "
            "happen now: it copies /home to another drive and leaves a plan and a script "
            "beside the copy. The other half runs from the Rocky live USB: it copies again "
            "with nothing running, checks the copy file by file, asks you to type MOVE, "
            "then removes /home, grows /, makes a new /home with the rest and copies "
            "everything back.",
        license="petra-home-move (GPL-3.0-or-later, part of Petra Setup); rsync, lvm2, "
                "xfsprogs, already installed",
        check="grep -q '^finished=' /etc/petra-home-move.conf 2>/dev/null",
        params=(
            Param("dest", "Copy /home to", "A mounted drive that is not the system drive, "
                  "with room for everything in /home.", kind="choice",
                  choices_from="storage_targets"),
            Param("root_size", "New size of /", "The total size / should have afterwards, "
                  "in whole GiB, such as 150G. The rest goes to /home.", kind="text",
                  pattern=r"[1-9][0-9]{0,4}G", default="150G", example="150G"),
        ),
        commands=(
            Cmd("sudo bash @{helper:petra-home-move} prepare @{dest} @{root_size}",
                "Check / and /home are volumes in one group with room to move, and that "
                "the copy drive is not part of it; copy /home there; write the plan and a "
                "copy of the script beside it. Nothing on the system drive changes."),
        ),
        derive=_home_move_values, when=_home_movable, repeatable=True,
        untested="the live-USB half was written for this release and checked for every "
                 "refusal, but the container it was built in has no device-mapper, so no "
                 "volume was removed, grown or made by it yet. Try it on a virtual machine "
                 "or a spare computer first, and keep another backup of /home.",
        notes=(
            "SERIOUS: the live-USB half deletes /home. It does so only after the copy has "
            "been checked against /home file by file and you type MOVE, and it never "
            "deletes the copy, but have a second backup of anything you cannot lose.",
            "Run this step again just before restarting into the live USB: it only copies "
            "what changed.",
            "Then, from the live USB: open the copy drive in Files, and in a terminal run "
            "the two commands this step prints (the first is a dry run that changes "
            "nothing).",
            "If the power goes in the middle, run `finish` again: it reads from LVM where "
            "it got to and carries on.",
            "With an encrypted system drive, unlock it in Files on the live USB first.",
            "Better next time: in the installer choose Custom and give / 150 to 250 GiB.",
        ),
    ),
)

