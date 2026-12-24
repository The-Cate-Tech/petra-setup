#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
#
# The Claude app on Rocky Linux and RHEL 10, from Anthropic's own signed Debian package.
#
#   claude-desktop.sh install   install, or update to the newest version
#   claude-desktop.sh rpm DIR   only build the RPM, and leave it in DIR
#   claude-desktop.sh remove    take it out again (your sign-in and chats stay in ~/.config)
#
# Run it as your own user. It calls sudo only to hand the finished RPM to dnf.
#
# Anthropic publishes the Claude app for Debian and Ubuntu only. This checks the package
# exactly as apt would before trusting it:
#   1. Anthropic's signing key must have the fingerprint recorded below, and nothing else;
#   2. that key must have signed the repository's Release file, which must not be stale;
#   3. Release gives the SHA-256 of the package list; the list must match it;
#   4. the list gives the SHA-256 of the package; the package must match it.
# Anything that does not match stops the script before a single file is installed. Then it
# packs the same files, unchanged, into an RPM on this computer, so dnf knows the app,
# installs the libraries it needs, and removes it cleanly. The RPM is for this computer:
# the app is Anthropic's, not free software, and not ours to hand on.
set -Eeuo pipefail
export LC_ALL=C
trap '[ "$?" -eq 3 ] || printf "STOPPED: claude-desktop failed unexpectedly at line %s.\n" "$LINENO" >&2' ERR

BASE=https://downloads.claude.ai/claude-desktop
KEY_URL=$BASE/key.asc
REPO=$BASE/apt/stable
FPR=31DDDE24DDFAB679F42D7BD2BAA929FF1A7ECACE   # Anthropic, recorded 2026-12-06
OLD=/opt/claude-desktop            # where Phosphor Petra Installer up to 0.3 unpacked it
# what the app's binary links against, worked out with ldd on a bare Rocky 10.3
LIBS="alsa-lib at-spi2-atk at-spi2-core atk cairo cups-libs gtk3 libX11 libXcomposite
libXdamage libXext libXfixes libXrandr libXtst libnotify libsecret libxcb mesa-libgbm nspr nss
nss-util pango xdg-utils"

say() { printf '==> %s\n' "$*"; }
die() { printf 'STOPPED: %s\n' "$*" >&2; exit 3; }   # 3: a stop that already said why
[ "$(id -u)" -ne 0 ] || die "run this as your own user: it calls sudo itself."

remove_old() {   # the copy that 0.3 and older unpacked under /opt
    [ -e "$OLD/.petra-version" ] || [ -e /usr/local/sbin/petra-claude-desktop ] || return 0
    sudo rm -rf "$OLD" "$OLD.new" "$OLD.old"
    sudo rm -f /usr/local/bin/claude-desktop /usr/local/sbin/petra-claude-desktop \
        /usr/local/share/applications/com.anthropic.Claude.desktop \
        /usr/local/share/mime/packages/com.anthropic.Claude.xml
    sudo find /usr/local/share/icons/hicolor -name claude-desktop.png -delete 2>/dev/null || true
    say "The older copy in $OLD is gone; the RPM takes over"
}

remove() {
    if rpm -q claude-desktop >/dev/null 2>&1; then sudo dnf remove -y claude-desktop; fi
    remove_old
    say "Removed. Your sign-in and settings stay in ~/.config/Claude until you delete them."
}

