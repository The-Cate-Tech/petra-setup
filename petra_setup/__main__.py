# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""petra-setup: with no command it opens the window, or the guided text mode when there
is no display (over SSH, on a server)."""

from __future__ import annotations

import argparse
import os
import sys

from . import CREDIT, __version__, edition

EPILOG = """\
commands:
  (none)            the window; without a display, the guided text mode
  guide             guided text mode: every group, one prompt at a time
  list              every step and the state it is in
  show [STEP...]    a step in full: why, licence, the exact commands, what to know
  run STEP...       run steps, and whatever they need first
  script STEP...    print the same thing as a bash script, to read or keep
  check             what was detected about this computer
  verify            after setup, or any time: did everything hold? Changes nothing
  drives            a map of every drive, by model and serial number
  presets           the starting points (Everyday desktop, Gaming, ...)
  restore-points    list the restore points (asks for sudo)
  app-menu          from the AppImage: add it to your app menu with its icon
                    (app-menu remove takes it out again)
  docs              print docs/STEPS.md from the catalog

examples:
  petra-setup run --dry-run nvidia-driver        see it without running it
  petra-setup run --recommended                  the starred steps
  petra-setup run --preset gaming                a starting point, then confirm each
  petra-setup run steam --accept-terms --yes     unattended
  petra-setup script epel tailscale > setup.sh   keep it as a script
  petra-setup run --profile lab.toml --set hostname.hostname=node3
"""


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="petra-setup", formatter_class=argparse.RawDescriptionHelpFormatter,
        description=f"{edition.name()} {__version__}. {CREDIT}.\nThe steps after a fresh "
                    "Rocky Linux 10 or RHEL 10 install, each shown and explained before it "
                    "runs.",
        epilog=EPILOG)
    p.add_argument("command", nargs="?", choices=["guide", "list", "show", "run", "script",
                                                  "check", "verify", "drives", "docs", "presets",
                                                  "restore-points", "app-menu"])
    p.add_argument("steps", nargs="*", metavar="STEP")
    p.add_argument("--cli", action="store_true", help="text mode even when a display exists")
    p.add_argument("--dry-run", action="store_true", help="show every command, run none")
    p.add_argument("--yes", action="store_true",
                   help="do not ask before each command (values must come from --set or a profile)")
    p.add_argument("--accept-terms", action="store_true",
                   help="you have read and accept the terms of the non-free and patent-encumbered "
                        "software chosen")
    p.add_argument("--recommended", action="store_true", help="with run: add the starred steps")
    p.add_argument("--preset", action="append", metavar="NAME",
                   help="with run or script: add a preset's steps (petra-setup presets lists them)")
    p.add_argument("--no-restore-point", action="store_true",
                   help="do not take a restore point before running (when they are set up)")
    p.add_argument("--profile", metavar="FILE", help="steps and values saved from the window")
    p.add_argument("--set", action="append", metavar="STEP.NAME=VALUE",
                   help="a value a step asks for; repeat as needed")
    p.add_argument("--first-boot", action="store_true",
                   help="for a login autostart entry: open once, never again after it is dismissed")
    p.add_argument("--version", action="version",
                   version=f"{edition.name()} {__version__}. {CREDIT}")
    return p


def has_display() -> bool:
    return bool(os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY"))


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_intermixed_args(argv)
    if args.command is None and not args.cli and has_display():
        try:
            from . import gui
        except ImportError as exc:  # installed with --cli-only, or Qt is missing
            print(f"The window needs PySide6 ({exc}). Using text mode instead.", file=sys.stderr)
        else:
            return gui.main(args)
    if args.first_boot:
        return 0  # the first-boot entry is for the desktop only; never block a text login
    from . import cli
    try:
        return cli.main(args)
    except KeyboardInterrupt:
        print("\nStopped.")
        return 130
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    sys.exit(main())
