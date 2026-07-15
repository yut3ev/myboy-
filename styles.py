"""
styles.py — ReconSuite Pro styling helpers
=============================================
Small, reusable helper functions that apply the design system (theme.py)
consistently across widgets: animated counters, status → color mapping,
and common CTk keyword-argument presets.

Pure UI helpers — no scanning / networking / extraction logic lives here.
"""

from __future__ import annotations

from typing import Callable, Optional

from theme import Colors, Animation


# ══════════════════════════════════════════════════════════════════════════
# STATUS → COLOR MAPPING
# ══════════════════════════════════════════════════════════════════════════
def status_color(phase: str) -> str:
    """Map a scan phase string to its representative color."""
    return {
        "idle":    Colors.TEXT_MUTED,
        "running": Colors.ACCENT,
        "done":    Colors.SUCCESS,
        "error":   Colors.DANGER,
    }.get(phase, Colors.TEXT_SEC)


def timeline_state_style(state: str) -> tuple[str, str]:
    """Return (glyph, color) for a timeline step state."""
    return {
        "pending": ("○", Colors.TEXT_MUTED),
        "active":  ("●", Colors.ACCENT),
        "done":    ("●", Colors.SUCCESS),
        "skip":    ("○", Colors.TEXT_DIS),
    }.get(state, ("○", Colors.TEXT_MUTED))


# ══════════════════════════════════════════════════════════════════════════
# ANIMATED COUNTER
# ══════════════════════════════════════════════════════════════════════════
def animate_counter(
    widget,
    target_value: int,
    text_var,
    duration_ms: int = Animation.COUNTER_DURATION_MS,
    steps: int = Animation.COUNTER_STEPS,
    suffix: str = "",
    formatter: Optional[Callable[[int], str]] = None,
) -> None:
    """
    Animate a StringVar-backed number counting up from its current
    numeric value to `target_value` over `duration_ms`.

    Falls back to an instant set if the current value can't be parsed
    as an integer (e.g. placeholder "—").

    widget: any CTk/Tk widget used only to schedule `.after()` calls.
    """
    try:
        current = int(str(text_var.get()).replace(",", "").strip() or 0)
    except (ValueError, AttributeError):
        current = 0

    if target_value == current:
        text_var.set(formatter(target_value) if formatter else f"{target_value:,}{suffix}")
        return

    step_delay = max(1, duration_ms // max(steps, 1))
    delta = (target_value - current) / max(steps, 1)

    def _tick(i: int, value: float):
        if i >= steps:
            final = target_value
            text_var.set(formatter(final) if formatter else f"{final:,}{suffix}")
            return
        value += delta
        shown = int(round(value))
        text_var.set(formatter(shown) if formatter else f"{shown:,}{suffix}")
        widget.after(step_delay, lambda: _tick(i + 1, value))

    _tick(0, float(current))


# ══════════════════════════════════════════════════════════════════════════
# COMMON CTK KWARG PRESETS
# ══════════════════════════════════════════════════════════════════════════
def card_kwargs(fg_color: str = Colors.CARD, radius: int = 10) -> dict:
    """Standard rounded-card frame kwargs."""
    return dict(fg_color=fg_color, corner_radius=radius,
                border_width=1, border_color=Colors.BORDER)

def flat_kwargs(fg_color: str = "transparent") -> dict:
    """Borderless container kwargs."""
    return dict(fg_color=fg_color, corner_radius=0, border_width=0)

def input_kwargs(radius: int = 10) -> dict:
    """Standard rounded input field kwargs."""
    return dict(
        fg_color=Colors.ELEVATED,
        border_color=Colors.BORDER,
        border_width=1,
        corner_radius=radius,
        text_color=Colors.TEXT,
    )
