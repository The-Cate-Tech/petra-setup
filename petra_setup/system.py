# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""What this computer is, read without changing anything and without root.

Every probe here is read-only. Each one tolerates a missing tool (it answers "unknown"),
so the same code runs on a bare server, inside a test, and on a system that is not Rocky.

The storage part answers one question above all: which disks may Phosphor Petra Installer ever offer
to erase? The rule (docs/STORAGE.md) is that a disk is offered only when nothing on it is
mounted, nothing on it is in use as swap, LVM, RAID or encryption, and it does not hold
the running system. The system disk is never offered for erasing, by anything.
"""

from __future__ import annotations

import ipaddress
import json
import os
import platform
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

SUPPORTED_PLATFORM = "platform:el10"
TARGET_IDS = ("rocky", "rhel")   # tested for; other Enterprise Linux 10 systems get a note
PCI_VENDORS = {"0x10de": "NVIDIA", "0x1002": "AMD", "0x8086": "Intel"}
JELLYFIN_FLATPAK = "org.jellyfin.JellyfinServer"
MOUNTABLE_FS = ("xfs", "ext4", "btrfs", "exfat", "ntfs", "vfat")   # "mount a drive" offers these
SNAPSHOT_FS = ("xfs", "ext4", "btrfs")   # need hard links, permissions and SELinux labels
SMALL_ROOT_GB = 100  # Anaconda's automatic layout gives / 70 GiB; warn below this
GIB = 1024 ** 3
# Mount points that belong to the running system. A disk holding any of them is the
# system disk; a mount at any of them is never offered to "stop mounting".
SYSTEM_MOUNTS = frozenset({"/", "/boot", "/boot/efi", "/efi", "/home", "/usr", "/var",
                           "/var/log", "/var/tmp", "/tmp", "/opt", "/srv", "/root",
                           "[SWAP]"})
HOLDER_TYPES = ("lvm", "crypt", "raid0", "raid1", "raid4", "raid5", "raid6", "raid10",
                "md", "mpath", "dm")


def _run(cmd: list[str], timeout: float = 6.0) -> str:
    """Output of a read-only command, or "" if it is missing, fails or hangs."""
    if not shutil.which(cmd[0]):
        return ""
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                             stdin=subprocess.DEVNULL, env={**os.environ, "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout if out.returncode == 0 else ""


def _read(path: str) -> str:
    try:
        return Path(path).read_text(errors="replace")
    except OSError:
        return ""


def human(size: int) -> str:
    """Bytes as lsblk would print them: 931.5G, 7.3T, 600M."""
    value = float(size)
    for unit in ("B", "K", "M", "G", "T", "P"):
        if value < 1024 or unit == "P":
            return f"{value:.0f}{unit}" if unit == "B" or value >= 100 else f"{value:.1f}{unit}"
        value /= 1024
    return f"{size}B"


def split_dm_name(name: str) -> tuple[str, str]:
    """('rl', 'root') from the device-mapper name 'rl-root'. LVM doubles a dash that is
    part of a name, so 'my--vg-my--lv' is ('my-vg', 'my-lv')."""
    parts = re.split(r"(?<!-)-(?!-)", name, maxsplit=1)
    if len(parts) != 2:
        return "", ""
    return parts[0].replace("--", "-"), parts[1].replace("--", "-")


@dataclass
class Gpu:
    vendor: str
    name: str = ""


@dataclass
class Volume:
    """One partition, logical volume or other layer, as lsblk reports it."""
    name: str
    size: str = ""
    fstype: str = ""
    uuid: str = ""
    label: str = ""
    mountpoints: list[str] = field(default_factory=list)
    type: str = "part"
    bytes: int = 0
    vg: str = ""        # for type "lvm": its volume group
    lv: str = ""        # for type "lvm": its logical volume name


@dataclass
class Drive:
    name: str
    size: str = ""
    model: str = ""
    serial: str = ""
    transport: str = ""
    removable: bool = False
    by_id: str = ""
    volumes: list[Volume] = field(default_factory=list)
    bytes: int = 0
    readonly: bool = False

    @property
    def path(self) -> str:
        """The stable name: /dev/disk/by-id/... when there is one."""
        return f"/dev/disk/by-id/{self.by_id}" if self.by_id else f"/dev/{self.name}"

    @property
    def mountpoints(self) -> list[str]:
        return [m for v in self.volumes for m in v.mountpoints]

    @property
    def is_system(self) -> bool:
        return any(m in SYSTEM_MOUNTS for m in self.mountpoints)

    @property
    def vgs(self) -> list[str]:
        return sorted({v.vg for v in self.volumes if v.type == "lvm" and v.vg})

    def why_not_erasable(self) -> str:
        """'' if this disk may be offered for erasing, else the reason, for a person."""
        if self.is_system:
            return "This is the system drive. Phosphor Petra Installer never erases it."
        if self.readonly:
            return "This drive is read-only."
        if self.bytes == 0:
            return "No medium (an empty card reader slot, say)."
        mounted = [m for m in self.mountpoints]
        if mounted:
            return ("In use: mounted at " + ", ".join(mounted) + ". Use 'Stop mounting a "
                    "drive' first.")
        if self.vgs:
            return ("Part of the storage pool (volume group) " + ", ".join(self.vgs) +
                    ". Use 'Take apart a storage pool' first.")
        holders = sorted({v.type for v in self.volumes if v.type in HOLDER_TYPES})
        if holders:
            return "In use as " + ", ".join(holders) + "."
        return ""

    def describe(self) -> str:
        kind = "removable" if self.removable else (self.transport.upper() or "disk")
        what = f"{self.model or 'Unknown model'} · {self.size} · {kind}"
        if self.serial:
            what += f" · serial {self.serial}"
        contents = [v for v in self.volumes if v.fstype or v.label]
        if not self.volumes:
            what += " · blank"
        elif contents:
            what += " · holds " + ", ".join(
                f"{v.fstype or 'data'}{' “' + v.label + '”' if v.label else ''} ({v.size})"
                for v in contents[:3])
        return what


@dataclass
class FstabEntry:
    spec: str
    mountpoint: str
    fstype: str
    options: str


@dataclass
class SysInfo:
    os_id: str = ""
    os_name: str = "unknown system"
    platform_id: str = ""
    arch: str = ""
    hostname: str = ""
    user: str = ""
    is_root: bool = False
    is_live: bool = False
    kernel: str = ""
    kernel_newest: str = ""
    secure_boot: bool | None = None
    selinux: str = ""
    desktop: str = ""
    gpus: list[Gpu] = field(default_factory=list)
    nvidia_loaded: bool = False
    nvidia_version: str = ""
    nvidia_route: str = ""        # "nvidia" (NVIDIA's repository) or "elrepo", if installed
    kernel_xpad: bool = False     # the running kernel was built with its own xpad
    has_flatpak: bool = False
    root_total_gb: float = 0.0
    root_free_gb: float = 0.0
    home_free_gb: float = 0.0
    home_used_gb: float = 0.0
    iface: str = ""
    gateway: str = ""
    lan_cidr: str = ""
    address: str = ""
    connection: str = ""
    vpn_killswitch: bool = False
    drives: list[Drive] = field(default_factory=list)
    fstab: list[FstabEntry] = field(default_factory=list)
    free_bytes: dict = field(default_factory=dict)   # mount point -> bytes free
    restore_points: bool = False   # petra-restore-point is installed and configured
    restore_dest: str = ""         # the folder restore points are kept in, if configured
    in_container: bool = False     # Docker, Podman, toolbox, distrobox...
    static_address: str = ""       # the address, when the connection already has a fixed one
    git_name: str = ""             # what git is set to already, for this user
    git_email: str = ""
    fetched_apps: list[str] = field(default_factory=list)   # installed by petra-fetch
    jellyfin_flatpak: bool = False # the Flatpak server is installed (Phosphor Petra Installer up to 0.3)
    # package names the Phosphor repository offers; None while it is not set up here or
    # could not be asked
    phosphor_listed: frozenset | None = None
    demo: bool = False

    # ------------------------------------------------------------------ derived facts
    @property
    def supported(self) -> bool:
        """Enterprise Linux 10 on x86_64: Rocky Linux 10 and RHEL 10 are the targets (D-92).
        Repositories, keys and package names are all for version 10, so 11 is not guessed."""
        return self.platform_id == SUPPORTED_PLATFORM and self.arch == "x86_64"

    @property
    def is_target(self) -> bool:
        return self.supported and self.os_id in TARGET_IDS

    @property
    def own_hostname(self) -> str:
        """The name this computer was given, or "" while it still has the installer's."""
        return "" if self.needs_hostname else self.hostname.split(".")[0]

    @property
    def has_nvidia(self) -> bool:
        return any(g.vendor == "NVIDIA" for g in self.gpus)

    @property
    def kernel_current(self) -> bool:
        """False when a newer kernel is installed than the one running: restart first."""
        return not self.kernel_newest or self.kernel == self.kernel_newest

    @property
    def is_gnome(self) -> bool:
        return "gnome" in self.desktop.lower()

    @property
    def needs_hostname(self) -> bool:
        return self.hostname.startswith("localhost") or not self.hostname

    @property
    def fstab_uuids(self) -> list[str]:
        return [e.spec[5:] for e in self.fstab if e.spec.upper().startswith("UUID=")]

    def blockers(self) -> list[str]:
        """Reasons nothing may run here at all. Previewing and exporting still work."""
        out = []
        if not self.supported:
            out.append(f"This is {self.os_name} ({self.arch or 'unknown CPU'}). Phosphor Petra Installer "
                       "is made for Rocky Linux 10 and RHEL 10 with GNOME, on x86_64, and "
                       "runs its steps nowhere else: they use dnf, Enterprise Linux "
                       "repositories and SELinux. Nothing here will be changed. You can "
                       "still read every step.")
        if self.is_live:
            out.append("This is the live installer session, not the installed system. "
                       "Anything installed here is gone at the next restart. Restart into "
                       "the installed system first.")
        if self.is_root:
            out.append("Phosphor Petra Installer is running as root. Run it as your own user: it asks "
                       "for sudo only for the commands that need it, and several steps "
                       "(Flatpak apps, desktop settings) belong to your user, not to root.")
        return out

    def warnings(self) -> list[str]:
        """Things worth knowing before starting. None of them stop a run by themselves."""
        out = []
        if not self.kernel_current:
            out.append(f"A newer kernel ({self.kernel_newest}) is installed than the one "
                       f"running ({self.kernel}). Restart before installing drivers, so "
                       "they are built for the kernel you will actually boot.")
        if self.supported and not self.is_target:
            out.append(f"{self.os_name} is a relative of the two systems Phosphor Petra Installer is made "
                       "for, Rocky Linux 10 and RHEL 10. The steps should work, but nobody "
                       "has tested them here.")
        if self.supported and self.desktop and not self.is_gnome:
            out.append(f"This is the {self.desktop} desktop. Phosphor Petra Installer is made for GNOME: "
                       "steps that change GNOME are switched off here, and the rest are "
                       "not tested on it.")
        if self.has_nvidia and self.secure_boot:
            out.append("Secure Boot is on. A driver built on this computer is not signed and "
                       "will not load, so use 'NVIDIA driver, Secure Boot-ready (ELRepo)', "
                       "which enrols ELRepo's key at the next restart (docs/DECISIONS.md, "
                       "D-48).")
        if self.selinux and self.selinux != "Enforcing":
            out.append(f"SELinux is {self.selinux}. Rocky ships it Enforcing, and every "
                       "step here is written to work with it left on.")
        if 0 < self.root_total_gb < SMALL_ROOT_GB:
            out.append(f"The root volume is {self.root_total_gb:.0f} GiB. The installer's "
                       "automatic layout gives / 70 GiB, and drivers, kernels and "
                       "system-wide Flatpaks all land there. This program installs Flatpaks "
                       "for your user (in /home) for that reason."
                       " Storage has two steps that can grow it; read docs/STORAGE.md "
                       "before using either.")
        if self.in_container:
            out.append("This is running inside a container. The computer's real drives can "
                       "look unused from in here, so every step that erases or mounts a "
                       "drive is switched off.")
        if self.vpn_killswitch:
            out.append("A VPN kill switch is active. It can block your home network and "
                       "Tailscale, so a media server or a static address may look broken "
                       "while it is on.")
        return out

    def summary(self) -> list[tuple[str, str]]:
        gpu = ", ".join(g.name or g.vendor for g in self.gpus) or "none found"
        boot = {True: "on", False: "off", None: "unknown"}[self.secure_boot]
        kernel = self.kernel + ("" if self.kernel_current else "  (restart pending)")
        rows = [("System", self.os_name), ("Kernel", kernel), ("Graphics", gpu),
                ("Secure Boot", boot), ("SELinux", self.selinux or "unknown"),
                ("Desktop", self.desktop or "none (text session)")]
        if self.root_total_gb:
            rows.append(("Root volume", f"{self.root_free_gb:.0f} GiB free of "
                                        f"{self.root_total_gb:.0f} GiB"))
        if self.lan_cidr:
            rows.append(("Network", f"{self.address} on {self.iface} ({self.lan_cidr})"))
        rows.append(("Restore points", "set up" if self.restore_points else "not set up"))
        return rows

    # ------------------------------------------------------------- storage queries
    def volumes(self):
        for d in self.drives:
            for v in d.volumes:
                yield d, v

    def volume(self, uuid: str) -> Volume | None:
        for _d, v in self.volumes():
            if v.uuid == uuid:
                return v
        return None

    def _drives_for_storage(self) -> list[Drive]:
        """The drives storage steps may consider. Inside a container none: the real
        system's mounts are invisible from there, so its disks would look unused. The
        container tests (PETRA_SETUP_TEST_LOOP=1) see only their own loop devices."""
        if os.environ.get("PETRA_SETUP_TEST_LOOP") == "1":
            return [d for d in self.drives if d.name.startswith("loop")]
        return [] if self.in_container else self.drives

    def mountable(self) -> list[tuple[str, str]]:
        """(UUID, description) for filesystems that are not mounted and not in fstab."""
        out, seen = [], set()
        for d in self._drives_for_storage():
            for v in d.volumes:
                if (v.fstype in MOUNTABLE_FS and v.uuid and not v.mountpoints and
                        v.uuid not in self.fstab_uuids and v.uuid not in seen and
                        not d.is_system):
                    seen.add(v.uuid)
                    what = " · ".join(x for x in (v.name, v.size, v.fstype,
                                                  d.model or d.name, v.label) if x)
                    out.append((v.uuid, what))
        return out

    def erasable(self) -> list[tuple[str, str]]:
        """(stable path, description) for every disk Phosphor Petra Installer may offer to erase."""
        return [(d.path, d.describe()) for d in self._drives_for_storage()
                if not d.why_not_erasable()]

    def drive_for(self, path: str) -> Drive | None:
        for d in self.drives:
            if path in (d.path, f"/dev/{d.name}"):
                return d
        return None

    def fstab_mounts(self) -> list[tuple[str, str]]:
        """(mount point, description) for fstab entries a person may stop mounting: not
        the system's own, not swap."""
        out = []
        for e in self.fstab:
            if e.mountpoint in SYSTEM_MOUNTS or e.fstype == "swap" or \
                    not e.mountpoint.startswith("/"):
                continue
            where = "mounted now" if self._mounted_at(e.mountpoint) else "not mounted now"
            if self.holds_restore_points(e.mountpoint):
                where += " · YOUR RESTORE POINTS ARE HERE"
            out.append((e.mountpoint, f"{e.mountpoint} · {e.fstype} · {where}"))
        return out

    def holds_restore_points(self, mountpoint: str) -> bool:
        d = self.restore_dest.rstrip("/")
        return bool(d) and (d == mountpoint or d.startswith(mountpoint.rstrip("/") + "/"))

    def _mounted_at(self, mountpoint: str) -> bool:
        return any(mountpoint in v.mountpoints for _d, v in self.volumes())

    def storage_targets(self) -> list[tuple[str, str]]:
        """(mount point, description) for mounted, non-system filesystems that can hold
        restore points or a backup: XFS, ext4 or Btrfs, which keep permissions, hard
        links and SELinux labels."""
        out, seen = [], set()
        for d, v in self.volumes():
            if v.fstype not in SNAPSHOT_FS:
                continue
            for m in v.mountpoints:
                if m in SYSTEM_MOUNTS or m in seen:
                    continue
                seen.add(m)
                free = self.free_bytes.get(m)
                room = f" · {human(free)} free" if free is not None else ""
                out.append((m, f"{m} · {v.fstype} · {d.model or d.name}{room}"))
        return out

    def vg_names(self) -> list[str]:
        return sorted({v.vg for _d, v in self.volumes() if v.type == "lvm" and v.vg})

    def pools(self) -> list[tuple[str, str]]:
        """(volume group, description) for volume groups that may be taken apart: none
        of their volumes is mounted and none holds the system."""
        out = []
        allowed = {d.name for d in self._drives_for_storage()}
        for vg in self.vg_names():
            lvs = [(d, v) for d, v in self.volumes() if v.type == "lvm" and v.vg == vg]
            if not {d.name for d, _v in lvs} <= allowed:
                continue
            if any(v.mountpoints for _d, v in lvs):
                continue
            disks = sorted({d.name for d, _v in lvs})
            if any(self.drive_for(f"/dev/{n}").is_system for n in disks):
                continue
            names = sorted({v.lv for _d, v in lvs})
            out.append((vg, f"{vg} · volumes {', '.join(names)} · on {', '.join(disks)}"))
        return out

    def pool_uuids(self, vg: str) -> list[str]:
        return sorted({v.uuid for _d, v in self.volumes()
                       if v.type == "lvm" and v.vg == vg and v.uuid})

    # ------------------------------------------------------- the root volume group
    def root_lvm(self) -> dict:
        """Where / lives when it is an LVM volume: its volume group, its own and /home's
        logical volumes, sizes, and the free space left in the group (an estimate from
        lsblk: the sum of the group's partitions minus its volumes)."""
        root = home = None
        if self.in_container:
            return {}
        for _d, v in self.volumes():
            if "/" in v.mountpoints and v.type == "lvm":
                root = v
            if "/home" in v.mountpoints and v.type == "lvm":
                home = v
        if root is None:
            return {}
        pv_bytes, lv_bytes = 0, {}
        for d in self.drives:
            for v in d.volumes:
                if v.type == "lvm" and v.vg == root.vg:
                    lv_bytes[v.lv] = v.bytes
        # partitions or whole disks that carry this group's volumes
        for d in self.drives:
            if root.vg in d.vgs:
                pv_bytes += sum(v.bytes for v in d.volumes if v.fstype == "LVM2_member") or d.bytes
        free = max(0, pv_bytes - sum(lv_bytes.values()))
        return {
            "vg": root.vg, "root_lv": root.lv, "root_fs": root.fstype, "root_uuid": root.uuid,
            "root_bytes": root.bytes,
            "home_lv": home.lv if home is not None and home.vg == root.vg else "",
            "home_fs": home.fstype if home is not None else "",
            "home_uuid": home.uuid if home is not None else "",
            "home_bytes": home.bytes if home is not None else 0,
            "free_bytes": free,
        }


