"""User-directed Marketplace page data collection with CSV export."""

import csv
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

from PySide6.QtCore import QThreadPool, Signal, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.automation.registry import AutomationDefinition
from fbmarketsuite.automation.runner import AutomationRequest, AutomationResult, MarketplaceAutomationRunner
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage
from fbmarketsuite.ui.async_worker import FunctionWorker, WorkerReceiver


class ScrapeDataPage(QWidget):
    workspace_changed = Signal()

    FIELD_LABELS = {
        "title": "Title",
        "price": "Price",
        "description": "Description",
        "condition": "Condition",
        "image": "Main image URL",
        "page_text": "Visible page text",
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._receiver = None
        self._job_id = ""
        self._setup_ui()
        self.refresh()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(14)
        title = QLabel("Scrape Data")
        title.setObjectName("HeaderLabel")
        subtitle = QLabel("Collect selected fields from Marketplace URLs you provide and export the results to CSV.")
        subtitle.setObjectName("SubHeaderLabel")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        card = QFrame()
        card.setObjectName("ControlCard")
        content = QVBoxLayout(card)
        content.setContentsMargins(18, 16, 18, 16)
        content.setSpacing(12)
        content.addWidget(QLabel("Account profile"))
        self.account = QComboBox()
        content.addWidget(self.account)
        content.addWidget(QLabel("Marketplace URLs (one per line)"))
        self.urls = QTextEdit()
        self.urls.setMinimumHeight(130)
        self.urls.setPlaceholderText("https://www.facebook.com/marketplace/item/...")
        content.addWidget(self.urls)
        content.addWidget(QLabel("Fields to collect"))
        fields = QGridLayout()
        self.field_checks = {}
        for index, (key, label) in enumerate(self.FIELD_LABELS.items()):
            check = QCheckBox(label)
            check.setChecked(key != "page_text")
            fields.addWidget(check, index // 3, index % 3)
            self.field_checks[key] = check
        content.addLayout(fields)

        output_row = QHBoxLayout()
        self.output = QLineEdit()
        self.output.setReadOnly(True)
        self.output.setPlaceholderText("Choose a CSV output file")
        browse = QPushButton("Choose CSV")
        browse.setObjectName("SecondaryButton")
        browse.clicked.connect(self.choose_output)
        output_row.addWidget(self.output, 1)
        output_row.addWidget(browse)
        content.addLayout(output_row)
        layout.addWidget(card, 1)

        self.status = QLabel("")
        self.status.setObjectName("MutedLabel")
        run = QPushButton("Start data collection")
        run.setObjectName("PrimaryButton")
        run.setMinimumHeight(48)
        run.clicked.connect(self.start)
        layout.addWidget(self.status)
        layout.addWidget(run)
        self.run_button = run

    @staticmethod
    def _valid_marketplace_url(value: str) -> bool:
        parsed = urlparse(value)
        host = (parsed.hostname or "").lower()
        return (
            parsed.scheme == "https"
            and (host == "facebook.com" or host.endswith(".facebook.com"))
            and "/marketplace/" in parsed.path
        )

    def refresh(self):
        selected = self.account.currentData() if self.account.count() else ""
        self.account.clear()
        self.account.addItem("Select an account", "")
        for account in AccountStorage.load_accounts():
            self.account.addItem(f"{account.name} — {account.group_name}", account.id)
        self.account.setCurrentIndex(max(0, self.account.findData(selected)))

    def choose_output(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save collected data", "marketplace_data.csv", "CSV (*.csv)")
        if path:
            self.output.setText(path if path.lower().endswith(".csv") else path + ".csv")

    def start(self):
        account_id = self.account.currentData()
        account = next((item for item in AccountStorage.load_accounts() if item.id == account_id), None)
        urls = [line.strip() for line in self.urls.toPlainText().splitlines() if line.strip()]
        fields = [key for key, check in self.field_checks.items() if check.isChecked()]
        if not account:
            self._show("Select an account profile first.", True)
            return
        if not urls or any(not self._valid_marketplace_url(url) for url in urls):
            self._show("Enter valid https://facebook.com/marketplace/ URLs, one per line.", True)
            return
        if not fields:
            self._show("Select at least one field.", True)
            return
        if not self.output.text().strip():
            self._show("Choose a CSV output file first.", True)
            return
        settings = SettingsStorage.load_settings()
        definition = AutomationDefinition(
            f"scrape-{uuid4().hex[:8]}", "Scrape Data", "scrape_listing",
            "Collect selected fields from user-supplied Marketplace pages.", "/marketplace/",
        )
        request = AutomationRequest(
            definition, account, "Scrape Data", {"urls": urls, "fields": fields}, settings,
            target_url_override=urls[0],
        )
        job = WorkspaceStorage.add_job("Scrape Data", account.id, self.output.text(), f"Collecting {len(urls)} page(s)")
        self._job_id = job["id"]
        self.run_button.setEnabled(False)
        self._show("Opening the isolated account and collecting selected fields…")
        self._worker = FunctionWorker(lambda: MarketplaceAutomationRunner().run(request))
        self._receiver = WorkerReceiver(self._finished, self._failed, self)
        self._worker.signals.result.connect(self._receiver.handle_result, Qt.QueuedConnection)
        self._worker.signals.error.connect(self._receiver.handle_error, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(self._worker)

    def _finished(self, result: AutomationResult):
        error = not result.success
        if result.success:
            rows = result.details.get("rows", [])
            try:
                columns = list(dict.fromkeys(key for row in rows for key in row))
                with Path(self.output.text()).open("w", newline="", encoding="utf-8-sig") as handle:
                    writer = csv.DictWriter(handle, fieldnames=columns)
                    writer.writeheader()
                    writer.writerows(rows)
                message = f"Saved {len(rows)} row(s) to {self.output.text()}."
            except OSError as exc:
                error = True
                message = f"Could not save the CSV: {exc}"
        else:
            message = result.message
        WorkspaceStorage.update_job(
            self._job_id, "error" if error else result.status, message,
            actions=result.actions, evidence_path=result.evidence_path, details=result.details,
        )
        self.run_button.setEnabled(True)
        self._show(message, error)
        self.workspace_changed.emit()

    def _failed(self, error):
        WorkspaceStorage.update_job(self._job_id, "error", f"Runner stopped safely: {error}")
        self.run_button.setEnabled(True)
        self._show(f"Runner stopped safely: {error}", True)
        self.workspace_changed.emit()

    def _show(self, text: str, error: bool = False):
        self.status.setObjectName("ErrorLabel" if error else "SuccessMessageLabel")
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        self.status.setText(text)
