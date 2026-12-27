import unittest
import sys
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from fbmarketsuite.storage.local_storage import LocalStorage


class TestBackupRestore(unittest.TestCase):

    def test_create_and_restore_backup_lifecycle(self):
        """Verifies creating, listing, and restoring database snapshots."""
        with TemporaryDirectory() as temp_dir, patch(
            "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
        ):
            # Seed sample non-sensitive workspace and settings
            LocalStorage.save_json("campaigns.json", {"camp1": {"name": "Test Campaign"}})
            LocalStorage.save_json("schedules.json", {"sched1": {"name": "Daily Run"}})
            LocalStorage.save_json("settings.json", {"voice_alerts": True, "proxy_lines": "secret_proxies"})

            # Create backup
            res = LocalStorage.create_backup(tag="unit_test")
            self.assertTrue(res.get("ok"))
            backup_id = res["backup_id"]

            # Verify backup file on disk
            backup_file = Path(temp_dir) / "backups" / f"{backup_id}.json"
            self.assertTrue(backup_file.is_file())

            # Verify secrets are NOT exported
            backup_data = json.loads(backup_file.read_text(encoding="utf-8"))
            self.assertIn("voice_alerts", backup_data.get("settings", {}))
            self.assertNotIn("proxy_lines", backup_data.get("settings", {}))

            # List backups
            backups = LocalStorage.list_backups()
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0]["id"], backup_id)

            # Modify local files
            LocalStorage.save_json("campaigns.json", {})

            # Restore backup
            restore_res = LocalStorage.restore_backup(backup_id)
            self.assertTrue(restore_res.get("ok"))

            # Verify restoration
            restored_camps = LocalStorage.load_json("campaigns.json")
            self.assertIn("camp1", restored_camps)

    def test_corrupted_backup_handling(self):
        """Verifies corrupted or nonexistent backups fail gracefully."""
        with TemporaryDirectory() as temp_dir, patch(
            "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
        ):
            # Nonexistent backup
            res_missing = LocalStorage.restore_backup("missing_backup_id")
            self.assertFalse(res_missing.get("ok"))
            self.assertIn("not found", res_missing.get("error", "").lower())

            # Corrupted JSON backup
            backup_dir = Path(temp_dir) / "backups"
            backup_dir.mkdir(parents=True, exist_ok=True)
            corrupt_file = backup_dir / "corrupted_backup.json"
            corrupt_file.write_text("{invalid_json: true", encoding="utf-8")

            res_corrupt = LocalStorage.restore_backup("corrupted_backup")
            self.assertFalse(res_corrupt.get("ok"))

            # List backups handles corrupted files without crashing
            backups = LocalStorage.list_backups()
            self.assertEqual(len(backups), 0)


if __name__ == "__main__":
    unittest.main()
