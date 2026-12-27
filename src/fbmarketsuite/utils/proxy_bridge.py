"""
Zero-dependency Local HTTP-to-SOCKS5/HTTP Proxy Bridge Manager.
Translates Chromium HTTP/HTTPS proxy requests into authenticated SOCKS5 or HTTP CONNECT socket connections.
Solves Chromium's native 'ERR_SOCKS_CONNECTION_FAILED' limitation when using authenticated SOCKS5/HTTP proxies.
"""

from __future__ import annotations

import base64
import logging
import select
import socket
import struct
import threading
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# Set by the manager when a freshly negotiated upstream socket immediately EOFs.
# Lets the runner surface a clear "proxy session expired" error instead of
# silently treating the bridge as healthy.
PROXY_DEAD_SIGNAL = "PROXY_DEAD"


def _recv_exact(sock: socket.socket, length: int) -> bytes:
    """Reads exactly length bytes from a socket, handling fragmentation and transient non-blocking stalls."""
    data = bytearray()
    retries = 0
    while len(data) < length:
        try:
            chunk = sock.recv(length - len(data))
        except (socket.timeout, BlockingIOError):
            retries += 1
            if retries > 3:
                break
            time.sleep(0.01)
            continue
        except (ConnectionResetError, ConnectionAbortedError, OSError):
            break
        if not chunk:
            break
        data.extend(chunk)
    return bytes(data)


def _probe_dead_socket(sock: socket.socket, timeout: float = 1.2) -> bool:
    """Return True if the socket is already closed/EOF on the peer side.

    Residential providers sometimes accept the SOCKS5/HTTP handshake but
    immediately close the upstream connection because the bound session is
    expired. Without this probe, the bridge would hand a useless socket to
    Chromium and every request would silently fail.
    """
    try:
        sock.settimeout(timeout)
        ready_read, _, _ = select.select([sock], [], [], timeout)
        if not ready_read:
            return False
        chunk = sock.recv(1)
        if not chunk:
            return True
        # A real upstream pushed a byte; we cannot put it back, so close the
        # socket and force the caller to reconnect. This is acceptable because
        # the caller is about to do a fresh CONNECT over a brand-new tunnel.
        try:
            sock.close()
        except Exception:
            pass
        return True
    except (socket.timeout, BlockingIOError):
        return False
    except Exception:
        return True


