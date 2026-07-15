#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Report Builder
==============
Build comprehensive reports from all extraction data.
"""

import os
import json
import time
from datetime import datetime
from typing import Dict, List, Any


class ReportBuilder:
    """Build comprehensive reports from website analysis data."""
    
    def __init__(self, output_path: str = ''):
        self.output_path = output_path or f"website_report_{int(time.time())}.txt"
        self.data = {}
    
    def add_section(self, section_name: str, data: Any):
        """Add a data section to the report."""
        self.data[section_name] = data
    
    def build_text_report(self) -> str:
        """Build a comprehensive text report."""
        lines = []
        separator = '=' * 80
        sub_separator = '-' * 60
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        lines.append(separator)
        lines.append('     WEBSITE COMPREHENSIVE EXTRACTION REPORT')
        lines.append(f'     Generated: {timestamp}')
        lines.append(separator)
        lines.append('')
        
        # URL and basic info
        if 'url_info' in self.data:
            info = self.data['url_info']
            lines.append(separator)
            lines.append('1. URL & DOMAIN INFORMATION')
            lines.append(separator)
            lines.append(f"  Target URL:        {info.get('url', 'N/A')}")
            lines.append(f"  Base URL:          {info.get('base_url', 'N/A')}")
            lines.append(f"  Domain:            {info.get('domain', 'N/A')}")
            lines.append(f"  Subdomain:         {info.get('subdomain', 'N/A')}")
            lines.append(f"  Full Domain:       {info.get('full_domain', 'N/A')}")
            lines.append(f"  Scheme:            {info.get('scheme', 'N/A')}")
            lines.append(f"  Port:              {info.get('port', 'N/A')}")
            lines.append(f"  Path:              {info.get('path', 'N/A')}")
            lines.append('')
        
        # HTTP Response
        if 'http_response' in self.data:
            resp = self.data['http_response']
            lines.append(separator)
            lines.append('2. HTTP RESPONSE INFORMATION')
            lines.append(separator)
            lines.append(f"  Status Code:       {resp.get('status_code', 'N/A')}")
            lines.append(f"  Server:            {resp.get('server', 'N/A')}")
            lines.append(f"  Content-Type:      {resp.get('content_type', 'N/A')}")
            lines.append(f"  Content-Length:    {resp.get('content_length', 'N/A')}")
            lines.append(f"  Encoding:          {resp.get('encoding', 'N/A')}")
            lines.append('')
        
        # Technologies
        if 'technologies' in self.data:
            tech = self.data['technologies']
            lines.append(separator)
            lines.append('3. TECHNOLOGIES DETECTED')
            lines.append(separator)
            lines.append(f"  CMS:               {tech.get('cms', 'Not Detected')}")
            lines.append(f"  Framework:         {tech.get('framework', 'Not Detected')}")
            lines.append(f"  Frontend:          {', '.join(tech.get('frontend', ['Not Detected']))}")
            lines.append(f"  Server:            {tech.get('server', 'N/A')}")
            lines.append(f"  Language:          {tech.get('language', 'N/A')}")
            lines.append(f"  All Technologies:  {', '.join(tech.get('technologies', []))}")
            lines.append('')
        
        # Meta Tags & Page Info
        if 'page_info' in self.data:
            page = self.data['page_info']
            lines.append(separator)
            lines.append('4. PAGE INFORMATION')
            lines.append(sub_separator)
            lines.append(f"  Title:             {page.get('title', 'N/A')}")
            lines.append(f"  Description:       {page.get('description', 'N/A')[:200]}")
            lines.append(f"  Keywords:          {page.get('keywords', 'N/A')[:200]}")
            lines.append(f"  Author:            {page.get('author', 'N/A')}")
            lines.append(f"  Language:          {page.get('language', 'N/A')}")
            lines.append(f"  Charset:           {page.get('charset', 'N/A')}")
            lines.append(f"  Canonical:         {page.get('canonical', 'N/A')}")
            lines.append(f"  Robots:            {page.get('robots', 'N/A')}")
            lines.append('')
        
        # Links Summary
        if 'page_info' in self.data:
            page = self.data['page_info']
            lines.append(separator)
            lines.append('5. LINKS SUMMARY')
            lines.append(sub_separator)
            lines.append(f"  Total Links:       {len(page.get('links', []))}")
            lines.append(f"  Internal Links:    {len(page.get('internal_links', []))}")
            lines.append(f"  External Links:    {len(page.get('external_links', []))}")
            lines.append('')
            
            if page.get('internal_links'):
                lines.append('  INTERNAL LINKS:')
                lines.append('  ' + '-' * 50)
                for i, link in enumerate(page['internal_links'][:50], 1):
                    lines.append(f"  {i:3d}. {link}")
                if len(page['internal_links']) > 50:
                    lines.append(f"  ... and {len(page['internal_links']) - 50} more internal links")
                lines.append('')
            
            if page.get('external_links'):
                lines.append('  EXTERNAL LINKS:')
                lines.append('  ' + '-' * 50)
                for i, link in enumerate(page['external_links'][:30], 1):
                    lines.append(f"  {i:3d}. {link}")
                if len(page['external_links']) > 30:
                    lines.append(f"  ... and {len(page['external_links']) - 30} more external links")
                lines.append('')
        
        # JavaScript Files
        if 'js_files' in self.data:
            js = self.data['js_files']
            lines.append(separator)
            lines.append('6. JAVASCRIPT FILES')
            lines.append(sub_separator)
            lines.append(f"  Total Files:       {js.get('total_files', 0)}")
            lines.append(f"  External Files:    {js.get('external_files', 0)}")
            lines.append(f"  Inline Files:      {js.get('inline_files', 0)}")
            lines.append('')
            
            if js.get('file_analyses'):
                lines.append('  FILE ANALYSES:')
                lines.append('  ' + '-' * 50)
                for i, analysis in enumerate(js['file_analyses'][:20], 1):
                    lines.append(f"  {i:3d}. File: {analysis.get('file_url', 'N/A')}")
                    lines.append(f"      Size: {analysis.get('size', 0)} bytes")
                    lines.append(f"      Downloaded: {analysis.get('downloaded', False)}")
                    if analysis.get('endpoints'):
                        lines.append(f"      Endpoints: {len(analysis['endpoints'])} found")
                        for ep in analysis['endpoints'][:5]:
                            lines.append(f"        - {ep}")
                    if analysis.get('secrets'):
                        lines.append(f"      Secrets: {len(analysis['secrets'])} found")
                        for secret in analysis['secrets'][:3]:
                            lines.append(f"        - {secret[:50]}")
                    lines.append('')
        
        # Endpoints from JS
        if 'js_endpoints' in self.data:
            eps = self.data['js_endpoints']
            lines.append(separator)
            lines.append('7. ENDPOINTS DISCOVERED FROM JAVASCRIPT')
            lines.append(sub_separator)
            lines.append(f"  Total Endpoints:   {len(eps.get('all_endpoints', []))}")
            lines.append(f"  API Calls:         {len(eps.get('all_api_calls', []))}")
            lines.append(f"  Secrets Found:     {len(eps.get('all_secrets', []))}")
            lines.append(f"  Frameworks:        {', '.join(eps.get('all_frameworks', []))}")
            lines.append('')
            
            if eps.get('all_endpoints'):
                lines.append('  ENDPOINTS:')
                lines.append('  ' + '-' * 50)
                for i, ep in enumerate(eps['all_endpoints'][:50], 1):
                    lines.append(f"  {i:3d}. {ep}")
                lines.append('')
        
        # Admin Panels
        if 'admin_panels' in self.data:
            panels = self.data['admin_panels']
            lines.append(separator)
            lines.append('8. ADMIN PANELS & DASHBOARDS')
            lines.append(sub_separator)
            found_panels = [p for p in panels if p.get('found')]
            pending_panels = [p for p in panels if not p.get('found')]
            lines.append(f"  Found:             {len(found_panels)}")
            lines.append(f"  Pending/NotFound:  {len(pending_panels)}")
            lines.append('')
            
            if found_panels:
                lines.append('  FOUND ADMIN PANELS:')
                lines.append('  ' + '-' * 50)
                for i, panel in enumerate(found_panels[:30], 1):
                    lines.append(f"  {i:3d}. {panel.get('url', 'N/A')}")
                    lines.append(f"      Status: {panel.get('status', 'N/A')}")
                    lines.append(f"      Type: {panel.get('type', 'admin_panel')}")
                    lines.append(f"      Content-Type: {panel.get('content_type', 'N/A')}")
                    lines.append('')
            
            if pending_panels:
                lines.append('  SUBDOMAIN SCANS (Pending):')
                lines.append('  ' + '-' * 50)
                for i, panel in enumerate(pending_panels[:20], 1):
                    lines.append(f"  {i:3d}. {panel.get('url', 'N/A')}")
                lines.append('')
        
        # Login Forms
        if 'login_forms' in self.data:
            logins = self.data['login_forms']
            lines.append(separator)
            lines.append('9. LOGIN FORMS & AUTHENTICATION')
            lines.append(sub_separator)
            lines.append(f"  Login Forms Found: {len(logins.get('login_forms', []))}")
            lines.append(f"  CSRF Tokens:       {len(logins.get('csrf_tokens', []))}")
            lines.append(f"  Auth Methods:")
            auth = logins.get('auth_methods', {})
            for method, enabled in auth.items():
                lines.append(f"    - {method}: {'Yes' if enabled else 'No'}")
            lines.append('')
            
            if logins.get('login_forms'):
                lines.append('  LOGIN FORMS DETAILS:')
                lines.append('  ' + '-' * 50)
                for i, form in enumerate(logins['login_forms'], 1):
                    lines.append(f"  {i}. Action: {form.get('action', 'N/A')}")
                    lines.append(f"     Method: {form.get('method', 'GET')}")
                    lines.append(f"     Fields:")
                    for name, data in form.get('inputs', {}).items():
                        lines.append(f"       - {name} (type: {data.get('type', 'text')})")
                    lines.append('')
        
        # Parameters
        if 'parameters' in self.data:
            params = self.data['parameters']
            lines.append(separator)
            lines.append('10. URL PARAMETERS & QUERY STRINGS')
            lines.append(sub_separator)
            lines.append(f"  Total Parameters:  {params.get('total_params', 0)}")
            lines.append(f"  From Links:        {len(params.get('parameters', []))}")
            lines.append(f"  From Forms:        {len(params.get('forms_params', []))}")
            lines.append(f"  From AJAX:         {len(params.get('ajax_params', []))}")
            lines.append('')
            
            if params.get('unique_params'):
                lines.append('  UNIQUE PARAMETERS:')
                lines.append('  ' + '-' * 50)
                for param, count in sorted(params['unique_params'].items(), key=lambda x: x[1], reverse=True)[:30]:
                    lines.append(f"  {param:30s} - {count} occurrence(s)")
                lines.append('')
        
        # WordPress
        if 'wordpress' in self.data:
            wp = self.data['wordpress']
            lines.append(separator)
            lines.append('11. WORDPRESS SCAN RESULTS')
            lines.append(sub_separator)
            lines.append(f"  Is WordPress:      {wp.get('is_wordpress', False)}")
            lines.append(f"  Version:           {wp.get('version', 'N/A')}")
            lines.append(f"  Plugins Found:     {len(wp.get('plugins', []))}")
            lines.append(f"  Themes Found:      {len(wp.get('themes', []))}")
            lines.append(f"  Security Issues:   {len(wp.get('security_issues', []))}")
            lines.append('')
            
            if wp.get('plugins'):
                lines.append('  PLUGINS:')
                lines.append('  ' + '-' * 50)
                for i, plugin in enumerate(wp['plugins'][:20], 1):
                    lines.append(f"  {i:3d}. {plugin['name']} (Status: {plugin['status']})")
                lines.append('')
            
            if wp.get('themes'):
                lines.append('  THEMES:')
                lines.append('  ' + '-' * 50)
                for i, theme in enumerate(wp['themes'][:10], 1):
                    lines.append(f"  {i:3d}. {theme['name']} (Status: {theme['status']})")
                lines.append('')
            
            if wp.get('security_issues'):
                lines.append('  SECURITY ISSUES:')
                lines.append('  ' + '-' * 50)
                for issue in wp['security_issues']:
                    lines.append(f"  ! {issue}")
                lines.append('')
        
        # Directory Scan
        if 'directories' in self.data:
            dirs = self.data['directories']
            lines.append(separator)
            lines.append('12. DIRECTORY ENUMERATION')
            lines.append(sub_separator)
            found = [d for d in dirs if d.get('found')]
            lines.append(f"  Total Scanned:     {len(dirs)}")
            lines.append(f"  Found:             {len(found)}")
            lines.append('')
            
            if found:
                lines.append('  FOUND DIRECTORIES:')
                lines.append('  ' + '-' * 50)
                for i, d in enumerate(found[:50], 1):
                    lines.append(f"  {i:3d}. {d.get('path', 'N/A')} (Status: {d.get('status', 'N/A')})")
                    lines.append(f"      URL: {d.get('url', 'N/A')}")
                    lines.append(f"      Type: {d.get('content_type', 'N/A')}")
                    lines.append('')
        
        # Robots.txt
        if 'robots' in self.data:
            robots = self.data['robots']
            lines.append(separator)
            lines.append('13. ROBOTS.TXT ANALYSIS')
            lines.append(sub_separator)
            lines.append(f"  Exists:            {robots.get('exists', False)}")
            lines.append(f"  Disallowed Paths:  {len(robots.get('disallowed', []))}")
            lines.append(f"  Allowed Paths:     {len(robots.get('allowed', []))}")
            lines.append(f"  Sitemaps:          {len(robots.get('sitemaps', []))}")
            lines.append(f"  User Agents:       {len(robots.get('user_agents', []))}")
            lines.append('')
            
            if robots.get('disallowed'):
                lines.append('  DISALLOWED PATHS:')
                lines.append('  ' + '-' * 50)
                for path in robots['disallowed'][:50]:
                    lines.append(f"  - {path}")
                lines.append('')
        
        # Sitemap
        if 'sitemap' in self.data:
            sitemap = self.data['sitemap']
            lines.append(separator)
            lines.append('14. SITEMAP ANALYSIS')
            lines.append(sub_separator)
            lines.append(f"  Exists:            {sitemap.get('exists', False)}")
            lines.append(f"  Total URLs:        {sitemap.get('total', 0)}")
            lines.append('')
            
            if sitemap.get('urls'):
                lines.append('  SITEMAP URLS:')
                lines.append('  ' + '-' * 50)
                for i, url in enumerate(sitemap['urls'][:50], 1):
                    lines.append(f"  {i:3d}. {url}")
                if len(sitemap['urls']) > 50:
                    lines.append(f"  ... and {len(sitemap['urls']) - 50} more URLs")
                lines.append('')
        
        # Security Analysis
        if 'security' in self.data:
            sec = self.data['security']
            lines.append(separator)
            lines.append('15. SECURITY ANALYSIS')
            lines.append(sub_separator)
            lines.append(f"  Security Score:    {sec.get('security_score', 0)}/100")
            lines.append(f"  SSL Enabled:       {sec.get('ssl_info', {}).get('enabled', 'N/A')}")
            lines.append(f"  Present Headers:   {len(sec.get('security_headers', {}))}")
            lines.append(f"  Missing Headers:   {len(sec.get('missing_headers', []))}")
            lines.append(f"  Issues Found:      {len(sec.get('issues', []))}")
            lines.append('')
            
            if sec.get('missing_headers'):
                lines.append('  MISSING SECURITY HEADERS:')
                lines.append('  ' + '-' * 50)
                for header in sec['missing_headers']:
                    lines.append(f"  X {header}")
                lines.append('')
            
            if sec.get('issues'):
                lines.append('  SECURITY ISSUES:')
                lines.append('  ' + '-' * 50)
                for issue in sec['issues']:
                    lines.append(f"  ! {issue}")
                lines.append('')
        
        # Assets
        if 'assets' in self.data:
            assets = self.data['assets']
            lines.append(separator)
            lines.append('16. ASSETS SUMMARY')
            lines.append(sub_separator)
            lines.append(f"  Total Assets:      {assets.get('total_assets', 0)}")
            lines.append(f"  CSS Files:         {len(assets.get('css_files', []))}")
            lines.append(f"  Images:            {len(assets.get('images', []))}")
            lines.append(f"  Fonts:             {len(assets.get('fonts', []))}")
            lines.append(f"  Videos:            {len(assets.get('videos', []))}")
            lines.append(f"  Audios:            {len(assets.get('audios', []))}")
            lines.append(f"  IFrames:           {len(assets.get('iframes', []))}")
            lines.append('')
        
        # HTML Comments
        if 'comments' in self.data:
            comments = self.data['comments']
            lines.append(separator)
            lines.append('17. HTML COMMENTS (Potentially Hidden Info)')
            lines.append(sub_separator)
            lines.append(f"  Total Comments:    {len(comments)}")
            lines.append('')
            for i, comment in enumerate(comments[:30], 1):
                lines.append(f"  {i:3d}. {comment[:200]}")
            lines.append('')
        
        # Forms
        if 'forms' in self.data:
            forms = self.data['forms']
            lines.append(separator)
            lines.append('18. ALL FORMS')
            lines.append(sub_separator)
            lines.append(f"  Total Forms:       {len(forms)}")
            lines.append('')
            for i, form in enumerate(forms[:20], 1):
                lines.append(f"  {i:3d}. Action: {form.get('action', 'N/A')}")
                lines.append(f"      Method: {form.get('method', 'GET')}")
                lines.append(f"      Inputs: {len(form.get('inputs', []))}")
                lines.append('')
        
        # Tables
        if 'tables' in self.data:
            tables = self.data['tables']
            lines.append(separator)
            lines.append('19. TABLES')
            lines.append(sub_separator)
            lines.append(f"  Total Tables:      {len(tables)}")
            lines.append('')
            for i, table in enumerate(tables[:10], 1):
                lines.append(f"  {i:3d}. Headers: {', '.join(table.get('headers', []))}")
                lines.append(f"      Rows: {len(table.get('rows', []))}")
                lines.append('')
        
        # Headers
        if 'all_headers' in self.data:
            headers = self.data['all_headers']
            lines.append(separator)
            lines.append('20. ALL HTTP HEADERS')
            lines.append(sub_separator)
            for key, value in headers.items():
                lines.append(f"  {key:30s}: {value}")
            lines.append('')
        
        # Hidden inputs
        if 'hidden_inputs' in self.data:
            hidden = self.data['hidden_inputs']
            lines.append(separator)
            lines.append('21. HIDDEN INPUTS (Potentially Sensitive)')
            lines.append(sub_separator)
            lines.append(f"  Total:             {len(hidden)}")
            lines.append('')
            for i, inp in enumerate(hidden[:30], 1):
                lines.append(f"  {i:3d}. Name: {inp.get('name', 'N/A')} = {inp.get('value', 'N/A')[:100]}")
            lines.append('')
        
        # IFrames
        if 'iframes' in self.data:
            iframes = self.data['iframes']
            lines.append(separator)
            lines.append('22. IFRAMES')
            lines.append(sub_separator)
            lines.append(f"  Total:             {len(iframes)}")
            lines.append('')
            for i, iframe in enumerate(iframes[:20], 1):
                lines.append(f"  {i:3d}. Src: {iframe.get('src', 'N/A')}")
            lines.append('')
        
        # Open Graph
        if 'og_tags' in self.data:
            og = self.data['og_tags']
            lines.append(separator)
            lines.append('23. OPEN GRAPH & SOCIAL MEDIA TAGS')
            lines.append(sub_separator)
            for key, value in og.items():
                lines.append(f"  {key:30s}: {value}")
            lines.append('')
        
        # Directory Listings
        if 'directory_listings' in self.data and self.data['directory_listings']:
            dl = self.data['directory_listings']
            lines.append(separator)
            lines.append('24. OPEN DIRECTORY LISTINGS *** SECURITY RISK ***')
            lines.append(sub_separator)
            lines.append(f"  Total Found:       {len(dl)}")
            lines.append('')
            for i, r in enumerate(dl, 1):
                lines.append(f"  [{i:03d}] {r.get('url', 'N/A')}")
                lines.append(f"        Status      : {r.get('status', 'N/A')}")
                lines.append(f"        Server      : {r.get('server', 'N/A') or 'N/A'}")
                lines.append(f"        Server Type : {r.get('server_type', 'N/A')}")
                lines.append(f"        Title       : {r.get('title', 'N/A') or 'N/A'}")
                lines.append(f"        Files/Dirs  : {r.get('file_count', 0)}")
                lines.append(f"        Signature   : {r.get('signature', 'N/A')}")
                lines.append(f"        Discovered  : {r.get('discovered_at', 'N/A')}")
                lines.append('')
        
        lines.append(separator)
        lines.append('END OF REPORT')
        lines.append(separator)
        
        return '\n'.join(lines)
    
    def build_json_report(self) -> str:
        """Build a JSON report."""
        return json.dumps(self.data, indent=2, ensure_ascii=False, default=str)
    
    def save_text_report(self) -> str:
        """Save the text report to file."""
        text = self.build_text_report()
        output_path = self.output_path.replace('.json', '.txt')
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(text)
        return output_path
    
    def save_json_report(self) -> str:
        """Save the JSON report to file."""
        json_text = self.build_json_report()
        output_path = self.output_path if self.output_path.endswith('.json') else self.output_path + '.json'
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(json_text)
        return output_path
    
    def save_both_reports(self) -> Dict[str, str]:
        """Save both text and JSON reports."""
        text_path = self.save_text_report()
        json_path = self.save_json_report()
        return {'text': text_path, 'json': json_path}
