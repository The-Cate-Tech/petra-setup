# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The Phosphor suite: Cate-Tech's own apps, as signed RPMs from the Phosphor repository.

Where the suite has an app for a job, that app is what Phosphor Petra Installer offers
for it, and nothing else (D-100). Each app is listed once here and shown again on the
page of every group it belongs with (`shown_in`).

An app is offered once `dnf` finds it in the repository, and not before (D-90). The ones
written but not yet published are here too, marked `released=False`: they say so, and
become available by themselves the day the repository lists them (D-101).
"""

from ..stepkit import OK, Cmd, Step, key_check
from ..system import SysInfo
from .sources import release_package

GPL = "GPL-3.0-or-later"
NOT_YET = ("Not released yet. It becomes available here by itself once it is in the "
           "Phosphor repository.")
NOT_LISTED = ("This computer's copy of the Phosphor repository's list does not have it. "
              "Run 'Update everything' (Start here) to fetch the newest list, then look "
              "again.")


def in_repository(names: tuple[str, ...], released: bool):
    """Offer an app only where dnf could install it. Before the repository is set up
    nobody can ask it, so a released app is offered and an unreleased one is not."""
    def check(info: SysInfo) -> tuple[str, str]:
        listed = info.phosphor_listed
        if listed is None:
            return OK if released else ("na", NOT_YET)
        if listed.intersection(names):
            return OK
        return ("na", NOT_LISTED if released else NOT_YET)
    return check


def suite(package: str, title: str, repo: str, summary: str, why: str, *notes: str,
          shown_in: tuple[str, ...] = (), check: str = "", license: str = GPL,
          name: str = "", recommended: bool = False, released: bool = True) -> Step:
    """`name`: what dnf is asked for, when it is not the package's name."""
    return Step(
        id=package, group="phosphor", title=title, summary=summary, why=why, license=license,
        source_url=f"https://github.com/The-Cate-Tech/{repo}",
        check=check or f"rpm -q {package} >/dev/null 2>&1",
        commands=(Cmd(f"sudo dnf install -y {name or package}",
                      "Install it from the Phosphor repository."),),
        requires=("phosphor-repo",), recommended=recommended, notes=notes,
        shown_in=shown_in, when=in_repository(tuple({package, name or package}), released),
        undo=(f"sudo dnf remove {name or package}",))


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
        shown_in=("sources",),
        notes=("If GNOME Software was open, close it fully (`gnome-software --quit`) and open "
               "it again. The first time, the list can take a few minutes.",
               "This program and these apps come from the same person. Another person's "
               "repository deserves the same question you should ask here: do I trust them?"),
        undo=("sudo dnf remove phosphor-repo", "The apps stay; they stop updating."),
    ),
    # ------------------------------------------------------------ when something is wrong
    suite("phosphor-doctor", "Phosphor Doctor", "phosphor-doctor",
          "Finds what is wrong with this PC, explains it, and shows the repair first.",
          "When something stops working, Doctor looks, says what it found in plain words, "
          "and shows the fix before anything runs. You decide whether it does.",
          "It looks at more than this program's 'Check everything', which only re-checks "
          "the steps finished here.",
          shown_in=("start",)),
    suite("phosphor-rewind", "Phosphor Rewind", "phosphor-rewind",
          "Undo an update, bring back a settings file, back up your files, encrypted.",
          "A list of every update with a way back from each, a copy of the system's "
          "settings from before and after every update, and encrypted backups of your own "
          "files to another drive or a NAS, with a monthly test that they can be restored.",
          "It does not bring back a system that no longer starts. Restore points, on this "
          "page, do that. The two work side by side.",
          "Accounts and passwords are never put back by an undo.",
          shown_in=("restore", "start")),
    suite("phosphor-disk", "Phosphor Disk", "phosphor-disk",
          "Drive health in plain words, what is taking the space, and safe cleanup.",
          "It reads each drive's own health report and says what it means, draws a map of "
          "what fills a drive, and helps you clean up safely.",
          "It takes the place of GNOME Disks and the `drives` command that earlier "
          "versions offered here. Formatting and mounting are on this program's Storage "
          "page.",
          "It is new (0.1) and has not been tried with many drives.",
          shown_in=("storage",)),
    suite("phosphor-drivers", "Phosphor Drivers", "phosphor-drivers",
          "Finds every device that needs a driver, and walks you through NVIDIA.",
          "It lists the parts of this computer, says which ones work and which are missing "
          "a driver, and guides the NVIDIA setup, Secure Boot included, with a safe way "
          "back to a working screen.",
          "Until it is released, the NVIDIA steps on the Graphics page do that job.",
          shown_in=("graphics",), released=False),
    # ------------------------------------------------------------------------ every day
    suite("phosphor-doc-doc", "Phosphor Doc-Docs", "phosphor-doc-doc",
          "A word processor: write and edit documents, with no subscription.",
          "Letters, resumes, screenplays and Word files, in a program that works offline and "
          "has no account. LibreOffice's own engine works inside it, so files from other people "
          "open as they should.",
          "It is early (0.1). It is a word processor only: there is no Phosphor spreadsheet "
          "or presentation program yet. If you need those today, LibreOffice is still one "
          "command away: flatpak install --user flathub org.libreoffice.LibreOffice",
          license="GPL-3.0-or-later, with LibreOffice's engine (MPL-2.0)", recommended=True,
          shown_in=("apps",)),
    suite("phosphor-read", "Phosphor Read", "phosphor-read",
          "Read PDFs, fill in their forms, sign them and add notes.",
          "A PDF from a doctor, a bank or a school usually has to be filled in and signed. "
          "Read does that on this computer, with no account.",
          shown_in=("apps",)),
    suite("phosphor-scan", "Phosphor Scan", "phosphor-scan",
          "Scan paper to PDFs you can search, and set up a printer.",
          "It scans to a PDF whose text can be searched and copied, and sets up printers "
          "that need no driver, which most recent ones are.",
          "It is new (0.1) and has not been tried with many scanners or printers.",
          shown_in=("apps",)),
    suite("phosphor-notes", "Phosphor Notes", "phosphor-notes",
          "Notes, checklists and sticky notes, kept as plain files. A note can be locked.",
          "Each note is an ordinary text file in a folder of yours, so nothing is trapped "
          "in the app. A note can have a PIN.",
          shown_in=("apps", "desktop")),
    suite("phosphor-date", "Phosphor Date", "phosphor-date",
          "A calendar and alarm clock that stays on this computer.",
          "No account and no server. Type a date and the results narrow with every digit.",
          shown_in=("apps", "desktop")),
    suite("phosphor-calculator", "Phosphor Calculator", "phosphor-calculator",
          "Exact sums, with the working shown.",
          "0.1 + 0.2 is 0.3, every sum goes on a tape, and 'Solve with steps' writes out how "
          "it got there, checking every line.",
          shown_in=("apps", "desktop")),
    suite("phosphor-fi", "Phosphor Files", "phosphor-files",
          "A plain, fast file manager that shows every drive and forgives typos in a search.",
          "GNOME Files hides internal drives mounted under /mnt. Phosphor Files lists every "
          "drive the moment it is mounted, marks the one you start from, and finds 'Photos' "
          "when you type 'fotos'.",
          "GNOME Files stays installed, and stays the default until you change it.",
          shown_in=("desktop", "storage")),
    suite("phosphor-terminal", "Phosphor Terminal", "pt",
          "A terminal that can warn before a paste and hide secrets on screen.",
          "A fork of Ptyxis, the terminal Enterprise Linux 10 ships, kept as a short list of "
          "changes: it can ask before pasting something with several lines, hide passwords "
          "and keys on screen, and show what the graphics card is doing.",
          "The terminal you have stays installed.",
          shown_in=("desktop", "dev")),
    suite("phosphor-local-ai", "Phosphor Local AI", "phosphor",
          "Chat, talk and draw with AI that runs on this computer.",
          "It runs language models on your own hardware, with a voice if you want one. "
          "Nothing you type or say is sent anywhere.",
          "A graphics card with plenty of memory makes it far faster.",
          "It is about 200 MB, and the models you pick are several GB each.",
          shown_in=("apps", "dev")),
    # ------------------------------------------------------------ video, sound, pictures
    suite("phosphor-watch", "Phosphor Watch", "phosphor-watch",
          "Play videos and music.",
          "A simple player for the video and music files you have. It takes VLC's place in "
          "this list.",
          "H.264, HEVC and AAC files also need 'Every common audio and video format', on "
          "the Codecs and media page.",
          shown_in=("media",)),
    suite("phosphor-convert", "Phosphor Convert", "phosphor-convert",
          "Drag a file in, pick what you want, done: video, audio, pictures, documents.",
          "It asks what you are trying to do (smaller for email, plays on any phone, make it "
          "a PDF) rather than which format you need, and does it on this computer.",
          "MP4 needs the full FFmpeg: run 'Every common audio and video format' too.",
          shown_in=("media",)),
    suite("phosphor-film", "Phosphor Film", "phosphor-film",
          "Edit video from real cameras.",
          "A video editor for people starting out: cut, arrange and export what a camera or "
          "a phone recorded, using the graphics card where there is one.",
          "It is early (0.2).",
          "Camera files are nearly always H.264 or HEVC: run 'Every common audio and video "
          "format' too.",
          shown_in=("media",)),
    suite("phosphor-photo", "Phosphor Photo", "phosphor-photo",
          "Develop and grade RAW photos.",
          "Open a camera's RAW files or JPEGs, correct exposure and colour, and export the "
          "result.",
          "It is early (0.2).",
          shown_in=("media",)),
    suite("phosphor-mic", "Phosphor Mic", "phosphor-mic",
          "A virtual microphone that takes out noise, pops, echo and harshness.",
          "It adds a 'Phosphor Mic' that any program can pick: a call in a browser, Discord, "
          "a recorder. One slider for each thing you can hear.",
          shown_in=("media", "gaming")),
    suite("phosphor-react", "Phosphor React", "phosphor-react",
          "Record a camera beside a screen: demos and reaction videos.",
          "A split-screen recorder with the setup already done: pick a camera, pick a "
          "window, press Record.",
          "It is new (0.1) and has not been tried with many cameras.",
          shown_in=("media", "gaming")),
    suite("phosphor-burn", "Phosphor Burn", "phosphor-burn",
          "Burn Blu-ray discs and M-DISCs.",
          "For archives meant to last: a burner for Blu-ray and M-DISC with a window "
          "instead of a command line.",
          shown_in=("media", "storage"), released=False),
    # ------------------------------------------------------------------ between devices
    suite("phosphor-network", "Phosphor Network", "phosphor-network",
          "A Wi-Fi hotspot that can only leave through your VPN.",
          "It shares a wired connection with your other devices and, if the VPN drops, cuts "
          "their internet instead of falling back to your real address.",
          "It needs a Wi-Fi adapter that can be an access point; the app tells you.",
          shown_in=("network",)),
    suite("phosphor-share", "Phosphor Share", "phosphor-share",
          "Send files between your own devices, with no cloud in between.",
          "It sends straight from one device to another over your home network or "
          "Tailscale, and works with LocalSend on phones.",
          shown_in=("network",), released=False),
    suite("phosphor-host", "Phosphor Host", "phosphor-host",
          "Run your own small social site for friends and family (beta).",
          "An invite-only place for the people you choose, on a computer you own, instead "
          "of somebody else's platform.",
          "It is a beta (0.1). Read its own notes before you invite anyone.",
          "A computer that serves a site should stay on: see 'Never suspend' under Desktop "
          "comfort.",
          shown_in=("server", "network")),
    suite("phosphor-lin2win", "Phosphor Lin2Win", "Lin2Win",
          "Make Windows and Linux install USBs, and check them.",
          "A Windows ISO copied raw to a stick does not start a computer. Lin2Win does the "
          "manual method for you, checks every step, and reads the result back.",
          "It erases the USB stick you pick, after asking.",
          # its package is being renamed to phosphor-lin2win, which answers to this name too
          check="rpm -q --whatprovides lin2win >/dev/null 2>&1", name="lin2win",
          shown_in=("storage", "dev")),
)
