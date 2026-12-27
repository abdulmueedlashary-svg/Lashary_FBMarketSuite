# Canonical Cookie Normalizer and Facebook Session Validator
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Tuple


def normalize_same_site(val: Any) -> Optional[str]:
    if val is None:
        return None
    raw = str(val).strip().casefold()
    if raw in {'strict'}:
        return 'Strict'
    if raw in {'lax'}:
        return 'Lax'
    if raw in {'none', 'no_restriction', 'no restriction'}:
        return 'None'
    if raw in {'unspecified', '-1', ''}:
        return None
    return None


def parse_cookie_expiration(item: Dict[str, Any]) -> Optional[float]:
    for key in ('expirationDate', 'expires', 'expiry', 'Expires'):
        if key in item and item[key] not in (None, -1, '', 'Session', 'session'):
            try:
                exp = float(item[key])
                if exp > 0:
                    return exp
            except (TypeError, ValueError):
                pass
    return None


def is_valid_facebook_domain(raw_dom: Any) -> Tuple[bool, str]:
    """Validate Facebook domain strictly using hostname boundaries."""
    if raw_dom is None:
        return True, '.facebook.com'
    dom = str(raw_dom).strip().lower()
    if not dom or dom in {'none', 'null', 'undefined', '""', "''"}:
        return True, '.facebook.com'

    # Must match valid hostname syntax (letters, digits, dots, hyphens; no consecutive dots or ports)
    if not re.fullmatch(r'^\.?[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*$', dom):
        return False, ''

    clean_dom = dom.lstrip('.')
    if clean_dom == 'facebook.com':
        return True, '.facebook.com'

    if clean_dom.endswith('.facebook.com'):
        prefix = clean_dom[:-len('.facebook.com')]
        if prefix and not prefix.endswith('.'):
            return True, '.facebook.com'

    return False, ''


def normalize_cookies_payload(raw: str | None) -> List[Dict[str, Any]]:
    if not raw or not isinstance(raw, str) or not raw.strip():
        return []

    # Strip UTF-8 BOM and leading/trailing whitespace
    raw_text = raw.lstrip('\ufeff').strip()
    parsed: Any = None
    try:
        parsed = json.loads(raw_text)
    except (json.JSONDecodeError, TypeError):
        parsed = None

    raw_items: List[Dict[str, Any]] = []

    if isinstance(parsed, list):
        raw_items = [item for item in parsed if isinstance(item, dict)]
    elif isinstance(parsed, dict) and isinstance(parsed.get('cookies'), list):
        raw_items = [item for item in parsed['cookies'] if isinstance(item, dict)]
    elif isinstance(parsed, dict):
        for name, value in parsed.items():
            if isinstance(value, (str, int, float)) and str(name).strip():
                raw_items.append({
                    'name': str(name).strip(),
                    'value': str(value).strip(),
                    'domain': '.facebook.com',
                    'path': '/',
                })
    else:
        for line in raw_text.splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if '\t' in line:
                parts = line.split('\t')
                if len(parts) >= 7:
                    domain_raw, flag, path, secure, expiration, name, value = parts[:7]
                    raw_items.append({
                        'name': name.strip(),
                        'value': value.strip(),
                        'domain': domain_raw.strip(),
                        'path': path.strip() or '/',
                        'secure': secure.strip().casefold() in {'true', '1', 'yes'},
                        'expires': expiration.strip(),
                    })
            elif ';' in line:
                for part in line.split(';'):
                    if '=' not in part:
                        continue
                    name, value = part.split('=', 1)
                    if name.strip():
                        raw_items.append({
                            'name': name.strip(),
                            'value': value.strip(),
                            'domain': '.facebook.com',
                            'path': '/',
                        })
            elif '=' in line:
                name, value = line.split('=', 1)
                if name.strip():
                    raw_items.append({
                        'name': name.strip(),
                        'value': value.strip(),
                        'domain': '.facebook.com',
                        'path': '/',
                    })

    normalized_by_name: Dict[str, Dict[str, Any]] = {}

    for item in raw_items:
        if not isinstance(item, dict) or not item.get('name'):
            continue

        name = str(item['name']).strip()
        val = str(item.get('value', '')).strip()
        if not name:
            continue

        is_valid, domain = is_valid_facebook_domain(item.get('domain'))
        if not is_valid:
            # Foreign / suffix-confusion / non-Facebook domains are strictly rejected
            continue

        path = str(item.get('path', '/')).strip() or '/'

        cookie: Dict[str, Any] = {
            'name': name,
            'value': val,
            'domain': domain,
            'path': path,
        }

        if 'secure' in item:
            cookie['secure'] = bool(item['secure'])

        if 'httpOnly' in item:
            cookie['httpOnly'] = bool(item['httpOnly'])
        elif 'httponly' in item:
            cookie['httpOnly'] = bool(item['httponly'])

        exp = parse_cookie_expiration(item)
        if exp is not None:
            cookie['expires'] = exp

        same_site = normalize_same_site(item.get('sameSite'))
        if same_site:
            cookie['sameSite'] = same_site

        normalized_by_name[name] = cookie

    return list(normalized_by_name.values())


def extract_c_user_from_cookies(cookies: List[Dict[str, Any]]) -> Optional[str]:
    for item in cookies:
        if str(item.get('name', '')).strip() == 'c_user':
            val = str(item.get('value', '')).strip()
            if val.isdigit() and 1 <= len(val) <= 30:
                return val
            match = re.search(r"\b(\d{1,30})\b", val)
            if match:
                return match.group(1)
    return None


def inspect_cookies_payload(raw: str | None) -> Tuple[bool, str, int, Optional[str]]:
    if not raw or not isinstance(raw, str) or not raw.strip():
        return False, 'No cookies were provided.', 0, None

    cookies = normalize_cookies_payload(raw)
    if not cookies:
        return False, 'No valid Facebook cookies could be parsed from the supplied text.', 0, None

    names = {str(item.get('name', '')).strip() for item in cookies}
    c_user = extract_c_user_from_cookies(cookies)

    if not c_user:
        return False, f'The c_user cookie is missing ({len(cookies)} cookies found). Export a complete signed-in Facebook session.', len(cookies), None

    if 'xs' not in names:
        return False, f'The xs session cookie is missing ({len(cookies)} cookies found). This cookie export cannot authenticate.', len(cookies), c_user

    return True, f"Ready: {len(cookies)} cookies found for Facebook account {c_user}.", len(cookies), c_user
