# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Apps: Proton, Claude and Flatseal. Each from its publisher, each optional.

An RPM wherever a trustworthy one exists for Enterprise Linux 10 (D-88). Proton VPN and
Lumo have none, so those two stay Flatpaks.
"""

from ..stepkit import OK, Cmd, Step, fetched, flatpak
from ..system import SysInfo


def _has_fetched(info: SysInfo) -> tuple[str, str]:
    if not info.fetched_apps:
        return ("na", "Nothing that needs this is installed. dnf and Flatpak update the rest.")
    return OK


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
                      "Install it (EPEL)."),),
        requires=("epel",), recommended=True,
        undo=("sudo dnf remove flatseal",),
    ),
    flatpak("proton-vpn", "apps", "Proton VPN", "com.protonvpn.www",
            "Proton's VPN client.",
            "Proton's RPMs are built for Fedora's Python and do not install on Enterprise "
            "Linux 10, so the Flatpak is the route that works and updates itself here.",
            "GPL-3.0 (the client). The VPN service is a hosted service",
            notes=("With the kill switch on, the VPN can block your home network and "
                   "Tailscale. Test a media server with it on before others rely on it.",)),
    fetched("proton-pass", "Proton Pass", "proton-pass",
            "Proton's password manager.",
            "Proton publishes an RPM but no repository for it. This fetches the newest one, "
            "checks it against the SHA-512 Proton publishes, and hands it to dnf.",
            "GPL-3.0 (the client). The service is hosted by Proton",
            source_url="https://proton.me/pass/download", older_flatpak="me.proton.Pass",
            notes=("Proton does not sign this RPM. The checksum shows the download is the "
                   "file proton.me offers; it trusts proton.me itself.",)),
    fetched("proton-mail", "Proton Mail", "proton-mail",
            "Proton's mail and calendar app.",
            "Proton publishes an RPM but no repository for it. This fetches the newest one, "
            "checks it against the SHA-512 Proton publishes, and hands it to dnf.",
            "GPL-3.0 (the client). The service is hosted by Proton",
            source_url="https://proton.me/mail/download", older_flatpak="me.proton.Mail"),
    fetched("proton-bridge", "Proton Mail Bridge", "protonmail-bridge",
            "Lets a normal mail program (Thunderbird, say) read Proton Mail.",
            "Only needed if you use a separate mail program. Needs a paid Proton plan. The "
            "RPM is signed, and its signature is checked against Proton's recorded key.",
            "GPL-3.0", source_url="https://proton.me/mail/bridge",
            older_flatpak="ch.protonmail.protonmail-bridge"),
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
            "is used. Its files are then packed, unchanged, into an RPM on this computer, so "
            "dnf knows the app, brings the libraries it needs, and can remove it cleanly.",
        license="Proprietary: Anthropic's terms. Bundles Electron (MIT) and others",
        nonfree=True, terms_url="https://www.anthropic.com/legal/consumer-terms",
        unsupported="Anthropic supports the Claude app on Debian and Ubuntu only. This "
                    "repacks Anthropic's own signed package for Rocky, which Anthropic "
                    "does not test. If it misbehaves, claude.ai in a browser always works.",
        source_url="https://code.claude.com/docs/en/desktop-linux",
        check="rpm -q claude-desktop >/dev/null 2>&1",
        commands=(
            Cmd("sudo dnf install -y binutils xz rpm-build",
                "`ar` and `xz` unpack a Debian package; `rpm-build` packs an RPM."),
            Cmd("bash @{helper:claude-desktop.sh} install",
                "Verify the repository's signature, then the package list, then the "
                "package; pack it as an RPM and install that with dnf. A newer version "
                "replaces the old one; the same version is left alone."),
        ),
        notes=(
            "Updates: 'Update the apps dnf cannot' fetches them. The Claude app "
            "does not update itself on Linux, and Anthropic has no dnf repository for it.",
            "The RPM is made for your own computers. Do not pass it on: the app belongs to "
            "Anthropic and is not free software.",
            "Cowork needs hardware virtualisation: `sudo dnf install qemu-kvm edk2-ovmf "
            "virtiofsd` and `sudo usermod -aG kvm $USER`, then log out and back in.",
            "Your sign-in is kept in GNOME's keyring, which Rocky Workstation has.",
            "Claude Code, the command-line tool, has a Rocky repository of its own: see "
            "'Claude Code' under Developer tools.",
        ),
        undo=("sudo dnf remove claude-desktop",),
    ),
    Step(
        id="refresh-apps", group="apps", title="Update the apps dnf cannot",
        summary="Newer releases of the Proton and Claude apps installed here.",
        why="Some publishers offer a package but no repository for this system, so `dnf upgrade` "
            "never hears about a new version. This looks for one for every app Phosphor Petra Installer "
            "installed that way, checks it as it did the first time, and installs it.",
        license="Part of Phosphor Petra Installer (GPL-3.0-or-later)",
        commands=(
            Cmd("bash @{helper:petra-fetch} update",
                "Look for newer releases of the Proton apps installed here, and "
                "install them."),
            Cmd("if rpm -q claude-desktop >/dev/null 2>&1 || [ -d /opt/claude-desktop ]; then\n"
                "  sudo dnf install -y binutils xz rpm-build\n"
                "  bash @{helper:claude-desktop.sh} install\n"
                "fi", "The same for the Claude app, if it is installed."),
        ),
        when=_has_fetched, repeatable=True,
        notes=("Everything else updates by itself: RPMs with `sudo dnf upgrade`, Flatpaks "
               "with `flatpak update`, or both in GNOME Software.",),
    ),
)
