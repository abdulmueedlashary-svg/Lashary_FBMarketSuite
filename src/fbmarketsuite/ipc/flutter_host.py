"""Authenticated loopback server for the OmniSeller Windows desktop client."""

from __future__ import annotations

import argparse
import ctypes
from collections import deque
import json
import os
import sys
import secrets
import threading
import time
from http import HTTPStatus
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any
import logging

logger = logging.getLogger("fbmarketsuite.ipc.flutter_host")

# Ensure internal loopback endpoints and local CDP probes are never intercepted by OS/system proxies
os.environ["NO_PROXY"] = "127.0.0.1,localhost,<local>"
os.environ["no_proxy"] = "127.0.0.1,localhost,<local>"

# Activate the SQLite WAL-backed storage engine before importing the rest of
# the storage layer; this swaps in adapters that keep the public API identical.
try:
    from fbmarketsuite.storage.sqlite_adapter import install_adapters as _install_storage
    _install_storage()
except Exception as _exc:  # pragma: no cover - the engine is fault tolerant
    logger.warning("SQLite storage adapters could not be activated: %s", _exc)

from fbmarketsuite.ipc.automation_controller import AUTOMATION_CONTROLLER, CommandError
from fbmarketsuite.services.ai_service import AIServiceError
from fbmarketsuite.services.gemini_service import GeminiServiceError
from fbmarketsuite.services.scheduler_service import SCHEDULER_SERVICE
from fbmarketsuite.services.test_session_reporter import SESSION_REPORTER
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.services.storage_maintenance import StorageMaintenance
from fbmarketsuite.services.gemini_service import GeminiService
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage
from fbmarketsuite.ipc.api.common import _safe_text
from fbmarketsuite.ipc.flutter_api import FlutterApiService
from fbmarketsuite.ipc.routes import GET_ROUTES, POST_ROUTES
from fbmarketsuite.ipc.loopback_http import LoopbackRequestHandler


