#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
#
# The Claude app on Rocky Linux, from Anthropic's own signed Debian repository.
#
#   claude-desktop.sh install   install, or update to the newest version
#   claude-desktop.sh remove    take it out again (your sign-in and chats stay in ~/.config)
#
# Anthropic publishes the Claude app for Debian and Ubuntu only. This checks the package
# exactly as apt would before trusting it, then unpacks it under /opt/claude-desktop:
#   1. Anthropic's signing key must have the fingerprint recorded below, and nothing else;
#   2. that key must have signed the repository's Release file, which must not be stale;
#   3. Release gives the SHA-256 of the package list; the list must match it;
#   4. the list gives the SHA-256 of the package; the package must match it.
# Anything that does not match stops the script before a single file is installed.
set -Eeuo pipefail
export LC_ALL=C
trap '[ "$?" -eq 3 ] || printf "STOPPED: claude-desktop failed unexpectedly at line %s.\n" "$LINENO" >&2' ERR

BASE=https://downloads.claude.ai/claude-desktop
KEY_URL=$BASE/key.asc
REPO=$BASE/apt/stable
FPR=31DDDE24DDFAB679F42D7BD2BAA929FF1A7ECACE   # Anthropic, recorded 2026-12-06
APP=/opt/claude-desktop
SELF=/usr/local/sbin/petra-claude-desktop

say() { printf '==> %s\n' "$*"; }
die() { printf 'STOPPED: %s\n' "$*" >&2; exit 3; }   # 3: a stop that already said why
[ "$(id -u)" -eq 0 ] || die "this installs under /opt: run it with sudo."

