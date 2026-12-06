# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""A real run through the window: real shell, real exit codes, harmless stand-in steps."""
import dataclasses
import shutil

import pytest

pytest.importorskip("PySide6")
pytestmark = pytest.mark.skipif(not shutil.which("setsid"), reason="needs util-linux setsid")

from PySide6.QtCore import QEventLoop, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from petra_setup import catalog, system  # noqa: E402
from petra_setup.catalog import Cmd, Step  # noqa: E402


def settle(ms=100):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def wait(cond, seconds=15):
    for _ in range(seconds * 10):
        settle()
        if cond():
            return True
    return False


@pytest.fixture
def window(monkeypatch, tmp_path):
    fake = dataclasses.replace(system.demo(), demo=False)
    monkeypatch.setattr(system, "detect", lambda: fake)
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    from petra_setup import edition
    monkeypatch.setattr(edition, "BUILT", "full")
    done = tmp_path / "one-done"
    steps = (
        Step("one", "start", "One", "first", "w" * 50, "MIT",
             (Cmd("echo first-command; printf '10%%\\r100%%\\n'", "says hello"),
              Cmd(f"touch {done}", "marks it done")), check=f"test -e {done}", recommended=True),
        Step("two", "start", "Two", "fails", "w" * 50, "MIT",
             (Cmd("echo about-to-fail; exit 4", "fails on purpose"),
              Cmd("echo never-reached", "must not run"))),
        Step("three", "start", "Three", "after", "w" * 50, "MIT", (Cmd("echo three", "n"),)),
    )
    monkeypatch.setattr(catalog, "STEPS", steps)
    monkeypatch.setattr(catalog, "BY_ID", {s.id: s for s in steps})
    import petra_setup.engine as engine
    import petra_setup.gui as gui
    monkeypatch.setattr(engine, "BY_ID", catalog.BY_ID)
    monkeypatch.setattr(gui, "BY_ID", catalog.BY_ID)
    QApplication.instance() or QApplication([])
    w = gui.Window()
    w.show()
    assert wait(lambda: not w._first_states)
    yield w
    w.close()


def test_asks_before_each_command_then_stops_at_a_failure(window):
    w = window
    for sid in ("one", "two", "three"):
        w.cards[sid].tick.setChecked(True)
    assert w.go.isEnabled()
    w.start(preview=False)
    assert wait(lambda: w.run_one.isVisible() and w.run_one.isEnabled())
    assert "first-command" in w.prompt_cmd.text() and w.session.proc is None   # nothing ran yet
    w.run_one.click()
    assert wait(lambda: "touch" in w.prompt_cmd.text() and w.run_one.isEnabled())
    assert "first-command\n100%\n" in w.term.toPlainText()                     # \r redrew the line
    w.run_rest.click()                                                         # stop asking
    assert wait(lambda: not w.running)
    text = w.term.toPlainText()
    assert "about-to-fail" in text and "exit 4" in text
    assert "never-reached" not in text and "== Three ==" not in text
    assert wait(lambda: "did not finish" in w.status.text())
    assert w.cards["one"].state.code == "done" and not w.cards["one"].tick.isEnabled()
    assert w.cards["two"].detail.isVisible()                                   # opened for its notes
    log = w.log.path.read_text()
    assert "$ echo about-to-fail; exit 4" in log and "[exit 4]" in log


def test_skip_and_second_run_skips_what_is_done(window):
    w = window
    w.clear_ticks()
    w.cards["one"].tick.setChecked(True)
    w.cards["three"].tick.setChecked(True)
    w.ask_each.setChecked(False)
    w.start(preview=False)
    assert wait(lambda: not w.running)
    text = w.term.toPlainText()
    assert "first-command" in text and "three" in text and "All done." in text
    assert w.cards["one"].state.code == "done"
