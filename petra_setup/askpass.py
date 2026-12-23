# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The password box sudo itself opens (it is sudo's "askpass" helper).

sudo starts this as a separate small program, reads the password from its output, and
that is all. The main window never sees the password, and nothing writes it anywhere.
Cancel exits non-zero, which sudo treats as "no password given".
"""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QLabel, QLineEdit,
                                   QPushButton, QVBoxLayout)

    from . import theme

    prompt = sys.argv[1] if len(sys.argv) > 1 else "Password:"
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setStyleSheet(theme.stylesheet(str(Path(__file__).resolve().parent / "assets")))
    box = QDialog()
    box.setWindowTitle("Phosphor Petra Installer")
    box.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
    box.setMinimumWidth(420)
    lay = QVBoxLayout(box)
    lay.setContentsMargins(22, 20, 22, 18)
    lay.setSpacing(10)
    title = QLabel("Administrator password")
    title.setObjectName("h1")
    why = QLabel("The command shown in Phosphor Petra Installer needs administrator rights. sudo is "
                 "asking; the password goes to sudo and nowhere else.")
    why.setObjectName("lede")
    why.setWordWrap(True)
    asked = QLabel(prompt.strip())
    asked.setObjectName("dim")
    field = QLineEdit()
    field.setEchoMode(QLineEdit.EchoMode.Password)
    row = QHBoxLayout()
    row.addStretch(1)
    cancel = QPushButton("Cancel")
    ok = QPushButton("Continue")
    ok.setObjectName("primary")
    ok.setDefault(True)
    row.addWidget(cancel)
    row.addWidget(ok)
    for w in (title, why, asked, field):
        lay.addWidget(w)
    lay.addLayout(row)
    cancel.clicked.connect(box.reject)
    ok.clicked.connect(box.accept)
    field.returnPressed.connect(box.accept)
    field.setFocus()
    if box.exec() != QDialog.DialogCode.Accepted:
        sys.exit(1)
    sys.stdout.write(field.text() + "\n")
    sys.stdout.flush()


if __name__ == "__main__":
    main()
