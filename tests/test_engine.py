# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
import json
import shlex
import subprocess

import pytest

from petra_setup import engine, system
from petra_setup.catalog import BY_ID, Param
from petra_setup.engine import (BLOCKED, DONE, INPUT, NA, READY, RESTART, ParamError,
                                Planner, validate)

NASTY = ["x; rm -rf /", "$(reboot)", "`id`", "a'b", 'a"b', "a\nb", "a b", "../../etc", "x|y",
         "x&&y", "\x00", "é", ""]


@pytest.mark.parametrize("bad", NASTY)
def test_hostname_rejects_everything_but_a_hostname(bad, info):
    with pytest.raises(ParamError):
        validate(Param("hostname", "Name", kind="hostname"), bad, info)


def test_network_values(info):
    assert validate(Param("a", "A", kind="ipv4_prefix"), " 192.168.1.240/24 ", info) == "192.168.1.240/24"
    assert validate(Param("a", "A", kind="cidr"), "192.168.1.77/24", info) == "192.168.1.0/24"
    for kind, bad in [("ipv4", "192.168.1"), ("ipv4", "1.2.3.4; id"), ("ipv4_prefix", "192.168.1.5"),
                      ("ipv4_prefix", "192.168.1.5/32"), ("cidr", "0.0.0.0/0"), ("cidr", "::/0")]:
        with pytest.raises(ParamError):
            validate(Param("a", "A", kind=kind), bad, info)


def test_mountpoint_and_choice_are_strict(planner):
    step = BY_ID["mount-drive"]
    for bad in ["/", "/home", "/mnt/../etc", "/mnt/a b", "/mnt/a;b", "mnt/x", "/mnt/"]:
        planner.set("mount-drive", "mountpoint", bad)
        with pytest.raises(ParamError):
            planner.resolved(step)
    planner.set("mount-drive", "mountpoint", "/mnt/ok")
    planner.set("mount-drive", "uuid", "not-a-listed-uuid")
    with pytest.raises(ParamError):
        planner.resolved(step)


@pytest.mark.parametrize("bad", [b for b in NASTY if b and "\x00" not in b and "\n" not in b])
def test_a_free_text_value_reaches_the_shell_as_one_literal_word(bad, planner):
    """git's name is the loosest value there is. Whatever is typed must come out of the
    shell exactly as typed: one argument, nothing executed."""
    planner.set("git-identity", "git_name", bad)
    cmd = [c.run for c in planner.commands(BY_ID["git-identity"]) if "user.name" in c.run][0]
    assert shlex.split(cmd)[-1] == bad
    out = subprocess.run(["bash", "-c", "printf %s " + cmd.rsplit(" user.name ", 1)[1]],
                         capture_output=True, text=True)
    assert out.stdout == bad


def test_mounted_and_fstab_drives_are_not_offered(info):
    offered = [uuid for uuid, _ in info.mountable()]
    # the USB stick and the old pool's volume; not /, /home, /boot, EFI, the mounted
    # 8 TB drive, or a blank one
    assert offered == ["5E2A-11F0", "0d6c0b0e-6a51-4c47-9d1c-1f1b8a3c2e77"]


def test_states_follow_the_machine(info):
    p = Planner(info, "full")
    assert p.state(BY_ID["nvidia-driver"]).code == READY
    assert p.state(BY_ID["nvidia-flatpak"]).code == BLOCKED          # driver not loaded yet
    assert p.state(BY_ID["hostname"]).code == INPUT
    info.secure_boot = True
    p.refresh()
    assert p.state(BY_ID["nvidia-driver"]).code == BLOCKED
    info.secure_boot, info.gpus = False, [system.Gpu("AMD", "Radeon")]
    p.refresh()
    assert p.state(BY_ID["nvidia-driver"]).code == NA
    assert p.state(BY_ID["nvidia-flatpak"]).code == NA
    info.kernel_newest = "6.12.0-999.el10.x86_64"
    p.refresh()
    assert p.state(BY_ID["build-tools"]).code == BLOCKED
    assert p.state(BY_ID["xpadneo"]).code == BLOCKED
    assert p.state(BY_ID["steam-devices"]).code == READY             # a package now, no build
    assert any("Restart" in w for w in info.warnings())


