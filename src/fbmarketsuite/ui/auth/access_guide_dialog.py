"""In-app guide for authentication, payment, and account activation."""

import webbrowser
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget
)

from fbmarketsuite.constants import (
    PRIMARY_SUPPORT_NAME,
    SECONDARY_SUPPORT_NAME,
    SUPPORT_EMAIL,
    SUPPORT_WHATSAPP_BASE_URL,
    SUPPORT_WHATSAPP_DISPLAY,
    SECONDARY_SUPPORT_WHATSAPP_BASE_URL,
    SECONDARY_SUPPORT_WHATSAPP_DISPLAY,
)
from fbmarketsuite.ui.components.cards import CardFrame
from fbmarketsuite.ui.components.icons import tabler_icon


class AccessGuideDialog(QDialog):
    """Explains complete customer access flow, developer support details, and payment options."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Official Activation & Support Guide — Lashary FBMarketSuite")
        self.setModal(True)
        self.setMinimumSize(580, 560)
        self.resize(620, 600)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(14)

        title = QLabel("Official Account Activation & Developer Support")
        title.setObjectName("HeaderLabel")
        title.setStyleSheet("font-size: 18px; font-weight: 700; color: #F8FAFC;")

        intro = QLabel(
            "Contact our official developer support team on WhatsApp to request a 12h/24h demo, "
            "obtain bank account payment details, or approve new PC devices."
        )
        intro.setObjectName("SubHeaderLabel")
        intro.setWordWrap(True)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)

        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(14)

        # Developer Support Contacts Card
        contacts_card = CardFrame()
        contacts_layout = QVBoxLayout(contacts_card)
        contacts_layout.setContentsMargins(18, 16, 18, 16)
        contacts_layout.setSpacing(12)

        contacts_title = QLabel("Direct Developer Support Contacts")
        contacts_title.setObjectName("FieldLabel")
        contacts_title.setStyleSheet("font-size: 14px; font-weight: 700; color: #38BDF8;")
        contacts_layout.addWidget(contacts_title)

        # Abdul Contact Row
        abdul_row = QHBoxLayout()
        abdul_icon = QLabel()
        abdul_icon.setPixmap(tabler_icon("brand-whatsapp", "#22C55E", 22).pixmap(22, 22))
        abdul_info = QLabel(f"<b>{PRIMARY_SUPPORT_NAME}</b> (Primary Support)<br><span style='color:#94A3B8;'>WhatsApp: {SUPPORT_WHATSAPP_DISPLAY}</span>")
        abdul_info.setTextFormat(Qt.RichText)
        btn_abdul = QPushButton("Chat with Abdul")
        btn_abdul.setObjectName("WhatsAppButton")
        btn_abdul.setMinimumHeight(32)
        btn_abdul.clicked.connect(lambda: webbrowser.open(SUPPORT_WHATSAPP_BASE_URL))
        abdul_row.addWidget(abdul_icon)
        abdul_row.addWidget(abdul_info, 1)
        abdul_row.addWidget(btn_abdul)
        contacts_layout.addLayout(abdul_row)

        # Aswad Contact Row
        aswad_row = QHBoxLayout()
        aswad_icon = QLabel()
        aswad_icon.setPixmap(tabler_icon("brand-whatsapp", "#22C55E", 22).pixmap(22, 22))
        aswad_info = QLabel(f"<b>{SECONDARY_SUPPORT_NAME}</b> (Secondary Support)<br><span style='color:#94A3B8;'>WhatsApp: {SECONDARY_SUPPORT_DISPLAY if 'SECONDARY_SUPPORT_DISPLAY' in locals() else SECONDARY_SUPPORT_WHATSAPP_DISPLAY}</span>")
        aswad_info.setTextFormat(Qt.RichText)
        btn_aswad = QPushButton("Chat with Aswad")
        btn_aswad.setObjectName("WhatsAppButton")
        btn_aswad.setMinimumHeight(32)
        btn_aswad.clicked.connect(lambda: webbrowser.open(SECONDARY_SUPPORT_WHATSAPP_BASE_URL))
        aswad_row.addWidget(aswad_icon)
        aswad_row.addWidget(aswad_info, 1)
        aswad_row.addWidget(btn_aswad)
        contacts_layout.addLayout(aswad_row)

        email_label = QLabel(f"Official Support Email: <a href='mailto:{SUPPORT_EMAIL}' style='color:#60A5FA;'>{SUPPORT_EMAIL}</a>")
        email_label.setTextFormat(Qt.RichText)
        contacts_layout.addWidget(email_label)

        container_layout.addWidget(contacts_card)

        # Activation Flow Guide Card
        guide_card = CardFrame()
        guide_layout = QVBoxLayout(guide_card)
        guide_layout.setContentsMargins(18, 16, 18, 16)
        guide_layout.setSpacing(10)

        steps = (
            ("1. Instant 24-Hour Free Demo", "Click 'Instant 24-Hour Free Demo' on the Pending Activation screen to start testing immediately."),
            ("2. Choose a Plan & Billing Cycle", "Select Solo or Team plans with Monthly or Annual billing."),
            ("3. Bank Account & Manual Activation", "Contact Abdul or Aswad on WhatsApp. Ask for bank transfer details, send payment receipt, and support activates your account instantly in Firebase."),
            ("4. Multi-PC Device Approval", "Your hardware Device ID (LFM-XXXX) is automatically linked upon activation. Contact support to transfer devices or add team seats."),
        )

        for heading, description in steps:
            h_label = QLabel(heading)
            h_label.setObjectName("FieldLabel")
            d_label = QLabel(description)
            d_label.setObjectName("SubHeaderLabel")
            d_label.setWordWrap(True)
            guide_layout.addWidget(h_label)
            guide_layout.addWidget(d_label)

        container_layout.addWidget(guide_card)
        scroll.setWidget(container)

        close_button = QPushButton("Got It — Return to App")
        close_button.setObjectName("PrimaryButton")
        close_button.setMinimumHeight(38)
        close_button.setCursor(Qt.PointingHandCursor)
        close_button.clicked.connect(self.accept)

        layout.addWidget(title)
        layout.addWidget(intro)
        layout.addWidget(scroll, 1)
        layout.addWidget(close_button)
