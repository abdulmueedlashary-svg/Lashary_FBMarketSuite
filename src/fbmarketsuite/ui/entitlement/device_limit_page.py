"""
Device Approval Required Screen Component for Lashary FBMarketSuite (Spark Mode)
"""

import webbrowser
from typing import Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QApplication
)
from fbmarketsuite.constants import SUPPORT_WHATSAPP_BASE_URL
from fbmarketsuite.licensing.device_service import DeviceService
from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.ui.components.cards import CardFrame
from fbmarketsuite.utils.whatsapp import build_device_support_url


class DeviceLimitPage(QWidget):
    """Screen displayed when current machine hardware ID is not present in authorizedDeviceIds."""

    retry_device_check_requested = Signal()
    sign_out_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.user_profile: Optional[UserProfile] = None
        self.current_device_id = DeviceService.generate_device_id()
        self.setup_ui()

    def set_user_profile(self, profile: UserProfile):
        self.user_profile = profile
        valid_devs = profile.get_valid_authorized_device_ids()
        used_count = len(valid_devs)
        limit = max(0, int(profile.seat_limit or 0))

        self.device_id_val.setText(self.current_device_id)
        self.plan_val.setText(profile.plan.plan_name if profile.plan else "Solo")
        self.usage_val.setText(f"{min(used_count, limit)} / {limit} Approved")
        if limit > 0 and used_count >= limit:
            self.message.setText(
                "This computer is not registered, and every device seat on this plan is already used. "
                "Contact support to replace a device or move to a larger plan."
            )
        else:
            self.message.setText(
                "This computer is not registered yet. Copy the Device ID and ask support to approve it "
                "before using the workspace."
            )

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignCenter)
        main_layout.setContentsMargins(20, 20, 20, 20)

        card = CardFrame(self)
        card.setMinimumWidth(360)
        card.setMaximumWidth(560)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(30, 35, 30, 35)
        card_layout.setSpacing(16)

        title = QLabel("Device Approval Required")
        title.setObjectName("HeaderLabel")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #EF4444; font-size: 22px; font-weight: 700;")

        self.message = QLabel()
        self.message.setObjectName("SubHeaderLabel")
        self.message.setWordWrap(True)
        self.message.setAlignment(Qt.AlignCenter)

        card_layout.addWidget(title)
        card_layout.addWidget(self.message)
        card_layout.addSpacing(6)

        # Device & Usage Box
        info_box = QFrame(self)
        info_box.setObjectName("InfoPanel")
        ib_layout = QVBoxLayout(info_box)

        dev_title = QLabel("Current Computer Device ID:")
        dev_title.setObjectName("CardMetaLabel")
        
        self.device_id_val = QLabel("LFM-0000000000000000")
        self.device_id_val.setObjectName("DeviceIdLabel")

        stats_row = QHBoxLayout()
        plan_title = QLabel("Plan:")
        plan_title.setObjectName("CardMetaLabel")
        self.plan_val = QLabel("Solo")
        self.plan_val.setObjectName("StrongLabel")

        seats_title = QLabel("Authorized Seats:")
        seats_title.setObjectName("CardMetaLabel")
        self.usage_val = QLabel("0 / 1 Approved")
        self.usage_val.setObjectName("StrongLabel")

        stats_row.addWidget(plan_title)
        stats_row.addWidget(self.plan_val)
        stats_row.addStretch()
        stats_row.addWidget(seats_title)
        stats_row.addWidget(self.usage_val)

        ib_layout.addWidget(dev_title)
        ib_layout.addWidget(self.device_id_val)
        ib_layout.addLayout(stats_row)
        card_layout.addWidget(info_box)

        # Copy Button
        copy_btn = QPushButton("Copy Device ID to Clipboard")
        copy_btn.setObjectName("SecondaryButton")
        copy_btn.clicked.connect(self.copy_device_id)
        card_layout.addWidget(copy_btn)

        # WhatsApp Button
        support_btn = QPushButton("Contact Support on WhatsApp")
        support_btn.setObjectName("WhatsAppButton")
        support_btn.clicked.connect(self.launch_whatsapp)
        card_layout.addWidget(support_btn)

        # Refresh & Sign Out
        refresh_btn = QPushButton("Refresh Account Status")
        refresh_btn.setObjectName("SecondaryButton")
        refresh_btn.clicked.connect(self.retry_device_check_requested.emit)
        card_layout.addWidget(refresh_btn)

        signout_btn = QPushButton("Sign Out")
        signout_btn.setObjectName("SecondaryButton")
        signout_btn.clicked.connect(self.sign_out_requested.emit)
        card_layout.addWidget(signout_btn)

        main_layout.addWidget(card)

    def copy_device_id(self):
        clipboard = QApplication.clipboard()
        clipboard.setText(self.current_device_id)

    def launch_whatsapp(self):
        if self.user_profile:
            valid_devices = self.user_profile.get_valid_authorized_device_ids()
            url = build_device_support_url(
                display_name=self.user_profile.display_name,
                email=self.user_profile.email,
                account_id=self.user_profile.friendly_account_id,
                plan_name=self.user_profile.plan.plan_name if self.user_profile.plan else "Unassigned",
                seat_limit=max(0, int(self.user_profile.seat_limit or 0)),
                approved_count=len(valid_devices),
                device_id=self.current_device_id,
            )
            webbrowser.open(url)
        else:
            webbrowser.open(SUPPORT_WHATSAPP_BASE_URL)
