# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Apps: office, privacy, Claude and Phosphor. Each from its publisher, each optional."""

from ..stepkit import Cmd, Step, flatpak

PHOSPHOR = "https://github.com/The-Cate-Tech/phosphor/releases/latest/download"
# what the Claude app's binary links against, worked out with ldd on a bare Rocky 10.3
CLAUDE_LIBS = ("alsa-lib at-spi2-atk at-spi2-core atk cairo cups-libs gtk3 libX11 "
               "libXcomposite libXdamage libXext libXfixes libXrandr libxcb mesa-libgbm nspr "
               "nss nss-util pango libnotify libsecret xdg-utils libXtst")

STEPS = (
    Step(
        id="flatseal", group="apps", title="Flatseal",
        summary="See and change what each Flatpak app is allowed to reach.",
        why="A sandbox is only as tight as its permissions. Flatseal shows every app's "
            "file, device and network access and lets you narrow it. EPEL packages it, so "
            "it updates with the system.",
        license="GPL-3.0-or-later", source_url="https://github.com/tchx84/Flatseal",
        check="rpm -q flatseal >/dev/null 2>&1",
        commands=(Cmd("sudo dnf install -y flatseal",
                      "Install it (EPEL on Rocky; Fedora has it)."),),
        requires=("epel",), recommended=True,
        undo=("sudo dnf remove flatseal",),
    ),
    flatpak("libreoffice", "apps", "LibreOffice", "org.libreoffice.LibreOffice",
            "The office suite: documents, spreadsheets, presentations.",
            "Red Hat removed LibreOffice from Enterprise Linux 10, so Rocky 10 has no "
            "package for it. The Flatpak is published by The Document Foundation itself "
            "and updates with your other apps.",
            "MPL-2.0", recommended=True,
            notes=("It opens and saves Microsoft Office files. For the closest layout "
                   "match, install the fonts the document uses.",)),
    flatpak("proton-vpn", "apps", "Proton VPN", "com.protonvpn.www",
            "Proton's VPN client.",
            "Proton has no repository for Enterprise Linux (its RPM repository is built "
            "for Fedora), so the Flatpak is the route that updates itself here.",
            "GPL-3.0 (the client). The VPN service is a hosted service",
            notes=("With the kill switch on, the VPN can block your home network and "
                   "Tailscale. Test a media server with it on before others rely on it.",)),
    flatpak("proton-pass", "apps", "Proton Pass", "me.proton.Pass",
            "Proton's password manager.",
            "Installed as a Flatpak so it updates with everything else.",
            "GPL-3.0 (the client)"),
    flatpak("proton-mail", "apps", "Proton Mail", "me.proton.Mail",
            "Proton's mail and calendar app.",
            "Installed as a Flatpak so it updates with everything else.",
            "GPL-3.0 (the client)"),
    flatpak("proton-bridge", "apps", "Proton Mail Bridge", "ch.protonmail.protonmail-bridge",
            "Lets a normal mail program (Thunderbird, say) read Proton Mail.",
            "Only needed if you use a separate mail program. Needs a paid Proton plan.",
            "GPL-3.0"),
    flatpak("lumo", "apps", "Lumo", "me.proton.Lumo",
            "Proton's AI assistant, with conversations kept under zero-access encryption.",
            "Proton publishes Lumo for Linux on Flathub. It updates with your other apps.",
            "GPL-3.0-only (the client). The assistant itself is a hosted service",
            notes=("The app is a window onto Proton's service: your questions go to "
                   "Proton's servers to be answered.",)),
    Step(
        id="claude-desktop", group="apps", title="Claude",
        summary="Anthropic's Claude app: chat, Claude Code, and Cowork.",
        why="Anthropic publishes the Claude app for Linux as a signed Debian package. "
            "This step checks that package the way apt would: Anthropic's key, recorded "
            "here, signs the repository index; the index gives the package list's "
            "checksum; the list gives the package's. Only a package that passes all three "
            "is unpacked, into /opt/claude-desktop, with a menu entry.",
        license="Proprietary: Anthropic's terms. Bundles Electron (MIT) and others",
        nonfree=True, terms_url="https://www.anthropic.com/legal/consumer-terms",
        unsupported="Anthropic supports the Claude app on Debian and Ubuntu only. This "
                    "unpacks Anthropic's own signed package on Rocky, which Anthropic "
                    "does not test. If it misbehaves, claude.ai in a browser always works.",
        source_url="https://code.claude.com/docs/en/desktop-linux",
        check="test -x /opt/claude-desktop/claude-desktop",
        commands=(
            Cmd(f"sudo dnf install -y binutils xz {CLAUDE_LIBS}",
                "`ar` and `xz` unpack Debian packages; the rest are the libraries the app "
                "links against. Rocky Workstation has nearly all of them already."),
            Cmd("sudo bash @{helper:claude-desktop.sh} install",
                "Verify the repository's signature, then the package list, then the "
                "package; install it under /opt/claude-desktop with a menu entry. A newer "
                "version replaces the old one; the same version is left alone."),
        ),
        repeatable=True,
        notes=(
            "Updates: run this step again, or `sudo /usr/local/sbin/petra-claude-desktop install`. The "
            "Claude app does not update itself on Linux, and Rocky's updates do not know "
            "about it.",
            "Cowork needs hardware virtualisation: `sudo dnf install qemu-kvm edk2-ovmf "
            "virtiofsd` and `sudo usermod -aG kvm $USER`, then log out and back in.",
            "Your sign-in is kept in GNOME's keyring, which Rocky Workstation has.",
            "Claude Code, the command-line tool, has a Rocky repository of its own: see "
            "'Claude Code' under Developer tools.",
        ),
        undo=("sudo /usr/local/sbin/petra-claude-desktop remove",),
    ),
    Step(
        id="phosphor", group="apps", title="Phosphor",
        summary="Local AI with a voice and a CRT instrument panel, by Cate-Tech.",
        why="Phosphor runs language models on this computer, with nothing sent anywhere. "
            "It ships as one AppImage; this fetches the newest release from GitHub, checks "
            "it against the release's published checksums, and puts it in ~/Applications.",
        license="GPL-3.0-or-later",
        source_url="https://github.com/The-Cate-Tech/phosphor",
        check="test -x ~/Applications/Phosphor-x86_64.AppImage",
        commands=(
            Cmd("mkdir -p ~/Applications && cd ~/Applications\n"
                f"curl -fL --progress-bar -o Phosphor-x86_64.AppImage.part "
                f"{PHOSPHOR}/Phosphor-x86_64.AppImage\n"
                f"curl -fsSL -o Phosphor.SHA256SUMS {PHOSPHOR}/SHA256SUMS\n"
                "want=$(awk '$2 ~ /^[*]?Phosphor-x86_64[.]AppImage$/ {print $1}' "
                "Phosphor.SHA256SUMS)\n"
                "have=$(sha256sum Phosphor-x86_64.AppImage.part | cut -d' ' -f1)\n"
                "rm -f Phosphor.SHA256SUMS\n"
                'if [ -z "$want" ] || [ "$want" != "$have" ]; then\n'
                '  rm -f Phosphor-x86_64.AppImage.part\n'
                '  echo "The download does not match the release\'s checksum. Stopping."; '
                'exit 1\n'
                'fi\n'
                "chmod +x Phosphor-x86_64.AppImage.part\n"
                "mv -f Phosphor-x86_64.AppImage.part Phosphor-x86_64.AppImage\n"
                'echo "Checksum matches. Phosphor is in ~/Applications."',
                "Download the newest release and its checksums, compare, and keep the "
                "AppImage only if they match."),
        ),
        requires=("appimage-support",), repeatable=True,
        notes=("On its first start Phosphor offers to add itself to the app menu.",
               "Run this step again to update to the newest release.",
               "The checksum proves the download is the file GitHub published for the "
               "release. It is not a signature: it trusts GitHub and the Cate-Tech account."),
        undo=("rm ~/Applications/Phosphor-x86_64.AppImage",),
    ),
)