# ------------------------------------------------------------------------------ probes
def _os_release() -> dict:
    out = {}
    for line in (_read("/etc/os-release") or _read("/usr/lib/os-release")).splitlines():
        key, sep, value = line.partition("=")
        if sep:
            out[key.strip()] = value.strip().strip('"')
    return out


def _secure_boot() -> bool | None:
    try:
        for p in Path("/sys/firmware/efi/efivars").glob("SecureBoot-*"):
            data = p.read_bytes()
            return len(data) >= 5 and data[4] == 1
    except OSError:
        pass
    text = _run(["mokutil", "--sb-state"]).lower()
    if "enabled" in text:
        return True
    if "disabled" in text:
        return False
    return False if not Path("/sys/firmware/efi").exists() else None


def _kernel_option(kernel: str, name: str) -> bool:
    """Whether the running kernel was built with an option, as =y or =m. Enterprise Linux
    keeps the build configuration in both places."""
    for path in (f"/lib/modules/{kernel}/config", f"/boot/config-{kernel}"):
        text = _read(path)
        if text:
            return bool(re.search(rf"^{name}=[ym]$", text, re.M))
    return False


def _gpus() -> list[Gpu]:
    names = {}
    for line in _run(["lspci", "-D"]).splitlines():
        slot, _, rest = line.partition(" ")
        names[slot] = rest.partition(": ")[2]
    found = []
    try:
        devices = sorted(Path("/sys/bus/pci/devices").iterdir())
    except OSError:
        devices = []
    for dev in devices:
        if not _read(str(dev / "class")).strip().startswith("0x03"):
            continue
        vendor = PCI_VENDORS.get(_read(str(dev / "vendor")).strip(), "Other")
        found.append(Gpu(vendor, names.get(dev.name, vendor + " graphics")))
    return found