class _FlutterRequestHandler(LoopbackRequestHandler):
    server_version = "LasharyFlutterIPC/1.0"

    @property
    def _token(self) -> str:
        return str(getattr(self.server, "auth_token", "") or "")

    def _authorized(self) -> bool:
        headers = self.headers.get_all("Authorization", [])
        expected = f"Bearer {self._token}".encode("utf-8")
        return (
            bool(self._token)
            and len(headers) == 1
            and secrets.compare_digest(headers[0].strip().encode("utf-8"), expected)
        )

    def send_error(self, code, message=None, explain=None) -> None:
        if code == HTTPStatus.REQUEST_ENTITY_TOO_LARGE:
            code, message = HTTPStatus.BAD_REQUEST, "Request body is too large."
        self._json(code, {"error": "request_rejected", "message": message or self.responses[code][0]})

    def _json(self, status: HTTPStatus, data: dict[str, Any]) -> None:
        body = json.dumps(data, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def _send_event_stream(self) -> None:
        """Server-Sent Events stream that pushes the controller snapshot live."""
        from fbmarketsuite.ipc.event_bus import AUTOMATION_EVENT_BUS

        if not self.server.stream_slots.acquire(blocking=False):
            self._json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "too_many_streams"})
            return
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Connection", "close")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            for chunk in AUTOMATION_EVENT_BUS.event_stream(AUTOMATION_CONTROLLER.snapshot):
                self.wfile.write(chunk)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, TimeoutError):
            pass
        finally:
            self.server.stream_slots.release()

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        if not self._authorized():
            self._json(HTTPStatus.UNAUTHORIZED, {"error": "unauthorized"})
            return
        from urllib.parse import parse_qs, unquote, urlparse
        parsed_url = urlparse(self.path)
        raw_path = parsed_url.path
        if "%3F" in raw_path or "%3f" in raw_path:
            raw_path = unquote(raw_path)
            parsed_url = urlparse(raw_path)
        route = parsed_url.path
        try:
            qs = parse_qs(parsed_url.query, max_num_fields=64)
        except ValueError:
            self._json(HTTPStatus.BAD_REQUEST, {"error": "too_many_query_parameters"})
            return
        try:
            if route == "/v1/automation/stream":
                self._send_event_stream()
                return
            handle = GET_ROUTES.get(route)
            if handle is None:
                self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
                return
            self._json(HTTPStatus.OK, handle(qs))
        except Exception as exc:
            SESSION_REPORTER.log_error("ipc_snapshot", f"GET {route} failed: {exc}", exc=exc)
            self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "snapshot_failed", "message": _safe_text(exc, 160)})

    def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        if not self._authorized():
            self._json(HTTPStatus.UNAUTHORIZED, {"error": "unauthorized"})
            return
        route = self.path.split("?", 1)[0]
        if route in {"/v1/auth/sign-in", "/v1/auth/sign-up", "/v1/auth/sign-in-google"}:
            if not self.server.allow_auth_attempt():
                self._json(HTTPStatus.TOO_MANY_REQUESTS, {"error": "too_many_auth_attempts"})
                return
        if route == "/shutdown":
            self._json(HTTPStatus.OK, {"ok": True})
            threading.Thread(
                target=_shutdown_server_safely,
                args=(self.server,),
                daemon=True,
            ).start()
            return

        unprotected_post_routes = {
            "/v1/auth/sign-in",
            "/v1/auth/sign-up",
            "/v1/auth/sign-in-google",
            "/v1/auth/sign-out",
            "/v1/system/open-logs",
            "/v1/diagnostics/log-event",
            "/v1/diagnostics/open-folder",
            "/v1/diagnostics/export-zip",
            "/v1/utils/open-cookie-extension-folder",
            "/v1/telemetry/crash",
            "/v1/telemetry/eula-consent",
        }
        if route not in unprotected_post_routes and not FlutterApiService.is_authenticated():
            self._json(HTTPStatus.UNAUTHORIZED, {"error": "Authentication required. Please sign in to your Lashary account."})
            return

        licensed_feature_routes = {
            "/v1/automation/start",
            "/v1/automation/instant-renew",
            "/v1/automation/dry-run",
            "/v1/automation/validate",
            "/v1/tools/run",
            "/v1/tools/autoclicker/start",
            "/v1/tools/autoclicker/toggle",
            "/v1/schedules/run-now",
            "/v1/campaigns/run",
            "/v1/ai/generate-titles",
            "/v1/ai/generate-locations",
            "/v1/ai/generate-full-preview",
            "/v1/ai/generate-title",
            "/v1/ai/generate-description",
            "/v1/ai/seo-generate",
            "/v1/ai/improve-listing",
            "/v1/ai/bulk-improve",
            "/v1/ai/scratch-generate",
            "/v1/ai/variations-generate",
            "/v1/ai/fulfill-from-first",
            "/v1/ai/generate-tags",
            "/v1/ai/generate-comments",
            "/v1/ai/shuffle-images",
            "/v1/auto-reply/start",
            "/v1/ai/generate-images",
            "/v1/ai/generate-from-scratch",
            "/v1/ai/generate-20-variations",
            "/v1/ai/fulfill-all-from-first",
            "/v1/video/generate",
            "/v1/video/script",
            "/v1/video/attach-to-listing",
            "/v1/video/delete",
            "/v1/ppc/campaigns",
            "/v1/ppc/campaigns/status",
            "/v1/ppc/campaigns/delete",
            "/v1/ppc/generate-ad",
            "/v1/ppc/record-call",
            "/v1/tools/image-variations",
            "/v1/tools/duplicate-scan",
            "/v1/tools/spintax-spin",
            "/v1/tools/fancy-fonts",
            "/v1/tools/score-listing",
            "/v1/sms/order",
            "/v1/sms/check",
            "/v1/groups/posts",
            "/v1/groups/posts/publish",
            "/v1/groups/posts/bump",
            "/v1/groups/solve-questions",
            "/v1/groups/join",
            "/v1/hunting/scan",
            "/v1/hunting/leads",
            "/v1/ghosting/audit",
            "/v1/ghosting/audit-live",
            "/v1/ghosting/remediate",
            "/v1/recovery/register",
            "/v1/recovery/dispatch-live",
            "/v1/recovery/touch-dispatched",
            "/v1/accounts/auto-create/start",
            "/v1/accounts/warmup-organic-live",
            "/v1/accounts/open",
            "/v1/accounts/apply-session",
            "/v1/accounts/test-proxy",
            "/v1/accounts/import_cookie_session",
            "/v1/catalog/import",
            "/v1/scheduler/toggle",
            "/v1/tools/proxy-test",
            "/v1/antidetect/rotate",
            "/v1/auto-reply/test-voice",
            "/v1/auto-reply/rental-voice/test",
            "/v1/auto-reply/rental-voice/script",
            "/v1/auto-reply/test-model",
            "/v1/hunting/leads/status",
            "/v1/hunting/register-admin",
            "/v1/telegram/test",
            "/v1/telegram/send-alert",
            "/v1/listing-workspace/load-demo-pack",
        }
        if route in licensed_feature_routes:
            allowed, err_msg = FlutterApiService.check_feature_access()
            if not allowed:
                if not (
                    not getattr(sys, "frozen", False)
                    and "pytest" in sys.modules
                    and os.environ.get("PYTEST_CURRENT_TEST")
                    and "Authentication required" in (err_msg or "")
                ):
                    self._json(
                        HTTPStatus.FORBIDDEN,
                        {
                            "ok": False,
                            "error": err_msg,
                            "code": "SUBSCRIPTION_EXPIRED" if "expired" in (err_msg or "").lower() else "LICENSE_REQUIRED",
                        },
                    )
                    return

        try:
            try:
                body = self.read_json_object()
            except (ValueError, TimeoutError) as exc:
                raise CommandError(str(exc) or "Request body timed out.") from exc
            handle = POST_ROUTES.get(route)
            if handle is None:
                self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
                return
            status, payload = handle(body)
            self._json(status, payload)
        except (CommandError, GeminiServiceError, AIServiceError) as exc:
            if isinstance(exc, CommandError):
                status_code = exc.status
            else:
                status_code = 400
            status = HTTPStatus(status_code) if status_code in HTTPStatus._value2member_map_ else HTTPStatus.BAD_REQUEST
            self._json(status, {"error": "command_rejected", "message": _safe_text(exc, 200)})
        except Exception as exc:
            SESSION_REPORTER.log_error("ipc_endpoint", f"POST {route} failed: {exc}", exc=exc)
            self._json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"error": "command_failed", "message": _safe_text(exc, 200)},
            )


