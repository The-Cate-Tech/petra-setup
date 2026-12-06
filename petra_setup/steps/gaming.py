# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Gaming: Steam as a Flatpak, controllers, Proton builds, overlays."""

from ..stepkit import PINS, Cmd, Step, flatpak, needs_current_kernel
from ..system import SysInfo


def _nvidia_loaded(info: SysInfo) -> tuple[str, str]:
    if not info.has_nvidia:
        return ("na", "No NVIDIA graphics card was found in this computer.")
    if not info.nvidia_loaded:
        return ("blocked", "The NVIDIA driver is not running yet. Install it, restart, "
                           "then come back: the Flatpak part must match the running driver.")
    return ("", "")


STEPS = (
    flatpak("steam", "gaming", "Steam", "com.valvesoftware.Steam",
            "Valve's game store and launcher, as a Flatpak.",
            "Enterprise Linux 10 dropped every 32-bit package, and Steam needs 32-bit "
            "libraries, so the RPM route is closed. The Flatpak carries its own 32-bit "
            "runtime inside the sandbox and touches nothing on the system.",
            "Proprietary: Steam Subscriber Agreement",
            nonfree=True, terms_url="https://store.steampowered.com/subscriber_agreement/",
            notes=(
                "Start Steam once after installing. It builds its folder "
                "(~/.var/app/com.valvesoftware.Steam) on the first start, and tools "
                "that add Proton builds have nowhere to put them before that.",
                "On its first start Steam may print 'Failed to load module "
                "canberra-gtk-module' and similar. Those are harmless.",
                "In Steam: Settings, Compatibility, enable Steam Play for all titles.",
                "With an NVIDIA card, also run 'NVIDIA libraries for Flatpak apps'.",
                "RPM Fusion nonfree has a `steam` package, but it needs the 32-bit "
                "libraries Enterprise Linux 10 no longer has. Use this one.",
            )),
    Step(
        id="nvidia-flatpak", group="gaming", title="NVIDIA libraries for Flatpak apps",
        summary="The 64-bit and 32-bit NVIDIA runtime that matches the running driver.",
        why="A Flatpak cannot see the system's NVIDIA libraries. It needs its own copy, "
            "the same version as the driver, or it silently falls back to software "
            "rendering. Flatpak usually fetches the 64-bit one by itself and misses the "
            "32-bit one that Steam needs.",
        license="NVIDIA Software License",
        nonfree=True, terms_url="https://www.nvidia.com/en-us/drivers/nvidia-license/",
        check='v=$(tr . - < /sys/module/nvidia/version 2>/dev/null) && [ -n "$v" ] && '
              'flatpak info --user "org.freedesktop.Platform.GL.nvidia-$v" >/dev/null 2>&1 && '
              'flatpak info --user "org.freedesktop.Platform.GL32.nvidia-$v" >/dev/null 2>&1',
        commands=(
            Cmd('v=$(tr . - < /sys/module/nvidia/version)\n'
                'refs=$(flatpak remote-ls --user --runtime --columns=ref flathub '
                '| grep -E "Platform\\.GL(32)?\\.nvidia-$v/" || true)\n'
                'if [ -z "$refs" ]; then echo "Flathub has no NVIDIA runtime for driver '
                '$v yet."; exit 1; fi\n'
                'echo "$refs"\n'
                '# shellcheck disable=SC2086  # one ref per word, on purpose\n'
                'flatpak install --user -y flathub $refs',
                "Read the driver's version, ask Flathub for the runtime with exactly that "
                "version, and install what it lists."),
        ),
        requires=("flathub", "nvidia-driver|nvidia-elrepo"), when=_nvidia_loaded,
        notes=(
            "The branch is read from Flathub, never guessed. These runtimes sit on "
            "branch 1.4 whatever runtime the app uses, and Steam's own warning suggests "
            "a branch (its runtime's) that does not exist.",
            "Run this again after a driver update, or run `flatpak update --user`.",
            "A brand-new driver can reach NVIDIA's repository days before Flathub has "
            "the matching runtime. Until then Flatpak apps render in software.",
            "To test: start a game, and `nvidia-smi` should list it as a process.",
        ),
    ),
    Step(
        id="steam-devices", group="gaming", title="Controller access for Steam",
        summary="Valve's udev rules, so Steam can read gamepads without being root.",
        why="Steam Input talks to controllers directly and creates a virtual gamepad "
            "through /dev/uinput. A Flatpak cannot install rules on the system, so without "
            "these Steam warns and gamepads misbehave. EPEL packages Valve's rules.",
        license="MIT", source_url="https://github.com/ValveSoftware/steam-devices",
        check="rpm -q steam-devices >/dev/null 2>&1",
        commands=(
            Cmd("sudo dnf install -y steam-devices", "Install Valve's rules (EPEL)."),
            Cmd("sudo udevadm control --reload-rules && sudo udevadm trigger",
                "Make udev apply them now."),
        ),
        requires=("epel",),
        notes=("The rules grant `uaccess`: the person at the keyboard, and nobody else, "
               "may open the listed controllers. They add no group and open nothing wider.",
               "Unplug and replug the controller, then restart Steam.",
               "Petra Setup 0.1 copied these rules from Valve's git by hand. EPEL now "
               "carries them, at the same commit; remove the old copies with "
               "`sudo rm /etc/udev/rules.d/60-steam-*.rules` if you have them."),
        undo=("sudo dnf remove steam-devices",),
    ),
    Step(
        id="xpadneo", group="gaming", title="Xbox controllers over Bluetooth",
        summary="The xpadneo driver for Xbox One, Series X|S and Elite 2 pads.",
        why="Over Bluetooth these controllers need xpadneo for correct buttons, rumble "
            "and battery level. It is a kernel module built here by DKMS.",
        license="GPL-3.0", source_url="https://github.com/atar-axis/xpadneo",
        check="test -d /var/lib/dkms/hid-xpadneo",
        commands=(
            Cmd("sudo dnf install -y bluez", "Bluetooth tools (GNOME already has them)."),
            Cmd('src=$(mktemp -d) && git clone -q https://github.com/atar-axis/xpadneo.git '
                f'"$src" && git -C "$src" checkout -q {PINS["xpadneo"]}\n'
                '(cd "$src" && sudo ./install.sh)\n'
                'sudo rm -rf "$src"',
                "Fetch xpadneo at the commit that was read and built on Rocky 10.2, and "
                "run its installer, which registers the module with DKMS."),
            Cmd("sudo dkms status | grep hid-xpadneo", "Confirm it built."),
        ),
        requires=("build-tools",), when=needs_current_kernel,
        notes=(
            "The installer's warning 'Kernel uhid module not found' only means uhid is "
            "not loaded at that moment. `modinfo uhid` shows the kernel has it.",
            "Running the installer twice prints 'DKMS tree already contains'. That is the "
            "first run having worked, not a failure. Do not run its uninstall hint.",
            "Pair in Settings, Bluetooth: hold the pair button until the logo blinks fast.",
            "Wired USB is a separate gap: this kernel has no `xpad` module at all, so a "
            "wired pad gets no driver. See docs/DECISIONS.md.",
            "A kernel module is one more thing DKMS rebuilds at every kernel update.",
        ),
        undo=("sudo dkms remove hid-xpadneo --all",),
    ),
    flatpak("protonplus", "gaming", "ProtonPlus", "com.vysp3r.ProtonPlus",
            "Install and update Proton-GE and other compatibility tools for Steam.",
            "Some games need a newer or patched Proton than Steam ships. ProtonPlus "
            "downloads those builds into Steam's own folder.",
            "GPL-3.0", requires=("steam",),
            notes=("Start Steam once first, or ProtonPlus finds nowhere to install to.",
                   "Use this or Flathub's Proton-GE extension, not both: two copies.")),
    Step(
        id="steam-overlays", group="gaming", title="MangoHud and gamescope for Steam",
        summary="A frame-rate overlay and Valve's game compositor, as Flatpak layers.",
        why="Inside the sandbox these are Vulkan layers, and a layer loads only if its "
            "branch matches the runtime Steam itself runs on.",
        license="MIT (MangoHud), BSD-2-Clause (gamescope)",
        check="flatpak list --user --runtime --columns=application 2>/dev/null "
              "| grep -q VulkanLayer.MangoHud",
        commands=(
            Cmd("branch=$(flatpak info --user --show-runtime com.valvesoftware.Steam "
                "| cut -d/ -f3)\n"
                'echo "Steam runs on runtime $branch"\n'
                "flatpak install --user -y flathub "
                '"org.freedesktop.Platform.VulkanLayer.MangoHud//$branch" '
                '"org.freedesktop.Platform.VulkanLayer.gamescope//$branch"',
                "Ask Steam which runtime it uses and install both layers on that branch."),
        ),
        requires=("flathub", "steam"),
        notes=("These follow Steam's runtime branch (26.08, say). The NVIDIA runtime does "
               "not: it stays on 1.4. Those are the only two numbers to keep apart.",
               "To use the overlay, set a game's launch options to: MANGOHUD=1 %command%"),
    ),
    flatpak("heroic", "gaming", "Heroic Games Launcher", "com.heroicgameslauncher.hgl",
            "Epic, GOG and Amazon games.",
            "An open launcher for the stores that have no Linux client of their own.",
            "GPL-3.0"),
)
