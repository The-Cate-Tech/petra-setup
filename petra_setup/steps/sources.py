# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Software sources: every repository beyond Rocky's own, each optional.

Trust is anchored the same way for each (docs/DECISIONS.md, D-20): a release package that
Rocky itself ships in its "extras" repository is installed from there, signed by Rocky;
then the key it installed is compared with the fingerprint recorded in stepkit.KEYS.
RPM Fusion nonfree is the one source Rocky does not carry, so its release package is
fetched, its embedded key checked against the record, and its signature verified with
that key before anything is installed from it.
"""

from ..stepkit import Cmd, Step, key_check

NONFREE_RPM = "https://mirrors.rpmfusion.org/nonfree/el/rpmfusion-nonfree-release-10.noarch.rpm"
NONFREE_KEY = "etc/pki/rpm-gpg/RPM-GPG-KEY-rpmfusion-nonfree-el-10"

STEPS = (
    Step(
        id="epel", group="sources", title="EPEL and CRB",
        summary="Fedora's extra packages for Enterprise Linux, and Rocky's build repository.",
        why="EPEL (Extra Packages for Enterprise Linux) is maintained by Fedora volunteers "
            "and carries thousands of packages Rocky leaves out: GNOME Tweaks, tray icons, "
            "7-Zip, VLC, DKMS, Snap and more. CRB is Rocky's own repository of build "
            "dependencies, which many EPEL packages need.",
        license="EPEL and CRB packages are free software, each under its own licence",
        check="rpm -q epel-release >/dev/null 2>&1 && "
              "dnf -C repolist --enabled 2>/dev/null | grep -c '^crb' >/dev/null",
        commands=(
            Cmd("sudo dnf install -y epel-release dnf-plugins-core",
                "EPEL's release package, from Rocky's own extras repository, and the plugin "
                "that provides `dnf config-manager`."),
            key_check("epel"),
            Cmd("sudo dnf config-manager --set-enabled crb", "Turn CRB on."),
        ),
        source_url="https://docs.fedoraproject.org/en-US/epel/",
        undo=("sudo dnf config-manager --set-disabled crb", "sudo dnf remove epel-release"),
        recommended=True,
    ),
    Step(
        id="rpmfusion-free", group="sources", title="RPM Fusion free",
        summary="Free software that Rocky and EPEL cannot ship: full FFmpeg, codecs, VLC "
                "plugins.",
        why="Some free software implements formats covered by patents in some countries "
            "(H.264, HEVC, AAC and more), so Red Hat, Rocky and Fedora leave it out. RPM "
            "Fusion carries it. Enabling the repository installs nothing by itself: the "
            "codec steps say what they take from it.",
        license="RPM Fusion free: free software only; some of it patent-encumbered",
        check="rpm -q rpmfusion-free-release >/dev/null 2>&1",
        commands=(
            Cmd("sudo dnf install -y rpmfusion-free-release",
                "RPM Fusion's release package, from Rocky's own extras repository."),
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
            Cmd("command -v cpio >/dev/null || sudo dnf install -y cpio",
                "cpio unpacks the key from inside the package."),
            Cmd(f'curl -fsSL -o "$PETRA_WORK/nonfree.rpm" {NONFREE_RPM}\n'
                'mkdir -p "$PETRA_WORK/nonfree" && cd "$PETRA_WORK/nonfree"\n'
                f"rpm2cpio ../nonfree.rpm | cpio -idm --quiet ./{NONFREE_KEY}",
                "Fetch the release package from RPM Fusion and unpack the signing key "
                "inside it."),
            key_check("rpmfusion-nonfree", f'"$PETRA_WORK"/nonfree/{NONFREE_KEY}'),
            Cmd('rpm -K "$PETRA_WORK/nonfree.rpm" | grep -c "digests signatures OK" >/dev/null '
                '|| { echo "The signature does not verify. Stopping."; exit 1; }\n'
                'sudo dnf install -y "$PETRA_WORK/nonfree.rpm"',
                "Verify the package's signature with that key, and only then install it."),
        ),
        requires=("rpmfusion-free",), source_url="https://rpmfusion.org/Configuration",
        also_in=("addons",),
        undo=("sudo dnf remove rpmfusion-nonfree-release",),
    ),
    Step(
        id="rpmfusion-tainted", group="sources", title="RPM Fusion tainted",
        summary="libdvdcss, for playing DVDs you own.",
        why="'Tainted' holds software whose legality depends on where you live, chiefly "
            "libdvdcss, which reads the copy protection on commercial DVDs. Rocky's extras "
            "repository carries the release package for it.",
        license="RPM Fusion free tainted: free software whose use is restricted in some "
                "countries",
        check="rpm -q rpmfusion-free-release-tainted >/dev/null 2>&1",
        commands=(Cmd("sudo dnf install -y rpmfusion-free-release-tainted",
                      "The tainted repository's release package, from Rocky's extras."),),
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
            Cmd("sudo dnf install -y elrepo-release",
                "ELRepo's release package, from Rocky's own extras repository."),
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
                "Install Flatpak if it is missing (Rocky and Fedora Workstation have it)."),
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
