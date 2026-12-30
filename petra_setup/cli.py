# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Phosphor Petra Installer in a terminal: the same steps as the window, one prompt at a time.

Commands run attached to your terminal, so sudo asks for its password there as it
always does, and you see exactly what any tool prints.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from . import CREDIT, __version__, edition, system, verify
from .catalog import BY_ID, GROUPS, PRESETS, RETIRED, Step
from .engine import (BLOCKED, DONE, INPUT, NA, READY, RESTART, SHELL, STATE_WORDS, Log,
                     ParamError, Planner, _wrap, choices, current, load_profile, stage_helpers,
                     state_words,
                     validate)

_TTY = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
# Phosphor MODERN's colours, as 24-bit terminal colours
_C = {"accent": "38;2;138;180;255", "dim": "38;2;115;123;138", "green": "38;2;74;222;128",
      "amber": "38;2;242;178;92", "red": "38;2;242;107;107", "you": "38;2;242;201;138",
      "bold": "1"}
_STATE_COLOR = {DONE: "green", RESTART: "amber", READY: "accent", INPUT: "you",
                BLOCKED: "dim", NA: "dim"}


def c(text: str, color: str) -> str:
    return f"\033[{_C[color]}m{text}\033[0m" if _TTY else text


def say(text: str = "", indent: int = 0, color: str | None = None, width: int = 88) -> None:
    for line in _wrap(text, width - indent) or [""]:
        print(" " * indent + (c(line, color) if color else line))


def tags(step: Step) -> str:
    out = ""
    if step.nonfree:
        out += c("  non-free", "amber")
    if step.encumbered:
        out += c("  patents", "amber")
    if step.destructive:
        out += c("  " + step.danger_words, "red")
    return out


def ask(question: str, default: str = "") -> str:
    try:
        answer = input(question).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        raise SystemExit(130) from None
    return answer or default


# ------------------------------------------------------------------------- read-only
def header(planner: Planner) -> None:
    print(c(f"{edition.name(planner.edition)} {__version__}", "bold")
          + c("  " + CREDIT, "dim"))
    if planner.info.demo:
        say("Demo mode: a made-up Rocky workstation. Nothing will run.", color="amber")


def cmd_check(planner: Planner) -> int:
    header(planner)
    print()
    for key, value in planner.info.summary():
        print(f"  {c(key.ljust(15), 'dim')} {value}")
    for text in planner.info.blockers():
        print()
        say("STOP  " + text, 2, "red")
    for text in planner.info.warnings():
        print()
        say("NOTE  " + text, 2, "amber")
    return 0


def cmd_list(planner: Planner) -> int:
    header(planner)
    for key, title, about in GROUPS:
        steps = [s for s in planner.steps if s.group == key]
        if not steps:
            continue
        print("\n" + c(title, "bold") + c("  " + about, "dim"))
        for s in steps:
            st = planner.state(s)
            mark = c(state_words(s, st).ljust(22), _STATE_COLOR[st.code])
            print(f"  {s.id.ljust(20)} {mark} {s.title}{tags(s)}")
        shown = [s.id for s in planner.steps if key in s.shown_in]
        if shown:
            say("From the Phosphor suite: " + ", ".join(shown), 2, "dim")
    print()
    say("petra-setup show STEP explains one. petra-setup run STEP... runs them.", color="dim")
    return 0


