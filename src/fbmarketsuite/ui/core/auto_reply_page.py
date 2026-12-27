"""Full-featured AI Auto Reply and Lead Intelligence workspace for Facebook Marketplace."""

from __future__ import annotations

from datetime import datetime
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.automation.auto_reply_runner import AutoReplyRunner
from fbmarketsuite.models.lead_model import (
    AccountProfile,
    BusinessVertical,
    ConversationRecord,
    ConversationState,
    LeadRecord,
    LeadStage,
)
from fbmarketsuite.services.ai_reply_service import AIReplyService
from fbmarketsuite.services.voice_alerts import VoiceAlertService
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.auto_reply_storage import (
    AutoReplyStorage,
    PROMPT_PRESETS,
)


class AutoReplyPage(QWidget):
    workspace_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._runner: AutoReplyRunner | None = None
        self._selected_conv_id: str | None = None
        self._selected_lead_id: str | None = None

        self._setup_ui()
        self._load_settings()
        self._refresh_accounts()
        self._refresh_account_selectors()
        self._load_profile_for_selected_account()
        self._refresh_all_views()

        # UI periodic refresh timer for status badges, metrics & tables
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setInterval(6000)
        self._refresh_timer.timeout.connect(self._on_periodic_refresh)
        self._refresh_timer.start()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 14, 18, 14)
        main_layout.setSpacing(10)

        # 1. Top Hero Header Card with Status and Large Primary Actions
        hero_card = QFrame()
        hero_card.setObjectName("ControlCard")
        hero_layout = QVBoxLayout(hero_card)
        hero_layout.setContentsMargins(16, 12, 16, 12)
        hero_layout.setSpacing(10)

        top_row = QHBoxLayout()
        top_row.setSpacing(16)

        title_col = QVBoxLayout()
        title_col.setSpacing(3)
        title = QLabel("AI Auto Reply & Lead Intelligence 🤖")
        title.setObjectName("HeaderLabel")
        subtitle = QLabel("Context-aware conversational AI assistant with structured lead pipeline & anti-ban safety.")
        subtitle.setObjectName("SubHeaderLabel")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        top_row.addLayout(title_col, 1)

        # Large action buttons
        self.start_button = QPushButton("🤖 Start AI Auto Reply")
        self.start_button.setObjectName("PrimaryButton")
        self.start_button.setMinimumHeight(44)
        self.start_button.setMinimumWidth(180)
        self.start_button.clicked.connect(self.start_monitoring)

        self.stop_button = QPushButton("Stop Auto Reply")
        self.stop_button.setObjectName("DangerButton")
        self.stop_button.setMinimumHeight(44)
        self.stop_button.setMinimumWidth(130)
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_monitoring)

        top_row.addWidget(self.start_button)
        top_row.addWidget(self.stop_button)
        hero_layout.addLayout(top_row)

        # Live Metrics & Status Line
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(14)
        self.kpi_status = QLabel("Service: ⚪ Idle")
        self.kpi_status.setStyleSheet("font-weight: 700; font-size: 13px; color: #94A3B8;")
        self.kpi_replies_today = QLabel("💬 Replies Today: 0")
        self.kpi_replies_today.setStyleSheet("font-weight: 700; font-size: 13px; color: #38BDF8;")
        self.kpi_accounts_count = QLabel("👥 Active Profiles: 0")
        self.kpi_accounts_count.setStyleSheet("font-weight: 700; font-size: 13px; color: #A7F3D0;")
        self.kpi_ai_mode = QLabel("✨ AI Engine: Smart Assistant (Free)")
        self.kpi_ai_mode.setStyleSheet("font-weight: 700; font-size: 13px; color: #FCD34D;")

        kpi_row.addWidget(self.kpi_status)
        kpi_row.addWidget(self.kpi_replies_today)
        kpi_row.addWidget(self.kpi_accounts_count)
        kpi_row.addWidget(self.kpi_ai_mode)
        kpi_row.addStretch()

        self.status_label = QLabel("Ready. Click 'Start AI Auto Reply' to begin monitoring.")
        self.status_label.setObjectName("MutedLabel")
        kpi_row.addWidget(self.status_label)
        hero_layout.addLayout(kpi_row)

        main_layout.addWidget(hero_card)

        # 2. Main Tabbed Workspace (5 Tabs)
        self.tab_widget = QTabWidget()
        self.tab_widget.setObjectName("AutoReplyTabs")

        # --- TAB 1: 📊 Dashboard & Live Activity ---
        tab_dash = QWidget()
        dash_layout = QVBoxLayout(tab_dash)
        dash_layout.setContentsMargins(14, 12, 14, 12)
        dash_layout.setSpacing(12)

        # Dashboard Top Filter Bar
        dash_bar = QHBoxLayout()
        dash_bar.setSpacing(10)
        dash_bar.addWidget(QLabel("<b>Account Filter:</b>"))
        self.dash_account_filter = QComboBox()
        self.dash_account_filter.addItem("All Accounts", "ALL")
        self.dash_account_filter.currentIndexChanged.connect(self._on_dash_filter_changed)
        dash_bar.addWidget(self.dash_account_filter)
        dash_bar.addStretch()

        btn_refresh_dash = QPushButton("Refresh Feed")
        btn_refresh_dash.setObjectName("SecondaryButton")
        btn_refresh_dash.clicked.connect(self._refresh_all_views)
        dash_bar.addWidget(btn_refresh_dash)
        dash_layout.addLayout(dash_bar)

        # 9 Metrics KPI Grid
        metrics_grid = QGridLayout()
        metrics_grid.setSpacing(10)

        self.metric_active_convs = self._create_metric_card("Active Chats", "0", "#38BDF8")
        self.metric_msgs_today = self._create_metric_card("Messages Today", "0", "#60A5FA")
        self.metric_ai_replies = self._create_metric_card("AI Replies", "0", "#34D399")
        self.metric_human_review = self._create_metric_card("Human Review", "0", "#F87171")
        self.metric_qualified_leads = self._create_metric_card("Qualified Leads", "0", "#FBBF24")
        self.metric_high_intent = self._create_metric_card("High-Intent Leads", "0", "#F43F5E")
        self.metric_calls_requested = self._create_metric_card("Calls Requested", "0", "#A78BFA")
        self.metric_contacts_captured = self._create_metric_card("Contacts Captured", "0", "#2DD4BF")
        self.metric_failed_replies = self._create_metric_card("Failed / Errors", "0", "#94A3B8")

        cards = [
            (self.metric_active_convs, 0, 0),
            (self.metric_msgs_today, 0, 1),
            (self.metric_ai_replies, 0, 2),
            (self.metric_human_review, 1, 0),
            (self.metric_qualified_leads, 1, 1),
            (self.metric_high_intent, 1, 2),
            (self.metric_calls_requested, 2, 0),
            (self.metric_contacts_captured, 2, 1),
            (self.metric_failed_replies, 2, 2),
        ]
        for card_widget, r, c in cards:
            metrics_grid.addWidget(card_widget, r, c)
        dash_layout.addLayout(metrics_grid)

        # Live Activity Table Card
        activity_card = QFrame()
        activity_card.setObjectName("ControlCard")
        act_layout = QVBoxLayout(activity_card)
        act_layout.setContentsMargins(12, 10, 12, 10)
        act_layout.setSpacing(8)

        act_top = QHBoxLayout()
        act_title = QLabel("Live Inquiries & Activity Feed")
        act_title.setStyleSheet("font-weight: 700; font-size: 13px;")
        clear_hist_btn = QPushButton("Clear Activity")
        clear_hist_btn.setObjectName("SecondaryButton")
        clear_hist_btn.clicked.connect(self._clear_history)
        act_top.addWidget(act_title)
        act_top.addStretch()
        act_top.addWidget(clear_hist_btn)
        act_layout.addLayout(act_top)

        self.history_table = QTableWidget(0, 7)
        self.history_table.setHorizontalHeaderLabels(
            ["Time", "Account", "Customer", "Item", "Message", "AI Reply", "Status"]
        )
        self.history_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.history_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        self.history_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.history_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.history_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.history_table.verticalHeader().setVisible(False)
        act_layout.addWidget(self.history_table, 1)

        dash_layout.addWidget(activity_card, 1)
        self.tab_widget.addTab(tab_dash, "📊 Dashboard & Live Feed")

        # --- TAB 2: 💬 Conversations & Draft Review ---
        tab_conv = QWidget()
        conv_layout = QVBoxLayout(tab_conv)
        conv_layout.setContentsMargins(14, 12, 14, 12)
        conv_layout.setSpacing(10)

        # Filters row
        conv_filter_row = QHBoxLayout()
        conv_filter_row.setSpacing(10)
        conv_filter_row.addWidget(QLabel("<b>Account:</b>"))
        self.conv_account_filter = QComboBox()
        self.conv_account_filter.addItem("All Accounts", "ALL")
        self.conv_account_filter.currentIndexChanged.connect(self._refresh_conversations_table)
        conv_filter_row.addWidget(self.conv_account_filter)

        conv_filter_row.addWidget(QLabel("<b>Status:</b>"))
        self.conv_state_filter = QComboBox()
        self.conv_state_filter.addItems(["All States", "HUMAN_REVIEW", "READY_TO_SEND", "SENT", "FAILED"])
        self.conv_state_filter.currentIndexChanged.connect(self._refresh_conversations_table)
        conv_filter_row.addWidget(self.conv_state_filter)
        conv_filter_row.addStretch()

        btn_reload_convs = QPushButton("Refresh Chats")
        btn_reload_convs.setObjectName("SecondaryButton")
        btn_reload_convs.clicked.connect(self._refresh_conversations_table)
        conv_filter_row.addWidget(btn_reload_convs)
        conv_layout.addLayout(conv_filter_row)

        # Conversations Table
        self.conv_table = QTableWidget(0, 8)
        self.conv_table.setHorizontalHeaderLabels(
            ["Buyer", "Listing", "Account", "Latest Message", "Intent", "Lead Stage", "State", "Contact"]
        )
        self.conv_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.conv_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.conv_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.conv_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.conv_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.conv_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.conv_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.conv_table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.conv_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.conv_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.conv_table.verticalHeader().setVisible(False)
        self.conv_table.itemSelectionChanged.connect(self._on_conversation_selected)
        conv_layout.addWidget(self.conv_table, 3)

        # Conversation Inspector / Draft Action Card
        self.conv_inspector_card = QFrame()
        self.conv_inspector_card.setObjectName("ControlCard")
        insp_layout = QVBoxLayout(self.conv_inspector_card)
        insp_layout.setContentsMargins(14, 10, 14, 10)
        insp_layout.setSpacing(8)

        insp_header = QHBoxLayout()
        self.insp_title = QLabel("<b>Select a conversation above to review AI draft & customer details</b>")
        self.insp_badge = QLabel("")
        self.insp_badge.setStyleSheet("font-weight: 700; padding: 2px 8px; border-radius: 4px;")
        insp_header.addWidget(self.insp_title)
        insp_header.addStretch()
        insp_header.addWidget(self.insp_badge)
        insp_layout.addLayout(insp_header)

        draft_row = QHBoxLayout()
        draft_col = QVBoxLayout()
        draft_col.addWidget(QLabel("<b>AI Response Draft (Editable):</b>"))
        self.conv_draft_edit = QTextEdit()
        self.conv_draft_edit.setPlaceholderText("Select a conversation to edit or review AI reply...")
        self.conv_draft_edit.setMaximumHeight(75)
        draft_col.addWidget(self.conv_draft_edit)
        draft_row.addLayout(draft_col, 1)

        # Action Buttons
        act_btn_col = QVBoxLayout()
        act_btn_col.setSpacing(6)

        self.btn_approve_send = QPushButton("✅ Approve & Send")
        self.btn_approve_send.setObjectName("PrimaryButton")
        self.btn_approve_send.clicked.connect(self._on_approve_send_clicked)

        self.btn_save_draft = QPushButton("💾 Save Draft")
        self.btn_save_draft.setObjectName("SecondaryButton")
        self.btn_save_draft.clicked.connect(self._on_save_draft_clicked)

        self.btn_pause_thread = QPushButton("⏸️ Pause Thread AI")
        self.btn_pause_thread.setObjectName("SecondaryButton")
        self.btn_pause_thread.clicked.connect(self._on_pause_thread_clicked)

        self.btn_human_takeover = QPushButton("👤 Human Takeover")
        self.btn_human_takeover.setObjectName("SecondaryButton")
        self.btn_human_takeover.clicked.connect(self._on_human_takeover_clicked)

        act_btn_col.addWidget(self.btn_approve_send)
        act_btn_col.addWidget(self.btn_save_draft)
        act_btn_col.addWidget(self.btn_pause_thread)
        act_btn_col.addWidget(self.btn_human_takeover)
        draft_row.addLayout(act_btn_col)
        insp_layout.addLayout(draft_row)

        conv_layout.addWidget(self.conv_inspector_card, 2)
        self.tab_widget.addTab(tab_conv, "💬 Conversations & Drafts")

        # --- TAB 3: 🎯 Lead Pipeline (CRM) ---
        tab_leads = QWidget()
        leads_layout = QVBoxLayout(tab_leads)
        leads_layout.setContentsMargins(14, 12, 14, 12)
        leads_layout.setSpacing(10)

        lead_filters = QHBoxLayout()
        lead_filters.setSpacing(10)
        lead_filters.addWidget(QLabel("<b>Account:</b>"))
        self.lead_account_filter = QComboBox()
        self.lead_account_filter.addItem("All Accounts", "ALL")
        self.lead_account_filter.currentIndexChanged.connect(self._refresh_leads_table)
        lead_filters.addWidget(self.lead_account_filter)

        lead_filters.addWidget(QLabel("<b>Pipeline Stage:</b>"))
        self.lead_stage_filter = QComboBox()
        self.lead_stage_filter.addItems(
            ["All Stages", LeadStage.NEW.value, LeadStage.INTERESTED.value, LeadStage.QUALIFIED.value,
             LeadStage.HIGH_INTENT.value, LeadStage.CONTACTED.value, LeadStage.CLOSED.value]
        )
        self.lead_stage_filter.currentIndexChanged.connect(self._refresh_leads_table)
        lead_filters.addWidget(self.lead_stage_filter)
        lead_filters.addStretch()

        btn_refresh_leads = QPushButton("Refresh Leads")
        btn_refresh_leads.setObjectName("SecondaryButton")
        btn_refresh_leads.clicked.connect(self._refresh_leads_table)
        lead_filters.addWidget(btn_refresh_leads)
        leads_layout.addLayout(lead_filters)

        self.leads_table = QTableWidget(0, 8)
        self.leads_table.setHorizontalHeaderLabels(
            ["Customer", "Phone", "Email", "Preferred Contact", "Item", "Account", "Stage", "Captured Date"]
        )
        self.leads_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.leads_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.leads_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.leads_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.leads_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.leads_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.leads_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.leads_table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.leads_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.leads_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.leads_table.verticalHeader().setVisible(False)
        self.leads_table.itemSelectionChanged.connect(self._on_lead_selected)
        leads_layout.addWidget(self.leads_table, 3)

        # Lead Detail & Stage Action Card
        lead_action_card = QFrame()
        lead_action_card.setObjectName("ControlCard")
        lac_layout = QVBoxLayout(lead_action_card)
        lac_layout.setContentsMargins(14, 10, 14, 10)
        lac_layout.setSpacing(8)

        lac_top = QHBoxLayout()
        self.lead_detail_title = QLabel("<b>Select a lead above to update pipeline stage or customer notes</b>")
        lac_top.addWidget(self.lead_detail_title)
        lac_top.addStretch()

        lac_top.addWidget(QLabel("<b>Move Stage:</b>"))
        self.lead_stage_combo = QComboBox()
        self.lead_stage_combo.addItems([
            LeadStage.NEW.value,
            LeadStage.INTERESTED.value,
            LeadStage.QUALIFIED.value,
            LeadStage.HIGH_INTENT.value,
            LeadStage.CONTACTED.value,
            LeadStage.CLOSED.value,
        ])
        lac_top.addWidget(self.lead_stage_combo)

        self.btn_update_lead = QPushButton("💾 Update Lead")
        self.btn_update_lead.setObjectName("PrimaryButton")
        self.btn_update_lead.clicked.connect(self._on_update_lead_clicked)
        lac_top.addWidget(self.btn_update_lead)
        lac_layout.addLayout(lac_top)

        self.lead_notes_edit = QTextEdit()
        self.lead_notes_edit.setPlaceholderText("Customer notes, call follow-up details, or deal outcome...")
        self.lead_notes_edit.setMaximumHeight(65)
        lac_layout.addWidget(self.lead_notes_edit)

        leads_layout.addWidget(lead_action_card, 2)
        self.tab_widget.addTab(tab_leads, "🎯 Lead Pipeline (CRM)")

        # --- TAB 4: 🏢 Account Profiles & Verticals ---
        tab_profiles = QWidget()
        prof_layout = QVBoxLayout(tab_profiles)
        prof_layout.setContentsMargins(16, 14, 16, 14)
        prof_layout.setSpacing(12)

        prof_card = QFrame()
        prof_card.setObjectName("ControlCard")
        pc_layout = QVBoxLayout(prof_card)
        pc_layout.setContentsMargins(16, 14, 16, 14)
        pc_layout.setSpacing(10)

        # Profile selection header
        prof_sel_row = QHBoxLayout()
        prof_sel_row.setSpacing(12)
        prof_sel_row.addWidget(QLabel("<b>Facebook Account Profile:</b>"))
        self.profile_account_selector = QComboBox()
        self.profile_account_selector.setMinimumWidth(220)
        self.profile_account_selector.currentIndexChanged.connect(self._load_profile_for_selected_account)
        prof_sel_row.addWidget(self.profile_account_selector)

        prof_sel_row.addWidget(QLabel("<b>Business Vertical:</b>"))
        self.profile_vertical_combo = QComboBox()
        for v in BusinessVertical:
            self.profile_vertical_combo.addItem(v.value)
        self.profile_vertical_combo.currentTextChanged.connect(self._on_vertical_preset_changed)
        prof_sel_row.addWidget(self.profile_vertical_combo)
        prof_sel_row.addStretch()

        self.btn_save_profile = QPushButton("💾 Save Account Profile")
        self.btn_save_profile.setObjectName("PrimaryButton")
        self.btn_save_profile.clicked.connect(self._save_selected_account_profile)
        prof_sel_row.addWidget(self.btn_save_profile)
        pc_layout.addLayout(prof_sel_row)

        # Form Fields Grid
        f_grid = QGridLayout()
        f_grid.setHorizontalSpacing(16)
        f_grid.setVerticalSpacing(10)

        self.prof_business_name = QLineEdit()
        self.prof_business_name.setPlaceholderText("e.g. Lashary Auto Deals or Room Rentals")
        f_grid.addWidget(QLabel("Business Name / Shop:"), 0, 0)
        f_grid.addWidget(self.prof_business_name, 0, 1)

        self.prof_phone = QLineEdit()
        self.prof_phone.setPlaceholderText("e.g. +92 300 1234567 or (555) 234-5678")
        f_grid.addWidget(QLabel("Contact Phone / WhatsApp:"), 0, 2)
        f_grid.addWidget(self.prof_phone, 0, 3)

        self.prof_location = QLineEdit()
        self.prof_location.setPlaceholderText("e.g. Lahore Gulberg III or Austin, TX")
        f_grid.addWidget(QLabel("Pickup Location / City:"), 1, 0)
        f_grid.addWidget(self.prof_location, 1, 1)

        self.prof_email = QLineEdit()
        self.prof_email.setPlaceholderText("e.g. sales@mybusiness.com")
        f_grid.addWidget(QLabel("Contact Email:"), 1, 2)
        f_grid.addWidget(self.prof_email, 1, 3)

        self.prof_tone = QComboBox()
        self.prof_tone.addItems(["Friendly", "Professional", "Concise", "Warm", "Sales-focused", "Local business"])
        f_grid.addWidget(QLabel("Response Tone:"), 2, 0)
        f_grid.addWidget(self.prof_tone, 2, 1)

        self.prof_cta = QComboBox()
        self.prof_cta.addItems(["Call / WhatsApp", "Marketplace Chat", "Schedule Pickup", "Visit Store"])
        f_grid.addWidget(QLabel("Preferred CTA:"), 2, 2)
        f_grid.addWidget(self.prof_cta, 2, 3)

        self.prof_delivery_policy = QComboBox()
        self.prof_delivery_policy.addItems(["PICKUP_ONLY", "DELIVERY_AVAILABLE", "DELIVERY_FEE"])
        f_grid.addWidget(QLabel("Delivery Policy:"), 3, 0)
        f_grid.addWidget(self.prof_delivery_policy, 3, 1)

        self.prof_delivery_details = QLineEdit()
        self.prof_delivery_details.setPlaceholderText("e.g. $10 fee within 15km, free over $100")
        f_grid.addWidget(QLabel("Delivery Terms:"), 3, 2)
        f_grid.addWidget(self.prof_delivery_details, 3, 3)

        self.prof_price_policy = QComboBox()
        self.prof_price_policy.addItems(["FIRM", "NEGOTIABLE"])
        f_grid.addWidget(QLabel("Price Negotiation:"), 4, 0)
        f_grid.addWidget(self.prof_price_policy, 4, 1)

        self.prof_max_discount = QLineEdit()
        self.prof_max_discount.setPlaceholderText("e.g. $10 or 5% max discount")
        f_grid.addWidget(QLabel("Max Discount Allowed:"), 4, 2)
        f_grid.addWidget(self.prof_max_discount, 4, 3)

        self.prof_fallback_action = QComboBox()
        self.prof_fallback_action.addItems(["ASK_CLARIFICATION", "HUMAN_REVIEW"])
        f_grid.addWidget(QLabel("Unknown Question Action:"), 5, 0)
        f_grid.addWidget(self.prof_fallback_action, 5, 1)

        pc_layout.addLayout(f_grid)

        # Custom Instructions / Rules
        pc_layout.addWidget(QLabel("<b>Account Specific Custom Rules & Instructions:</b>"))
        self.prof_custom_rules = QTextEdit()
        self.prof_custom_rules.setPlaceholderText("Enter custom rules, allowed claims, working hours, or deposit guidelines...")
        self.prof_custom_rules.setMaximumHeight(85)
        pc_layout.addWidget(self.prof_custom_rules)

        prof_layout.addWidget(prof_card)
        prof_layout.addStretch()
        self.tab_widget.addTab(tab_profiles, "🏢 Account Profiles & Verticals")

        # --- TAB 5: ⚙️ Safety & AI Settings ---
        tab_settings = QWidget()
        settings_layout = QVBoxLayout(tab_settings)
        settings_layout.setContentsMargins(16, 14, 16, 14)
        settings_layout.setSpacing(12)

        # Quick preset strip (retains backward compatibility widgets)
        quick_card = QFrame()
        quick_card.setObjectName("ControlCard")
        quick_layout = QVBoxLayout(quick_card)
        quick_layout.setContentsMargins(14, 12, 14, 12)
        quick_layout.setSpacing(8)

        config_row = QHBoxLayout()
        config_row.setSpacing(14)
        self.all_accounts_checkbox = QCheckBox("Monitor all linked accounts")
        self.all_accounts_checkbox.setChecked(True)
        self.all_accounts_checkbox.stateChanged.connect(self._on_all_accounts_toggled)

        self.toggle_accounts_btn = QPushButton("Select Profiles...")
        self.toggle_accounts_btn.setObjectName("SecondaryButton")
        self.toggle_accounts_btn.setFixedHeight(30)
        self.toggle_accounts_btn.clicked.connect(self._toggle_accounts_list)

        config_row.addWidget(QLabel("<b>Account Selection:</b>"))
        config_row.addWidget(self.all_accounts_checkbox)
        config_row.addWidget(self.toggle_accounts_btn)
        config_row.addSpacing(20)

        config_row.addWidget(QLabel("<b>Global Prompt Preset:</b>"))
        self.prompt_preset_combo = QComboBox()
        self.prompt_preset_combo.addItems(list(PROMPT_PRESETS.keys()) + ["Custom"])
        self.prompt_preset_combo.currentTextChanged.connect(self._on_preset_changed)
        self.prompt_preset_combo.setMinimumWidth(190)
        config_row.addWidget(self.prompt_preset_combo)

        self.preset_badge = QLabel("💡 Confirms availability & local pickup")
        self.preset_badge.setStyleSheet("color: #94A3B8; font-size: 12px;")
        config_row.addWidget(self.preset_badge)
        config_row.addStretch()
        quick_layout.addLayout(config_row)

        self.accounts_scroll = QScrollArea()
        self.accounts_scroll.setWidgetResizable(True)
        self.accounts_scroll.setMaximumHeight(85)
        self.accounts_scroll.setFrameShape(QFrame.NoFrame)
        self.accounts_container = QWidget()
        self.accounts_list_layout = QVBoxLayout(self.accounts_container)
        self.accounts_list_layout.setContentsMargins(0, 0, 0, 0)
        self.accounts_list_layout.setSpacing(4)
        self.accounts_scroll.setWidget(self.accounts_container)
        self.accounts_scroll.setVisible(False)
        quick_layout.addWidget(self.accounts_scroll)

        self.custom_instructions = QTextEdit()
        self.custom_instructions.setPlaceholderText("Optional global prompt instructions (e.g. pickup address, cash/Zelle terms)...")
        self.custom_instructions.setMaximumHeight(65)
        self.custom_instructions.textChanged.connect(self._save_settings)
        quick_layout.addWidget(self.custom_instructions)
        settings_layout.addWidget(quick_card)

        # AI Engine Card
        ai_engine_card = QFrame()
        ai_engine_card.setObjectName("ControlCard")
        ai_eng_layout = QVBoxLayout(ai_engine_card)
        ai_eng_layout.setContentsMargins(14, 12, 14, 12)
        ai_eng_layout.setSpacing(8)

        ai_eng_title = QLabel("AI Engine & Google Gemini API")
        ai_eng_title.setStyleSheet("font-weight: 700; font-size: 13px; color: #38BDF8;")
        ai_eng_layout.addWidget(ai_eng_title)

        api_row = QHBoxLayout()
        api_row.setSpacing(8)
        self.api_key_input = QLineEdit()
        self.api_key_input.setPlaceholderText("Paste Gemini API Key (leave blank for built-in free assistant)")
        self.api_key_input.setEchoMode(QLineEdit.Password)
        self.api_key_input.textChanged.connect(self._save_settings)

        self.toggle_key_btn = QPushButton("👁")
        self.toggle_key_btn.setFixedSize(32, 32)
        self.toggle_key_btn.setToolTip("Show / Hide API key")
        self.toggle_key_btn.clicked.connect(self._toggle_api_key_visibility)

        self.test_api_btn = QPushButton("Test Connection")
        self.test_api_btn.setObjectName("SecondaryButton")
        self.test_api_btn.setFixedHeight(32)
        self.test_api_btn.clicked.connect(self._test_api_key)

        self.ai_model_combo = QComboBox()
        self.ai_model_combo.addItems(["gemini-1.5-flash", "gemini-2.0-flash", "gemini-1.5-pro"])
        self.ai_model_combo.currentTextChanged.connect(self._save_settings)

        api_row.addWidget(QLabel("Gemini API Key:"))
        api_row.addWidget(self.api_key_input, 1)
        api_row.addWidget(self.toggle_key_btn)
        api_row.addWidget(self.test_api_btn)
        api_row.addSpacing(12)
        api_row.addWidget(QLabel("Model:"))
        api_row.addWidget(self.ai_model_combo)
        ai_eng_layout.addLayout(api_row)
        settings_layout.addWidget(ai_engine_card)

        # Anti-Ban Safety Controls Card
        safety_card = QFrame()
        safety_card.setObjectName("ControlCard")
        safety_layout = QVBoxLayout(safety_card)
        safety_layout.setContentsMargins(14, 12, 14, 12)
        safety_layout.setSpacing(8)

        safety_title = QLabel("Anti-Ban Safety & Pacing Controls")
        safety_title.setStyleSheet("font-weight: 700; font-size: 13px; color: #10B981;")
        safety_layout.addWidget(safety_title)

        safety_grid = QGridLayout()
        safety_grid.setHorizontalSpacing(16)
        safety_grid.setVerticalSpacing(8)

        self.max_replies_spin = QSpinBox()
        self.max_replies_spin.setRange(1, 100)
        self.max_replies_spin.setValue(20)
        self.max_replies_spin.valueChanged.connect(self._save_settings)

        self.buyer_cooldown_spin = QSpinBox()
        self.buyer_cooldown_spin.setRange(5, 600)
        self.buyer_cooldown_spin.setValue(30)
        self.buyer_cooldown_spin.setSuffix(" s")
        self.buyer_cooldown_spin.valueChanged.connect(self._save_settings)

        self.typing_delay_spin = QSpinBox()
        self.typing_delay_spin.setRange(1, 15)
        self.typing_delay_spin.setValue(4)
        self.typing_delay_spin.setSuffix(" s")
        self.typing_delay_spin.valueChanged.connect(self._save_settings)

        self.check_interval_spin = QSpinBox()
        self.check_interval_spin.setRange(15, 600)
        self.check_interval_spin.setValue(45)
        self.check_interval_spin.setSuffix(" s")
        self.check_interval_spin.valueChanged.connect(self._save_settings)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Auto Send", "Review Mode (Draft)"])
        self.mode_combo.currentTextChanged.connect(self._save_settings)

        self.tts_checkbox = QCheckBox("Enable voice (TTS) audio alerts for inquiries & leads")
        self.tts_checkbox.setChecked(True)
        self.tts_checkbox.stateChanged.connect(self._save_settings)

        safety_grid.addWidget(QLabel("Max replies / hr per account:"), 0, 0)
        safety_grid.addWidget(self.max_replies_spin, 0, 1)
        safety_grid.addWidget(QLabel("Buyer cooldown:"), 0, 2)
        safety_grid.addWidget(self.buyer_cooldown_spin, 0, 3)

        safety_grid.addWidget(QLabel("Human typing delay:"), 1, 0)
        safety_grid.addWidget(self.typing_delay_spin, 1, 1)
        safety_grid.addWidget(QLabel("Inbox check frequency:"), 1, 2)
        safety_grid.addWidget(self.check_interval_spin, 1, 3)

        safety_grid.addWidget(QLabel("Execution Mode:"), 2, 0)
        safety_grid.addWidget(self.mode_combo, 2, 1)
        safety_grid.addWidget(self.tts_checkbox, 2, 2, 1, 2)
        safety_layout.addLayout(safety_grid)

        settings_layout.addWidget(safety_card)
        settings_layout.addStretch()

        self.tab_widget.addTab(tab_settings, "⚙️ Safety & AI Settings")

        main_layout.addWidget(self.tab_widget, 1)

    def _create_metric_card(self, title: str, initial_value: str, color_hex: str) -> QFrame:
        card = QFrame()
        card.setObjectName("ControlCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        val_lbl = QLabel(initial_value)
        val_lbl.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {color_hex};")
        title_lbl = QLabel(title)
        title_lbl.setObjectName("SubHeaderLabel")
        title_lbl.setStyleSheet("font-size: 11px; font-weight: 600;")

        layout.addWidget(val_lbl)
        layout.addWidget(title_lbl)
        card.setProperty("val_label", val_lbl)
        return card

    def _load_settings(self):
        """Load persistent settings into UI controls."""
        settings = AutoReplyStorage.load_settings()
        self.custom_instructions.setPlainText(str(settings.get("custom_instructions", "")))
        self.max_replies_spin.setValue(int(settings.get("max_replies_per_hour", 20) or 20))
        self.buyer_cooldown_spin.setValue(int(settings.get("buyer_cooldown_seconds", 30) or 30))
        self.typing_delay_spin.setValue(int(settings.get("reply_delay_seconds", 4) or 4))
        self.check_interval_spin.setValue(int(settings.get("check_interval_seconds", 45) or 45))
        self.tts_checkbox.setChecked(bool(settings.get("tts_alerts", True)))

        mode_text = "Review Mode (Draft)" if settings.get("execution_mode") == "REVIEW" else "Auto Send"
        self.mode_combo.setCurrentText(mode_text)

        model_text = str(settings.get("ai_model", "gemini-1.5-flash"))
        idx = self.ai_model_combo.findText(model_text)
        if idx >= 0:
            self.ai_model_combo.setCurrentIndex(idx)

        preset_text = str(settings.get("prompt_preset", "Friendly Sales Rep"))
        p_idx = self.prompt_preset_combo.findText(preset_text)
        if p_idx >= 0:
            self.prompt_preset_combo.setCurrentIndex(p_idx)
        self._on_preset_changed(preset_text)

        api_key = AutoReplyStorage.get_effective_api_key()
        self.api_key_input.setText(api_key)

        selected_ids = settings.get("selected_account_ids", [])
        self.all_accounts_checkbox.setChecked(len(selected_ids) == 0)

    def _save_settings(self):
        """Persist UI controls into storage."""
        exec_mode = "REVIEW" if "Review" in self.mode_combo.currentText() else "AUTO"
        payload = {
            "custom_instructions": self.custom_instructions.toPlainText(),
            "max_replies_per_hour": self.max_replies_spin.value(),
            "buyer_cooldown_seconds": self.buyer_cooldown_spin.value(),
            "reply_delay_seconds": self.typing_delay_spin.value(),
            "check_interval_seconds": self.check_interval_spin.value(),
            "tts_alerts": self.tts_checkbox.isChecked(),
            "execution_mode": exec_mode,
            "ai_model": self.ai_model_combo.currentText(),
            "custom_api_key": self.api_key_input.text().strip(),
            "prompt_preset": self.prompt_preset_combo.currentText(),
            "selected_account_ids": self._get_selected_account_ids(),
        }
        AutoReplyStorage.save_settings(payload)
        self._refresh_kpi_badges()
        self.workspace_changed.emit()

    def _get_selected_account_ids(self) -> list[str]:
        if self.all_accounts_checkbox.isChecked():
            return []
        selected = []
        for i in range(self.accounts_list_layout.count()):
            widget = self.accounts_list_layout.itemAt(i).widget()
            if isinstance(widget, QCheckBox) and widget.isChecked():
                acc_id = widget.property("account_id")
                if acc_id:
                    selected.append(str(acc_id))
        return selected

    def _refresh_accounts(self):
        """Populate accounts checklist."""
        while self.accounts_list_layout.count():
            child = self.accounts_list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        accounts = AccountStorage.load_accounts()
        settings = AutoReplyStorage.load_settings()
        selected_ids = set(settings.get("selected_account_ids", []))

        for acc in accounts:
            cb = QCheckBox(f"{acc.name or acc.email} ({acc.id})")
            cb.setProperty("account_id", str(acc.id))
            cb.setChecked(str(acc.id) in selected_ids or self.all_accounts_checkbox.isChecked())
            cb.stateChanged.connect(self._save_settings)
            self.accounts_list_layout.addWidget(cb)

        self._refresh_kpi_badges()

    def _refresh_account_selectors(self):
        """Populate account filter dropdowns in dashboard, convs, leads, and profiles tabs."""
        accounts = AccountStorage.load_accounts()

        for combo in (self.dash_account_filter, self.conv_account_filter, self.lead_account_filter):
            current = combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            combo.addItem("All Accounts", "ALL")
            for acc in accounts:
                name = acc.name or acc.email or f"Account {acc.id}"
                combo.addItem(f"{name} ({acc.id})", str(acc.id))
            idx = combo.findData(current)
            combo.setCurrentIndex(idx if idx >= 0 else 0)
            combo.blockSignals(False)

        # Profile selector (single account selection)
        current_prof_acc = self.profile_account_selector.currentData()
        self.profile_account_selector.blockSignals(True)
        self.profile_account_selector.clear()
        for acc in accounts:
            name = acc.name or acc.email or f"Account {acc.id}"
            self.profile_account_selector.addItem(f"{name} ({acc.id})", str(acc.id))
        p_idx = self.profile_account_selector.findData(current_prof_acc)
        self.profile_account_selector.setCurrentIndex(p_idx if p_idx >= 0 else 0)
        self.profile_account_selector.blockSignals(False)

    def _on_all_accounts_toggled(self, state: int):
        is_all = (state == Qt.Checked)
        self.accounts_scroll.setVisible(not is_all)
        self.toggle_accounts_btn.setText("Select Profiles..." if is_all else "Hide Profiles")
        self._save_settings()

    def _toggle_accounts_list(self):
        is_vis = self.accounts_scroll.isVisible()
        self.accounts_scroll.setVisible(not is_vis)
        self.toggle_accounts_btn.setText("Hide Profiles" if not is_vis else "Select Profiles...")

    def _on_preset_changed(self, preset_name: str):
        preset_descriptions = {
            "Friendly Sales Rep": "💡 Confirms availability & local pickup",
            "Firm Price & Quick Pickup": "💡 Firm price, non-negotiable & pickup time",
            "Delivery & Store Inquiries": "💡 Store info, pickup hours & delivery details",
            "Custom": "💡 Using custom user instructions",
        }
        self.preset_badge.setText(preset_descriptions.get(preset_name, "💡 Custom response instructions"))
        if preset_name in PROMPT_PRESETS:
            self.custom_instructions.setPlainText(PROMPT_PRESETS[preset_name])
            self._save_settings()

    def _toggle_api_key_visibility(self):
        if self.api_key_input.echoMode() == QLineEdit.Password:
            self.api_key_input.setEchoMode(QLineEdit.Normal)
            self.toggle_key_btn.setText("🔒")
        else:
            self.api_key_input.setEchoMode(QLineEdit.Password)
            self.toggle_key_btn.setText("👁")

    def _test_api_key(self):
        key = self.api_key_input.text().strip()
        model = self.ai_model_combo.currentText()
        if not key:
            QMessageBox.information(
                self,
                "API Key Missing",
                "Please enter a Gemini API key to test. When left empty, the intelligent rule-based fallback engine is used.",
            )
            return

        self.status_label.setText("Testing API connection...")
        ok, msg = AIReplyService.test_api_connection(key, model=model)
        if ok:
            QMessageBox.information(self, "API Test Succeeded", msg)
            self.status_label.setText("Gemini API connection verified!")
        else:
            QMessageBox.warning(self, "API Test Failed", msg)
            self.status_label.setText("API test failed. Rule fallback will be used if enabled.")
        self._refresh_kpi_badges()

    def _refresh_all_views(self):
        self._refresh_dashboard_metrics()
        self._refresh_history_table()
        self._refresh_conversations_table()
        self._refresh_leads_table()
        self._refresh_kpi_badges()

    def _refresh_dashboard_metrics(self):
        """Update top 9 metrics cards based on selected filter."""
        acc_filter = self.dash_account_filter.currentData()
        metrics = AutoReplyStorage.get_dashboard_metrics(account_id=acc_filter)

        def _set_val(card, val):
            lbl = card.property("val_label")
            if lbl:
                lbl.setText(str(val))

        _set_val(self.metric_active_convs, metrics.get("active_conversations", 0))
        _set_val(self.metric_msgs_today, metrics.get("messages_today", 0))
        _set_val(self.metric_ai_replies, metrics.get("ai_replies_today", 0))
        _set_val(self.metric_human_review, metrics.get("human_review", 0))
        _set_val(self.metric_qualified_leads, metrics.get("qualified_leads", 0))
        _set_val(self.metric_high_intent, metrics.get("high_intent_leads", 0))
        _set_val(self.metric_calls_requested, metrics.get("calls_requested", 0))
        _set_val(self.metric_contacts_captured, metrics.get("contacts_captured", 0))
        _set_val(self.metric_failed_replies, metrics.get("failed_replies", 0))

    def _refresh_kpi_badges(self):
        """Update top hero card status badges."""
        is_running = self._runner is not None and self._runner.is_active()
        if is_running:
            self.kpi_status.setText("Service: 🟢 Active (Polling)")
            self.kpi_status.setStyleSheet("font-weight: 700; font-size: 13px; color: #10B981;")
        else:
            self.kpi_status.setText("Service: ⚪ Idle")
            self.kpi_status.setStyleSheet("font-weight: 700; font-size: 13px; color: #94A3B8;")

        today_count = AutoReplyStorage.get_today_reply_count()
        self.kpi_replies_today.setText(f"💬 Replies Today: {today_count}")

        all_accounts = AccountStorage.load_accounts()
        sel = self._get_selected_account_ids()
        monitored_count = len(sel) if sel else len(all_accounts)
        self.kpi_accounts_count.setText(f"👥 Active Profiles: {monitored_count}")

        api_key = AutoReplyStorage.get_effective_api_key()
        if api_key:
            model = self.ai_model_combo.currentText()
            self.kpi_ai_mode.setText(f"✨ AI Engine: {model}")
            self.kpi_ai_mode.setStyleSheet("font-weight: 700; font-size: 13px; color: #38BDF8;")
        else:
            self.kpi_ai_mode.setText("✨ AI Engine: Smart Assistant (Free)")
            self.kpi_ai_mode.setStyleSheet("font-weight: 700; font-size: 13px; color: #FCD34D;")

    def _on_dash_filter_changed(self):
        self._refresh_dashboard_metrics()
        self._refresh_history_table()

    def _refresh_history_table(self):
        """Load interaction history into dashboard table."""
        history = AutoReplyStorage.load_history()
        acc_filter = self.dash_account_filter.currentData()
        if acc_filter and acc_filter != "ALL":
            history = [h for h in history if str(h.get("account_id")) == str(acc_filter)]

        self.history_table.setRowCount(0)
        for row, item in enumerate(history[:60]):
            self.history_table.insertRow(row)

            ts_str = str(item.get("timestamp", ""))
            try:
                dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                display_time = dt.strftime("%H:%M:%S")
            except Exception:
                display_time = ts_str[:8]

            self.history_table.setItem(row, 0, QTableWidgetItem(display_time))
            self.history_table.setItem(row, 1, QTableWidgetItem(str(item.get("account_name", ""))))
            self.history_table.setItem(row, 2, QTableWidgetItem(str(item.get("customer_name", "Buyer"))))
            self.history_table.setItem(row, 3, QTableWidgetItem(str(item.get("listing_title", "")[:25])))
            self.history_table.setItem(row, 4, QTableWidgetItem(str(item.get("customer_message", "")[:45])))
            self.history_table.setItem(row, 5, QTableWidgetItem(str(item.get("reply_text", "")[:50])))
            self.history_table.setItem(row, 6, QTableWidgetItem(str(item.get("status", "SENT"))))

    def _refresh_conversations_table(self):
        """Load conversations into Tab 2."""
        acc_filter = self.conv_account_filter.currentData()
        state_filter = self.conv_state_filter.currentText()
        if state_filter == "All States":
            state_filter = None

        convs = AutoReplyStorage.load_conversations(
            account_id=acc_filter if acc_filter != "ALL" else None,
            state=state_filter,
        )

        self.conv_table.setRowCount(0)
        for row, c in enumerate(convs):
            self.conv_table.insertRow(row)
            cid = str(c.get("conversation_id"))

            buyer_item = QTableWidgetItem(str(c.get("customer_name", "Buyer")))
            buyer_item.setData(Qt.UserRole, cid)
            self.conv_table.setItem(row, 0, buyer_item)
            self.conv_table.setItem(row, 1, QTableWidgetItem(str(c.get("listing_title", "")[:25])))
            self.conv_table.setItem(row, 2, QTableWidgetItem(str(c.get("account_name", ""))))
            self.conv_table.setItem(row, 3, QTableWidgetItem(str(c.get("latest_message", "")[:45])))
            self.conv_table.setItem(row, 4, QTableWidgetItem(str(c.get("intent", "GENERAL"))))
            self.conv_table.setItem(row, 5, QTableWidgetItem(str(c.get("lead_score", "NEW"))))

            state_val = str(c.get("state", "NEW_MESSAGE"))
            state_item = QTableWidgetItem(state_val)
            if state_val == "HUMAN_REVIEW":
                state_item.setForeground(Qt.red)
            elif state_val == "SENT":
                state_item.setForeground(Qt.green)
            self.conv_table.setItem(row, 6, state_item)

            contact = c.get("captured_contact") or {}
            contact_str = contact.get("phone") or contact.get("email") or ""
            self.conv_table.setItem(row, 7, QTableWidgetItem(contact_str))

    def _on_conversation_selected(self):
        """Inspect selected conversation."""
        row = self.conv_table.currentRow()
        if row < 0:
            return
        cid_item = self.conv_table.item(row, 0)
        if not cid_item:
            return
        cid = cid_item.data(Qt.UserRole)
        self._selected_conv_id = cid

        convs = AutoReplyStorage.load_conversations()
        record = next((c for c in convs if str(c.get("conversation_id")) == cid), None)
        if not record:
            return

        buyer = record.get("customer_name", "Buyer")
        item = record.get("listing_title", "Item")
        intent = record.get("intent", "GENERAL")
        state = record.get("state", "NEW_MESSAGE")
        score = record.get("lead_score", "NEW")

        self.insp_title.setText(f"<b>Chat with {buyer}</b> &bull; {item} ({record.get('account_name', '')})")
        self.insp_badge.setText(f"[{intent}] | Stage: {score} | State: {state}")
        if state == "HUMAN_REVIEW":
            self.insp_badge.setStyleSheet("color: #EF4444; font-weight: 700; background-color: #3B1212; padding: 2px 8px; border-radius: 4px;")
        else:
            self.insp_badge.setStyleSheet("color: #38BDF8; font-weight: 700; background-color: #0C2942; padding: 2px 8px; border-radius: 4px;")

        self.conv_draft_edit.setPlainText(str(record.get("ai_draft", "") or record.get("last_reply_sent", "")))
        is_paused = bool(record.get("ai_paused", False))
        self.btn_pause_thread.setText("▶️ Resume AI" if is_paused else "⏸️ Pause Thread AI")

    def _on_approve_send_clicked(self):
        """Approve AI draft and mark as ready to send or sent."""
        if not self._selected_conv_id:
            return
        draft_text = self.conv_draft_edit.toPlainText().strip()
        if not draft_text:
            QMessageBox.warning(self, "Draft Empty", "Please write or generate a draft reply before approving.")
            return

        AutoReplyStorage.update_conversation_state(
            self._selected_conv_id.split("_")[-1],
            ConversationState.READY_TO_SEND.value,
            ai_draft=draft_text,
        )
        self.status_label.setText("Draft approved for sending.")
        self._refresh_conversations_table()
        self._refresh_dashboard_metrics()

    def _on_save_draft_clicked(self):
        """Save edited draft to conversation record."""
        if not self._selected_conv_id:
            return
        draft_text = self.conv_draft_edit.toPlainText().strip()
        AutoReplyStorage.update_conversation_state(
            self._selected_conv_id.split("_")[-1],
            ConversationState.GENERATING.value,
            ai_draft=draft_text,
        )
        self.status_label.setText("Draft saved.")
        self._refresh_conversations_table()

    def _on_pause_thread_clicked(self):
        """Toggle pause AI for this specific thread."""
        if not self._selected_conv_id:
            return
        thread_id = self._selected_conv_id.split("_")[-1]
        convs = AutoReplyStorage.load_conversations()
        record = next((c for c in convs if str(c.get("conversation_id")) == self._selected_conv_id), None)
        if not record:
            return
        current_pause = bool(record.get("ai_paused", False))
        new_pause = not current_pause
        AutoReplyStorage.update_conversation_state(thread_id, record.get("state", "NEW_MESSAGE"), ai_paused=new_pause)
        self.btn_pause_thread.setText("▶️ Resume AI" if new_pause else "⏸️ Pause Thread AI")
        self.status_label.setText(f"AI {'paused' if new_pause else 'resumed'} for this thread.")
        self._refresh_conversations_table()

    def _on_human_takeover_clicked(self):
        """Seller takes over conversation directly."""
        if not self._selected_conv_id:
            return
        thread_id = self._selected_conv_id.split("_")[-1]
        AutoReplyStorage.update_conversation_state(
            thread_id,
            ConversationState.HUMAN_REVIEW.value,
            ai_paused=True,
            ai_draft="[Handled by Human Seller]",
        )
        self.btn_pause_thread.setText("▶️ Resume AI")
        self.status_label.setText("Conversation marked as Human Takeover.")
        self._refresh_conversations_table()
        self._refresh_dashboard_metrics()

    def _refresh_leads_table(self):
        """Load leads into CRM pipeline table."""
        acc_filter = self.lead_account_filter.currentData()
        stage_filter = self.lead_stage_filter.currentText()
        if stage_filter == "All Stages":
            stage_filter = None

        leads = AutoReplyStorage.load_leads(
            account_id=acc_filter if acc_filter != "ALL" else None,
            stage=stage_filter,
        )

        self.leads_table.setRowCount(0)
        for row, lead in enumerate(leads):
            self.leads_table.insertRow(row)
            lid = str(lead.get("lead_id"))

            name_item = QTableWidgetItem(str(lead.get("customer_name", "Buyer")))
            name_item.setData(Qt.UserRole, lid)
            self.leads_table.setItem(row, 0, name_item)
            self.leads_table.setItem(row, 1, QTableWidgetItem(str(lead.get("phone", ""))))
            self.leads_table.setItem(row, 2, QTableWidgetItem(str(lead.get("email", ""))))
            self.leads_table.setItem(row, 3, QTableWidgetItem(str(lead.get("preferred_contact", "Marketplace Chat"))))
            self.leads_table.setItem(row, 4, QTableWidgetItem(str(lead.get("listing_title", "")[:25])))
            self.leads_table.setItem(row, 5, QTableWidgetItem(str(lead.get("account_name", ""))))

            stage_val = str(lead.get("stage", "NEW"))
            stage_item = QTableWidgetItem(stage_val)
            if stage_val == "HIGH INTENT":
                stage_item.setForeground(Qt.magenta)
            elif stage_val == "QUALIFIED":
                stage_item.setForeground(Qt.yellow)
            elif stage_val == "CLOSED":
                stage_item.setForeground(Qt.green)
            self.leads_table.setItem(row, 6, stage_item)

            ts = str(lead.get("created_at", ""))[:10]
            self.leads_table.setItem(row, 7, QTableWidgetItem(ts))

    def _on_lead_selected(self):
        row = self.leads_table.currentRow()
        if row < 0:
            return
        item = self.leads_table.item(row, 0)
        if not item:
            return
        lid = item.data(Qt.UserRole)
        self._selected_lead_id = lid

        leads = AutoReplyStorage.load_leads()
        lead = next((l for l in leads if str(l.get("lead_id")) == lid), None)
        if not lead:
            return

        name = lead.get("customer_name", "Buyer")
        phone = lead.get("phone", "No phone")
        self.lead_detail_title.setText(f"<b>Lead: {name}</b> ({phone}) &bull; {lead.get('listing_title', '')}")
        self.lead_notes_edit.setPlainText(str(lead.get("notes", "")))

        stage_text = str(lead.get("stage", LeadStage.NEW.value))
        s_idx = self.lead_stage_combo.findText(stage_text)
        if s_idx >= 0:
            self.lead_stage_combo.setCurrentIndex(s_idx)

    def _on_update_lead_clicked(self):
        if not self._selected_lead_id:
            return
        new_stage = self.lead_stage_combo.currentText()
        notes = self.lead_notes_edit.toPlainText().strip()
        AutoReplyStorage.update_lead_stage(self._selected_lead_id, stage=new_stage, notes=notes)
        self.status_label.setText("Lead updated successfully.")
        self._refresh_leads_table()
        self._refresh_dashboard_metrics()

    def _on_vertical_preset_changed(self, vertical_name: str):
        """Update form guidelines based on selected vertical template."""
        if vertical_name == BusinessVertical.ROOM_RENTAL.value:
            self.prof_cta.setCurrentText("Call / WhatsApp")
            self.prof_delivery_policy.setCurrentText("PICKUP_ONLY")
            if not self.prof_custom_rules.toPlainText():
                self.prof_custom_rules.setPlainText(
                    "- Confirm room is available for rent.\n"
                    "- State monthly rent and that utilities/deposit terms will be shared on viewing.\n"
                    "- Ask when they can come for an in-person viewing."
                )
        elif vertical_name == BusinessVertical.VEHICLES.value:
            self.prof_cta.setCurrentText("Call / WhatsApp")
            self.prof_price_policy.setCurrentText("FIRM")
            if not self.prof_custom_rules.toPlainText():
                self.prof_custom_rules.setPlainText(
                    "- Confirm vehicle is available for inspection.\n"
                    "- Invite buyer to schedule a test drive.\n"
                    "- State clean title and maintenance records are available on inspection."
                )
        elif vertical_name == BusinessVertical.ELECTRONICS.value:
            self.prof_price_policy.setCurrentText("FIRM")
            self.prof_delivery_policy.setCurrentText("PICKUP_ONLY")
        elif vertical_name == BusinessVertical.ECOMMERCE.value:
            self.prof_delivery_policy.setCurrentText("DELIVERY_AVAILABLE")

    def _load_profile_for_selected_account(self):
        """Load account-specific profile into Tab 4 form."""
        acc_id = self.profile_account_selector.currentData()
        if not acc_id:
            return
        prof = AutoReplyStorage.get_account_profile(str(acc_id))
        self.prof_business_name.setText(prof.business_name)
        self.prof_phone.setText(prof.phone)
        self.prof_email.setText(prof.email)
        self.prof_location.setText(prof.location)
        self.prof_delivery_details.setText(prof.delivery_details)
        self.prof_max_discount.setText(prof.max_discount)
        self.prof_custom_rules.setPlainText(prof.custom_rules)

        v_idx = self.profile_vertical_combo.findText(prof.vertical)
        if v_idx >= 0:
            self.profile_vertical_combo.setCurrentIndex(v_idx)
        t_idx = self.prof_tone.findText(prof.tone)
        if t_idx >= 0:
            self.prof_tone.setCurrentIndex(t_idx)
        cta_idx = self.prof_cta.findText(prof.preferred_cta)
        if cta_idx >= 0:
            self.prof_cta.setCurrentIndex(cta_idx)
        del_idx = self.prof_delivery_policy.findText(prof.delivery_policy)
        if del_idx >= 0:
            self.prof_delivery_policy.setCurrentIndex(del_idx)
        p_idx = self.prof_price_policy.findText(prof.price_policy)
        if p_idx >= 0:
            self.prof_price_policy.setCurrentIndex(p_idx)
        fb_idx = self.prof_fallback_action.findText(prof.fallback_action)
        if fb_idx >= 0:
            self.prof_fallback_action.setCurrentIndex(fb_idx)

    def _save_selected_account_profile(self):
        """Save account-specific profile to storage."""
        acc_id = self.profile_account_selector.currentData()
        if not acc_id:
            return
        profile = AccountProfile(
            account_id=str(acc_id),
            business_name=self.prof_business_name.text().strip(),
            vertical=self.profile_vertical_combo.currentText(),
            location=self.prof_location.text().strip(),
            phone=self.prof_phone.text().strip(),
            email=self.prof_email.text().strip(),
            preferred_cta=self.prof_cta.currentText(),
            tone=self.prof_tone.currentText(),
            delivery_policy=self.prof_delivery_policy.currentText(),
            delivery_details=self.prof_delivery_details.text().strip(),
            price_policy=self.prof_price_policy.currentText(),
            max_discount=self.prof_max_discount.text().strip(),
            fallback_action=self.prof_fallback_action.currentText(),
            custom_rules=self.prof_custom_rules.toPlainText().strip(),
        )
        AutoReplyStorage.save_account_profile(str(acc_id), profile)
        QMessageBox.information(
            self,
            "Profile Saved",
            f"Account profile for {self.profile_account_selector.currentText()} saved successfully.",
        )
        self.status_label.setText(f"Profile saved for {self.profile_account_selector.currentText()}.")

    def _clear_history(self):
        if QMessageBox.question(self, "Clear History", "Remove all auto-reply activity records?") == QMessageBox.Yes:
            AutoReplyStorage.clear_history()
            self._refresh_all_views()

    def _on_periodic_refresh(self):
        self._refresh_kpi_badges()
        self._refresh_dashboard_metrics()

    def start_monitoring(self):
        """Launch background auto-reply thread."""
        self._save_settings()
        accounts = AccountStorage.load_accounts()
        if not accounts:
            QMessageBox.warning(
                self,
                "No Accounts Available",
                "Please add or import Facebook accounts in the Accounts tab before starting auto-reply.",
            )
            return

        if self._runner and self._runner.is_active():
            return

        self._runner = AutoReplyRunner(self)
        self._runner.set_target_accounts(self._get_selected_account_ids())

        # Connect signals
        self._runner.signals.status_updated.connect(self._on_runner_status)
        self._runner.signals.inquiry_found.connect(self._on_inquiry_found)
        self._runner.signals.reply_sent.connect(self._on_reply_sent)
        self._runner.signals.account_restricted.connect(self._on_account_restricted)
        self._runner.signals.rate_limit_hit.connect(self._on_rate_limit_hit)
        self._runner.signals.error_occurred.connect(self._on_runner_error)
        self._runner.signals.runner_stopped.connect(self._on_runner_stopped)
        self._runner.signals.lead_captured.connect(self._on_lead_captured)
        self._runner.signals.conversation_updated.connect(self._on_conversation_updated)
        self._runner.signals.human_escalation.connect(self._on_human_escalation)

        self._runner.start()
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self._refresh_kpi_badges()
        self.status_label.setText("AI Auto Reply & Lead Intelligence service active. Polling inboxes...")

        if self.tts_checkbox.isChecked():
            VoiceAlertService.get_instance().notify("info", "AI Auto Reply service started.")

    def stop_monitoring(self):
        """Stop background runner thread."""
        if self._runner:
            self.status_label.setText("Stopping AI Auto Reply service...")
            self._runner.stop()
            self._runner.wait(3000)

        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self._refresh_kpi_badges()
        self.status_label.setText("AI Auto Reply service stopped.")

        if self.tts_checkbox.isChecked():
            VoiceAlertService.get_instance().notify("info", "AI Auto Reply stopped.")

    def _on_runner_status(self, message: str):
        self.status_label.setText(message)

    def _on_inquiry_found(self, payload: dict):
        buyer = payload.get("customer_name", "Buyer")
        acc = payload.get("account_name", "")
        self.status_label.setText(f"💬 Found inquiry from {buyer} on {acc}. Formulating context-aware reply...")

    def _on_reply_sent(self, entry: dict):
        self._refresh_all_views()
        buyer = entry.get("customer_name", "Buyer")
        acc = entry.get("account_name", "")
        self.status_label.setText(f"Replied to {buyer} on {acc} successfully.")

    def _on_lead_captured(self, lead_dict: dict):
        self._refresh_leads_table()
        self._refresh_dashboard_metrics()

    def _on_conversation_updated(self, conv_dict: dict):
        self._refresh_conversations_table()
        self._refresh_dashboard_metrics()

    def _on_human_escalation(self, account_id: str, thread_id: str, reason: str):
        self.status_label.setText(f"⚠️ Human review required on {account_id}: {reason}")
        self._refresh_all_views()

    def _on_account_restricted(self, account_id: str, reason: str):
        self.status_label.setText(f"⚠️ Account {account_id} checkpoint/restriction: {reason}")
        self._refresh_kpi_badges()

    def _on_rate_limit_hit(self, account_id: str, reason: str):
        self.status_label.setText(f"⏳ Rate limit for {account_id}: {reason}")

    def _on_runner_error(self, account_id: str, error_message: str):
        self.status_label.setText(f"⚠️ {error_message}")
        self._refresh_kpi_badges()

    def _on_runner_stopped(self):
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self._refresh_kpi_badges()

    def refresh(self):
        self._refresh_accounts()
        self._refresh_account_selectors()
        self._refresh_all_views()

    def closeEvent(self, event):
        if hasattr(self, "_refresh_timer") and self._refresh_timer.isActive():
            self._refresh_timer.stop()
        if self._runner and self._runner.is_active():
            self._runner.stop()
        super().closeEvent(event)
