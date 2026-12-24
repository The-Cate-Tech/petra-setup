<p align="center"><img src="data/petra-setup.svg" width="128" alt="Phosphor Petra Installer icon: a black floppy disk with a green CRT label reading P.I."></p>

# Phosphor Petra Installer

**Turn a fresh Rocky Linux 10 GNOME install into a computer that is ready for everything:**
video and music that play, the apps people ask for, games, drives that mount, a safety
net for bad updates. Each step shown, explained and licensed before it runs.

By Cate-Tech. Free software, GPL-3.0-or-later.

## Why it exists

Rocky Linux 10 is about as stable as a free operating system gets: ten years of security
updates and a release that does not change under you. But it is built for servers, and
a fresh install shows it: videos do not play, there is no office suite, Steam will not
install, tray apps vanish, second drives do not appear. Fixing that takes a day of forum
commands written for other versions, and a few mistakes that are hard to undo.

**Phosphor Petra Installer is a simple installer that turns a stable Rocky Linux 10 install into a
workable PC for everyday people, without them having to tinker.** They pick what they
want ("play every video format", "gaming"); it shows exactly what it will do, does it
from signed sources, and can put things back if a later update goes wrong.

**Why an installer and not a fork.** This project began as the first-login screen of a
planned Rocky-based distribution, and replaced it. The market is full of "new
distributions" that are spins of existing ones, often with careless licensing: trademarks
kept that should not be, non-free drivers and codecs shipped on images without the right
to, sources not offered. An installer avoids all of that. You stay on real Rocky, with
Rocky's own updates and support; every package comes from the publisher that signed it;
non-free and patent-encumbered software is downloaded by your own computer after you
accept its terms, so nothing is redistributed that should not be; and nothing is
rebranded. It is safer, easier to get right legally, easier to maintain, and it works on
a computer you already have. [docs/PURPOSE.md](docs/PURPOSE.md) has the full reasoning;
[docs/FEATURES.md](docs/FEATURES.md) explains every feature: what it is for, what it does
and why it is built that way.

**Where it runs:** Rocky Linux 10 and Red Hat Enterprise Linux 10 (every 10.x release) with
GNOME, on x86_64. Those are the only targets. On anything else it opens, explains itself and
changes nothing. AlmaLinux and other relatives on the same platform are let through with a
note that nobody has tested them.

![Phosphor Petra Installer showing the NVIDIA driver step: why it exists, the exact commands, and what to know](docs/screenshots/step.png)

## What it does

Seventy-eight steps in fourteen groups, in the order they should run. Pick a starting
point (Everyday desktop, Gaming, Privacy, Developer, Home media server, Creator, Everything
Phosphor), add or remove anything, press Run.

| Group | Steps |
|---|---|
| Start here | name the computer, update, keep three kernels |
| Software sources | EPEL and CRB, RPM Fusion free / nonfree / tainted, ELRepo, Flathub, Snap |
| Storage | see drives, mount a drive, stop mounting one, format, combine drives into a pool, take a pool apart, grow the system volume, take room from `/home` for `/` |
| Restore points | daily copies of the system on another drive, like Timeshift; one before every run; a whole system back, even onto a new drive |
| Graphics | NVIDIA driver from NVIDIA, or ELRepo's signed one for Secure Boot; hardware video decoding on NVIDIA and Intel; ROCm for AI on AMD |
| Codecs and media | every common audio and video format, DVDs, VLC |
| Desktop comfort | tray icons, GNOME Tweaks with minimise/maximise, archives (7z, RAR), AppImages and Gear Lever, never suspend |
| Apps | Flatseal, Proton VPN / Pass / Mail / Bridge, Lumo, the Claude app, and one step that updates the apps dnf cannot |
| Phosphor suite | Cate-Tech's signed repository, and from it Doc-Docs, Files, Terminal, Convert, Date, Calculator, Mic, React, Network and Lin2Win; Phosphor itself |
| Browsers | LibreWolf, Brave, Google Chrome |
| Developer tools | git identity, VS Code, Docker Engine, Distrobox, Android's adb and fastboot, Claude Code |
| Network | Tailscale, a fixed address on your home network |
| Gaming | Steam, the NVIDIA libraries for Flatpak, controllers, Xbox pads over Bluetooth and by cable, ProtonPlus, MangoHud and gamescope, Heroic |
| Media server | Jellyfin (an RPM with its own user) with a read-only library, started at boot, open to your home network only |