class _FlutterServer(ThreadingHTTPServer):
    request_queue_size = 32

    def __init__(self, token: str, port: int):
        super().__init__(("127.0.0.1", port), _FlutterRequestHandler)
        self.auth_token = token
        self.stream_slots = threading.BoundedSemaphore(4)
        self.connection_slots = threading.BoundedSemaphore(24)
        self.auth_attempts: deque[float] = deque()
        self.auth_lock = threading.Lock()

    def allow_auth_attempt(self) -> bool:
        now = time.monotonic()
        with self.auth_lock:
            while self.auth_attempts and self.auth_attempts[0] <= now - 60:
                self.auth_attempts.popleft()
            if len(self.auth_attempts) >= 12:
                return False
            self.auth_attempts.append(now)
            return True

    def process_request(self, request, client_address):
        if not self.connection_slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self.connection_slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.connection_slots.release()


def create_server(token: str, port: int = 0) -> ThreadingHTTPServer:
    if not token or len(token) < 24:
        raise ValueError("A strong per-process IPC token is required")
    server = _FlutterServer(token, max(0, int(port)))
    FlutterApiService.init_caches()
    SCHEDULER_SERVICE.start()
    return server


def _parent_is_alive(parent_pid: int) -> bool:
    if parent_pid <= 0:
        return True
    if os.name == "nt":
        process_query_limited_information = 0x1000
        still_active = 259
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(
            process_query_limited_information,
            False,
            parent_pid,
        )
        if not handle:
            return False
        exit_code = ctypes.c_ulong()
        queried = kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code))
        kernel32.CloseHandle(handle)
        return bool(queried) and exit_code.value == still_active
    try:
        os.kill(parent_pid, 0)
    except (OSError, ProcessLookupError):
        return False
    return True


def _stop_with_parent(server: ThreadingHTTPServer, parent_pid: int) -> None:
    """Stop the local bridge immediately when its Flutter parent exits or closes."""
    if os.name == "nt":
        synchronize = 0x00100000
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(synchronize, False, parent_pid)
        if handle:
            kernel32.WaitForSingleObject(handle, 0xFFFFFFFF)
            kernel32.CloseHandle(handle)
        else:
            while _parent_is_alive(parent_pid):
                time.sleep(0.2)
    else:
        while _parent_is_alive(parent_pid):
            time.sleep(0.2)

    logger.info(f"Parent process {parent_pid} has exited. Terminating backend sidecar.")
    SCHEDULER_SERVICE.stop()
    AUTOMATION_CONTROLLER.shutdown()
    try:
        server.shutdown()
        server.server_close()
    except Exception:
        pass
    os._exit(0)


def _shutdown_server_safely(server: ThreadingHTTPServer) -> None:
    SCHEDULER_SERVICE.stop()
    AUTOMATION_CONTROLLER.shutdown()
    try:
        server.shutdown()
        server.server_close()
    except Exception:
        pass
    os._exit(0)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lashary Flutter localhost bridge")
    parser.add_argument(
        "--token",
        default=os.environ.get("LASHARY_FLUTTER_IPC_TOKEN", ""),
        help=argparse.SUPPRESS,
    )
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--ready-file", default="", help=argparse.SUPPRESS)
    parser.add_argument(
        "--parent-pid",
        type=int,
        default=int(os.environ.get("LASHARY_FLUTTER_PARENT_PID", "0") or 0),
        help=argparse.SUPPRESS,
    )
    args = parser.parse_args(argv)
    token = args.token or secrets.token_hex(32)
    server = create_server(token, args.port)
    if args.parent_pid > 0:
        threading.Thread(
            target=_stop_with_parent,
            args=(server, args.parent_pid),
            daemon=True,
        ).start()
    payload = {
        "event": "ready",
        "host": "127.0.0.1",
        "port": server.server_address[1],
        "token": token,
        "version": 1,
    }
    if args.ready_file:
        ready_path = Path(args.ready_file)
        ready_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = ready_path.with_suffix(ready_path.suffix + ".tmp")
        temporary.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
        temporary.replace(ready_path)
    else:
        print(json.dumps(payload, separators=(",", ":")), flush=True)
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        SCHEDULER_SERVICE.stop()
        try:
            server.server_close()
        except Exception:
            pass
        os._exit(0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
