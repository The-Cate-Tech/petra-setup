# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Every step Phosphor Petra Installer knows, in the order they run, and how they are grouped.

The steps themselves live in petra_setup/steps/, one module per group; what a step is
made of, and the rules for writing one, are in stepkit.py. The window, the CLI, the
exported script and docs/STEPS.md are all drawn from this one list, so they cannot
disagree.
"""

from __future__ import annotations

from dataclasses import replace

from .stepkit import KEYS, PINS, Cmd, Param, Step, alternatives  # noqa: F401
from .steps import (apps, browsers, desktop, dev, gaming, graphics, media, network, phosphor,
                    restore, server, sources, start, storage)

GROUPS = [
    ("start", "Start here", "A name, updates, and room for kernels."),
    ("sources", "Software sources",
     "Every repository beyond Rocky's own. Each is optional and says what it brings."),
    ("storage", "Storage",
     "See, mount, format and combine drives. The system drive is never offered for "
     "erasing. Drive health and cleanup are Phosphor Disk's."),
    ("restore", "Undo and restore",
     "Two different nets. Phosphor Rewind undoes one update and backs up your files. "
     "Restore points bring back a whole system that no longer starts."),
    ("graphics", "Graphics", "Drivers for NVIDIA, compute on AMD, and hardware video decoding."),
    ("media", "Codecs and media", "Play every common format and DVDs you own, with Phosphor's player and editors."),
    ("desktop", "Desktop comfort", "Tray icons, window buttons, archives and AppImages."),
    ("apps", "Apps", "Documents, PDFs, notes and local AI from the Phosphor suite; Proton, Claude and "
     "Flatseal, each from its publisher."),
    ("phosphor", "Phosphor suite",
     "Every Phosphor app in one place, from one signed repository that GNOME Software "
     "shows. Each is also on the page it belongs with."),
    ("browsers", "Browsers", "Firefox is already here. These add the others."),
    ("dev", "Developer tools", "git, editors, containers and Claude Code."),
    ("network", "Network", "Tailscale, and a fixed address on your home network."),
    ("gaming", "Gaming", "Steam as a Flatpak, controllers, Proton builds, overlays."),
    ("server", "Media server", "Jellyfin serving one folder to your home network."),
]

# What each step changes for later, beyond the run (Step.afterwards, D-84). Kept in one
# place so the list of lasting effects can be read and checked as a whole. Each line says
# what stays changed and, where it matters, what to do about it.
_VENDOR = ("From now on {who} can deliver updates to this computer through `dnf upgrade`, "
           "checked against the signing key recorded in Phosphor Petra Installer.")
_DKMS = ("Every kernel update rebuilds it (DKMS). It is pinned to a commit that was read "
         "and built; a much newer kernel may need a newer commit, which comes with an "
         "update to Phosphor Petra Installer. With Secure Boot on, the firmware trusts DKMS's own "
         "signing key from now on.")
AFTERWARDS: dict[str, tuple[str, ...]] = {
    "hostname": ("Other devices that know this computer by its old name (file shares, SSH, "
                 "bookmarks) need the new one. Tailscale keeps the old name until you "
                 "rename the machine in its admin console.",),
    "kernel-cap": ("Only the newest three kernels are kept: the oldest one you could fall "
                   "back to is removed at each kernel update.",),
    "phosphor-repo": (_VENDOR.format(who="Cate-Tech"),),
    "epel": ("EPEL and CodeReady Builder stay switched on, and `dnf upgrade` updates "
             "their packages from then on. EPEL is a community project: right after a "
             "Rocky point release (10.3 to 10.4, say) one of its packages can hold an "
             "update back for a few days until EPEL rebuilds it.",),
    "rpmfusion-free": ("RPM Fusion stays switched on and its packages update with the "
                       "rest. Right after a Rocky point release its builds can lag a few "
                       "days, and `dnf upgrade` may report a dependency problem until "
                       "they catch up.",),
    "rpmfusion-nonfree": ("RPM Fusion nonfree stays switched on and updates with the rest.",),
    "rpmfusion-tainted": ("RPM Fusion tainted stays switched on and updates with the rest.",),
    "elrepo": ("ELRepo stays switched on. Its driver packages are built for each Rocky "
               "point release; right after a new one, a driver from ELRepo can wait a few "
               "days for its rebuild.",),
    "flathub": ("Flathub is added for your user. Apps from it update with "
                "`flatpak update` or GNOME Software, not with dnf.",),
    "snap": ("snapd runs all the time and updates snaps by itself in the background.",),
    "mount-drive": ("The drive is mounted at every start from now on. If it is unplugged "
                    "the computer still starts; the folder is simply empty until it is "
                    "back.",),
    "unmount-drive": ("Anything that keeps files on that drive (restore points, a "
                      "Jellyfin library, a Steam library) stops finding them until it is "
                      "mounted again. Restore points kept there are skipped, never "
                      "written elsewhere.",),
    "format-drive": ("It is mounted at every start from now on, and owned by you.",),
    "create-pool": ("In a spanned or striped pool, one failed drive loses everything in "
                    "the pool. Only a mirror survives a failed drive. The pool is "
                    "mounted at every start.",),
    "grow-root": ("/ can never be made smaller again (XFS does not shrink), and the space "
                  "it takes is no longer free for other volumes.",),
    "home-to-root": ("After the live-USB half, /home is smaller for good. Keep the copy on "
                     "the other drive until you have restarted and checked your files.",),
    "restore-points": ("A restore point is taken every day and before each run, and the "
                       "oldest automatic ones are deleted to keep the number you chose.",
                       "The drive must stay connected and mounted. While it is not, "
                       "restore points are skipped. Stopping its mount later stops them "
                       "too.",
                       "They are not a backup: a fire or a thief takes both drives."),
    "build-tools": ("Each new kernel brings its headers with it from now on, so drivers can "
                    "rebuild. That is about 70 MB a kernel.",),
    "nvidia-driver": ("Every kernel update rebuilds the driver (DKMS). If a rebuild ever "
                      "fails, the next start falls back to a basic display; the step's "
                      "notes say how to fix it.",
                      _VENDOR.format(who="NVIDIA"),
                      "Switching to the ELRepo route later means removing this one first."),
    "nvidia-elrepo": ("The firmware trusts ELRepo's signing key from now on (`mokutil "
                      "--delete` removes it).",
                      "After a Rocky point release, the driver waits for ELRepo's "
                      "rebuild; until then the computer can start on a basic display.",
                      "Switching to NVIDIA's own repository later means removing this one "
                      "first."),
    "nvidia-flatpak": ("These runtimes match the driver version exactly. After a driver "
                       "update, run this step again (or `flatpak update`), or Flatpak "
                       "games lose the graphics card.",),
    "codecs": ("ffmpeg comes from RPM Fusion from now on, in place of Rocky's ffmpeg-free.",),
    "tray-icons": ("A major GNOME update can switch extensions off until they are updated "
                   "for it.",),
    "no-suspend": ("Plugged in and idle, this computer never sleeps on its own while you "
                   "are logged in, so it uses more power. The screen still locks.",),
    "claude-desktop": ("dnf knows it but has nowhere to update it from: run 'Update the "
                       "apps dnf cannot' for a newer version.",),
    "librewolf": (_VENDOR.format(who="LibreWolf"),),
    "brave": (_VENDOR.format(who="Brave"),),
    "chrome": (_VENDOR.format(who="Google"),
               "Chrome's package also rewrites its repository file when it updates."),
    "vscode": (_VENDOR.format(who="Microsoft"),),
    "claude-code": (_VENDOR.format(who="Anthropic"),),
    "git-identity": ("Your name and e-mail go into every commit you make from now on, and "
                     "are public wherever you push.",),
    "docker": ("Ports a container publishes (`-p 8080:80`) are opened by Docker itself, "
               "past firewalld's rules for your network: to keep one private, publish it "
               "as `-p 127.0.0.1:8080:80`.",
               "podman-docker (Podman's `docker` command) is removed; Podman stays.",
               _VENDOR.format(who="Docker")),
    "tailscale": ("This computer stays on your tailnet, with tailscaled started at every "
                  "boot.",
                  "Its sign-in expires after 180 days unless you turn off key expiry for "
                  "it in Tailscale's admin console; then it drops off the tailnet until "
                  "you run `sudo tailscale up` again.",
                  _VENDOR.format(who="Tailscale")),
    "static-ip": ("The address is fixed on this one connection; others still use DHCP. "
                  "Reserve it in your router, or another device may be handed the same "
                  "one.",
                  "Taking this connection to another network means setting it back: "
                  "`nmcli connection modify NAME ipv4.method auto`."),
    "steam": ("Games and saves live in ~/.var/app/com.valvesoftware.Steam. Moving to "
              "another Steam later means moving that folder.",),
    "xpadneo": (_DKMS,),
    "xpad": (_DKMS,),
    "jellyfin-access": ("Every file in that folder gets an access rule that lets Jellyfin's "
                        "user read it, and files added later inherit it.",),
    "jellyfin": ("Jellyfin starts at every boot and runs with nobody logged in. Until the "
                 "firewall step, only this computer can reach it.",
                 "ffmpeg comes from RPM Fusion from now on, in place of ffmpeg-free."),
    "jellyfin-firewall": ("The port stays open to the addresses you gave, at every boot, "
                          "until the rule is removed (see To undo).",),
}

STEPS: tuple[Step, ...] = tuple(
    replace(s, afterwards=AFTERWARDS[s.id]) if s.id in AFTERWARDS else s
    for s in (start.STEPS + sources.STEPS + storage.STEPS + restore.STEPS + graphics.STEPS
              + media.STEPS + desktop.STEPS + apps.STEPS + phosphor.STEPS + browsers.STEPS + dev.STEPS
              + network.STEPS + gaming.STEPS + server.STEPS))

BY_ID = {s.id: s for s in STEPS}

# Starting points a person can pick in the window (or --preset). Each ticks the steps
# that apply to this computer and are not done; nothing destructive is ever in one.
PRESETS = (
    ("newcomer", "New to Linux",
     "The everyday desktop, plus the apps that explain a problem, undo an update and "
     "watch your drives.",
     ("update", "kernel-cap", "epel", "rpmfusion-free", "flathub", "restore-points",
      "codecs", "tray-icons", "archives", "phosphor-repo", "phosphor-doctor",
      "phosphor-rewind", "phosphor-disk", "phosphor-doc-doc", "phosphor-read",
      "phosphor-watch", "phosphor-fi")),
    ("everyday", "Everyday desktop",
     "Updates, the common sources, codecs, tray icons, archives, a player, a word "
     "processor, and restore points if there is a second drive.",
     ("update", "kernel-cap", "epel", "rpmfusion-free", "flathub", "restore-points",
      "codecs", "tray-icons", "gnome-tweaks", "archives", "appimage-support", "flatseal",
      "phosphor-repo", "phosphor-doc-doc", "phosphor-watch", "phosphor-disk")),
    ("gaming", "Gaming",
     "Steam, the NVIDIA driver and its Flatpak libraries, controllers, Proton builds.",
     ("nvidia-driver", "nvidia-elrepo", "nvidia-video", "steam", "nvidia-flatpak",
      "steam-devices",
      "protonplus", "steam-overlays", "heroic")),
    ("privacy", "Privacy",
     "LibreWolf, the Proton apps, Flatseal and Tailscale.",
     ("librewolf", "flatseal", "proton-vpn", "proton-pass", "proton-mail", "tailscale")),
    ("developer", "Developer",
     "git, VS Code, Docker, Distrobox, Claude Code and Phosphor Terminal.",
     ("git-identity", "build-tools", "vscode", "docker", "distrobox", "claude-code",
      "phosphor-repo", "phosphor-terminal")),
    ("server", "Home media server",
     "Jellyfin with a read-only library, at boot, open to your home network; Tailscale "
     "for away from home; no sleeping.",
     ("no-suspend", "tailscale", "jellyfin", "jellyfin-access", "jellyfin-firewall")),
    ("creator", "Creator",
     "Phosphor Film, Photo, Mic, React, Convert and Watch, with the codecs they use.",
     ("codecs", "phosphor-repo", "phosphor-film", "phosphor-photo", "phosphor-mic",
      "phosphor-react", "phosphor-convert", "phosphor-watch", "phosphor-burn")),
    ("phosphor", "Everything Phosphor",
     "Every Phosphor app the repository has.",
     tuple(s.id for s in phosphor.STEPS)),
)
# Steps that left the catalogue, and the Phosphor app that does the job now (D-100). A
# saved profile or a command line that still names one gets the app instead, and is told.
RETIRED = {"vlc": "phosphor-watch", "drive-tools": "phosphor-disk",
           "phosphor": "phosphor-local-ai"}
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
