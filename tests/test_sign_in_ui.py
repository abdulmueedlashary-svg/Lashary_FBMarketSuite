import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from fbmarketsuite.ui.auth.sign_in_page import SignInPage


class TestSignInUi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.page = SignInPage()
        self.page.show()
        self.app.processEvents()

    def tearDown(self):
        self.page.close()
        self.page.deleteLater()
        self.app.processEvents()

    def test_forgot_password_requires_email_and_then_emits(self):
        emitted = []
        self.page.forgot_password_requested.connect(emitted.append)

        QTest.mouseClick(self.page.forgot_btn, Qt.LeftButton)
        self.assertEqual(emitted, [])
        self.assertTrue(self.page.error_label.isVisible())

        self.page.email_input.setText("customer@example.com")
        QTest.mouseClick(self.page.forgot_btn, Qt.LeftButton)
        self.app.processEvents()
        self.assertEqual(emitted, ["customer@example.com"])
        self.assertFalse(self.page.forgot_btn.isEnabled())

    def test_success_feedback_uses_success_style(self):
        self.page.show_success("Password reset link sent.")
        self.assertEqual(self.page.error_label.objectName(), "SuccessMessageLabel")
        self.assertTrue(self.page.error_label.isVisible())


if __name__ == "__main__":
    unittest.main()
