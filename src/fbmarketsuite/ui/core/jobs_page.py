"""Prepared workspace job history."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage


class JobsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(14)
        title = QLabel("Job History")
        title.setObjectName("HeaderLabel")
        note = QLabel("See drafts saved, listings published, waiting work, and items that need attention.")
        note.setObjectName("SubHeaderLabel")
        refresh = QPushButton("Refresh")
        refresh.setObjectName("SecondaryButton")
        refresh.clicked.connect(self.refresh)
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels([
            "Created", "Account", "Work", "Drafts saved", "Published", "Waiting", "Needs attention", "Result"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(title)
        layout.addWidget(note)
        layout.addWidget(refresh, alignment=Qt.AlignLeft)
        layout.addWidget(self.table, 1)
        self.refresh()

    def refresh(self):
        account_names = {item.id: item.name for item in AccountStorage.load_accounts()}
        jobs = WorkspaceStorage.load_jobs()
        self.table.setRowCount(len(jobs))
        for row, job in enumerate(jobs):
            details = job.get("details") if isinstance(job.get("details"), dict) else {}
            requested = int(details.get("drafts_requested", details.get("requested", 0)) or 0)
            saved = int(details.get("drafts_saved", details.get("drafts_created", details.get("phase1_completed", 0))) or 0)
            published = int(details.get("publish_completed", details.get("listings_published", details.get("phase3_published", 0))) or 0)
            waiting = int(details.get("publish_pending", 0) or 0)
            attention = int(details.get("needs_attention", 0) or 0)
            raw_status = str(job.get("status", "") or "").replace("_", " ").title()
            result = str(job.get("message", "") or raw_status)
            if result.startswith("Phase 1:"):
                result = "Older run — open its saved details for the technical result."
            values = (
                str(job.get("created_at", ""))[:16].replace("T", " "),
                account_names.get(job.get("account_id", ""), "Removed account"),
                str(job.get("job_type", "")).title(),
                f"{saved}/{requested}" if requested else str(saved),
                str(published),
                str(waiting),
                str(attention),
                result,
            )
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(value))
