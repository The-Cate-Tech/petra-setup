# How the licensing fits together

Three separate things, with three separate answers.

## 1. Petra Setup's own code: GPL-3.0-or-later

Copyright (C) 2026 Dennis Godowsky, personally. Every source file carries
`SPDX-License-Identifier: GPL-3.0-or-later`. The full text is in [LICENSE](../LICENSE).

GPL-3.0-or-later was chosen to match Phosphor: anyone may use,
study, change and share it, and changed versions that are distributed must stay free.
The window uses Qt for Python under the LGPL-3.0, which is compatible with that: Qt
stays a separate, replaceable library.

Scripts that Petra Setup *writes for you* (More → "Save as a script", or
`petra-setup script`) carry a GPL-3.0-or-later line because they reproduce the catalog's
text and, where used, the helper scripts in `petra_setup/helpers/` (`petra-disk`,
`petra-restore-point`, `claude-desktop.sh`), which are part of Petra Setup and under the
same licence. Use and change them freely under those terms.

## 2. The names: not licensed by the GPL

See [TRADEMARKS.md](../TRADEMARKS.md). Changed versions take a new name.

## 3. The software Petra Setup installs: each under its own licence

This is the part people get wrong, so plainly:

- Petra Setup **contains none of it**. Not in the repository, the tarballs or the
  AppImages. What an AppImage does bundle (Python and Qt) is listed inside it, in
  `usr/share/doc/petra-setup/BUNDLED.txt`.
- A step **downloads from the publisher** when a person runs it: Rocky's and EPEL's
  repositories, RPM Fusion, NVIDIA, Google, Microsoft, Brave, Docker, Anthropic,
  Tailscale, Flathub and so on.
- The **publisher's licence applies to the person**, not the GPL. Installing NVIDIA's
  driver with a GPL tool does not make the driver GPL, and does not make the tool
  non-free. `dnf` is GPL and installs proprietary packages every day on the same basis.
- For software that is **not free software**, Petra Setup shows the licence, links the
  terms, and requires an explicit yes (a tick in the window, typing `accept` in the
  terminal, or `--accept-terms` for an unattended run). It never accepts for anyone, and
  a saved profile never records acceptance.
- For **patent-encumbered free software** (full FFmpeg, GStreamer's "bad" and "ugly"
  plugins, VLC's freeworld plugins, Intel's media driver) and for **libdvdcss**, the same
  yes is required, with different words: the licence is free, but patents (in some
  countries) or anti-circumvention law (the DMCA in the United States, for libdvdcss)
  may restrict use. Whether they apply depends on where the person lives; the decision
  is the person's. RPM Fusion's own explanation is linked from each step.
- The **Claude app** is installed by unpacking Anthropic's own signed Debian package.
  Nothing of Anthropic's is redistributed: the person's computer downloads it from
  Anthropic, under Anthropic's terms, which are shown first.

Every step's licence is in [THIRD-PARTY.md](../THIRD-PARTY.md) and on the step itself.

## Handing Petra Setup to others

Giving someone a copy of Petra Setup (either edition) is giving them GPL software, which
is fine. Giving them a disk image or a machine with the *installed* non-free software is
a different question, governed by each publisher's terms (NVIDIA's and Valve's restrict
redistribution, for example). Petra Setup's way around that is the one it uses itself:
each person's computer fetches the software from the publisher, after that person
accepts the terms. [FIRST-LOGIN.md](FIRST-LOGIN.md) shows how to set that up for several
people.

The Add-ons edition exists to make the line between free and not-free (or
patent-restricted) easy to see and to hold. See [EDITIONS.md](EDITIONS.md).

This document is an explanation, not legal advice. For a real question about what you
may distribute, ask a lawyer who works with software licences.
