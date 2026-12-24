# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The Phosphor suite: Cate-Tech's own apps, as signed RPMs from the Phosphor repository.

The rule (D-90): an app of the suite is offered here once `dnf install` finds it in that
repository, and not before. The one older exception is Phosphor itself, which has no RPM
yet and stays the AppImage it was.
"""

from ..stepkit import Cmd, Step, key_check
from .sources import release_package

GPL = "GPL-3.0-or-later"
PHOSPHOR = "https://github.com/The-Cate-Tech/phosphor/releases/latest/download"


def suite(package: str, title: str, repo: str, summary: str, why: str, *notes: str,
          check: str = "", license: str = GPL, name: str = "",
          recommended: bool = False) -> Step:
    """`name`: what dnf is asked for, when it is not the package's name."""
    return Step(
        id=package, group="phosphor", title=title, summary=summary, why=why, license=license,
        source_url=f"https://github.com/The-Cate-Tech/{repo}",
        check=check or f"rpm -q {package} >/dev/null 2>&1",
        commands=(Cmd(f"sudo dnf install -y {name or package}",
                      "Install it from the Phosphor repository."),),
        requires=("phosphor-repo",), recommended=recommended, notes=notes, undo=(f"sudo dnf remove {name or package}",))


STEPS = (
    Step(
        id="phosphor-repo", group="phosphor", title="The Phosphor repository",
        summary="Cate-Tech's apps in GNOME Software, installed and updated like the rest.",
        why="One signed repository holds every Phosphor app. With it, searching for "
            "'phosphor' in GNOME Software shows them all, and they update with the system.",
        license=GPL, source_url="https://the-cate-tech.github.io/phosphor-packages",
        check="rpm -q phosphor-repo >/dev/null 2>&1", recommended=True,
        commands=(
            release_package("phosphor-repo", "The repository's release package: the key "
                            "inside it must be the one recorded here, and must have signed "
                            "it."),
            key_check("phosphor-repo"),
            Cmd("sudo dnf -y makecache --repo=phosphor",
                "Fetch its list of apps now, and let dnf accept the key just checked."),
        ),
        notes=("If GNOME Software was open, close it fully (`gnome-software --quit`) and open "
               "it again. The first time, the list can take a few minutes.",
               "This program and these apps come from the same person. Another person's "
               "repository deserves the same question you should ask here: do I trust them?"),
        undo=("sudo dnf remove phosphor-repo", "The apps stay; they stop updating."),
    ),
    suite("phosphor-doc-doc", "Phosphor Doc-Docs", "phosphor-doc-doc",
          "A word processor: write and edit documents, with no subscription.",
          "Letters, resumes, screenplays and Word files, in a program that works offline and "
          "has no account. LibreOffice's own engine works inside it, so files from other people "
          "open as they should.",
          "It is early (0.1). It is a word processor only: there is no Phosphor spreadsheet "
          "or presentation program yet. If you need those today, LibreOffice is still one "
          "command away: flatpak install --user flathub org.libreoffice.LibreOffice",
          license="GPL-3.0-or-later, with LibreOffice's engine (MPL-2.0)", recommended=True),
    suite("phosphor-fi", "Phosphor Files", "phosphor-files",
          "A plain, fast file manager that shows every drive and forgives typos in a search.",
          "GNOME Files hides internal drives mounted under /mnt. Phosphor Files lists every "
          "drive the moment it is mounted, marks the one you start from, and finds 'Photos' "
          "when you type 'fotos'.",
          "GNOME Files stays installed, and stays the default until you change it."),
    suite("phosphor-terminal", "Phosphor Terminal", "pt",
          "A terminal that can warn before a paste and hide secrets on screen.",
          "A fork of Ptyxis, the terminal Enterprise Linux 10 ships, kept as a short list of "
          "changes: it can ask before pasting something with several lines, hide passwords "
          "and keys on screen, and show what the graphics card is doing.",
          "The terminal you have stays installed."),
    suite("phosphor-convert", "Phosphor Convert", "phosphor-convert",
          "Drag a file in, pick what you want, done: video, audio, pictures, documents.",
          "It asks what you are trying to do (smaller for email, plays on any phone, make it "
          "a PDF) rather than which format you need, and does it on this computer.",
          "MP4 needs the full FFmpeg: run 'Play every common format' too."),
    suite("phosphor-date", "Phosphor Date", "phosphor-date",
          "A calendar and alarm clock that stays on this computer.",
          "No account and no server. Type a date and the results narrow with every digit."),
    suite("phosphor-calculator", "Phosphor Calculator", "phosphor-calculator",
          "Exact sums, with the working shown.",
          "0.1 + 0.2 is 0.3, every sum goes on a tape, and 'Solve with steps' writes out how "
          "it got there, checking every line."),
    suite("phosphor-mic", "Phosphor Mic", "phosphor-mic",
          "A virtual microphone that takes out noise, pops, echo and harshness.",
          "It adds a 'Phosphor Mic' to PipeWire that any program can pick: OBS, Discord, a "
          "browser. One slider for each thing you can hear."),
    suite("phosphor-react", "Phosphor React", "phosphor-react",
          "Record a camera beside a screen: demos and reaction videos.",
          "A split-screen recorder with the setup already done: pick a camera, pick a "
          "window, press Record.",
          "It is new (0.1) and has not been tried with many cameras."),
    suite("phosphor-network", "Phosphor Network", "phosphor-network",
          "A Wi-Fi hotspot that can only leave through your VPN.",
          "It shares a wired connection with your other devices and, if the VPN drops, cuts "
          "their internet instead of falling back to your real address.",
          "It needs a Wi-Fi adapter that can be an access point; the app tells you."),
    suite("phosphor-lin2win", "Phosphor Lin2Win", "Lin2Win",
          "Make Windows and Linux install USBs, and check them.",
          "A Windows ISO copied raw to a stick does not start a computer. Lin2Win does the "
          "manual method for you, checks every step, and reads the result back.",
          "It erases the USB stick you pick, after asking.",
          # its package is being renamed to phosphor-lin2win, which answers to this name too
          check="rpm -q --whatprovides lin2win >/dev/null 2>&1", name="lin2win"),
    Step(
        id="phosphor", group="phosphor", title="Phosphor",
        summary="Local AI with a voice and a CRT instrument panel.",
        why="Phosphor runs language models on this computer, with nothing sent anywhere. In "
            "the repository it is called Phosphor Local AI, and this installs it from there. As "
            "long as it is not there yet, this fetches the newest AppImage from GitHub instead, "
            "checks it against the release's published checksums, and puts it in ~/Applications.",
        license=GPL, source_url="https://github.com/The-Cate-Tech/phosphor",
        check="test -x ~/Applications/Phosphor-x86_64.AppImage || "
              "rpm -q phosphor-local-ai >/dev/null 2>&1",
        commands=(
            Cmd("if [ -n \"$(dnf -q --assumeno --disablerepo='*' --enablerepo=phosphor "
                "repoquery phosphor-local-ai </dev/null 2>/dev/null)\" ]; then\n"
                "  sudo dnf install -y phosphor-local-ai\n"
                "else\n"
                "  mkdir -p ~/Applications && cd ~/Applications\n"
                "  curl -fL --progress-bar -o Phosphor-x86_64.AppImage.part "
                f"{PHOSPHOR}/Phosphor-x86_64.AppImage\n"
                f"  curl -fsSL -o Phosphor.SHA256SUMS {PHOSPHOR}/SHA256SUMS\n"
                "  want=$(awk '$2 ~ /^[*]?Phosphor-x86_64[.]AppImage$/ {print $1}' "
                "Phosphor.SHA256SUMS)\n"
                "  have=$(sha256sum Phosphor-x86_64.AppImage.part | cut -d' ' -f1)\n"
                "  rm -f Phosphor.SHA256SUMS\n"
                '  if [ -z "$want" ] || [ "$want" != "$have" ]; then\n'
                '    rm -f Phosphor-x86_64.AppImage.part\n'
                '    echo "The download does not match the release\'s checksum. Stopping."; '
                'exit 1\n'
                '  fi\n'
                "  chmod +x Phosphor-x86_64.AppImage.part\n"
                "  mv -f Phosphor-x86_64.AppImage.part Phosphor-x86_64.AppImage\n"
                '  echo "Checksum matches. Phosphor is in ~/Applications."\n'
                "fi",
                "Install the RPM if the repository has it. If not, download the newest AppImage "
                "and its checksums, and keep it only if they match."),
        ),
        requires=("phosphor-repo", "appimage-support"), repeatable=True,
        notes=("The AppImage offers to add itself to the app menu on its first start. Run this "
               "step again to update it, or to move to the RPM; then delete the AppImage and "
               "its menu entry, which would hide the RPM's.",
               "The AppImage's checksum proves the download is the file GitHub published for "
               "the release. It is not a signature: it trusts GitHub and the Cate-Tech account."),
        undo=("sudo dnf remove phosphor-local-ai    # the RPM",
              "rm ~/Applications/Phosphor-x86_64.AppImage    # the AppImage"),
    ),
)
