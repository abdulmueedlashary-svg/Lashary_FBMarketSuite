import unittest
import sys
from pathlib import Path

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from fbmarketsuite.utils.proxy_parser import parse_proxy, parse_proxy_lines, get_active_proxy_dict, format_chromium_args, format_playwright_proxy


class TestProxyParser(unittest.TestCase):

    def test_parse_socks5_colon_format(self):
        raw = "global.rotip.7vip.us.cc:20000:USER391775-zone-custom-region-US-st-Florida-session-11448143:cc6932"
        res = parse_proxy(raw)
        self.assertIsNotNone(res)
        # 7vip / rotip residential providers always speak HTTP CONNECT with
        # session-bound usernames; the parser auto-detects them as HTTP rather
        # than SOCKS5 so the bridge sends the right framing.
        self.assertEqual(res["type"], "HTTP")
        self.assertEqual(res["host"], "global.rotip.7vip.us.cc")
        self.assertEqual(res["port"], 20000)
        self.assertEqual(res["user"], "USER391775-zone-custom-region-US-st-Florida-session-11448143")
        self.assertEqual(res["pass"], "cc6932")
        self.assertEqual(res["server"], "http://global.rotip.7vip.us.cc:20000")
        self.assertTrue(res["is_authenticated"])

    def test_parse_url_format(self):
        raw = "socks5://user123:pass456@192.168.1.100:8080"
        res = parse_proxy(raw)
        self.assertIsNotNone(res)
        self.assertEqual(res["type"], "SOCKS5")
        self.assertEqual(res["host"], "192.168.1.100")
        self.assertEqual(res["port"], 8080)
        self.assertEqual(res["user"], "user123")
        self.assertEqual(res["pass"], "pass456")

    def test_parse_simple_host_port(self):
        raw = "1.2.3.4:8080"
        res = parse_proxy(raw, default_type="HTTP")
        self.assertIsNotNone(res)
        self.assertEqual(res["type"], "HTTP")
        self.assertEqual(res["host"], "1.2.3.4")
        self.assertEqual(res["port"], 8080)
        self.assertFalse(res["is_authenticated"])

    def test_format_chromium_args(self):
        # The Chromium flag should always carry the active proxy; either via a
        # local bridge (when the bridge can reach a host) or via a direct
        # --proxy-server flag pointing at the upstream provider.
        res = parse_proxy("global.rotip.7vip.us.cc:20000:user:pass")
        args = format_chromium_args(res)
        self.assertEqual(len(args), 2)
        flag = args[0]
        self.assertTrue(
            flag.startswith("--proxy-server=http://127.0.0.1:")
            or flag.startswith("--proxy-server=http://global.rotip.7vip.us.cc:20000")
            or flag.startswith("--proxy-server=socks5://global.rotip.7vip.us.cc:20000"),
            f"unexpected chromium proxy flag: {flag}",
        )

    def test_format_playwright_proxy(self):
        res = parse_proxy("global.rotip.7vip.us.cc:20000:user:pass")
        pw_proxy = format_playwright_proxy(res)
        self.assertEqual(pw_proxy["server"], "http://global.rotip.7vip.us.cc:20000")
        self.assertEqual(pw_proxy["username"], "user")
        self.assertEqual(pw_proxy["password"], "pass")

    def test_cookie_payload_parsing(self):
        from fbmarketsuite.services.browser_profiles import BrowserProfileService
        raw_netscape = ".facebook.com\tTRUE\t/\tTRUE\t1700000000\tc_user\t100012345678"
        cookies = BrowserProfileService.parse_cookies_payload(raw_netscape)
        self.assertEqual(len(cookies), 1)
        self.assertEqual(cookies[0]["name"], "c_user")
        self.assertEqual(cookies[0]["value"], "100012345678")
        self.assertEqual(cookies[0]["domain"], ".facebook.com")

    def test_ipv6_bracketed_formats(self):
        # 1. Bare IPv6 with port
        res1 = parse_proxy("[2001:db8::1]:8080", default_type="HTTP")
        self.assertIsNotNone(res1)
        self.assertEqual(res1["host"], "2001:db8::1")
        self.assertEqual(res1["port"], 8080)
        self.assertEqual(res1["server"], "http://[2001:db8::1]:8080")

        # 2. IPv6 with user:pass@
        res2 = parse_proxy("socks5://alice:secret@[2001:db8::2]:1080")
        self.assertIsNotNone(res2)
        self.assertEqual(res2["host"], "2001:db8::2")
        self.assertEqual(res2["port"], 1080)
        self.assertEqual(res2["user"], "alice")
        self.assertEqual(res2["pass"], "secret")
        self.assertEqual(res2["type"], "SOCKS5")
        self.assertEqual(res2["server"], "socks5://[2001:db8::2]:1080")

        # 3. IPv6 with host:port:user:pass colon separated
        res3 = parse_proxy("[2001:db8::3]:9050:bob:pwd123")
        self.assertIsNotNone(res3)
        self.assertEqual(res3["host"], "2001:db8::3")
        self.assertEqual(res3["port"], 9050)
        self.assertEqual(res3["user"], "bob")
        self.assertEqual(res3["pass"], "pwd123")


if __name__ == "__main__":
    unittest.main()
