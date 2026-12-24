#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Draws every size of the icon: a black cog on the Phosphor tile, PETRA in green.

Only needed to change the icon. Needs fonttools, rsvg-convert, and Inter ExtraBold (OFL-1.1),
whose letters are turned into plain shapes, so no font is needed to show the icon.
  packaging/icons/make_icons.py /path/to/Inter-ExtraBold.otf
"""
import math
import subprocess
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[2]
C = 256


def gear(teeth: int, tip: float, root: float) -> str:
    step = 2 * math.pi / teeth
    points = []
    for i in range(teeth):
        a = i * step - math.pi / 2
        for r, off in ((root, -0.30), (tip, -0.20), (tip, 0.20), (root, 0.30)):
            t = a + off * step
            points.append(f"{C + r * math.cos(t):.1f} {C + r * math.sin(t):.1f}")
    return "M" + " L".join(points) + " Z"


def word(font: TTFont, text: str, width: float, track: float) -> str:
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    names = [cmap[ord(c)] for c in text]
    raw = sum(glyphs[n].width for n in names) + track * (len(names) - 1)
    s = width / raw
    cap = font["OS/2"].sCapHeight * s
    x, out = C - width / 2, []
    for n in names:
        pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}")
        glyphs[n].draw(TransformPen(pen, (s, 0, 0, -s, x, C + cap / 2)))
        out.append(pen.getCommands())
        x += (glyphs[n].width + track) * s
    return "".join(out)


def svg(small: bool, letters: str = "") -> str:
    cog = gear(8 if small else 12, 214 if small else 212, 156 if small else 170)
    edge = 14 if small else 5
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">',
        "  <title>Phosphor Petra Installer</title>",
        "  <!-- GPL-3.0-or-later, Cate-Tech. Made by packaging/icons/make_icons.py -->",
        '  <defs><linearGradient id="tile" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#1a1e27"/><stop offset="1" stop-color="#0b0d10"/>'
        "</linearGradient></defs>",
        '  <rect x="16" y="16" width="480" height="480" rx="104" fill="url(#tile)"/>',
        f'  <path d="{cog}" fill="#050608" stroke="#c9ced8" stroke-opacity="{0.9 if small else 0.7}" '
        f'stroke-width="{edge}" stroke-linejoin="round"/>',
    ]
    if small:
        parts.append('  <circle cx="256" cy="256" r="62" fill="#33ff8a"/>')
    else:
        # the machined ring and its bolts, broken where the word passes
        for r, o in ((146, 0.5), (118, 0.45)):
            dy = 58
            dx = math.sqrt(r * r - dy * dy)
            for sign, sweep in ((-1, 1), (1, 0)):
                y = C + sign * dy
                parts.append(f'  <path d="M{C - dx:.1f} {y} A{r} {r} 0 0 {sweep} {C + dx:.1f} {y}" '
                             f'fill="none" stroke="#c9ced8" stroke-opacity="{o}" stroke-width="4"/>')
        for deg in (-90, -50, -130, 90, 50, 130):
            a = math.radians(deg)
            parts.append(f'  <circle cx="{C + 132 * math.cos(a):.1f}" cy="{C + 132 * math.sin(a):.1f}" '
                         'r="7" fill="#c9ced8" fill-opacity="0.6"/>')
        # the glow is layered strokes, not a filter, so everything draws it the same
        for w, o in ((34, 0.07), (22, 0.12), (11, 0.22)):
            parts.append(f'  <path d="{letters}" fill="none" stroke="#33ff8a" stroke-opacity="{o}" '
                         f'stroke-width="{w}" stroke-linejoin="round"/>')
        parts.append(f'  <path d="{letters}" fill="#33ff8a"/>')
    return "\n".join([*parts, "</svg>", ""])


def main() -> None:
    letters = word(TTFont(sys.argv[1]), "PETRA", 324, 40)
    big, small = ROOT / "data/petra-setup.svg", ROOT / "packaging/icons/small.svg"
    big.write_text(svg(False, letters))
    small.write_text(svg(True))
    for n in (16, 24, 32, 48, 64, 128, 256, 512):
        out = ROOT / f"petra_setup/assets/icons/petra-setup-{n}.png"
        subprocess.run(["rsvg-convert", "-w", str(n), "-h", str(n), "-o", out,
                        small if n <= 24 else big], check=True)
        if n in (48, 256):
            (ROOT / f"data/petra-setup-{n}.png").write_bytes(out.read_bytes())


main()
