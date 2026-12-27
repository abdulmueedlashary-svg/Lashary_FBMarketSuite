"""
Diagnostic Test Session Reporter for Lashary FBMarketSuite Tester Package.
Creates structured, privacy-safe, PII-scrubbed session reports on the tester's Desktop
when diagnostic mode is explicitly enabled.
"""

import atexit
import json
import os
import platform
import re
import shutil
import sys
import threading
import traceback
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fbmarketsuite.constants import APP_NAME, APP_VERSION
from fbmarketsuite.utils.sanitizer import redact_sensitive_text


def _sanitize_details(data: Any, reporter: Optional["DiagnosticSessionReporter"] = None, depth: int = 0) -> Any:
    """Recursively redact secrets, emails, absolute paths, and limit payload depth."""
    if depth > 4:
        return "<truncated>"
    if isinstance(data, dict):
        sanitized = {}
        for k, v in data.items():
            key_str = str(k).lower()
            if any(secret in key_str for secret in (
                "password", "passwd", "cookie", "token", "auth", "secret",
                "apikey", "api_key", "xs", "fr", "datr", "sb", "c_user",
                "credential", "session", "otp", "code", "private_key",
                "client_secret", "payload", "request_body", "raw_response"
            )):
                sanitized[k] = "[REDACTED]"
            elif "email" in key_str:
                sanitized[k] = "[REDACTED_EMAIL]"
            elif any(acc_key in key_str for acc_key in ("account_name", "account_id", "account_email", "profile_name")):
                if reporter and v:
                    sanitized[k] = reporter.anonymize_account(str(v))
                else:
                    sanitized[k] = "Account #1"
            elif any(path_key in key_str for path_key in ("path", "dir", "file", "folder", "session_dir", "zip_path")):
                sanitized[k] = "[REDACTED_PATH]" if v else ""
            else:
                sanitized[k] = _sanitize_details(v, reporter, depth + 1)
        return sanitized
    elif isinstance(data, list):
        return [_sanitize_details(item, reporter, depth + 1) for item in data[:50]]
    elif isinstance(data, str):
        return redact_sensitive_text(data, redact_paths=True)[:500]
    elif isinstance(data, (int, float, bool)) or data is None:
        return data
    else:
        return redact_sensitive_text(str(data), redact_paths=True)[:200]