def test_done_and_restart_come_from_the_checks(info):
    info.demo = False
    seen = []

    def checker(text):
        seen.append(text)
        return "nvidia-open" in text or "epel-release" in text
    p = Planner(info, "full", checker=checker)
    assert p.state(BY_ID["epel"]).code == DONE
    assert p.state(BY_ID["nvidia-driver"]).code == RESTART            # installed, not loaded
    assert p.state(BY_ID["update"]).code == READY                     # repeatable: never "done"
    assert [s.id for s in p.plan(["nvidia-driver"])] == ["build-tools", "nvidia-driver"]
    assert all("sudo" not in text for text in seen)


def test_plan_adds_what_is_needed_in_catalog_order(planner):
    assert [s.id for s in planner.plan(["protonplus"])] == ["flathub", "steam", "protonplus"]
    assert [s.title for s in planner.added_by_plan(["nvidia-driver"])] == \
        ["EPEL and CRB", "What drivers need to build"]
    assert [s.id for s in planner.plan(["dvd"])] == ["epel", "rpmfusion-free",
                                                      "rpmfusion-tainted", "dvd"]
    with pytest.raises(ParamError):
        planner.plan(["no-such-step"])


def test_addons_planner_cannot_reach_free_steps(info):
    p = Planner(info, "addons")
    assert "tailscale" not in p.ids and "format-drive" not in p.ids
    with pytest.raises(ParamError):
        p.plan(["tailscale"])
    assert {s.id for s in p.needs_terms(p.steps)} == {
        "nvidia-driver", "intel-video", "codecs", "dvd", "unrar", "claude-desktop",
        "chrome", "vscode", "claude-code", "steam", "nvidia-flatpak", "nvidia-elrepo",
        "android-tools", "jellyfin"}


def test_blockers(info):
    assert info.blockers() == []
    info.is_live = True
    info.is_root = True
    info.platform_id = "platform:f42"
    assert len(info.blockers()) == 3


def test_natural_kernel_order():
    kernels = ["6.12.0-211.9.1.el10_2.x86_64", "6.12.0-211.74.1.el10_2.x86_64",
               "6.12.0-211.16.1.el10_2.x86_64"]
    assert max(kernels, key=system.natural_key) == "6.12.0-211.74.1.el10_2.x86_64"


def test_profile_round_trip(tmp_path, planner):
    path = str(tmp_path / "lab.toml")
    engine.save_profile(path, ["epel", "steam"], {**planner.values, "x.y": 'quo"te\\'})
    steps, values = engine.load_profile(path)
    assert steps == ["epel", "steam"] and values["x.y"] == 'quo"te\\'
    assert values["hostname.hostname"] == "petra"
    (tmp_path / "bad.toml").write_text("steps = 3")
    with pytest.raises(ParamError):
        engine.load_profile(str(tmp_path / "bad.toml"))


def test_script_skips_done_steps_and_stops_on_failure(tmp_path, info):
    """Run a real exported script against a tiny stand-in catalog."""
    from petra_setup.catalog import Cmd, Step
    marker = tmp_path / "ran"
    steps = [
        Step("a", "start", "A", "s", "w" * 50, "MIT", (Cmd(f"echo a >> {marker}", "n"),),
             check=f"test -e {tmp_path}/a-done"),
        Step("b", "start", "B", "s", "w" * 50, "MIT",
             (Cmd(f"echo b >> {marker}\nfalse\necho never >> {marker}", "n"),)),
        Step("c", "start", "C", "s", "w" * 50, "MIT", (Cmd(f"echo c >> {marker}", "n"),)),
    ]
    p = Planner(info, "full")
    p.steps, p.ids = steps, {"a", "b", "c"}
    import petra_setup.engine as e
    old = dict(e.BY_ID)
    e.BY_ID.update({s.id: s for s in steps})
    try:
        (tmp_path / "a-done").write_text("")
        script = tmp_path / "s.sh"
        script.write_text(p.script(["a", "b", "c"]).replace(
            'if [ "$(id -u)" -eq 0 ]; then echo "Run this as your own user, not root."; exit 1; fi', ""))
        out = subprocess.run(["bash", str(script)], capture_output=True, text=True)
    finally:
        e.BY_ID.clear()
        e.BY_ID.update(old)
    assert out.returncode != 0
    assert marker.read_text() == "b\n"          # a skipped (done), b stopped at `false`, c never ran
    assert "Already in place." in out.stdout


