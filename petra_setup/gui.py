# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The window. It shows the catalog, lets a person tick steps and fill in values, and
runs the plan one command at a time in a terminal pane, asking before each one unless
told not to. All decisions live in engine.Planner; this file only draws and listens.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from PySide6.QtCore import QSocketNotifier, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import (QColor, QDesktopServices, QFont, QIcon, QTextCharFormat,
                           QTextCursor)
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QComboBox, QDialog,
                               QFileDialog, QFrame, QGridLayout, QHBoxLayout, QInputDialog,
                               QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox,
                               QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy,
                               QSplitter, QStackedWidget, QVBoxLayout, QWidget)

from . import CREDIT, __version__, edition, integrate, system, theme, verify
from .catalog import BY_ID, GROUPS, PRESETS, Step
from .engine import (BLOCKED, DONE, HELPERS, INPUT, NA, PLACEHOLDER, READY, RESTART,
                     STATE_WORDS, Log, ParamError, Planner, State, choices, config_dir,
                     load_profile, save_profile, state_dir, state_words)
from .session import ShellSession, default_askpass

DATA = Path(__file__).resolve().parent / "assets"   # the icon and the tick mark


def label(text: str = "", name: str = "", wrap: bool = True, select: bool = False) -> QLabel:
    w = QLabel(text)
    if name:
        w.setObjectName(name)
    w.setWordWrap(wrap)
    w.setTextFormat(Qt.TextFormat.PlainText)
    if select:
        w.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return w


def link(text: str, url: str) -> QPushButton:
    b = QPushButton(text)
    b.setObjectName("link")
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setToolTip(url)
    b.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(url)))
    return b


def rule() -> QFrame:
    f = QFrame()
    f.setObjectName("rule")
    return f


class Refresher(QThread):
    """Looks at the computer again and works out every step's state, off the main
    thread: thirty small checks would otherwise freeze the window for a moment."""
    ready = Signal(object, dict)

    def __init__(self, planner: Planner) -> None:
        super().__init__()
        self.planner = planner

    def run(self) -> None:
        info = system.detect()
        self.planner.refresh(info)
        self.ready.emit(info, {s.id: self.planner.state(s) for s in self.planner.steps})


class Verifier(QThread):
    """The read-only "did it all hold" look (verify.py), off the main thread."""
    done = Signal(list)

    def __init__(self, info: system.SysInfo, which: str) -> None:
        super().__init__()
        self.info, self.which = info, which

    def run(self) -> None:
        self.done.emit(verify.look(Planner(self.info, self.which)))


class RootTask(QThread):
    """One command run as root, off the main thread, with the same password box as the
    terminal pane (sudo -A). For the Restore Points page, whose answers are read, not
    shown in the terminal."""
    done = Signal(int, str, str)

    def __init__(self, args: list[str]) -> None:
        super().__init__()
        self.args = args

    def run(self) -> None:
        import shlex
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory(prefix="petra-setup-") as work:
            helper = Path(work) / "askpass"
            helper.write_text("#!/bin/sh\nexec " + " ".join(shlex.quote(a) for a in
                                                            default_askpass()) + ' "$@"\n')
            helper.chmod(0o700)
            env = {**os.environ, "SUDO_ASKPASS": str(helper), "LC_ALL": "C"}
            try:
                out = subprocess.run(["sudo", "-A", *self.args], capture_output=True, text=True,
                                     env=env, stdin=subprocess.DEVNULL, timeout=6 * 3600)
            except (OSError, subprocess.SubprocessError) as exc:
                self.done.emit(1, "", str(exc))
                return
        self.done.emit(out.returncode, out.stdout, out.stderr)


