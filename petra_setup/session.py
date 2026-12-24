# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""One shell, on one pseudo-terminal, that the window runs every command in.

Why one shell and a terminal of its own: sudo remembers a password per terminal session.
Running each command in a fresh process would ask for the password again every time.
With one session, you are asked once and sudo's own timeout (five minutes by default)
decides when to ask again, exactly as in a terminal.

How the password is asked: every `sudo` in a command is really `sudo -A`, which makes
sudo start a small helper (askpass.py) that shows the password box. The password goes
from that box straight to sudo. This program never reads it, holds it or logs it.

Nothing here needs Qt. The window watches `fileno()` and calls `read()`.
"""

from __future__ import annotations

import codecs
import fcntl
import os
import pty
import re
import shlex
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import termios
from pathlib import Path

MARK = "\x1ePETRA-DONE:"
DONE = re.compile(r"(?:\r*\n)?\x1ePETRA-DONE:(\d+)\x1e\r*\n?")
LINE_END = re.compile(r"\r*\n\Z|\r+\Z")
# colour and cursor escapes, which a plain text view cannot show
ESCAPES = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-Z\\-_]")

# The loop the shell runs: read a script's path, run it strictly, report how it ended.
# `trap : INT` lets Stop (Ctrl+C) end the command without ending this loop.
LOOP = r"""
trap : INT
while IFS= read -r script; do
    bash -e -o pipefail "$script" </dev/null
    printf '\n\036PETRA-DONE:%s\036\n' "$?"
