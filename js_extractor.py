#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JavaScript File Extractor & Analyzer
====================================
Extract, download, and analyze JavaScript files from websites.
"""

import re
import os
import json
import hashlib
from urllib.parse import urlparse, urljoin
from typing import Dict, List, Any, Optional

import requests
from bs4 import BeautifulSoup

from core_modules import SessionManager, HTMLParser


# ============================================================================
# JS FILE EXTRACTOR
# ============================================================================
class JSFileExtractor:
    """Extract and analyze JavaScript files from websites."""
    
    def __init__(self, session: SessionManager):
        self.session = session
    
    def extract_all_js(self, html_content: str, base_url: str) -> List[Dict[str, Any]]:
        """Extract all JavaScript files from HTML content."""
        soup = BeautifulSoup(html_content, 'html.parser')
        js_files = []
        
        # External JS files
        for script in soup.find_all('script', src=True):
            src = script['src']
            full_url = urljoin(base_url, src)
            js_files.append({
                'url': full_url,
                'src': src,
                'type': 'external',
                'async': bool(script.get('async')),
                'defer': bool(script.get('defer')),
                'integrity': script.get('integrity', ''),
                'crossorigin': script.get('crossorigin', ''),
            })
        
        # Inline scripts
        for script in soup.find_all('script'):
            if not script.get('src') and script.string:
                content = script.string.strip()
                if content and len(content) > 10:
                    js_files.append({
                        'url': 'inline',
                        'src': 'inline',
                        'type': 'inline',
                        'content': content[:5000],
                        'size': len(content),
                    })
        
        # Extract JS from event handlers
        for element in soup.find_all(attrs={'onclick': True}):
            onclick = element.get('onclick', '')
            if onclick:
                js_files.append({
                    'url': 'event_handler',
                    'src': f"onclick='{onclick[:100]}'",
                    'type': 'inline',
                    'content': onclick,
                    'element': element.name,
                })
        
        for element in soup.find_all(attrs={'onload': True}):
            onload = element.get('onload', '')
            if onload:
                js_files.append({
                    'url': 'event_handler',
                    'src': f"onload='{onload[:100]}'",
                    'type': 'inline',
                    'content': onload,
                    'element': element.name,
                })
        
        # Extract from data attributes
        for element in soup.find_all(attrs={'data-url': True}):
            data_url = element.get('data-url', '')
            if data_url:
                js_files.append({
                    'url': 'data_attribute',
                    'src': f"data-url='{data_url}'",
                    'type': 'data_attribute',
                    'content': data_url,
                    'element': element.name,
                })
        
        return js_files
    
    def download_and_analyze_js(self, js_url: str, save_dir: str = '') -> Dict[str, Any]:
        """Download a JS file and perform analysis."""
        result = {
            'url': js_url,
            'downloaded': False,
            'size': 0,
            'content_type': '',
            'content_hash': '',
            'endpoints': [],
            'api_calls': [],
            'hidden_params': [],
            'secrets': [],
            'frameworks': [],
            'libraries': [],
            'content': '',
            'saved_path': '',
        }
        
        try:
            resp = self.session.get(js_url, timeout=15)
            if resp.status_code == 200:
                result['downloaded'] = True
                result['content_type'] = resp.headers.get('Content-Type', '')
                result['size'] = len(resp.content)
                result['content_hash'] = hashlib.md5(resp.content).hexdigest()
                result['content'] = resp.text[:50000]
                
                # Save file
                if save_dir:
                    os.makedirs(save_dir, exist_ok=True)
                    filename = os.path.basename(urlparse(js_url).path) or f'js_{result["content_hash"][:8]}.js'
                    filepath = os.path.join(save_dir, filename)
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(resp.text)
                    result['saved_path'] = filepath
                
                # Analyze content
                analysis = self._analyze_js_content(resp.text)
                result.update(analysis)
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _analyze_js_content(self, content: str) -> Dict[str, Any]:
        """Analyze JavaScript content for endpoints, secrets, etc."""
        analysis = {
            'endpoints': [],
            'api_calls': [],
            'hidden_params': [],
            'secrets': [],
            'frameworks': [],
            'libraries': [],
            'comments': [],
            'urls_found': [],
            'functions': [],
            'variables': [],
        }
        
        # Extract URLs/endpoints
        url_pattern = r'["\']((?:https?:)?//[a-zA-Z0-9\-\.]+(?:/[^\s"\'<>]*)?)["\']'
        urls = re.findall(url_pattern, content)
        for url in urls:
            if len(url) > 5 and not url.startswith('<'):
                if any(keyword in url.lower() for keyword in ['api', 'rest', 'ajax', 'service', 'endpoint', 'route', 'action']):
                    analysis['endpoints'].append(url)
                elif any(keyword in url.lower() for keyword in ['login', 'auth', 'admin', 'panel', 'dashboard', 'user']):
                    analysis['api_calls'].append(url)
                else:
                    analysis['urls_found'].append(url)
        
        # Extract API method calls
        method_patterns = [
            (r'\.get\s*\(\s*["\']([^"\']+)["\']', 'GET'),
            (r'\.post\s*\(\s*["\']([^"\']+)["\']', 'POST'),
            (r'\.put\s*\(\s*["\']([^"\']+)["\']', 'PUT'),
            (r'\.delete\s*\(\s*["\']([^"\']+)["\']', 'DELETE'),
            (r'\.patch\s*\(\s*["\']([^"\']+)["\']', 'PATCH'),
            (r'axios\s*\.\s*get\s*\(\s*["\']([^"\']+)["\']', 'GET'),
            (r'axios\s*\.\s*post\s*\(\s*["\']([^"\']+)["\']', 'POST'),
            (r'fetch\s*\(\s*["\']([^"\']+)["\']', 'FETCH'),
            (r'xhr\s*\.\s*open\s*\(\s*["\']([^"\']+)["\'],\s*["\']([^"\']+)["\']', 'XHR'),
        ]
        
        for pattern, method in method_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    analysis['api_calls'].append({
                        'method': method,
                        'url': match[0],
                    })
                else:
                    analysis['api_calls'].append({
                        'method': method,
                        'url': match,
                    })
        
        # Extract hidden parameters and secrets
        secret_patterns = [
            r'["\']?(?:api[_-]?key|apikey|api[_-]?secret|secret[_-]?key|token|access[_-]?token|auth[_-]?token|jwt|bearer)[=:]\s*["\']?([^"\',\s}]{5,})',
            r'["\']?(?:password|passwd|pwd)[=:]\s*["\']?([^"\',\s}]{3,})',
            r'["\']?(?:db[_-]?password|database[_-]?password|mysql[_-]?password)[=:]\s*["\']?([^"\',\s}]{3,})',
            r'["\']?(?:connection[_-]?string|conn[_-]?str|connection[_-]?url)[=:]\s*["\']?([^"\',\s}]{10,})',
            r'["\']?(?:aws[_-]?key|aws[_-]?secret|s3[_-]?key|azure[_-]?key)[=:]\s*["\']?([^"\',\s}]{5,})',
        ]
        
        for pattern in secret_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                analysis['secrets'].append(match[:50])  # Limit length
        
        # Extract framework indicators
        framework_patterns = {
            'React': r'react|react-dom|createelement|jsx|react\.component',
            'Vue.js': r'vue|vuex|vue-router|createapp|new\s+vue',
            'Angular': r'angular|ng-app|ng-controller|angular\.module|@angular',
            'jQuery': r'jquery|\$\(|\.jquery|jquery-ui',
            'Lodash': r'lodash|_\.(?:map|filter|forEach|clone|merge)',
            'Axios': r'axios\s*\.',
            'Bootstrap': r'bootstrap|data-bs-',
            'Material-UI': r'@mui|material-ui|@material',
            'TailwindCSS': r'tailwind|tw-',
            'TypeScript': r'\.ts["\']|typescript|interface\s+\w+',
            'Svelte': r'svelte|on:|bind:',
            'Next.js': r'next\.js|getserverprops|getstaticprops',
            'Nuxt.js': r'nuxt|nuxtlink|nuxtcomponent',
            'Node.js': r'require\s*\(|module\.exports|process\.env',
            'Express': r'express|app\s*\.\s*(?:get|post|put|delete)\s*\(',
            'Socket.io': r'socket\.io|socketio|socket\.on\(|socket\.emit\(',
            'Webpack': r'webpack|bundle|chunk|runtime',
            'Babel': r'babel|_classCallCheck|_createClass',
        }
        
        content_lower = content.lower()
        for framework, pattern in framework_patterns.items():
            if re.search(pattern, content_lower, re.IGNORECASE):
                analysis['frameworks'].append(framework)
        
        # Extract function names
        func_pattern = r'function\s+(\w+)\s*\('
        analysis['functions'] = re.findall(func_pattern, content)
        
        # Extract variable declarations
        var_pattern = r'(?:const|let|var)\s+(\w+)\s*='
        analysis['variables'] = list(set(re.findall(var_pattern, content)))
        
        # Extract comments (potential hidden info)
        comment_pattern = r'(?:/\*.*?\*/|//.*$)'
        analysis['comments'] = re.findall(comment_pattern, content, re.MULTILINE | re.DOTALL)
        
        return analysis
    
    def extract_from_all_js_files(self, js_files: List[Dict], save_dir: str = '') -> Dict[str, Any]:
        """Analyze all JavaScript files and aggregate results."""
        all_results = {
            'total_files': len(js_files),
            'external_files': 0,
            'inline_files': 0,
            'all_endpoints': [],
            'all_api_calls': [],
            'all_secrets': [],
            'all_frameworks': set(),
            'all_libraries': set(),
            'file_analyses': [],
            'unique_endpoints': set(),
            'unique_api_calls': set(),
        }
        
        for js_file in js_files:
            if js_file.get('type') == 'external' and js_file.get('url'):
                analysis = self.download_and_analyze_js(js_file['url'], save_dir)
                all_results['external_files'] += 1
                
                result_data = {
                    'file_url': js_file['url'],
                    'downloaded': analysis.get('downloaded', False),
                    'size': analysis.get('size', 0),
                    'endpoints': analysis.get('endpoints', []),
                    'api_calls': analysis.get('api_calls', []),
                    'secrets': analysis.get('secrets', []),
                    'frameworks': analysis.get('frameworks', []),
                    'saved_path': analysis.get('saved_path', ''),
                }
                all_results['file_analyses'].append(result_data)
                
                # Aggregate
                for ep in analysis.get('endpoints', []):
                    all_results['unique_endpoints'].add(ep)
                for api in analysis.get('api_calls', []):
                    if isinstance(api, str):
                        all_results['unique_api_calls'].add(api)
                    elif isinstance(api, dict):
                        all_results['unique_api_calls'].add(api.get('url', ''))
                all_results['all_secrets'].extend(analysis.get('secrets', []))
                all_results['all_frameworks'].update(analysis.get('frameworks', []))
                
            elif js_file.get('type') == 'inline':
                all_results['inline_files'] += 1
                content = js_file.get('content', '')
                if content:
                    analysis = self._analyze_js_content(content)
                    for ep in analysis.get('endpoints', []):
                        all_results['unique_endpoints'].add(ep)
                    for api in analysis.get('api_calls', []):
                        if isinstance(api, str):
                            all_results['unique_api_calls'].add(api)
                    
                    result_data = {
                        'file_url': 'inline',
                        'endpoints': analysis.get('endpoints', []),
                        'api_calls': analysis.get('api_calls', []),
                        'secrets': analysis.get('secrets', []),
                        'frameworks': analysis.get('frameworks', []),
                    }
                    all_results['file_analyses'].append(result_data)
        
        # Convert sets to lists
        all_results['all_endpoints'] = list(all_results['unique_endpoints'])
        all_results['all_api_calls'] = list(all_results['unique_api_calls'])
        all_results['all_frameworks'] = list(all_results['all_frameworks'])
        all_results['all_libraries'] = list(all_results['all_libraries'])
        
        # Remove duplicates from secrets
        all_results['all_secrets'] = list(set(all_results['all_secrets']))
        
        del all_results['unique_endpoints']
        del all_results['unique_api_calls']
        del all_results['all_frameworks']
        del all_results['all_libraries']
        
        return all_results


# ============================================================================
# CSS & ASSET EXTRACTOR
# ============================================================================
class AssetExtractor:
    """Extract CSS files, images, and other assets."""
    
    def __init__(self, session: SessionManager):
        self.session = session
    
    def extract_assets(self, html_content: str, base_url: str) -> Dict[str, Any]:
        """Extract all CSS files, images, fonts, and other assets."""
        soup = BeautifulSoup(html_content, 'html.parser')
        
        result = {
            'css_files': [],
            'images': [],
            'fonts': [],
            'videos': [],
            'audios': [],
            'iframes': [],
            'embeds': [],
            'object_tags': [],
            'total_assets': 0,
        }
        
        # CSS files
        for link in soup.find_all('link'):
            rel = link.get('rel', [])
            href = link.get('href', '')
            if 'stylesheet' in rel and href:
                full_url = urljoin(base_url, href)
                result['css_files'].append({
                    'url': full_url,
                    'href': href,
                    'media': link.get('media', 'all'),
                    'title': link.get('title', ''),
                })
        
        # Images
        for img in soup.find_all(['img', 'picture', 'svg']):
            src = img.get('src') or img.get('xlink:href') or img.get('href') or ''
            if src:
                full_url = urljoin(base_url, src)
                result['images'].append({
                    'url': full_url,
                    'src': src,
                    'alt': img.get('alt', ''),
                    'width': img.get('width', ''),
                    'height': img.get('height', ''),
                    'loading': img.get('loading', ''),
                    'tag': img.name,
                })
        
        # Background images in inline styles
        for element in soup.find_all(style=True):
            style = element.get('style', '')
            bg_pattern = r'url\s*\(\s*["\']?([^)"\']+)["\']?\s*\)'
            bg_urls = re.findall(bg_pattern, style)
            for bg_url in bg_urls:
                full_url = urljoin(base_url, bg_url)
                result['images'].append({
                    'url': full_url,
                    'src': bg_url,
                    'alt': 'background-image',
                    'tag': element.name,
                })
        
        # Fonts
        for link in soup.find_all('link'):
            href = link.get('href', '')
            if any(x in href.lower() for x in ['font', 'woff', 'ttf', 'eot', 'otf']):
                full_url = urljoin(base_url, href)
                result['fonts'].append({
                    'url': full_url,
                    'href': href,
                })
        
        # Fonts from CSS @font-face
        for style in soup.find_all('style'):
            if style.string:
                font_pattern = r'url\s*\(\s*["\']?([^)"\']+\.(?:woff2?|ttf|eot|otf|svg))["\']?\s*\)'
                font_urls = re.findall(font_pattern, style.string)
                for font_url in font_urls:
                    full_url = urljoin(base_url, font_url)
                    result['fonts'].append({
                        'url': full_url,
                        'href': font_url,
                        'source': 'css_font_face',
                    })
        
        # Videos
        for video in soup.find_all(['video', 'source']):
            src = video.get('src') or ''
            if src:
                full_url = urljoin(base_url, src)
                result['videos'].append({
                    'url': full_url,
                    'src': src,
                    'type': video.get('type', ''),
                    'tag': video.name,
                })
        
        # Audios
        for audio in soup.find_all(['audio', 'source']):
            src = audio.get('src') or ''
            if src:
                full_url = urljoin(base_url, src)
                result['audios'].append({
                    'url': full_url,
                    'src': src,
                    'type': audio.get('type', ''),
                    'tag': audio.name,
                })
        
        # IFrames
        for iframe in soup.find_all('iframe'):
            src = iframe.get('src', '')
            if src:
                full_url = urljoin(base_url, src)
                result['iframes'].append({
                    'url': full_url,
                    'src': src,
                    'id': iframe.get('id', ''),
                    'name': iframe.get('name', ''),
                    'class': iframe.get('class', []),
                    'sandbox': iframe.get('sandbox', ''),
                    'allow': iframe.get('allow', ''),
                })
        
        # Embeds
        for embed in soup.find_all(['embed', 'object']):
            src = embed.get('src') or embed.get('data', '')
            if src:
                full_url = urljoin(base_url, src)
                result['embeds'].append({
                    'url': full_url,
                    'src': src,
                    'type': embed.get('type', ''),
                    'tag': embed.name,
                })
        
        result['total_assets'] = (
            len(result['css_files']) +
            len(result['images']) +
            len(result['fonts']) +
            len(result['videos']) +
            len(result['audios']) +
            len(result['iframes']) +
            len(result['embeds'])
        )
        
        return result
