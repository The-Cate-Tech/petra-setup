# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Restore points: Timeshift's idea, rebuilt for Rocky 10 (docs/RESTORE-POINTS.md).

Timeshift is not packaged for Enterprise Linux 10, and its snapshots on XFS use rsync and
hard links anyway. petra-restore-point does the same with nothing but rsync, which Rocky
ships: each restore point is a full-looking copy of the system in which every unchanged
file is a hard link to the previous copy, so only what changed takes new space.
"""

from ..stepkit import OK, Cmd, Param, Step
from ..system import SysInfo

RP = "/usr/local/sbin/petra-restore-point"


def _has_target(info: SysInfo) -> tuple[str, str]:
    if info.restore_points:
        return OK
    if not info.storage_targets():
        return ("na", "Restore points need a second drive, mounted, with XFS, ext4 or "
                      "Btrfs on it: a copy on the same drive dies with that drive. Mount "
                      "or format one under Storage first.")
    return OK


STEPS = (
    Step(
        id="restore-points", group="restore", title="Restore points",
        summary="A daily copy of the system on another drive, to go back to if an update "
                "or a change goes wrong.",
        why="Timeshift is not available for Rocky 10, so Phosphor Petra Installer carries its own: "
            "rsync copies the system to another drive every day, and every file that did "
            "not change is a hard link to the copy before, so a restore point costs only "
            "what changed. Single files come back from the 'Your restore points' page; a whole "
            "system comes back from the live USB with one command.",
        license="petra-restore-point (GPL-3.0-or-later, part of Phosphor Petra Installer); rsync "
                "(GPL-3.0-or-later), already installed",
        params=(
            Param("dest", "Keep them on", "A mounted drive that is not the system drive, "
                  "with XFS, ext4 or Btrfs. They live in a root-only folder there.",
                  kind="choice", choices_from="storage_targets"),
            Param("keep", "How many to keep", "The newest automatic ones are kept; older "
                  "ones are removed. Ones you take by hand stay until you remove them.",
                  pattern=r"([1-9]|[1-5][0-9]|60)", default="7", example="7"),
            Param("home", "Include", kind="choice", default="system", choices=(
                ("system", "The system only, like Timeshift (your files need a backup)"),
                ("all", "The system and everyone's personal files"))),
        ),
        check=f"test -x {RP} && test -e /etc/petra-restore-point.conf && "
              "systemctl is-enabled --quiet petra-restore-point.timer 2>/dev/null",
        commands=(
            Cmd(f"sudo install -m 755 @{{helper:petra-restore-point}} {RP}",
                "Install the restore-point tool (a shell script you can read)."),
            Cmd(f"sudo {RP} configure @{{dest}} @{{keep}} @{{home}}",
                "Check the drive can hold restore points (owners, permissions, SELinux "
                "labels and hard links all survive on it) and write the settings."),
            Cmd("sudo install -m 644 @{helper:petra-restore-point.service} "
                "@{helper:petra-restore-point.timer} /etc/systemd/system/\n"
                "sudo systemctl daemon-reload\n"
                "sudo systemctl enable --now petra-restore-point.timer",
                "Take one automatically every day; a missed day is caught up at the next "
                "start."),
            Cmd(f"sudo {RP} create 'First restore point'",
                "Take the first one now. It copies the whole system once, so it is the slow "
                "one; later ones copy only what changed."),
        ),
        when=_has_target, recommended=True,
        notes=(
            "A restore point is not a backup of your files, even with 'everyone's personal "
            "files' picked: it lives in this computer, and a fire or a thief takes both. "
            "Keep a backup somewhere else as well.",
            "By default /home is left out, as Timeshift does: going back to Tuesday's "
            "system should not take Wednesday's documents with it.",
            "The folder on the drive is readable by root only. It holds a copy of "
            "/etc/shadow, among others.",
            "To go back a whole system: docs/RESTORE-POINTS.md, from the live USB.",
            "See them: 'Your restore points' in the window, or `petra-setup restore-points`.",
        ),
        undo=("sudo systemctl disable --now petra-restore-point.timer",
              "sudo rm /etc/systemd/system/petra-restore-point.* "
              f"/etc/petra-restore-point.conf {RP}",
              "The restore points themselves stay on the drive until you delete them."),
    ),
    Step(
        id="restore-point-now", group="restore", title="Take a restore point now",
        summary="Before a big change: a copy of the system as it is this minute.",
        why="The daily one may be most of a day old. Phosphor Petra Installer takes one before every "
            "run once restore points are set up; this is the same thing on demand.",
        license="petra-restore-point (GPL-3.0-or-later)",
        commands=(Cmd(f"sudo {RP} create 'Taken by hand'",
                      "Take a restore point. Only what changed since the last one is "
                      "copied."),),
        requires=("restore-points",), repeatable=True,
    ),
)
