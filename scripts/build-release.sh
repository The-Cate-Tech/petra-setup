#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
#
# Build the release files into dist/:
#
#   petra-setup-VERSION.tar.gz                     full edition, with install.sh
#   petra-setup-addons-VERSION.tar.gz              Add-ons edition
#   Petra-Setup-VERSION-x86_64.AppImage            full edition, one file, no install
#   Petra-Setup-Add-ons-VERSION-x86_64.AppImage    Add-ons edition
#   Petra-Setup-x86_64.AppImage                    the full AppImage again, under a name
#                                                  that never changes, so that
#                                                  .../releases/latest/download/... always
#                                                  gives the newest one
#   SHA256SUMS
#
#   scripts/build-release.sh              everything
#   scripts/build-release.sh tarballs     only the two tarballs (needs nothing but tar)
#
# The two editions are the same source. The only difference is one line, `BUILT`, in
# petra_setup/edition.py, which this script writes into each copy.
#
# What goes into an AppImage: CPython from python-build-standalone (fetched with uv),
# Qt for Python's essentials from PyPI, and Petra Setup. None of the software Petra Setup
# installs is inside: not a driver, not an app. THIRD-PARTY.md lists what is bundled.
#
# Needs for the AppImages: uv (https://docs.astral.sh/uv/) and curl, or the overrides
# below. Offline or behind a proxy:
#   PETRA_PYTHON_DIR=<an unpacked python-build-standalone cpython-3.12 folder>  skips uv
#   APPIMAGETOOL=<appimagetool binary>          skips its download
#   APPIMAGE_RUNTIME=<runtime-x86_64 file>      spares appimagetool fetching its runtime
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
DIST="$ROOT/dist"
WORK="${PETRA_BUILD_DIR:-$ROOT/build}"
VERSION=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$ROOT/petra_setup/__init__.py")
ARCH=x86_64
TOOL_URL="https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"
WHAT="${1:-all}"

rm -rf "$WORK/stage" "$WORK/AppDir"
mkdir -p "$DIST" "$WORK"

# A clean copy of the source for one edition, in $WORK/stage/<name>.
stage() {   # stage EDITION FOLDER_NAME
    local dest="$WORK/stage/$2"
    rm -rf "$dest"
    mkdir -p "$dest"
    (cd "$ROOT" && tar -c --exclude=__pycache__ --exclude='*.pyc' --exclude=.pytest_cache \
        LICENSE README.md CHANGELOG.md CONTRIBUTING.md SECURITY.md THIRD-PARTY.md \
        TRADEMARKS.md pyproject.toml install.sh petra-setup .gitignore .github \
        petra_setup data docs scripts tests) | tar -x -C "$dest"
    sed -i "s/^BUILT = .*/BUILT = \"$1\"  # written by scripts\/build-release.sh/" \
        "$dest/petra_setup/edition.py"
    grep -q "^BUILT = \"$1\"" "$dest/petra_setup/edition.py"
}

tarball() { # tarball EDITION FOLDER_NAME
    stage "$1" "$2"
    # fixed owner, order and times, so the same source always gives the same tarball
    tar -C "$WORK/stage" --sort=name --owner=0 --group=0 --numeric-owner \
        --mtime="@${SOURCE_DATE_EPOCH:-$(date +%s)}" -czf "$DIST/$2.tar.gz" "$2"
    echo "built dist/$2.tar.gz"
}

python_for_appimage() {
    if [ -n "${PETRA_PYTHON_DIR:-}" ]; then
        PYSRC="$PETRA_PYTHON_DIR"
    else
        command -v uv >/dev/null || { echo "uv is needed to fetch Python (or set PETRA_PYTHON_DIR)." >&2; exit 1; }
        # everything uv writes stays in the work folder
        UV_PYTHON_INSTALL_DIR="$WORK/pythons" UV_PYTHON_BIN_DIR="$WORK/bin" \
            UV_CACHE_DIR="$WORK/cache" uv python install --quiet 3.12
        PYSRC=$(find "$WORK/pythons" -maxdepth 1 -type d -name 'cpython-3.12*' | sort | tail -1)
    fi
    [ -x "$PYSRC/bin/python3" ] || { echo "No Python found in '$PYSRC'." >&2; exit 1; }
}