def test_a_built_copy_ignores_the_environment(monkeypatch):
    from petra_setup import edition
    monkeypatch.setenv("PETRA_SETUP_EDITION", "addons")
    monkeypatch.setattr(edition, "BUILT", "")
    assert edition.current() == "addons"               # a source checkout may try it out
    monkeypatch.setattr(edition, "BUILT", "full")
    assert edition.current() == "full"                 # a release is what its name says


# ------------------------------------------------------------------ storage and safety
def test_the_system_disk_is_never_erasable(info):
    paths = [p for p, _ in info.erasable()]
    assert all("nvme" not in p for p in paths)                       # holds / and /home
    assert all("ST8000" not in p for p in paths)                     # mounted
    assert all("WD20EZRZ" not in p for p in paths)                   # part of a pool
    assert "This is the system drive" in info.drives[0].why_not_erasable()
    planner = Planner(info, "full")
    planner.set("format-drive", "disk", "/dev/disk/by-id/nvme-WDC_PC_SN530_20431X400123")
    with pytest.raises(ParamError):
        planner.resolved(BY_ID["format-drive"])


def test_a_disk_counts_as_system_through_lvm_and_swap():
    """Real lsblk output (-J -b), cut down: / and swap on LVM on nvme0n1p3."""
    raw = json.dumps({"blockdevices": [
        {"name": "nvme0n1", "size": 1024209543168, "type": "disk", "model": "X", "serial": "1",
         "tran": "nvme", "rm": False, "ro": False, "fstype": None, "mountpoints": [None],
         "children": [
             {"name": "nvme0n1p1", "size": 629145600, "type": "part", "fstype": "vfat",
              "uuid": "A", "mountpoints": ["/boot/efi"]},
             {"name": "nvme0n1p3", "size": 1021, "type": "part", "fstype": "LVM2_member",
              "mountpoints": [None], "children": [
                  {"name": "rl-root", "size": 75161927680, "type": "lvm", "fstype": "xfs",
                   "uuid": "R", "mountpoints": ["/"]},
                  {"name": "rl-swap", "size": 34359738368, "type": "lvm", "fstype": "swap",
                   "mountpoints": ["[SWAP]"]}]}]},
        {"name": "sda", "size": 512, "type": "disk", "model": "Data", "serial": "2",
         "tran": "sata", "rm": False, "ro": False, "mountpoints": [None],
         "children": [{"name": "my--vg-my--lv", "size": 512, "type": "lvm", "fstype": "swap",
                       "mountpoints": ["[SWAP]"]}]},
        {"name": "sr0", "size": 1, "type": "rom", "mountpoints": [None]},
        {"name": "loop0", "size": 1, "type": "loop", "mountpoints": [None]},
    ]})
    drives = system.parse_lsblk(raw)
    assert [d.name for d in drives] == ["nvme0n1", "sda"]            # no optical, no loop
    nvme, sda = drives
    assert nvme.is_system and nvme.vgs == ["rl"]
    assert sda.is_system                                             # it holds active swap
    assert sda.volumes[0].vg == "my-vg" and sda.volumes[0].lv == "my-lv"


def test_split_dm_names():
    assert system.split_dm_name("rl-root") == ("rl", "root")
    assert system.split_dm_name("my--vg-my--lv") == ("my-vg", "my-lv")
    assert system.split_dm_name("plain") == ("", "")


def test_typed_confirmation_is_exact(planner):
    step = BY_ID["format-drive"]
    for bad in ["erase", "ERASE ", "ERASED", "yes", ""]:
        planner.set("format-drive", "confirm", bad.strip() if bad == "ERASE " else bad)
        if bad == "ERASE ":
            continue                                                 # surrounding spaces are trimmed
        with pytest.raises(ParamError):
            planner.resolved(step)
    planner.set("format-drive", "confirm", "ERASE")
    assert planner.resolved(step)["confirm"] == "ERASE"


