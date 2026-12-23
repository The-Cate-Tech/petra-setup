# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Start here: a name, updates, and room for kernels."""

from ..stepkit import Cmd, Param, Step, on

STEPS = (
    Step(
        id="hostname", group="start", title="Name this computer",
        summary="Replace the installer's leftover name with your own.",
        why="The live installer leaves the name 'localhost-live' behind. The name shows in "
            "your terminal, on your network and in Tailscale, so pick it once, early.",
        license="systemd (LGPL-2.1-or-later), already installed",
        params=(Param("hostname", "Name", "Lower-case letters, digits and hyphens.",
                      kind="hostname", example="petra"),),
        check='[ "$(hostnamectl --static 2>/dev/null)" = @{hostname} ]',
        commands=(Cmd("sudo hostnamectl set-hostname @{hostname}", "Set the name."),),
        notes=("Open a new terminal afterwards: the prompt keeps the old name until then.",),
    ),
    Step(
        id="update", group="start", title="Update everything",
        summary="Bring the fresh install up to date before building on it.",
        why="A driver is built against the kernel that is running. If a newer kernel "
            "arrives after the driver, you rebuild; if it arrives first and you restart, "
            "the driver is built once, for the kernel you will keep using.",
        license="Rocky Linux packages, each under its own free licence",
        commands=(Cmd("sudo dnf upgrade --refresh -y", "Refresh the package lists and "
                      "install every pending update."),),
        notes=("If this installs a new kernel, Phosphor Petra Installer holds the driver steps until "
               "you restart, and says so.",
               "After any later kernel update, run `sudo dkms status` before restarting: "
               "every module should say `installed` for the new kernel.",
               "Rocky 10.2 shipped tmux 3.3a-13, where `tmux capture-pane -p` kills the "
               "tmux server and every session in it (RHEL-80294). This update fixes it."),
        recommended=True, repeatable=True, also_in=("addons",),
    ),
    Step(
        id="kernel-cap", group="start", title="Keep at most three kernels",
        summary="Stop old kernels from filling the system volume.",
        why="Each kernel and its driver build take space on /. The installer's automatic "
            "layout makes / only 70 GiB, and a full system volume is how updates start "
            "failing. Three kernels is Rocky's own default; this makes sure it is set.",
        license="dnf (GPL-2.0-or-later), already installed",
        check="grep -Eqs '^installonly_limit *= *[23]$' /etc/dnf/dnf.conf",
        commands=(Cmd("sudo dnf config-manager --save --setopt=installonly_limit=3",
                      "Write the limit into /etc/dnf/dnf.conf."),),
        recommended=True,
        overrides=(on("fedora",
                      # dnf 5 has its own config-manager syntax, and depending on its
                      # version writes dnf.conf or a drop-in file: the check reads both
                      check="grep -Eqs '^installonly_limit *= *[23]$' /etc/dnf/dnf.conf "
                            "/etc/dnf/libdnf5.conf.d/*.conf",
                      commands=(Cmd("sudo dnf config-manager setopt installonly_limit=3",
                                    "Write the limit into dnf 5's settings."),)),),
    ),
)
