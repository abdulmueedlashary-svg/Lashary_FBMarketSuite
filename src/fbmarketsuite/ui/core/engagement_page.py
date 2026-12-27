"""Review-first Like and Comment workflow for a user-supplied Facebook post."""

from urllib.parse import urlparse
from uuid import uuid4

from PySide6.QtCore import QThreadPool, Signal, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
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


class EngagementPage(QWidget):
    workspace_changed = Signal()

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
        title = QLabel("Like & Comment")
        title.setObjectName("HeaderLabel")
        subtitle = QLabel(
            "Open one Facebook post in an isolated account profile. Review mode prepares the action without submitting it."
        )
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
        content.addWidget(QLabel("Facebook post URL"))
        self.post_url = QTextEdit()
        self.post_url.setMaximumHeight(72)
        self.post_url.setPlaceholderText("https://www.facebook.com/...")
        content.addWidget(self.post_url)

        choices = QHBoxLayout()
        self.like = QCheckBox("Like")
        self.like.setChecked(True)
        self.comment = QCheckBox("Comment")
        self.comment.setChecked(True)
        choices.addWidget(self.like)
        choices.addWidget(self.comment)
        choices.addStretch()
        content.addLayout(choices)
        content.addWidget(QLabel("Comments (one per line; the first is used for this run)"))
        self.comments = QTextEdit()
        self.comments.setPlaceholderText("Write a genuine comment you want to review before posting")
        self.comments.setMinimumHeight(130)
        content.addWidget(self.comments)
        layout.addWidget(card)

        safety = QLabel(
            "Automatic mode can perform the final Like/Comment action. Keep Review mode enabled in Settings unless you intentionally want that external action."
        )
        safety.setObjectName("MutedLabel")
        safety.setWordWrap(True)
        layout.addWidget(safety)
        layout.addStretch()
        self.status = QLabel("")
        self.status.setObjectName("MutedLabel")
        run = QPushButton("Open and prepare action")
        run.setObjectName("PrimaryButton")
        run.setMinimumHeight(48)
        run.clicked.connect(self.start)
        layout.addWidget(self.status)
        layout.addWidget(run)
        self.run_button = run

    @staticmethod
    def _valid_facebook_url(value: str) -> bool:
        parsed = urlparse(value)
        host = (parsed.hostname or "").lower()
        return parsed.scheme == "https" and (host == "facebook.com" or host.endswith(".facebook.com"))

    def refresh(self):
        selected = self.account.currentData() if self.account.count() else ""
        self.account.clear()
        self.account.addItem("Select an account", "")
        for account in AccountStorage.load_accounts():
            self.account.addItem(f"{account.name} — {account.group_name}", account.id)
        self.account.setCurrentIndex(max(0, self.account.findData(selected)))

    def start(self):
        account_id = self.account.currentData()
        account = next((item for item in AccountStorage.load_accounts() if item.id == account_id), None)
        url = self.post_url.toPlainText().strip().splitlines()[0] if self.post_url.toPlainText().strip() else ""
        comments = [line.strip() for line in self.comments.toPlainText().splitlines() if line.strip()]
        if not account:
            self._show("Select an account profile first.", True)
            return
        if not self._valid_facebook_url(url):
            self._show("Enter a valid https://facebook.com post URL.", True)
            return
        if not self.like.isChecked() and not self.comment.isChecked():
            self._show("Enable Like, Comment, or both.", True)
            return
        if self.comment.isChecked() and not comments:
            self._show("Add at least one comment.", True)
            return
        settings = SettingsStorage.load_settings()
        if settings.get("automation_execution_mode") == "AUTOMATIC":
            answer = QMessageBox.warning(
                self,
                "Confirm external action",
                "Automatic mode will perform the requested Like/Comment action on Facebook. Continue?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return
        definition = AutomationDefinition(
            f"engagement-{uuid4().hex[:8]}",
            "Like & Comment",
            "engagement",
            "Prepare or perform a user-requested post interaction.",
            "/",
        )
        request = AutomationRequest(
            definition,
            account,
            "Engagement",
            {"like_enabled": self.like.isChecked(), "comment_enabled": self.comment.isChecked(), "comments": comments},
            settings,
            target_url_override=url,
        )
        job = WorkspaceStorage.add_job("Like & Comment", account.id, url, "Starting isolated browser")
        self._job_id = job["id"]
        self.run_button.setEnabled(False)
        self._show("Opening the isolated profile…")
        self._worker = FunctionWorker(lambda: MarketplaceAutomationRunner().run(request))
        self._receiver = WorkerReceiver(self._finished, self._failed, self)
        self._worker.signals.result.connect(self._receiver.handle_result, Qt.QueuedConnection)
        self._worker.signals.error.connect(self._receiver.handle_error, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(self._worker)

    def _finished(self, result: AutomationResult):
        WorkspaceStorage.update_job(
            self._job_id, result.status, result.message, actions=result.actions,
            evidence_path=result.evidence_path, details=result.details,
        )
        self.run_button.setEnabled(True)
        self._show(result.message, not result.success)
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
