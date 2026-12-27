"""Operational item-listing workspace with groups, imports, data assignment, and browser orchestration."""

import json
import re
import threading
import urllib.parse
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from PySide6.QtCore import QSize, QThreadPool, QTimer, Qt, Signal, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QMenu,
    QPushButton,
    QProgressBar,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
    QInputDialog,
)

from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.automation.registry import AUTOMATIONS, AUTOMATION_BY_NAME
from fbmarketsuite.automation.runner import AutomationRequest, AutomationResult, MarketplaceAutomationRunner
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.services.resource_scheduler import ResourceScheduler
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.storage.automation_validation_storage import AutomationValidationStorage
from fbmarketsuite.ui.async_worker import FunctionWorker, WorkerReceiver
from fbmarketsuite.ui.core.item_data_dialog import ItemDataDialog
from fbmarketsuite.ui.components.icons import tabler_icon
from fbmarketsuite.services.voice_alerts import VoiceAlertService
from fbmarketsuite.constants import APP_NAME, APP_VERSION, SUPPORT_WHATSAPP_BASE_URL
from fbmarketsuite.ui.core.support_center_dialog import _open_url_safely


AUTOMATION_TYPES = [definition.name for definition in AUTOMATIONS]


class TextImportDialog(QDialog):
    def __init__(self, title: str, instructions: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(560, 380)
        self.resize(650, 430)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)
        label = QLabel(instructions)
        label.setObjectName("SubHeaderLabel")
        label.setWordWrap(True)
        self.text = QTextEdit()
        self.text.setPlaceholderText("Paste one entry per line")
        buttons = QHBoxLayout()
        cancel = QPushButton("Cancel")
        cancel.setObjectName("SecondaryButton")
        cancel.setMinimumHeight(36)
        cancel.clicked.connect(self.reject)
        import_button = QPushButton("Import")
        import_button.setObjectName("PrimaryButton")
        import_button.setMinimumHeight(36)
        import_button.clicked.connect(self.accept)
        buttons.addStretch()
        buttons.addWidget(cancel)
        buttons.addWidget(import_button)
        layout.addWidget(label)
        layout.addWidget(self.text, 1)
        layout.addLayout(buttons)


class AutomationReadinessDialog(QDialog):
    """Plain-language status matrix for every advertised automation."""

    def __init__(self, data_group_name: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Automation Readiness")
        self.resize(920, 610)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        title = QLabel("Automation Readiness")
        title.setObjectName("HeaderLabel")
        help_text = QLabel(
            "Installed means the tool has a runner. Live Passed appears only after that runner finishes successfully on a real signed-in account."
        )
        help_text.setObjectName("SubHeaderLabel")
        help_text.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(help_text)

        table = QTableWidget(0, 4)
        table.setHorizontalHeaderLabels(["Automation", "Runner", "Input", "Last real result"])
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)

        group = AutomationWorkspaceStorage.get_group(data_group_name)
        has_data = any(item.get("title") for item in MarketplaceAutomationRunner._payloads(group))
        validations = AutomationValidationStorage.load()
        engine_ready = MarketplaceAutomationRunner.playwright_available()
        for definition in AUTOMATIONS:
            row = table.rowCount()
            table.insertRow(row)
            if not engine_ready:
                runner_state = "Engine missing"
            else:
                runner_state = "Installed • Confirmation required" if definition.destructive else "Installed"
            input_state = "Ready" if not definition.requires_data or has_data else "Needs listing data"
            latest = validations.get(definition.key)
            if latest:
                status = latest.get("status", "unknown")
                if status == "id_banned":
                    result_state = "ID banned"
                else:
                    prefix = "Passed" if latest.get("success") else "Needs attention"
                    result_state = f"{prefix}: {status.replace('_', ' ')}"
            else:
                result_state = "Live check required"
            for column, value in enumerate((definition.name, runner_state, input_state, result_state)):
                table.setItem(row, column, QTableWidgetItem(value))
        table.resizeRowsToContents()
        layout.addWidget(table, 1)

        note = QLabel(
            "Delete automations are available but always require a separate confirmation. Listing review mode never presses Publish; confirmed delete runners perform their selected delete action."
        )
        note.setObjectName("MutedLabel")
        note.setWordWrap(True)
        close = QPushButton("Close")
        close.setObjectName("PrimaryButton")
        close.setMinimumHeight(36)
        close.clicked.connect(self.accept)
        bottom = QHBoxLayout()
        bottom.addWidget(note, 1)
        bottom.addWidget(close)
        layout.addLayout(bottom)
        self.table = table


