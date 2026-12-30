# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The window, driven without a screen. Demo mode: nothing can run."""
import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QEventLoop, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402


def settle(ms=300):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


@pytest.fixture
def window(monkeypatch):
    monkeypatch.setenv("PETRA_SETUP_DEMO", "1")
    from petra_setup import edition, gui, theme
    monkeypatch.setattr(edition, "BUILT", "full")   # whichever edition this copy was built as
    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(theme.stylesheet(str(gui.DATA)))
    w = gui.Window()
    w.show()
    for _ in range(40):
        settle(100)
        if not w._first_states:
            break
    yield w
    w.close()


def test_opens_with_recommended_steps_ticked_and_runs_off_in_demo(window):
    assert set(window.selected()) == {
        "hostname", "update", "kernel-cap", "epel", "rpmfusion-free", "flathub",
        "restore-points", "codecs", "tray-icons", "gnome-tweaks", "archives",
        "appimage-support", "flatseal", "phosphor-repo",
        "phosphor-doc-doc"}
    assert not window.go.isEnabled() and window.preview.isEnabled()
    assert window.cards["nvidia-flatpak"].state.code == "blocked"
    assert not window.cards["nvidia-flatpak"].tick.isEnabled()


def test_preview_stops_for_a_missing_value_then_walks_the_plan(window):
    window.start(preview=True)
    assert not window.running and "Name is needed" in window.status.text()
    assert window.cards["hostname"].detail.isVisible()
    window.cards["hostname"].fields["hostname"].setText("petra")
    window.cards["hostname"].set_value("hostname", "petra")
    window.clear_ticks()
    window.cards["hostname"].tick.setChecked(True)
    window.cards["nvidia-driver"].tick.setChecked(True)
    window.start(preview=True)
    for _ in range(40):
        settle(100)
        if not window.running:
            break
    text = window.term.toPlainText()
    assert "sudo hostnamectl set-hostname petra" in text
    assert text.index("epel-release") < text.index("kernel-devel-matched") < text.index("nvidia-open")
    assert "Preview finished: nothing was changed." in text
    assert window.session.proc is None            # a preview never starts a shell


def test_carriage_return_redraws_a_line(window):
    window.term.clear()
    window.write("10%\r50%\r100%\ndone\n")
    assert window.term.toPlainText() == "100%\ndone\n"


def test_addons_edition_shows_only_its_steps(monkeypatch):
    monkeypatch.setenv("PETRA_SETUP_DEMO", "1")
    from petra_setup import catalog, edition, gui
    monkeypatch.setattr(edition, "BUILT", "addons")
    QApplication.instance() or QApplication([])
    w = gui.Window()
    assert set(w.cards) == {s.id for s in catalog.for_edition("addons")}
    assert "format-drive" not in w.cards and "tailscale" not in w.cards
    assert [b.text() for b in w.nav_buttons] == [
        "This computer", "Start here", "Software sources", "Graphics", "Codecs and media",
        "Desktop comfort", "Apps", "Browsers", "Developer tools", "Gaming", "Media server", "Drives",
        "Your restore points"]
    w.close()


def test_a_step_that_erases_opens_its_warning_and_wants_the_word(window):
    card = window.cards["format-drive"]
    assert not card.tick.isChecked()                              # never ticked for anyone
    card.tick.setChecked(True)
    assert not card.detail.isHidden()                             # its warning is shown
    disks = card.fields["disk"]
    labels = [disks.itemText(i) for i in range(disks.count())]
    assert not any("SN530" in text for text in labels)            # the system drive
    assert any("CT1000MX500" in text for text in labels)
    disks.setCurrentIndex(1)
    card.fields["label"].setText("Fast")
    card.set_value("label", "Fast")
    card.fields["mountpoint"].setText("/mnt/fast")
    card.set_value("mountpoint", "/mnt/fast")
    assert card.state.code == "input"
    card.fields["confirm"].setText("erase")
    assert card.state.code == "input"
    card.fields["confirm"].setText("ERASE")
    assert card.state.code == "ready"
    assert "petra-disk check" in card.code.text()


