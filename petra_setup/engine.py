# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The part between the catalog and the screen: values, states, plans and scripts.

Nothing here draws anything and nothing here changes the system. The Planner answers
"what state is this step in", "what exactly would run", and "in what order". The CLI and
the window ask it the same questions, so they always agree.
"""

from __future__ import annotations

import datetime
import ipaddress
import os
import re
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path

from . import __version__, edition
from .catalog import BY_ID, GROUPS, PRESET_BY_KEY, Cmd, Param, Step, for_edition
from .stepkit import EL_BACKFILL, PLATFORM_NAMES, alternatives
from .system import SysInfo

SHELL = ["bash", "-e", "-o", "pipefail"]   # every command runs as: bash -e -o pipefail -c
PLACEHOLDER = re.compile(r"@\{([a-z_]+|helper:[a-z0-9_.-]+)\}")
HOSTNAME = re.compile(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?")
SIZE = re.compile(r"(\d{1,5}(?:\.\d{1,2})?)\s*([GgTt])(?:i?[Bb])?")
HELPERS = Path(__file__).resolve().parent / "helpers"

# state codes, in the order a person cares about them
DONE, RESTART, READY, INPUT, BLOCKED, NA = "done", "restart", "ready", "input", "blocked", "na"
STATE_WORDS = {
    DONE: "done", RESTART: "restart needed", READY: "ready", INPUT: "needs a value",
    BLOCKED: "not yet", NA: "not for this computer",
}


class ParamError(ValueError):
    """A value is missing or not acceptable. The message is written for the person."""


@dataclass(frozen=True)
class State:
    code: str
    reason: str = ""

    @property
    def runnable(self) -> bool:
        return self.code in (READY, RESTART, DONE)


def state_dir() -> Path:
    base = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    return Path(base) / "petra-setup"


def config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return Path(base) / "petra-setup"


# ---------------------------------------------------------------------------- values
def validate(param: Param, value: str, info: SysInfo) -> str:
    """The value, cleaned up, or ParamError. Everything accepted here is safe to hand to
    shlex.quote and put into a root command: no control characters, no surprises."""
    value = (value or "").strip()
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ParamError(f"{param.label}: control characters are not allowed.")
    if param.kind == "confirm":
        if value != param.pattern:
            raise ParamError(f"{param.label}. Type {param.pattern} exactly, in capitals.")
        return value
    if param.kind == "multichoice":
        allowed = [v for v, _ in choices(param, info)]
        picked = value.split()
        if len(picked) < param.min_count:
            raise ParamError(f"{param.label}: pick at least {param.min_count}.")
        if len(set(picked)) != len(picked) or any(v not in allowed for v in picked):
            raise ParamError(f"{param.label}: pick from the list.")
        return picked
    if param.kind == "text":
        if not re.fullmatch(param.pattern or r".+", value):
            hint = f" For example: {param.example}" if param.example else ""
            raise ParamError(f"{param.label}: that value is not accepted.{hint}"
                             if value else f"{param.label} is needed.{hint}")
        return value
    if not value:
        hint = f" For example: {param.example}" if param.example else ""
        raise ParamError(f"{param.label} is needed.{hint}")
    try:
        if param.kind == "hostname":
            if not HOSTNAME.fullmatch(value):
                raise ValueError
            return value
        if param.kind == "ipv4":
            return str(ipaddress.IPv4Address(value))
        if param.kind == "ipv4_prefix":
            iface = ipaddress.IPv4Interface(value)
            if "/" not in value or iface.network.prefixlen in (0, 32):
                raise ValueError
            return str(iface)
        if param.kind == "cidr":
            net = ipaddress.IPv4Network(value, strict=False)
            if net.prefixlen < 8:
                raise ValueError  # "allow the whole internet" is never what was meant
            return str(net)
    except ValueError:
        examples = {"hostname": "petra", "ipv4": "192.168.1.1",
                    "ipv4_prefix": "192.168.1.240/24", "cidr": "192.168.1.0/24"}
        raise ParamError(f"{param.label}: '{value}' is not valid. For example: "
                         f"{param.example or examples[param.kind]}") from None
    if param.kind == "dir":
        if not value.startswith("/") or ".." in value.split("/"):
            raise ParamError(f"{param.label}: give the full path, starting with /.")
        if not info.demo and not os.path.isdir(value):
            raise ParamError(f"{param.label}: {value} is not a folder on this computer.")
        return value.rstrip("/") or "/"
    if param.kind == "choice":
        allowed = [v for v, _ in choices(param, info)]
        if value not in allowed:
            raise ParamError(f"{param.label}: pick one from the list.")
        return value
    if param.kind == "size":
        if value.lower() == "all":
            return "all"
        found = SIZE.fullmatch(value)
        if not found or float(found.group(1)) <= 0:
            raise ParamError(f"{param.label}: give a size such as 50G or 1.5T, or 'all'.")
        return found.group(1) + found.group(2).upper()
    raise ParamError(f"{param.label}: unknown kind of value ({param.kind}).")


def choices(param: Param, info: SysInfo) -> list[tuple[str, str]]:
    """What a choice or multichoice parameter offers: a fixed list, or what the computer
    has right now (drives, mount points, pools)."""
    if param.choices:
        return list(param.choices)
    return list(getattr(info, param.choices_from)()) if param.choices_from else []


def render(text: str, values: dict) -> str:
    """Put values into a command, each shell-quoted. A list becomes one quoted word per
    item. @{helper:NAME} becomes the path of a script shipped in petra_setup/helpers, as
    staged for this run. Unknown names are an error."""
    def put(match: re.Match) -> str:
        key = match.group(1)
        if key.startswith("helper:"):
            name = key[7:]
            if not (HELPERS / name).is_file():
                raise ParamError(f"Phosphor Petra Installer is missing its file {name}.")
            return f'"$PETRA_HELPERS"/{name}'
        if key not in values:
            raise ParamError(f"no value for {key}")
        if isinstance(values[key], (list, tuple)):
            return " ".join(shlex.quote(str(v)) for v in values[key])
        return shlex.quote(str(values[key]))
    return PLACEHOLDER.sub(put, text)


def helpers_in(steps: list[Step]) -> list[str]:
    """The helper scripts these steps use, in a stable order."""
    names: set[str] = set()
    for step in steps:
        for cmd in step.commands:
            names |= {m.group(1)[7:] for m in PLACEHOLDER.finditer(cmd.run)
                      if m.group(1).startswith("helper:")}
    return sorted(names)


def stage_helpers(folder: Path) -> Path:
    """Copy the helper scripts into a folder of this run's own, and return it.

    Not used where they lie: inside a running AppImage they sit on a FUSE mount that
    only this user can read, and `sudo bash <asset>` would fail with 'Permission
    denied' for root. A plain copy in the run's private folder works for both."""
    out = folder / "helpers"
    out.mkdir(mode=0o700, exist_ok=True)
    for src in HELPERS.iterdir():
        if src.is_file():
            dst = out / src.name
            dst.write_bytes(src.read_bytes())
            dst.chmod(0o755 if src.suffix in ("", ".sh") else 0o644)
    return out


def run_check(text: str, timeout: float = 10.0) -> bool:
    """True if a read-only check passes. A missing tool or a hang counts as 'not done'."""
    try:
        out = subprocess.run(["bash", "-c", text], capture_output=True, timeout=timeout,
                             stdin=subprocess.DEVNULL, env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError):
        return False
    return out.returncode == 0


# --------------------------------------------------------------------------- planner
class Planner:
    def __init__(self, info: SysInfo, which: str | None = None, checker=run_check):
        self.info = info
        self.edition = which or edition.current()
        self._platform = None
        self._load_steps()
        self.values: dict[str, str] = {}      # "step.key" -> what the person typed
        self.accepted: set[str] = set()       # non-free steps whose terms were accepted
        self._checker = checker
        self._cache: dict[str, State] = {}

    def _load_steps(self) -> None:
        """Each step as it runs on this platform (its Fedora commands on Fedora, say).
        Done again when the platform changes: the window starts before it has looked at
        the computer, and must not keep the Rocky forms on Fedora."""
        if self._platform == self.info.platform:
            return
        self._platform = self.info.platform
        self.steps: list[Step] = [s.on_platform(self.info.platform)
                                  for s in for_edition(self.edition)]
        self.by_id = {s.id: s for s in self.steps}
        self.ids = set(self.by_id)

    def here(self, step: Step) -> Step:
        """The form of a step that runs on this computer's platform."""
        return self.by_id.get(step.id) or step.on_platform(self.info.platform)

    def for_here(self, sid: str) -> bool:
        """Whether a step is written for this platform (always, when the platform is not
        one Phosphor Petra Installer knows: then nothing runs, and everything can still be read)."""
        return not self.info.platform or self.info.platform in BY_ID[sid].platforms

    def needed(self, requirement: str) -> list[str]:
        """The alternatives of a requirement that count here: in this edition and written
        for this platform. Empty means the requirement falls away (EPEL on Fedora)."""
        return [a for a in alternatives(requirement) if a in self.ids and self.for_here(a)]

    # -------------------------------------------------------------------- values
    def raw(self, step: Step, param: Param) -> str:
        """What the person typed, else a detected or fixed default."""
        typed = self.values.get(f"{step.id}.{param.key}")
        if typed is not None:
            return typed
        if param.default_from:
            return str(getattr(self.info, param.default_from, "") or "")
        return param.default

    def set(self, step_id: str, key: str, value: str) -> None:
        self.values[f"{step_id}.{key}"] = value
        self._cache.pop(step_id, None)

    def resolved(self, step: Step) -> dict:
        """Every value a step's commands use: validated, plus the derived ones."""
        step = self.here(step)
        values = {p.key: validate(p, self.raw(step, p), self.info) for p in step.params}
        if step.derive:
            try:
                values.update(step.derive(values, self.info))
            except ValueError as exc:
                raise ParamError(str(exc)) from None
        return values

    def commands(self, step: Step) -> list[Cmd]:
        step = self.here(step)
        values = self.resolved(step)
        return [Cmd(render(c.run, values), c.note, c.interactive) for c in step.commands]

    def preview(self, step: Step) -> list[Cmd]:
        """Commands for display: real values where known, <name> where not yet."""
        step = self.here(step)
        try:
            return self.commands(step)
        except ParamError:
            def show(m: re.Match) -> str:
                key = m.group(1)
                return f'"$PETRA_HELPERS"/{key[7:]}' if key.startswith("helper:") else f"<{key}>"
            return [Cmd(PLACEHOLDER.sub(show, c.run), c.note, c.interactive)
                    for c in step.commands]

    # -------------------------------------------------------------------- states
    def refresh(self, info: SysInfo | None = None) -> None:
        if info is not None:
            self.info = info
            self._load_steps()
        self._cache.clear()

    def own_state(self, step: Step) -> State:
        if step.id in self._cache:
            return self._cache[step.id]
        state = self._own_state(step)
        self._cache[step.id] = state
        return state

    def _own_state(self, step: Step) -> State:
        step = self.here(step)
        if not self.for_here(step.id):
            if step.id in EL_BACKFILL:
                return State(NA, f"{PLATFORM_NAMES[self.info.platform]} has what this brings "
                                 "to Enterprise Linux already.")
            return State(NA, f"Not for {PLATFORM_NAMES.get(self.info.platform, 'this system')}"
                             " yet: this step is written and tested for "
                             + " and ".join(PLATFORM_NAMES[p] for p in step.platforms) + ".")
        values, problem = None, ""
        try:
            values = self.resolved(step)
        except ParamError as exc:
            problem = str(exc)
        # done already? (never in demo mode: nothing on this computer is being asked)
        if step.check and values is not None and not self.info.demo and not step.repeatable:
            if self._checker(render(step.check, values)):
                if step.live_check and not self._checker(step.live_check):
                    return State(RESTART, "Installed. Restart the computer to start using it.")
                return State(DONE, "Already in place.")
        if step.when:
            code, reason = step.when(self.info)
            if code:
                return State(code, reason)
        if problem:
            return State(INPUT, problem)
        return State(READY)

    def state(self, step: Step) -> State:
        """A step's state, taking what it needs first into account."""
        step = self.here(step)
        own = self.own_state(step)
        if own.code not in (READY, INPUT):
            return own
        for need in step.requires:
            alts = self.needed(need)
            if not alts:
                continue
            others = [self.state(self.here(BY_ID[a])) for a in alts]
            if all(o.code in (BLOCKED, NA) for o in others):
                names = " or ".join(f"'{self.here(BY_ID[a]).title}'" for a in alts)
                return State(BLOCKED, f"Needs {names} first. {others[0].reason}")
        return own

    # --------------------------------------------------------------------- plans
    def plan(self, wanted: list[str]) -> list[Step]:
        """The wanted steps plus whatever they need that is not done, in catalog order."""
        need: set[str] = set()
        for sid in wanted:
            if sid not in self.ids:
                raise ParamError(f"There is no step called '{sid}' in this edition.")
        for a in wanted:
            for b in BY_ID[a].conflicts:
                if b in wanted:
                    raise ParamError(f"'{BY_ID[a].title}' and '{BY_ID[b].title}' cannot both "
                                     "be installed. Pick one.")

        def add(sid: str) -> None:
            if sid in need or sid not in self.ids:
                return
            need.add(sid)
            for req in self.here(BY_ID[sid]).requires:
                alts = self.needed(req)
                if not alts or any(a in need or a in wanted or
                                   self.own_state(self.here(BY_ID[a])).code in (DONE, RESTART)
                                   for a in alts):
                    continue
                # the first one this computer can use: NVIDIA's own driver, say, unless
                # Secure Boot blocks it and ELRepo's signed one can go in instead
                usable = [a for a in alts if self.state(self.here(BY_ID[a])).code not in (BLOCKED, NA)]
                add((usable or alts)[0])
        for sid in wanted:
            add(sid)
        # what a requirement brought in may clash with what was ticked, or with what is
        # already installed (one NVIDIA driver over the other)
        for sid in need:
            for other in BY_ID[sid].conflicts:
                if other in need:
                    raise ParamError(f"'{BY_ID[sid].title}' and '{BY_ID[other].title}' "
                                     "cannot both be installed. Pick one.")
                if other in self.ids and self.own_state(self.here(BY_ID[other])).code in (DONE, RESTART) \
                        and self.own_state(self.here(BY_ID[sid])).code not in (DONE, RESTART):
                    raise ParamError(f"'{BY_ID[other].title}' is installed, so "
                                     f"'{BY_ID[sid].title}' cannot be. Undo it first (its "
                                     "Details say how).")
        return [s for s in self.steps if s.id in need]

    def lasting(self, steps: list[Step]) -> list[Step]:
        """The steps of a plan, not yet done, whose effects last beyond the run in ways
        worth knowing before saying yes: what they change for later (Step.afterwards)."""
        return [s for s in steps if self.here(s).afterwards
                and self.state(s).code in (READY, INPUT)]

    def safety_first(self, steps: list[Step]) -> list[Step]:
        """The same steps, with a restore point taken first when restore points are set up
        here and something in the plan changes the system (runs sudo). Not in demo mode,
        not twice, and not when the plan is only the restore point itself."""
        rp = BY_ID.get("restore-point-now")
        if (rp is None or rp.id not in self.ids or not self.info.restore_points
                or self.info.demo):
            return steps
        rest = [s for s in steps if s.id != rp.id]
        if not any("sudo " in c.run for s in rest for c in s.commands):
            return steps
        return [rp] + rest

    def added_by_plan(self, wanted: list[str]) -> list[Step]:
        return [s for s in self.plan(wanted) if s.id not in wanted]

    def recommended(self) -> list[str]:
        """What a fresh machine starts with ticked: the recommended steps that apply."""
        out = []
        for s in self.steps:
            hostname = s.id == "hostname" and self.info.needs_hostname
            if (s.recommended or hostname) and not s.destructive and \
                    self.state(s).code in (READY, INPUT) and \
                    not any(c in out for c in s.conflicts):
                out.append(s.id)
        return out

    def preset(self, key: str) -> list[str]:
        """The steps of a preset that are in this edition, apply to this computer and are
        not done yet. Never a destructive step (tests/test_catalog.py)."""
        if key not in PRESET_BY_KEY:
            raise ParamError(f"There is no preset called '{key}'. Presets: "
                             + ", ".join(PRESET_BY_KEY) + ".")
        wanted = set(PRESET_BY_KEY[key][3])
        out: list[str] = []
        for s in self.steps:
            if (s.id in wanted and not s.destructive and self.state(s).code in (READY, INPUT)
                    and not any(c in out for c in s.conflicts)):
                out.append(s.id)
        return out

    def needs_terms(self, steps: list[Step]) -> list[Step]:
        return [s for s in steps if s.needs_terms and s.id not in self.accepted]

    # ------------------------------------------------------------------- scripts
    def script(self, wanted: list[str]) -> str:
        """The plan as a bash script a person can read, keep, and run by hand."""
        steps = self.plan(wanted)
        when = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        out = [
            "#!/usr/bin/env bash",
            "# SPDX-License-Identifier: GPL-3.0-or-later",
            f"# Written by Phosphor Petra Installer {__version__} ({edition.name(self.edition)}) on {when}.",
            "#",
            "# Read it before you run it. Run it as your own user, not as root: it calls",
            "# sudo itself where a command needs it. A step that is already done is skipped,",
            "# so it is safe to run again. It stops at the first command that fails.",
            "set -eo pipefail",
            "",
            'if [ "$(id -u)" -eq 0 ]; then echo "Run this as your own user, not root."; exit 1; fi',
            "step() { printf '\\n\\033[1m== %s ==\\033[0m\\n' \"$1\"; }",
            "# A private folder for this run: downloads, and the helper scripts below.",
            'PETRA_WORK=$(mktemp -d)',
            "trap 'rm -rf \"$PETRA_WORK\"' EXIT",
            'PETRA_HELPERS="$PETRA_WORK/helpers"',
            'mkdir "$PETRA_HELPERS"',
            "export PETRA_WORK PETRA_HELPERS",
        ]
        for name in helpers_in(steps):
            body = (HELPERS / name).read_text()
            marker = "PETRA_HELPER_END"
            if any(line.strip() == marker for line in body.splitlines()):
                raise ParamError(f"{name} contains its own end marker")
            out += ["", f"# Helper script {name}, shipped with Phosphor Petra Installer "
                        f"(petra_setup/helpers/{name}).",
                    f"cat > \"$PETRA_HELPERS/{name}\" <<'{marker}'"]
            out += body.rstrip("\n").splitlines()
            out += [marker]
        nonfree = [s for s in steps if s.nonfree]
        encumbered = [s for s in steps if s.encumbered]
        if nonfree:
            out += ["", "# This script fetches software that is NOT free software. Running it",
                    "# means you accept each publisher's terms:"]
            out += [f"#   {s.title}: {s.terms_url}" for s in nonfree]
        if encumbered:
            out += ["", "# This script installs free software that implements formats covered by",
                    "# patents in some countries. Whether that matters where you live is yours",
                    "# to decide:"]
            out += [f"#   {s.title}: {s.terms_url}" for s in encumbered]
        later = [s for s in steps if s.afterwards]
        if later:
            out += ["", "# These steps change things for later (each one says what, below):"]
            out += [f"#   {s.title}" for s in later]
        dangerous = [s for s in steps if s.destructive]
        if dangerous:
            out += ["", "# DANGER: this script contains steps that ERASE DATA or cannot be undone:"]
            out += [f"#   {s.title} ({s.danger_words.lower()})" for s in dangerous]
        for step in steps:
            out += ["", f"# {'-' * 76}", f"# {step.title}  [{step.license}]"]
            out += [f"# {line}" for line in _wrap(step.why, 86)]
            out.append(f"step {shlex.quote(step.title)}")
            try:
                values = self.resolved(step)
            except ParamError as exc:
                out += [f"# SKIPPED: {exc}", f"echo {shlex.quote('Skipped: ' + str(exc))}"]
                continue
            body = []
            for cmd in step.commands:
                if cmd.note:
                    body += [f"  # {line}" for line in _wrap(cmd.note, 84)]
                body += ["  " + line if line else "" for line in
                         render(cmd.run, values).splitlines()]
            body = _heredoc_safe(body)
            if step.check and not step.repeatable:
                out.append(f"if ( {render(step.check, values)} ) >/dev/null 2>&1; then")
                out.append('  echo "Already in place."')
                out.append("else (")
                out += body
                out += [")", "fi"]
            else:
                out += ["("] + body + [")"]
            if step.reboot:
                out.append('echo "Restart the computer before the steps that depend on this."')
            for line in step.afterwards:
                out += [f"# Later: {w}" if i == 0 else f"#        {w}"
                        for i, w in enumerate(_wrap(line, 78))]
        out += ["", 'printf \'\\nAll done.\\n\'', ""]
        return "\n".join(out)


