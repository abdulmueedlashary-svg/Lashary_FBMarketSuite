"""QObject bridge between the QML workspace and the existing Python backend."""

from __future__ import annotations

import os
import threading
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from PySide6.QtCore import QObject, Property, QThreadPool, QUrl, Signal, Slot, Qt
from PySide6.QtGui import QDesktopServices, QGuiApplication

from fbmarketsuite.automation.registry import AUTOMATION_BY_NAME
from fbmarketsuite.automation.runner import AutomationRequest, AutomationResult, MarketplaceAutomationRunner
from fbmarketsuite.constants import (
    APP_NAME,
    APP_VERSION,
    PRIMARY_SUPPORT_NAME,
    SECONDARY_SUPPORT_NAME,
    SECONDARY_SUPPORT_WHATSAPP_BASE_URL,
    SECONDARY_SUPPORT_WHATSAPP_DISPLAY,
    SUPPORT_WHATSAPP_BASE_URL,
    SUPPORT_WHATSAPP_DISPLAY,
    get_logs_dir,
)
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.services.storage_maintenance import StorageMaintenance, StorageReport
from fbmarketsuite.services.voice_alerts import VoiceAlertService
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage
from fbmarketsuite.ui.async_worker import FunctionWorker, WorkerReceiver
from fbmarketsuite.utils.sanitizer import redact_sensitive_text, sanitize_error_message

from .models import DictListModel


