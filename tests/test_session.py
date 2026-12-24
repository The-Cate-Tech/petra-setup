# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
import select
import shutil
import time

import pytest

from petra_setup.session import ShellSession, clean

pytestmark = pytest.mark.skipif(not shutil.which("setsid"), reason="needs util-linux setsid")


def run(session, text, timeout=20):
    session.run(text)
    out, start = "", time.time()
    while time.time() - start < timeout:
        ready, _, _ = select.select([session.fileno()], [], [], 0.5)
        for kind, value in (session.read() if ready else []):
            if kind == "out":
                out += value
            else:
                return kind, value, out
    return "timeout", None, out


@pytest.fixture
def session():
    s = ShellSession(askpass=["/bin/false"])
    yield s
    s.close()


def test_output_and_exit_codes(session):
    assert run(session, "echo one; echo two") == ("done", 0, "one\ntwo\n")
    assert run(session, "exit 7")[:2] == ("done", 7)


def test_commands_run_strictly(session):
    kind, code, out = run(session, "echo before\nfalse\necho after")
    assert (kind, out) == ("done", "before\n") and code != 0
    assert run(session, "false | true")[1] != 0          # pipefail


def test_a_command_cannot_swallow_the_next_one(session):
    assert run(session, "cat")[:2] == ("done", 0)        # stdin is /dev/null, so cat ends
    assert run(session, "echo next")[2] == "next\n"


def test_stop_ends_the_command_and_keeps_the_shell(session):
    session.run("sleep 30")
    time.sleep(0.4)
    session.interrupt()
    start = time.time()
    result = None
    while result is None and time.time() - start < 5:
        ready, _, _ = select.select([session.fileno()], [], [], 0.5)
        for kind, value in (session.read() if ready else []):
            if kind == "done":
                result = value
    assert result == 130
    assert run(session, "echo alive")[2] == "alive\n"


def test_private_work_folder_is_removed(session):
    run(session, "true")
    import os
    folder = session.work.name
    assert oct(os.stat(folder).st_mode & 0o777) == "0o700"
    session.close()
    assert not os.path.exists(folder)


def test_clean():
    assert clean("a\r\r\nb\r\n") == "a\nb\n"
    assert clean("\x1b[1;32mgreen\x1b[0m \x1b]0;title\x07x") == "green x"
    assert clean("10%\r20%") == "10%\r20%"               # a redraw is kept for the view


def test_marker_split_across_reads_never_leaves_a_blank_line(monkeypatch):
    """The end marker can arrive in pieces. Whatever the split, the output is the same."""
    import os

    from petra_setup import session as mod
    stream = b"before\r\n\r\n\x1ePETRA-DONE:1\x1e\r\nnext\r\n\r\n\x1ePETRA-DONE:0\x1e\r\n"
    for cut in range(1, len(stream)):
        s = mod.ShellSession()
        pieces = [stream[:cut], stream[cut:]]
        monkeypatch.setattr(os, "read", lambda fd, n: pieces.pop(0))
        events = s.read() + s.read()
        out = "".join(v for k, v in events if k == "out")
        assert [v for k, v in events if k == "done"] == [1, 0], cut
        assert out == "before\nnext\n", (cut, out)


def test_a_character_split_between_two_reads_survives(session):
    """A pseudo-terminal hands over 4096 bytes at a time, wherever that falls."""
    kind, code, out = run(session, "for i in $(seq 700); do printf 'a✓é'; done; sleep 0.2; "
                                   "printf '\\303'; sleep 0.3; printf '\\251'; echo")
    assert (kind, code) == ("done", 0)
    assert "\ufffd" not in out and out.count("✓") == 700 and out.endswith("é\n")
