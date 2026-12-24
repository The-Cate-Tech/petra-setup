# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""The rules at the top of stepkit.py, enforced."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from petra_setup import catalog, engine
from petra_setup.catalog import BY_ID, GROUPS, PRESETS, STEPS
from petra_setup.stepkit import KEYS

HELPERS = Path(engine.__file__).parent / "helpers"


def test_ids_are_unique_and_groups_exist():
    assert len(BY_ID) == len(STEPS)
    groups = {g[0] for g in GROUPS}
    for s in STEPS:
        assert s.group in groups, s.id
        assert re.fullmatch(r"[a-z][a-z0-9-]+", s.id)
    assert {s.group for s in STEPS} == groups, "every group has steps"


def test_steps_are_grouped_in_group_order():
    order = [g[0] for g in GROUPS]
    seen = [s.group for s in STEPS]
    assert seen == sorted(seen, key=order.index), "keep each group's steps together, in GROUPS order"


def test_requirements_exist_and_come_first():
    position = {s.id: i for i, s in enumerate(STEPS)}
    for s in STEPS:
        for req in s.requires:
            for need in req.split("|"):
                assert need in BY_ID, f"{s.id} needs unknown step {need}"
                assert position[need] < position[s.id], f"{need} must come before {s.id}"
        for other in s.conflicts:
            assert other in BY_ID and s.id in BY_ID[other].conflicts, \
                f"{s.id} and {other} must name each other as conflicts"


def test_every_step_explains_itself_and_names_a_licence():
    for s in STEPS:
        assert s.title and s.summary and len(s.why) > 40, s.id
        assert s.license, s.id
        assert s.commands, s.id
        for c in s.commands:
            assert c.note, f"{s.id}: every command says what it does"


def test_terms_go_with_nonfree_and_encumbered():
    nonfree = {s.id for s in STEPS if s.nonfree}
    assert nonfree == {"nvidia-driver", "nvidia-elrepo", "unrar", "claude-desktop", "chrome",
                       "vscode", "claude-code", "steam", "nvidia-flatpak", "android-tools"}
    encumbered = {s.id for s in STEPS if s.encumbered}
    assert encumbered == {"intel-video", "codecs", "dvd", "vlc", "jellyfin"}
    for s in STEPS:
        if s.needs_terms:
            assert s.terms_url.startswith("https://"), s.id
        else:
            assert not s.terms_url, f"{s.id} has terms but is neither non-free nor encumbered"


def test_addons_edition_is_terms_steps_plus_what_they_need():
    ids = [s.id for s in catalog.for_edition("addons")]
    assert ids == ["update", "epel", "rpmfusion-free", "rpmfusion-nonfree", "rpmfusion-tainted",
                   "elrepo", "flathub", "build-tools", "nvidia-driver", "nvidia-elrepo",
                   "intel-video", "codecs", "dvd",
                   "vlc", "unrar", "appimage-support", "claude-desktop", "chrome", "vscode",
                   "android-tools", "claude-code", "steam", "nvidia-flatpak", "jellyfin"]
    for sid in ids:  # closed under "requires", every alternative included
        assert {a for r in BY_ID[sid].requires for a in r.split("|")} <= set(ids)
    assert [s.id for s in catalog.for_edition("full")] == [s.id for s in STEPS]
    assert not any(s.destructive for s in catalog.for_edition("addons"))


def test_dangerous_steps_always_ask_for_a_typed_word():
    dangerous = {s.id for s in STEPS if s.destructive}
    assert dangerous == {"format-drive", "create-pool", "remove-pool", "grow-root"}
    for sid in dangerous:
        s = BY_ID[sid]
        assert s.danger in ("erases", "permanent"), sid
        confirms = [p for p in s.params if p.kind == "confirm"]
        assert len(confirms) == 1 and re.fullmatch(r"[A-Z]{4,}", confirms[0].pattern), sid
        assert not s.recommended and not s.repeatable, sid
    for _key, _title, _about, ids in PRESETS:
        assert not dangerous & set(ids), "a preset may never erase anything"
        assert set(ids) <= set(BY_ID)


def test_storage_commands_that_erase_go_through_petra_disk():
    """The one place that re-checks a drive before erasing it (docs/STORAGE.md)."""
    banned = r"\b(mkfs(\.\w+)?|wipefs|sgdisk|parted|fdisk|lvremove|lvreduce|lvextend|" \
             r"vgremove|pvcreate|pvremove|dd)\b"
    for s in STEPS:
        for c in s.commands:
            assert not re.search(banned, c.run), f"{s.id}: {c.run}"
        if s.danger == "erases":
            checks = [c for c in s.commands
                      if re.search(r"petra-disk\}? (check|pool-remove) ", c.run)]
            assert checks, f"{s.id} erases without petra-disk looking first"


