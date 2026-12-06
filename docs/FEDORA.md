# Petra Setup on Fedora

Petra Setup is written for **Rocky Linux 10** and the other Enterprise Linux 10 systems
(AlmaLinux, RHEL 10). That stays the focus. Fedora support started after 0.2.0, in
parallel, for the parts that carry over without guesswork. This page says exactly how
far it goes.

## How it works

Every step says which systems it is written and tested for. On Fedora:

- **A step written for Fedora too** runs as it does on Rocky, or with its own Fedora
  commands where they differ (they are shown in the window, the text mode, exported
  scripts and [STEPS.md](STEPS.md), under "On Fedora, instead").
- **A step written for Rocky only** is shown as not applicable, with the reason: "Not
  for Fedora yet". Nothing is guessed: a step is marked for Fedora only once it has run
  there.
- **EPEL** (and CRB with it) only brings to Enterprise Linux what Fedora already has, so
  on Fedora it is "not applicable" and steps that need it on Rocky simply do not.
- The window shows a note at the top saying Fedora support is partial.

Rocky is detected by `PLATFORM_ID="platform:el10"` in `/etc/os-release`, Fedora by
`ID=fedora`. Anything else can still read every step and export a script, but runs
nothing.

## Written for Fedora too (45 steps)

| Group | Steps |
|---|---|
| Start here | Name this computer, Update everything, Keep at most three kernels (dnf 5 form) |
| Software sources | Flathub |
| Storage | See your drives, Mount a drive, Stop mounting a drive, Format a drive |
| Graphics | What drivers need to build |
| Desktop comfort | Tray icons, GNOME Tweaks and Extensions, Archives, AppImage support, Gear Lever, Never suspend |
| Apps | Flatseal, LibreOffice, Proton VPN, Pass, Mail, Mail Bridge, Lumo, Claude, Phosphor |
| Browsers | LibreWolf, Brave, Google Chrome |
| Developer tools | git identity, VS Code, Docker Engine (Fedora repository), Distrobox, Claude Code |
| Network | Tailscale (Fedora repository), Fixed address |
| Gaming | Steam, Controller access, Xbox over Bluetooth (xpadneo), Xbox over USB, ProtonPlus, MangoHud and gamescope, Heroic |
| Media server | Jellyfin, its library, at boot, through the firewall |

"Xbox controllers over USB" is listed so that Fedora shows the right reason: Fedora's
kernel has its own `xpad`, so the step is not needed there.

## Not on Fedora yet, and why

| Steps | What Fedora needs instead |
|---|---|
| RPM Fusion free, nonfree, tainted; codecs; DVD; VLC; RAR; Intel video | RPM Fusion's **Fedora** release packages, signed with a key per Fedora release. Petra Setup pins every key's fingerprint, so each Fedora release's keys have to be recorded and checked first. Codecs on Fedora also start with `dnf swap ffmpeg-free ffmpeg`. |
| NVIDIA (both routes), NVIDIA video and Flatpak libraries | On Fedora the usual route is RPM Fusion's `akmod-nvidia`, signed for Secure Boot with a key made on the computer. A different design, after RPM Fusion. |
| Restore points | Fedora's default is Btrfs with `/` and `/home` as subvolumes; the copy itself works the same way, but the whole-system restore from a live USB has not been written or tried for that layout. |
| Storage pools, growing `/`, taking room from `/home` | Fedora Workstation uses Btrfs, not LVM. These are LVM steps; on Btrfs, adding a drive to a filesystem or resizing a subvolume is a different job. |
| ELRepo, Snap | ELRepo builds for Enterprise Linux kernels only. Snap: not yet tried on Fedora. |

## How it was tested

In a privileged `fedora:latest` container (**Fedora 45**, dnf 5.4.6, kernel packages
7.3.7), as an ordinary user with sudo, on 2026-12-06, through `petra-setup run --yes
--accept-terms`:

| Steps | Result |
|---|---|
| kernel-cap | dnf 5's `config-manager setopt` wrote the limit; the step then counts as done |
| flathub, drive-tools, archives, appimage-support, flatseal, git-identity | ran; every package came from Fedora's own repositories |
| librewolf, brave, chrome, vscode, claude-code | key checked against the pinned fingerprint, repository written, installed; `claude --version` runs |
| docker, tailscale | Fedora's key files hold the same pinned keys (checked); Fedora repository written; installed; stopped at `systemctl`, as expected without systemd |
| distrobox, steam-devices | installed from Fedora; steam-devices stopped at `udevadm`, as expected without udev |
| claude-desktop | Anthropic's chain verified; 18.35363.2 unpacked under /opt; every library resolved from Fedora's packages |
| phosphor | AppImage downloaded and matched its checksums |
| build-tools | `kernel-devel-matched`, `dkms`, `gcc` for kernel 7.3.7 |
| xpadneo | the pinned commit built against Fedora 45's kernel 7.3.7 |

Fedora 45's kernel has `CONFIG_JOYSTICK_XPAD=m`, so the wired Xbox step is not offered.

Not tried on Fedora: anything that needs a desktop session (tray icons, Tweaks, never
suspend), systemd (services, Jellyfin at boot), real drives, a GPU, the window itself.
`tests/test_engine.py` and `tests/test_catalog.py` check the platform rules on every
change.

## What comes next

1. RPM Fusion for Fedora, with each release's key fingerprints recorded, then codecs,
   DVD, VLC and RAR on top of it.
2. NVIDIA through RPM Fusion's `akmod-nvidia`, with its own Secure Boot key enrolled the
   way the ELRepo route does it (D-80).
3. Restore points on Btrfs: the copy, and a whole-system restore for Fedora's layout.
4. A Fedora Workstation VM run of the window and the desktop steps.
