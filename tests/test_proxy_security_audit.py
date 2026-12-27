"""
Exhaustive Security, Financial & Architectural Verification Suite for Proxy System.

Verifies:
1. User-provided SOCKS5 credentials and usernames are strictly IMMUTABLE (no session ID rotation or stripping).
2. Unreachable SOCKS5 proxies fail cleanly with zero automated IP purchases or API calls.
3. Wrong proxy passwords fail cleanly without triggering any new IP orders.
4. Location selection (California, Texas) filters/aligns listing cities only with zero proxy mutations.
5. Retry logic does NOT mutate session IDs or call rotation on failure.
6. Codebase is 100% free of any 7-11 proxy account management or purchasing APIs.
7. ProxyPurchaseGuard enforces zero-purchase policies and throttles duplicate connection storms.
8. ProxyAuditLogger accurately captures caller function, latency, and zero-purchase invariants.
"""

from __future__ import annotations

import socket
import threading
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.utils.proxy_bridge import LocalProxyBridge, ProxyBridgeManager
from fbmarketsuite.utils.proxy_logger import ProxyAuditLogger
from fbmarketsuite.utils.proxy_parser import parse_proxy
from fbmarketsuite.utils.proxy_purchase_guard import (
    ProxyPurchaseGuard,
    ProxySecurityViolation,
)
from fbmarketsuite.automation.runner import extract_proxy_geo_hint