def natural_key(text: str) -> list:
    """Sort key that orders 211.9 before 211.74, as `sort -V` does."""
    return [(0, int(p)) if p.isdigit() else (1, p) for p in re.split(r"(\d+)", text) if p]


def _newest_kernel() -> str:
    """Version-release.arch of the newest installed kernel, in uname -r's format."""
    out = _run(["rpm", "-q", "kernel-core", "--qf", "%{VERSION}-%{RELEASE}.%{ARCH}\n"])
    return max(out.split(), key=natural_key, default="")


def _network(info: SysInfo) -> None:
    try:
        routes = json.loads(_run(["ip", "-j", "route", "show", "default"]) or "[]")
        if not routes:
            return
        info.iface, info.gateway = routes[0].get("dev", ""), routes[0].get("gateway", "")
        addrs = json.loads(_run(["ip", "-j", "-4", "addr", "show", "dev", info.iface]) or "[]")
        for a in (addrs[0].get("addr_info", []) if addrs else []):
            if a.get("family") == "inet":
                iface = ipaddress.ip_interface(f"{a['local']}/{a['prefixlen']}")
                info.address, info.lan_cidr = str(iface), str(iface.network)
                break
    except (ValueError, KeyError, IndexError, TypeError):
        return
    for line in _run(["nmcli", "-t", "-f", "NAME,DEVICE", "connection", "show",
                      "--active"]).splitlines():
        name, _, dev = line.rpartition(":")
        if dev == info.iface:
            info.connection = name.replace("\\:", ":")
        if "killswitch" in name.lower():
            info.vpn_killswitch = True


