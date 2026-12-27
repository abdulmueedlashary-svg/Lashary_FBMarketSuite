import sys
import unittest
from pathlib import Path

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from fbmarketsuite.ui.themes.theme_manager import ThemeManager
from PySide6.QtGui import QImage


class TestThemeControls(unittest.TestCase):
    def test_dark_theme_has_visible_radio_and_checkbox_states(self):
        qss = ThemeManager.get_dark_qss()
        self.assertIn("QRadioButton::indicator:checked", qss)
        self.assertIn("border: 5px solid #60A5FA", qss)
        self.assertIn("QCheckBox::indicator:checked", qss)
        self.assertIn("background-color: #3B82F6", qss)
        self.assertIn('__CHECKMARK__', qss)

    def test_light_theme_has_explicit_control_states(self):
        qss = ThemeManager.get_light_qss()
        self.assertIn("QRadioButton::indicator:checked", qss)
        self.assertIn("border: 5px solid #2563EB", qss)
        self.assertIn("QCheckBox::indicator:checked", qss)
        self.assertIn('__CHECKMARK__', qss)

    def test_selectors_use_modern_chevron_and_rounded_popup(self):
        for qss in (ThemeManager.get_light_qss(), ThemeManager.get_dark_qss()):
            self.assertIn("QComboBox::down-arrow", qss)
            self.assertIn("QComboBox QAbstractItemView", qss)
            self.assertIn("QSpinBox::up-arrow", qss)
            self.assertIn("QSpinBox::down-arrow", qss)
            self.assertIn("border-radius: 10px", qss)
            self.assertIn("QScrollBar:horizontal", qss)

    def test_aurora_theme_keeps_lightweight_glass_overrides(self):
        qss = ThemeManager.get_aurora_qss()
        self.assertIn("QWidget#MainShell", qss)
        self.assertIn("qlineargradient", qss)

    def test_color_grades_are_distinct_and_keep_rounded_controls(self):
        normal = ThemeManager.get_color_grade_qss("NORMAL", True)
        high = ThemeManager.get_color_grade_qss("HIGH", True)
        neon = ThemeManager.get_color_grade_qss("NEON", True)
        self.assertNotEqual(normal, high)
        self.assertNotEqual(high, neon)
        self.assertIn("#00C8FF", neon)
        self.assertIn("border-radius: 18px", normal)

    def test_current_logo_has_transparent_rounded_corners(self):
        icon = QImage(str(src_path / "fbmarketsuite" / "assets" / "app_icon_final.png"))
        self.assertFalse(icon.isNull())
        self.assertTrue(icon.hasAlphaChannel())
        for x, y in ((0, 0), (icon.width() - 1, 0), (0, icon.height() - 1), (icon.width() - 1, icon.height() - 1)):
            self.assertEqual(icon.pixelColor(x, y).alpha(), 0)


if __name__ == "__main__":
    unittest.main()
