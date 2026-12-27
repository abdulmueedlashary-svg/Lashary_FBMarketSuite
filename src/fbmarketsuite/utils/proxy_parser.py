"""
Proxy string auto-parser, normalizer, and browser proxy configuration generator.
Supports formats:
- host:port:username:password (e.g. global.rotip.7vip.us.cc:20000:USER391775-zone...:cc6932)
- scheme://username:password@host:port
- username:password@host:port
- scheme://host:port:username:password
- host:port
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional


# Residential proxy networks that always use HTTP CONNECT with session-bound
# usernames. The username format (USER391775-zone-custom-region-US-session-…)
# is Luminati / Bright Data / IPRoyal style and is incompatible with bare
# SOCKS5 handshakes, so we must default to HTTP for these vendors.
_RESIDENTIAL_PROVIDERS = (
    "7vip", "711proxy", "711", "iproyal", "luminati", "brightdata", "bright-data",
    "smartproxy", "proxy-seller", "proxy_seller", "oxylabs",
    "netnut", "webshare", "922s5", "922s", "922proxy",
    "rotip", "asocks",
)


def parse_proxy(raw_string: str, default_type: str = "SOCKS5") -> Optional[Dict[str, Any]]:
    """
    Parses a single raw proxy string into a structured dictionary.
    Auto-detects SOCKS5 vs HTTP scheme, host, port, username, and password.
    Transparently decrypts DPAPI-encrypted strings if stored encrypted.
    """
    if not raw_string:
        return None

    cleaned = str(raw_string).strip()
    if not cleaned:
        return None

    # Transparently decrypt DPAPI-encrypted strings
    if cleaned.startswith("dpapi:"):
        try:
            from fbmarketsuite.storage.local_storage import LocalStorage
            decrypted = LocalStorage.decrypt_data(cleaned)
            if decrypted and decrypted.strip():
                cleaned = decrypted.strip()
        except Exception:
            pass

    proxy_type = default_type.upper()
    if proxy_type not in {"HTTP", "SOCKS5"}:
        proxy_type = "SOCKS5"

    # Strip optional trailing comments/labels like #NewYork or (Batavia, NY)
    if "#" in cleaned:
        cleaned = cleaned.split("#", 1)[0].strip()
    cleaned = re.sub(r"\s*\([^)]*\)\s*$", "", cleaned).strip()

    # Scheme detection
    if re.match(r"^https?://", cleaned, re.I):
        proxy_type = "HTTP"
        cleaned = re.sub(r"^https?://", "", cleaned, flags=re.I)
    elif re.match(r"^socks[5]?://", cleaned, re.I):
        proxy_type = "SOCKS5"
        cleaned = re.sub(r"^socks[5]?://", "", cleaned, flags=re.I)

    # 1. Format: username:password@host:port
    if "@" in cleaned:
        auth_part, host_part = cleaned.rsplit("@", 1)
        user = ""
        password = ""
        if ":" in auth_part:
            user, password = auth_part.split(":", 1)
        else:
            user = auth_part

        host = ""
        port = 1080
        ipv6_host_match = re.match(r"^\[([a-fA-F0-9:]+)\](?::(\d+))?$", host_part)
        if ipv6_host_match:
            host = ipv6_host_match.group(1)
            port_str = ipv6_host_match.group(2)
            if port_str:
                try:
                    port = int(port_str)
                except ValueError:
                    port = 1080
        elif ":" in host_part:
            host, port_str = host_part.split(":", 1)
            try:
                port = int(port_str)
            except ValueError:
                port = 1080
        else:
            host = host_part

        return _build_proxy_dict(proxy_type, host, port, user, password, raw_string)

    # Check for IPv6 bracketed format [2001:db8::1]:port or [2001:db8::1]:port:user:pass
    ipv6_match = re.match(r"^\[([a-fA-F0-9:]+)\]:(\d+)(?::([^:]+):([^:]+))?$", cleaned)
    if ipv6_match:
        host, port_str, user, password = ipv6_match.groups()
        return _build_proxy_dict(proxy_type, host, int(port_str), user or "", password or "", raw_string)

    # 2. Split by colon
    parts = [p.strip() for p in cleaned.split(":") if p.strip()]

    # Format: host:port:username:password
    if len(parts) == 4:
        host, port_str, user, password = parts
        try:
            port = int(port_str)
        except ValueError:
            port = 1080
        return _build_proxy_dict(proxy_type, host, port, user, password, raw_string)

    # Format: host:port
    if len(parts) == 2:
        host, port_str = parts
        try:
            port = int(port_str)
        except ValueError:
            port = 1080
        return _build_proxy_dict(proxy_type, host, port, "", "", raw_string)

    # Format: host:port:username
    if len(parts) == 3:
        host, port_str, user = parts
        try:
            port = int(port_str)
        except ValueError:
            port = 1080
        return _build_proxy_dict(proxy_type, host, port, user, "", raw_string)

    return None


def _is_local_forward_host(host: str) -> bool:
    h = host.lower().strip()
    if h in {"127.0.0.1", "localhost", "0.0.0.0"}:
        return True
    if h.startswith("192.168.") or h.startswith("10.") or h.startswith("127."):
        return True
    if h.startswith("172."):
        parts = h.split(".")
        if len(parts) >= 2 and parts[1].isdigit() and 16 <= int(parts[1]) <= 31:
            return True
    return False


def _build_proxy_dict(
    proxy_type: str, host: str, port: int, user: str, password: str, original: str
) -> Dict[str, Any]:
    host = host.strip()
    user = user.strip()
    password = password.strip()
    host_lower = host.lower()
    is_local_forward = _is_local_forward_host(host)

    # Local / LAN Port Forwarding (e.g. 192.168.1.2:10000, 127.0.0.1:10000 from 711 S5, 922 S5, Pia S5)
    # These desktop clients universally forward traffic over local unauthenticated SOCKS5 ports.
    if is_local_forward and not original.lower().startswith("http"):
        proxy_type = "SOCKS5"
    # Auto-detect residential providers that always speak HTTP CONNECT.
    elif any(provider in host_lower for provider in _RESIDENTIAL_PROVIDERS):
        if proxy_type == "SOCKS5" and not original.lower().startswith("socks"):
            proxy_type = "HTTP"
    # Auto-detect bare SOCKS5 only when the user clearly meant it (explicit
    # scheme, or an obvious SOCKS-only port, or a "socks" hint in the host).
    elif "socks" in host_lower or (port in {1080, 10800, 1081} and not user):
        if proxy_type == "HTTP" and not original.lower().startswith("http"):
            proxy_type = "SOCKS5"

    scheme_prefix = "socks5" if proxy_type == "SOCKS5" else "http"
    url_host = f"[{host}]" if ":" in host and not host.startswith("[") else host
    server_url = f"{scheme_prefix}://{url_host}:{port}"
    
    formatted = f"{url_host}:{port}"
    if user:
        formatted += f":{user}"
        if password:
            formatted += f":{password}"

    return {
        "type": proxy_type,
        "host": host,
        "port": port,
        "user": user,
        "pass": password,
        "server": server_url,
        "formatted": formatted,
        "original": original.strip(),
        "is_authenticated": bool(user),
        "is_local_forward": is_local_forward,
    }


def parse_proxy_lines(raw_lines: str, default_type: str = "SOCKS5") -> List[Dict[str, Any]]:
    """Parses multiline proxy string inputs and returns a list of valid proxy dicts."""
    results = []
    if not raw_lines:
        return results
    for line in raw_lines.splitlines():
        parsed = parse_proxy(line, default_type)
        if parsed and parsed["host"]:
            results.append(parsed)
    return results


def get_active_proxy_dict(settings: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Extracts and parses the first active proxy from settings dict."""
    proxy_type = str(settings.get("proxy_type", "NONE")).upper()
    if proxy_type == "NONE":
        return None
    raw_lines = str(settings.get("proxy_lines", "")).strip()
    if not raw_lines:
        return None
    parsed_list = parse_proxy_lines(raw_lines, default_type=proxy_type)
    return parsed_list[0] if parsed_list else None