def _heredoc_safe(lines: list[str]) -> list[str]:
    """Indenting a here-document would change the file it writes and hide its end marker,
    so those lines go back to the left margin."""
    out, marker = [], None
    for line in lines:
        if marker is not None:
            out.append(line[2:] if line.startswith("  ") else line)
            if line.strip() == marker:
                marker = None
            continue
        out.append(line)
        found = re.search(r"<<-?\s*'?([A-Za-z_]+)'?\s*$", line)
        if found:
            marker = found.group(1)
    return out


def _wrap(text: str, width: int) -> list[str]:
    import textwrap
    out: list[str] = []
    for para in text.split("\n"):
        out += textwrap.wrap(para, width, break_on_hyphens=False) or [""]
    return out


# -------------------------------------------------------------------------- profiles
def save_profile(path: str, selected: list[str], values: dict[str, str]) -> None:
    """A profile is the ticked steps and the typed values, as a small TOML file. It never
    holds a password, and accepting a publisher's terms is never saved: each person on
    each computer is asked. A step that erases data or cannot be undone is never saved,
    nor are its values: a drive's name on one computer means nothing on another, and
    a profile must never be able to erase anything (docs/DECISIONS.md, D-34)."""
    def quote(text: str) -> str:
        return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'
    risky = {s.id for s in BY_ID.values() if s.destructive}
    selected = [s for s in selected if s not in risky]
    values = {k: v for k, v in values.items() if k.split(".", 1)[0] not in risky}
    lines = ["# Phosphor Petra Installer profile. Use it with: petra-setup run --profile THIS_FILE",
             "steps = [" + ", ".join(quote(s) for s in selected) + "]", "", "[values]"]
    lines += [f"{quote(k)} = {quote(v)}" for k, v in sorted(values.items()) if v]
    Path(path).write_text("\n".join(lines) + "\n")


