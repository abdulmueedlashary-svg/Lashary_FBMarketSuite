import unittest
import sys
from pathlib import Path

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from fbmarketsuite.licensing.account_status import AccountStatus
from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.models.plan import SubscriptionPlan


class TestAppRouterLogic(unittest.TestCase):

    def test_routing_decisions_for_statuses(self):
        """Verifies state routing logic for all account statuses."""
        # Pending Status -> Pending Page index (3)
        pending_user = UserProfile("u1", "pending@example.com", "User 1", email_verified=True, status=AccountStatus.PENDING)
        self.assertEqual(pending_user.status, AccountStatus.PENDING)
        self.assertFalse(pending_user.status.is_feature_access_allowed)
        self.assertTrue(pending_user.status.requires_activation_page)

        # Active Status -> Active Handoff Shell
        active_user = UserProfile(
            "u2", "active@example.com", "User 2", email_verified=True,
            status=AccountStatus.ACTIVE, seat_limit=1, plan=SubscriptionPlan("solo", "Solo", "monthly")
        )
        self.assertEqual(active_user.status, AccountStatus.ACTIVE)
        self.assertTrue(active_user.status.is_feature_access_allowed)

        # Suspended Status
        suspended_user = UserProfile("u3", "suspended@example.com", "User 3", email_verified=True, status=AccountStatus.SUSPENDED)
        self.assertTrue(suspended_user.status.is_suspended)

        # Expired Status
        expired_user = UserProfile("u4", "expired@example.com", "User 4", email_verified=True, status=AccountStatus.EXPIRED)
        self.assertTrue(expired_user.status.requires_renewal_page)


if __name__ == "__main__":
    unittest.main()
