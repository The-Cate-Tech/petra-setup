# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dennis Godowsky
"""Phosphor Petra Installer's look: Phosphor's MODERN look, token for token.

The colours below are copied from `_MODERN` in Phosphor 0.12.4 (phosphor/ui/theme.py),
with the same names, so the two programs sit side by side as one family. Change a colour
here and the whole window follows: nothing else in the program names a colour.
"""

from __future__ import annotations

# ---- from Phosphor's MODERN look -----------------------------------------------------
PANEL_BG = "#0d0f13"     # the window
PANEL_FACE = "#171a21"   # cards
PANEL_EDGE = "#262b35"   # hairlines
STATUS_BG = "#0b0d10"    # the sidebar and the status strip
VIEW_BG = "#111318"      # the terminal view
INPUT_BG = "#14171d"
INPUT_FG = "#e3e6ec"
LABEL = "#c4c9d4"        # body text
HOVER_FG = "#ffffff"
DIM = "#737b8a"          # secondary text
NOTE = "#8a92a2"
DISABLED = "#4b515d"
ACCENT = "#8ab4ff"
SELECT_BG = "#24314a"
BTN = "#1b1f27"
BTN_EDGE = "#2a303b"
GREEN = "#4ade80"
AMBER = "#f2b25c"
RED = "#f26b6b"
CYAN = "#56b6c2"
YOU = "#f2c98a"          # Phosphor's LOG_YOU: used for the command about to run
UI_FONT = '"Inter", "Noto Sans", "Cantarell", "DejaVu Sans", sans-serif'
MONO_FONT = '"JetBrains Mono", "Noto Sans Mono", "DejaVu Sans Mono", monospace'
RADIUS = 8

# ---- what each step state looks like -------------------------------------------------
STATE_COLORS = {
    "done": GREEN, "restart": AMBER, "ready": ACCENT, "input": YOU,
    "blocked": DIM, "na": DISABLED,
}


