# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Media server: Jellyfin serving one folder to the home network."""

from ..stepkit import Cmd, Param, Step, flatpak
from ..system import SysInfo


def _jellyfin_values(values: dict, info: SysInfo) -> dict:
    return {"media_ro": values["media_path"].rstrip("/") + ":ro"}


def _firewall_values(values: dict, info: SysInfo) -> dict:
    return {"rule": f'rule family="ipv4" source address="{values["lan_cidr"]}" '
                    'port port="8096" protocol="tcp" accept'}


STEPS = (
    flatpak("jellyfin", "server", "Jellyfin server", "org.jellyfin.JellyfinServer",
            "Your own media server, allowed to read one folder and nothing else.",
            "Jellyfin has no repository for Enterprise Linux 10; the guides that exist "
            "install hand-downloaded packages built for version 7. The Flatpak updates "
            "itself, and its whole state is one folder you can move to another machine.",
            "GPL-2.0",
            notes=(
                "Then open http://localhost:8096 and add libraries by their real paths. "
                "Paths are case-sensitive.",
                "State lives in ~/.var/app/org.jellyfin.JellyfinServer: users, watch "
                "history, metadata. Back that folder up; it is not stored with the media.",
                "While scanning, 'Unsupported codec with id 98304' is a font attached to "
                "an MKV for subtitles, not a missing codec.",
                "For hardware transcoding on NVIDIA: run 'NVIDIA libraries for Flatpak "
                "apps', restart Jellyfin, then Dashboard, Playback, Transcoding, NVENC.",
                "A Flatpak runs only while something starts it. See 'Start Jellyfin at "
                "boot'.")),
    Step(
        id="jellyfin-access", group="server", title="Give Jellyfin its media folder",
        summary="Read-only access to the one folder you named.",
        why="By default the sandbox cannot see your drives. Read-only access means a bug "
            "or a bad plugin cannot change or delete your library.",
        license="Flatpak (LGPL-2.1-or-later)",
        params=(Param("media_path", "Media folder", "The folder holding your library.",
                      kind="dir", example="/mnt/static_storage/media"),),
        check="flatpak override --user --show org.jellyfin.JellyfinServer 2>/dev/null "
              "| grep -cF -- @{media_ro} >/dev/null",
        commands=(
            Cmd("flatpak override --user org.jellyfin.JellyfinServer "
                "--filesystem=@{media_ro}", "Allow reading that folder, and only that."),
            Cmd("flatpak override --user --show org.jellyfin.JellyfinServer",
                "Show the result."),
        ),
        derive=_jellyfin_values, requires=("jellyfin",),
        notes=("Drop the `:ro` (in Flatseal) only if you want Jellyfin to save artwork "
               "next to your files.",),
        undo=("flatpak override --user --reset org.jellyfin.JellyfinServer",),
    ),
    Step(
        id="jellyfin-service", group="server", title="Start Jellyfin at boot",
        summary="A user service, so the server is up after a restart with nobody logged in.",
        why="Without this, every restart takes the server down until someone logs in and "
            "launches it by hand, and every TV in the house loses it.",
        license="systemd (LGPL-2.1-or-later), already installed",
        check="systemctl --user is-enabled --quiet jellyfin.service 2>/dev/null",
        commands=(
            Cmd("mkdir -p ~/.config/systemd/user\n"
                "cat > ~/.config/systemd/user/jellyfin.service <<'UNIT'\n"
                "[Unit]\n"
                "Description=Jellyfin media server (Flatpak)\n"
                "After=network-online.target\n"
                "\n"
                "[Service]\n"
                "ExecStart=/usr/bin/flatpak run --user org.jellyfin.JellyfinServer\n"
                "ExecStop=/usr/bin/flatpak kill org.jellyfin.JellyfinServer\n"
                "Restart=on-failure\n"
                "RestartSec=10\n"
                "\n"
                "[Install]\n"
                "WantedBy=default.target\n"
                "UNIT",
                "Write the service file into your own systemd folder."),
            Cmd("flatpak kill org.jellyfin.JellyfinServer 2>/dev/null || true\n"
                "systemctl --user daemon-reload && "
                "systemctl --user enable --now jellyfin.service",
                "Stop a copy started by hand (it holds port 8096), then start the service."),
            Cmd('sudo loginctl enable-linger "$USER"',
                "Let your services run at boot, before and without a login."),
            Cmd("sleep 5; systemctl --user is-active jellyfin.service",
                "Check that it is running."),
        ),
        requires=("jellyfin",),
        notes=("Add `--no-pager` to systemctl, or press q: a status screen ending in "
               "(END) is the pager, and Ctrl+C does not leave it.",
               "Also run 'Never suspend', or the server sleeps with the desktop."),
        undo=("systemctl --user disable --now jellyfin.service",
              "rm ~/.config/systemd/user/jellyfin.service",
              'sudo loginctl disable-linger "$USER"'),
    ),
    Step(
        id="jellyfin-firewall", group="server", title="Open Jellyfin to your home network",
        summary="Port 8096, from your own network only.",
        why="Rocky's firewall blocks the port, so the server answers on the computer "
            "itself and nowhere else: phones and TVs just time out. This rule admits "
            "your home network and still refuses everything else.",
        license="firewalld (GPL-2.0-or-later), already installed",
        params=(Param("lan_cidr", "Home network", "Addresses allowed to connect.",
                      kind="cidr", default_from="lan_cidr", example="192.168.1.0/24"),),
        commands=(
            Cmd("sudo firewall-cmd --permanent --add-rich-rule=@{rule}",
                "Allow TCP 8096 from that network, permanently."),
            Cmd("sudo firewall-cmd --reload && sudo firewall-cmd --list-rich-rules",
                "Apply it and show the rules now in force."),
        ),
        derive=_firewall_values, repeatable=True,
        notes=(
            "Test from a phone's browser first, on Wi-Fi: http://<this computer>:8096. "
            "A phone on mobile data is outside your network and will always fail.",
            "A device on a guest network or a second router has an address in a "
            "different range, and this rule does not cover it.",
            "Remote access belongs to Tailscale, not to a port opened on your router.",
        ),
        undo=("sudo firewall-cmd --permanent --remove-rich-rule='<the rule shown above>'",
              "sudo firewall-cmd --reload"),
    ),
)
