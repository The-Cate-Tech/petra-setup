# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Media server: Jellyfin serving one folder to the home network.

Up to 0.3 this installed Jellyfin's Flatpak, because no RPM for Enterprise Linux 10
existed. RPM Fusion has one now, with a system service and its own user (D-89).
"""

import os

from ..stepkit import ENCUMBERED_TERMS, FULL_FFMPEG, OK, Cmd, Param, Step
from ..system import SysInfo

SUDOERS = "/etc/sudoers.d/jellyfin-sudoers"
DROPIN = "/etc/systemd/system/jellyfin.service.d/petra-media.conf"


def _jellyfin_when(info: SysInfo) -> tuple[str, str]:
    if info.jellyfin_flatpak:
        return ("na", "Jellyfin is here already, as the Flatpak. It keeps working and keeps "
                      "updating; two servers would fight over port 8096. docs/JELLYFIN.md "
                      "says how to move to the RPM.")
    return OK


def _media_values(values: dict, info: SysInfo) -> dict:
    # the helper records the real path, whatever link was typed
    return {"media_line": "# media: " + os.path.realpath(values["media_path"])}


def _firewall_values(values: dict, info: SysInfo) -> dict:
    return {"rule": f'rule family="ipv4" source address="{values["lan_cidr"]}" '
                    'port port="8096" protocol="tcp" accept'}


STEPS = (
    Step(
        id="jellyfin", group="server", title="Jellyfin server",
        summary="Your own media server, running from boot with nobody logged in.",
        why="Jellyfin streams your films, shows and music to every screen in the house, with "
            "no account anywhere. RPM Fusion packages it for Enterprise Linux 10: it runs as "
            "a system service, as a user of its own that cannot see your files until you say "
            "so, uses the graphics card directly, and updates with `dnf upgrade`.",
        license="GPL-2.0-only (Jellyfin); its FFmpeg decodes patent-encumbered formats",
        encumbered=True, terms_url=ENCUMBERED_TERMS,
        source_url="https://jellyfin.org/docs/",
        check="rpm -q jellyfin-server jellyfin-web >/dev/null 2>&1 && "
              "systemctl is-enabled --quiet jellyfin",
        commands=(
            FULL_FFMPEG,
            Cmd("sudo dnf install -y jellyfin", "Install the server and its web page."),
            Cmd(f"if sudo test -f {SUDOERS}; then\n"
                "  sudo sed -i -E 's#^(jellyfin ALL=.*NOPASSWD: /bin/u?mount)$#"
                f"\\# off (Phosphor Petra Installer): \\1#' {SUDOERS}\n"
                f"  sudo visudo -cf {SUDOERS}\n"
                "fi",
                "The package lets Jellyfin's user mount and unmount anything as root, with no "
                "password. Nothing here needs that, so those two lines are switched off."),
            Cmd("sudo systemctl enable --now jellyfin",
                "Start it now and at every boot."),
            Cmd("for _ in $(seq 90); do\n"
                "  state=$(curl -fsS -m 2 http://localhost:8096/health 2>/dev/null || true)\n"
                '  if [ "$state" = Healthy ]; then break; fi\n'
                "  sleep 2\n"
                "done\n"
                'echo "Jellyfin: ${state:-no answer}"\n'
                '[ "$state" = Healthy ]',
                "Wait until it says it is healthy, for up to three minutes. The first start "
                "builds its database and must not be interrupted."),
        ),
        requires=("rpmfusion-free",), when=_jellyfin_when,
        notes=(
            "Then open http://localhost:8096, make your account, and add libraries by their "
            "real paths (after 'Give Jellyfin its media folder'). Paths are case-sensitive.",
            "Its state is in /var/lib/jellyfin and /etc/jellyfin: users, watch history, "
            "metadata. Back those up; they are not stored with the media.",
            "For hardware transcoding on NVIDIA: with the driver installed, Dashboard, "
            "Playback, Transcoding, NVENC. The RPM needs no separate NVIDIA runtime.",
            "Also run 'Never suspend', or the server sleeps with the desktop.",
        ),
        undo=("sudo systemctl disable --now jellyfin",
              "sudo dnf remove jellyfin jellyfin-server jellyfin-web",
              "Its state stays in /var/lib/jellyfin and /etc/jellyfin until you delete it."),
    ),
    Step(
        id="jellyfin-access", group="server", title="Give Jellyfin its media folder",
        summary="Read-only access to the one folder you named.",
        why="Jellyfin runs as a user of its own that cannot see your drives. This lets that "
            "user read one folder, and has systemd show it to the service read-only, so a "
            "bug or a bad plugin cannot change or delete your library.",
        license="acl (GPL-2.0-or-later), systemd (LGPL-2.1-or-later)",
        params=(Param("media_path", "Media folder", "The folder holding your library.",
                      kind="dir", example="/mnt/static_storage/media"),),
        check=f"grep -qsxF -- @{{media_line}} {DROPIN}",
        commands=(
            Cmd("sudo bash @{helper:jellyfin-folder} allow @{media_path}",
                "Let Jellyfin's user read that folder, now and for files added later, and "
                "make it read-only for the service."),
        ),
        derive=_media_values, requires=("jellyfin",),
        notes=("Run it again with another path for a second folder.",
               "Read-only means Jellyfin cannot save artwork next to your files; it keeps "
               "artwork in its own folder instead.",
               "A big library takes a minute: every file gets the access rule."),
        undo=(f"Delete {DROPIN}, then:",
              "sudo setfacl -R -x u:jellyfin -x d:u:jellyfin FOLDER",
              "sudo systemctl daemon-reload && sudo systemctl restart jellyfin"),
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
            Cmd("systemctl is-active --quiet firewalld \\\n"
                "  || { echo \"The firewall is not running, so there is no port to open.\"; "
                "exit 1; }",
                "Check the firewall is on."),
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
