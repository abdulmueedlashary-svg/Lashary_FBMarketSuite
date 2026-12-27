"""Regression checks for the loopback and Firebase trust boundaries."""

import http.client
import json
import threading
import time
from http.server import HTTPServer
from unittest.mock import patch

import pytest

from fbmarketsuite.auth.auth_service import AuthService
from fbmarketsuite.auth.google_auth import OAuthCallbackHandler
from fbmarketsuite.firebase.firebase_config import FirebaseConfig
from fbmarketsuite.firebase.token_manager import TokenManager
from fbmarketsuite.ipc.flutter_host import _FlutterRequestHandler, _FlutterServer


@pytest.fixture
def run_server():
    servers = []

    def start(server):
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        servers.append((server, thread))
        return server.server_port

    yield start
    for server, thread in servers:
        server.shutdown()
        server.server_close()
        thread.join()


def _request(port, path, *, method="GET", headers=None, body=None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        return response.status, response.headers, response.read()
    finally:
        connection.close()


def test_ipc_requires_bearer_and_loopback_browser_origin(run_server):
    token = "local-test-bearer-" * 3
    port = run_server(_FlutterServer(token, 0))
    auth = {"Authorization": f"Bearer {token}"}
    assert _request(port, "/health")[0] == 401
    assert _request(port, "/health", headers={**auth, "Origin": "https://example.invalid"})[0] == 403
    assert _request(port, "/health", headers={**auth, "Host": f"example.invalid:{port}"})[0] == 403
    assert _request(port, "/v1/automation/stream", headers={**auth, "Origin": "null"})[0] == 403
    status, headers, body = _request(port, "/health", headers={
        **auth, "Origin": f"http://127.0.0.1:{port}", "X-Forwarded-For": "203.0.113.3",
    })
    assert status == 200
    assert headers.get("Cache-Control") == "no-store"
    assert json.loads(body)["ok"] is True


def test_ipc_rejects_ambiguous_framing_and_limits_auth_attempts(run_server):
    token = "local-test-bearer-" * 3
    server = _FlutterServer(token, 0)
    port = run_server(server)
    auth = {"Authorization": f"Bearer {token}"}

    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        connection.putrequest("POST", "/v1/auth/sign-in")
        connection.putheader("Authorization", auth["Authorization"])
        connection.putheader("Content-Length", "0")
        connection.putheader("Content-Length", "0")
        connection.endheaders()
        assert connection.getresponse().status == 400
    finally:
        connection.close()

    status, _, _ = _request(port, "/v1/auth/sign-in", method="POST", headers={
        **auth, "Transfer-Encoding": "chunked",
    })
    assert status == 400

    with patch.object(_FlutterRequestHandler, "read_json_object", return_value={}):
        for _ in range(12):
            assert _request(port, "/v1/auth/sign-in", method="POST", headers=auth)[0] == 400
        assert _request(port, "/v1/auth/sign-in", method="POST", headers={
            **auth, "X-Forwarded-For": "203.0.113.5",
        })[0] == 429


def test_browser_callback_state_expires_and_is_consumed_once(run_server, monkeypatch):
    handler = type("TestOAuthHandler", (OAuthCallbackHandler,), {})
    handler.reset()
    monkeypatch.setattr(handler, "expires_at", time.monotonic() + 15)
    port = run_server(HTTPServer(("127.0.0.1", 0), handler))
    assert _request(port, "/auth_start")[0] == 404
    assert _request(port, f"/auth_start?state={handler.nonce}")[0] == 200

    headers = {
        "Origin": f"http://127.0.0.1:{port}",
        "Content-Type": "application/json",
        "X-Callback-State": handler.nonce,
    }
    body = json.dumps({
        "email": "seller@example.com", "localId": "seller",
        "refreshToken": "test-refresh", "idToken": "test-token",
    })
    monkeypatch.setattr(handler, "expires_at", time.monotonic() - 1)
    assert _request(port, "/callback_token", method="POST", headers=headers, body=body)[0] == 403
    monkeypatch.setattr(handler, "expires_at", time.monotonic() + 15)
    assert _request(port, "/callback_token", method="POST", headers=headers, body=body)[0] == 204
    assert _request(port, "/callback_token", method="POST", headers=headers, body=body)[0] == 403


def test_google_session_requires_verified_matching_identity():
    service = AuthService(FirebaseConfig("PRODUCTION", "test-key", "test-project", "example.invalid", "client"))
    fake_session = {
        "email": "seller@example.com", "localId": "seller", "refreshToken": "refresh",
        "idToken": "token", "emailVerified": True,
    }
    with patch.object(TokenManager, "save_session") as save, patch.object(
        service.auth_rest, "get_account_info",
        side_effect=[
            (False, {}, "INVALID_ID_TOKEN"),
            (True, {"localId": "different-account", "email": "seller@example.com", "emailVerified": True}, ""),
            (True, {"localId": "seller", "email": "seller@example.com", "emailVerified": "true"}, ""),
        ],
    ):
        for _ in range(3):
            assert service.complete_google_sign_in(fake_session)[0] is False
        save.assert_not_called()