def test_combining_drives_offers_a_checkbox_per_drive(window):
    from PySide6.QtWidgets import QCheckBox
    card = window.cards["create-pool"]
    card.toggle(True)
    boxes = card.fields["disks"].findChildren(QCheckBox)
    assert len(boxes) == 3                                        # two SSDs and the USB stick
    boxes[0].setChecked(True)
    boxes[1].setChecked(True)
    assert len(window.planner.values["create-pool.disks"].split()) == 2


def test_presets_tick_without_erasing(window):
    window.clear_ticks()
    window.tick_preset("server", "Home media server")
    assert set(window.selected()) == {"no-suspend", "tailscale", "jellyfin", "jellyfin-access",
                                      "jellyfin-firewall"}
    for key in ("everyday", "gaming", "privacy", "developer"):
        window.tick_preset(key, key)
    assert not any(window.cards[s].step.destructive for s in window.selected())


def test_restore_points_page_explains_itself(window):
    window.select_page(len(window.nav_buttons) - 1)
    text = " ".join(w.text() for w in window.pages.currentWidget().findChildren(
        type(window.status)))
    assert "Not set up on this computer" in text
    assert "petra-restore-point restore --from" in text


def test_password_box_prints_only_what_was_typed(monkeypatch, capsys):
    from PySide6.QtWidgets import QDialog, QLineEdit

    from petra_setup import askpass
    QApplication.instance() or QApplication([])
    monkeypatch.setattr(QDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    monkeypatch.setattr(QLineEdit, "text", lambda self: "s3cret word")
    monkeypatch.setattr("sys.argv", ["askpass", "[sudo] password for someone: "])
    askpass.main()
    assert capsys.readouterr().out == "s3cret word\n"
    monkeypatch.setattr(QDialog, "exec", lambda self: QDialog.DialogCode.Rejected)
    with pytest.raises(SystemExit) as stop:
        askpass.main()
    assert stop.value.code == 1 and capsys.readouterr().out == ""


def test_ticking_one_nvidia_route_unticks_the_other(window):
    a, b = window.cards["nvidia-driver"], window.cards["nvidia-elrepo"]
    a.tick.setChecked(True)
    b.tick.setChecked(True)
    assert b.tick.isChecked() and not a.tick.isChecked()
    a.tick.setChecked(True)
    assert a.tick.isChecked() and not b.tick.isChecked()


def test_a_card_says_what_it_changes_for_later(window):
    card = window.cards["docker"]
    card.toggle(True)
    texts = [w.text() for w in card.detail.findChildren(type(card.title))]
    assert "WHAT THIS CHANGES FOR LATER" in texts
    assert any("past firewalld" in t for t in texts)


def test_lasting_effects_are_shown_once_before_a_run(window, monkeypatch):
    from PySide6.QtWidgets import QDialog
    seen = []

    def fake_exec(box):
        seen.extend(w.text() for w in box.findChildren(type(window.status)))
        return QDialog.DialogCode.Rejected
    monkeypatch.setattr(QDialog, "exec", fake_exec)
    steps = window.planner.plan(["tailscale", "archives"])
    assert window.confirm_lasting(steps) is False          # "Not now" stops the run
    assert "What this run changes for later" in seen
    assert any("180 days" in t for t in seen) and "Archives" not in " ".join(seen)


def test_a_plan_that_cannot_be_made_says_why_instead_of_failing(window, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    shown = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: shown.append(a[2]))
    window.clear_ticks()
    window.cards["nvidia-driver"].tick.setChecked(True)
    window.cards["nvidia-elrepo"].tick.blockSignals(True)   # as a profile could leave them
    window.cards["nvidia-elrepo"].tick.setChecked(True)
    window.cards["nvidia-elrepo"].tick.blockSignals(False)
    window.start(preview=True)
    assert not window.running and shown and "cannot both" in shown[0]


def test_the_name_version_and_author_are_on_the_window(window):
    from PySide6.QtWidgets import QLabel

    from petra_setup import __version__
    assert __version__ in window.windowTitle()
    texts = [w.text() for w in window.findChildren(QLabel, "byline")]
    assert f"Phosphor Petra Installer {__version__}  ·  By Dennis Godowsky, a.k.a. Cate-Tech" in texts


def test_a_preview_claims_and_records_nothing(window, monkeypatch):
    from petra_setup import verify
    noted = []
    monkeypatch.setattr(verify, "remember", lambda *a: noted.append(a))
    window.clear_ticks()
    window.cards["epel"].tick.setChecked(True)
    window.start(preview=True)
    for _ in range(40):
        settle(100)
        if not window.running:
            break
    text = window.term.toPlainText()
    assert "nothing was changed" in text and "own check" not in text
    assert not noted and not window.doubtful


def lines_for(window, sid):
    from petra_setup.gui import MiniCard
    return [m for m in window.findChildren(MiniCard) if m.card.step.id == sid]


def test_an_app_shown_on_another_page_shares_its_tick(window):
    from petra_setup.catalog import GROUPS
    window.clear_ticks()
    lines = lines_for(window, "phosphor-watch")
    assert len(lines) == 2                      # Codecs and media, and the search results
    card = window.cards["phosphor-watch"]
    lines[0].tick.setChecked(True)
    assert card.tick.isChecked() and all(m.tick.isChecked() for m in lines)
    assert window.selected() == ["phosphor-watch"]      # once, however many lines show it
    card.tick.setChecked(False)
    assert not any(m.tick.isChecked() for m in lines)
    # the page it is shown on counts it, and so does its own
    lines[0].tick.setChecked(True)
    names = dict(zip(window.group_keys, (b.text() for b in window.nav_buttons[1:])))
    assert names["media"].endswith("1") and names["phosphor"].endswith("1")
    assert len(window.group_keys) == len([g for g in GROUPS]) == len(window.nav_buttons) - 3
    # an app that is not released cannot be ticked from anywhere
    for m in lines_for(window, "phosphor-share"):
        assert not m.tick.isEnabled() and "Not released yet" in m.reason.text()


def test_search_finds_a_step_by_what_it_does(window):
    window.select_page(3)
    window.search.setText("pdf sign")
    settle(50)
    assert window.pages.currentIndex() == window.search_page
    shown = [m.card.step.id for m in window.found_lines if not m.isHidden()]
    assert shown == ["phosphor-read"] and "1 match " in window.found_note.text()
    assert not any(b.isChecked() for b in window.nav_buttons)
    window.search.setText("zzzz")
    assert "Nothing matches" in window.found_note.text()
    window.search.setText("")
    assert window.pages.currentIndex() == 3 and window.nav_buttons[3].isChecked()
    window.search.setText("video")
    window.show_card("codecs")                  # Details: to the card, and the box empties
    assert window.search.text() == "" and window.pages.currentIndex() != window.search_page
    assert window.nav_buttons[window.pages.currentIndex()].isChecked()


def test_every_page_fits_the_window(window):
    window.resize(1180, 800)
    settle(200)
    for i in range(window.pages.count()):
        page = window.pages.widget(i)
        assert page.widget().minimumSizeHint().width() <= page.width(), i


def test_the_first_page_is_no_wider_than_the_window(window):
    window.resize(1180, 800)
    settle(200)
    page = window.pages.widget(0)
    inner = page.widget() if hasattr(page, "widget") else page
    assert inner.minimumSizeHint().width() <= page.width()


def test_the_rpm_takes_out_an_old_appimage_entry(monkeypatch, tmp_path):
    from petra_setup import integrate
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    app = tmp_path / "P.AppImage"
    app.write_text("")
    integrate.install(str(app))
    assert not integrate.make_way() and integrate.is_installed()      # not the RPM: left alone
    monkeypatch.setattr(integrate, "packaged", lambda: True)
    assert integrate.make_way() and not integrate.desktop_file().exists() and app.exists()
