# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""What a step is made of, and the small makers every step module shares.

The rules for writing a step (tests/test_catalog.py enforces them):

  * Commands are plain shell, shown to the person exactly as they run. The only
    indirection allowed is a reviewed script shipped in petra_setup/helpers and named as
    @{helper:NAME}; the window shows that script on request (docs/DECISIONS.md, D-30).
  * A value typed by the person appears only as @{name}. The engine validates it and
    shell-quotes it; never put @{name} inside quotes yourself.
  * `check` exits 0 when the step is already done. It runs often and unattended, so it
    must be read-only, quick, and must not need root.
  * Anything fetched from a git repository is pinned to a commit that was read first.
  * A repository's signing key is checked against a fingerprint recorded here before it
    is trusted (KEYS), and the check refuses a download holding any key not recorded.
  * Every step names its licence. `nonfree` means the software is not free software;
    `encumbered` means it is free software that implements patented formats. Either one
    needs `terms_url`, and the person must accept before it runs.
  * `danger` marks a step that erases data ("erases") or cannot be undone ("permanent").
    It then needs a `confirm` parameter, it is never ticked for anyone, never saved in a
    profile, never part of a preset, and never run by `--yes` without its confirmation.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .system import SysInfo

# Reviewed pins. To move one: read the diff between the old and new commit, then change
# it here and say so in CHANGELOG.md.
PINS = {
    # xpadneo v0.11-pre-99-g56b538d: the commit that built against 6.12.0-211.74.1.el10_2
    "xpadneo": "56b538d951300bf804f6631738603c5eb14c04f0",
    # paroj/xpad 2026-11-30 "install the DKMS module to /updates": read, and built with
    # DKMS against 6.12.0-264.22.1.el10_3 (with the one-line fix in steps/gaming.py)
    "xpad": "574ae4ee61f5b460eec5238c874228f4d55211f4",
}

# Signing keys, recorded 2026-12-06. Each entry is (where the key is fetched from, the
# primary-key fingerprints the download may contain). A download holding any other key is
# refused. The second source each fingerprint was compared against is in THIRD-PARTY.md.
KEYS: dict[str, tuple[str, tuple[str, ...]]] = {
    # The Phosphor repository, Cate-Tech's own (KEY-FINGERPRINT in phosphor-packages)
    "phosphor-repo": ("/etc/pki/rpm-gpg/RPM-GPG-KEY-phosphor",
                      ("C3D792DCE6E66F95487A5D27BC3F4AFEA53D7305",)),
    "epel": ("/etc/pki/rpm-gpg/RPM-GPG-KEY-EPEL-10",
             ("7D8D15CBFC4E62688591FB2633D98517E37ED158",)),
    "rpmfusion-free": ("/etc/pki/rpm-gpg/RPM-GPG-KEY-rpmfusion-free-el-10",
                       ("5FC4AE73FC2B08B9DFE7EB990C8489D8DB85DDD7",)),
    "rpmfusion-nonfree": ("/etc/pki/rpm-gpg/RPM-GPG-KEY-rpmfusion-nonfree-el-10",
                          ("06DEE60AC32C1F081BD547DBF447105D1BC7B804",)),
    "elrepo": ("/etc/pki/rpm-gpg/RPM-GPG-KEY-v2-elrepo.org",
               ("B8A755874DA240C9DAC4E71551600989EAA31D4A",)),
    "nvidia": ("https://developer.download.nvidia.com/compute/cuda/repos/rhel10/x86_64/"
               "CDF6BA43.pub", ("327FC5D76A76DC2099AEF71F7ABC4241CDF6BA43",)),
    "librewolf": ("https://repo.librewolf.net/pubkey.gpg",
                  ("662E3CDD6FE329002D0CA5BB40339DD82B12EF16",)),
    "tailscale": ("https://pkgs.tailscale.com/stable/rhel/10/repo.gpg",
                  ("2596A99EAAB33821893C0A79458CA832957F5868",)),
    "brave": ("https://brave-browser-rpm-release.s3.brave.com/brave-core.asc",
              ("DBF1A116C220B8C7164F98230686B78420038257",
               "47D32A74E9A9E013A4B4926C68D513D36A73CD96",
               "B2A3DCA350E67256740DF904DE4EC67BE4B0DCA0")),
    "google": ("https://dl.google.com/linux/linux_signing_key.pub",
               ("EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796",)),
    "microsoft": ("https://packages.microsoft.com/keys/microsoft.asc",
                  ("BC528686B50D79E339D3721CEB3E94ADBE1229CF",)),
    "docker": ("https://download.docker.com/linux/rhel/gpg",
               ("060A61C51B558A7F742B77AAC52FEB6B621E9F35",)),
    "anthropic": ("https://downloads.claude.ai/keys/claude-code.asc",
                  ("31DDDE24DDFAB679F42D7BD2BAA929FF1A7ECACE",)),
}

