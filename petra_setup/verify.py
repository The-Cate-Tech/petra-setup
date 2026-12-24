# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Did it all hold? A read-only look, after setup or months later (D-91).

Two halves. First, every step Phosphor Petra Installer finished on this computer is checked again with
the check that called it done. Then a few questions about the system itself that decide
whether the next restart goes well. Nothing here changes anything or needs root, and
nothing is sent anywhere.
"""

from __future__ import annotations

import datetime
import json
import os
from dataclasses import dataclass

from .catalog import BY_ID, Step
from .engine import DONE, RESTART, Planner, state_dir
from .system import _run

OK, NOTE, BAD = "ok", "note", "bad"
SHORT_WAIT = "x-systemd.device-timeout=10s"
LOW_ROOT_GB = 8      # a kernel, its driver builds and a round of updates need about this


@dataclass(frozen=True)
class Finding:
    level: str
    title: str
    detail: str = ""


# --------------------------------------------------------------- what was finished here
def _journal():
    return state_dir() / "completed.json"


def completed() -> dict[str, dict]:
    try:
        data = json.loads(_journal().read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def remember(planner: Planner, step: Step) -> None:
    """Note that a step finished, with the values its check needs. Never a typed
    confirmation, never a password (Phosphor Petra Installer sees none)."""
    if planner.info.demo or not step.check:
        return
    values = {p.key: planner.raw(step, p) for p in step.params if p.kind != "confirm"}
    data = completed()
    data[step.id] = {"when": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "values": values}
    try:
        _journal().parent.mkdir(parents=True, exist_ok=True)
        _journal().write_text(json.dumps(data, indent=1) + "\n")
    except OSError:
        pass


def held(planner: Planner, step: Step) -> bool:
    """Whether a step that just ran is in place by its own check. A step that takes
    effect at the next login or has no check is given the benefit of the doubt."""
    if not step.check or step.relogin or step.repeatable:
        return True
    return planner.own_state(step).code in (DONE, RESTART)


# ------------------------------------------------------------------------- the questions
def _steps(planner: Planner) -> list[Finding]:
    done = {k: v for k, v in completed().items() if k in BY_ID and k in planner.ids}
    if not done:
        return [Finding(NOTE, "No finished steps are recorded",
                        "Phosphor Petra Installer notes each step it finishes, from version 0.4 on.")]
    probe = Planner(planner.info, planner.edition)
    for sid, entry in done.items():
        for key, value in (entry.get("values") or {}).items():
            probe.values[f"{sid}.{key}"] = str(value)
    lost, waiting = [], []
    for sid, entry in done.items():
        step = BY_ID[sid]
        if step.repeatable and not step.check:
            continue
        ok = probe.passes(step)
        if ok is False:
            lost.append(Finding(BAD, f"'{step.title}' is no longer in place",
                                f"It was finished {entry.get('when', 'earlier')}. If you undid it, "
                                f"all is well. If not: petra-setup run {sid}"))
        elif step.live_check and not probe.passes_live(step):
            waiting.append(Finding(NOTE, f"'{step.title}' waits for a restart"))
    if not lost and not waiting:
        return [Finding(OK, f"All {len(done)} finished steps are still in place")]
    kept = len(done) - len(lost)
    return [Finding(OK, f"{kept} of {len(done)} finished steps are in place"), *lost, *waiting]


def _units(user: bool) -> list[Finding]:
    text = _run(["systemctl", *(["--user"] if user else []), "--failed", "--plain", "--no-legend",
                 "--no-pager"])
    names = [line.split()[0] for line in text.splitlines() if line.split()]
    whose = "your own services" if user else "system services"
    if names:
        flag = "--user " if user else ""
        return [Finding(BAD, f"Failed {whose}: " + ", ".join(names),
                        f"See why: systemctl {flag}status --no-pager {names[0]}")]
    return [] if user else [Finding(OK, "No system service has failed")]


def _boot(planner: Planner) -> list[Finding]:
    info = planner.info
    out = []
    if not info.kernel_current:
        out.append(Finding(NOTE, "A restart is waiting", f"{info.kernel_newest} is installed, "
                           f"{info.kernel} is running."))
    # a line that names a missing drive is fine with nofail; a line that does not parse is not
    broken = [ln.strip() for ln in _run_any(["findmnt", "--verify"]).splitlines()
              if ln.strip().startswith("[E]")]
    if broken:
        out.append(Finding(BAD, "/etc/fstab has a mistake that can stop the next start",
                           " ".join(broken)))
    elif info.fstab:
        out.append(Finding(OK, "/etc/fstab reads cleanly"))
    mounted = {m for _d, v in info.volumes() for m in v.mountpoints}
    for e in info.fstab:
        if e.mountpoint.startswith("/mnt/") and e.mountpoint not in mounted and \
                not os.path.ismount(e.mountpoint):
            out.append(Finding(NOTE, f"{e.mountpoint} is not mounted",
                               "Its drive is unplugged, or did not answer at the last start. "
                               f"Try: sudo mount {e.mountpoint}"))
    if any(SHORT_WAIT in e.options for e in info.fstab):
        # written by versions up to 0.3.1
        out.append(Finding(NOTE, "A drive gets only 10 seconds to answer at startup",
                           "A slow hard drive can miss that and stay unmounted. Give it 90: "
                           "sudo sed -i 's/device-timeout=10s/device-timeout=90s/' /etc/fstab"))
    # every DKMS module must be there for the newest kernel, or the next start loses it
    modules: dict[str, bool] = {}
    for line in _run(["dkms", "status"]).splitlines():
        name = line.split("/", 1)[0].split(",", 1)[0].strip()
        if name:
            modules[name] = modules.get(name, False) or (
                info.kernel_newest in line and ": installed" in line)
    missing = [m for m, ok in modules.items() if not ok]
    if missing and info.kernel_newest:
        out.append(Finding(BAD, "Not built for the newest kernel: " + ", ".join(missing),
                           "Before restarting: sudo dkms autoinstall -k " + info.kernel_newest))
    elif modules:
        out.append(Finding(OK, "Every driver built here is ready for the newest kernel"))
    if info.nvidia_route and info.kernel_current and not info.nvidia_loaded and info.has_nvidia:
        out.append(Finding(BAD, "NVIDIA's driver is installed but not running",
                           "Restart once. If it stays this way: sudo dkms status, and see the "
                           "NVIDIA step's notes."))
    return out


def _run_any(cmd: list[str]) -> str:
    """Like system._run, for a tool that prints its findings and then fails."""
    import subprocess
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=10,
                             stdin=subprocess.DEVNULL, env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout + out.stderr


def _safety(planner: Planner) -> list[Finding]:
    info = planner.info
    out = []
    if info.selinux and info.selinux != "Enforcing":
        how = ("SELINUX=enforcing in /etc/selinux/config, then restart; that start takes longer."
               if info.selinux == "Disabled" else
               "sudo setenforce 1, and SELINUX=enforcing in /etc/selinux/config.")
        out.append(Finding(NOTE, f"SELinux is {info.selinux}", "Turn it back on: " + how))
    elif info.selinux:
        out.append(Finding(OK, "SELinux is enforcing"))
    firewall = _run(["systemctl", "is-active", "firewalld"]).strip()
    out.append(Finding(OK, "The firewall is on") if firewall == "active" else
               Finding(NOTE, "The firewall is off",
                       "Turn it on: sudo dnf install -y firewalld && "
                       "sudo systemctl enable --now firewalld"))
    if info.root_total_gb and info.root_free_gb < LOW_ROOT_GB:
        out.append(Finding(BAD, f"Only {info.root_free_gb:.1f} GiB is free on /",
                           "Updates start failing when it fills. Storage can give it more room."))
    elif info.root_total_gb:
        out.append(Finding(OK, f"{info.root_free_gb:.0f} GiB is free on /"))
    if info.restore_points and info.restore_dest and not os.path.isdir(info.restore_dest):
        out.append(Finding(NOTE, "The restore-point drive is not mounted",
                           "No new restore points are taken until it is."))
    return out


def look(planner: Planner) -> list[Finding]:
    return [*_steps(planner), *_units(False), *_units(True), *_boot(planner), *_safety(planner)]


def summary(findings: list[Finding]) -> str:
    """One line for the end: what needs looking at, and never "all well" next to a note."""
    bad = sum(f.level == BAD for f in findings)
    notes = sum(f.level == NOTE for f in findings)
    if bad:
        return f"{bad} thing{'s' if bad != 1 else ''} to look at."
    if notes:
        return f"Nothing is broken. {notes} thing{'s' if notes != 1 else ''} worth knowing, marked above."
    return "Everything Phosphor Petra Installer can check is as it should be."
