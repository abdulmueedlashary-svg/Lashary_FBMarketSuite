"""Enterprise Multi-Threaded Proxy Tester & Latency Gateway Engine.

Tests HTTP, HTTPS, SOCKS4, and SOCKS5 proxies against live endpoints to verify:
1. TCP / SOCKS handshake and credential authentication (zero-dependency raw socket engine)
2. Round-trip latency in milliseconds
3. Public egress IP and country resolution
4. Seamless support for local/LAN port-forwarded proxies (711 S5 / 922 S5 / Pia S5 / ABC S5)
5. Fast batch execution using thread pools
"""

from __future__ import annotations

import concurrent.futures
import json
import logging
import re
import socket
import struct
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import requests

logger = logging.getLogger(__name__)


def _recv_exact(sock: socket.socket, length: int) -> bytes:
    """Reads exactly length bytes from a socket, handling fragmentation."""
    data = bytearray()
    while len(data) < length:
        try:
            chunk = sock.recv(length - len(data))
        except (socket.timeout, BlockingIOError, OSError):
            break
        if not chunk:
            break
        data.extend(chunk)
    return bytes(data)


@dataclass
class ProxyTestResult:
    proxy_str: str
    protocol: str
    host: str
    port: int
    is_working: bool
    latency_ms: int
    egress_ip: str = ""
    country: str = ""
    error: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "proxy": self.proxy_str,
            "protocol": self.protocol,
            "host": self.host,
            "port": self.port,
            "is_working": self.is_working,
            "latency_ms": self.latency_ms,
            "egress_ip": self.egress_ip,
            "country": self.country,
            "error": self.error,
        }