ENCUMBERED_TERMS = "https://rpmfusion.org/FAQ#Free_repository"
FS_CHOICES = (("xfs", "XFS: Rocky's own choice, fast, for Linux only"),
              ("ext4", "ext4: the most widely understood Linux filesystem"),
              ("exfat", "exFAT: readable by Windows and macOS too, no Linux permissions"))


@dataclass(frozen=True)
class Param:
    key: str
    label: str
    help: str = ""
    # text, hostname, dir, cidr, ipv4, ipv4_prefix, choice, multichoice, confirm, size
    kind: str = "text"
    default: str = ""
    default_from: str = ""   # name of a SysInfo attribute holding a detected default
    pattern: str = ""        # text: the whole value must match; confirm: the exact word
    choices_from: str = ""   # choice/multichoice: SysInfo method returning (value, label)s
    choices: tuple[tuple[str, str], ...] = ()   # ...or a fixed list
    min_count: int = 1       # multichoice: how many must be picked
    example: str = ""


@dataclass(frozen=True)
class Cmd:
    run: str                 # the exact shell text
    note: str = ""           # one line saying what it does
    interactive: bool = False  # waits for the person (prints a sign-in link, say)


@dataclass(frozen=True)
class Step:
    id: str
    group: str
    title: str
    summary: str
    why: str
    license: str
    commands: tuple[Cmd, ...]
    check: str = ""
    live_check: str = ""     # passes only once the step is in effect (after a restart)
    nonfree: bool = False
    encumbered: bool = False
    danger: str = ""         # "erases" (erases data) or "permanent" (cannot be undone)
    terms_url: str = ""
    source_url: str = ""
    params: tuple[Param, ...] = ()
    requires: tuple[str, ...] = ()   # "a|b" means either one will do
    conflicts: tuple[str, ...] = ()  # steps that cannot be ticked or installed alongside
    notes: tuple[str, ...] = ()
    undo: tuple[str, ...] = ()
    reboot: bool = False
    relogin: bool = False    # takes effect at the next login
    recommended: bool = False
    repeatable: bool = False
    also_in: tuple[str, ...] = ()   # editions this step joins besides the ones it earns
    shown_in: tuple[str, ...] = ()  # other groups whose page offers this step as well
    unsupported: str = ""    # said plainly when the publisher does not support this route
    untested: str = ""       # said plainly when a step has not yet run on a real computer
    # What this step changes for later, beyond the run: lasting effects a person should
    # know before saying yes (a port left open, a key the firmware trusts, updates that
    # now come from a vendor). Shown in the step's details and once more before the run.
    afterwards: tuple[str, ...] = ()
    when: Callable[[SysInfo], tuple[str, str]] | None = None
    derive: Callable[[dict, SysInfo], dict] | None = None

    @property
    def needs_terms(self) -> bool:
        return self.nonfree or self.encumbered

    @property
    def destructive(self) -> bool:
        return bool(self.danger)

    @property
    def danger_words(self) -> str:
        return {"erases": "ERASES DATA", "permanent": "CANNOT BE UNDONE"}.get(self.danger, "")


def alternatives(requirement: str) -> list[str]:
    """The step ids one requirement accepts: "a|b" is satisfied by either."""
    return requirement.split("|")


# ------------------------------------------------------------------------ conditions
OK = ("", "")


