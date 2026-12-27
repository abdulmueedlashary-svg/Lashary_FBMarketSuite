"""Simple, activity-backed analytics dashboard."""

from datetime import datetime

from PySide6.QtCore import QEasingCurve, Qt, Signal, QVariantAnimation
from PySide6.QtWidgets import (
    QAbstractItemView,
    QGridLayout,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage
from fbmarketsuite.ui.components.cards import CardFrame


class DashboardPage(QWidget):
    navigate_requested = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.profile: UserProfile | None = None
        self._count_animations: list[QVariantAnimation] = []
        self._setup_ui()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(26, 24, 26, 26)
        layout.setSpacing(16)

        heading_row = QHBoxLayout()
        heading_text = QVBoxLayout()
        self.title = QLabel("Welcome")
        self.title.setObjectName("HeaderLabel")
        subtitle = QLabel("A clear view of your accounts and work—everything important in one place.")
        subtitle.setObjectName("SubHeaderLabel")
        subtitle.setWordWrap(True)
        heading_text.addWidget(self.title)
        heading_text.addWidget(subtitle)
        self.plan_name = QLabel("Plan: —")
        self.plan_name.setObjectName("InfoPill")
        heading_row.addLayout(heading_text, 1)
        heading_row.addWidget(self.plan_name, alignment=Qt.AlignTop)
        layout.addLayout(heading_row)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(14)
        self.account_count = QLabel("0")
        self.draft_count = QLabel("0")
        self.job_count = QLabel("0")
        self.today_count = QLabel("0")
        self.worked_ids = QLabel("0")
        self.response_rate = QLabel("0%")
        cards = (
            ("Saved accounts", "Facebook account profiles in this app", self.account_count),
            ("Saved drafts", "Listing drafts you can open again", self.draft_count),
            ("All runs", "Automation runs saved in history", self.job_count),
            ("Runs today", "Runs started today", self.today_count),
            ("Accounts used", "Accounts used in saved runs", self.worked_ids),
            ("Runs without errors", "Share of runs with no saved error", self.response_rate),
        )
        self.metric_grid = grid
        self.metric_cards = []
        for index, (title, note, value) in enumerate(cards):
            card = CardFrame()
            card.setProperty("analytics", True)
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(18, 16, 18, 16)
            card_layout.setSpacing(5)
            label = QLabel(title)
            label.setObjectName("CardMetaLabel")
            value.setObjectName("AnalyticsValue")
            description = QLabel(note)
            description.setObjectName("MutedLabel")
            description.setWordWrap(True)
            card_layout.addWidget(label)
            card_layout.addWidget(value)
            card_layout.addWidget(description)
            grid.addWidget(card, index // 3, index % 3)
            self.metric_cards.append(card)
        for column in range(3):
            grid.setColumnStretch(column, 1)
        layout.addLayout(grid)

        # 30-Day Marketplace Intelligence & Conversion Analytics
        perf_card = CardFrame()
        perf_layout = QVBoxLayout(perf_card)
        perf_layout.setContentsMargins(18, 16, 18, 16)
        perf_layout.setSpacing(12)

        perf_header = QHBoxLayout()
        perf_title = QLabel("📈 30-Day Marketplace Reach & Lead Intelligence")
        perf_title.setObjectName("SectionLabel")
        self.perf_growth_badge = QLabel("30-Day Performance")
        self.perf_growth_badge.setObjectName("InfoPill")
        perf_header.addWidget(perf_title)
        perf_header.addStretch()
        perf_header.addWidget(self.perf_growth_badge)
        perf_layout.addLayout(perf_header)

        perf_grid = QGridLayout()
        perf_grid.setHorizontalSpacing(14)
        perf_grid.setVerticalSpacing(10)

        self.perf_views = QLabel("0")
        self.perf_views.setObjectName("AnalyticsValue")
        self.perf_inquiries = QLabel("0")
        self.perf_inquiries.setObjectName("AnalyticsValue")
        self.perf_phones = QLabel("0")
        self.perf_phones.setObjectName("AnalyticsValue")
        self.perf_conversion = QLabel("0%")
        self.perf_conversion.setObjectName("AnalyticsValue")

        perf_stats = (
            ("Marketplace Views", "Organic buyer impressions across all listings", self.perf_views),
            ("Buyer Inquiries", "Incoming messages & chat threads started", self.perf_inquiries),
            ("Leads / Phone #s", "Phone numbers captured for closing calls", self.perf_phones),
            ("Conversion Rate", "Inquiry-to-Lead close percentage", self.perf_conversion),
        )
        for p_idx, (p_title, p_desc, p_val) in enumerate(perf_stats):
            p_box = CardFrame()
            p_box.setProperty("analytics", True)
            p_bl = QVBoxLayout(p_box)
            p_bl.setContentsMargins(14, 12, 14, 12)
            p_bl.setSpacing(4)
            p_tl = QLabel(p_title)
            p_tl.setObjectName("CardMetaLabel")
            p_dl = QLabel(p_desc)
            p_dl.setObjectName("MutedLabel")
            p_dl.setWordWrap(True)
            p_bl.addWidget(p_tl)
            p_bl.addWidget(p_val)
            p_bl.addWidget(p_dl)
            perf_grid.addWidget(p_box, p_idx // 2, p_idx % 2)

        perf_grid.setColumnStretch(0, 1)
        perf_grid.setColumnStretch(1, 1)
        perf_layout.addLayout(perf_grid)
        layout.addWidget(perf_card)

        activity = CardFrame()
        activity_layout = QVBoxLayout(activity)
        activity_layout.setContentsMargins(18, 16, 18, 16)
        activity_layout.setSpacing(9)
        activity_title = QLabel("Recent run success")
        activity_title.setObjectName("SectionLabel")
        self.health_note = QLabel("No activity yet. Add an ID and prepare your first job.")
        self.health_note.setObjectName("CardDescriptionLabel")
        self.health_note.setWordWrap(True)
        self.health_bar = QProgressBar()
        self.health_bar.setRange(0, 100)
        self.health_bar.setValue(0)
        self.health_bar.setTextVisible(False)
        self.health_bar.setFixedHeight(8)
        activity_layout.addWidget(activity_title)
        activity_layout.addWidget(self.health_note)
        activity_layout.addWidget(self.health_bar)
        layout.addWidget(activity)

        table_card = CardFrame()
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(18, 16, 18, 16)
        table_layout.setSpacing(10)
        table_title = QLabel("Work by account")
        table_title.setObjectName("SectionLabel")
        table_note = QLabel("See how much work has been prepared for each marketplace account.")
        table_note.setObjectName("CardDescriptionLabel")
        table_note.setWordWrap(True)
        self.activity_table = QTableWidget(0, 4)
        self.activity_table.setHorizontalHeaderLabels(["ID / Account", "Jobs", "Latest result", "Last activity"])
        self.activity_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.activity_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.activity_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.activity_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.activity_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.activity_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.activity_table.verticalHeader().setVisible(False)
        self.activity_table.setMinimumHeight(160)
        table_layout.addWidget(table_title)
        table_layout.addWidget(table_note)
        table_layout.addWidget(self.activity_table)
        layout.addWidget(table_card)

        start = CardFrame()
        start_layout = QVBoxLayout(start)
        start_layout.setContentsMargins(18, 16, 18, 16)
        heading = QLabel("What do you want to do?")
        heading.setObjectName("SectionLabel")
        note = QLabel("Start with an account, choose your data, then open the browser workspace.")
        note.setObjectName("CardDescriptionLabel")
        note.setWordWrap(True)
        buttons = QGridLayout()
        for text, page in (
            ("1. Add an account", "accounts"),
            ("2. Prepare item work", "item"),
            ("Vehicle", "vehicle"),
            ("Property", "property"),
            ("Like & Comment", "engagement"),
            ("Scrape Data", "scrape"),
            ("Visual guide", "guide"),
        ):
            button = QPushButton(text)
            button.setObjectName("PrimaryButton" if page == "accounts" else "SecondaryButton")
            button.clicked.connect(lambda _checked=False, target=page: self.navigate_requested.emit(target))
            index = buttons.count()
            buttons.addWidget(button, index // 3, index % 3)
        for column in range(3):
            buttons.setColumnStretch(column, 1)
        start_layout.addWidget(heading)
        start_layout.addWidget(note)
        start_layout.addLayout(buttons)
        layout.addWidget(start)
        layout.addStretch()
        scroll.setWidget(content)
        root.addWidget(scroll)

    def resizeEvent(self, event):
        columns = 1 if event.size().width() < 560 else (2 if event.size().width() < 920 else 3)
        if getattr(self, "_metric_columns", None) != columns:
            self._metric_columns = columns
            for index, card in enumerate(self.metric_cards):
                self.metric_grid.removeWidget(card)
                self.metric_grid.addWidget(card, index // columns, index % columns)
            for column in range(3):
                self.metric_grid.setColumnStretch(column, 1 if column < columns else 0)
        super().resizeEvent(event)

    @staticmethod
    def _is_today(value: str) -> bool:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone().date() == datetime.now().date()
        except (TypeError, ValueError):
            return False

    def _animate_value(self, label: QLabel, target: int, suffix: str = ""):
        animation = QVariantAnimation(self)
        animation.setStartValue(0)
        animation.setEndValue(target)
        animation.setDuration(420)
        animation.setEasingCurve(QEasingCurve.OutCubic)
        animation.valueChanged.connect(lambda value: label.setText(f"{int(value)}{suffix}"))
        animation.finished.connect(lambda: self._count_animations.remove(animation) if animation in self._count_animations else None)
        self._count_animations.append(animation)
        animation.start()

    def set_user_profile(self, profile: UserProfile, *, refresh: bool = True):
        self.profile = profile
        self.title.setText(f"Welcome, {profile.display_name}")
        if refresh:
            self.refresh(animate=False)

    def refresh(self, *, animate: bool = True):
        accounts = AccountStorage.load_accounts()
        drafts = WorkspaceStorage.load_drafts()
        jobs = WorkspaceStorage.load_jobs()
        today = sum(1 for job in jobs if self._is_today(job.get("created_at", "")))
        worked = {job.get("account_id") for job in jobs if job.get("account_id")}
        healthy = sum(1 for job in jobs if job.get("status", "").lower() not in {"error", "failed", "blocked"})
        rate = round((healthy / len(jobs)) * 100) if jobs else 0

        # Stop counters left by a previous refresh.  Starting a second set of
        # animations while this page is hidden made Windows style/layout polish
        # recurse during the authenticated-window transition.
        for animation in self._count_animations[:]:
            animation.stop()
            animation.deleteLater()
        self._count_animations.clear()

        for label, value, suffix in (
            (self.account_count, len(accounts), ""),
            (self.draft_count, len(drafts), ""),
            (self.job_count, len(jobs), ""),
            (self.today_count, today, ""),
            (self.worked_ids, len(worked), ""),
            (self.response_rate, rate, "%"),
        ):
            if animate and self.isVisible():
                self._animate_value(label, value, suffix)
            else:
                label.setText(f"{value}{suffix}")
        self.health_bar.setValue(rate)
        self.health_note.setText(
            f"{healthy} of {len(jobs)} jobs have no recorded error."
            if jobs else "No activity yet. Add an ID and prepare your first job."
        )
        if self.profile:
            plan = self.profile.plan.plan_name if self.profile.plan else "Not configured"
            self.plan_name.setText(f"Plan: {plan}")

        # Populate 30-Day Marketplace Intelligence Analytics
        try:
            from fbmarketsuite.services.analytics_service import AnalyticsService
            AnalyticsService.seed_initial_demo_if_empty()
            summary = AnalyticsService.get_summary(days=30)
            self.perf_views.setText(f"{summary['total_views']:,}")
            self.perf_inquiries.setText(f"{summary['total_inquiries']:,}")
            self.perf_phones.setText(f"{summary['total_phones_captured']:,}")
            self.perf_conversion.setText(f"{summary['phone_capture_rate_pct']}%")
            growth = summary.get("growth", {}).get("views", 0.0)
            prefix = "+" if growth > 0 else ""
            self.perf_growth_badge.setText(f"🚀 {prefix}{growth}% Views (30d)")
        except Exception:
            pass

        jobs_by_account: dict[str, list[dict]] = {}
        for job in jobs:
            jobs_by_account.setdefault(job.get("account_id", ""), []).append(job)
        self.activity_table.setRowCount(len(accounts))
        for row, account in enumerate(accounts):
            account_jobs = jobs_by_account.get(account.id, [])
            latest = account_jobs[0] if account_jobs else {}
            label = account.name
            if account.c_user:
                label = f"{account.name}  •  {account.c_user}"
            values = (
                label,
                str(len(account_jobs)),
                latest.get("status", account.status or "Ready").title(),
                (latest.get("created_at") or account.last_used or "—")[:16].replace("T", " "),
            )
            for column, value in enumerate(values):
                self.activity_table.setItem(row, column, QTableWidgetItem(value))
