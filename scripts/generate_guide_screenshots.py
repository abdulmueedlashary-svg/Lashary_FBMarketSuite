"""Generate guide images from the real Qt screens using safe sample data."""

from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "windows" if os.name == "nt" else "offscreen")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from fbmarketsuite.licensing.account_status import AccountStatus
from fbmarketsuite.models.plan import SubscriptionPlan
from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.storage.local_storage import LocalStorage
from fbmarketsuite.ui.core.account_manager_page import AccountManagerPage
from fbmarketsuite.ui.core.automation_workspace_page import AutomationWorkspacePage
from fbmarketsuite.ui.core.dashboard_page import DashboardPage
from fbmarketsuite.ui.core.engagement_page import EngagementPage
from fbmarketsuite.ui.core.item_data_dialog import ItemDataDialog
from fbmarketsuite.ui.core.jobs_page import JobsPage
from fbmarketsuite.ui.core.how_to_use_page import HowToUsePage
from fbmarketsuite.ui.core.scrape_data_page import ScrapeDataPage
from fbmarketsuite.ui.core.support_center_dialog import SupportCenterDialog, SupportChatDialog
from fbmarketsuite.ui.themes.theme_manager import ThemeManager, ThemeMode


ACCOUNT = {
    "id": "sample-profile-01",
    "name": "Example Marketplace ID",
    "sub_name": "Main shop",
    "login_method": "cookies",
    "username": "example@sample.invalid",
    "group_name": "Demo Group",
    "preferred_browser": "auto",
    "status": "Ready",
    "c_user": "1234567890",
}

GROUP = {
    "mode": "standard",
    "standard": {
        "tabs": 4,
        "min_price": "45",
        "max_price": "85",
        "category": "Home & Garden",
        "condition": "New",
        "titles": ["Modern desk lamp", "Minimal side table", "Soft reading chair", "Storage shelf"],
        "description": "Clean condition. Review the listing details before publishing.",
        "tags": ["home", "modern"],
        "locations": ["New York, New York", "Brooklyn, New York", "Queens, New York"],
        "images": [],
        "title_mode": "Sequential",
        "tracking": "Disabled",
        "hide_from_friends": True,
        "door_dropoff": False,
        "door_pickup": False,
        "public_meetup": True,
        "change_browsing_location": True,
    },
    "products": [],
}

NOW = datetime.now(timezone.utc).isoformat()


def sample_load_json(filename: str):
    payloads = {
        "settings.json": {"theme": "AURORA", "color_grade": "HIGH"},
        "accounts.json": {"accounts": [ACCOUNT]},
        "automation_workspace.json": {
            "data_groups": {"item": {"Demo Listings": GROUP}},
            "assignments": {ACCOUNT["id"]: "Demo Listings"},
            "account_groups": ["Demo Group"],
        },
        "listing_drafts.json": {
            "drafts": [{"id": "draft-1", "listing_type": "item", "created_at": NOW}]
        },
        "job_history.json": {
            "jobs": [
                {
                    "id": "job-1",
                    "job_type": "item listing",
                    "account_id": ACCOUNT["id"],
                    "status": "ready for review",
                    "message": "4 drafts prepared successfully — review before publishing.",
                    "created_at": NOW,
                },
                {
                    "id": "job-2",
                    "job_type": "browser check",
                    "account_id": ACCOUNT["id"],
                    "status": "passed",
                    "message": "Isolated Chrome profile is signed in and ready.",
                    "created_at": NOW,
                },
            ]
        },
        "automation_validation.json": {},
    }
    return payloads.get(filename, {})


def capture(app: QApplication, widget, filename: str, size=(1180, 720)):
    output = ROOT / "src" / "fbmarketsuite" / "assets" / "guide" / filename
    output.parent.mkdir(parents=True, exist_ok=True)
    widget.resize(*size)
    widget.show()
    app.processEvents()
    widget.repaint()
    app.processEvents()
    pixmap = app.primaryScreen().grabWindow(int(widget.winId())) if os.name == "nt" else widget.grab()
    if not pixmap.save(str(output), "PNG"):
        raise RuntimeError(f"Could not save {output}")
    widget.close()
    app.processEvents()


def main():
    LocalStorage.load_json = classmethod(lambda cls, filename: sample_load_json(filename))
    app = QApplication.instance() or QApplication([])
    ThemeManager.get_instance().current_color_grade = "HIGH"
    ThemeManager.get_instance().apply_theme(app, ThemeMode.AURORA)

    profile = UserProfile(
        "sample-user", "customer@example.invalid", "Demo Customer",
        email_verified=True, status=AccountStatus.ACTIVE, seat_limit=3,
        plan=SubscriptionPlan("team3", "Team 3", "monthly"),
    )

    dashboard = DashboardPage()
    dashboard.set_user_profile(profile, refresh=False)
    dashboard.refresh(animate=False)
    capture(app, dashboard, "01_overview.png")
    capture(app, AccountManagerPage(), "02_accounts.png")
    capture(app, ItemDataDialog("Demo Listings"), "03_listing_data.png", (1240, 760))

    workspace = AutomationWorkspacePage()
    # QWidget.grab() on Windows can include hidden QTableWidget cell widgets
    # from non-current tabs. They are not visible in the real app, so remove
    # their sample rows before producing the guide image.
    workspace.batch_auth.table.setRowCount(0)
    workspace.batch_cookies.table.setRowCount(0)
    workspace.resize(1240, 760)
    workspace.show()
    app.processEvents()
    workspace.saved_accounts.refresh()
    app.processEvents()
    workspace.hide()
    capture(app, workspace, "04_choose_workflow.png", (1240, 760))
    fast_index = next(
        (index for index in range(workspace.automation_type.count())
         if "fast" in workspace.automation_type.itemText(index).lower()),
        0,
    )
    workspace.automation_type.setCurrentIndex(fast_index)
    workspace.content_scroll.verticalScrollBar().setValue(0)
    workspace.saved_accounts.refresh()
    app.processEvents()
    capture(app, workspace, "05_start_safely.png", (1240, 760))
    capture(app, EngagementPage(), "06_like_comment.png")
    capture(app, ScrapeDataPage(), "07_scrape_data.png")
    capture(app, JobsPage(), "08_results.png")
    guide = HowToUsePage()
    guide.resize(1280, 800)
    guide.show()
    app.processEvents()
    preview = ROOT / "scratch" / "how_to_use_preview.png"
    preview.parent.mkdir(parents=True, exist_ok=True)
    guide.grab().save(str(preview), "PNG")
    guide.close()

    support = SupportCenterDialog(profile)
    support.show()
    app.processEvents()
    support.grab().save(str(ROOT / "scratch" / "support_center_preview.png"), "PNG")
    support.close()

    class DemoSupportService:
        def list_messages(self, _profile):
            return True, [
                {"sender": "customer", "text": "I need help checking my account status.", "createdAt": NOW},
                {"sender": "support", "text": "Thanks — we received your message and will help you here.", "createdAt": NOW},
            ], ""

        def send_message(self, _profile, text):
            return True, {"sender": "customer", "text": text, "createdAt": NOW}, ""

    chat = SupportChatDialog(profile, service=DemoSupportService())
    chat.show()
    app.processEvents()
    chat._render_messages(DemoSupportService().list_messages(profile)[1])
    chat.status.setText("Conversation updated.")
    app.processEvents()
    chat.grab().save(str(ROOT / "scratch" / "support_chat_preview.png"), "PNG")
    chat.close()
    print("Generated 8 real UI guide screenshots.")


if __name__ == "__main__":
    main()
