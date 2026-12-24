# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Remove from a copy of Qt for Python what this program never loads (docs/DECISIONS.md, D-93).

    python3 bundle_trim.py FOLDER      the folder that holds PySide6/

Less inside means a smaller download, less code that could hold a bug, and fewer licences to
honour. The Qt modules the window imports stay, with the plugins a Linux desktop needs and
every Qt library those link to, followed through the ELF NEEDED entries. Files are removed,
never edited. Written for Phosphor Calculator, same author.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

BINDINGS = {"QtCore", "QtGui", "QtWidgets", "QtSvg"}  # what the window imports, and SVG for icons
PLUGIN_DIRS = {"platforms", "platformthemes", "platforminputcontexts", "imageformats",
               "iconengines", "xcbglintegrations", "wayland-decoration-client",
               "wayland-graphics-integration-client", "wayland-shell-integration"}
DROP_PLUGINS = {  # inside the kept plugin folders: other display systems and formats not used
    "platforms": ("libqeglfs.so", "libqlinuxfb.so", "libqminimalegl.so", "libqvkkhrdisplay.so",
                  "libqvnc.so"),
    "platforminputcontexts": ("libqtvirtualkeyboardplugin.so",),   # needs Qt Quick
    "imageformats": ("libqpdf.so", "libqicns.so", "libqtga.so", "libqtiff.so", "libqwbmp.so",
                     "libqwebp.so"),
}

def needed(path: Path) -> list[str]:
    out = subprocess.run(["readelf", "-d", str(path)], capture_output=True, text=True,
                         check=False).stdout
    return [ln.split("[", 1)[1].split("]", 1)[0] for ln in out.splitlines() if "(NEEDED)" in ln]


def rm(p: Path) -> int:
    if p.is_symlink() or p.is_file():
        n = p.lstat().st_size
        p.unlink()
        return n
    if p.is_dir():
        n = sum(f.lstat().st_size for f in p.rglob("*") if f.is_file() or f.is_symlink())
        shutil.rmtree(p)
        return n
    return 0


def trim_packages(sp: Path) -> int:
    freed = 0
    freed += rm(sp / "bin") + rm(sp / "share")
    for d in list(sp.rglob("__pycache__")):
        freed += rm(d)

    ps, qt = sp / "PySide6", sp / "PySide6" / "Qt"
    for so in ps.glob("Qt*.abi3.so"):
        if so.name.split(".")[0] not in BINDINGS:
            freed += rm(so)
    for f in ps.glob("*.pyi"):
        freed += rm(f)
    for name in ("doc", "lib", "include", "typesystems", "glue", "scripts", "examples"):
        freed += rm(ps / name)
    for f in ps.glob("libpyside6qml*"):
        freed += rm(f)
    for f in list(ps.iterdir()):  # developer tools (designer, uic, ...) at the top of PySide6
        if f.is_file() and f.suffix == "":
            freed += rm(f)
    for name in ("qml", "libexec", "metatypes", "resources", "translations"):
        freed += rm(qt / name)
    plugins = qt / "plugins"
    for folder in list(plugins.iterdir()):
        if folder.name not in PLUGIN_DIRS:
            freed += rm(folder)
    for sub, files in DROP_PLUGINS.items():
        for fname in files:
            freed += rm(plugins / sub / fname)

    have = {p.name: p for p in (qt / "lib").iterdir()}
    keep: set[str] = set()
    todo = [r for r in list(ps.glob("*.so*")) + list(plugins.rglob("*.so")) if r.is_file()]
    while todo:
        for dep in needed(todo.pop()):
            if dep in have and dep not in keep:
                keep.add(dep)
                todo.append(have[dep].resolve())
    if not keep:
        raise SystemExit("trim: no Qt libraries found to keep. Is readelf (binutils) installed?")
    for name, p in have.items():
        if name not in keep and p.resolve().name not in keep:
            freed += rm(p)
    print("trim: Qt libraries kept: " + " ".join(sorted(k.split(".so")[0] for k in keep)))
    return freed


def main(argv: list[str]) -> int:
    if len(argv) == 2:
        freed = trim_packages(Path(argv[1]))
    else:
        print(__doc__, file=sys.stderr)
        return 2
    print(f"trim: freed {freed / 2**20:.0f} MiB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
