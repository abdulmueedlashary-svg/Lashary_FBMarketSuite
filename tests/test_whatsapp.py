import unittest
import urllib.parse
import sys
from pathlib import Path

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from fbmarketsuite import constants
from fbmarketsuite.utils import whatsapp


class TestWhatsApp(unittest.TestCase):

    def test_whatsapp_message_construction(self):
        """Verifies activation message generation without OS username leakage."""
        msg = whatsapp.build_whatsapp_activation_message(
            display_name="Test Customer",
            email="test.customer@gmail.com",
            account_id="ACC-8F2A9C1D",
            requested_plan="Solo",
            seat_count=1
        )

        self.assertIn("Hello, I would like to activate my Lashary FBMarketSuite account.", msg)
        self.assertIn("Name: Test Customer", msg)
        self.assertIn("Email: test.customer@gmail.com", msg)
        self.assertIn("Account ID: ACC-8F2A9C1D", msg)
        self.assertIn("Requested Plan: Solo", msg)
        self.assertIn("Requested Seats: 1", msg)
        self.assertIn("Device ID: LFM-", msg)
        self.assertIn(f"App Version: {constants.APP_VERSION}", msg)
        self.assertTrue(msg.endswith("Please send me the account number and bank name."))
        self.assertNotIn("payment and activation details", msg)

    def test_whatsapp_url_encoding(self):
        """Verifies URL encoding for wa.me target."""
        url = whatsapp.build_whatsapp_url(
            display_name="Test Customer",
            email="test.customer@gmail.com",
            account_id="ACC-8F2A9C1D",
            requested_plan="Solo",
            seat_count=1
        )

        self.assertTrue(url.startswith("https://wa.me/923347881924?text="))
        # Verify text query param is validly encoded
        parsed = urllib.parse.urlparse(url)
        query = urllib.parse.parse_qs(parsed.query)
        self.assertIn("text", query)
        decoded_text = query["text"][0]
        self.assertIn("Account ID: ACC-8F2A9C1D", decoded_text)

    def test_full_device_plan_support_message_requests_replacement(self):
        url = whatsapp.build_device_support_url(
            display_name="Team Owner",
            email="team@example.com",
            account_id="ACC-TEAM0001",
            plan_name="Team 3",
            seat_limit=3,
            approved_count=3,
            device_id="LFM-0000000000000004",
        )
        decoded = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["text"][0]
        self.assertIn("Approved Devices: 3 / 3", decoded)
        self.assertIn("replace/reset an approved device", decoded)


if __name__ == "__main__":
    unittest.main()