build() {   # sets VERSION, and RPM unless that version is installed already
    local have want version file tool
    for tool in ar xz gpg curl rpmbuild; do
        command -v "$tool" >/dev/null || die "$tool is missing (sudo dnf install binutils xz gnupg2 curl rpm-build)."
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
    VERSION=${version//-/.}          # an RPM version holds no dash
    RPM=
    if [ -z "${1:-}" ] && [ "$(rpm -q --qf '%{VERSION}' claude-desktop 2>/dev/null)" = "$VERSION" ]; then
        return 0
    fi

    say "Downloading Claude $version"
    curl -fL --progress-bar -o "$work/claude.deb" "$REPO/$file"
    have=$(sha256sum "$work/claude.deb" | cut -d' ' -f1)
    [ "$have" = "$want" ] || die "the package does not match the signed list."
    say "Every check passed: key, signature, list and package"

    (cd "$work" && ar x claude.deb data.tar.xz)
    mkdir "$work/root"
    tar -xJf "$work/data.tar.xz" -C "$work/root" ./usr
    [ -x "$work/root/usr/lib/claude-desktop/claude-desktop" ] || die "the package has no claude-desktop."
    rm -rf "$work/root/usr/share/lintian" "$work/root/usr/share/doc-base"
    mkdir -p "$work/root/usr/bin" "$work/root/usr/share/mime/packages"
    ln -sfn ../lib/claude-desktop/claude-desktop "$work/root/usr/bin/claude-desktop"
    if [ -f "$work/root/usr/lib/claude-desktop/resources/linux-mime/com.anthropic.Claude.xml" ]; then
        cp "$work/root/usr/lib/claude-desktop/resources/linux-mime/com.anthropic.Claude.xml" \
            "$work/root/usr/share/mime/packages/"
    fi
    chmod -R u+rwX,go+rX "$work/root"

    say "Packing it as an RPM"
    {
        printf '%s\n' '%global debug_package %{nil}' '%global __os_install_post %{nil}' \
            '%global _build_id_links none' '%global _binary_payload w3T0.zstdio' \
            'Name: claude-desktop' "Version: $VERSION" 'Release: 1.petra' \
            "Summary: Anthropic's Claude app" \
            "License: Proprietary (Anthropic's terms)" 'URL: https://claude.ai/' \
            'Vendor: Anthropic, repacked on this computer by Phosphor Petra Installer' 'AutoReqProv: no'
        for tool in $LIBS; do echo "Requires: $tool"; done
        printf '%s\n' '%description' \
            "The Claude app exactly as Anthropic's signed Debian package holds it, repacked" \
            'on this computer. Anthropic supports it on Debian and Ubuntu only.' \
            '%install' "cp -a \"$work/root/.\" %{buildroot}/" '%files' '%defattr(-,root,root,-)'
        # every file and link by name; folders only where the app owns them
        (cd "$work/root" && find usr/lib/claude-desktop -type d -printf '%%dir "/%p"\n' \
            && find usr \( -type f -o -type l \) ! -name chrome-sandbox -printf '"/%p"\n')
        # Electron's sandbox helper must be setuid root, as the Debian package ships it
        echo '%attr(4755,root,root) /usr/lib/claude-desktop/chrome-sandbox'
    } > "$work/claude-desktop.spec"
    rpmbuild -bb --define "_topdir $work/rpmbuild" --define "_rpmdir $work" \
        --define '_rpmfilename %{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}.rpm' --target x86_64 \
        "$work/claude-desktop.spec" > "$work/rpmbuild.log" 2>&1 \
        || { tail -n 20 "$work/rpmbuild.log" >&2; die "the RPM could not be built."; }
    RPM="$work/claude-desktop-$VERSION-1.petra.x86_64.rpm"
    [ -f "$RPM" ] || die "rpmbuild made no RPM."
}

case "${1:-}" in
    install)
        build
        if [ -z "$RPM" ]; then
            say "Claude $VERSION is already installed and is the newest."
        else
            sudo dnf install -y "$RPM"
            say "Claude $VERSION is installed. Open it from the app menu, or run claude-desktop."
        fi
        remove_old
        ;;
    rpm)
        [ -d "${2:-}" ] || die "say which folder to put the RPM in."
        build always
        cp "$RPM" "$2/"
        say "Built $2/$(basename "$RPM"). It is for your own computers: the app is Anthropic's."
        ;;
    remove) remove ;;
    *) sed -n '7,9p' "$0"; exit 2 ;;
esac
