"""
apps/media_converter/ui/ui_theme.py
────────────────────────────────────
Thin shim that reads current styles from the global ThemeManager.
All constants are kept as module-level aliases so existing imports work unchanged.
"""

from PyQt6.QtWidgets import QFrame, QVBoxLayout, QWidget
from core.theme_manager import ThemeManager

RADIUS_LG = 18
RADIUS_MD = 12
RADIUS_SM = 10


def _tm():
    return ThemeManager.instance()


# ── Dynamic style helpers (called at widget-creation time) ───────────────────

def apply_window_theme(widget: QWidget) -> None:
    widget.setStyleSheet(_tm().app_styles()["window"])


def make_card_container() -> tuple:
    card = QFrame()
    card.setObjectName("mainCard")
    card.setStyleSheet(_tm().app_styles()["card"])
    layout = QVBoxLayout(card)
    layout.setContentsMargins(24, 24, 24, 24)
    layout.setSpacing(14)
    return card, layout


# ── Module-level aliases (re-computed each time they're accessed via getter) ─
# Because these are used as string constants at import time, we expose them
# as properties of a small proxy so they always reflect the current theme.

def _s(key: str) -> str:
    return _tm().app_styles()[key]


def _c(key: str) -> str:
    return _tm().app_colors()[key]


# Colour tokens dict (snapshot; windows that need live colors call get_app_colors())
APP_COLORS = _tm().app_colors()


# ── Plain functions (preferred – windows call these to get current styles) ────

def get_button_style()        -> str: return _s("button")
def get_soft_button_style()   -> str: return _s("soft_button")
def get_remove_button_style() -> str: return _s("remove_button")
def get_convert_button_style()-> str: return _s("convert_button")
def get_ffmpeg_button_style() -> str: return _s("ffmpeg_button")
def get_combo_style()         -> str: return _s("combo")
def get_drop_label_style()    -> str: return _s("drop_label")
def get_app_colors()          -> dict: return _tm().app_colors()


# ── Backwards-compat string constants ─────────────────────────────────────────

BUTTON_STYLE        = get_button_style()
SOFT_BUTTON_STYLE   = get_soft_button_style()
REMOVE_BUTTON_STYLE = get_remove_button_style()
CONVERT_BUTTON_STYLE= get_convert_button_style()
FFMPEG_BUTTON_STYLE = get_ffmpeg_button_style()
COMBO_STYLE         = get_combo_style()
DROP_LABEL_STYLE    = get_drop_label_style()
