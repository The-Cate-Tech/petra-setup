# Why Petra Setup exists

## The problem

Rocky Linux 10 is one of the most stable, best-supported free operating systems there
is: ten years of security updates, binary compatibility with Red Hat Enterprise Linux,
SELinux on by default, and a release that does not change under you. It is built for
servers, and a fresh install shows it. Videos do not play. Steam does not install.
There is no office suite (Red Hat removed LibreOffice from version 10). Apps that sit in
the tray vanish. A second drive does not appear. NVIDIA cards run on a fallback driver.
Turning it into a computer an ordinary person can live with takes a day of searching,
dozens of commands copied from forums written for other versions, and a few mistakes
that are hard to undo.

That day of work was done by hand on the machine Petra Setup was written on, mistakes
included. Petra Setup is that day, made repeatable, explained, and made safe enough to
hand to someone who has never opened a terminal.

## The goal

**A simple installer that turns a stable Rocky Linux 10 install into a workable PC for
everyday use, without the person having to tinker.**

"Without tinkering" means:

- **They choose what they want, not how to get it.** "Play every common video format",
  not "enable CRB, install rpmfusion-free-release, swap ffmpeg-free".
- **The safe choice is the default.** Starting points (Everyday desktop, Gaming,
  Privacy, Developer, Home media server) tick what applies to *this* computer and leave
  out anything that could lose data.
- **Nothing breaks the next update.** Everything comes from a signed repository or a
  Flatpak, so `dnf upgrade` and GNOME Software keep it current. No hand-copied files,
  no forum scripts, no unsigned packages.
- **A bad day can be undone.** Restore points put back a broken system, or one file.
- **Nobody is surprised.** Every command is shown with a sentence saying what it does,
  and waits. The person who wants to learn can read everything; the person who does not
  can press Run.

## Why an installer, not a fork

Petra Setup started as the first-login screen of a planned Rocky-based distribution,
"PetraOS". It replaced that plan, for reasons worth stating plainly:

**The market is full of forks that are only spins.** Many "new distributions" are an
existing one with a theme, a few packages and a new name, sometimes sold, often with the
licensing handled badly: trademarks kept that should have been removed, non-free
drivers and codecs redistributed on install images without the right to do so, GPL
sources not offered, upstream credit missing. Another one would add little and risk the
same problems.

**An installer is safer for the person using it.**
- They stay on real Rocky Linux: Rocky's security updates, Rocky's ten-year life
  cycle, Rocky's documentation and community. A fork has to rebuild and re-ship every
  security fix, and a small fork falls behind.
- Every package comes from the publisher who signed it, checked against a recorded key.
  A fork's image is one more party in the chain of trust.
- Nothing is hidden in a custom image. Every change is a command they can read, and
  most can be undone.

**An installer is easier to get right legally.**
- Petra Setup redistributes nothing but its own GPL code. Non-free software (NVIDIA's
  driver, Steam, Chrome) and patent-encumbered codecs are downloaded by the person's own
  computer, from the publisher, after the person accepts the terms. That is how a
  package manager works, and it needs no redistribution rights. A fork shipping the same
  software on its image would need them, and usually does not have them.
- Rocky Linux keeps its name, its branding and its trademarks, because nothing is
  rebranded. There is no "based on Rocky" wording to get wrong.

**An installer is easier to maintain.** One small program and a catalog of steps, tested
against Rocky's own repositories, instead of an operating system to build, host, sign
and patch.

**It reaches more people.** Anyone who already installed Rocky (or AlmaLinux, or RHEL
10) can use it today, without reinstalling anything.

The trade-off: a fork can change things an installer cannot (the installer itself,
default partitioning, the boot splash). None of those is what stands between an
ordinary person and a usable computer.

## Who it is for

- Someone who chose Rocky for its stability and wants a normal desktop on top.
- Someone setting up a computer for a family member, a client or a small office, who
  wants the same, documented result every time (profiles, exported scripts).
- Someone learning Linux, who wants to see what each change is and why.

## What it is not

- Not a distribution, a theme, or a replacement for Rocky's installer.
- Not a tool that does anything without showing it first.
- Not a way around anyone's licence: terms are shown and the person decides.

## Which systems

**Rocky Linux 10, every 10.x release**, and the other Enterprise Linux 10 systems on the
same platform (AlmaLinux 10, Red Hat Enterprise Linux 10), on x86_64. The program checks
the platform and refuses to run steps anywhere else, because many steps use
version-specific sources (`rhel10` repositories, RPM Fusion's `el-10` packages, EPEL 10).

**Rocky 11 and later** will need those sources moved to their new versions and checked
again. That is a change to the catalog, not to the program.

**Fedora and Fedora-based systems, in some ways, later.** Much of the catalog would carry
over: Flathub and every Flatpak step, RPM Fusion (which started on Fedora), the browser,
Docker and Claude Code repositories (all publish for Fedora), restore points, storage.
Some would change: there is no EPEL or CRB, package names differ, dnf 5 replaces dnf 4,
and Steam can be an RPM there. Some would disappear (Fedora still packages LibreOffice itself).
Each step already says when it applies to a computer, so Fedora support is a set of
new or adjusted steps rather than a rewrite. It started after 0.2, in parallel: 45 steps
run on Fedora 45 now, and the rest say they are not for Fedora yet
([FEDORA.md](FEDORA.md), D-83).
