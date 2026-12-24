# Opening Petra Setup at a person's first login

For an administrator setting up several Rocky machines, or one computer for someone
else: Petra Setup can open by itself, once, the first time each person logs in.

## Opening once

`--first-boot` makes the program open only until it has been closed once:

- With `~/.config/petra-setup/first-boot-done` present, `petra-setup --first-boot` exits
  at once, before loading Qt.
- Closing the window writes that file.
- On a text login (no display) it exits at once and never blocks the login.
- The menu entry is unaffected: Petra Setup stays available under its normal name.

Install the program for everyone, then add the autostart entry:

```bash
sudo dnf install https://the-cate-tech.github.io/phosphor-packages/phosphor-repo.rpm
sudo dnf install phosphor-petra-installer
sudo install -D -m 644 data/petra-setup-first-boot.desktop \
    /etc/xdg/autostart/petra-setup-first-boot.desktop
```

`/etc/xdg/autostart` applies to every user, so each new account gets the window once.

## Setting up the system part in advance

A kickstart's `%post` runs as root with no user and no session, so it suits the
system-wide steps, not the per-user ones. Export the system part as a script:

```bash
petra-setup script epel rpmfusion-free codecs archives appimage-support > post-system.sh
```

Then in `%post`, run its commands **without** the `sudo` words and without its "not as
root" guard (root is the only user there). Leave to first login what belongs to a person:
Flathub and every Flatpak, GNOME settings, the tray-icon extension, git identity. Leave driver steps out of `%post` too: the installer's kernel is
not the kernel the system will boot, and DKMS builds for the running one. Leave terms to
the person: accepting a publisher's terms is theirs to do, at first login.

## Profiles for several machines

In the window, More → "Save these choices as a profile" writes the ticks and values to a
small TOML file. On each machine:

```bash
petra-setup run --profile lab.toml --set hostname.hostname=node3
petra-setup run --profile lab.toml --yes --accept-terms      # unattended
```

A profile never holds a password, a terms acceptance, or a step that erases data.
