#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
#
# Put the program, its Qt and its notices where the RPM and the Flatpak want them:
#
#   scripts/install-tree.sh WHEELS LIBDIR DOCDIR
#     WHEELS   folder with the two pinned wheels (packaging/bundle-requirements.txt)
#     LIBDIR   a new folder: gets petra_setup/, PySide6/ and shiboken6/
#     DOCDIR   gets the licences, the notices of everything bundled, and SOURCES.txt
#
# No network. Needs python3 and readelf (binutils). The system's Python 3.12 runs it, so
# there is no second Python to keep up to date.
set -euo pipefail
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
[ $# -eq 3 ] || { sed -n '5,14p' "$0" >&2; exit 2; }
wheels=$1 lib=$2 doc=$3
[ ! -e "$lib" ] || { echo "$lib exists already; give a new folder." >&2; exit 1; }
version=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$ROOT/petra_setup/__init__.py")

python3 - "$ROOT" "$wheels" "$lib" <<'PY'
import hashlib, pathlib, re, shutil, sys, zipfile
root, wheels, lib = map(pathlib.Path, sys.argv[1:])
want = set(re.findall(r"sha256:([0-9a-f]{64})",
                      (root / "packaging/bundle-requirements.txt").read_text()))
lib.mkdir(parents=True)
for wheel in sorted(wheels.glob("*.whl")):
    got = hashlib.sha256(wheel.read_bytes()).hexdigest()
    if got in want:
        want.discard(got)
        archive = zipfile.ZipFile(wheel)          # a wheel is a zip of the finished tree
        archive.extractall(lib, [n for n in archive.namelist() if ".dist-info/" not in n])
if want:
    sys.exit(f"Missing from {wheels}: a wheel with SHA-256 {', '.join(sorted(want))}")
shutil.copytree(root / "petra_setup", lib / "petra_setup",
                ignore=shutil.ignore_patterns("__pycache__"))
PY
python3 "$ROOT/scripts/bundle_trim.py" "$lib"
find "$lib" -type f -exec chmod 644 {} +
find "$lib" -type d -exec chmod 755 {} +
# unchecked-hash: the folder belongs to root once installed, so Python must not want to rewrite these
python3 -m compileall -q --invalidation-mode unchecked-hash "$lib/petra_setup"

mkdir -p "$doc/licenses"
cp "$ROOT/LICENSE" "$ROOT/THIRD-PARTY.md" "$ROOT/TRADEMARKS.md" "$ROOT/README.md" \
    "$ROOT/CHANGELOG.md" "$doc/"
cp -R "$ROOT/licenses/qt" "$doc/licenses/"
cat > "$doc/SOURCES.txt" <<TXT
Phosphor Petra Installer $version: where the source of everything in this package is.

Phosphor Petra Installer (GPL-3.0-or-later)
  https://github.com/The-Cate-Tech/petra-setup
Qt 6.12.1 (LGPL-3.0-only; the libraries are separate .so files, so you can put in your own build)
  https://download.qt.io/archive/qt/6.12/6.12.1/submodules/
Qt for Python 6.12.1: PySide6 and shiboken6 (LGPL-3.0-only)
  https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v6.12.1
ICU (Unicode-3.0), inside the PySide6 wheel
  https://github.com/unicode-org/icu/releases

Written offer: for three years from the date of this release, Dennis Godowsky will provide the
complete corresponding source code of the LGPL parts above, for no more than the cost of
providing it, to anyone who asks at https://github.com/The-Cate-Tech/petra-setup/issues
TXT
