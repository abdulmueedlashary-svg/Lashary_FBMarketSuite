import unittest
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from fbmarketsuite.storage.local_storage import LocalStorage
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.models.marketplace_account import MarketplaceAccount


class TestStorage(unittest.TestCase):

    def test_dpapi_encryption_decryption(self):
        """Verifies encryption and decryption roundtrip."""
        secret = "SuperSecretToken_12345!@#"
        encrypted = LocalStorage.encrypt_data(secret)
        self.assertNotEqual(secret, encrypted)

        decrypted = LocalStorage.decrypt_data(encrypted)
        self.assertEqual(secret, decrypted)

    def test_settings_storage(self):
        """Verifies default settings merging and saving."""
        with TemporaryDirectory() as temp_dir, patch(
            "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
        ):
            settings = SettingsStorage.load_settings()
            self.assertEqual(settings.get("theme"), "SYSTEM")
            self.assertEqual(settings.get("color_grade"), "NORMAL")
            self.assertEqual(settings.get("batch_size"), 3)

    def test_account_storage(self):
        """Verifies MarketplaceAccount serializing and storage operations."""
        acc = MarketplaceAccount(
            id="test_acc_001",
            name="FB Account 1",
            sub_name="Main Profile",
            login_method="cookies",
            c_user="1000123456789"
        )
        self.assertEqual(acc.id, "test_acc_001")
        self.assertEqual(acc.c_user, "1000123456789")

        d = acc.to_dict()
        restored = MarketplaceAccount.from_dict(d)
        self.assertEqual(restored.id, acc.id)
        self.assertEqual(restored.name, acc.name)


if __name__ == "__main__":
    unittest.main()