Every step lists, before you run it:

- **why it exists**, in plain words, and what was learned the hard way;
- **its licence**, and for software that is not free software or is patent-encumbered,
  the terms, which you must accept first;
- **the exact commands**, each with a line saying what it does;
- **how to undo it**.

The full list, generated from the program itself: [docs/STEPS.md](docs/STEPS.md).

## How it keeps you safe

- **Nothing runs unseen.** Every command is on screen first and, by default, waits for
  you. Preview walks a whole plan without running any of it.
- **Your drive is never erased.** The drive the system runs from is never offered by any
  step that erases. Erasing needs a typed word, a last look naming each drive by model
  and serial number, and the drive is checked again the moment before.
  [docs/STORAGE.md](docs/STORAGE.md)
- **Restore points.** Once set up, one is taken every day and before every run, and
  single files or the whole system can be put back, even onto a replacement drive.
  [docs/RESTORE-POINTS.md](docs/RESTORE-POINTS.md)
- **Every repository key is checked** against a fingerprint recorded in the program; a
  download with any unexpected key is refused. Nothing ever turns signature checking off.
- **Check everything**, on the first page or `petra-setup verify`: after a restart, or months
  later, it checks each finished step again and whether the next start will go well.
- **No telemetry**, no update check, no network traffic of its own.

![The Storage group: formatting a drive needs the word ERASE, and the system drive is never listed](docs/screenshots/storage.png)

## Get it

**With dnf or GNOME Software (the way to go).** It is in Cate-Tech's signed Phosphor
repository. One command adds the repository, for good:

```bash
sudo dnf install https://the-cate-tech.github.io/phosphor-packages/phosphor-repo.rpm
```

Then open **Software** and search for "phosphor", or:

```bash
sudo dnf install phosphor-petra-installer
```

If neither finds it yet, the newest version is still waiting to be signed; the same RPM is in this
project's `rpm-0.4.0` branch.

It updates with the rest of the system. The first time, dnf shows the repository's signing key;
answer `y` if the fingerprint is `C3D7 92DC E6E6 6F95 487A 5D27 BC3F 4AFE A53D 7305`.

If you used the AppImage or the tarball before, take that copy out first, or its menu entry
hides the new one: `petra-setup app-menu remove` from the AppImage, or
`./install.sh --uninstall` from the tarball.

