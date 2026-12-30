# Every feature: what it is for, what it does, why it is built that way

This is the reader's guide. Each feature answers three questions: **For** (the problem
it solves for an everyday user), **Does** (what actually happens), and **Why this way**
(the reasoning, with the numbered decision in [DECISIONS.md](DECISIONS.md) for the full
story). The exact commands of every step are in [STEPS.md](STEPS.md).

Contents: [The program](#the-program) · [Start here](#start-here) ·
[Software sources](#software-sources) · [Storage](#storage) ·
[Restore points](#restore-points) · [Graphics](#graphics) ·
[Codecs and media](#codecs-and-media) · [Desktop comfort](#desktop-comfort) ·
[Apps](#apps) · [Phosphor suite](#phosphor-suite) · [Browsers](#browsers) · [Developer tools](#developer-tools) ·
[Network](#network) · [Gaming](#gaming) · [Media server](#media-server)

---

## The program

### The window and the text mode
- **For**: setting up a computer without knowing which commands to type.
- **Does**: shows what was found on this computer, the steps grouped in the order they
  should run, and for each one why it exists, its licence, its exact commands, notes
  and how to undo it. Without a display (or with `--cli`) the same catalog becomes a
  text guide.
- **Why this way**: one catalog feeds the window, the text mode, exported scripts and
  STEPS.md, so they can never disagree (D-03). The look is Phosphor's Modern theme, so
  Cate-Tech's tools feel like one family.

### Rocky Linux 10 and RHEL 10, and nothing else
- **For**: a program that does one thing properly instead of many things nearly.
- **Does**: runs its steps on Rocky Linux 10 and RHEL 10 with GNOME. A relative (AlmaLinux)
  or another desktop gets a note that it is untested. Everywhere else it opens, explains,
  and refuses to change anything.
- **Why this way**: every repository, key and package name here is for version 10. 0.2 to
  0.3.1 also ran some steps on Fedora; that is gone (D-92).

### Did it all hold?
- **For**: knowing, after a restart or months later, that everything is still as it was set
  up, and that the next start will go well.
- **Does**: "Check everything" on the first page, or `petra-setup verify`. It runs the check
  of every step it ever finished here, then looks for failed services, a broken
  `/etc/fstab`, drivers not built for the newest kernel, a full `/`, SELinux or the firewall
  being off. It changes nothing and needs no password.
- **Why this way**: a step that says "done" on the day says nothing about next month's
  kernel. After every run, a step whose commands succeeded but whose own check does not pass
  is named too, instead of being called done (D-91).

### What lasts is said first
- **For**: no surprises a month later: a port still open, a sign-in that expired, an app
  that never updated.
- **Does**: each step says what it changes for later, and every run lists all of that
  together and asks once before anything starts (D-84).

### Shown before it runs
- **For**: trust. Nobody should have to guess what a tool did to their computer.
- **Does**: every command appears with a sentence saying what it does, and by default
  waits for Run. Preview walks the whole plan and runs nothing.
- **Why this way**: a hidden "do everything" button is faster and teaches nothing, and
  hides mistakes. Speed is one untick away (D-02).

### Already-done checks, and carrying on after a restart
- **For**: restarting halfway (a driver needs it) without starting over.
- **Does**: every step has a read-only test for "already in place". Done steps are
  skipped; a step that needs a restart says "restart needed".
- **Why this way**: a second run should be safe and boring (D-06).

### Your password, never seen
- **For**: running admin commands without running the whole program as root.
- **Does**: runs as you; only commands that need it use `sudo`, which shows Phosphor Petra
  Installer's own password box. sudo asks once, then follows its usual timeout.
- **Why this way**: Flatpaks, GNOME settings and user services go wrong as root, and a
  program that never holds the password cannot leak it (D-04).

### Search
- **For**: "I want to edit video" when you do not know which page that is on.
- **Does**: type in the box above the pages; every step and app whose name, description or
  notes hold all the words is listed, with its tick and a way to its card.
- **Why this way**: a newcomer knows the job, not the group it was filed under (D-102).

### Starting points (presets)
- **For**: "I just want a normal computer" / "I want to game" without reading every step.
- **Does**: Recommended, New to Linux, Everyday desktop, Gaming, Privacy, Developer, Home
  media server, Creator and Everything Phosphor each tick the steps that apply to *this* computer and are not done yet. They
  add to what is ticked; nothing runs until Run.
- **Why this way**: a preset is a suggestion, not a shortcut past a decision, and no
  preset can ever contain a step that erases data (D-14, D-15).

### Terms, asked for honestly
- **For**: knowing when something is not free software, or may be restricted where you
  live.
- **Does**: steps marked NON-FREE (NVIDIA, Steam, Chrome, VS Code, Claude, unrar) and
  PATENTS (codecs, DVD, Intel's video driver) show the terms and need a
  yes before they run. The yes is never saved.
- **Why this way**: "proprietary" and "may be restricted by patents or law" are
  different statements and get different words (D-13). Accepting for someone is not a
  tool's job.

### Signing keys checked against a record
- **For**: making sure software really comes from who it says.
- **Does**: before trusting any repository, its key is compared with a fingerprint
  recorded in Phosphor Petra Installer; a download holding even one extra, unknown key is refused.
  Repository files are written by the program, with signature checking on.
- **Why this way**: a key fetched over the internet is only as good as the server it
  came from. A recorded fingerprint, compared with a second source, closes that gap
  (D-20). [THIRD-PARTY.md](../THIRD-PARTY.md#signing-keys) lists them all.

### Two editions
- **For**: people and organisations who want the free and not-free parts kept apart.
- **Does**: *Phosphor Petra Installer* has everything; *Add-ons* has only the non-free
  and patent-encumbered steps and what they need.
- **Why this way**: one source, one line different, so they cannot drift (D-12).
  [EDITIONS.md](EDITIONS.md)

### Profiles and exported scripts
- **For**: setting up several machines the same way, or keeping a record.
- **Does**: saves the ticks and values as a small TOML file; `petra-setup run --profile`
  replays it. Any plan can be exported as a commented bash script.
- **Why this way**: plain text you can read and diff. A profile never holds a password,
  an acceptance of terms, or a step that erases data (D-34).

### A log of every run
- **For**: knowing what happened, and asking for help with the real output.
- **Does**: one plain-text file per run in `~/.local/state/petra-setup/`.
- **Why this way**: the output scrolls away; the log does not. It never holds a
  password (D-08).

### What it refuses to do
- **For**: protecting people from the mistakes that cost the most.
- **Does**: will not run steps in the live installer session, as root, on anything but
  Enterprise Linux 10 on x86_64, or touch drives from inside a container. It still opens
  and explains everything there.
- **Why this way**: each of these was a real way to lose work or install into nowhere
  (D-05, and the container case in [TESTING.md](TESTING.md)).

---

## Start here

### Name this computer
- **For**: the leftover name `localhost-live`, which then shows on the network and in
  Tailscale.
- **Does**: sets the host name once, early.
- **Why this way**: renaming later means renaming in every place that remembered it.

### Update everything
- **For**: starting from current, fixed software.
- **Does**: `dnf upgrade --refresh`.
- **Why this way**: drivers are built for the running kernel; updating and restarting
  first means they are built once, for the kernel you keep (D-16).

### Keep at most three kernels
- **For**: a system volume that does not fill up.
- **Does**: makes sure dnf keeps three kernels.
- **Why this way**: the installer gives `/` only 70 GiB, and every kernel and driver
  build lives there (D-17).

---

## Software sources

### EPEL and CRB
- **For**: the thousands of packages Rocky and RHEL leave out (Tweaks, tray icons, 7-Zip).
- **Does**: installs EPEL's release package, checks its key, turns on CRB. On Rocky the
  package comes from Rocky's own repository; RHEL has none, so there it comes from EPEL, with
  its key and signature checked before it is installed (D-87).
- **Why this way**: Fedora's EPEL is the standard extra repository for Enterprise
  Linux; CRB holds what EPEL builds against (D-19).

### RPM Fusion free, nonfree, tainted
- **For**: video and music that play, DVDs, unrar, Intel's full video driver.
- **Does**: on Rocky, free comes from Rocky's own extras repository, key checked.
  Nonfree (and on RHEL, free too) is fetched from RPM Fusion, its key checked, its signature verified, then
  installed.
- **Why this way**: RPM Fusion is where Fedora and Enterprise Linux users have always
  got these. Its own instructions say `--nogpgcheck`; Phosphor Petra Installer verifies instead
  (D-20, D-21). Only free is recommended; the rest is there when a step needs it.

### ELRepo
- **For**: hardware Rocky's kernel has no driver for (older Wi-Fi, RAID cards).
- **Does**: enables ELRepo's main repository, key checked.
- **Why this way**: ELRepo's drivers are signed for Secure Boot; its mainline-kernel
  repository stays off because those kernels have no Rocky support (D-22).

### Flathub, for your user
- **For**: the app catalogue most Linux desktop apps publish to.
- **Does**: adds Flathub for your user only.
- **Why this way**: user Flatpaks live in `/home`, not the small `/`, and one scope
  avoids three different breakages seen in practice (D-23).

### Snap
- **For**: the few apps published only as snaps.
- **Does**: installs snapd from EPEL with its SELinux policy, turns it on, links `/snap`.
- **Why this way**: offered because some apps need it, off by default because on Rocky
  its sandbox is looser than on Ubuntu, and the step says so (D-24).

---

## Storage

Full guide: [STORAGE.md](STORAGE.md). The rule behind every step: the drive the system
runs from is never offered for erasing (D-26, D-27).

### Mount a drive that has files on it
- **For**: a second drive (including a Windows one) that shows up every time.
- **Does**: adds it to `/etc/fstab` by UUID with `nofail`, shows it in Files, makes
  Windows drives yours.
- **Why this way**: UUIDs do not move, `nofail` keeps a missing drive from stopping the
  boot, and the line is tested before fstab changes, with a copy kept (D-32, D-33).

### Stop mounting a drive
- **For**: unplugging a drive for good, or before reusing it.
- **Does**: unmounts it (or names what is using it), removes its fstab line, keeps its
  files.
- **Why this way**: a forgotten fstab line is the classic cause of a boot that hangs
  (D-35).

### Format a drive
- **For**: a new or reused drive, ready to use.
- **Does**: one partition, XFS / ext4 / exFAT, mounted at every boot, owned by you.
- **Why this way**: three choices cover Linux-only, widely understood, and shared with
  Windows/Mac. You type ERASE, see a last look naming the drive by serial, and the drive
  is checked again right before it is erased (D-29, D-31).

### Combine drives into one
- **For**: several drives used as one big folder, or a mirror that survives a failure.
- **Does**: an LVM pool: spanned, striped, or a two-drive mirror.
- **Why this way**: LVM is what Rocky already uses; each drive gets a real partition so
  it never looks empty to other tools. Every screen says a pool is not a backup (D-36).

### Take apart a storage pool
- **For**: reusing a pool's drives.
- **Does**: removes its fstab line, volumes and labels; leaves the drives blank.
- **Why this way**: only unmounted pools that do not hold the system are offered (D-37).

### Give the system volume more room
- **For**: a `/` that is filling up.
- **Does**: grows `/` into free space beside it, while running, after you type GROW.
- **Why this way**: the only step that touches the system drive, and it only adds. It
  never adds another drive to the system (that would double the ways to lose it) (D-38).

### Take room from /home for /
- **For**: a `/` that is full when the installer gave everything else to `/home`.
- **Does**: copies `/home` to another drive now; then, from the live USB, one script
  checks the copy file by file, waits for MOVE, removes and remakes `/home` smaller,
  grows `/`, fixes `/etc/fstab` and copies everything back.
- **Why this way**: XFS cannot shrink, so this is the only way, and it cannot happen
  while logged in. Doing the long copy first keeps the computer usable; the script on
  the live USB carries on after a power cut and never deletes the copy (D-82). Marked
  as not yet run on a real computer until it has been.

### One reviewed script for all of it
- **For**: making sure every safety check runs, the same way, every time.
- **Does**: every storage step calls `helpers/petra-disk`; the window shows it on
  request, and exported scripts contain it in full.
- **Why this way**: repeating the checks inline in six steps would make them easy to
  get subtly different. A test forbids erasing commands anywhere else (D-30).

---

## Restore points

Full guide: [RESTORE-POINTS.md](RESTORE-POINTS.md).

### Restore points
- **For**: undoing a bad update, driver or change.
- **Does**: copies the system to another drive every day and before every run; each
  copy shares unchanged files with the one before, so it costs only what changed.
- **Why this way**: Timeshift is not available for Rocky 10, so this is Timeshift's
  rsync method rebuilt with rsync alone (D-40). It refuses to write anywhere but a
  mounted second drive (D-41), and leaves your files out by default so going back does
  not take your documents back too (D-42).

### Getting things back
- **For**: one lost or broken file, or a system that no longer starts.
- **Does**: a file comes back into `~/Restored/`, never over the current one; a whole
  system comes back from the live USB with one command, using a copy of the tool kept
  beside the restore points.
- **Why this way**: putting a file in place is your decision (D-45); a broken system
  cannot be trusted to repair itself, so the live USB does it (D-46).

### Onto a replacement drive
- **For**: the system drive died, or you moved to a bigger one.
- **Does**: install Rocky on the new drive, then from the live USB restore the newest
  restore point onto it with `--new-install`. Everything comes back except what belongs
  to the new drive (its UUIDs, LVM list, boot loader), and the boot entries and
  initramfs are rebuilt for the restored kernels.
- **Why this way**: a fresh install already knows its new disks and how to boot from
  them; a restore point knows everything else. Keeping each side's half avoids editing
  UUIDs by hand, and a fresh install is something anyone can do (D-81).

---

## Graphics

### NVIDIA driver, two ways
- **For**: a modern NVIDIA card working properly (games, video encoding, Wayland),
  whether Secure Boot is on or off.
- **Does**: either NVIDIA's own repository (newest driver, compiled here by DKMS, needs
  Secure Boot off) or ELRepo's prebuilt, signed driver (works with Secure Boot on after
  enrolling ELRepo's key once, with a code the step prints).
- **Why this way**: a compiled-here driver is unsigned, so Secure Boot refuses it. Rather
  than make everyone turn Secure Boot off, the signed route exists; rather than force
  everyone onto ELRepo's slightly older version, NVIDIA's route stays. You pick, and the
  two can never be ticked together (D-47, D-48).

### Video decoding on NVIDIA and Intel
- **For**: smooth 4K video without the processor working hard.
- **Does**: NVIDIA's VA-API translator from EPEL; Intel's full media driver from RPM
  Fusion.
- **Why this way**: browsers and players ask through VA-API, which neither does out of
  the box on Rocky (D-49).

### AI on an AMD card
- **For**: running models on an AMD card, alone or beside an NVIDIA one.
- **Does**: installs ROCm's libraries from EPEL. The kernel's own driver stays.
- **Why this way**: no extra vendor repository, and nothing that touches the NVIDIA driver.
  Not yet tried with a real AMD card, and marked so (D-97).

---

## Codecs and media

### Every common audio and video format
- **For**: videos, music and websites that just play.
- **Does**: full FFmpeg and GStreamer's plugins from RPM Fusion.
- **Why this way**: Rocky leaves out patented formats; RPM Fusion is the standard
  source. Recommended, because video that will not play is the most common "Linux is
  broken" moment, and the patents question is still asked (D-50, D-15).

### Play DVDs you own
- **For**: commercial DVDs.
- **Does**: libdvdcss from RPM Fusion tainted.
- **Why this way**: the law differs by country (the DMCA in the US); the step says so
  and leaves the decision to you (D-51).

---

## Desktop comfort

### Tray icons
- **For**: apps that "minimise to tray" (Steam, Proton VPN, Discord) not vanishing.
- **Does**: the AppIndicator extension, turned on for you.
- **Why this way**: GNOME has no tray; this is the extension Ubuntu ships on (D-53).

### GNOME Tweaks, and minimise/maximise
- **For**: the window buttons and settings people from Windows and macOS look for first.
- **Does**: installs Tweaks and Extensions, puts minimise and maximise back.
- **Why this way**: the one setting changed, and Tweaks can change it back (D-54).

### Archives, and RAR
- **For**: opening .7z, .rar and friends.
- **Does**: 7-Zip and free unrar from EPEL; RARLAB's own unrar as a separate non-free step.
- **Why this way**: free first; the non-free one only for RAR5, and labelled (D-55).

### AppImages and Gear Lever
- **For**: one-file apps such as Phosphor running and appearing in the menu.
- **Does**: FUSE 2's library, and Gear Lever to integrate and update AppImages.
- **Why this way**: Rocky no longer installs FUSE 2 by default; the step warns that
  AppImages are not sandboxed (D-56).

### Never suspend
- **For**: a computer that serves others (media, remote access) staying awake.
- **Does**: turns off automatic suspend on mains power.
- **Why this way**: the only setting that matters there; a "screen off" command was
  removed after it left a display that nothing could wake (D-57).

---

## Apps

### Flatseal
- **For**: seeing and narrowing what each Flatpak app may access.
- **Why this way**: from EPEL now, so it updates with the system (D-58).

### Proton Mail, Pass and Bridge, as RPMs
- **For**: Proton's apps, known to dnf like any other package.
- **Does**: fetches the newest release, checks Mail and Pass against the SHA-512 Proton
  publishes and Bridge against Proton's signing key, and hands the RPM to dnf.
- **Why this way**: an RPM installs what it needs and removes cleanly. Proton has no
  repository for Enterprise Linux, so nothing updates them by itself: "Update the apps dnf
  cannot" does (D-88). A Flatpak from 0.3 keeps working and counts as done.

### Proton VPN and Lumo
- **Why this way**: still Flatpaks. Proton's VPN packages are built for Fedora's Python and do
  not install on Enterprise Linux 10; Lumo has no RPM.

### Claude (desktop app)
- **For**: the Claude app on Rocky and RHEL.
- **Does**: checks Anthropic's signed Debian repository the way apt would, then packs the same
  files into an RPM on this computer and installs that. Run again to update.
- **Why this way**: Anthropic publishes it for Debian and Ubuntu only. Using Anthropic's
  own signed package, checked end to end, keeps Anthropic the only party in the chain, and as
  an RPM dnf knows it and removes it cleanly. The step says plainly that Rocky is not a
  supported platform (D-61, D-89).

### Update the apps dnf cannot
- **For**: the few apps that come from a publisher with no repository.
- **Does**: looks for newer releases of the Proton apps and Claude, checks them as it did the
  first time, installs them.

---

## Phosphor suite

- **For**: Cate-Tech's own apps, found by searching "phosphor" in GNOME Software.
- **Does**: adds the signed Phosphor repository, its key checked against the one recorded here,
  then installs what you tick with dnf: Doctor, Rewind, Disk, Doc-Docs, Read, Scan, Notes,
  Date, Calculator, Files, Terminal, Local AI, Watch, Convert, Film, Photo, Mic, React,
  Network, Host and Lin2Win. Drivers, Share and Burn are listed as not released yet.
- **Where**: each app is listed once on this page and offered again, with the same tick, at
  the top of every page it belongs with: Watch, Convert, Film, Photo, Mic and React under
  Codecs and media, Disk and Files under Storage, Rewind under Undo and restore, and so on.
- **Why this way**: one repository means they update with the system. Where the suite has an
  app for a job, that app is what is offered for it, and the other program is no longer in
  the list (D-100): Watch where VLC was, Disk where GNOME Disks and the `drives` command
  were, Doc-Docs where LibreOffice was (D-59). Nothing already installed is removed.
- **Only what dnf can install** (D-90, D-101): the program reads the copy of the repository's
  list that dnf keeps on this computer. An app the list does not have says "not available
  yet" and cannot be ticked; it becomes available by itself once the list has it, with no
  new version of this program. Before the repository is added, released apps are offered and
  unreleased ones are not.
- **Still true**: Doc-Docs is a word processor. There is no Phosphor spreadsheet or
  presentation program yet, and its step says so.
- **Not replaced** (D-103): restore points stay, because Phosphor Rewind undoes updates and
  backs up files but does not bring back a system that no longer starts. The NVIDIA steps
  stay until Phosphor Drivers is released.

---

## Browsers

- **For**: the browser each person prefers. Firefox is already installed.
- **Does**: LibreWolf, Brave or Google Chrome, each from its publisher's repository.
- **Why this way**: repositories update with the system; Flatpak browsers fight with
  password managers and smart cards (D-64).

---

## Developer tools

- **git identity**: so commits carry your chosen name, not the computer's (D-68).
- **VS Code**: Microsoft's repository; non-free, with telemetry turned off explained and
  VSCodium mentioned (D-65).
- **Docker Engine**: beside Podman, never instead of it; you are not put in the
  `docker` group, because that equals root without a password (D-66).
- **Distrobox**: run software made for other distributions inside Rocky (D-67).
- **Android tools**: adb and fastboot from Google, checked against Google's own list, and a
  udev rule so that only the person at the keyboard can open a phone (D-95).
- **Claude Code**: Anthropic's signed dnf repository, updated by `dnf upgrade` (D-62).

---

## Network

### Tailscale
- **For**: reaching this computer from your phone anywhere, with no open ports.
- **Why this way**: key pinned like every other vendor's; `--operator` so you can use
  it without sudo (D-69).

### A fixed address
- **For**: a server whose address never moves.
- **Why this way**: set on the computer, so a cloud-managed router learns nothing; the
  address is checked free first (D-70).

---

## Gaming

- **Steam**: as a Flatpak, because Enterprise Linux 10 has no 32-bit libraries (D-71).
- **NVIDIA libraries for Flatpak**: the version is read from the running driver and the
  branch from Flathub, never guessed (D-72).
- **Controller access**: Valve's rules from EPEL (D-73).
- **Xbox pads over Bluetooth**: xpadneo, pinned to a tested commit (D-74).
- **Xbox pads on a cable**: Rocky's kernel has no `xpad` driver at all, so wired pads do nothing until this step builds the maintained out-of-tree copy, pinned, with a one-line fix for Rocky's kernel and rumble turned on (D-79).
- **Secure Boot**: both Xbox drivers are built here, so with Secure Boot on the step enrols DKMS's signing key at the next restart with a code it prints. Several keys in one run share one restart and one code, and the step says which code counts (D-80).
- **ProtonPlus, MangoHud, gamescope, Heroic**: Proton builds, overlays, other stores.

---

## Media server

- **For**: your own Netflix for the house, and for your phone away from home.
- **Does**: Jellyfin from RPM Fusion, as a system service with a user of its own, allowed to
  read the folder you name, started at boot, open to your home network only.
- **Why this way**: read-only means a bad plugin cannot delete a library; remote access
  belongs to Tailscale, not to a port opened on the router. The read-only part is kept twice:
  by the folder's access rule and by systemd (D-75, D-96).
