"""
Firebase Identity Toolkit REST API Client (`urllib` standard library wrapper)
"""

import json
import urllib.request
import urllib.error
import urllib.parse
import socket
from typing import Dict, Any, Tuple, Optional
from fbmarketsuite.firebase.firebase_config import FirebaseConfig


class FirebaseAuthREST:
    """Standard library REST client for Firebase Identity Toolkit v1."""

    BASE_URL = "https://identitytoolkit.googleapis.com/v1/accounts"
    REQUEST_TIMEOUT_SECONDS = 10

    def __init__(self, config: FirebaseConfig):
        self.config = config

    def _post(self, endpoint: str, payload: Dict[str, Any]) -> Tuple[bool, Dict[str, Any], str]:
        """Posts JSON to the Firebase Identity Toolkit REST endpoint."""
        if self.config.is_mock:
            return True, {"idToken": "mock_id_token", "refreshToken": "mock_refresh_token", "localId": "mock_uid"}, ""

        url = f"{self.BASE_URL}:{endpoint}?key={self.config.api_key}"
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        # Bound the whole call (connect + send + read) so a slow network never
        # leaves the Flutter spinner stuck. We enforce a wall-clock deadline
        # in addition to the per-call socket timeout, so a partial body still
        # triggers NET_TIMEOUT.
        import time as _time
        deadline = _time.monotonic() + self.REQUEST_TIMEOUT_SECONDS
        try:
            with urllib.request.urlopen(req, timeout=self.REQUEST_TIMEOUT_SECONDS) as resp:
                res_body = json.loads(resp.read().decode("utf-8"))
                return True, res_body, ""
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8")
            try:
                err_json = json.loads(body)
                error_msg = err_json.get("error", {}).get("message", f"HTTP Error {e.code}")
            except Exception:
                error_msg = f"HTTP Error {e.code}: {e.reason}"
            return False, {}, error_msg
        except (TimeoutError, socket.timeout):
            return False, {}, "NETWORK_TIMEOUT"
        except urllib.error.URLError as exc:
            # Some hosts (especially corporate or behind misbehaving proxies)
            # raise URLError('timed out') without raising socket.timeout; we
            # still need to surface that as NET_TIMEOUT so the Flutter
            # spinner does not spin indefinitely.
            reason = getattr(exc, "reason", None) if hasattr(exc, "reason") else None
            reason_text = str(reason or exc or "").lower()
            if "timed out" in reason_text or "timeout" in reason_text:
                return False, {}, "NETWORK_TIMEOUT"
            if _time.monotonic() >= deadline:
                return False, {}, "NETWORK_TIMEOUT"
            # Fallback to direct opener bypassing local proxies if URLError occurs
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                with opener.open(req, timeout=self.REQUEST_TIMEOUT_SECONDS) as resp:
                    res_body = json.loads(resp.read().decode("utf-8"))
                    return True, res_body, ""
            except Exception:
                return False, {}, "NETWORK_UNAVAILABLE"
        except Exception:
            return False, {}, "NETWORK_REQUEST_FAILED"

    def sign_in_with_password(self, email: str, password: str) -> Tuple[bool, Dict[str, Any], str]:
        """Authenticates user with Email and Password."""
        payload = {
            "email": email,
            "password": password,
            "returnSecureToken": True
        }
        return self._post("signInWithPassword", payload)

    def sign_up(self, email: str, password: str) -> Tuple[bool, Dict[str, Any], str]:
        """Registers a new Email/Password account."""
        payload = {
            "email": email,
            "password": password,
            "returnSecureToken": True
        }
        return self._post("signUp", payload)

    def send_email_verification(self, id_token: str) -> Tuple[bool, str]:
        """Sends an email verification link to user's registered email."""
        payload = {
            "requestType": "VERIFY_EMAIL",
            "idToken": id_token
        }
        ok, res, err = self._post("sendOobCode", payload)
        return ok, err if not ok else "Verification email sent."

    def send_password_reset(self, email: str) -> Tuple[bool, str]:
        """Sends password reset email link."""
        payload = {
            "requestType": "PASSWORD_RESET",
            "email": email
        }
        ok, res, err = self._post("sendOobCode", payload)
        return ok, err if not ok else "Password reset link sent to your email."

    def get_account_info(self, id_token: str) -> Tuple[bool, Dict[str, Any], str]:
        """Returns the authoritative ``users[0]`` Firebase identity record."""
        payload = {"idToken": id_token}
        ok, res, err = self._post("lookup", payload)
        if not ok:
            return False, {}, err or "ACCOUNT_LOOKUP_FAILED"

        users = res.get("users")
        if not isinstance(users, list) or not users or not isinstance(users[0], dict):
            return False, {}, "ACCOUNT_LOOKUP_MISSING_USER"

        account = users[0]
        # Firebase uses this exact camelCase field. Treat only a real JSON boolean
        # as verified; strings such as "true" must never bypass verification.
        account["emailVerified"] = account.get("emailVerified") is True
        return True, account, ""

    def sign_in_with_google_idp(self, google_id_token: str, redirect_uri: str) -> Tuple[bool, Dict[str, Any], str]:
        """
        Federates Google OAuth identity into a Firebase Authenticated user session.
        Exchanges Google ID token for Firebase Auth ID Token, Refresh Token, and UID.
        """
        payload = {
            "postBody": urllib.parse.urlencode({"id_token": google_id_token, "providerId": "google.com"}),
            "requestUri": redirect_uri,
            "returnSecureToken": True,
            "returnIdpCredential": True
        }
        return self._post("signInWithIdp", payload)

    def sign_in_with_google_code(self, code: str, redirect_uri: str, client_id: str = "", code_verifier: str = "") -> Tuple[bool, Dict[str, Any], str]:
        """
        Federates Google OAuth authorization code directly to Firebase Auth Identity Toolkit.
        Firebase handles Google token exchange server-side without requiring a client secret.
        """
        body_parts = [
            f"code={urllib.parse.quote(code)}",
            "providerId=google.com",
            f"redirect_uri={urllib.parse.quote(redirect_uri)}"
        ]
        if client_id:
            body_parts.append(f"clientId={urllib.parse.quote(client_id)}")
        if code_verifier:
            body_parts.append(f"code_verifier={urllib.parse.quote(code_verifier)}")

        payload = {
            "postBody": "&".join(body_parts),
            "requestUri": redirect_uri,
            "returnSecureToken": True,
            "returnIdpCredential": True
        }
        return self._post("signInWithIdp", payload)

    def refresh_id_token(self, refresh_token: str) -> Tuple[bool, Dict[str, Any], str]:
        """Refreshes Firebase ID token using secure refresh token."""
        if self.config.is_mock:
            return True, {"id_token": "mock_id_token", "refresh_token": "mock_refresh_token", "user_id": "mock_uid"}, ""

        url = f"https://securetoken.googleapis.com/v1/token?key={self.config.api_key}"
        payload = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token
        }
        data_bytes = urllib.parse.urlencode(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=self.REQUEST_TIMEOUT_SECONDS) as resp:
                res_body = json.loads(resp.read().decode("utf-8"))
                return True, res_body, ""
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8")
            try:
                err_json = json.loads(body)
                error_msg = err_json.get("error", {}).get("message", f"HTTP_ERROR_{e.code}")
            except Exception:
                error_msg = f"HTTP_ERROR_{e.code}"
            return False, {}, error_msg
        except (TimeoutError, socket.timeout):
            return False, {}, "NETWORK_TIMEOUT"
        except urllib.error.URLError:
            return False, {}, "NETWORK_UNAVAILABLE"
        except Exception:
            return False, {}, "TOKEN_REFRESH_FAILED"
