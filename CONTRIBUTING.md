# Contributing

Thank you. Petra Setup is small on purpose; most contributions are a new step or a
correction to one.

## A step is data

Everything about a step lives in one module of `petra_setup/steps/` (one per group):
title, reason, licence, commands, the "already done" check, notes, undo. The window, the
text mode, the exported script and `docs/STEPS.md` are drawn from them. The rules are at
the top of `petra_setup/stepkit.py`. In short:

1. **Plain shell, shown as it runs.** No hidden work in Python.
2. **Typed values appear only as `@{name}`**, never inside quotes. The engine validates
   and quotes them.
3. **`check` is read-only, quick, and never uses sudo.**
4. **Pin what you fetch from git** to a commit you have read.
5. **Check every repository key** with `key_check()` against a fingerprint in `KEYS`,
   and write `.repo` files with `repo_file()`, never download them.
6. **Name the licence.** Not free software: `nonfree=True`. Free but patent-encumbered:
   `encumbered=True`. Either needs `terms_url`.
7. **Say why**, and put what you learned the hard way in `notes`.
8. **Erasing goes through `helpers/petra-disk`**, never inline. A step that erases or
   cannot be undone sets `danger` and has a `confirm` parameter. Tests enforce both.
9. **Record the decision.** A new step, or a change in how one works, gets a numbered
   entry in `docs/DECISIONS.md`.

Then:

```bash
python3 -m pip install -e '.[gui,dev]'
python3 -m pytest
PETRA_SETUP_DEMO=1 python3 -m petra_setup docs > docs/STEPS.md
```

Changes to a helper script also need the Rocky container tests (docs/TESTING.md):

```bash
docker run --rm --privileged -v /dev:/dev -v "$PWD":/src rockylinux/rockylinux:10 \
    bash -c 'dnf -y install parted xfsprogs e2fsprogs exfatprogs psmisc lvm2 rsync python3 >/dev/null
             bash /src/tests/rocky/test-petra-disk.sh && bash /src/tests/rocky/test-restore-point.sh &&
             bash /src/tests/rocky/test-restore-new-install.sh &&
             bash /src/tests/rocky/test-home-move.sh && bash /src/tests/rocky/test-home-move-lvm.sh'
```

Say in the pull request **where you ran the step for real**: distribution, version,
kernel, hardware. A step nobody has run on a real machine is marked as such in
`docs/TESTING.md`.

## Moving a pin or a key fingerprint

Read the diff between the old commit and the new one. Change the value in `PINS` or
`KEYS`, the table in `THIRD-PARTY.md`, and add a line to `CHANGELOG.md` saying what you
read. For a key, say where the new fingerprint came from; a second source is better.

## Style

- Python 3.11+, standard library only outside `gui.py` and `askpass.py`.
- Shell helpers pass `shellcheck -S warning`. Never pipe into `grep -q` under
  `pipefail` when the answer decides whether to erase something: capture first. Inside
  a pipeline or at the end of a function, write `if [ … ]; then …; fi`, never
  `[ … ] && …`: a false test there fails the whole pipeline (this bit `petra-disk` on
  computers with a swap file).
- In a helper, refuse with `die "reason"` (exit 3, one sentence). Anything else that
  fails is reported with its line number by the `ERR` trap.
- Text people read is plain and specific: what happens, to what. No exclamation marks.
- Write for someone new to Linux who wants to understand, not just to finish.

## Licence of contributions

By contributing you agree your contribution is licensed under GPL-3.0-or-later, the
project's licence. Sign your commits off (`git commit -s`) to state, under the
[Developer Certificate of Origin](https://developercertificate.org/), that you have the
right to submit them.

## Releasing

1. Set the version in `petra_setup/__init__.py` and `pyproject.toml`, and write its
   section at the top of `CHANGELOG.md` (`## X.Y.Z (date)`).
2. Regenerate `docs/STEPS.md` and run the tests, including the Rocky container tests.
3. On Rocky Linux 10: `scripts/build-release.sh` builds the tarballs, the RPM, the AppImages,
   the Flatpak and `SHA256SUMS` into `dist/`. Each can be built alone; the top of the script
   lists them.
4. `phosphor-packages audit dist/phosphor-petra-installer-*.rpm` must find nothing to fix. The
   list it checks is STANDARDS.md in
   [phosphor-packages](https://github.com/The-Cate-Tech/phosphor-packages).
5. Pushing a `vX.Y.Z` tag makes an empty draft on GitHub. The files are uploaded to it from the
   computer that built and tested them. GitHub builds none of them.
6. `phosphor-packages add petra-setup` signs the RPM and puts it in the Phosphor repository.
   A version is not released until `sudo dnf install phosphor-petra-installer` works on a clean
   Rocky Linux 10.
