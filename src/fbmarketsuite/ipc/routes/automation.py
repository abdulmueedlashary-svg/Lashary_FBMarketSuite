"""Desktop IPC routes for automation."""

from __future__ import annotations

from http import HTTPStatus
from pathlib import Path
from typing import Any
from fbmarketsuite.ipc.automation_controller import AUTOMATION_CONTROLLER
from fbmarketsuite.ipc.background_tasks import BackgroundTaskManager
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.ipc.flutter_api import FlutterApiService


def get_automation_state(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = AUTOMATION_CONTROLLER.snapshot()
    return payload


def get_antidetect_fingerprint(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.services.anti_detect_service import AntiDetectService
    fp = AntiDetectService.generate_fingerprint()
    payload = {"ok": True, "fingerprint": fp.to_dict()}
    return payload


def get_auto_reply_snapshot(qs: dict[str, list[str]]) -> dict[str, Any]:
    acc = qs.get("account_id", [None])[0]
    payload = FlutterApiService.auto_reply_snapshot(acc)
    return payload


def get_sms_settings(_query: dict[str, list[str]]) -> dict[str, Any]:
    settings = SettingsStorage.load_settings()
    payload = {
        "ok": True,
        "provider": settings.get("sms_provider", "smsotps"),
        "country": settings.get("sms_country", "US"),
        "timeout_seconds": settings.get("sms_timeout_seconds", 120),
        "max_retries": settings.get("sms_max_retries", 3),
        "auto_verify_checkpoint": settings.get("auto_verify_checkpoint", True),
        "workflow_route": settings.get("workflow_route", "ad_and_verify"),
        "key_configured": SettingsStorage.has_sms_api_key(),
    }
    return payload


def get_sms_balance(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.services.sms_verification_service import SMSVerificationService
    service = SMSVerificationService.get_instance()
    payload = service.test_connection()
    return payload


def get_tools_autoclicker_status(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.automation.auto_clicker import AUTO_CLICKER
    payload = AUTO_CLICKER.get_status()
    return payload


def get_tools_autoclicker_cursor(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.automation.auto_clicker import get_current_cursor
    cx, cy = get_current_cursor()
    payload = {"ok": True, "x": cx, "y": cy}
    return payload


def post_automation_validate(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = AUTOMATION_CONTROLLER.validate(body)
    return HTTPStatus.OK, payload


def post_automation_dry_run(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = AUTOMATION_CONTROLLER.start({**body, "dryRun": True})
    return HTTPStatus.OK, payload


def post_automation_start(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = AUTOMATION_CONTROLLER.start(body)
    status = HTTPStatus.ACCEPTED
    return status, payload


def post_tools_run(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = AUTOMATION_CONTROLLER.start_tool(body)
    status = HTTPStatus.ACCEPTED
    return status, payload


def post_automation_pause(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = AUTOMATION_CONTROLLER.pause()
    return HTTPStatus.OK, payload


def post_automation_resume(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = AUTOMATION_CONTROLLER.resume()
    return HTTPStatus.OK, payload


def post_automation_stop(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = AUTOMATION_CONTROLLER.stop()
    return HTTPStatus.OK, payload


def post_sms_settings(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    if "apiKey" in body or "api_key" in body:
        k = str(body.get("apiKey") or body.get("api_key") or "").strip()
        SettingsStorage.save_sms_api_key(k)
    settings_update = {}
    for key in ("sms_provider", "sms_country", "sms_timeout_seconds", "sms_max_retries", "auto_verify_checkpoint", "workflow_route"):
        if key in body:
            settings_update[key] = body[key]
    if settings_update:
        SettingsStorage.save_settings(settings_update)
    payload = {"ok": True, "message": "SMS settings saved"}
    return HTTPStatus.OK, payload


def post_sms_test(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.sms_verification_service import SMSVerificationService
    service = SMSVerificationService.get_instance()
    if "apiKey" in body or "api_key" in body:
        k = str(body.get("apiKey") or body.get("api_key") or "").strip()
        SettingsStorage.save_sms_api_key(k)
    if "provider" in body:
        SettingsStorage.save_settings({"sms_provider": body["provider"]})
    payload = service.test_connection()
    return HTTPStatus.OK, payload


def post_sms_order(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.sms_verification_service import SMSVerificationService
    service = SMSVerificationService.get_instance()
    client = service.get_client()
    svc = str(body.get("service") or "fb").strip()
    country = str(body.get("country") or "US").strip()
    ok, order_id, phone, msg = client.order_number(service=svc, country=country)
    payload = {
        "ok": ok,
        "order_id": order_id,
        "phone_number": phone,
        "message": msg,
    }
    return HTTPStatus.OK, payload


def post_sms_check(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.sms_verification_service import SMSVerificationService
    service = SMSVerificationService.get_instance()
    client = service.get_client()
    order_id = str(body.get("order_id") or "").strip()
    has_code, otp_code, raw_sms = client.check_sms(order_id)
    payload = {
        "ok": True,
        "has_code": has_code,
        "otp_code": otp_code,
        "raw_sms": raw_sms,
    }
    return HTTPStatus.OK, payload


def post_sms_cancel(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.sms_verification_service import SMSVerificationService
    service = SMSVerificationService.get_instance()
    client = service.get_client()
    order_id = str(body.get("order_id") or "").strip()
    ok, msg = client.cancel_order(order_id)
    payload = {"ok": ok, "message": msg}
    return HTTPStatus.OK, payload


def post_sms_finish(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.sms_verification_service import SMSVerificationService
    service = SMSVerificationService.get_instance()
    client = service.get_client()
    order_id = str(body.get("order_id") or "").strip()
    ok, msg = client.finish_order(order_id)
    payload = {"ok": ok, "message": msg}
    return HTTPStatus.OK, payload


def post_automation_instant_renew(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    # F2 Instant renew shortcut handler
    accounts = FlutterApiService.accounts()
    ready_ids = [str(acc["id"]) for acc in accounts if acc.get("ready")]
    if not ready_ids and accounts:
        ready_ids = [str(accounts[0]["id"])]
    if not ready_ids:
        payload = {"ok": False, "message": "No ready accounts to renew"}
        status = HTTPStatus.BAD_REQUEST
    else:
        renew_spec = {
            "automationKey": "renew",
            "executionMode": "AUTOMATIC",
            "confirmPublish": True,
            "accountIds": ready_ids,
        }
        payload = {**AUTOMATION_CONTROLLER.start(renew_spec), "ok": True}
        status = HTTPStatus.ACCEPTED
    return status, payload


def post_antidetect_rotate(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.anti_detect_service import AntiDetectService
    acc_key = body.get("account_id", "")
    fp = AntiDetectService.get_account_fingerprint(acc_key, rotate=True)
    payload = {"ok": True, "fingerprint": fp.to_dict()}
    return HTTPStatus.OK, payload


def post_auto_reply_start(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.start_auto_reply(body)
    return HTTPStatus.OK, payload


def post_auto_reply_stop(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.stop_auto_reply()
    return HTTPStatus.OK, payload


def post_auto_reply_settings_save(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.save_auto_reply_settings(body)
    return HTTPStatus.OK, payload


def post_auto_reply_profile_save(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.save_account_business_profile(body)
    return HTTPStatus.OK, payload


def post_auto_reply_lead_update(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.update_lead(body)
    return HTTPStatus.OK, payload


def post_auto_reply_conversation_action(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.update_conversation(body)
    return HTTPStatus.OK, payload


def post_auto_reply_history_clear(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.clear_auto_reply_history()
    return HTTPStatus.OK, payload


def post_auto_reply_test_voice(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.test_auto_reply_voice(body)
    return HTTPStatus.OK, payload


def post_auto_reply_rental_voice_test(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.test_rental_voice(body)
    return HTTPStatus.OK, payload


def post_auto_reply_rental_voice_script(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.get_rental_voice_script(body)
    return HTTPStatus.OK, payload


def post_auto_reply_test_model(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.test_auto_reply_model(body)
    return HTTPStatus.OK, payload


def post_tools_image_variations(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.ipc.automation_controller import CommandError
    from fbmarketsuite.services.image_variation_service import ImageVariationService
    from fbmarketsuite.utils.path_safety import validate_local_path

    src_raw = str(body.get("source_image") or body.get("src") or "").strip()
    out_raw = str(body.get("output_dir") or "").strip()
    try:
        src_path = validate_local_path(src_raw, label="Source image") if src_raw else None
        out_path = validate_local_path(out_raw, label="Output folder") if out_raw else None
    except ValueError as exc:
        raise CommandError(str(exc), status=400) from exc

    src = str(src_path or "")
    count = int(body.get("count") or 20)
    out_dir = str(out_path) if out_path else (str(src_path.parent / f"{src_path.stem}_variants") if src_path else "")

    def _run() -> dict[str, Any]:
        variants = ImageVariationService.generate_batch_variations(src, Path(out_dir), count=count)
        return {"ok": True, "variants": [str(v) for v in variants], "output_dir": out_dir}

    return BackgroundTaskManager.dispatch_optional_async("tools_image_variations", body, _run)


def post_tools_duplicate_scan(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.ipc.automation_controller import CommandError
    from fbmarketsuite.services.image_variation_service import ImageVariationService
    from fbmarketsuite.utils.path_safety import validate_local_path

    folder_raw = str(body.get("folder") or "").strip()
    try:
        folder_path = validate_local_path(folder_raw, label="Scan folder") if folder_raw else None
    except ValueError as exc:
        raise CommandError(str(exc), status=400) from exc

    def _run() -> dict[str, Any]:
        files = [
            f for f in folder_path.glob("*.*")
            if f.suffix.lower() in ImageVariationService.SUPPORTED_EXTENSIONS
        ] if folder_path and folder_path.is_dir() else []
        clusters = ImageVariationService.scan_for_duplicates(files)
        return {
            "ok": True,
            "clusters": {str(k): [str(x) for x in v] for k, v in clusters.items()},
            "scanned": len(files),
        }

    return BackgroundTaskManager.dispatch_optional_async("tools_duplicate_scan", body, _run)


def post_tools_spintax_spin(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.content_spinner_service import ContentSpinnerService
    template = str(body.get("template") or "").strip()
    count = int(body.get("count") or 10)
    variations = ContentSpinnerService.generate_variations(template, count=count)
    payload = {"ok": True, "variations": variations}
    return HTTPStatus.OK, payload


def post_tools_fancy_fonts(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.content_spinner_service import ContentSpinnerService
    text = str(body.get("text") or "")
    payload = {
        "ok": True,
        "bold": ContentSpinnerService.to_fancy_font(text, "bold"),
        "italic": ContentSpinnerService.to_fancy_font(text, "italic"),
        "monospace": ContentSpinnerService.to_fancy_font(text, "monospace"),
    }
    return HTTPStatus.OK, payload


def post_tools_proxy_test(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.proxy_tester_service import ProxyTesterService

    proxies = list(body.get("proxies") or [])

    def _run() -> dict[str, Any]:
        results = ProxyTesterService.test_batch_proxies(proxies, max_workers=10, timeout_seconds=5.0)
        return {
            "ok": True,
            "results": [
                {
                    "is_working": r.is_working,
                    "protocol": r.protocol,
                    "host": r.host,
                    "port": r.port,
                    "latency_ms": r.latency_ms,
                    "egress_ip": r.egress_ip,
                    "error": r.error,
                }
                for r in results
            ],
        }

    return BackgroundTaskManager.dispatch_optional_async("tools_proxy_test", body, _run)


def post_tools_score_listing(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.content_spinner_service import ContentSpinnerService
    payload = ContentSpinnerService.analyze_listing_quality(dict(body))
    return HTTPStatus.OK, payload


def post_tools_autoclicker_start(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.auto_clicker import AUTO_CLICKER
    payload = AUTO_CLICKER.start(
        mode=str(body.get("mode") or "cursor"),
        action=str(body.get("action") or "left"),
        interval_ms=int(body.get("interval_ms") or 100),
        jitter_enabled=bool(body.get("jitter_enabled", True)),
        jitter_percent=int(body.get("jitter_percent") or 15),
        pixel_jitter_px=int(body.get("pixel_jitter_px") or 2),
        repeat_count=int(body.get("repeat_count") or 0),
        targets=body.get("targets") or [],
    )
    return HTTPStatus.OK, payload


def post_tools_autoclicker_stop(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.auto_clicker import AUTO_CLICKER
    payload = AUTO_CLICKER.stop()
    return HTTPStatus.OK, payload


def post_tools_autoclicker_toggle(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.auto_clicker import AUTO_CLICKER
    payload = AUTO_CLICKER.toggle(
        mode=str(body.get("mode") or "cursor"),
        action=str(body.get("action") or "left"),
        interval_ms=int(body.get("interval_ms") or 100),
        jitter_enabled=bool(body.get("jitter_enabled", True)),
        jitter_percent=int(body.get("jitter_percent") or 15),
        pixel_jitter_px=int(body.get("pixel_jitter_px") or 2),
        repeat_count=int(body.get("repeat_count") or 0),
        targets=body.get("targets") or [],
    )
    return HTTPStatus.OK, payload

GET_ROUTES = {
    "/v1/automation/state": get_automation_state,
    "/v1/antidetect/fingerprint": get_antidetect_fingerprint,
    "/v1/auto-reply/snapshot": get_auto_reply_snapshot,
    "/v1/sms/settings": get_sms_settings,
    "/v1/sms/balance": get_sms_balance,
    "/v1/tools/autoclicker/status": get_tools_autoclicker_status,
    "/v1/tools/autoclicker/cursor": get_tools_autoclicker_cursor,
}


POST_ROUTES = {
    "/v1/automation/validate": post_automation_validate,
    "/v1/automation/dry-run": post_automation_dry_run,
    "/v1/automation/start": post_automation_start,
    "/v1/tools/run": post_tools_run,
    "/v1/automation/pause": post_automation_pause,
    "/v1/automation/resume": post_automation_resume,
    "/v1/automation/stop": post_automation_stop,
    "/v1/sms/settings": post_sms_settings,
    "/v1/sms/test": post_sms_test,
    "/v1/sms/order": post_sms_order,
    "/v1/sms/check": post_sms_check,
    "/v1/sms/cancel": post_sms_cancel,
    "/v1/sms/finish": post_sms_finish,
    "/v1/automation/instant-renew": post_automation_instant_renew,
    "/v1/antidetect/rotate": post_antidetect_rotate,
    "/v1/auto-reply/start": post_auto_reply_start,
    "/v1/auto-reply/stop": post_auto_reply_stop,
    "/v1/auto-reply/settings/save": post_auto_reply_settings_save,
    "/v1/auto-reply/profile/save": post_auto_reply_profile_save,
    "/v1/auto-reply/lead/update": post_auto_reply_lead_update,
    "/v1/auto-reply/conversation/action": post_auto_reply_conversation_action,
    "/v1/auto-reply/history/clear": post_auto_reply_history_clear,
    "/v1/auto-reply/test-voice": post_auto_reply_test_voice,
    "/v1/auto-reply/rental-voice/test": post_auto_reply_rental_voice_test,
    "/v1/auto-reply/rental-voice/script": post_auto_reply_rental_voice_script,
    "/v1/auto-reply/test-model": post_auto_reply_test_model,
    "/v1/tools/image-variations": post_tools_image_variations,
    "/v1/tools/duplicate-scan": post_tools_duplicate_scan,
    "/v1/tools/spintax-spin": post_tools_spintax_spin,
    "/v1/tools/fancy-fonts": post_tools_fancy_fonts,
    "/v1/tools/proxy-test": post_tools_proxy_test,
    "/v1/tools/score-listing": post_tools_score_listing,
    "/v1/tools/autoclicker/start": post_tools_autoclicker_start,
    "/v1/tools/autoclicker/stop": post_tools_autoclicker_stop,
    "/v1/tools/autoclicker/toggle": post_tools_autoclicker_toggle,
}
