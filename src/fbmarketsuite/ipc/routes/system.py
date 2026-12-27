"""Desktop IPC routes for system."""

from __future__ import annotations

from datetime import datetime, timezone
from http import HTTPStatus
from pathlib import Path
from typing import Any
from fbmarketsuite.constants import APP_NAME, APP_VERSION
from fbmarketsuite.licensing.device_service import DeviceService
from fbmarketsuite.storage.local_storage import LocalStorage
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.services.test_session_reporter import SESSION_REPORTER
from fbmarketsuite.ipc.flutter_api import FlutterApiService


def get_health(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = {"ok": True, "app": APP_NAME, "version": APP_VERSION, "readOnly": True}
    return payload


def get_snapshot(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = FlutterApiService.snapshot()
    return payload


def get_dashboard(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = FlutterApiService.dashboard()
    return payload


def get_jobs(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = {"jobs": FlutterApiService.jobs()}
    return payload


def get_logs(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = {"lines": FlutterApiService.logs()}
    return payload


def get_diagnostics_session(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = {"session": SESSION_REPORTER.get_metadata()}
    return payload


def get_diagnostics(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = FlutterApiService.diagnostics()
    return payload


def get_settings(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = {"settings": SettingsStorage.public_settings()}
    return payload


def get_contact(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = FlutterApiService.contact_info()
    return payload


def get_auth_session(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = FlutterApiService.auth_session()
    return payload


def get_pricing_catalogue(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = FlutterApiService.pricing_catalogue()
    return payload


def get_auth_device_info(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = {"ok": True, "device": DeviceService.get_device_info()}
    return payload


def get_backups(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = {"backups": LocalStorage.list_backups()}
    return payload


def get_analytics_30days(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.services.analytics_service import AnalyticsService
    payload = AnalyticsService.get_30_day_summary()
    return payload


def get_broadcast(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = {"ok": True, "broadcast": FlutterApiService.broadcast()}
    return payload


def post_maintenance_cleanup(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.clean_maintenance_files()
    return HTTPStatus.OK, payload


def post_maintenance_self_heal(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.self_heal_system()
    return HTTPStatus.OK, payload


def post_maintenance_validate_storage(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.validate_storage()
    return HTTPStatus.OK, payload


def post_settings_save(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.save_settings(body)
    return HTTPStatus.OK, payload


def post_settings_test_tts(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.test_tts(body)
    return HTTPStatus.OK, payload


def post_telemetry_crash(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.telemetry_service import TelemetryService
    err_msg = str(body.get("errorMessage") or body.get("error") or "Unknown client error")
    stack = str(body.get("stackTrace") or "")
    ctx = dict(body.get("context") or {})
    res = TelemetryService.record_crash(err_msg, context=ctx, stack_trace=stack)
    payload = {"ok": True, "crash_id": res.get("crash_id")}
    return HTTPStatus.OK, payload


def post_telemetry_eula_consent(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    eula_accepted = bool(body.get("eulaAccepted"))
    telemetry_opt_in = bool(body.get("telemetryOptIn"))
    settings_update = {
        "eula_accepted": eula_accepted,
        "eula_accepted_at": datetime.now(timezone.utc).isoformat() if eula_accepted else "",
        "telemetry_opt_in": telemetry_opt_in,
    }
    SettingsStorage.save_settings(settings_update)
    payload = {"ok": True, "settings": SettingsStorage.public_settings()}
    return HTTPStatus.OK, payload


def post_auth_sign_in(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.sign_in(body)
    return HTTPStatus.OK, payload


def post_auth_sign_up(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.sign_up(body)
    return HTTPStatus.OK, payload


def post_auth_sign_in_google(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.sign_in_google()
    return HTTPStatus.OK, payload


def post_auth_select_plan(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.save_plan_selection(body)
    return HTTPStatus.OK, payload


def post_auth_refresh_status(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.refresh_account_status()
    return HTTPStatus.OK, payload


def post_auth_sign_out(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.sign_out()
    return HTTPStatus.OK, payload


def post_auth_demo_activate(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.demo_activate(body)
    return HTTPStatus.OK, payload


def post_backups_create(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = LocalStorage.create_backup(str(body.get("tag", "manual")))
    return HTTPStatus.OK, payload


def post_backups_restore(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = LocalStorage.restore_backup(str(body.get("id", "")))
    return HTTPStatus.OK, payload


def post_system_open_logs(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.open_logs_folder()
    return HTTPStatus.OK, payload


def post_diagnostics_log_event(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    category = str(body.get("category") or "ui")
    action = str(body.get("action") or "UI Action")
    details = dict(body.get("details") or {})
    level = str(body.get("level") or "INFO")
    SESSION_REPORTER.record_event(category, action, details=details, level=level)
    payload = {"ok": True}
    return HTTPStatus.OK, payload


def post_diagnostics_open_folder(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    opened = SESSION_REPORTER.open_folder()
    payload = {"ok": opened}
    return HTTPStatus.OK, payload


def post_diagnostics_export_zip(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    zip_path = SESSION_REPORTER.export_zip()
    payload = {"ok": bool(zip_path), "zipPath": zip_path, "filename": Path(zip_path).name if zip_path else ""}
    return HTTPStatus.OK, payload


def post_settings_webhooks_test(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.webhook_notification_service import WebhookNotificationService
    tg_ok, tg_msg = WebhookNotificationService.test_telegram(
        body.get("telegram_bot_token", ""),
        body.get("telegram_chat_id", "")
    )
    dc_ok, dc_msg = WebhookNotificationService.test_discord(
        body.get("discord_webhook_url", "")
    )
    payload = {
        "ok": tg_ok or dc_ok,
        "telegram": {"ok": tg_ok, "message": tg_msg},
        "discord": {"ok": dc_ok, "message": dc_msg},
    }
    return HTTPStatus.OK, payload


def get_tasks_status(qs: dict[str, Any]) -> dict[str, Any]:
    from fbmarketsuite.ipc.background_tasks import BackgroundTaskManager

    task_id = str((qs.get("id") or [""])[0] or "").strip()
    if not task_id:
        return {"ok": False, "status": "invalid", "error": "Missing task id"}
    task = BackgroundTaskManager.get_instance().get(task_id)
    if task is None:
        return {"ok": False, "status": "not_found", "error": f"Task '{task_id}' not found"}
    return task


GET_ROUTES = {
    "/health": get_health,
    "/v1/snapshot": get_snapshot,
    "/v1/dashboard": get_dashboard,
    "/v1/jobs": get_jobs,
    "/v1/logs": get_logs,
    "/v1/diagnostics/session": get_diagnostics_session,
    "/v1/diagnostics": get_diagnostics,
    "/v1/settings": get_settings,
    "/v1/contact": get_contact,
    "/v1/auth/session": get_auth_session,
    "/v1/pricing/catalogue": get_pricing_catalogue,
    "/v1/auth/device-info": get_auth_device_info,
    "/v1/backups": get_backups,
    "/v1/analytics/30days": get_analytics_30days,
    "/v1/broadcast": get_broadcast,
    "/v1/tasks/status": get_tasks_status,
}


POST_ROUTES = {
    "/v1/maintenance/cleanup": post_maintenance_cleanup,
    "/v1/maintenance/self-heal": post_maintenance_self_heal,
    "/v1/maintenance/validate-storage": post_maintenance_validate_storage,
    "/v1/settings/save": post_settings_save,
    "/v1/settings/test-tts": post_settings_test_tts,
    "/v1/telemetry/crash": post_telemetry_crash,
    "/v1/telemetry/eula-consent": post_telemetry_eula_consent,
    "/v1/auth/sign-in": post_auth_sign_in,
    "/v1/auth/sign-up": post_auth_sign_up,
    "/v1/auth/sign-in-google": post_auth_sign_in_google,
    "/v1/auth/select-plan": post_auth_select_plan,
    "/v1/auth/refresh-status": post_auth_refresh_status,
    "/v1/auth/sign-out": post_auth_sign_out,
    "/v1/auth/demo-activate": post_auth_demo_activate,
    "/v1/backups/create": post_backups_create,
    "/v1/backups/restore": post_backups_restore,
    "/v1/system/open-logs": post_system_open_logs,
    "/v1/diagnostics/log-event": post_diagnostics_log_event,
    "/v1/diagnostics/open-folder": post_diagnostics_open_folder,
    "/v1/diagnostics/export-zip": post_diagnostics_export_zip,
    "/v1/settings/webhooks/test": post_settings_webhooks_test,
}