def test_multichoice_renders_one_word_per_drive(planner):
    from conftest import SSD1, SSD2
    cmds = planner.commands(BY_ID["create-pool"])
    assert f"pool-create pool span xfs {SSD1} {SSD2}" in cmds[1].run
    assert cmds[0].run.startswith(f"for d in {SSD1} {SSD2}; do")
    for bad in [SSD1, f"{SSD1} {SSD1}", f"{SSD1} /dev/nvme0n1", f"{SSD1} {SSD2}; reboot"]:
        planner.set("create-pool", "disks", bad)
        with pytest.raises(ParamError):
            planner.resolved(BY_ID["create-pool"])


def test_a_mirror_is_two_drives(planner, info):
    planner.set("create-pool", "layout", "mirror")
    planner.resolved(BY_ID["create-pool"])                           # two: fine
    planner.set("create-pool", "name", "oldpool")
    with pytest.raises(ParamError):                                  # the name is taken
        planner.resolved(BY_ID["create-pool"])


def test_sizes(info):
    size = Param("s", "Size", kind="size")
    assert validate(size, "50G", info) == "50G"
    assert validate(size, "1.5 TiB", info) == "1.5T"
    assert validate(size, "ALL", info) == "all"
    for bad in ["0G", "-5G", "50", "50M", "5G; reboot", "1e3G"]:
        with pytest.raises(ParamError):
            validate(size, bad, info)


def test_home_to_root_checks_the_sizes_before_anything_runs(info):
    p = Planner(info, "full")
    step = BY_ID["home-to-root"]
    p.set("home-to-root", "dest", "/mnt/static_storage")
    for too_small in ("60G", "70G"):                                 # / is already 70 GiB
        p.set("home-to-root", "root_size", too_small)
        with pytest.raises(ParamError, match="already"):
            p.resolved(step)
    p.set("home-to-root", "root_size", "915G")                       # no room left for /home
    with pytest.raises(ParamError, match="smaller size"):
        p.resolved(step)
    for bad in ("150", "150GB", "1.5T", "0G", "150G; reboot"):
        p.set("home-to-root", "root_size", bad)
        with pytest.raises(ParamError):
            p.resolved(step)
    p.set("home-to-root", "root_size", "150G")
    run = p.commands(step)[0].run
    assert run.endswith("petra-home-move prepare /mnt/static_storage 150G")
    assert not step.destructive and step.untested       # it only copies; and it says so


def test_home_to_root_needs_a_separate_home_and_another_drive(info):
    p = Planner(info, "full")
    assert p.state(BY_ID["home-to-root"]).code == INPUT
    info.drives = [d for d in info.drives if d.is_system]            # no other drive
    p.refresh()
    assert p.state(BY_ID["home-to-root"]).code == BLOCKED


def test_grow_root_needs_free_space_beside_root(info):
    p = Planner(info, "full")
    assert p.state(BY_ID["grow-root"]).code == NA                    # the installer used it all
    info.drives[0].volumes[2].bytes += 100 * 1024 ** 3               # 100 GiB more PV than LVs
    p.refresh()
    p.set("grow-root", "confirm", "GROW")
    assert p.state(BY_ID["grow-root"]).code == READY
    p.set("grow-root", "size", "500G")
    with pytest.raises(ParamError):
        p.resolved(BY_ID["grow-root"])
    p.set("grow-root", "size", "60G")
    assert "grow-root 60G" in p.commands(BY_ID["grow-root"])[0].run


def test_helpers_are_named_by_path_and_staged(planner, tmp_path):
    run = planner.commands(BY_ID["format-drive"])[1].run
    assert run == f'sudo bash "$PETRA_HELPERS"/petra-disk check {planner.resolved(BY_ID["format-drive"])["disk"]}'
    out = engine.stage_helpers(tmp_path)
    assert (out / "petra-disk").stat().st_mode & 0o777 == 0o755
    assert (out / "petra-restore-point.timer").stat().st_mode & 0o777 == 0o644


def test_exported_script_carries_its_helpers(planner, tmp_path):
    script = planner.script(["format-drive", "restore-points"])
    assert "cat > \"$PETRA_HELPERS/petra-disk\" <<'PETRA_HELPER_END'" in script
    assert "cat > \"$PETRA_HELPERS/petra-restore-point.timer\"" in script
    assert "DANGER: this script contains steps that ERASE DATA" in script
    assert "claude-desktop.sh" not in script                         # only what is used
    # the embedded copy is byte for byte the shipped one
    body = script.split("<<'PETRA_HELPER_END'\n", 1)[1].split("\nPETRA_HELPER_END", 1)[0]
    assert body == (engine.HELPERS / "petra-disk").read_text().rstrip("\n")