def test_placeholders_are_never_inside_quotes_and_always_have_a_source(planner):
    for s in STEPS:
        keys = {p.key for p in s.params}
        if s.derive:
            keys |= set(s.derive(planner.resolved(s), planner.info) or {})
        for text in [c.run for c in s.commands] + [s.check]:
            for m in engine.PLACEHOLDER.finditer(text):
                key = m.group(1)
                if key.startswith("helper:"):
                    assert (HELPERS / key[7:]).is_file(), f"{s.id}: no helper {key[7:]}"
                    continue
                assert key in keys, f"{s.id}: @{{{key}}} has no value"
                before = text[:m.start()]
                line = before[before.rfind("\n") + 1:]
                assert line.count("'") % 2 == 0 and line.count('"') % 2 == 0, \
                    f"{s.id}: @{{{key}}} sits inside quotes"


def test_checks_never_need_root():
    for s in STEPS:
        assert "sudo" not in s.check and "sudo" not in s.live_check, s.id


def test_git_sources_are_pinned_to_a_full_commit():
    for name, sha in catalog.PINS.items():
        assert re.fullmatch(r"[0-9a-f]{40}", sha), name
    for s in STEPS:
        for c in s.commands:
            if "git clone" in c.run:
                assert "checkout -q" in c.run and any(p in c.run for p in catalog.PINS.values()), s.id


def test_fingerprints_are_whole_and_every_key_is_used():
    used = set()
    for name, (where, fprs) in KEYS.items():
        assert where.startswith(("https://", "/etc/pki/rpm-gpg/")), name
        assert fprs and all(re.fullmatch(r"[0-9A-F]{40}", f) for f in fprs), name
    for s in STEPS:
        for c in s.commands:
            for name, (_where, fprs) in KEYS.items():
                if fprs[0] in c.run:
                    used.add(name)
    assert used == set(KEYS), f"recorded but never checked: {set(KEYS) - used}"


def test_every_repository_file_checks_signatures():
    for s in STEPS:
        for c in s.commands:
            if "/etc/yum.repos.d/" in c.run and "tee" in c.run:
                assert "gpgcheck=1" in c.run and "gpgcheck=0" not in c.run, s.id
                assert re.search(r"^baseurl=https://", c.run, re.M), s.id
                # and the key it names was checked first, in the same step
                key = re.search(r"^gpgkey=(\S+)", c.run, re.M).group(1)
                assert any(key == where for where, _f in KEYS.values()), f"{s.id}: {key}"


def test_no_step_turns_signature_checking_off():
    for s in STEPS:
        for c in s.commands:
            assert "--nogpgcheck" not in c.run and "gpgcheck=0" not in c.run, s.id
            assert "curl -k" not in c.run and "--insecure" not in c.run, s.id


def test_flatpaks_are_installed_for_the_user():
    for s in STEPS:
        for c in s.commands:
            if "flatpak install" in c.run:
                assert "--user" in c.run, s.id


@pytest.mark.parametrize("step", STEPS, ids=lambda s: s.id)
def test_every_command_is_valid_shell(step, planner):
    for cmd in planner.commands(step):
        out = subprocess.run(["bash", "-n", "-c", cmd.run], capture_output=True, text=True)
        assert out.returncode == 0, f"{cmd.run}\n{out.stderr}"
    if step.check:
        check = engine.render(step.check, planner.resolved(step))
        assert subprocess.run(["bash", "-n", "-c", check]).returncode == 0


def test_helpers_are_valid_shell():
    for path in HELPERS.iterdir():
        if path.suffix in ("", ".sh"):
            assert subprocess.run(["bash", "-n", str(path)]).returncode == 0, path.name


@pytest.mark.skipif(not shutil.which("shellcheck"), reason="shellcheck is not installed")
def test_helpers_pass_shellcheck():
    for path in HELPERS.iterdir():
        if path.suffix in ("", ".sh"):
            out = subprocess.run(["shellcheck", "-S", "warning", str(path)],
                                 capture_output=True, text=True)
            assert out.returncode == 0, out.stdout


