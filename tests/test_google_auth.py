import unittest
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from fbmarketsuite.firebase.firebase_config import FirebaseConfig
from fbmarketsuite.auth.google_auth import GoogleAuthHandler, OAuthCallbackHandler


class TestGoogleAuthHandler(unittest.TestCase):

    def test_random_available_loopback_port(self):
        """Verifies dynamic allocation of random loopback port on 127.0.0.1."""
        port = GoogleAuthHandler.find_free_loopback_port()
        self.assertGreater(port, 1024)
        self.assertLess(port, 65536)

    def test_loopback_listener_receives_tokens_and_succeeds(self):
        handler = GoogleAuthHandler(FirebaseConfig.load_from_env())
        server = MagicMock()
        server.server_port = 43123

        def receive_callback():
            OAuthCallbackHandler.received_auth_data = {
                "idToken": "firebase-test-id-token",
                "refreshToken": "firebase-refresh-token",
                "localId": "test-uid",
                "email": "test@example.com"
            }

        server.handle_request.side_effect = receive_callback
        with patch("fbmarketsuite.auth.google_auth.HTTPServer", return_value=server), patch(
            "fbmarketsuite.auth.google_auth.webbrowser.open", return_value=True
        ):
            ok, auth_data, msg = handler.authenticate_via_system_browser(timeout_seconds=10)

        self.assertTrue(ok)
        self.assertEqual(auth_data.get("idToken"), "firebase-test-id-token")
        self.assertEqual(auth_data.get("localId"), "test-uid")
        server.server_close.assert_called_once()

    def test_loopback_listener_receives_error_and_fails(self):
        handler = GoogleAuthHandler(FirebaseConfig.load_from_env())
        server = MagicMock()
        server.server_port = 43123

        def receive_error():
            OAuthCallbackHandler.error_message = "popup_closed"

        server.handle_request.side_effect = receive_error
        with patch("fbmarketsuite.auth.google_auth.HTTPServer", return_value=server), patch(
            "fbmarketsuite.auth.google_auth.webbrowser.open", return_value=True
        ):
            ok, auth_data, msg = handler.authenticate_via_system_browser(timeout_seconds=10)

        self.assertFalse(ok)
        self.assertIn("popup_closed", msg)
        server.server_close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
