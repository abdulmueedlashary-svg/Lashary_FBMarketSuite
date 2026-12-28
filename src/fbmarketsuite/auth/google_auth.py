"""
Hardened Google OAuth 2.0 & Firebase Web Bridge Authentication Handler
"""

import json
import os
import secrets
import socket
import threading
import time
import urllib.parse
import webbrowser
from http.server import HTTPServer
from http import HTTPStatus
from typing import Dict, Any, Tuple, Optional

from fbmarketsuite.firebase.firebase_config import FirebaseConfig
from fbmarketsuite.firebase.firebase_auth_rest import FirebaseAuthREST
from fbmarketsuite.ipc.loopback_http import LoopbackRequestHandler


class OAuthCallbackHandler(LoopbackRequestHandler):
    """Temporary local HTTP server hosting the Firebase Web Auth bridge & receiving tokens."""

    max_body_bytes = 16_384
    nonce = ""
    expires_at = 0.0
    received_auth_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    api_key: str = ""
    auth_domain: str = ""
    project_id: str = ""

    @classmethod
    def reset(cls, api_key: str = "", auth_domain: str = "", project_id: str = "") -> None:
        cls.nonce = secrets.token_urlsafe(32)
        cls.received_auth_data = None
        cls.error_message = None
        cls.api_key = api_key or os.environ.get("FIREBASE_API_KEY", "YOUR_FIREBASE_API_KEY")
        cls.auth_domain = auth_domain or "lashary-fbmarketsuite.firebaseapp.com"
        cls.project_id = project_id or "lashary-fbmarketsuite"

    def _valid_nonce(self, value: str) -> bool:
        cls = type(self)
        return (
            time.monotonic() < cls.expires_at
            and bool(cls.nonce)
            and secrets.compare_digest(cls.nonce.encode(), value.encode())
        )

    def do_GET(self):
        parsed = urllib.parse.urlsplit(self.path)
        if (
            parsed.path != "/auth_start"
            or not parsed.query.startswith("state=")
            or not self._valid_nonce(parsed.query.removeprefix("state="))
        ):
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        self._serve_auth_page()

    def _serve_auth_page(self):
        config = json.dumps({
            "apiKey": self.api_key,
            "authDomain": self.auth_domain,
            "projectId": self.project_id,
        }).replace("<", r"\u003c")
        state = json.dumps(self.nonce)
        html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Lashary FBMarketSuite — Google Authentication</title>
  <script src="https://www.gstatic.com/firebasejs/10.8.0/firebase-app-compat.js"></script>
  <script src="https://www.gstatic.com/firebasejs/10.8.0/firebase-auth-compat.js"></script>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background-color: #0b111e;
      color: #f8fafc;
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 100vh;
      padding: 20px;
    }}
    .card {{
      background: #111a2e;
      border: 1px solid #1e293b;
      border-radius: 20px;
      padding: 36px 30px;
      max-width: 440px;
      width: 100%;
      text-align: center;
      box-shadow: 0 16px 36px rgba(0,0,0,0.6);
    }}
    .icon-box {{
      width: 56px;
      height: 56px;
      margin: 0 auto 18px auto;
      border-radius: 14px;
      background: rgba(0, 229, 255, 0.12);
      border: 1.5px solid rgba(0, 229, 255, 0.35);
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    .title {{
      font-size: 20px;
      font-weight: 800;
      color: #38bdf8;
      margin-bottom: 8px;
    }}
    .desc {{
      font-size: 13px;
      color: #94a3b8;
      line-height: 1.5;
      margin-bottom: 22px;
    }}
    .spinner {{
      display: inline-block;
      width: 28px;
      height: 28px;
      border: 3px solid rgba(56, 189, 248, 0.25);
      border-radius: 50%;
      border-top-color: #38bdf8;
      animation: spin 0.8s linear infinite;
      margin-bottom: 16px;
    }}
    @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
    .google-btn {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 12px;
      background: #ffffff;
      color: #1f2937;
      border: none;
      padding: 13px 26px;
      border-radius: 12px;
      font-size: 15px;
      font-weight: 600;
      cursor: pointer;
      width: 100%;
      box-shadow: 0 4px 12px rgba(0,0,0,0.3);
      transition: background 0.2s, transform 0.1s;
    }}
    .google-btn:hover {{ background: #f3f4f6; }}
    .google-btn:active {{ transform: scale(0.98); }}
    .error-box {{
      background: rgba(239, 68, 68, 0.15);
      border: 1px solid rgba(239, 68, 68, 0.4);
      color: #fca5a5;
      font-size: 13px;
      padding: 12px;
      border-radius: 10px;
      margin-top: 16px;
      line-height: 1.4;
    }}
    .notice-box {{
      background: rgba(234, 179, 8, 0.15);
      border: 1px solid rgba(234, 179, 8, 0.4);
      color: #fef08a;
      font-size: 13px;
      padding: 12px;
      border-radius: 10px;
      margin-top: 16px;
      line-height: 1.4;
    }}
    .redirect-link {{
      display: inline-block;
      margin-top: 16px;
      font-size: 12px;
      color: #38bdf8;
      text-decoration: underline;
      cursor: pointer;
    }}
  </style>
</head>
<body>
  <div class="card">
    <div class="icon-box">
      <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#00E5FF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>
        <path d="M7 11V7a5 5 0 0 1 10 0v4"></path>
      </svg>
    </div>
    <div id="spinner" class="spinner" style="display: none;"></div>
    <div class="title" id="title">Sign in with Google</div>
    <div class="desc" id="desc">Click the button below to authorize Lashary FBMarketSuite with your Google account.</div>
    <button id="google-btn" class="google-btn" onclick="startPopupAuth()">
      <svg width="18" height="18" viewBox="0 0 24 24">
        <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
        <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
        <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"/>
        <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"/>
      </svg>
      Continue with Google
    </button>
    <div id="notice-box" class="notice-box" style="display: none;"></div>
    <div id="error-box" class="error-box" style="display: none;"></div>
    <a id="redirect-link" class="redirect-link" style="display: none;" onclick="startRedirectAuth()">Trouble with popups? Click here to sign in with direct redirect</a>
  </div>

  <script>
    const firebaseConfig = {config};
    const callbackState = {state};

    try {{
      firebase.initializeApp(firebaseConfig);
    }} catch(e) {{}}

    const provider = new firebase.auth.GoogleAuthProvider();
    provider.setCustomParameters({{ prompt: 'select_account' }});

    function handleUserTokens(user) {{
      user.getIdToken(true).then(function(idToken) {{
        var refToken = user.refreshToken || (user.stsTokenManager && user.stsTokenManager.refreshToken) || '';
        postResult({{
          localId: user.uid,
          email: user.email,
          displayName: user.displayName || '',
          idToken: idToken,
          refreshToken: refToken,
          emailVerified: user.emailVerified
        }});
      }}).catch(function(err) {{
        showError('Could not retrieve tokens: ' + err.message);
      }});
    }}

    function postResult(data) {{
      document.getElementById('spinner').style.display = 'inline-block';
      document.getElementById('google-btn').style.display = 'none';
      document.getElementById('notice-box').style.display = 'none';
      document.getElementById('error-box').style.display = 'none';
      document.getElementById('redirect-link').style.display = 'none';
      document.getElementById('title').innerText = 'Authentication Complete!';
      document.getElementById('desc').innerText = 'Signing you into Lashary FBMarketSuite...';

      fetch('/callback_token', {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json', 'X-Callback-State': callbackState }},
        body: JSON.stringify(data)
      }}).then(function(response) {{
        if (!response.ok) throw new Error('Callback declined');
        document.getElementById('spinner').style.display = 'none';
        document.getElementById('title').innerText = 'Success!';
        document.getElementById('desc').innerText = 'You may now close this tab and return to the Lashary FBMarketSuite application.';
        setTimeout(function() {{ window.close(); }}, 1200);
      }}).catch(function(err) {{
        showError('Network error transmitting tokens: ' + err);
      }});
    }}

    function showError(msg) {{
      document.getElementById('spinner').style.display = 'none';
      document.getElementById('title').innerText = 'Sign-In Incomplete';
      document.getElementById('desc').innerText = 'Please try again or use direct redirect.';
      const errBox = document.getElementById('error-box');
      errBox.innerText = msg;
      errBox.style.display = 'block';
      document.getElementById('google-btn').style.display = 'inline-flex';
      document.getElementById('redirect-link').style.display = 'inline-block';
    }}

    function showNotice(msg) {{
      const noticeBox = document.getElementById('notice-box');
      noticeBox.innerText = msg;
      noticeBox.style.display = 'block';
      document.getElementById('google-btn').style.display = 'inline-flex';
      document.getElementById('redirect-link').style.display = 'inline-block';
    }}

    function startPopupAuth() {{
      document.getElementById('spinner').style.display = 'inline-block';
      document.getElementById('notice-box').style.display = 'none';
      document.getElementById('error-box').style.display = 'none';
      document.getElementById('title').innerText = 'Signing in with Google...';
      document.getElementById('desc').innerText = 'Please select your Google account in the popup window.';

      firebase.auth().signInWithPopup(provider).then(function(result) {{
        if (result && result.user) {{
          handleUserTokens(result.user);
        }}
      }}).catch(function(error) {{
        document.getElementById('spinner').style.display = 'none';
        if (error.code === 'auth/popup-blocked') {{
          showNotice('Popup was blocked by your browser. Please click the button above or use the redirect link below.');
        }} else if (error.code === 'auth/popup-closed-by-user') {{
          showNotice('Google Sign-In popup was closed before completing. Click the button to try again.');
        }} else {{
          showError(error.message || error.code || 'Google Sign-In failed.');
        }}
      }});
    }}

    function startRedirectAuth() {{
      document.getElementById('spinner').style.display = 'inline-block';
      document.getElementById('title').innerText = 'Redirecting to Google...';
      document.getElementById('desc').innerText = 'Please wait while we redirect you to Google authentication.';
      firebase.auth().signInWithRedirect(provider);
    }}

    window.onload = function() {{
      // Check if returning from a redirect
      firebase.auth().getRedirectResult().then(function(result) {{
        if (result && result.user) {{
          handleUserTokens(result.user);
        }}
      }}).catch(function(error) {{
        if (error.code !== 'auth/popup-blocked') {{
          showError(error.message || 'Redirect authentication failed');
        }}
      }});
    }};
  </script>
</body>
</html>
"""
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Referrer-Policy", "strict-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def do_POST(self):
        states = self.headers.get_all("X-Callback-State", [])
        if (
            self.path != "/callback_token"
            or not self.headers.get("Origin")
            or len(states) != 1
            or not self._valid_nonce(states[0])
        ):
            self.send_error(HTTPStatus.FORBIDDEN)
            return
        if self.headers.get_content_type() != "application/json":
            self.send_error(HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
            return
        try:
            data = self.read_json_object()
        except (ValueError, TimeoutError):
            self.send_error(HTTPStatus.BAD_REQUEST)
            return
        required = ("localId", "idToken", "email", "refreshToken")
        if not all(isinstance(data.get(key), str) and data[key].strip() for key in required):
            self.send_error(HTTPStatus.BAD_REQUEST)
            return
        cls = type(self)
        cls.nonce = ""
        cls.received_auth_data = data
        self.send_response(HTTPStatus.NO_CONTENT)
        self.end_headers()


class GoogleAuthHandler:
    """Manages Google Sign-In with Firebase Web SDK Bridge over a temporary loopback listener."""

    _flow_lock = threading.Lock()

    def __init__(self, config: FirebaseConfig):
        self.config = config
        self.api_key = config.api_key or os.environ.get("FIREBASE_API_KEY", "YOUR_FIREBASE_API_KEY")
        self.auth_domain = config.auth_domain or "lashary-fbmarketsuite.firebaseapp.com"
        self.project_id = config.project_id or "lashary-fbmarketsuite"

    @staticmethod
    def find_free_loopback_port() -> int:
        """Finds an available random port on 127.0.0.1 loopback interface."""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', 0))
            return s.getsockname()[1]

    def authenticate_via_system_browser(
        self, timeout_seconds: int = 120
    ) -> Tuple[bool, Dict[str, Any], str]:
        """Completes desktop Google sign-in via temporary loopback server & system browser."""
        if not self._flow_lock.acquire(blocking=False):
            return False, {}, "Google Sign-In is already open."
        try:
            return self._authenticate(timeout_seconds)
        finally:
            OAuthCallbackHandler.nonce = ""
            OAuthCallbackHandler.received_auth_data = None
            self._flow_lock.release()

    def _authenticate(self, timeout_seconds: int) -> Tuple[bool, Dict[str, Any], str]:
        OAuthCallbackHandler.reset(
            api_key=self.api_key,
            auth_domain=self.auth_domain,
            project_id=self.project_id,
        )
        try:
            server = HTTPServer(("127.0.0.1", 0), OAuthCallbackHandler)
        except OSError as exc:
            return False, {}, f"Could not start secure authentication loopback listener: {exc}"

        try:
            deadline = time.monotonic() + max(10, timeout_seconds)
            OAuthCallbackHandler.expires_at = deadline
            auth_url = f"http://localhost:{server.server_port}/auth_start?state={OAuthCallbackHandler.nonce}"
            if not webbrowser.open(auth_url):
                return False, {}, "Could not open system browser for Google Sign-In."

            while (
                not OAuthCallbackHandler.received_auth_data
                and not OAuthCallbackHandler.error_message
            ):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False, {}, "Google Sign-In timed out. Please try again."
                server.timeout = min(1.0, remaining)
                server.handle_request()

            if OAuthCallbackHandler.error_message:
                return False, {}, f"Google Sign-In was cancelled or failed: {OAuthCallbackHandler.error_message}"

            auth_data = OAuthCallbackHandler.received_auth_data
            if not auth_data or not auth_data.get("idToken"):
                return False, {}, "Google Sign-In did not return an authenticated session."

            return True, auth_data, "Successfully authenticated with Google."
        finally:
            server.server_close()

    def federate_google_login(
        self, code: str = "", id_token: str = "", state: str = ""
    ) -> Tuple[bool, Dict[str, Any], str]:
        """Direct token federation fallback helper."""
        if id_token:
            fb_auth = FirebaseAuthREST(self.config)
            ok_fb, fb_session, err_fb = fb_auth.sign_in_with_google_idp(id_token, "http://localhost")
            if ok_fb:
                return True, fb_session, ""
            return False, {}, f"Firebase Auth federation failed: {err_fb}"
        return False, {}, "No token provided for federation."
