# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""helpers/petra-fetch with a stand-in internet, rpm, dnf and sudo: what it picks, and
that nothing which fails its check is ever handed to dnf."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

import pytest

from petra_setup import engine

FETCH = Path(engine.__file__).parent / "helpers" / "petra-fetch"
LIST = "proton.me/download/PassDesktop/linux/x64/version.json"

pytestmark = pytest.mark.skipif(os.geteuid() == 0, reason="petra-fetch refuses to run as root")


@pytest.fixture
def world(tmp_path):
    """A fake web in tmp/web/HOST/PATH, and tools that write down what they were asked."""
    tools, web, home = tmp_path / "bin", tmp_path / "web", tmp_path / "home"
    for d in (tools, web, home):
        d.mkdir()
    scripts = {
        "curl": 'while [ $# -gt 1 ]; do [ "$1" != -o ] || out=$2; shift; done\n'
                f'src="{web}/${{1#https://}}"; [ -f "$src" ] || exit 22; cp "$src" "$out"\n',
        "sudo": '"$@"\n',
        "dnf": f'echo "dnf $*" >> "{tmp_path}/calls"; touch "{tmp_path}/installed"\n',
        "rpm": f'case "$1" in -qp) printf proton-pass;; '
               f'-q) test -e "{tmp_path}/installed";; esac\n',
    }
    for name, body in scripts.items():
        (tools / name).write_text("#!/bin/bash\n" + body)
        (tools / name).chmod(0o755)

    class World:
        calls = tmp_path / "calls"

        def publish(self, *releases, lie=False):
            entries = []
            for version, category, rollout in releases:
                body = version.encode()
                path = web / f"proton.me/download/pass/linux/proton-pass-{version}-1.x86_64.rpm"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(body)
                entries.append({"CategoryName": category, "Version": version,
                                "RolloutPercentage": rollout, "File": [
                                    {"Url": f"https://{path.relative_to(web)}",
                                     "Sha512CheckSum": "0" * 128 if lie
                                     else hashlib.sha512(body).hexdigest()}]})
            (web / LIST).parent.mkdir(parents=True, exist_ok=True)
            (web / LIST).write_text(json.dumps({"Releases": entries}))

        def run(self, *args):
            env = {"PATH": f"{tools}:{os.environ['PATH']}", "HOME": str(home)}
            return subprocess.run(["bash", str(FETCH), *args], capture_output=True, text=True,
                                  env=env)
    return World()


def test_the_newest_finished_stable_release_goes_to_dnf_once(world):
    world.publish(("1.9.0", "Stable", 1), ("1.10.0", "Stable", 1), ("1.11.0", "Stable", 0.2),
                  ("2.0.0", "EarlyAccess", 1))
    out = world.run("install", "proton-pass")
    assert out.returncode == 0, out.stderr
    assert "Proton Pass 1.10.0" in out.stdout and world.calls.read_text().count("dnf install") == 1
    again = world.run("update")
    assert "1.10.0 is installed and is the newest" in again.stdout
    assert world.calls.read_text().count("dnf install") == 1
    assert "installed: 1.10.0" in world.run("list").stdout


def test_a_wrong_checksum_stops_before_anything_is_installed(world):
    world.publish(("1.10.0", "Stable", 1), lie=True)
    out = world.run("install", "proton-pass")
    assert out.returncode == 3 and "does not match" in out.stderr
    assert not world.calls.exists()


def test_what_it_does_not_know_or_understand_stops_it(world):
    assert world.run("install", "nonsense").returncode == 3
    world.publish()
    out = world.run("install", "proton-pass")
    assert out.returncode == 3 and "could not be understood" in out.stderr
