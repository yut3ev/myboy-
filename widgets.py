"""
widgets.py — ReconSuite Pro reusable CustomTkinter components
=================================================================
Composed, theme-aware widgets used throughout the application:

    PrimaryButton     — cyan accent action button
    SecondaryButton   — neutral gray action button
    DangerButton      — red destructive action button
    IconButton        — compact icon-only button (toolbars)
    StatCard          — icon + animated big number + label + subtitle
    ModernCard        — generic rounded card container
    SectionHeader     — icon + title + subtitle + separator
    StatusBadge       — colored dot + label, `.set_state()`
    SearchBox         — rounded search input with live on_change callback
    ProgressWidget    — progress bar + phase + elapsed + percentage
    SidebarItem       — navigation row with active/hover states

All components are pure presentation: they take plain callables and
tkinter Variables as inputs and never import scanning/networking code.
"""

from __future__ import annotations

from typing import Callable, Optional

import customtkinter as ctk
import tkinter as tk

from theme import Colors, Fonts, Spacing, Radius, Dimensions, Animation
from styles import animate_counter, timeline_state_style


# ══════════════════════════════════════════════════════════════════════════
# BUTTONS
# ══════════════════════════════════════════════════════════════════════════
class PrimaryButton(ctk.CTkButton):
    """Cyan accent button — primary call to action."""

    def __init__(self, master, text: str, command: Optional[Callable] = None,
                 icon: str = "", width: int = 160,
                 height: int = Dimensions.BUTTON_HEIGHT, **kw):
        label = f"{icon}  {text}" if icon else text
        super().__init__(
            master, text=label, command=command,
            width=width, height=height,
            corner_radius=Radius.MD,
            fg_color=Colors.ACCENT,
            hover_color=Colors.ACCENT_DIM,
            text_color="#04141A",
            font=Fonts.BODY_BOLD,
            **kw,
        )


class SecondaryButton(ctk.CTkButton):
    """Neutral gray/outline button — secondary actions."""

    def __init__(self, master, text: str, command: Optional[Callable] = None,
                 icon: str = "", width: int = 140,
                 height: int = Dimensions.BUTTON_HEIGHT, **kw):
        label = f"{icon}  {text}" if icon else text
        super().__init__(
            master, text=label, command=command,
            width=width, height=height,
            corner_radius=Radius.MD,
            fg_color=Colors.CARD_ALT,
            hover_color=Colors.HOVER,
            border_width=1,
            border_color=Colors.BORDER,
            text_color=Colors.TEXT_SEC,
            font=Fonts.BODY_BOLD,
            **kw,
        )


class DangerButton(ctk.CTkButton):
    """Red button — destructive / stop actions."""

    def __init__(self, master, text: str, command: Optional[Callable] = None,
                 icon: str = "", width: int = 140,
                 height: int = Dimensions.BUTTON_HEIGHT, **kw):
        label = f"{icon}  {text}" if icon else text
        super().__init__(
            master, text=label, command=command,
            width=width, height=height,
            corner_radius=Radius.MD,
            fg_color="transparent",
            hover_color=Colors.DANGER_BG,
            border_width=1,
            border_color=Colors.DANGER,
            text_color=Colors.DANGER,
            font=Fonts.BODY_BOLD,
            **kw,
        )


class SuccessButton(ctk.CTkButton):
    """Green button — confirmation / success actions."""

    def __init__(self, master, text: str, command: Optional[Callable] = None,
                 icon: str = "", width: int = 140,
                 height: int = Dimensions.BUTTON_HEIGHT, **kw):
        label = f"{icon}  {text}" if icon else text
        super().__init__(
            master, text=label, command=command,
            width=width, height=height,
            corner_radius=Radius.MD,
            fg_color="transparent",
            hover_color=Colors.SUCCESS_BG,
            border_width=1,
            border_color=Colors.SUCCESS,
            text_color=Colors.SUCCESS,
            font=Fonts.BODY_BOLD,
            **kw,
        )