def stylesheet(data_dir: str = "") -> str:
    """The whole window's style. `data_dir` holds check.svg, the tick drawn in a box."""
    check = f'image: url("{data_dir}/check.svg");' if data_dir else ""
    return f"""
QWidget {{ color: {LABEL}; font-family: {UI_FONT}; font-size: 13px; }}
QMainWindow, QDialog, QWidget#root {{ background: {PANEL_BG}; }}
QWidget#sidebar {{ background: {STATUS_BG}; border-right: 1px solid {PANEL_EDGE}; }}
QLabel#wordmark {{ color: {HOVER_FG}; font-size: 15px; font-weight: 700; letter-spacing: 4px; }}
QLabel#byline {{ color: {DIM}; font-size: 11px; }}
QLabel#edition {{
    color: {AMBER}; font-size: 10px; font-weight: 700; letter-spacing: 1px;
    border: 1px solid {AMBER}; border-radius: 6px; padding: 2px 6px;
}}
QLabel#h1 {{ color: {HOVER_FG}; font-size: 20px; font-weight: 700; }}
QLabel#lede {{ color: {NOTE}; font-size: 13px; }}
QLabel#dim {{ color: {DIM}; font-size: 12px; }}
QLabel#plate {{ color: {DIM}; font-size: 10px; font-weight: 700; letter-spacing: 1px; }}
QLabel#value {{ color: {INPUT_FG}; font-size: 12px; }}
QLabel#warn {{
    color: {AMBER}; background: {PANEL_FACE}; border: 1px solid {PANEL_EDGE};
    border-left: 3px solid {AMBER}; border-radius: {RADIUS}px; padding: 8px 12px;
}}
QLabel#stop {{
    color: {HOVER_FG}; background: {PANEL_FACE}; border: 1px solid {PANEL_EDGE};
    border-left: 3px solid {RED}; border-radius: {RADIUS}px; padding: 8px 12px;
}}

QPushButton {{
    background: {BTN}; color: {LABEL}; border: 1px solid {BTN_EDGE};
    border-radius: {RADIUS}px; padding: 7px 14px; font-weight: 600;
}}
QPushButton:hover {{ color: {HOVER_FG}; border-color: {ACCENT}; }}
QPushButton:pressed, QPushButton:checked {{ background: {SELECT_BG}; color: {ACCENT}; border-color: {ACCENT}; }}
QPushButton:disabled {{ color: {DISABLED}; border-color: {PANEL_EDGE}; }}
QPushButton#primary {{ background: {ACCENT}; color: {PANEL_BG}; border-color: {ACCENT}; }}
QPushButton#primary:hover {{ background: #a9c8ff; color: {PANEL_BG}; }}
QPushButton#primary:disabled {{ background: {BTN}; color: {DISABLED}; border-color: {PANEL_EDGE}; }}
QPushButton#danger:hover {{ color: {RED}; border-color: {RED}; }}
QPushButton#nav {{
    background: transparent; border: none; border-radius: {RADIUS}px;
    text-align: left; padding: 8px 12px; font-weight: 500; color: {NOTE};
}}
QPushButton#nav:hover {{ color: {HOVER_FG}; background: {BTN}; }}
QPushButton#nav:checked {{ color: {ACCENT}; background: {SELECT_BG}; font-weight: 700; }}
QPushButton#link {{
    background: transparent; border: none; color: {ACCENT}; padding: 0; font-weight: 500;
    text-align: left;
}}
QPushButton#link:hover {{ color: {HOVER_FG}; }}

QFrame#card {{ background: {PANEL_FACE}; border: 1px solid {PANEL_EDGE}; border-radius: 10px; }}
QFrame#card[open="true"] {{ border-color: {BTN_EDGE}; }}
QLabel#cardTitle {{ color: {HOVER_FG}; font-size: 14px; font-weight: 600; }}
QLabel#cardSummary {{ color: {NOTE}; font-size: 12px; }}
QLabel#body {{ color: {LABEL}; font-size: 13px; }}
QLabel#note {{ color: {NOTE}; font-size: 12px; }}
QLabel#plateWarn {{ color: {AMBER}; font-size: 10px; font-weight: 700; letter-spacing: 1px; }}
QLabel#later {{ color: {INPUT_FG}; font-size: 12px; padding-left: 2px; }}
QLabel#pill {{ font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 9px;
              background: {BTN}; }}
QLabel#licence {{ color: {DIM}; font-size: 11px; }}
QLabel#nonfree {{
    color: {AMBER}; font-size: 10px; font-weight: 700; letter-spacing: 1px;
    border: 1px solid {AMBER}; border-radius: 6px; padding: 1px 6px;
}}
QLabel#danger {{
    color: {RED}; font-size: 10px; font-weight: 700; letter-spacing: 1px;
    border: 1px solid {RED}; border-radius: 6px; padding: 1px 6px;
}}
QLabel#suite {{
    color: {GREEN}; font-size: 10px; font-weight: 700; letter-spacing: 1px;
    border: 1px solid {GREEN}; border-radius: 6px; padding: 1px 6px;
}}
QFrame#mini {{ background: {PANEL_FACE}; border: 1px solid {PANEL_EDGE}; border-radius: 8px; }}
QLineEdit#search {{ padding: 6px 8px; font-size: 12px; }}
QLineEdit#confirm {{ border: 1px solid {RED}; color: {RED}; font-weight: 700; }}
QPushButton#preset {{ padding: 6px 12px; }}
QLabel#code, QPlainTextEdit#code {{
    background: {VIEW_BG}; color: {INPUT_FG}; border: 1px solid {PANEL_EDGE};
    border-radius: {RADIUS}px; padding: 8px 10px; font-family: {MONO_FONT}; font-size: 12px;
}}
QPlainTextEdit#terminal {{
    background: {VIEW_BG}; color: {INPUT_FG}; border: none; border-top: 1px solid {PANEL_EDGE};
    padding: 8px 12px; font-family: {MONO_FONT}; font-size: 12px;
    selection-background-color: {SELECT_BG};
}}
QFrame#prompt {{ background: {PANEL_FACE}; border-top: 1px solid {PANEL_EDGE}; }}
QLabel#promptCmd {{ color: {YOU}; font-family: {MONO_FONT}; font-size: 12px; }}
QLabel#promptNote {{ color: {LABEL}; font-size: 13px; }}
QFrame#bar {{ background: {STATUS_BG}; border-top: 1px solid {PANEL_EDGE}; }}
QFrame#credit {{ background: {STATUS_BG}; border-top: 1px solid {PANEL_EDGE}; }}
QFrame#rule {{ background: {PANEL_EDGE}; max-height: 1px; min-height: 1px; border: none; }}

QCheckBox {{ spacing: 8px; color: {LABEL}; }}
QCheckBox::indicator {{
    width: 16px; height: 16px; border: 1px solid {BTN_EDGE}; background: {INPUT_BG};
    border-radius: 5px;
}}
QCheckBox::indicator:hover {{ border-color: {ACCENT}; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; {check} }}
QCheckBox::indicator:disabled {{ background: {PANEL_FACE}; border-color: {PANEL_EDGE}; }}
QLineEdit, QComboBox {{
    background: {INPUT_BG}; color: {INPUT_FG}; border: 1px solid {PANEL_EDGE};
    border-radius: {RADIUS}px; padding: 6px 8px; selection-background-color: {SELECT_BG};
}}
QLineEdit:focus, QComboBox:focus {{ border-color: {ACCENT}; }}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox QAbstractItemView {{
    background: {INPUT_BG}; color: {INPUT_FG}; border: 1px solid {PANEL_EDGE};
    selection-background-color: {SELECT_BG};
}}
QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {PANEL_EDGE}; border-radius: 4px; min-height: 24px; }}
QScrollBar::handle:vertical:hover {{ background: {BTN_EDGE}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{
    height: 0; background: transparent;
}}
QSplitter::handle {{ background: {PANEL_EDGE}; height: 1px; }}
QMenu {{ background: {PANEL_FACE}; color: {LABEL}; border: 1px solid {PANEL_EDGE}; padding: 4px; }}
QMenu::item {{ padding: 6px 22px 6px 14px; border-radius: 4px; }}
QMenu::item:selected {{ background: {SELECT_BG}; color: {ACCENT}; }}
QToolTip {{ background: {PANEL_FACE}; color: {LABEL}; border: 1px solid {PANEL_EDGE}; padding: 4px; }}
QMessageBox {{ background: {PANEL_BG}; }}
"""
