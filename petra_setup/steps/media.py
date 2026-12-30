# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Codecs and media: play every common format, and DVDs you own. The player is Phosphor
Watch, which this page shows from the Phosphor suite."""

from ..stepkit import ENCUMBERED_TERMS, FULL_FFMPEG, Cmd, Step

CODECS = ("ffmpeg gstreamer1-plugins-bad-freeworld gstreamer1-plugins-ugly "
          "gstreamer1-plugin-libav lame")

STEPS = (
    Step(
        id="codecs", group="media", title="Every common audio and video format",
        summary="Full FFmpeg and the GStreamer plugins, so videos, music and web video "
                "just play.",
        why="Rocky leaves out the codecs for patented formats (H.264, HEVC, AAC, MP3 "
            "encoding and more), so Videos, Music and many websites fail on them. FFmpeg "
            "from RPM Fusion is the full build; the GStreamer plugins are what GNOME's own "
            "apps use to play them.",
        license="GPL-2.0-or-later and LGPL-2.1-or-later; patent-encumbered formats",
        encumbered=True, terms_url=ENCUMBERED_TERMS,
        check=f"rpm -q {CODECS} >/dev/null 2>&1",
        commands=(
            FULL_FFMPEG,
            Cmd(f"sudo dnf install -y {CODECS}",
                "Install full FFmpeg and the GStreamer plugins for the patented formats."),
        ),
        requires=("rpmfusion-free",), recommended=True,
        notes=("Whether these patents bind you depends on where you live. RPM Fusion "
               "explains the situation; you decide.",
               "Firefox plays H.264 through FFmpeg once this is in place. Restart it."),
        undo=(f"sudo dnf remove {CODECS.replace('ffmpeg ', '')}",),
    ),
    Step(
        id="dvd", group="media", title="Play DVDs you own",
        summary="libdvdcss, which reads the copy protection on commercial DVDs.",
        why="A commercial DVD is scrambled with CSS. Players on Linux unscramble it with "
            "libdvdcss, which RPM Fusion keeps in its 'tainted' repository because "
            "anti-circumvention laws make it unlawful in some countries.",
        license="GPL-2.0-or-later; restricted by law in some countries",
        encumbered=True, terms_url="https://rpmfusion.org/FAQ#Tainted_repositories",
        check="rpm -q libdvdcss >/dev/null 2>&1",
        commands=(Cmd("sudo dnf install -y libdvdcss libdvdnav libdvdread",
                      "Install libdvdcss and the DVD reading libraries."),),
        requires=("rpmfusion-tainted",),
        notes=("In the United States, the DMCA's anti-circumvention rule may make using "
               "libdvdcss unlawful even for a disc you own. It is your decision; this "
               "program does not make it for you.",
               "It is a library: a player that plays DVDs uses it once it is in place."),
        undo=("sudo dnf remove libdvdcss",),
    ),
)