def show_step(planner: Planner, step: Step, brief: bool = False) -> None:
    st = planner.state(step)
    print("\n" + c(step.title, "bold") + "  "
          + c(state_words(step, st), _STATE_COLOR[st.code]))
    if st.reason:
        say(st.reason, 2, _STATE_COLOR[st.code])
    if step.destructive:
        say(f"{step.danger_words}. It asks you to type a word to confirm, every time.", 2, "red")
    if step.unsupported:
        say("NOT SUPPORTED BY ITS PUBLISHER: " + step.unsupported, 2, "amber")
    if step.untested:
        say("NOT YET TESTED ON A REAL COMPUTER: " + step.untested, 2, "amber")
    say(step.why, 2)
    print("  " + c("Licence: ", "dim") + step.license
          + (c("   NOT free software", "amber") if step.nonfree else "")
          + (c("   patent-encumbered", "amber") if step.encumbered else ""))
    if step.needs_terms:
        print("  " + c("Terms:   ", "dim") + step.terms_url)
    if brief:
        return
    if step.source_url:
        print("  " + c("Source:  ", "dim") + step.source_url)
    if step.requires:
        needs = ", ".join(" or ".join(BY_ID[a].title for a in r.split("|"))
                          for r in step.requires)
        print("  " + c("Needs:   ", "dim") + needs)
    for p in step.params:
        value = planner.raw(step, p) or c("(not set)", "you")
        print("  " + c(f"{p.label}: ", "dim") + value
              + c(f"   --set {step.id}.{p.key}=...", "dim"))
        if p.kind in ("choice", "multichoice"):
            for v, label in choices(p, planner.info):
                print("      " + c(v, "you") + c(f"  {label}", "dim"))
    print("\n  " + c("Commands", "dim"))
    for cmd in planner.preview(step):
        for line in _wrap(cmd.note, 80) if cmd.note else []:
            print("    " + c("# " + line, "dim"))    # each line a comment: it gets copied
        for line in cmd.run.splitlines():
            print("    " + c(line, "you"))
    if step.check:
        print("\n  " + c("How Phosphor Petra Installer tells it is done", "dim"))
        print("    " + c(step.check, "dim"))
    if step.afterwards:
        print("\n  " + c("What this changes for later", "amber"))
        for line in step.afterwards:
            say("- " + line, 4)
    if step.notes:
        print("\n  " + c("Good to know", "dim"))
        for note in step.notes:
            lines = note.split("\n")
            say("- " + lines[0], 4)
            for extra in lines[1:]:
                print("      " + extra)
    if step.undo:
        print("\n  " + c("To undo", "dim"))
        for line in step.undo:
            print("    " + line)


def cmd_show(planner: Planner, ids: list[str]) -> int:
    for sid in ids:
        if sid not in planner.ids:
            say(f"There is no step called '{sid}' in this edition. Try: petra-setup list",
                color="red")
            return 2
        show_step(planner, BY_ID[sid])
    print()
    return 0


def cmd_drives(planner: Planner) -> int:
    info = planner.info
    if not info.drives:
        say("No drives could be read (lsblk is missing or found nothing).")
        return 1
    for d in info.drives:
        kind = "removable" if d.removable else (d.transport or "disk")
        print(c(f"{d.name}  {d.size}", "bold") + f"  {d.model or 'unknown model'}"
              + c(f"  serial {d.serial or '?'}  {kind}", "dim"))
        if d.by_id:
            print(c(f"    /dev/disk/by-id/{d.by_id}", "dim"))
        if not d.volumes:
            print(c("    blank: no partitions and no filesystem", "amber"))
        for v in d.volumes:
            where = ", ".join(v.mountpoints) or c("not mounted", "you")
            if v.fstype in ("LVM2_member", "swap") and not v.mountpoints:
                where = c("part of a volume group" if v.fstype == "LVM2_member"
                          else "swap", "dim")
            print(f"    {v.name.ljust(14)} {v.size.rjust(8)}  {(v.fstype or '-').ljust(12)} {where}")
    print()
    say("sdX letters are handed out afresh at every boot. Before anything destructive, "
        "identify a drive by its model and serial number.", color="dim")
    return 0


