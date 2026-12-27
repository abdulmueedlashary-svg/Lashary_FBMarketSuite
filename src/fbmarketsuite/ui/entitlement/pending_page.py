"""
Pending Activation Page Component for Lashary FBMarketSuite
"""

import webbrowser
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QRadioButton, QButtonGroup, QScrollArea, QFrame
)
from fbmarketsuite.constants import APP_NAME, APP_VERSION, PRIMARY_SUPPORT_NAME, SECONDARY_SUPPORT_NAME
from fbmarketsuite.licensing.device_service import DeviceService
from fbmarketsuite.licensing.plan_models import PlanRegistry
from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.ui.components.cards import CardFrame, PricingCardWidget
from fbmarketsuite.ui.components.icons import tabler_icon
from fbmarketsuite.ui.auth.access_guide_dialog import AccessGuideDialog
from fbmarketsuite.utils.whatsapp import build_whatsapp_url


class PendingPage(QWidget):
    """Pending Account Activation Screen displaying user metadata, pricing, and WhatsApp activation."""

    refresh_status_requested = Signal()
    sign_out_requested = Signal()
    plan_selection_requested = Signal(str, str, int, str)
    demo_requested = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.user_profile: UserProfile = UserProfile("0", "email@example.com", "User")
        self.selected_plan_id = "solo"
        self.is_annual = False
        self.plan_cards = []
        self.access_guide_dialog = AccessGuideDialog(self)
        self.setup_ui()

    def set_user_profile(self, profile: UserProfile):
        self.user_profile = profile
        self.name_val.setText(profile.display_name)
        self.email_val.setText(profile.email)
        self.account_id_val.setText(profile.friendly_account_id)
        dev_info = DeviceService.get_device_info()
        self.device_id_val.setText(dev_info["short_device_id"])
        if profile.plan:
            self.selected_plan_id = profile.plan.plan_id
            self.is_annual = (profile.billing_cycle or profile.plan.billing_cycle) == "annual"
            self.monthly_radio.blockSignals(True)
            self.annual_radio.blockSignals(True)
            self.monthly_radio.setChecked(not self.is_annual)
            self.annual_radio.setChecked(self.is_annual)
            self.monthly_radio.blockSignals(False)
            self.annual_radio.blockSignals(False)
            self.render_pricing_cards()
            self.update_selection_feedback()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(20)

        # Header Title Area
        header_card = CardFrame(self)
        h_layout = QVBoxLayout(header_card)
        h_layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel("Account Pending Activation")
        title.setObjectName("HeaderLabel")
        
        self.subtitle = QLabel(
            "Your verified account is ready for activation. Choose a plan, then contact support on WhatsApp "
            "to receive the bank name and account number."
        )
        self.subtitle.setObjectName("SubHeaderLabel")
        self.subtitle.setWordWrap(True)

        h_layout.addWidget(title)
        h_layout.addWidget(self.subtitle)

        # Metadata Row & Top Refresh Button
        meta_row = QHBoxLayout()
        self.name_val = QLabel("User Name")
        self.email_val = QLabel("email@example.com")
        self.account_id_val = QLabel("ACC-00000000")
        self.device_id_val = QLabel("LFM-00000000")
        version_val = QLabel(f"App v{APP_VERSION}")

        for label in [self.name_val, self.email_val, self.account_id_val, self.device_id_val, version_val]:
            label.setObjectName("InfoPill")
            meta_row.addWidget(label)

        meta_row.addStretch()

        self.top_refresh_btn = QPushButton("Refresh Account Status")
        self.top_refresh_btn.setObjectName("PrimaryButton")
        self.top_refresh_btn.setMinimumHeight(36)
        self.top_refresh_btn.setToolTip("Check if support has approved your account")
        self.top_refresh_btn.clicked.connect(self.refresh_status_requested.emit)
        meta_row.addWidget(self.top_refresh_btn)

        h_layout.addLayout(meta_row)

        main_layout.addWidget(header_card)

        # Billing Cycle Selector & Online Payments Badge
        cycle_row = QHBoxLayout()
        cycle_label = QLabel("Billing Cycle:")
        cycle_label.setObjectName("SectionLabel")

        self.monthly_radio = QRadioButton("Monthly Billing")
        self.annual_radio = QRadioButton("Annual Billing (Save 20%)")
        self.monthly_radio.setChecked(True)

        self.cycle_group = QButtonGroup(self)
        self.cycle_group.addButton(self.monthly_radio)
        self.cycle_group.addButton(self.annual_radio)
        self.cycle_group.buttonToggled.connect(self.on_cycle_changed)

        self.coming_soon_badge = QLabel("Online payments — Coming soon")
        self.coming_soon_badge.setObjectName("WarningBadge")

        cycle_row.addWidget(cycle_label)
        cycle_row.addWidget(self.monthly_radio)
        cycle_row.addWidget(self.annual_radio)
        cycle_row.addSpacing(20)
        cycle_row.addWidget(self.coming_soon_badge)
        cycle_row.addStretch()

        main_layout.addLayout(cycle_row)

        self.selection_label = QLabel("")
        self.selection_label.setAlignment(Qt.AlignLeft)
        self.selection_label.setStyleSheet(
            "background: transparent; color: #22C55E; font-size: 12px; font-weight: 700;"
        )
        main_layout.addWidget(self.selection_label)

        guide_btn = QPushButton("How payment and activation work")
        guide_btn.setObjectName("LinkButton")
        guide_btn.setFlat(True)
        guide_btn.setCursor(Qt.PointingHandCursor)
        guide_btn.clicked.connect(self.access_guide_dialog.open)
        main_layout.addWidget(guide_btn, alignment=Qt.AlignLeft)

        # Pricing Cards Grid (Scrollable)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.cards_container = QWidget()
        self.cards_layout = QGridLayout(self.cards_container)
        self.cards_layout.setContentsMargins(0, 0, 0, 0)
        self.cards_layout.setSpacing(15)
        for column in range(3):
            self.cards_layout.setColumnStretch(column, 1)

        scroll.setWidget(self.cards_container)
        main_layout.addWidget(scroll)

        self.render_pricing_cards()

        # Action Buttons Footer
        footer_layout = QHBoxLayout()
        
        self.whatsapp_btn1 = QPushButton(f"Contact {PRIMARY_SUPPORT_NAME.split()[0]}")
        self.whatsapp_btn1.setObjectName("WhatsAppButton")
        self.whatsapp_btn1.setMinimumHeight(38)
        self.whatsapp_btn1.setIcon(tabler_icon("brand-whatsapp", "#FFFFFF", 16))
        self.whatsapp_btn1.clicked.connect(lambda: self.launch_whatsapp_activation(admin=1))

        self.whatsapp_btn2 = QPushButton(f"Contact {SECONDARY_SUPPORT_NAME.split()[0]}")
        self.whatsapp_btn2.setObjectName("WhatsAppButton")
        self.whatsapp_btn2.setMinimumHeight(38)
        self.whatsapp_btn2.setIcon(tabler_icon("brand-whatsapp", "#FFFFFF", 16))
        self.whatsapp_btn2.clicked.connect(lambda: self.launch_whatsapp_activation(admin=2))

        self.demo_btn = QPushButton("Instant 24-Hour Free Demo")
        self.demo_btn.setObjectName("PrimaryButton")
        self.demo_btn.setMinimumHeight(38)
        self.demo_btn.setIcon(tabler_icon("clock", "#FFFFFF", 16))
        self.demo_btn.setToolTip("Activate a instant 24-hour full access trial")
        self.demo_btn.clicked.connect(lambda: self.demo_requested.emit(24))

        self.refresh_btn = QPushButton("Refresh Account Status")
        self.refresh_btn.setObjectName("SecondaryButton")
        self.refresh_btn.setMinimumHeight(38)
        self.refresh_btn.clicked.connect(self.refresh_status_requested.emit)

        self.sign_out_btn = QPushButton("Sign Out")
        self.sign_out_btn.setObjectName("SecondaryButton")
        self.sign_out_btn.setMinimumHeight(38)
        self.sign_out_btn.clicked.connect(self.sign_out_requested.emit)

        footer_layout.addWidget(self.demo_btn)
        footer_layout.addWidget(self.whatsapp_btn1)
        footer_layout.addWidget(self.whatsapp_btn2)
        footer_layout.addWidget(self.refresh_btn)
        footer_layout.addStretch()
        footer_layout.addWidget(self.sign_out_btn)

        self.refresh_status_label = QLabel("")
        self.refresh_status_label.setWordWrap(True)
        self.refresh_status_label.setStyleSheet(
            "background: transparent; color: #60A5FA; font-size: 12px; font-weight: 600;"
        )
        self.refresh_status_label.hide()

        main_layout.addWidget(self.refresh_status_label)
        main_layout.addLayout(footer_layout)
        self.update_selection_feedback()

    def on_cycle_changed(self):
        self.is_annual = self.annual_radio.isChecked()
        self.render_pricing_cards()
        self.update_selection_feedback()
        self.emit_plan_selection()

    def render_pricing_cards(self):
        # Clear existing cards
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        self.plan_cards = []
        plans = PlanRegistry.get_standard_plans()
        for index, plan in enumerate(plans):
            card = PricingCardWidget(plan, is_annual=self.is_annual, parent=self)
            card.selected.connect(self.on_plan_selected)
            card.set_selected(plan.id == self.selected_plan_id)
            self.plan_cards.append(card)
            self.cards_layout.addWidget(card, index // 3, index % 3)

        row_count = max(1, (len(plans) + 2) // 3)
        self.cards_container.setMinimumHeight((row_count * 285) + ((row_count - 1) * 15))

    def on_plan_selected(self, plan_id: str):
        self.selected_plan_id = plan_id
        for card in self.plan_cards:
            card.set_selected(card.plan.id == plan_id)
        self.update_selection_feedback()
        self.emit_plan_selection()

    def emit_plan_selection(self):
        plan = PlanRegistry.get_plan_by_id(self.selected_plan_id)
        if plan:
            cycle = "annual" if self.is_annual else "monthly"
            self.plan_selection_requested.emit(plan.id, plan.name, plan.seats, cycle)

    def update_selection_feedback(self):
        plan = PlanRegistry.get_plan_by_id(self.selected_plan_id)
        plan_name = plan.name if plan else self.selected_plan_id.title()
        billing = "Annual" if self.is_annual else "Monthly"
        self.selection_label.setText(f"Selected plan: {plan_name} • {billing} billing")

    def set_plan_save_loading(self, loading: bool):
        self.monthly_radio.setEnabled(not loading)
        self.annual_radio.setEnabled(not loading)
        for card in self.plan_cards:
            card.setEnabled(not loading)
        if loading:
            self.selection_label.setStyleSheet(
                "background: transparent; color: #60A5FA; font-size: 12px; font-weight: 700;"
            )
            self.selection_label.setText("Saving your plan selection to Firebase...")

    def show_plan_save_message(self, message: str, is_error: bool = False):
        color = "#EF4444" if is_error else "#22C55E"
        self.selection_label.setStyleSheet(
            f"background: transparent; color: {color}; font-size: 12px; font-weight: 700;"
        )
        self.selection_label.setText(message)

    def show_plan_setup_required(self):
        self.subtitle.setText(
            "Your account is active, but its subscription plan is not configured. "
            "Select a plan below to save it to Firebase."
        )

    def set_refresh_loading(self, loading: bool):
        self.refresh_btn.setEnabled(not loading)
        self.refresh_btn.setText("Checking Firebase..." if loading else "Refresh Account Status")
        if loading:
            self.refresh_status_label.setStyleSheet(
                "background: transparent; color: #60A5FA; font-size: 12px; font-weight: 600;"
            )
            self.refresh_status_label.setText("Checking your latest activation status...")
            self.refresh_status_label.show()

    def show_refresh_message(self, message: str, is_error: bool = False):
        color = "#EF4444" if is_error else "#22C55E"
        self.refresh_status_label.setStyleSheet(
            f"background: transparent; color: {color}; font-size: 12px; font-weight: 600;"
        )
        self.refresh_status_label.setText(message)
        self.refresh_status_label.show()

    def launch_whatsapp_activation(self, admin: int = 1):
        try:
            from fbmarketsuite.ui.core.support_center_dialog import SupportCenterDialog
            dialog = SupportCenterDialog(self.user_profile, self)
            dialog.exec()
        except Exception:
            try:
                self.access_guide_dialog.exec()
            except Exception:
                pass
