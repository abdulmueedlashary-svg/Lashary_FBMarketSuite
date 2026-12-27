import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import json
import hashlib
import unittest
from unittest.mock import patch

from fbmarketsuite.ipc.flutter_host import FlutterApiService, CommandError
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage
from fbmarketsuite.utils.cookie_parser import inspect_cookies_payload, normalize_cookies_payload, is_valid_facebook_domain


class TestAccountAddition(unittest.TestCase):

    def test_valid_facebook_domains(self):
        valid_domains = [
            None, "", ".facebook.com", "facebook.com", "www.facebook.com",
            "web.facebook.com", "mbasic.facebook.com", "m.facebook.com",
            "touch.facebook.com", "upload.facebook.com", "graph.facebook.com",
        ]
        for valid_dom in valid_domains:
            with self.subTest(domain=valid_dom):
                ok, domain = is_valid_facebook_domain(valid_dom)
                self.assertTrue(ok)
                self.assertEqual(domain, ".facebook.com")

    def test_rejected_foreign_domains(self):
        rejected_domains = [
            "facebook.com.evil.test", "evilfacebook.com", "notfacebook.com",
            "malicious-facebook.example.com", "facebook.com.example.org",
            "example.com", "google.com", "instagram.com", "..facebook.com",
            "facebook.com:8080", "-facebook.com", "facebook.com-evil.com",
            "facebook.com@evil.com",
        ]
        for rejected_dom in rejected_domains:
            with self.subTest(domain=rejected_dom):
                ok, domain = is_valid_facebook_domain(rejected_dom)
                self.assertFalse(ok)
                self.assertEqual(domain, "")

    def test_cookie_parser_rejects_foreign_domain_payloads(self):
        foreign_cookie = json.dumps([
            {"name": "c_user", "value": "100099887766", "domain": "evilfacebook.com"},
            {"name": "xs", "value": "test_xs", "domain": "evilfacebook.com"},
        ])
        ok, msg, count, c_user = inspect_cookies_payload(foreign_cookie)
        self.assertFalse(ok)
        self.assertIn("No valid Facebook cookies could be parsed", msg)
        self.assertIsNone(c_user)

    def test_cookie_payload_with_utf8_bom(self):
        bom_cookie = '\ufeff[{"name": "c_user", "value": "100088776655", "domain": ".facebook.com"}, {"name": "xs", "value": "secret_xs", "domain": ".facebook.com"}]'
        ok, msg, count, c_user = inspect_cookies_payload(bom_cookie)
        self.assertTrue(ok)
        self.assertEqual(c_user, "100088776655")
        self.assertEqual(count, 2)

    def test_cookie_payload_with_crlf_and_lf(self):
        crlf_netscape = ".facebook.com\tTRUE\t/\tTRUE\t1799999999\tc_user\t100088776655\r\n.facebook.com\tTRUE\t/\tTRUE\t1799999999\txs\tsecret_xs\r\n"
        ok, msg, count, c_user = inspect_cookies_payload(crlf_netscape)
        self.assertTrue(ok)
        self.assertEqual(c_user, "100088776655")

    def test_cookie_payload_malformed_json_returns_safe_message(self):
        malformed = '{"name": "c_user", "value": '
        ok, msg, count, c_user = inspect_cookies_payload(malformed)
        self.assertFalse(ok)
        self.assertIn("No valid Facebook cookies could be parsed", msg)
        self.assertNotIn("secret", msg)

    def test_cookie_payload_missing_xs(self):
        missing_xs = json.dumps([{"name": "c_user", "value": "100088776655"}])
        ok, msg, count, c_user = inspect_cookies_payload(missing_xs)
        self.assertFalse(ok)
        self.assertIn("xs session cookie is missing", msg)

    def test_cookie_payload_missing_c_user(self):
        missing_c_user = json.dumps([{"name": "xs", "value": "secret_xs_val"}])
        ok, msg, count, c_user = inspect_cookies_payload(missing_c_user)
        self.assertFalse(ok)
        self.assertIn("c_user cookie is missing", msg)

    def test_secret_storage_at_rest_encryption(self):
        test_acc = MarketplaceAccount(
            id="acc-sec-proof",
            name="Security Proof Account",
            username="proof_user@lashary.com",
            password="MySecretPassword123!",
            cookies_json='[{"name": "c_user", "value": "100011112222"}, {"name": "xs", "value": "secret_xs_val"}]',
            c_user="100011112222",
        )
        with patch("fbmarketsuite.storage.local_storage.LocalStorage.save_json") as mock_save:
            AccountStorage.save_accounts([test_acc])
            self.assertTrue(mock_save.called)
            saved_file, saved_data = mock_save.call_args[0]
            self.assertEqual(saved_file, "accounts.json")
            saved_item = saved_data["accounts"][0]
            self.assertTrue(saved_item["_sensitive_fields_encrypted"])
            self.assertNotEqual(saved_item["password"], "MySecretPassword123!")
            self.assertNotIn("MySecretPassword123!", str(saved_item))
            self.assertNotIn("secret_xs_val", str(saved_item))

    def test_save_account_edit_preserves_existing_secrets_when_blank(self):
        existing_acc = MarketplaceAccount(
            id="acc-edit-1",
            name="Initial Account Name",
            username="original_user@domain.com",
            password="OriginalSecretPassword!",
            cookies_json='[{"name": "c_user", "value": "100099998888"}, {"name": "xs", "value": "original_xs"}]',
            c_user="100099998888",
            group_name="Group Alpha",
        )
        with patch("fbmarketsuite.ipc.flutter_host.AccountStorage.load_accounts", return_value=[existing_acc]), \
             patch("fbmarketsuite.ipc.flutter_host.AccountStorage.update_account", return_value=True) as mock_update:
            res = FlutterApiService.save_account({
                "id": "acc-edit-1",
                "name": "Updated Account Name",
                "group": "Group Beta",
                "username": "",
                "password": "",
                "cookies": "",
            })
            self.assertTrue(res["ok"])
            self.assertEqual(res["id"], "acc-edit-1")
            saved_acc = mock_update.call_args[0][0]
            self.assertEqual(saved_acc.name, "Updated Account Name")
            self.assertEqual(saved_acc.group_name, "Group Beta")
            self.assertEqual(saved_acc.username, "original_user@domain.com")
            self.assertEqual(saved_acc.password, "OriginalSecretPassword!")
            self.assertEqual(saved_acc.c_user, "100099998888")

    def test_delete_account_removes_metadata_and_workspace_assignment(self):
        acc = MarketplaceAccount(id="acc-to-del", name="Account To Delete")
        with patch("fbmarketsuite.ipc.flutter_host.AccountStorage.load_accounts", return_value=[acc]), \
             patch("fbmarketsuite.ipc.flutter_host.AccountStorage.delete_account", return_value=True) as mock_delete, \
             patch("fbmarketsuite.ipc.flutter_host.AutomationWorkspaceStorage.remove_assignment") as mock_remove_assign:
            res = FlutterApiService.delete_account({"id": "acc-to-del"})
            self.assertTrue(res["ok"])
            self.assertTrue(mock_delete.called)
            self.assertTrue(mock_remove_assign.called)
            self.assertEqual(mock_remove_assign.call_args[0][0], "acc-to-del")

    def test_save_account_detects_duplicate_c_user(self):
        existing_acc = MarketplaceAccount(
            id="acc-existing-1",
            name="Existing Jane FB Profile",
            c_user="100077778888",
        )
        duplicate_cookie = json.dumps([
            {"name": "c_user", "value": "100077778888"},
            {"name": "xs", "value": "valid_xs_token"},
        ])
        with patch("fbmarketsuite.ipc.flutter_host.AccountStorage.load_accounts", return_value=[existing_acc]):
            with self.assertRaises(CommandError) as ctx:
                FlutterApiService.save_account({
                    "name": "New Duplicate Profile",
                    "loginMethod": "cookies",
                    "cookies": duplicate_cookie,
                })
            self.assertIn("already exists ('Existing Jane FB Profile')", str(ctx.exception))

    def test_sync_account_cookies_updates_storage_and_hash(self):
        import tempfile
        from fbmarketsuite.services.browser_profiles import BrowserProfileService

        with tempfile.TemporaryDirectory() as tmp_dir:
            profile_path = Path(tmp_dir)
            acc = MarketplaceAccount(
                id="acc-sync-test",
                name="Sync Test Account",
                cookies_json='[{"name": "c_user", "value": "10001234"}, {"name": "xs", "value": "old_xs"}]',
                c_user="10001234",
                profile_dir=str(profile_path),
            )
            fresh_cookies = [
                {"name": "c_user", "value": "10001234", "domain": ".facebook.com"},
                {"name": "xs", "value": "new_rotated_xs_999", "domain": ".facebook.com"},
                {"name": "fr", "value": "new_fr_token", "domain": ".facebook.com"},
            ]
            with patch("fbmarketsuite.storage.account_storage.AccountStorage.update_account", return_value=True) as mock_update, \
                 patch.object(BrowserProfileService, "ensure_profile_dir", return_value=profile_path):
                ok = BrowserProfileService.sync_account_cookies(acc, fresh_cookies)
                self.assertTrue(ok)
                self.assertTrue(mock_update.called)
                self.assertIn("new_rotated_xs_999", acc.cookies_json)
                self.assertIn("new_fr_token", acc.cookies_json)
                hash_file = profile_path / BrowserProfileService.COOKIES_HASH_MARKER
                self.assertTrue(hash_file.exists())
                expected_hash = hashlib.sha256(acc.cookies_json.encode("utf-8")).hexdigest()
                self.assertEqual(hash_file.read_text(encoding="utf-8").strip(), expected_hash)

    def test_sync_account_cookies_rejects_missing_auth_tokens(self):
        from fbmarketsuite.services.browser_profiles import BrowserProfileService

        acc = MarketplaceAccount(
            id="acc-sync-fail",
            name="Incomplete Cookie Set",
            cookies_json='[{"name": "c_user", "value": "10001234"}, {"name": "xs", "value": "initial_xs"}]',
            c_user="10001234",
        )
        bad_cookies = [{"name": "fr", "value": "only_fr_token"}]
        with patch("fbmarketsuite.storage.account_storage.AccountStorage.update_account") as mock_update:
            ok = BrowserProfileService.sync_account_cookies(acc, bad_cookies)
            self.assertFalse(ok)
            self.assertFalse(mock_update.called)
            self.assertIn("initial_xs", acc.cookies_json)

    def test_inject_cookies_to_profile_skips_when_hash_matches(self):
        import sqlite3
        import tempfile
        from fbmarketsuite.services.browser_profiles import BrowserProfileService

        with tempfile.TemporaryDirectory() as tmp_dir:
            profile_path = Path(tmp_dir)
            acc = MarketplaceAccount(
                id="acc-inject-test",
                name="Inject Test",
                cookies_json='[{"name": "c_user", "value": "10001234"}, {"name": "xs", "value": "original_xs"}]',
            )
            # First injection: writes SQLite and writes hash marker
            BrowserProfileService.inject_cookies_to_profile(acc, profile_path)
            cookie_db = profile_path / "Default" / "Network" / "Cookies"
            self.assertTrue(cookie_db.exists())

            # Simulate Facebook rotating 'xs' in the active browser SQLite DB
            conn = sqlite3.connect(str(cookie_db))
            conn.execute("UPDATE cookies SET value = 'rotated_by_facebook_123' WHERE name = 'xs'")
            conn.commit()
            conn.close()

            # Second injection (e.g. upon reopening profile): should skip and preserve rotated cookie!
            BrowserProfileService.inject_cookies_to_profile(acc, profile_path, force=False)

            conn = sqlite3.connect(str(cookie_db))
            cur = conn.cursor()
            cur.execute("SELECT value FROM cookies WHERE name = 'xs'")
            val = cur.fetchone()[0]
            conn.close()
            self.assertEqual(val, "rotated_by_facebook_123", "Live rotated cookie must NOT be overwritten by stale cookies_json!")

    def test_inject_cookies_to_profile_force_overwrites(self):
        import sqlite3
        import tempfile
        from fbmarketsuite.services.browser_profiles import BrowserProfileService

        with tempfile.TemporaryDirectory() as tmp_dir:
            profile_path = Path(tmp_dir)
            acc = MarketplaceAccount(
                id="acc-inject-force",
                name="Force Inject Test",
                cookies_json='[{"name": "c_user", "value": "10001234"}, {"name": "xs", "value": "original_xs"}]',
            )
            BrowserProfileService.inject_cookies_to_profile(acc, profile_path)
            cookie_db = profile_path / "Default" / "Network" / "Cookies"

            # Simulate modification
            conn = sqlite3.connect(str(cookie_db))
            conn.execute("UPDATE cookies SET value = 'custom_val' WHERE name = 'xs'")
            conn.commit()
            conn.close()

            # Force re-injection
            BrowserProfileService.inject_cookies_to_profile(acc, profile_path, force=True)

            conn = sqlite3.connect(str(cookie_db))
            cur = conn.cursor()
            cur.execute("SELECT value FROM cookies WHERE name = 'xs'")
            val = cur.fetchone()[0]
            conn.close()
            self.assertEqual(val, "original_xs", "force=True must overwrite SQLite database with cookies_json")

    def test_duplicate_account_creates_fresh_profile_with_credentials(self):
        acc = MarketplaceAccount(
            id="acc-original-123",
            name="Primary Account",
            sub_name="Label A",
            login_method="cookies",
            username="testuser@example.com",
            password="secret_password",
            cookies_json='[{"name": "c_user", "value": "10009999"}, {"name": "xs", "value": "secret_token"}]',
            c_user="10009999",
            proxy="http://1.2.3.4:8080",
            status="Ready",
        )
        AccountStorage.add_account(acc)
        new_id = None
        try:
            res = FlutterApiService.duplicate_account({"id": "acc-original-123"})
            self.assertTrue(res.get("ok"))
            new_id = res.get("id")
            self.assertNotEqual(new_id, "acc-original-123")
            self.assertEqual(res.get("name"), "Primary Account (Copy)")

            duplicated = next((a for a in AccountStorage.load_accounts() if str(a.id) == new_id), None)
            self.assertIsNotNone(duplicated)
            self.assertEqual(duplicated.name, "Primary Account (Copy)")
            self.assertEqual(duplicated.password, "secret_password")
            self.assertEqual(duplicated.cookies_json, acc.cookies_json)
            self.assertEqual(duplicated.proxy, "http://1.2.3.4:8080")
            self.assertIsNone(duplicated.profile_dir)
            self.assertIsNone(duplicated.ix_profile_id)
        finally:
            AccountStorage.delete_account("acc-original-123")
            if new_id:
                AccountStorage.delete_account(new_id)


if __name__ == "__main__":
    unittest.main()