def cmd_docs(planner: Planner) -> int:
    """docs/STEPS.md, written from the catalog so it cannot drift from the program."""
    out = ["# Every step", "",
           "This file is generated: `petra-setup docs > docs/STEPS.md`. Edit "
           "the step modules in `petra_setup/steps/`, not this file.", "",
           f"Phosphor Petra Installer {__version__}. Steps run in the order shown. A step marked "
           "**non-free** fetches software that is not free software; one marked "
           "**patents** is free software implementing formats patented in some "
           "countries. Both ask you to accept terms first, and together they make up the "
           "Add-ons edition (with what those steps need). A step marked **ERASES DATA** "
           "or **CANNOT BE UNDONE** asks you to type a word to confirm, every time, and "
           "is never ticked for you, saved in a profile or part of a preset.", "",
           "Commands that say `\"$PETRA_HELPERS\"/NAME` run a script shipped with this "
           "program in `petra_setup/helpers/NAME`; read it there.", "",
           "A Phosphor app is listed once, under Phosphor suite, and offered again on the "
           "page of every group it belongs with. An app marked **not released yet** is "
           "offered by the program only once the Phosphor repository lists it.", "",
           "Every step is written for Rocky Linux 10 and RHEL 10 with GNOME, and nothing "
           "else.", ""]
    titles = {k: t for k, t, _ in GROUPS}
    full = Planner(planner.info, "full", checker=lambda _t: False)
    prop = {s.id for s in Planner(planner.info, "addons", checker=lambda _t: False).steps}
    for key, title, about in GROUPS:
        out += [f"## {title}", "", about, ""]
        shown = [x.title for x in full.steps if key in x.shown_in]
        if shown:
            out += ["From the Phosphor suite, offered on this page too: " + ", ".join(shown)
                    + ".", ""]
        for s in (x for x in full.steps if x.group == key):
            out += [f"### {s.title}", "", f"`{s.id}` · {s.license}"
                    + (" · **non-free**" if s.nonfree else "")
                    + (" · **patents**" if s.encumbered else "")
                    + (f" · **{s.danger_words}**" if s.destructive else "")
                    + (" · in Add-ons" if s.id in prop else "")
                    + (" · **not released yet**" if full.state(s).code == NA
                       and s.group == "phosphor" else ""), "", s.why, ""]
            if s.shown_in:
                out += ["Also offered under: " + ", ".join(titles[g] for g in s.shown_in)
                        + ".", ""]
            if s.unsupported:
                out += [f"> **Not supported by its publisher.** {s.unsupported}", ""]
            if s.untested:
                out += [f"> **Not yet tested on a real computer.** {s.untested}", ""]
            if s.needs_terms:
                out += [f"Terms: <{s.terms_url}>", ""]
            if s.conflicts:
                out += ["Cannot be installed alongside: "
                        + ", ".join(BY_ID[c].title for c in s.conflicts) + ".", ""]
            if s.requires:
                out += ["Needs first: " + ", ".join(" or ".join(BY_ID[a].title
                                                               for a in r.split("|"))
                                                      for r in s.requires) + ".", ""]
            if s.params:
                out += ["You are asked for: " + ", ".join(
                    p.label + (f" ({p.help})" if p.help else "") for p in s.params), ""]
            out.append("```bash")
            for cmd in full.preview(s):
                if cmd.note:
                    out += [f"# {line}" for line in _wrap(cmd.note, 86)]
                out.append(cmd.run)
            out += ["```", ""]
            if s.check:
                out += ["Counts as done when this succeeds:", "", "```bash", s.check, "```", ""]
            for note in s.notes:
                first, *rest = note.split("\n")
                out.append(f"- {first}")
                if rest:
                    out += ["", "  ```", *("  " + r.strip() for r in rest), "  ```"]
            if s.notes:
                out.append("")
            if s.afterwards:
                out += ["What this changes for later:", ""]
                out += [f"- {line}" for line in s.afterwards] + [""]
            if s.undo:
                out += ["To undo:", "", "```bash", *s.undo, "```", ""]
    print("\n".join(out))
    return 0


