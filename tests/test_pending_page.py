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

from fbmarketsuite.ui.entitlement.pending_page import PendingPage


class TestPendingPageInteractions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.page = PendingPage()
        self.page.resize(980, 680)
        self.page.show()
        self.app.processEvents()

    def tearDown(self):
        self.page.close()
        self.page.deleteLater()
        self.app.processEvents()

    def test_select_plan_updates_visible_selected_state(self):
        self.assertGreaterEqual(len(self.page.plan_cards), 2)
        target = self.page.plan_cards[1]
        emitted = []
        self.page.plan_selection_requested.connect(lambda *args: emitted.append(args))

        QTest.mouseClick(target.select_btn, Qt.LeftButton)
        self.app.processEvents()

        self.assertEqual(self.page.selected_plan_id, target.plan.id)
        self.assertEqual(
            emitted,
            [(target.plan.id, target.plan.name, target.plan.seats, "monthly")],
        )
        self.assertEqual(target.select_btn.text(), "Selected ✓")
        self.assertIn(target.plan.name, self.page.selection_label.text())
        for card in self.page.plan_cards:
            if card is not target:
                self.assertEqual(card.select_btn.text(), "Select Plan")

    def test_refresh_button_emits_and_feedback_is_visible(self):
        emitted = []
        self.page.refresh_status_requested.connect(lambda: emitted.append(True))

        QTest.mouseClick(self.page.refresh_btn, Qt.LeftButton)
        self.app.processEvents()
        self.assertEqual(emitted, [True])

        QTest.mouseClick(self.page.top_refresh_btn, Qt.LeftButton)
        self.app.processEvents()
        self.assertEqual(emitted, [True, True])

        self.page.set_refresh_loading(True)
        self.assertFalse(self.page.refresh_btn.isEnabled())
        self.assertEqual(self.page.refresh_btn.text(), "Checking Firebase...")

        self.page.set_refresh_loading(False)
        self.page.show_refresh_message("Firebase checked successfully.")
        self.assertTrue(self.page.refresh_btn.isEnabled())
        self.assertTrue(self.page.refresh_status_label.isVisible())
        self.assertIn("Firebase checked", self.page.refresh_status_label.text())

    def test_payment_badge_is_clean_and_professional(self):
        self.assertEqual(self.page.coming_soon_badge.text(), "Online payments — Coming soon")
        self.assertNotIn("v1.0", self.page.coming_soon_badge.text())
        self.assertNotIn("manual activation", self.page.coming_soon_badge.text().lower())
        self.assertIsNotNone(self.page.whatsapp_btn1)
        self.assertIsNotNone(self.page.whatsapp_btn2)


if __name__ == "__main__":
    unittest.main()
