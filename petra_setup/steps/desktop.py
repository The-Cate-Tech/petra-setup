# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Desktop comfort: the small things a person coming from Windows or macOS expects."""

from ..stepkit import Cmd, Step, flatpak, gnome

APPINDICATOR = "appindicatorsupport@rgcjonas.gmail.com"

STEPS = (
    Step(
        id="tray-icons", group="desktop", title="Tray icons",
        summary="Show the little icons apps put in the top bar: Steam, Proton VPN, "
                "Discord, Tailscale and more.",
        why="GNOME dropped the system tray years ago, and many apps still use one. "
            "Without it, an app that 'minimises to tray' simply disappears. Rocky's own "
            "GNOME carries this extension in EPEL; it is the one Ubuntu ships turned on.",
        license="GPL-2.0-or-later", when=gnome,
        source_url="https://github.com/ubuntu/gnome-shell-extension-appindicator",
        check="rpm -q gnome-shell-extension-appindicator >/dev/null 2>&1 && "
              f"gsettings get org.gnome.shell enabled-extensions 2>/dev/null "
              f"| grep -c {APPINDICATOR} >/dev/null",
        commands=(
            Cmd("sudo dnf install -y gnome-shell-extension-appindicator",
                "Install the extension (EPEL on Rocky; Fedora has it)."),
            Cmd("python3 - <<'PY'\n"
                "import ast, subprocess\n"
                f"uuid = '{APPINDICATOR}'\n"
                "key = ['org.gnome.shell', 'enabled-extensions']\n"
                "now = subprocess.run(['gsettings', 'get', *key], capture_output=True,\n"
                "                     text=True, check=True).stdout.strip()\n"
                "names = [] if now.startswith('@as') else ast.literal_eval(now)\n"
                "if uuid not in names:\n"
                "    subprocess.run(['gsettings', 'set', *key, str(names + [uuid])], check=True)\n"
                "subprocess.run(['gsettings', 'set', 'org.gnome.shell',\n"
                "                'disable-user-extensions', 'false'], check=True)\n"
                "print('Turned on for your user.')\n"
                "PY",
                "Turn it on for your user, keeping any extensions already on."),
        ),
        requires=("epel",), relogin=True, recommended=True,
        notes=("Log out and back in once: GNOME on Wayland loads a new extension only at "
               "login.",),
        undo=(f"gnome-extensions disable {APPINDICATOR}",
              "sudo dnf remove gnome-shell-extension-appindicator"),
    ),
    Step(
        id="gnome-tweaks", group="desktop", title="GNOME Tweaks and Extensions",
        summary="Minimise and maximise buttons, fonts, startup apps, and extension settings.",
        why="GNOME hides settings many people look for straight away: window buttons, "
            "font scaling, apps that start at login. Tweaks shows them; the Extensions "
            "app turns extensions on and off and opens their settings.",
        license="GPL-3.0-or-later (Tweaks), GPL-2.0-or-later (Extensions)", when=gnome,
        check="rpm -q gnome-tweaks gnome-extensions-app >/dev/null 2>&1",
        commands=(
            Cmd("sudo dnf install -y gnome-tweaks gnome-extensions-app",
                "Install both (on Rocky, Tweaks comes from EPEL)."),
            Cmd("gsettings set org.gnome.desktop.wm.preferences button-layout "
                "'appmenu:minimize,maximize,close'",
                "Put minimise and maximise back next to close. Tweaks can change it back."),
        ),
        requires=("epel",), recommended=True,
        undo=("sudo dnf remove gnome-tweaks gnome-extensions-app",
              "gsettings reset org.gnome.desktop.wm.preferences button-layout"),
    ),
    Step(
        id="archives", group="desktop", title="Archives: 7z, RAR and more",
        summary="Open .7z, .rar, .lz and .cab files, in Files or a terminal.",
        why="GNOME Files opens .zip and .tar by itself. 7-Zip adds .7z and most other "
            "formats; unrar-free reads older RAR archives; all of it is free software "
            "from EPEL.",
        license="LGPL-2.1-or-later (7-Zip), GPL-2.0-or-later (unrar-free, lzip, cabextract)",
        check="rpm -q 7zip unrar-free lzip cabextract >/dev/null 2>&1",
        commands=(Cmd("sudo dnf install -y 7zip unrar-free lzip cabextract",
                      "Install them."),),
        requires=("epel",), recommended=True,
        notes=("Right-click an archive in Files and choose 'Extract'. In a terminal: "
               "`7zz x file.7z`.",
               "unrar-free cannot open RAR5 archives (WinRAR's default since 2013). "
               "'RAR archives, every version' adds RARLAB's own unrar, which is not "
               "free software."),
        undo=("sudo dnf remove 7zip unrar-free lzip cabextract",),
    ),
    Step(
        id="unrar", group="desktop", title="RAR archives, every version",
        summary="RARLAB's own unrar, which opens RAR5 archives.",
        why="RAR5 is WinRAR's default format, and only RARLAB's unrar opens it reliably. "
            "It may be shared but not changed, so it lives in RPM Fusion nonfree.",
        license="Proprietary: RARLAB's unRAR licence (free of charge, not free software)",
        nonfree=True, terms_url="https://www.rarlab.com/license.htm",
        check="rpm -q unrar >/dev/null 2>&1",
        commands=(Cmd("sudo dnf install -y unrar", "Install unrar."),),
        requires=("rpmfusion-nonfree",),
        undo=("sudo dnf remove unrar",),
    ),
    Step(
        id="appimage-support", group="desktop", title="AppImage support",
        summary="Let AppImages run: one-file apps such as Phosphor.",
        why="An AppImage mounts itself with FUSE 2, which Rocky no longer installs by "
            "default. Without it, an AppImage stops with 'dlopen(): error loading "
            "libfuse.so.2'.",
        license="LGPL-2.1-or-later", check="rpm -q fuse-libs >/dev/null 2>&1",
        commands=(Cmd("sudo dnf install -y fuse-libs", "Install FUSE 2's library."),),
        recommended=True, also_in=("addons",),
        notes=("Run an AppImage: make it executable (Properties, 'Executable as Program', "
               "or `chmod +x`), then open it.",
               "Only run AppImages from publishers you trust: an AppImage is not sandboxed "
               "and can do anything you can.",),
        undo=("sudo dnf remove fuse-libs",),
    ),
    flatpak("gear-lever", "desktop", "Gear Lever", "it.mijorus.gearlever",
            "Put AppImages in the app menu, and update them.",
            "An AppImage is a loose file. Gear Lever moves it into one folder, adds it to "
            "the app menu with its icon, and checks for updates where the AppImage says "
            "how.", "GPL-3.0-or-later", requires=("appimage-support",)),
    Step(
        id="no-suspend", group="desktop", title="Never suspend",
        summary="Keep a machine that serves others awake.",
        why="GNOME suspends an idle desktop. A suspended computer drops off the network: "
            "streams stop, long copies die, remote sessions hang.",
        license="GNOME settings (GPL-2.0-or-later), already installed",
        check="[ \"$(gsettings get org.gnome.settings-daemon.plugins.power "
              "sleep-inactive-ac-type 2>/dev/null)\" = \"'nothing'\" ]",
        commands=(
            Cmd("gsettings set org.gnome.settings-daemon.plugins.power "
                "sleep-inactive-ac-type 'nothing'", "No automatic suspend on mains power."),
            Cmd("gsettings set org.gnome.settings-daemon.plugins.power "
                "power-button-action 'interactive'",
                "A stray press of the power button asks first."),
        ),
        when=gnome,
        notes=("This is your user's setting and applies while you are logged in. The "
               "screen still blanks and locks as before.",
               "To switch a screen off, use the monitor's own button. Forcing GNOME's "
               "power-save mode over D-Bus left an NVIDIA Wayland session with no way to "
               "wake the display short of a hard reset. That command is not in this tool."),
        undo=("gsettings reset org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type",
              "gsettings reset org.gnome.settings-daemon.plugins.power power-button-action"),
    ),
)