# ------------------------------------------------------------------------------ cards
class StepCard(QFrame):
    changed = Signal()
    ticked_on = Signal(str)     # this step was just ticked: untick what conflicts with it
    applied = Signal()          # its state was set: the lines that stand for it follow

    def __init__(self, step: Step, planner: Planner) -> None:
        super().__init__()
        self.step, self.planner = step, planner
        self.state = State(READY)
        self.setObjectName("card")
        self.fields: dict[str, QWidget] = {}
        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 12, 14, 12)
        outer.setSpacing(8)

        top = QHBoxLayout()
        top.setSpacing(10)
        self.tick = QCheckBox()
        self.tick.setToolTip("Include this step")
        self.tick.toggled.connect(self._ticked)
        text = QVBoxLayout()
        text.setSpacing(2)
        self.title = label(step.title, "cardTitle")
        self.title.setCursor(Qt.CursorShape.PointingHandCursor)
        self.title.mousePressEvent = lambda _e: self.toggle()
        text.addWidget(self.title)
        text.addWidget(label(step.summary, "cardSummary"))
        self.pill = label("", "pill", wrap=False)
        self.more = QPushButton("Details")
        self.more.setObjectName("link")
        self.more.setCursor(Qt.CursorShape.PointingHandCursor)
        self.more.clicked.connect(lambda: self.toggle())
        top.addWidget(self.tick, 0, Qt.AlignmentFlag.AlignTop)
        top.addLayout(text, 1)
        if step.group == "phosphor":
            top.addWidget(label("PHOSPHOR", "suite", wrap=False), 0, Qt.AlignmentFlag.AlignTop)
        if step.destructive:
            top.addWidget(label(step.danger_words, "danger", wrap=False), 0,
                          Qt.AlignmentFlag.AlignTop)
        if step.nonfree:
            top.addWidget(label("NON-FREE", "nonfree", wrap=False), 0, Qt.AlignmentFlag.AlignTop)
        if step.encumbered:
            badge = label("PATENTS", "nonfree", wrap=False)
            badge.setToolTip("Free software for formats that are patented in some countries.")
            top.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
        top.addWidget(self.pill, 0, Qt.AlignmentFlag.AlignTop)
        top.addWidget(self.more, 0, Qt.AlignmentFlag.AlignTop)
        outer.addLayout(top)

        self.reason = label("", "note")
        self.reason.hide()
        outer.addWidget(self.reason)

        self.detail = QWidget()
        self.detail.hide()
        outer.addWidget(self.detail)
        self._built = False

    # ----------------------------------------------------------------- the details
    def build_detail(self) -> None:
        self._built = True
        s = self.step
        lay = QVBoxLayout(self.detail)
        lay.setContentsMargins(26, 4, 0, 2)
        lay.setSpacing(8)
        lay.addWidget(rule())
        if s.destructive:
            lay.addWidget(label(
                ("This step ERASES DATA. " if s.danger == "erases" else
                 "This step CANNOT BE UNDONE. ") + "It runs only after you type the word "
                "below, and Phosphor Petra Installer shows you exactly what it will touch before it "
                "starts. Your system drive is never offered.", "stop"))
        if s.unsupported:
            lay.addWidget(label("Not supported by its publisher: " + s.unsupported, "warn"))
        if s.untested:
            lay.addWidget(label("Not yet tested on a real computer: " + s.untested, "warn"))
        lay.addWidget(label(s.why, "body"))
        if s.params:
            form = QGridLayout()
            form.setHorizontalSpacing(12)
            form.setVerticalSpacing(6)
            for row, p in enumerate(s.params):
                form.addWidget(label(p.label, "plate", wrap=False), row, 0)
                if p.kind == "choice":
                    w = QComboBox()
                    w.currentIndexChanged.connect(
                        lambda _i, key=p.key, box=w: self.set_value(key, box.currentData() or "")
                        if not box.signalsBlocked() else None)
                elif p.kind == "multichoice":
                    w = QWidget()
                    box_lay = QVBoxLayout(w)
                    box_lay.setContentsMargins(0, 0, 0, 0)
                    box_lay.setSpacing(4)
                else:
                    w = QLineEdit(self.planner.raw(s, p))
                    w.setPlaceholderText("" if p.kind == "confirm" else p.example or "")
                    if p.kind == "confirm":
                        w.setObjectName("confirm")
                        w.setText("")   # never filled in for anyone
                        w.textChanged.connect(
                            lambda text, key=p.key: self.set_value(key, text))
                    else:
                        w.editingFinished.connect(
                            lambda key=p.key, box=w: self.set_value(key, box.text()))
                w.setToolTip(p.help)
                self.fields[p.key] = w
                form.addWidget(w, row, 1)
                form.addWidget(label(p.help, "note"), row, 2)
            form.setColumnStretch(1, 2)
            form.setColumnStretch(2, 3)
            lay.addLayout(form)
            self.reload_choices()
        if s.afterwards:   # before the commands: it is part of deciding
            lay.addWidget(label("WHAT THIS CHANGES FOR LATER", "plateWarn"))
            for line in s.afterwards:
                lay.addWidget(label("•  " + line, "later", select=True))
        lay.addWidget(label("WHAT RUNS", "plate"))
        self.code = label("", "code", select=True)
        lay.addWidget(self.code)
        helpers = sorted({m.group(1)[7:] for c in s.commands
                          for m in PLACEHOLDER.finditer(c.run) if m.group(1).startswith("helper:")})
        if helpers:
            row = QHBoxLayout()
            row.addWidget(label("Commands that say \"$PETRA_HELPERS\" run a script shipped "
                                "with Phosphor Petra Installer. Read it:", "note"), 1)
            for name in helpers:
                b = QPushButton(name)
                b.setObjectName("link")
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.clicked.connect(lambda _c, n=name: show_helper(self, n))
                row.addWidget(b)
            lay.addLayout(row)
        if s.notes:
            lay.addWidget(label("GOOD TO KNOW", "plate"))
            for note in s.notes:
                first, _, rest = note.partition("\n")
                lay.addWidget(label("•  " + first, "note", select=True))
                if rest:
                    lay.addWidget(label(rest, "code", select=True))
        if s.undo:
            lay.addWidget(label("TO UNDO", "plate"))
            lay.addWidget(label("\n".join(s.undo), "code", select=True))
        foot = QHBoxLayout()
        foot.setSpacing(14)
        foot.addWidget(label("Licence: " + s.license, "licence"), 1)
        if s.needs_terms:
            foot.addWidget(link("Terms" if s.nonfree else "About the patents", s.terms_url))
        if s.source_url:
            foot.addWidget(link("Where this comes from", s.source_url))
        lay.addLayout(foot)
        self.show_commands()

    def show_commands(self) -> None:
        if not self._built:
            return
        lines = []
        for cmd in self.planner.preview(self.step):
            if cmd.note:
                lines.append("# " + cmd.note)
            lines.append(cmd.run)
            lines.append("")
        self.code.setText("\n".join(lines).rstrip())

    def toggle(self, want: bool | None = None) -> None:
        opened = (not self.detail.isVisible()) if want is None else want
        if opened and not self._built:
            self.build_detail()
        self.detail.setVisible(opened)
        self.more.setText("Hide" if opened else "Details")
        self.setProperty("open", "true" if opened else "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def _ticked(self, on: bool) -> None:
        if on and self.step.destructive:
            self.toggle(True)    # a step that erases is never ticked without its warning
        if on and self.step.conflicts:
            self.ticked_on.emit(self.step.id)
        self.apply(self.state)   # a ticked step that still needs a value says so
        self.changed.emit()

    def reload_choices(self) -> None:
        """Fill the drive and mount-point lists from what the computer has now, keeping
        what was picked if it is still there."""
        for p in self.step.params:
            w = self.fields.get(p.key)
            if p.kind == "choice" and isinstance(w, QComboBox):
                current = self.planner.raw(self.step, p)
                w.blockSignals(True)
                w.clear()
                w.addItem("Choose…", "")
                for value, text in choices(p, self.planner.info):
                    w.addItem(text, value)
                w.setCurrentIndex(max(0, w.findData(current)))
                w.blockSignals(False)
                if w.currentData() != current and current:
                    self.planner.set(self.step.id, p.key, w.currentData() or "")
            elif p.kind == "multichoice" and w is not None:
                picked = set(self.planner.raw(self.step, p).split())
                lay = w.layout()
                while lay.count():
                    old = lay.takeAt(0).widget()
                    if old is not None:
                        old.setParent(None)
                        old.deleteLater()
                options = choices(p, self.planner.info)
                if not options:
                    lay.addWidget(label("Nothing to choose from on this computer.", "note"))
                boxes: list[tuple[str, QCheckBox]] = []
                for value, text in options:
                    box = QCheckBox(text)
                    box.setChecked(value in picked)
                    boxes.append((value, box))
                    lay.addWidget(box)
                for _value, box in boxes:
                    box.toggled.connect(lambda _on, key=p.key, pairs=boxes: self.set_value(
                        key, " ".join(v for v, b in pairs if b.isChecked())))
                still = " ".join(v for v, b in boxes if b.isChecked())
                if still != " ".join(sorted(picked, key=[v for v, _b in boxes].index)
                                     if picked <= {v for v, _b in boxes} else []):
                    self.planner.set(self.step.id, p.key, still)

    def set_value(self, key: str, value: str) -> None:
        self.planner.set(self.step.id, key, value)
        self.show_commands()
        self.apply(self.planner.state(self.step))
        self.changed.emit()

    def load_values(self) -> None:
        """Values changed from outside (a profile was loaded): show them."""
        for p in self.step.params:
            w = self.fields.get(p.key)
            if isinstance(w, QLineEdit) and p.kind != "confirm":
                w.setText(self.planner.raw(self.step, p))
        self.reload_choices()
        self.show_commands()

    # ---------------------------------------------------------------------- state
    def apply(self, state: State) -> None:
        self.state = state
        color = theme.STATE_COLORS[state.code]
        self.pill.setText(state_words(self.step, state))
        self.pill.setStyleSheet(f"color: {color};")
        can = state.code in (READY, INPUT)
        if not can:
            self.tick.setChecked(False)
        self.tick.setEnabled(can)
        show_reason = bool(state.reason) and state.code in (BLOCKED, NA, RESTART) or \
            (state.code == INPUT and self.tick.isChecked())
        self.reason.setText(state.reason)
        self.reason.setStyleSheet(f"color: {color}; padding-left: 26px;")
        self.reason.setVisible(show_reason)
        dim = state.code in (NA, DONE)
        self.title.setStyleSheet(f"color: {theme.DIM};" if dim else "")
        self.applied.emit()


class MiniCard(QFrame):
    """One line that stands for a step whose card is on another page: the same tick and
    the same state, and a way to the card. A Phosphor app is listed once, under Phosphor
    suite, and shown like this on every page it belongs with; search results are these
    lines too."""
    opened = Signal(str)

    def __init__(self, card: StepCard, where: str = "") -> None:
        super().__init__()
        self.card = card
        step = card.step
        self.setObjectName("mini")
        self.words = " ".join((step.id, step.title, step.summary, step.why, where,
                               *step.notes)).lower()
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 9, 14, 9)
        row.setSpacing(10)
        self.tick = QCheckBox()
        self.tick.setToolTip("Include this step")
        self.tick.toggled.connect(self._ticked)
        text = QVBoxLayout()
        text.setSpacing(2)
        self.title = label(step.title, "cardTitle")
        text.addWidget(self.title)
        text.addWidget(label(step.summary, "cardSummary"))
        self.reason = label("", "note")
        self.reason.hide()
        text.addWidget(self.reason)
        self.pill = label("", "pill", wrap=False)
        more = QPushButton("Details")
        more.setObjectName("link")
        more.setCursor(Qt.CursorShape.PointingHandCursor)
        more.setToolTip(f"Open its card, under {where}." if where else "Open its card.")
        more.clicked.connect(self._open)
        row.addWidget(self.tick, 0, Qt.AlignmentFlag.AlignTop)
        row.addLayout(text, 1)
        if where:
            row.addWidget(label(where.upper(), "plate", wrap=False), 0, Qt.AlignmentFlag.AlignTop)
        row.addWidget(self.pill, 0, Qt.AlignmentFlag.AlignTop)
        row.addWidget(more, 0, Qt.AlignmentFlag.AlignTop)
        card.tick.toggled.connect(self._follow)
        card.applied.connect(self.sync)
        self.sync()

    def _open(self) -> None:
        self.opened.emit(self.card.step.id)

    def _ticked(self, on: bool) -> None:
        if self.card.tick.isChecked() != on:
            self.card.tick.setChecked(on)

    def _follow(self, on: bool) -> None:
        if self.tick.isChecked() != on:
            self.tick.blockSignals(True)
            self.tick.setChecked(on)
            self.tick.blockSignals(False)

    def sync(self) -> None:
        state = self.card.state
        color = theme.STATE_COLORS[state.code]
        self.pill.setText(state_words(self.card.step, state))
        self.pill.setStyleSheet(f"color: {color};")
        self.tick.setEnabled(self.card.tick.isEnabled())
        self._follow(self.card.tick.isChecked())
        show = bool(state.reason) and state.code in (BLOCKED, NA, RESTART)
        self.reason.setText(state.reason)
        self.reason.setStyleSheet(f"color: {color};")
        self.reason.setVisible(show)
        self.title.setStyleSheet(f"color: {theme.DIM};" if state.code in (NA, DONE) else "")

    def matches(self, words: list[str]) -> bool:
        return all(w in self.words for w in words)