# --------------------------------------------------------------------------- running
class Runner:
    def __init__(self, planner: Planner, dry: bool, yes: bool, accept: bool,
                 restore_point: bool = True) -> None:
        self.p, self.dry, self.yes, self.accept = planner, dry or planner.info.demo, yes, accept
        self.restore_point = restore_point
        self.log = None if self.dry else Log()
        self.restart = False
        self.relogin = False
        self.waiting: list[Step] = []
        self.doubtful: list[Step] = []    # ran without an error, yet its check fails
        self.work: tempfile.TemporaryDirectory | None = None
        self.env = dict(os.environ)
        # steps whose terms, typed confirmation and lasting effects were seen before the
        # run; a step that only became ready during it waits for the next run instead
        self.cleared: set[str] = set()

    def prepare(self) -> None:
        """A private folder for this run, with the helper scripts copied into it."""
        if self.work is not None:
            return
        runtime = os.environ.get("XDG_RUNTIME_DIR")
        self.work = tempfile.TemporaryDirectory(
            prefix="petra-setup-", dir=runtime if runtime and os.path.isdir(runtime) else None)
        folder = Path(self.work.name)
        folder.chmod(0o700)
        self.env.update(PETRA_WORK=str(folder), PETRA_HELPERS=str(stage_helpers(folder)))

    def refuse_if_blocked(self) -> bool:
        blockers = self.p.info.blockers()
        if blockers and not self.dry:
            for text in blockers:
                say("STOP  " + text, color="red")
            say("Nothing was run. Add --dry-run to see what would happen.", color="dim")
            return True
        return False

    def fill_values(self, steps: list[Step]) -> bool:
        """Ask for any value still missing. False if one is missing and nobody can be asked."""
        for step in steps:
            for param in step.params:
                while True:
                    try:
                        validate(param, self.p.raw(step, param), self.p.info)
                        break
                    except ParamError as exc:
                        if self.yes or not sys.stdin.isatty():
                            say(f"{step.title}: {exc}  "
                                f"(give it with --set {step.id}.{param.key}=VALUE)", color="red")
                            return False
                        print("\n" + c(step.title, "bold"))
                        if param.kind in ("choice", "multichoice"):
                            options = choices(param, self.p.info)
                            for i, (_value, label) in enumerate(options, 1):
                                print(f"  {i}. {label}")
                            many = param.kind == "multichoice"
                            pick = ask(f"  {param.label} ({'numbers' if many else 'number'}): ")
                            got = [options[int(n) - 1][0] for n in pick.replace(",", " ").split()
                                   if n.isdigit() and 0 < int(n) <= len(options)]
                            value = " ".join(got if many else got[:1])
                        elif param.kind == "confirm":
                            say(f"{step.danger_words}: {param.help}", 2, "red")
                            value = ask(f"  {param.label}: ")
                        else:
                            if param.help:
                                say(param.help, 2, "dim")
                            hint = f" [{param.example}]" if param.example else ""
                            value = ask(f"  {param.label}{hint}: ")
                        self.p.set(step.id, param.key, value)
        return True

    def accept_terms(self, steps: list[Step]) -> bool:
        need = self.p.needs_terms(steps)
        if not need:
            return True
        if self.dry:
            say("Terms would be asked for: " + ", ".join(s.title for s in need) + ".",
                color="amber")
            return True
        print()
        nonfree = [s for s in need if s.nonfree]
        encumbered = [s for s in need if s.encumbered and not s.nonfree]
        if nonfree:
            say("These steps fetch software that is not free software. Its publisher's "
                "terms apply to you, not Phosphor Petra Installer's licence:", color="amber")
            for s in nonfree:
                print(f"  {s.title}: {s.terms_url}")
        if encumbered:
            say("These steps install free software for formats that are patented in some "
                "countries, or (for DVDs) restricted by law in some. Whether that applies "
                "where you live is yours to decide:", color="amber")
            for s in encumbered:
                print(f"  {s.title}: {s.terms_url}")
        if self.accept:
            say("Accepted with --accept-terms.", color="dim")
        elif self.yes or not sys.stdin.isatty():
            say("Not accepted. Add --accept-terms once you have read them.", color="red")
            return False
        elif ask("Type 'accept' to accept them and continue: ").lower() != "accept":
            say("Not accepted. Nothing was run.")
            return False
        self.p.accepted.update(s.id for s in need)
        return True

    def run(self, wanted: list[str]) -> int:
        if self.refuse_if_blocked():
            return 2
        try:
            steps = self.p.plan(wanted)
        except ParamError as exc:
            say(str(exc), color="red")
            return 2
        extra = [s.title for s in steps if s.id not in wanted]
        if extra:
            say("Also needed first: " + ", ".join(extra) + ".", color="dim")
        if self.restore_point:
            first = self.p.safety_first(steps)
            if first != steps:
                say("A restore point is taken first, so this run can be undone "
                    "(--no-restore-point to skip it).", color="dim")
            steps = first
        todo = [s for s in steps if self.p.state(s).code in (READY, INPUT)]
        if not self.fill_values(todo) or not self.accept_terms(todo) \
                or not self.confirm_lasting(todo):
            return 2
        self.cleared = {s.id for s in todo}
        if not self.dry:
            self.prepare()
        failed = 0
        for step in steps:
            failed = self.run_step(step)
            if failed:
                break
        self.finish(failed)
        return 1 if failed else 0

    def confirm_lasting(self, steps: list[Step]) -> bool:
        """Say, once and together, what this run changes for later; then ask."""
        later = self.p.lasting(steps)
        if not later:
            return True
        print()
        say("What this run changes for later:", color="amber")
        for s in later:
            print("  " + c(s.title, "bold"))
            for line in s.afterwards:
                say("- " + line, 4)
        if self.dry or self.yes or not sys.stdin.isatty():
            return True
        return ask(c("Go ahead? [Enter = yes, n = no] ", "accent")).lower() not in ("n", "no")

    def run_step(self, step: Step) -> int:
        state = self.p.state(step)
        print("\n" + c("== " + step.title + " ==", "bold"))
        if state.code in (DONE, RESTART):
            say(state.reason, 2, _STATE_COLOR[state.code])
            self.restart |= state.code == RESTART
            return 0
        if state.code == READY and step.id not in self.cleared and not self.dry and \
                (step.needs_terms or step.destructive or step.afterwards):
            # it was not ready when the run began, so its terms, typed word or lasting
            # effects were never put to the person: it waits for the next run
            say("Waiting. It became ready during this run; run Phosphor Petra Installer again to "
                "confirm it.", 2, "amber")
            self.waiting.append(step)
            return 0
        if state.code in (NA, BLOCKED, INPUT):
            say(("Skipped. " if state.code == NA else "Waiting. ") + state.reason, 2,
                _STATE_COLOR[state.code])
            if state.code != NA:
                self.waiting.append(step)
            return 0
        say(step.why, 2, "dim")
        for cmd in self.p.commands(step):
            print()
            if cmd.note:
                say(cmd.note, 2)
            for line in cmd.run.splitlines():
                print("    " + c(line, "you"))
            if self.dry:
                continue
            if not self.yes:
                answer = ask(c("  Run it? [Enter = run, s = skip this step, q = stop] ",
                               "accent")).lower()
                if answer.startswith("q"):
                    raise SystemExit(130)
                if answer.startswith("s"):
                    say("Skipped the rest of this step.", 2, "dim")
                    return 0
            self.log.write(f"\n$ {cmd.run}")
            sys.stdout.flush()   # our own lines first, then the command's
            code = subprocess.call(SHELL + ["-c", cmd.run], env=self.env)
            self.log.write(f"[exit {code}]")
            if code:
                print()
                say(f"That command failed (exit {code}). Stopped here; nothing after it "
                    "ran. The notes for this step may say why:", 2, "red")
                say(f"petra-setup show {step.id}", 4)
                return code
        if not self.dry:
            self.restart |= step.reboot
            self.relogin |= step.relogin
            self.p.refresh(system.detect())
            verify.remember(self.p, step)
            if verify.held(self.p, step):
                say("Done.", 2, "green")
            else:
                self.doubtful.append(step)
                say("Every command succeeded, but this step's own check does not pass yet. "
                    f"Look at the output above, then: petra-setup show {step.id}", 2, "amber")
        return 0

    def finish(self, failed: int) -> None:
        print()
        if self.dry:
            say("Dry run: nothing was changed.", color="amber")
            return
        if self.waiting:
            say("Waiting for a restart or a value: "
                + ", ".join(s.title for s in self.waiting) + ".", color="amber")
        if self.doubtful:
            say("Finished, but not in place by their own checks: "
                + ", ".join(s.title for s in self.doubtful) + ".", color="amber")
        if self.restart or not self.p.info.kernel_current:
            say("Restart the computer, then run Phosphor Petra Installer again. It checks what is "
                "already done and carries on from there.", color="amber")
        elif self.relogin:
            say("Log out and back in once: some of this takes effect at the next login.",
                color="amber")
        if self.work is not None:
            self.work.cleanup()
        if self.log and self.log.path:
            say(f"Log: {self.log.path}", color="dim")
        if not failed and not self.waiting and not self.doubtful:
            say("All done. After the next restart, `petra-setup verify` checks that "
                "everything held.", color="green")