def needs_current_kernel(info: SysInfo) -> tuple[str, str]:
    if not info.kernel_current:
        return ("blocked", f"Restart first: kernel {info.kernel_newest} is installed but "
                           f"{info.kernel} is running, and this is built for the running one.")
    return OK


def gnome(info: SysInfo) -> tuple[str, str]:
    return OK if info.is_gnome else ("na", "This belongs to the GNOME desktop.")


def has_gpu(vendor: str):
    def check(info: SysInfo) -> tuple[str, str]:
        if not any(g.vendor == vendor for g in info.gpus):
            return ("na", f"No {vendor} graphics was found in this computer.")
        return OK
    return check


# ---------------------------------------------------------------------- small makers
def key_check(which: str, path: str = "") -> Cmd:
    """Compare a signing key with the fingerprints recorded in KEYS. A URL is fetched,
    checked and imported into rpm's trusted keys; a local file (one a release package
    just installed) is checked where it lies, and dnf imports it when first needed. With
    `path`, the key at that path (one unpacked from a package) is checked and trusted."""
    where, fingerprints = KEYS[which]
    where = path or where
    want = " ".join(fingerprints)
    lines = []
    if where.startswith("https://"):
        lines += ["key=$(mktemp)", "trap 'rm -f \"$key\"' EXIT",
                  f'curl -fsSL -o "$key" {where}']
    else:
        lines.append(f"key={where}")
    lines += [
        "got=$(gpg --show-keys --with-colons \"$key\" 2>/dev/null "
        "| awk -F: '/^pub:/ {p=1; next} /^fpr:/ && p {print $10; p=0}' || true)",
        f'want="{want}"',
        'if [ -z "$got" ]; then echo "No signing key could be read. Stopping."; exit 1; fi',
        'for f in $got; do',
        '  case " $want " in',
        '    *" $f "*) ;;',
        '    *) echo "The signing key $f is NOT one Phosphor Petra Installer recorded. Stopping: see '
        'this step\'s notes."; exit 1 ;;',
        '  esac',
        'done',
        'echo "Every signing key matches a fingerprint recorded in Phosphor Petra Installer."',
    ]
    if where.startswith("https://"):
        lines += ['sudo rpm --import "$key"']
        note = ("Fetch the publisher's signing key, refuse it unless every key in it "
                "matches a fingerprint recorded in Phosphor Petra Installer, then trust it.")
    elif path:
        lines += ['sudo rpm --import "$key"']
        note = ("Compare the key inside the package with the fingerprint recorded in "
                "Phosphor Petra Installer, and trust it only if it matches.")
    else:
        note = ("Check the signing key the release package installed against the "
                "fingerprint recorded in Phosphor Petra Installer.")
    return Cmd("\n".join(lines), note)


def repo_file(name: str, body: str, what: str) -> Cmd:
    """Write a .repo file whose every line is in this catalog, rather than fetching the
    publisher's: a fetched file could point anywhere or turn gpgcheck off."""
    return Cmd(f"sudo tee /etc/yum.repos.d/{name}.repo >/dev/null <<'REPO'\n{body.strip()}\nREPO",
               f"Write {what}'s repository file, with signature checking on.")


def flatpak(id: str, group: str, title: str, app: str, summary: str, why: str,
            license: str, **extra) -> Step:
    requires = ("flathub",) + tuple(extra.pop("requires", ()))
    notes = tuple(extra.pop("notes", ())) + (FLATPAK_NOTE,)
    return Step(
        id=id, group=group, title=title, summary=summary, why=why, license=license,
        check=f"flatpak info --user {app} >/dev/null 2>&1",
        commands=(Cmd(f"flatpak install --user -y flathub {app}",
                      "Install it for your user only, from Flathub."),),
        source_url=f"https://flathub.org/apps/{app}",
        undo=(f"flatpak uninstall --user {app}",),
        requires=requires, notes=notes, **extra)