# ----------------------------------------------------------------------------- window
class Window(QMainWindow):
    def __init__(self, args=None) -> None:
        super().__init__()
        self.args = args
        self.planner = Planner(system.SysInfo(os_name="Looking at this computer…"))
        self.cards: dict[str, StepCard] = {}
        self.session = ShellSession()
        self.notifier: QSocketNotifier | None = None
        self.log: Log | None = None
        self.queue: list[Step] = []
        self.commands: list = []
        self.current: Step | None = None
        self.running = False
        self.busy = False            # a command is running right now
        self.preview_only = False
        self.stopping = False
        self.ran_reboot = False
        self.ran_relogin = False
        self.cleared: set[str] = set()
        self.waiting: list[str] = []
        self._cr = False
        self._first_states = True
        self._refresher: Refresher | None = None
        self._after_refresh = None
        self._queued_refresh = None
        self._closed = False
        self.doubtful: list[str] = []
        self._verifier: Verifier | None = None
        self.findings: list | None = None

        self.setWindowTitle(f"{edition.name()} {__version__}")
        self.setWindowIcon(app_icon())
        self.resize(1180, 800)
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        column = QVBoxLayout(root)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        row = QHBoxLayout()
        column.addLayout(row, 1)
        column.addWidget(self.build_credit())
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self.build_sidebar())
        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        self.split = QSplitter(Qt.Orientation.Vertical)
        self.split.setChildrenCollapsible(False)
        self.pages = QStackedWidget()
        self.split.addWidget(self.pages)
        self.split.addWidget(self.build_terminal())
        self.split.setStretchFactor(0, 3)
        self.split.setStretchFactor(1, 2)
        right.addWidget(self.split, 1)
        right.addWidget(self.build_bar())
        row.addLayout(right, 1)
        self.build_pages()
        self.term_panel.hide()
        self.select_page(0)
        self.load_profile_arg()
        QTimer.singleShot(0, self.refresh)

    # ------------------------------------------------------------------- building
    def build_sidebar(self) -> QWidget:
        side = QWidget()
        side.setObjectName("sidebar")
        side.setFixedWidth(232)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(14, 20, 14, 14)
        lay.setSpacing(3)
        lay.addWidget(label("PETRA INSTALLER", "wordmark", wrap=False))
        if self.planner.edition == "addons":
            badge = QHBoxLayout()
            badge.addWidget(label("ADD-ONS", "edition", wrap=False))
            badge.addStretch(1)
            lay.addSpacing(4)
            lay.addLayout(badge)
        lay.addSpacing(14)
        self.search = QLineEdit()
        self.search.setObjectName("search")
        self.search.setPlaceholderText("Search: video, backup, PDF…")
        self.search.setClearButtonEnabled(True)
        self.search.setToolTip("Find a step or an app by what it does.")
        self.search.textChanged.connect(self.search_changed)
        lay.addWidget(self.search)
        lay.addSpacing(10)
        self.nav = QButtonGroup(self)
        self.nav.setExclusive(True)
        self.nav_buttons: list[QPushButton] = []
        names = ["This computer"] + [t for k, t, _ in GROUPS if self.page_steps(k)] + \
            ["Drives", "Your restore points"]
        for i, name in enumerate(names):
            b = QPushButton(name)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _c, n=i: self.select_page(n))
            self.nav.addButton(b, i)
            self.nav_buttons.append(b)
            lay.addWidget(b)
            if i == 0 or i == len(names) - 3:
                lay.addSpacing(10)
        lay.addStretch(1)
        return side

    def build_credit(self) -> QWidget:
        """The strip along the very bottom: what this is, which version, and whose."""
        strip = QFrame()
        strip.setObjectName("credit")
        lay = QHBoxLayout(strip)
        lay.setContentsMargins(16, 3, 16, 4)
        lay.addWidget(label(f"{edition.name()} {__version__}  ·  {CREDIT}", "byline", wrap=False))
        lay.addStretch(1)
        lay.addWidget(label("GPL-3.0-or-later", "byline", wrap=False))
        return strip

    def group_steps(self, key: str) -> list[Step]:
        return [s for s in self.planner.steps if s.group == key]

    def shown_steps(self, key: str) -> list[Step]:
        """Steps that live under another group and are offered on this group's page too."""
        return [s for s in self.planner.steps if key in s.shown_in]

    def page_steps(self, key: str) -> list[Step]:
        return self.shown_steps(key) + self.group_steps(key)

    def page(self, title: str, lede: str) -> QVBoxLayout:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(10)
        lay.addWidget(label(title, "h1"))
        if lede:
            lay.addWidget(label(lede, "lede"))
        lay.addSpacing(6)
        scroll.setWidget(inner)
        self.pages.addWidget(scroll)
        return lay

    def build_pages(self) -> None:
        self.home = self.page("This computer", "Start here. Ticks only choose; nothing changes "
                              "until you press Run.")
        self.home_body = QVBoxLayout()
        self.home_body.setSpacing(10)
        self.home.addLayout(self.home_body)
        self.home.addStretch(1)
        self.group_keys = []
        for step in self.planner.steps:     # every card first: a page may show another's
            card = StepCard(step, self.planner)
            card.changed.connect(self.selection_changed)
            card.ticked_on.connect(self.untick_conflicts)
            self.cards[step.id] = card
        for key, title, about in GROUPS:
            steps, shown = self.group_steps(key), self.shown_steps(key)
            if not steps and not shown:
                continue
            self.group_keys.append(key)
            lay = self.page(title, about)
            if shown:
                lay.addWidget(label("FROM THE PHOSPHOR SUITE", "plate"))
                for step in shown:
                    mini = MiniCard(self.cards[step.id])
                    mini.opened.connect(self.show_card)
                    lay.addWidget(mini)
                if steps:
                    lay.addSpacing(8)
                    lay.addWidget(label("ALSO ON THIS PAGE", "plate"))
            for step in steps:
                lay.addWidget(self.cards[step.id])
            lay.addStretch(1)
        self.drives = self.page("Drives", "Every disk, by model and serial number. The sdX "
                                "letters are handed out afresh at each boot, so never "
                                "trust a letter before doing anything destructive.")
        self.drives_body = QVBoxLayout()
        self.drives_body.setSpacing(10)
        self.drives.addLayout(self.drives_body)
        self.drives.addStretch(1)
        self.rp = self.page("Your restore points", "A copy of the system on another drive, taken "
                            "every day and before each run. Single files come back from here; "
                            "a whole system comes back from the live USB.")
        self.rp_body = QVBoxLayout()
        self.rp_body.setSpacing(10)
        self.rp.addLayout(self.rp_body)
        self.rp.addStretch(1)
        self.rp_task: RootTask | None = None
        self.rp_list: dict | None = None
        # search: one line for every step, shown or hidden as the words match
        found = self.page("Search", "")
        self.found_note = label("", "lede")
        found.addWidget(self.found_note)
        titles = {k: t for k, t, _ in GROUPS}
        self.found_lines: list[MiniCard] = []
        for step in self.planner.steps:
            mini = MiniCard(self.cards[step.id], titles[step.group])
            mini.opened.connect(self.show_card)
            mini.hide()
            self.found_lines.append(mini)
            found.addWidget(mini)
        found.addStretch(1)
        self.search_page = self.pages.count() - 1
        self._before_search = 0

    def build_terminal(self) -> QWidget:
        self.term_panel = QWidget()
        lay = QVBoxLayout(self.term_panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.prompt = QFrame()
        self.prompt.setObjectName("prompt")
        p = QVBoxLayout(self.prompt)
        p.setContentsMargins(16, 10, 16, 10)
        p.setSpacing(6)
        self.prompt_step = label("", "plate")
        self.prompt_note = label("", "promptNote")
        self.prompt_cmd = label("", "promptCmd", select=True)
        buttons = QHBoxLayout()
        self.run_one = QPushButton("Run this command")
        self.run_one.setObjectName("primary")
        self.run_one.clicked.connect(lambda: self.run_command())
        self.skip_step = QPushButton("Skip this step")
        self.skip_step.clicked.connect(lambda: self.skip())
        self.run_rest = QPushButton("Run the rest without asking")
        self.run_rest.clicked.connect(lambda: self.stop_asking())
        self.stop = QPushButton("Stop")
        self.stop.setObjectName("danger")
        self.stop.clicked.connect(lambda: self.stop_run())
        for b in (self.run_one, self.skip_step, self.run_rest):
            buttons.addWidget(b)
        buttons.addStretch(1)
        buttons.addWidget(self.stop)
        for w in (self.prompt_step, self.prompt_note, self.prompt_cmd):
            p.addWidget(w)
        p.addLayout(buttons)
        lay.addWidget(self.prompt)
        self.term = QPlainTextEdit()
        self.term.setObjectName("terminal")
        self.term.setReadOnly(True)
        self.term.setMaximumBlockCount(6000)
        self.term.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        lay.addWidget(self.term, 1)
        return self.term_panel

    def build_bar(self) -> QWidget:
        bar = QFrame()
        bar.setObjectName("bar")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(16, 10, 16, 10)
        lay.setSpacing(12)
        self.ask_each = QCheckBox("Ask before each command")
        self.ask_each.setChecked(True)
        self.ask_each.setToolTip("Show each command and wait for you before running it.")
        self.rp_first = QCheckBox("Restore point first")
        self.rp_first.setChecked(True)
        self.rp_first.setToolTip("Take a restore point before the run, so it can be undone.")
        self.rp_first.hide()
        self.status = label("", "dim", wrap=False)
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        menu_button = QPushButton("More")
        menu = QMenu(menu_button)
        menu.addAction("Tick the recommended steps", lambda: self.tick_recommended())
        menu.addAction("Clear every tick", self.clear_ticks)
        menu.addSeparator()
        menu.addAction("Save these choices as a profile…", self.save_profile)
        menu.addAction("Load a profile…", self.open_profile)
        menu.addAction("Save as a script…", self.export_script)
        menu.addSeparator()
        menu.addAction("Look at this computer again", lambda: self.refresh())
        menu.addAction("Open the log folder", lambda: QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(state_dir()))))
        menu.addAction("About and licences", self.about)
        if integrate.appimage():
            menu.addSeparator()
            self.menu_entry = menu.addAction("", self.toggle_menu_entry)
            menu.aboutToShow.connect(self._name_menu_entry)
        menu_button.setMenu(menu)
        self.preview = QPushButton("Preview")
        self.preview.setToolTip("Walk through the commands without running any of them.")
        self.preview.clicked.connect(lambda: self.start(preview=True))
        self.go = QPushButton("Run")
        self.go.setObjectName("primary")
        self.go.clicked.connect(lambda: self.start(preview=False))
        lay.addWidget(self.ask_each)
        lay.addWidget(self.rp_first)
        lay.addWidget(self.status, 1)
        lay.addWidget(menu_button)
        lay.addWidget(self.preview)
        lay.addWidget(self.go)
        return bar

    # --------------------------------------------------------------------- pages
    def select_page(self, index: int) -> None:
        if self.search.text():      # leaving the search results for a page
            self.search.blockSignals(True)
            self.search.clear()
            self.search.blockSignals(False)
        self.pages.setCurrentIndex(index)
        self.nav_buttons[index].setChecked(True)

    def search_changed(self, text: str) -> None:
        """Show the steps and apps whose name or description holds every word typed."""
        words = text.lower().split()
        if not words:
            self.pages.setCurrentIndex(self._before_search)
            self.nav_buttons[self._before_search].setChecked(True)
            return
        if self.pages.currentIndex() != self.search_page:
            self._before_search = self.pages.currentIndex()
        hits = 0
        for line in self.found_lines:
            hit = line.matches(words)
            line.setVisible(hit)
            hits += hit
        self.found_note.setText(
            f"{hits} match{'es' if hits != 1 else ''} for '{text.strip()}'. Tick one here, or "
            "open its card." if hits else
            f"Nothing matches '{text.strip()}'. Try a plainer word: video, drive, backup, game.")
        self.pages.setCurrentIndex(self.search_page)
        self.nav.setExclusive(False)    # no page on the left is the one showing
        for b in self.nav_buttons:
            b.setChecked(False)
        self.nav.setExclusive(True)

    def fill_home(self) -> None:
        clear(self.home_body)
        info = self.planner.info
        if info.demo:
            self.home_body.addWidget(label(
                "Demo mode: this is a made-up Rocky workstation. You can look at "
                "everything and preview any run; nothing will be executed.", "warn"))
        if integrate.packaged() and integrate.desktop_file().exists():
            self.home_body.addWidget(label(
                "An older copy of this program is still in your home folder, and its menu entry "
                "hides this one. Take it out: delete " + str(integrate.desktop_file()), "warn",
                select=True))
        for text in info.blockers():
            self.home_body.addWidget(label(text, "stop"))
        for text in info.warnings():
            self.home_body.addWidget(label(text, "warn"))
        how = ("Pick a group on the left and tick what you want, or type what you are after "
               "in the search box. Open Details on any step "
               "to read why it exists, its licence, and the exact commands. Then press "
               "Run: each command is shown and waits for you. A step that is already in "
               "place is skipped, so running again after a restart simply carries on.")
        if self.planner.edition == "addons":
            how = ("This edition holds only the steps whose software is not free software, "
                   "or is free software for patented formats, and what those steps need "
                   "first. None of that software is inside this program: each publisher's "
                   "servers supply it, after you accept its terms. ") + how
        self.home_body.addWidget(label(how, "body"))
        if integrate.appimage() and not integrate.is_installed():
            row = QHBoxLayout()
            row.addWidget(label("Running from the AppImage. Add Phosphor Petra Installer to the app menu "
                                "to start it from there, with its own icon in the dock.",
                                "note"), 1)
            b = QPushButton("Add to the app menu")
            b.setObjectName("preset")
            b.clicked.connect(self.toggle_menu_entry)
            row.addWidget(b)
            self.home_body.addLayout(row)
        self.home_body.addWidget(label("WHAT IS THIS COMPUTER FOR?", "plate"))
        b = QPushButton("Recommended")
        b.setObjectName("preset")
        b.setToolTip("The starred essentials that apply to this computer.")
        b.clicked.connect(lambda: self.tick_recommended())
        buttons = [b]
        for key, title, about, _ids in PRESETS:
            if not any(s in self.planner.ids for s in _ids):
                continue
            b = QPushButton(title)
            b.setObjectName("preset")
            b.setToolTip(about)
            b.clicked.connect(lambda _c, k=key, n=title: self.tick_preset(k, n))
            buttons.append(b)
        for i in range(0, len(buttons), 5):     # one long row would make the page too wide
            row = QHBoxLayout()
            for b in buttons[i:i + 5]:
                row.addWidget(b)
            row.addStretch(1)
            self.home_body.addLayout(row)
        self.home_body.addWidget(label("Each adds ticks to what is already ticked; nothing "
                                       "runs until you press Run. None of them ever erases "
                                       "anything.", "note"))
        self.home_body.addSpacing(6)
        self.home_body.addWidget(label("WHAT WAS FOUND HERE", "plate"))
        card = QFrame()
        card.setObjectName("card")
        grid = QGridLayout(card)
        grid.setContentsMargins(16, 14, 16, 14)
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(8)
        for row, (key, value) in enumerate(info.summary()):
            grid.addWidget(label(key.upper(), "plate", wrap=False), row, 0)
            grid.addWidget(label(value, "value", select=True), row, 1)
        grid.setColumnStretch(1, 1)
        self.home_body.addWidget(card)
        self.home_body.addWidget(label("DID IT ALL HOLD?", "plate"))
        row = QHBoxLayout()
        row.addWidget(label("After a run and a restart, or months later: checks every finished "
                            "step again, and that the next start will go well. Changes "
                            "nothing.", "note"), 1)
        self.verify_button = QPushButton("Check everything")
        self.verify_button.setObjectName("preset")
        self.verify_button.setEnabled(not info.demo and info.supported)
        self.verify_button.clicked.connect(self.verify)
        row.addWidget(self.verify_button)
        self.home_body.addLayout(row)
        if self.findings is not None:
            card = QFrame()
            card.setObjectName("card")
            lay = QVBoxLayout(card)
            lay.setContentsMargins(16, 12, 16, 12)
            lay.setSpacing(5)
            look = {verify.OK: ("✓", theme.GREEN), verify.NOTE: ("•", theme.AMBER),
                    verify.BAD: ("!", theme.RED)}
            for f in self.findings:
                mark, color = look[f.level]
                w = label(f"{mark}  {f.title}", "body")
                w.setStyleSheet(f"color: {color};")
                lay.addWidget(w)
                if f.detail:
                    lay.addWidget(label("     " + f.detail, "note", select=True))
            self.home_body.addWidget(card)

    def verify(self) -> None:
        if self._verifier is not None and self._verifier.isRunning():
            return
        self.verify_button.setEnabled(False)
        self.verify_button.setText("Checking…")
        self._verifier = Verifier(self.planner.info, self.planner.edition)
        self._verifier.done.connect(self.verified)
        self._verifier.start()

    def verified(self, findings: list) -> None:
        if self._closed:
            return
        self.findings = findings
        self.fill_home()
        self.set_status(verify.summary(findings))

    def fill_drives(self) -> None:
        clear(self.drives_body)
        info = self.planner.info
        if not info.drives:
            self.drives_body.addWidget(label("No drives could be read.", "note"))
        self.drives_body.addWidget(label(
            "To format, mount, combine or stop mounting a drive, use the steps under "
            "Storage. Each says here first which drives it may touch.", "body"))
        for d in info.drives:
            card = QFrame()
            card.setObjectName("card")
            lay = QVBoxLayout(card)
            lay.setContentsMargins(16, 12, 16, 12)
            lay.setSpacing(4)
            kind = "removable" if d.removable else (d.transport or "disk")
            lay.addWidget(label(f"{d.model or 'Unknown model'}  ·  {d.size}", "cardTitle"))
            lay.addWidget(label(f"{d.name}  ·  serial {d.serial or 'unknown'}  ·  {kind}"
                                + (f"\n/dev/disk/by-id/{d.by_id}" if d.by_id else ""),
                                "cardSummary", select=True))
            if not d.volumes:
                w = label("Blank: no partitions and no filesystem.", "note")
                w.setStyleSheet(f"color: {theme.AMBER};")
                lay.addWidget(w)
            else:
                lines = []
                for v in d.volumes:
                    where = ", ".join(v.mountpoints) or "not mounted"
                    if v.fstype == "LVM2_member":
                        where = "part of a volume group"
                    lines.append(f"{v.name:<16}{v.size:>9}  {(v.fstype or '-'):<12} {where}")
                lay.addWidget(label("\n".join(lines), "code", select=True))
            why = d.why_not_erasable()
            status = label(why or "Not in use: the Storage steps may offer to erase it.", "note")
            status.setStyleSheet(f"color: {theme.GREEN if d.is_system else theme.NOTE};")
            if d.is_system:
                status.setText("System drive: holds the running system. Phosphor Petra Installer never "
                               "erases it.")
            lay.addWidget(status)
            self.drives_body.addWidget(card)

    # ------------------------------------------------------------ restore points
    def fill_restore_points(self) -> None:
        clear(self.rp_body)
        info = self.planner.info
        self.rp_first.setVisible(info.restore_points and not info.demo)
        if not info.restore_points:
            self.rp_body.addWidget(label(
                "Not set up on this computer. They need a second drive, mounted, with XFS, "
                "ext4 or Btrfs on it.", "warn"))
            b = QPushButton("Set up restore points")
            b.setObjectName("primary")
            b.clicked.connect(lambda: self.show_card("restore-points"))
            row = QHBoxLayout()
            row.addWidget(b)
            row.addStretch(1)
            self.rp_body.addLayout(row)
        else:
            row = QHBoxLayout()
            look = QPushButton("Show them")
            look.setToolTip("Reading them needs your password: they hold a copy of the system.")
            look.clicked.connect(self.rp_load)
            take = QPushButton("Take one now")
            take.setObjectName("primary")
            take.clicked.connect(self.rp_take)
            for w in (look, take):
                row.addWidget(w)
            row.addStretch(1)
            self.rp_body.addLayout(row)
            self.rp_status = label("", "note")
            self.rp_body.addWidget(self.rp_status)
            if self.rp_list is not None:
                self.rp_show_list()
        self.rp_body.addWidget(label("PUTTING A WHOLE SYSTEM BACK", "plate"))
        self.rp_body.addWidget(label(
            "Start the computer from the Rocky Linux live USB, open a terminal, and:", "body"))
        self.rp_body.addWidget(label(
            "sudo vgchange -ay\n"
            "sudo mkdir -p /mnt/sysroot\n"
            "sudo mount /dev/rl/root /mnt/sysroot             # the system's /\n"
            "sudo mount /dev/<boot partition> /mnt/sysroot/boot\n"
            "sudo mount /dev/<EFI partition> /mnt/sysroot/boot/efi\n"
            "# the restore-point drive shows up under /run/media/liveuser/ when opened in Files\n"
            "cd /run/media/liveuser/<drive>/petra-restore-points\n"
            "sudo bash petra-restore-point restore --from <machine>/<restore point> --to /mnt/sysroot",
            "code", select=True))
        self.rp_body.addWidget(label(
            "Names in <angle brackets> are yours to fill in; `lsblk -f` shows them. The first "
            "start afterwards relabels files for SELinux, which takes a few minutes. Your "
            "personal files are put back only if restore points include them.", "note"))
        self.rp_body.addWidget(label(
            "Replaced the system drive? Install Rocky on the new one first (the same major "
            "version), mount that install as above, and add --new-install: it keeps the new "
            "drive's own settings and boot loader, restores everything else, and rebuilds the "
            "boot entries. See docs/RESTORE-POINTS.md.", "note"))

    def rp_run(self, args: list[str], then, busy: str) -> None:
        if self.rp_task is not None and self.rp_task.isRunning():
            return
        if self.planner.info.demo:
            self.rp_status.setText("Demo mode: nothing is run.")
            return
        self.rp_status.setText(busy)
        self.rp_task = RootTask(["/usr/local/sbin/petra-restore-point", *args])
        self.rp_task.done.connect(then)
        self.rp_task.start()

    def rp_load(self) -> None:
        self.rp_run(["list", "--json"], self.rp_loaded, "Reading the restore points…")

    def rp_loaded(self, code: int, out: str, err: str) -> None:
        import json
        if code != 0:
            self.rp_status.setText(err.strip() or "Could not read them.")
            return
        try:
            self.rp_list = json.loads(out)
        except ValueError:
            self.rp_status.setText("The restore-point tool answered something unreadable.")
            return
        self.fill_restore_points()

    def rp_show_list(self) -> None:
        data = self.rp_list or {}
        if data.get("error") == "not-mounted":
            self.rp_status.setText("Their drive is not connected right now.")
            return
        points = data.get("restore_points", [])
        self.rp_status.setText(f"{len(points)} on {data.get('dest', '?')}, "
                               f"{data.get('free_gb', '?')} GB free there. The newest "
                               f"{data.get('keep', '?')} automatic ones are kept.")
        for rp in points:
            card = QFrame()
            card.setObjectName("card")
            row = QHBoxLayout(card)
            row.setContentsMargins(14, 10, 14, 10)
            day, _, clock = rp["name"].partition("_")
            when = f"{day}  {clock.replace('-', ':')}"
            text = QVBoxLayout()
            text.addWidget(label(when, "cardTitle", wrap=False))
            text.addWidget(label(f"{rp.get('kind', '')}  ·  {rp.get('comment', '')}  ·  "
                                 f"kernel {rp.get('kernel', '')}", "cardSummary"))
            row.addLayout(text, 1)
            get = QPushButton("Get a file back…")
            get.clicked.connect(lambda _c, n=rp["name"]: self.rp_restore_file(n))
            drop = QPushButton("Delete")
            drop.setObjectName("danger")
            drop.clicked.connect(lambda _c, n=rp["name"]: self.rp_delete(n))
            row.addWidget(get)
            row.addWidget(drop)
            self.rp_body.addWidget(card)

    def rp_take(self) -> None:
        self.rp_run(["create", "Taken from the window"], self.rp_taken,
                    "Taking a restore point. The first one copies the whole system and "
                    "takes a while; later ones copy only what changed.")

    def rp_taken(self, code: int, out: str, err: str) -> None:
        self.rp_status.setText((out.strip().splitlines() or [""])[-1] if code == 0
                               else err.strip() or "It did not finish.")
        if code == 0:
            self.rp_load()

    def rp_restore_file(self, name: str) -> None:
        path, ok = QInputDialog.getText(
            self, "Get a file back", f"The full path of the file or folder, as it was on "
            f"{name.replace('_', ' ')}.\nIt is copied to ~/Restored/{name}/…, never over "
            "the file you have now.", text=os.path.expanduser("~/"))
        if not ok or not path.strip():
            return
        self.rp_run(["restore-file", name, path.strip()], self.rp_restored,
                    f"Copying {path.strip()} back…")

    def rp_restored(self, code: int, out: str, err: str) -> None:
        if code != 0:
            self.rp_status.setText(err.strip() or "It did not finish.")
            return
        self.rp_status.setText(out.strip().splitlines()[-1] if out.strip() else "Copied.")
        QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.expanduser("~/Restored")))

    def rp_delete(self, name: str) -> None:
        answer = QMessageBox.question(self, "Delete a restore point",
                                      f"Delete the restore point {name.replace('_', ' ')}? "
                                      "Files it shares with others stay with them.")
        if answer == QMessageBox.StandardButton.Yes:
            self.rp_run(["delete", name], lambda c, o, e: self.rp_taken(c, o, e),
                        "Deleting…")

    # --------------------------------------------------------------------- state
    def refresh(self, then=None) -> None:
        if self._closed:
            return
        if self._refresher is not None and self._refresher.isRunning():
            self._queued_refresh = (then,)   # look once more when this look ends
            return
        self._after_refresh = then
        self.go.setEnabled(False)
        self.preview.setEnabled(False)
        self.set_status("Checking what is already in place…")
        if self._refresher is not None:
            self._refresher.wait()   # it has reported; let its thread end before replacing it
        self._refresher = Refresher(self.planner)
        self._refresher.ready.connect(self.refreshed)
        self._refresher.start()

    def refreshed(self, info, states: dict) -> None:
        if self._closed:   # a look that ended after the window did: its widgets are gone
            return
        for sid, state in states.items():
            self.cards[sid].apply(state)
            if self.cards[sid]._built:
                self.cards[sid].reload_choices()
        self.fill_home()
        self.fill_drives()
        self.fill_restore_points()
        if self._first_states:
            self._first_states = False
            if not self.planner.values and not any(c.tick.isChecked() for c in self.cards.values()):
                self.tick_recommended(quiet=True)
            self.apply_profile_ticks()
        self.selection_changed()
        then, self._after_refresh = self._after_refresh, None
        if then:
            then()
        if self._queued_refresh is not None:
            (again,), self._queued_refresh = self._queued_refresh, None
            self.refresh(again)

    def selected(self) -> list[str]:
        return [s.id for s in self.planner.steps if self.cards[s.id].tick.isChecked()]

    def untick_conflicts(self, sid: str) -> None:
        """Two NVIDIA drivers cannot both be installed: ticking one unticks the other."""
        for other in BY_ID[sid].conflicts:
            card = self.cards.get(other)
            if card is not None and card.tick.isChecked():
                card.tick.setChecked(False)
                self.set_status(f"Unticked '{card.step.title}': it cannot be installed "
                                f"alongside '{BY_ID[sid].title}'.")

    def selection_changed(self) -> None:
        wanted = self.selected()
        for key, button, title in zip(self.group_keys, self.nav_buttons[1:], self.group_titles()):
            n = sum(1 for s in self.page_steps(key) if s.id in wanted)
            button.setText(f"{title}   {n}" if n else title)
        if self.running:
            return
        blocked = bool(self.planner.info.blockers()) or self.planner.info.demo
        self.go.setEnabled(bool(wanted) and not blocked)
        self.preview.setEnabled(bool(wanted))
        self.go.setText(f"Run {len(wanted)} step{'s' if len(wanted) != 1 else ''}" if wanted else "Run")
        if not wanted:
            self.set_status("Nothing ticked." if not blocked else
                            "Runs are off on this computer (see This computer). Preview works.")
            return
        extra = self.planner.added_by_plan(wanted)
        text = f"{len(wanted)} ticked"
        if extra:
            text += ", plus what they need first: " + ", ".join(s.title for s in extra)
        if blocked:
            text += "  ·  runs are off here, Preview works"
        self.set_status(text)

    def group_titles(self) -> list[str]:
        return [t for k, t, _ in GROUPS if k in self.group_keys]

    def set_status(self, text: str) -> None:
        self.status.setText(text)
        self.status.setToolTip(text)

    def tick_recommended(self, quiet: bool = False) -> None:
        ids = self.planner.recommended()
        for sid in ids:
            self.cards[sid].tick.setChecked(True)
        if not quiet and not ids:
            self.set_status("Every recommended step is already in place.")

    def tick_preset(self, key: str, title: str) -> None:
        ids = self.planner.preset(key)
        for sid in ids:
            self.cards[sid].tick.setChecked(True)
        self.set_status(f"{title}: ticked {len(ids)} step{'s' if len(ids) != 1 else ''}."
                        if ids else f"{title}: everything in it is done or does not apply.")

    def clear_ticks(self) -> None:
        for card in self.cards.values():
            card.tick.setChecked(False)

    # ------------------------------------------------------------------ profiles
    def load_profile_arg(self) -> None:
        self._profile_ticks: list[str] = []
        path = getattr(self.args, "profile", None)
        if path:
            self.read_profile(path)
        for item in getattr(self.args, "set", None) or []:
            key, sep, value = item.partition("=")
            if sep:
                self.planner.values[key] = value

    def read_profile(self, path: str) -> bool:
        try:
            steps, values = load_profile(path)
        except ParamError as exc:
            QMessageBox.warning(self, "Phosphor Petra Installer", str(exc))
            return False
        self.planner.values.update(values)
        self._profile_ticks = [s for s in steps if s in self.cards]
        return True

    def apply_profile_ticks(self) -> None:
        for sid in self._profile_ticks:
            if self.cards[sid].tick.isEnabled():
                self.cards[sid].tick.setChecked(True)
        self._profile_ticks = []
        for card in self.cards.values():
            card.load_values()

    def open_profile(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Load a profile", str(config_dir()),
                                              "Profiles (*.toml)")
        if path and self.read_profile(path):
            self.clear_ticks()
            self.refresh(self.apply_profile_ticks)

    def save_profile(self) -> None:
        config_dir().mkdir(parents=True, exist_ok=True)
        path, _ = QFileDialog.getSaveFileName(self, "Save a profile",
                                              str(config_dir() / "profile.toml"),
                                              "Profiles (*.toml)")
        if path:
            save_profile(path, self.selected(), self.planner.values)
            self.set_status(f"Saved {path}. It holds your ticks and values, never a password.")

    def export_script(self) -> None:
        wanted = self.selected()
        if not wanted:
            self.set_status("Tick some steps first.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save as a script",
                                              os.path.expanduser("~/petra-setup.sh"),
                                              "Shell scripts (*.sh)")
        if not path:
            return
        try:
            Path(path).write_text(self.planner.script(wanted))
            os.chmod(path, 0o755)
        except (OSError, ParamError) as exc:
            QMessageBox.warning(self, "Phosphor Petra Installer", str(exc))
            return
        self.set_status(f"Saved {path}. Read it before you run it.")

    def _name_menu_entry(self) -> None:
        self.menu_entry.setText("Remove Phosphor Petra Installer from the app menu"
                                if integrate.is_installed()
                                else "Add Phosphor Petra Installer to the app menu")

    def toggle_menu_entry(self) -> None:
        try:
            if integrate.is_installed():
                integrate.remove()
                self.set_status("Removed from the app menu.")
            else:
                integrate.install()
                self.set_status("Added to the app menu, for your user. If the AppImage moves, "
                                "start it once from the new place.")
        except (OSError, RuntimeError) as exc:
            QMessageBox.warning(self, "Phosphor Petra Installer", str(exc))
        self.fill_home()

    def about(self) -> None:
        box = QMessageBox(self)
        box.setWindowTitle("About Phosphor Petra Installer")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(f"{edition.name()} {__version__}\n{CREDIT}")
        box.setInformativeText(
            "Copyright (C) 2026 Dennis Godowsky.\n\n"
            "Phosphor Petra Installer is free software: you can redistribute it and/or modify it under "
            "the terms of the GNU General Public License, version 3 or (at your option) "
            "any later version. It comes with ABSOLUTELY NO WARRANTY.\n\n"
            "Phosphor Petra Installer contains none of the software it installs. Each step fetches its "
            "software from that software's own publisher, under that publisher's licence, "
            "which the step shows. Steps marked NON-FREE fetch software that is not free "
            "software; steps marked PATENTS install free software for patented formats. "
            "Both ask you to accept terms first.\n\n"
            "The window is drawn with Qt for Python (PySide6, LGPL-3.0). See LICENSE, "
            "THIRD-PARTY.md and TRADEMARKS.md, shipped with this program.\n\n"
            "Not affiliated with or endorsed by the Rocky Enterprise Software Foundation, "
            "Anthropic, Google, Microsoft, Docker, Brave, NVIDIA, Valve, Proton, Tailscale "
            "or any other project named here.")
        box.exec()

    # -------------------------------------------------------------------- running
    def start(self, preview: bool) -> None:
        if self.running:
            return
        wanted = self.selected()
        if not wanted:
            return
        try:
            steps = self.planner.plan(wanted)
        except ParamError as exc:
            self.set_status(str(exc))
            QMessageBox.warning(self, "Phosphor Petra Installer", str(exc))
            return
        for step in steps:  # every value must be good before anything runs
            card = self.cards[step.id]
            if card.state.code in (DONE, RESTART, NA, BLOCKED):
                continue
            try:
                self.planner.resolved(step)
            except ParamError as exc:
                self.show_card(step.id)
                self.set_status(f"{step.title}: {exc}")
                return
        todo = [s for s in steps if self.cards[s.id].state.code == READY]
        if not preview and not self.accept_terms(todo):
            return
        if not preview and not self.confirm_danger(todo):
            return
        if not preview and not self.confirm_lasting(todo):
            return
        self.cleared = {s.id for s in todo}
        self._asked_before = self.ask_each.isChecked()
        self.preview_only = preview or self.planner.info.demo or bool(self.planner.info.blockers())
        if not self.preview_only and self.rp_first.isVisible() and self.rp_first.isChecked():
            steps = self.planner.safety_first(steps)
        self.running, self.stopping, self.ran_reboot, self.waiting = True, False, False, []
        self.doubtful, self.findings = [], None
        self.ran_relogin = False
        self.queue = list(steps)
        self.log = None if self.preview_only else Log()
        self.term_panel.show()
        self.term.clear()
        self.go.setEnabled(False)
        self.preview.setEnabled(False)
        head = "Preview: nothing below is run." if self.preview_only else \
            "Running. Each command is shown before it starts."
        self.write(head + "\n", theme.DIM)
        self.next_step()

    def confirm_danger(self, steps: list[Step]) -> bool:
        """One last look before anything is erased: what, on which drive, in plain words."""
        risky = [s for s in steps if s.destructive]
        if not risky:
            return True
        lines = []
        for s in risky:
            values = self.planner.resolved(s)
            what = [f"{p.label}: {self.describe_value(p, values[p.key])}"
                    for p in s.params if p.kind != "confirm"]
            lines.append(f"{s.title.upper()}  ({s.danger_words.lower()})\n  " + "\n  ".join(what))
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("Last look before erasing")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText("This run changes drives in ways that cannot be undone:")
        box.setInformativeText("\n\n".join(lines) + "\n\nCheck the model and serial number "
                               "against the label on the drive.")
        go = box.addButton("Go ahead", QMessageBox.ButtonRole.DestructiveRole)
        box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is go

    def confirm_lasting(self, steps: list[Step]) -> bool:
        """What this run changes for later, all in one place, before anything runs."""
        later = self.planner.lasting(steps)
        if not later:
            return True
        box = QDialog(self)
        box.setWindowTitle("Before you run")
        box.setMinimumWidth(620)
        lay = QVBoxLayout(box)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(8)
        lay.addWidget(label("What this run changes for later", "h1"))
        lay.addWidget(label("These stay in place after the run. Nothing has run yet.", "lede"))
        inner = QWidget()
        body = QVBoxLayout(inner)
        body.setContentsMargins(0, 0, 8, 0)
        body.setSpacing(6)
        for i, s in enumerate(later):
            if i:
                body.addSpacing(8)
            body.addWidget(label(s.title, "cardTitle"))
            for line in s.afterwards:
                body.addWidget(label("•  " + line, "body"))
        body.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(inner)
        scroll.setMinimumHeight(min(460, 120 + 70 * len(later)))
        lay.addWidget(scroll, 1)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton("Not now")
        ok = QPushButton("Run")
        ok.setObjectName("primary")
        cancel.clicked.connect(box.reject)
        ok.clicked.connect(box.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(ok)
        lay.addLayout(buttons)
        return box.exec() == QDialog.DialogCode.Accepted

    def describe_value(self, param, value) -> str:
        if param.kind in ("choice", "multichoice"):
            names = dict(choices(param, self.planner.info))
            items = value if isinstance(value, list) else [value]
            return "; ".join(names.get(v, v) for v in items)
        return str(value)

    def accept_terms(self, steps: list[Step]) -> bool:
        need = self.planner.needs_terms(steps)
        if not need:
            return True
        box = QDialog(self)
        box.setWindowTitle("Before these run")
        box.setMinimumWidth(560)
        lay = QVBoxLayout(box)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(10)
        nonfree = [s for s in need if s.nonfree]
        encumbered = [s for s in need if s.encumbered and not s.nonfree]
        if nonfree:
            lay.addWidget(label("Not free software", "h1"))
            lay.addWidget(label(
                "These steps download software from its publisher. It is not free software, "
                "it is not part of Phosphor Petra Installer, and the publisher's terms apply to you:", "lede"))
            for s in nonfree:
                row = QHBoxLayout()
                row.addWidget(label(f"{s.title}  ({s.license})", "body"), 1)
                row.addWidget(link("Read the terms", s.terms_url))
                lay.addLayout(row)
        if encumbered:
            lay.addWidget(label("Patented formats", "h1"))
            lay.addWidget(label(
                "These steps install free software for formats that are patented in some "
                "countries (and, for DVDs, copy protection that some laws forbid getting "
                "around). Whether that applies where you live is yours to decide:", "lede"))
            for s in encumbered:
                row = QHBoxLayout()
                row.addWidget(label(f"{s.title}  ({s.license})", "body"), 1)
                row.addWidget(link("Read more", s.terms_url))
                lay.addLayout(row)
        agree = QCheckBox("I have read this and accept it")
        lay.addSpacing(6)
        lay.addWidget(agree)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel = QPushButton("Cancel")
        ok = QPushButton("Continue")
        ok.setObjectName("primary")
        ok.setEnabled(False)
        agree.toggled.connect(ok.setEnabled)
        cancel.clicked.connect(box.reject)
        ok.clicked.connect(box.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(ok)
        lay.addLayout(buttons)
        if box.exec() != QDialog.DialogCode.Accepted:
            return False
        self.planner.accepted.update(s.id for s in need)
        return True

    def show_card(self, sid: str) -> None:
        step = BY_ID[sid]
        self.select_page(1 + self.group_keys.index(step.group))
        card = self.cards[sid]
        card.toggle(True)
        scroll = self.pages.currentWidget()
        # its top, not whichever part is nearest: an open card is taller than the window
        QTimer.singleShot(0, lambda: scroll.verticalScrollBar().setValue(
            card.mapTo(scroll.widget(), card.rect().topLeft()).y() - 12))

    def next_step(self) -> None:
        self.commands = []
        if self.stopping or not self.queue:
            self.finish()
            return
        step = self.queue.pop(0)
        self.current = step
        state = self.planner.state(step)
        self.cards[step.id].apply(state)
        self.write(f"\n== {step.title} ==\n", theme.HOVER_FG, bold=True)
        if state.code in (DONE, RESTART):
            self.write(state.reason + "\n", theme.STATE_COLORS[state.code])
            self.ran_reboot |= state.code == RESTART
            return self.next_step()
        if state.code == READY and step.id not in self.cleared and not self.preview_only \
                and (step.needs_terms or step.destructive or step.afterwards):
            # it became ready during the run, so its terms, typed word or lasting effects
            # were never put to the person: it waits for the next run
            self.write("Waiting. It became ready during this run; press Run again to "
                       "confirm it.\n", theme.AMBER)
            self.waiting.append(step.title)
            return self.next_step()
        if state.code in (NA, BLOCKED, INPUT):
            self.write(("Skipped. " if state.code == NA else "Waiting. ") + state.reason + "\n",
                       theme.STATE_COLORS[state.code])
            if state.code != NA:
                self.waiting.append(step.title)
            return self.next_step()
        self.commands = self.planner.commands(step)
        self.next_command()

    def next_command(self) -> None:
        if self.stopping:
            return self.finish()
        if not self.commands:
            return self.step_done()
        cmd = self.commands[0]
        if self.preview_only:
            self.commands.pop(0)
            if cmd.note:
                self.write("# " + cmd.note + "\n", theme.DIM)
            self.write(cmd.run + "\n", theme.YOU)
            return self.next_command()
        if self.ask_each.isChecked() or self.current.destructive:
            left = len(self.commands)
            self.prompt_step.setText(f"{self.current.title.upper()}  ·  "
                                     f"{left} COMMAND{'S' if left != 1 else ''} LEFT IN THIS STEP")
            self.prompt_note.setText(cmd.note or "Next command:")
            self.prompt_cmd.setText(cmd.run)
            self.set_prompt(True)
            self.set_status("Waiting for you: read the command, then run it or skip the step.")
        else:
            self.run_command()

    def set_prompt(self, asking: bool) -> None:
        self.prompt.setVisible(True)
        for b in (self.run_one, self.skip_step, self.run_rest):
            b.setVisible(asking)
            b.setEnabled(asking)
        for w in (self.prompt_note, self.prompt_cmd):
            w.setVisible(asking)
        if not asking:
            self.prompt_step.setText(f"{self.current.title.upper()}  ·  RUNNING"
                                     if self.current else "")

    def skip(self) -> None:
        self.write("Skipped the rest of this step.\n", theme.DIM)
        self.next_step()

    def stop_asking(self) -> None:
        self.ask_each.setChecked(False)
        self.run_command()

    def run_command(self) -> None:
        if not self.commands or self.busy:
            return
        cmd = self.commands.pop(0)
        self.set_prompt(False)
        if cmd.note:
            self.write("# " + cmd.note + "\n", theme.DIM)
        self.write("$ " + cmd.run.replace("\n", "\n  ") + "\n", theme.YOU)
        self.log.write(f"\n$ {cmd.run}")
        self.set_status("Running. If a command needs administrator rights, sudo opens a "
                        "password box.")
        self.busy = True
        try:
            self.session.run(cmd.run)
        except OSError as exc:
            self.busy = False
            self.write(f"Could not start a shell: {exc}\n", theme.RED)
            return self.fail(1)
        self.watch()

    def watch(self) -> None:
        if self.notifier is not None and self.notifier.socket() == self.session.fileno():
            return
        if self.notifier is not None:
            self.notifier.setEnabled(False)
        self.notifier = QSocketNotifier(self.session.fileno(), QSocketNotifier.Type.Read, self)
        self.notifier.activated.connect(self.incoming)

    def incoming(self) -> None:
        for kind, value in self.session.read():
            if kind == "out":
                self.write(str(value))
                if self.log:
                    self.log.write(str(value))
            elif kind == "done":
                self.busy = False
                if self.log:
                    self.log.write(f"[exit {value}]")
                if value == 0:
                    QTimer.singleShot(0, self.next_command)
                else:
                    QTimer.singleShot(0, lambda code=value: self.fail(code))
            elif kind == "closed":
                if self.notifier is not None:
                    self.notifier.setEnabled(False)
                    self.notifier = None
                self.session.close()
                if self.busy:
                    self.busy = False
                    QTimer.singleShot(0, lambda: self.fail(1))
                return

    def step_done(self) -> None:
        step = self.current
        self.ran_reboot |= step.reboot
        self.ran_relogin |= step.relogin
        self.set_prompt(False)
        self.prompt_step.setText("CHECKING WHAT CHANGED")
        # look again before going on: states can change (a new kernel, a loaded driver)
        self.refresh(lambda: self.step_checked(step))

    def step_checked(self, step: Step) -> None:
        if not self.preview_only:
            verify.remember(self.planner, step)
        if not self.running:      # stopped while it was looking
            return
        if self.preview_only or verify.held(self.planner, step):
            self.write("Done.\n", theme.GREEN)
        else:
            self.doubtful.append(step.title)
            self.write("Every command succeeded, but this step's own check does not pass "
                       "yet. Look at the output above, and at the step's notes.\n", theme.AMBER)
        self.next_step()

    def fail(self, code: int) -> None:
        step = self.current
        if self.stopping:
            self.write("\nStopped.\n", theme.AMBER)
        else:
            self.write(f"\nThat command failed (exit {code}). Stopped here: nothing after "
                       "it ran. The step's notes may say why.\n", theme.RED)
        self.queue, self.commands = [], []
        self.finish(failed=step if not self.stopping else None)

    def stop_run(self) -> None:
        self.stopping = True
        if self.busy:
            self.write("\n^C\n", theme.AMBER)
            self.session.interrupt()
        else:
            self.finish()

    def finish(self, failed: Step | None = None) -> None:
        if not self.running:
            return
        self.running, self.queue, self.commands = False, [], []
        self.prompt.hide()
        # "Run the rest without asking" was for that run only
        self.ask_each.setChecked(getattr(self, "_asked_before", self.ask_each.isChecked()))
        lines = []
        if self.preview_only:
            lines.append(("Preview finished: nothing was changed.", theme.AMBER))
        else:
            if self.waiting:
                lines.append(("Waiting for a restart or a value: " + ", ".join(self.waiting) + ".",
                              theme.AMBER))
            if self.doubtful:
                lines.append(("Finished, but not in place by their own checks: "
                              + ", ".join(self.doubtful) + ".", theme.AMBER))
            if self.ran_reboot or not self.planner.info.kernel_current:
                lines.append(("Restart the computer, then open Phosphor Petra Installer again. It checks "
                              "what is already in place and carries on.", theme.AMBER))
            elif self.ran_relogin:
                lines.append(("Log out and back in once: some of this takes effect at the "
                              "next login.", theme.AMBER))
            if self.log and self.log.path:
                lines.append((f"Log: {self.log.path}", theme.DIM))
            if failed is None and not self.stopping and not self.waiting and not self.doubtful:
                lines.append(("All done. After the next restart, 'Check everything' on the "
                              "first page tells you that it held.", theme.GREEN))
        self.write("\n")
        for text, color in lines:
            self.write(text + "\n", color)
        self.stopping = False
        if failed is not None:
            self.show_card(failed.id)

        def after() -> None:
            self.selection_changed()
            if failed is not None:
                self.set_status(f"Stopped: '{failed.title}' did not finish.")
        self.refresh(after)

    # ------------------------------------------------------------------- terminal
    def write(self, text: str, color: str | None = None, bold: bool = False) -> None:
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color or theme.INPUT_FG))
        if bold:
            fmt.setFontWeight(QFont.Weight.Bold)
        cur = self.term.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.End)
        for part in re.split(r"(\r|\n)", text):
            if part == "\n":
                cur.insertText("\n", fmt)
                self._cr = False
            elif part == "\r":
                self._cr = True
            elif part:
                if self._cr:   # a progress line redrawing itself: replace, do not pile up
                    cur.movePosition(QTextCursor.MoveOperation.StartOfBlock,
                                     QTextCursor.MoveMode.KeepAnchor)
                    cur.removeSelectedText()
                    self._cr = False
                cur.insertText(part, fmt)
        self.term.setTextCursor(cur)
        self.term.ensureCursorVisible()

    def closeEvent(self, event) -> None:
        if self.busy:
            answer = QMessageBox.question(
                self, "Phosphor Petra Installer", "A command is still running. Closing stops it, "
                "which can leave a package half installed. Close anyway?")
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        self._closed = True
        for thread in (self._refresher, self._verifier):
            if thread is not None:
                thread.wait(5000)
        self.session.close()
        if getattr(self.args, "first_boot", False):
            first_boot_stamp().parent.mkdir(parents=True, exist_ok=True)
            first_boot_stamp().write_text("Phosphor Petra Installer was shown at first login.\n")
        event.accept()