LSBLK_COLUMNS = "NAME,SIZE,TYPE,MODEL,SERIAL,TRAN,RM,RO,FSTYPE,UUID,LABEL,MOUNTPOINTS"


def parse_lsblk(raw: str, by_id: dict | None = None) -> list[Drive]:
    """Drives from `lsblk -J -b -o LSBLK_COLUMNS`. Kept separate from the probe so tests
    can feed it real output from real machines."""
    try:
        devices = json.loads(raw).get("blockdevices", []) if raw else []
    except ValueError:
        return []
    by_id = by_id or {}
    allow_loop = os.environ.get("PETRA_SETUP_TEST_LOOP") == "1"   # container tests only

    def size_of(node: dict) -> int:
        try:
            return int(node.get("size") or 0)
        except (TypeError, ValueError):
            return 0

    def volumes(node: dict) -> list[Volume]:
        out = []
        for c in node.get("children") or []:
            vol = Volume(c.get("name", ""), human(size_of(c)), c.get("fstype") or "",
                         c.get("uuid") or "", c.get("label") or "",
                         [m for m in (c.get("mountpoints") or []) if m],
                         c.get("type") or "part", size_of(c))
            if vol.type == "lvm":
                vol.vg, vol.lv = split_dm_name(vol.name)
            out.append(vol)
            out.extend(volumes(c))
        return out

    drives = []
    for d in devices:
        kind = d.get("type")
        if kind != "disk" and not (allow_loop and kind == "loop"):
            continue   # skips optical drives, zram, and loop devices
        name = d.get("name", "")
        if name.startswith(("zram", "sr")):
            continue
        drive = Drive(name, human(size_of(d)), (d.get("model") or "").strip(),
                      (d.get("serial") or "").strip(), d.get("tran") or "",
                      str(d.get("rm")) in ("1", "True", "true"), by_id.get(name, ""),
                      volumes(d), size_of(d), str(d.get("ro")) in ("1", "True", "true"))
        if d.get("fstype"):  # a filesystem or PV straight on the disk, no partition table
            drive.volumes.insert(0, Volume(name, drive.size, d.get("fstype") or "",
                                           d.get("uuid") or "", d.get("label") or "",
                                           [m for m in (d.get("mountpoints") or []) if m],
                                           "disk", drive.bytes))
        drives.append(drive)
    return drives