def cmd_guide(planner: Planner, runner: Runner) -> int:
    header(planner)
    cmd_check_brief(planner)
    if runner.refuse_if_blocked():
        return 2
    say("\nGoing through each group. Nothing runs until you have seen the whole list "
        "and each command.", color="dim")
    wanted: list[str] = []
    suggested = set(planner.recommended())
    for key, title, about in GROUPS:
        steps = [s for s in planner.steps if s.group == key]
        if not steps:
            continue
        print("\n" + c(title, "bold") + c("  " + about, "dim"))
        open_steps = []
        for s in steps:
            st = planner.state(s)
            if st.code in (READY, INPUT):
                open_steps.append(s)
                star = c("*", "accent") if s.id in suggested else " "
                print(f"  {len(open_steps):>2}.{star} {s.title}{tags(s)}"
                      + c(f"  {s.summary}", "dim"))
            else:
                print(c(f"      {s.title}: {state_words(s, st)}", _STATE_COLOR[st.code]))
        if not open_steps:
            continue
        answer = ask(c("  Which? numbers, 'a' for all, '*' for the starred, "
                       "'?N' to explain one, Enter for none: ", "accent"))
        while answer.startswith("?"):
            n = answer[1:].strip()
            if n.isdigit() and 0 < int(n) <= len(open_steps):
                show_step(planner, open_steps[int(n) - 1])
            answer = ask(c("  Which? ", "accent"))
        if answer.lower() == "a":   # "all" never includes a step that erases data,
            for s in open_steps:     # nor the second of two that cannot go together
                if not s.destructive and not any(x in wanted for x in s.conflicts):
                    wanted.append(s.id)
        elif answer == "*":
            wanted += [s.id for s in open_steps if s.id in suggested]
        else:
            for tok in answer.replace(",", " ").split():
                if tok.isdigit() and 0 < int(tok) <= len(open_steps):
                    wanted.append(open_steps[int(tok) - 1].id)
    if not wanted:
        say("\nNothing chosen. Nothing was changed.")
        return 0
    return runner.run(wanted)


