# Third-party software

Petra Setup touches other people's software in three different ways. They are kept apart
here because the licence consequences are different.

## 1. What Petra Setup is built from

| Part | Licence | Where it is |
|---|---|---|
| Petra Setup itself | GPL-3.0-or-later | this repository |
| Python standard library | PSF-2.0 | used by every form of Petra Setup |
| Qt for Python (PySide6) and Qt 6 | LGPL-3.0-only (Qt also offers GPL and commercial terms) | the window only; not needed by the text mode |
| The Modern colour set | from Phosphor, GPL-3.0-or-later, same author | `petra_setup/theme.py` |
| Helper scripts (`petra_setup/helpers/`: drives, restore points, repositories, Proton, Claude, Jellyfin, Android) | GPL-3.0-or-later, part of Petra Setup | `petra_setup/helpers/` |

The text mode imports nothing outside Python's standard library.

## 2. What the packages bundle

The tarball bundles nothing: `install.sh` fetches PySide6 from PyPI onto your machine.
The RPM and the Flatpak carry the last two Qt rows below and use the system's own Python; the
AppImage carries all of it. Everything is unmodified:

| Bundled | Licence | Source |
|---|---|---|
| CPython 3.12 (python-build-standalone build) | PSF-2.0; the build also carries OpenSSL (Apache-2.0), SQLite (public domain), zlib, libffi (MIT), bzip2, xz, ncurses, readline (GPL-3.0) and others, each under its own licence | <https://www.python.org/downloads/source/>, <https://github.com/astral-sh/python-build-standalone> |
| PySide6-Essentials, shiboken6 | LGPL-3.0-only | <https://code.qt.io/cgit/pyside/pyside-setup.git/> |
| Qt 6 libraries inside PySide6 | LGPL-3.0-only | <https://download.qt.io/official_releases/qt/> |
| pip, and whatever pip installed with it | MIT | <https://github.com/pypa/pip> |

The RPM and the Flatpak hold Qt and PySide6 6.12.1, pinned by hash in
`packaging/bundle-requirements.txt`, with the notices of every third-party part inside Qt
(`licenses/qt/`) and a list of where each source is (`SOURCES.txt`).

The exact versions in a given AppImage are listed inside it, in
`usr/share/doc/petra-setup/BUNDLED.txt` (`./Petra-Setup-….AppImage --appimage-extract`
unpacks it).

**LGPL notice.** Qt and PySide6 are used as separate shared libraries and are not
modified. You may replace them: unpack the AppImage, swap the files under
`usr/python/lib/python3.12/site-packages/PySide6`, and run `AppRun`; with the RPM, swap them in
`/usr/lib64/phosphor-petra-installer/PySide6`; or use the tarball,
which uses whatever PySide6 you install. The LGPL-3.0 and GPL-3.0 texts are in
[LICENSE](LICENSE) (GPL) and at <https://www.gnu.org/licenses/lgpl-3.0.html>.

The build script removes Qt modules a widgets-only program never loads (Quick, QML, PDF,
SQL and so on). Removing files is the only change; none is edited.

## 3. What Petra Setup installs, but does not contain

None of the following is in this repository or in any package made from it. A step
downloads it from its publisher onto your machine, when you run that step, under the
publisher's licence. Licences are as each project states them on 2026-12-23; the
project's own page is the authority, and each step links to it.

### Not free software (in the Add-ons edition)

| Step | Software | Terms | Fetched from |
|---|---|---|---|
| NVIDIA driver | NVIDIA driver, user-space libraries | NVIDIA Software License: <https://www.nvidia.com/en-us/drivers/nvidia-license/>. The kernel modules (`nvidia-open`) are dual MIT/GPL-2.0 | NVIDIA's repository for Enterprise Linux 10 |
| NVIDIA driver, Secure Boot-ready (ELRepo) | the same driver and libraries, packaged and signed by ELRepo | NVIDIA Software License; kernel modules MIT/GPL-2.0 | ELRepo |
| NVIDIA libraries for Flatpak apps | the same libraries, as a Flatpak runtime extension | NVIDIA Software License | Flathub |
| RAR archives, every version | RARLAB `unrar` | unRAR licence: <https://www.rarlab.com/license.htm> | RPM Fusion nonfree |
| Claude | Anthropic's Claude desktop app (bundles Electron, MIT) | Anthropic's terms: <https://www.anthropic.com/legal/consumer-terms> | Anthropic's signed Debian repository |
| Google Chrome | Google Chrome | <https://www.google.com/chrome/terms/> | Google's RPM repository |
| Visual Studio Code | Microsoft's build of VS Code | <https://code.visualstudio.com/license> (the source is MIT) | Microsoft's RPM repository |
| Claude Code | Claude Code | Anthropic's terms | Anthropic's dnf repository |
| Android tools | Google's platform-tools: adb, fastboot (the tools' source is Apache-2.0) | Android SDK terms: <https://developer.android.com/studio/terms> | dl.google.com |
| Steam | Steam client | <https://store.steampowered.com/subscriber_agreement/> | Flathub |

