# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""enrol_key, run against a stand-in mokutil that behaves like the real one where it
matters: a key already waiting is skipped without touching the code, and each new
request replaces the code (MokAuth) for everything waiting. The person must always be
shown the code that will actually work at the next restart."""

import re
import subprocess
import textwrap

import pytest

from petra_setup.stepkit import enrol_key

# Mirrors mokutil 0.7's messages (src/mokutil.c: test_key, print_skip_message, issue_mok_request).
FAKE_MOKUTIL = textwrap.dedent("""\
    #!/usr/bin/env bash
    st=$FAKE_MOK
    case "$1" in
      --sb-state) cat "$st/sb" ;;
      --test-key)
        if grep -qxF "$2" "$st/enrolled" 2>/dev/null; then echo "$2 is already enrolled"
        elif grep -qxF "$2" "$st/pending" 2>/dev/null; then echo "$2 is already in the enrollment request"
        elif grep -qxF "$2" "$st/blocked" 2>/dev/null; then echo "$2 is blocked in dbx"
        else echo "$2 is not enrolled"; exit 1; fi ;;
      --generate-hash=*) echo "hash-of-${1#--generate-hash=}" ;;
      --import)
        if grep -qxF "$2" "$st/pending" 2>/dev/null; then
          echo "SKIP: $2 is already in the enrollment request"; exit 0
        fi
        echo "$2" >> "$st/pending"
        cat "$4" > "$st/auth" ;;
      *) echo "unexpected: $*"; exit 2 ;;
    esac
    """)


@pytest.fixture
def mok(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "mokutil").write_text(FAKE_MOKUTIL)
    (bin_dir / "sudo").write_text('#!/usr/bin/env bash\nexec "$@"\n')
    for f in bin_dir.iterdir():
        f.chmod(0o755)
    state = tmp_path / "state"
    state.mkdir()
    (state / "sb").write_text("SecureBoot enabled\n")
    work = tmp_path / "work"
    work.mkdir()

    def run(der, who="Test"):
        out = subprocess.run(
            ["bash", "-e", "-o", "pipefail", "-c", enrol_key(der, who).run],
            capture_output=True, text=True, timeout=10,
            env={"PATH": f"{bin_dir}:/usr/bin:/bin", "FAKE_MOK": str(state),
                 "PETRA_WORK": str(work)})
        return out.returncode, out.stdout + out.stderr

    run.state = state
    return run


def code_in(text):
    found = re.findall(r"WRITE THIS DOWN:\s+(\d{8})", text)
    return found[-1] if found else None


def auth_code(state):
    return (state / "auth").read_text().strip().removeprefix("hash-of-")


def test_secure_boot_off_does_nothing(mok):
    (mok.state / "sb").write_text("SecureBoot disabled\n")
    rc, out = mok("/keys/a.der")
    assert rc == 0 and "Secure Boot is off" in out
    assert not (mok.state / "pending").exists()


def test_a_new_key_prints_the_code_mokutil_was_given(mok):
    rc, out = mok("/keys/a.der")
    assert rc == 0
    assert code_in(out) == auth_code(mok.state)
    assert "REPLACES" not in out


def test_a_second_key_in_one_run_says_its_code_replaces_the_first(mok):
    _, first = mok("/keys/a.der")
    rc, second = mok("/keys/b.der")
    assert rc == 0 and "REPLACES" in second
    assert code_in(second) == auth_code(mok.state) != code_in(first)


def test_a_key_already_waiting_repeats_the_code_that_still_works(mok):
    _, first = mok("/keys/a.der")
    rc, again = mok("/keys/a.der")
    assert rc == 0 and code_in(again) is None
    assert f"The code is still: {auth_code(mok.state)}" in again
    assert code_in(first) == auth_code(mok.state)


def test_a_key_waiting_from_an_earlier_run_never_gets_a_made_up_code(mok):
    (mok.state / "pending").write_text("/keys/a.der\n")
    rc, out = mok("/keys/a.der")
    assert rc == 0 and code_in(out) is None and "Lost it?" in out
    assert not (mok.state / "auth").exists()


def test_an_enrolled_key_is_left_alone(mok):
    (mok.state / "enrolled").write_text("/keys/a.der\n")
    rc, out = mok("/keys/a.der", "ELRepo")
    assert rc == 0 and "already trusts ELRepo's key" in out
    assert not (mok.state / "pending").exists()


def test_a_blocked_key_stops_the_step(mok):
    (mok.state / "blocked").write_text("/keys/a.der\n")
    rc, out = mok("/keys/a.der")
    assert rc == 1 and "cannot be enrolled" in out and "blocked in dbx" in out