def test_profiles_never_hold_dangerous_steps(tmp_path, planner):
    path = str(tmp_path / "p.toml")
    engine.save_profile(path, ["epel", "format-drive", "grow-root"], planner.values)
    steps, values = engine.load_profile(path)
    assert steps == ["epel"]
    assert not any(k.startswith(("format-drive.", "create-pool.", "grow-root.")) for k in values)
    (tmp_path / "evil.toml").write_text('steps = ["format-drive"]\n[values]\n'
                                        '"format-drive.confirm" = "ERASE"\n')
    with pytest.raises(ParamError):
        engine.load_profile(str(tmp_path / "evil.toml"))


def test_presets_tick_only_what_applies(info):
    p = Planner(info, "full")
    everyday = p.preset("everyday")
    assert "codecs" in everyday and "phosphor-doc-doc" in everyday
    assert "restore-points" in everyday                              # the 8 TB drive can hold them
    gaming = p.preset("gaming")
    assert "nvidia-flatpak" not in gaming                            # blocked until the driver runs
    assert "nvidia-driver" in gaming
    info.gpus = [system.Gpu("AMD", "Radeon")]
    p.refresh()
    assert "nvidia-driver" not in p.preset("gaming")
    with pytest.raises(ParamError):
        p.preset("nope")


def test_recommended_never_includes_danger(planner):
    rec = planner.recommended()
    assert not any(BY_ID[s].destructive for s in rec)
    assert "epel" in rec and "codecs" in rec


def test_a_restore_point_comes_first_when_set_up(info):
    p = Planner(info, "full")
    steps = p.plan(["archives"])
    assert p.safety_first(steps) == steps                            # demo: never
    info.demo, info.restore_points = False, True
    p = Planner(info, "full", checker=lambda _t: False)
    first = p.safety_first(p.plan(["archives"]))
    assert first[0].id == "restore-point-now" and first[1:] == p.plan(["archives"])
    only_user = p.plan(["no-suspend"])                               # no sudo in it
    assert p.safety_first(only_user) == only_user


def test_encumbered_steps_need_terms(planner):
    need = planner.needs_terms(planner.plan(["codecs"]))
    assert [s.id for s in need] == ["codecs"]
    planner.accepted.add("codecs")
    assert planner.needs_terms(planner.plan(["codecs"])) == []


def test_inside_a_container_no_drive_is_offered(info):
    info.in_container = True
    assert info.erasable() == [] and info.mountable() == [] and info.pools() == []
    assert info.root_lvm() == {}
    assert any("container" in w for w in info.warnings())
    p = Planner(info, "full")
    for sid in ("format-drive", "create-pool", "mount-drive", "remove-pool", "grow-root"):
        assert p.state(BY_ID[sid]).code == NA, sid



# --------------------------------------------------------------- two NVIDIA routes
def test_secure_boot_picks_the_signed_driver(info):
    p = Planner(info, "full")
    assert p.state(BY_ID["nvidia-driver"]).code == READY
    assert "nvidia-driver" in [s.id for s in p.plan(["nvidia-video"])]
    assert "nvidia-elrepo" not in [s.id for s in p.plan(["nvidia-video"])]
    info.secure_boot = True
    p.refresh()
    assert p.state(BY_ID["nvidia-driver"]).code == BLOCKED
    assert "Secure Boot-ready" in p.state(BY_ID["nvidia-driver"]).reason
    assert p.state(BY_ID["nvidia-elrepo"]).code == READY
    plan = [s.id for s in p.plan(["nvidia-video"])]
    assert "nvidia-elrepo" in plan and "nvidia-driver" not in plan
    assert plan.index("elrepo") < plan.index("nvidia-elrepo")
    assert p.state(BY_ID["nvidia-video"]).code == READY              # one route is enough