appimage() { # appimage EDITION FOLDER_NAME OUTPUT_NAME
    local app="$WORK/AppDir" py
    stage "$1" "$2"
    rm -rf "$app"
    mkdir -p "$app/usr" "$app/usr/share/applications" "$app/usr/share/doc/petra-setup" \
        "$app/usr/share/icons/hicolor/scalable/apps"
    cp -a "$PYSRC" "$app/usr/python"
    # uv marks its Pythons "managed, do not install into". This is our own copy.
    find "$app/usr/python/lib" -maxdepth 2 -name EXTERNALLY-MANAGED -delete
    py="$app/usr/python/bin/python3"
    "$py" -I -m pip install --quiet --disable-pip-version-check --no-warn-script-location \
        "PySide6-Essentials>=6.6"
    # Petra Setup is plain Python: copying it in is the whole install
    cp -R "$WORK/stage/$2/petra_setup" \
        "$(find "$app/usr/python/lib" -maxdepth 2 -type d -name site-packages | head -1)/"

    # Trim what a widgets-only program never loads. Everything kept is still LGPL Qt,
    # unmodified. If a platform ever fails to start, this list is the first suspect.
    local qt
    qt=$(find "$app/usr/python/lib" -type d -path '*site-packages/PySide6' | head -1)
    rm -rf "$qt/Qt/qml" "$qt/Qt/translations" "$qt/Qt/resources" "$qt/Qt/libexec" \
        "$qt/examples" "$qt/glue" "$qt/include" "$qt/typesystems" "$qt/doc" "$qt/scripts"
    find "$qt" -maxdepth 1 -type f \( -name 'assistant' -o -name 'designer' -o -name 'linguist' \
        -o -name 'lrelease' -o -name 'lupdate' -o -name 'qmllint' -o -name 'qmlls' \
        -o -name 'qmlformat' -o -name 'balsam*' -o -name 'qsb' -o -name 'svgtoqml' \) -delete
    for unused in Quick Qml Pdf Designer Help Sql Test Concurrent PrintSupport Xml Labs \
                  UiTools OpenGLWidgets Network ShaderTools StateMachine; do
        find "$qt" \( -name "libQt6${unused}*.so*" -o -name "Qt${unused}*.abi3.so" \
            -o -name "Qt${unused}*.pyi" \) -delete
    done
    rm -rf "$qt/Qt/plugins/"{sqldrivers,qmltooling,qmlls,qmllint,designer,assetimporters,sceneparsers,networkinformation,tls,printsupport,generic,multimedia,scxmldatamodel,renderers,geometryloaders,position,sensors,texttospeech,canbus,help}
    # Python's own tests and Tk are not needed either
    rm -rf "$app/usr/python/lib/python3.12/test" "$app/usr/python/lib/python3.12/idlelib" \
        "$app/usr/python/lib/python3.12/tkinter" "$app/usr/python/lib/python3.12/ensurepip" \
        "$app/usr/python/lib/"{tcl*,tk*,itcl*,thread*,libtcl*,libtk*} "$app/usr/python/share" \
        "$app/usr/python/include"
    find "$app" -name __pycache__ -type d -prune -exec rm -rf {} +

    cat > "$app/AppRun" <<'RUN'
#!/bin/sh
# Petra Setup's AppImage entry: the bundled Python, cut off from any Python settings in
# the environment, so the system's and the user's packages cannot leak in.
here=$(dirname "$(readlink -f "$0")")
unset PYTHONHOME PYTHONPATH PYTHONSTARTUP
exec "$here/usr/python/bin/python3" -I -m petra_setup "$@"
RUN
    chmod 755 "$app/AppRun"
    cp "$ROOT/data/petra-setup.desktop" "$app/petra-setup.desktop"
    cp "$ROOT/data/petra-setup.desktop" "$app/usr/share/applications/"
    # the icon: at the top for the AppImage itself (.DirIcon is what file managers and
    # Gear Lever show), and at every size for desktops that integrate it
    local icons="$ROOT/petra_setup/assets/icons" n
    cp "$icons/petra-setup-256.png" "$app/petra-setup.png"
    ln -sf petra-setup.png "$app/.DirIcon"
    for n in 16 24 32 48 64 128 256 512; do
        install -D -m 644 "$icons/petra-setup-$n.png" \
            "$app/usr/share/icons/hicolor/${n}x${n}/apps/petra-setup.png"
    done
    cp "$ROOT/data/petra-setup.svg" "$app/usr/share/icons/hicolor/scalable/apps/petra-setup.svg"
    cp "$ROOT/LICENSE" "$ROOT/THIRD-PARTY.md" "$ROOT/TRADEMARKS.md" "$ROOT/README.md" \
        "$app/usr/share/doc/petra-setup/"
    cp -R "$ROOT/docs" "$app/usr/share/doc/petra-setup/docs"
    # exactly what is bundled, for anyone who wants the corresponding source
    {
        echo "Bundled in this AppImage (see THIRD-PARTY.md for licences and sources):"
        "$py" -I -c 'import sys; print("CPython", sys.version.split()[0], "(python-build-standalone)")'
        "$py" -I -m pip list --format=freeze --disable-pip-version-check
    } > "$app/usr/share/doc/petra-setup/BUNDLED.txt"

    # prove the bundle starts before wrapping it
    "$app/AppRun" --version
    QT_QPA_PLATFORM=offscreen "$py" -I -c 'from petra_setup import gui, askpass; print("window code loads")'

    if [ ! -x "$WORK/appimagetool" ]; then
        if [ -n "${APPIMAGETOOL:-}" ]; then
            cp "$APPIMAGETOOL" "$WORK/appimagetool"
        else
            curl -fsSL -o "$WORK/appimagetool" "$TOOL_URL"
        fi
        chmod 755 "$WORK/appimagetool"
    fi
    local runtime=()
    [ -n "${APPIMAGE_RUNTIME:-}" ] && runtime=(--runtime-file "$APPIMAGE_RUNTIME")
    APPIMAGE_EXTRACT_AND_RUN=1 ARCH="$ARCH" "$WORK/appimagetool" --no-appstream \
        "${runtime[@]}" "$app" "$DIST/$3"
    chmod 755 "$DIST/$3"
    echo "built dist/$3"
}

tarball full "petra-setup-$VERSION"
tarball addons "petra-setup-addons-$VERSION"
if [ "$WHAT" != "tarballs" ]; then
    python_for_appimage
    appimage full "petra-setup-$VERSION" "Petra-Setup-$VERSION-$ARCH.AppImage"
    appimage addons "petra-setup-addons-$VERSION" \
        "Petra-Setup-Add-ons-$VERSION-$ARCH.AppImage"
    cp "$DIST/Petra-Setup-$VERSION-$ARCH.AppImage" "$DIST/Petra-Setup-$ARCH.AppImage"
fi
# this version's files only, whatever older builds are still lying in dist/
(cd "$DIST" && {
    files=(*-"$VERSION".tar.gz *-"$VERSION"-*.AppImage)
    [ ! -e "Petra-Setup-$ARCH.AppImage" ] || files+=("Petra-Setup-$ARCH.AppImage")
    sha256sum -- "${files[@]}" 2>/dev/null > SHA256SUMS
    cat SHA256SUMS
})
