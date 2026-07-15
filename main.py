#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Website Comprehensive Extractor - Main Engine v3.0
==============================================
Main engine that coordinates all extraction modules
with optimized performance and proper error handling.
"""

import sys
import os
import json
import time
import logging
import warnings
from urllib.parse import urlparse, urljoin
from typing import Dict, List, Any
from concurrent.futures import ThreadPoolExecutor, as_completed

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

from core_modules import (
    SessionManager, DomainAnalyzer, HTMLParser,
    EndpointDiscovery, TechnologyDetector,
    RobotsParser, SitemapParser, HeaderAnalyzer
)
from js_extractor import JSFileExtractor, AssetExtractor
from advanced_scanner import (
    WordPressScanner, ParameterDiscoverer,
    DirectoryScanner, LoginAnalyzer, SecurityAnalyzer
)
from report_builder import ReportBuilder
from directory_finder import DirectoryListingFinder, DirectoryListingExporter

logger = logging.getLogger('MainEngine')


class WebsiteExtractor:
    """Main website extraction engine - optimized."""
    
    def __init__(self, url: str, output_dir: str = '', verbose: bool = True):
        self.url = self._normalize_url(url)
        self.output_dir = output_dir or os.path.join(os.getcwd(), 'results')
        self.verbose = verbose
        self.session = SessionManager(timeout=15, retries=2)
        self.domain_analyzer = DomainAnalyzer(self.url)
        self.results = {}
        self.js_files_dir = os.path.join(self.output_dir, 'js_files')
        os.makedirs(self.js_files_dir, exist_ok=True)
    
    def _normalize_url(self, url: str) -> str:
        url = url.strip()
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        return url
    
    def _log(self, message: str):
        if self.verbose:
            print(f"  [*] {message}", flush=True)
    
    def _safe_get(self, session: SessionManager, url: str, timeout: int = 8, **kwargs) -> Any:
        """Safe GET with error handling, returns None on failure."""
        try:
            return session.get(url, timeout=timeout, allow_redirects=False, **kwargs)
        except Exception:
            return None
    
    def run_full_extraction(self, options: Dict[str, bool] = None) -> Dict[str, Any]:
        """Run full website extraction with configurable options."""
        if options is None:
            options = {}
        
        defaults = {
            'html_parse': True,
            'js_extract': True,
            'admin_scan': True,
            'login_scan': True,
            'wordpress_scan': True,
            'directory_scan': True,
            'parameter_discover': True,
            'robots_parse': True,
            'sitemap_parse': True,
            'security_analysis': True,
            'asset_extract': True,
            'technology_detect': True,
            'shell_scan': True,
            'quick_mode': False,
        }
        for k, v in defaults.items():
            options.setdefault(k, v)
        
        self._log(f"Starting full extraction for: {self.url}")
        self._log(f"Domain: {self.domain_analyzer.get_registered_domain()}")
        
        # Step 1: Fetch main page
        self._log("Fetching main page...")
        main_resp = self.session.get(self.url)
        if not main_resp:
            self._log("Failed to fetch main page. Trying HTTP...")
            http_url = self.url.replace('https://', 'http://')
            main_resp = self.session.get(http_url)
            if main_resp:
                self.url = http_url
                self.domain_analyzer = DomainAnalyzer(self.url)
        
        if not main_resp or main_resp.status_code not in [200, 301, 302]:
            self._log(f"Error: Could not access website. Status: {main_resp.status_code if main_resp else 'N/A'}")
            return {'error': 'Could not access website'}
        
        self.results['http_response'] = {
            'status_code': main_resp.status_code,
            'server': main_resp.headers.get('Server', main_resp.headers.get('server', 'N/A')),
            'content_type': main_resp.headers.get('Content-Type', ''),
            'content_length': len(main_resp.content),
            'encoding': main_resp.encoding,
        }
        
        # Step 2: Technology Detection
        if options.get('technology_detect'):
            self._log("Detecting technologies...")
            self.results['technologies'] = TechnologyDetector.detect(
                main_resp.text, dict(main_resp.headers), []
            )
        
        # Step 3: HTML Parsing
        if options.get('html_parse'):
            self._log("Parsing HTML content...")
            page_info = HTMLParser.parse_html(main_resp.text, self.url)
            self.results['page_info'] = page_info
            self.results['comments'] = page_info.get('comments', [])
            self.results['forms'] = page_info.get('forms', [])
            self.results['tables'] = page_info.get('tables', [])
            self.results['hidden_inputs'] = page_info.get('hidden_inputs', [])
            self.results['iframes'] = page_info.get('iframes', [])
            self.results['og_tags'] = page_info.get('og_tags', {})
            self.results['headers_list'] = page_info.get('headers', [])
        
        # Step 4: Header Analysis
        if options.get('header_analysis', True):
            self._log("Analyzing HTTP headers...")
            self.results['all_headers'] = HeaderAnalyzer.analyze(dict(main_resp.headers))
        
        # Step 5: JavaScript Extraction
        if options.get('js_extract'):
            self._log("Extracting JavaScript files...")
            js_extractor = JSFileExtractor(self.session)
            js_files = js_extractor.extract_all_js(main_resp.text, self.url)
            js_analysis = js_extractor.extract_from_all_js_files(js_files, self.js_files_dir)
            self.results['js_files'] = js_analysis
            self.results['js_endpoints'] = js_analysis
        
        # Step 6: Asset Extraction
        if options.get('asset_extract'):
            self._log("Extracting assets (CSS, images, fonts)...")
            asset_extractor = AssetExtractor(self.session)
            self.results['assets'] = asset_extractor.extract_assets(main_resp.text, self.url)
        
        # Step 7: Login Form Analysis (lightweight - from HTML only)
        if options.get('login_scan'):
            self._log("Analyzing login forms...")
            self.results['login_forms'] = LoginAnalyzer.find_login_forms(
                main_resp.text, self.url
            )
        
        # Step 8: WordPress Scan (only if WP detected)
        if options.get('wordpress_scan'):
            tech = self.results.get('technologies', {})
            if tech.get('cms') == 'WordPress':
                self._log("Scanning WordPress installation...")
                wp_scanner = WordPressScanner(self.session)
                self.results['wordpress'] = wp_scanner.scan_wordpress(self.url)
            else:
                self._log("Not a WordPress site, skipping deep WP scan.")
                self.results['wordpress'] = {
                    'is_wordpress': False,
                    'version': '',
                    'plugins': [],
                    'themes': [],
                    'endpoints': [],
                    'security_issues': [],
                    'rest_api': {},
                }
        
        # Step 9: Parameter Discovery
        if options.get('parameter_discover'):
            self._log("Discovering URL parameters...")
            self.results['parameters'] = ParameterDiscoverer.extract_parameters(
                main_resp.text, self.url
            )
        
        # Step 10: Directory Scan (only in full mode)
        if options.get('directory_scan') and not options.get('quick_mode'):
            self._log("Scanning directories (may take a while)...")
            dir_scanner = DirectoryScanner(self.session)
            self.results['directories'] = dir_scanner.scan_directories(
                self.url, max_workers=15, timeout=8
            )
        else:
            self.results['directories'] = []
        
        # Step 11: Admin Panel Scan (lightweight - key paths only)
        if options.get('admin_scan'):
            self._log("Scanning admin panels...")
            admin_results = []
            key_paths = [
                'admin', 'wp-admin', 'wp-login.php', 'login', 'signin',
                'dashboard', 'administrator', 'panel', 'cpanel',
                'admin/login', 'admin/dashboard', 'console',
                'auth', 'user/login', 'manager', 'backend',
                'administrator/login', 'controlpanel', 'cms',
            ]
            for path in key_paths:
                result = EndpointDiscovery.check_path(self.session, self.url, path)
                if result['found']:
                    result['type'] = 'admin_panel' if 'admin' in path.lower() else 'login_or_dashboard'
                    admin_results.append(result)
            self.results['admin_panels'] = admin_results
        
        # Step 12: Shell Scan (lightweight)
        if options.get('shell_scan'):
            self._log("Scanning for potential shells...")
            self.results['shell_scan'] = EndpointDiscovery.scan_shells(
                self.session, self.url
            )
        
        # Step 13: Upload Directory Scan
        self._log("Scanning upload directories...")
        self.results['upload_dirs'] = EndpointDiscovery.scan_uploads(
            self.session, self.url
        )
        
        # Step 14: API Endpoints Scan
        self._log("Scanning API endpoints...")
        self.results['api_endpoints'] = EndpointDiscovery.scan_api_endpoints(
            self.session, self.url
        )
        
        # Step 15: Config Files Scan
        self._log("Scanning configuration files...")
        self.results['config_files'] = EndpointDiscovery.scan_config_files(
            self.session, self.url
        )
        
        # Step 16: Robots.txt
        if options.get('robots_parse'):
            self._log("Parsing robots.txt...")
            self.results['robots'] = RobotsParser.parse(self.session, self.url)
        
        # Step 17: Sitemap
        if options.get('sitemap_parse'):
            self._log("Parsing sitemap.xml...")
            self.results['sitemap'] = SitemapParser.parse(self.session, self.url)
        
        # Step 18: Security Analysis
        if options.get('security_analysis'):
            self._log("Performing security analysis...")
            self.results['security'] = SecurityAnalyzer.analyze_security(
                dict(main_resp.headers), main_resp.text, self.url
            )
        
        # Step 19: Directory Listing Finder
        if options.get('directory_listing_scan', True):
            self._log("Scanning for open directory listings...")
            dl_results = []
            dl_event = __import__('threading').Event()

            def _on_dl_result(r):
                dl_results.append(r)

            def _on_dl_done(*_):
                pass

            finder = DirectoryListingFinder(
                base_url=self.url,
                max_workers=10,
                timeout=8,
                max_depth=4 if options.get('quick_mode') else 6,
                max_urls=500 if options.get('quick_mode') else 1500,
                on_result=_on_dl_result,
                on_progress=_on_dl_done,
                on_log=lambda lvl, msg: self._log(f'[DirList/{lvl}] {msg}')
                    if lvl in ('FOUND', 'ERROR') else None,
            )
            finder.start()
            finder._scan_thread.join(timeout=60 if options.get('quick_mode') else 180)
            if finder.is_running():
                finder.stop()

            self.results['directory_listings'] = [r.to_dict() for r in dl_results]
            self._log(f"Directory listing scan complete — {len(dl_results)} found.")
        else:
            self.results['directory_listings'] = []

        # URL Info
        self.results['url_info'] = {
            'url': self.url,
            'base_url': self.domain_analyzer.base_url,
            'domain': self.domain_analyzer.get_registered_domain(),
            'subdomain': self.domain_analyzer.subdomain,
            'full_domain': self.domain_analyzer.get_full_domain(),
            'scheme': self.domain_analyzer.get_scheme(),
            'port': self.domain_analyzer.get_port(),
            'path': self.domain_analyzer.get_path(),
        }

        self._log("Extraction complete!")
        return self.results
    
    def save_results(self, output_path: str = '') -> Dict[str, str]:
        """Save results to files."""
        output_path = output_path or os.path.join(
            self.output_dir,
            f"report_{self.domain_analyzer.get_registered_domain()}"
        )
        
        builder = ReportBuilder(output_path)
        for key, value in self.results.items():
            builder.add_section(key, value)
        
        return builder.save_both_reports()
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a quick summary of findings."""
        summary = {
            'url': self.url,
            'domain': self.domain_analyzer.get_registered_domain(),
            'title': self.results.get('page_info', {}).get('title', 'N/A'),
            'technologies': self.results.get('technologies', {}).get('technologies', []),
            'cms': self.results.get('technologies', {}).get('cms', 'N/A'),
            'total_links': len(self.results.get('page_info', {}).get('links', [])),
            'total_js_files': self.results.get('js_files', {}).get('total_files', 0),
            'total_endpoints': len(self.results.get('js_endpoints', {}).get('all_endpoints', [])),
            'admin_panels_found': len(self.results.get('admin_panels', [])),
            'login_forms_found': len(self.results.get('login_forms', {}).get('login_forms', [])),
            'is_wordpress': self.results.get('wordpress', {}).get('is_wordpress', False),
            'wp_plugins': len(self.results.get('wordpress', {}).get('plugins', [])),
            'wp_themes': len(self.results.get('wordpress', {}).get('themes', [])),
            'security_score': self.results.get('security', {}).get('security_score', 0),
            'security_issues': len(self.results.get('security', {}).get('issues', [])),
            'total_parameters': self.results.get('parameters', {}).get('total_params', 0),
            'directories_found': len([d for d in self.results.get('directories', []) if d.get('found')]),
            'shells_found': len([s for s in self.results.get('shell_scan', []) if s.get('found')]),
            'api_endpoints_found': len([e for e in self.results.get('api_endpoints', []) if e.get('found')]),
        }
        return summary


