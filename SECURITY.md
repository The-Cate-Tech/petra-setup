# Security

Petra Setup runs commands as root on other people's computers. Treat a flaw in it
accordingly.

## Reporting

Please do not open a public issue for a security problem. Use GitHub's private
vulnerability reporting on this repository (Security → Report a vulnerability). Say what
you found, how to reproduce it, and which version and edition. You will get an answer;
there is no bounty.

## What counts

- A value typed by a person that reaches a shell unquoted, or passes validation when it
  should not.
- A step that changes something outside what its text says.
- Any way to make a storage step touch the system drive, a mounted drive, or a drive the
  person did not pick, or to skip the typed confirmation.
- A restore point written anywhere but the configured, mounted drive, or readable by
  anyone but root.
- A way to make Petra Setup run a command the person was not shown.
- A way for another local user to read or change what a run is doing (the session's
  work folder, the log, the password helper).
- A pinned commit or recorded key fingerprint that is wrong.

## What Petra Setup trusts

Worth knowing before you rely on it:

- **The publishers it downloads from**: Rocky or Red Hat, EPEL, RPM Fusion, ELRepo, NVIDIA,
  Google, Microsoft, Brave, Docker, Anthropic, LibreWolf, Tailscale, Flathub and the apps
  on it, Cate-Tech's Phosphor repository, the Snap Store if you enable it, and GitHub for
  xpadneo (pinned to a commit) and Phosphor. Four downloads are checked against a checksum from
  the same server, which is not a signature: Phosphor's AppImage, Proton Mail, Proton Pass and
  Google's Android tools. A
  compromised publisher is outside what this tool can defend against. It narrows the
  window: every repository key is compared with a recorded fingerprint, and a key
  download holding any unrecorded key is refused (THIRD-PARTY.md lists them all).
- **What a vendor's package does once installed.** Chrome's and Brave's packages import
  their publisher's keys into rpm themselves, including Brave's pre-release keys.
- **`dnf install -y` and `flatpak install -y`** accept what the repository offers
  without a second prompt. The command is shown first; the transaction list is not.
- **sudo.** Petra Setup never sees your password. `sudo` starts the password box itself
  (`petra_setup/askpass.py`) and reads its answer. After that, sudo's own timeout applies
  to the session, as in a terminal.
- **The helper scripts** in `petra_setup/helpers/` run as root. They are copied into the
  run's private folder (mode 0700, in `$XDG_RUNTIME_DIR`) before use.
- **Restore points hold a copy of the system**, including `/etc/shadow`. They live in a
  root-only folder on the drive you chose; anyone with that drive in hand can read them.
  Encrypt the drive if that matters.
- **Your user account.** Anything already running as you can do what Petra Setup can.

## How this is checked

**Every week**, an automatic scan looks for leaked secrets (gitleaks, the whole git
history) and dependencies with known vulnerabilities (pip-audit).
The results are public under [Actions](https://github.com/The-Cate-Tech/petra-setup/actions/workflows/security-scan.yml).

**Every release** comes with `SHA256SUMS`, so you can check that your download arrived intact.

**Last review: 22 December 2026.**

- Source: the whole git history was searched for secrets and for the published markers of
  LeaderboardCoup, the fake AI agent skills campaign reported that week. None found.
- Release files of 0.3.1 (AppImages and tarballs; from 0.4 on there is only the RPM) were
  compared with the published checksums, then unpacked and searched for the same markers.
  All matched, and none had markers.
- Dependencies: no known vulnerabilities.

This was not an antivirus scan, and it did not cover older releases or Flatpak contents. No scan
catches everything, so reports are welcome.

## Supported versions

Only the newest release.