class BatchAccountsPanel(QWidget):
    changed = Signal()

    def __init__(self, mode: str, parent=None):
        super().__init__(parent)
        self.mode = mode
        self.default_data_group: str | None = None
        self._rendering = False
        self._setup_ui()
        self.refresh_groups()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 10, 8, 8)
        layout.setSpacing(10)

        controls_card = QFrame()
        controls_card.setObjectName("ControlCard")
        controls_card.setMinimumHeight(132)
        controls_layout = QVBoxLayout(controls_card)
        controls_layout.setContentsMargins(14, 12, 14, 12)
        controls_layout.setSpacing(10)
        group_row = QHBoxLayout()
        group_row.setSpacing(8)
        self.group = QComboBox()
        self.group.setMinimumWidth(160)
        self.group.currentTextChanged.connect(self.refresh)
        create_group = QPushButton("+ Create group")
        create_group.setObjectName("PrimaryButton")
        create_group.clicked.connect(self.create_group)
        rename_group = QPushButton("Rename")
        rename_group.setObjectName("SecondaryButton")
        rename_group.clicked.connect(self.rename_group)
        delete_group = QPushButton("Delete")
        delete_group.setObjectName("DangerButton")
        delete_group.clicked.connect(self.delete_group)
        import_json = QPushButton("Import JSON")
        import_json.setObjectName("SecondaryButton")
        import_json.clicked.connect(self.import_json)
        export_json = QPushButton("Export JSON")
        export_json.setObjectName("SecondaryButton")
        export_json.clicked.connect(self.export_json)
        group_row.addWidget(QLabel("Group"))
        group_row.addWidget(self.group)
        group_row.addWidget(create_group)
        group_row.addWidget(rename_group)
        group_row.addWidget(delete_group)
        group_row.addStretch()
        controls_layout.addLayout(group_row)

        import_row = QHBoxLayout()
        import_row.setSpacing(8)
        if self.mode == "all":
            import_label = "Refresh saved accounts"
        elif self.mode == "auth":
            import_label = "Import credentials"
        else:
            import_label = "Import cookies"
        import_button = QPushButton(import_label)
        import_button.setObjectName("PrimaryButton")
        import_button.clicked.connect(self.refresh if self.mode == "all" else self.import_text)
        extension = QPushButton("Cookie extension")
        extension.setObjectName("SecondaryButton")
        extension.setVisible(self.mode == "cookies")
        extension.clicked.connect(
            lambda: QDesktopServices.openUrl(
                QUrl("https://chromewebstore.google.com/detail/get-facebook-cookies-acce/hdlmphmmpjldffeiokafhkchgelphphf")
            )
        )
        remove_all = QPushButton("Remove all")
        remove_all.setObjectName("DangerButton")
        remove_all.clicked.connect(self.remove_all)
        reset = QPushButton("Reset status")
        reset.setObjectName("SecondaryButton")
        reset.clicked.connect(self.reset_status)
        self.browser_count = QSpinBox()
        self.browser_count.setRange(1, 20)
        self.browser_count.setValue(int(SettingsStorage.load_settings().get("batch_size", 3)))
        import_row.addWidget(import_button)
        import_row.addWidget(extension)
        if self.mode != "all":
            import_row.addWidget(import_json)
            import_row.addWidget(export_json)
        import_row.addStretch()
        controls_layout.addLayout(import_row)

        session_row = QHBoxLayout()
        session_row.setSpacing(8)
        session_row.addWidget(remove_all)
        session_row.addWidget(reset)
        session_row.addStretch()
        slots_label = QLabel("Accounts at once")
        slots_label.setToolTip("Parallel account browsers. This is not the number of listings.")
        self.browser_count.setToolTip("Start with 1. Increase only after one account passes in Review mode.")
        session_row.addWidget(slots_label)
        session_row.addWidget(self.browser_count)
        controls_layout.addLayout(session_row)
        layout.addWidget(controls_card)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Username / Profile", "Status", "Data", "Skip", "Actions"])
        self.table.horizontalHeader().setMinimumSectionSize(72)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(48)
        self.table.setMinimumHeight(150)
        layout.addWidget(self.table, 1)

        self.message = QLabel("")
        self.message.setObjectName("MutedLabel")
        layout.addWidget(self.message)

    def refresh_groups(self, selected: str = ""):
        current = selected or self.group.currentText()
        self.group.blockSignals(True)
        self.group.clear()
        self.group.addItems(AutomationWorkspaceStorage.list_account_groups())
        index = self.group.findText(current)
        self.group.setCurrentIndex(index if index >= 0 else 0)
        self.group.blockSignals(False)
        self.refresh()

    def _matches_mode(self, account: MarketplaceAccount) -> bool:
        if self.mode == "all":
            return True
        if self.mode == "cookies":
            return bool(account.cookies_json) or account.login_method == "cookies"
        return account.login_method in ("credentials", "browser") or bool(account.username)

    def visible_accounts(self) -> list[MarketplaceAccount]:
        group = self.group.currentText()
        return [account for account in AccountStorage.load_accounts() if account.group_name == group and self._matches_mode(account)]

    def refresh(self):
        if not hasattr(self, "table"):
            return
        self._rendering = True
        accounts = self.visible_accounts()
        data_groups = AutomationWorkspaceStorage.list_groups()
        self.table.setRowCount(len(accounts))
        for row, account in enumerate(accounts):
            self.table.setRowHeight(row, 48)
            name = account.username or account.c_user or account.name
            name_item = QTableWidgetItem(name)
            name_item.setData(Qt.UserRole, account.id)
            name_item.setToolTip(name)
            self.table.setItem(row, 0, name_item)
            self.table.setItem(row, 1, QTableWidgetItem(account.status or "Not Started"))

            data_combo = QComboBox()
            data_combo.addItems(data_groups)
            data_combo.setCurrentText(
                AutomationWorkspaceStorage.get_assignment(account.id, self.default_data_group)
            )
            data_combo.currentTextChanged.connect(
                lambda value, account_id=account.id: AutomationWorkspaceStorage.set_assignment(account_id, value)
            )
            self.table.setCellWidget(row, 2, data_combo)

            skip = QCheckBox()
            skip.setChecked(False)
            skip.setProperty("account_id", account.id)
            container = QWidget()
            skip_layout = QHBoxLayout(container)
            skip_layout.setContentsMargins(0, 0, 0, 0)
            skip_layout.addStretch()
            skip_layout.addWidget(skip)
            skip_layout.addStretch()
            self.table.setCellWidget(row, 3, container)

            actions = QToolButton()
            actions.setText("Manage")
            actions.setIcon(tabler_icon("dots-vertical", "#60A5FA", 18))
            actions.setIconSize(QSize(18, 18))
            actions.setObjectName("AccountActionsButton")
            actions.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            actions.setMinimumWidth(92)
            actions.setToolTip("Open account actions")
            actions.setPopupMode(QToolButton.InstantPopup)
            menu = QMenu(actions)
            copy_action = menu.addAction("Copy account")
            open_action = menu.addAction("Open account")
            remove_action = menu.addAction("Remove account")
            copy_action.triggered.connect(lambda _checked=False, item=account: self.copy_account(item))
            open_action.triggered.connect(lambda _checked=False, item=account: self.open_account(item))
            remove_action.triggered.connect(lambda _checked=False, item=account: self.remove_account(item))
            actions.setMenu(menu)
            self.table.setCellWidget(row, 4, actions)
        self._rendering = False
        self.message.setText(f"{len(accounts)} account(s) in {self.group.currentText()}")

    def create_group(self):
        name, ok = QInputDialog.getText(self, "Create group", "Group name")
        if ok and AutomationWorkspaceStorage.create_account_group(name.strip()):
            self.refresh_groups(name.strip())

    def rename_group(self):
        old = self.group.currentText()
        new, ok = QInputDialog.getText(self, "Rename group", "New name", text=old)
        new = new.strip()
        if not ok or not AutomationWorkspaceStorage.rename_account_group(old, new):
            return
        accounts = AccountStorage.load_accounts()
        for account in accounts:
            if account.group_name == old:
                account.group_name = new
        AccountStorage.save_accounts(accounts)
        self.refresh_groups(new)
        self.changed.emit()

    def delete_group(self):
        group = self.group.currentText()
        if QMessageBox.question(self, "Delete group", f"Delete '{group}'? Accounts will move to Default Group.") != QMessageBox.Yes:
            return
        accounts = AccountStorage.load_accounts()
        for account in accounts:
            if account.group_name == group:
                account.group_name = "Default Group"
        AccountStorage.save_accounts(accounts)
        AutomationWorkspaceStorage.delete_account_group(group)
        AutomationWorkspaceStorage.create_account_group("Default Group")
        self.refresh_groups("Default Group")
        self.changed.emit()

    def import_text(self):
        instructions = (
            "Paste one account per line as email:password or email;password."
            if self.mode == "auth"
            else "Paste one cookie string per line. The c_user value becomes the account identifier."
        )
        dialog = TextImportDialog("Import credentials" if self.mode == "auth" else "Import cookies", instructions, self)
        if dialog.exec() != QDialog.Accepted:
            return
        added = 0
        for line in dialog.text.toPlainText().splitlines():
            line = line.strip()
            if not line:
                continue
            if self.mode == "auth":
                parts = re.split(r"[:;]", line, maxsplit=1)
                username, password = parts[0].strip(), parts[1].strip() if len(parts) > 1 else ""
                if not username:
                    continue
                account = MarketplaceAccount(
                    id=uuid4().hex,
                    name=username,
                    username=username,
                    password=password or None,
                    login_method="credentials",
                    group_name=self.group.currentText(),
                    status="Not Started",
                )
            else:
                match = re.search(r"(?:^|;\s*)c_user=([^;]+)", line)
                c_user = match.group(1).strip() if match else f"cookie-{added + 1}"
                account = MarketplaceAccount(
                    id=uuid4().hex,
                    name=c_user,
                    cookies_json=line,
                    c_user=c_user,
                    login_method="cookies",
                    group_name=self.group.currentText(),
                    status="Not Started",
                )
            AccountStorage.add_account(account)
            added += 1
        self.refresh()
        self.changed.emit()
        self.message.setText(f"Imported {added} account(s).")

    def export_json(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export group", f"{self.group.currentText()}.json", "JSON (*.json)")
        if not path:
            return
        records = []
        for account in self.visible_accounts():
            item = account.to_dict()
            item.pop("password", None)
            item.pop("cookies_json", None)
            records.append(item)
        Path(path).write_text(json.dumps({"accounts": records}, indent=2, ensure_ascii=False), encoding="utf-8")
        self.message.setText("Group exported without passwords or cookie secrets.")

    def import_json(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import group", "", "JSON (*.json)")
        if not path:
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            records = data.get("accounts", data if isinstance(data, list) else [])
            for item in records:
                account = MarketplaceAccount.from_dict(item)
                account.id = account.id or uuid4().hex
                account.group_name = self.group.currentText()
                AccountStorage.add_account(account)
            self.refresh()
            self.changed.emit()
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            QMessageBox.warning(self, "Import failed", str(exc))

    def remove_all(self):
        accounts = self.visible_accounts()
        if not accounts:
            return
        if QMessageBox.question(self, "Remove all", "Remove all visible accounts? Browser profile folders will be retained.") != QMessageBox.Yes:
            return
        for account in accounts:
            AccountStorage.delete_account(account.id)
        self.refresh()
        self.changed.emit()

    def reset_status(self):
        accounts = AccountStorage.load_accounts()
        visible_ids = {account.id for account in self.visible_accounts()}
        for account in accounts:
            if account.id in visible_ids:
                account.status = "Not Started"
        AccountStorage.save_accounts(accounts)
        self.refresh()
        self.changed.emit()

    def copy_account(self, account: MarketplaceAccount):
        if self.mode == "all":
            text = account.c_user or account.username or account.name
        elif self.mode == "cookies":
            text = account.cookies_json or ""
        else:
            text = f"{account.username or ''}:{account.password or ''}"
        QApplication.clipboard().setText(text)
        self.message.setText("Copied to clipboard.")

    def open_account(self, account: MarketplaceAccount):
        ok, message = BrowserProfileService.launch(account)
        if ok:
            AccountStorage.update_account(account)
        self.message.setText(message)

    def remove_account(self, account: MarketplaceAccount):
        if QMessageBox.question(self, "Remove account", f"Remove {account.name}?") == QMessageBox.Yes:
            AccountStorage.delete_account(account.id)
            self.refresh()
            self.changed.emit()

    def selected_accounts(self) -> list[MarketplaceAccount]:
        by_id = {account.id: account for account in self.visible_accounts()}
        selected = []
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            container = self.table.cellWidget(row, 3)
            skip = container.findChild(QCheckBox) if container else None
            if item and not (skip and skip.isChecked()):
                account = by_id.get(item.data(Qt.UserRole))
                if account:
                    selected.append(account)
        return selected

    def set_account_status(self, account_id: str, status: str):
        accounts = AccountStorage.load_accounts()
        for account in accounts:
            if account.id == account_id:
                account.status = status
        AccountStorage.save_accounts(accounts)
        self.refresh()


class AutomationWorkspacePage(QWidget):
    workspace_changed = Signal()
    # Emitted from the automation worker thread to deliver live status text.
    # Signal emission is thread-safe; the connected slot runs on the GUI thread.
    _runner_status_update = Signal(str, str)  # (account_id, message)
    _draft_confirmation_requested = Signal(object, object, object)
    _draft_batch_confirmation_requested = Signal(object, object, object)
    HIGH_BAN_RISK_KEYS: set[str] = set()

    @staticmethod
    def _account_slots_for_mode(mode: str, resource_plan, publish_strategy: str = "one_by_one") -> int:
        """Use RAM-aware account concurrency only when batch publishing is selected."""
        if mode in {"DRAFT_PUBLISH", "AUTOMATIC"} and publish_strategy != "batch":
            return 1
        return max(1, int(resource_plan.profile_slots))

    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_data_group = AutomationWorkspaceStorage.list_groups()[0]
        self._pending_runs: list[tuple[AutomationRequest, str]] = []
        self._active_runs = 0
        self._max_parallel = 1
        self._run_workers: dict[str, tuple[FunctionWorker, WorkerReceiver]] = {}
        self._run_total = 0
        self._run_finished_count = 0
        self._run_failed_count = 0
        self._batch_results: list[tuple[AutomationRequest, AutomationResult]] = []
        self._attention_spoken: set[str] = set()
        self._pause_gate = threading.Event()
        self._pause_gate.set()
        self._automation_paused = False
        # Maps account_id -> display_name for active runs.
        # Written only on the GUI thread (in _pump_runs / _runner_finished).
        self._active_account_names: dict[str, str] = {}
        # AutoConnection delivers the signal on the GUI thread even when emitted
        # from the automation worker thread (QRunnable / QThreadPool).
        self._runner_status_update.connect(self._on_runner_status_update, Qt.AutoConnection)
        self._draft_confirmation_requested.connect(self._show_draft_confirmation, Qt.QueuedConnection)
        self._draft_batch_confirmation_requested.connect(self._show_draft_batch_confirmation, Qt.QueuedConnection)
        self._setup_ui()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("Item Listing Automation")
        title.setObjectName("HeaderLabel")
        subtitle = QLabel("Choose accounts, prepare listing data, select exactly what the runner should do, then start.")
        subtitle.setObjectName("SubHeaderLabel")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Auto-Resume Interruption Recovery Banner
        self.auto_resume_banner = QFrame()
        self.auto_resume_banner.setObjectName("ControlCard")
        self.auto_resume_banner.setStyleSheet(
            "QFrame#ControlCard { background-color: #0c4a6e; border: 1.5px solid #0284c7; border-radius: 8px; }"
        )
        resume_layout = QHBoxLayout(self.auto_resume_banner)
        resume_layout.setContentsMargins(14, 10, 14, 10)
        resume_layout.setSpacing(12)
        resume_icon = QLabel()
        resume_icon.setPixmap(tabler_icon("bolt", "#38BDF8", 26).pixmap(26, 26))
        self.resume_banner_text = QLabel("Interrupted session detected.")
        self.resume_banner_text.setStyleSheet("color: #F0F9FF; font-weight: 600; font-size: 13px;")
        self.resume_banner_text.setWordWrap(True)
        self.btn_banner_resume = QPushButton("Resume Automation Now")
        self.btn_banner_resume.setObjectName("PrimaryButton")
        self.btn_banner_resume.clicked.connect(self._resume_interrupted_session)
        self.btn_banner_dismiss = QPushButton("Dismiss")
        self.btn_banner_dismiss.setObjectName("SecondaryButton")
        self.btn_banner_dismiss.clicked.connect(self._dismiss_interrupted_session)
        resume_layout.addWidget(resume_icon)
        resume_layout.addWidget(self.resume_banner_text, 1)
        resume_layout.addWidget(self.btn_banner_resume)
        resume_layout.addWidget(self.btn_banner_dismiss)
        self.auto_resume_banner.hide()
        layout.addWidget(self.auto_resume_banner)

        top_card = QFrame()
        top_card.setObjectName("ControlCard")
        top = QVBoxLayout(top_card)
        top.setContentsMargins(14, 12, 14, 12)
        top.setSpacing(10)
        type_row = QGridLayout()
        type_row.setHorizontalSpacing(10)
        type_row.setVerticalSpacing(8)
        self.automation_type = QComboBox()
        self.automation_type.addItems(AUTOMATION_TYPES)
        self.automation_type.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.automation_type.setMinimumContentsLength(22)
        self.automation_type.currentTextChanged.connect(self._update_runner_readiness)
        self.execution_mode = QComboBox()
        self.execution_mode.addItem("Save drafts, set locations, then publish — Recommended", "DRAFT_PUBLISH")
        self.execution_mode.addItem("Save drafts only", "DRAFTS")
        self.execution_mode.addItem("Fill forms for my review", "REVIEW")
        self.execution_mode.addItem("Publish automatically", "AUTOMATIC")
        self.execution_mode.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.execution_mode.setMinimumContentsLength(26)
        self.execution_mode.setToolTip(
            "Recommended mode creates drafts, saves them safely, sets location, and auto-publishes. Drafts saves privately. Review fills tabs without saving."
        )
        self.publish_strategy = QComboBox()
        self.publish_strategy.addItem("Publish all together — Default", "batch")
        self.publish_strategy.addItem("Publish one by one", "one_by_one")
        saved_strategy = SettingsStorage.load_settings().get("publish_strategy", "batch")
        self.publish_strategy.setCurrentIndex(max(0, self.publish_strategy.findData(saved_strategy)))
        self.publish_strategy.setToolTip(
            "Together: set every location, click Publish across all ready tabs, then check results. "
            "One by one: wait for confirmation after each listing."
        )

        self.speed_mode = QComboBox()
        self.speed_mode.addItem("👤 Normal (Recommended)", "normal")
        self.speed_mode.addItem("⚡ Super Fast", "super_fast")
        self.speed_mode.addItem("🚀 Fast", "fast")
        self.speed_mode.addItem("🛡️ Slow (Stealth Safe)", "slow")

        self.emulation_mode = QComboBox()
        self.emulation_mode.addItem("💻 Desktop Web (Standard)", "desktop")
        self.emulation_mode.addItem("📱 Mobile Web (Anti-Ban Bypass)", "mobile")

        self.data_summary = QLabel("")
        self.data_summary.setObjectName("InfoPill")
        self.runner_readiness = QLabel("")
        self.runner_readiness.setObjectName("RunnerStatus")
        self.runner_readiness.setWordWrap(True)
        data_button = QPushButton("Edit listing data")
        data_button.setObjectName("PrimaryButton")
        data_button.setIcon(tabler_icon("file-pencil", "#FFFFFF"))
        data_button.setIconSize(QSize(18, 18))
        data_button.clicked.connect(self.open_data_workspace)
        readiness_button = QPushButton("Check setup")
        readiness_button.setObjectName("SecondaryButton")
        readiness_button.setIcon(tabler_icon("check", "#60A5FA"))
        readiness_button.setIconSize(QSize(18, 18))
        readiness_button.clicked.connect(self.open_readiness)
        type_row.addWidget(QLabel("Automation type"), 0, 0)
        type_row.addWidget(self.automation_type, 0, 1)
        self.run_mode_label = QLabel("Run mode")
        type_row.addWidget(self.run_mode_label, 1, 0)
        type_row.addWidget(self.execution_mode, 1, 1)
        type_row.addWidget(QLabel("Publish style"), 2, 0)
        type_row.addWidget(self.publish_strategy, 2, 1)
        type_row.addWidget(QLabel("Speed profile"), 3, 0)
        type_row.addWidget(self.speed_mode, 3, 1)
        type_row.addWidget(QLabel("Interface mode"), 4, 0)
        type_row.addWidget(self.emulation_mode, 4, 1)
        type_row.setColumnStretch(1, 1)
        data_row = QGridLayout()
        data_row.setHorizontalSpacing(10)
        data_row.setVerticalSpacing(8)
        data_row.addWidget(self.data_summary, 0, 0)
        data_row.addWidget(self.runner_readiness, 0, 1)
        data_actions = QHBoxLayout()
        data_actions.addStretch()
        scheduler_button = QPushButton("⏰ Campaign Scheduler")
        scheduler_button.setObjectName("SecondaryButton")
        scheduler_button.setIcon(tabler_icon("clock", "#A78BFA"))
        scheduler_button.setIconSize(QSize(18, 18))
        scheduler_button.clicked.connect(self.open_scheduler)
        data_actions.addWidget(scheduler_button)
        data_actions.addWidget(readiness_button)
        data_actions.addWidget(data_button)
        data_row.addLayout(data_actions, 1, 0, 1, 2)
        data_row.setColumnStretch(1, 1)
        top.addLayout(type_row)
        top.addLayout(data_row)

        ai_opts_row = QHBoxLayout()
        self.chk_unique_images = QCheckBox("⚡ Ultra AI Unique Images (Auto EXIF Strip & Perceptual Hash Mutation)")
        self.chk_unique_images.setChecked(True)
        self.chk_unique_images.setToolTip("Automatically strips metadata and applies micro-variations so Facebook never flags duplicate images.")
        self.chk_turbo_concurrency = QCheckBox("🚀 Mass Concurrency Turbo (10+ Browsers / RAM-Optimized)")
        self.chk_turbo_concurrency.setToolTip("Enables lightweight Chrome memory flags allowing 10+ browser profiles to run concurrently.")
        ai_opts_row.addWidget(self.chk_unique_images)
        ai_opts_row.addWidget(self.chk_turbo_concurrency)
        ai_opts_row.addStretch()
        top.addLayout(ai_opts_row)

        self.risk_banner = QFrame()
        self.risk_banner.setObjectName("BanRiskBanner")
        risk_layout = QHBoxLayout(self.risk_banner)
        risk_layout.setContentsMargins(12, 9, 12, 9)
        risk_layout.setSpacing(10)
        risk_icon = QLabel()
        risk_icon.setPixmap(tabler_icon("shield-x", "#F87171", 28).pixmap(28, 28))
        risk_icon.setFixedSize(30, 30)
        risk_text = QLabel(
            "HIGH ACCOUNT-BAN RISK — Fast or high-volume activity can trigger Facebook restrictions or a permanent Marketplace ban. Use a test account first; no automation can guarantee account safety."
        )
        risk_text.setObjectName("BanRiskText")
        risk_text.setWordWrap(True)
        risk_layout.addWidget(risk_icon, alignment=Qt.AlignTop)
        risk_layout.addWidget(risk_text, 1)
        self.risk_banner.hide()
        top.addWidget(self.risk_banner)
        layout.addWidget(top_card)

        login_help = QLabel(
            "RECOMMENDED: Use Saved Accounts and sign into Facebook once with each isolated profile. "
            "Cookies and credential imports are optional advanced tools—not required when the saved browser profile is already signed in."
        )
        login_help.setObjectName("InfoPill")
        login_help.setWordWrap(True)
        self.login_help = login_help
        layout.addWidget(login_help)

        self.login_tabs = QTabWidget()
        self.login_tabs.setDocumentMode(True)
        self.saved_accounts = BatchAccountsPanel("all")
        self.batch_auth = BatchAccountsPanel("auth")
        self.batch_cookies = BatchAccountsPanel("cookies")
        self.login_tabs.addTab(self.saved_accounts, "Saved accounts — Recommended")
        self.login_tabs.addTab(self.batch_auth, "Import login details")
        self.login_tabs.addTab(self.batch_cookies, "Import cookies")
        self.saved_accounts.changed.connect(self._workspace_updated)
        self.batch_auth.changed.connect(self._workspace_updated)
        self.batch_cookies.changed.connect(self._workspace_updated)
        layout.addWidget(self.login_tabs, 1)

        self.status = QLabel("")
        self.status.setObjectName("MutedLabel")
        self.status.setWordWrap(True)
        self.start_button = QPushButton("Start Automation")
        self.start_button.setObjectName("PrimaryButton")
        self.start_button.setIcon(tabler_icon("player-play", "#FFFFFF"))
        self.start_button.setIconSize(QSize(20, 20))
        self.start_button.setMinimumHeight(48)
        self.start_button.clicked.connect(self.start_automation)
        self.pause_button = QPushButton("Pause")
        self.pause_button.setObjectName("SecondaryButton")
        self.pause_button.setIcon(tabler_icon("player-pause", "#60A5FA"))
        self.pause_button.setIconSize(QSize(20, 20))
        self.pause_button.setMinimumHeight(48)
        self.pause_button.setEnabled(False)
        self.pause_button.clicked.connect(self.toggle_pause)
        scroll.setWidget(content)
        root.addWidget(scroll, 1)
        footer = QWidget()
        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(24, 7, 24, 16)
        footer_layout.setSpacing(7)
        self.progress_title = QLabel("Ready to start")
        self.progress_title.setObjectName("CardMetaLabel")
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(7)
        footer_layout.addWidget(self.progress_title)
        footer_layout.addWidget(self.progress_bar)
        footer_layout.addWidget(self.status)
        run_buttons = QHBoxLayout()
        run_buttons.setSpacing(10)
        run_buttons.addWidget(self.start_button, 1)
        run_buttons.addWidget(self.pause_button)
        footer_layout.addLayout(run_buttons)
        root.addWidget(footer)
        self.content_scroll = scroll
        self.refresh()

    def resizeEvent(self, event):
        """Uses the scarce vertical space for controls in compact windows."""
        if hasattr(self, "login_help"):
            self.login_help.setVisible(event.size().height() >= 840)
        super().resizeEvent(event)

    def _single_auth_page(self) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        self.single_username = QLineEdit()
        self.single_password = QLineEdit()
        self.single_password.setEchoMode(QLineEdit.Password)
        self.single_browser = QComboBox()
        self.single_browser.addItems(["Automatic", "Chrome", "Edge", "iXBrowser"])
        form.addRow("Username / email", self.single_username)
        form.addRow("Password", self.single_password)
        form.addRow("Browser", self.single_browser)
        return page

    def _single_cookie_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        label = QLabel("Cookie string")
        self.single_cookie = QTextEdit()
        self.single_cookie.setPlaceholderText("Paste the cookie string for one account")
        layout.addWidget(label)
        layout.addWidget(self.single_cookie)
        return page

    def open_data_workspace(self):
        dialog = ItemDataDialog(self.selected_data_group, self)
        if dialog.exec() == QDialog.Accepted:
            self.selected_data_group = dialog.selected_group()
            self.refresh()
            self.workspace_changed.emit()

    def open_readiness(self):
        AutomationReadinessDialog(self.selected_data_group, self).exec()

    def open_scheduler(self):
        from fbmarketsuite.ui.core.scheduler_dialog import SchedulerDialog
        dialog = SchedulerDialog(self.selected_data_group, self)
        dialog.exec()

    def _workspace_updated(self):
        self.saved_accounts.refresh_groups()
        self.batch_auth.refresh_groups()
        self.batch_cookies.refresh_groups()
        self.workspace_changed.emit()

    def refresh(self):
        group = AutomationWorkspaceStorage.get_group(self.selected_data_group)
        mode = group.get("mode", "standard")
        count = len(group.get("products", [])) if mode == "products" else len(group.get("standard", {}).get("titles", []))
        unit = "products" if mode == "products" else "titles"
        self.data_summary.setText(f"{self.selected_data_group} • {count} {unit}")
        if hasattr(self, "batch_auth"):
            for panel in (self.saved_accounts, self.batch_auth, self.batch_cookies):
                panel.default_data_group = self.selected_data_group
            self.saved_accounts.refresh()
            self.batch_auth.refresh()
            self.batch_cookies.refresh()
        self._update_runner_readiness()
        self._check_auto_resume()

    def _check_auto_resume(self):
        try:
            from fbmarketsuite.services.auto_resume_service import AutoResumeService
            session = AutoResumeService.detect_interrupted_session()
            if session:
                work = AutoResumeService.get_remaining_work(session)
                remaining_total = work.get("remaining_total", 0)
                if remaining_total > 0:
                    self.resume_banner_text.setText(
                        f"⚡ Interrupted Session Detected: {work.get('data_group_name', 'Batch')} has {remaining_total} remaining item(s) across {len(work.get('accounts', []))} account(s). Resume where you left off?"
                    )
                    self.auto_resume_banner.show()
                    self._interrupted_session = session
                    return
        except Exception:
            pass
        self.auto_resume_banner.hide()
        self._interrupted_session = None

    def _dismiss_interrupted_session(self):
        try:
            from fbmarketsuite.services.auto_resume_service import AutoResumeService
            AutoResumeService.discard_active_session()
        except Exception:
            pass
        self.auto_resume_banner.hide()
        self._interrupted_session = None

    def _resume_interrupted_session(self):
        if not getattr(self, "_interrupted_session", None):
            return
        self.auto_resume_banner.hide()
        self.start_automation()

    def _update_runner_readiness(self):
        definition = AUTOMATION_BY_NAME.get(self.automation_type.currentText())
        if not definition:
            self.runner_readiness.setText("Runner definition missing")
            return
        group = AutomationWorkspaceStorage.get_group(self.selected_data_group)
        payload_ready = (
            any(item.get("title") for item in MarketplaceAutomationRunner._payloads(group))
            if definition.requires_data else True
        )
        settings = SettingsStorage.load_settings()
        validations = AutomationValidationStorage.load()
        latest = validations.get(definition.key)
        high_ban_risk = definition.key in self.HIGH_BAN_RISK_KEYS
        self.risk_banner.setVisible(high_ban_risk)
        self.execution_mode.setEnabled(not definition.destructive)
        self.run_mode_label.setText("Delete mode" if definition.destructive else "Run mode")
        if definition.destructive:
            self.execution_mode.setToolTip(
                "Delete runners ignore listing draft/review mode and run only after the separate confirmation dialog."
            )
        else:
            self.execution_mode.setToolTip(
                "Drafts saves prepared listings privately. Review fills tabs without saving. Publish performs the final public action."
            )
        if not MarketplaceAutomationRunner.playwright_available():
            state = "ENGINE MISSING"
        elif definition.requires_data and not payload_ready:
            state = "DATA REQUIRED"
        elif latest and latest.get("status") == "id_banned":
            state = "ID BANNED"
        elif latest and latest.get("success"):
            state = "LAST RUN PASSED"
        else:
            state = "RUNNER READY • LIVE CHECK REQUIRED"
        prefix = "HIGH BAN RISK • " if high_ban_risk else ""
        self.runner_readiness.setText(f"{prefix}{state} — {definition.description}")

    def _create_single_account(self) -> MarketplaceAccount | None:
        if self.login_tabs.currentIndex() == 0:
            username = self.single_username.text().strip()
            if not username:
                self.status.setText("Enter the account username or email.")
                return None
            browser_map = {"Automatic": "auto", "Chrome": "chrome", "Edge": "edge", "iXBrowser": "ixbrowser"}
            return MarketplaceAccount(
                id=uuid4().hex,
                name=username,
                username=username,
                password=self.single_password.text() or None,
                login_method="credentials",
                preferred_browser=browser_map[self.single_browser.currentText()],
                status="Not Started",
            )
        cookie = self.single_cookie.toPlainText().strip()
        if not cookie:
            self.status.setText("Paste a cookie string first.")
            return None
        match = re.search(r"(?:^|;\s*)c_user=([^;]+)", cookie)
        c_user = match.group(1).strip() if match else "Single cookie account"
        return MarketplaceAccount(
            id=uuid4().hex,
            name=c_user,
            cookies_json=cookie,
            c_user=c_user,
            login_method="cookies",
            status="Not Started",
        )

    def start_automation(self):
        if self._active_runs or self._pending_runs:
            self.status.setText("Automation is already running. Pause it if you need a break.")
            return
        self._automation_paused = False
        self._pause_gate.set()
        tab = self.login_tabs.currentIndex()
        self._batch_results = []
        self._attention_spoken.clear()
        panel = (self.saved_accounts, self.batch_auth, self.batch_cookies)[tab]
        accounts = panel.selected_accounts()
        browser_count = panel.browser_count.value()
        if not accounts:
            self.status.setObjectName("ErrorLabel")
            self.status.setText("No accounts are selected.")
            return

        automation_type = self.automation_type.currentText()
        definition = AUTOMATION_BY_NAME[automation_type]
        settings = SettingsStorage.load_settings()
        mode = self.execution_mode.currentData()
        settings["automation_execution_mode"] = mode
        settings["publish_strategy"] = self.publish_strategy.currentData()
        settings["speed_mode"] = self.speed_mode.currentData()
        settings["emulation_mode"] = self.emulation_mode.currentData()
        settings["auto_unique_images"] = self.chk_unique_images.isChecked()
        settings["turbo_concurrency"] = self.chk_turbo_concurrency.isChecked()
        SettingsStorage.save_settings({
            "publish_strategy": settings["publish_strategy"],
            "batch_size": browser_count,
            "speed_mode": settings["speed_mode"],
            "emulation_mode": settings["emulation_mode"],
            "auto_unique_images": settings["auto_unique_images"],
            "turbo_concurrency": settings["turbo_concurrency"],
        })
        is_turbo = bool(browser_count > 4 or self.chk_turbo_concurrency.isChecked())
        resource_plan = ResourceScheduler.plan(browser_count, turbo_concurrency=is_turbo)
        if definition.destructive:
            answer = QMessageBox.warning(
                self,
                "Confirm destructive automation",
                f"{automation_type} permanently removes marketplace data for {len(accounts)} selected account(s). This cannot be undone. Continue?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return

        requested = len(MarketplaceAutomationRunner._payloads(
            AutomationWorkspaceStorage.get_group(self.selected_data_group)
        )) if definition.workflow in {"create_listing", "create_draft", "multiply_listings"} else 0
        high_ban_risk = definition.key in self.HIGH_BAN_RISK_KEYS or (
            mode == "AUTOMATIC" and requested >= 10
        )
        if high_ban_risk:
            answer = QMessageBox.warning(
                self,
                "High account-ban risk",
                "This fast/high-volume workflow can trigger Facebook restrictions or a permanent Marketplace ban. "
                "Use a dedicated test account, reduce volume, and confirm every result. Continue anyway?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return
        if requested:
            # Listing count comes from the selected data group. Do not silently
            # cut 15 requested tabs down to an unrelated global action limit.
            settings["automation_max_actions"] = (
                min(requested, resource_plan.review_tab_limit) if mode == "REVIEW" else requested
            )
        if requested and mode == "AUTOMATIC":
            answer = QMessageBox.warning(
                self,
                "Confirm automatic publishing",
                f"This will publish {requested} listing(s) per selected account to Facebook. Continue?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return

        self._pending_runs.clear()
        self._active_runs = 0
        # Finish the complete draft-and-publish batch for one account before
        # another account browser starts. This prevents account batch mixing.
        self._max_parallel = self._account_slots_for_mode(
            mode, resource_plan, settings["publish_strategy"]
        )
        self._run_total = len(accounts)
        self._run_finished_count = 0
        self._run_failed_count = 0
        self.start_button.setEnabled(False)
        self.pause_button.setEnabled(True)
        self.pause_button.setText("Pause")
        for account in accounts:
            assignment = AutomationWorkspaceStorage.get_assignment(account.id, self.selected_data_group)
            data_group = AutomationWorkspaceStorage.get_group(assignment)
            request = AutomationRequest(definition, account, assignment, data_group, settings)
            job = WorkspaceStorage.add_job(
                job_type=automation_type,
                account_id=account.id,
                draft_id=assignment,
                message="Queued for the automation runner",
                assignment=assignment,
            )
            self._pending_runs.append((request, job["id"]))
            account.status = "Queued"
            if account.id:
                AccountStorage.update_account(account)
        try:
            from fbmarketsuite.services.auto_resume_service import AutoResumeService
            AutoResumeService.start_session(
                automation_type=automation_type,
                execution_mode=mode,
                data_group_name=self.selected_data_group,
                accounts=[{"id": acc.id, "name": acc.name} for acc in accounts],
                total_items=requested,
            )
        except Exception:
            pass
        panel.refresh()
        self.status.setObjectName("SuccessMessageLabel")
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        if requested and mode == "REVIEW":
            run_note = f" Preparing all {requested} tabs for review; nothing will be saved or published."
        elif requested and mode == "DRAFTS":
            run_note = f" Preparing and saving all {requested} listings as Facebook drafts."
        elif requested:
            run_note = f" Preparing and publishing all {requested} listings after your confirmation."
        else:
            run_note = ""
        resource_note = (
            f" RAM plan: {resource_plan.total_ram_gb:g} GB total, "
            f"{resource_plan.available_ram_gb:g} GB available."
        )
        if requested and mode == "REVIEW" and requested > resource_plan.review_tab_limit:
            resource_note += f" Review tabs capped at {resource_plan.review_tab_limit} for this batch."
        if mode in {"DRAFT_PUBLISH", "AUTOMATIC"}:
            if settings["publish_strategy"] == "batch":
                resource_note += " Ready tabs publish together; accounts use the selected RAM-aware browser limit."
            else:
                resource_note += " Publishing waits for each listing and runs 1 account at a time."
        self.status.setText(
            f"Queued {len(accounts)} account(s). Running up to {self._max_parallel} account browser(s) at once."
            f"{run_note}{resource_note}"
        )
        self.workspace_changed.emit()
        self._pump_runs()

    def toggle_pause(self):
        """Pause or resume at the next safe browser-action boundary."""
        if not self._active_runs and not self._pending_runs:
            return
        self._automation_paused = not self._automation_paused
        if self._automation_paused:
            self._pause_gate.clear()
            self.pause_button.setText("Resume")
            self.pause_button.setIcon(tabler_icon("player-play", "#60A5FA"))
            self.status.setText("Pause requested. The current browser click will finish, then automation will wait safely.")
            VoiceAlertService.get_instance().notify("warning", "Automation is paused safely.")
        else:
            self._pause_gate.set()
            self.pause_button.setText("Pause")
            self.pause_button.setIcon(tabler_icon("player-pause", "#60A5FA"))
            self.status.setText("Automation resumed.")
            self._pump_runs()

    def _on_runner_status_update(self, account_id: str, message: str) -> None:
        """Slot — always executes on the GUI thread (delivered via AutoConnection).

        Updates the live status label and refreshes the account table.  All Qt
        widget access is confined to this slot so that the worker thread never
        touches GUI objects directly.
        """
        # Resolve a human-readable name from the active request registry.
        # The account object is owned by the main thread; the worker thread only
        # wrote to req.account.status (a plain Python attribute — thread-safe).
        display_name = self._active_account_names.get(account_id) or account_id
        self.status.setText(f"{display_name}: {message}")
        progress_match = re.search(r"(?:Listing|Draft)\s+(\d+)\s+of\s+(\d+)", str(message), re.I)
        if progress_match:
            current, total = (int(progress_match.group(1)), int(progress_match.group(2)))
            self.progress_bar.setRange(0, max(1, total))
            self.progress_bar.setValue(max(0, current - 1))
            unit = "Draft" if "creating drafts" in str(message).casefold() else "Listing"
            self.progress_title.setText(f"{display_name} • {unit} {current} of {total} • {message}")
        simple = str(message).casefold()
        if account_id not in self._attention_spoken and any(term in simple for term in ("needs attention", "could not confirm", "login required")):
            self._attention_spoken.add(account_id)
            VoiceAlertService.get_instance().notify(
                "attention", "This listing needs your attention. Please check the screen."
            )
        if hasattr(self, "saved_accounts"):
            self.saved_accounts.refresh()

    def _pump_runs(self):
        if self._automation_paused:
            return
        while self._pending_runs and self._active_runs < self._max_parallel:
            request, job_id = self._pending_runs.pop(0)
            self._active_runs += 1
            WorkspaceStorage.update_job(job_id, "running", "Starting isolated browser runner")
            request.account.status = "Running"
            if any(item.id == request.account.id for item in AccountStorage.load_accounts()):
                AccountStorage.update_account(request.account)
            
            # Register account name for the status-update slot lookup.
            self._active_account_names[request.account.id or ""] = (
                request.account.name or request.account.id or ""
            )

            def update_status_live(msg: str, req=request):
                # This closure is called from the FunctionWorker thread.
                # NEVER touch Qt widgets here — emit a signal instead.
                # Signal emission is thread-safe and Qt will deliver the
                # connected slot on the GUI thread via the event loop.
                req.account.status = msg  # plain Python attr write — thread-safe
                self._runner_status_update.emit(req.account.id or "", msg)

            request.status_callback = update_status_live
            request.pause_gate = self._pause_gate

            def confirm_draft(info: dict):
                event = threading.Event()
                answer = {"action": "pause"}
                self._draft_confirmation_requested.emit(info, event, answer)
                event.wait()
                return str(answer.get("action") or "pause")

            request.draft_confirmation_callback = confirm_draft

            def confirm_batch(info: dict):
                event = threading.Event()
                answer = {"action": "pause"}
                self._draft_batch_confirmation_requested.emit(info, event, answer)
                event.wait()
                return str(answer.get("action") or "pause")

            request.draft_batch_confirmation_callback = confirm_batch
            worker = FunctionWorker(lambda run_request=request: MarketplaceAutomationRunner().run(run_request))
            receiver = WorkerReceiver(
                lambda result, jid=job_id, req=request: self._runner_finished(jid, req, result),
                lambda error, jid=job_id, req=request: self._runner_failed(jid, req, error),
                self,
            )
            self._run_workers[job_id] = (worker, receiver)
            worker.signals.result.connect(receiver.handle_result, Qt.QueuedConnection)
            worker.signals.error.connect(receiver.handle_error, Qt.QueuedConnection)
            QThreadPool.globalInstance().start(worker)

    def _runner_finished(self, job_id: str, request: AutomationRequest, result: AutomationResult):
        self._run_workers.pop(job_id, None)
        self._active_runs = max(0, self._active_runs - 1)
        self._run_finished_count += 1
        # Remove name registry entry so stale IDs don't accumulate.
        self._active_account_names.pop(request.account.id or "", None)
        if not result.success:
            self._run_failed_count += 1
        self._batch_results.append((request, result))
        if result.status == "rate_limited":
            VoiceAlertService.get_instance().notify(
                "error",
                "Facebook reached its new listing limit while saving drafts. This account stopped safely.",
            )
        elif not result.success:
            VoiceAlertService.get_instance().notify(
                "error",
                "This automation stopped and needs your attention. Please check the message on screen.",
            )
        elif result.status in {"review_required", "nothing_to_do", "opened"}:
            VoiceAlertService.get_instance().notify(
                "warning",
                "This automation finished without publishing. Please check the result on screen.",
            )
        WorkspaceStorage.update_job(
            job_id,
            result.status,
            result.message,
            actions=result.actions,
            evidence_path=result.evidence_path,
            details=result.details,
        )
        AutomationValidationStorage.record(
            request.definition.key, result.status, result.success, result.message
        )
        if result.status == "review_required":
            request.account.status = "Ready for Review"
        elif result.status == "id_banned":
            request.account.status = "ID Banned"
        else:
            request.account.status = "Completed" if result.success else result.status.replace("_", " ").title()
        if any(item.id == request.account.id for item in AccountStorage.load_accounts()):
            AccountStorage.update_account(request.account)
        self.status.setObjectName("ErrorLabel" if self._run_failed_count else "SuccessMessageLabel")
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        if result.status == "review_required":
            outcome = "READY FOR REVIEW"
        elif result.status == "id_banned":
            outcome = "ID BANNED"
        else:
            outcome = result.status.replace("_", " ").upper()
        self.status.setWordWrap(True)
        remaining = max(0, self._run_total - self._run_finished_count)
        self.status.setText(
            f"Accounts completed: {self._run_finished_count} of {self._run_total} • Remaining: {remaining}\n"
            f"{request.account.name}: {result.message}"
        )
        self.saved_accounts.refresh()
        self.batch_auth.refresh()
        self.batch_cookies.refresh()
        self._update_runner_readiness()
        self.workspace_changed.emit()
        self._pump_runs()
        if self._run_finished_count == self._run_total and self._active_runs == 0 and not self._pending_runs:
            self._automation_paused = False
            self._pause_gate.set()
            self.start_button.setEnabled(True)
            self.pause_button.setEnabled(False)
            self.pause_button.setText("Pause")
            self.pause_button.setIcon(tabler_icon("player-pause", "#60A5FA"))
            try:
                from fbmarketsuite.services.auto_resume_service import AutoResumeService
                AutoResumeService.discard_active_session()
            except Exception:
                pass
            QTimer.singleShot(0, self._show_batch_summary)

    def _show_batch_summary(self):
        if not self._batch_results:
            return
        requested = saved = completed = waiting = attention = 0
        completed_accounts = 0
        failed_accounts = 0
        result_messages = []
        for _request, result in self._batch_results:
            details = result.details or {}
            item_requested = int(details.get("requested", details.get("phase1_completed", 0)) or 0)
            item_completed = int(details.get("listings_published", details.get("phase3_published", 0)) or 0)
            if result.success and not item_requested:
                item_requested = item_completed = 1
            requested += item_requested
            completed += item_completed
            saved += int(details.get("drafts_saved", details.get("drafts_created", 0)) or 0)
            waiting += int(details.get("publish_pending", 0) or 0)
            attention += int(details.get("needs_attention", 0) or 0)
            if result.success:
                completed_accounts += 1
            else:
                failed_accounts += 1
                if not int(details.get("needs_attention", 0) or 0):
                    attention += 1
            result_messages.append(f"{_request.account.name}: {result.message}")

        box = QMessageBox(self)
        if attention or waiting or failed_accounts:
            box.setIcon(QMessageBox.Warning)
            box.setWindowTitle("Work paused" if waiting and not attention else "Work finished with issues")
            box.setText(
                f"{saved} drafts saved.\n{completed} listings published.\n"
                f"{waiting} waiting.\n{attention} need attention."
            )
            box.setInformativeText(
                f"Accounts completed: {completed_accounts} of {len(self._batch_results)}. "
                "Open Job History to review what stopped.\n\n" + "\n".join(result_messages[:3])
            )
            VoiceAlertService.get_instance().notify(
                "error" if failed_accounts else "warning",
                "The automation stopped or some listings need your attention. Please check the screen.",
            )
            review_button = box.addButton("Review Issues", QMessageBox.ActionRole)
            support_button = box.addButton("Send to Support", QMessageBox.ActionRole)
            box.addButton("Done", QMessageBox.AcceptRole)
        else:
            box.setIcon(QMessageBox.Information)
            box.setWindowTitle("Work done")
            box.setText(
                f"All work is done.\n{saved} drafts created.\n{completed or requested} listings published."
                if requested else "All selected accounts are finished."
            )
            box.setInformativeText(f"Accounts processed: {len(self._batch_results)}.")
            VoiceAlertService.get_instance().notify(
                "completion", "All selected accounts are finished."
            )
            review_button = support_button = None
            box.setStandardButtons(QMessageBox.Ok)
        box.exec()
        clicked = box.clickedButton()
        if review_button is not None and clicked is review_button:
            parent = self.parent()
            while parent is not None and not hasattr(parent, "show_page"):
                parent = parent.parent()
            if parent is not None:
                parent.show_page("jobs")
        elif support_button is not None and clicked is support_button:
            reference = f"ERR-{datetime.now().year}-{uuid4().hex[:5].upper()}"
            message = (
                f"Application issue report\n\nApp: {APP_NAME} v{APP_VERSION}\n"
                f"Task: Publish listings\nCompleted: {completed}/{requested}\n"
                f"Needs attention: {attention}\nError reference: {reference}\n\n"
                "Please describe what you saw: "
            )
            _open_url_safely(f"{SUPPORT_WHATSAPP_BASE_URL}?text={urllib.parse.quote(message)}")
        self._batch_results = []

    def _show_draft_confirmation(self, info: dict, event: threading.Event, answer: dict):
        try:
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Warning)
            box.setWindowTitle("Please confirm the draft")
            box.setText("I found the newest draft, but its details are different from what I expected.")
            box.setInformativeText(
                f"Expected title: {info.get('expected_title', '—')}\n"
                f"Found title: {info.get('found_title', '—')}\n\n"
                f"Expected price: {info.get('expected_price', '—')}\n"
                f"Found price: {info.get('found_price', '—')}\n\n"
                "Check the open browser before you continue."
            )
            continue_button = box.addButton("Continue With This Draft", QMessageBox.AcceptRole)
            skip_button = box.addButton("Skip This Draft", QMessageBox.ActionRole)
            pause_button = box.addButton("Pause Automation", QMessageBox.RejectRole)
            VoiceAlertService.get_instance().notify(
                "attention", "I found a draft, but the title is different. Please check the screen."
            )
            box.exec()
            clicked = box.clickedButton()
            answer["action"] = "continue" if clicked is continue_button else ("skip" if clicked is skip_button else "pause")
        finally:
            event.set()

    def _show_draft_batch_confirmation(self, info: dict, event: threading.Event, answer: dict):
        try:
            saved = int(info.get("saved", 0) or 0)
            found = int(info.get("found", 0) or 0)
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Warning)
            box.setWindowTitle("Draft Batch Needs Attention")
            box.setText(f"We saved {saved} listings, but I could only find {found} recent drafts.")
            box.setInformativeText("The drafts page is open. Choose what the automation should do next.")
            retry_button = box.addButton("Try Again", QMessageBox.AcceptRole)
            continue_button = box.addButton(f"Continue With {found}", QMessageBox.ActionRole)
            box.addButton("Open Drafts", QMessageBox.ActionRole)
            box.addButton("Pause", QMessageBox.RejectRole)
            VoiceAlertService.get_instance().notify("attention", "The draft batch needs your attention.")
            box.exec()
            clicked = box.clickedButton()
            answer["action"] = "retry" if clicked is retry_button else ("continue" if clicked is continue_button else "pause")
        finally:
            event.set()

    def _runner_failed(self, job_id: str, request: AutomationRequest, error: object):
        result = AutomationResult(False, "error", f"Runner stopped safely: {error}")
        self._runner_finished(job_id, request, result)
