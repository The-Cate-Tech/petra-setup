# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Put the AppImage in the app menu, with its icon, for this user only (D-85).

An AppImage is one file, so the desktop knows nothing about it: GNOME shows a generic
icon in the dash, and nothing in the app menu. Adding it writes two things, both under
~/.local/share and both removable: a .desktop file that starts this AppImage, and the
icon at every size. Nothing system-wide, no root. If the AppImage is moved later, the
next start from the new place updates the menu entry.
"""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
from pathlib import Path

ICONS = Path(__file__).resolve().parent / "assets" / "icons"
SIZES = (16, 24, 32, 48, 64, 128, 256, 512)
NAME = "petra-setup"


def appimage() -> str:
    """The AppImage this copy runs from, or "" when it is not one."""
    path = os.environ.get("APPIMAGE", "")
    return path if path and os.path.isfile(path) else ""


def _data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")


def desktop_file() -> Path:
    return _data_home() / "applications" / f"{NAME}.desktop"


def icon_files() -> list[Path]:
    root = _data_home() / "icons" / "hicolor"
    return [root / f"{n}x{n}" / "apps" / f"{NAME}.png" for n in SIZES]


def entry(path: str) -> str:
    # the Exec key quotes by the Desktop Entry rules: double quotes, with \\ " ` $ escaped
    quoted = '"' + "".join("\\" + ch if ch in '\\"`$' else ch for ch in path) + '"'
    return "\n".join([
        "[Desktop Entry]",
        "Type=Application",
        "Name=Phosphor Petra Installer",
        "GenericName=After-install setup",
        "Comment=The steps after a fresh Rocky Linux install, each shown before it runs",
        f"Exec={quoted}",
        f"TryExec={path}",
        f"Icon={NAME}",
        "Terminal=false",
        "Categories=System;",
        "Keywords=setup;install;NVIDIA;driver;Steam;Flatpak;Rocky;Petra;Phosphor;",
        "StartupNotify=true",
        f"StartupWMClass={NAME}",
        "X-Petra-Setup-AppImage=true",
        "",
    ])


def installed_path() -> str:
    """The AppImage the menu entry starts, or "" if there is no entry of ours."""
    try:
        text = desktop_file().read_text()
    except OSError:
        return ""
    if "X-Petra-Setup-AppImage=true" not in text:
        return ""
    for line in text.splitlines():
        if line.startswith("TryExec="):
            return line[len("TryExec="):]
    return ""


def is_installed() -> bool:
    return bool(installed_path())


def _refresh_caches() -> None:
    for cmd in (["update-desktop-database", str(desktop_file().parent)],
                ["gtk-update-icon-cache", "-f", "-t", str(_data_home() / "icons" / "hicolor")]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           check=False)


def install(path: str | None = None) -> Path:
    """Add the menu entry and icons. Returns the .desktop file written."""
    path = path or appimage()
    if not path:
        raise RuntimeError("This copy of Phosphor Petra Installer is not running from an AppImage.")
    for n, target in zip(SIZES, icon_files()):
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ICONS / f"{NAME}-{n}.png", target)
    desktop = desktop_file()
    desktop.parent.mkdir(parents=True, exist_ok=True)
    desktop.write_text(entry(path))
    desktop.chmod(0o644)
    _refresh_caches()
    return desktop


def remove() -> bool:
    """Take the menu entry and icons away again. False if there was nothing of ours."""
    if not is_installed():
        return False
    desktop_file().unlink(missing_ok=True)
    for f in icon_files():
        f.unlink(missing_ok=True)
    _refresh_caches()
    return True


def follow_moves() -> bool:
    """If the menu entry points at an AppImage that is no longer where this one is, point
    it here. Only ever touches an entry this module wrote. True if it changed anything."""
    here, there = appimage(), installed_path()
    if not here or not there or os.path.realpath(here) == os.path.realpath(there):
        return False
    install(here)
    return True


def packaged() -> bool:
    """Whether this copy was installed by dnf, whose own menu entry is under /usr."""
    return str(Path(__file__).resolve()).startswith("/usr/lib")


def make_way() -> bool:
    """A menu entry in the home folder wins over the system's. When the RPM runs, take out
    the one this module once wrote for an AppImage, so the menu opens the copy that updates.
    The AppImage itself is left alone. True if there was one."""
    return packaged() and remove()


def describe() -> str:
    if not appimage():
        return "not running from an AppImage"
    where = installed_path()
    return f"in the app menu ({shlex.quote(where)})" if where else "not in the app menu"