def fetched(id: str, title: str, package: str, summary: str, why: str, license: str,
            older_flatpak: str, notes: tuple[str, ...] = (), **extra) -> Step:
    """A Proton app: an RPM from its publisher, who has no repository for Enterprise Linux.
    `older_flatpak`: the Flatpak that 0.3 and older installed, which still counts."""
    return Step(
        id=id, group="apps", title=title, summary=summary, why=why, license=license,
        check=f"rpm -q {package} >/dev/null 2>&1 || "
              f"flatpak info --user {older_flatpak} >/dev/null 2>&1",
        commands=(Cmd(f"bash @{{helper:petra-fetch}} install {id}",
                      "Fetch the newest release, check it against what its publisher put "
                      "beside it, and hand it to dnf."),),
        undo=(f"sudo dnf remove {package}",),
        notes=notes + ("Updates: 'Update the apps dnf cannot' fetches newer releases.",),
        **extra)


def enrol_key(der: str, who: str) -> Cmd:
    """With Secure Boot on, ask the firmware to trust a module-signing key at the next
    restart. mokutil's own password prompt cannot be answered in the run pane, so a
    one-time code is printed and its hash handed to mokutil instead (D-48).

    One restart can enrol several keys, but only the code given with the LAST request
    works (mokutil rewrites MokAuth each time), and a key that is already waiting is
    skipped without touching the code. So the run keeps its latest code in $PETRA_WORK
    and says which one counts (D-80)."""
    run = "\n".join([
        f"der={der}",
        'sb=$(sudo mokutil --sb-state 2>&1 || true)',
        'state=$(sudo mokutil --test-key "$der" 2>&1 || true)',
        'if ! grep -q "SecureBoot enabled" <<< "$sb"; then',
        '  echo "Secure Boot is off, so there is no key to enrol now."',
        'elif grep -qE "already enrolled|already in db" <<< "$state"; then',
        f'  echo "The firmware already trusts {who}\'s key."',
        'elif grep -q "already in the enrollment request" <<< "$state"; then',
        '  if [ -s "$PETRA_WORK/mok.code" ]; then',
        f'    echo "{who}\'s key is already waiting for the next restart. The code is still:'
        ' $(cat "$PETRA_WORK/mok.code")"',
        '  else',
        f'    echo "{who}\'s key is already waiting for the next restart. Use the code you '
        'were given when it was requested. Lost it? In a terminal, sudo mokutil '
        '--list-new shows every key waiting, sudo mokutil --revoke-import cancels them all, '
        'and sudo mokutil --import FILE asks you to choose a new code for each one again."',
        '  fi',
        'elif grep -q "is not enrolled" <<< "$state"; then',
        '  code=$(shuf -i 10000000-99999999 -n 1)',
        '  sudo mokutil --generate-hash="$code" | tee "$PETRA_WORK/mok.hash" >/dev/null \\',
        '    && sudo mokutil --import "$der" --hash-file "$PETRA_WORK/mok.hash" \\',
        '    || { echo "The enrolment could not be prepared. In a terminal, run: sudo '
        'mokutil --import $der"; exit 1; }',
        '  if [ -s "$PETRA_WORK/mok.code" ]; then',
        '    echo "This code REPLACES the one printed earlier in this run, which no longer '
        'works."',
        '  fi',
        '  printf "%s\\n" "$code" > "$PETRA_WORK/mok.code"',
        '  echo',
        '  echo "    WRITE THIS DOWN:  $code"',
        '  echo',
        '  echo "At the next restart a blue screen (MOK manager) appears. Choose Enroll MOK, '
        'Continue, Yes, type the code above, then Reboot."',
        'else',
        '  echo "mokutil says: $state"',
        f'  echo "{who}\'s key cannot be enrolled, so its modules will not load with Secure '
        'Boot on. Stopping."',
        '  exit 1',
        'fi',
    ])
    return Cmd(run, f"If Secure Boot is on, ask the firmware to trust {who}'s signing key at "
                    "the next restart, with a one-time code printed here. Otherwise nothing.")


FULL_FFMPEG = Cmd(
    "if rpm -q ffmpeg-free >/dev/null 2>&1 || rpm -q libavcodec-free >/dev/null 2>&1; then\n"
    "  sudo dnf install -y ffmpeg --allowerasing\n"
    "fi",
    "If EPEL's reduced FFmpeg is installed, put the full one in its place, in one go.")

FLATPAK_NOTE = ("Check who publishes a Flatpak before trusting it: its Flathub page shows "
                "a verified badge when the publisher is the project itself.")