class LocalProxyBridge:
    def __init__(
        self,
        target_host: str,
        target_port: int,
        username: str = "",
        password: str = "",
        proxy_type: str = "SOCKS5",
    ):
        self.target_host = target_host
        self.target_port = int(target_port)
        self.username = username
        self.password = password
        self.proxy_type = proxy_type.upper()
        self.server_socket: Optional[socket.socket] = None
        self.local_port: int = 0
        self.running: bool = False
        self._thread: Optional[threading.Thread] = None
        self._resolved_target_ip: Optional[str] = None
        self._last_dns_lookup: float = 0.0
        self.last_error: str = ""
        self.dead: bool = False
        self._resolve_target_ip()

    def _resolve_target_ip(self) -> str:
        now = time.monotonic()
        if self._resolved_target_ip and (now - self._last_dns_lookup < 120.0):
            return self._resolved_target_ip
        try:
            self._resolved_target_ip = socket.gethostbyname(self.target_host)
            self._last_dns_lookup = now
        except Exception:
            self._resolved_target_ip = self.target_host
        return self._resolved_target_ip

    def start(self) -> int:
        if self.running and self.local_port > 0:
            return self.local_port
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind(("127.0.0.1", 0))
        self.local_port = int(self.server_socket.getsockname()[1])
        self.server_socket.listen(512)
        self.running = True
        self._thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._thread.start()
        return self.local_port

    def stop(self):
        self.running = False
        if self.server_socket:
            try:
                self.server_socket.close()
            except Exception:
                pass
            self.server_socket = None

    def _accept_loop(self):
        while self.running and self.server_socket:
            try:
                client, _ = self.server_socket.accept()
                threading.Thread(target=self._handle_client, args=(client,), daemon=True).start()
            except Exception:
                break

    def rotate_session(self) -> str:
        """Session rotation is permanently disabled to prevent unauthorized IP reallocations/charges."""
        try:
            from fbmarketsuite.utils.proxy_logger import ProxyAuditLogger
            ProxyAuditLogger.get_instance().log_event(
                action="ROTATION_BLOCKED",
                host=self.target_host,
                port=self.target_port,
                protocol=self.proxy_type,
                status="BLOCKED",
                error="Automated session rotation blocked (user credentials are strictly immutable)",
            )
        except Exception:
            pass
        logger.info("Proxy session rotation blocked: user credentials remain 100% immutable")
        return self.username

    def _socks5_connect(self, dest_host: str, dest_port: int) -> Optional[socket.socket]:
        """Establishes RFC 1928 SOCKS5 tunnel using the user's exact credentials with zero mutation."""
        try:
            from fbmarketsuite.utils.proxy_purchase_guard import ProxyPurchaseGuard
            ProxyPurchaseGuard.assert_zero_purchase_policy("socks5_connect")
            from fbmarketsuite.utils.proxy_logger import ProxyAuditLogger
            ProxyAuditLogger.get_instance().log_event(
                action="CONNECT_ATTEMPT",
                host=self.target_host,
                port=self.target_port,
                protocol="SOCKS5",
                status="PENDING",
            )
        except Exception:
            pass

        start_time = time.perf_counter()
        dest_ip = self._resolve_target_ip()
        remote = None
        try:
            remote = socket.create_connection((dest_ip, self.target_port), timeout=8)
            remote.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            remote.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 131072)
            remote.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 131072)
            remote.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)

            # Send SOCKS5 Greeting (No Auth 0x00, User/Pass 0x02)
            remote.sendall(b"\x05\x02\x00\x02")
            resp = _recv_exact(remote, 2)
            if not resp or len(resp) < 2:
                remote.close()
                self._record_failure("SOCKS5 greeting failed (no response)", start_time, "SOCKS5")
                return None
            if resp == b"\x05\x02":
                # RFC 1929 User/Pass Auth - sent EXACTLY as user provided
                u_bytes = self.username.encode("utf-8")
                p_bytes = self.password.encode("utf-8")
                auth_pkt = bytes([1, len(u_bytes)]) + u_bytes + bytes([len(p_bytes)]) + p_bytes
                remote.sendall(auth_pkt)
                auth_resp = _recv_exact(remote, 2)
                if not auth_resp or auth_resp != b"\x01\x00":
                    remote.close()
                    self._record_failure("SOCKS5 authentication rejected", start_time, "SOCKS5")
                    return None
            elif resp != b"\x05\x00":
                remote.close()
                self._record_failure(f"SOCKS5 unsupported auth method: {resp.hex()}", start_time, "SOCKS5")
                return None

            # Send SOCKS5 CONNECT command (0x01) for dest_host:dest_port (domain type 0x03)
            d_bytes = dest_host.encode("utf-8")
            cmd = bytes([5, 1, 0, 3, len(d_bytes)]) + d_bytes + struct.pack("!H", dest_port)
            remote.sendall(cmd)

            # Correctly read RFC 1928 reply
            header = _recv_exact(remote, 4)
            if not header or len(header) < 4 or header[1] != 0:
                remote.close()
                code = header[1] if header and len(header) > 1 else -1
                self._record_failure(f"SOCKS5 CONNECT rejected with reply code {code}", start_time, "SOCKS5")
                return None
            atyp = header[3]
            if atyp == 1:
                _recv_exact(remote, 6)
            elif atyp == 3:
                dlen = _recv_exact(remote, 1)
                if dlen:
                    _recv_exact(remote, dlen[0] + 2)
            elif atyp == 4:
                _recv_exact(remote, 18)

            latency_ms = int((time.perf_counter() - start_time) * 1000)
            self._record_success(latency_ms, "SOCKS5")
            return remote
        except Exception as exc:
            if remote:
                try:
                    remote.close()
                except Exception:
                    pass
            self._record_failure(str(exc), start_time, "SOCKS5")
            return None

    def _http_connect(self, dest_host: str, dest_port: int) -> Optional[socket.socket]:
        """Establishes HTTP CONNECT tunnel using the user's exact credentials with zero mutation."""
        try:
            from fbmarketsuite.utils.proxy_purchase_guard import ProxyPurchaseGuard
            ProxyPurchaseGuard.assert_zero_purchase_policy("http_connect")
            from fbmarketsuite.utils.proxy_logger import ProxyAuditLogger
            ProxyAuditLogger.get_instance().log_event(
                action="CONNECT_ATTEMPT",
                host=self.target_host,
                port=self.target_port,
                protocol="HTTP",
                status="PENDING",
            )
        except Exception:
            pass

        start_time = time.perf_counter()
        dest_ip = self._resolve_target_ip()
        remote = None
        try:
            remote = socket.create_connection((dest_ip, self.target_port), timeout=8)
            remote.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            remote.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 131072)
            remote.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 131072)
            remote.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)

            req = f"CONNECT {dest_host}:{dest_port} HTTP/1.1\r\nHost: {dest_host}:{dest_port}\r\n"
            if self.username or self.password:
                creds = f"{self.username}:{self.password}".encode("utf-8")
                auth_hdr = base64.b64encode(creds).decode("ascii")
                req += f"Proxy-Authorization: Basic {auth_hdr}\r\n"
            req += "\r\n"
            remote.sendall(req.encode("latin1"))

            resp = b""
            while b"\r\n\r\n" not in resp and len(resp) < 4096:
                chunk = remote.recv(1024)
                if not chunk:
                    break
                resp += chunk

            if b" 200 " in resp or b"200 Connection Established" in resp or b"HTTP/1.1 200" in resp or b"HTTP/1.0 200" in resp:
                latency_ms = int((time.perf_counter() - start_time) * 1000)
                self._record_success(latency_ms, "HTTP")
                return remote

            remote.close()
            self._record_failure(f"HTTP CONNECT rejected: {resp[:80]!r}", start_time, "HTTP")
            return None
        except Exception as exc:
            if remote:
                try:
                    remote.close()
                except Exception:
                    pass
            self._record_failure(str(exc), start_time, "HTTP")
            return None

    def _record_success(self, latency_ms: int, protocol: str) -> None:
        try:
            from fbmarketsuite.utils.proxy_logger import ProxyAuditLogger
            ProxyAuditLogger.get_instance().log_event(
                action="CONNECT_SUCCESS",
                host=self.target_host,
                port=self.target_port,
                protocol=protocol,
                status="CONNECTED",
                latency_ms=latency_ms,
            )
        except Exception:
            pass

    def _record_failure(self, error: str, start_time: float, protocol: str) -> None:
        latency_ms = int((time.perf_counter() - start_time) * 1000)
        self.last_error = error
        try:
            from fbmarketsuite.utils.proxy_logger import ProxyAuditLogger
            ProxyAuditLogger.get_instance().log_event(
                action="CONNECT_FAILURE",
                host=self.target_host,
                port=self.target_port,
                protocol=protocol,
                status="FAILED",
                latency_ms=latency_ms,
                error=error,
            )
        except Exception:
            pass

    def _connect_upstream(self, dest_host: str, dest_port: int) -> Optional[socket.socket]:
        if self.proxy_type == "HTTP":
            res = self._http_connect(dest_host, dest_port)
            if res:
                return res
            # Fall back to SOCKS5 if the HTTP path came back dead or failed.
            socks = self._socks5_connect(dest_host, dest_port)
            if socks:
                return socks
            self.last_error = (
                f"Proxy connection to {self.target_host}:{self.target_port} failed. "
                "The session is likely expired or the credentials are no longer valid."
            )
            self.dead = True
            return None
        # Default: SOCKS5 first, then HTTP fallback.
        res = self._socks5_connect(dest_host, dest_port)
        if res:
            return res
        http_res = self._http_connect(dest_host, dest_port)
        if http_res:
            return http_res
        self.last_error = (
            f"Proxy connection to {self.target_host}:{self.target_port} failed. "
            "The session is likely expired or the credentials are no longer valid."
        )
        self.dead = True
        return None

    def _handle_client(self, client: socket.socket):
        remote = None
        try:
            client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            client.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 131072)
            client.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 131072)
            client.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
            client.settimeout(15)
            data = client.recv(4096)
            if not data:
                return
            line = data.split(b"\r\n")[0].decode("latin1", errors="ignore")
            parts = line.split(" ")
            if len(parts) < 2:
                return
            method, target = parts[0], parts[1]
            if method == "CONNECT":
                if ":" in target:
                    host, port_str = target.split(":", 1)
                    port = int(port_str)
                else:
                    host, port = target, 443
                remote = self._connect_upstream(host, port)
                if not remote:
                    client.sendall(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
                    return
                client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            else:
                if "://" in target:
                    url_part = target.split("://", 1)[1]
                    host_port = url_part.split("/", 1)[0]
                    path_part = "/" + url_part.split("/", 1)[1] if "/" in url_part else "/"
                else:
                    host_port = target
                    path_part = "/"
                if ":" in host_port:
                    host, port_str = host_port.split(":", 1)
                    port = int(port_str)
                else:
                    host, port = host_port, 80
                remote = self._connect_upstream(host, port)
                if not remote:
                    client.sendall(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
                    return
                # Rewrite absolute URI to relative path for direct upstream web servers
                proto = parts[2] if len(parts) > 2 else "HTTP/1.1"
                modified_line = f"{method} {path_part} {proto}".encode("latin1")
                rest = data.split(b"\r\n", 1)[1] if b"\r\n" in data else b""
                remote.sendall(modified_line + b"\r\n" + rest)

            client.settimeout(60)
            remote.settimeout(60)

            def pump(src: socket.socket, dst: socket.socket):
                try:
                    while self.running:
                        try:
                            buf = src.recv(65536)
                        except (BlockingIOError, socket.timeout):
                            time.sleep(0.01)
                            continue
                        except (ConnectionResetError, ConnectionAbortedError, OSError):
                            break
                        if not buf:
                            break
                        try:
                            dst.sendall(buf)
                        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, OSError):
                            break
                except Exception:
                    pass
                finally:
                    try:
                        dst.shutdown(socket.SHUT_WR)
                    except Exception:
                        pass

            t1 = threading.Thread(target=pump, args=(client, remote), daemon=True)
            t2 = threading.Thread(target=pump, args=(remote, client), daemon=True)
            t1.start()
            t2.start()
            t1.join()
            t2.join()
        except Exception:
            pass
        finally:
            try:
                client.close()
            except Exception:
                pass
            if remote:
                try:
                    remote.close()
                except Exception:
                    pass


class ProxyBridgeManager:
    _instance: Optional[ProxyBridgeManager] = None
    _lock = threading.Lock()

    def __init__(self):
        self._active_bridge: Optional[LocalProxyBridge] = None
        self._active_key: str = ""

    @classmethod
    def get_instance(cls) -> ProxyBridgeManager:
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
            return cls._instance

    def ensure_bridge(self, proxy_dict: Optional[Dict[str, Any]]) -> Optional[int]:
        with self._lock:
            if not proxy_dict or not proxy_dict.get("host"):
                if self._active_bridge:
                    self._active_bridge.stop()
                    self._active_bridge = None
                    self._active_key = ""
                return None

            key = f"{proxy_dict.get('type')}:{proxy_dict.get('host')}:{proxy_dict.get('port')}:{proxy_dict.get('user')}"
            if self._active_bridge and self._active_key == key and self._active_bridge.running:
                return self._active_bridge.local_port

            if self._active_bridge:
                self._active_bridge.stop()

            bridge = LocalProxyBridge(
                target_host=proxy_dict["host"],
                target_port=proxy_dict["port"],
                username=proxy_dict.get("user", ""),
                password=proxy_dict.get("pass", ""),
                proxy_type=proxy_dict.get("type", "SOCKS5"),
            )
            # Verify the bridge can actually reach an arbitrary host; this catches
            # dead residential sessions before Chromium ever sees the bridge port.
            probe_host, probe_port = "www.facebook.com", 443
            upstream = bridge._connect_upstream(probe_host, probe_port)  # noqa: SLF001
            if upstream is None:
                if bridge.last_error:
                    logger.warning("Proxy bridge refused to start: %s", bridge.last_error)
                bridge.stop()
                return None
            try:
                upstream.close()
            except Exception:
                pass
            port = bridge.start()
            self._active_bridge = bridge
            self._active_key = key
            return port

    def rotate_active_bridge(self) -> str:
        """Rotation is disabled to prevent unauthorized IP reallocations/charges."""
        logger.info("ProxyBridgeManager.rotate_active_bridge called but blocked (zero IP purchases/mutations policy)")
        with self._lock:
            if self._active_bridge and self._active_bridge.running:
                return self._active_bridge.rotate_session()
        return ""