def _by_id() -> dict:
    out = {}
    try:
        for link in sorted(Path("/dev/disk/by-id").iterdir()):
            if "-part" not in link.name and not link.name.startswith(
                    ("wwn-", "dm-", "lvm-", "nvme-eui.", "nvme-nvme.")):
                out.setdefault(os.path.basename(os.path.realpath(link)), link.name)
    except OSError:
        pass
    return out


def parse_fstab(text: str) -> list[FstabEntry]:
    out = []
    for line in text.splitlines():
        fields = line.split("#", 1)[0].split()
        if len(fields) >= 4:
            out.append(FstabEntry(fields[0], fields[1].replace("\\040", " "), fields[2],
                                  fields[3]))
    return out


def detect() -> SysInfo:
    if os.environ.get("PETRA_SETUP_DEMO"):
        return demo()
    rel = _os_release()
    info = SysInfo(
        os_id=rel.get("ID", ""),
        os_name=rel.get("PRETTY_NAME") or rel.get("NAME") or "unknown system",
        platform_id=rel.get("PLATFORM_ID", ""),
        arch=platform.machine(),
        hostname=platform.node(),
        user=os.environ.get("USER") or os.environ.get("LOGNAME") or "",
        is_root=os.geteuid() == 0,
        kernel=platform.release(),
        desktop=os.environ.get("XDG_CURRENT_DESKTOP", ""),
        has_flatpak=bool(shutil.which("flatpak")),
    )
    root_fs = _run(["findmnt", "-n", "-o", "FSTYPE", "/"]).strip()
    info.is_live = root_fs == "overlay" and Path("/run/initramfs/live").exists()
    info.kernel_newest = _newest_kernel()
    info.secure_boot = _secure_boot()
    info.kernel_xpad = _kernel_option(info.kernel, "CONFIG_JOYSTICK_XPAD")
    info.selinux = _run(["getenforce"]).strip()
    info.gpus = _gpus()
    info.nvidia_version = _read("/sys/module/nvidia/version").strip()
    info.nvidia_loaded = bool(info.nvidia_version)
    if _run(["rpm", "-q", "kmod-nvidia-open"]) or _run(["rpm", "-q", "kmod-nvidia"]):
        info.nvidia_route = "elrepo"
    elif _run(["rpm", "-q", "nvidia-open"]) or _run(["rpm", "-q", "nvidia-kmod-common"]):
        info.nvidia_route = "nvidia"
    for attr, path in (("root", "/"), ("home", "/home")):
        try:
            usage = shutil.disk_usage(path)
        except OSError:
            continue
        if attr == "root":
            info.root_total_gb, info.root_free_gb = usage.total / GIB, usage.free / GIB
        else:
            info.home_free_gb, info.home_used_gb = usage.free / GIB, usage.used / GIB
    _network(info)
    info.drives = parse_lsblk(_run(["lsblk", "-J", "-b", "-o", LSBLK_COLUMNS]), _by_id())
    # lsblk reads filesystem types from udev's database; where that is missing or stale,
    # the kernel's own mount table still knows what a mounted filesystem is
    mounted = {}
    for line in _read("/proc/self/mounts").splitlines():
        fields = line.split()
        if len(fields) >= 3:
            mounted.setdefault(fields[1].replace("\\040", " "), fields[2])
    for _d, v in info.volumes():
        if not v.fstype and v.mountpoints:
            v.fstype = mounted.get(v.mountpoints[0], "")
    info.fstab = parse_fstab(_read("/etc/fstab"))
    for _d, v in info.volumes():
        for m in v.mountpoints:
            try:
                info.free_bytes[m] = shutil.disk_usage(m).free
            except OSError:
                pass
    info.restore_points = (os.access("/usr/local/sbin/petra-restore-point", os.X_OK)
                           and os.path.exists("/etc/petra-restore-point.conf"))
    info.restore_dest = restore_dest(_read("/etc/petra-restore-point.conf"))
    if info.connection:
        method = _run(["nmcli", "-g", "ipv4.method", "connection", "show", info.connection])
        info.static_address = info.address if method.strip() == "manual" else ""
    info.git_name = _run(["git", "config", "--global", "user.name"]).strip()
    info.git_email = _run(["git", "config", "--global", "user.email"]).strip()
    state = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    try:
        info.fetched_apps = sorted(os.listdir(os.path.join(state, "petra-setup", "fetched")))
    except OSError:
        pass
    if _run(["rpm", "-q", "claude-desktop"]) or os.path.isdir("/opt/claude-desktop"):
        info.fetched_apps.append("claude-desktop")
    info.jellyfin_flatpak = any(
        os.path.isdir(f"{root}/app/{JELLYFIN_FLATPAK}") for root in
        (os.path.expanduser("~/.local/share/flatpak"), "/var/lib/flatpak"))
    info.phosphor_listed = phosphor_listed()
    virt = _run(["systemd-detect-virt", "--container"]).strip()
    info.in_container = (virt not in ("", "none") or os.path.exists("/run/.containerenv")
                         or os.path.exists("/.dockerenv"))
    return info


