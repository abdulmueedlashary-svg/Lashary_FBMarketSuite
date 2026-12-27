"""24/7 Automated Campaign Scheduler Dialog for recurring marketplace automations."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.automation.registry import AUTOMATIONS
from fbmarketsuite.services.campaign_scheduler_service import CampaignSchedulerService
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage
from fbmarketsuite.ui.components.cards import CardFrame


class SchedulerDialog(QDialog):
    """Configuration interface for 24/7 autopilot scheduled automation campaigns."""

    def __init__(self, current_data_group: str = "", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("⏰ 24/7 Automated Campaign Scheduler")
        self.resize(780, 560)
        self.setMinimumSize(680, 480)
        self._current_data_group = current_data_group or "Default"
        self._setup_ui()
        self._refresh_table()

        # Ensure background scheduler thread is running
        CampaignSchedulerService.start_background_scheduler()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        header = QVBoxLayout()
        title = QLabel("24/7 Autopilot Campaign Scheduler")
        title.setObjectName("HeaderLabel")
        desc = QLabel(
            "Schedule recurring marketplace tasks (daily postings, auto-renew, auto-relist, warmups). "
            "The scheduler operates safely in the background on your Windows PC."
        )
        desc.setObjectName("CardDescriptionLabel")
        desc.setWordWrap(True)
        header.addWidget(title)
        header.addWidget(desc)
        root.addLayout(header)

        # Active schedules table
        table_frame = CardFrame()
        table_layout = QVBoxLayout(table_frame)
        table_layout.setContentsMargins(14, 12, 14, 12)
        table_layout.setSpacing(8)

        table_label = QLabel("Active Scheduled Campaigns")
        table_label.setObjectName("SectionLabel")
        table_layout.addWidget(table_label)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Name", "Workflow", "Schedule", "Next Run (UTC)", "Actions"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.setMinimumHeight(170)
        table_layout.addWidget(self.table)
        root.addWidget(table_frame, 1)

        # New campaign creation section
        create_frame = CardFrame()
        create_layout = QVBoxLayout(create_frame)
        create_layout.setContentsMargins(14, 12, 14, 12)
        create_layout.setSpacing(10)

        create_title = QLabel("Add New Recurring Campaign")
        create_title.setObjectName("SectionLabel")
        create_layout.addWidget(create_title)

        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)

        self.camp_name = QLineEdit()
        self.camp_name.setPlaceholderText("e.g. Daily Morning Fast Listings")

        self.camp_workflow = QComboBox()
        for aut in AUTOMATIONS:
            self.camp_workflow.addItem(aut.name, aut.key)

        self.camp_interval = QComboBox()
        self.camp_interval.addItem("Daily at fixed time", "daily")
        self.camp_interval.addItem("Interval (Every X hours)", "custom_hours")
        self.camp_interval.addItem("Hourly", "hourly")
        self.camp_interval.currentIndexChanged.connect(self._on_interval_changed)

        self.camp_time = QLineEdit("09:30")
        self.camp_time.setPlaceholderText("HH:MM in 24h format (e.g. 09:30)")

        self.camp_hours = QSpinBox()
        self.camp_hours.setRange(1, 48)
        self.camp_hours.setValue(4)
        self.camp_hours.setSuffix(" hrs")
        self.camp_hours.setEnabled(False)

        self.camp_account = QComboBox()
        self.camp_account.addItem("All Saved Accounts", "all")
        for acc in AccountStorage.load_accounts():
            label = acc.name or acc.id
            self.camp_account.addItem(f"{label} ({acc.id[:6]})", acc.id)

        form.addRow("Campaign Name", self.camp_name)
        form.addRow("Workflow", self.camp_workflow)
        form.addRow("Frequency", self.camp_interval)
        form.addRow("Daily Time", self.camp_time)
        form.addRow("Interval Hours", self.camp_hours)
        form.addRow("Target Account", self.camp_account)

        create_layout.addLayout(form)

        btn_row = QHBoxLayout()
        add_btn = QPushButton("Save & Activate Schedule")
        add_btn.setObjectName("PrimaryButton")
        add_btn.clicked.connect(self._save_campaign)
        btn_row.addStretch()
        btn_row.addWidget(add_btn)
        create_layout.addLayout(btn_row)

        root.addWidget(create_frame)

        # Footer
        footer = QHBoxLayout()
        close_btn = QPushButton("Close")
        close_btn.setObjectName("SecondaryButton")
        close_btn.clicked.connect(self.accept)
        footer.addStretch()
        footer.addWidget(close_btn)
        root.addLayout(footer)

    def _on_interval_changed(self, index: int):
        itype = self.camp_interval.currentData()
        self.camp_time.setEnabled(itype == "daily")
        self.camp_hours.setEnabled(itype == "custom_hours")

    def _refresh_table(self):
        campaigns = CampaignSchedulerService.load_campaigns()
        self.table.setRowCount(len(campaigns))

        for row, camp in enumerate(campaigns):
            cid = camp.get("id", "")
            name = camp.get("name", "Untitled Campaign")
            workflow = camp.get("workflow", "")
            itype = camp.get("interval_type", "daily")
            schedule_text = f"Daily at {camp.get('daily_time', '09:00')}" if itype == "daily" else (
                f"Every {camp.get('custom_hours', 4)}h" if itype == "custom_hours" else "Hourly"
            )
            next_run = camp.get("next_run", "—")[:16].replace("T", " ")

            name_item = QTableWidgetItem(name)
            wf_item = QTableWidgetItem(workflow)
            sch_item = QTableWidgetItem(schedule_text)
            nr_item = QTableWidgetItem(next_run)

            self.table.setItem(row, 0, name_item)
            self.table.setItem(row, 1, wf_item)
            self.table.setItem(row, 2, sch_item)
            self.table.setItem(row, 3, nr_item)

            action_widget = QWidget()
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(4, 2, 4, 2)
            action_layout.setSpacing(6)

            is_enabled = camp.get("enabled", True)
            toggle_btn = QPushButton("Pause" if is_enabled else "Resume")
            toggle_btn.setObjectName("SecondaryButton")
            toggle_btn.clicked.connect(lambda _checked=False, c=cid: self._toggle_campaign(c))

            del_btn = QPushButton("Delete")
            del_btn.setObjectName("DangerButton")
            del_btn.clicked.connect(lambda _checked=False, c=cid: self._delete_campaign(c))

            action_layout.addWidget(toggle_btn)
            action_layout.addWidget(del_btn)
            self.table.setCellWidget(row, 4, action_widget)

    def _save_campaign(self):
        name = self.camp_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Required Field", "Please enter a campaign name.")
            return

        itype = self.camp_interval.currentData()
        daily_time = self.camp_time.text().strip() or "09:00"
        hours = self.camp_hours.value()

        campaign_data = {
            "name": name,
            "workflow": self.camp_workflow.currentText(),
            "workflow_key": self.camp_workflow.currentData(),
            "interval_type": itype,
            "daily_time": daily_time,
            "custom_hours": hours,
            "account_id": self.camp_account.currentData(),
            "data_group": self._current_data_group,
            "enabled": True,
        }

        CampaignSchedulerService.save_campaign(campaign_data)
        self.camp_name.clear()
        self._refresh_table()
        QMessageBox.information(self, "Saved", f"Campaign '{name}' scheduled successfully!")

    def _toggle_campaign(self, campaign_id: str):
        CampaignSchedulerService.toggle_campaign(campaign_id)
        self._refresh_table()

    def _delete_campaign(self, campaign_id: str):
        if QMessageBox.question(
            self,
            "Delete Campaign",
            "Are you sure you want to remove this scheduled campaign?",
            QMessageBox.Yes | QMessageBox.No,
        ) == QMessageBox.Yes:
            CampaignSchedulerService.delete_campaign(campaign_id)
            self._refresh_table()
