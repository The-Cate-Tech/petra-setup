# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Browsers. Firefox is already installed; these add the others people ask for, each from
its publisher's own repository, so `dnf upgrade` keeps them current."""

from ..stepkit import Cmd, Step, key_check, repo_file

LIBREWOLF_REPO = """
[librewolf]
name=LibreWolf Software Repository
baseurl=https://repo.librewolf.net
gpgcheck=1
repo_gpgcheck=1
gpgkey=https://repo.librewolf.net/pubkey.gpg
enabled=1
"""

BRAVE_REPO = """
[brave-browser]
name=Brave Browser
enabled=1
gpgcheck=1
gpgkey=https://brave-browser-rpm-release.s3.brave.com/brave-core.asc
baseurl=https://brave-browser-rpm-release.s3.brave.com/$basearch
"""

CHROME_REPO = """
[google-chrome]
name=google-chrome
baseurl=https://dl.google.com/linux/chrome/rpm/stable/x86_64
enabled=1
gpgcheck=1
gpgkey=https://dl.google.com/linux/linux_signing_key.pub
"""

STEPS = (
    Step(
        id="librewolf", group="browsers", title="LibreWolf",
        summary="A Firefox fork with telemetry removed and privacy settings on by default.",
        why="LibreWolf publishes an RPM repository, so it updates with `dnf upgrade` like "
            "everything else and needs no Flatpak.",
        license="MPL-2.0", source_url="https://librewolf.net/installation/rhel/",
        check="rpm -q librewolf >/dev/null 2>&1",
        commands=(
            key_check("librewolf"),
            repo_file("librewolf", LIBREWOLF_REPO, "LibreWolf"),
            Cmd("sudo dnf install -y librewolf", "Install the browser."),
        ),
        notes=(
            "If a later update fails with 'Import of the key didn't help, wrong key?', "
            "LibreWolf rotated its key and dnf on Enterprise Linux cannot swap it. Remove "
            "the old key first, then import the new one, in that order:\n"
            "  sudo rpm -e --allmatches gpg-pubkey-662e3cdd6fe329002d0ca5bb40339dd82b12ef16\n"
            "  sudo rpm --import https://repo.librewolf.net/pubkey.gpg\n"
            "  sudo dnf clean all",
        ),
        undo=("sudo dnf remove librewolf", "sudo rm /etc/yum.repos.d/librewolf.repo"),
    ),
    Step(
        id="brave", group="browsers", title="Brave",
        summary="A Chromium browser with ads and trackers blocked by default.",
        why="Brave publishes an RPM repository that Rocky is listed for, so it updates "
            "with the rest of the system.",
        license="MPL-2.0 (the browser). Brave's optional services have their own terms",
        source_url="https://brave.com/linux/",
        check="rpm -q brave-browser >/dev/null 2>&1",
        commands=(
            key_check("brave"),
            repo_file("brave-browser", BRAVE_REPO, "Brave"),
            Cmd("sudo dnf install -y brave-browser", "Install the browser."),
        ),
        notes=("Brave's key file holds three keys, for its release, beta and nightly "
               "channels; all three were recorded.",
               "Brave Rewards, Wallet, VPN and Leo are off until you turn them on."),
        undo=("sudo dnf remove brave-browser", "sudo rm /etc/yum.repos.d/brave-browser.repo"),
    ),
    Step(
        id="chrome", group="browsers", title="Google Chrome",
        summary="Google's browser, from Google's repository.",
        why="Some sites and work tools are only tested on Chrome. Google's RPM repository "
            "keeps it updated with `dnf upgrade`.",
        license="Proprietary: Google Chrome Terms of Service",
        nonfree=True, terms_url="https://www.google.com/chrome/terms/",
        source_url="https://www.google.com/linuxrepositories/",
        check="rpm -q google-chrome-stable >/dev/null 2>&1",
        commands=(
            key_check("google"),
            repo_file("google-chrome", CHROME_REPO, "Google Chrome"),
            Cmd("sudo dnf install -y google-chrome-stable", "Install the browser."),
        ),
        notes=("Chrome sends usage statistics to Google unless you untick that on its "
               "first start.",
               "Its package rewrites /etc/yum.repos.d/google-chrome.repo when it updates. "
               "The file it writes is the same as this one."),
        undo=("sudo dnf remove google-chrome-stable",
              "sudo rm /etc/yum.repos.d/google-chrome.repo"),
    ),
)
