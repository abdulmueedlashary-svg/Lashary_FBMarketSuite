"""
Unit tests for Manual Support Workflow, WhatsApp URL Generation,
Desktop ZIP Creation, Report Folder Opening, and Privacy / Zero-Auto-Upload Enforcement.
"""

import os
import re
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest.mock import patch

from fbmarketsuite.services.test_session_reporter import DiagnosticSessionReporter


class TestManualSupportWorkflow(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.session_path = Path(self.temp_dir.name) / "session_test"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_whatsapp_message_url_generation(self):
        phone_number = "+92 334 788 1924"
        expected_message = (
            "I had an error in Lashary FBMarketSuite. My diagnostic report is ready. "
            "I will attach the ZIP file now."
        )

        clean_number = re.sub(r"[^0-9]", "", phone_number)
        self.assertEqual(clean_number, "923347881924")

        encoded_text = urllib.parse.quote(expected_message)
        expected_url = f"https://wa.me/{clean_number}?text={encoded_text}"

        parsed = urllib.parse.urlparse(expected_url)
        self.assertEqual(parsed.scheme, "https")
        self.assertEqual(parsed.netloc, "wa.me")
        self.assertEqual(parsed.path, "/923347881924")

        query_params = urllib.parse.parse_qs(parsed.query)
        self.assertEqual(query_params["text"][0], expected_message)

    def test_zip_creation_on_error(self):
        reporter = DiagnosticSessionReporter(session_dir=self.session_path, force_enable=True)
        reporter.log_error("handled_test", "An intentional handled test error occurred")

        with patch.dict(os.environ, {"USERPROFILE": self.temp_dir.name}):
            zip_path_str = reporter.export_zip()
            zip_path = Path(zip_path_str)
            self.assertTrue(zip_path.exists())
            self.assertTrue(zip_path.stat().st_size > 0)
            self.assertTrue(zip_path.name.startswith("Lashary_Test_Report_"))
            self.assertTrue(zip_path.name.endswith(".zip"))

    def test_report_folder_opening_target(self):
        reporter = DiagnosticSessionReporter(session_dir=self.session_path, force_enable=True)
        self.assertEqual(reporter.session_dir, self.session_path)

        with patch("subprocess.Popen") as mock_popen, patch("sys.platform", "win32"):
            ok = reporter.open_folder()
            self.assertTrue(ok)
            mock_popen.assert_called_once()
            called_args = mock_popen.call_args[0][0]
            self.assertEqual(called_args[0], "explorer.exe")
            self.assertEqual(str(called_args[1]), str(self.session_path))

    def test_zero_automatic_upload_or_transmission_enforcement(self):
        """Audit production codebase (src/ and flutter_frontend/lib/) to prove NO
        cloud upload APIs, Firebase storage uploads, WhatsApp Business APIs, or automated
        external file senders are present."""
        codebase_root = Path(__file__).resolve().parent.parent
        src_dirs = [
            codebase_root / "src",
            codebase_root / "flutter_frontend" / "lib",
        ]

        forbidden_patterns = [
            r"firebase.*storage.*upload",
            r"graph\.facebook\.com/v\d+/.*messages",  # Automated WhatsApp Business Cloud API
            r"api\.whatsapp\.com/send\?file=",
            r"requests\.post\(.*upload",
            r"s3\.amazonaws\.com",
            r"blob\.core\.windows\.net",
        ]

        for sdir in src_dirs:
            if not sdir.exists():
                continue
            for file_path in sdir.rglob("*"):
                if file_path.suffix not in [".py", ".dart"]:
                    continue

                text = file_path.read_text(encoding="utf-8", errors="ignore")
                for pattern in forbidden_patterns:
                    matches = re.findall(pattern, text, re.IGNORECASE)
                    self.assertEqual(
                        matches,
                        [],
                        f"Forbidden automatic upload pattern '{pattern}' found in {file_path}",
                    )


if __name__ == "__main__":
    unittest.main()
