# The two editions

The AppImage and the tarball are built twice from the same source. The RPM and the Flatpak are
the whole program.

| | **Phosphor Petra Installer** (`full`) | **Phosphor Petra Installer: Add-ons** (`addons`) |
|---|---|---|
| Who it is for | Anyone setting up Rocky Linux 10 or RHEL 10 as a desktop | Anyone who wants exactly the parts that go beyond free software, kept apart |
| Steps | Every step | The 15 steps that need terms accepted, and what they need first (24 in all) |
| File names | `Petra-Setup-…`, `petra-setup-…` | `Petra-Setup-Add-ons-…`, `petra-setup-addons-…` |

## What is in Add-ons

The rule, in `catalog.for_edition()`: every step marked `nonfree` or `encumbered`, then
everything those steps need first, then any step that opted in with
`also_in=("addons",)`. A test (`test_addons_edition_is_terms_steps_plus_what_they_need`)
pins the list, so it never changes by accident.

| Step | Why it is there |
|---|---|
| Update everything | opted in: a driver should be built for the kernel you will keep |
| EPEL and CRB | needed by RPM Fusion and by the NVIDIA driver (DKMS) |
| RPM Fusion free, nonfree, tainted | where the codecs, DVD support, unrar and Intel's driver come from |
| ELRepo | where the Secure Boot-ready NVIDIA driver comes from |
| Flathub, for your user | Steam and the NVIDIA runtime come from Flathub |
| What drivers need to build | kernel headers, DKMS, compiler |
| **NVIDIA driver** | non-free |
| **NVIDIA driver, Secure Boot-ready (ELRepo)** | non-free |
| **Video decoding on Intel** | patents |
| **Every common audio and video format** | patents |
| **Play DVDs you own** | patents, and DVD copy-protection law |
| **VLC media player** (with its freeworld plugins) | patents |
| **RAR archives, every version** | non-free |
| AppImage support | opted in: the Claude app's helper and AppImages generally |
| **Claude** (desktop app) | non-free |
| **Google Chrome** | non-free |
| **Visual Studio Code** | non-free |
| **Android tools** (adb, fastboot) | non-free: Google's download is under its SDK terms |
| **Claude Code** | non-free |
| **Steam** | non-free |
| **NVIDIA libraries for Flatpak apps** | non-free |
| **Jellyfin server** | patents: its FFmpeg decodes the same formats |

The free steps are prerequisites; each is skipped when it is already in place.
No step that erases data is in Add-ons.

## Non-free and patent-encumbered

Two different things, both asked about before anything runs:

- **Non-free**: the software is not under a free software licence. You may use it on the
  publisher's terms, which you are shown and must accept.
- **Patent-encumbered**: the software *is* free software (GPL, LGPL, MIT), but it
  implements formats covered by patents in some countries (H.264, HEVC, AAC), or, for
  DVDs, gets around copy protection that some laws forbid getting around. Whether that
  matters depends on where you live, and the decision is yours.

Free clients for commercial services (Proton's apps, Lumo, Tailscale, Brave) are free
software and are in the full edition only.

## Why keep them apart at all

Most people want everything and should use the full edition. The split is for:

- an administrator who gives the free edition to everyone and the add-ons only to people
  who ask;
- a school, office or country whose rules distinguish free software from the rest;
- anyone who wants to see, in one list, exactly what on their computer is not free
  software or may be restricted where they live.

Both editions are themselves free software (GPL-3.0-or-later). Neither contains any of
the software it installs; each step downloads from the publisher. See
[LICENSING.md](LICENSING.md).

## How an edition is fixed

`scripts/build-release.sh` writes one line, `BUILT = "full"` or `BUILT = "addons"`, into
`petra_setup/edition.py` of each copy. A built copy ignores the environment, so a file
named `…-Add-ons-…` always is that edition.

In a source checkout `BUILT` is empty, and you can try the other edition:

```bash
PETRA_SETUP_EDITION=addons PETRA_SETUP_DEMO=1 python3 -m petra_setup
```