def phosphor_listed(cache: str = "/var/cache/dnf") -> frozenset | None:
    """The names of the packages the Phosphor repository offers, read from the copy of its
    list that dnf keeps, which any account may read. Nothing is run as root and nothing
    is fetched: asking dnf itself would mean accepting the repository's key once more for
    this account alone. None when the repository is not set up here or has no list yet.

    The copy is as fresh as dnf's last look (at most six hours old after any dnf command
    run with sudo), so an app published this hour can be missing until 'Update everything'."""
    import bz2
    import glob
    import gzip
    import lzma
    if not _run(["rpm", "-q", "phosphor-repo"]):
        return None
    files = glob.glob(os.path.join(cache, "phosphor-*", "repodata", "*primary.xml*"))
    if not files:
        return None
    newest = max(files, key=os.path.getmtime)
    opener = {".gz": gzip.open, ".xz": lzma.open, ".bz2": bz2.open}.get(
        os.path.splitext(newest)[1], open)
    try:
        with opener(newest, "rt", errors="replace") as f:
            text = f.read()
    except (OSError, EOFError, ValueError, lzma.LZMAError):
        return None
    return frozenset(re.findall(r"<name>([^<\s]+)</name>", text)) or None


def restore_dest(conf: str) -> str:
    """DEST from /etc/petra-restore-point.conf, which the helper writes with printf %q."""
    import shlex
    for line in conf.splitlines():
        if line.startswith("DEST="):
            try:
                words = shlex.split(line[5:])
            except ValueError:
                return ""
            return words[0] if words else ""
    return ""