def cmd_presets(planner: Planner) -> int:
    header(planner)
    for key, title, about, _ids in PRESETS:
        ids = planner.preset(key)
        print("\n" + c(title, "bold") + c(f"  --preset {key}", "dim"))
        say(about, 2)
        names = ", ".join(BY_ID[s].title for s in ids) or "nothing left to do here"
        say("Would tick: " + names, 2, "dim")
    print()
    return 0


def cmd_verify(planner: Planner) -> int:
    header(planner)
    print()
    marks = {verify.OK: ("ok   ", "green"), verify.NOTE: ("note ", "amber"),
             verify.BAD: ("LOOK ", "red")}
    found = verify.look(planner)
    for f in found:
        mark, color = marks[f.level]
        print("  " + c(mark, color) + f.title)
        if f.detail:
            say(f.detail, 7, "dim")
    bad = sum(f.level == verify.BAD for f in found)
    print()
    noted = any(f.level == verify.NOTE for f in found)
    say(verify.summary(found), color="red" if bad else "amber" if noted else "green")
    return 1 if bad else 0


def cmd_restore_points() -> int:
    tool = "/usr/local/sbin/petra-restore-point"
    if not os.access(tool, os.X_OK):
        say("Restore points are not set up here. Run: petra-setup run restore-points")
        return 1
    return subprocess.call(["sudo", tool, "list"])


