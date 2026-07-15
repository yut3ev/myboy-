"""
theme.py — ReconSuite Pro Design System
=========================================
Central theme definition for the CustomTkinter UI layer.
Colors, fonts, spacing, radius, and animation timing constants.

This module contains ONLY visual/design constants. It has no knowledge
of scanning, extraction, or any business logic.
"""

import customtkinter as ctk


# ═══════════════════════════════════════════════════════════════════════════
# COLOR PALETTE — Dark Mode (2026 enterprise reconnaissance suite)
# ═══════════════════════════════════════════════════════════════════════════
class Colors:
    # Base surfaces
    BG          = "#0F1117"   # application background
    SIDEBAR     = "#161B22"   # sidebar surface
    CARD        = "#1C2333"   # primary card background
    CARD_ALT    = "#202938"   # secondary / nested card background
    ELEVATED    = "#232C3E"   # inputs, elevated elements
    HOVER       = "#283249"   # hover state overlay
    ACTIVE      = "#2D3A54"   # active / selected state

    # Borders & separators
    BORDER      = "#2C3444"   # default border / separator

    # Text
    TEXT        = "#F8FAFC"   # primary text
    TEXT_SEC    = "#94A3B8"   # secondary text
    TEXT_MUTED  = "#5B6678"   # tertiary / muted text
    TEXT_DIS    = "#333B4D"   # disabled text

    # Accent
    ACCENT      = "#00C8FF"   # cyan — primary accent
    ACCENT_DIM  = "#0090BD"   # dimmed accent (unfocused / secondary state)
    ACCENT_SOFT = "#00C8FF22" # translucent accent wash

    # Semantic
    SUCCESS     = "#22C55E"
    SUCCESS_BG  = "#0F2A1B"
    WARNING     = "#F59E0B"
    WARNING_BG  = "#2B1E06"
    DANGER      = "#EF4444"
    DANGER_BG   = "#2B1113"
    INFO        = "#3B82F6"
    INFO_BG     = "#0E1E38"
    PURPLE      = "#A78BFA"
    PURPLE_BG   = "#1D1533"


# ═══════════════════════════════════════════════════════════════════════════
# TYPOGRAPHY
# ═══════════════════════════════════════════════════════════════════════════
def _font(size, weight="normal"):
    """Module-level font tuple helper — avoids CTkFont lifecycle issues
    since CTkFont objects require a live Tk root at construction time."""
    return ("Inter", size, weight)


class Fonts:
    """
    Font tuples: (family, size, weight).
    CTk widgets accept plain tuples directly.
    """
    FAMILY    = "Inter"
    FALLBACK  = ("Inter", "Segoe UI", "Helvetica Neue", "Arial")

    TITLE      = _font(24, "bold")   # page / app title
    SECTION    = _font(18, "bold")   # section headers
    SUBSECTION = _font(14, "bold")   # card titles
    BODY       = _font(13, "normal") # normal body text
    BODY_BOLD  = _font(13, "bold")
    SMALL      = _font(11, "normal") # secondary / small text
    SMALL_BOLD = _font(11, "bold")
    TINY       = _font(10, "normal") # captions, labels
    TINY_BOLD  = _font(10, "bold")
    NUMBER     = _font(30, "bold")   # stat card big numbers
    MONO       = ("Consolas", 11, "normal")
    MONO_BOLD  = ("Consolas", 11, "bold")


# ═══════════════════════════════════════════════════════════════════════════
# SPACING — 8px grid system
# ═══════════════════════════════════════════════════════════════════════════
class Spacing:
    XXS = 2
    XS  = 4
    SM  = 8
    MD  = 12
    LG  = 16
    XL  = 24
    XXL = 32
    XXXL= 48


# ═══════════════════════════════════════════════════════════════════════════
# CORNER RADIUS
# ═══════════════════════════════════════════════════════════════════════════
class Radius:
    SM = 6
    MD = 10
    LG = 14
    PILL = 999  # fully rounded (badges)


# ═══════════════════════════════════════════════════════════════════════════
# DIMENSIONS
# ═══════════════════════════════════════════════════════════════════════════
class Dimensions:
    SIDEBAR_WIDTH   = 250
    HEADER_HEIGHT   = 60
    STATUSBAR_HEIGHT= 32
    BUTTON_HEIGHT   = 40
    BUTTON_HEIGHT_SM= 32
    INPUT_HEIGHT    = 42
    CARD_MIN_HEIGHT = 96


# ═══════════════════════════════════════════════════════════════════════════
# ANIMATION TIMING
# ═══════════════════════════════════════════════════════════════════════════
class Animation:
    COUNTER_DURATION_MS  = 500   # animated stat counter total duration
    COUNTER_STEPS        = 20    # number of increments during count-up
    HOVER_TRANSITION_MS  = 80
    FADE_STEPS           = 10
    PULSE_INTERVAL_MS    = 550   # live status dot pulse interval


# ═══════════════════════════════════════════════════════════════════════════
# THEME BOOTSTRAP
# ═══════════════════════════════════════════════════════════════════════════
def apply_theme():
    """Configure CustomTkinter global appearance. Call once before creating CTk()."""
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")  # base theme; we override colors explicitly per-widget