def demo() -> SysInfo:
    """A made-up fresh Rocky workstation, modelled on a real one, for previews,
    screenshots and tests. Nothing runs in demo mode."""
    t = 1024 ** 4
    g = GIB
    nvme = Drive("nvme0n1", "953.9G", "WDC PC SN530", "20431X400123", "nvme", False,
                 "nvme-WDC_PC_SN530_20431X400123", [
                     Volume("nvme0n1p1", "600M", "vfat", "4A2B-9C1D", "", ["/boot/efi"],
                            "part", 600 * 1024 ** 2),
                     Volume("nvme0n1p2", "2.0G", "xfs", "c3d4e5f6-a7b8-4c9d-8e0f-2a3b4c5d6e7f",
                            "", ["/boot"], "part", 2 * g),
                     Volume("nvme0n1p3", "951.3G", "LVM2_member", "pv-uuid", "", [], "part",
                            int(951.3 * g)),
                     Volume("rl-root", "70.0G", "xfs", "a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d",
                            "", ["/"], "lvm", 70 * g, "rl", "root"),
                     Volume("rl-swap", "32.0G", "swap", "8a08204b", "", ["[SWAP]"], "lvm",
                            32 * g, "rl", "swap"),
                     Volume("rl-home", "849.3G", "xfs", "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
                            "", ["/home"], "lvm", int(849.3 * g), "rl", "home")],
                 int(953.9 * g))
    hdd = Drive("sda", "7.3T", "ST8000DM004-2U9188", "ZA1B2C3D", "sata", False,
                "ata-ST8000DM004-2U9188_ZA1B2C3D", [
                    Volume("sda1", "7.3T", "xfs", "6f1d2c3b-4a59-4e6d-8c7b-9a0e1f2d3c4b", "",
                           ["/mnt/static_storage"], "part", int(7.3 * t))], int(7.3 * t))
    ssd1 = Drive("sdb", "931.5G", "CT1000MX500SSD1", "2101E5A0C0DE", "sata", False,
                 "ata-CT1000MX500SSD1_2101E5A0C0DE", [], int(931.5 * g))
    ssd2 = Drive("sdc", "931.5G", "CT1000BX500SSD1", "2209E6B1F00D", "sata", False,
                 "ata-CT1000BX500SSD1_2209E6B1F00D", [], int(931.5 * g))
    usb = Drive("sdd", "28.9G", "USB 3.2.1 FD", "", "usb", True, "usb-PNY_USB_3.2.1_FD", [
        Volume("sdd1", "28.9G", "exfat", "5E2A-11F0", "OLDSTICK", [], "part", int(28.9 * g))],
        int(28.9 * g))
    old = Drive("sde", "1.8T", "WDC WD20EZRZ-00Z5HB0", "WD-WCC4M0000001", "sata", False,
                "ata-WDC_WD20EZRZ-00Z5HB0_WD-WCC4M0000001", [
                    Volume("sde1", "1.8T", "LVM2_member", "pv-old", "", [], "part", int(1.8 * t)),
                    Volume("oldpool-data", "1.8T", "xfs", "0d6c0b0e-6a51-4c47-9d1c-1f1b8a3c2e77",
                           "", [], "lvm", int(1.8 * t), "oldpool", "data")], int(1.8 * t))
    return SysInfo(
        os_id="rocky", os_name="Rocky Linux 10.3 (Red Quartz)", platform_id=SUPPORTED_PLATFORM,
        arch="x86_64", hostname="localhost-live", user="workstation",
        kernel="6.12.0-211.74.1.el10_3.x86_64", kernel_newest="6.12.0-211.74.1.el10_3.x86_64",
        secure_boot=False, selinux="Enforcing", desktop="GNOME",
        gpus=[Gpu("NVIDIA", "NVIDIA Corporation AD103 [GeForce RTX 4070 Ti SUPER]")],
        has_flatpak=True, root_total_gb=70, root_free_gb=61, home_free_gb=826,
        home_used_gb=11, iface="enp42s0", gateway="192.168.1.1",
        lan_cidr="192.168.1.0/24", address="192.168.1.20/24",
        connection="Wired connection 1", drives=[nvme, hdd, ssd1, ssd2, usb, old],
        fstab=parse_fstab(
            "UUID=a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d / xfs defaults 0 0\n"
            "UUID=c3d4e5f6-a7b8-4c9d-8e0f-2a3b4c5d6e7f /boot xfs defaults 0 0\n"
            "UUID=4A2B-9C1D /boot/efi vfat umask=0077 0 2\n"
            "UUID=b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e /home xfs defaults 0 0\n"
            "UUID=8a08204b none swap defaults 0 0\n"
            "UUID=6f1d2c3b-4a59-4e6d-8c7b-9a0e1f2d3c4b /mnt/static_storage xfs "
            "defaults,nofail 0 0\n"),
        free_bytes={"/mnt/static_storage": 726 * g, "/": 61 * g, "/home": 826 * g},
        demo=True,
    )
