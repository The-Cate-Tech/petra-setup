# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.pop("PETRA_SETUP_EDITION", None)

from petra_setup import engine, system  # noqa: E402

SSD1 = "/dev/disk/by-id/ata-CT1000MX500SSD1_2101E5A0C0DE"
SSD2 = "/dev/disk/by-id/ata-CT1000BX500SSD1_2209E6B1F00D"
VALUES = {  # one good value for everything a step can ask, on the demo computer
    "hostname.hostname": "petra",
    "static-ip.address": "192.168.1.240/24",
    "jellyfin-access.media_path": "/mnt/static_storage/media",
    "mount-drive.uuid": "5E2A-11F0",
    "mount-drive.mountpoint": "/mnt/usb",
    "mount-drive.name": "Stick",
    "unmount-drive.mountpoint": "/mnt/static_storage",
    "format-drive.disk": SSD1,
    "format-drive.label": "Fast",
    "format-drive.mountpoint": "/mnt/fast",
    "format-drive.confirm": "ERASE",
    "create-pool.disks": f"{SSD1} {SSD2}",
    "create-pool.name": "pool",
    "create-pool.mountpoint": "/mnt/pool",
    "create-pool.confirm": "ERASE",
    "remove-pool.vg": "oldpool",
    "remove-pool.confirm": "ERASE",
    "grow-root.confirm": "GROW",
    "home-to-root.dest": "/mnt/static_storage",
    "restore-points.dest": "/mnt/static_storage",
    "git-identity.git_name": "Cate-Tech",
    "git-identity.git_email": "someone@example.org",
}


@pytest.fixture
def info():
    return system.demo()


@pytest.fixture
def planner(info):
    p = engine.Planner(info, "full")
    p.values.update(VALUES)
    return p


@pytest.fixture
def elsewhere():
    """The demo computer, as systems Phosphor Petra Installer is not made for."""
    def make(os_id, platform_id, name):
        info = system.demo()
        info.demo = False
        info.os_id, info.platform_id, info.os_name = os_id, platform_id, name
        return info
    return make
