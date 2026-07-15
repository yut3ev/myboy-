"""
constants.py — ReconSuite Pro UI constants
============================================
Non-visual UI constants: icon glyphs, navigation structure, and the
reconnaissance module list shown on the "Target & Run" page.

This module has no knowledge of scanning, extraction, or networking logic —
it only describes what the UI displays and how it's organized. The actual
scan option *keys* here (e.g. "js_extract") must match the option dict keys
consumed by WebsiteExtractor.run_full_extraction() in main.py — they are
NOT renamed or reorganized from the previous UI version.
"""

# ══════════════════════════════════════════════════════════════════════════
# APPLICATION IDENTITY
# ══════════════════════════════════════════════════════════════════════════
APP_NAME    = "ReconSuite Pro"
APP_VERSION = "v7.0"
APP_TITLE   = f"{APP_NAME}"

WINDOW_SIZE = "1440x920"
WINDOW_MIN  = (1180, 740)

# ══════════════════════════════════════════════════════════════════════════
# ICON GLYPHS  (unicode — no external icon font / image dependency)
# ══════════════════════════════════════════════════════════════════════════
ICONS = {
    "logo":     "◈",  "home":    "⌂",  "target":  "⊕",
    "link":     "⛓",  "js":      "⟨⟩", "param":   "⁋",
    "admin":    "⬡",  "api":     "◎",  "folder":  "▤",
    "tech":     "◉",  "wp":      "⊛",  "shield":  "⬟",
    "report":   "≡",  "log":     "⌥",  "search":  "⌕",
    "start":    "▶",  "stop":    "◼",  "clear":   "↺",
    "copy":     "⎘",  "export":  "↑",  "check":   "✓",
    "cross":    "✗",  "warn":    "▲",  "info":    "ℹ",
    "arrow":    "→",  "dot":     "●",  "ring":    "○",
    "clock":    "◷",  "spark":   "✦",  "chevron": "›",
    "cpu":      "▣",  "memory":  "▥",  "thread":  "⋔",
    "settings": "⚙",  "globe":   "⊙",  "lock":    "⊝",
}

# ══════════════════════════════════════════════════════════════════════════
# SIDEBAR NAVIGATION STRUCTURE
# ══════════════════════════════════════════════════════════════════════════
# Each entry: (icon_key, label, page_key, badge_stat_key_or_None)
# page_key values match the internal page dict used by the page-switcher.
# badge_stat_key values (when set) reference stat_v[...] StringVars.
# ══════════════════════════════════════════════════════════════════════════
# PHASE 3 — ADVANCED ANALYSIS MODULE DEFINITIONS
# ══════════════════════════════════════════════════════════════════════════
# (option_key, default_enabled, label, description)
# option_key MUST match the recon_engine module registry name exactly.
ADV_MODULE_DEFS = [
    ("cookies",       True, "Cookie Analyzer",       "HttpOnly/Secure/SameSite audit"),
    ("cors",          True, "CORS Analyzer",          "Access-Control-* misconfig checks"),
    ("csp",           True, "CSP Analyzer",           "Content-Security-Policy parsing"),
    ("http_methods",  True, "HTTP Methods",           "Discover supported HTTP verbs"),
    ("manifest",      True, "Manifest Scanner",       "PWA manifest.json detection"),
    ("sourcemap",     True, "SourceMap Scanner",      "Exposed *.js.map detection"),
    ("api_discovery", True, "GraphQL/OpenAPI Detect", "Swagger/OpenAPI/GraphQL discovery"),
    ("cloud",         True, "Cloud Detection",        "Hosting/CDN/cloud provider ID"),
    ("contacts",      True, "Contact Extraction",     "Emails, phones, social profiles"),
]

# Sidebar nav entries for the Phase 3 dedicated module pages.
# (icon_key, label, page_key)
PHASE3_NAV_ITEMS = [
    ("shield",  "Cookie Analyzer",        "mod_cookies"),
    ("shield",  "CORS Analyzer",          "mod_cors"),
    ("shield",  "CSP Analyzer",           "mod_csp"),
    ("settings","HTTP Methods",           "mod_http_methods"),
    ("wp",      "Manifest Scanner",       "mod_manifest"),
    ("folder",  "SourceMap Scanner",      "mod_sourcemap"),
    ("api",     "GraphQL/OpenAPI Detect", "mod_api_discovery"),
    ("globe",   "Cloud Detection",        "mod_cloud"),
    ("log",     "Contact Extraction",     "mod_contacts"),
]

