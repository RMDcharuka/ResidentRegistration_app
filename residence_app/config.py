# -*- coding: utf-8 -*-
"""Shared constants, colours and fonts for the application.

Only the Python standard library is used.  The module deliberately avoids
syntax and APIs newer than Python 3.8 so it can run on Windows 7.
"""

import os
import sys
from pathlib import Path

APP_NAME_SI = "නිල නිවාස කළමනාකරණ පද්ධතිය"
APP_NAME_EN = "Official Residence Management System"
VERSION = "1.0"


# Sinhala-capable font families in order of preference.  Iskoola Pota ships
# with Windows and is the face the UI is designed and sized for; the Noto /
# LKLUG / Malithi entries are fallbacks for machines where Iskoola Pota is
# not installed.
FONT_CANDIDATES = (
    "Iskoola Pota",
    "Noto Sans Sinhala",
    "Noto Sans Sinhala UI",
    "Noto Serif Sinhala",
    "LKLUG",
    "Malithi Web",
    "UN Sinhala",
)


def choose_font_family(os_name=None, available=None):
    """Return the Sinhala font family to use.

    When ``available`` (the Tk font families installed on the machine) is
    given, the first installed entry from ``FONT_CANDIDATES`` is returned, so
    Iskoola Pota is preferred everywhere it is available (always on Windows,
    and on Linux/macOS when the user has installed it).  Without ``available``
    the platform rule is kept: Iskoola Pota on Windows, Noto Sans Sinhala
    elsewhere.
    """
    current = os.name if os_name is None else os_name
    if available is not None:
        installed = set(str(name) for name in available)
        for family in FONT_CANDIDATES:
            if family in installed:
                return family
        lowered = {name.lower(): name for name in installed}
        for family in FONT_CANDIDATES:
            if family.lower() in lowered:
                return lowered[family.lower()]
    if current == "nt":
        return "Iskoola Pota"
    return "Noto Sans Sinhala"


# Typography ---------------------------------------------------------------
# Iskoola Pota is drawn noticeably smaller and tighter than Noto Sans Sinhala
# at the same point size.  These bumps keep line spacing, visual weight and
# the room around Sinhala marks (vowel signs, bindu, hal kudilla) consistent
# when Iskoola Pota is the active face.
ISKOOLA_SIZE_MAP = {
    8: 9, 9: 11, 10: 11, 11: 13, 12: 14, 13: 15, 14: 16, 15: 17,
    16: 18, 17: 19, 20: 23, 22: 25, 28: 32, 30: 34,
}

# Reference sizes are expressed for Noto Sans Sinhala.  Always use
# ``font_spec`` (or the F_* constants built from it) instead of building font
# tuples by hand, so the Iskoola Pota mapping is applied everywhere.
_FONT_BASE = (
    ("F_SPLASH_TITLE", 22, "bold"),
    ("F_SPLASH_SUB", 13, "bold"),
    ("F_H1", 20, "bold"),
    ("F_H2", 16, "bold"),
    ("F_H3", 13, "bold"),
    ("F_H4", 11, "bold"),
    ("F_BODY", 11, "normal"),
    ("F_BODY_BOLD", 11, "bold"),
    ("F_SMALL", 10, "normal"),
    ("F_SMALL_BOLD", 10, "bold"),
    ("F_TINY", 9, "normal"),
    ("F_TINY_BOLD", 9, "bold"),
    ("F_BUTTON", 12, "bold"),
    ("F_BUTTON_LARGE", 15, "bold"),
    ("F_COUNT", 30, "bold"),
    ("F_BADGE", 11, "bold"),
    ("F_MENU", 10, "normal"),
)


def font_spec(size, weight="normal"):
    """Return a Tk font tuple for the active family at the mapped size."""
    actual = size
    if FONT_FAMILY == "Iskoola Pota":
        actual = ISKOOLA_SIZE_MAP.get(size, size + 2)
    return (FONT_FAMILY, actual, weight)


def _install_fonts():
    namespace = globals()
    for name, size, weight in _FONT_BASE:
        namespace[name] = font_spec(size, weight)


FONT_FAMILY = choose_font_family()
_install_fonts()