def get_windows_system_proxy() -> Optional[Dict[str, Any]]:
    """
    Reads Windows System Proxy settings from HKCU registry.
    Returns parsed proxy dict if ProxyEnable == 1 and ProxyServer is present, else None.
    Handles both single 'host:port' and multi-protocol 'socks=...;http=...'.
    """
    try:
        import sys
        if sys.platform != "win32":
            return None
        import winreg
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            try:
                enabled, _ = winreg.QueryValueEx(key, "ProxyEnable")
                if not enabled:
                    return None
            except OSError:
                return None

            try:
                server, _ = winreg.QueryValueEx(key, "ProxyServer")
            except OSError:
                return None

            if not server or not str(server).strip():
                return None

            server_str = str(server).strip()
            selected_proxy = None
            default_type = "SOCKS5"

            if ";" in server_str or "=" in server_str:
                entries = server_str.split(";")
                entry_map = {}
                for entry in entries:
                    if "=" in entry:
                        proto, val = entry.split("=", 1)
                        entry_map[proto.strip().lower()] = val.strip()
                    elif entry.strip():
                        entry_map["all"] = entry.strip()
                if "socks" in entry_map:
                    selected_proxy = entry_map["socks"]
                    default_type = "SOCKS5"
                elif "http" in entry_map:
                    selected_proxy = entry_map["http"]
                    default_type = "HTTP"
                elif "https" in entry_map:
                    selected_proxy = entry_map["https"]
                    default_type = "HTTP"
                elif "all" in entry_map:
                    selected_proxy = entry_map["all"]
                    default_type = "SOCKS5"
            else:
                selected_proxy = server_str

            if selected_proxy:
                return parse_proxy(selected_proxy, default_type=default_type)
    except Exception:
        pass
    return None


def format_chromium_args(proxy_dict: Optional[Dict[str, Any]]) -> List[str]:
    """Generates Chromium command-line flags for the active proxy."""
    if not proxy_dict or not proxy_dict.get("host"):
        return []
    try:
        from fbmarketsuite.utils.proxy_bridge import ProxyBridgeManager
        bridge_port = ProxyBridgeManager.get_instance().ensure_bridge(proxy_dict)
        if bridge_port:
            return [
                f"--proxy-server=http://127.0.0.1:{bridge_port}",
                "--proxy-bypass-list=<-loopback>;127.0.0.1;localhost;<local>",
            ]
    except Exception:
        pass
    scheme = "socks5" if proxy_dict.get("type", "SOCKS5") == "SOCKS5" else "http"
    host = proxy_dict["host"]
    port = proxy_dict["port"]
    return [
        f"--proxy-server={scheme}://{host}:{port}",
        "--proxy-bypass-list=<-loopback>;127.0.0.1;localhost;<local>",
    ]


def format_playwright_proxy(proxy_dict: Optional[Dict[str, Any]]) -> Optional[Dict[str, str]]:
    """Generates Playwright proxy launch parameter dictionary."""
    if not proxy_dict or not proxy_dict.get("host"):
        return None
    config = {"server": proxy_dict["server"]}
    if proxy_dict.get("user"):
        config["username"] = proxy_dict["user"]
    if proxy_dict.get("pass"):
        config["password"] = proxy_dict["pass"]
    return config