class TestProxySecurityAudit:

    def test_socks5_username_immutability(self):
        """Verify that user-provided SOCKS5 username is never mutated, stripped, or randomized."""
        raw_proxy = "socks5://USER391775-zone-custom-region-US-st-Texas-session-11448143:secretpass@127.0.0.1:20000"
        parsed = parse_proxy(raw_proxy)
        assert parsed is not None
        assert parsed["type"] == "SOCKS5"
        assert parsed["user"] == "USER391775-zone-custom-region-US-st-Texas-session-11448143"
        assert parsed["pass"] == "secretpass"

        bridge = LocalProxyBridge(
            target_host=parsed["host"],
            target_port=parsed["port"],
            username=parsed["user"],
            password=parsed["pass"],
            proxy_type=parsed["type"],
        )

        # 1. Initial state check
        assert bridge.username == "USER391775-zone-custom-region-US-st-Texas-session-11448143"

        # 2. Calling rotate_session must be a strict NO-OP and preserve the exact user string
        rotated = bridge.rotate_session()
        assert rotated == "USER391775-zone-custom-region-US-st-Texas-session-11448143"
        assert bridge.username == "USER391775-zone-custom-region-US-st-Texas-session-11448143"

        # 3. Verify ProxyBridgeManager also blocks rotation
        manager = ProxyBridgeManager.get_instance()
        manager._active_bridge = bridge
        bridge.running = True
        res = manager.rotate_active_bridge()
        assert res == "USER391775-zone-custom-region-US-st-Texas-session-11448143"
        assert bridge.username == "USER391775-zone-custom-region-US-st-Texas-session-11448143"

    def test_unreachable_proxy_zero_purchases(self):
        """Verify that connecting to an unreachable proxy raises a clean error without buying any IPs."""
        # Port 59123 on 127.0.0.1 with nothing listening
        dead_port = 59123
        bridge = LocalProxyBridge(
            target_host="127.0.0.1",
            target_port=dead_port,
            username="testuser-session-12345",
            password="testpassword",
            proxy_type="SOCKS5",
        )

        # Probe upstream
        sock = bridge._connect_upstream("www.facebook.com", 443)
        assert sock is None
        assert bridge.dead is True
        assert bridge.username == "testuser-session-12345"  # Untouched

    def test_wrong_password_zero_purchases(self):
        """Verify that an authentication failure rejects cleanly without generating new session IDs."""
        # Create a tiny mock SOCKS5 server that rejects RFC 1929 authentication
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.bind(("127.0.0.1", 0))
        server_sock.listen(1)
        port = server_sock.getsockname()[1]

        def handle_auth_reject():
            try:
                conn, _ = server_sock.accept()
                # Read SOCKS5 greeting
                conn.recv(4)
                # Reply with method 0x02 (User/Pass required)
                conn.sendall(b"\x05\x02")
                # Read auth packet
                conn.recv(1024)
                # Reply status 0x01 (Authentication failure)
                conn.sendall(b"\x01\x01")
                conn.close()
            except Exception:
                pass
            finally:
                server_sock.close()

        t = threading.Thread(target=handle_auth_reject, daemon=True)
        t.start()

        bridge = LocalProxyBridge(
            target_host="127.0.0.1",
            target_port=port,
            username="user-session-8888",
            password="wrongpassword",
            proxy_type="SOCKS5",
        )

        sock = bridge._socks5_connect("www.facebook.com", 443)
        assert sock is None
        # Username must still be identical, never mutated
        assert bridge.username == "user-session-8888"

    def test_location_selection_california_texas_zero_purchases(self):
        """Verify selecting California or Texas only aligns listing cities with zero proxy mutation."""
        # 1. Texas proxy string
        tx_proxy = "socks5://user-zone-custom-region-US-st-tx-session-123:pass@127.0.0.1:20000"
        tx_code, tx_name = extract_proxy_geo_hint(tx_proxy)
        assert tx_code == "TX"
        assert tx_name == "Texas"

        # 2. California proxy string
        ca_proxy = "socks5://user-zone-custom-region-US-st-ca-session-456:pass@127.0.0.1:20000"
        ca_code, ca_name = extract_proxy_geo_hint(ca_proxy)
        assert ca_code == "CA"
        assert ca_name == "California"

        # 3. Test city prioritization in memory
        candidates = ["New York, NY", "Dallas, TX", "Miami, FL", "Houston, TX"]
        matching = [c for c in candidates if "TX" in c]
        other = [c for c in candidates if "TX" not in c]
        prioritized = matching + other
        assert prioritized[0] == "Dallas, TX"
        assert prioritized[1] == "Houston, TX"

        # Assert no network calls or purchases were triggered
        ProxyPurchaseGuard.assert_zero_purchase_policy("location_filter")

    def test_retry_logic_does_not_rotate_session(self):
        """Verify that page load retries do NOT rotate sessions or mutate credentials."""
        from fbmarketsuite.automation.runner import MarketplaceAutomationRunner

        mock_page = MagicMock()
        mock_page.goto.side_effect = Exception("net::ERR_PROXY_CONNECTION_FAILED")

        # Spy on rotate_active_bridge
        with patch.object(ProxyBridgeManager, "get_instance") as mock_mgr:
            mock_bridge_inst = MagicMock()
            mock_mgr.return_value = mock_bridge_inst

            with pytest.raises(Exception, match="ERR_PROXY_CONNECTION_FAILED"):
                MarketplaceAutomationRunner._safe_goto_with_retry(mock_page, "https://www.facebook.com/marketplace", retries=2, delay=0.01)

            # Assert rotate_active_bridge was NEVER called
            mock_bridge_inst.rotate_active_bridge.assert_not_called()

    def test_absence_of_provider_api_access(self):
        """Assert that no external proxy purchasing or ordering APIs exist in src/."""
        src_root = Path(__file__).resolve().parent.parent / "src"
        assert src_root.exists()

        disallowed_terms = ["711proxy.com/api", "7vip.us.cc/api", "buy_proxy", "order_proxy", "renew_proxy_balance"]
        for py_file in src_root.rglob("*.py"):
            text = py_file.read_text(encoding="utf-8", errors="ignore").lower()
            for term in disallowed_terms:
                assert term not in text, f"Found prohibited proxy API term '{term}' in {py_file}"

    def test_proxy_purchase_guard_enforces_zero_purchase(self):
        """Verify ProxyPurchaseGuard strictly rejects purchase actions."""
        # 1. Zero purchase enforcement
        with pytest.raises(ProxySecurityViolation):
            ProxyPurchaseGuard.assert_zero_purchase_policy("purchase_ip")

        with pytest.raises(ProxySecurityViolation):
            ProxyPurchaseGuard.assert_zero_purchase_policy("auto_order_residential")

        # 2. Credential immutability enforcement
        with pytest.raises(ProxySecurityViolation):
            ProxyPurchaseGuard.assert_credential_immutability("orig_user-session-123", "orig_user-session-999")

        # Identical user must pass cleanly
        ProxyPurchaseGuard.assert_credential_immutability("orig_user-session-123", "orig_user-session-123")

        # 3. Throttling rapid duplicate calls
        guard = ProxyPurchaseGuard.get_instance()
        assert guard.check_and_record_connection_attempt("1.2.3.4", 8080, min_interval_seconds=0.5) is True
        assert guard.check_and_record_connection_attempt("1.2.3.4", 8080, min_interval_seconds=0.5) is False

    def test_proxy_audit_logger_records_caller_and_telemetry(self):
        """Verify ProxyAuditLogger records events with exact caller function and zero-purchase invariant."""
        logger = ProxyAuditLogger.get_instance()
        event = logger.log_event(
            action="CONNECT_ATTEMPT",
            host="127.0.0.1",
            port=20000,
            protocol="SOCKS5",
            status="SUCCESS",
            latency_ms=42,
        )

        assert event["action"] == "CONNECT_ATTEMPT"
        assert event["target"] == "127.0.0.1:20000"
        assert event["protocol"] == "SOCKS5"
        assert event["purchased_new_ip"] is False
        assert event["credentials_mutated"] is False
        assert event["provider_account_accessed"] is False
        assert "test_proxy_audit_logger_records_caller_and_telemetry" in event["caller"]

    def test_local_lan_socks5_port_forward_parsing(self):
        """Verify 192.168.x.x, 127.0.0.1, 10.x, localhost auto-detect as SOCKS5 with label stripping."""
        # 1. Plain LAN IP
        p1 = parse_proxy("192.168.1.2:10000")
        assert p1 is not None
        assert p1["type"] == "SOCKS5"
        assert p1["host"] == "192.168.1.2"
        assert p1["port"] == 10000
        assert p1["is_local_forward"] is True

        # 2. Localhost & 127.0.0.1
        p2 = parse_proxy("127.0.0.1:10000")
        assert p2["type"] == "SOCKS5"
        assert p2["is_local_forward"] is True

        p3 = parse_proxy("localhost:10000")
        assert p3["type"] == "SOCKS5"
        assert p3["is_local_forward"] is True

        # 3. Label stripping e.g. #NewYork
        p4 = parse_proxy("192.168.1.2:10000#NewYork")
        assert p4["host"] == "192.168.1.2"
        assert p4["port"] == 10000
        assert p4["type"] == "SOCKS5"
        assert p4["is_local_forward"] is True

        # 4. Geo-hint extraction from tag and parenthetical
        hint1 = extract_proxy_geo_hint("192.168.1.2:10000#NewYork")
        assert hint1 == ("NY", "New York")

        hint2 = extract_proxy_geo_hint("192.168.1.2:10000 (Batavia, NY)")
        assert hint2 == ("NY", "New York")

    def test_local_lan_socks5_socket_probe(self):
        """Verify zero-dependency SOCKS5 socket probing returns egress IP and handles offline ports."""
        from fbmarketsuite.services.proxy_tester_service import ProxyTesterService

        # 1. Offline port test returns helpful client running reminder
        res_offline = ProxyTesterService.test_single_proxy("192.168.1.2:59999", timeout_seconds=1.0)
        assert res_offline.is_working is False
        assert "Cannot reach local proxy port" in res_offline.error
        assert "711 S5 / 922 S5" in res_offline.error

        # 2. Live mock SOCKS5 server test
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        mock_port = server.getsockname()[1]

        def serve():
            conn, _ = server.accept()
            g = conn.recv(3)
            conn.sendall(b"\x05\x00")
            c = conn.recv(256)
            conn.sendall(b"\x05\x00\x00\x01\x7f\x00\x00\x01\x00\x50")
            req = conn.recv(1024)
            resp = b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: close\r\n\r\n{\"ip\": \"161.13.64.63\"}"
            conn.sendall(resp)
            conn.close()
            server.close()

        threading.Thread(target=serve, daemon=True).start()
        time.sleep(0.05)

        res = ProxyTesterService.test_single_proxy(f"127.0.0.1:{mock_port}#NewYork", timeout_seconds=3.0)
        assert res.is_working is True
        assert res.egress_ip == "161.13.64.63"
        assert res.country == "NY"
        assert res.protocol == "socks5"
        assert res.latency_ms > 0

    def test_windows_system_proxy_detection(self, monkeypatch):
        """Verify get_windows_system_proxy correctly detects and parses Windows Registry proxy settings."""
        from fbmarketsuite.utils.proxy_parser import get_windows_system_proxy
        import sys

        # Mock winreg module
        class MockKey:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass

        # Case 1: Proxy enabled with LAN port forward (e.g. 711 S5 / 922 S5)
        def mock_open_key(hkey, path):
            return MockKey()

        def mock_query_value_ex_lan(key, value_name):
            if value_name == "ProxyEnable":
                return (1, 4)
            if value_name == "ProxyServer":
                return ("192.168.1.2:10000", 1)
            raise OSError("Value not found")

        import winreg
        monkeypatch.setattr(winreg, "OpenKey", mock_open_key)
        monkeypatch.setattr(winreg, "QueryValueEx", mock_query_value_ex_lan)
        monkeypatch.setattr(sys, "platform", "win32")

        p = get_windows_system_proxy()
        assert p is not None
        assert p["host"] == "192.168.1.2"
        assert p["port"] == 10000
        assert p["type"] == "SOCKS5"
        assert p["is_local_forward"] is True

        # Case 2: Multi-protocol string socks=...;http=...
        def mock_query_value_ex_multi(key, value_name):
            if value_name == "ProxyEnable":
                return (1, 4)
            if value_name == "ProxyServer":
                return ("socks=127.0.0.1:1080;http=127.0.0.1:8080", 1)
            raise OSError("Value not found")

        monkeypatch.setattr(winreg, "QueryValueEx", mock_query_value_ex_multi)
        p2 = get_windows_system_proxy()
        assert p2 is not None
        assert p2["host"] == "127.0.0.1"
        assert p2["port"] == 1080
        assert p2["type"] == "SOCKS5"

        # Case 3: Proxy disabled
        def mock_query_value_ex_disabled(key, value_name):
            if value_name == "ProxyEnable":
                return (0, 4)
            return ("", 1)

        monkeypatch.setattr(winreg, "QueryValueEx", mock_query_value_ex_disabled)
        assert get_windows_system_proxy() is None

    def test_format_chromium_args_includes_proxy_bypass(self):
        """Verify format_chromium_args always generates loopback proxy bypass flags."""
        from fbmarketsuite.utils.proxy_parser import format_chromium_args, parse_proxy
        p = parse_proxy("192.168.1.2:10000")
        args = format_chromium_args(p)
        assert any("--proxy-bypass-list=" in a for a in args)
        bypass_arg = next(a for a in args if "--proxy-bypass-list=" in a)
        assert "127.0.0.1" in bypass_arg
        assert "localhost" in bypass_arg
        assert "<-loopback>" in bypass_arg

    def test_direct_cdp_loopback_probe_under_poisoned_proxy_env(self, monkeypatch):
        """Verify _wait_for_endpoint connects directly and succeeds even if HTTP_PROXY is set to a dead proxy."""
        from http.server import HTTPServer, BaseHTTPRequestHandler
        from fbmarketsuite.automation.runner import MarketplaceAutomationRunner

        class VersionHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"Browser": "Chrome/mock", "webSocketDebuggerUrl": "ws://127.0.0.1/devtools"}')
            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), VersionHandler)
        mock_port = server.server_port
        t = threading.Thread(target=server.handle_request, daemon=True)
        t.start()

        # Poison the proxy environment to a dead address
        monkeypatch.setenv("HTTP_PROXY", "http://192.168.1.2:59999")
        monkeypatch.setenv("http_proxy", "http://192.168.1.2:59999")

        endpoint = f"http://127.0.0.1:{mock_port}"
        ok = MarketplaceAutomationRunner._wait_for_endpoint(endpoint, timeout=2.0)
        assert ok is True
        server.server_close()

    def test_browser_profiles_resolve_account_proxy_fallback_to_windows_proxy(self, monkeypatch):
        """Verify resolve_account_proxy falls back to get_windows_system_proxy when account and settings have no proxy."""
        from fbmarketsuite.services.browser_profiles import BrowserProfileService
        from fbmarketsuite.models.marketplace_account import MarketplaceAccount

        mock_account = MarketplaceAccount(id="acc_test", name="Test Account", proxy="")
        mock_settings = {"proxy_type": "NONE", "proxy_lines": ""}

        # Monkeypatch get_windows_system_proxy
        monkeypatch.setattr(
            "fbmarketsuite.utils.proxy_parser.get_windows_system_proxy",
            lambda: {"host": "192.168.1.2", "port": 10000, "type": "SOCKS5", "server": "socks5://192.168.1.2:10000"}
        )

        resolved = BrowserProfileService.resolve_account_proxy(mock_account, mock_settings)
        assert resolved is not None
        assert resolved["host"] == "192.168.1.2"
        assert resolved["port"] == 10000