def apply_font_family(available=None, os_name=None):
    """Select the best installed Sinhala face and rebuild every F_* tuple.

    Called once at start-up after the Tk root exists (so the installed font
    families can be queried) and before any widget, style or menu is created.
    Returns the selected family name.
    """
    global FONT_FAMILY
    FONT_FAMILY = choose_font_family(os_name=os_name, available=available)
    _install_fonts()
    return FONT_FAMILY

# Palette (specified accent colours are kept in one place) ------------------
BG = "#F0F0F0"
WHITE = "#FFFFFF"
HEADER = "#164A8A"
HEADER_ACTIVE = "#1E5A9E"
HEADER_DARK = "#0F3566"
PRIMARY = "#2B6CB0"
PRIMARY_ACTIVE = "#22548A"
GREEN = "#38A169"
GREEN_LIGHT = "#7AE582"
GREEN_ACTIVE = "#2F855A"
GREEN_DARK = "#276749"
GREEN_BG = "#EAF7EE"
ORANGE = "#E58E26"
ORANGE_ACTIVE = "#C97A16"
ORANGE_BG = "#FFF4E5"
ORANGE_DARK = "#8A4B08"
RED = "#C53030"
RED_LIGHT = "#F24C4C"
RED_ACTIVE = "#9B2C2C"
RED_DARK = "#9B1C1C"
RED_BG = "#FDEAEA"
YELLOW = "#F6C343"
YELLOW_BG = "#FFF8DB"
YELLOW_BORDER = "#D69E2E"
YELLOW_DARK = "#5F4300"
TEXT = "#1A202C"
TEXT_ON_ORANGE = "#1A202C"
MUTED = "#4A5568"
SUBTLE = "#718096"
BORDER = "#A0AEC0"
BORDER_SOFT = "#CBD5E0"
FIELD_BORDER = "#8FA3BF"
DISABLED_BG = "#E9EDF2"
STATUS_BG = "#E2E8F0"
SLATE = "#4A5568"
SLATE_ACTIVE = "#2D3748"
LIGHT_BLUE_BG = "#EBF4FF"
FOCUS_RING = "#63B3ED"

# Window sizes (clamped to the actual screen at runtime) --------------------
MAIN_SIZE = (1220, 730)
ADD_DIALOG_SIZE = (590, 494)
OFFICER_DIALOG_SIZE = (1140, 680)
EDIT_DIALOG_SIZE = (1260, 740)
SPLASH_SIZE = (640, 452)

# Domain option lists -------------------------------------------------------
CHARGING_BASIS_OPTIONS = [
    "Based on Assessment Value",
    "Fixed Monthly Rental",
    "Fixed Annual Rental",
    "No Charge",
    "Other",
]

DISPATCH_REASONS = ["Transferred", "Retired", "Resigned", "Other"]

REASON_LABELS = {
    "Transferred": "Transferred / ස්ථාන මාරුව",
    "Retired": "Retired / විශ්‍රාම",
    "Resigned": "Resigned / ඉල්ලා අස්වීම",
    "Other": "Other / වෙනත්",
}


REASON_LABELS_SHORT = {
    "Transferred": "Transferred / මාරුව",
    "Retired": "Retired / විශ්‍රාම",
    "Resigned": "Resigned / අස්වීම",
    "Other": "Other / වෙනත්",
}


def format_reason(reason):
    """Return a bilingual display label for a stored dispatch reason."""
    if not reason:
        return "—"
    return REASON_LABELS.get(reason, reason)


def format_reason_short(reason):
    """Compact bilingual label used inside the history table column."""
    if not reason:
        return "—"
    return REASON_LABELS_SHORT.get(reason, reason)


def base_dir():
    """Directory where the database, reports and logs should live.

    When frozen by PyInstaller ``__file__`` points inside the temporary
    extraction directory, so the folder containing the .exe is used instead.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def database_path():
    """Default SQLite database location (next to app.py / the .exe)."""
    override = os.environ.get("RESIDENCE_DB_PATH")
    if override:
        return Path(override).expanduser()
    return base_dir() / "residence_db.sqlite"


def reports_dir():
    """Default folder for generated HTML occupancy history reports."""
    override = os.environ.get("RESIDENCE_REPORTS_DIR")
    if override:
        return Path(override).expanduser()
    return base_dir() / "reports"


def log_path():
    override = os.environ.get("RESIDENCE_LOG_PATH")
    if override:
        return Path(override).expanduser()
    return base_dir() / "residence_app.log"
