import unittest
import sys
from pathlib import Path

# Add src to sys.path
src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from fbmarketsuite import constants


class TestConstants(unittest.TestCase):

    def test_branding_has_zero_legacy(self):
        """Verifies 0% legacy branding in application constants."""
        self.assertIn(constants.APP_NAME, ["OmniSeller", "Lashary FBMarketSuite"])
        self.assertEqual(constants.APP_VERSION, "2.0.1")
        self.assertIn("Abdul Mueed Lashary", constants.DEVELOPER_NAMES)
        self.assertIn("Aswad Ammar Lashary", constants.DEVELOPER_NAMES)
        self.assertEqual(constants.SUPPORT_EMAIL, "abdulmueedlashary@gmail.com")
        self.assertEqual(constants.SUPPORT_WHATSAPP_NUMBER, "923347881924")

        # Verify absence of legacy strings
        forbidden = ["FBVerse", "FBVerse Bot", "v1.0", "v0.9"]
        for word in forbidden:
            self.assertNotIn(word, constants.APP_NAME)
            self.assertNotIn(word, constants.DEVELOPER_NAMES)
            self.assertNotIn(word, constants.SUPPORT_EMAIL)

    def test_user_data_directory_structure(self):
        """Verifies platform local data directory creation."""
        data_dir = constants.get_user_data_dir()
        self.assertTrue(data_dir.exists())
        self.assertIn("Lashary", str(data_dir))


if __name__ == "__main__":
    unittest.main()
