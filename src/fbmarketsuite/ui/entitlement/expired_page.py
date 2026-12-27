"""
Expired Subscription Page Component for Lashary FBMarketSuite
"""

import webbrowser
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from fbmarketsuite.constants import SUPPORT_WHATSAPP_BASE_URL
from fbmarketsuite.ui.components.cards import CardFrame


class ExpiredPage(QWidget):
    """Screen displayed when customer paid subscription period has elapsed."""

    refresh_status_requested = Signal()
    sign_out_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignCenter)
        main_layout.setContentsMargins(20, 20, 20, 20)

        card = CardFrame(self)
        card.setFixedWidth(460)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(30, 35, 30, 35)
        card_layout.setSpacing(16)

        title = QLabel("Subscription Expired")
        title.setObjectName("HeaderLabel")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #F59E0B; font-size: 22px; font-weight: 700;")

        msg = QLabel(
            "Your subscription period has expired.\n\n"
            "All your local settings, account containers, and saved data remain completely intact.\n"
            "Please renew your subscription to restore automation capabilities."
        )
        msg.setObjectName("SubHeaderLabel")
        msg.setWordWrap(True)
        msg.setAlignment(Qt.AlignCenter)

        card_layout.addWidget(title)
        card_layout.addWidget(msg)
        card_layout.addSpacing(10)

        renew_btn = QPushButton("Renew Subscription on WhatsApp")
        renew_btn.setObjectName("WhatsAppButton")
        renew_btn.clicked.connect(lambda: webbrowser.open(SUPPORT_WHATSAPP_BASE_URL))
        card_layout.addWidget(renew_btn)

        refresh_btn = QPushButton("Refresh Account Status")
        refresh_btn.setObjectName("SecondaryButton")
        refresh_btn.clicked.connect(self.refresh_status_requested.emit)
        card_layout.addWidget(refresh_btn)

        signout_btn = QPushButton("Sign Out")
        signout_btn.setObjectName("SecondaryButton")
        signout_btn.clicked.connect(self.sign_out_requested.emit)
        card_layout.addWidget(signout_btn)

        main_layout.addWidget(card)
