#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
#
# Install Phosphor Petra Installer for your user from this unpacked folder. No root, nothing outside
# your home folder:
#
#   ~/.local/share/petra-setup/         the program (and, for the window, Qt for Python
#                                       in a Python environment of its own)
#   ~/.local/bin/petra-setup            the command
#   ~/.local/share/applications/...     the menu entry (window install only)
#
#   ./install.sh               the window and the text mode. Downloads Qt for Python
#                              (PySide6-Essentials, about 80 MB) from PyPI.
#   ./install.sh --cli-only    text mode only. Downloads nothing: Python's own library
#                              is all it needs. Good for servers and over SSH.
#   ./install.sh --uninstall   remove all of the above. Logs and profiles stay.
#
# You can also skip installing: ./petra-setup --cli runs straight from this folder.
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
share="${XDG_DATA_HOME:-$HOME/.local/share}"
home="$share/petra-setup"
bin="$HOME/.local/bin"
desktop="$share/applications/petra-setup.desktop"
sizes="16 24 32 48 64 128 256 512"
mode="${1:-}"

if [ "$(id -u)" -eq 0 ]; then
    echo "Install Phosphor Petra Installer as your own user, not as root." >&2
    exit 1
fi

if [ "$mode" = "--uninstall" ]; then
    rm -rf "$home" "$bin/petra-setup" "$desktop"
    for n in $sizes; do rm -f "$share/icons/hicolor/${n}x${n}/apps/petra-setup.png"; done
    echo "Removed. Your logs (~/.local/state/petra-setup) and profiles"
    echo "(~/.config/petra-setup) were left alone."
    exit 0
fi
if [ -n "$mode" ] && [ "$mode" != "--cli-only" ]; then
    sed -n '5,19p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
    exit 2
fi

python=$(command -v python3 || true)
if [ -z "$python" ] || ! "$python" -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
    echo "Phosphor Petra Installer needs Python 3.11 or newer (Rocky Linux 10 has 3.12)." >&2
    exit 1
fi

echo "Installing into $home"
rm -rf "$home"
mkdir -p "$home/app" "$bin"
# Phosphor Petra Installer is plain Python: copying it is the whole install. Nothing is built.
cp -R "$here/petra_setup" "$home/app/"
find "$home/app" -name __pycache__ -type d -prune -exec rm -rf {} +
install -m 644 "$here/LICENSE" "$here/THIRD-PARTY.md" "$here/TRADEMARKS.md" "$here/README.md" "$home/"
cp -R "$here/docs" "$home/docs"

run="$python"
if [ "$mode" != "--cli-only" ]; then
    # Qt for Python goes into an environment of its own, so nothing else on this
    # computer is touched and removing Phosphor Petra Installer removes it too.
    echo "Fetching Qt for Python from PyPI (about 80 MB)…"
    "$python" -m venv "$home/venv"
    "$home/venv/bin/python" -m pip install --quiet --disable-pip-version-check \
        "PySide6-Essentials>=6.6"
    run="$home/venv/bin/python"
fi

cat > "$bin/petra-setup" <<LAUNCH
#!/bin/sh
# -I: ignore Python settings from the environment and the current folder
exec "$run" -I -c 'import sys; sys.path.insert(0, "$home/app"); from petra_setup.__main__ import main; sys.exit(main())' "\$@"
LAUNCH
chmod 755 "$bin/petra-setup"

if [ "$mode" != "--cli-only" ]; then
    for n in $sizes; do
        install -D -m 644 "$here/petra_setup/assets/icons/petra-setup-$n.png" \
            "$share/icons/hicolor/${n}x${n}/apps/petra-setup.png"
    done
    command -v gtk-update-icon-cache >/dev/null && \
        gtk-update-icon-cache -q -f -t "$share/icons/hicolor" 2>/dev/null || true
    install -D -m 644 "$here/data/petra-setup.desktop" "$desktop"
    sed -i "s|^Exec=petra-setup|Exec=$bin/petra-setup|" "$desktop"
    command -v update-desktop-database >/dev/null && \
        update-desktop-database "$share/applications" 2>/dev/null || true
    # On an X11 session Qt needs this library; a Wayland session (Rocky's default) does not.
    if command -v rpm >/dev/null && ! rpm -q xcb-util-cursor >/dev/null 2>&1; then
        echo "Note: on an X11 session the window also needs: sudo dnf install xcb-util-cursor"
    fi
fi

echo
echo "Installed: $("$bin/petra-setup" --version)"
case ":$PATH:" in
    *":$bin:"*) echo "Start it from the app menu, or run: petra-setup" ;;
    *) echo "Run it with: $bin/petra-setup   ($bin is not on your PATH yet)" ;;
esac