### Free software with patent or legal restrictions in some countries (in the Add-ons edition)

| Step | Software | Licence | Why it asks first |
|---|---|---|---|
| Every common audio and video format | FFmpeg (full), GStreamer bad-freeworld, ugly and libav plugins, LAME | GPL-2.0-or-later, LGPL-2.1-or-later | H.264, HEVC, AAC and other patented formats |
| Play DVDs you own | libdvdcss, libdvdread, libdvdnav | GPL-2.0-or-later | circumvents CSS; the DMCA and similar laws |
| VLC media player | VLC (EPEL), vlc-plugins-freeworld (RPM Fusion) | GPL-2.0-or-later, LGPL-2.1-or-later | patented formats |
| Video decoding on Intel | Intel media driver | MIT, BSD-3-Clause | patented formats |
| Jellyfin server | Jellyfin (GPL-2.0-only), with the full FFmpeg | GPL-2.0-only, GPL-2.0-or-later | its FFmpeg decodes patented formats |

Petra Setup asks you to accept before it runs any step in these two tables. It never
accepts for you, and a saved profile never records acceptance.

### Free software

| Step | Software | Licence |
|---|---|---|
| EPEL and CRB, RPM Fusion free/nonfree/tainted, ELRepo | repository definitions; packages each under their own licence | various |
| Flathub | Flatpak (LGPL-2.1-or-later); Flathub is a catalogue of free and non-free apps | as shown |
| Snap | snapd | GPL-3.0-only. The Snap Store is a service run by Canonical; its server is not open source |
| What drivers need to build | kernel headers, DKMS, git (GPL-2.0); gcc, make (GPL-3.0-or-later) | as shown |
| Video decoding on NVIDIA | libva-nvidia-driver | MIT |
| Tray icons | AppIndicator GNOME Shell extension | GPL-2.0-or-later |
| GNOME Tweaks and Extensions | GNOME Tweaks (GPL-3.0-or-later), Extensions (GPL-2.0-or-later) | as shown |
| Archives | 7-Zip (LGPL-2.1-or-later with parts BSD), unrar-free, lzip, cabextract (GPL) | as shown |
| AppImage support | FUSE 2 library | LGPL-2.1-or-later |
| Gear Lever | Gear Lever | GPL-3.0-or-later |
| Flatseal | Flatseal | GPL-3.0-or-later |
| Proton VPN, Pass, Mail, Bridge, Lumo | Proton's client apps | GPL-3.0. The services behind them are Proton's hosted services, some paid |
| The Phosphor suite | the Phosphor repository and Cate-Tech's apps | GPL-3.0-or-later. Doc-Docs carries LibreOffice's engine (MPL-2.0) |
| AMD card for AI and compute | ROCm's HIP runtime, rocminfo, rocm-smi (EPEL) | MIT, NCSA |
| LibreWolf | LibreWolf | MPL-2.0 |
| Brave | Brave browser | MPL-2.0; Brave's optional services have their own terms |
| Docker Engine | Docker CE, CLI, containerd, Buildx, Compose | Apache-2.0 |
| Distrobox | Distrobox, Podman | GPL-3.0-only, Apache-2.0 |
| Tailscale | Tailscale client | BSD-3-Clause. Its coordination service is hosted and not open source |
| Controller access for Steam | Valve's `steam-devices` udev rules (EPEL) | MIT |
| Xbox controllers over Bluetooth | xpadneo | GPL-3.0 |
| Xbox controllers over USB (wired) | xpad (paroj/xpad, the kernel's driver kept out of tree) | GPL-2.0-or-later |
| ProtonPlus | ProtonPlus | GPL-3.0 |
| MangoHud and gamescope | MangoHud (MIT), gamescope (BSD-2-Clause) | as shown |
| Heroic Games Launcher | Heroic | GPL-3.0 |
| See your drives clearly | GNOME Disks, smartmontools | GPL-2.0-or-later |
| Mount a drive (NTFS) | ntfs-3g | GPL-2.0-or-later |
| Format a drive (exFAT) | exfatprogs | GPL-2.0-or-later |

The remaining steps install nothing: they change a setting or use tools Rocky already has
(systemd, NetworkManager, firewalld, util-linux, parted, LVM, rsync, GNOME settings, dnf,
git).

A free client for a hosted service is still free software, which is why Proton's,
Tailscale's and Brave's clients are in this table.

### Pinned sources

| What | Pinned to | Why that commit |
|---|---|---|
| `atar-axis/xpadneo` | `56b538d951300bf804f6631738603c5eb14c04f0` | built and loaded on kernel 6.12.0-211.74.1.el10_2 |
| `paroj/xpad` | `574ae4ee61f5b460eec5238c874228f4d55211f4` | read in full; built with DKMS on kernel 6.12.0-264.22.1.el10_3 with one guarded `#if` change and rumble and the player light turned on (D-79) |

Valve's `steam-devices` rules were pinned to `22ec85e5…` in 0.1; EPEL now packages them
at that same commit, so the step installs EPEL's package.

### Signing keys

Each key below is checked against this fingerprint before it is trusted, and a download
that holds any other key is refused (`stepkit.KEYS`). Recorded on 2026-12-06 from the key
itself; "compared with" is the independent place the same fingerprint was found.

| Source | Fingerprint | Compared with |
|---|---|---|
| EPEL 10 | `7D8D 15CB FC4E 6268 8591 FB26 33D9 8517 E37E D158` | <https://fedoraproject.org/security/> |
| RPM Fusion free, EL 10 | `5FC4 AE73 FC2B 08B9 DFE7 EB99 0C84 89D8 DB85 DDD7` | <https://rpmfusion.org/keys> |
| RPM Fusion nonfree, EL 10 | `06DE E60A C32C 1F08 1BD5 47DB F447 105D 1BC7 B804` | <https://rpmfusion.org/keys> |
| ELRepo (v2) | `B8A7 5587 4DA2 40C9 DAC4 E715 5160 0989 EAA3 1D4A` | <https://elrepo.org/> |
| NVIDIA, Enterprise Linux 10 | `327F C5D7 6A76 DC20 99AE F71F 7ABC 4241 CDF6 BA43` | dnf's own import prompt on Rocky 10.2, 2026-11-14 |
| LibreWolf | `662E 3CDD 6FE3 2900 2D0C A5BB 4033 9DD8 2B12 EF16` | <https://librewolf.net/installation/rhel/> |
| Tailscale | `2596 A99E AAB3 3821 893C 0A79 458C A832 957F 5868` | key ID only, on Tailscale's package site: a weaker second source |
| Brave (release) | `DBF1 A116 C220 B8C7 164F 9823 0686 B784 2003 8257` | <https://brave.com/signing-keys/> |
| Brave (two more keys in the same file) | `47D3 2A74 E9A9 E013 A4B4 926C 68D5 13D3 6A73 CD96`, `B2A3 DCA3 50E6 7256 740D F904 DE4E C67B E4B0 DCA0` | none: present in Brave's own key file only |
| Google | `EB4C 1BFD 4F04 2F6D DDCC EC91 7721 F63B D38B 4796` | <https://www.google.com/linuxrepositories/> |
| Microsoft (VS Code) | `BC52 8686 B50D 79E3 39D3 721C EB3E 94AD BE12 29CF` | <https://learn.microsoft.com/linux/packages> |
| Docker | `060A 61C5 1B55 8A7F 742B 77AA C52F EB6B 621E 9F35` | <https://docs.docker.com/engine/install/rhel/> |
| Phosphor repository (Cate-Tech) | `C3D7 92DC E6E6 6F95 487A 5D27 BC3F 4AFE A53D 7305` | `KEY-FINGERPRINT` in <https://github.com/The-Cate-Tech/phosphor-packages>, 2026-12-23 |
| Proton Mail Bridge (in `helpers/petra-fetch`) | `D51E 64D3 E63E DC3E EF78 64CE E2C7 5D68 E623 4B07` | none: from proton.me only, 2026-12-23 |
| Anthropic (Claude Code, Claude app) | `31DD DE24 DDFA B679 F42D 7BD2 BAA9 29FF 1A7E CACE` | <https://code.claude.com/docs/en/setup> |

**ELRepo's Secure Boot certificate**, which the ELRepo NVIDIA step asks the firmware to
trust, is checked by its SHA-256 before use:
`8614be58462864707824d63818f07c4d2007572aeca877faf3d92275c1440b89`
(`/etc/pki/elrepo/SECURE-BOOT-KEY-elrepo.org.der`, installed by `elrepo-release`).

**DKMS's own signing key** (`/var/lib/dkms/mok.pub`) is made on the computer by DKMS the
first time it builds a module; it is not fetched from anywhere. The xpadneo and wired
Xbox steps ask the firmware to trust it when Secure Boot is on, so the modules DKMS signs
with it load (D-80).

Microsoft also has a 2025 key (`AA86 F75E …`) for repositories created after April 2025.
VS Code's repository is older and is signed with the key above; installing from it with
signature checking on was tested on 2026-12-06.

The first twelve checks were run for real against the live keys on Rocky Linux 10.3 on
2026-12-06, the last two on 2026-12-23, and a made-up key, alone and hidden beside EPEL's, was refused.