@pytest.mark.skipif(not shutil.which("shellcheck"), reason="shellcheck is not installed")
@pytest.mark.parametrize("which", ["full", "addons"])
def test_exported_script_passes_shellcheck(which, info):
    from conftest import VALUES
    p = engine.Planner(info, which)
    p.values.update(VALUES)
    first, second = [], []          # one side of each conflicting pair in each script
    for s in p.steps:
        (second if any(c in first for c in s.conflicts) else first).append(s.id)
    for ids in (first, second):
        if not ids:
            continue
        script = p.script(ids)
        assert subprocess.run(["bash", "-n"], input=script, text=True).returncode == 0
        out = subprocess.run(["shellcheck", "-S", "warning", "-"], input=script, text=True,
                             capture_output=True)
        assert out.returncode == 0, out.stdout


@pytest.mark.skipif(not shutil.which("gpg"), reason="gpg is not installed")
def test_a_key_that_was_not_recorded_is_refused(tmp_path):
    """Make a throwaway key, then hand it to the check: alone, and hidden beside a real one."""
    from petra_setup.stepkit import key_check
    env = {"GNUPGHOME": str(tmp_path / "g"), "PATH": "/usr/bin:/bin"}
    (tmp_path / "g").mkdir(mode=0o700)
    made = subprocess.run(["gpg", "--batch", "--passphrase", "", "--quick-gen-key",
                           "Evil <e@example.org>", "ed25519", "sign", "1d"], env=env,
                          capture_output=True)
    if made.returncode:
        pytest.skip("gpg could not make a key here")
    evil = tmp_path / "evil.asc"
    evil.write_bytes(subprocess.run(["gpg", "--armor", "--export"], env=env,
                                    capture_output=True).stdout)
    for path in (evil, tmp_path / "missing.asc"):
        run = key_check("epel", str(path)).run.replace("sudo rpm --import", "echo IMPORTED")
        out = subprocess.run(["bash", "-e", "-o", "pipefail", "-c", run], capture_output=True,
                             text=True, env=env)
        assert out.returncode == 1 and "IMPORTED" not in out.stdout, out.stdout
        assert "Stopping" in out.stdout


# ------------------------------------------------------------- RPMs first (D-92, D-88)
def test_flatpaks_are_only_what_has_no_trustworthy_rpm():
    """Each one is explained in docs/DECISIONS.md, D-88. A new Flatpak needs a reason."""
    flatpaks = {s.id for s in STEPS if any("flatpak install" in c.run for c in s.commands)}
    assert flatpaks == {"proton-vpn", "lumo", "gear-lever", "steam", "nvidia-flatpak",
                        "protonplus", "steam-overlays", "heroic"}


def test_no_step_is_for_another_distribution():
    for s in STEPS:
        text = " ".join([s.summary, s.why, *s.notes, *(c.note for c in s.commands)])
        assert "on Fedora" not in text and "Fedora has" not in text, s.id
        for c in s.commands:
            assert "fedora/" not in c.run.replace("dl.fedoraproject.org", ""), s.id
            assert "libreoffice" not in c.run.lower(), s.id


def test_petra_fetch_and_the_catalog_name_the_same_apps():
    table = (HELPERS / "petra-fetch").read_text().split("TABLE='", 1)[1].split("'", 1)[0]
    known = {ln.split("|")[0]: ln.split("|") for ln in table.splitlines() if "|" in ln}
    used = {m.group(1): s for s in STEPS for c in s.commands
            if (m := re.search(r"petra-fetch\} install (\S+)", c.run))}
    assert set(known) == set(used)
    for name, (_n, _kind, _from, package, title) in known.items():
        assert used[name].id == name and used[name].title == title
        assert f"rpm -q {package} " in used[name].check


def test_the_phosphor_apps_come_from_the_phosphor_repository():
    """D-90: an app of the suite is offered when `dnf install` finds it there. Phosphor
    itself has no RPM yet and is the one exception."""
    suite = [s for s in STEPS if s.group == "phosphor" and s.id not in ("phosphor-repo", "phosphor")]
    assert len(suite) >= 10
    for s in suite:
        assert s.id.startswith("phosphor-") and s.requires == ("phosphor-repo",)
        name = "lin2win" if s.id == "phosphor-lin2win" else s.id
        assert [c.run for c in s.commands] == [f"sudo dnf install -y {name}"]


def test_release_packages_name_the_recorded_key():
    from petra_setup.steps.sources import RELEASE_RPMS
    for which, (package, url) in RELEASE_RPMS.items():
        runs = " ".join(c.run for s in STEPS for c in s.commands if package + " " in c.run)
        assert url in runs and KEYS[which][1][0] in runs and KEYS[which][0] in runs