class IconButton(ctk.CTkButton):
    """Compact icon(+label) button for toolbars — copy/export/etc."""

    def __init__(self, master, icon: str, label: str = "",
                 command: Optional[Callable] = None,
                 color: str = None, width: int = None,
                 height: int = 30, **kw):
        text = f"{icon}  {label}" if label else icon
        color = color or Colors.TEXT_SEC
        super().__init__(
            master, text=text, command=command,
            width=width or (90 if label else 34), height=height,
            corner_radius=Radius.SM,
            fg_color=Colors.CARD_ALT,
            hover_color=Colors.HOVER,
            border_width=1,
            border_color=Colors.BORDER,
            text_color=color,
            font=Fonts.SMALL,
            **kw,
        )


# ══════════════════════════════════════════════════════════════════════════
# CARDS
# ══════════════════════════════════════════════════════════════════════════
class ModernCard(ctk.CTkFrame):
    """Generic rounded card container with consistent border/radius."""

    def __init__(self, master, fg_color: str = None, **kw):
        super().__init__(
            master,
            fg_color=fg_color or Colors.CARD,
            corner_radius=Radius.MD,
            border_width=1,
            border_color=Colors.BORDER,
            **kw,
        )


class StatCard(ctk.CTkFrame):
    """
    Dashboard statistic card: icon + animated big number + title + subtitle.

    Usage:
        card = StatCard(parent, icon="⛓", title="LINKS", color=Colors.INFO)
        card.pack(...)
        card.set(42)          # animates count-up from current value to 42
        card.set("—")         # placeholder / reset (no animation)
    """

    def __init__(self, master, icon: str, title: str,
                 subtitle: str = "", color: str = None, **kw):
        super().__init__(
            master,
            fg_color=Colors.CARD,
            corner_radius=Radius.MD,
            border_width=1,
            border_color=Colors.BORDER,
            **kw,
        )
        self._color = color or Colors.ACCENT
        self._value_var = tk.StringVar(value="—")

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=Spacing.LG, pady=(Spacing.MD, Spacing.XS))
        ctk.CTkLabel(top, text=icon, text_color=self._color,
                     font=Fonts.SUBSECTION, fg_color="transparent",
                     width=20).pack(side="left")
        ctk.CTkLabel(top, text=f"  {title}", text_color=Colors.TEXT_MUTED,
                     font=Fonts.TINY_BOLD, fg_color="transparent").pack(side="left")

        self._num_label = ctk.CTkLabel(
            self, textvariable=self._value_var,
            text_color=self._color, font=Fonts.NUMBER,
            fg_color="transparent", anchor="w")
        self._num_label.pack(fill="x", padx=Spacing.LG)

        if subtitle:
            ctk.CTkLabel(self, text=subtitle, text_color=Colors.TEXT_MUTED,
                         font=Fonts.TINY, fg_color="transparent",
                         anchor="w").pack(fill="x", padx=Spacing.LG,
                                          pady=(0, Spacing.SM))
        else:
            ctk.CTkFrame(self, fg_color="transparent", height=Spacing.SM).pack()

    def set(self, value) -> None:
        """Set the stat value. Animates if value is an int/numeric string."""
        if isinstance(value, str) and not value.replace(",", "").isdigit():
            self._value_var.set(value)   # placeholder like "—"
            return
        try:
            target = int(str(value).replace(",", ""))
        except ValueError:
            self._value_var.set(str(value))
            return
        animate_counter(self, target, self._value_var)

    def get_var(self) -> tk.StringVar:
        return self._value_var


# ══════════════════════════════════════════════════════════════════════════
# SECTION HEADER
# ══════════════════════════════════════════════════════════════════════════
class SectionHeader(ctk.CTkFrame):
    """Page header: icon + title + subtitle + bottom separator."""

    def __init__(self, master, icon: str, title: str, subtitle: str = "", **kw):
        super().__init__(master, fg_color="transparent", **kw)

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x")
        ctk.CTkLabel(row, text=icon, text_color=Colors.ACCENT,
                     font=("Inter", 22), fg_color="transparent",
                     width=32).pack(side="left", padx=(0, Spacing.MD))

        col = ctk.CTkFrame(row, fg_color="transparent")
        col.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(col, text=title, text_color=Colors.TEXT,
                     font=Fonts.SECTION, fg_color="transparent",
                     anchor="w").pack(fill="x")
        if subtitle:
            ctk.CTkLabel(col, text=subtitle, text_color=Colors.TEXT_MUTED,
                         font=Fonts.SMALL, fg_color="transparent",
                         anchor="w").pack(fill="x", pady=(2, 0))

        ctk.CTkFrame(self, fg_color=Colors.BORDER, height=1).pack(
            fill="x", pady=(Spacing.LG, 0))


