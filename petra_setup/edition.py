# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Which edition this copy is. The build scripts rewrite the one line below.

  full     every step.
  addons   only the steps whose software is not free, or is free but patent-encumbered
           (codecs, DVD playback), plus what those steps need first. For someone who
           wants a clear, separate list of exactly what goes beyond free software, or
           who hands the free edition to others and the add-ons only to those who ask
           (docs/EDITIONS.md).

In a source checkout, PETRA_SETUP_EDITION=addons tries the other one out. A built copy
ignores that, so a release always is what its file name says.
"""

from __future__ import annotations

import os

BUILT = ""  # written by scripts/build-release.sh: "full" or "addons"

NAMES = {
    "full": "Phosphor Petra Installer",
    "addons": "Phosphor Petra Installer: Add-ons",
}


def current() -> str:
    if BUILT in NAMES:
        return BUILT
    want = os.environ.get("PETRA_SETUP_EDITION", "full").strip().lower()
    return want if want in NAMES else "full"


def name(edition: str | None = None) -> str:
    return NAMES[edition or current()]
