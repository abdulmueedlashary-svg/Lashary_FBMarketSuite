"""Tests for per-account proxy resolution in BrowserProfileService."""

from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.services.browser_profiles import BrowserProfileService


def test_account_with_dedicated_proxy_resolves_correctly():
    account = MarketplaceAccount(
        id="acc_proxy_1",
        name="Account 1",
        proxy="socks5://myuser:mypass@1.2.3.4:1080",
    )
    settings = {
        "proxy_type": "HTTP",
        "proxy_lines": "http://globaluser:globalpass@5.6.7.8:8080",
    }
    resolved = BrowserProfileService.resolve_account_proxy(account, settings)
    assert resolved is not None
    assert resolved["host"] == "1.2.3.4"
    assert resolved["port"] == 1080
    assert resolved["user"] == "myuser"
    assert resolved["pass"] == "mypass"


def test_account_without_proxy_falls_back_to_global_settings():
    account = MarketplaceAccount(
        id="acc_proxy_2",
        name="Account 2",
        proxy=None,
    )
    settings = {
        "proxy_type": "HTTP",
        "proxy_lines": "http://globaluser:globalpass@5.6.7.8:8080",
    }
    resolved = BrowserProfileService.resolve_account_proxy(account, settings)
    assert resolved is not None
    assert resolved["host"] == "5.6.7.8"
    assert resolved["port"] == 8080
    assert resolved["user"] == "globaluser"


def test_account_with_no_proxy_and_no_settings():
    account = MarketplaceAccount(
        id="acc_proxy_3",
        name="Account 3",
        proxy="",
    )
    settings = {"proxy_type": "NONE", "proxy_lines": ""}
    resolved = BrowserProfileService.resolve_account_proxy(account, settings)
    assert resolved is None


def test_account_with_proxy_disabled_ignores_proxy_and_falls_back():
    # Account has a proxy string, but proxy_enabled is False
    account = MarketplaceAccount(
        id="acc_proxy_4",
        name="Account 4",
        proxy="socks5://myuser:mypass@1.2.3.4:1080",
        proxy_enabled=False,
        proxy_type="SOCKS5",
    )
    # Global settings have a proxy
    settings = {
        "proxy_type": "HTTP",
        "proxy_lines": "http://globaluser:globalpass@5.6.7.8:8080",
    }
    resolved = BrowserProfileService.resolve_account_proxy(account, settings)
    # Must fallback to global settings because proxy_enabled is False
    assert resolved is not None
    assert resolved["host"] == "5.6.7.8"
    assert resolved["port"] == 8080
    assert resolved["user"] == "globaluser"

    # If global settings are NONE, resolved must be None (direct/Windows proxy)
    no_settings = {"proxy_type": "NONE", "proxy_lines": ""}
    resolved_none = BrowserProfileService.resolve_account_proxy(account, no_settings)
    assert resolved_none is None


def test_account_with_socks5_type_defaults_scheme():
    # Raw host:port without scheme, proxy_type is SOCKS5
    account = MarketplaceAccount(
        id="acc_proxy_5",
        name="Account 5",
        proxy="192.168.1.5:10000",
        proxy_enabled=True,
        proxy_type="SOCKS5",
    )
    resolved = BrowserProfileService.resolve_account_proxy(account, {})
    assert resolved is not None
    assert resolved["type"].upper() == "SOCKS5"
    assert resolved["host"] == "192.168.1.5"
    assert resolved["port"] == 10000


def test_account_with_http_type_defaults_scheme():
    # Raw external host:port without scheme, proxy_type is HTTP
    account = MarketplaceAccount(
        id="acc_proxy_6",
        name="Account 6",
        proxy="185.220.101.5:8888",
        proxy_enabled=True,
        proxy_type="HTTP",
    )
    resolved = BrowserProfileService.resolve_account_proxy(account, {})
    assert resolved is not None
    assert resolved["type"].upper() == "HTTP"
    assert resolved["host"] == "185.220.101.5"
    assert resolved["port"] == 8888


def test_marketplace_account_proxy_fields_serialization_roundtrip():
    account = MarketplaceAccount(
        id="acc_roundtrip",
        name="Roundtrip User",
        proxy="127.0.0.1:9050",
        proxy_type="SOCKS5",
        proxy_enabled=True,
    )
    data = account.to_dict()
    assert data["proxy"] == "127.0.0.1:9050"
    assert data["proxy_type"] == "SOCKS5"
    assert data["proxy_enabled"] is True

    restored = MarketplaceAccount.from_dict(data)
    assert restored.id == "acc_roundtrip"
    assert restored.proxy == "127.0.0.1:9050"
    assert restored.proxy_type == "SOCKS5"
    assert restored.proxy_enabled is True