# ══════════════════════════════════════════════════════════════════════════
# STATUS BADGE
# ══════════════════════════════════════════════════════════════════════════
class StatusBadge(ctk.CTkFrame):
    """Colored status dot + label. `.set_state(phase, message)`."""

    _STATE_COLORS = {
        "idle":    Colors.TEXT_MUTED,
        "running": Colors.ACCENT,
        "done":    Colors.SUCCESS,
        "error":   Colors.DANGER,
    }

    def __init__(self, master, initial_text: str = "Ready", **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self._dot = ctk.CTkLabel(self, text="●", text_color=Colors.TEXT_MUTED,
                                  font=("Inter", 9), fg_color="transparent",
                                  width=12)
        self._dot.pack(side="left", padx=(0, 6))
        self._text_var = tk.StringVar(value=initial_text)
        ctk.CTkLabel(self, textvariable=self._text_var,
                     text_color=Colors.TEXT_SEC, font=Fonts.SMALL,
                     fg_color="transparent", anchor="w").pack(side="left")

    def set_state(self, phase: str, message: Optional[str] = None) -> None:
        color = self._STATE_COLORS.get(phase, Colors.TEXT_SEC)
        self._dot.configure(text_color=color)
        if message is not None:
            self._text_var.set(message[:90])

    @property
    def text_var(self) -> tk.StringVar:
        return self._text_var


# ══════════════════════════════════════════════════════════════════════════
# SEARCH BOX
# ══════════════════════════════════════════════════════════════════════════
class SearchBox(ctk.CTkFrame):
    """Rounded search input with a live on_change(query) callback."""

    def __init__(self, master, on_change: Callable[[str], None],
                 placeholder: str = "Search…", **kw):
        super().__init__(master, fg_color="transparent", **kw)

        wrap = ctk.CTkFrame(self, fg_color=Colors.ELEVATED,
                            corner_radius=Radius.MD,
                            border_width=1, border_color=Colors.BORDER)
        wrap.pack(fill="x")

        ctk.CTkLabel(wrap, text="⌕", text_color=Colors.TEXT_MUTED,
                     font=Fonts.BODY, fg_color="transparent",
                     width=16).pack(side="left", padx=(Spacing.MD, Spacing.XS))

        self.var = tk.StringVar()
        entry = ctk.CTkEntry(
            wrap, textvariable=self.var,
            placeholder_text=placeholder,
            fg_color="transparent", border_width=0,
            text_color=Colors.TEXT, font=Fonts.BODY,
            height=36)
        entry.pack(side="left", fill="x", expand=True,
                   padx=(0, Spacing.MD), pady=4)

        self.var.trace_add("write", lambda *_: on_change(self.var.get()))


# ══════════════════════════════════════════════════════════════════════════
# PROGRESS WIDGET
# ══════════════════════════════════════════════════════════════════════════
class ProgressWidget(ctk.CTkFrame):
    """
    Progress bar + phase label + elapsed clock + percentage readout.

    Usage:
        pw = ProgressWidget(parent)
        pw.set_progress(0.42)          # 0.0–1.0
        pw.set_phase("Scanning JS files…")
        pw.set_elapsed("01:23")
    """

    def __init__(self, master, **kw):
        super().__init__(master, fg_color="transparent", **kw)

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", pady=(0, Spacing.XS))

        self._phase_var = tk.StringVar(value="Idle")
        ctk.CTkLabel(top, textvariable=self._phase_var,
                     text_color=Colors.TEXT_SEC, font=Fonts.SMALL,
                     fg_color="transparent", anchor="w").pack(side="left")

        self._pct_var = tk.StringVar(value="0%")
        ctk.CTkLabel(top, textvariable=self._pct_var,
                     text_color=Colors.ACCENT, font=Fonts.SMALL_BOLD,
                     fg_color="transparent").pack(side="right")

        self._bar = ctk.CTkProgressBar(
            self, height=6, corner_radius=Radius.SM,
            fg_color=Colors.BORDER, progress_color=Colors.ACCENT)
        self._bar.set(0)
        self._bar.pack(fill="x")

    def set_progress(self, fraction: float) -> None:
        fraction = max(0.0, min(1.0, float(fraction)))
        self._bar.set(fraction)
        self._pct_var.set(f"{int(fraction * 100)}%")

    def set_phase(self, text: str) -> None:
        self._phase_var.set(text[:90])


# ══════════════════════════════════════════════════════════════════════════
# SIDEBAR NAVIGATION ITEM
# ══════════════════════════════════════════════════════════════════════════
class SidebarItem(ctk.CTkFrame):
    """
    Sidebar navigation row: icon + label + optional count badge.
    Active/hover states are visual only — the owning app controls which
    item is "active" via `set_active(bool)`; click routing is external.
    """

    def __init__(self, master, icon: str, label: str,
                 on_click: Callable[[], None],
                 badge_var: Optional[tk.StringVar] = None, **kw):
        super().__init__(master, fg_color=Colors.SIDEBAR,
                          corner_radius=Radius.SM, height=38, **kw)
        self.pack_propagate(False)
        self._active = False
        self._on_click = on_click

        # Left accent bar
        self._accent = ctk.CTkFrame(self, fg_color=Colors.SIDEBAR,
                                     width=3, corner_radius=0)
        self._accent.pack(side="left", fill="y")

        inner = ctk.CTkFrame(self, fg_color=Colors.SIDEBAR)
        inner.pack(side="left", fill="both", expand=True, padx=(Spacing.SM, 0))

        self._icon_lbl = ctk.CTkLabel(
            inner, text=icon, text_color=Colors.TEXT_MUTED,
            font=Fonts.BODY, fg_color="transparent", width=22)
        self._icon_lbl.pack(side="left", pady=8)

        self._text_lbl = ctk.CTkLabel(
            inner, text=label, text_color=Colors.TEXT_SEC,
            font=Fonts.BODY, fg_color="transparent", anchor="w")
        self._text_lbl.pack(side="left", fill="x", expand=True, padx=(6, 0))

        self._badge = None
        if badge_var is not None:
            self._badge = ctk.CTkLabel(
                inner, textvariable=badge_var, text_color=Colors.ACCENT,
                fg_color=Colors.ELEVATED, corner_radius=Radius.PILL,
                font=Fonts.TINY_BOLD, width=28, height=18)
            self._badge.pack(side="right", padx=(0, Spacing.SM))

        self._widgets = [self, self._accent, inner, self._icon_lbl, self._text_lbl]

        for w in self._widgets:
            w.bind("<Button-1>", lambda _e: self._on_click())
            w.bind("<Enter>", self._on_enter)
            w.bind("<Leave>", self._on_leave)
        if self._badge:
            self._badge.bind("<Button-1>", lambda _e: self._on_click())

    def _on_enter(self, _evt=None):
        if not self._active:
            for w in self._widgets:
                w.configure(fg_color=Colors.HOVER)
            if self._badge: self._badge.configure(fg_color=Colors.HOVER)

    def _on_leave(self, _evt=None):
        self._refresh()

    def set_active(self, active: bool) -> None:
        self._active = active
        self._refresh()

    def _refresh(self):
        bg   = Colors.ACTIVE if self._active else Colors.SIDEBAR
        fg_i = Colors.ACCENT if self._active else Colors.TEXT_MUTED
        fg_t = Colors.TEXT   if self._active else Colors.TEXT_SEC
        for w in self._widgets:
            w.configure(fg_color=bg)
        self._accent.configure(fg_color=Colors.ACCENT if self._active else Colors.SIDEBAR)
        self._icon_lbl.configure(text_color=fg_i)
        self._text_lbl.configure(text_color=fg_t)
        if self._badge:
            self._badge.configure(fg_color=bg)
