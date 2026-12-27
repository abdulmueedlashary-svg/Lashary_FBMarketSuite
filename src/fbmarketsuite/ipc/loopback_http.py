"""Shared HTTP boundary for the desktop and browser callback listeners."""

from __future__ import annotations

import json
import re
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from typing import Any


class LoopbackRequestHandler(BaseHTTPRequestHandler):
    max_body_bytes = 2_000_000
    timeout = 10

    @property
    def loopback_hosts(self) -> set[str]:
        port = self.server.server_port
        return {f"127.0.0.1:{port}", f"localhost:{port}"}

    def parse_request(self) -> bool:
        if not super().parse_request():
            return False
        self.close_connection = True
        if self.request_version not in {"HTTP/1.0", "HTTP/1.1"}:
            self.send_error(HTTPStatus.HTTP_VERSION_NOT_SUPPORTED)
            return False

        target = self.requestline.split()[1]
        if len(target) > 8192 or not target.startswith("/") or target.startswith("//"):
            self.send_error(HTTPStatus.BAD_REQUEST, "Invalid request target")
            return False

        hosts = self.headers.get_all("Host", [])
        if len(hosts) != 1 or hosts[0].lower() not in self.loopback_hosts:
            self.send_error(HTTPStatus.FORBIDDEN, "A loopback Host is required")
            return False

        origins = self.headers.get_all("Origin", [])
        if origins and (len(origins) != 1 or origins[0] != f"http://{hosts[0].lower()}"):
            self.send_error(HTTPStatus.FORBIDDEN, "Origin is not allowed")
            return False

        lengths = self.headers.get_all("Content-Length", [])
        if (
            "Transfer-Encoding" in self.headers
            or "Expect" in self.headers
            or self.headers.defects
            or any("\r" in value or "\n" in value for _, value in self.headers.raw_items())
            or len(lengths) > 1
            or any(not re.fullmatch(r"[0-9]{1,9}", length) for length in lengths)
        ):
            self.send_error(HTTPStatus.BAD_REQUEST, "Invalid request framing")
            return False
        self.body_length = int(lengths[0]) if lengths else 0
        if self.body_length > self.max_body_bytes:
            self._drain_near_limit_body()
            self.send_error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            return False
        if self.command != "POST" and self.body_length:
            self.send_error(HTTPStatus.BAD_REQUEST, "Unexpected request body")
            return False
        return True

    def _drain_near_limit_body(self) -> None:
        # Winsock can reset the connection if a body is still being sent when
        # the server replies and closes. Drain a small, bounded overshoot only.
        if self.body_length > self.max_body_bytes + 4096:
            return
        left = self.body_length
        deadline = time.monotonic() + 1
        try:
            while left > 0:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return
                self.connection.settimeout(remaining)
                chunk = self.rfile.read1(min(65_536, left))
                if not chunk:
                    return
                left -= len(chunk)
        except OSError:
            return
        finally:
            self.connection.settimeout(self.timeout)

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def log_message(self, _format: str, *_args: Any) -> None:
        # Callback URLs and headers can contain credentials.
        return

    def read_json_object(self) -> dict[str, Any]:
        if self.body_length == 0:
            return {}
        raw = self.rfile.read(self.body_length)
        if len(raw) != self.body_length:
            raise ValueError("Incomplete request body.")
        try:
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, RecursionError) as exc:
            raise ValueError("Request body is not valid JSON.") from exc
        if not isinstance(body, dict):
            raise ValueError("Request body must be a JSON object.")
        return body
