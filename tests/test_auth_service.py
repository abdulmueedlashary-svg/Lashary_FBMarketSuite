import unittest
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from fbmarketsuite.firebase.firebase_config import FirebaseConfig
from fbmarketsuite.auth.auth_service import AuthService
from fbmarketsuite.firebase.token_manager import TokenManager
from fbmarketsuite.models.user import UserProfile


class TestAuthService(unittest.TestCase):

    @staticmethod
    def _development_config():
        return FirebaseConfig(
            app_env="DEVELOPMENT",
            api_key="mock_key",
            project_id="dev-project",
            auth_domain="dev.firebaseapp.com",
            google_oauth_client_id="mock_google_id",
        )

    def test_mock_development_authentication(self):
        """Verifies authentication flow in Development Mode."""
        dev_config = self._development_config()
        # Never let a unit test overwrite the desktop app's real DPAPI session.
        with patch.object(TokenManager, "save_session", return_value=True), \
             patch.object(TokenManager, "clear_session", return_value=True):
            auth_service = AuthService(dev_config)
            self.assertTrue(auth_service.config.is_mock)

            # Dev Mock Sign In
            ok, user, msg = auth_service.sign_in("dev@example.com", "any_password")
            self.assertTrue(ok)
            self.assertIsNotNone(user)
            self.assertEqual(user.email, "dev@example.com")

            # Session persistence
            curr = auth_service.get_current_user()
            self.assertEqual(curr.uid, user.uid)

            # Sign Out
            auth_service.sign_out()
            self.assertIsNone(auth_service.get_current_user())

    def test_google_firebase_session_is_saved_and_routed_as_verified(self):
        auth_service = AuthService(self._development_config())
        auth_service.auth_rest = MagicMock()
        auth_service.firestore_rest = MagicMock()
        auth_service.auth_rest.get_account_info.return_value = (
            True,
            {"emailVerified": True},
            "",
        )
        auth_service.firestore_rest.get_user_profile.return_value = (
            False,
            None,
            "User profile document not found.",
        )
        payload = {
            "localId": "google-user",
            "email": "google@example.com",
            "idToken": "firebase-id-token",
            "refreshToken": "firebase-refresh-token",
            "displayName": "Google User",
        }
        with patch.object(TokenManager, "save_session", return_value=True) as save:
            ok, user, message = auth_service.complete_google_sign_in(payload)

        self.assertTrue(ok)
        self.assertTrue(user.email_verified)
        self.assertEqual(user.uid, "google-user")
        self.assertIn("Google", message)
        save.assert_called_once()

    def test_production_invalid_credentials_rejected(self):
        prod_config = FirebaseConfig(
            app_env="PRODUCTION",
            api_key="mock_key",
            project_id="lashary-fbmarketsuite",
            auth_domain="lashary-fbmarketsuite.firebaseapp.com",
            google_oauth_client_id="mock_google_id",
        )
        auth_service = AuthService(prod_config)
        auth_service.auth_rest = MagicMock()
        auth_service.auth_rest.sign_in_with_password.return_value = (
            False,
            {},
            "INVALID_LOGIN_CREDENTIALS",
        )
        with patch.object(TokenManager, "save_session") as mock_save:
            ok, user, msg = auth_service.sign_in("wrong@example.com", "badpass")
            self.assertFalse(ok)
            self.assertIsNone(user)
            self.assertEqual(msg, "INVALID_LOGIN_CREDENTIALS")
            mock_save.assert_not_called()

    def test_sign_in_with_google_launches_handler_and_saves_session(self):
        auth_service = AuthService(self._development_config())
        mock_auth_data = {
            "localId": "g-uid-123",
            "email": "guser@example.com",
            "idToken": "token-123",
            "refreshToken": "ref-123",
            "displayName": "G User",
        }
        with patch(
            "fbmarketsuite.auth.google_auth.GoogleAuthHandler.authenticate_via_system_browser",
            return_value=(True, mock_auth_data, "Success"),
        ), patch.object(TokenManager, "save_session", return_value=True) as save:
            ok, user, msg = auth_service.sign_in_with_google(timeout_seconds=5)
            self.assertTrue(ok)
            self.assertEqual(user.email, "guser@example.com")
            save.assert_called_once()

    def test_should_refresh_token_handles_401_and_auth_errors(self):
        self.assertTrue(AuthService._should_refresh_token("HTTP Error 401"))
        self.assertTrue(AuthService._should_refresh_token("HTTP Error 403"))
        self.assertTrue(AuthService._should_refresh_token("401 Unauthorized"))
        self.assertTrue(AuthService._should_refresh_token("TOKEN_EXPIRED"))
        self.assertTrue(AuthService._should_refresh_token("INVALID_ID_TOKEN"))
        self.assertTrue(AuthService._should_refresh_token("UNAUTHENTICATED"))
        self.assertFalse(AuthService._should_refresh_token("User profile document not found."))
        self.assertFalse(AuthService._should_refresh_token("Network connection timed out."))

    def test_get_valid_id_token_refreshes_when_expired(self):
        auth_service = AuthService(self._development_config())
        auth_service.auth_rest = MagicMock()
        auth_service.auth_rest.refresh_id_token.return_value = (
            True,
            {"id_token": "new-refreshed-token", "refresh_token": "new-ref-token"},
            "",
        )
        # Create an expired mock JWT token
        import base64
        import json
        import time
        header = base64.urlsafe_b64encode(b'{"alg":"none"}').decode().rstrip("=")
        payload = base64.urlsafe_b64encode(json.dumps({"exp": int(time.time()) - 100}).encode()).decode().rstrip("=")
        expired_token = f"{header}.{payload}.sig"

        session = {
            "uid": "user-1",
            "email": "user@test.com",
            "id_token": expired_token,
            "refresh_token": "valid-refresh-token",
        }
        with patch.object(TokenManager, "save_session", return_value=True):
            ok, token, err = auth_service.get_valid_id_token(session)
            self.assertTrue(ok)
            self.assertEqual(token, "new-refreshed-token")
            auth_service.auth_rest.refresh_id_token.assert_called_once_with("valid-refresh-token")

    def test_user_profile_device_authorization_handles_whitespace_and_limits(self):
        user = UserProfile(
            uid="uid-12345678",
            email="test@user.com",
            display_name="Tester",
            authorized_device_ids=["  LFM-A8B850D02396D0E4  \n"],
            seat_limit=0,  # Explicit device added by admin even if seat_limit counter was not set
        )
        self.assertTrue(user.is_device_authorized("LFM-A8B850D02396D0E4"))
        self.assertTrue(user.is_device_authorized("  lfm-a8b850d02396d0e4  "))
        self.assertFalse(user.is_device_authorized("LFM-0000000000000000"))


if __name__ == "__main__":
    unittest.main()
