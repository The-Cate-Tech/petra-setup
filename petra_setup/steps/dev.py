# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Developer tools: git, editors, containers and Claude Code."""

from ..stepkit import Cmd, Param, Step, key_check, repo_file

VSCODE_REPO = """
[code]
name=Visual Studio Code
baseurl=https://packages.microsoft.com/yumrepos/vscode
enabled=1
autorefresh=1
type=rpm-md
gpgcheck=1
gpgkey=https://packages.microsoft.com/keys/microsoft.asc
"""

DOCKER_REPO = """
[docker-ce-stable]
name=Docker CE Stable - $basearch
baseurl=https://download.docker.com/linux/rhel/$releasever/$basearch/stable
enabled=1
gpgcheck=1
gpgkey=https://download.docker.com/linux/rhel/gpg
"""

CLAUDE_CODE_REPO = """
[claude-code]
name=Claude Code
baseurl=https://downloads.claude.ai/claude-code/rpm/stable
enabled=1
gpgcheck=1
gpgkey=https://downloads.claude.ai/keys/claude-code.asc
"""

DOCKER_PACKAGES = ("docker-ce docker-ce-cli containerd.io docker-buildx-plugin "
                   "docker-compose-plugin")

_DOCKER_COMMANDS = (
    Cmd("if rpm -q podman-docker >/dev/null 2>&1; then\n"
        "  sudo dnf remove -y podman-docker\n"
        "fi",
        "Remove podman-docker if present: it is Podman pretending to be the "
        "`docker` command, and would collide with the real one. Podman stays."),
    key_check("docker"),
    repo_file("docker-ce", DOCKER_REPO, "Docker"),
    Cmd(f"sudo dnf install -y {DOCKER_PACKAGES}",
        "Install the engine, its command, containerd, Buildx and Compose."),
    Cmd("sudo systemctl enable --now docker",
        "Start Docker now and at every boot."),
    Cmd("sudo docker run --rm hello-world", "Check it works."),
)

