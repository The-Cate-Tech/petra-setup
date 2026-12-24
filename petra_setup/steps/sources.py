# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Software sources: every repository beyond the system's own, each optional.

Trust is anchored the same way for each (docs/DECISIONS.md, D-20, D-87): a release package
that Rocky itself ships in its "extras" repository is installed from there, signed by
Rocky. On RHEL, which has no extras, and for RPM Fusion nonfree, which nobody carries, it
comes from its publisher, and helpers/release-package checks its key against the
fingerprint recorded in stepkit.KEYS and its signature against that key first. Either way
the key it installed is compared with the record afterwards.
"""

from ..stepkit import KEYS, Cmd, Step, key_check

RELEASE_RPMS = {   # name in KEYS: (package, where its publisher offers it)
    "epel": ("epel-release",
             "https://dl.fedoraproject.org/pub/epel/epel-release-latest-10.noarch.rpm"),
    "rpmfusion-free": ("rpmfusion-free-release",
                       "https://mirrors.rpmfusion.org/free/el/"
                       "rpmfusion-free-release-10.noarch.rpm"),
    "rpmfusion-nonfree": ("rpmfusion-nonfree-release",
                          "https://mirrors.rpmfusion.org/nonfree/el/"
                          "rpmfusion-nonfree-release-10.noarch.rpm"),
    "elrepo": ("elrepo-release",
               "https://www.elrepo.org/elrepo-release-10.el10.elrepo.noarch.rpm"),
    "phosphor-repo": ("phosphor-repo",
                      "https://the-cate-tech.github.io/phosphor-packages/phosphor-repo.rpm"),
}


def release_package(which: str, what: str) -> Cmd:
    package, url = RELEASE_RPMS[which]
    key, fingerprints = KEYS[which]
    return Cmd(f"bash @{{helper:release-package}} {package} \\\n  {url} \\\n"
               f"  {key} {fingerprints[0]}", what)


STEPS = (
    Step(
        id="epel", group="sources", title="EPEL and CRB",
        summary="The community's extra packages for Enterprise Linux, and the build repository.",
        why="EPEL (Extra Packages for Enterprise Linux) is maintained by volunteers "
            "and carries thousands of packages Rocky and RHEL leave out: GNOME Tweaks, tray icons, "
            "7-Zip, VLC, DKMS, Snap and more. CRB (CodeReady Builder) is the system's own "
            "repository of build dependencies, which many EPEL packages need.",
        license="EPEL and CRB packages are free software, each under its own licence",
        check="rpm -q epel-release >/dev/null 2>&1 && "
              "dnf -C repolist --enabled 2>/dev/null | grep -cE '^(crb|codeready-builder|rhui-codeready|"
              "ubi-10-.*codeready)' >/dev/null",
        commands=(
            Cmd("sudo dnf install -y dnf-plugins-core",
                "The plugin that provides `dnf config-manager`."),
            release_package("epel", "EPEL's release package: from Rocky's own extras "
                            "repository, or on RHEL from EPEL, with its key and signature "
                            "checked first."),
            key_check("epel"),
            Cmd("sudo /usr/bin/crb enable",
                "Turn CRB on. EPEL's own tool knows its name on Rocky and on RHEL (where "
                "it asks subscription-manager)."),
        ),
        source_url="https://docs.fedoraproject.org/en-US/epel/",
        undo=("sudo /usr/bin/crb disable", "sudo dnf remove epel-release"),
        recommended=True,
    ),
    Step(
        id="rpmfusion-free", group="sources", title="RPM Fusion free",
        summary="Free software that Rocky and EPEL cannot ship: full FFmpeg, codecs, VLC "
                "plugins.",
        why="Some free software implements formats covered by patents in some countries "
            "(H.264, HEVC, AAC and more), so Red Hat and Rocky leave it out. RPM "
            "Fusion carries it. Enabling the repository installs nothing by itself: the "
            "codec steps say what they take from it.",
        license="RPM Fusion free: free software only; some of it patent-encumbered",
        check="rpm -q rpmfusion-free-release >/dev/null 2>&1",
        commands=(
            release_package("rpmfusion-free", "RPM Fusion's release package: from Rocky's own "
                            "extras repository, or on RHEL from RPM Fusion, with its key and "
                            "signature checked first."),
            key_check("rpmfusion-free"),
        ),
        requires=("epel",), source_url="https://rpmfusion.org/Configuration",
        also_in=("addons",), recommended=True,
        notes=("RPM Fusion for Enterprise Linux builds against EPEL, so EPEL comes first.",),
        undo=("sudo dnf remove rpmfusion-free-release",),
    ),
    Step(
        id="rpmfusion-nonfree", group="sources", title="RPM Fusion nonfree",
        summary="Redistributable software that is not free software: unrar, Intel's "
                "full video driver, firmware.",
        why="Some software may be shared but not changed or studied. RPM Fusion keeps it "
            "apart from the free repository so you choose it knowingly. Rocky does not "
            "carry this release package, so Phosphor Petra Installer fetches it from RPM Fusion and "
            "checks its signature against the key recorded here before installing it.",
        license="RPM Fusion nonfree: each package under its own, non-free, terms",
        check="rpm -q rpmfusion-nonfree-release >/dev/null 2>&1",
        commands=(
            release_package("rpmfusion-nonfree", "RPM Fusion nonfree's release package, from "
                            "RPM Fusion: the key inside it must match the fingerprint "
                            "recorded here, and must have signed it."),
            key_check("rpmfusion-nonfree"),
        ),
        requires=("rpmfusion-free",), source_url="https://rpmfusion.org/Configuration",
        also_in=("addons",),
        undo=("sudo dnf remove rpmfusion-nonfree-release",),
    ),
    Step(
        id="rpmfusion-tainted", group="sources", title="RPM Fusion tainted",
        summary="libdvdcss, for playing DVDs you own.",
        why="'Tainted' holds software whose legality depends on where you live, chiefly "
            "libdvdcss, which reads the copy protection on commercial DVDs. RPM Fusion "
            "carries the release package for it.",
        license="RPM Fusion free tainted: free software whose use is restricted in some "
                "countries",
        check="rpm -q rpmfusion-free-release-tainted >/dev/null 2>&1",
        commands=(Cmd("sudo dnf install -y rpmfusion-free-release-tainted",
                      "The tainted repository's release package."),),
        requires=("rpmfusion-free",), also_in=("addons",),
        notes=("RPM Fusion also has a nonfree tainted repository. On Enterprise Linux 10 it "
               "holds only firmware for TV tuner cards, so it is not set up here: "
               "`sudo dnf install rpmfusion-nonfree-release-tainted` if you need it.",),
        undo=("sudo dnf remove rpmfusion-free-release-tainted",),
    ),
    Step(
        id="elrepo", group="sources", title="ELRepo",
        summary="Drivers for hardware Rocky's kernel leaves out: older Wi-Fi, RAID cards "
                "and more.",
        why="ELRepo builds kernel drivers (kmod packages) for Enterprise Linux, each one "
            "signed so it loads with Secure Boot once ELRepo's key is enrolled. Enable it "
            "when a device does not work out of the box; `lspci -nn` and elrepo.org's "
            "device-ID search tell you which kmod a device needs.",
        license="ELRepo: free software, mostly GPL-2.0 drivers",
        check="rpm -q elrepo-release >/dev/null 2>&1",
        commands=(
            release_package("elrepo", "ELRepo's release package: from Rocky's own extras "
                            "repository, or on RHEL from ELRepo, with its key and signature "
                            "checked first."),
            key_check("elrepo"),
        ),
        source_url="https://elrepo.org/",
        notes=("Only ELRepo's main repository is turned on. Its kernel repository "
               "(newer mainline kernels) stays off: those kernels have no NVIDIA "
               "packages, no Rocky support, and are not what this tool sets up.",
               "ELRepo also builds a Secure Boot-signed NVIDIA driver (kmod-nvidia). "
               "Phosphor Petra Installer uses NVIDIA's own repository instead; see docs/DECISIONS.md."),
        undo=("sudo dnf remove elrepo-release",),
    ),
    Step(
        id="flathub", group="sources", title="Flathub, for your user",
        summary="Make Flathub's app catalogue available. This installs no apps.",
        why="Flatpak apps installed system-wide live on /, which the installer makes "
            "small. Installed for your user they live in /home. Phosphor Petra Installer uses the "
            "user scope for every Flatpak, so there is exactly one place to look.",
        license="Flatpak is LGPL-2.1-or-later. Flathub is a catalogue holding both free "
                "and non-free apps",
        source_url="https://flathub.org/setup/Rocky%20Linux",
        check="flatpak remotes --user --columns=name 2>/dev/null | grep -cx flathub >/dev/null",
        commands=(
            Cmd("command -v flatpak >/dev/null || sudo dnf install -y flatpak",
                "Install Flatpak if it is missing (Rocky Workstation has it)."),
            Cmd("flatpak remote-add --user --if-not-exists flathub "
                "https://dl.flathub.org/repo/flathub.flatpakrepo",
                "Add Flathub for your user."),
        ),
        notes=(
            "If Flathub also exists system-wide, plain `flatpak` commands stop with 'No "
            "remote chosen ... exists in multiple installations'. Name the scope every "
            "time: `--user` or `--system`.",
            "A Flatpak finds its extensions (the NVIDIA libraries, say) only in its own "
            "scope. Mixing scopes is how an app ends up without the graphics card.",
            "GNOME Software shows these apps too, and updates them with everything else.",
        ),
        undo=("flatpak remote-delete --user flathub",),
        also_in=("addons",), recommended=True,
    ),
    Step(
        id="snap", group="sources", title="Snap",
        summary="Canonical's app store, for the apps that are published only as snaps.",
        why="A few apps ship only as snaps. EPEL packages snapd for Enterprise Linux, with "
            "an SELinux policy for it. Flathub covers almost everything else, so this is "
            "off unless you need it.",
        license="snapd is GPL-3.0-only. The Snap Store is a service run by Canonical; its "
                "server is not open source",
        check="rpm -q snapd >/dev/null 2>&1 && systemctl is-enabled --quiet snapd.socket",
        commands=(
            Cmd("sudo dnf install -y snapd", "Install snapd and its SELinux policy (EPEL)."),
            Cmd("sudo systemctl enable --now snapd.socket",
                "Start snapd when something asks for it, now and at every boot."),
            Cmd("[ -e /snap ] || sudo ln -s /var/lib/snapd/snap /snap",
                "Make /snap point where Rocky keeps snaps, for 'classic' snaps that expect "
                "it."),
        ),
        requires=("epel",), relogin=True,
        source_url="https://snapcraft.io/docs/installing-snap-on-rocky",
        notes=(
            "Log out and back in once: the snap commands and app icons join your session "
            "at the next login.",
            "On Ubuntu, AppArmor confines snaps. Rocky uses SELinux, so a snap here is "
            "held by snapd's own sandbox and SELinux, which is looser. Prefer the Flatpak "
            "or the RPM of an app when there is one.",
            "Snaps update themselves, four times a day by default.",
            "Try it: `snap install hello-world`, then `hello-world`.",
        ),
        undo=("sudo dnf remove snapd", "sudo rm -f /snap"),
    ),
)