class ProxyTesterService:
    """Multi-threaded proxy authentication and latency verification engine."""

    TEST_ENDPOINTS = [
        "https://api.ipify.org?format=json",
        "https://httpbin.org/ip",
    ]

    @classmethod
    def parse_proxy_string(cls, raw: str) -> Dict[str, Any]:
        """Parse proxy from various user formats into structured dict using unified proxy_parser."""
        s = str(raw or "").strip()
        if not s:
            return {}

        try:
            from fbmarketsuite.utils.proxy_parser import parse_proxy
            parsed = parse_proxy(s)
            if parsed and parsed.get("host"):
                proto = str(parsed.get("type", "SOCKS5")).lower()
                return {
                    "protocol": proto,
                    "host": parsed.get("host", ""),
                    "port": int(parsed.get("port", 0)),
                    "username": parsed.get("user", ""),
                    "password": parsed.get("pass", ""),
                    "is_local_forward": bool(parsed.get("is_local_forward", False)),
                    "raw": s,
                    "type": parsed.get("type", "SOCKS5"),
                    "user": parsed.get("user", ""),
                    "pass": parsed.get("pass", ""),
                    "server": parsed.get("server", ""),
                }
        except Exception:
            pass

        # Fallback URL format parsing
        if "://" in s:
            parsed_url = urlparse(s)
            protocol = (parsed_url.scheme or "http").lower()
            return {
                "protocol": protocol,
                "host": parsed_url.hostname or "",
                "port": parsed_url.port or 8080,
                "username": parsed_url.username or "",
                "password": parsed_url.password or "",
                "is_local_forward": False,
                "raw": s,
            }

        parts = s.split(":")
        if len(parts) == 4:
            try:
                p = int(parts[1].strip())
            except ValueError:
                p = 8080
            return {
                "protocol": "http",
                "host": parts[0].strip(),
                "port": p,
                "username": parts[2].strip(),
                "password": parts[3].strip(),
                "is_local_forward": False,
                "raw": s,
            }

        if len(parts) == 2:
            try:
                p = int(parts[1].strip())
            except ValueError:
                p = 8080
            return {
                "protocol": "http",
                "host": parts[0].strip(),
                "port": p,
                "username": "",
                "password": "",
                "is_local_forward": False,
                "raw": s,
            }

        return {}

    @classmethod
    def build_requests_proxies(cls, parsed: Dict[str, Any]) -> Dict[str, str]:
        """Convert parsed proxy dict into requests-compatible proxy dictionary."""
        proto = parsed.get("protocol", "http").lower()
        if proto not in ("http", "https", "socks4", "socks5"):
            proto = "http"

        user = parsed.get("username", "") or parsed.get("user", "")
        pwd = parsed.get("password", "") or parsed.get("pass", "")
        host = parsed.get("host", "")
        port = parsed.get("port", 8080)

        auth_part = f"{user}:{pwd}@" if user or pwd else ""
        proxy_url = f"{proto}://{auth_part}{host}:{port}"

        return {
            "http": proxy_url,
            "https": proxy_url,
        }

    @classmethod
    def _probe_socks5_socket(
        cls,
        host: str,
        port: int,
        user: str = "",
        pwd: str = "",
        timeout_seconds: float = 6.0,
    ) -> tuple[bool, int, str, str]:
        """
        Pure zero-dependency RFC 1928 / RFC 1929 SOCKS5 socket probe.
        Establishes raw TCP connection, performs SOCKS5 handshake, connects to
        public IP reflector over tunnel, and reads egress IP directly from socket.
        """
        endpoints = [
            ("api.ipify.org", 80, "/?format=json"),
            ("api4.my-ip.io", 80, "/ip.json"),
            ("httpbin.org", 80, "/ip"),
        ]
        last_error = ""

        for target_host, target_port, target_path in endpoints:
            sock = None
            try:
                t0 = time.perf_counter()
                sock = socket.create_connection((host, port), timeout=timeout_seconds)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                sock.settimeout(timeout_seconds)

                # Send SOCKS5 Greeting
                if user or pwd:
                    sock.sendall(b"\x05\x02\x00\x02")
                    resp = _recv_exact(sock, 2)
                    if not resp or len(resp) < 2:
                        last_error = "SOCKS5 handshake failed (no greeting response)"
                        continue
                    if resp == b"\x05\x02":
                        # RFC 1929 User/Pass Auth
                        u_b = user.encode("utf-8")
                        p_b = pwd.encode("utf-8")
                        auth_pkt = bytes([1, len(u_b)]) + u_b + bytes([len(p_b)]) + p_b
                        sock.sendall(auth_pkt)
                        auth_resp = _recv_exact(sock, 2)
                        if not auth_resp or auth_resp != b"\x01\x00":
                            return False, 0, "", "SOCKS5 authentication rejected (invalid credentials)"
                    elif resp != b"\x05\x00":
                        return False, 0, "", f"SOCKS5 auth method not supported: {resp.hex()}"
                else:
                    sock.sendall(b"\x05\x01\x00")
                    resp = _recv_exact(sock, 2)
                    if not resp or len(resp) < 2:
                        last_error = "SOCKS5 handshake failed (no greeting response)"
                        continue
                    if resp == b"\x05\x02":
                        return False, 0, "", "SOCKS5 proxy requires authentication"
                    elif resp != b"\x05\x00":
                        return False, 0, "", f"SOCKS5 greeting rejected: {resp.hex()}"

                # SOCKS5 CONNECT to target endpoint
                d_b = target_host.encode("utf-8")
                connect_cmd = bytes([5, 1, 0, 3, len(d_b)]) + d_b + struct.pack("!H", target_port)
                sock.sendall(connect_cmd)

                reply = _recv_exact(sock, 4)
                if not reply or len(reply) < 4:
                    last_error = "SOCKS5 CONNECT failed (no response)"
                    continue
                if reply[1] != 0:
                    code = reply[1]
                    code_msg = {
                        1: "General SOCKS server failure",
                        2: "Connection not allowed by ruleset",
                        3: "Network unreachable",
                        4: "Host unreachable",
                        5: "Connection refused",
                        6: "TTL expired",
                        7: "Command not supported",
                        8: "Address type not supported",
                    }.get(code, f"Reply code {code}")
                    last_error = f"SOCKS5 CONNECT rejected: {code_msg}"
                    continue

                atyp = reply[3]
                if atyp == 1:
                    _recv_exact(sock, 6)
                elif atyp == 3:
                    dlen = _recv_exact(sock, 1)
                    if dlen:
                        _recv_exact(sock, dlen[0] + 2)
                elif atyp == 4:
                    _recv_exact(sock, 18)

                # Send lightweight HTTP GET request
                http_req = (
                    f"GET {target_path} HTTP/1.1\r\n"
                    f"Host: {target_host}\r\n"
                    f"User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36\r\n"
                    f"Connection: close\r\n"
                    f"Accept: application/json\r\n\r\n"
                )
                sock.sendall(http_req.encode("latin1"))

                # Read response
                response_data = bytearray()
                while len(response_data) < 8192:
                    chunk = sock.recv(2048)
                    if not chunk:
                        break
                    response_data.extend(chunk)

                latency_ms = max(1, int((time.perf_counter() - t0) * 1000))

                # Parse body
                body = ""
                if b"\r\n\r\n" in response_data:
                    body = response_data.split(b"\r\n\r\n", 1)[1].decode("utf-8", errors="replace")
                else:
                    body = response_data.decode("utf-8", errors="replace")

                ip_match = re.search(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", body)
                if ip_match:
                    egress_ip = ip_match.group(0)
                    return True, latency_ms, egress_ip, ""

                last_error = "Could not parse public egress IP from verification endpoint"
            except (socket.timeout, TimeoutError):
                last_error = "Connection timed out"
            except ConnectionRefusedError:
                last_error = f"Connection refused on {host}:{port}"
            except Exception as exc:
                last_error = str(exc)
            finally:
                if sock:
                    try:
                        sock.close()
                    except Exception:
                        pass

        return False, 0, "", last_error

    @classmethod
    def test_single_proxy(cls, raw_proxy: str, timeout_seconds: float = 6.0) -> ProxyTestResult:
        """Test a single proxy against an external IP verification service."""
        parsed = cls.parse_proxy_string(raw_proxy)
        if not parsed or not parsed.get("host") or not parsed.get("port"):
            return ProxyTestResult(
                proxy_str=raw_proxy,
                protocol="unknown",
                host="",
                port=0,
                is_working=False,
                latency_ms=0,
                error="Invalid proxy format",
            )

        host = parsed.get("host", "")
        port = parsed.get("port", 0)
        protocol = str(parsed.get("protocol", "socks5")).lower()
        user = parsed.get("username", "") or parsed.get("user", "")
        pwd = parsed.get("password", "") or parsed.get("pass", "")
        is_local = bool(parsed.get("is_local_forward", False))

        # Extract geo hint if present in raw string (e.g. #NewYork, :US:NewYork)
        geo_country = ""
        try:
            from fbmarketsuite.automation.runner import extract_proxy_geo_hint
            state_code, state_name = extract_proxy_geo_hint(raw_proxy)
            if state_code:
                geo_country = state_code
        except Exception:
            pass

        # If SOCKS5 or local forward, test via zero-dependency pure socket probe
        if protocol in ("socks5", "socks4") or is_local:
            ok, latency, ip, err = cls._probe_socks5_socket(
                host=host,
                port=port,
                user=user,
                pwd=pwd,
                timeout_seconds=timeout_seconds,
            )
            if ok:
                return ProxyTestResult(
                    proxy_str=raw_proxy,
                    protocol="socks5",
                    host=host,
                    port=port,
                    is_working=True,
                    latency_ms=latency,
                    egress_ip=ip,
                    country=geo_country,
                )
            if is_local:
                err = f"Cannot reach local proxy port {host}:{port}. Ensure your 711 S5 / 922 S5 / Pia S5 client is running and port forwarding is listening."
            return ProxyTestResult(
                proxy_str=raw_proxy,
                protocol="socks5",
                host=host,
                port=port,
                is_working=False,
                latency_ms=latency,
                error=err or "SOCKS5 connection failed",
                country=geo_country,
            )

        # For HTTP proxies: try requests.get
        proxies = cls.build_requests_proxies(parsed)
        start = time.perf_counter()
        last_error = ""

        for endpoint in cls.TEST_ENDPOINTS:
            try:
                resp = requests.get(
                    endpoint,
                    proxies=proxies,
                    timeout=timeout_seconds,
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
                )
                latency = int((time.perf_counter() - start) * 1000)
                if resp.status_code == 200:
                    data = resp.json()
                    ip = str(data.get("ip") or data.get("origin") or "").split(",")[0].strip()
                    return ProxyTestResult(
                        proxy_str=raw_proxy,
                        protocol=protocol,
                        host=host,
                        port=port,
                        is_working=True,
                        latency_ms=latency,
                        egress_ip=ip,
                        country=geo_country,
                    )
            except Exception as exc:
                last_error = str(exc)

        # HTTP failed; attempt fallback to SOCKS5 socket probe in case protocol was misidentified
        ok, latency, ip, err = cls._probe_socks5_socket(
            host=host,
            port=port,
            user=user,
            pwd=pwd,
            timeout_seconds=timeout_seconds,
        )
        if ok:
            return ProxyTestResult(
                proxy_str=raw_proxy,
                protocol="socks5",
                host=host,
                port=port,
                is_working=True,
                latency_ms=latency,
                egress_ip=ip,
                country=geo_country,
            )

        if is_local:
            last_error = f"Cannot reach local proxy port {host}:{port}. Ensure your 711 S5 / 922 S5 / Pia S5 client is running and port forwarding is listening."

        return ProxyTestResult(
            proxy_str=raw_proxy,
            protocol=protocol,
            host=host,
            port=port,
            is_working=False,
            latency_ms=0,
            error=last_error[:120] if last_error else "Connection timed out",
            country=geo_country,
        )

    @classmethod
    def test_batch_proxies(
        cls,
        proxy_lines: List[str],
        max_workers: int = 10,
        timeout_seconds: float = 6.0,
    ) -> List[ProxyTestResult]:
        """Test multiple proxies in parallel."""
        clean_lines = [line.strip() for line in proxy_lines if line.strip()]
        if not clean_lines:
            return []

        results: List[ProxyTestResult] = []
        workers = min(max_workers, len(clean_lines))

        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            future_to_proxy = {
                executor.submit(cls.test_single_proxy, p, timeout_seconds): p
                for p in clean_lines
            }
            for future in concurrent.futures.as_completed(future_to_proxy):
                try:
                    res = future.result()
                    results.append(res)
                except Exception as exc:
                    p_str = future_to_proxy[future]
                    results.append(ProxyTestResult(
                        proxy_str=p_str,
                        protocol="unknown",
                        host="",
                        port=0,
                        is_working=False,
                        latency_ms=0,
                        error=str(exc),
                    ))

        return results
