# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Adding the AppImage to the app menu (D-85): only under ~/.local/share, only files of
its own, removable, and following the AppImage when it moves."""

import subprocess

import pytest

from petra_setup import integrate


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    app = tmp_path / "Apps" / "Phosphor Petra Installer $1.AppImage"   # a space and a dollar sign
    app.parent.mkdir()
    app.write_text("x")
    monkeypatch.setenv("APPIMAGE", str(app))
    return tmp_path, app


def test_every_size_of_the_icon_ships():
    for n in integrate.SIZES:
        png = integrate.ICONS / f"petra-setup-{n}.png"
        out = subprocess.run(["file", str(png)], capture_output=True, text=True).stdout
        assert f"{n} x {n}" in out, png


def test_add_and_remove(home):
    tmp, app = home
    assert not integrate.is_installed()
    desktop = integrate.install()
    text = desktop.read_text()
    assert desktop == tmp / "share" / "applications" / "petra-setup.desktop"
    assert 'Exec="' + str(app).replace("$", "\\$") + '"' in text
    assert "Icon=petra-setup" in text and "StartupWMClass=petra-setup" in text
    assert all(f.exists() for f in integrate.icon_files())
    assert integrate.installed_path() == str(app)
    assert integrate.remove() is True
    assert not desktop.exists() and not any(f.exists() for f in integrate.icon_files())
    assert integrate.remove() is False


def test_a_menu_entry_that_is_not_ours_is_never_touched(home):
    tmp, _app = home
    desktop = integrate.desktop_file()
    desktop.parent.mkdir(parents=True)
    desktop.write_text("[Desktop Entry]\nName=Someone else's\nExec=other\n")
    assert not integrate.is_installed()
    assert integrate.remove() is False and integrate.follow_moves() is False
    assert "Someone else's" in desktop.read_text()


def test_a_moved_appimage_takes_its_menu_entry_with_it(home, monkeypatch):
    tmp, app = home
    integrate.install()
    moved = tmp / "Downloads" / "Petra-Setup.AppImage"
    moved.parent.mkdir()
    moved.write_text("x")
    monkeypatch.setenv("APPIMAGE", str(moved))
    assert integrate.follow_moves() is True
    assert integrate.installed_path() == str(moved)
    assert integrate.follow_moves() is False


def test_not_from_an_appimage_it_refuses(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.delenv("APPIMAGE", raising=False)
    with pytest.raises(RuntimeError):
        integrate.install()
