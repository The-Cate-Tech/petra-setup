# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Gaming: Steam as a Flatpak, controllers, Proton builds, overlays."""

from ..stepkit import (FLATPAK_NOTE, PINS, Cmd, Step, enrol_key, flatpak,
                       needs_current_kernel, on)
from ..system import SysInfo

DKMS_KEY = "/var/lib/dkms/mok.pub"   # DKMS signs every module it builds with this key


def _nvidia_loaded(info: SysInfo) -> tuple[str, str]:
    if not info.has_nvidia:
        return ("na", "No NVIDIA graphics card was found in this computer.")
    if not info.nvidia_loaded:
        return ("blocked", "The NVIDIA driver is not running yet. Install it, restart, "
                           "then come back: the Flatpak part must match the running driver.")
    return ("", "")


def _xpad_when(info: SysInfo) -> tuple[str, str]:
    if info.kernel_xpad:
        return ("na", "This kernel has its own xpad driver already.")
    return needs_current_kernel(info)


_STEAM_NOTES = (
    "Start Steam once after installing. It builds its folder "
    "(~/.var/app/com.valvesoftware.Steam) on the first start, and tools "
    "that add Proton builds have nowhere to put them before that.",
    "On its first start Steam may print 'Failed to load module "
    "canberra-gtk-module' and similar. Those are harmless.",
    "In Steam: Settings, Compatibility, enable Steam Play for all titles.",
    "With an NVIDIA card, also run 'NVIDIA libraries for Flatpak apps'.",
)