class AppBridge(QObject):
    accountsChanged = Signal()
    jobsChanged = Signal()
    groupsChanged = Signal()
    metricsChanged = Signal()
    settingsChanged = Signal()
    profileChanged = Signal()
    automationStateChanged = Signal()
    toastRequested = Signal(str, str)
    decisionChanged = Signal()
    completionRequested = Signal(object)
    signOutRequested = Signal()
    exitRequested = Signal()
    statePacket = Signal(object)

    def __getattribute__(self, name: str) -> Any:
        if name == "activationCountdown":
            return self._get_activation_countdown()
        if name == "logEntries":
            return self._get_log_entries()
        return super().__getattribute__(name)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._profile = None
        self._selected_accounts: set[str] = set()
        self._workers: dict[str, tuple[FunctionWorker, WorkerReceiver]] = {}
        self._queue: list[tuple[AutomationRequest, str]] = []
        self._batch_results: list[tuple[AutomationRequest, AutomationResult]] = []
        self._cancel_event = threading.Event()
        self._pause_gate = threading.Event()
        self._pause_gate.set()
        self._advanced_metrics: dict[str, Any] = {
            "conditions_verified": None,
            "publish_attempts": None,
            "locations_verified": None,
        }
        self._decision_event: threading.Event | None = None
        self._decision_answer: dict[str, str] | None = None
        self._decision_type = ""
        self._decision_data: dict[str, Any] = {}
        self._state = self._empty_state()
        self._settings = SettingsStorage.load_settings()

        self._account_model = DictListModel(
            ("accountId", "name", "username", "group", "loginMethod", "readiness", "status", "lastActivity", "selected"),
            self._load_account_rows,
            self,
        )
        self._job_model = DictListModel(
            ("jobId", "date", "account", "job", "result", "completed", "duration", "summary", "details"),
            self._load_job_rows,
            self,
        )
        self.statePacket.connect(self._apply_state_packet, Qt.QueuedConnection)

    @staticmethod
    def _empty_state() -> dict[str, Any]:
        return {
            "running": False, "jobState": "Ready", "accountState": "Ready",
            "currentAccount": "", "stage": "Ready", "currentListing": 0,
            "totalListings": 0, "draftsSaved": 0, "draftsRemaining": 0,
            "published": 0, "waiting": 0, "needsAttention": 0, "failed": 0,
            "currentAction": "Choose accounts and listing data to begin.",
        }

    def _load_account_rows(self) -> list[dict[str, Any]]:
        rows = []
        for account in AccountStorage.load_accounts():
            method = BrowserProfileService.effective_login_method(account)
            readiness = "Ready" if account.profile_dir or method in {"cookies", "credentials"} else "Sign in needed"
            rows.append({
                "accountId": account.id, "name": account.name,
                "username": account.username or account.c_user or "Saved browser profile",
                "group": account.group_name or "Default Group",
                "loginMethod": {"auto": "Automatic", "browser": "Saved sign-in", "credentials": "Login details", "cookies": "Cookies"}.get(method, method.title()),
                "readiness": readiness, "status": self._friendly_status(account.status),
                "lastActivity": self._short_date(account.last_used),
                "selected": account.id in self._selected_accounts,
            })
        return rows

    def _load_job_rows(self) -> list[dict[str, Any]]:
        names = {account.id: account.name for account in AccountStorage.load_accounts()}
        rows = []
        for job in WorkspaceStorage.load_jobs():
            details = job.get("details") if isinstance(job.get("details"), dict) else {}
            requested = int(details.get("requested", details.get("drafts_requested", 0)) or 0)
            published = int(details.get("listings_published", details.get("publish_completed", 0)) or 0)
            attention = int(details.get("needs_attention", 0) or 0)
            status = str(job.get("status") or "ready")
            result = self._friendly_status(status)
            if status in {"partial_failed", "completed_with_issues"}:
                result = "Completed With Issues"
            created = str(job.get("created_at") or "")
            updated = str(job.get("updated_at") or "")
            rows.append({
                "jobId": str(job.get("id") or ""), "date": self._short_date(created),
                "account": names.get(str(job.get("account_id") or ""), "Removed account"),
                "job": str(job.get("job_type") or "Marketplace listings"), "result": result,
                "completed": f"{published}/{requested}" if requested else str(published),
                "duration": self._duration(created, updated),
                "summary": self._friendly_message(str(job.get("message") or result)),
                "details": {
                    "requested": requested,
                    "draftsCreated": int(details.get("drafts_saved", details.get("drafts_created", 0)) or 0),
                    "published": published, "waiting": int(details.get("publish_pending", 0) or 0),
                    "needsAttention": attention, "failed": int(details.get("publish_failed", details.get("draft_save_failed", 0)) or 0),
                    "reference": f"JOB-{str(job.get('id') or '')[:8].upper()}",
                },
            })
        return rows

    @staticmethod
    def _friendly_status(value: str) -> str:
        text = str(value or "Ready").replace("_", " ").strip().title()
        return {"Partial Failed": "Completed With Issues", "Id Banned": "Needs Attention"}.get(text, text)

    @staticmethod
    def _friendly_message(value: str) -> str:
        if value.startswith("Phase 1:") or "exact drafts" in value.casefold():
            return "This older run used the previous draft-checking system."
        return value[:220]

    @staticmethod
    def _short_date(value: str | None) -> str:
        if not value:
            return "Not yet"
        return str(value).replace("T", " ")[:16]

    @staticmethod
    def _duration(start: str, end: str) -> str:
        try:
            a = datetime.fromisoformat(start.replace("Z", "+00:00"))
            b = datetime.fromisoformat(end.replace("Z", "+00:00"))
            seconds = max(0, int((b - a).total_seconds()))
            return f"{seconds // 60}m {seconds % 60}s"
        except Exception:
            return "—"

    def refresh_all(self):
        self._settings = SettingsStorage.load_settings()
        self._account_model.refresh()
        self._job_model.refresh()
        self.accountsChanged.emit(); self.jobsChanged.emit(); self.groupsChanged.emit()
        self.metricsChanged.emit(); self.settingsChanged.emit()

    def set_user_profile(self, profile):
        self._profile = profile
        self.profileChanged.emit()
        self.refresh_all()

    @Property(QObject, constant=True)
    def accountModel(self): return self._account_model

    @Property(QObject, constant=True)
    def jobModel(self): return self._job_model

    @Property('QVariantList', notify=groupsChanged)
    def accountGroups(self): return AutomationWorkspaceStorage.list_account_groups()

    @Property('QVariantList', notify=groupsChanged)
    def listingGroups(self): return AutomationWorkspaceStorage.list_groups()

    @Property(str, notify=profileChanged)
    def displayName(self): return getattr(self._profile, "display_name", "Customer") or "Customer"

    @Property(str, notify=profileChanged)
    def licenseText(self):
        status = getattr(getattr(self._profile, "status", None), "value", "Active")
        return str(status).title()

    @Property(str, constant=True)
    def appVersion(self): return APP_VERSION

    @Property(int, notify=metricsChanged)
    def accountsReady(self): return sum(1 for row in self._account_model.items() if row["readiness"] == "Ready")

    @Property(int, notify=accountsChanged)
    def selectedAccountCount(self): return len(self._selected_accounts)

    @Property(int, notify=metricsChanged)
    def listingsToday(self):
        today = datetime.now().date().isoformat()
        return sum(int((job.get("details") or {}).get("listings_published", 0) or 0) for job in WorkspaceStorage.load_jobs() if str(job.get("updated_at", job.get("created_at", ""))).startswith(today))

    @Property(int, notify=metricsChanged)
    def publishedTotal(self): return sum(int((job.get("details") or {}).get("listings_published", 0) or 0) for job in WorkspaceStorage.load_jobs())

    @Property(bool, notify=automationStateChanged)
    def paused(self) -> bool:
        return not self._pause_gate.is_set()

    @Property('QVariantMap', notify=metricsChanged)
    def automationMetrics(self) -> dict[str, Any]:
        return {
            "requestedListings": int(self._state.get("totalListings", 0) or 0),
            "draftsSaved": int(self._state.get("draftsSaved", 0) or 0),
            "published": int(self._state.get("published", 0) or 0),
            "waiting": int(self._state.get("waiting", 0) or 0),
            "needsAttention": int(self._state.get("needsAttention", 0) or 0),
            "failed": int(self._state.get("failed", 0) or 0),
            "conditionsVerified": self._advanced_metrics.get("conditions_verified"),
            "publishAttempts": self._advanced_metrics.get("publish_attempts"),
            "locationsVerified": self._advanced_metrics.get("locations_verified"),
        }

    @Property('QVariantList', constant=True)
    def automationTypes(self):
        from fbmarketsuite.automation.registry import AUTOMATIONS
        return [item.name for item in AUTOMATIONS if not item.destructive]

    @staticmethod
    def _classify_problem(message: str) -> tuple[str, str]:
        text = str(message or "")
        if "listing limit" in text.lower():
            return "FACEBOOK_LISTING_LIMIT", "Facebook listing limit reached"
        if "login" in text.lower():
            return "LOGIN_REQUIRED", "Login required"
        if "proxy" in text.lower():
            return "PROXY_FAILURE", "Proxy connection failed"
        if "location" in text.lower():
            return "LOCATION_FAILURE", "Listing location could not be set"
        if "publish" in text.lower():
            return "PUBLISH_FAILURE", "Publishing failed"
        return "GENERIC_ERROR", text

    def _get_activation_countdown(self) -> str:
        if not self._profile:
            return ""
        plan = getattr(self._profile, "plan", None)
        if plan is None:
            return ""
        expiry_str = getattr(plan, "expires_at", None) or getattr(self._profile, "expires_at", None)
        if not expiry_str:
            return ""
        try:
            exp = datetime.fromisoformat(str(expiry_str).replace("Z", "+00:00"))
            now = datetime.now(timezone.utc)
            delta = exp - now
            if delta.total_seconds() <= 0:
                return "Expired"
            days = delta.days
            hours = int(delta.seconds // 3600)
            return f"{days}d {hours:02d}h"
        except Exception:
            return ""

    @Property(str, notify=profileChanged)
    def activationCountdown(self) -> str:
        return self._get_activation_countdown()

    @Property(str, notify=profileChanged)
    def planName(self) -> str:
        if not self._profile:
            return "Free"
        plan = getattr(self._profile, "plan", None)
        return str(getattr(plan, "plan_name", None) or getattr(plan, "name", None) or "Free")

    @Property(str, notify=profileChanged)
    def userEmail(self) -> str:
        return getattr(self._profile, "email", "")

    @Property(str, notify=metricsChanged)
    def currentIssue(self) -> str:
        seen = set()
        latest = []
        for job in WorkspaceStorage.load_jobs():
            status = str(job.get("status", "")).casefold()
            if status in {"ready", "running", "waiting", "queued"}:
                continue
            account_id = str(job.get("account_id") or f"job:{job.get('id', '')}")
            if account_id in seen:
                continue
            seen.add(account_id)
            latest.append(job)
        for job in latest:
            if str(job.get("status")) in {"error", "partial_failed"}:
                _, friendly = self._classify_problem(job.get("message", ""))
                return friendly
        return ""

    @Property(list, notify=jobsChanged)
    def recentActivity(self) -> list[dict[str, Any]]:
        jobs = WorkspaceStorage.load_jobs()
        return [{"title": job.get("job_type", "Job"), "status": job.get("status", ""), "message": job.get("message", "")} for job in jobs[:4]]

    def _get_log_entries(self) -> list[dict[str, str]]:
        try:
            logs_dir = get_logs_dir()
            if isinstance(logs_dir, str):
                logs_dir = Path(logs_dir)
            files = sorted(logs_dir.glob("*.log"), key=lambda item: item.stat().st_mtime, reverse=True)
            if not files:
                log_file = logs_dir / "application.log"
                if log_file.is_file():
                    files = [log_file]
                else:
                    return []
            content = files[0].read_text(encoding="utf-8", errors="replace").splitlines()
            return [{"message": redact_sensitive_text(line)} for line in content[-800:]]
        except Exception:
            return []

    @Property(list, constant=False)
    def logEntries(self) -> list[dict[str, str]]:
        return self._get_log_entries()

    @Property(int, notify=metricsChanged)
    def attentionTotal(self):
        seen_accounts = set()
        total = 0
        for job in WorkspaceStorage.load_jobs():
            status = str(job.get("status", "")).casefold()
            if status in {"ready", "running", "waiting", "queued"}:
                continue
            account_id = str(job.get("account_id") or f"job:{job.get('id', '')}")
            if account_id in seen_accounts:
                continue
            seen_accounts.add(account_id)
            total += int((job.get("details") or {}).get("needs_attention", 0) or 0)
        return total

    @Property(int, notify=metricsChanged)
    def runningTasks(self): return 1 if self._state["running"] else 0

    @Property(int, notify=metricsChanged)
    def successRate(self):
        jobs = [job for job in WorkspaceStorage.load_jobs() if str(job.get("status")) not in {"ready", "running"}]
        return round(100 * sum(str(job.get("status")) == "completed" for job in jobs) / len(jobs)) if jobs else 0

    @Property(bool, notify=automationStateChanged)
    def running(self): return bool(self._state["running"])
    @Property(str, notify=automationStateChanged)
    def jobState(self): return str(self._state["jobState"])
    @Property(str, notify=automationStateChanged)
    def accountState(self): return str(self._state["accountState"])
    @Property(str, notify=automationStateChanged)
    def currentAccount(self): return str(self._state["currentAccount"])
    @Property(str, notify=automationStateChanged)
    def stage(self): return str(self._state["stage"])
    @Property(int, notify=automationStateChanged)
    def currentListing(self): return int(self._state["currentListing"])
    @Property(int, notify=automationStateChanged)
    def totalListings(self): return int(self._state["totalListings"])
    @Property(int, notify=automationStateChanged)
    def draftsSaved(self): return int(self._state["draftsSaved"])
    @Property(int, notify=automationStateChanged)
    def draftsRemaining(self): return int(self._state["draftsRemaining"])
    @Property(int, notify=automationStateChanged)
    def published(self): return int(self._state["published"])
    @Property(int, notify=automationStateChanged)
    def waiting(self): return int(self._state["waiting"])
    @Property(int, notify=automationStateChanged)
    def needsAttention(self): return int(self._state["needsAttention"])
    @Property(int, notify=automationStateChanged)
    def failed(self): return int(self._state["failed"])
    @Property(str, notify=automationStateChanged)
    def currentAction(self): return str(self._state["currentAction"])

    @Property(bool, notify=decisionChanged)
    def decisionVisible(self): return bool(self._decision_type)

    @Property(str, notify=decisionChanged)
    def decisionType(self): return self._decision_type

    @Property('QVariantMap', notify=decisionChanged)
    def decisionData(self): return dict(self._decision_data)

    @Property(bool, notify=settingsChanged)
    def voiceAlerts(self): return bool(self._settings.get("voice_alerts", True))

    @Property(bool, notify=settingsChanged)
    def voiceWarnings(self): return bool(self._settings.get("voice_warnings", True))

    @Property(bool, notify=settingsChanged)
    def voiceCompletion(self): return bool(self._settings.get("voice_completion", True))

    @Property(int, notify=settingsChanged)
    def voiceVolume(self): return int(self._settings.get("voice_volume", 80))

    @Property(float, notify=settingsChanged)
    def publishDelay(self): return float(self._settings.get("batch_delay_seconds", 0.0))

    @Property(str, notify=settingsChanged)
    def themeMode(self): return str(self._settings.get("theme", "DARK"))

    @Property("QVariantList", constant=True)
    def supportContacts(self):
        """Public contact-card data from the legacy production support center."""
        return [
            {
                "key": "primary",
                "name": PRIMARY_SUPPORT_NAME,
                "role": "Primary Support",
                "number": SUPPORT_WHATSAPP_DISPLAY,
                "avatar": "abdul_avatar.jpg",
                "description": "Account, activation, and product support.",
            },
            {
                "key": "secondary",
                "name": SECONDARY_SUPPORT_NAME,
                "role": "Secondary Support",
                "number": SECONDARY_SUPPORT_WHATSAPP_DISPLAY,
                "avatar": "aswad_avatar.png",
                "description": "Backup help for account and product questions.",
            },
        ]

    @Property(str, notify=metricsChanged)
    def storageSummary(self):
        report = StorageMaintenance.report()
        return StorageReport.display_size(report.total_bytes)

    @Slot(str, result=QUrl)
    def assetUrl(self, relative: str):
        path = Path(__file__).resolve().parents[1] / "assets" / relative
        return QUrl.fromLocalFile(str(path))

    @Slot()
    def refresh(self): self.refresh_all()

    @Slot(str, bool)
    def selectAccount(self, account_id: str, selected: bool):
        self._selected_accounts.add(account_id) if selected else self._selected_accounts.discard(account_id)
        self._account_model.refresh(); self.accountsChanged.emit()

    @Slot(str, str, str, str, str, str, str, str)
    def saveAccount(self, account_id: str, name: str, username: str, password: str, login_method: str, cookies: str, group: str, browser: str):
        name = name.strip() or username.strip()
        if not name:
            self.toastRequested.emit("error", "Enter an account name or username."); return
        accounts = AccountStorage.load_accounts()
        existing = next((item for item in accounts if item.id == account_id), None)
        account = existing or MarketplaceAccount(id=uuid4().hex, name=name)
        account.name = name
        account.username = username.strip() or account.username
        if password: account.password = password
        if cookies: account.cookies_json = cookies.strip()
        account.login_method = login_method or "auto"
        account.group_name = group or "Default Group"
        account.preferred_browser = browser or "auto"
        ok = AccountStorage.update_account(account) if existing else AccountStorage.add_account(account)
        if ok:
            self.refresh_all(); self.toastRequested.emit("success", "Account saved.")
        else:
            self.toastRequested.emit("error", "The account could not be saved.")

    @Slot(str)
    def removeAccount(self, account_id: str):
        if AccountStorage.delete_account(account_id):
            self._selected_accounts.discard(account_id); self.refresh_all(); self.toastRequested.emit("success", "Account removed.")

    @Slot(str, str)
    def assignAccountGroup(self, account_id: str, group: str):
        accounts = AccountStorage.load_accounts()
        account = next((item for item in accounts if item.id == account_id), None)
        if account:
            account.group_name = group; AccountStorage.update_account(account); self.refresh_all()

    @Slot(str)
    def createGroup(self, name: str):
        if AutomationWorkspaceStorage.create_account_group(name.strip()):
            self.refresh_all(); self.toastRequested.emit("success", "Group created.")
        else: self.toastRequested.emit("warning", "Use a new group name.")

    @Slot(str, str)
    def renameGroup(self, old: str, new: str):
        if AutomationWorkspaceStorage.rename_account_group(old, new.strip()):
            for account in AccountStorage.load_accounts():
                if account.group_name == old: account.group_name = new.strip(); AccountStorage.update_account(account)
            self.refresh_all(); self.toastRequested.emit("success", "Group renamed.")

    @Slot(str)
    def deleteGroup(self, name: str):
        if name == "Default Group": self.toastRequested.emit("warning", "The default group cannot be deleted."); return
        AutomationWorkspaceStorage.delete_account_group(name)
        for account in AccountStorage.load_accounts():
            if account.group_name == name: account.group_name = "Default Group"; AccountStorage.update_account(account)
        self.refresh_all(); self.toastRequested.emit("success", "Group deleted.")

    @Slot(str)
    def launchAccount(self, account_id: str):
        account = next((item for item in AccountStorage.load_accounts() if item.id == account_id), None)
        if not account: return
        self._run_simple_worker("launch", lambda: BrowserProfileService.launch(account), lambda result: self.toastRequested.emit("success" if result[0] else "error", str(result[1])))

    def _run_simple_worker(self, key: str, operation, callback):
        worker = FunctionWorker(operation)
        def finished(result):
            self._workers.pop(key, None)
            callback(result)
        def failed(error):
            self._workers.pop(key, None)
            self.toastRequested.emit("error", sanitize_error_message(str(error)))
        receiver = WorkerReceiver(finished, failed, self)
        self._workers[key] = (worker, receiver)
        worker.signals.result.connect(receiver.handle_result, Qt.QueuedConnection)
        worker.signals.error.connect(receiver.handle_error, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(worker)

    @Slot(str, result=dict)
    def listingSchema(self, listing_type: str) -> dict:
        from fbmarketsuite.services.listing_schema import qml_schema
        return qml_schema(listing_type)

    @Slot(str, str, dict, result=dict)
    def saveSpecializedDraft(self, draft_type: str, draft_id: str, draft_data: dict) -> dict[str, Any]:
        saved = WorkspaceStorage.save_draft(draft_type, draft_data, draft_id or "")
        return {
            "ok": True,
            "draftId": saved.get("id", draft_id),
            "message": "Draft saved locally.",
        }

    @Slot(str, str, str, result=bool)
    def clearRestriction(self, profile: str, operation: str, note: str = "") -> bool:
        return WorkspaceStorage.clear_account_restriction(profile, operation, note)

    @staticmethod
    def _valid_facebook_url(url: str) -> bool:
        try:
            parsed = urllib.parse.urlparse(str(url).strip())
            return parsed.scheme in ("http", "https") and parsed.netloc in (
                "facebook.com", "www.facebook.com", "m.facebook.com", "web.facebook.com"
            )
        except Exception:
            return False

    @staticmethod
    def _valid_marketplace_url(url: str) -> bool:
        if not AppBridge._valid_facebook_url(url):
            return False
        try:
            parsed = urllib.parse.urlparse(str(url).strip())
            return "/marketplace" in parsed.path.lower()
        except Exception:
            return False

    @Slot(str, dict, result=bool)
    def saveItemDataGroup(self, group_name: str, payload: dict) -> bool:
        res = AutomationWorkspaceStorage.save_group(group_name, payload)
        self.groupsChanged.emit()
        return bool(res)

    @Slot(str, result=dict)
    def itemPhotoFiles(self, folder_path: str) -> dict[str, Any]:
        import re
        p = Path(folder_path)
        if not p.is_dir():
            return {"ok": False, "files": [], "message": "Invalid folder."}
        exts = {".jpg", ".jpeg", ".png"}
        files = [
            f for f in p.iterdir()
            if f.is_file() and f.suffix.lower() in exts
        ]
        files.sort(key=lambda f: [int(s) if s.isdigit() else s.casefold() for s in re.split(r'(\d+)', f.name)])
        if not files:
            return {
                "ok": True,
                "files": [],
                "message": "No supported photos were found in this folder.",
            }
        return {
            "ok": True,
            "files": [str(f.resolve()) for f in files],
            "message": f"Found {len(files)} photos.",
        }

    @Slot(str, result=str)
    def photoPathKey(self, path_or_url: str) -> str:
        s = str(path_or_url or "").strip()
        if s.startswith("file:"):
            url = QUrl(s)
            local = url.toLocalFile()
            if local:
                s = local
            else:
                s = urllib.parse.unquote(urllib.parse.urlsplit(s).path.lstrip("/"))
        try:
            return str(Path(s).resolve()).casefold()
        except Exception:
            return os.path.normpath(s).casefold()

    @Slot(dict, result=bool)
    def saveProxySettings(self, proxy_settings: dict) -> bool:
        res = SettingsStorage.save_settings(proxy_settings)
        self.settingsChanged.emit()
        return bool(res)

    @Slot(str, str)
    def startAutomation(self, listing_group: str, mode: str):
        if self._state["running"]: return
        account_ids = list(self._selected_accounts)
        if not account_ids:
            self.toastRequested.emit("warning", "Select at least one account."); return
        data_group = AutomationWorkspaceStorage.get_group(listing_group)
        payloads = MarketplaceAutomationRunner._payloads(data_group)
        if not payloads:
            self.toastRequested.emit("warning", "Add listing data before you start."); return
        definition = AUTOMATION_BY_NAME["FB Old Account Listings"]
        settings = SettingsStorage.load_settings()
        settings["automation_execution_mode"] = mode or "DRAFT_PUBLISH"
        settings["automation_max_actions"] = len(payloads)
        accounts = [account for account in AccountStorage.load_accounts() if account.id in account_ids]
        self._queue = []
        self._batch_results = []
        self._cancel_event.clear()
        for account in accounts:
            assigned = AutomationWorkspaceStorage.get_assignment(account.id, listing_group)
            group_data = AutomationWorkspaceStorage.get_group(assigned)
            request = AutomationRequest(definition, account, assigned, group_data, dict(settings), batch_id=uuid4().hex)
            job = WorkspaceStorage.add_job(definition.name, account.id, assigned, "Waiting to start", assignment=assigned)
            self._queue.append((request, job["id"]))
        self._state.update(self._empty_state())
        self._state.update({"running": True, "jobState": "Running", "totalListings": len(payloads), "waiting": len(payloads), "currentAction": "Starting the first account..."})
        self.automationStateChanged.emit(); self.metricsChanged.emit()
        self._run_next_account()

    def _run_next_account(self):
        if not self._queue:
            self._finish_batch(); return
        request, job_id = self._queue.pop(0)
        self._state.update({"currentAccount": request.account.name, "accountState": "Running", "stage": "Creating Drafts", "currentListing": 0, "draftsSaved": 0, "published": 0, "needsAttention": 0, "failed": 0})
        self.automationStateChanged.emit()
        WorkspaceStorage.update_job(job_id, "running", "Creating drafts")
        request.is_cancelled = self._cancel_event.is_set
        request.status_callback = lambda message: self.statePacket.emit({"currentAction": str(message)})
        request.state_callback = lambda packet: self.statePacket.emit(dict(packet))
        request.draft_confirmation_callback = lambda info: self._request_decision("draft", info)
        request.draft_batch_confirmation_callback = lambda info: self._request_decision("batch", info)
        worker = FunctionWorker(lambda: MarketplaceAutomationRunner().run(request))
        key = f"automation-{job_id}"
        receiver = WorkerReceiver(
            lambda result: self._account_finished(key, job_id, request, result),
            lambda error: self._account_failed(key, job_id, request, error), self,
        )
        self._workers[key] = (worker, receiver)
        worker.signals.result.connect(receiver.handle_result, Qt.QueuedConnection)
        worker.signals.error.connect(receiver.handle_error, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(worker)

    def _request_decision(self, decision_type: str, data: dict) -> str:
        event = threading.Event(); answer = {"action": "pause"}
        self._decision_event = event; self._decision_answer = answer
        self.statePacket.emit({"_decision": decision_type, "_decisionData": dict(data)})
        event.wait()
        return answer["action"]

    @Slot(str)
    def resolveDecision(self, action: str):
        if self._decision_answer is not None: self._decision_answer["action"] = action
        event = self._decision_event
        self._decision_type = ""; self._decision_data = {}; self.decisionChanged.emit()
        self._decision_event = None; self._decision_answer = None
        if event: event.set()

    @Slot(object)
    def _apply_state_packet(self, packet: object):
        data = dict(packet or {})
        if "_decision" in data:
            self._decision_type = str(data.pop("_decision")); self._decision_data = dict(data.pop("_decisionData", {})); self.decisionChanged.emit()
        for key in ("conditions_verified", "publish_attempts", "locations_verified"):
            if key in data:
                self._advanced_metrics[key] = data[key]
        aliases = {"drafts_created": "draftsSaved", "drafts_remaining": "draftsRemaining", "current_listing": "currentListing", "total_listings": "totalListings", "current_action": "currentAction", "needs_attention": "needsAttention"}
        for key, value in list(data.items()):
            target = aliases.get(key, key)
            if target in self._state: self._state[target] = value
        self.automationStateChanged.emit(); self.metricsChanged.emit()

    def _account_finished(self, key: str, job_id: str, request: AutomationRequest, result: AutomationResult):
        self._workers.pop(key, None); self._batch_results.append((request, result))
        WorkspaceStorage.update_job(job_id, result.status, result.message, actions=result.actions, evidence_path=result.evidence_path, details=result.details)
        request.account.status = "Completed" if result.success else self._friendly_status(result.status)
        AccountStorage.update_account(request.account)
        details = result.details or {}
        self._state.update({"accountState": "Completed" if result.success else "Needs Attention", "draftsSaved": int(details.get("drafts_saved", details.get("drafts_created", 0)) or 0), "published": int(details.get("listings_published", 0) or 0), "waiting": int(details.get("publish_pending", 0) or 0), "needsAttention": int(details.get("needs_attention", 0) or 0), "failed": int(details.get("publish_failed", details.get("draft_save_failed", 0)) or 0), "currentAction": f"{request.account.name} finished. Starting the next account..." if self._queue else f"{request.account.name} finished."})
        self.automationStateChanged.emit(); self.refresh_all()
        self._run_next_account()

    def _account_failed(self, key: str, job_id: str, request: AutomationRequest, error: object):
        result = AutomationResult(False, "error", "The account stopped safely. Your completed work is safe.", details={"requested": self._state["totalListings"], "needs_attention": 1})
        WorkspaceStorage.update_job(job_id, "error", result.message, details=result.details, technical_error=sanitize_error_message(str(error)))
        self._account_finished(key, job_id, request, result)

    def _finish_batch(self):
        requested = sum(int((result.details or {}).get("requested", 0) or 0) for _, result in self._batch_results)
        saved = sum(int((result.details or {}).get("drafts_saved", (result.details or {}).get("drafts_created", 0)) or 0) for _, result in self._batch_results)
        published = sum(int((result.details or {}).get("listings_published", 0) or 0) for _, result in self._batch_results)
        waiting = sum(int((result.details or {}).get("publish_pending", 0) or 0) for _, result in self._batch_results)
        attention = sum(int((result.details or {}).get("needs_attention", 0) or 0) for _, result in self._batch_results)
        completed_accounts = sum(result.success for _, result in self._batch_results)
        self._state.update({"running": False, "jobState": "Completed" if not waiting and not attention else "Needs Attention", "stage": "Finished", "currentAction": "All selected accounts are finished."})
        self.automationStateChanged.emit(); self.metricsChanged.emit(); self.refresh_all()
        summary = {"accounts": len(self._batch_results), "accountsCompleted": completed_accounts, "requested": requested, "draftsSaved": saved, "published": published, "waiting": waiting, "needsAttention": attention}
        VoiceAlertService.get_instance().notify("completion" if not waiting and not attention else "warning", "All selected accounts are finished." if not waiting and not attention else "The work finished, but some listings need your attention.")
        self.completionRequested.emit(summary)

    @Slot()
    def togglePauseAutomation(self):
        if self._pause_gate.is_set():
            self._pause_gate.clear()
        else:
            self._pause_gate.set()
        self.automationStateChanged.emit()

    @Slot()
    def stopAutomation(self):
        self._pause_gate.set()
        if self._state["running"]:
            self._cancel_event.set()
            # A runner can be waiting for a QML draft decision. Release that
            # bounded wait as "pause" so shutdown never leaves a worker stuck.
            if self._decision_event is not None:
                self.resolveDecision("pause")
            self._state["currentAction"] = "Stopping safely after the current step..."
            self.automationStateChanged.emit()

    @Slot(bool, bool, bool, int, float, str)
    def saveSettings(self, voice: bool, warnings: bool, completion: bool, volume: int, delay: float, theme: str):
        SettingsStorage.save_settings({"voice_alerts": voice, "voice_warnings": warnings, "voice_completion": completion, "voice_volume": max(0, min(100, volume)), "batch_delay_seconds": max(0.0, min(120.0, delay)), "theme": theme})
        self._settings = SettingsStorage.load_settings(); self.settingsChanged.emit(); self.toastRequested.emit("success", "Settings saved.")

    @Slot()
    def cleanTemporaryFiles(self):
        def done(result):
            removed, freed = result; self.metricsChanged.emit(); self.toastRequested.emit("success", f"Removed {removed} temporary files and freed {StorageReport.display_size(freed)}.")
        self._run_simple_worker("cleanup", StorageMaintenance.cleanup_stale_temporary_files, done)

    @Slot()
    def clearBrowserCache(self):
        def done(result):
            removed, freed = result; self.metricsChanged.emit(); self.toastRequested.emit("success", f"Cleaned {removed} cache folders and freed {StorageReport.display_size(freed)}.")
        self._run_simple_worker("cache", StorageMaintenance.clear_browser_caches, done)

    @Slot()
    def openLogsFolder(self): QDesktopServices.openUrl(QUrl.fromLocalFile(str(get_logs_dir())))

    @Slot()
    def contactSupport(self):
        self.contactSupportPerson("primary")

    @staticmethod
    def _support_destination(contact_key: str) -> tuple[str, str, str]:
        if contact_key == "secondary":
            return (
                SECONDARY_SUPPORT_NAME,
                SECONDARY_SUPPORT_WHATSAPP_DISPLAY,
                SECONDARY_SUPPORT_WHATSAPP_BASE_URL,
            )
        return PRIMARY_SUPPORT_NAME, SUPPORT_WHATSAPP_DISPLAY, SUPPORT_WHATSAPP_BASE_URL

    @Slot(str)
    def contactSupportPerson(self, contact_key: str):
        name, _number, base_url = self._support_destination(contact_key)
        reference = f"APP-{datetime.now().year}-{uuid4().hex[:6].upper()}"
        message = (
            f"Hello {name}, I need help with {APP_NAME} v{APP_VERSION}.\n"
            f"Support reference: {reference}\nPlease describe the problem: "
        )
        QDesktopServices.openUrl(QUrl(f"{base_url}?text={urllib.parse.quote(message)}"))

    @Slot(str)
    def copySupportNumber(self, contact_key: str):
        _name, number, _base_url = self._support_destination(contact_key)
        clipboard = QGuiApplication.clipboard()
        if clipboard is None:
            self.toastRequested.emit("error", "The phone number could not be copied.")
            return
        clipboard.setText(number)
        self.toastRequested.emit("success", "Phone number copied")

    @Slot()
    def requestSignOut(self): self.signOutRequested.emit()

    @Slot(str, str, int, result=object)
    def combinePhotoFolders(self, bulk_dir: str, single_dir: str, photos_per_draft: int = 5) -> dict[str, Any]:
        """Combines single hero photos with bulk gallery photos into draft sets."""
        from pathlib import Path
        bulk_p = Path(bulk_dir)
        single_p = Path(single_dir)
        if not bulk_p.is_dir() or not single_p.is_dir():
            return {"ok": False, "error": "Invalid directories", "drafts": [], "count": 0}

        exts = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
        bulk_files = sorted([str(p) for p in bulk_p.iterdir() if p.suffix.lower() in exts])
        single_files = sorted([str(p) for p in single_p.iterdir() if p.suffix.lower() in exts])

        if not bulk_files:
            return {"ok": False, "error": "No bulk photos found", "drafts": [], "count": 0}

        chunk_size = max(1, photos_per_draft - 1)
        drafts = []
        for i in range(0, len(bulk_files), chunk_size):
            chunk = bulk_files[i:i + chunk_size]
            hero = single_files[len(drafts) % len(single_files)] if single_files else None
            draft_photos = [hero] + chunk if hero else chunk
            drafts.append(draft_photos)

        return {"ok": True, "count": len(drafts), "drafts": drafts}