def cli_interface():
    """Command-line interface."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Website Comprehensive Extractor - Extract everything from any website',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument('--url', '-u', required=True, help='Target website URL')
    parser.add_argument('--output', '-o', default='', help='Output directory')
    parser.add_argument('--quick', '-q', action='store_true', help='Quick scan (skip directories)')
    parser.add_argument('--verbose', '-v', action='store_true', default=True)
    
    # Toggle options
    toggle_options = [
        ('no-html-parse', 'html_parse'),
        ('no-js-extract', 'js_extract'),
        ('no-admin-scan', 'admin_scan'),
        ('no-login-scan', 'login_scan'),
        ('no-wordpress-scan', 'wordpress_scan'),
        ('no-directory-scan', 'directory_scan'),
        ('no-parameter', 'parameter_discover'),
        ('no-robots', 'robots_parse'),
        ('no-sitemap', 'sitemap_parse'),
        ('no-security', 'security_analysis'),
        ('no-assets', 'asset_extract'),
        ('no-tech', 'technology_detect'),
        ('no-shell-scan', 'shell_scan'),
    ]
    
    for flag, key in toggle_options:
        parser.add_argument(f'--{flag}', action='store_true', help=f'Skip {key}')
    
    args = parser.parse_args()
    
    options = {
        'html_parse': not args.no_html_parse,
        'js_extract': not args.no_js_extract,
        'admin_scan': not args.no_admin_scan,
        'login_scan': not args.no_login_scan,
        'wordpress_scan': not args.no_wordpress_scan,
        'directory_scan': not args.no_directory_scan and not args.quick,
        'parameter_discover': not args.no_parameter,
        'robots_parse': not args.no_robots,
        'sitemap_parse': not args.no_sitemap,
        'security_analysis': not args.no_security,
        'asset_extract': not args.no_assets,
        'technology_detect': not args.no_tech,
        'shell_scan': not args.no_shell_scan,
        'quick_mode': args.quick,
    }
    
    print("=" * 70)
    print("  WEBSITE COMPREHENSIVE EXTRACTOR v3.0")
    print("=" * 70)
    print(f"  Target: {args.url}")
    print(f"  Quick mode: {args.quick}")
    print("=" * 70)
    
    extractor = WebsiteExtractor(args.url, args.output, args.verbose)
    results = extractor.run_full_extraction(options)
    
    summary = extractor.get_summary()
    print("\n" + "=" * 70)
    print("  EXTRACTION SUMMARY")
    print("=" * 70)
    for key, value in summary.items():
        print(f"  {key:25s}: {value}")
    print("=" * 70)
    
    paths = extractor.save_results()
    print(f"\n  Reports saved:")
    print(f"  Text: {paths['text']}")
    print(f"  JSON: {paths['json']}")


def gui_interface():
    """
    ReconSuite Pro — CustomTkinter edition.

    Visual layer only: built from theme.py / constants.py / styles.py /
    widgets.py. All scanning, extraction, threading, and export logic below
    is identical in behavior to the previous Tkinter/ttk version — every
    callback, option key, and result-dict field access is unchanged.
    """
    try:
        import customtkinter as ctk
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
        import threading as _th
        import webbrowser as _wb
        import datetime as _dt
    except ImportError as _imp_err:
        print("CustomTkinter not available. Install with:")
        print("  pip install customtkinter --break-system-packages")
        print(f"Details: {_imp_err}")
        print("Use CLI mode instead: python main.py --url https://example.com")
        return

    from theme import Colors, Fonts, Spacing, Radius, Dimensions, Animation, apply_theme
    from constants import (
        APP_NAME, APP_VERSION, WINDOW_SIZE, WINDOW_MIN, ICONS,
        NAV_SECTIONS, MODULE_DEFS, TIMELINE_STEPS, DASHBOARD_STATS,
        ADV_MODULE_DEFS,
    )
    from styles import status_color, timeline_state_style, animate_counter
    from widgets import (
        PrimaryButton, SecondaryButton, DangerButton, SuccessButton,
        IconButton, ModernCard, StatCard, SectionHeader, StatusBadge,
        SearchBox, ProgressWidget, SidebarItem,
    )

    apply_theme()

    # ═══════════════════════════════════════════════════════════════════════
    # ROOT WINDOW
    # ═══════════════════════════════════════════════════════════════════════
    root = ctk.CTk()
    root.title(f"{APP_NAME}")
    root.geometry(WINDOW_SIZE)
    root.minsize(*WINDOW_MIN)
    root.configure(fg_color=Colors.BG)

    # ttk style for the one widget CTk has no native equivalent for: Treeview
    # (used for the Directory Listings results table). Restyled to match
    # the CustomTkinter dark theme so it blends in visually.
    _tksty = ttk.Style(root)
    try:
        _tksty.theme_use("clam")
    except Exception:
        pass
    for sb in ("Vertical.TScrollbar", "Horizontal.TScrollbar"):
        _tksty.configure(sb, background=Colors.CARD_ALT, troughcolor=Colors.SIDEBAR,
                          borderwidth=0, arrowsize=0, width=8, relief="flat")
        _tksty.map(sb, background=[("active", Colors.BORDER)])
    _tksty.configure("R.Treeview",
        background=Colors.CARD, foreground=Colors.TEXT_SEC,
        fieldbackground=Colors.CARD, borderwidth=0,
        rowheight=32, font=Fonts.MONO)
    _tksty.configure("R.Treeview.Heading",
        background=Colors.SIDEBAR, foreground=Colors.TEXT_MUTED,
        borderwidth=0, relief="flat", font=Fonts.SMALL_BOLD, padding=(10, 8))
    _tksty.map("R.Treeview",
        background=[("selected", Colors.ACTIVE)],
        foreground=[("selected", Colors.TEXT)])
    _tksty.map("R.Treeview.Heading", background=[("active", Colors.HOVER)])

    # ═══════════════════════════════════════════════════════════════════════
    # APPLICATION STATE  — identical variables/semantics to the prior UI
    # ═══════════════════════════════════════════════════════════════════════
    _running    = [False]
    _start_ts   = [0.0]
    _ext_ref    = [None]
    _dl_results = []
    _dl_map     = {}
    _active_tab = tk.StringVar(value="dashboard")

    stat_v = {k: tk.StringVar(value="—") for k in
              ["links", "js", "ep", "params", "adm", "dl", "api", "score"]}
    _stat_cards: dict = {}   # populated as pages are built — key -> StatCard

    url_v    = tk.StringVar(value="")
    status_v = tk.StringVar(value="Ready to scan")
    clock_v  = tk.StringVar(value="00:00")
    quick_v  = tk.BooleanVar(value=False)

    scan_opts = {}
    for key, default, label, desc in MODULE_DEFS:
        scan_opts[key] = tk.BooleanVar(value=default)

    adv_scan_opts = {}
    for key, default, label, desc in ADV_MODULE_DEFS:
        adv_scan_opts[key] = tk.BooleanVar(value=default)

    # ═══════════════════════════════════════════════════════════════════════
    # TITLE BAR / HEADER
    # ═══════════════════════════════════════════════════════════════════════
    tbar = ctk.CTkFrame(root, fg_color=Colors.SIDEBAR, height=56, corner_radius=0)
    tbar.pack(fill="x", side="top")
    tbar.pack_propagate(False)

    logo_f = ctk.CTkFrame(tbar, fg_color="transparent")
    logo_f.pack(side="left", padx=(Spacing.LG, 0))
    ctk.CTkLabel(logo_f, text=ICONS["logo"], text_color=Colors.ACCENT,
                 font=("Inter", 18, "bold"), fg_color="transparent").pack(side="left", padx=(0, 6))
    ctk.CTkLabel(logo_f, text="ReconSuite", text_color=Colors.TEXT,
                 font=Fonts.SUBSECTION, fg_color="transparent").pack(side="left")
    ctk.CTkLabel(logo_f, text=" Pro", text_color=Colors.ACCENT,
                 font=Fonts.SMALL_BOLD, fg_color="transparent").pack(side="left", pady=(2, 0))

    # Live status badge (center)
    status_badge = StatusBadge(tbar, initial_text="Ready to scan")
    status_badge.pack(side="left", padx=(Spacing.XXL, 0))
    # Keep the badge's text mirrored from status_v via trace
    status_v.trace_add("write", lambda *_: status_badge.set_state(
        _phase_holder[0], status_v.get()))
    _phase_holder = ["idle"]

    # Right-side header metrics: elapsed / threads / memory
    metrics_f = ctk.CTkFrame(tbar, fg_color="transparent")
    metrics_f.pack(side="right", padx=Spacing.LG)

    thread_v = tk.StringVar(value="0")
    mem_v    = tk.StringVar(value="—")

    def _metric(icon, var):
        f = ctk.CTkFrame(metrics_f, fg_color="transparent")
        f.pack(side="right", padx=(Spacing.LG, 0))
        ctk.CTkLabel(f, text=icon, text_color=Colors.TEXT_MUTED,
                     font=Fonts.SMALL, fg_color="transparent").pack(side="left", padx=(0, 4))
        ctk.CTkLabel(f, textvariable=var, text_color=Colors.TEXT_SEC,
                     font=Fonts.MONO, fg_color="transparent").pack(side="left")

    _metric(ICONS["clock"],  clock_v)
    _metric(ICONS["thread"], thread_v)
    _metric(ICONS["memory"], mem_v)

    ctk.CTkFrame(root, fg_color=Colors.BORDER, height=1, corner_radius=0).pack(fill="x")

    # ═══════════════════════════════════════════════════════════════════════
    # BODY — Sidebar | Content
    # ═══════════════════════════════════════════════════════════════════════
    body = ctk.CTkFrame(root, fg_color=Colors.BG, corner_radius=0)
    body.pack(fill="both", expand=True)

    # ── Sidebar ────────────────────────────────────────────────────────────
    sidebar = ctk.CTkFrame(body, fg_color=Colors.SIDEBAR, width=Dimensions.SIDEBAR_WIDTH,
                            corner_radius=0)
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)

    ctk.CTkFrame(body, fg_color=Colors.BORDER, width=1, corner_radius=0).pack(
        side="left", fill="y")

    _nav_updaters = []   # list[Callable[[], None]] — refresh active state

    def _sb_section(txt):
        f = ctk.CTkFrame(sidebar, fg_color="transparent")
        f.pack(fill="x", padx=Spacing.LG, pady=(Spacing.LG, Spacing.XS))
        ctk.CTkLabel(f, text=txt, text_color=Colors.TEXT_MUTED,
                     font=Fonts.TINY_BOLD, fg_color="transparent").pack(anchor="w")

    def _nav_item(icon_key, label, tab_key, badge_key=None):
        def _activate():
            _active_tab.set(tab_key)
            _update_nav()
        item = SidebarItem(
            sidebar, icon=ICONS[icon_key], label=label,
            on_click=_activate,
            badge_var=stat_v.get(badge_key) if badge_key else None,
        )
        item.pack(fill="x", padx=Spacing.SM, pady=1)

        def _refresh():
            item.set_active(_active_tab.get() == tab_key)
        _nav_updaters.append(_refresh)
        return item

    for section_title, items in NAV_SECTIONS:
        _sb_section(section_title)
        for icon_key, label, page_key, badge_key in items:
            _nav_item(icon_key, label, page_key, badge_key)

    # Sidebar footer
    ctk.CTkFrame(sidebar, fg_color="transparent").pack(fill="both", expand=True)
    ctk.CTkFrame(sidebar, fg_color=Colors.BORDER, height=1, corner_radius=0).pack(
        fill="x", padx=Spacing.LG)
    ctk.CTkLabel(sidebar, text=f"{APP_NAME}  ·  {APP_VERSION}",
                 text_color=Colors.TEXT_DIS, font=Fonts.TINY,
                 fg_color="transparent").pack(anchor="w", padx=Spacing.LG, pady=Spacing.MD)

    # ── Content area — manual page switcher (CTkFrame stack) ──────────────
    # Sidebar remains the single navigation surface; pages are plain
    # CTkFrames raised/lowered via .tkraise(), avoiding a second/duplicate
    # tab strip that CTkTabview would otherwise render.
    content = ctk.CTkFrame(body, fg_color=Colors.BG, corner_radius=0)
    content.pack(side="left", fill="both", expand=True)
    content.grid_rowconfigure(0, weight=1)
    content.grid_columnconfigure(0, weight=1)

    _pages: dict = {}

    def _make_page(key: str) -> ctk.CTkFrame:
        page = ctk.CTkFrame(content, fg_color=Colors.BG, corner_radius=0)
        page.grid(row=0, column=0, sticky="nsew")
        _pages[key] = page
        return page

    def _show_tab(key: str):
        page = _pages.get(key)
        if page is not None:
            page.tkraise()

    def _update_nav():
        for fn in _nav_updaters:
            fn()
        _show_tab(_active_tab.get())

    # ═══════════════════════════════════════════════════════════════════════
    # SHARED CONTENT HELPERS
    # ═══════════════════════════════════════════════════════════════════════
    def _page_header(page, icon_key, title, subtitle=""):
        hdr = SectionHeader(page, ICONS[icon_key], title, subtitle)
        hdr.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.XXL, 0))
        return hdr

    def _stat_row(page, defs):
        """defs: list of (icon_key, label, stat_key, color_attr)."""
        row = ctk.CTkFrame(page, fg_color="transparent")
        row.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.LG, 0))
        for i, (icon_key, label, stat_key, color_attr) in enumerate(defs):
            color = getattr(Colors, color_attr)
            card = StatCard(row, icon=ICONS[icon_key], title=label, color=color)
            card.grid(row=0, column=i, sticky="ew", padx=(0, Spacing.SM))
            row.grid_columnconfigure(i, weight=1)
            _stat_cards[stat_key] = card
        return row

    def _toolbar(page, left_items, right_items=None):
        """items: list of (icon, label, cmd, color_or_None)."""
        bar = ctk.CTkFrame(page, fg_color="transparent")
        bar.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.MD, 0))
        for icon, label, cmd, color in left_items:
            IconButton(bar, icon=icon, label=label, command=cmd,
                       color=color).pack(side="left", padx=(0, Spacing.XS))
        if right_items:
            rf = ctk.CTkFrame(bar, fg_color="transparent")
            rf.pack(side="right")
            for icon, label, cmd, color in right_items:
                IconButton(rf, icon=icon, label=label, command=cmd,
                           color=color).pack(side="left", padx=(Spacing.XS, 0))
        return bar

    def _text_area(page):
        """Scrollable mono textbox (CTkTextbox) inside a rounded card."""
        card = ModernCard(page)
        card.pack(fill="both", expand=True, padx=Spacing.XXL,
                  pady=(Spacing.SM, Spacing.XXL))
        txt = ctk.CTkTextbox(
            card, fg_color=Colors.CARD, text_color=Colors.TEXT_SEC,
            corner_radius=Radius.MD, border_width=0,
            font=Fonts.MONO, wrap="none",
            scrollbar_button_color=Colors.CARD_ALT,
            scrollbar_button_hover_color=Colors.HOVER,
        )
        txt.pack(fill="both", expand=True, padx=1, pady=1)
        txt.configure(state="disabled")

        # Color tags via the underlying tk.Text widget
        inner = txt._textbox
        inner.tag_config("pri",   foreground=Colors.TEXT)
        inner.tag_config("sec",   foreground=Colors.TEXT_SEC)
        inner.tag_config("ter",   foreground=Colors.TEXT_MUTED)
        inner.tag_config("cyan",  foreground=Colors.ACCENT)
        inner.tag_config("green", foreground=Colors.SUCCESS)
        inner.tag_config("amber", foreground=Colors.WARNING)
        inner.tag_config("red",   foreground=Colors.DANGER)
        inner.tag_config("blue",  foreground=Colors.INFO)
        inner.tag_config("purp",  foreground=Colors.PURPLE)
        inner.tag_config("sep",   foreground=Colors.BORDER)
        return txt

    def _append(txt, line, tag="sec"):
        txt.configure(state="normal")
        txt.insert("end", line + "\n", tag)
        txt.see("end")
        txt.configure(state="disabled")

    def _clear_txt(txt):
        txt.configure(state="normal")
        txt.delete("1.0", "end")
        txt.configure(state="disabled")

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE: DASHBOARD
    # ═══════════════════════════════════════════════════════════════════════
    pg_dash = _make_page("dashboard")
    _page_header(pg_dash, "home", "Dashboard", "Scan overview and live statistics")
    _stat_row(pg_dash, DASHBOARD_STATS)

    # Progress timeline
    tl_section = ctk.CTkFrame(pg_dash, fg_color="transparent")
    tl_section.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.XL, 0))
    ctk.CTkLabel(tl_section, text="SCAN PROGRESS", text_color=Colors.TEXT_MUTED,
                 font=Fonts.TINY_BOLD, fg_color="transparent").pack(
        anchor="w", pady=(0, Spacing.SM))

    tl_card = ModernCard(tl_section)
    tl_card.pack(fill="x")
    tl_inner = ctk.CTkFrame(tl_card, fg_color="transparent")
    tl_inner.pack(fill="x", padx=Spacing.XL, pady=Spacing.LG)

    _tl_labels = {}
    for i, (name, key) in enumerate(TIMELINE_STEPS):
        col = ctk.CTkFrame(tl_inner, fg_color="transparent")
        col.pack(side="left", expand=True, fill="x")
        glyph, color = timeline_state_style("pending")
        dot = ctk.CTkLabel(col, text=glyph, text_color=color,
                           font=("Inter", 13), fg_color="transparent")
        dot.pack()
        ctk.CTkLabel(col, text=name, text_color=Colors.TEXT_MUTED,
                     font=Fonts.TINY, fg_color="transparent").pack()
        _tl_labels[key] = dot
        if i < len(TIMELINE_STEPS) - 1:
            ctk.CTkLabel(tl_inner, text="── ", text_color=Colors.TEXT_DIS,
                         font=Fonts.SMALL, fg_color="transparent").pack(
                side="left", pady=6)

    # Dashboard-wide scan progress bar (phase / elapsed / percentage)
    prog_section = ctk.CTkFrame(pg_dash, fg_color="transparent")
    prog_section.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.LG, 0))
    dash_progress = ProgressWidget(prog_section)
    dash_progress.pack(fill="x")

    # Recent activity
    ctk.CTkFrame(pg_dash, fg_color=Colors.BORDER, height=1, corner_radius=0).pack(
        fill="x", padx=Spacing.XXL, pady=(Spacing.XL, 0))
    ctk.CTkLabel(pg_dash, text="RECENT ACTIVITY", text_color=Colors.TEXT_MUTED,
                 font=Fonts.TINY_BOLD, fg_color="transparent").pack(
        anchor="w", padx=Spacing.XXL, pady=(Spacing.MD, Spacing.XS))
    _dash_txt = _text_area(pg_dash)

    def _tl_mark(key, state):
        lbl = _tl_labels.get(key)
        if not lbl:
            return
        glyph, color = timeline_state_style(state)
        root.after(0, lambda: lbl.configure(text=glyph, text_color=color))

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE: TARGET & RUN
    # ═══════════════════════════════════════════════════════════════════════
    pg_scan = _make_page("scan")
    _page_header(pg_scan, "target", "Target & Run",
                 "Configure target URL and module selection")

    # URL card
    url_card = ModernCard(pg_scan)
    url_card.pack(fill="x", padx=Spacing.XXL, pady=(0, Spacing.LG))
    ctk.CTkLabel(url_card, text="Target URL", text_color=Colors.TEXT,
                 font=Fonts.BODY_BOLD, fg_color="transparent").pack(
        anchor="w", padx=Spacing.XL, pady=(Spacing.LG, Spacing.XS))

    url_row = ctk.CTkFrame(url_card, fg_color="transparent")
    url_row.pack(fill="x", padx=Spacing.XL, pady=(0, Spacing.SM))

    url_entry = ctk.CTkEntry(
        url_row, textvariable=url_v,
        placeholder_text="https://example.com",
        fg_color=Colors.ELEVATED, border_color=Colors.BORDER,
        border_width=1, corner_radius=Radius.MD,
        text_color=Colors.TEXT, font=Fonts.BODY,
        height=Dimensions.INPUT_HEIGHT,
    )
    url_entry.pack(side="left", fill="x", expand=True, padx=(0, Spacing.SM))

    scan_btn = PrimaryButton(url_row, "Start Scan", icon=ICONS["start"],
                              command=lambda: _cmds["start"](), width=150)
    scan_btn.pack(side="right")

    # Quick mode toggle (native CTkSwitch — matches "toggle switches" spec)
    qm_row = ctk.CTkFrame(url_card, fg_color="transparent")
    qm_row.pack(fill="x", padx=Spacing.XL, pady=(0, Spacing.LG))
    qm_switch = ctk.CTkSwitch(
        qm_row, text="Quick Mode — faster scan, reduced crawl depth",
        variable=quick_v, onvalue=True, offvalue=False,
        progress_color=Colors.ACCENT, button_color=Colors.TEXT,
        button_hover_color=Colors.TEXT_SEC,
        fg_color=Colors.BORDER, text_color=Colors.TEXT_SEC,
        font=Fonts.SMALL,
    )
    qm_switch.pack(side="left")

    # Module selection card
    mods_card = ModernCard(pg_scan)
    mods_card.pack(fill="x", padx=Spacing.XXL, pady=(0, Spacing.LG))
    ctk.CTkLabel(mods_card, text="Modules", text_color=Colors.TEXT,
                 font=Fonts.BODY_BOLD, fg_color="transparent").pack(
        anchor="w", padx=Spacing.XL, pady=(Spacing.LG, Spacing.XXS))
    ctk.CTkLabel(mods_card,
                 text="Select which reconnaissance modules to run during this scan",
                 text_color=Colors.TEXT_MUTED, font=Fonts.SMALL,
                 fg_color="transparent").pack(
        anchor="w", padx=Spacing.XL, pady=(0, Spacing.MD))

    mods_grid = ctk.CTkFrame(mods_card, fg_color="transparent")
    mods_grid.pack(fill="x", padx=Spacing.XL, pady=(0, Spacing.LG))

    COLS = 3
    for i, (key, default, label, desc) in enumerate(MODULE_DEFS):
        row_i, col_i = divmod(i, COLS)
        cell = ctk.CTkFrame(mods_grid, fg_color=Colors.CARD_ALT,
                            corner_radius=Radius.SM, border_width=1,
                            border_color=Colors.BORDER)
        cell.grid(row=row_i, column=col_i, sticky="ew",
                  padx=(0, Spacing.SM), pady=(0, Spacing.SM))
        mods_grid.grid_columnconfigure(col_i, weight=1)

        cb = ctk.CTkCheckBox(
            cell, text=label, variable=scan_opts[key],
            onvalue=True, offvalue=False,
            fg_color=Colors.ACCENT, hover_color=Colors.ACCENT_DIM,
            checkmark_color="#04141A", border_color=Colors.BORDER,
            text_color=Colors.TEXT, font=Fonts.SMALL_BOLD,
        )
        cb.pack(anchor="w", padx=Spacing.MD, pady=(Spacing.SM, Spacing.XXS))
        ctk.CTkLabel(cell, text=desc, text_color=Colors.TEXT_MUTED,
                     font=Fonts.TINY, fg_color="transparent",
                     anchor="w").pack(anchor="w", padx=Spacing.MD,
                                      pady=(0, Spacing.SM))

    # Advanced Analysis modules card (Phase 3)
    adv_mods_card = ModernCard(pg_scan)
    adv_mods_card.pack(fill="x", padx=Spacing.XXL, pady=(0, Spacing.LG))
    ctk.CTkLabel(adv_mods_card, text="Advanced Analysis Modules",
                 text_color=Colors.TEXT, font=Fonts.BODY_BOLD,
                 fg_color="transparent").pack(
        anchor="w", padx=Spacing.XL, pady=(Spacing.LG, Spacing.XXS))
    ctk.CTkLabel(adv_mods_card,
                 text="Included when you click \"Run Advanced Scan\" on the "
                      "Recon Modules page — each has its own dedicated "
                      "results page under PHASE 3 ANALYSIS in the sidebar",
                 text_color=Colors.TEXT_MUTED, font=Fonts.SMALL,
                 fg_color="transparent").pack(
        anchor="w", padx=Spacing.XL, pady=(0, Spacing.MD))

    adv_mods_grid = ctk.CTkFrame(adv_mods_card, fg_color="transparent")
    adv_mods_grid.pack(fill="x", padx=Spacing.XL, pady=(0, Spacing.LG))

    ADV_COLS = 3
    for i, (key, default, label, desc) in enumerate(ADV_MODULE_DEFS):
        row_i, col_i = divmod(i, ADV_COLS)
        cell = ctk.CTkFrame(adv_mods_grid, fg_color=Colors.CARD_ALT,
                            corner_radius=Radius.SM, border_width=1,
                            border_color=Colors.BORDER)
        cell.grid(row=row_i, column=col_i, sticky="ew",
                  padx=(0, Spacing.SM), pady=(0, Spacing.SM))
        adv_mods_grid.grid_columnconfigure(col_i, weight=1)

        cb = ctk.CTkCheckBox(
            cell, text=label, variable=adv_scan_opts[key],
            onvalue=True, offvalue=False,
            fg_color=Colors.ACCENT, hover_color=Colors.ACCENT_DIM,
            checkmark_color="#04141A", border_color=Colors.BORDER,
            text_color=Colors.TEXT, font=Fonts.SMALL_BOLD,
        )
        cb.pack(anchor="w", padx=Spacing.MD, pady=(Spacing.SM, Spacing.XXS))
        ctk.CTkLabel(cell, text=desc, text_color=Colors.TEXT_MUTED,
                     font=Fonts.TINY, fg_color="transparent",
                     anchor="w").pack(anchor="w", padx=Spacing.MD,
                                      pady=(0, Spacing.SM))

    # Action buttons
    act_card = ModernCard(pg_scan)
    act_card.pack(fill="x", padx=Spacing.XXL, pady=(0, Spacing.XXL))
    act_row = ctk.CTkFrame(act_card, fg_color="transparent")
    act_row.pack(padx=Spacing.XL, pady=Spacing.LG)

    PrimaryButton(act_row, "Start Extraction", icon=ICONS["start"],
                  command=lambda: _cmds["start"](), width=190).pack(
        side="left", padx=(0, Spacing.SM))
    DangerButton(act_row, "Stop", icon=ICONS["stop"],
                 command=lambda: _cmds["stop"](), width=120).pack(
        side="left", padx=(0, Spacing.SM))
    SecondaryButton(act_row, "Clear", icon=ICONS["clear"],
                    command=lambda: _cmds["clear"](), width=120).pack(side="left")

    # ═══════════════════════════════════════════════════════════════════════
    # RESULT PAGE FACTORY  (searchable textbox pages)
    # ═══════════════════════════════════════════════════════════════════════
    def _result_page(tab_key, icon_key, title, subtitle):
        page = _make_page(tab_key)
        _page_header(page, icon_key, title, subtitle)

        _lines: list = []
        count_v = tk.StringVar(value="No results")

        def _search_filter(q):
            txt.configure(state="normal")
            txt.delete("1.0", "end")
            q2 = q.lower()
            for line, tag in _lines:
                if not q2 or q2 in line.lower():
                    txt.insert("end", line + "\n", tag)
            txt.configure(state="disabled")

        def _copy_all():
            root.clipboard_clear()
            root.clipboard_append("\n".join(l for l, _ in _lines))

        def _export_txt():
            path = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text", "*.txt"), ("All", "*.*")],
                initialfile=f"{tab_key}.txt")
            if path:
                open(path, "w", encoding="utf-8").write(
                    "\n".join(l for l, _ in _lines))

        toolbar = ctk.CTkFrame(page, fg_color="transparent")
        toolbar.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.MD, 0))
        ctk.CTkLabel(toolbar, textvariable=count_v, text_color=Colors.TEXT_MUTED,
                     font=Fonts.SMALL, fg_color="transparent").pack(side="left")

        right_tb = ctk.CTkFrame(toolbar, fg_color="transparent")
        right_tb.pack(side="right")
        IconButton(right_tb, ICONS["copy"], "Copy all", _copy_all).pack(
            side="left", padx=(0, Spacing.XS))
        IconButton(right_tb, ICONS["export"], "Export", _export_txt).pack(side="left")

        search_wrap = ctk.CTkFrame(page, fg_color="transparent")
        search_wrap.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.SM, 0))
        SearchBox(search_wrap, _search_filter).pack(fill="x")

        txt = _text_area(page)

        def _add_line(line, tag="sec"):
            _lines.append((line, tag))
            _append(txt, line, tag)
            count_v.set(f"{len(_lines):,} items")

        def _reset():
            _lines.clear()
            _clear_txt(txt)
            count_v.set("No results")

        return page, _add_line, _reset

    pg_links, links_add, links_rst = _result_page(
        "links", "link", "Links", "All hyperlinks discovered on the target")
    pg_js,    js_add,    js_rst    = _result_page(
        "js", "js", "JS & Endpoints", "JavaScript files and extracted API endpoints")
    pg_prm,   prm_add,   prm_rst   = _result_page(
        "params", "param", "Parameters", "URL parameters, form inputs and hidden fields")
    pg_adm,   adm_add,   adm_rst   = _result_page(
        "admin", "admin", "Admin & Auth", "Admin panels, login forms and dashboards")
    pg_api,   api_add,   api_rst   = _result_page(
        "api", "api", "APIs", "API endpoints, robots.txt paths and sitemap URLs")
    pg_tech,  tech_add,  tech_rst  = _result_page(
        "tech", "tech", "Technologies", "Detected frameworks, CMSs and libraries")
    pg_wp,    wp_add,    wp_rst    = _result_page(
        "wp", "wp", "WordPress", "WordPress plugins, themes, versions and issues")
    pg_sec,   sec_add,   sec_rst   = _result_page(
        "security", "shield", "Security", "HTTP security headers, TLS and CSP analysis")
    pg_rpt,   rpt_add,   rpt_rst   = _result_page(
        "report", "report", "Full Report", "Complete raw text reconnaissance report")
    pg_log,   log_add,   log_rst   = _result_page(
        "log", "log", "Live Log", "Real-time scan activity stream")

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE: DIR LISTINGS  (Treeview table — CTk has no native table widget)
    # ═══════════════════════════════════════════════════════════════════════
    pg_dl = _make_page("dirlist")
    _page_header(pg_dl, "folder", "Directory Listings",
                 "Open directory listings detected during crawl — double-click to open")

    _dl_scanned_v = tk.StringVar(value="—")
    _stat_row(pg_dl, [
        ("folder", "FOUND",   "dl_found",   "DANGER"),
        ("dot",    "SCANNED", "dl_scanned", "INFO"),
    ])
    _stat_cards["dl_found"].set("0")

    def _dl_export(fmt):
        if not _dl_results:
            messagebox.showinfo("No data", "Run a scan first.")
            return
        exts = {"txt": ".txt", "csv": ".csv", "json": ".json"}
        path = filedialog.asksaveasfilename(
            defaultextension=exts[fmt],
            filetypes=[(fmt.upper(), f"*{exts[fmt]}"), ("All", "*.*")],
            initialfile=f"dir_listings{exts[fmt]}")
        if not path:
            return
        try:
            if fmt == "txt":
                DirectoryListingExporter.export_txt(_dl_results, path)
            elif fmt == "csv":
                DirectoryListingExporter.export_csv(_dl_results, path)
            else:
                DirectoryListingExporter.export_json(_dl_results, path)
            messagebox.showinfo("Exported", f"Saved:\n{path}")
        except Exception as e:
            messagebox.showerror("Export error", str(e))

    _toolbar(pg_dl, [
        (ICONS["export"], "Export TXT",  lambda: _dl_export("txt"),  Colors.TEXT_SEC),
        (ICONS["export"], "Export CSV",  lambda: _dl_export("csv"),  Colors.INFO),
        (ICONS["export"], "Export JSON", lambda: _dl_export("json"), Colors.SUCCESS),
    ])

    dl_search_wrap = ctk.CTkFrame(pg_dl, fg_color="transparent")
    dl_search_wrap.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.SM, 0))
    SearchBox(dl_search_wrap, lambda q: _dl_filter(q)).pack(fill="x")

    dl_card = ModernCard(pg_dl)
    dl_card.pack(fill="both", expand=True, padx=Spacing.XXL,
                 pady=(Spacing.SM, Spacing.MD))

    _dl_cols = ("url", "http", "server", "items", "title", "signature", "found")
    dl_tree = ttk.Treeview(dl_card, columns=_dl_cols, show="headings", style="R.Treeview")
    for cid, hdr, w, anc in [
        ("url",       "URL",         360, "w"),
        ("http",      "HTTP",         60, "center"),
        ("server",    "Server",       90, "center"),
        ("items",     "Items",        60, "center"),
        ("title",     "Page Title",  200, "w"),
        ("signature", "Signature",   180, "w"),
        ("found",     "Discovered",   90, "center"),
    ]:
        dl_tree.heading(cid, text=hdr)
        dl_tree.column(cid, width=w, anchor=anc, minwidth=40)

    dvsb = ttk.Scrollbar(dl_card, orient="vertical",   command=dl_tree.yview)
    dhsb = ttk.Scrollbar(dl_card, orient="horizontal", command=dl_tree.xview)
    dl_tree.configure(yscrollcommand=dvsb.set, xscrollcommand=dhsb.set)
    dvsb.pack(side="right",  fill="y")
    dhsb.pack(side="bottom", fill="x")
    dl_tree.pack(fill="both", expand=True, padx=1, pady=1)
    dl_tree.tag_configure("row_a", background=Colors.CARD,     foreground=Colors.TEXT_SEC)
    dl_tree.tag_configure("row_b", background=Colors.CARD_ALT, foreground=Colors.TEXT_SEC)
    dl_tree.tag_configure("hi",    background=Colors.WARNING_BG, foreground=Colors.WARNING)

    ctk.CTkLabel(pg_dl, text=f"  {ICONS['info']}  Double-click any row to open in browser",
                 text_color=Colors.TEXT_MUTED, font=Fonts.SMALL,
                 fg_color="transparent").pack(anchor="w", padx=Spacing.XXL,
                                               pady=(0, Spacing.MD))

    def _dl_filter(q=""):
        q2 = q.lower()
        for iid in dl_tree.get_children():
            vals = dl_tree.item(iid, "values")
            vis = (not q2) or any(q2 in str(v).lower() for v in vals)
            if vis:
                dl_tree.reattach(iid, "", "end")
            else:
                dl_tree.detach(iid)

    def _dl_open_selected(_e=None):
        sel = dl_tree.selection()
        if not sel:
            return
        iid = sel[0]
        if iid in _dl_map:
            _wb.open(_dl_map[iid].url)
        else:
            # Fallback rows (populated directly from results['directory_listings']
            # dicts) have no DirectoryListingResult object — read the URL
            # straight from the table's own "url" column instead.
            vals = dl_tree.item(iid, "values")
            if vals:
                _wb.open(vals[0])

    dl_tree.bind("<Double-1>", _dl_open_selected)

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE: ADVANCED RECON  (Phase 2 — recon_engine module integration)
    # ═══════════════════════════════════════════════════════════════════════
    # Purely additive: uses the same _make_page / _page_header / _stat_row /
    # _toolbar / _text_area helpers already defined above. Wrapped in
    # try/except so that if recon_engine or its dependencies are ever
    # unavailable, the rest of the GUI still loads and works exactly as
    # before — no existing page or feature is affected.
    try:
        from recon_engine.orchestrator import ReconEngine, ALL_MODULE_NAMES
        from recon_engine.core.registry import registry as _recon_registry
        _RECON_ENGINE_AVAILABLE = True
    except Exception as _recon_import_err:
        _RECON_ENGINE_AVAILABLE = False

    pg_advrecon = _make_page("advanced_recon")
    _page_header(pg_advrecon, "spark", "Advanced Recon",
                 "Phase 2 modules — secrets, cookies, CORS, CSP, git exposure, "
                 "backups, API discovery, favicon fingerprinting, cloud/tech "
                 "detection, contacts, URL tree, and endpoint graph")

    # _stat_row writes into the shared _stat_cards dict keyed by stat name;
    # Advanced Recon uses its own prefixed keys to avoid colliding with the
    # Dashboard's existing "dl"/"score"/etc. entries.
    adv_row = ctk.CTkFrame(pg_advrecon, fg_color="transparent")
    adv_row.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.LG, 0))
    for i, (icon_key, label, stat_key, color_attr) in enumerate([
        ("shield", "SECRETS",       "adv_secrets",   "DANGER"),
        ("shield", "COOKIE ISSUES", "adv_cookies",   "WARNING"),
        ("shield", "CORS ISSUES",   "adv_cors",      "WARNING"),
        ("shield", "CSP ISSUES",    "adv_csp",       "WARNING"),
        ("folder", "GIT EXPOSURE",  "adv_git",       "DANGER"),
        ("folder", "BACKUP FILES",  "adv_backup",    "DANGER"),
    ]):
        color = getattr(Colors, color_attr)
        card = StatCard(adv_row, icon=ICONS[icon_key], title=label, color=color)
        card.grid(row=0, column=i, sticky="ew", padx=(0, Spacing.SM))
        adv_row.grid_columnconfigure(i, weight=1)
        _stat_cards[stat_key] = card

    adv_running = [False]
    _last_adv_results = [None]  # holds the most recent scan's results dict for export

    def _run_advanced_recon():
        if not _RECON_ENGINE_AVAILABLE:
            messagebox.showerror(
                "Advanced Recon unavailable",
                "recon_engine could not be imported:\n"
                f"{_recon_import_err}\n\n"
                "The rest of the application is unaffected.")
            return
        target = url_v.get().strip()
        if not target:
            messagebox.showwarning("No URL", "Enter a target URL on the "
                                    "Target & Run page first.")
            return
        if adv_running[0]:
            messagebox.showinfo("Running", "An advanced recon scan is already "
                                 "in progress.")
            return

        adv_running[0] = True
        adv_rst()
        _reset_all_phase3_pages()
        for page_ctrl in _phase3_pages.values():
            page_ctrl["status_badge"].set_state("running", "Running…")
        for key in ["adv_secrets", "adv_cookies", "adv_cors", "adv_csp",
                    "adv_git", "adv_backup"]:
            _stat_cards[key].set("—")
        adv_add(f"{ICONS['spark']}  Starting advanced recon scan of {target} …", "cyan")

        def _worker():
            try:
                engine = ReconEngine(target, max_depth=2, max_workers=10, max_pages=200)
                engine.on_log(lambda level, msg: root.after(
                    0, lambda: adv_add(f"  [{level}] {msg}", "ter")))

                # Always-on Phase 1/2 modules, unioned with whichever Phase 3
                # modules the user has checked on the Target & Run page —
                # unchecking a Phase 3 module excludes it from this run.
                _always_on = {"secrets", "git_exposure", "backup_files",
                              "techstack_extended", "response_analyzer", "url_tree"}
                _phase3_enabled = {k for k, v in adv_scan_opts.items() if v.get()}
                modules_to_run = sorted(
                    (_always_on | _phase3_enabled) & set(ALL_MODULE_NAMES))

                results = engine.run(modules=modules_to_run)
                _last_adv_results[0] = results

                def _show():
                    secrets = results.get("secrets", {})
                    adv_add(f"{ICONS['shield']}  SECRETS  "
                            f"({secrets.get('total_findings', 0)} findings)", "cyan")
                    for typ, count in secrets.get("by_type", {}).items():
                        adv_add(f"  {typ}: {count}", "red")
                    _stat_cards["adv_secrets"].set(secrets.get("total_findings", 0))

                    cookies = results.get("cookies", {})
                    adv_add("", "sec")
                    adv_add(f"{ICONS['shield']}  COOKIE ISSUES  "
                            f"({cookies.get('total_issues', 0)})", "cyan")
                    for iss in cookies.get("issues", []):
                        adv_add(f"  {iss}", "amber")
                    _stat_cards["adv_cookies"].set(cookies.get("total_issues", 0))

                    cors = results.get("cors", {})
                    adv_add("", "sec")
                    adv_add(f"{ICONS['shield']}  CORS ISSUES  "
                            f"({cors.get('total_issues', 0)})", "cyan")
                    for iss in cors.get("issues", []):
                        adv_add(f"  {iss}", "amber")
                    _stat_cards["adv_cors"].set(cors.get("total_issues", 0))

                    csp = results.get("csp", {})
                    adv_add("", "sec")
                    adv_add(f"{ICONS['shield']}  CSP ISSUES  "
                            f"({csp.get('total_issues', 0)})", "cyan")
                    for iss in csp.get("issues", []):
                        adv_add(f"  {iss}", "amber")
                    _stat_cards["adv_csp"].set(csp.get("total_issues", 0))

                    git_exp = results.get("git_exposure", {})
                    adv_add("", "sec")
                    adv_add(f"{ICONS['folder']}  GIT EXPOSURE: "
                            f"{git_exp.get('risk', 'not run')}", "cyan")
                    _stat_cards["adv_git"].set(
                        "YES" if git_exp.get("is_exposed") else "0")

                    backup = results.get("backup_files", {})
                    adv_add("", "sec")
                    adv_add(f"{ICONS['folder']}  BACKUP FILES FOUND: "
                            f"{backup.get('found_count', 0)}", "cyan")
                    for f in backup.get("found", []):
                        adv_add(f"  {f.get('url')}  ({f.get('size')} bytes)", "red")
                    _stat_cards["adv_backup"].set(backup.get("found_count", 0))

                    manifest = results.get("manifest", {})
                    if manifest.get("found"):
                        adv_add("", "sec")
                        adv_add(f"{ICONS['wp']}  PWA MANIFEST: {manifest.get('name', 'N/A')}", "cyan")
                        adv_add(f"  Display: {manifest.get('display', 'N/A')}  ·  "
                                f"Theme: {manifest.get('theme_color', 'N/A')}", "sec")

                    sourcemap = results.get("sourcemap", {})
                    if sourcemap.get("total_found"):
                        adv_add("", "sec")
                        adv_add(f"{ICONS['folder']}  SOURCE MAPS EXPOSED: "
                                f"{sourcemap.get('total_found', 0)}", "cyan")
                        for m in sourcemap.get("maps", []):
                            adv_add(f"  {m.get('map_url')}", "red")

                    api_disc = results.get("api_discovery", {})
                    if api_disc.get("has_api_docs") or api_disc.get("has_graphql"):
                        adv_add("", "sec")
                        adv_add(f"{ICONS['api']}  API DOCS / GRAPHQL DETECTED", "cyan")
                        for s in api_disc.get("swagger", []):
                            adv_add(f"  swagger: {s.get('url')}", "blue")
                        for g in api_disc.get("graphql", []):
                            adv_add(f"  graphql: {g.get('url')}", "blue")

                    favicon = results.get("favicon", {})
                    if favicon.get("found"):
                        adv_add("", "sec")
                        adv_add(f"{ICONS['folder']}  FAVICON FINGERPRINT", "cyan")
                        adv_add(f"  MD5: {favicon.get('md5')}", "sec")
                        adv_add(f"  SHA1: {favicon.get('sha1')}", "sec")
                        adv_add(f"  SHA256: {favicon.get('sha256')}", "sec")
                        if favicon.get("shodan_search"):
                            adv_add(f"  Shodan: {favicon.get('shodan_search')}", "purp")

                    cloud = results.get("cloud", {})
                    if cloud.get("providers_detected"):
                        adv_add("", "sec")
                        adv_add(f"{ICONS['tech']}  CLOUD PROVIDERS: "
                                f"{', '.join(cloud.get('providers_detected', []))}", "green")

                    contacts = results.get("contacts", {})
                    if any(v for k, v in contacts.items() if isinstance(v, list)):
                        adv_add("", "sec")
                        adv_add(f"{ICONS['log']}  CONTACTS / SOCIAL", "cyan")
                        for k, v in contacts.items():
                            if isinstance(v, list) and v:
                                adv_add(f"  {k}: {', '.join(v[:10])}", "sec")

                    url_tree_text = results.get("url_tree_text", "")
                    if url_tree_text:
                        adv_add("", "sec")
                        adv_add(f"{ICONS['folder']}  URL TREE", "cyan")
                        for line in url_tree_text.split("\n"):
                            adv_add(f"  {line}", "sec")

                    graph_tree = results.get("endpoint_graph_tree", "")
                    if graph_tree and graph_tree != "(empty graph)":
                        adv_add("", "sec")
                        adv_add(f"{ICONS['js']}  ENDPOINT GRAPH", "cyan")
                        for line in graph_tree.split("\n")[:60]:
                            adv_add(f"  {line}", "purp")

                    cache_stats = results.get("cache_stats", {})
                    adv_add("", "sec")
                    adv_add(f"{ICONS['check']}  Scan complete  ·  "
                            f"{cache_stats.get('entries', 0)} pages cached  ·  "
                            f"{cache_stats.get('dedup_saved_requests', 0)} duplicate "
                            f"requests avoided", "green")

                root.after(0, _show)
                root.after(0, lambda: _populate_all_phase3_pages(results))
            except Exception as exc:
                import traceback
                root.after(0, lambda: adv_add(f"{ICONS['cross']}  ERROR: {exc}", "red"))
                root.after(0, lambda: adv_add(traceback.format_exc(), "ter"))
            finally:
                adv_running[0] = False

        _th.Thread(target=_worker, daemon=True).start()

    def _export_advanced_recon():
        if not _RECON_ENGINE_AVAILABLE:
            messagebox.showerror("Unavailable", "recon_engine could not be imported.")
            return
        if not _last_adv_results[0]:
            messagebox.showinfo("No data", "Run an Advanced Recon scan first.")
            return
        base_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("All", "*.*")],
            initialfile="advanced_recon_report")
        if not base_path:
            return
        if base_path.endswith(".json"):
            base_path = base_path[:-5]
        try:
            from recon_engine.reporting.multi_format import MultiFormatReportBuilder
            recon_results = _last_adv_results[0]
            # MultiFormatReportBuilder's TXT/JSON delegation expects the
            # *core* WebsiteExtractor results shape; the Advanced Recon
            # scan produces its own independent results dict, so here we
            # only use the NEW-format methods (HTML/Markdown/CSV/JSON of
            # this dict) rather than the delegated TXT/JSON methods meant
            # for the core extractor's report.
            builder = MultiFormatReportBuilder({}, extra_modules=recon_results)
            written = {
                "html": base_path + ".html",
                "markdown": base_path + ".md",
                "json": base_path + ".json",
            }
            with open(written["html"], "w", encoding="utf-8") as f:
                f.write(builder.build_html())
            with open(written["markdown"], "w", encoding="utf-8") as f:
                f.write(builder.build_markdown())
            import json as _json
            with open(written["json"], "w", encoding="utf-8") as f:
                _json.dump(recon_results, f, indent=2, default=str)
            messagebox.showinfo(
                "Exported",
                "Advanced Recon report saved:\n" +
                "\n".join(written.values())
            )
        except Exception as exc:
            messagebox.showerror("Export failed", str(exc))

    _toolbar(pg_advrecon, [
        (ICONS["start"], "Run Advanced Scan", _run_advanced_recon, Colors.ACCENT),
        (ICONS["export"], "Export Report", _export_advanced_recon, Colors.SUCCESS),
    ])

    _adv_search_wrap = ctk.CTkFrame(pg_advrecon, fg_color="transparent")
    _adv_search_wrap.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.SM, 0))
    _adv_lines: list = []
    _adv_count_v = tk.StringVar(value="No results yet — run a scan")

    def _adv_search_filter(q):
        adv_txt.configure(state="normal")
        adv_txt.delete("1.0", "end")
        q2 = q.lower()
        for line, tag in _adv_lines:
            if not q2 or q2 in line.lower():
                adv_txt.insert("end", line + "\n", tag)
        adv_txt.configure(state="disabled")

    SearchBox(_adv_search_wrap, _adv_search_filter).pack(fill="x")
    adv_txt = _text_area(pg_advrecon)

    def adv_add(line, tag="sec"):
        _adv_lines.append((line, tag))
        _append(adv_txt, line, tag)
        _adv_count_v.set(f"{len(_adv_lines):,} lines")

    def adv_rst():
        _adv_lines.clear()
        _clear_txt(adv_txt)
        _adv_count_v.set("No results yet — run a scan")

    if not _RECON_ENGINE_AVAILABLE:
        adv_add(f"{ICONS['warn']}  recon_engine is unavailable in this "
                 f"environment — Advanced Recon page is inactive, but every "
                 f"other page and feature works normally.", "amber")

    # ═══════════════════════════════════════════════════════════════════════
    # PHASE 3 — DEDICATED ANALYSIS MODULE PAGES
    # ═══════════════════════════════════════════════════════════════════════
    # Every module below gets, per the Phase 3 requirement:
    #   ✓ GUI checkbox        — adv_scan_opts[key] (Target & Run page, above)
    #   ✓ Sidebar entry        — constants.PHASE3_NAV_ITEMS (auto-rendered)
    #   ✓ Statistics counter   — StatCard(s) built by the factory below
    #   ✓ Live log              — its own mini activity log + shared Live Log page
    #   ✓ Progress state        — StatusBadge (idle/running/done/error)
    #   ✓ Report section        — recon_engine.reporting.multi_format (Phase 2/3)
    #   ✓ Export support        — per-module "Export JSON" button
    #   ✓ Search filter          — SearchBox filtering the Treeview
    #   ✓ Dedicated results table — ttk.Treeview with module-specific columns

    _phase3_pages: Dict[str, Dict[str, Any]] = {}

    def _build_module_page(key, icon_key, title, subtitle, columns,
                            stat_defs, row_extractor):
        """
        key           — recon_engine module registry name (also page key
                         prefixed with 'mod_', matching PHASE3_NAV_ITEMS)
        columns       — [(col_id, header, width, anchor), ...]
        stat_defs     — [(icon_key, label, color_attr), ...] small stat cards
        row_extractor — fn(results: dict) -> List[Tuple[values...]]
                         must not raise; return [] when data absent
        """
        page_key = f"mod_{key}"
        page = _make_page(page_key)
        _page_header(page, icon_key, title, subtitle)

        # Status + mini stat cards row
        top_row = ctk.CTkFrame(page, fg_color="transparent")
        top_row.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.LG, 0))

        status_badge_mod = StatusBadge(top_row, initial_text="Idle — not yet run")
        status_badge_mod.pack(side="left")

        stats_frame = ctk.CTkFrame(page, fg_color="transparent")
        stats_frame.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.SM, 0))
        stat_cards_mod: Dict[str, Any] = {}
        for i, (s_icon, s_label, s_color_attr) in enumerate(stat_defs):
            color = getattr(Colors, s_color_attr)
            card = StatCard(stats_frame, icon=ICONS[s_icon], title=s_label, color=color)
            card.grid(row=0, column=i, sticky="ew", padx=(0, Spacing.SM))
            stats_frame.grid_columnconfigure(i, weight=1)
            stat_cards_mod[s_label] = card

        # Toolbar: run just this module + export just this module's data
        def _run_this_module():
            adv_scan_opts[key].set(True)  # ensure it's included
            _cmds["start_advanced"]()

        def _export_this_module():
            data = (_last_adv_results[0] or {}).get(key)
            if data is None:
                messagebox.showinfo("No data", "Run this module first "
                                     "(via Run Advanced Scan).")
                return
            path = filedialog.asksaveasfilename(
                defaultextension=".json",
                filetypes=[("JSON", "*.json"), ("All", "*.*")],
                initialfile=f"{key}_report.json")
            if not path:
                return
            import json as _json
            try:
                with open(path, "w", encoding="utf-8") as f:
                    _json.dump(data, f, indent=2, default=str)
                messagebox.showinfo("Exported", f"Saved:\n{path}")
            except Exception as exc:
                messagebox.showerror("Export failed", str(exc))

        _toolbar(page, [
            (ICONS["start"], "Run This Module", _run_this_module, Colors.ACCENT),
            (ICONS["export"], "Export JSON", _export_this_module, Colors.SUCCESS),
        ])

        # Search + results table
        search_wrap_mod = ctk.CTkFrame(page, fg_color="transparent")
        search_wrap_mod.pack(fill="x", padx=Spacing.XXL, pady=(Spacing.SM, 0))

        table_card = ModernCard(page)
        table_card.pack(fill="both", expand=True, padx=Spacing.XXL,
                         pady=(Spacing.SM, Spacing.SM))
        col_ids = [c[0] for c in columns]
        tree_mod = ttk.Treeview(table_card, columns=col_ids,
                                 show="headings", style="R.Treeview")
        for cid, hdr, w, anc in columns:
            tree_mod.heading(cid, text=hdr)
            tree_mod.column(cid, width=w, anchor=anc, minwidth=40)
        tvsb = ttk.Scrollbar(table_card, orient="vertical", command=tree_mod.yview)
        thsb = ttk.Scrollbar(table_card, orient="horizontal", command=tree_mod.xview)
        tree_mod.configure(yscrollcommand=tvsb.set, xscrollcommand=thsb.set)
        tvsb.pack(side="right", fill="y")
        thsb.pack(side="bottom", fill="x")
        tree_mod.pack(fill="both", expand=True, padx=1, pady=1)
        tree_mod.tag_configure("row_a", background=Colors.CARD, foreground=Colors.TEXT_SEC)
        tree_mod.tag_configure("row_b", background=Colors.CARD_ALT, foreground=Colors.TEXT_SEC)

        def _filter_mod(q):
            q2 = q.lower()
            for iid in tree_mod.get_children():
                vals = tree_mod.item(iid, "values")
                vis = (not q2) or any(q2 in str(v).lower() for v in vals)
                if vis:
                    tree_mod.reattach(iid, "", "end")
                else:
                    tree_mod.detach(iid)

        SearchBox(search_wrap_mod, _filter_mod).pack(fill="x")

        # Mini live-activity log for this specific module
        ctk.CTkLabel(page, text="MODULE ACTIVITY", text_color=Colors.TEXT_MUTED,
                     font=Fonts.TINY_BOLD, fg_color="transparent").pack(
            anchor="w", padx=Spacing.XXL, pady=(Spacing.SM, Spacing.XXS))
        log_txt_mod = ctk.CTkTextbox(
            page, height=90, fg_color=Colors.CARD, text_color=Colors.TEXT_SEC,
            corner_radius=Radius.MD, border_width=1, border_color=Colors.BORDER,
            font=Fonts.MONO, wrap="word")
        log_txt_mod.pack(fill="x", padx=Spacing.XXL, pady=(0, Spacing.XXL))
        log_txt_mod.configure(state="disabled")
        log_inner_mod = log_txt_mod._textbox
        log_inner_mod.tag_config("cyan", foreground=Colors.ACCENT)
        log_inner_mod.tag_config("green", foreground=Colors.SUCCESS)
        log_inner_mod.tag_config("amber", foreground=Colors.WARNING)
        log_inner_mod.tag_config("red", foreground=Colors.DANGER)
        log_inner_mod.tag_config("sec", foreground=Colors.TEXT_SEC)

        def _log_mod(line, tag="sec"):
            log_txt_mod.configure(state="normal")
            log_txt_mod.insert("end", line + "\n", tag)
            log_txt_mod.see("end")
            log_txt_mod.configure(state="disabled")

        def _populate_mod(results):
            for iid in tree_mod.get_children():
                tree_mod.delete(iid)
            try:
                rows = row_extractor(results) or []
            except Exception as exc:
                _log_mod(f"{ICONS['cross']}  Render error: {exc}", "red")
                rows = []
            for i, row in enumerate(rows):
                tag = "row_a" if i % 2 == 0 else "row_b"
                tree_mod.insert("", "end", tags=(tag,), values=row)
            _log_mod(f"{ICONS['check']}  Populated {len(rows)} row(s)", "green")
            status_badge_mod.set_state("done", f"Done — {len(rows)} row(s)")
            return len(rows)

        def _reset_mod():
            for iid in tree_mod.get_children():
                tree_mod.delete(iid)
            log_txt_mod.configure(state="normal")
            log_txt_mod.delete("1.0", "end")
            log_txt_mod.configure(state="disabled")
            status_badge_mod.set_state("idle", "Idle — not yet run")
            for card in stat_cards_mod.values():
                card.set("—")

        _phase3_pages[key] = {
            "populate": _populate_mod,
            "reset": _reset_mod,
            "log": _log_mod,
            "status_badge": status_badge_mod,
            "stat_cards": stat_cards_mod,
        }
        return page

    # ── 1) Cookie Analyzer ───────────────────────────────────────────────
    def _cookies_rows(results):
        data = results.get("cookies", {})
        out = []
        for page_res in data.get("pages", []):
            for c in page_res.get("cookies", []):
                out.append((
                    page_res.get("url", ""), c.get("name", ""),
                    c.get("domain", ""), c.get("path", ""),
                    "Yes" if c.get("http_only") else "No",
                    "Yes" if c.get("secure") else "No",
                    c.get("samesite", ""),
                ))
        return out

    _build_module_page(
        "cookies", "shield", "Cookie Analyzer",
        "HttpOnly / Secure / SameSite audit of every Set-Cookie header",
        [("url", "URL", 220, "w"), ("name", "Cookie", 120, "w"),
         ("domain", "Domain", 120, "w"), ("path", "Path", 70, "center"),
         ("httponly", "HttpOnly", 70, "center"), ("secure", "Secure", 70, "center"),
         ("samesite", "SameSite", 90, "center")],
        [("shield", "TOTAL COOKIES", "INFO"), ("warn", "ISSUES", "WARNING")],
        _cookies_rows,
    )

    # ── 2) CORS Analyzer ─────────────────────────────────────────────────
    def _cors_rows(results):
        data = results.get("cors", {})
        out = []
        for page_res in data.get("pages", []):
            if not page_res.get("has_cors"):
                continue
            out.append((
                page_res.get("url", ""), page_res.get("allow_origin", ""),
                page_res.get("allow_credentials", ""),
                page_res.get("allow_methods", ""),
                "; ".join(page_res.get("issues", [])),
            ))
        return out

    _build_module_page(
        "cors", "shield", "CORS Analyzer",
        "Access-Control-* header analysis and misconfiguration detection",
        [("url", "URL", 220, "w"), ("origin", "Allow-Origin", 140, "w"),
         ("creds", "Credentials", 90, "center"), ("methods", "Allow-Methods", 160, "w"),
         ("issues", "Issues", 220, "w")],
        [("shield", "CORS-ENABLED PAGES", "INFO"), ("warn", "ISSUES", "WARNING")],
        _cors_rows,
    )

    # ── 3) CSP Analyzer ──────────────────────────────────────────────────
    def _csp_rows(results):
        data = results.get("csp", {})
        out = []
        for page_res in data.get("pages", []):
            out.append((
                page_res.get("url", ""),
                "Yes" if page_res.get("present") else "No",
                len(page_res.get("directives", {})),
                "; ".join(page_res.get("issues", [])),
            ))
        return out

    _build_module_page(
        "csp", "shield", "CSP Analyzer",
        "Content-Security-Policy directive parsing and weakness detection",
        [("url", "URL", 260, "w"), ("present", "CSP Present", 90, "center"),
         ("dircount", "Directives", 90, "center"), ("issues", "Issues", 340, "w")],
        [("shield", "PAGES WITH CSP", "SUCCESS"), ("warn", "ISSUES", "WARNING")],
        _csp_rows,
    )

    # ── 4) HTTP Methods ──────────────────────────────────────────────────
    def _http_methods_rows(results):
        data = results.get("http_methods", [])
        out = []
        for entry in data:
            out.append((
                entry.get("url", ""),
                ", ".join(entry.get("allowed", [])),
                entry.get("source", ""),
            ))
        return out

    _build_module_page(
        "http_methods", "settings", "HTTP Methods",
        "Discovers which HTTP verbs each endpoint accepts",
        [("url", "URL", 320, "w"), ("methods", "Allowed Methods", 260, "w"),
         ("source", "Detection Source", 160, "w")],
        [("settings", "ENDPOINTS PROBED", "INFO")],
        _http_methods_rows,
    )

    # ── 5) Manifest Scanner ──────────────────────────────────────────────
    def _manifest_rows(results):
        data = results.get("manifest", {})
        if not data.get("found"):
            return [("found", "No", "")]
        fields = [
            ("manifest_url", data.get("manifest_url", "")),
            ("name", data.get("name", "")),
            ("start_url", data.get("start_url", "")),
            ("scope", data.get("scope", "")),
            ("display", data.get("display", "")),
            ("theme_color", data.get("theme_color", "")),
            ("background_color", data.get("background_color", "")),
            ("icon_count", str(len(data.get("icons", [])))),
        ]
        return [(k, v, "") for k, v in fields]

    _build_module_page(
        "manifest", "wp", "Manifest Scanner",
        "PWA manifest.json detection — name, icons, scope, theme, display",
        [("field", "Field", 200, "w"), ("value", "Value", 380, "w"),
         ("extra", "", 40, "w")],
        [("wp", "PWA DETECTED", "SUCCESS")],
        _manifest_rows,
    )

    # ── 6) SourceMap Scanner ─────────────────────────────────────────────
    def _sourcemap_rows(results):
        data = results.get("sourcemap", {})
        out = []
        for m in data.get("maps", []):
            out.append((m.get("js_url", ""), m.get("map_url", ""), m.get("source", "")))
        return out

    _build_module_page(
        "sourcemap", "folder", "SourceMap Scanner",
        "Detects exposed *.js.map source map files",
        [("js", "JS File", 300, "w"), ("map", "Source Map URL", 300, "w"),
         ("src", "Detection", 120, "center")],
        [("folder", "MAPS FOUND", "DANGER")],
        _sourcemap_rows,
    )

    # ── 7) GraphQL/OpenAPI Detection ─────────────────────────────────────
    def _api_discovery_rows(results):
        data = results.get("api_discovery", {})
        out = []
        for s in data.get("swagger", []):
            out.append(("Swagger", s.get("url", ""), s.get("status", ""), s.get("content_type", "")))
        for o in data.get("openapi", []):
            out.append(("OpenAPI", o.get("url", ""), o.get("status", ""), o.get("content_type", "")))
        for g in data.get("graphql", []):
            out.append(("GraphQL", g.get("url", ""), g.get("status", ""), g.get("content_type", "")))
        for ep in data.get("rest_endpoints_from_spec", []):
            out.append(("REST (from spec)", ep, "", ""))
        return out

    _build_module_page(
        "api_discovery", "api", "GraphQL/OpenAPI Detection",
        "Swagger, OpenAPI, GraphQL/GraphiQL, and REST endpoint discovery",
        [("type", "Type", 130, "w"), ("url", "URL", 300, "w"),
         ("status", "Status", 70, "center"), ("ctype", "Content-Type", 160, "w")],
        [("api", "API SURFACES FOUND", "INFO")],
        _api_discovery_rows,
    )

    # ── 8) Cloud Detection ───────────────────────────────────────────────
    def _cloud_rows(results):
        data = results.get("cloud", {})
        out = []
        for page_res in data.get("pages", []):
            if page_res.get("providers"):
                out.append((page_res.get("url", ""), ", ".join(page_res.get("providers", []))))
        return out

    _build_module_page(
        "cloud", "globe", "Cloud Detection",
        "Cloudflare, AWS, Azure, GCP, Firebase, Vercel, Netlify, Fastly, DigitalOcean",
        [("url", "URL", 340, "w"), ("providers", "Providers Detected", 300, "w")],
        [("globe", "PROVIDERS DETECTED", "SUCCESS")],
        _cloud_rows,
    )

    # ── 9) Contact Extraction ────────────────────────────────────────────
    def _contacts_rows(results):
        data = results.get("contacts", {})
        out = []
        for k, values in data.items():
            if isinstance(values, list):
                for v in values:
                    out.append((k, v))
        return out

    _build_module_page(
        "contacts", "log", "Contact Extraction",
        "Emails, phone numbers, WhatsApp, Telegram, LinkedIn, Facebook, "
        "Twitter/X, GitHub, Discord, Skype",
        [("type", "Type", 160, "w"), ("value", "Value", 420, "w")],
        [("log", "CONTACTS FOUND", "INFO")],
        _contacts_rows,
    )

    def _populate_all_phase3_pages(results):
        for key, page_ctrl in _phase3_pages.items():
            page_ctrl["status_badge"].set_state("running", "Running…")
            n = page_ctrl["populate"](results)
            page_ctrl["log"](f"Analyzed via shared scan — {n} result row(s).", "cyan")

    def _reset_all_phase3_pages():
        for page_ctrl in _phase3_pages.values():
            page_ctrl["reset"]()

    # ═══════════════════════════════════════════════════════════════════════
    # BOTTOM STATUS BAR
    # ═══════════════════════════════════════════════════════════════════════
    ctk.CTkFrame(root, fg_color=Colors.BORDER, height=1, corner_radius=0).pack(
        fill="x", side="bottom")
    botbar = ctk.CTkFrame(root, fg_color=Colors.SIDEBAR, height=32, corner_radius=0)
    botbar.pack(fill="x", side="bottom")
    botbar.pack_propagate(False)

    bot_badge = StatusBadge(botbar, initial_text="Ready to scan")
    bot_badge.pack(side="left", padx=Spacing.LG)
    status_v.trace_add("write", lambda *_: bot_badge.set_state(
        _phase_holder[0], status_v.get()))

    ctk.CTkLabel(botbar, textvariable=clock_v, text_color=Colors.TEXT_MUTED,
                 font=Fonts.MONO, fg_color="transparent").pack(side="right", padx=Spacing.LG)
    ctk.CTkLabel(botbar, text="elapsed  ", text_color=Colors.TEXT_MUTED,
                 font=Fonts.SMALL, fg_color="transparent").pack(side="right")

    # Thin cyan progress strip at the very bottom edge
    pb_host = ctk.CTkFrame(root, fg_color=Colors.BORDER, height=2, corner_radius=0)
    pb_host.pack(fill="x", side="bottom")
    _pb_bar = ctk.CTkProgressBar(pb_host, height=2, corner_radius=0,
                                  fg_color=Colors.BORDER, progress_color=Colors.ACCENT)
    _pb_bar.set(0)
    _pb_bar.pack(fill="x")

    # ═══════════════════════════════════════════════════════════════════════
    # CONTROL FUNCTIONS — same semantics/logic as prior UI version
    # ═══════════════════════════════════════════════════════════════════════
    _all_rst = [links_rst, js_rst, prm_rst, adm_rst, api_rst,
                tech_rst, wp_rst, sec_rst, rpt_rst, log_rst]

    def _set_status(msg, phase="running"):
        _phase_holder[0] = phase
        root.after(0, lambda: status_v.set(msg[:90]))

    def _set_prog(v):
        frac = min(max(float(v), 0.0), 1.0)
        root.after(0, lambda: (_pb_bar.set(frac), dash_progress.set_progress(frac)))

    def _tick():
        if _running[0]:
            e = int(_dt.datetime.now().timestamp() - _start_ts[0])
            m, s = divmod(e, 60)
            clock_v.set(f"{m:02d}:{s:02d}")
            root.after(1000, _tick)

    def _log(msg, tag="sec"):
        ts = _dt.datetime.now().strftime("%H:%M:%S")
        line = f"  {ts}  {msg}"
        root.after(0, lambda: (
            log_add(line, tag),
            _append(_dash_txt, line, tag),
        ))

    def _set_stat(key, value):
        """Update a stat both in the dashboard StatCard and sidebar badge var."""
        if key in _stat_cards:
            _stat_cards[key].set(value)
        if key in stat_v:
            # Sidebar badges read stat_v directly (StringVar) — animate there too
            try:
                target = int(str(value).replace(",", ""))
                animate_counter(root, target, stat_v[key])
            except (ValueError, TypeError):
                stat_v[key].set(str(value))

    # Dir listing callbacks — signatures identical to DirectoryListingFinder's
    # on_result / on_progress contract used by run_full_extraction().
    def _on_dl_result(r):
        _dl_results.append(r)
        def _add():
            n = len(_dl_results)
            tag = "hi" if n <= 3 else ("row_a" if n % 2 == 0 else "row_b")
            iid = dl_tree.insert("", "end", tags=(tag,), values=(
                r.url, r.status, r.server_type, r.file_count,
                (r.title or "—")[:55],
                (r.signature or "—")[:50],
                r.discovered_at[11:19],
            ))
            _dl_map[iid] = r
            dl_tree.see(iid)
            _stat_cards["dl_found"].set(n)
            _set_stat("dl", n)
            if n == 1:
                _active_tab.set("dirlist")
                _update_nav()
        root.after(0, _add)

    def _on_dl_progress(scanned, queued, found):
        root.after(0, lambda: _stat_cards["dl_scanned"].set(scanned))

    # Populate all result tabs from extraction results dict
    # — field paths are unchanged from the previous UI version.
    def _populate(results):
        page_info = results.get("page_info", {})
        lnks = page_info.get("links", [])
        _set_stat("links", len(lnks))
        if lnks:
            links_add(f"  {'URL':<80}  LINK TEXT", "ter")
            links_add("  " + "─" * 100, "sep")
        for lnk in lnks:
            if isinstance(lnk, dict):
                u = lnk.get("url", lnk.get("href", ""))
                t = lnk.get("text", "")
                links_add(f"  {u}", "cyan")
                if t:
                    links_add(f"    {ICONS['arrow']} {t[:100]}", "ter")
            else:
                links_add(f"  {lnk}", "cyan")

        js_data  = results.get("js_files", {})
        fa       = js_data.get("file_analyses", [])
        all_eps  = js_data.get("all_endpoints", [])
        all_apic = js_data.get("all_api_calls", [])
        secrets  = js_data.get("all_secrets", [])
        _set_stat("js", js_data.get("total_files", 0))
        _set_stat("ep", len(all_eps))
        if fa:
            js_add(f"  JS FILES  ({len(fa)})", "cyan")
            js_add("  " + "─" * 80, "sep")
            for jf in fa:
                js_add(f"  {jf.get('file_url','inline')}", "purp")
                js_add(f"    {jf.get('size',0):,} bytes  ·  {len(jf.get('endpoints',[]))} endpoints", "ter")
        if all_eps:
            js_add("", "sec")
            js_add(f"  ENDPOINTS  ({len(all_eps)} unique)", "cyan")
            js_add("  " + "─" * 80, "sep")
            for ep in sorted(set(all_eps)):
                js_add(f"  {ep}", "blue")
        if all_apic:
            js_add("", "sec")
            js_add(f"  API CALLS  ({len(all_apic)})", "cyan")
            js_add("  " + "─" * 80, "sep")
            for a in sorted(set(all_apic)):
                js_add(f"  {a}", "sec")
        if secrets:
            js_add("", "sec")
            js_add(f"  POTENTIAL SECRETS  ({len(secrets)})", "amber")
            js_add("  " + "─" * 80, "sep")
            for s2 in secrets:
                js_add(f"  {ICONS['warn']}  {s2}", "amber")

        prm_data = results.get("parameters", {})
        get_p    = prm_data.get("get_params",  [])
        post_p   = prm_data.get("post_params", [])
        hidden_p = results.get("hidden_inputs", [])
        forms_r  = results.get("forms", [])
        total_p  = prm_data.get("total_params",
                                 len(get_p) + len(post_p) + len(hidden_p))
        _set_stat("params", total_p)

        def _fp(p):
            if isinstance(p, dict):
                return f"  {p.get('name','?'):<32}  {p.get('value','')[:60]}"
            return f"  {p}"

        if get_p:
            prm_add(f"  GET PARAMETERS  ({len(get_p)})", "cyan")
            prm_add("  " + "─" * 60, "sep")
            for p in get_p:
                prm_add(_fp(p), "green")
        if post_p:
            prm_add("", "sec")
            prm_add(f"  POST PARAMETERS  ({len(post_p)})", "cyan")
            prm_add("  " + "─" * 60, "sep")
            for p in post_p:
                prm_add(_fp(p), "amber")
        if hidden_p:
            prm_add("", "sec")
            prm_add(f"  HIDDEN INPUTS  ({len(hidden_p)})", "cyan")
            prm_add("  " + "─" * 60, "sep")
            for p in hidden_p:
                prm_add(_fp(p), "red")
        if forms_r:
            prm_add("", "sec")
            prm_add(f"  FORMS  ({len(forms_r)})", "cyan")
            prm_add("  " + "─" * 60, "sep")
            for frm in forms_r:
                prm_add(f"  [{frm.get('method','GET').upper()}]  {frm.get('action','?')}", "purp")
                for fld in frm.get("inputs", []):
                    prm_add(f"    {ICONS['arrow']}  {fld.get('name','?')}  ({fld.get('type','?')})  =  {fld.get('value','')}", "ter")

        adm_list  = results.get("admin_panels", [])
        shll_list = results.get("shell_scan",   [])
        lg_data   = results.get("login_forms",  {})
        lg_list   = lg_data.get("login_forms", []) if isinstance(lg_data, dict) else []
        n_adm = (len(adm_list) + len(lg_list) +
                 sum(1 for s in shll_list if isinstance(s, dict) and s.get("found")))
        _set_stat("adm", n_adm)
        if adm_list:
            adm_add(f"  ADMIN PANELS  ({len(adm_list)})", "amber")
            adm_add("  " + "─" * 60, "sep")
            for a in adm_list:
                u  = a.get("url", a.get("path","?")) if isinstance(a, dict) else str(a)
                cd = a.get("status_code", a.get("status","?")) if isinstance(a, dict) else "?"
                adm_add(f"  {u}", "cyan")
                adm_add(f"    HTTP {cd}", "ter")
        if lg_list:
            adm_add("", "sec")
            adm_add(f"  LOGIN FORMS  ({len(lg_list)})", "cyan")
            adm_add("  " + "─" * 60, "sep")
            for lf in lg_list:
                u = lf.get("url", lf.get("action","?")) if isinstance(lf, dict) else str(lf)
                adm_add(f"  {u}", "green")
        found_sh = [s for s in shll_list if isinstance(s, dict) and s.get("found")]
        if found_sh:
            adm_add("", "sec")
            adm_add(f"  WEB SHELLS  ({len(found_sh)})", "red")
            adm_add("  " + "─" * 60, "sep")
            for sh in found_sh:
                adm_add(f"  {sh.get('url','?')}", "red")

        api_raw  = results.get("api_endpoints", [])
        found_ap = [a for a in api_raw if isinstance(a, dict) and a.get("found")]
        _set_stat("api", len(found_ap))
        if found_ap:
            api_add(f"  API ENDPOINTS  ({len(found_ap)})", "cyan")
            api_add("  " + "─" * 60, "sep")
            for a in found_ap:
                api_add(f"  {a.get('url','?')}", "blue")
                api_add(f"    HTTP {a.get('status_code',a.get('status','?'))}", "ter")
        robots  = results.get("robots",  {})
        sitemap = results.get("sitemap", {})
        if robots.get("disallowed_paths") or robots.get("allowed_paths"):
            api_add("", "sec")
            api_add("  ROBOTS.TXT", "cyan")
            api_add("  " + "─" * 60, "sep")
            for p in robots.get("disallowed_paths", []):
                api_add(f"  Disallow: {p}", "amber")
            for p in robots.get("allowed_paths", []):
                api_add(f"  Allow:    {p}", "green")
        sm_urls = sitemap.get("urls", [])
        if sm_urls:
            api_add("", "sec")
            api_add(f"  SITEMAP  ({len(sm_urls)} URLs)", "cyan")
            api_add("  " + "─" * 60, "sep")
            for u in sm_urls[:200]:
                api_add(f"  {u}", "sec")

        tech = results.get("technologies", {})
        if tech:
            tech_add("  DETECTED TECHNOLOGIES", "cyan")
            tech_add("  " + "─" * 60, "sep")
            for k, v in sorted(tech.items()):
                if v and v not in ([], {}, None, "N/A", "Unknown", False):
                    sv2 = ", ".join(v) if isinstance(v, list) else str(v)
                    tech_add(f"  {k:<30}  {sv2}", "green")

        wp = results.get("wordpress", {})
        if wp and wp.get("is_wordpress"):
            wp_add("  WORDPRESS DETECTED", "cyan")
            wp_add("  " + "─" * 60, "sep")
            wp_add(f"  Version   :  {wp.get('version','N/A')}", "amber")
            plugins = wp.get("plugins", [])
            themes  = wp.get("themes",  [])
            if plugins:
                wp_add("", "sec")
                wp_add(f"  PLUGINS  ({len(plugins)})", "cyan")
                for p in plugins:
                    wp_add(f"  {ICONS['chevron']}  {p}", "blue")
            if themes:
                wp_add("", "sec")
                wp_add(f"  THEMES  ({len(themes)})", "cyan")
                for t in themes:
                    wp_add(f"  {ICONS['chevron']}  {t}", "purp")
            for iss in wp.get("security_issues", []):
                wp_add(f"  {ICONS['warn']}  {iss}", "red")
        else:
            wp_add("  Not a WordPress site.", "ter")

        sec_data = results.get("security", {})
        if sec_data:
            score = sec_data.get("security_score", "N/A")
            _set_stat("score", score)
            sec_add(f"  SECURITY SCORE  {score} / 100", "cyan")
            sec_add("  " + "─" * 60, "sep")
            ssl_info = sec_data.get("ssl_info", {})
            sec_add(f"  TLS / SSL    :  {ssl_info.get('enabled','N/A')}", "green")
            present = sec_data.get("security_headers", {})
            if present:
                sec_add("", "sec")
                sec_add("  PRESENT HEADERS", "green")
                for h, v in present.items():
                    sec_add(f"  {ICONS['check']}  {h:<42}  {str(v)[:60]}", "green")
            missing = sec_data.get("missing_headers", [])
            if missing:
                sec_add("", "sec")
                sec_add("  MISSING HEADERS", "red")
                for h in missing:
                    sec_add(f"  {ICONS['cross']}  {h}", "red")
            for iss in sec_data.get("issues", []):
                sec_add(f"  {ICONS['warn']}  {iss}", "amber")

        # Directory listings — populate from the final results dict as a
        # fallback whenever nothing arrived via the live on_result callback.
        # (The scanner's internal DL callback is local to
        # run_full_extraction() and reports through this results field
        # rather than the GUI callback in every code path; reading it here
        # guarantees the table always reflects what the engine actually
        # found, without altering any scanning/extraction logic.)
        if not _dl_results:
            dl_dicts = results.get("directory_listings", [])
            for i, d in enumerate(dl_dicts):
                tag = "hi" if i < 3 else ("row_a" if i % 2 == 0 else "row_b")
                dl_tree.insert("", "end", tags=(tag,), values=(
                    d.get("url", "?"),
                    d.get("status", "?"),
                    d.get("server_type", "?"),
                    d.get("file_count", 0),
                    (d.get("title") or "—")[:55],
                    (d.get("signature") or "—")[:50],
                    (d.get("discovered_at") or "")[11:19],
                ))
            if dl_dicts:
                _stat_cards["dl_found"].set(len(dl_dicts))
                _set_stat("dl", len(dl_dicts))

        try:
            from report_builder import ReportBuilder
            rpt_add(ReportBuilder(results).build_text_report())
        except Exception as ex:
            rpt_add(f"Report error: {ex}", "red")

    # ═══════════════════════════════════════════════════════════════════════
    # START / STOP / CLEAR — identical control flow to prior UI version
    # ═══════════════════════════════════════════════════════════════════════
    def _start():
        url = url_v.get().strip()
        if not url:
            messagebox.showwarning("No URL", "Enter a target URL first.")
            return
        if _running[0]:
            messagebox.showinfo("Running", "Scan already in progress.")
            return

        for rst in _all_rst:
            rst()
        for iid in dl_tree.get_children():
            dl_tree.delete(iid)
        _dl_map.clear()
        _dl_results.clear()
        for key in stat_v:
            stat_v[key].set("—")
        for card in _stat_cards.values():
            card.set("—")
        _stat_cards["dl_found"].set("0")
        _stat_cards["dl_scanned"].set("—")

        _running[0]  = True
        _start_ts[0] = _dt.datetime.now().timestamp()
        _set_status(f"Scanning {url}", "running")
        dash_progress.set_phase(f"Scanning {url}")
        _set_prog(0.02)
        _active_tab.set("dashboard")
        _update_nav()
        _tick()

        for _, key2 in TIMELINE_STEPS:
            _tl_mark(key2, "pending")

        def _worker():
            try:
                opts = {k: v.get() for k, v in scan_opts.items()}
                opts["quick_mode"]      = quick_v.get()
                opts["header_analysis"] = True
                opts["_dl_on_result"]   = _on_dl_result
                opts["_dl_on_progress"] = _on_dl_progress

                ext = WebsiteExtractor(url, verbose=False)
                _ext_ref[0] = ext
                ext._log = lambda msg: _log(msg)

                _log(f"{ICONS['target']}  Target  :  {url}", "cyan")
                _log(f"{ICONS['dot']}  Domain  :  {ext.domain_analyzer.get_registered_domain()}", "sec")
                _set_prog(0.06)
                _tl_mark("html_parse", "active")

                # Thread-count metric mirrors the ThreadPoolExecutor width
                # used internally by the scanner modules (visual only).
                root.after(0, lambda: thread_v.set(str(
                    getattr(ext, "max_workers", 10))))

                results = ext.run_full_extraction(opts)
                _set_prog(0.88)

                for _, key3 in TIMELINE_STEPS:
                    _tl_mark(key3, "done")

                root.after(0, lambda: _populate(results))
                paths = ext.save_results()
                _set_prog(1.0)
                _log(f"{ICONS['check']}  Report  :  {paths.get('text','?')}", "green")

                n_lnks = len(results.get("page_info", {}).get("links", []))
                n_ep   = len(results.get("js_files",  {}).get("all_endpoints", []))
                n_dl   = len(_dl_results)
                _log(f"{ICONS['spark']}  Done  ·  {n_lnks} links  ·  {n_ep} endpoints  ·  {n_dl} dir listings", "green")
                _set_status(
                    f"Complete  ·  {n_lnks} links  ·  {n_ep} endpoints  ·  {n_dl} dir listings",
                    "done")
                dash_progress.set_phase("Scan complete")

                root.after(0, lambda: messagebox.showinfo(
                    "Scan Complete",
                    f"✓  Reconnaissance finished\n\n"
                    f"Links         :  {n_lnks}\n"
                    f"JS Endpoints  :  {n_ep}\n"
                    f"Parameters    :  {stat_v['params'].get()}\n"
                    f"Admin / Auth  :  {stat_v['adm'].get()}\n"
                    f"Dir Listings  :  {n_dl}\n"
                    f"Security Score:  {stat_v['score'].get()}/100\n\n"
                    f"Report: {paths.get('text','')}"))
            except Exception as exc:
                import traceback
                _log(f"{ICONS['cross']}  ERROR: {exc}", "red")
                _log(traceback.format_exc(), "ter")
                _set_status(f"Error: {exc}", "error")
                dash_progress.set_phase(f"Error: {exc}")
                for _, key4 in TIMELINE_STEPS:
                    _tl_mark(key4, "skip")
            finally:
                _running[0] = False
                root.after(0, lambda: _set_prog(0))
                root.after(0, lambda: thread_v.set("0"))

        _th.Thread(target=_worker, daemon=True).start()

    def _stop():
        _running[0] = False
        _set_status("Stopped by user", "idle")
        dash_progress.set_phase("Stopped by user")
        _log(f"{ICONS['stop']}  Stopped by user", "amber")

    def _clear():
        url_v.set("")
        for rst in _all_rst:
            rst()
        for iid in dl_tree.get_children():
            dl_tree.delete(iid)
        _dl_map.clear()
        _dl_results.clear()
        for key in stat_v:
            stat_v[key].set("—")
        for card in _stat_cards.values():
            card.set("—")
        _stat_cards["dl_found"].set("0")
        _stat_cards["dl_scanned"].set("—")
        _set_status("Ready to scan", "idle")
        dash_progress.set_phase("Idle")
        _set_prog(0)
        clock_v.set("00:00")
        thread_v.set("0")
        _clear_txt(_dash_txt)
        for _, key5 in TIMELINE_STEPS:
            _tl_mark(key5, "pending")
        _active_tab.set("dashboard")
        _update_nav()

    # Late-binding command dispatch — buttons above are constructed before
    # _start/_stop/_clear exist in this scope, so they call through _cmds.
    _cmds = {"start": _start, "stop": _stop, "clear": _clear,
              "start_advanced": _run_advanced_recon}

    # Initialise navigation / first page
    _update_nav()
    root.mainloop()

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] in ['--gui', '-g']:
        gui_interface()
    else:
        try:
            import tkinter
            if len(sys.argv) == 1:
                gui_interface()
            else:
                cli_interface()
        except ImportError:
            cli_interface()
