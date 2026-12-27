"""
Marketplace Account & Cookie Group Data Models
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, Any, Optional


@dataclass
class MarketplaceAccount:
    """Represents a saved Facebook account container/profile."""
    id: str
    name: str
    sub_name: str = "Default"
    login_method: str = "auto"  # auto, browser, cookies, or credentials
    username: Optional[str] = None
    password: Optional[str] = None
    cookies_json: Optional[str] = None
    c_user: Optional[str] = None
    two_factor_secret: Optional[str] = None  # RFC 6238 base32 secret for 2FA
    group_name: str = "Default Group"
    profile_dir: Optional[str] = None
    preferred_browser: str = "auto"  # auto, chrome, edge, ixbrowser, manual
    browser_path: Optional[str] = None
    ix_profile_id: Optional[str] = None
    status: str = "Active"  # "Active", "Logged Out", "Error"
    last_used: Optional[str] = None
    proxy: Optional[str] = None
    proxy_type: str = "SOCKS5"
    proxy_enabled: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "sub_name": self.sub_name,
            "login_method": self.login_method,
            "username": self.username,
            "password": self.password,
            "cookies_json": self.cookies_json,
            "c_user": self.c_user,
            "two_factor_secret": self.two_factor_secret,
            "group_name": self.group_name,
            "profile_dir": self.profile_dir,
            "preferred_browser": self.preferred_browser,
            "browser_path": self.browser_path,
            "ix_profile_id": self.ix_profile_id,
            "status": self.status,
            "last_used": self.last_used or datetime.now(timezone.utc).isoformat(),
            "proxy": self.proxy,
            "proxy_type": self.proxy_type or "SOCKS5",
            "proxy_enabled": bool(self.proxy_enabled and self.proxy),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MarketplaceAccount":
        raw_proxy = data.get("proxy")
        p_enabled = data.get("proxy_enabled")
        if p_enabled is None:
            p_enabled = bool(raw_proxy and str(raw_proxy).strip())
        return cls(
            id=data.get("id", ""),
            name=data.get("name", "FB Account"),
            sub_name=data.get("sub_name", "Default"),
            login_method=data.get("login_method", "auto"),
            username=data.get("username"),
            password=data.get("password"),
            cookies_json=data.get("cookies_json"),
            c_user=data.get("c_user"),
            two_factor_secret=data.get("two_factor_secret") or data.get("twoFactorSecret"),
            group_name=data.get("group_name", "Default Group"),
            profile_dir=data.get("profile_dir"),
            preferred_browser=data.get("preferred_browser", "auto"),
            browser_path=data.get("browser_path"),
            ix_profile_id=str(data.get("ix_profile_id")) if data.get("ix_profile_id") not in (None, "") else None,
            status=data.get("status", "Active"),
            last_used=data.get("last_used"),
            proxy=raw_proxy,
            proxy_type=str(data.get("proxy_type") or data.get("proxyType") or "SOCKS5").upper(),
            proxy_enabled=bool(p_enabled),
        )
