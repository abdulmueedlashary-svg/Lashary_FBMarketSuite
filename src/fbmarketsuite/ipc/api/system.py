"""Desktop API operations for system."""

from __future__ import annotations

import os
import time
from typing import Any
from fbmarketsuite.constants import get_logs_dir, get_profiles_dir
from fbmarketsuite.ipc.automation_controller import AUTOMATION_CONTROLLER, CommandError
from fbmarketsuite.services.system_telemetry import SystemTelemetry
from fbmarketsuite.services.scheduler_service import SCHEDULER_SERVICE
from fbmarketsuite.storage.local_storage import LocalStorage
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.scheduler_storage import SchedulerStorage
from fbmarketsuite.ipc.api.common import STORAGE_DIR


class SystemService:
    @staticmethod
    def open_logs_folder() -> dict[str, Any]:
        logs_dir = get_logs_dir()
        if os.name == "nt":
            try:
                os.startfile(str(logs_dir))
            except Exception:
                from fbmarketsuite.utils.silent_process import silent_popen
                silent_popen(["explorer.exe", str(logs_dir)])
        return {"ok": True, "path": str(logs_dir)}

    @classmethod
    def snapshot(cls) -> dict[str, Any]:
        acc_rows = cls.accounts()
        raw_jobs = cls._jobs()
        return {
            "dashboard": cls.dashboard(_accounts=acc_rows, _raw_jobs=raw_jobs),
            "accounts": acc_rows,
            "accountGroups": cls.account_groups(),
            "jobs": cls.jobs(_accounts=acc_rows, _raw_jobs=raw_jobs),
            "listingWorkspace": cls.listing_workspace(),
            "campaigns": cls.campaigns(),
            "schedules": cls.schedules(),
            "settings": SettingsStorage.public_settings(),
            "contact": cls.contact_info(),
            "auth": cls.auth_session(),
            "backups": LocalStorage.list_backups(),
            "broadcast": cls.broadcast(),
        }

    @staticmethod
    def save_settings(payload: dict[str, Any]) -> dict[str, Any]:
        changes = payload.get("settings")
        if not isinstance(changes, dict):
            raise CommandError("Settings must be a JSON object.")
        allowed = set(SettingsStorage.public_settings()) - {"proxy_configured", "ai_key_configured"}
        clean = {key: value for key, value in changes.items() if key in allowed}
        if "batch_delay_seconds" in clean:
            clean["batch_delay_seconds"] = max(0.0, min(120.0, float(clean["batch_delay_seconds"])))
        if "voice_volume" in clean:
            clean["voice_volume"] = max(0, min(100, int(clean["voice_volume"])))
        if "automation_max_actions" in clean:
            clean["automation_max_actions"] = max(1, min(200, int(clean["automation_max_actions"])))
        api_key = payload.get("aiApiKey")
        if api_key is not None and not SettingsStorage.save_ai_api_key(str(api_key)):
            raise CommandError("The AI API key could not be protected on this Windows account.", status=500)
        if not SettingsStorage.save_settings(clean):
            raise CommandError("Settings could not be saved.", status=500)
        return {"ok": True, "settings": SettingsStorage.public_settings()}

    @staticmethod
    def test_tts(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """Test Windows text-to-speech engine with configured settings."""
        settings = SettingsStorage.load_settings()
        vol = int(settings.get("voice_volume", 80))
        if payload and "voice_volume" in payload:
            try:
                vol = max(0, min(100, int(payload["voice_volume"])))
            except (ValueError, TypeError):
                pass
        message = "Lashary FB Market Suite voice alert test."
        spoken = False
        error_msg = ""

        # 1. Try VoiceAlertService native synthesizer
        try:
            from fbmarketsuite.services.voice_alerts import VoiceAlertService
            vas = VoiceAlertService.get_instance()
            spoken = vas.test_voice(volume=vol)
        except Exception as exc:
            error_msg = str(exc)

        if spoken:
            return {"ok": True, "message": f"Spoke test alert at {vol}% volume."}
        return {"ok": False, "message": error_msg or "TTS engine unavailable."}

    @staticmethod
    def diagnostics() -> dict[str, Any]:
        """Perform real subsystem health checks and return genuine diagnostic states."""
        checks: list[dict[str, Any]] = []

        # 1. Storage write integrity
        storage_healthy = False
        storage_msg = "Storage directory is accessible"
        try:
            test_file = STORAGE_DIR / ".diag_write_test"
            test_file.write_text("ok", encoding="utf-8")
            test_file.unlink(missing_ok=True)
            storage_healthy = True
        except Exception as exc:
            storage_msg = f"Storage write failed: {exc}"
        checks.append({
            "name": "Local Storage & Persistence",
            "status": "healthy" if storage_healthy else "error",
            "message": storage_msg,
        })

        # 2. Scheduler Engine
        scheduler_running = SCHEDULER_SERVICE.is_running()
        has_lock = SCHEDULER_SERVICE.has_process_lock
        schedules_count = len(SchedulerStorage.load_schedules())
        checks.append({
            "name": "Background Scheduler Engine",
            "status": "healthy" if (scheduler_running and has_lock) else ("warning" if scheduler_running else "error"),
            "message": f"Service: {'Running' if scheduler_running else 'Stopped'} • Lock: {'Acquired' if has_lock else 'Standby'} • Schedules: {schedules_count}",
        })

        # 3. Account Store & Profiles
        accounts = AccountStorage.load_accounts()
        profiles_dir = get_profiles_dir()
        checks.append({
            "name": "Accounts & Browser Profiles",
            "status": "healthy" if profiles_dir.is_dir() else "warning",
            "message": f"{len(accounts)} saved account(s) • Profiles: {profiles_dir.name}",
        })

        # 4. Automation Coordinator
        auto_state = AUTOMATION_CONTROLLER.snapshot()
        checks.append({
            "name": "Automation Coordinator",
            "status": "healthy",
            "message": f"Stage: {auto_state.get('stage', 'Ready')} • Status: {auto_state.get('status', 'ready')}",
        })

        # 5. Gemini AI Configuration
        settings = SettingsStorage.load_settings()
        gemini_key = settings.get("gemini_api_key") or ""
        ai_configured = bool(gemini_key and len(gemini_key.strip()) >= 10)
        checks.append({
            "name": "Gemini AI Integration",
            "status": "healthy" if ai_configured else "info",
            "message": "API key configured" if ai_configured else "API key not set (Standard automations work without AI)",
        })

        return {
            "checks": checks,
            "system": SystemTelemetry.snapshot(),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