class DiagnosticSessionReporter:
    """Manages the current test session directory on the tester's Desktop when enabled."""

    __test__ = False
    _instance: Optional["DiagnosticSessionReporter"] = None
    _lock = threading.Lock()

    def __init__(self, session_dir: Optional[Path] = None, force_enable: bool = False):
        self._lock = threading.Lock()
        self.started_at = datetime.now(timezone.utc)
        self.session_id = uuid4().hex[:8]
        self.timestamp_str = datetime.now().strftime("%Y-%m-%d_%H%M%S")

        # Explicit gating: only active when LASHARY_DIAGNOSTIC_TESTER=1, force_enable=True, or session_dir provided
        self.enabled = force_enable or (os.environ.get("LASHARY_DIAGNOSTIC_TESTER") == "1") or (session_dir is not None)

        self._account_map: Dict[str, str] = {}
        self._account_counter = 0

        self.events_count = 0
        self.errors_count = 0
        self.jobs_count = 0
        self.status = "RUNNING" if self.enabled else "INACTIVE"

        if not self.enabled:
            self.session_dir = None
            self.summary_file = None
            self.timeline_file = None
            self.frontend_log_file = None
            self.backend_log_file = None
            self.system_info_file = None
            self.errors_file = None
            self.readme_file = None
            return

        if session_dir:
            self.session_dir = Path(session_dir)
        else:
            desktop_dir = Path(os.environ.get("USERPROFILE", Path.home())) / "Desktop"
            if not desktop_dir.exists():
                desktop_dir = Path.home() / "Desktop"
            reports_root = desktop_dir / "Lashary Test Reports"
            self.session_dir = reports_root / self.timestamp_str

        self.summary_file = self.session_dir / "session_summary.txt"
        self.timeline_file = self.session_dir / "timeline.jsonl"
        self.frontend_log_file = self.session_dir / "frontend.log"
        self.backend_log_file = self.session_dir / "backend.log"
        self.system_info_file = self.session_dir / "system_info.json"
        self.errors_file = self.session_dir / "errors.json"
        self.readme_file = self.session_dir / "README_SEND_THIS_FOLDER.txt"

        self._init_session()
        atexit.register(self._on_process_exit)

    @classmethod
    def get_instance(cls) -> "DiagnosticSessionReporter":
        with cls._lock:
            if cls._instance is None:
                cls._instance = DiagnosticSessionReporter()
            return cls._instance

    def anonymize_account(self, identifier: str) -> str:
        """Map account names/IDs/emails to stable, anonymous in-session labels."""
        if not identifier:
            return "Account"
        with self._lock:
            clean_id = str(identifier).strip()
            if clean_id not in self._account_map:
                self._account_counter += 1
                self._account_map[clean_id] = f"Account #{self._account_counter}"
            return self._account_map[clean_id]

    def _init_session(self) -> None:
        if not self.enabled or not self.session_dir:
            return
        try:
            self.session_dir.mkdir(parents=True, exist_ok=True)

            # 1. Write README
            readme_text = (
                "================================================================================\n"
                f"{APP_NAME} v{APP_VERSION} — DIAGNOSTIC TEST REPORT\n"
                "================================================================================\n"
                f"Session ID:  {self.session_id}\n"
                f"Recorded:    {self.timestamp_str}\n\n"
                "PRIVACY & CONFIDENTIALITY NOTICE:\n"
                "All personal identifiers (usernames, local paths, emails, passwords, tokens,\n"
                "cookies, private keys) are strictly stripped or redacted. No desktop screenshots\n"
                "or raw keystrokes/mouse coordinates are recorded.\n\n"
                "HOW TO SEND THIS REPORT:\n"
                "1. Right-click this folder and select:\n"
                "   'Send to' -> 'Compressed (zipped) folder'\n"
                "   (or click 'Export Current Diagnostic Report' inside the app)\n"
                "2. Send the resulting ZIP file to engineering support:\n"
                "   - Email:    abdulmueedlashary@gmail.com\n"
                "   - WhatsApp: +92 334 788 1924 / +92 371 043 4552\n\n"
                "Thank you for helping test Lashary FBMarketSuite!\n"
                "================================================================================\n"
            )
            self.readme_file.write_text(readme_text, encoding="utf-8")

            # 2. Write sanitized system info (NO user paths or userprofile dirs)
            system_info = {
                "app_name": APP_NAME,
                "app_version": APP_VERSION,
                "diagnostic_mode": True,
                "session_id": self.session_id,
                "started_at": self.started_at.isoformat(),
                "os": platform.platform(),
                "os_release": platform.release(),
                "os_version": platform.version(),
                "machine": platform.machine(),
                "processor": platform.processor(),
                "python_version": platform.python_version(),
                "frozen": getattr(sys, "frozen", False),
                "user_data_storage_available": True,
            }
            try:
                import psutil
                mem = psutil.virtual_memory()
                disk = psutil.disk_usage(str(Path.home()))
                system_info.update({
                    "cpu_count_logical": psutil.cpu_count(logical=True),
                    "cpu_count_physical": psutil.cpu_count(logical=False),
                    "ram_total_gb": round(mem.total / (1024 ** 3), 2),
                    "ram_available_gb": round(mem.available / (1024 ** 3), 2),
                    "disk_total_gb": round(disk.total / (1024 ** 3), 2),
                    "disk_free_gb": round(disk.free / (1024 ** 3), 2),
                })
            except Exception:
                pass
            self.system_info_file.write_text(json.dumps(system_info, indent=2), encoding="utf-8")

            # 3. Initialize errors.json
            self.errors_file.write_text("[]\n", encoding="utf-8")

            # 4. Initialize session summary
            self._write_summary("RUNNING")

            # 5. Record initial event (without filesystem path)
            self.record_event(
                category="lifecycle",
                action="Test Session Initialized",
                details={
                    "app": APP_NAME,
                    "version": APP_VERSION,
                    "session_id": self.session_id,
                }
            )
        except Exception as exc:
            sys.stderr.write(f"[DiagnosticSessionReporter] Init error: {exc}\n")

    def _write_summary(self, status: str, final_note: str = "") -> None:
        if not self.enabled or not self.summary_file:
            return
        duration_sec = (datetime.now(timezone.utc) - self.started_at).total_seconds()
        mins = int(duration_sec // 60)
        secs = int(duration_sec % 60)

        summary_text = (
            "================================================================================\n"
            f"LASHARY FBMARKETSUITE TEST SESSION SUMMARY\n"
            "================================================================================\n"
            f"Session ID:         {self.session_id}\n"
            f"Created:            {self.timestamp_str}\n"
            f"App Version:        {APP_VERSION}\n"
            f"Platform:           {platform.platform()}\n"
            f"Duration:           {mins}m {secs}s\n"
            f"Overall Status:     {status}\n"
            f"Total Events:       {self.events_count}\n"
            f"Total Errors:       {self.errors_count}\n"
            f"Automation Jobs:    {self.jobs_count}\n"
        )
        if final_note:
            summary_text += f"\nSession Notes:\n{final_note}\n"
        summary_text += "================================================================================\n"
        try:
            self.summary_file.write_text(summary_text, encoding="utf-8")
        except Exception:
            pass

    def record_event(
        self,
        category: str,
        action: str,
        details: Optional[Dict[str, Any]] = None,
        level: str = "INFO"
    ) -> None:
        """Append one structured, PII-sanitized event to timeline.jsonl."""
        if not self.enabled or not self.timeline_file:
            return
        with self._lock:
            self.events_count += 1
            entry = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "category": category,
                "action": action,
                "level": level,
                "details": _sanitize_details(details or {}, reporter=self),
            }
            try:
                with open(self.timeline_file, "a", encoding="utf-8") as f:
                    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            except Exception:
                pass

    def log_backend(self, message: str, level: str = "INFO", details: Optional[Dict[str, Any]] = None) -> None:
        if not self.enabled or not self.backend_log_file:
            return
        clean_msg = redact_sensitive_text(message, redact_paths=True)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        log_line = f"[{timestamp}] [{level.upper()}] {clean_msg}\n"
        with self._lock:
            try:
                with open(self.backend_log_file, "a", encoding="utf-8") as f:
                    f.write(log_line)
            except Exception:
                pass
        self.record_event("backend", clean_msg, details=details, level=level)

    def log_frontend(self, message: str, level: str = "INFO", details: Optional[Dict[str, Any]] = None) -> None:
        if not self.enabled or not self.frontend_log_file:
            return
        clean_msg = redact_sensitive_text(message, redact_paths=True)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        log_line = f"[{timestamp}] [{level.upper()}] {clean_msg}\n"
        with self._lock:
            try:
                with open(self.frontend_log_file, "a", encoding="utf-8") as f:
                    f.write(log_line)
            except Exception:
                pass
        self.record_event("frontend", clean_msg, details=details, level=level)

    def log_error(
        self,
        category: str,
        message: str,
        exc: Optional[Exception] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> None:
        if not self.enabled:
            return
        clean_msg = redact_sensitive_text(message, redact_paths=True)
        tb_str = ""
        if exc:
            tb_str = redact_sensitive_text("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)), redact_paths=True)

        with self._lock:
            self.errors_count += 1
            error_entry = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "category": category,
                "message": clean_msg,
                "traceback": tb_str,
                "context": _sanitize_details(context or {}, reporter=self),
            }

            try:
                if self.errors_file:
                    existing_errors: List[Dict[str, Any]] = []
                    if self.errors_file.exists():
                        try:
                            existing_errors = json.loads(self.errors_file.read_text(encoding="utf-8") or "[]")
                        except Exception:
                            existing_errors = []
                    existing_errors.append(error_entry)
                    self.errors_file.write_text(json.dumps(existing_errors, indent=2, ensure_ascii=False), encoding="utf-8")
            except Exception:
                pass

        self.log_backend(f"ERROR ({category}): {clean_msg}", level="ERROR", details={"has_traceback": bool(tb_str)})
        self._write_summary("RUNNING (Errors Detected)")

    # Semantic event helpers
    def log_auth_attempt(self, method: str = "email_password") -> None:
        self.record_event("auth", "Authentication Attempt Initiated", {"method": method})

    def log_auth_result(self, success: bool, category: str = "unknown") -> None:
        self.record_event("auth", "Authentication Completed", {"success": success, "result_category": category})

    def log_account_action(self, action: str, account_id_or_name: Optional[str] = None) -> None:
        anon_name = self.anonymize_account(account_id_or_name) if account_id_or_name else "Account"
        self.record_event("accounts", f"Account Action: {action}", {"account": anon_name})

    def log_listing_save(self, group_name: str, item_count: int) -> None:
        self.record_event("listings", "Saved Listing Group", {"group_name": redact_sensitive_text(group_name, redact_paths=True), "item_count": item_count})

    def log_dry_run(self, valid: bool, summary: str) -> None:
        self.record_event("dry_run", "Executed Dry Run Validation", {"valid": valid, "summary": redact_sensitive_text(summary, redact_paths=True)})

    def log_automation(self, action: str, job_id: Optional[str] = None, account: Optional[str] = None, details: Optional[Dict[str, Any]] = None) -> None:
        event_details: Dict[str, Any] = {}
        if job_id:
            event_details["job_id"] = job_id
        if account:
            event_details["account"] = self.anonymize_account(account)
        if details:
            event_details.update(details)
        self.record_event("automation", f"Automation {action}", event_details)

    def log_navigation(self, destination: str) -> None:
        self.record_event("navigation", f"Navigated to {destination}", {"destination": destination})

    def log_ipc_failure(self, endpoint: str, status_code: int, error_category: str) -> None:
        self.record_event("ipc", "IPC Request Failed", {"endpoint": endpoint, "status_code": status_code, "category": error_category}, level="WARN")

    def log_uncaught_error(self, category: str, error_summary: str, stack_summary: Optional[str] = None) -> None:
        self.log_error(category, error_summary, context={"stack_summary": stack_summary} if stack_summary else None)

    def record_job(self, job_id: str, job_type: str, account_name: str, group_name: str) -> None:
        if not self.enabled:
            return
        with self._lock:
            self.jobs_count += 1
        anon_account = self.anonymize_account(account_name)
        self.record_event(
            category="automation",
            action="Automation Job Started",
            details={
                "job_id": job_id,
                "job_type": job_type,
                "account": anon_account,
                "group": redact_sensitive_text(group_name, redact_paths=True),
            }
        )

    def export_zip(self) -> str:
        """Create a compressed zip of only the current safe session folder on the Desktop."""
        if not self.enabled or not self.session_dir:
            return ""
        desktop_dir = Path(os.environ.get("USERPROFILE", Path.home())) / "Desktop"
        desktop_dir.mkdir(parents=True, exist_ok=True)
        zip_filename = f"Lashary_Test_Report_{self.timestamp_str}_{self.session_id}.zip"
        zip_path = desktop_dir / zip_filename

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for root, dirs, files in os.walk(self.session_dir):
                for f in files:
                    fp = Path(root) / f
                    arcname = fp.relative_to(self.session_dir)
                    zf.write(fp, arcname)

        # Log only filename in timeline event, not local path
        self.record_event("export", "Diagnostic Report ZIP Exported", {"filename": zip_filename})
        return str(zip_path)

    def open_folder(self) -> bool:
        if not self.enabled or not self.session_dir:
            return False
        try:
            if os.name == "nt":
                from fbmarketsuite.utils.silent_process import silent_popen
                silent_popen(["explorer.exe", str(self.session_dir)])
                return True
        except Exception:
            pass
        return False

    def get_metadata(self) -> Dict[str, Any]:
        if not self.enabled:
            return {
                "active": False,
                "enabled": False,
            }
        return {
            "active": True,
            "enabled": True,
            "sessionId": self.session_id,
            "sessionName": self.timestamp_str,
            "eventsCount": self.events_count,
            "errorsCount": self.errors_count,
            "jobsCount": self.jobs_count,
            "status": self.status,
            "startedAt": self.started_at.isoformat(),
        }

    def _on_process_exit(self) -> None:
        if not self.enabled:
            return
        final_status = "PASS" if self.errors_count == 0 else "FAIL"
        self._write_summary(final_status, final_note="Process exited normally.")
        self.record_event("lifecycle", "Backend Process Exited", {"final_status": final_status})


SESSION_REPORTER = DiagnosticSessionReporter.get_instance()
# Alias for backwards compatibility
TestSessionReporter = DiagnosticSessionReporter