def test_the_two_routes_never_go_together(info):
    p = Planner(info, "full")
    with pytest.raises(ParamError):
        p.plan(["nvidia-driver", "nvidia-elrepo"])
    assert p.preset("gaming").count("nvidia-driver") + p.preset("gaming").count("nvidia-elrepo") == 1
    info.nvidia_route = "elrepo"
    p.refresh()
    assert p.state(BY_ID["nvidia-driver"]).code == BLOCKED
    info.nvidia_route = "nvidia"
    p.refresh()
    assert p.state(BY_ID["nvidia-elrepo"]).code == BLOCKED


def test_elrepo_route_checks_its_certificate_and_never_prompts(planner):
    cmds = [c.run for c in planner.commands(BY_ID["nvidia-elrepo"])]
    check = next(i for i, r in enumerate(cmds) if "sha256sum -c" in r)
    enrol = next(i for i, r in enumerate(cmds) if "mokutil --import" in r)
    assert "8614be58" in cmds[check] and check < enrol              # checked before trusted
    assert "--hash-file" in cmds[enrol] and "--generate-hash" in cmds[enrol]  # no prompt


@pytest.mark.parametrize("sid", ["xpad", "xpadneo"])
def test_dkms_modules_enrol_dkms_key_after_building(planner, sid):
    cmds = [c.run for c in planner.commands(BY_ID[sid])]
    build = next(i for i, r in enumerate(cmds) if "dkms install" in r or "install.sh" in r)
    enrol = next(i for i, r in enumerate(cmds) if "mokutil --import" in r)
    assert build < enrol and "/var/lib/dkms/mok.pub" in cmds[enrol]


def test_wired_xbox_is_not_offered_where_the_kernel_has_xpad(info):
    info.kernel_xpad = True
    assert engine.Planner(info).state(BY_ID["xpad"]).code == NA


def test_wired_xbox_fix_is_guarded_and_turns_rumble_on(planner):
    run = planner.commands(BY_ID["xpad"])[0].run
    assert 'grep -cxF "$line"' in run and "exit 1" in run    # stops on an unreviewed file
    assert "!defined(timer_container_of)" in run
    assert "CONFIG_JOYSTICK_XPAD_FF=1" in run and "CONFIG_JOYSTICK_XPAD_LEDS=1" in run
    assert "chmod -R u=rwX,go=rX /usr/src/xpad-0.4" in run


# --------------------------------------------------------- Rocky and RHEL 10 only (D-92)
@pytest.mark.parametrize("os_id, platform_id, name", [
    ("debian", "", "Debian GNU/Linux 13 (trixie)"), ("arch", "", "Arch Linux"),
    ("fedora", "platform:f45", "Fedora Linux 45"), ("rocky", "platform:el9", "Rocky Linux 9.8"),
    ("rocky", "platform:el11", "Rocky Linux 11.0")])
def test_nothing_runs_on_other_systems(elsewhere, os_id, platform_id, name):
    info = elsewhere(os_id, platform_id, name)
    assert not info.supported
    assert name in info.blockers()[0] and "Nothing here will be changed" in info.blockers()[0]


def test_rocky_and_rhel_are_targets_and_their_relatives_get_a_note(elsewhere):
    for os_id in ("rocky", "rhel"):
        info = elsewhere(os_id, "platform:el10", os_id)
        assert info.is_target and not info.blockers()
        assert not any("nobody has tested" in w for w in info.warnings())
    alma = elsewhere("almalinux", "platform:el10", "AlmaLinux 10.3")
    assert not alma.blockers() and any("nobody" in w for w in alma.warnings())


def test_another_desktop_gets_a_note(info):
    assert not any("made for GNOME" in w for w in info.warnings())
    info.desktop = "KDE"
    assert any("made for GNOME" in w for w in info.warnings())


# ------------------------------------------------------------ values already set (0.4)
def test_a_name_already_given_counts_as_done(info):
    info.demo = False
    assert info.own_hostname == ""                        # still the installer's
    info.hostname = "petra.lan"
    p = Planner(info, "full", checker=lambda text: '= petra ]' in text)
    assert p.state(BY_ID["hostname"]).code == DONE
    p.set("hostname", "hostname", "other")                # and can still be changed
    assert p.state(BY_ID["hostname"]).code == READY


def test_a_fixed_address_is_done_only_when_it_is_fixed():
    """0.3 called it done when DHCP happened to have handed out the same address."""
    check = BY_ID["static-ip"].check
    assert "ipv4.method" in check and "manual" in check