remove() {
    rm -rf "$APP" "$APP.new" "$APP.old"
    rm -f /usr/local/bin/claude-desktop /usr/local/share/applications/com.anthropic.Claude.desktop \
          /usr/local/share/mime/packages/com.anthropic.Claude.xml
    rm -f /usr/local/share/icons/hicolor/*/apps/claude-desktop.png
    command -v update-mime-database >/dev/null && update-mime-database /usr/local/share/mime || true
    command -v update-desktop-database >/dev/null && update-desktop-database -q /usr/local/share/applications || true
    rm -f "$SELF"
    say "Removed. Your sign-in and settings stay in ~/.config/Claude until you delete them."
}

install_app() {
    local have want version file
    for tool in ar xz gpg curl; do
        command -v "$tool" >/dev/null || die "$tool is missing (sudo dnf install binutils xz gnupg2 curl)."
    done
    WORK=$(mktemp -d)
    trap 'rm -rf "$WORK"' EXIT
    local work=$WORK
    export GNUPGHOME="$work/gnupg"
    mkdir -m 700 "$GNUPGHOME"

    say "Checking Anthropic's signing key"
    curl -fsSL -o "$work/key.asc" "$KEY_URL"
    have=$(gpg --show-keys --with-colons "$work/key.asc" | awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}')
    [ "$have" = "$FPR" ] || die "the key at $KEY_URL is not the one recorded ($FPR)."
    gpg -q --import "$work/key.asc" 2>/dev/null

    say "Checking the repository's signature"
    curl -fsSL -o "$work/Release" "$REPO/dists/stable/Release"
    curl -fsSL -o "$work/Release.gpg" "$REPO/dists/stable/Release.gpg"
    gpg --status-fd 1 --verify "$work/Release.gpg" "$work/Release" 2>/dev/null \
        | grep "^\[GNUPG:\] VALIDSIG .* $FPR$" >/dev/null || die "Release is not signed by Anthropic's key."
    local until
    until=$(sed -n 's/^Valid-Until: //p' "$work/Release")
    [ -n "$until" ] && [ "$(date -d "$until" +%s)" -gt "$(date +%s)" ] \
        || die "the repository's signature is out of date (Valid-Until: ${until:-none})."

    say "Checking the package list"
    want=$(awk '/^SHA256:/ {f=1; next} /^[^ ]/ {f=0} f && $3 == "main/binary-amd64/Packages" {print $1}' "$work/Release")
    curl -fsSL -o "$work/Packages" "$REPO/dists/stable/main/binary-amd64/Packages"
    have=$(sha256sum "$work/Packages" | cut -d' ' -f1)
    [ -n "$want" ] && [ "$have" = "$want" ] || die "the package list does not match Release."

    # the newest claude-desktop in the list: "version filename sha256"
    read -r version file want < <(awk '
        /^Package: / {p = $2} /^Version: / {v = $2} /^Filename: / {f = $2} /^SHA256: / {s = $2}
        /^$/ { if (p == "claude-desktop" && f != "") print v, f, s; p = v = f = s = "" }
        END { if (p == "claude-desktop" && f != "") print v, f, s }' "$work/Packages" | sort -V | tail -n 1)
    [ -n "${version:-}" ] || die "the package list has no claude-desktop."
    [[ "$file" =~ ^pool/main/c/claude-desktop/claude-desktop_[A-Za-z0-9.+~-]+_amd64\.deb$ ]] \
        || die "unexpected package path: $file"
    if [ "$(cat "$APP/.petra-version" 2>/dev/null)" = "$version" ]; then
        say "Claude $version is already installed and is the newest."
        [ "$(readlink -f -- "$0")" = "$SELF" ] || install -m 755 "$0" "$SELF"
        return
    fi

    say "Downloading Claude $version"
    curl -fL --progress-bar -o "$work/claude.deb" "$REPO/$file"
    have=$(sha256sum "$work/claude.deb" | cut -d' ' -f1)
    [ "$have" = "$want" ] || die "the package does not match the signed list."
    say "Every check passed: key, signature, list and package"

    (cd "$work" && ar x claude.deb data.tar.xz)
    mkdir "$work/root"
    tar -xJf "$work/data.tar.xz" -C "$work/root" ./usr/lib/claude-desktop ./usr/share/icons \
        ./usr/share/applications
    [ -x "$work/root/usr/lib/claude-desktop/claude-desktop" ] || die "the package has no claude-desktop."

    rm -rf "$APP.new" "$APP.old"
    cp -a "$work/root/usr/lib/claude-desktop" "$APP.new"
    chown -R root:root "$APP.new"
    # Electron's sandbox helper must be setuid root, as the Debian package ships it
    chmod 4755 "$APP.new/chrome-sandbox"
    printf '%s\n' "$version" > "$APP.new/.petra-version"
    [ ! -e "$APP" ] || mv "$APP" "$APP.old"
    mv "$APP.new" "$APP"
    rm -rf "$APP.old"

    ln -sfn "$APP/claude-desktop" /usr/local/bin/claude-desktop
    mkdir -p /usr/local/share/applications /usr/local/share/mime/packages /usr/local/share/icons
    sed 's|^Exec=claude-desktop|Exec=/usr/local/bin/claude-desktop|' \
        "$work/root/usr/share/applications/com.anthropic.Claude.desktop" \
        > /usr/local/share/applications/com.anthropic.Claude.desktop
    cp -a "$work/root/usr/share/icons/hicolor" /usr/local/share/icons/
    if [ -f "$APP/resources/linux-mime/com.anthropic.Claude.xml" ]; then
        install -m 644 "$APP/resources/linux-mime/com.anthropic.Claude.xml" /usr/local/share/mime/packages/
        command -v update-mime-database >/dev/null && update-mime-database /usr/local/share/mime || true
    fi
    command -v update-desktop-database >/dev/null && update-desktop-database -q /usr/local/share/applications || true
    command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -f /usr/local/share/icons/hicolor || true
    command -v restorecon >/dev/null && restorecon -R "$APP" /usr/local/share/applications /usr/local/share/icons || true
    [ "$(readlink -f -- "$0")" = "$SELF" ] || install -m 755 "$0" "$SELF"
    say "Claude $version is installed. Open it from the app menu, or run claude-desktop."
    say "To update later: sudo /usr/local/sbin/petra-claude-desktop install"
}

case "${1:-}" in
    install) install_app ;;
    remove) remove ;;
    *) sed -n '5,8p' "$0"; exit 2 ;;
esac
