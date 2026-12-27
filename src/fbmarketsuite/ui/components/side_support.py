"""
Non-obtrusive Side-Slide Support Drawer.
Replaces floating bottom-right FABs so underlying UI buttons are never obstructed.
Slide-out drawer auto-retracts after 7 seconds unless a child dialog is active.
"""

from __future__ import annotations

import urllib.parse
from PySide6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, QSize, QTimer, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.constants import (
    APP_NAME,
    APP_VERSION,
    PRIMARY_SUPPORT_NAME,
    SECONDARY_SUPPORT_NAME,
    SECONDARY_SUPPORT_WHATSAPP_BASE_URL,
    SECONDARY_SUPPORT_WHATSAPP_DISPLAY,
    SUPPORT_WHATSAPP_BASE_URL,
    SUPPORT_WHATSAPP_DISPLAY,
)
from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.ui.components.cards import CardFrame
from fbmarketsuite.ui.components.icons import tabler_icon


class SideSupportDrawer(QWidget):
    """
    Side-docked support drawer.
    Collapsed: Small 28px rounded pill tab attached to window right edge.
    Expanded: Quick support card with WhatsApp, Chat, and Contact Center links.
    """
    chat_requested = Signal()
    center_requested = Signal()

    def __init__(self, profile: UserProfile, parent: QWidget):
        super().__init__(parent)
        self.profile = profile
        self.expanded = False
        self.active_dialog_open = False
        self._animation = None

        self.setMinimumSize(28, 56)
        self.resize(28, 56)
        self.setObjectName("SideSupportDrawer")

        self.retract_timer = QTimer(self)
        self.retract_timer.setInterval(7000)
        self.retract_timer.setSingleShot(True)
        self.retract_timer.timeout.connect(self.collapse)

        self._setup_ui()

    def _setup_ui(self):
        self.root_layout = QHBoxLayout(self)
        self.root_layout.setContentsMargins(0, 0, 0, 0)
        self.root_layout.setSpacing(0)

        # 1. Side Handle (Collapsed Pill)
        self.handle = QPushButton()
        self.handle.setObjectName("SideSupportHandle")
        self.handle.setFixedSize(28, 64)
        self.handle.setIcon(tabler_icon("messages", "#FFFFFF", 18))
        self.handle.setIconSize(QSize(18, 18))
        self.handle.setToolTip("Support & Contact (Click or hover to expand)")
        self.handle.clicked.connect(self.toggle_expanded)

        # 2. Expanded Content Panel
        self.panel = CardFrame()
        self.panel.setObjectName("SideSupportPanel")
        self.panel.setFixedWidth(220)
        self.panel.hide()

        panel_layout = QVBoxLayout(self.panel)
        panel_layout.setContentsMargins(12, 12, 12, 12)
        panel_layout.setSpacing(8)

        header_row = QHBoxLayout()
        header_title = QLabel("Support & Help")
        header_title.setObjectName("StrongLabel")
        close_btn = QPushButton("×")
        close_btn.setObjectName("SecondaryButton")
        close_btn.setFixedSize(20, 20)
        close_btn.clicked.connect(self.collapse)
        header_row.addWidget(header_title, 1)
        header_row.addWidget(close_btn)
        panel_layout.addLayout(header_row)

        # In-App Chat Action
        chat_btn = QPushButton("Talk to Support")
        chat_btn.setObjectName("PrimaryButton")
        chat_btn.setIcon(tabler_icon("messages", "#FFFFFF", 16))
        chat_btn.clicked.connect(self._on_chat_clicked)
        panel_layout.addWidget(chat_btn)

        # Primary WhatsApp
        wa1_btn = QPushButton(f"WhatsApp {PRIMARY_SUPPORT_NAME.split()[0]}")
        wa1_btn.setObjectName("WhatsAppButton")
        wa1_btn.setIcon(tabler_icon("brand-whatsapp", "#25D366", 16))
        wa1_btn.clicked.connect(lambda: self._open_whatsapp(SUPPORT_WHATSAPP_BASE_URL, PRIMARY_SUPPORT_NAME))
        panel_layout.addWidget(wa1_btn)

        # Secondary WhatsApp
        wa2_btn = QPushButton(f"WhatsApp {SECONDARY_SUPPORT_NAME.split()[0]}")
        wa2_btn.setObjectName("WhatsAppButton")
        wa2_btn.setIcon(tabler_icon("brand-whatsapp", "#25D366", 16))
        wa2_btn.clicked.connect(lambda: self._open_whatsapp(SECONDARY_SUPPORT_WHATSAPP_BASE_URL, SECONDARY_SUPPORT_NAME))
        panel_layout.addWidget(wa2_btn)

        # All Contact Details
        center_btn = QPushButton("All Social & Contacts")
        center_btn.setObjectName("SecondaryButton")
        center_btn.setIcon(tabler_icon("user-check", "#60A5FA", 16))
        center_btn.clicked.connect(self._on_center_clicked)
        panel_layout.addWidget(center_btn)

        self.root_layout.addWidget(self.panel)
        self.root_layout.addWidget(self.handle)

    def _open_whatsapp(self, base_url: str, contact_name: str):
        msg = f"Hello {contact_name}, I need assistance with {APP_NAME} v{APP_VERSION}."
        url = f"{base_url}?text={urllib.parse.quote(msg)}"
        QDesktopServices.openUrl(QUrl(url))
        self.retract_timer.start(3000)

    def _on_chat_clicked(self):
        self.chat_requested.emit()

    def _on_center_clicked(self):
        self.center_requested.emit()

    def set_dialog_active(self, active: bool):
        self.active_dialog_open = active
        if active:
            self.retract_timer.stop()
        else:
            self.retract_timer.start(5000)

    def toggle_expanded(self):
        if self.expanded:
            self.collapse()
        else:
            self.expand()

    def expand(self):
        if self.expanded:
            return
        self.expanded = True
        self.panel.show()
        self.resize(248, 210)
        self._reposition()
        self.retract_timer.start(7000)

    def collapse(self):
        if not self.expanded or self.active_dialog_open:
            return
        self.retract_timer.stop()
        self.expanded = False
        self.panel.hide()
        self.resize(28, 64)
        self._reposition()

    def _reposition(self):
        parent = self.parentWidget()
        if not parent:
            return
        p_width = parent.width()
        p_height = parent.height()
        target_x = max(0, p_width - self.width() - 4)
        target_y = max(40, (p_height - self.height()) // 2)
        self.move(target_x, target_y)
        self.raise_()

    def enterEvent(self, event):
        if self.expanded:
            self.retract_timer.stop()
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self.expanded and not self.active_dialog_open:
            self.retract_timer.start(4000)
        super().leaveEvent(event)
