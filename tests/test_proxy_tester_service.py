"""Tests for ProxyTesterService: parsing, proxy dict building, and batch execution logic."""

from fbmarketsuite.services.proxy_tester_service import ProxyTesterService


def test_parse_proxy_string():
    # URL format
    p1 = ProxyTesterService.parse_proxy_string("socks5://user123:pass456@192.168.1.50:1080")
    assert p1["protocol"] == "socks5"
    assert p1["host"] == "192.168.1.50"
    assert p1["port"] == 1080
    assert p1["username"] == "user123"
    assert p1["password"] == "pass456"

    # Colon format host:port:user:pass
    p2 = ProxyTesterService.parse_proxy_string("global.proxy.net:8080:seller:secret")
    assert p2["host"] == "global.proxy.net"
    assert p2["port"] == 8080
    assert p2["username"] == "seller"
    assert p2["password"] == "secret"

    # Simple host:port
    p3 = ProxyTesterService.parse_proxy_string("127.0.0.1:8888")
    assert p3["host"] == "127.0.0.1"
    assert p3["port"] == 8888
    assert p3["username"] == ""


def test_build_requests_proxies():
    parsed = {
        "protocol": "socks5",
        "host": "proxy.example.com",
        "port": 9050,
        "username": "alice",
        "password": "bob",
    }
    proxies = ProxyTesterService.build_requests_proxies(parsed)
    assert proxies["http"] == "socks5://alice:bob@proxy.example.com:9050"
    assert proxies["https"] == "socks5://alice:bob@proxy.example.com:9050"


def test_test_single_proxy_invalid_format():
    res = ProxyTesterService.test_single_proxy("invalid_no_port")
    assert res.is_working is False
    assert "Invalid proxy format" in res.error
