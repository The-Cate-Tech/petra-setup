#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
#
# Build the release into dist/. The RPM is the only package there is (docs/DECISIONS.md, D-98).
#
#   phosphor-petra-installer-VERSION-vendored.tar        the source with its Qt, for rpmbuild
#   phosphor-petra-installer-VERSION-1.el10.x86_64.rpm   for dnf and GNOME Software
#   SHA256SUMS                                           of the RPM
#
#   scripts/build-release.sh           both (on Rocky Linux 10 or RHEL 10, with rpm-build)
#   scripts/build-release.sh source    only the source, on any Linux with curl
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
DIST="$ROOT/dist"
WORK="${PETRA_BUILD_DIR:-$ROOT/build}"
PKG=phosphor-petra-installer
VERSION=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$ROOT/petra_setup/__init__.py")
WHAT="${1:-all}"
case "$WHAT" in all|source) ;; *) sed -n '5,13p' "$0" >&2; exit 2 ;; esac
[ "$WHAT" = source ] || command -v rpmbuild >/dev/null \
    || { echo "rpmbuild is missing: sudo dnf install rpm-build" >&2; exit 1; }
mkdir -p "$DIST" "$WORK" "$ROOT/vendor"

# the two pinned Qt wheels, into vendor/; kept when they are already right
PINS="$ROOT/packaging/bundle-requirements.txt"
wheels=()
# shellcheck disable=SC2013  # a URL holds no spaces
for url in $(sed -n 's/^# *\(https:.*[.]whl\)$/\1/p' "$PINS"); do
    name=$(basename "$url")
    [ -f "$ROOT/vendor/$name" ] || curl -fL --retry 3 --progress-bar -o "$ROOT/vendor/$name" "$url"
    grep -F "$(sha256sum "$ROOT/vendor/$name" | cut -d' ' -f1)" "$PINS" >/dev/null \
        || { rm -f "$ROOT/vendor/$name"; echo "$name does not match its pinned hash." >&2; exit 1; }
    wheels+=("vendor/$name")
done
[ "${#wheels[@]}" -eq 2 ] || { echo "Expected two wheels in $PINS." >&2; exit 1; }

# a clean copy of the source, marked as a built one (docs/EDITIONS.md)
stage="$WORK/stage/$PKG-$VERSION"
rm -rf "$WORK/stage"
mkdir -p "$stage"
(cd "$ROOT" && tar -c --exclude=__pycache__ --exclude='*.pyc' --exclude=.pytest_cache \
    LICENSE README.md CHANGELOG.md CONTRIBUTING.md SECURITY.md THIRD-PARTY.md TRADEMARKS.md \
    pyproject.toml petra-setup .gitignore .github Makefile petra_setup data docs licenses \
    packaging scripts tests "${wheels[@]}") | tar -x -C "$stage"
sed -i 's/^BUILT = .*/BUILT = "full"  # written by scripts\/build-release.sh/' "$stage/petra_setup/edition.py"
grep -q '^BUILT = "full"' "$stage/petra_setup/edition.py"

# fixed owner, order and times, so the same source always gives the same file
tar -C "$WORK/stage" --sort=name --owner=0 --group=0 --numeric-owner \
    --mtime="@${SOURCE_DATE_EPOCH:-$(date +%s)}" -cf "$DIST/$PKG-$VERSION-vendored.tar" "$PKG-$VERSION"
echo "built dist/$PKG-$VERSION-vendored.tar"
[ "$WHAT" = all ] || exit 0

rpmbuild -tb --define "_topdir $WORK/rpm" "$DIST/$PKG-$VERSION-vendored.tar"
cp "$WORK/rpm/RPMS/x86_64/$PKG-$VERSION-"*.x86_64.rpm "$DIST/"
(cd "$DIST" && sha256sum -- "$PKG-$VERSION-"*.x86_64.rpm | tee SHA256SUMS)
