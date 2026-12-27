import unittest
import sys
from pathlib import Path

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from fbmarketsuite.licensing.account_status import AccountStatus
from fbmarketsuite.models.user import UserProfile, PLACEHOLDER_DEVICE_ID


class TestAccountStatusAndSparkRules(unittest.TestCase):

    def test_status_transitions_and_rules(self):
        """Verifies feature access permissions for account states."""
        self.assertTrue(AccountStatus.ACTIVE.is_feature_access_allowed)
        self.assertFalse(AccountStatus.PENDING.is_feature_access_allowed)
        self.assertFalse(AccountStatus.SUSPENDED.is_feature_access_allowed)
        self.assertFalse(AccountStatus.EXPIRED.is_feature_access_allowed)

    def test_initial_pending_state_and_placeholder_device(self):
        """
        Verifies new pending account profiles automatically receive seatLimit = 0
        and authorizedDeviceIds = ["ADD_DEVICE_ID_HERE"].
        """
        user = UserProfile(uid="test_pending_uid", email="new.user@example.com", display_name="New User")
        self.assertEqual(user.status, AccountStatus.PENDING)
        self.assertEqual(user.seat_limit, 0)
        self.assertEqual(user.authorized_device_ids, [PLACEHOLDER_DEVICE_ID])
        
        initial_dict = user.to_initial_pending_dict()
        self.assertEqual(initial_dict["status"], "pending")
        self.assertEqual(initial_dict["seatLimit"], 0)
        self.assertEqual(initial_dict["authorizedDeviceIds"], [PLACEHOLDER_DEVICE_ID])

    def test_client_update_strict_allowlist_excludes_protected_fields(self):
        """Verifies client profile updates exclude authorizedDeviceIds and all entitlement fields."""
        user = UserProfile(
            uid="user_123",
            email="test@example.com",
            display_name="Updated Display Name",
            status=AccountStatus.ACTIVE,
            seat_limit=5,
            authorized_device_ids=["LFM-1111222233334444"]
        )
        harmless_dict = user.to_harmless_client_update_dict()
        
        self.assertIn("displayName", harmless_dict)
        self.assertIn("updatedAt", harmless_dict)
        
        protected_keys = [
            "uid", "email", "status", "seatLimit", "plan", 
            "billingCycle", "subscription", "authorizedDeviceIds"
        ]
        for key in protected_keys:
            self.assertNotIn(key, harmless_dict)

    def test_rules_allow_only_constrained_plan_selection(self):
        rules_path = Path(__file__).resolve().parent.parent / "firestore.rules"
        rules = rules_path.read_text(encoding="utf-8")
        self.assertIn("isPlanSelectionOnly", rules)
        self.assertIn('"plan", "billingCycle", "updatedAt"', rules)
        self.assertIn('resource.data.status == "active"', rules)
        self.assertIn('resource.data.plan == null', rules)
        self.assertIn("request.resource.data.seatLimit == resource.data.seatLimit", rules)


if __name__ == "__main__":
    unittest.main()