def test_jellyfin_steps_aside_for_the_flatpak(info):
    info.jellyfin_flatpak = True
    st = Planner(info, "full").state(BY_ID["jellyfin"])
    assert st.code == NA and "8096" in st.reason


# ------------------------------------------------------------- did it all hold (D-91)
def test_verify_remembers_values_and_notices_what_is_gone(info, tmp_path, monkeypatch):
    from petra_setup import verify
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    monkeypatch.setattr(verify, "_run", lambda *a, **k: "")
    monkeypatch.setattr(verify, "_run_any", lambda *a, **k: "")
    info.demo = False
    p = Planner(info, "full", checker=lambda text: True)
    p.values.update({"hostname.hostname": "petra", "grow-root.confirm": "GROW"})
    verify.remember(p, BY_ID["hostname"])
    verify.remember(p, BY_ID["epel"])
    verify.remember(p, BY_ID["grow-root"])                # has no check: nothing to ask later
    text = (tmp_path / "petra-setup" / "completed.json").read_text()
    assert "petra" in text and "GROW" not in text
    assert set(verify.completed()) == {"hostname", "epel"}
    monkeypatch.setattr(Planner, "passes", lambda self, s: s.id == "hostname"
                        and self.values["hostname.hostname"] == "petra")
    found = verify._steps(p)
    assert found[0].title.startswith("1 of 2")
    assert found[1].level == verify.BAD and "EPEL" in found[1].title


def test_verify_reads_the_system(info, monkeypatch):
    from petra_setup import verify
    info.demo, info.kernel_newest = False, "6.12.0-300.el10.x86_64"
    out = {"systemctl": "bad.service loaded failed failed Bad\n",
           "dkms": f"xpad/0.4, {info.kernel}, x86_64: installed\n"}
    monkeypatch.setattr(verify, "_run", lambda cmd, **k: out.get(cmd[0], ""))
    monkeypatch.setattr(verify, "_run_any", lambda cmd: "   [E] unreachable on boot\n")
    text = " ".join(f"{f.level}:{f.title} {f.detail}" for f in verify.look(Planner(info, "full")))
    assert "bad:Failed system services: bad.service" in text
    assert "bad:/etc/fstab has a mistake" in text
    assert "bad:Not built for the newest kernel: xpad" in text
    assert "note:A restart is waiting" in text


# ------------------------------------------------- the 0.3.1 audit (docs/CHANGELOG.md)
def test_a_step_cannot_be_planned_over_the_one_it_conflicts_with():
    info = system.demo()
    info.demo = False
    p = Planner(info, "full", checker=lambda text: "kmod-nvidia-open" in text)
    assert p.own_state(BY_ID["nvidia-elrepo"]).code in (DONE, RESTART)
    with pytest.raises(ParamError, match="is installed"):
        p.plan(["nvidia-driver"])


def test_lasting_effects_are_listed_and_kept_in_scripts(planner):
    later = [s.id for s in planner.lasting(planner.plan(["docker", "archives"]))]
    assert later == ["epel", "docker"]           # archives needs EPEL, which stays on
    script = planner.script(["docker"])
    assert "# These steps change things for later" in script
    assert "# Later: Ports a container publishes" in script


def test_every_step_that_leaves_something_running_or_open_says_so():
    for sid in ("restore-points", "docker", "tailscale", "static-ip", "jellyfin-firewall",
                "jellyfin", "nvidia-elrepo", "xpad", "xpadneo", "claude-desktop",
                "no-suspend", "epel", "elrepo", "rpmfusion-free", "unmount-drive"):
        assert BY_ID[sid].afterwards, sid


def test_restore_point_folder_is_read_from_its_settings():
    assert system.restore_dest("DEST=/mnt/backup\nKEEP=5\n") == "/mnt/backup"
    assert system.restore_dest("DEST=/mnt/my\\ drive\n") == "/mnt/my drive"
    assert system.restore_dest("KEEP=5\n") == ""


