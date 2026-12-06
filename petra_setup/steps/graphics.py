# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Graphics: NVIDIA's driver, and hardware video decoding for NVIDIA and Intel."""

from ..stepkit import (ENCUMBERED_TERMS, Cmd, Step, has_gpu, key_check,
                       needs_current_kernel, repo_file)
from ..system import SysInfo


def _nvidia_driver(info: SysInfo) -> tuple[str, str]:
    if not info.has_nvidia:
        return ("na", "No NVIDIA graphics card was found in this computer.")
    if info.nvidia_route == "elrepo":
        return ("blocked", "ELRepo's NVIDIA driver is installed. The two cannot be installed "
                           "together.")
    if info.secure_boot:
        return ("blocked", "Secure Boot is on, so a driver built on this computer would not "
                           "load. Use 'NVIDIA driver, Secure Boot-ready (ELRepo)' instead, or "
                           "turn Secure Boot off in the firmware.")
    return needs_current_kernel(info)


def _nvidia_elrepo(info: SysInfo) -> tuple[str, str]:
    if not info.has_nvidia:
        return ("na", "No NVIDIA graphics card was found in this computer.")
    if info.nvidia_route == "nvidia":
        return ("blocked", "The NVIDIA-repository driver is installed. The two cannot be "
                           "installed together.")
    return ("", "")


# ELRepo's Secure Boot certificate, as elrepo-release installs it (recorded 2026-12-06)
ELREPO_SB_CERT = "/etc/pki/elrepo/SECURE-BOOT-KEY-elrepo.org.der"
ELREPO_SB_SHA256 = "8614be58462864707824d63818f07c4d2007572aeca877faf3d92275c1440b89"


CUDA_REPO = """
[cuda-rhel10-x86_64]
name=cuda-rhel10-x86_64
baseurl=https://developer.download.nvidia.com/compute/cuda/repos/rhel10/x86_64
enabled=1
gpgcheck=1
gpgkey=https://developer.download.nvidia.com/compute/cuda/repos/rhel10/x86_64/CDF6BA43.pub
"""

