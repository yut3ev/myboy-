#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Directory Listing Finder — Futuristic GUI
==========================================
A modern, dark-themed Tkinter GUI for the DirectoryListingFinder module.
Real-time results, clickable links, live stats, and multi-format export.
"""

import os
import sys
import time
import threading
import webbrowser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
from typing import List

# Add parent dir to path if needed
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from directory_finder import (
    DirectoryListingFinder,
    DirectoryListingResult,
    DirectoryListingExporter,
)


# ─────────────────────────────────────────────────────────────────────────────
# THEME — Dark "hacker/recon" palette
# ─────────────────────────────────────────────────────────────────────────────
THEME = {
    'bg_deep':    '#0d1117',   # deepest background
    'bg_panel':   '#161b22',   # card/panel bg
    'bg_row':     '#1c2128',   # table row bg
    'bg_row_alt': '#1a1f27',   # alternating row
    'bg_hover':   '#21262d',   # hover bg
    'bg_input':   '#0d1117',   # input bg
    'accent':     '#00d9ff',   # cyan accent
    'accent2':    '#58a6ff',   # blue accent
    'success':    '#3fb950',   # green
    'warning':    '#f0883e',   # orange
    'danger':     '#f85149',   # red
    'purple':     '#bc8cff',   # purple
    'text_hi':    '#e6edf3',   # primary text
    'text_mid':   '#8b949e',   # secondary text
    'text_lo':    '#484f58',   # muted text
    'border':     '#30363d',   # border
    'border_hi':  '#00d9ff33', # highlighted border
}

FONT_MONO  = ('Consolas', 10)
FONT_MONO_S = ('Consolas', 9)
FONT_UI    = ('Segoe UI', 10)
FONT_UI_B  = ('Segoe UI', 10, 'bold')
FONT_UI_S  = ('Segoe UI', 9)
FONT_TITLE = ('Segoe UI', 14, 'bold')
FONT_BIG   = ('Consolas', 22, 'bold')
FONT_MED   = ('Consolas', 13, 'bold')


# ─────────────────────────────────────────────────────────────────────────────
# CUSTOM WIDGETS
# ─────────────────────────────────────────────────────────────────────────────
class GlowButton(tk.Canvas):
    """Accent button with hover glow effect."""

    def __init__(self, parent, text, command=None, width=160, height=36,
                 color=None, **kw):
        super().__init__(parent, width=width, height=height,
                         bg=THEME['bg_panel'], highlightthickness=0, **kw)
        self._text = text
        self._cmd = command
        self._color = color or THEME['accent']
        self._hovered = False
        self._draw()
        self.bind('<Enter>', self._on_enter)
        self.bind('<Leave>', self._on_leave)
        self.bind('<Button-1>', self._on_click)

    def _draw(self):
        self.delete('all')
        w, h = int(self['width']), int(self['height'])
        col = self._color
        bg = THEME['bg_hover'] if self._hovered else THEME['bg_panel']
        r = 6
        # Rounded rect
        self.create_arc(0, 0, r*2, r*2, start=90, extent=90, fill=bg, outline='')
        self.create_arc(w-r*2, 0, w, r*2, start=0, extent=90, fill=bg, outline='')
        self.create_arc(0, h-r*2, r*2, h, start=180, extent=90, fill=bg, outline='')
        self.create_arc(w-r*2, h-r*2, w, h, start=270, extent=90, fill=bg, outline='')
        self.create_rectangle(r, 0, w-r, h, fill=bg, outline='')
        self.create_rectangle(0, r, w, h-r, fill=bg, outline='')
        # Border
        dash = () if not self._hovered else (4, 2)
        bw = 1 if not self._hovered else 2
        self.create_arc(0, 0, r*2, r*2, start=90, extent=90, outline=col, width=bw, style='arc')
        self.create_arc(w-r*2, 0, w, r*2, start=0, extent=90, outline=col, width=bw, style='arc')
        self.create_arc(0, h-r*2, r*2, h, start=180, extent=90, outline=col, width=bw, style='arc')
        self.create_arc(w-r*2, h-r*2, w, h, start=270, extent=90, outline=col, width=bw, style='arc')
        self.create_line(r, 0, w-r, 0, fill=col, width=bw)
        self.create_line(r, h, w-r, h, fill=col, width=bw)
        self.create_line(0, r, 0, h-r, fill=col, width=bw)
        self.create_line(w, r, w, h-r, fill=col, width=bw)
        # Label
        tc = THEME['text_hi'] if self._hovered else col
        self.create_text(w//2, h//2, text=self._text, fill=tc,
                         font=FONT_UI_B, anchor='center')

    def _on_enter(self, _):
        self._hovered = True
        self._draw()

    def _on_leave(self, _):
        self._hovered = False
        self._draw()

    def _on_click(self, _):
        if self._cmd:
            self._cmd()

    def configure_text(self, text):
        self._text = text
        self._draw()


class StatCard(tk.Frame):
    """Mini stat display card."""

    def __init__(self, parent, label, value='0', color=None):
        super().__init__(parent, bg=THEME['bg_panel'],
                         highlightbackground=THEME['border'],
                         highlightthickness=1)
        self._color = color or THEME['accent']
        self._var = tk.StringVar(value=value)
        tk.Label(self, textvariable=self._var,
                 bg=THEME['bg_panel'], fg=self._color,
                 font=FONT_BIG).pack(pady=(10, 0))
        tk.Label(self, text=label,
                 bg=THEME['bg_panel'], fg=THEME['text_mid'],
                 font=FONT_UI_S).pack(pady=(0, 10))

    def set(self, val):
        self._var.set(str(val))


class PulsingDot(tk.Canvas):
    """Animated status indicator dot."""

    def __init__(self, parent, **kw):
        super().__init__(parent, width=12, height=12,
                         bg=THEME['bg_panel'], highlightthickness=0, **kw)
        self._state = 'idle'   # idle | running | done | error
        self._alpha = 0
        self._direction = 1
        self._after_id = None
        self._draw()

    def set_state(self, state: str):
        self._state = state
        if state == 'running':
            self._animate()
        else:
            if self._after_id:
                self.after_cancel(self._after_id)
            self._alpha = 255
            self._draw()

    def _color(self):
        return {
            'idle':    THEME['text_lo'],
            'running': THEME['accent'],
            'done':    THEME['success'],
            'error':   THEME['danger'],
        }.get(self._state, THEME['text_lo'])

    def _draw(self):
        self.delete('all')
        a = self._alpha / 255
        r, g, b = 0, 217, 255  # cyan default
        if self._state == 'done':    r, g, b = 63, 185, 80
        elif self._state == 'error': r, g, b = 248, 81, 73
        elif self._state == 'idle':  r, g, b = 72, 79, 88
        col = f'#{int(r*a + 13*(1-a)):02x}{int(g*a + 17*(1-a)):02x}{int(b*a + 34*(1-a)):02x}'
        self.create_oval(1, 1, 11, 11, fill=col, outline='')

    def _animate(self):
        self._alpha += self._direction * 18
        if self._alpha >= 255:
            self._alpha = 255
            self._direction = -1
        elif self._alpha <= 40:
            self._alpha = 40
            self._direction = 1
        self._draw()
        if self._state == 'running':
            self._after_id = self.after(50, self._animate)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN APPLICATION
# ─────────────────────────────────────────────────────────────────────────────
class DirectoryFinderApp:

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title('Directory Listing Finder  ◈  Web Recon Suite')
        self.root.configure(bg=THEME['bg_deep'])
        self.root.geometry('1140x780')
        self.root.minsize(900, 640)

        self._finder: DirectoryListingFinder | None = None
        self._results: List[DirectoryListingResult] = []
        self._result_ids: set = set()   # dedup
        self._row_tags: dict = {}       # iid -> result

        self._build_ui()
        self._apply_ttk_style()

    # ── UI Build ──────────────────────────────────────────────────────────

    def _build_ui(self):
        # ── Title bar ──────────────────────────────────────────────────
        bar = tk.Frame(self.root, bg=THEME['bg_panel'], height=54)
        bar.pack(fill='x', side='top')
        bar.pack_propagate(False)

        tk.Label(bar, text='◈', fg=THEME['accent'], bg=THEME['bg_panel'],
                 font=('Consolas', 18, 'bold')).pack(side='left', padx=(18, 6), pady=10)
        tk.Label(bar, text='DIRECTORY LISTING FINDER', fg=THEME['text_hi'],
                 bg=THEME['bg_panel'], font=FONT_TITLE).pack(side='left', pady=10)
        tk.Label(bar, text='Web Recon Suite v1.0',
                 fg=THEME['text_lo'], bg=THEME['bg_panel'],
                 font=FONT_UI_S).pack(side='left', padx=12, pady=10)

        # time display
        self._time_var = tk.StringVar(value='00:00')
        tk.Label(bar, textvariable=self._time_var, fg=THEME['text_mid'],
                 bg=THEME['bg_panel'], font=FONT_MONO_S).pack(side='right', padx=18)
        tk.Label(bar, text='elapsed:', fg=THEME['text_lo'],
                 bg=THEME['bg_panel'], font=FONT_UI_S).pack(side='right')

        tk.Frame(self.root, bg=THEME['border'], height=1).pack(fill='x')

        # ── Main body ──────────────────────────────────────────────────
        body = tk.Frame(self.root, bg=THEME['bg_deep'])
        body.pack(fill='both', expand=True, padx=0)

        # Left sidebar
        sidebar = tk.Frame(body, bg=THEME['bg_panel'], width=280)
        sidebar.pack(side='left', fill='y')
        sidebar.pack_propagate(False)

        tk.Frame(body, bg=THEME['border'], width=1).pack(side='left', fill='y')

        # Right main area
        main = tk.Frame(body, bg=THEME['bg_deep'])
        main.pack(side='left', fill='both', expand=True)

        self._build_sidebar(sidebar)
        self._build_main(main)

    def _build_sidebar(self, parent):
        pad = dict(padx=16, pady=6)

        # Section: Target
        self._section_label(parent, '◦  TARGET')

        tk.Label(parent, text='URL', fg=THEME['text_mid'],
                 bg=THEME['bg_panel'], font=FONT_UI_S).pack(anchor='w', padx=16, pady=(8, 2))

        url_frame = tk.Frame(parent, bg=THEME['bg_panel'])
        url_frame.pack(fill='x', padx=14, pady=(0, 8))

        self._url_var = tk.StringVar(value='https://')
        url_entry = tk.Entry(url_frame, textvariable=self._url_var,
                             bg=THEME['bg_input'], fg=THEME['accent'],
                             insertbackground=THEME['accent'],
                             relief='flat', font=FONT_MONO_S,
                             highlightbackground=THEME['border'],
                             highlightcolor=THEME['accent'],
                             highlightthickness=1)
        url_entry.pack(fill='x', ipady=5)
        url_entry.bind('<Return>', lambda _: self._start_scan())

        # Section: Options
        self._section_label(parent, '◦  OPTIONS')

        opts = tk.Frame(parent, bg=THEME['bg_panel'])
        opts.pack(fill='x', padx=16, pady=4)

        self._workers_var = tk.IntVar(value=20)
        self._depth_var   = tk.IntVar(value=6)
        self._maxurl_var  = tk.IntVar(value=2000)
        self._timeout_var = tk.IntVar(value=10)

        for label, var, lo, hi in [
            ('Workers', self._workers_var, 1, 50),
            ('Max Depth', self._depth_var, 1, 15),
            ('Max URLs', self._maxurl_var, 100, 10000),
            ('Timeout (s)', self._timeout_var, 3, 60),
        ]:
            row = tk.Frame(opts, bg=THEME['bg_panel'])
            row.pack(fill='x', pady=3)
            tk.Label(row, text=label, fg=THEME['text_mid'], bg=THEME['bg_panel'],
                     font=FONT_UI_S, width=12, anchor='w').pack(side='left')
            tk.Label(row, textvariable=var, fg=THEME['accent'], bg=THEME['bg_panel'],
                     font=FONT_MONO_S, width=5).pack(side='right')
            sl = ttk.Scale(row, from_=lo, to=hi, variable=var,
                           orient='horizontal', style='Accent.Horizontal.TScale')
            sl.pack(side='right', fill='x', expand=True, padx=(4, 4))

        # Section: Filters
        self._section_label(parent, '◦  FILTERS')
        filt = tk.Frame(parent, bg=THEME['bg_panel'])
        filt.pack(fill='x', padx=16, pady=4)

        self._filter_apache  = tk.BooleanVar(value=True)
        self._filter_nginx   = tk.BooleanVar(value=True)
        self._filter_iis     = tk.BooleanVar(value=True)
        self._filter_generic = tk.BooleanVar(value=True)

        for text, var in [
            ('Apache AutoIndex',  self._filter_apache),
            ('Nginx autoindex',   self._filter_nginx),
            ('IIS Directory',     self._filter_iis),
            ('Generic / Other',   self._filter_generic),
        ]:
            cb = tk.Checkbutton(filt, text=text, variable=var,
                                bg=THEME['bg_panel'], fg=THEME['text_mid'],
                                activebackground=THEME['bg_panel'],
                                activeforeground=THEME['accent'],
                                selectcolor=THEME['bg_deep'],
                                font=FONT_UI_S)
            cb.pack(anchor='w', pady=1)

        # Spacer
        tk.Frame(parent, bg=THEME['bg_panel']).pack(fill='both', expand=True)

        # Controls
        ctrl = tk.Frame(parent, bg=THEME['bg_panel'])
        ctrl.pack(fill='x', padx=14, pady=14)

        self._btn_scan = GlowButton(ctrl, '▶  START SCAN', self._start_scan,
                                    width=248, height=38, color=THEME['accent'])
        self._btn_scan.pack(pady=(0, 6))

        self._btn_stop = GlowButton(ctrl, '■  STOP', self._stop_scan,
                                    width=248, height=34, color=THEME['danger'])
        self._btn_stop.pack(pady=(0, 6))

        self._btn_clear = GlowButton(ctrl, '⌫  CLEAR', self._clear,
                                     width=248, height=34, color=THEME['text_lo'])
        self._btn_clear.pack()

        # Status line
        status_row = tk.Frame(parent, bg=THEME['bg_panel'])
        status_row.pack(fill='x', padx=16, pady=(8, 12))
        self._dot = PulsingDot(status_row)
        self._dot.pack(side='left', padx=(0, 6))
        self._status_var = tk.StringVar(value='Ready')
        tk.Label(status_row, textvariable=self._status_var,
                 fg=THEME['text_mid'], bg=THEME['bg_panel'],
                 font=FONT_UI_S).pack(side='left')

    def _build_main(self, parent):
        # ── Stat cards row ─────────────────────────────────────────────
        stats_row = tk.Frame(parent, bg=THEME['bg_deep'])
        stats_row.pack(fill='x', padx=12, pady=(12, 8))

        self._stat_scanned  = StatCard(stats_row, 'URLS SCANNED', color=THEME['accent2'])
        self._stat_queued   = StatCard(stats_row, 'IN QUEUE',     color=THEME['text_mid'])
        self._stat_found    = StatCard(stats_row, 'LISTINGS FOUND', color=THEME['warning'])
        self._stat_errors   = StatCard(stats_row, 'ERRORS',       color=THEME['danger'])

        for card in (self._stat_scanned, self._stat_queued,
                     self._stat_found, self._stat_errors):
            card.pack(side='left', fill='x', expand=True,
                      padx=4, pady=0, ipadx=8)

        # ── Progress bar ───────────────────────────────────────────────
        prog_frame = tk.Frame(parent, bg=THEME['bg_deep'])
        prog_frame.pack(fill='x', padx=12, pady=(0, 8))

        self._prog_var = tk.DoubleVar(value=0)
        self._prog_label = tk.StringVar(value='')
        tk.Label(prog_frame, textvariable=self._prog_label,
                 fg=THEME['text_mid'], bg=THEME['bg_deep'],
                 font=FONT_UI_S).pack(anchor='w', pady=(0, 3))

        prog_bg = tk.Frame(prog_frame, bg=THEME['bg_panel'], height=6)
        prog_bg.pack(fill='x')
        prog_bg.pack_propagate(False)
        self._prog_fill = tk.Frame(prog_bg, bg=THEME['accent'], height=6)
        self._prog_fill.place(x=0, y=0, relheight=1, relwidth=0)
        self._prog_bg_ref = prog_bg

        # ── Results table ──────────────────────────────────────────────
        table_header = tk.Frame(parent, bg=THEME['bg_deep'])
        table_header.pack(fill='x', padx=12, pady=(0, 4))

        tk.Label(table_header, text='DISCOVERED DIRECTORY LISTINGS',
                 fg=THEME['text_hi'], bg=THEME['bg_deep'],
                 font=FONT_UI_B).pack(side='left')

        # Export buttons
        exp_frame = tk.Frame(table_header, bg=THEME['bg_deep'])
        exp_frame.pack(side='right')
        for label, cmd, col in [
            ('TXT', lambda: self._export('txt'), THEME['text_mid']),
            ('CSV', lambda: self._export('csv'), THEME['accent2']),
            ('JSON', lambda: self._export('json'), THEME['success']),
        ]:
            GlowButton(exp_frame, f'Export {label}', cmd,
                       width=90, height=26, color=col).pack(side='left', padx=3)

        # Treeview
        tree_frame = tk.Frame(parent, bg=THEME['bg_deep'])
        tree_frame.pack(fill='both', expand=True, padx=12, pady=(0, 4))

        cols = ('url', 'status', 'server_type', 'files', 'title', 'found_at')
        self._tree = ttk.Treeview(tree_frame, columns=cols,
                                   show='headings', selectmode='browse',
                                   style='Dark.Treeview')

        col_cfg = [
            ('url',         'URL',           380, 'w'),
            ('status',      'Status',         60, 'center'),
            ('server_type', 'Server',         90, 'center'),
            ('files',       'Files/Dirs',     80, 'center'),
            ('title',       'Page Title',    200, 'w'),
            ('found_at',    'Discovered',    120, 'center'),
        ]
        for cid, heading, width, anchor in col_cfg:
            self._tree.heading(cid, text=heading,
                               command=lambda c=cid: self._sort_by(c))
            self._tree.column(cid, width=width, anchor=anchor, minwidth=50)

        vsb = ttk.Scrollbar(tree_frame, orient='vertical',
                             command=self._tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient='horizontal',
                             command=self._tree.xview)
        self._tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        vsb.pack(side='right', fill='y')
        hsb.pack(side='bottom', fill='x')
        self._tree.pack(fill='both', expand=True)

        self._tree.bind('<Double-1>', self._on_double_click)
        self._tree.bind('<Return>', self._on_double_click)
        self._tree.bind('<<TreeviewSelect>>', self._on_select)

        # ── Log area ───────────────────────────────────────────────────
        tk.Frame(parent, bg=THEME['border'], height=1).pack(fill='x', padx=12)

        log_hdr = tk.Frame(parent, bg=THEME['bg_deep'])
        log_hdr.pack(fill='x', padx=12, pady=(4, 2))
        tk.Label(log_hdr, text='LOG OUTPUT', fg=THEME['text_lo'],
                 bg=THEME['bg_deep'], font=FONT_UI_S).pack(side='left')
        tk.Button(log_hdr, text='Clear log', fg=THEME['text_lo'],
                  bg=THEME['bg_deep'], activeforeground=THEME['text_hi'],
                  activebackground=THEME['bg_deep'], relief='flat',
                  font=FONT_UI_S, bd=0,
                  command=lambda: self._log_text.configure(state='normal') or
                  self._log_text.delete('1.0', 'end') or
                  self._log_text.configure(state='disabled')).pack(side='right')

        log_frame = tk.Frame(parent, bg=THEME['bg_deep'])
        log_frame.pack(fill='x', padx=12, pady=(0, 8))

        self._log_text = tk.Text(log_frame, height=6,
                                  bg=THEME['bg_deep'], fg=THEME['text_mid'],
                                  insertbackground=THEME['accent'],
                                  relief='flat', font=FONT_MONO_S,
                                  state='disabled', wrap='word',
                                  highlightthickness=0)
        log_vsb = ttk.Scrollbar(log_frame, orient='vertical',
                                  command=self._log_text.yview)
        self._log_text.configure(yscrollcommand=log_vsb.set)
        log_vsb.pack(side='right', fill='y')
        self._log_text.pack(fill='x')

        # Tag colours in log
        self._log_text.tag_config('FOUND', foreground=THEME['warning'])
        self._log_text.tag_config('INFO',  foreground=THEME['text_mid'])
        self._log_text.tag_config('WARN',  foreground=THEME['warning'])
        self._log_text.tag_config('ERROR', foreground=THEME['danger'])

        # Detail strip at very bottom
        self._detail_var = tk.StringVar(value='Double-click a result to open in browser  ·  Press Export to save results')
        tk.Label(parent, textvariable=self._detail_var,
                 fg=THEME['text_lo'], bg=THEME['bg_deep'],
                 font=FONT_UI_S, anchor='w').pack(fill='x', padx=14, pady=(0, 6))

    def _section_label(self, parent, text):
        f = tk.Frame(parent, bg=THEME['bg_panel'])
        f.pack(fill='x', padx=12, pady=(14, 4))
        tk.Frame(f, bg=THEME['border'], height=1).pack(fill='x', pady=(0, 5))
        tk.Label(f, text=text, fg=THEME['accent'], bg=THEME['bg_panel'],
                 font=('Consolas', 9, 'bold')).pack(anchor='w')

    def _apply_ttk_style(self):
        style = ttk.Style(self.root)
        style.theme_use('clam')

        style.configure('Dark.Treeview',
                        background=THEME['bg_row'],
                        foreground=THEME['text_hi'],
                        fieldbackground=THEME['bg_row'],
                        borderwidth=0,
                        rowheight=26,
                        font=FONT_MONO_S)
        style.configure('Dark.Treeview.Heading',
                        background=THEME['bg_panel'],
                        foreground=THEME['text_mid'],
                        borderwidth=0,
                        font=FONT_UI_S)
        style.map('Dark.Treeview',
                  background=[('selected', THEME['bg_hover'])],
                  foreground=[('selected', THEME['accent'])])
        style.map('Dark.Treeview.Heading',
                  background=[('active', THEME['bg_hover'])])

        style.configure('Accent.Horizontal.TScale',
                        background=THEME['bg_panel'],
                        troughcolor=THEME['bg_deep'],
                        slidercolor=THEME['accent'])

        style.configure('Vertical.TScrollbar',
                        background=THEME['bg_panel'],
                        troughcolor=THEME['bg_deep'],
                        borderwidth=0,
                        arrowcolor=THEME['text_lo'])
        style.configure('Horizontal.TScrollbar',
                        background=THEME['bg_panel'],
                        troughcolor=THEME['bg_deep'],
                        borderwidth=0,
                        arrowcolor=THEME['text_lo'])

    # ── Scan control ──────────────────────────────────────────────────────

    def _start_scan(self):
        url = self._url_var.get().strip()
        if not url or url == 'https://':
            messagebox.showwarning('Missing URL', 'Enter a target URL first.')
            return

        if self._finder and self._finder.is_running():
            messagebox.showinfo('Running', 'A scan is already in progress.')
            return

        self._clear(keep_url=True)
        self._set_status('running', f'Scanning {url}')
        self._start_time = time.time()
        self._tick_timer()

        self._finder = DirectoryListingFinder(
            base_url=url,
            max_workers=self._workers_var.get(),
            timeout=self._timeout_var.get(),
            max_depth=self._depth_var.get(),
            max_urls=self._maxurl_var.get(),
            on_result=self._on_result,
            on_progress=self._on_progress,
            on_log=self._on_log,
        )
        self._finder.start()
        self._poll_done()

    def _stop_scan(self):
        if self._finder:
            self._finder.stop()
            self._set_status('done', 'Stopped by user')

    def _clear(self, keep_url=False):
        if not keep_url:
            self._url_var.set('https://')
        self._results.clear()
        self._result_ids.clear()
        self._row_tags.clear()
        for iid in self._tree.get_children():
            self._tree.delete(iid)
        for card in (self._stat_scanned, self._stat_queued,
                     self._stat_found, self._stat_errors):
            card.set('0')
        self._prog_fill.place_configure(relwidth=0)
        self._prog_label.set('')
        self._set_status('idle', 'Ready')
        self._time_var.set('00:00')
        self._detail_var.set('Double-click a result to open in browser  ·  Press Export to save results')

    # ── Callbacks ─────────────────────────────────────────────────────────

    def _on_result(self, result: DirectoryListingResult):
        """Called from background thread — schedule GUI update."""
        self.root.after(0, self._add_result, result)

    def _add_result(self, result: DirectoryListingResult):
        if result.url in self._result_ids:
            return
        self._result_ids.add(result.url)
        self._results.append(result)

        tag = 'even' if len(self._results) % 2 == 0 else 'odd'
        status_color = (THEME['success'] if result.status == 200 else
                        THEME['warning'] if result.status in (301, 302, 403) else
                        THEME['danger'])

        iid = self._tree.insert(
            '', 'end', tags=(tag,),
            values=(
                result.url,
                result.status,
                result.server_type,
                result.file_count,
                result.title[:60] if result.title else '—',
                result.discovered_at[11:19],  # time only
            )
        )
        self._row_tags[iid] = result
        self._tree.tag_configure('even', background=THEME['bg_row'])
        self._tree.tag_configure('odd',  background=THEME['bg_row_alt'])
        self._tree.see(iid)

        self._stat_found.set(len(self._results))
        self._detail_var.set(f'Latest: {result.url}  ·  {result.file_count} items exposed')

    def _on_progress(self, scanned: int, queued: int, found: int):
        self.root.after(0, self._update_progress, scanned, queued, found)

    def _update_progress(self, scanned: int, queued: int, found: int):
        self._stat_scanned.set(scanned)
        self._stat_queued.set(queued)
        total = scanned + queued
        frac = scanned / total if total > 0 else 0
        self._prog_fill.place_configure(relwidth=min(frac, 1.0))
        self._prog_label.set(
            f'{scanned:,} URLs scanned  ·  {queued:,} in queue  ·  {found} findings'
        )
        if self._finder:
            errs = self._finder.stats.get('errors', 0)
            self._stat_errors.set(errs)

    def _on_log(self, level: str, msg: str):
        self.root.after(0, self._append_log, level, msg)

    def _append_log(self, level: str, msg: str):
        ts = datetime.now().strftime('%H:%M:%S')
        self._log_text.configure(state='normal')
        self._log_text.insert('end', f'[{ts}] [{level}] {msg}\n', level)
        self._log_text.see('end')
        self._log_text.configure(state='disabled')

    def _poll_done(self):
        if self._finder and not self._finder.is_running():
            found = len(self._results)
            self._set_status('done', f'Complete — {found} directory listings found')
            return
        self.root.after(500, self._poll_done)

    # ── Interactions ──────────────────────────────────────────────────────

    def _on_double_click(self, _=None):
        sel = self._tree.selection()
        if not sel:
            return
        result = self._row_tags.get(sel[0])
        if result:
            webbrowser.open(result.url)

    def _on_select(self, _=None):
        sel = self._tree.selection()
        if not sel:
            return
        result = self._row_tags.get(sel[0])
        if result:
            self._detail_var.set(
                f'URL: {result.url}   ·   Server: {result.server or "unknown"}   '
                f'·   {result.file_count} items   ·   Sig: {result.signature}'
            )

    def _sort_by(self, col: str):
        data = [(self._tree.set(iid, col), iid)
                for iid in self._tree.get_children()]
        data.sort(reverse=False)
        for i, (_, iid) in enumerate(data):
            self._tree.move(iid, '', i)

    def _export(self, fmt: str):
        if not self._results:
            messagebox.showinfo('No results', 'Run a scan first.')
            return
        ext = {'txt': '.txt', 'csv': '.csv', 'json': '.json'}[fmt]
        path = filedialog.asksaveasfilename(
            defaultextension=ext,
            filetypes=[(fmt.upper(), f'*{ext}'), ('All files', '*.*')],
            initialfile=f'directory_listings_{datetime.now().strftime("%Y%m%d_%H%M%S")}{ext}',
        )
        if not path:
            return
        try:
            if fmt == 'txt':
                DirectoryListingExporter.export_txt(self._results, path)
            elif fmt == 'csv':
                DirectoryListingExporter.export_csv(self._results, path)
            else:
                DirectoryListingExporter.export_json(self._results, path)
            self._append_log('INFO', f'Exported {fmt.upper()} → {path}')
            messagebox.showinfo('Exported', f'Results saved to:\n{path}')
        except Exception as e:
            messagebox.showerror('Export failed', str(e))

    # ── Helpers ───────────────────────────────────────────────────────────

    def _set_status(self, state: str, msg: str):
        self._dot.set_state(state)
        self._status_var.set(msg)

    def _tick_timer(self):
        if not hasattr(self, '_start_time'):
            return
        if self._finder and not self._finder.is_running() and self._finder.stats.get('end_time'):
            return
        elapsed = int(time.time() - self._start_time)
        m, s = divmod(elapsed, 60)
        self._time_var.set(f'{m:02d}:{s:02d}')
        self.root.after(1000, self._tick_timer)


# ─────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────
def main():
    root = tk.Tk()
    root.configure(bg=THEME['bg_deep'])
    try:
        root.tk.call('tk', 'scaling', 1.1)
    except Exception:
        pass

    app = DirectoryFinderApp(root)

    # Center window
    root.update_idletasks()
    w, h = root.winfo_width(), root.winfo_height()
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f'{w}x{h}+{(sw - w)//2}+{(sh - h)//2}')

    root.mainloop()


if __name__ == '__main__':
    main()