def test_stopping_the_mount_that_holds_restore_points_is_flagged(info):
    info.fstab = [system.FstabEntry("UUID=x", "/mnt/backup", "xfs", "defaults,nofail"),
                  system.FstabEntry("UUID=y", "/mnt/games", "xfs", "defaults,nofail")]
    info.restore_dest = "/mnt/backup"
    labels = dict(info.fstab_mounts())
    assert "RESTORE POINTS" in labels["/mnt/backup"] and "RESTORE" not in labels["/mnt/games"]


def test_static_address_keeps_the_computers_own_address(tmp_path):
    """The free-address check must not refuse the address this computer has now."""
    import subprocess
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "ip").write_text("#!/bin/sh\necho '2: enp5s0    inet 192.168.1.50/24 brd x'\n")
    (bindir / "ping").write_text("#!/bin/sh\nexit 0\n")      # everything answers
    for f in bindir.iterdir():
        f.chmod(0o755)
    run = BY_ID["static-ip"].commands[0].run
    env = {"PATH": f"{bindir}:/usr/bin:/bin"}
    own = subprocess.run(["bash", "-e", "-c", run.replace("@{ip_only}", "192.168.1.50")],
                         env=env, capture_output=True, text=True)
    other = subprocess.run(["bash", "-e", "-c", run.replace("@{ip_only}", "192.168.1.60")],
                           env=env, capture_output=True, text=True)
    assert own.returncode == 0 and "own address" in own.stdout
    assert other.returncode == 1 and "already answers" in other.stdout


def test_run_logs_are_kept_to_fifty(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    folder = tmp_path / "petra-setup"
    folder.mkdir()
    for i in range(60):
        (folder / f"run-20260101-{i:06d}.log").write_text("x")
    engine.Log()
    assert len(list(folder.glob("run-*.log"))) == 50


def test_text_mode_holds_back_a_step_that_became_ready_during_the_run(monkeypatch):
    from petra_setup import cli
    info = system.demo()
    info.demo = False
    p = Planner(info, "full", checker=lambda _t: False)
    calls = []
    monkeypatch.setattr(cli.subprocess, "call", lambda *a, **k: calls.append(a) or 0)
    r = cli.Runner(p, dry=False, yes=True, accept=True, restore_point=False)
    r.log = engine.Log()
    assert r.run_step(BY_ID["chrome"]) == 0          # non-free, never cleared before the run
    assert not calls and r.waiting == [BY_ID["chrome"]]


def test_the_check_never_says_all_well_next_to_a_note():
    from petra_setup import verify as v
    assert v.summary([v.Finding(v.OK, "a")]).startswith("Everything")
    assert "1 thing worth knowing" in v.summary([v.Finding(v.OK, "a"), v.Finding(v.NOTE, "b")])
    assert v.summary([v.Finding(v.BAD, "a"), v.Finding(v.NOTE, "b")]) == "1 thing to look at."


def test_an_old_ten_second_drive_wait_is_pointed_out(monkeypatch):
    from types import SimpleNamespace

    from petra_setup import verify as v
    from petra_setup.system import FstabEntry, SysInfo
    monkeypatch.setattr(v, "_run", lambda *_a, **_k: "")
    monkeypatch.setattr(v, "_run_any", lambda *_a, **_k: "")
    info = SysInfo()
    for wait, found in (("10s", True), ("90s", False)):
        info.fstab = [FstabEntry("UUID=x", "/mnt/nope", "xfs", f"nofail,x-systemd.device-timeout={wait}")]
        titles = [f.title for f in v._boot(SimpleNamespace(info=info))]
        assert "/mnt/nope is not mounted" in titles
        assert any("10 seconds" in x for x in titles) == found


def test_a_step_that_left_becomes_the_app_that_does_its_job(tmp_path):
    from petra_setup.engine import current, load_profile
    assert current(["vlc", "epel", "phosphor-watch", "drive-tools", "phosphor"]) == [
        "phosphor-watch", "epel", "phosphor-disk", "phosphor-local-ai"]
    f = tmp_path / "old.toml"
    f.write_text('steps = ["epel", "vlc", "drive-tools"]\n')
    assert load_profile(str(f))[0] == ["epel", "phosphor-watch", "phosphor-disk"]


def test_the_elrepo_driver_asks_for_epel_too():
    """Its packages need EPEL's egl libraries; with only ELRepo the install could fail."""
    from petra_setup.catalog import BY_ID
    assert "epel" in BY_ID["nvidia-elrepo"].requires
