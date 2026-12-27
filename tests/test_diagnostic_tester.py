"""
Unit tests for Diagnostic Test Session Reporter, Gating, PII Scrubbing, and Anonymization.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fbmarketsuite.services.test_session_reporter import (
    DiagnosticSessionReporter,
    _sanitize_details,
)
from fbmarketsuite.utils.sanitizer import redact_sensitive_text


class TestDiagnosticTesterHardening(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.session_path = Path(self.temp_dir.name) / "test_session"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_normal_mode_creates_no_report_folder_and_writes_no_files(self):
        with patch.dict(os.environ, {"LASHARY_DIAGNOSTIC_TESTER": "0", "USERPROFILE": self.temp_dir.name}, clear=False):
            if "LASHARY_DIAGNOSTIC_TESTER" in os.environ:
                del os.environ["LASHARY_DIAGNOSTIC_TESTER"]
            
            reporter = DiagnosticSessionReporter(session_dir=None, force_enable=False)
            self.assertFalse(reporter.enabled)
            self.assertIsNone(reporter.session_dir)

            desktop_reports = Path(self.temp_dir.name) / "Desktop" / "Lashary Test Reports"
            self.assertFalse(desktop_reports.exists())

            # Verify no-op methods do not throw
            reporter.record_event("test", "Action")
            reporter.log_frontend("Message")
            reporter.log_backend("Message")
            reporter.log_error("test", "Error")
            reporter.record_job("job1", "post", "Acc1", "Grp1")
            self.assertEqual(reporter.export_zip(), "")
            self.assertFalse(reporter.open_folder())
            self.assertEqual(reporter.get_metadata(), {"active": False, "enabled": False})

    def test_diagnostic_mode_creates_report_folder_and_files(self):
        reporter = DiagnosticSessionReporter(session_dir=self.session_path, force_enable=True)
        self.assertTrue(reporter.enabled)
        self.assertTrue(self.session_path.exists())
        self.assertTrue((self.session_path / "README_SEND_THIS_FOLDER.txt").exists())
        self.assertTrue((self.session_path / "system_info.json").exists())
        self.assertTrue((self.session_path / "session_summary.txt").exists())
        self.assertTrue((self.session_path / "timeline.jsonl").exists())
        self.assertTrue((self.session_path / "errors.json").exists())

    def test_system_info_contains_no_personal_paths(self):
        reporter = DiagnosticSessionReporter(session_dir=self.session_path, force_enable=True)
        sys_info = json.loads((self.session_path / "system_info.json").read_text(encoding="utf-8"))
        
        self.assertIn("user_data_storage_available", sys_info)
        self.assertTrue(sys_info["user_data_storage_available"])
        self.assertNotIn("user_data_dir", sys_info)
        self.assertNotIn("executable", sys_info)
        self.assertNotIn("session_dir", sys_info)

        # Check raw text contains no Windows user paths
        raw_text = (self.session_path / "system_info.json").read_text(encoding="utf-8")
        self.assertNotIn("C:\\\\Users\\\\", raw_text)
        self.assertNotIn("C:\\Users\\", raw_text)

    def test_email_redaction_everywhere(self):
        sample_texts = [
            "User email is tester.john@gmail.com and tried login",
            "Error from service user+tag123@subdomain.example.org: timed out",
            "Contact: lashary_user@facebook-market.pk",
        ]
        for text in sample_texts:
            redacted = redact_sensitive_text(text)
            self.assertNotIn("@gmail.com", redacted)
            self.assertNotIn("@subdomain.example.org", redacted)
            self.assertNotIn("@facebook-market.pk", redacted)
            self.assertIn("[REDACTED_EMAIL]", redacted)

    def test_absolute_windows_path_redaction(self):
        sample_paths = [
            r"C:\Users\error\Desktop\secret_file.txt",
            r"D:\Data\FacebookMarketplace\accounts.db",
            r"C:\Program Files\Lashary\data\app.so",
        ]
        for path in sample_paths:
            redacted = redact_sensitive_text(path, redact_paths=True)
            self.assertNotIn(r"C:\Users\error", redacted)
            self.assertNotIn(r"D:\Data", redacted)
            self.assertIn("[REDACTED_PATH]", redacted)

    def test_sensitive_credentials_redaction(self):
        raw_details = {
            "account_email": "user@example.com",
            "password": "SuperSecretPassword123!",
            "auth_token": "bearer-token-xyz",
            "cookies": [{"name": "c_user", "value": "10001234"}, {"name": "xs", "value": "secretxs"}],
            "otp_code": "123456",
            "client_secret": "my-secret-key",
            "safe_counter": 10,
        }
        sanitized = _sanitize_details(raw_details)
        self.assertEqual(sanitized["account_email"], "[REDACTED_EMAIL]")
        self.assertEqual(sanitized["password"], "[REDACTED]")
        self.assertEqual(sanitized["auth_token"], "[REDACTED]")
        self.assertEqual(sanitized["cookies"], "[REDACTED]")
        self.assertEqual(sanitized["otp_code"], "[REDACTED]")
        self.assertEqual(sanitized["client_secret"], "[REDACTED]")
        self.assertEqual(sanitized["safe_counter"], 10)

    def test_account_anonymization_and_correlation(self):
        reporter = DiagnosticSessionReporter(session_dir=self.session_path, force_enable=True)
        
        anon1 = reporter.anonymize_account("John Doe Personal FB")
        anon2 = reporter.anonymize_account("Jane Real Estate FB")
        anon1_again = reporter.anonymize_account("John Doe Personal FB")

        self.assertEqual(anon1, "Account #1")
        self.assertEqual(anon2, "Account #2")
        self.assertEqual(anon1_again, "Account #1")

        # Test job recording uses anonymous label
        reporter.record_job("job_999", "batch_publish", "John Doe Personal FB", "My Car Listings")
        timeline = (self.session_path / "timeline.jsonl").read_text(encoding="utf-8")
        self.assertIn("Account #1", timeline)
        self.assertNotIn("John Doe Personal FB", timeline)

    def test_safe_semantic_event_helpers(self):
        reporter = DiagnosticSessionReporter(session_dir=self.session_path, force_enable=True)
        reporter.log_auth_attempt(method="email_password")
        reporter.log_auth_result(success=True, category="signed_in")
        reporter.log_account_action("Save Account", "Secret User Account")
        reporter.log_listing_save("Winter Jackets", 15)
        reporter.log_dry_run(True, "All 5 checks passed.")
        reporter.log_navigation("Accounts")
        reporter.log_ipc_failure("/v1/test", 404, "not_found")
        reporter.log_uncaught_error("flutter_framework", "RenderFlex overflowed", stack_summary="lashary_app.dart:840")

        timeline = (self.session_path / "timeline.jsonl").read_text(encoding="utf-8")
        self.assertIn("Authentication Attempt Initiated", timeline)
        self.assertIn("Authentication Completed", timeline)
        self.assertIn("Account Action: Save Account", timeline)
        self.assertIn("Saved Listing Group", timeline)
        self.assertIn("Executed Dry Run Validation", timeline)
        self.assertIn("Navigated to Accounts", timeline)
        self.assertIn("IPC Request Failed", timeline)

        errors_data = json.loads((self.session_path / "errors.json").read_text(encoding="utf-8"))
        self.assertEqual(len(errors_data), 1)
        self.assertEqual(errors_data[0]["category"], "flutter_framework")

    def test_export_zip_sanitization(self):
        reporter = DiagnosticSessionReporter(session_dir=self.session_path, force_enable=True)
        with patch.dict(os.environ, {"USERPROFILE": self.temp_dir.name}):
            zip_path_str = reporter.export_zip()
            zip_path = Path(zip_path_str)
            self.assertTrue(zip_path.exists())
            self.assertTrue(zip_path.name.startswith("Lashary_Test_Report_"))
            self.assertTrue(zip_path.name.endswith(".zip"))


if __name__ == "__main__":
    unittest.main()
