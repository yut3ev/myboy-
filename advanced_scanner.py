#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Advanced Website Scanner
========================
Advanced scanning modules for deep website analysis,
including path enumeration, parameter discovery, and security analysis.
"""

import re
import os
import json
import time
import socket
import hashlib
from urllib.parse import urlparse, urljoin, parse_qs
from typing import Dict, List, Any, Optional, Set
from concurrent.futures import ThreadPoolExecutor, as_completed

from core_modules import SessionManager, EndpointDiscovery
from bs4 import BeautifulSoup


# ============================================================================
# WORDPRESS SCANNER
# ============================================================================
class WordPressScanner:
    """Deep scan for WordPress installations and plugins."""
    
    WP_PLUGINS = [
        'contact-form-7', 'woocommerce', 'yoast-seo', 'akismet',
        'all-in-one-seo-pack', 'jetpack', 'elementor', 'divi',
        'wordfence', 'wpforms', 'gravityforms', 'slider-revolution',
        'visual-composer', 'wp-super-cache', 'w3-total-cache',
        'woocommerce', 'bbpress', 'buddypress', 'wp-rocket',
        'updraftplus', 'backwpup', 'duplicator', 'wordpress-seo',
        'rank-math-seo', 'advanced-custom-fields', 'custom-field-suite',
        'polylang', 'wpml', 'translatepress', 'litespeed-cache',
        'sg-optimizer', 'wpmudev', 'ithemes-security',
        'sucuri-security', 'ninja-forms', 'formidable-forms',
        'mailchimp-for-wp', 'monster-insights', 'google-analytics',
        'cookie-notice', 'gdpr-cookie-consent', 'really-simple-ssl',
        'wp-smush', 'imagify', 'shortpixel', 'tinymce-advanced',
        'classic-editor', 'page-builder-framework', 'astra',
        'generatepress', 'oceanwp', 'kadence', 'neve',
        'flatsome', 'woodmart', 'porto', 'avada',
        'beaver-builder', 'siteorigin-panels', 'wp-backup-plus',
        'ultimate-member', 'members', 'wp-user-avatar',
        'newsletter', 'mailpoet', 'optinmonster',
        'social-warfare', 'add-to-any', 'share-buttons',
        'tablepress', 'wp-datatables', 'wp-all-export',
        'wp-migrate-db', 'searchwp', 'relevanssi',
    ]
    
    WP_THEMES = [
        'twentytwentyfour', 'twentytwentythree', 'twentytwentytwo',
        'twentytwentyone', 'twentytwenty', 'twenty-nineteen',
        'astra', 'generatepress', 'oceanwp', 'neve',
        'flatsome', 'woodmart', 'porto', 'avada',
        'divi', 'enfold', 'beaver-builder-theme', 'kadence',
    ]
    
    WP_ENDPOINTS = [
        'wp-admin/', 'wp-login.php', 'wp-content/', 'wp-includes/',
        'wp-json/wp/v2/', 'wp-json/wp/v2/posts', 'wp-json/wp/v2/pages',
        'wp-json/wp/v2/users', 'wp-json/wp/v2/media',
        'wp-json/wp/v2/categories', 'wp-json/wp/v2/tags',
        'wp-json/wp/v2/comments', 'wp-json/wp/v2/types',
        'wp-json/wp/v2/settings', 'wp-json/wp/v2/users/me',
        'wp-cron.php', 'xmlrpc.php', 'wp-links-opml.php',
        'wp-trackback.php', 'readme.html', 'license.txt',
        'wp-config.php', 'wp-config.php.sample',
    ]
    
    def __init__(self, session: SessionManager):
        self.session = session
    
    def scan_wordpress(self, base_url: str) -> Dict[str, Any]:
        """Comprehensive WordPress detection and enumeration."""
        result = {
            'is_wordpress': False,
            'version': '',
            'plugins': [],
            'themes': [],
            'users': [],
            'endpoints': [],
            'security_issues': [],
            'rest_api': {},
        }
        
        # Check if WordPress
        main_resp = self.session.get(base_url, timeout=15)
        if main_resp and main_resp.status_code == 200:
            content = main_resp.text.lower()
            wp_indicators = [
                'wp-content', 'wp-includes', 'wp-admin',
                'wordpress', 'generator" content="wordpress',
                'wp-emoji-release', 'wp-embed.min.js',
            ]
            count = sum(1 for ind in wp_indicators if ind in content)
            result['is_wordpress'] = count >= 2
        
        if not result['is_wordpress']:
            return result
        
        # Check WordPress endpoints
        for endpoint in self.WP_ENDPOINTS:
            url = urljoin(base_url, endpoint)
            try:
                resp = self.session.get(url, timeout=10, allow_redirects=False)
                endpoint_data = {
                    'url': url,
                    'endpoint': endpoint,
                    'status': resp.status_code,
                    'found': resp.status_code in [200, 301, 302, 401, 403],
                }
                result['endpoints'].append(endpoint_data)
            except:
                pass
        
        # REST API enumeration
        api_base = urljoin(base_url, 'wp-json/wp/v2/')
        api_endpoints = ['posts', 'pages', 'users', 'media', 'categories', 'tags', 'comments', 'types']
        for ep in api_endpoints:
            url = f"{api_base}{ep}"
            try:
                resp = self.session.get(url, timeout=10)
                if resp.status_code == 200:
                    try:
                        data = resp.json()
                        if isinstance(data, list):
                            result['rest_api'][ep] = {
                                'count': len(data),
                                'available': True,
                            }
                            # Get first few items
                            result['rest_api'][ep]['items'] = data[:5]
                        elif isinstance(data, dict):
                            result['rest_api'][ep] = {
                                'data': data,
                                'available': True,
                            }
                    except:
                        result['rest_api'][ep] = {
                            'raw': resp.text[:5000],
                            'available': True,
                        }
            except:
                pass
        
        # Scan plugins
        for plugin in self.WP_PLUGINS:
            plugin_path = f"wp-content/plugins/{plugin}/"
            url = urljoin(base_url, plugin_path)
            try:
                resp = self.session.get(url, timeout=10, allow_redirects=False)
                if resp.status_code in [200, 301, 302, 403]:
                    result['plugins'].append({
                        'name': plugin,
                        'url': url,
                        'status': resp.status_code,
                        'detected': True,
                    })
            except:
                pass
        
        # Scan themes
        for theme in self.WP_THEMES:
            theme_path = f"wp-content/themes/{theme}/"
            url = urljoin(base_url, theme_path)
            try:
                resp = self.session.get(url, timeout=10, allow_redirects=False)
                if resp.status_code in [200, 301, 302, 403]:
                    result['themes'].append({
                        'name': theme,
                        'url': url,
                        'status': resp.status_code,
                        'detected': True,
                    })
            except:
                pass
        
        # Check for exposed readme.html
        readme_url = urljoin(base_url, 'readme.html')
        try:
            resp = self.session.get(readme_url, timeout=10)
            if resp.status_code == 200 and 'wordpress' in resp.text.lower():
                result['security_issues'].append('readme.html exposed')
                version_match = re.search(r'Version\s+([\d.]+)', resp.text)
                if version_match:
                    result['version'] = version_match.group(1)
        except:
            pass
        
        # Check for xmlrpc.php
        xmlrpc_url = urljoin(base_url, 'xmlrpc.php')
        try:
            resp = self.session.get(xmlrpc_url, timeout=10)
            if resp.status_code == 200:
                result['security_issues'].append('xmlrpc.php accessible')
            elif resp.status_code == 405:
                result['security_issues'].append('xmlrpc.php exists (returns 405)')
        except:
            pass
        
        # Check wp-config.php backup
        for backup in ['wp-config.php.bak', 'wp-config.php.save', 'wp-config.php.old']:
            url = urljoin(base_url, backup)
            try:
                resp = self.session.get(url, timeout=10)
                if resp.status_code == 200 and ('<?php' in resp.text or 'define' in resp.text):
                    result['security_issues'].append(f'{backup} exposed!')
            except:
                pass
        
        # Check /wp-json/ discovery endpoint
        try:
            resp = self.session.get(urljoin(base_url, 'wp-json/'), timeout=10)
            if resp.status_code == 200:
                try:
                    api_info = resp.json()
                    result['rest_api']['namespace_info'] = api_info
                except:
                    pass
        except:
            pass
        
        return result


# ============================================================================
# PARAMETER DISCOVERER
# ============================================================================
class ParameterDiscoverer:
    """Discover URL parameters and query strings."""
    
    @staticmethod
    def extract_parameters(html_content: str, base_url: str) -> Dict[str, Any]:
        """Extract all parameters from URLs in the page."""
        result = {
            'parameters': [],
            'unique_params': {},
            'forms_params': [],
            'ajax_params': [],
            'total_params': 0,
        }
        
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Parameters from links
        for link in soup.find_all('a', href=True):
            href = link['href']
            full_url = urljoin(base_url, href)
            parsed = urlparse(full_url)
            if parsed.query:
                params = parse_qs(parsed.query)
                for key, values in params.items():
                    result['parameters'].append({
                        'key': key,
                        'values': values,
                        'source_url': full_url,
                        'source_type': 'link',
                    })
        
        # Parameters from forms
        for form in soup.find_all('form'):
            action = form.get('action', '')
            method = form.get('method', 'GET').upper()
            full_action = urljoin(base_url, action)
            parsed = urlparse(full_action)
            
            # Query parameters in action
            if parsed.query:
                params = parse_qs(parsed.query)
                for key, values in params.items():
                    result['forms_params'].append({
                        'key': key,
                        'values': values,
                        'form_action': full_action,
                        'form_method': method,
                        'source_type': 'form_query',
                    })
            
            # Form input names
            for inp in form.find_all('input'):
                name = inp.get('name', '')
                if name:
                    result['forms_params'].append({
                        'key': name,
                        'type': inp.get('type', 'text'),
                        'form_action': full_action,
                        'form_method': method,
                        'required': bool(inp.get('required')),
                        'source_type': 'form_input',
                    })
            
            for select in form.find_all('select'):
                name = select.get('name', '')
                if name:
                    result['forms_params'].append({
                        'key': name,
                        'type': 'select',
                        'form_action': full_action,
                        'form_method': method,
                        'options': [opt.get('value', '') for opt in select.find_all('option')],
                        'source_type': 'form_select',
                    })
        
        # Parameters from inline scripts (AJAX calls)
        for script in soup.find_all('script'):
            if script.string:
                content = script.string
                # Look for AJAX parameter patterns
                ajax_param_pattern = r'(?:data|params|query)\s*[:=]\s*{([^}]+)}'
                matches = re.findall(ajax_param_pattern, content)
                for match in matches:
                    result['ajax_params'].append({
                        'params': match.strip(),
                        'source': 'inline_script',
                        'content': content[:500],
                    })
        
        # Count unique parameters
        param_counts = {}
        for p in result['parameters']:
            key = p['key']
            if key not in param_counts:
                param_counts[key] = 0
            param_counts[key] += 1
        
        result['unique_params'] = param_counts
        result['total_params'] = len(result['parameters']) + len(result['forms_params']) + len(result['ajax_params'])
        
        return result


# ============================================================================
# DIRECTORY SCANNER
# ============================================================================
class DirectoryScanner:
    """Scan directories and enumerate paths."""
    
    COMMON_DIRECTORIES = [
        'admin', 'admin/login', 'admin/dashboard', 'admin/panel',
        'administrator', 'administrator/index', 'administrator/login',
        'wp-admin', 'wp-admin/', 'wp-login.php', 'wp-content',
        'wp-includes', 'wp-json', 'xmlrpc.php',
        'dashboard', 'control-panel', 'cp', 'cpanel',
        'manager', 'management', 'backend', 'back-office',
        'console', 'portal', 'login', 'signin', 'auth',
        'api', 'api/v1', 'api/v2', 'rest', 'graphql',
        'uploads', 'upload', 'files', 'images', 'assets',
        'static', 'media', 'content', 'data',
        'downloads', 'documents', 'docs', 'temp', 'tmp',
        'cache', 'logs', 'backup', 'backups',
        '.git', '.svn', '.env', '.htaccess',
        'config', 'configuration', 'settings',
        'includes', 'lib', 'library', 'libs',
        'modules', 'plugins', 'components',
        'themes', 'templates', 'views',
        'controllers', 'models', 'services',
        'routes', 'middleware', 'helpers',
        'utils', 'helpers', 'common', 'shared',
        'public', 'css', 'js', 'fonts',
        'blog', 'news', 'articles', 'posts',
        'about', 'contact', 'faq', 'help',
        'support', 'terms', 'privacy',
        'sitemap.xml', 'robots.txt',
        'favicon.ico', 'manifest.json',
    ]
    
    def __init__(self, session: SessionManager):
        self.session = session
    
    def scan_directories(self, base_url: str, max_workers: int = 20, timeout: int = 10) -> List[Dict[str, Any]]:
        """Scan common directories and enumerate paths."""
        results = []
        found_paths = []
        
        def check_directory(path: str) -> Dict[str, Any]:
            url = urljoin(base_url, path)
            result = {
                'path': path,
                'url': url,
                'status': None,
                'found': False,
                'content_type': '',
                'size': 0,
            }
            
            try:
                resp = self.session.get(url, timeout=timeout, allow_redirects=False)
                result['status'] = resp.status_code
                result['content_type'] = resp.headers.get('Content-Type', '')
                result['size'] = len(resp.content)
                
                if resp.status_code in [200, 301, 302, 303, 307, 308, 401, 403]:
                    result['found'] = True
            except:
                pass
            
            return result
        
        # Use thread pool for faster scanning
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(check_directory, path): path
                for path in self.COMMON_DIRECTORIES
            }
            
            for future in as_completed(futures):
                try:
                    result = future.result()
                    if result['found']:
                        results.append(result)
                        found_paths.append(result['path'])
                except:
                    pass
        
        return results
    
    def scan_with_extensions(self, base_url: str, paths: List[str], extensions: List[str]) -> List[Dict[str, Any]]:
        """Scan paths with different extensions."""
        results = []
        
        all_paths = []
        for path in paths:
            all_paths.append(path)
            for ext in extensions:
                if not path.endswith(ext):
                    all_paths.append(f"{path}{ext}")
        
        # Remove duplicates
        all_paths = list(set(all_paths))
        
        def check_path(path: str) -> Dict[str, Any]:
            url = urljoin(base_url, path)
            result = {
                'path': path,
                'url': url,
                'status': None,
                'found': False,
            }
            
            try:
                resp = self.session.get(url, timeout=10, allow_redirects=False)
                result['status'] = resp.status_code
                result['found'] = resp.status_code in [200, 301, 302, 303, 307, 308, 401, 403]
            except:
                pass
            
            return result
        
        with ThreadPoolExecutor(max_workers=20) as executor:
            futures = {
                executor.submit(check_path, path): path
                for path in all_paths
            }
            
            for future in as_completed(futures):
                try:
                    result = future.result()
                    if result['found']:
                        results.append(result)
                except:
                    pass
        
        return results


# ============================================================================
# LOGIN FORM ANALYZER
# ============================================================================
class LoginAnalyzer:
    """Analyze login forms and authentication mechanisms."""
    
    COMMON_LOGIN_PATHS = [
        'login', 'login.php', 'signin', 'signin.php',
        'sign-in', 'auth', 'auth.php', 'authentication',
        'authenticate', 'member/login', 'member/signin',
        'user/login', 'user/signin', 'account/login',
        'account/signin', 'admin/login', 'admin/login.php',
        'administrator/login', 'wp-login.php',
        'user/login.php', 'auth/login', 'auth/signin',
        'panel/login', 'portal/login', 'dashboard/login',
        'cms/login', 'editor/login', 'backend/login',
    ]
    
    @staticmethod
    def find_login_forms(html_content: str, base_url: str) -> Dict[str, Any]:
        """Find and analyze login forms in HTML content."""
        result = {
            'login_forms': [],
            'login_fields': [],
            'csrf_tokens': [],
            'auth_methods': [],
        }
        
        soup = BeautifulSoup(html_content, 'html.parser')
        
        for form in soup.find_all('form'):
            action = form.get('action', '')
            method = form.get('method', 'GET').upper()
            full_action = urljoin(base_url, action)
            
            inputs = {}
            for inp in form.find_all('input'):
                name = inp.get('name', '')
                if name:
                    inputs[name] = {
                        'type': inp.get('type', 'text'),
                        'placeholder': inp.get('placeholder', ''),
                        'required': bool(inp.get('required')),
                        'value': inp.get('value', ''),
                    }
            
            # Check if this is a login form
            is_login = False
            for name, data in inputs.items():
                name_lower = name.lower()
                if any(x in name_lower for x in ['password', 'passwd', 'pwd']):
                    is_login = True
                    break
            
            if not is_login:
                # Check form action
                action_lower = action.lower()
                if any(x in action_lower for x in ['login', 'signin', 'auth', 'authenticate']):
                    is_login = True
            
            if is_login:
                form_data = {
                    'action': full_action,
                    'method': method,
                    'inputs': inputs,
                    'is_login': True,
                }
                result['login_forms'].append(form_data)
                
                # Extract login fields
                for name, data in inputs.items():
                    result['login_fields'].append({
                        'name': name,
                        'type': data['type'],
                        'form_action': full_action,
                    })
                
                # Check for CSRF tokens
                for name, data in inputs.items():
                    if any(x in name.lower() for x in ['csrf', 'token', '_token', 'nonce']):
                        result['csrf_tokens'].append({
                            'name': name,
                            'value': data['value'],
                        })
        
        # Detect authentication methods from headers/meta
        result['auth_methods'] = {
            'form_based': bool(result['login_forms']),
            'oauth': False,
            'jwt': False,
            'saml': False,
            'basic_auth': False,
        }
        
        # Check for OAuth indicators
        for link in soup.find_all('a'):
            href = link.get('href', '')
            if any(x in href.lower() for x in ['oauth', 'google', 'facebook', 'login/social']):
                result['auth_methods']['oauth'] = True
        
        # Check for JWT indicators in scripts
        for script in soup.find_all('script'):
            if script.string and ('jwt' in script.string.lower() or 'token' in script.string.lower()):
                result['auth_methods']['jwt'] = True
        
        # Check for SAML indicators
        if any(x in html_content.lower() for x in ['saml', 'sso', 'single.sign.on']):
            result['auth_methods']['saml'] = True
        
        return result


# ============================================================================
# SECURITY HEADER ANALYZER
# ============================================================================
class SecurityAnalyzer:
    """Analyze website security headers and configurations."""
    
    @staticmethod
    def analyze_security(headers: Dict, html_content: str, base_url: str) -> Dict[str, Any]:
        """Comprehensive security analysis."""
        result = {
            'security_headers': {},
            'missing_headers': [],
            'security_score': 0,
            'issues': [],
            'recommendations': [],
            'ssl_info': {},
            'cors_policy': '',
            'csp_policy': '',
        }
        
        # Security headers
        required_headers = {
            'Strict-Transport-Security': 'HSTS header missing',
            'Content-Security-Policy': 'CSP header missing',
            'X-Content-Type-Options': 'X-Content-Type-Options header missing',
            'X-Frame-Options': 'X-Frame-Options header missing',
            'X-XSS-Protection': 'X-XSS-Protection header missing',
            'Referrer-Policy': 'Referrer-Policy header missing',
            'Permissions-Policy': 'Permissions-Policy header missing',
        }
        
        for header, issue_msg in required_headers.items():
            if header in headers:
                result['security_headers'][header] = headers[header]
            else:
                # Check lowercase
                header_lower = header.lower()
                found = False
                for h, v in headers.items():
                    if h.lower() == header_lower:
                        result['security_headers'][header] = v
                        found = True
                        break
                if not found:
                    result['missing_headers'].append(issue_msg)
        
        # Get CSP and CORS
        result['csp_policy'] = headers.get('Content-Security-Policy', headers.get('content-security-policy', ''))
        result['cors_policy'] = headers.get('Access-Control-Allow-Origin', headers.get('access-control-allow-origin', ''))
        
        # SSL check
        parsed = urlparse(base_url)
        if parsed.scheme == 'https':
            result['ssl_info'] = {
                'enabled': True,
                'protocol': 'HTTPS',
            }
            result['security_score'] += 20
        else:
            result['ssl_info'] = {
                'enabled': False,
                'protocol': 'HTTP',
            }
            result['issues'].append('SSL/HTTPS not enabled')
            result['recommendations'].append('Enable HTTPS for secure communication')
        
        # Check for server version disclosure
        server = headers.get('Server', headers.get('server', ''))
        if server and not any(x in server.lower() for x in ['unknown', '']):
            if any(x in server.lower() for x in ['apache/', 'nginx/', 'iis/']):
                result['issues'].append(f'Server version disclosed: {server}')
                result['recommendations'].append('Hide server version information')
        
        # Check for PHP version disclosure
        x_powered = headers.get('X-Powered-By', headers.get('x-powered-by', ''))
        if x_powered:
            result['issues'].append(f'X-Powered-By header present: {x_powered}')
            result['recommendations'].append('Remove X-Powered-By header')
        
        # Calculate score
        total_headers = len(required_headers)
        present_headers = len(result['security_headers'])
        result['security_score'] += int((present_headers / total_headers) * 80)
        
        return result
