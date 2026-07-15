#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Website Comprehensive Extractor - Core Modules
==============================================
Core extraction modules for website analysis, indexing, and endpoint discovery.
"""

import re
import os
import json
import time
import hashlib
import logging
import warnings
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from urllib.parse import urlparse, urljoin, urlunparse
from collections import defaultdict
from typing import Dict, List, Set, Tuple, Optional, Any
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from bs4 import BeautifulSoup
import tldextract

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('CoreModules')


# ============================================================================
# SESSION MANAGER - Custom requests session with optimized headers
# ============================================================================
class SessionManager:
    """Manage HTTP sessions with custom headers and retry logic."""
    
    def __init__(self, timeout: int = 30, retries: int = 3):
        self.timeout = timeout
        self.retries = retries
        self._checked_urls = {}
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9,ar;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        # Retry adapter
        adapter = requests.adapters.HTTPAdapter(
            max_retries=retries,
            pool_connections=50,
            pool_maxsize=50
        )
        self.session.mount('http://', adapter)
        self.session.mount('https://', adapter)
    
    def get(self, url: str, **kwargs) -> Optional[requests.Response]:
        """GET request with error handling."""
        cache_key = url + json.dumps(kwargs, sort_keys=True, default=str)[:100]
        if cache_key in self._checked_urls:
            return self._checked_urls[cache_key]
        try:
            kwargs.setdefault('timeout', self.timeout)
            kwargs['verify'] = False
            resp = self.session.get(url, **kwargs)
            self._checked_urls[cache_key] = resp
            return resp
        except requests.exceptions.RequestException as e:
            logger.debug(f"GET failed for {url}: {e}")
            return None
    
    def post(self, url: str, **kwargs) -> Optional[requests.Response]:
        """POST request with error handling."""
        try:
            kwargs.setdefault('timeout', self.timeout)
            kwargs['verify'] = False
            resp = self.session.post(url, **kwargs)
            return resp
        except requests.exceptions.RequestException as e:
            logger.debug(f"POST failed for {url}: {e}")
            return None
    
    def close(self):
        self.session.close()


# ============================================================================
# DNS & DOMAIN ANALYZER
# ============================================================================
class DomainAnalyzer:
    """Analyze domain structure and extract subdomains."""
    
    def __init__(self, url: str):
        self.url = url
        self.parsed = urlparse(url)
        self.extracted = tldextract.extract(url)
        self.domain = self.extracted.registered_domain
        self.subdomain = self.extracted.subdomain
        self.base_url = f"{self.parsed.scheme}://{self.parsed.netloc}"
    
    def get_full_domain(self) -> str:
        return self.parsed.netloc
    
    def get_registered_domain(self) -> str:
        return self.domain
    
    def get_scheme(self) -> str:
        return self.parsed.scheme
    
    def get_port(self) -> int:
        return self.parsed.port or (443 if self.parsed.scheme == 'https' else 80)
    
    def get_path(self) -> str:
        return self.parsed.path or '/'


# ============================================================================
# HTML PARSER - Extract links, meta, scripts, etc.
# ============================================================================
class HTMLParser:
    """Parse HTML content and extract various elements."""
    
    @staticmethod
    def parse_html(html_content: str, base_url: str = '') -> Dict[str, Any]:
        """Parse HTML and extract comprehensive information."""
        soup = BeautifulSoup(html_content, 'html.parser')
        
        result = {
            'title': '',
            'meta_tags': {},
            'links': [],
            'internal_links': [],
            'external_links': [],
            'js_files': [],
            'css_files': [],
            'images': [],
            'forms': [],
            'tables': [],
            'comments': [],
            'headers': [],
            'iframes': [],
            'scripts': [],
            'params_in_urls': [],
            'hidden_inputs': [],
            'viewport': '',
            'charset': '',
            'language': '',
            'author': '',
            'description': '',
            'keywords': '',
            'og_tags': {},
            'canonical': '',
            'robots': '',
            'sitemaps': [],
        }
        
        # Title
        if soup.title:
            result['title'] = soup.title.string or ''
        
        # Meta tags
        for meta in soup.find_all('meta'):
            name = meta.get('name', '') or meta.get('property', '') or meta.get('http-equiv', '')
            content = meta.get('content', '')
            if name:
                result['meta_tags'][name] = content
        
        # Specific meta fields
        result['description'] = result['meta_tags'].get('description', '')
        result['keywords'] = result['meta_tags'].get('keywords', '')
        result['author'] = result['meta_tags'].get('author', '')
        result['viewport'] = result['meta_tags'].get('viewport', '')
        result['charset'] = result['meta_tags'].get('charset', '')
        result['robots'] = result['meta_tags'].get('robots', '')
        
        # Open Graph tags
        for key, value in result['meta_tags'].items():
            if key.startswith('og:') or key.startswith('twitter:'):
                result['og_tags'][key] = value
        
        # Canonical
        canonical = soup.find('link', rel='canonical')
        if canonical:
            result['canonical'] = canonical.get('href', '')
        
        # Language
        if soup.html:
            result['language'] = soup.html.get('lang', '')
        
        # All links
        parsed_base = urlparse(base_url)
        for link in soup.find_all('a', href=True):
            href = link['href']
            full_url = urljoin(base_url, href)
            parsed_href = urlparse(full_url)
            link_data = {
                'url': full_url,
                'text': link.get_text(strip=True),
                'href': href,
                'class': link.get('class', []),
                'id': link.get('id', ''),
            }
            result['links'].append(link_data)
            
            if parsed_href.netloc == parsed_base.netloc:
                result['internal_links'].append(full_url)
            else:
                result['external_links'].append(full_url)
        
        # JavaScript files
        for script in soup.find_all('script', src=True):
            src = script['src']
            full_src = urljoin(base_url, src)
            result['js_files'].append({
                'url': full_src,
                'src': src,
                'async': script.get('async', False),
                'defer': script.get('defer', False),
            })
        
        # Inline scripts
        for script in soup.find_all('script'):
            if not script.get('src'):
                content = script.string or ''
                if content.strip():
                    result['scripts'].append(content.strip()[:2000])  # Limit size
        
        # CSS files
        for css in soup.find_all('link', rel='stylesheet'):
            href = css.get('href', '')
            full_href = urljoin(base_url, href)
            result['css_files'].append({
                'url': full_href,
                'href': href,
                'media': css.get('media', 'all'),
            })
        
        # Images
        for img in soup.find_all('img', src=True):
            src = img['src']
            full_src = urljoin(base_url, src)
            result['images'].append({
                'url': full_src,
                'src': src,
                'alt': img.get('alt', ''),
                'class': img.get('class', []),
            })
        
        # Forms
        for form in soup.find_all('form'):
            form_data = {
                'action': form.get('action', ''),
                'method': form.get('method', 'GET').upper(),
                'enctype': form.get('enctype', ''),
                'class': form.get('class', []),
                'id': form.get('id', ''),
                'inputs': [],
            }
            for inp in form.find_all(['input', 'select', 'textarea']):
                input_data = {
                    'type': inp.get('type', inp.name),
                    'name': inp.get('name', ''),
                    'id': inp.get('id', ''),
                    'placeholder': inp.get('placeholder', ''),
                    'required': inp.get('required', False),
                    'value': inp.get('value', ''),
                }
                form_data['inputs'].append(input_data)
                
                if inp.get('type') == 'hidden':
                    result['hidden_inputs'].append({
                        'name': inp.get('name', ''),
                        'value': inp.get('value', ''),
                    })
            result['forms'].append(form_data)
        
        # Tables
        for table in soup.find_all('table'):
            table_data = {
                'id': table.get('id', ''),
                'class': table.get('class', []),
                'headers': [],
                'rows': [],
            }
            for th in table.find_all('th'):
                table_data['headers'].append(th.get_text(strip=True))
            for tr in table.find_all('tr'):
                row_data = []
                for td in tr.find_all(['td', 'th']):
                    row_data.append(td.get_text(strip=True))
                if row_data:
                    table_data['rows'].append(row_data)
            result['tables'].append(table_data)
        
        # HTML Comments
        for comment in soup.find_all(string=lambda text: isinstance(text, str) and '<!--' in str(text)):
            if isinstance(comment, str):
                result['comments'].append(comment.strip())
        
        # Headers (h1-h6)
        for i in range(1, 7):
            for header in soup.find_all(f'h{i}'):
                result['headers'].append({
                    'level': i,
                    'text': header.get_text(strip=True),
                    'id': header.get('id', ''),
                })
        
        # IFrames
        for iframe in soup.find_all('iframe'):
            result['iframes'].append({
                'src': iframe.get('src', ''),
                'id': iframe.get('id', ''),
                'class': iframe.get('class', []),
                'name': iframe.get('name', ''),
            })
        
        # Extract parameters from URLs
        for link_data in result['links']:
            parsed_link = urlparse(link_data['url'])
            if parsed_link.query:
                for param in parsed_link.query.split('&'):
                    if '=' in param:
                        key = param.split('=')[0]
                        result['params_in_urls'].append({
                            'key': key,
                            'full_param': param,
                            'source_url': link_data['url'],
                        })
        
        # Sitemaps
        for link in soup.find_all('a'):
            href = link.get('href', '')
            if 'sitemap' in href.lower() or 'robots' in href.lower():
                full_url = urljoin(base_url, href)
                result['sitemaps'].append(full_url)
        
        # Try common sitemap paths
        common_sitemaps = ['sitemap.xml', 'sitemap.xml.gz', 'robots.txt']
        for path in common_sitemaps:
            sitemap_url = urljoin(base_url, path)
            result['sitemaps'].append(sitemap_url)
        
        return result
    
    @staticmethod
    def extract_js_endpoints(js_content: str) -> List[Dict[str, Any]]:
        """Extract API endpoints and URLs from JavaScript content."""
        endpoints = []
        
        # Common API patterns
        patterns = [
            # fetch/axios patterns
            r'["\'](?:https?://)?(?:[a-zA-Z0-9\-\.]+)?(?:/api/\S+?)["\']',
            r'["\'](?:/api/\S+?)["\']',
            # URL patterns in JS
            r'["\'](?:https?://)?(?:[a-zA-Z0-9\-\.]+)?(?:/\S+/?(?:api|service|ajax|rest|graphql|rpc|endpoint|handler|controller|action|route|path|url|uri|href|src|action)\S+?)["\']',
            # Endpoint definitions
            r'(?:endpoint|apiUrl|baseUrl|basePath)\s*[:=]\s*["\']([^"\']+)["\']',
            # AJAX URLs
            r'(?:url|href)\s*[:=]\s*["\'](/[^"\']*\S+)["\']',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, js_content, re.IGNORECASE)
            for match in matches:
                url = match.strip()
                if len(url) > 5 and not url.startswith('<'):
                    endpoints.append({
                        'endpoint': url,
                        'type': 'js_extracted',
                        'source': 'javascript',
                    })
        
        return endpoints


# ============================================================================
# ENDPOINT DISCOVERY
# ============================================================================
class EndpointDiscovery:
    """Discover endpoints, parameters, and API routes."""
    
    # Common endpoint patterns
    COMMON_ENDPOINTS = [
        'api', 'rest', 'graphql', 'ajax', 'json', 'xml',
        'ws', 'wss', 'socket', 'websocket',
        'service', 'services', 'endpoint', 'endpoints',
        'handler', 'controller', 'route', 'routes',
        'action', 'dispatch', 'request', 'response',
        'v1', 'v2', 'v3', 'api/v1', 'api/v2', 'api/v3',
        'rpc', 'gql', 'sdk', 'lib',
    ]
    
    # Common admin/backend paths
    ADMIN_PATHS = [
        'admin', 'admin/login', 'admin/dashboard', 'admin/panel',
        'administrator', 'administrator/login', 'administrator/index',
        'wp-admin', 'wp-admin/', 'wp-admin/admin-ajax.php',
        'wp-login.php', 'wp-json',
        'dashboard', 'control-panel', 'cp', 'controlpanel',
        'manager', 'management', 'manage',
        'backend', 'back-office', 'backoffice',
        'console', 'portal', 'cpanel', 'c-panel',
        'login', 'signin', 'sign-in', 'auth', 'authentication',
        'user/login', 'user/signin', 'account/login',
        'panel', 'admin-panel', 'adminpanel',
        'cms', 'content-manager', 'content-management',
        'editor', 'editorial', 'publish',
    ]
    
    # Common PHP files
    PHP_FILES = [
        'index.php', 'login.php', 'admin.php', 'config.php',
        'connect.php', 'db.php', 'database.php', 'wp-config.php',
        'wp-login.php', 'admin.php', 'ajax.php', 'api.php',
        'auth.php', 'login.php', 'register.php', 'upload.php',
        'shell.php', 'cmd.php', 'webshell.php', 'c99.php', 'r57.php',
    ]
    
    # Common ASP/ASPX files
    ASP_FILES = [
        'default.aspx', 'login.aspx', 'admin.aspx', 'web.config',
        'global.asax', 'startup.cs', 'program.cs', 'controller.cs',
    ]
    
    # Common dashboard paths
    DASHBOARD_PATHS = [
        'dashboard', 'dashboard.php', 'dashboard/index',
        'admin/dashboard', 'user/dashboard',
        'panel', 'panel/dashboard', 'main', 'home',
        'index', 'main-page', 'overview', 'summary',
        'analytics', 'reports', 'stats', 'statistics',
        'monitoring', 'status', 'health', 'healthcheck',
    ]
    
    # Shell detection patterns
    SHELL_PATTERNS = [
        'shell', 'cmd', 'cmdasp', 'c99', 'r57', 'webshell',
        'phpshell', 'backdoor', 'exploit', 'hack',
        'p0wny', 'b374k', 'alfa', 'marion', 'wso',
        'priv8', 'killer', 'deface', 'upload',
    ]
    
    @staticmethod
    def check_path(session: SessionManager, base_url: str, path: str) -> Dict[str, Any]:
        """Check if a path exists on the website."""
        url = urljoin(base_url, path)
        result = {
            'url': url,
            'path': path,
            'status': None,
            'found': False,
            'content_type': '',
            'size': 0,
        }
        
        try:
            resp = session.get(url, timeout=5, allow_redirects=False)
            result['status'] = resp.status_code
            result['content_type'] = resp.headers.get('Content-Type', '')
            result['size'] = len(resp.content)
            
            # Check if it's a valid page (not 404, not redirect to login)
            if resp.status_code in [200, 301, 302, 303, 307, 308, 401, 403]:
                result['found'] = True
            elif resp.status_code == 404:
                result['found'] = False
        except:
            pass
        
        return result
    
    @classmethod
    def scan_admin_panels(cls, session: SessionManager, base_url: str, max_paths: int = 60) -> List[Dict[str, Any]]:
        """Scan for admin panels and login pages."""
        results = []
        all_paths = cls.ADMIN_PATHS + cls.DASHBOARD_PATHS + cls.PHP_FILES + cls.ASP_FILES
        # Limit to avoid too many requests
        all_paths = all_paths[:max_paths]
        
        # Also add common variations
        variations = []
        for path in all_paths:
            for ext in ['', '.php', '.aspx', '.html', '.htm']:
                if not path.endswith(ext):
                    variations.append(path + ext)
        
        # Add common admin subdomains
        admin_subs = [
            'admin.', 'panel.', 'dashboard.', 'cp.', 'cpanel.',
            'console.', 'manager.', 'portal.', 'login.', 'auth.',
        ]
        
        parsed = urlparse(base_url)
        for sub in admin_subs:
            subdomain_url = f"{parsed.scheme}://{sub}{parsed.netloc}"
            results.append({
                'url': subdomain_url,
                'path': sub,
                'type': 'admin_subdomain',
                'status': 'pending',
            })
        
        # Scan paths using concurrent requests
        unique_paths = list(set(variations))[:80]  # Limit paths
        
        def check_single(path: str) -> Dict[str, Any]:
            result = cls.check_path(session, base_url, path)
            if result['found']:
                result['type'] = 'admin_panel' if 'admin' in path.lower() else 'dashboard'
            return result
        
        with ThreadPoolExecutor(max_workers=15) as executor:
            futures = [executor.submit(check_single, p) for p in unique_paths]
            for f in as_completed(futures):
                try:
                    r = f.result(timeout=10)
                    if r.get('found'):
                        results.append(r)
                except:
                    pass
        
        return results
    
    @classmethod
    def scan_shells(cls, session: SessionManager, base_url: str, max_workers: int = 15) -> List[Dict[str, Any]]:
        """Scan for potential web shells using concurrent requests."""
        shell_extensions = ['.php', '.asp', '.aspx', '.jsp', '.cgi', '.pl']
        
        # Limit shell patterns to most common
        limited_patterns = cls.SHELL_PATTERNS[:12]  # Only check most common
        
        paths = []
        for pattern in limited_patterns:
            for ext in shell_extensions[:3]:  # Only .php, .asp, .aspx
                paths.append(f"{pattern}{ext}")
        
        def check_single(path: str) -> Dict[str, Any]:
            result = cls.check_path(session, base_url, path)
            if result['found']:
                result['type'] = 'potential_shell'
            return result
        
        results = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(check_single, p) for p in paths]
            for f in as_completed(futures):
                try:
                    r = f.result(timeout=10)
                    if r.get('found'):
                        results.append(r)
                except:
                    pass
        
        return results
    
    @classmethod
    def scan_uploads(cls, session: SessionManager, base_url: str, max_workers: int = 15) -> List[Dict[str, Any]]:
        """Scan common upload directories using concurrent requests."""
        upload_paths = [
            'uploads', 'upload', 'files', 'images', 'assets',
            'static', 'media', 'content', 'temp', 'tmp',
            'cache', 'logs', 'backup', 'backups',
            'wp-content/uploads', 'wp-includes', 'wp-content',
        ]
        
        def check_single(path: str) -> Dict[str, Any]:
            result = cls.check_path(session, base_url, path)
            result['type'] = 'upload_directory'
            return result
        
        results = []
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(check_single, p) for p in upload_paths]
            for f in as_completed(futures):
                try:
                    results.append(f.result(timeout=10))
                except:
                    pass
        
        return results
    
    @classmethod
    def scan_api_endpoints(cls, session: SessionManager, base_url: str) -> List[Dict[str, Any]]:
        """Scan for common API endpoints."""
        api_paths = [
            'api', 'api/', 'api/v1', 'api/v2', 'api/v3',
            'rest', 'rest/', 'rest/api', 'rest/v1',
            'graphql', 'graphql/', 'gql',
            'json', 'json/', 'xml', 'xml/',
            'ws', 'ws/', 'wss', 'websocket',
            'rpc', 'rpc/', 'endpoint', 'endpoints',
            'service', 'service/', 'services', 'services/',
            'handler', 'handler/', 'controller', 'controllers',
            'route', 'routes', 'ajax', 'ajax/',
        ]
        
        # Add common framework API patterns
        framework_paths = [
            # Laravel
            'api/user', 'api/auth', 'api/sanctum', 'api/passport',
            'laravel', 'laravel-admin',
            # Django
            'admin/', 'django-admin', 'django/',
            'api/v1/accounts', 'api/v1/users',
            # WordPress REST API
            'wp-json/wp/v2/posts', 'wp-json/wp/v2/pages',
            'wp-json/wp/v2/users', 'wp-json/wp/v2/media',
            'wp-json/wp/v2/categories', 'wp-json/wp/v2/tags',
            'wp-json/wp/v2/comments', 'wp-json/wp/v2/types',
            # Generic
            'api/auth/login', 'api/auth/register', 'api/auth/logout',
            'api/user/profile', 'api/user/settings',
            'api/products', 'api/orders', 'api/categories',
            'api/search', 'api/upload', 'api/download',
        ]
        
        all_paths = api_paths + framework_paths
        
        # Limit API paths to most important ones
        limited_paths = all_paths[:40]
        
        def check_single(path: str) -> Dict[str, Any]:
            result = cls.check_path(session, base_url, path)
            if result['found']:
                result['type'] = 'api_endpoint'
            return result
        
        results = []
        with ThreadPoolExecutor(max_workers=15) as executor:
            futures = [executor.submit(check_single, p) for p in limited_paths]
            for f in as_completed(futures):
                try:
                    r = f.result(timeout=10)
                    if r.get('found'):
                        results.append(r)
                except:
                    pass
        
        return results
    
    @classmethod
    def scan_config_files(cls, session: SessionManager, base_url: str) -> List[Dict[str, Any]]:
        """Scan for configuration and sensitive files."""
        config_paths = [
            '.env', '.env.local', '.env.production',
            'wp-config.php', 'wp-config.php.bak', 'wp-config.php.save',
            'config.php', 'config.json', 'config.yml', 'config.yaml',
            'config.xml', 'database.yml', 'database.json',
            '.htaccess', '.htpasswd', '.git/config', '.git/HEAD',
            'web.config', 'app.config', 'composer.json',
            'package.json', 'npm-debug.log', 'server.js',
            'Dockerfile', 'docker-compose.yml', '.dockerignore',
            'phpinfo.php', 'info.php', 'php.ini',
            'test.php', 'debug.php', 'error_log',
            '.svn/entries', '.svn/all-wcprops',
            '.DS_Store', 'Thumbs.db', 'desktop.ini',
            'crossdomain.xml', 'clientaccesspolicy.xml',
            'manifest.json', 'service-worker.js', 'sw.js',
        ]
        
        # Limit config paths to most common
        limited_paths = config_paths[:20]
        
        def check_single(path: str) -> Dict[str, Any]:
            result = cls.check_path(session, base_url, path)
            if result['found']:
                result['type'] = 'config_file'
            return result
        
        results = []
        with ThreadPoolExecutor(max_workers=15) as executor:
            futures = [executor.submit(check_single, p) for p in limited_paths]
            for f in as_completed(futures):
                try:
                    r = f.result(timeout=10)
                    if r.get('found'):
                        results.append(r)
                except:
                    pass
        
        return results


# ============================================================================
# TECHNOLOGY DETECTOR
# ============================================================================
class TechnologyDetector:
    """Detect technologies used by the website."""
    
    # WordPress patterns
    WP_PATTERNS = [
        'wp-content', 'wp-includes', 'wp-admin', 'wp-login.php',
        'wp-json', 'wp-cron.php', 'wp-links-opml.php',
        'xmlrpc.php', '/wp-content/', '/wp-includes/',
        '/wp-admin/', 'generator" content="WordPress',
        'WordPress', 'wordpress', 'WP Engine',
        'wp-emoji-release', 'wp-embed.min.js',
    ]
    
    # Laravel patterns
    LARAVEL_PATTERNS = [
        'laravel', 'Laravel', 'XSRF-TOKEN', 'laravel_session',
        'X-Powered-By: Laravel',
    ]
    
    # Django patterns
    DJANGO_PATTERNS = [
        'django', 'Django', 'csrftoken', 'django_language',
        'X-Frame-Options: DENY',
    ]
    
    # React patterns
    REACT_PATTERNS = [
        'react', 'React', '__react', 'react-dom',
        'data-reactroot', 'data-reactid',
    ]
    
    # Angular patterns
    ANGULAR_PATTERNS = [
        'angular', 'Angular', 'ng-app', 'ng-controller',
        'ng-model', 'ng-repeat', 'ng-if',
    ]
    
    # Vue.js patterns
    VUE_PATTERNS = [
        'vue', 'Vue', '__vue__', 'vue-router',
        'data-v-',
    ]
    
    # Drupal patterns
    DRUPAL_PATTERNS = [
        'drupal', 'Drupal', '/sites/', 'Drupal.settings',
        'generator" content="Drupal',
    ]
    
    # Joomla patterns
    JOOMLA_PATTERNS = [
        'joomla', 'Joomla', '/components/', '/modules/',
        '/templates/', 'generator" content="Joomla',
    ]
    
    # Magento patterns
    MAGENTO_PATTERNS = [
        'magento', 'Magento', '/media/', '/skin/',
        'Mage::',
    ]
    
    @staticmethod
    def detect(html_content: str, headers: Dict, js_files: List) -> Dict[str, Any]:
        """Detect all technologies used by the website."""
        detected = {
            'cms': None,
            'framework': None,
            'frontend': [],
            'server': '',
            'language': '',
            'database': None,
            'technologies': [],
        }
        
        content_lower = html_content.lower()
        headers_str = json.dumps(headers).lower()
        js_content = ' '.join([str(j).lower() for j in js_files[:50]])
        full_content = content_lower + ' ' + headers_str + ' ' + js_content
        
        # Detect CMS
        for pattern in TechnologyDetector.WP_PATTERNS:
            if pattern.lower() in full_content:
                detected['cms'] = 'WordPress'
                detected['technologies'].append('WordPress')
                break
        
        for pattern in TechnologyDetector.DRUPAL_PATTERNS:
            if pattern.lower() in full_content:
                detected['cms'] = 'Drupal'
                detected['technologies'].append('Drupal')
                break
        
        for pattern in TechnologyDetector.JOOMLA_PATTERNS:
            if pattern.lower() in full_content:
                detected['cms'] = 'Joomla'
                detected['technologies'].append('Joomla')
                break
        
        for pattern in TechnologyDetector.MAGENTO_PATTERNS:
            if pattern.lower() in full_content:
                detected['cms'] = 'Magento'
                detected['technologies'].append('Magento')
                break
        
        # Detect framework
        for pattern in TechnologyDetector.LARAVEL_PATTERNS:
            if pattern.lower() in full_content:
                detected['framework'] = 'Laravel'
                detected['technologies'].append('Laravel')
                break
        
        for pattern in TechnologyDetector.DJANGO_PATTERNS:
            if pattern.lower() in full_content:
                detected['framework'] = 'Django'
                detected['technologies'].append('Django')
                break
        
        # Detect frontend
        for pattern in TechnologyDetector.REACT_PATTERNS:
            if pattern.lower() in full_content:
                detected['frontend'].append('React')
                detected['technologies'].append('React')
                break
        
        for pattern in TechnologyDetector.ANGULAR_PATTERNS:
            if pattern.lower() in full_content:
                detected['frontend'].append('Angular')
                detected['technologies'].append('Angular')
                break
        
        for pattern in TechnologyDetector.VUE_PATTERNS:
            if pattern.lower() in full_content:
                detected['frontend'].append('Vue.js')
                detected['technologies'].append('Vue.js')
                break
        
        # Detect server
        server_header = headers.get('Server', headers.get('server', ''))
        if server_header:
            detected['server'] = server_header
        
        # Detect PHP
        if any(x in headers_str for x in ['php', 'x-powered-by: php']):
            detected['language'] = 'PHP'
            detected['technologies'].append('PHP')
        
        # Detect ASP.NET
        if any(x in headers_str for x in ['asp.net', 'aspnet']):
            detected['language'] = 'ASP.NET'
            detected['technologies'].append('ASP.NET')
        
        # Detect Python
        if any(x in headers_str for x in ['python', 'wsgi', 'gunicorn', 'uwsgi']):
            detected['language'] = 'Python'
            detected['technologies'].append('Python')
        
        # Detect Node.js
        if any(x in headers_str for x in ['node', 'express', 'connect']):
            detected['language'] = 'Node.js'
            detected['technologies'].append('Node.js')
        
        # Detect Java
        if any(x in headers_str for x in ['java', 'tomcat', 'jetty', 'jboss']):
            detected['language'] = 'Java'
            detected['technologies'].append('Java')
        
        # Detect Cloudflare
        if 'cloudflare' in headers_str or 'cf-ray' in headers_str:
            detected['technologies'].append('Cloudflare')
        
        # Detect AWS
        if any(x in headers_str for x in ['amazon', 'aws', 'elastic']):
            detected['technologies'].append('AWS')
        
        # Detect nginx
        if 'nginx' in server_header.lower():
            detected['technologies'].append('Nginx')
        
        # Detect Apache
        if 'apache' in server_header.lower():
            detected['technologies'].append('Apache')
        
        # Check for CDN
        cdn_indicators = ['cdn', 'cloudfront', 'akamai', 'fastly', 'jsdelivr']
        for cdn in cdn_indicators:
            if cdn in js_content:
                detected['technologies'].append(cdn.title())
                break
        
        return detected


# ============================================================================
# ROBOT.TXT PARSER
# ============================================================================
class RobotsParser:
    """Parse robots.txt and extract disallowed paths."""
    
    @staticmethod
    def parse(session: SessionManager, base_url: str) -> Dict[str, Any]:
        """Parse robots.txt file."""
        robots_url = urljoin(base_url, 'robots.txt')
        result = {
            'exists': False,
            'disallowed': [],
            'allowed': [],
            'sitemaps': [],
            'user_agents': [],
            'content': '',
        }
        
        try:
            resp = session.get(robots_url, timeout=10)
            if resp.status_code == 200:
                result['exists'] = True
                result['content'] = resp.text
                
                for line in resp.text.split('\n'):
                    line = line.strip()
                    if line.lower().startswith('disallow:'):
                        path = line.split(':', 1)[1].strip()
                        if path and path != '/':
                            result['disallowed'].append(path)
                    elif line.lower().startswith('allow:'):
                        path = line.split(':', 1)[1].strip()
                        result['allowed'].append(path)
                    elif line.lower().startswith('sitemap:'):
                        sitemap = line.split(':', 1)[1].strip()
                        result['sitemaps'].append(sitemap)
                    elif line.lower().startswith('user-agent:'):
                        agent = line.split(':', 1)[1].strip()
                        result['user_agents'].append(agent)
        except:
            pass
        
        return result


# ============================================================================
# SITEMAP PARSER
# ============================================================================
class SitemapParser:
    """Parse sitemap.xml and extract URLs."""
    
    @staticmethod
    def parse(session: SessionManager, base_url: str) -> Dict[str, Any]:
        """Parse sitemap.xml file."""
        sitemap_url = urljoin(base_url, 'sitemap.xml')
        result = {
            'exists': False,
            'urls': [],
            'urls_with_priority': [],
            'total': 0,
            'content': '',
        }
        
        try:
            resp = session.get(sitemap_url, timeout=10)
            if resp.status_code == 200 and 'xml' in resp.headers.get('Content-Type', '').lower():
                result['exists'] = True
                result['content'] = resp.text[:50000]
                
                soup = BeautifulSoup(resp.text, 'xml')
                
                # Standard sitemap
                for loc in soup.find_all('loc'):
                    url_data = {
                        'url': loc.text,
                        'priority': '',
                        'changefreq': '',
                        'lastmod': '',
                    }
                    url_tag = loc.parent
                    if url_tag:
                        priority = url_tag.find('priority')
                        changefreq = url_tag.find('changefreq')
                        lastmod = url_tag.find('lastmod')
                        if priority:
                            url_data['priority'] = priority.text
                        if changefreq:
                            url_data['changefreq'] = changefreq.text
                        if lastmod:
                            url_data['lastmod'] = lastmod.text
                    
                    result['urls'].append(url_data['url'])
                    if url_data['priority']:
                        result['urls_with_priority'].append(url_data)
                
                # Sitemap index
                for loc in soup.find_all('loc'):
                    if 'sitemap' in loc.text.lower():
                        result['urls'].append(loc.text)
                
                result['total'] = len(result['urls'])
        except:
            pass
        
        return result


# ============================================================================
# HEADER ANALYZER
# ============================================================================
class HeaderAnalyzer:
    """Analyze HTTP headers for security and information."""
    
    SECURITY_HEADERS = [
        'Strict-Transport-Security',
        'Content-Security-Policy',
        'X-Content-Type-Options',
        'X-Frame-Options',
        'X-XSS-Protection',
        'Referrer-Policy',
        'Permissions-Policy',
    ]
    
    @staticmethod
    def analyze(headers: Dict) -> Dict[str, Any]:
        """Analyze HTTP headers."""
        result = {
            'all_headers': dict(headers),
            'security_headers': {},
            'missing_security': [],
            'server_info': '',
            'cookies': [],
            'set_cookies': [],
            'content_type': '',
            'cache_control': '',
        }
        
        # Check security headers
        for header in HeaderAnalyzer.SECURITY_HEADERS:
            if header in headers:
                result['security_headers'][header] = headers[header]
            else:
                result['missing_security'].append(header)
        
        # Server info
        result['server_info'] = headers.get('Server', headers.get('server', 'Unknown'))
        
        # Cookies
        for key, value in headers.items():
            if key.lower() == 'set-cookie':
                result['set_cookies'].append(value)
        
        result['content_type'] = headers.get('Content-Type', headers.get('content-type', ''))
        result['cache_control'] = headers.get('Cache-Control', headers.get('cache-control', ''))
        
        return result