STEPS = (
    flatpak("steam", "gaming", "Steam", "com.valvesoftware.Steam",
            "Valve's game store and launcher, as a Flatpak.",
            "Enterprise Linux 10 dropped every 32-bit package, and Steam needs 32-bit "
            "libraries, so the RPM route is closed. The Flatpak carries its own 32-bit "
            "runtime inside the sandbox and touches nothing on the system.",
            "Proprietary: Steam Subscriber Agreement",
            nonfree=True, terms_url="https://store.steampowered.com/subscriber_agreement/",
            notes=_STEAM_NOTES + (
                "RPM Fusion nonfree has a `steam` package, but it needs the 32-bit "
                "libraries Enterprise Linux 10 no longer has. Use this one.",
            ),
            overrides=(on("fedora", notes=_STEAM_NOTES + (
                "Fedora still has 32-bit libraries, so RPM Fusion's `steam` package works "
                "there too. The Flatpak keeps Steam and its runtime apart from the system "
                "and is the same on Rocky and Fedora.", FLATPAK_NOTE)),)),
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
            Cmd("sudo dnf install -y steam-devices", "Install Valve's rules (EPEL on Rocky; Fedora has them)."),
            Cmd("sudo udevadm control --reload-rules && sudo udevadm trigger",
                "Make udev apply them now."),
        ),
        requires=("epel",),
        notes=("The rules grant `uaccess`: the person at the keyboard, and nobody else, "
               "may open the listed controllers. They add no group and open nothing wider.",
               "Unplug and replug the controller, then restart Steam.",
               "Phosphor Petra Installer 0.1 copied these rules from Valve's git by hand. EPEL now "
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
        check='dkms status -m hid-xpadneo -k "$(uname -r)" 2>/dev/null | grep -c ": installed" >/dev/null',
        commands=(
            Cmd("sudo dnf install -y bluez", "Bluetooth tools (GNOME already has them)."),
            Cmd('src=$(mktemp -d) && git clone -q https://github.com/atar-axis/xpadneo.git '
                f'"$src" && git -C "$src" checkout -q {PINS["xpadneo"]}\n'
                '(cd "$src" && sudo ./install.sh)\n'
                'sudo rm -rf "$src"',
                "Fetch xpadneo at the commit that was read and built on Rocky 10.2 (and "
                "on Fedora 45's kernel 7.3), and run its installer, which registers the "
                "module with DKMS."),
            Cmd("sudo dkms status | grep hid-xpadneo", "Confirm it built."),
            enrol_key(DKMS_KEY, "DKMS"),
        ),
        requires=("build-tools",), when=needs_current_kernel,
        notes=(
            "The installer's warning 'Kernel uhid module not found' only means uhid is "
            "not loaded at that moment. `modinfo uhid` shows the kernel has it.",
            "Running the installer twice prints 'DKMS tree already contains'. That is the "
            "first run having worked, not a failure. Do not run its uninstall hint.",
            "Pair in Settings, Bluetooth: hold the pair button until the logo blinks fast.",
            "Wired USB is a different driver: see 'Xbox controllers over USB'.",
            "DKMS signs what it builds with its own key. With Secure Boot on, that key has "
            "to be enrolled once (this step does it) or the module will not load.",
            "A kernel module is one more thing DKMS rebuilds at every kernel update.",
        ),
        undo=("sudo dkms remove hid-xpadneo --all",),
    ),
    Step(
        id="xpad", group="gaming", title="Xbox controllers over USB (wired)",
        summary="The xpad driver Rocky's kernel leaves out, for Xbox 360, One and Series "
                "pads on a cable.",
        why="Red Hat builds Enterprise Linux 10's kernel without `xpad`, so an Xbox pad "
            "plugged in by cable gets no driver at all: no buttons, no rumble, nothing in "
            "Steam. paroj/xpad is the maintained copy of the kernel's own driver, with "
            "newer devices added, and DKMS rebuilds it for every kernel update.",
        license="GPL-2.0-or-later", source_url="https://github.com/paroj/xpad",
        check='dkms status -m xpad -k "$(uname -r)" 2>/dev/null | grep -c ": installed" >/dev/null',
        commands=(
            Cmd('src=$(mktemp -d)\n'
                'git clone -q https://github.com/paroj/xpad.git "$src"\n'
                f'git -C "$src" checkout -q {PINS["xpad"]}\n'
                "# Red Hat's 6.12 kernel already has 6.16's timer_container_of; xpad's shim,\n"
                "# which goes by the version number, would turn it back into from_timer,\n"
                "# which this kernel no longer has. Only when the kernel lacks it:\n"
                "line='#if LINUX_VERSION_CODE < KERNEL_VERSION(6,16,0)'\n"
                '[ "$(grep -cxF "$line" "$src/xpad.c")" = 1 ] \\\n'
                '  || { echo "xpad.c is not the reviewed version. Stopping."; exit 1; }\n'
                "sed -i 's/^#if LINUX_VERSION_CODE < KERNEL_VERSION(6,16,0)$/"
                "& \\&\\& !defined(timer_container_of)/' \"$src/xpad.c\"\n"
                "grep -qxF \"$line && !defined(timer_container_of)\" \"$src/xpad.c\"\n"
                "# Rocky's kernel has no joystick options at all, so the two that give xpad\n"
                "# rumble and the player light are unset. Turn them on for this module only:\n"
                "echo 'ccflags-y += -DCONFIG_JOYSTICK_XPAD_FF=1 -DCONFIG_JOYSTICK_XPAD_LEDS=1'"
                ' >> "$src/Makefile"\n'
                'rm -rf "$src/.git"\n'
                'sudo rm -rf /usr/src/xpad-0.4\n'
                'sudo install -d -m 755 /usr/src/xpad-0.4\n'
                'sudo cp -r "$src"/. /usr/src/xpad-0.4/\n'
                'sudo chmod -R u=rwX,go=rX /usr/src/xpad-0.4\n'
                'rm -rf "$src"',
                "Fetch paroj/xpad at the commit that was read and built on Rocky 10.3, make "
                "the one-line fix this kernel needs, turn rumble and the player light on, "
                "and put it where DKMS looks."),
            Cmd("sudo dkms install -m xpad -v 0.4", "Build it for the running kernel and "
                "register it, so DKMS rebuilds it after every kernel update."),
            Cmd("sudo modprobe xpad || echo \"It will load after the restart below.\"",
                "Load it now, if Secure Boot allows."),
            enrol_key(DKMS_KEY, "DKMS"),
        ),
        requires=("build-tools",), when=_xpad_when,
        notes=(
            "Plug the pad in by cable; `sudo dmesg | grep -i xpad` should name it, and "
            "Steam's controller settings should see it.",
            "Over Bluetooth a pad does not use this driver: see 'Xbox controllers over "
            "Bluetooth'. Microsoft's own wireless USB adapter needs yet another driver "
            "(xone), which is not set up here.",
            "The fix applied to xpad.c changes one `#if`, and only when the kernel already "
            "has the newer timer API. It belongs upstream in paroj/xpad.",
            "Rumble needs the kernel's ff-memless module, which Rocky installs by default. "
            "The compiler's 'may fall through' warnings are xpad's own and harmless.",
            "With Secure Boot on, DKMS's signing key must be enrolled once (this step does "
            "it, with a code it prints) or the module will not load.",
        ),
        undo=("sudo dkms remove -m xpad -v 0.4 --all", "sudo rm -rf /usr/src/xpad-0.4"),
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
              "| grep -c VulkanLayer.MangoHud >/dev/null",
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
