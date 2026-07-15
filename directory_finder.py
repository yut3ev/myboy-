#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Directory Listing Finder
========================
Crawls a target website and detects all pages with directory listing enabled.
Supports Apache AutoIndex, Nginx autoindex, IIS Directory Browsing, and more.
"""

import re
import os
import csv
import json
import time
import logging
import threading
from queue import Queue, Empty
from urllib.parse import urlparse, urljoin, urldefrag
from typing import Dict, List, Set, Optional, Callable, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

import requests
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from bs4 import BeautifulSoup

logger = logging.getLogger('DirectoryFinder')


# ─────────────────────────────────────────────────────────────────────────────
# SIGNATURES — patterns that indicate an open directory listing page
# ─────────────────────────────────────────────────────────────────────────────
LISTING_SIGNATURES = [
    # Apache AutoIndex
    re.compile(r'Index of /', re.IGNORECASE),
    re.compile(r'<title>\s*Index of ', re.IGNORECASE),
    re.compile(r'Apache.*Server at', re.IGNORECASE),
    # Nginx autoindex
    re.compile(r'<title>[^<]*nginx[^<]*</title>', re.IGNORECASE),
    re.compile(r'nginx autoindex', re.IGNORECASE),
    # IIS Directory Browsing
    re.compile(r'<title>.*\- /.*</title>', re.IGNORECASE),
    re.compile(r'Microsoft-IIS', re.IGNORECASE),
    re.compile(r'iisstart\.png', re.IGNORECASE),
    # Generic listing indicators
    re.compile(r'Parent Directory', re.IGNORECASE),
    re.compile(r'\[To Parent Directory\]', re.IGNORECASE),
    re.compile(r'Directory listing for', re.IGNORECASE),
    re.compile(r'<a href="\.\.">', re.IGNORECASE),
    # lighttpd
    re.compile(r'lighttpd.*directory listing', re.IGNORECASE),
    # Python SimpleHTTP
    re.compile(r'Directory listing for /', re.IGNORECASE),
    re.compile(r'SimpleHTTP', re.IGNORECASE),
]

# HTML table/list patterns common in autoindex pages
LISTING_TABLE_PATTERNS = [
    re.compile(r'<th.*?>Last modified</th>', re.IGNORECASE),
    re.compile(r'<th.*?>Size</th>', re.IGNORECASE),
    re.compile(r'<th.*?>Description</th>', re.IGNORECASE),
    re.compile(r'href="[^"]*/".*href="[^"]*/".*href="[^"]*/"', re.DOTALL),
]

SERVER_SIGNATURES = {
    'Apache': re.compile(r'Apache', re.IGNORECASE),
    'Nginx': re.compile(r'nginx', re.IGNORECASE),
    'IIS': re.compile(r'Microsoft-IIS', re.IGNORECASE),
    'lighttpd': re.compile(r'lighttpd', re.IGNORECASE),
    'Python': re.compile(r'SimpleHTTP|Python', re.IGNORECASE),
    'Node': re.compile(r'node|express', re.IGNORECASE),
}


# ─────────────────────────────────────────────────────────────────────────────
# RESULT MODEL
# ─────────────────────────────────────────────────────────────────────────────
class DirectoryListingResult:
    def __init__(self, url: str, status: int, server: str,
                 title: str, file_count: int, server_type: str,
                 signature: str, discovered_at: str):
        self.url = url
        self.status = status
        self.server = server
        self.title = title
        self.file_count = file_count
        self.server_type = server_type
        self.signature = signature
        self.discovered_at = discovered_at

    def to_dict(self) -> Dict:
        return {
            'url': self.url,
            'status': self.status,
            'server': self.server,
            'title': self.title,
            'file_count': self.file_count,
            'server_type': self.server_type,
            'signature': self.signature,
            'discovered_at': self.discovered_at,
        }


# ─────────────────────────────────────────────────────────────────────────────
# CORE DETECTOR
# ─────────────────────────────────────────────────────────────────────────────
class DirectoryListingDetector:
    """Detects directory listing from an HTTP response."""

    @staticmethod
    def is_directory_listing(response: requests.Response) -> tuple[bool, str]:
        """Returns (is_listing, matched_signature_description)."""
        text = response.text

        # Primary: title/body signatures
        for pattern in LISTING_SIGNATURES:
            m = pattern.search(text)
            if m:
                return True, m.group(0).strip()[:80]

        # Secondary: table column patterns (need 2+ matches)
        table_hits = sum(1 for p in LISTING_TABLE_PATTERNS if p.search(text))
        if table_hits >= 2:
            return True, f'AutoIndex table pattern ({table_hits} indicators)'

        return False, ''

    @staticmethod
    def extract_metadata(url: str, response: requests.Response) -> DirectoryListingResult:
        """Extract rich metadata from a confirmed directory listing page."""
        soup = BeautifulSoup(response.text, 'html.parser')

        # Title
        title = ''
        if soup.title:
            title = (soup.title.string or '').strip()

        # Server header
        server_header = (
            response.headers.get('Server') or
            response.headers.get('server') or
            ''
        )

        # Detect server type
        server_type = 'Unknown'
        for stype, pattern in SERVER_SIGNATURES.items():
            if pattern.search(server_header) or pattern.search(response.text[:2000]):
                server_type = stype
                break

        # Count exposed files/dirs (links that look like files or dirs)
        file_count = 0
        for a in soup.find_all('a', href=True):
            href = a['href']
            # Skip parent dir, query strings, external links
            if href in ('..', '../', '/') or href.startswith('?') or href.startswith('http'):
                continue
            if href and not href.startswith('#'):
                file_count += 1

        # Matched signature
        _, sig = DirectoryListingDetector.is_directory_listing(response)

        return DirectoryListingResult(
            url=url,
            status=response.status_code,
            server=server_header,
            title=title,
            file_count=file_count,
            server_type=server_type,
            signature=sig,
            discovered_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        )


# ─────────────────────────────────────────────────────────────────────────────
# CRAWLER + SCANNER
# ─────────────────────────────────────────────────────────────────────────────
class DirectoryListingFinder:
    """
    Crawls a website and finds all directory listing pages.

    Usage:
        finder = DirectoryListingFinder(
            base_url='https://example.com',
            on_result=my_callback,      # called with DirectoryListingResult
            on_progress=progress_cb,    # called with (scanned, queued, found)
            on_log=log_cb,              # called with (level, message)
        )
        finder.start()   # non-blocking
        finder.stop()    # graceful stop
        results = finder.get_results()
    """

    def __init__(
        self,
        base_url: str,
        max_workers: int = 20,
        timeout: int = 10,
        max_depth: int = 6,
        max_urls: int = 2000,
        on_result: Optional[Callable] = None,
        on_progress: Optional[Callable] = None,
        on_log: Optional[Callable] = None,
    ):
        self.base_url = self._normalize(base_url)
        self.base_domain = urlparse(self.base_url).netloc
        self.max_workers = max_workers
        self.timeout = timeout
        self.max_depth = max_depth
        self.max_urls = max_urls

        self.on_result = on_result
        self.on_progress = on_progress
        self.on_log = on_log

        # State
        self._results: List[DirectoryListingResult] = []
        self._seen_urls: Set[str] = set()
        self._seen_result_urls: Set[str] = set()
        self._queue: Queue = Queue()
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._scan_thread: Optional[threading.Thread] = None

        self.stats = {
            'scanned': 0,
            'queued': 0,
            'found': 0,
            'errors': 0,
            'start_time': None,
            'end_time': None,
        }

        # HTTP session
        self._session = requests.Session()
        self._session.headers.update({
            'User-Agent': (
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/124.0.0.0 Safari/537.36'
            ),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        adapter = requests.adapters.HTTPAdapter(
            max_retries=urllib3.Retry(
                total=2,
                backoff_factor=0.5,
                status_forcelist=[500, 502, 503, 504],
            ),
            pool_connections=30,
            pool_maxsize=30,
        )
        self._session.mount('http://', adapter)
        self._session.mount('https://', adapter)

    # ── Public API ─────────────────────────────────────────────────────────

    def start(self):
        """Start scanning in a background thread."""
        if self._scan_thread and self._scan_thread.is_alive():
            return
        self._stop_event.clear()
        self.stats['start_time'] = time.time()
        self._scan_thread = threading.Thread(target=self._run, daemon=True)
        self._scan_thread.start()

    def stop(self):
        """Signal the scanner to stop."""
        self._stop_event.set()

    def is_running(self) -> bool:
        return self._scan_thread is not None and self._scan_thread.is_alive()

    def get_results(self) -> List[DirectoryListingResult]:
        with self._lock:
            return list(self._results)

    # ── Internal ──────────────────────────────────────────────────────────

    @staticmethod
    def _normalize(url: str) -> str:
        url = url.strip()
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        return url.rstrip('/')

    def _log(self, level: str, msg: str):
        logger.debug(f'[{level}] {msg}')
        if self.on_log:
            self.on_log(level, msg)

    def _push_progress(self):
        if self.on_progress:
            self.on_progress(
                self.stats['scanned'],
                self._queue.qsize(),
                self.stats['found'],
            )

    def _enqueue(self, url: str, depth: int):
        """Add URL to queue if not already seen and within limits."""
        url, _ = urldefrag(url)
        url = url.rstrip('/')
        if not url:
            return
        parsed = urlparse(url)
        # Stay on same domain
        if parsed.netloc and parsed.netloc != self.base_domain:
            return
        # Only HTTP(S)
        if parsed.scheme not in ('http', 'https', ''):
            return
        with self._lock:
            if url in self._seen_urls:
                return
            if len(self._seen_urls) >= self.max_urls:
                return
            self._seen_urls.add(url)
            self.stats['queued'] = len(self._seen_urls)
        self._queue.put((url, depth))

    def _fetch(self, url: str) -> Optional[requests.Response]:
        try:
            resp = self._session.get(
                url,
                timeout=self.timeout,
                verify=False,
                allow_redirects=True,
                stream=False,
            )
            return resp
        except requests.exceptions.SSLError:
            # Retry as HTTP
            try:
                http_url = url.replace('https://', 'http://', 1)
                resp = self._session.get(http_url, timeout=self.timeout, verify=False)
                return resp
            except Exception:
                return None
        except requests.exceptions.Timeout:
            self._log('WARN', f'Timeout: {url}')
            return None
        except requests.exceptions.ConnectionError:
            return None
        except Exception as e:
            self._log('ERROR', f'{url} — {e}')
            return None

    def _process_url(self, url: str, depth: int):
        """Fetch URL, check for directory listing, extract child links."""
        if self._stop_event.is_set():
            return

        resp = self._fetch(url)
        with self._lock:
            self.stats['scanned'] += 1

        if resp is None:
            with self._lock:
                self.stats['errors'] += 1
            return

        content_type = resp.headers.get('Content-Type', '')
        if 'text/html' not in content_type and 'text/' not in content_type:
            return

        # Check for directory listing
        is_listing, _ = DirectoryListingDetector.is_directory_listing(resp)
        if is_listing:
            with self._lock:
                if url not in self._seen_result_urls:
                    self._seen_result_urls.add(url)
                    result = DirectoryListingDetector.extract_metadata(url, resp)
                    self._results.append(result)
                    self.stats['found'] += 1
                    self._log('FOUND', f'Directory listing: {url} ({result.file_count} files)')
                    if self.on_result:
                        self.on_result(result)

        # Crawl child links if within depth limit
        if depth < self.max_depth and not self._stop_event.is_set():
            soup = BeautifulSoup(resp.text, 'html.parser')
            for a in soup.find_all('a', href=True):
                href = a['href'].strip()
                if not href or href.startswith(('#', 'mailto:', 'tel:', 'javascript:')):
                    continue
                child_url = urljoin(url, href)
                # Only enqueue paths that look like directories
                # (end with /, or have no extension, or are actual dirs)
                parsed_child = urlparse(child_url)
                path = parsed_child.path
                if (
                    path.endswith('/')
                    or not os.path.splitext(path)[1]  # no extension
                    or path.endswith(('.php', '.asp', '.aspx', '.html', '.htm'))
                ):
                    self._enqueue(child_url, depth + 1)

    def _run(self):
        """Main scan loop."""
        self._log('INFO', f'Starting directory listing scan: {self.base_url}')
        self._enqueue(self.base_url, 0)

        # Also enqueue common directory paths immediately
        common_dirs = [
            'uploads', 'files', 'images', 'assets', 'static', 'media',
            'backup', 'backups', 'logs', 'temp', 'tmp', 'cache',
            'downloads', 'data', 'content', 'public', 'private',
            'admin', 'includes', 'scripts', 'css', 'js', 'fonts',
            'wp-content/uploads', 'wp-content', 'wp-includes',
            'storage', 'archive', 'old', 'new', 'test', 'dev',
            'api', 'src', 'lib', 'vendor', 'node_modules', 'dist',
            '.git', '.svn', '.env', 'config', 'configs', 'conf',
        ]
        for d in common_dirs:
            self._enqueue(f'{self.base_url}/{d}/', 1)
            self._enqueue(f'{self.base_url}/{d}', 1)

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {}

            while not self._stop_event.is_set():
                # Submit new work
                while len(futures) < self.max_workers * 3:
                    try:
                        url, depth = self._queue.get_nowait()
                        fut = executor.submit(self._process_url, url, depth)
                        futures[fut] = url
                    except Empty:
                        break

                if not futures:
                    # Nothing left to do
                    time.sleep(0.1)
                    if self._queue.empty():
                        break
                    continue

                # Collect completed futures
                done = []
                for fut in list(futures):
                    if fut.done():
                        done.append(fut)
                        try:
                            fut.result()
                        except Exception as e:
                            self._log('ERROR', str(e))
                for fut in done:
                    del futures[fut]

                self._push_progress()
                time.sleep(0.01)

            # Wait for remaining
            for fut in futures:
                try:
                    fut.result(timeout=5)
                except Exception:
                    pass

        self.stats['end_time'] = time.time()
        elapsed = self.stats['end_time'] - (self.stats['start_time'] or time.time())
        self._log('INFO', (
            f'Scan complete — {self.stats["scanned"]} URLs scanned, '
            f'{self.stats["found"]} directory listings found '
            f'in {elapsed:.1f}s'
        ))
        self._push_progress()


# ─────────────────────────────────────────────────────────────────────────────
# EXPORT HELPERS
# ─────────────────────────────────────────────────────────────────────────────
class DirectoryListingExporter:
    """Export results to TXT, CSV, and JSON."""

    @staticmethod
    def export_txt(results: List[DirectoryListingResult], path: str) -> str:
        os.makedirs(os.path.dirname(path) if os.path.dirname(path) else '.', exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write('=' * 70 + '\n')
            f.write('  DIRECTORY LISTING FINDER — RESULTS\n')
            f.write(f'  Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n')
            f.write('=' * 70 + '\n\n')
            f.write(f'Total findings: {len(results)}\n\n')
            for i, r in enumerate(results, 1):
                f.write(f'[{i}] {r.url}\n')
                f.write(f'    Status      : {r.status}\n')
                f.write(f'    Server      : {r.server or "N/A"}\n')
                f.write(f'    Server Type : {r.server_type}\n')
                f.write(f'    Title       : {r.title or "N/A"}\n')
                f.write(f'    Files/Dirs  : {r.file_count}\n')
                f.write(f'    Signature   : {r.signature}\n')
                f.write(f'    Discovered  : {r.discovered_at}\n')
                f.write('\n')
        return path

    @staticmethod
    def export_csv(results: List[DirectoryListingResult], path: str) -> str:
        os.makedirs(os.path.dirname(path) if os.path.dirname(path) else '.', exist_ok=True)
        fieldnames = ['url', 'status', 'server', 'server_type', 'title',
                      'file_count', 'signature', 'discovered_at']
        with open(path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in results:
                writer.writerow(r.to_dict())
        return path

    @staticmethod
    def export_json(results: List[DirectoryListingResult], path: str) -> str:
        os.makedirs(os.path.dirname(path) if os.path.dirname(path) else '.', exist_ok=True)
        data = {
            'meta': {
                'generated': datetime.now().isoformat(),
                'total': len(results),
            },
            'results': [r.to_dict() for r in results],
        }
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return path