NAV_SECTIONS = [
    ("SCAN", [
        ("home",   "Dashboard",     "dashboard", None),
        ("target", "Target & Run",  "scan",      None),
    ]),
    ("RESULTS", [
        ("link",   "Links",         "links",     "links"),
        ("js",     "JS & Endpoints","js",        "ep"),
        ("param",  "Parameters",    "params",    "params"),
        ("admin",  "Admin & Auth",  "admin",     "adm"),
        ("api",    "APIs",          "api",       "api"),
        ("folder", "Dir Listings",  "dirlist",   "dl"),
    ]),
    ("ANALYSIS", [
        ("tech",   "Technologies",  "tech",      None),
        ("wp",     "WordPress",     "wp",        None),
        ("shield", "Security",      "security",  "score"),
        ("report", "Full Report",   "report",    None),
    ]),
    ("ACTIVITY", [
        ("log",    "Live Log",      "log",       None),
    ]),
    ("ADVANCED RECON", [
        ("spark",  "Recon Modules", "advanced_recon", None),
    ]),
    ("PHASE 3 ANALYSIS", [
        (icon_key, label, page_key, None) for icon_key, label, page_key in PHASE3_NAV_ITEMS
    ]),
]

# ══════════════════════════════════════════════════════════════════════════
# SCAN MODULE DEFINITIONS  (Target & Run page checkboxes)
# ══════════════════════════════════════════════════════════════════════════
# (option_key, default_enabled, label, description)
# option_key MUST match the keys read by WebsiteExtractor.run_full_extraction()
# — these are not renamed from the previous UI version.
MODULE_DEFS = [
    ("js_extract",             True, "JavaScript",   "JS files & endpoints"),
    ("admin_scan",             True, "Admin Panels",  "Admin interfaces"),
    ("login_scan",             True, "Login Forms",   "Auth form detection"),
    ("wordpress_scan",         True, "WordPress",     "Plugins, themes, CVEs"),
    ("shell_scan",             True, "Web Shells",    "Uploaded shell detection"),
    ("parameter_discover",     True, "Parameters",    "URL & form parameters"),
    ("security_analysis",      True, "Security",      "Headers, CSP, TLS"),
    ("asset_extract",          True, "Assets",        "CSS, images, fonts"),
    ("robots_parse",           True, "robots.txt",    "Crawl directives"),
    ("sitemap_parse",          True, "Sitemap",       "XML sitemap parsing"),
    ("technology_detect",      True, "Technologies",  "Framework detection"),
    ("html_parse",             True, "HTML",          "Page structure"),
    ("directory_listing_scan", True, "Dir Listing",   "Open directory scan"),
]

# ══════════════════════════════════════════════════════════════════════════
# DASHBOARD PROGRESS TIMELINE STEPS
# ══════════════════════════════════════════════════════════════════════════
# (display_name, option_key) — option_key is used purely to mark
# pending/active/done/skip state; it mirrors module keys above.
TIMELINE_STEPS = [
    ("HTML",     "html_parse"),
    ("JS",       "js_extract"),
    ("Params",   "parameter_discover"),
    ("Admin",    "admin_scan"),
    ("APIs",     "sitemap_parse"),
    ("Security", "security_analysis"),
    ("DirScan",  "directory_listing_scan"),
]


# (icon_key, label, stat_key, color_attr_on_Colors)
DASHBOARD_STATS = [
    ("link",   "LINKS",        "links",  "INFO"),
    ("js",     "ENDPOINTS",    "ep",     "PURPLE"),
    ("param",  "PARAMETERS",   "params", "SUCCESS"),
    ("admin",  "ADMIN / AUTH", "adm",    "WARNING"),
    ("folder", "DIR LISTINGS", "dl",     "DANGER"),
    ("shield", "SEC SCORE",    "score",  "ACCENT"),
]
