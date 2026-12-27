import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from fbmarketsuite.auth.auth_service import AuthService
from fbmarketsuite.firebase.firebase_auth_rest import FirebaseAuthREST
from fbmarketsuite.firebase.firebase_config import FirebaseConfig
from fbmarketsuite.firebase.token_manager import TokenManager
from fbmarketsuite.licensing.account_status import AccountStatus
from fbmarketsuite.models.user import PLACEHOLDER_DEVICE_ID, UserProfile
from fbmarketsuite.utils.sanitizer import sanitize_error_message


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


def production_config():
    return FirebaseConfig(
        app_env="PRODUCTION",
        api_key="test-api-key",
        project_id="test-project",
        auth_domain="test.firebaseapp.com",
        google_oauth_client_id="",
    )


class TestVerificationFlow(unittest.TestCase):
    def test_accounts_lookup_reads_exact_camel_case_boolean(self):
        client = FirebaseAuthREST(production_config())
        payload = {"users": [{"localId": "uid-1", "email": "user@example.com", "emailVerified": True}]}
        with patch("urllib.request.urlopen", return_value=FakeResponse(payload)):
            ok, account, error = client.get_account_info("safe-test-token")

        self.assertTrue(ok, error)
        self.assertIs(account["emailVerified"], True)

    def test_accounts_lookup_never_treats_string_true_as_verified(self):
        client = FirebaseAuthREST(production_config())
        payload = {"users": [{"localId": "uid-1", "emailVerified": "true"}]}
        with patch("urllib.request.urlopen", return_value=FakeResponse(payload)):
            ok, account, _ = client.get_account_info("safe-test-token")

        self.assertTrue(ok)
        self.assertIs(account["emailVerified"], False)

    def test_refresh_uses_form_encoding_required_by_securetoken(self):
        client = FirebaseAuthREST(production_config())
        captured_request = None

        def fake_open(request, timeout):
            nonlocal captured_request
            captured_request = request
            return FakeResponse({"id_token": "new-id", "refresh_token": "new-refresh", "user_id": "uid-1"})

        with patch("urllib.request.urlopen", side_effect=fake_open):
            ok, _, error = client.refresh_id_token("refresh-value")

        self.assertTrue(ok, error)
        self.assertEqual(captured_request.headers["Content-type"], "application/x-www-form-urlencoded")
        body = captured_request.data.decode("utf-8")
        self.assertIn("grant_type=refresh_token", body)
        self.assertIn("refresh_token=refresh-value", body)

    def test_expired_lookup_refreshes_only_once_and_retries_lookup_once(self):
        service = AuthService(production_config())
        service.auth_rest = Mock()
        service.auth_rest.get_account_info.side_effect = [
            (False, {}, "TOKEN_EXPIRED"),
            (True, {"emailVerified": True, "localId": "uid-1"}, ""),
        ]
        service.auth_rest.refresh_id_token.return_value = (
            True,
            {"id_token": "new-id", "refresh_token": "rotated-refresh"},
            "",
        )
        session = {"uid": "uid-1", "email": "user@example.com", "id_token": "old-id", "refresh_token": "old-refresh"}

        with patch.object(TokenManager, "get_session", return_value=session), patch.object(TokenManager, "save_session") as save:
            ok, verified, error = service.check_email_verification_status()

        self.assertTrue(ok, error)
        self.assertTrue(verified)
        self.assertEqual(service.auth_rest.refresh_id_token.call_count, 1)
        self.assertEqual(service.auth_rest.get_account_info.call_count, 2)
        save.assert_called_once_with("uid-1", "user@example.com", "new-id", "rotated-refresh")

    def test_verified_user_gets_strict_spark_pending_profile(self):
        service = AuthService(production_config())
        service.firestore_rest = Mock()
        service.firestore_rest.get_user_profile.return_value = (False, None, "User profile document not found.")
        service.firestore_rest.create_user_profile.return_value = (True, "Profile provisioned successfully.")
        user = UserProfile("uid-1", "user@example.com", "Example User", email_verified=True)

        with patch.object(TokenManager, "get_session", return_value={"id_token": "safe-test-token"}):
            ok, profile, error = service.ensure_pending_profile(user)

        self.assertTrue(ok, error)
        self.assertIs(profile, user)
        initial = user.to_initial_pending_dict()
        self.assertEqual(initial["status"], "pending")
        self.assertEqual(initial["seatLimit"], 0)
        self.assertEqual(initial["authorizedDeviceIds"], [PLACEHOLDER_DEVICE_ID])

    def test_raw_firebase_error_is_friendly(self):
        self.assertEqual(
            sanitize_error_message("EMAIL_EXISTS"),
            "An account already exists for this email. Try signing in instead.",
        )

    def test_unregistered_firebase_caller_is_not_shown_raw(self):
        raw = (
            "Method doesn't allow unregistered callers (callers without established identity). "
            "Please use API Key or other form of API consumer identity to call this API."
        )
        cleaned = sanitize_error_message(raw)
        self.assertIn("Firebase API key", cleaned)
        self.assertNotIn("unregistered callers", cleaned)

    def test_plan_selection_is_validated_and_sent_as_non_entitlement_update(self):
        service = AuthService(production_config())
        service.firestore_rest = Mock()
        service.firestore_rest.update_plan_selection.return_value = (True, "saved")
        session = {"uid": "uid-1", "id_token": "safe-test-token"}

        with patch.object(TokenManager, "get_session", return_value=session):
            ok, message = service.save_plan_selection("team_3", "monthly")

        self.assertTrue(ok, message)
        args = service.firestore_rest.update_plan_selection.call_args.args
        self.assertEqual(args[0], "uid-1")
        self.assertEqual(args[2]["plan_id"], "team_3")
        self.assertEqual(args[2]["plan_name"], "Team 3")
        self.assertEqual(args[2]["billing_cycle"], "monthly")
        self.assertEqual(args[3], "monthly")

    def test_active_and_approved_status_aliases_and_device_matching(self):
        from fbmarketsuite.licensing.account_status import AccountStatus
        for status_str in ("active", "enabled", "approved", "trial", "activated"):
            self.assertEqual(AccountStatus.from_string(status_str), AccountStatus.ACTIVE)

        user_data = {
            "uid": "d2mpuzdb-1234",
            "email": "aswadammar3029@gmail.com",
            "displayName": "Aswad Ammar",
            "status": "approved",
            "seatLimit": 3,
            "plan": {"plan_name": "Solo Annual", "plan_id": "solo_annual"},
            "authorizedDeviceIds": ["LFM-4994b51b0dce8c30"],
        }
        profile = UserProfile.from_dict(user_data)
        self.assertEqual(profile.status, AccountStatus.ACTIVE)
        self.assertTrue(profile.email_verified)
        self.assertTrue(profile.is_device_authorized("LFM-4994B51B0DCE8C30"))
        self.assertTrue(profile.is_device_authorized("lfm-4994b51b0dce8c30"))

    def test_device_matching_object_formats_and_boolean_flags(self):
        user_data = {
            "uid": "d2mpuzdb-5678",
            "email": "aswadammar3029@gmail.com",
            "displayName": "Aswad Ammar",
            "isActive": True,
            "devices": [{"deviceId": "LFM-4994B51B0DCE8C30", "registeredAt": "2026-08-28"}],
        }
        profile = UserProfile.from_dict(user_data)
        self.assertEqual(profile.status, AccountStatus.ACTIVE)
        self.assertTrue(profile.is_device_authorized("LFM-4994B51B0DCE8C30"))


if __name__ == "__main__":
    unittest.main()
