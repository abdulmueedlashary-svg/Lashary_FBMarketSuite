"""Reusable listing draft editor for item, vehicle, and property workflows."""

from pathlib import Path

from PySide6.QtCore import QThreadPool, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QCheckBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QMessageBox,
    QScrollArea,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.automation.registry import AutomationDefinition
from fbmarketsuite.automation.runner import AutomationRequest, AutomationResult, MarketplaceAutomationRunner
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage
from fbmarketsuite.services.listing_schema import LISTING_CONFIG
from fbmarketsuite.ui.async_worker import FunctionWorker, WorkerReceiver
from fbmarketsuite.ui.components.image_preview_gallery import ImagePreviewGallery


class ListingPage(QWidget):
    workspace_changed = Signal()

    def __init__(self, listing_type: str, parent=None):
        super().__init__(parent)
        self.listing_type = listing_type
        self.config = LISTING_CONFIG[listing_type]
        self.current_draft_id = ""
        self._worker = None
        self._receiver = None
        self._job_id = ""
        self.extra_fields: dict[str, QWidget] = {}
        self.image_paths: list[str] = []
        self._setup_ui()
        self.refresh()

    def _setup_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(14)

        title = QLabel(self.config["title"])
        title.setObjectName("HeaderLabel")
        subtitle = QLabel(self.config["subtitle"])
        subtitle.setObjectName("SubHeaderLabel")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        grid = QGridLayout()
        grid.setHorizontalSpacing(24)
        grid.setVerticalSpacing(16)
        left = QFormLayout()
        right = QFormLayout()
        left.setVerticalSpacing(14)
        left.setHorizontalSpacing(16)
        right.setVerticalSpacing(14)
        right.setHorizontalSpacing(16)
        left.setRowWrapPolicy(QFormLayout.WrapLongRows)
        right.setRowWrapPolicy(QFormLayout.WrapLongRows)

        self.account = QComboBox()
        self.account.setMinimumHeight(34)
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Listing title")
        self.title_input.setMinimumHeight(34)
        self.price = QLineEdit()
        self.price.setPlaceholderText("Price")
        self.price.setMinimumHeight(34)
        left.addRow("Account profile", self.account)
        left.addRow("Title", self.title_input)
        left.addRow("Price", self.price)

        for index, (key, label, kind, options) in enumerate(self.config["fields"]):
            if kind == "combo":
                widget = QComboBox()
                widget.addItems(options)
                widget.setMinimumHeight(34)
            elif kind == "spin":
                widget = QSpinBox()
                widget.setRange(options[0], options[1])
                widget.setMinimumHeight(34)
            elif kind == "check":
                widget = QCheckBox("Yes")
            else:
                widget = QLineEdit()
                widget.setPlaceholderText(options)
                widget.setMinimumHeight(34)
            self.extra_fields[key] = widget
            (left if index % 2 == 0 else right).addRow(label, widget)

        self.locations = QTextEdit()
        self.locations.setPlaceholderText("One target city or location per line")
        self.locations.setMinimumHeight(80)
        self.description = QTextEdit()
        self.description.setPlaceholderText("Description template")
        self.description.setMinimumHeight(100)
        right.addRow("Locations", self.locations)
        right.addRow("Description", self.description)

        grid.addLayout(left, 0, 0)
        grid.addLayout(right, 0, 1)
        layout.addLayout(grid)

        layout.addWidget(QLabel("Listing photos (Visual preview)"))
        self.image_gallery = ImagePreviewGallery(max_images=10)
        self.image_gallery.images_changed.connect(lambda paths: setattr(self, "image_paths", paths))
        layout.addWidget(self.image_gallery)

        action_row = QHBoxLayout()
        self.status = QLabel("")
        self.status.setObjectName("MutedLabel")
        new_button = QPushButton("New draft")
        new_button.setObjectName("SecondaryButton")
        new_button.clicked.connect(self.clear_form)
        save_button = QPushButton("Save draft")
        save_button.setObjectName("PrimaryButton")
        save_button.clicked.connect(self.save_draft)
        open_button = QPushButton("Run listing automation")
        open_button.setObjectName("PrimaryButton")
        open_button.clicked.connect(self.prepare_workspace)
        self.run_button = open_button
        action_row.addWidget(self.status, 1)
        action_row.addWidget(new_button)
        action_row.addWidget(save_button)
        action_row.addWidget(open_button)
        layout.addLayout(action_row)

        drafts_title = QLabel("Recent drafts")
        drafts_title.setObjectName("SectionLabel")
        layout.addWidget(drafts_title)
        self.drafts = QListWidget()
        self.drafts.setMinimumHeight(130)
        self.drafts.itemDoubleClicked.connect(self.load_selected_draft)
        layout.addWidget(self.drafts)

        scroll.setWidget(content)
        outer.addWidget(scroll)

    def refresh(self):
        selected = self.account.currentData() if self.account.count() else ""
        self.account.clear()
        self.account.addItem("Select an account", "")
        for account in AccountStorage.load_accounts():
            self.account.addItem(f"{account.name} — {account.group_name}", account.id)
        index = self.account.findData(selected)
        self.account.setCurrentIndex(max(0, index))
        self._refresh_drafts()

    def _refresh_drafts(self):
        self.drafts.clear()
        for draft in WorkspaceStorage.load_drafts():
            if draft.get("listing_type") != self.listing_type:
                continue
            payload = draft.get("payload", {})
            item_text = f"{payload.get('title') or 'Untitled'}  •  {payload.get('price') or 'No price'}  •  {draft.get('updated_at', '')[:16].replace('T', ' ')}"
            from PySide6.QtWidgets import QListWidgetItem
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, draft.get("id"))
            self.drafts.addItem(item)

    def choose_images(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Choose listing photos", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if paths:
            self.image_paths = list(dict.fromkeys(self.image_paths + paths))
            self._render_images()

    def clear_images(self):
        self.image_paths = []
        self._render_images()

    def _render_images(self):
        self.images.clear()
        self.images.addItems([Path(path).name for path in self.image_paths])

    def _payload(self) -> dict:
        extras = {}
        for key, widget in self.extra_fields.items():
            if isinstance(widget, QComboBox):
                extras[key] = widget.currentText()
            elif isinstance(widget, QSpinBox):
                extras[key] = widget.value()
            elif isinstance(widget, QCheckBox):
                extras[key] = widget.isChecked()
            else:
                extras[key] = widget.text().strip()
        return {
            "account_id": self.account.currentData() or "",
            "title": self.title_input.text().strip(),
            "price": self.price.text().strip(),
            "description": self.description.toPlainText().strip(),
            "locations": [line.strip() for line in self.locations.toPlainText().splitlines() if line.strip()],
            "images": self.image_gallery.get_images(),
            **extras,
        }

    def save_draft(self) -> dict | None:
        payload = self._payload()
        if not payload["title"]:
            self._show_status("Enter a listing title first.", error=True)
            return None
        draft = WorkspaceStorage.save_draft(self.listing_type, payload, self.current_draft_id)
        self.current_draft_id = draft["id"]
        self._refresh_drafts()
        self.workspace_changed.emit()
        self._show_status("Draft saved locally.")
        return draft

    def prepare_workspace(self):
        draft = self.save_draft()
        if not draft:
            return
        account_id = self.account.currentData()
        account = next((item for item in AccountStorage.load_accounts() if item.id == account_id), None)
        if not account:
            self._show_status("Select an account profile first.", error=True)
            return
        settings = SettingsStorage.load_settings()
        mode = settings.get("automation_execution_mode", "DRAFT_PUBLISH")
        if mode == "AUTOMATIC":
            answer = QMessageBox.warning(
                self,
                "Confirm automatic submission",
                "Automatic mode can submit this listing to Facebook. Continue?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return

        payload = self._payload()
        payload["_listing_kind"] = self.listing_type
        payload["condition"] = payload.get("condition", "New")
        payload["category"] = payload.get("category", "Miscellaneous")
        target_path = "/marketplace/create/vehicle" if self.listing_type == "vehicle" else (
            "/marketplace/create/rental"
            if payload.get("listing_type") == "For Rent"
            else "/marketplace/create/propertyforsale"
        )
        definition = AutomationDefinition(
            f"{self.listing_type}-listing",
            self.config["title"],
            "create_listing",
            f"Prepare a {self.listing_type} listing.",
            target_path,
            True,
        )
        request = AutomationRequest(
            definition,
            account,
            f"{self.listing_type.title()} draft",
            {"mode": "products", "products": [payload]},
            settings,
        )
        job = WorkspaceStorage.add_job(
            self.listing_type,
            account.id,
            draft["id"],
            f"Starting {self.listing_type} listing in {mode.title()} mode.",
        )
        self._job_id = job["id"]
        self.run_button.setEnabled(False)
        self._show_status("Opening the isolated profile and preparing the form…")
        self._worker = FunctionWorker(lambda: MarketplaceAutomationRunner().run(request))
        self._receiver = WorkerReceiver(self._run_finished, self._run_failed, self)
        self._worker.signals.result.connect(self._receiver.handle_result, Qt.QueuedConnection)
        self._worker.signals.error.connect(self._receiver.handle_error, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(self._worker)

    def _run_finished(self, result: AutomationResult):
        WorkspaceStorage.update_job(
            self._job_id,
            result.status,
            result.message,
            actions=result.actions,
            evidence_path=result.evidence_path,
            details=result.details,
        )
        self.run_button.setEnabled(True)
        self._show_status(result.message, error=not result.success)
        self.workspace_changed.emit()

    def _run_failed(self, error):
        message = f"Runner stopped safely: {error}"
        WorkspaceStorage.update_job(self._job_id, "error", message)
        self.run_button.setEnabled(True)
        self._show_status(message, error=True)
        self.workspace_changed.emit()

    def load_selected_draft(self, item):
        draft_id = item.data(Qt.UserRole)
        draft = next((entry for entry in WorkspaceStorage.load_drafts() if entry.get("id") == draft_id), None)
        if not draft:
            return
        payload = draft.get("payload", {})
        self.current_draft_id = draft_id
        self.title_input.setText(payload.get("title", ""))
        self.price.setText(payload.get("price", ""))
        self.description.setPlainText(payload.get("description", ""))
        self.locations.setPlainText("\n".join(payload.get("locations", [])))
        self.image_paths = list(payload.get("images", []))
        self.image_gallery.set_images(self.image_paths)
        account_index = self.account.findData(payload.get("account_id", ""))
        self.account.setCurrentIndex(max(0, account_index))
        for key, widget in self.extra_fields.items():
            value = payload.get(key, "")
            if isinstance(widget, QComboBox):
                index = widget.findText(str(value))
                widget.setCurrentIndex(max(0, index))
            elif isinstance(widget, QSpinBox):
                widget.setValue(int(value or widget.minimum()))
            elif isinstance(widget, QCheckBox):
                widget.setChecked(bool(value))
            else:
                widget.setText(str(value))
        self._show_status("Draft loaded.")

    def clear_form(self):
        self.current_draft_id = ""
        self.title_input.clear()
        self.price.clear()
        self.description.clear()
        self.locations.clear()
        self.image_paths = []
        self.image_gallery.clear()
        self._show_status("New draft ready.")

    def _show_status(self, text: str, error: bool = False):
        self.status.setObjectName("ErrorLabel" if error else "SuccessMessageLabel")
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        self.status.setText(text)