def cmd_check_brief(planner: Planner) -> None:
    info = planner.info
    print(c(f"  {info.os_name} · kernel {info.kernel}", "dim"))
    for text in info.warnings():
        say("NOTE  " + text, 2, "amber")


def cmd_app_menu(steps: list[str]) -> int:
    from . import integrate
    if steps[:1] == ["remove"]:
        say("Removed from the app menu." if integrate.remove()
            else "Phosphor Petra Installer was not in the app menu.")
        return 0
    if steps:
        say("app-menu takes nothing, or 'remove'.", color="red")
        return 2
    try:
        path = integrate.install()
    except RuntimeError as exc:
        say(str(exc) + " Installed copies are in the menu already.", color="red")
        return 2
    say(f"Added to the app menu, for your user ({path}). If you move the AppImage, "
        "start it once from the new place.")
    return 0


def main(args) -> int:
    if args.command == "app-menu":
        return cmd_app_menu(args.steps)
    planner = Planner(system.detect())
    for old in [s for s in args.steps or [] if s in RETIRED]:
        new = BY_ID[RETIRED[old]]
        say(f"'{old}' is no longer offered: {new.title} does that job now. Using "
            f"'{new.id}' instead.", color="amber")
    args.steps = current(list(args.steps or []))
    try:
        if args.profile:
            steps, values = load_profile(args.profile)
            planner.values.update(values)
            if args.command == "run" and not args.steps:
                args.steps = steps
        for item in args.set or []:
            key, sep, value = item.partition("=")
            if not sep or "." not in key:
                raise ParamError(f"--set wants STEP.NAME=VALUE, not '{item}'.")
            planner.values[key] = value
    except ParamError as exc:
        say(str(exc), color="red")
        return 2
    runner = Runner(planner, args.dry_run, args.yes, args.accept_terms,
                    not args.no_restore_point)
    command = args.command or "guide"
    if command == "presets":
        return cmd_presets(planner)
    if command == "restore-points":
        return cmd_restore_points()
    if command == "check":
        return cmd_check(planner)
    if command == "verify":
        return cmd_verify(planner)
    if command == "list":
        return cmd_list(planner)
    if command == "drives":
        return cmd_drives(planner)
    if command == "docs":
        return cmd_docs(planner)
    if command == "show":
        return cmd_show(planner, args.steps or [s.id for s in planner.steps])
    if command in ("run", "script"):
        wanted = list(args.steps)
        extra: list[str] = planner.recommended() if args.recommended else []
        try:
            for key in args.preset or []:
                extra += planner.preset(key)
        except ParamError as exc:
            say(str(exc), color="red")
            return 2
        wanted = list(dict.fromkeys(extra + wanted))
        if not wanted:
            say("Name the steps to run (petra-setup list shows them), or use "
                "--recommended, --preset NAME or --profile FILE.", color="red")
            return 2
        if command == "script":
            try:
                print(planner.script(wanted))
            except ParamError as exc:
                say(str(exc), color="red")
                return 2
            return 0
        header(planner)
        return runner.run(wanted)
    return cmd_guide(planner, runner)