STEPS = (
    Step(
        id="git-identity", group="dev", title="Set your git name and address",
        summary="So commits carry what you chose, not this computer's name.",
        why="With no identity set, git invents one from your login and the computer's "
            "host name and writes it into every commit, permanently. An alias and a "
            "throwaway address work as well as real ones.",
        license="git (GPL-2.0), already installed",
        params=(
            Param("git_name", "Name", pattern=r"[^\n\r\x00-\x1f]{1,80}", example="Cate-Tech",
                  default_from="git_name"),
            Param("git_email", "Address", pattern=r"[^\s@]{1,64}@[^\s@]{1,190}",
                  example="you@example.org", default_from="git_email"),
        ),
        check='[ "$(git config --global user.name)" = @{git_name} ] && '
              '[ "$(git config --global user.email)" = @{git_email} ]',
        commands=(
            Cmd("command -v git >/dev/null || sudo dnf install -y git",
                "Install git if it is missing."),
            Cmd("git config --global init.defaultBranch main",
                "New repositories start on `main`."),
            Cmd("git config --global user.name @{git_name}", "Your name, or an alias."),
            Cmd("git config --global user.email @{git_email}", "Your address, or an alias."),
        ),
        undo=("git config --global --unset user.name",
              "git config --global --unset user.email"),
    ),
    Step(
        id="vscode", group="dev", title="Visual Studio Code",
        summary="Microsoft's code editor, from Microsoft's repository.",
        why="Microsoft publishes VS Code as an RPM repository, so it updates with "
            "`dnf upgrade`. Microsoft's build adds its extension marketplace and "
            "telemetry to the open-source code.",
        license="Proprietary: Microsoft Software License Terms (the build); the source "
                "is MIT",
        nonfree=True, terms_url="https://code.visualstudio.com/license",
        source_url="https://code.visualstudio.com/docs/setup/linux",
        check="rpm -q code >/dev/null 2>&1",
        commands=(
            key_check("microsoft"),
            repo_file("vscode", VSCODE_REPO, "Visual Studio Code"),
            Cmd("sudo dnf install -y code", "Install it."),
        ),
        notes=("Telemetry: File, Preferences, Settings, search 'telemetry', set it to off.",
               "VSCodium is the same editor built without Microsoft's licence and "
               "telemetry; Flathub has it as com.vscodium.codium."),
        undo=("sudo dnf remove code", "sudo rm /etc/yum.repos.d/vscode.repo"),
    ),
    Step(
        id="docker", group="dev", title="Docker Engine",
        summary="Docker's own engine, Compose and Buildx, from Docker's repository.",
        why="Rocky ships Podman, which runs most containers the same way. Some projects "
            "need Docker itself: Compose files that rely on Docker's behaviour, or tools "
            "that talk to the Docker socket. Docker publishes a repository for Enterprise "
            "Linux 10, and Docker and Podman can live side by side.",
        license="Apache-2.0 (Docker Engine, CLI, Compose, Buildx, containerd)",
        source_url="https://docs.docker.com/engine/install/rhel/",
        check="rpm -q docker-ce >/dev/null 2>&1 && systemctl is-enabled --quiet docker",
        commands=_DOCKER_COMMANDS,
        notes=(
            "Phosphor Petra Installer does not add you to the `docker` group: membership is the same "
            "as having root, without a password. Use `sudo docker`, or Docker's rootless "
            "mode (`dockerd-rootless-setuptool.sh install`, docs.docker.com/engine/security/"
            "rootless/).",
            "If dnf reports a conflict with `runc`, something installed needs runc, which "
            "containerd.io replaces. Remove that first, or use Podman.",
            "Docker adds its own firewalld zone and rules for published ports.",
        ),
        undo=(f"sudo dnf remove {DOCKER_PACKAGES}", "sudo rm /etc/yum.repos.d/docker-ce.repo",
              "Images and volumes stay in /var/lib/docker until you delete it."),
    ),
    Step(
        id="distrobox", group="dev", title="Distrobox",
        summary="Run Ubuntu, Fedora or Arch inside Rocky, for software built only for them.",
        why="Some software is only packaged for one distribution. Distrobox runs that "
            "distribution in a Podman container that shares your home folder, devices "
            "and desktop, so its apps feel native and nothing touches Rocky itself.",
        license="GPL-3.0-only", source_url="https://distrobox.it/",
        check="rpm -q distrobox >/dev/null 2>&1",
        commands=(Cmd("sudo dnf install -y distrobox podman",
                      "Install Distrobox and Podman (Distrobox comes from EPEL)."),),
        requires=("epel",),
        notes=("Try: `distrobox create -i ubuntu:24.04 -n ubuntu`, then `distrobox enter "
               "ubuntu`. `distrobox-export --app NAME` puts an app from inside it in your "
               "menu.",
               "A container shares your home folder: it is convenience, not a sandbox."),
        undo=("sudo dnf remove distrobox",),
    ),
    Step(
        id="android-tools", group="dev", title="Android tools: adb and fastboot",
        summary="Talk to a phone over USB: install apps, copy files, flash GrapheneOS.",
        why="adb and fastboot are how a computer talks to an Android phone, and nobody "
            "packages them for Enterprise Linux 10. This takes Google's newest stable "
            "release, checks it against the checksum in Google's own list, and lets you open "
            "a phone without root.",
        license="Apache-2.0 (the tools); Google's download is under the Android SDK terms",
        nonfree=True, terms_url="https://developer.android.com/studio/terms",
        source_url="https://developer.android.com/tools/releases/platform-tools",
        check="test -x ~/.local/share/android/platform-tools/adb && "
              "test -e /etc/udev/rules.d/70-petra-android.rules",
        commands=(Cmd("bash @{helper:android-tools} install",
                      "Fetch and check the tools, link them into ~/.local/bin, and add the "
                      "udev rule for phones."),),
        notes=("On the phone: turn on Developer options, then USB debugging, plug it in, run "
               "`adb devices`, and accept the question on the phone's screen.",
               "Google's checksum is a SHA-1. It shows the download is whole; what makes it "
               "Google's is the encrypted connection to dl.google.com.",
               "To update them, delete ~/.local/share/android and run this step again."),
        undo=("rm -r ~/.local/share/android ~/.local/bin/adb ~/.local/bin/fastboot",
              "sudo rm /etc/udev/rules.d/70-petra-android.rules"),
    ),
    Step(
        id="claude-code", group="dev", title="Claude Code",
        summary="Anthropic's coding assistant for the terminal, from Anthropic's dnf "
                "repository.",
        why="Anthropic publishes a signed dnf repository for RHEL, which covers "
            "Rocky. Installed from it, Claude Code updates with `dnf upgrade` and lives "
            "where every other program does, instead of in a script-managed folder.",
        license="Proprietary: Anthropic's Commercial or Consumer Terms",
        nonfree=True, terms_url="https://www.anthropic.com/legal/consumer-terms",
        source_url="https://code.claude.com/docs/en/setup",
        check="rpm -q claude-code >/dev/null 2>&1",
        commands=(
            key_check("anthropic"),
            repo_file("claude-code", CLAUDE_CODE_REPO, "Claude Code"),
            Cmd("sudo dnf install -y claude-code", "Install it."),
            Cmd("claude --version", "Check it runs."),
        ),
        notes=("Run `claude` in a project folder and sign in in the browser it opens. It "
               "needs a Pro, Max, Team, Enterprise or Console account.",
               "This is the 'stable' channel, about a week behind the newest release. For "
               "the newest: change `stable` to `latest` in /etc/yum.repos.d/claude-code.repo.",
               "Installed from dnf, it does not update itself: `sudo dnf upgrade` does."),
        undo=("sudo dnf remove claude-code", "sudo rm /etc/yum.repos.d/claude-code.repo"),
    ),
)