def load_profile(path: str) -> tuple[list[str], dict[str, str]]:
    import tomllib
    try:
        data = tomllib.loads(Path(path).read_text())
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ParamError(f"Could not read the profile {path}: {exc}") from None
    steps, values = data.get("steps", []), data.get("values", {})
    if not isinstance(steps, list) or not isinstance(values, dict):
        raise ParamError(f"{path} is not a Phosphor Petra Installer profile.")
    risky = [str(s) for s in steps if str(s) in BY_ID and BY_ID[str(s)].destructive]
    if risky:
        raise ParamError(f"{path} lists {', '.join(risky)}, which erase data or cannot be "
                         "undone. Profiles may not hold those steps; pick them by hand.")
    return [str(s) for s in steps], {str(k): str(v) for k, v in values.items()}


# ------------------------------------------------------------------------------- log
class Log:
    """One plain-text file per run, in ~/.local/state/petra-setup: what ran and how it
    ended. Never a password: Phosphor Petra Installer does not see one (see askpass.py)."""

    def __init__(self) -> None:
        self.path: Path | None = None
        try:
            folder = state_dir()
            folder.mkdir(parents=True, exist_ok=True)
            # keep the newest 50 runs' logs; older ones go
            for old in sorted(folder.glob("run-*.log"))[:-49]:
                old.unlink(missing_ok=True)
            stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            self.path = folder / f"run-{stamp}.log"
            self.write(f"Phosphor Petra Installer {__version__} ({edition.current()})")
        except OSError:
            self.path = None

    def write(self, text: str) -> None:
        if self.path is None:
            return
        try:
            with open(self.path, "a", errors="replace") as fh:
                fh.write(text if text.endswith("\n") else text + "\n")
        except OSError:
            pass


def group_title(group: str) -> str:
    return next((title for key, title, _ in GROUPS if key == group), group)
