import unittest
import sys
from pathlib import Path

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from fbmarketsuite.licensing.device_service import DeviceService
from fbmarketsuite.models.user import UserProfile, PLACEHOLDER_DEVICE_ID
from fbmarketsuite.licensing.account_status import AccountStatus


class TestDeviceServiceAndSparkDeviceAuthorization(unittest.TestCase):

    def test_privacy_conscious_device_id_format(self):
        """Verifies device ID output format (LFM-XXXXXXXX...)."""
        dev_id = DeviceService.generate_device_id()
        self.assertTrue(dev_id.startswith("LFM-"))
        self.assertEqual(len(dev_id), 20)

    def test_placeholder_does_not_authorize_device_or_count_seats(self):
        """
        Verifies ADD_DEVICE_ID_HERE placeholder:
        1. Does NOT authorize any machine
        2. Does NOT count toward occupied seat limit
        """
        user = UserProfile(
            uid="u1",
            email="test@example.com",
            display_name="User",
            status=AccountStatus.ACTIVE,
            seat_limit=1,
            authorized_device_ids=[PLACEHOLDER_DEVICE_ID]
        )

        # 1. Placeholder does NOT authorize matching placeholder or real PC
        self.assertFalse(user.is_device_authorized(PLACEHOLDER_DEVICE_ID))
        self.assertFalse(user.is_device_authorized("LFM-8F2A9C1D4E5F6A7B"))

        # 2. Used-seat calculation ignores placeholder
        valid_devs = user.get_valid_authorized_device_ids()
        self.assertEqual(len(valid_devs), 0)

    def test_admin_added_valid_lfm_device_authorizes_matching_pc(self):
        """Verifies admin-added valid LFM- device ID authorizes matching PC."""
        valid_pc_id = "LFM-8F2A9C1D4E5F6A7B"
        user = UserProfile(
            uid="u2",
            email="active@example.com",
            display_name="Active User",
            status=AccountStatus.ACTIVE,
            seat_limit=1,
            authorized_device_ids=[valid_pc_id]
        )

        # Valid PC authorized
        self.assertTrue(user.is_device_authorized(valid_pc_id))
        
        # Other PC unauthorized
        self.assertFalse(user.is_device_authorized("LFM-9999999999999999"))

        # Valid count is 1
        valid_devs = user.get_valid_authorized_device_ids()
        self.assertEqual(valid_devs, [valid_pc_id])

    def test_team_three_blocks_fourth_device_even_if_firestore_array_is_overfilled(self):
        devices = [f"LFM-{index:016X}" for index in range(1, 5)]
        user = UserProfile(
            uid="team",
            email="team@example.com",
            display_name="Team",
            status=AccountStatus.ACTIVE,
            seat_limit=3,
            authorized_device_ids=devices,
        )

        self.assertTrue(all(user.is_device_authorized(device) for device in devices[:3]))
        self.assertFalse(user.is_device_authorized(devices[3]))
        self.assertEqual(user.get_effective_authorized_device_ids(), devices[:3])


if __name__ == "__main__":
    unittest.main()
