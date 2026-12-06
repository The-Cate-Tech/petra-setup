# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Every step Petra Setup knows, in the order they run, and how they are grouped.

The steps themselves live in petra_setup/steps/, one module per group; what a step is
made of, and the rules for writing one, are in stepkit.py. The window, the CLI, the
exported script and docs/STEPS.md are all drawn from this one list, so they cannot
disagree.
"""

from __future__ import annotations

from dataclasses import replace

from .stepkit import KEYS, PINS, Cmd, Param, Step, alternatives  # noqa: F401
from .steps import (apps, browsers, desktop, dev, gaming, graphics, media, network,
                    restore, server, sources, start, storage)

GROUPS = [
    ("start", "Start here", "A name, updates, and room for kernels."),
    ("sources", "Software sources",
     "Every repository beyond Rocky's own. Each is optional and says what it brings."),
    ("storage", "Storage",
     "See, mount, format and combine drives. The system drive is never offered for "
     "erasing."),
    ("restore", "Restore points",
     "A daily copy of the system on another drive, to go back to if something breaks."),
    ("graphics", "Graphics", "NVIDIA's driver, and hardware video decoding."),
    ("media", "Codecs and media", "Play every common format, DVDs you own, and VLC."),
    ("desktop", "Desktop comfort", "Tray icons, window buttons, archives and AppImages."),
    ("apps", "Apps", "Office, Proton, Claude and Phosphor, each from its publisher."),
    ("browsers", "Browsers", "Firefox is already here. These add the others."),
    ("dev", "Developer tools", "git, editors, containers and Claude Code."),
    ("network", "Network", "Tailscale, and a fixed address on your home network."),
    ("gaming", "Gaming", "Steam as a Flatpak, controllers, Proton builds, overlays."),
    ("server", "Media server", "Jellyfin serving one folder to your home network."),
]

# Steps written and run on Fedora too (docs/FEDORA.md, D-83). Everything else is for
# Rocky Linux and Enterprise Linux 10 only, and Fedora shows it as not applicable, with
# the reason. A step whose commands differ on Fedora carries them itself, with on().
FEDORA_TOO = {
    "hostname", "update", "kernel-cap", "flathub",
    "drive-tools", "mount-drive", "unmount-drive", "format-drive",
    "build-tools",
    "tray-icons", "gnome-tweaks", "archives", "appimage-support", "gear-lever", "no-suspend",
    "flatseal",
    "libreoffice", "proton-vpn", "proton-pass", "proton-mail", "proton-bridge", "lumo",
    "claude-desktop", "phosphor",
    "librewolf", "brave", "chrome",
    "git-identity", "vscode", "docker", "distrobox", "claude-code",
    "tailscale", "static-ip",
    "steam", "steam-devices", "xpadneo", "xpad", "protonplus", "steam-overlays", "heroic",
    "jellyfin", "jellyfin-access", "jellyfin-service", "jellyfin-firewall",
}

STEPS: tuple[Step, ...] = tuple(
    replace(s, platforms=("el10", "fedora")) if s.id in FEDORA_TOO else s
    for s in (start.STEPS + sources.STEPS + storage.STEPS + restore.STEPS + graphics.STEPS
              + media.STEPS + desktop.STEPS + apps.STEPS + browsers.STEPS + dev.STEPS
              + network.STEPS + gaming.STEPS + server.STEPS))

BY_ID = {s.id: s for s in STEPS}

# Starting points a person can pick in the window (or --preset). Each ticks the steps
# that apply to this computer and are not done; nothing destructive is ever in one.
PRESETS = (
    ("everyday", "Everyday desktop",
     "Updates, the common sources, codecs, tray icons, archives, LibreOffice, and "
     "restore points if there is a second drive.",
     ("update", "kernel-cap", "epel", "rpmfusion-free", "flathub", "drive-tools",
      "restore-points", "codecs", "tray-icons", "gnome-tweaks", "archives",
      "appimage-support", "flatseal", "libreoffice", "vlc")),
    ("gaming", "Gaming",
     "Steam, the NVIDIA driver and its Flatpak libraries, controllers, Proton builds.",
     ("nvidia-driver", "nvidia-elrepo", "nvidia-video", "steam", "nvidia-flatpak",
      "steam-devices",
      "protonplus", "steam-overlays", "heroic")),
    ("privacy", "Privacy",
     "LibreWolf, the Proton apps, Flatseal and Tailscale.",
     ("librewolf", "flatseal", "proton-vpn", "proton-pass", "proton-mail", "tailscale")),
    ("developer", "Developer",
     "git, VS Code, Docker, Distrobox and Claude Code.",
     ("git-identity", "build-tools", "vscode", "docker", "distrobox", "claude-code")),
    ("server", "Home media server",
     "Jellyfin with a read-only library, at boot, open to your home network; Tailscale "
     "for away from home; no sleeping.",
     ("no-suspend", "tailscale", "jellyfin", "jellyfin-access", "jellyfin-service",
      "jellyfin-firewall")),
)
PRESET_BY_KEY = {p[0]: p for p in PRESETS}


def for_edition(edition: str) -> list[Step]:
    """The steps of one edition, in catalog order. "addons" is every step that is not
    free software or is patent-encumbered, whatever those steps need first, and anything
    that opted in with `also_in`. Any other name is the full catalog."""
    if edition != "addons":
        return list(STEPS)
    keep = {s.id for s in STEPS if s.needs_terms or edition in s.also_in}
    grew = True
    while grew:
        grew = False
        for sid in list(keep):
            for req in BY_ID[sid].requires:
                for need in alternatives(req):
                    if need not in keep:
                        keep.add(need)
                        grew = True
    return [s for s in STEPS if s.id in keep]