**Other ways**, from the [Releases page](https://github.com/The-Cate-Tech/petra-setup/releases).
Check a download against `SHA256SUMS` first. None of them updates itself.

| File | For |
|---|---|
| RPM | the same package, without the repository |
| AppImage | trying it without installing anything |
| Flatpak | people who want everything as a Flatpak. **Its sandbox protects nothing**: a program that sets up the computer has to run outside it |
| Tarball | reading the source, or text mode only |

There are two editions as an AppImage and a tarball: the whole program, and **Add-ons**, only the
steps whose software is not free software or is patent-encumbered
([docs/EDITIONS.md](docs/EDITIONS.md)). The RPM and the Flatpak are the whole program.

**AppImage**: one file, nothing to install. The newest one is always at the same link:

```bash
cd ~/Downloads
curl -LO https://github.com/The-Cate-Tech/petra-setup/releases/latest/download/Petra-Setup-x86_64.AppImage
curl -LO https://github.com/The-Cate-Tech/petra-setup/releases/latest/download/SHA256SUMS
sha256sum -c SHA256SUMS --ignore-missing
chmod +x Petra-Setup-x86_64.AppImage
./Petra-Setup-x86_64.AppImage
```

Rocky 10 has no FUSE 2, which an AppImage needs to open by double-click. The first time,
run it with `--appimage-extract-and-run`, or `sudo dnf install fuse-libs`; its own
"AppImage support" step sets that up for good.

**Its icon in the app menu and the dock**: on the first page press **Add to the app
menu** (or run `./Petra-Setup-x86_64.AppImage app-menu`). That writes a menu entry and the
icon, for your user only, under `~/.local/share`; **More → Remove Phosphor Petra Installer from the
app menu** (or `app-menu remove`) takes them away. If you move the AppImage, start it
once from the new place and the entry follows it. Gear Lever, if you use it, does the
same job its own way.

**Tarball**: installs for your user only, never system-wide.

```bash
tar xf petra-setup-VERSION.tar.gz && cd petra-setup-VERSION
./install.sh              # window and text mode; fetches PySide6 from PyPI
./install.sh --cli-only   # text mode only, nothing downloaded
./install.sh --uninstall
```

**From source**: `python3 -m petra_setup` (Python 3.11+; PySide6 for the window).

## Use it

Open it, read the first page (what was found on this computer), pick a starting point or
tick steps, and press **Run**. A step that is already done is skipped, so running again
after a restart carries on where it left off.

![The run pane: each command shown before it runs](docs/screenshots/preview.png)

Without a display, or with `--cli`, it is a text guide that asks one group at a time.
Everything else is a command:

```bash
petra-setup list                               # every step and its state
petra-setup show codecs                        # one step in full
petra-setup presets                            # the starting points
petra-setup run --preset everyday              # a starting point, asked step by step
petra-setup run --dry-run nvidia-driver        # see it without running it
petra-setup script epel codecs > setup.sh      # keep it as a script
petra-setup run --profile lab.toml --set hostname.hostname=node3
petra-setup verify                             # did everything hold?
petra-setup restore-points                     # list them
```

Run it as your own user, not root: it asks for your password (through its own password
box) only for the commands that need it, and never sees or keeps it.

## What it will not do

- Run in the live installer session, as root, or on anything but Rocky Linux 10 or
  RHEL 10 (and their direct relatives) on x86_64. It still opens there and explains everything.
- Erase the drive the system runs from, or anything mounted or in use.
- Add another drive to the system volume, or shrink `/home` while you are logged in.
- Accept anyone's terms for you, or save that you did.
- Touch any drive from inside a container, where the computer's real drives can look
  unused.

## Contributing and reporting

New steps and corrections are welcome: read [CONTRIBUTING.md](CONTRIBUTING.md) first (a
step is data, and every rule is tested). Report a step that misbehaved with the issue
template; report anything security-related privately, as [SECURITY.md](SECURITY.md)
explains.

## Documentation

| | |
|---|---|
| [PURPOSE.md](docs/PURPOSE.md) | why this exists, why an installer and not a fork, which systems |
| [FEATURES.md](docs/FEATURES.md) | every feature: what it is for, what it does, why it is built that way |
| [STEPS.md](docs/STEPS.md) | every step: why, licence, commands, notes, undo |
| [DECISIONS.md](docs/DECISIONS.md) | every decision, numbered, with the reasons |
| [STORAGE.md](docs/STORAGE.md) | formatting, mounting, pools, growing `/`, taking room from `/home`, and recovering from a bad fstab |
| [RESTORE-POINTS.md](docs/RESTORE-POINTS.md) | how restore points work and how to go back, onto the same drive or a new one |
| [EDITIONS.md](docs/EDITIONS.md) | the two editions, and non-free versus patent-encumbered |
| [LICENSING.md](docs/LICENSING.md) | how the licences fit together |
| [FIRST-LOGIN.md](docs/FIRST-LOGIN.md) | opening it at each person's first login, profiles for several machines |
| [TESTING.md](docs/TESTING.md) | exactly what was tested, where, and what was not |
| [ROADMAP.md](docs/ROADMAP.md) | what's next: real-hardware runs, the rest of the suite, Rocky 11 |
| [THIRD-PARTY.md](THIRD-PARTY.md) | everything it installs or bundles, and every key fingerprint |

## Not affiliated

Rocky Linux is a trademark of the Rocky Enterprise Software Foundation. Phosphor Petra Installer is
not made, endorsed or supported by it, or by Red Hat, Fedora, RPM Fusion, ELRepo,
Anthropic, Google, Microsoft, Docker, Brave, NVIDIA, Valve, Proton, Tailscale, The
Document Foundation or any other project named here. See [TRADEMARKS.md](TRADEMARKS.md).
