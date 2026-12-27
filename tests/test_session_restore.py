import os
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from PySide6.QtCore import Qt, QThreadPool
from PySide6.QtWidgets import QApplication, QLabel

from fbmarketsuite.auth.auth_service import AuthService
from fbmarketsuite.firebase.firebase_config import FirebaseConfig
from fbmarketsuite.firebase.token_manager import TokenManager
from fbmarketsuite.ui.auth.session_restore_page import SessionRestorePage
from fbmarketsuite.ui.shell.app_router import AppRouter


class TestSessionRestoreStartup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_saved_session_uses_restore_page_instead_of_sign_in_flash(self):
        config = FirebaseConfig(
            app_env="PRODUCTION",
            api_key="test-key",
            project_id="test-project",
            auth_domain="test.firebaseapp.com",
            google_oauth_client_id="",
        )
        service = AuthService(config)

        def delayed_unverified_lookup():
            time.sleep(0.12)
            return True, False, "Status checked."

        service.check_email_verification_status = delayed_unverified_lookup
        session = {
            "uid": "uid-1",
            "email": "customer@example.com",
            "id_token": "safe-test-token",
            "refresh_token": "safe-refresh-token",
        }

        with patch.object(TokenManager, "get_session", return_value=session):
            router = AppRouter(service)
            self.assertIsInstance(router.stack.currentWidget(), SessionRestorePage)

            QThreadPool.globalInstance().waitForDone(1000)
            self.app.processEvents()
            self.assertIs(router.stack.currentWidget(), router.verification_page)
            router.close()

    def test_saved_session_welcome_is_presented_in_front(self):
        config = FirebaseConfig(
            app_env="PRODUCTION",
            api_key="test-key",
            project_id="test-project",
            auth_domain="test.firebaseapp.com",
            google_oauth_client_id="",
        )
        service = AuthService(config)
        session = {
            "uid": "uid-foreground",
            "email": "customer@example.com",
            "id_token": "safe-test-token",
            "refresh_token": "safe-refresh-token",
        }

        with (
            patch.object(TokenManager, "get_session", return_value=session),
            patch.object(AppRouter, "_run_network_task", return_value=None),
        ):
            router = AppRouter(service)
            self.app.processEvents()

            self.assertIsInstance(router.stack.currentWidget(), SessionRestorePage)
            self.assertTrue(router.isVisible())
            self.assertEqual(router.windowOpacity(), 1.0)
            self.assertTrue(router.windowFlags() & Qt.WindowStaysOnTopHint)
            router.close()

    def test_no_saved_session_opens_sign_in_immediately(self):
        config = FirebaseConfig(
            app_env="DEVELOPMENT",
            api_key="mock-key",
            project_id="test-project",
            auth_domain="test.firebaseapp.com",
            google_oauth_client_id="",
        )
        with patch.object(TokenManager, "get_session", return_value={}):
            router = AppRouter(AuthService(config))
            self.assertIs(router.stack.currentWidget(), router.sign_in_page)
            router.close()

    def test_restore_card_text_is_wrapped_and_not_clipped(self):
        page = SessionRestorePage()
        page.resize(923, 603)
        page.show()
        self.app.processEvents()

        labels = page.findChildren(QLabel)
        title = next(label for label in labels if label.objectName() == "HeaderLabel")
        self.assertTrue(title.wordWrap())
        self.assertGreaterEqual(title.height(), title.sizeHint().height())
        self.assertFalse(title.text().endswith("…"))
        page.close()


if __name__ == "__main__":
    unittest.main()
