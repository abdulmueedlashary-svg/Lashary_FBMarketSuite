"""
Theme Manager for Windows 11 Fluent System/Light/Dark Appearance
"""

from enum import Enum
from pathlib import Path
from typing import Optional
from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication
from fbmarketsuite.storage.settings_storage import SettingsStorage


class ThemeMode(Enum):
    SYSTEM = "SYSTEM"
    LIGHT = "LIGHT"
    DARK = "DARK"
    AURORA = "AURORA"


class ThemeManager(QObject):
    """
    Manages dynamic application stylesheet switching and Windows theme integration.
    Ensures labels and text widgets have transparent backgrounds without rectangular blocks.
    """
    theme_changed = Signal(str)
    _instance: Optional["ThemeManager"] = None

    def __init__(self):
        super().__init__()
        self.current_mode = ThemeMode.SYSTEM
        self.current_color_grade = "NORMAL"

    @classmethod
    def get_instance(cls) -> "ThemeManager":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def init_theme(self, app: QApplication) -> None:
        """Initializes application theme from saved user settings."""
        settings = SettingsStorage.load_settings()
        self.current_color_grade = str(settings.get("color_grade", "NORMAL")).upper()
        if self.current_color_grade not in {"NORMAL", "HIGH", "NEON"}:
            self.current_color_grade = "NORMAL"
        mode_str = settings.get("theme", "SYSTEM").upper()
        try:
            self.current_mode = ThemeMode(mode_str)
        except ValueError:
            self.current_mode = ThemeMode.SYSTEM
            
        self.apply_theme(app, self.current_mode)

    def set_mode(self, app: QApplication, mode: ThemeMode) -> None:
        """Sets active theme mode and saves selection to settings."""
        self.current_mode = mode
        SettingsStorage.save_settings({"theme": mode.value})
        self.apply_theme(app, mode)

    def set_color_grade(self, app: QApplication, grade: str) -> None:
        """Sets accent saturation independently from light/dark appearance."""
        normalized = str(grade).upper()
        if normalized not in {"NORMAL", "HIGH", "NEON"}:
            normalized = "NORMAL"
        self.current_color_grade = normalized
        SettingsStorage.save_settings({"color_grade": normalized})
        self.apply_theme(app, self.current_mode)

    def is_dark_active(self, app: QApplication) -> bool:
        """Determines if dark mode is currently active (including System mode check)."""
        if self.current_mode in (ThemeMode.DARK, ThemeMode.AURORA):
            return True
        elif self.current_mode == ThemeMode.LIGHT:
            return False
        
        bg_color = app.palette().color(QPalette.Window)
        return bg_color.lightness() < 128

    def apply_theme(self, app: QApplication, mode: ThemeMode) -> None:
        """Applies stylesheet and palette to QApplication instance."""
        self.current_mode = mode
        if mode in (ThemeMode.DARK, ThemeMode.AURORA):
            is_dark = True
        elif mode == ThemeMode.LIGHT:
            is_dark = False
        else:
            is_dark = app.palette().color(QPalette.Window).lightness() < 128
        if mode == ThemeMode.AURORA:
            qss = self.get_aurora_qss()
        else:
            qss = self.get_dark_qss() if is_dark else self.get_light_qss()
        qss += self.get_2026_surface_qss(is_dark, mode == ThemeMode.AURORA)
        qss += self.get_liquid_glass_qss(is_dark)
        qss += self.get_color_grade_qss(self.current_color_grade, is_dark)
        assets = Path(__file__).resolve().parents[2] / "assets"
        chevron = (assets / "chevron_down.svg").as_posix()
        chevron_up = (assets / "chevron_up.svg").as_posix()
        checkmark = (assets / "checkmark_white.svg").as_posix()
        qss = (
            qss.replace("__CHEVRON__", chevron)
            .replace("__CHEVRON_UP__", chevron_up)
            .replace("__CHECKMARK__", checkmark)
        )
        app.setStyleSheet(qss)
        self.theme_changed.emit(mode.value if mode == ThemeMode.AURORA else ("DARK" if is_dark else "LIGHT"))

    @staticmethod
    def get_liquid_glass_qss(is_dark: bool) -> str:
        """GPU-safe glass styling using translucent gradients and crisp edges.

        Native backdrop blur is deliberately avoided because it causes blank or
        stale Qt child widgets on some Windows graphics drivers.
        """
        if is_dark:
            return """
            QDialog, QMessageBox {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0B1527, stop:0.52 #111D33, stop:1 #171A38);
            }
            QMenu {
                background-color: #172338;
                border: 1px solid rgba(125, 211, 252, 92);
                border-radius: 12px;
                padding: 6px;
            }
            QMenu::item { border-radius: 8px; padding: 8px 24px 8px 12px; }
            QMenu::item:selected { background-color: rgba(59, 130, 246, 92); }
            QTabWidget::pane, QScrollArea#SupportMessageArea {
                background-color: rgba(15, 29, 49, 205);
                border: 1px solid rgba(125, 211, 252, 54);
                border-radius: 16px;
            }
            QToolButton#AccountActionsButton {
                color: #EAF3FF;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(48, 66, 91, 245), stop:1 rgba(24, 37, 57, 245));
                border: 1px solid #46617F;
                border-radius: 10px;
                padding: 7px 10px;
                font-weight: 650;
            }
            QToolButton#AccountActionsButton:hover { border-color: #60A5FA; background-color: #294564; }
            QToolButton#AccountActionsButton::menu-indicator { image: none; width: 0px; }
            """
        return """
        QDialog, QMessageBox {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #FBFDFF, stop:0.56 #F2F7FF, stop:1 #EEF0FF);
        }
        QMenu {
            background-color: #FAFCFF;
            border: 1px solid rgba(37, 99, 235, 55);
            border-radius: 12px;
            padding: 6px;
        }
        QMenu::item { border-radius: 8px; padding: 8px 24px 8px 12px; }
        QMenu::item:selected { background-color: rgba(59, 130, 246, 40); }
        QTabWidget::pane, QScrollArea#SupportMessageArea {
            background-color: rgba(255, 255, 255, 220);
            border: 1px solid rgba(37, 99, 235, 38);
            border-radius: 16px;
        }
        QToolButton#AccountActionsButton {
            color: #1E293B;
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #FFFFFF, stop:1 #EAF1FB);
            border: 1px solid #C7D5E8;
            border-radius: 10px;
            padding: 7px 10px;
            font-weight: 650;
        }
        QToolButton#AccountActionsButton:hover { border-color: #3B82F6; background-color: #E3EEFF; }
        QToolButton#AccountActionsButton::menu-indicator { image: none; width: 0px; }
        """

    @staticmethod
    def get_color_grade_qss(grade: str, is_dark: bool) -> str:
        """Returns one of three lightweight color grades; no GPU effects are used."""
        shared = """
        QPushButton { border-radius: 12px; }
        QPushButton#PrimaryButton, QPushButton#SecondaryButton,
        QPushButton#DangerButton, QPushButton#WhatsAppButton {
            border-radius: 12px;
        }
        QFrame#CardFrame, QFrame#ControlCard, QFrame#InfoPanel {
            border-radius: 18px;
        }
        QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit,
        QTextEdit, QPlainTextEdit { border-radius: 12px; }
        QComboBox QAbstractItemView { border-radius: 12px; padding: 7px; }
        QLabel#GuideScreenshot {
            background-color: rgba(6, 14, 29, 180);
            border: 1px solid rgba(96, 165, 250, 125);
            border-radius: 18px;
            padding: 7px;
        }
        QSplitter::handle {
            background: transparent;
            border-radius: 5px;
        }
        QSplitter::handle:hover { background-color: rgba(96, 165, 250, 65); }
        QPushButton#ChatFab {
            color: #FFFFFF;
            font-weight: 800;
            border: 1px solid rgba(147, 197, 253, 180);
            border-radius: 22px;
            padding: 8px 16px;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #0EA5E9, stop:0.5 #3B82F6, stop:1 #7C3AED);
        }
        QPushButton#ChatFab:hover {
            border-color: #E0F2FE;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #22D3EE, stop:0.5 #4F8DFF, stop:1 #9333EA);
        }
        QPushButton#SocialActionButton {
            min-width: 112px;
            padding: 10px 14px;
            border-radius: 13px;
            font-weight: 700;
        }
        QLabel#SupportAvatar {
            color: #FFFFFF;
            font-size: 19px;
            font-weight: 900;
            border: 1px solid rgba(186, 230, 253, 180);
            border-radius: 23px;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #0EA5E9, stop:1 #7C3AED);
        }
        QFrame#SupportBubbleCustomer, QFrame#SupportBubbleTeam {
            border-radius: 16px;
            padding: 2px;
        }
        QFrame#SupportBubbleCustomer {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 rgba(37, 99, 235, 235), stop:1 rgba(109, 40, 217, 230));
            border: 1px solid rgba(147, 197, 253, 150);
        }
        QFrame#SupportBubbleCustomer QLabel { color: #FFFFFF; }
        """
        if is_dark:
            shared += """
            QFrame#SupportContactCard, QFrame#SupportBubbleTeam {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(31, 48, 72, 242), stop:1 rgba(43, 35, 76, 236));
                border: 1px solid rgba(125, 211, 252, 95);
                border-radius: 18px;
            }
            QScrollArea#SupportMessageArea {
                background-color: rgba(8, 18, 35, 140);
                border: 1px solid rgba(96, 165, 250, 70);
                border-radius: 18px;
            }
            QPushButton#SocialActionButton {
                color: #EAF4FF;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(43, 60, 84, 245), stop:1 rgba(23, 34, 54, 245));
                border: 1px solid rgba(96, 165, 250, 100);
            }
            QPushButton#SocialActionButton:hover { border-color: #7DD3FC; }
            """
        else:
            shared += """
            QFrame#SupportContactCard, QFrame#SupportBubbleTeam {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(255, 255, 255, 250), stop:1 rgba(238, 244, 255, 245));
                border: 1px solid rgba(96, 165, 250, 95);
                border-radius: 18px;
            }
            QScrollArea#SupportMessageArea {
                background-color: rgba(238, 246, 255, 190);
                border: 1px solid rgba(59, 130, 246, 65);
                border-radius: 18px;
            }
            QPushButton#SocialActionButton {
                color: #1E293B;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #FFFFFF, stop:1 #EAF2FF);
                border: 1px solid #C7D8EE;
            }
            QPushButton#SocialActionButton:hover { border-color: #3B82F6; }
            """
        if grade == "NEON":
            return shared + """
            QPushButton#PrimaryButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #00C8FF, stop:0.5 #4263FF, stop:1 #C026FF);
                border: 1px solid #75E8FF;
            }
            QPushButton#PrimaryButton:hover { border-color: #F0ABFC; }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #22D3EE, stop:1 #D946EF);
            }
            QListWidget#NavigationList::item:selected {
                border: 1px solid #67E8F9;
            }
            QLabel#GuideStepBadge, QLabel#GuideFlow { color: #22D3EE; }
            """
        if grade == "HIGH":
            return shared + """
            QPushButton#PrimaryButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0575FF, stop:0.55 #315CF5, stop:1 #8B3DFF);
                border-color: #4DA3FF;
            }
            QProgressBar::chunk { background-color: #2878FF; }
            QListWidget#NavigationList::item:selected { border: 1px solid #4DA3FF; }
            """
        return shared

    @staticmethod
    def get_2026_surface_qss(is_dark: bool, is_aurora: bool = False) -> str:
        """Adds restrained depth, contrast, and Fluent-style interaction states."""
        if not is_dark:
            return """
            QWidget#MainShell {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #F8FBFF, stop:0.55 #F1F6FF, stop:1 #E8F0FF);
            }
            QFrame#Sidebar, QFrame#WorkspaceTopBar {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #FFFFFF, stop:1 #F2F7FF);
                border-color: #D6E3F5;
            }
            QFrame#CardFrame, QFrame#ControlCard, QFrame#InfoPanel {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #FFFFFF, stop:0.72 #F8FBFF, stop:1 #EEF4FF);
                border: 1px solid #D5E2F3;
                border-radius: 17px;
            }
            QLabel#HeaderLabel, QLabel#StrongLabel, QLabel#SidebarBrand,
            QLabel#SectionLabel, QLabel#CardTitleLabel {
                color: #0F172A;
                background: transparent;
            }
            QLabel#SubHeaderLabel, QLabel#CardDescriptionLabel {
                color: #334155;
                background: transparent;
            }
            QLabel#MutedLabel, QLabel#CardMetaLabel {
                color: #64748B;
                background: transparent;
            }
            QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox,
            QDoubleSpinBox, QDateEdit {
                background-color: #FFFFFF;
                color: #111827;
                border: 1px solid #C8D7EB;
                border-radius: 11px;
                selection-background-color: #2563EB;
            }
            QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
            QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
                border: 2px solid #3B82F6;
                background-color: #FFFFFF;
            }
            QPushButton#PrimaryButton {
                color: #FFFFFF;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1677FF, stop:0.55 #356DFF, stop:1 #7457F5);
                border: 1px solid #2563EB;
                border-radius: 11px;
                font-weight: 700;
            }
            QPushButton#PrimaryButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0F86FF, stop:0.55 #447BFF, stop:1 #855FF8);
                border-color: #60A5FA;
            }
            QPushButton#PrimaryButton:pressed { background-color: #1D4ED8; }
            QPushButton#SecondaryButton, QPushButton#IconButton,
            QPushButton#SocialIconButton {
                color: #1E293B;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #FFFFFF, stop:1 #EAF1FB);
                border: 1px solid #C7D5E8;
                border-radius: 10px;
            }
            QPushButton#SecondaryButton:hover, QPushButton#IconButton:hover,
            QPushButton#SocialIconButton:hover {
                background-color: #E3EEFF;
                border-color: #60A5FA;
            }
            QDialogButtonBox QPushButton, QMessageBox QPushButton {
                color: #1E293B;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #EAF1FB);
                border: 1px solid #C7D5E8;
                border-radius: 10px;
                padding: 8px 18px;
                font-weight: 600;
                min-width: 75px;
                min-height: 20px;
            }
            QDialogButtonBox QPushButton:hover, QMessageBox QPushButton:hover {
                color: #0F172A;
                background-color: #E3EEFF;
                border-color: #60A5FA;
            }
            QListWidget#NavigationList::item:selected {
                color: #0F3D86;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #DBEAFF, stop:1 #EDF3FF);
                border: 1px solid #BBD4FB;
                border-radius: 11px;
            }
            QToolTip {
                color: #0F172A;
                background-color: #FFFFFF;
                border: 1px solid #BCD0EA;
                border-radius: 7px;
                padding: 6px 8px;
            }
            QFrame#BanRiskBanner {
                background-color: #FFF1F2;
                border: 1px solid #FDA4AF;
                border-radius: 12px;
            }
            QLabel#BanRiskText {
                color: #9F1239;
                background: transparent;
                font-weight: 700;
            }
            """

        qss = """
        QFrame#CardFrame, QFrame#ControlCard, QFrame#InfoPanel {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #202C3E, stop:0.65 #1B2738, stop:1 #152135);
            border: 1px solid #344B69;
            border-radius: 17px;
        }
        QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox,
        QDoubleSpinBox, QDateEdit {
            background-color: #172235;
            color: #F8FAFC;
            border: 1px solid #405673;
            border-radius: 11px;
            selection-background-color: #3B82F6;
        }
        QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
        QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
            border: 2px solid #60A5FA;
            background-color: #111D30;
        }
        QPushButton#PrimaryButton {
            color: #FFFFFF;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #147DFF, stop:0.52 #3B70F7, stop:1 #8057F2);
            border: 1px solid #5B8CFF;
            border-radius: 11px;
            font-weight: 700;
        }
        QPushButton#PrimaryButton:hover {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #1D8CFF, stop:0.52 #4A80FF, stop:1 #9267FF);
            border-color: #93C5FD;
        }
        QPushButton#SecondaryButton, QPushButton#IconButton,
        QPushButton#SocialIconButton {
            color: #E5EEF9;
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #27364A, stop:1 #182437);
            border: 1px solid #405674;
            border-radius: 10px;
        }
        QPushButton#SecondaryButton:hover, QPushButton#IconButton:hover,
        QPushButton#SocialIconButton:hover {
            background-color: #2A4160;
            border-color: #60A5FA;
        }
        QDialogButtonBox QPushButton, QMessageBox QPushButton {
            color: #E5EEF9;
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #27364A, stop:1 #182437);
            border: 1px solid #405674;
            border-radius: 9px;
            padding: 7px 16px;
            font-weight: 600;
            min-width: 80px;
            min-height: 34px;
        }
        QDialogButtonBox QPushButton:hover, QMessageBox QPushButton:hover {
            color: #FFFFFF;
            background-color: #2A4160;
            border-color: #60A5FA;
        }
        QDialogButtonBox QPushButton:pressed, QMessageBox QPushButton:pressed {
            color: #FFFFFF;
            background-color: #162438;
            border-color: #3B82F6;
        }
        QLabel#HeaderLabel, QLabel#StrongLabel, QLabel#SidebarBrand,
        QLabel#SectionLabel, QLabel#CardTitleLabel, QLabel#FieldLabel, QFormLayout QLabel {
            color: #F8FAFC;
            background: transparent;
            font-weight: 600;
        }
        QLabel#SubHeaderLabel, QLabel#CardDescriptionLabel { color: #C7D5E8; }
        QLabel#MutedLabel, QLabel#CardMetaLabel { color: #91A4BE; }
        QListWidget#NavigationList::item:selected {
            color: #FFFFFF;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #1E4F8E, stop:1 #3B347A);
            border: 1px solid #4E79B7;
            border-radius: 11px;
        }
        QToolTip {
            color: #F8FAFC;
            background-color: #172235;
            border: 1px solid #4A6282;
            border-radius: 7px;
            padding: 6px 8px;
        }
        QFrame#BanRiskBanner {
            background-color: #3A1823;
            border: 1px solid #BE405C;
            border-radius: 12px;
        }
        QLabel#BanRiskText {
            color: #FECDD3;
            background: transparent;
            font-weight: 700;
        }
        """
        if is_aurora:
            qss += """
            QFrame#Sidebar, QFrame#WorkspaceTopBar {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(8, 21, 40, 238), stop:1 rgba(24, 26, 67, 232));
                border-color: rgba(110, 171, 255, 92);
            }
            QFrame#CardFrame, QFrame#ControlCard, QFrame#InfoPanel {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(31, 48, 72, 238), stop:0.62 rgba(25, 36, 62, 236),
                    stop:1 rgba(46, 32, 80, 232));
                border-color: rgba(125, 211, 252, 90);
            }
            """
        return qss

    @staticmethod
    def get_aurora_qss() -> str:
        """Lightweight glass-inspired appearance without OS blur dependencies."""
        return ThemeManager.get_dark_qss() + """
        QWidget#MainShell {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #07111F, stop:0.52 #0B1830, stop:1 #172554);
        }
        QFrame#Sidebar, QFrame#WorkspaceTopBar {
            background-color: rgba(10, 20, 39, 225);
            border-color: rgba(96, 165, 250, 75);
        }
        QFrame#CardFrame, QFrame#ControlCard, QFrame#InfoPanel {
            background-color: rgba(30, 41, 59, 218);
            border: 1px solid rgba(125, 211, 252, 76);
            border-radius: 14px;
        }
        QPushButton#PrimaryButton {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #2563EB, stop:1 #7C3AED);
            border-radius: 11px;
        }
        """

    @staticmethod
    def get_light_qss() -> str:
        """Returns Fluent Light Mode QSS stylesheet."""
        return """
        QWidget {
            background-color: #F9FAFB;
            color: #111827;
            font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
            font-size: 13px;
        }
        QLabel {
            background: transparent;
            background-color: transparent;
            border: none;
        }
        QLabel#FieldLabel {
            font-size: 12px;
            font-weight: 600;
            color: #374151;
            background: transparent;
        }
        QLabel#MutedLabel {
            font-size: 11px;
            color: #6B7280;
            background: transparent;
        }
        QCheckBox {
            background: transparent;
            spacing: 7px;
            color: #4B5563;
        }
        QCheckBox::indicator {
            width: 16px;
            height: 16px;
            border: 2px solid #9CA3AF;
            border-radius: 4px;
            background-color: #FFFFFF;
        }
        QCheckBox::indicator:checked {
            border-color: #2563EB;
            background-color: #2563EB;
            image: url("__CHECKMARK__");
        }
        QRadioButton {
            background: transparent;
            color: #374151;
            spacing: 8px;
            padding: 3px 2px;
        }
        QRadioButton::indicator {
            width: 16px;
            height: 16px;
            border: 2px solid #9CA3AF;
            border-radius: 9px;
            background-color: #FFFFFF;
        }
        QRadioButton::indicator:checked {
            border: 5px solid #2563EB;
            background-color: #FFFFFF;
        }
        QRadioButton:hover {
            color: #1D4ED8;
        }
        QLabel#SectionLabel {
            color: #111827;
            font-size: 14px;
            font-weight: 700;
        }
        QLabel#InfoPill {
            color: #1F2937;
            background-color: #F3F4F6;
            border: 1px solid #D1D5DB;
            border-radius: 5px;
            padding: 4px 9px;
            font-size: 12px;
            font-weight: 600;
        }
        QLabel#WarningBadge {
            color: #92400E;
            background-color: #FEF3C7;
            border: 1px solid #FCD34D;
            border-radius: 5px;
            padding: 4px 9px;
            font-size: 12px;
            font-weight: 600;
        }
        QLabel#AppTitleLabel {
            color: #2563EB;
            font-size: 20px;
            font-weight: 800;
        }
        QLabel#CardTitleLabel {
            color: #2563EB;
            font-size: 18px;
            font-weight: 700;
        }
        QLabel#CardMetaLabel {
            color: #6B7280;
            font-size: 12px;
            font-weight: 600;
        }
        QLabel#PriceLabel {
            color: #111827;
            font-size: 20px;
            font-weight: 800;
        }
        QLabel#SuccessLabel {
            color: #047857;
            font-size: 11px;
            font-weight: 600;
        }
        QLabel#CardDescriptionLabel {
            color: #4B5563;
            font-size: 12px;
        }
        QLabel#StatValueLabel {
            color: #111827;
            font-size: 16px;
            font-weight: 800;
        }
        QLabel#DeviceIdLabel {
            color: #2563EB;
            font-size: 15px;
            font-weight: 800;
        }
        QLabel#StrongLabel {
            color: #111827;
            font-weight: 700;
        }
        QFrame#InfoPanel {
            background-color: #F3F4F6;
            border: 1px solid #D1D5DB;
            border-radius: 6px;
            padding: 12px;
        }
        QScrollArea, QScrollArea > QWidget > QWidget {
            background: transparent;
            border: none;
        }
        QScrollBar:vertical {
            background: transparent;
            width: 10px;
            margin: 2px 0;
        }
        QScrollBar::handle:vertical {
            background-color: #C7CDD6;
            border-radius: 5px;
            min-height: 32px;
        }
        QScrollBar::handle:vertical:hover {
            background-color: #9CA3AF;
        }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
            background: transparent;
            border: none;
            height: 0;
        }
        QScrollBar:horizontal {
            background: transparent;
            height: 10px;
            margin: 0 2px 2px 2px;
        }
        QScrollBar::handle:horizontal {
            background-color: #C7CDD6;
            border-radius: 5px;
            min-width: 32px;
        }
        QScrollBar::handle:horizontal:hover { background-color: #9CA3AF; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
        QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
            background: transparent;
            border: none;
            width: 0;
        }
        QProgressBar {
            background-color: #E5E7EB;
            border: none;
            border-radius: 3px;
        }
        QProgressBar::chunk {
            background-color: #2563EB;
            border-radius: 3px;
        }
        QFrame#CardFrame {
            background-color: #FFFFFF;
            border: 1px solid #E5E7EB;
            border-radius: 14px;
        }
        QFrame#CardFrame[selected="true"] {
            border: 2px solid #2563EB;
        }
        QFrame#CardFrame[analytics="true"] {
            background-color: #FFFFFF;
            border: 1px solid #DBEAFE;
        }
        QLabel#AnalyticsValue {
            color: #1D4ED8;
            font-size: 28px;
            font-weight: 800;
        }
        QLabel#GuideStepBadge {
            color: #1D4ED8;
            background-color: #DBEAFE;
            border-radius: 10px;
            padding: 6px 12px;
            font-size: 11px;
            font-weight: 800;
        }
        QLabel#GuideVisual {
            color: #FFFFFF;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2563EB, stop:1 #7C3AED);
            border-radius: 24px;
            font-size: 58px;
            font-weight: 900;
        }
        QLabel#GuideTitle { color: #111827; font-size: 24px; font-weight: 800; }
        QLabel#GuideBody { color: #4B5563; font-size: 15px; }
        QLabel#GuideFlow {
            color: #1D4ED8;
            background-color: #EFF6FF;
            border: 1px solid #BFDBFE;
            border-radius: 10px;
            padding: 12px;
            font-weight: 700;
        }
        QLabel#RunnerStatus {
            color: #1E40AF;
            background-color: #EFF6FF;
            border: 1px solid #BFDBFE;
            border-radius: 9px;
            padding: 7px 10px;
            font-size: 11px;
            font-weight: 700;
        }
        QLineEdit, QTextEdit, QComboBox, QSpinBox {
            background-color: #FFFFFF;
            border: 1px solid #D1D5DB;
            border-radius: 10px;
            padding: 8px 12px;
            color: #111827;
            selection-background-color: #2563EB;
        }
        QLineEdit:focus, QTextEdit:focus, QComboBox:focus {
            border: 2px solid #2563EB;
        }
        QComboBox { padding-right: 38px; }
        QComboBox::drop-down {
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 34px;
            border: none;
            background: transparent;
        }
        QComboBox::down-arrow { image: url(__CHEVRON__); width: 14px; height: 9px; }
        QSpinBox { padding-right: 38px; }
        QSpinBox::up-button, QSpinBox::down-button {
            subcontrol-origin: border;
            width: 32px;
            border: none;
            border-left: 1px solid #E5E7EB;
            background-color: transparent;
        }
        QSpinBox::up-button { subcontrol-position: top right; border-top-right-radius: 9px; }
        QSpinBox::down-button { subcontrol-position: bottom right; border-bottom-right-radius: 9px; }
        QSpinBox::up-button:hover, QSpinBox::down-button:hover { background-color: #EFF6FF; }
        QSpinBox::up-arrow { image: url(__CHEVRON_UP__); width: 12px; height: 8px; }
        QSpinBox::down-arrow { image: url(__CHEVRON__); width: 12px; height: 8px; }
        QComboBox QAbstractItemView {
            background-color: #FFFFFF;
            color: #111827;
            border: 1px solid #D1D5DB;
            border-radius: 10px;
            padding: 6px;
            outline: none;
            selection-background-color: #DBEAFE;
            selection-color: #1D4ED8;
        }
        QPushButton#PrimaryButton {
            background-color: #2563EB;
            color: #FFFFFF;
            font-weight: 600;
            border: none;
            border-radius: 10px;
            padding: 10px 20px;
        }
        QPushButton#PrimaryButton:hover {
            background-color: #1D4ED8;
        }
        QPushButton#PrimaryButton:pressed {
            background-color: #1E40AF;
        }
        QPushButton#PrimaryButton:disabled {
            background-color: #9CA3AF;
            color: #E5E7EB;
        }
        QPushButton#SecondaryButton {
            background-color: #FFFFFF;
            color: #374151;
            border: 1px solid #D1D5DB;
            border-radius: 10px;
            padding: 9px 18px;
            font-weight: 500;
        }
        QPushButton#SecondaryButton:hover {
            background-color: #F3F4F6;
            border-color: #9CA3AF;
        }
        QPushButton#LinkButton {
            background: transparent;
            background-color: transparent;
            color: #2563EB;
            border: none;
            padding: 3px 2px;
            font-size: 12px;
            font-weight: 600;
        }
        QPushButton#LinkButton:hover {
            color: #1D4ED8;
            text-decoration: underline;
        }
        QPushButton#LinkButton:pressed {
            color: #1E40AF;
        }
        QPushButton#WhatsAppButton {
            background-color: #16A34A;
            color: #FFFFFF;
            font-weight: 600;
            border: none;
            border-radius: 10px;
            padding: 10px 20px;
        }
        QPushButton#WhatsAppButton:hover {
            background-color: #15803D;
        }
        QLabel#HeaderLabel {
            font-size: 22px;
            font-weight: 700;
            color: #111827;
            background: transparent;
        }
        QLabel#SubHeaderLabel {
            font-size: 14px;
            color: #4B5563;
            background: transparent;
        }
        QLabel#ErrorLabel {
            color: #DC2626;
            font-size: 12px;
            font-weight: 500;
            background: transparent;
        }
        QLabel#SuccessMessageLabel {
            color: #047857;
            font-size: 12px;
            font-weight: 600;
            background: transparent;
        }
        QFrame#Sidebar {
            background-color: #FFFFFF;
            border-right: 1px solid #E5E7EB;
        }
        QLabel#SidebarBrand {
            color: #2563EB;
            font-size: 11px;
            font-weight: 800;
            padding: 2px 0;
        }
        QFrame#WorkspaceTopBar {
            background-color: #FFFFFF;
            border-bottom: 1px solid #E5E7EB;
        }
        QListWidget#NavigationList {
            background: transparent;
            border: none;
            outline: none;
        }
        QListWidget#NavigationList::item {
            color: #4B5563;
            border-radius: 10px;
            padding: 7px 11px;
        }
        QListWidget#NavigationList::item:hover { background-color: #F3F4F6; }
        QListWidget#NavigationList::item:selected {
            background-color: #DBEAFE;
            color: #1D4ED8;
            font-weight: 700;
        }
        QTableWidget, QListWidget {
            background-color: #FFFFFF;
            color: #111827;
            border: 1px solid #E5E7EB;
            border-radius: 10px;
            gridline-color: #E5E7EB;
            selection-background-color: #DBEAFE;
            selection-color: #111827;
        }
        QHeaderView::section {
            background-color: #F3F4F6;
            color: #374151;
            border: none;
            border-bottom: 1px solid #D1D5DB;
            padding: 9px;
            font-weight: 700;
        }
        QPushButton#DangerButton {
            background-color: #FFFFFF;
            color: #B91C1C;
            border: 1px solid #FCA5A5;
            border-radius: 10px;
            padding: 9px 16px;
            font-weight: 600;
        }
        QPushButton#DangerButton:hover { background-color: #FEF2F2; }
        QFrame#ControlCard {
            background-color: #FFFFFF;
            border: 1px solid #E5E7EB;
            border-radius: 14px;
        }
        QLabel#BrandLogo { background: transparent; }
        QPushButton#IconButton {
            background-color: transparent;
            color: #374151;
            border: 1px solid #D1D5DB;
            border-radius: 14px;
            font-size: 18px;
            padding: 0;
        }
        QPushButton#IconButton:hover { background-color: #F3F4F6; }
        QPushButton[compact="true"] {
            padding: 6px 10px;
            min-width: 48px;
        }
        QTabWidget::pane {
            background-color: #FFFFFF;
            border: 1px solid #E5E7EB;
            border-radius: 12px;
            top: -1px;
        }
        QTabBar::tab {
            background-color: #F3F4F6;
            color: #4B5563;
            border: 1px solid #E5E7EB;
            border-bottom: none;
            padding: 10px 18px;
            margin-right: 3px;
            border-top-left-radius: 7px;
            border-top-right-radius: 7px;
        }
        QTabBar::tab:selected {
            background-color: #FFFFFF;
            color: #2563EB;
            font-weight: 700;
        }
        QTabBar::tab:hover:!selected { background-color: #E5E7EB; }
        QDialog { background-color: #F9FAFB; }
        """

    @staticmethod
    def get_dark_qss() -> str:
        """Returns Fluent Dark Mode QSS stylesheet."""
        return """
        QWidget {
            background-color: #111827;
            color: #F9FAFB;
            font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
            font-size: 13px;
        }
        QLabel {
            background: transparent;
            background-color: transparent;
            border: none;
        }
        QLabel#FieldLabel {
            font-size: 12px;
            font-weight: 600;
            color: #E5E7EB;
            background: transparent;
        }
        QLabel#MutedLabel {
            font-size: 11px;
            color: #9CA3AF;
            background: transparent;
        }
        QCheckBox {
            background: transparent;
            spacing: 7px;
            color: #D1D5DB;
        }
        QCheckBox::indicator {
            width: 16px;
            height: 16px;
            border: 2px solid #9CA3AF;
            border-radius: 4px;
            background-color: #111827;
        }
        QCheckBox::indicator:checked {
            border-color: #60A5FA;
            background-color: #3B82F6;
            image: url("__CHECKMARK__");
        }
        QRadioButton {
            background: transparent;
            color: #E5E7EB;
            spacing: 8px;
            padding: 3px 2px;
        }
        QRadioButton::indicator {
            width: 16px;
            height: 16px;
            border: 2px solid #9CA3AF;
            border-radius: 9px;
            background-color: #111827;
        }
        QRadioButton::indicator:checked {
            border: 5px solid #60A5FA;
            background-color: #111827;
        }
        QRadioButton:hover {
            color: #93C5FD;
        }
        QLabel#SectionLabel {
            color: #F9FAFB;
            font-size: 14px;
            font-weight: 700;
        }
        QLabel#InfoPill {
            color: #E5E7EB;
            background-color: #111827;
            border: 1px solid #4B5563;
            border-radius: 5px;
            padding: 4px 9px;
            font-size: 12px;
            font-weight: 600;
        }
        QLabel#WarningBadge {
            color: #FCD34D;
            background-color: #451A03;
            border: 1px solid #92400E;
            border-radius: 5px;
            padding: 4px 9px;
            font-size: 12px;
            font-weight: 600;
        }
        QLabel#AppTitleLabel {
            color: #60A5FA;
            font-size: 20px;
            font-weight: 800;
        }
        QLabel#CardTitleLabel {
            color: #60A5FA;
            font-size: 18px;
            font-weight: 700;
        }
        QLabel#CardMetaLabel {
            color: #9CA3AF;
            font-size: 12px;
            font-weight: 600;
        }
        QLabel#PriceLabel {
            color: #F9FAFB;
            font-size: 20px;
            font-weight: 800;
        }
        QLabel#SuccessLabel {
            color: #34D399;
            font-size: 11px;
            font-weight: 600;
        }
        QLabel#CardDescriptionLabel {
            color: #D1D5DB;
            font-size: 12px;
        }
        QLabel#StatValueLabel {
            color: #F9FAFB;
            font-size: 16px;
            font-weight: 800;
        }
        QLabel#DeviceIdLabel {
            color: #60A5FA;
            font-size: 15px;
            font-weight: 800;
        }
        QLabel#StrongLabel {
            color: #F9FAFB;
            font-weight: 700;
        }
        QFrame#InfoPanel {
            background-color: #111827;
            border: 1px solid #4B5563;
            border-radius: 10px;
            padding: 12px;
        }
        QScrollArea, QScrollArea > QWidget > QWidget {
            background: transparent;
            border: none;
        }
        QScrollBar:vertical {
            background: transparent;
            width: 10px;
            margin: 2px 0;
        }
        QScrollBar::handle:vertical {
            background-color: #4B5563;
            border-radius: 5px;
            min-height: 32px;
        }
        QScrollBar::handle:vertical:hover {
            background-color: #6B7280;
        }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
            background: transparent;
            border: none;
            height: 0;
        }
        QScrollBar:horizontal {
            background: transparent;
            height: 10px;
            margin: 0 2px 2px 2px;
        }
        QScrollBar::handle:horizontal {
            background-color: #4B5563;
            border-radius: 5px;
            min-width: 32px;
        }
        QScrollBar::handle:horizontal:hover { background-color: #6B7280; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
        QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
            background: transparent;
            border: none;
            width: 0;
        }
        QProgressBar {
            background-color: #374151;
            border: none;
            border-radius: 3px;
        }
        QProgressBar::chunk {
            background-color: #60A5FA;
            border-radius: 3px;
        }
        QFrame#CardFrame {
            background-color: #1F2937;
            border: 1px solid #374151;
            border-radius: 8px;
        }
        QFrame#CardFrame[selected="true"] {
            border: 2px solid #60A5FA;
        }
        QFrame#CardFrame[analytics="true"] {
            background-color: #172033;
            border: 1px solid #294B78;
        }
        QLabel#AnalyticsValue {
            color: #60A5FA;
            font-size: 28px;
            font-weight: 800;
        }
        QLabel#GuideStepBadge {
            color: #BFDBFE;
            background-color: #1E3A5F;
            border-radius: 10px;
            padding: 6px 12px;
            font-size: 11px;
            font-weight: 800;
        }
        QLabel#GuideVisual {
            color: #FFFFFF;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2563EB, stop:1 #7C3AED);
            border-radius: 24px;
            font-size: 58px;
            font-weight: 900;
        }
        QLabel#GuideTitle { color: #F8FAFC; font-size: 24px; font-weight: 800; }
        QLabel#GuideBody { color: #CBD5E1; font-size: 15px; }
        QLabel#GuideFlow {
            color: #BFDBFE;
            background-color: #0F2948;
            border: 1px solid #294B78;
            border-radius: 10px;
            padding: 12px;
            font-weight: 700;
        }
        QLabel#RunnerStatus {
            color: #BFDBFE;
            background-color: #0F2948;
            border: 1px solid #294B78;
            border-radius: 9px;
            padding: 7px 10px;
            font-size: 11px;
            font-weight: 700;
        }
        QLineEdit, QTextEdit, QComboBox, QSpinBox {
            background-color: #1F2937;
            border: 1px solid #374151;
            border-radius: 6px;
            padding: 8px 12px;
            color: #F9FAFB;
            selection-background-color: #3B82F6;
        }
        QLineEdit:focus, QTextEdit:focus, QComboBox:focus {
            border: 2px solid #3B82F6;
        }
        QComboBox { padding-right: 38px; }
        QComboBox::drop-down {
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 34px;
            border: none;
            background: transparent;
        }
        QComboBox::down-arrow { image: url(__CHEVRON__); width: 14px; height: 9px; }
        QSpinBox { padding-right: 38px; }
        QSpinBox::up-button, QSpinBox::down-button {
            subcontrol-origin: border;
            width: 32px;
            border: none;
            border-left: 1px solid #374151;
            background-color: transparent;
        }
        QSpinBox::up-button { subcontrol-position: top right; border-top-right-radius: 6px; }
        QSpinBox::down-button { subcontrol-position: bottom right; border-bottom-right-radius: 6px; }
        QSpinBox::up-button:hover, QSpinBox::down-button:hover { background-color: #294B78; }
        QSpinBox::up-arrow { image: url(__CHEVRON_UP__); width: 12px; height: 8px; }
        QSpinBox::down-arrow { image: url(__CHEVRON__); width: 12px; height: 8px; }
        QComboBox QAbstractItemView {
            background-color: #172033;
            color: #F8FAFC;
            border: 1px solid #475569;
            border-radius: 10px;
            padding: 6px;
            outline: none;
            selection-background-color: #1E3A5F;
            selection-color: #BFDBFE;
        }
        QPushButton#PrimaryButton {
            background-color: #3B82F6;
            color: #FFFFFF;
            font-weight: 600;
            border: none;
            border-radius: 10px;
            padding: 10px 20px;
        }
        QPushButton#PrimaryButton:hover {
            background-color: #2563EB;
        }
        QPushButton#PrimaryButton:pressed {
            background-color: #1D4ED8;
        }
        QPushButton#PrimaryButton:disabled {
            background-color: #4B5563;
            color: #9CA3AF;
        }
        QPushButton#SecondaryButton {
            background-color: #1F2937;
            color: #E5E7EB;
            border: 1px solid #4B5563;
            border-radius: 10px;
            padding: 9px 18px;
            font-weight: 500;
        }
        QPushButton#SecondaryButton:hover {
            background-color: #374151;
            border-color: #6B7280;
        }
        QPushButton#LinkButton {
            background: transparent;
            background-color: transparent;
            color: #60A5FA;
            border: none;
            padding: 3px 2px;
            font-size: 12px;
            font-weight: 600;
        }
        QPushButton#LinkButton:hover {
            color: #93C5FD;
            text-decoration: underline;
        }
        QPushButton#LinkButton:pressed {
            color: #3B82F6;
        }
        QPushButton#WhatsAppButton {
            background-color: #22C55E;
            color: #FFFFFF;
            font-weight: 600;
            border: none;
            border-radius: 10px;
            padding: 10px 20px;
        }
        QPushButton#WhatsAppButton:hover {
            background-color: #16A34A;
        }
        QLabel#HeaderLabel {
            font-size: 22px;
            font-weight: 700;
            color: #F9FAFB;
            background: transparent;
        }
        QLabel#SubHeaderLabel {
            font-size: 14px;
            color: #9CA3AF;
            background: transparent;
        }
        QLabel#ErrorLabel {
            color: #EF4444;
            font-size: 12px;
            font-weight: 500;
            background: transparent;
        }
        QLabel#SuccessMessageLabel {
            color: #34D399;
            font-size: 12px;
            font-weight: 600;
            background: transparent;
        }
        QFrame#Sidebar {
            background-color: #0F172A;
            border-right: 1px solid #334155;
        }
        QLabel#SidebarBrand {
            color: #60A5FA;
            font-size: 11px;
            font-weight: 800;
            padding: 2px 0;
        }
        QFrame#WorkspaceTopBar {
            background-color: #0F172A;
            border-bottom: 1px solid #334155;
        }
        QListWidget#NavigationList {
            background: transparent;
            border: none;
            outline: none;
        }
        QListWidget#NavigationList::item {
            color: #CBD5E1;
            border-radius: 10px;
            padding: 7px 11px;
        }
        QListWidget#NavigationList::item:hover { background-color: #1E293B; }
        QListWidget#NavigationList::item:selected {
            background-color: #1E3A5F;
            color: #93C5FD;
            font-weight: 700;
        }
        QTableWidget, QListWidget {
            background-color: #1F2937;
            color: #F9FAFB;
            border: 1px solid #374151;
            border-radius: 10px;
            gridline-color: #374151;
            selection-background-color: #1E3A5F;
            selection-color: #F9FAFB;
        }
        QHeaderView::section {
            background-color: #111827;
            color: #D1D5DB;
            border: none;
            border-bottom: 1px solid #4B5563;
            padding: 9px;
            font-weight: 700;
        }
        QPushButton#DangerButton {
            background-color: #1F2937;
            color: #FCA5A5;
            border: 1px solid #7F1D1D;
            border-radius: 10px;
            padding: 9px 16px;
            font-weight: 600;
        }
        QPushButton#DangerButton:hover { background-color: #450A0A; }
        QFrame#ControlCard {
            background-color: #172033;
            border: 1px solid #334155;
            border-radius: 14px;
        }
        QLabel#BrandLogo { background: transparent; }
        QPushButton#IconButton {
            background-color: transparent;
            color: #CBD5E1;
            border: 1px solid #475569;
            border-radius: 8px;
            font-size: 18px;
            padding: 0;
        }
        QPushButton#IconButton:hover { background-color: #1E293B; }
        QPushButton[compact="true"] {
            padding: 6px 10px;
            min-width: 48px;
        }
        QTabWidget::pane {
            background-color: #172033;
            border: 1px solid #334155;
            border-radius: 12px;
            top: -1px;
        }
        QTabBar::tab {
            background-color: #111827;
            color: #94A3B8;
            border: 1px solid #334155;
            border-bottom: none;
            padding: 10px 18px;
            margin-right: 3px;
            border-top-left-radius: 7px;
            border-top-right-radius: 7px;
        }
        QTabBar::tab:selected {
            background-color: #172033;
            color: #7DD3FC;
            font-weight: 700;
        }
        QTabBar::tab:hover:!selected { background-color: #1E293B; }
        QDialog { background-color: #0F172A; }
        """
