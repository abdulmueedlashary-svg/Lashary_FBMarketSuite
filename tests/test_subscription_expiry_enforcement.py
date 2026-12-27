import unittest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, MagicMock

from fbmarketsuite.licensing.account_status import AccountStatus
from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.ipc.flutter_host import FlutterApiService
from fbmarketsuite.ipc.automation_controller import FlutterAutomationController, CommandError


class TestSubscriptionExpiryEnforcement(unittest.TestCase):
    """Verifies that expired accounts are authoritatively blocked across all backend layers."""

    def test_user_profile_is_subscription_expired(self):
        past_time = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
        future_time = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()

        expired_user = UserProfile(
            uid="user_exp_1",
            email="expired@example.com",
            display_name="Expired User",
            status=AccountStatus.ACTIVE,  # Raw status in Firestore is ACTIVE
            expires_at=past_time,
        )
        self.assertTrue(expired_user.is_subscription_expired())
        self.assertEqual(expired_user.effective_status, AccountStatus.EXPIRED)
        self.assertFalse(expired_user.is_access_allowed)

        valid_user = UserProfile(
            uid="user_val_1",
            email="valid@example.com",
            display_name="Valid User",
            status=AccountStatus.ACTIVE,
            expires_at=future_time,
        )
        self.assertFalse(valid_user.is_subscription_expired())
        self.assertEqual(valid_user.effective_status, AccountStatus.ACTIVE)
        self.assertTrue(valid_user.is_access_allowed)

    def test_user_profile_from_dict_sets_expired(self):
        past_time = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        data = {
            "uid": "exp_from_dict",
            "email": "exp@example.com",
            "displayName": "Exp Dict",
            "status": "active",  # Raw DB status
            "expiresAt": past_time,
        }
        user = UserProfile.from_dict(data)
        self.assertEqual(user.status, AccountStatus.EXPIRED)
        self.assertTrue(user.is_subscription_expired())

    @patch.object(FlutterApiService, "auth_session")
    def test_check_feature_access_blocks_expired(self, mock_auth):
        past_time = (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat()
        mock_auth.return_value = {
            "signedIn": True,
            "user": {
                "uid": "user_123",
                "email": "test@example.com",
                "status": "active",
                "expiresAt": past_time,
                "isDeviceAuthorized": True,
            },
        }
        allowed, msg = FlutterApiService.check_feature_access()
        self.assertFalse(allowed)
        self.assertIn("Subscription expired", msg)

    @patch.object(FlutterApiService, "auth_session")
    def test_check_feature_access_allows_active(self, mock_auth):
        future_time = (datetime.now(timezone.utc) + timedelta(days=10)).isoformat()
        mock_auth.return_value = {
            "signedIn": True,
            "user": {
                "uid": "user_123",
                "email": "test@example.com",
                "status": "active",
                "expiresAt": future_time,
                "isDeviceAuthorized": True,
            },
        }
        allowed, msg = FlutterApiService.check_feature_access()
        self.assertTrue(allowed)
        self.assertEqual(msg, "")

    @patch.object(FlutterApiService, "check_feature_access", return_value=(False, "Subscription expired."))
    def test_automation_controller_start_blocks_expired(self, mock_check):
        controller = FlutterAutomationController()
        with self.assertRaises(CommandError) as ctx:
            controller.start({"accountIds": ["acc_1"]})
        self.assertIn("Subscription expired", str(ctx.exception))
        self.assertEqual(ctx.exception.status, 403)

    @patch.object(FlutterApiService, "check_feature_access", return_value=(False, "Subscription expired."))
    def test_automation_controller_start_tool_blocks_expired(self, mock_check):
        controller = FlutterAutomationController()
        with self.assertRaises(CommandError) as ctx:
            controller.start_tool({"action": "scrape", "accountId": "acc_1"})
        self.assertIn("Subscription expired", str(ctx.exception))
        self.assertEqual(ctx.exception.status, 403)

    @patch.object(FlutterApiService, "check_feature_access", return_value=(False, "Subscription expired."))
    def test_automation_controller_validate_flags_license_error(self, mock_check):
        controller = FlutterAutomationController()
        report = controller.validate({"accountIds": []})
        license_items = [i for i in report["items"] if i.get("category") == "License"]
        self.assertTrue(len(license_items) > 0)
        self.assertEqual(license_items[0]["status"], "error")


if __name__ == "__main__":
    unittest.main()