done
"""


class ShellSession:
    def __init__(self, askpass: list[str] | None = None, cols: int = 110) -> None:
        self.askpass = askpass
        self.cols = cols
        self.master = -1
        self.proc: subprocess.Popen | None = None
        self.work: tempfile.TemporaryDirectory | None = None
        self._pending = ""
        self._after_marker = False
        self._count = 0
        # a read can end in the middle of a character of more than one byte ("é", "✓")
        self._decode = codecs.getincrementaldecoder("utf-8")(errors="replace").decode

    # ------------------------------------------------------------------- lifecycle
    def start(self) -> None:
        if self.alive():
            return
        self.close()
        runtime = os.environ.get("XDG_RUNTIME_DIR")
        self.work = tempfile.TemporaryDirectory(
            prefix="petra-setup-", dir=runtime if runtime and os.path.isdir(runtime) else None)
        work = Path(self.work.name)
        os.chmod(work, 0o700)
        env = dict(os.environ)
        # a private folder for downloads, and the helper scripts copied out of the package
        # (see engine.stage_helpers for why they are copied)
        from .engine import stage_helpers
        env["PETRA_WORK"] = str(work)
        env["PETRA_HELPERS"] = str(stage_helpers(work))
        env.update({"TERM": "dumb", "FLATPAK_FANCY_OUTPUT": "0", "NO_COLOR": "1",
                    "SYSTEMD_PAGER": "", "PAGER": "cat", "GIT_TERMINAL_PROMPT": "0",
                    "DNF_COLOR": "0"})
        real_sudo = shutil.which("sudo")
        if real_sudo:
            ask = self.askpass or default_askpass()
            helper = work / "askpass"
            helper.write_text("#!/bin/sh\nexec " + " ".join(shlex.quote(a) for a in ask)
                              + ' "$@"\n')
            helper.chmod(0o700)
            shim_dir = work / "bin"
            shim_dir.mkdir()
            shim = shim_dir / "sudo"
            shim.write_text(f'#!/bin/sh\nexec {shlex.quote(real_sudo)} -A "$@"\n')
            shim.chmod(0o700)
            env["SUDO_ASKPASS"] = str(helper)
            env["PATH"] = f"{shim_dir}:{env.get('PATH', '/usr/bin:/bin')}"
        self.master, slave = pty.openpty()
        attrs = termios.tcgetattr(slave)
        attrs[3] &= ~termios.ECHO          # do not echo the script paths we send
        termios.tcsetattr(slave, termios.TCSANOW, attrs)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 40, self.cols, 0, 0))
        # setsid -c: a new session whose controlling terminal is this pseudo-terminal
        self.proc = subprocess.Popen(
            ["setsid", "-c", "bash", "--noprofile", "--norc", "-c", LOOP],
            stdin=slave, stdout=slave, stderr=slave, env=env, close_fds=True,
            cwd=os.path.expanduser("~"))
        os.close(slave)
        os.set_blocking(self.master, False)
        self._pending = ""
        self._decode = codecs.getincrementaldecoder("utf-8")(errors="replace").decode

    def alive(self) -> bool:
        return self.proc is not None and self.proc.poll() is None and self.master >= 0

    def fileno(self) -> int:
        return self.master

    def close(self) -> None:
        if self.proc is not None and self.proc.poll() is None:
            try:
                os.killpg(os.getpgid(self.proc.pid), signal.SIGHUP)
            except (OSError, ProcessLookupError):
                pass
            try:
                self.proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if self.master >= 0:
            try:
                os.close(self.master)
            except OSError:
                pass
        if self.work is not None:
            self.work.cleanup()
        self.master, self.proc, self.work = -1, None, None

    # ------------------------------------------------------------------- commands
    def run(self, text: str) -> None:
        """Start one command. Its output and its end arrive through read()."""
        self.start()
        self._count += 1
        script = Path(self.work.name) / f"command-{self._count}.sh"
        script.write_text(text + "\n")
        script.chmod(0o700)
        os.write(self.master, (str(script) + "\n").encode())

    def interrupt(self) -> None:
        """What Ctrl+C does in a terminal: SIGINT to the running command, root or not."""
        if self.alive():
            try:
                os.write(self.master, b"\x03")
            except OSError:
                pass

    def read(self) -> list[tuple[str, object]]:
        """Whatever has arrived: ("out", text) pieces and ("done", exit code)."""
        events: list[tuple[str, object]] = []
        try:
            data = os.read(self.master, 65536)
        except BlockingIOError:
            return events
        except OSError:
            data = b""
        if not data:  # the shell is gone (the terminal's other end closed)
            events.append(("closed", self.proc.poll() if self.proc else None))
            return events
        text = self._pending + self._decode(data)
        self._pending = ""
        if self._after_marker:   # the marker's own line end, arriving late
            if text.strip("\r") == "":
                self._pending = text
                return events
            text = re.sub(r"\A\r*\n", "", text, count=1)
            self._after_marker = False
        while True:
            found = DONE.search(text)
            if not found:
                break
            if found.start():
                events.append(("out", clean(text[:found.start()])))
            events.append(("done", int(found.group(1))))
            text = text[found.end():]
            if not found.group(0).endswith("\n"):
                if text.strip("\r") == "":
                    self._after_marker, text = True, ""
                else:
                    text = re.sub(r"\A\r*\n", "", text, count=1)
        # keep back anything that could be the start of a marker split across two reads
        cut = text.rfind("\x1e")
        if cut != -1:
            text, self._pending = text[:cut], text[cut:]
        # ...and a final line end: the marker brings one of its own, which must not show
        # up as a blank line when it arrives a moment before the marker does. A final \r
        # waits too: it may be the first half of a \r\n.
        end = LINE_END.search(text)
        if end:
            text, self._pending = text[:end.start()], end.group(0) + self._pending
        if text:
            events.append(("out", clean(text)))
        return events


def clean(text: str) -> str:
    """Terminal output as plain text: no escape codes, and \\r\\n as \\n. A lone \\r is
    kept: it means "go back to the start of this line" (a progress bar redrawing)."""
    # \r+\n, not just \r\n: sudo relays its command's output through a second
    # pseudo-terminal, and the two together turn every line end into \r\r\n
    return re.sub(r"\r+\n", "\n", ESCAPES.sub("", text))


def default_askpass() -> list[str]:
    """How to start our own password box from outside this process: the same Python,
    isolated from the environment, pointed at this package wherever it is installed."""
    parent = str(Path(__file__).resolve().parent.parent)
    code = f"import sys; sys.path.insert(0, {parent!r}); from petra_setup.askpass import main; main()"
    return [sys.executable, "-I", "-c", code]