def clear(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().deleteLater()
        elif item.layout():
            clear(item.layout())


def show_helper(parent, name: str) -> None:
    """A shipped helper script, read-only, so nothing a step runs is hidden."""
    box = QDialog(parent)
    box.setWindowTitle(name)
    box.resize(860, 640)
    lay = QVBoxLayout(box)
    lay.addWidget(label(f"petra_setup/helpers/{name}, exactly as Phosphor Petra Installer runs it.", "note"))
    text = QPlainTextEdit((HELPERS / name).read_text())
    text.setObjectName("code")
    text.setReadOnly(True)
    lay.addWidget(text, 1)
    close = QPushButton("Close")
    close.clicked.connect(box.accept)
    row = QHBoxLayout()
    row.addStretch(1)
    row.addWidget(close)
    lay.addLayout(row)
    box.exec()


def app_icon() -> QIcon:
    """The mark at every size, from PNGs: no SVG plugin needed, sharp in every panel."""
    icon = QIcon()
    for n in integrate.SIZES:
        png = integrate.ICONS / f"petra-setup-{n}.png"
        if png.exists():
            icon.addFile(str(png))
    return icon


def first_boot_stamp() -> Path:
    return config_dir() / "first-boot-done"


def main(args=None) -> int:
    if getattr(args, "first_boot", False) and first_boot_stamp().exists():
        return 0
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName("petra-setup")
    # GNOME finds the icon by this name: it is the menu entry's file name, which a Flatpak
    # has to call by its own ID
    app.setDesktopFileName("io.github.the_cate_tech.PetraSetup"
                           if os.environ.get("PETRA_SETUP_FLATPAK") else "petra-setup")
    app.setWindowIcon(app_icon())
    try:
        integrate.follow_moves()     # the AppImage was moved: keep the menu entry working
        integrate.make_way()         # the RPM is running: an old AppImage entry would hide its own
    except OSError:
        pass
    app.setStyleSheet(theme.stylesheet(str(DATA)))
    window = Window(args)
    window.show()
    return app.exec()

