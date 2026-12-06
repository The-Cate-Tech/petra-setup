# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Draw the window in demo mode and save pictures of it, for the README and for eyes.

    PETRA_SETUP_DEMO=1 QT_QPA_PLATFORM=offscreen python tests/shot.py OUT_FOLDER
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.setdefault("PETRA_SETUP_DEMO", "1")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEventLoop, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from petra_setup import gui, theme  # noqa: E402


def settle(ms=400):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def main(out):
    os.makedirs(out, exist_ok=True)
    app = QApplication(sys.argv[:1])
    app.setStyleSheet(theme.stylesheet(str(gui.DATA)))
    w = gui.Window()
    w.resize(1180, 800)
    w.show()
    settle(1500)
    w.grab().save(os.path.join(out, "home.png"))
    if w.planner.edition != "full":      # the short edition: one picture is enough
        w.close()
        return
    w.select_page(1 + w.group_keys.index("graphics") if "graphics" in w.group_keys else 1)
    w.cards["nvidia-driver"].toggle(True)
    settle()
    w.grab().save(os.path.join(out, "step.png"))
    if "gaming" in w.group_keys:
        w.cards["nvidia-driver"].toggle(False)
        w.select_page(1 + w.group_keys.index("gaming"))
        settle()
        w.grab().save(os.path.join(out, "gaming.png"))
    w.select_page(1 + w.group_keys.index("storage"))
    w.cards["format-drive"].tick.setChecked(True)
    disks = w.cards["format-drive"].fields["disk"]
    disks.setCurrentIndex(1)
    settle()
    w.grab().save(os.path.join(out, "storage.png"))
    w.cards["format-drive"].tick.setChecked(False)
    w.cards["format-drive"].toggle(False)
    w.select_page(len(w.nav_buttons) - 2)
    settle()
    w.grab().save(os.path.join(out, "drives.png"))
    w.select_page(len(w.nav_buttons) - 1)
    settle()
    w.grab().save(os.path.join(out, "restore-points.png"))
    w.select_page(1)
    w.planner.set("hostname", "hostname", "petra")
    w.cards["hostname"].apply(w.planner.state(w.cards["hostname"].step))
    w.cards["epel"].tick.setChecked(True)
    w.cards["nvidia-driver"].tick.setChecked(True)
    w.start(preview=True)
    settle(1500)
    w.grab().save(os.path.join(out, "preview.png"))
    w.close()
    print("saved to", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "shots")