STEPS = (
    Step(
        id="build-tools", group="graphics", title="What drivers need to build",
        summary="Kernel headers matching the running kernel, DKMS, a compiler, git.",
        why="NVIDIA's driver and the Xbox controller driver are compiled on this computer. "
            "`kernel-devel-matched` always pulls the headers for the exact kernel "
            "installed, which is what a build that fails on a mismatch needs.",
        license="GPL-2.0 (kernel headers, DKMS, git), GPL-3.0-or-later (gcc, make)",
        check="rpm -q kernel-devel-matched kernel-headers dkms gcc make git >/dev/null 2>&1",
        commands=(Cmd("sudo dnf install -y kernel-devel-matched kernel-headers dkms gcc "
                      "make git", "Install them."),),
        requires=("epel",), when=needs_current_kernel, also_in=("addons",),
    ),
    Step(
        id="nvidia-driver", group="graphics", title="NVIDIA driver",
        summary="NVIDIA's driver from NVIDIA's own repository, with the open kernel modules.",
        why="Rocky starts on nouveau, which cannot drive a current card properly: no "
            "CUDA, no NVENC, poor Wayland. NVIDIA's repository for Enterprise Linux 10 "
            "installs the driver as ordinary packages and DKMS rebuilds it for each kernel.",
        license="NVIDIA Software License (user-space libraries); MIT/GPL-2.0 (kernel modules)",
        nonfree=True, terms_url="https://www.nvidia.com/en-us/drivers/nvidia-license/",
        source_url="https://docs.nvidia.com/datacenter/tesla/driver-installation-guide/",
        check="rpm -q nvidia-open >/dev/null 2>&1",
        live_check="test -r /sys/module/nvidia/version",
        commands=(
            key_check("nvidia"),
            repo_file("cuda-rhel10", CUDA_REPO, "NVIDIA"),
            Cmd("sudo dnf install -y nvidia-open",
                "Install the driver. About 380 MB; DKMS builds the kernel module at the end."),
            Cmd("sudo dkms status | grep -E '^nvidia/.*: installed' || sudo dkms autoinstall",
                "Confirm the module was built for the running kernel; build it if not."),
        ),
        requires=("epel", "build-tools"), reboot=True, when=_nvidia_driver,
        conflicts=("nvidia-elrepo",),
        notes=(
            "On Enterprise Linux 10 the driver is plain packages. Guides that say "
            "`dnf module install nvidia-driver:...` are for versions 8 and 9: do not mix them.",
            "The open kernel modules cover GeForce GTX 16 / RTX 20 series and newer. Older "
            "cards need NVIDIA's 580 legacy branch, which this step does not set up.",
            "`nvidia-smi` saying it cannot talk to the driver before the restart is normal: "
            "nouveau still holds the card until then.",
            "After the restart, `nvidia-smi` should list every card, `lsmod | grep nouveau` "
            "should print nothing, and /sys/module/nvidia_drm/parameters/modeset should "
            "read Y. If nouveau is still loaded: `sudo dracut --force`, then restart.",
            "A card that is seated but has no power cable does not appear at all, in "
            "`lspci` or anywhere else. That is not a driver problem.",
            "If the key check fails, NVIDIA may have rotated its key. Do not bypass it: "
            "compare against NVIDIA's documentation and update KEYS in stepkit.py.",
            "With Secure Boot on, use 'NVIDIA driver, Secure Boot-ready (ELRepo)' instead: "
            "this one is compiled here and is not signed.",
        ),
        undo=("sudo dnf remove 'nvidia*' 'kmod-nvidia*' 'libnvidia*'",
              "sudo rm /etc/yum.repos.d/cuda-rhel10.repo"),
    ),
    Step(
        id="nvidia-elrepo", group="graphics", title="NVIDIA driver, Secure Boot-ready (ELRepo)",
        summary="The same open NVIDIA driver, prebuilt and signed by ELRepo, so it loads with "
                "Secure Boot on.",
        why="A driver compiled on this computer is not signed, so with Secure Boot on the "
            "firmware refuses to load it. ELRepo builds NVIDIA's open kernel modules for "
            "Enterprise Linux 10 and signs them with its own key. Enrol that key once (a "
            "blue screen at the next restart asks for a code this step prints) and the "
            "driver loads with Secure Boot left on. Nothing is compiled here, so kernel "
            "updates need no rebuild. The trade-off: ELRepo's driver version follows ELRepo, "
            "usually a little behind NVIDIA's own repository.",
        license="NVIDIA Software License (libraries); MIT/GPL-2.0 (kernel modules); "
                "packaged by ELRepo",
        nonfree=True, terms_url="https://www.nvidia.com/en-us/drivers/nvidia-license/",
        source_url="https://elrepo.org/wiki/doku.php?id=kmod-nvidia",
        check="rpm -q kmod-nvidia-open nvidia-x11-drv >/dev/null 2>&1",
        live_check="test -r /sys/module/nvidia/version",
        commands=(
            Cmd("sudo dnf install -y kmod-nvidia-open nvidia-x11-drv",
                "Install ELRepo's signed open kernel modules and NVIDIA's libraries. ELRepo's "
                "package also keeps nouveau from loading."),
            Cmd(f"der={ELREPO_SB_CERT}\n"
                f'echo "{ELREPO_SB_SHA256}  $der" | sha256sum -c --quiet \\\n'
                '  || { echo "ELRepo\'s Secure Boot certificate is NOT the one Petra Setup '
                'recorded. Stopping."; exit 1; }\n'
                'sb=$(sudo mokutil --sb-state 2>&1 || true)\n'
                'enrolled=$(sudo mokutil --test-key "$der" 2>&1 || true)\n'
                'if ! grep -q "SecureBoot enabled" <<< "$sb"; then\n'
                '  echo "Secure Boot is off, so there is nothing to enrol now."\n'
                'elif grep -q "already enrolled" <<< "$enrolled"; then\n'
                '  echo "ELRepo\'s key is already enrolled."\n'
                'else\n'
                '  code=$(shuf -i 10000000-99999999 -n 1)\n'
                '  sudo mokutil --generate-hash="$code" | tee "$PETRA_WORK/mok.hash" >/dev/null \\\n'
                '    && sudo mokutil --import "$der" --hash-file "$PETRA_WORK/mok.hash" \\\n'
                '    || { echo "The enrolment could not be prepared. In a terminal, run: sudo '
                'mokutil --import $der"; exit 1; }\n'
                '  echo\n'
                '  echo "    WRITE THIS DOWN:  $code"\n'
                '  echo\n'
                '  echo "At the next restart a blue screen (MOK manager) appears. Choose Enroll '
                'MOK, Continue, Yes, type the code above, then Reboot."\n'
                'fi',
                "Check ELRepo's Secure Boot certificate against the one recorded, and if Secure "
                "Boot is on, ask the firmware to trust it at the next restart, with a one-time "
                "code printed here."),
        ),
        requires=("elrepo",), reboot=True, when=_nvidia_elrepo, conflicts=("nvidia-driver",),
        notes=(
            "Write the code down before restarting. The blue screen waits about ten seconds; "
            "if you miss it, run `sudo mokutil --import "
            "/etc/pki/elrepo/SECURE-BOOT-KEY-elrepo.org.der` in a terminal and restart again.",
            "Enrolling a key means the firmware trusts anything ELRepo signs. ELRepo is a long-"
            "standing Enterprise Linux project, and its packages arrive signed through Rocky's "
            "own extras repository.",
            "ELRepo also has the 580 legacy driver for cards older than GTX 16 / RTX 20: "
            "`sudo dnf install kmod-nvidia-580xx nvidia-x11-drv-580xx` instead.",
            "If you turn Secure Boot on later: `sudo mokutil --import "
            "/etc/pki/elrepo/SECURE-BOOT-KEY-elrepo.org.der`, restart, and enrol it.",
            "After the restart, `nvidia-smi` should list every card and `mokutil --test-key "
            "/etc/pki/elrepo/SECURE-BOOT-KEY-elrepo.org.der` should say it is enrolled.",
        ),
        undo=("sudo dnf remove kmod-nvidia-open nvidia-x11-drv nvidia-x11-drv-libs",),
    ),
    Step(
        id="nvidia-video", group="graphics", title="Video decoding on NVIDIA",
        summary="Let browsers and video players decode video on the NVIDIA card.",
        why="Firefox and most players ask for hardware decoding through VA-API, which "
            "NVIDIA's driver does not speak by itself. This small translator (EPEL) "
            "passes VA-API calls to the card's decoder, so a 4K video does not keep the "
            "processor busy.",
        license="MIT", source_url="https://github.com/elFarto/nvidia-vaapi-driver",
        check="rpm -q libva-nvidia-driver >/dev/null 2>&1",
        commands=(Cmd("sudo dnf install -y libva-nvidia-driver libva-utils",
                      "Install the translator and `vainfo`, which shows what the card "
                      "can decode."),),
        requires=("epel", "nvidia-driver|nvidia-elrepo"), when=has_gpu("NVIDIA"),
        notes=("Check it: `NVD_BACKEND=direct vainfo` lists H.264, HEVC and AV1 profiles.",
               "Firefox needs media.ffmpeg.vaapi.enabled set to true in about:config."),
        undo=("sudo dnf remove libva-nvidia-driver",),
    ),
    Step(
        id="intel-video", group="graphics", title="Video decoding on Intel",
        summary="Intel's full media driver, for hardware decoding of H.264, HEVC and AV1.",
        why="Rocky's Intel video driver leaves out the patented formats. Intel's own "
            "media driver, from RPM Fusion nonfree, decodes and encodes them on the "
            "graphics chip, which saves battery and keeps fans quiet.",
        license="MIT and BSD-3-Clause; patent-encumbered formats",
        encumbered=True, terms_url=ENCUMBERED_TERMS,
        check="rpm -q intel-media-driver >/dev/null 2>&1",
        commands=(Cmd("sudo dnf install -y intel-media-driver libva-utils",
                      "Install Intel's media driver and `vainfo`."),),
        requires=("rpmfusion-nonfree",), when=has_gpu("Intel"),
        notes=("Check it: `vainfo` lists the formats the chip decodes.",
               "Intel graphics before Broadwell (2014) use the older i965 driver instead."),
        undo=("sudo dnf remove intel-media-driver",),
    ),
)
