"""Desktop IPC routes for workspace."""

from __future__ import annotations

from http import HTTPStatus
from typing import Any
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.ipc.flutter_api import FlutterApiService


def get_accounts(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = {"accounts": FlutterApiService.accounts(), "groups": FlutterApiService.account_groups()}
    return payload


def get_account_groups(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = {"groups": FlutterApiService.account_groups()}
    return payload


def post_listing_workspace_load_demo_pack(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.load_demo_pack()
    return HTTPStatus.OK, payload


def get_listing_workspace(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = FlutterApiService.listing_workspace()
    return payload


def get_campaigns(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = {"campaigns": FlutterApiService.campaigns()}
    return payload


def get_schedules(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = {"schedules": FlutterApiService.schedules()}
    return payload


def get_scheduler_campaigns(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.services.campaign_scheduler_service import CampaignSchedulerService
    payload = {"campaigns": CampaignSchedulerService.get_all_campaigns()}
    return payload


def get_location_countries(_query: dict[str, list[str]]) -> dict[str, Any]:
    payload = {"countries": FlutterApiService.location_countries()}
    return payload


def get_location_states(qs: dict[str, list[str]]) -> dict[str, Any]:
    cid = qs.get("country", ["US"])[0]
    payload = {"states": FlutterApiService.location_states(cid)}
    return payload


def get_location_cities(qs: dict[str, list[str]]) -> dict[str, Any]:
    st = qs.get("state", ["TX"])[0]
    limit_val = int(qs.get("limit", [100])[0]) if qs.get("limit") else None
    offset_val = int(qs.get("offset", [0])[0]) if qs.get("offset") else 0
    payload = {"cities": FlutterApiService.location_cities(st, limit=limit_val, offset=offset_val)}
    return payload


def get_location_search(qs: dict[str, list[str]]) -> dict[str, Any]:
    st = qs.get("state", ["TX"])[0]
    q = qs.get("query", [""])[0]
    limit_val = int(qs.get("limit", [50])[0]) if qs.get("limit") else 50
    payload = {"cities": FlutterApiService.location_search(st, query=q, limit=limit_val)}
    return payload


def get_location_preflight(qs: dict[str, list[str]]) -> dict[str, Any]:
    cid = qs.get("country", ["US"])[0]
    st = qs.get("state", ["TX"])[0]
    mode = qs.get("mode", ["STRUCTURED"])[0]
    targeting = qs.get("targeting", ["AUTOMATIC"])[0]
    sel_cities = qs.get("selected_city_ids", [])
    custom = qs.get("custom", [""])[0]
    payload = {"summary": FlutterApiService.location_preflight(
        country_id=cid,
        state_identifier=st,
        location_mode=mode,
        city_targeting_mode=targeting,
        selected_city_ids=sel_cities,
        custom_location_text=custom,
    )}
    return payload


def get_campaigns_location_settings(qs: dict[str, list[str]]) -> dict[str, Any]:
    cid = qs.get("campaign_id", [""])[0]
    payload = {"settings": FlutterApiService.get_campaign_location_settings(cid)}
    return payload


def get_accounts_auto_create_status(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.automation.account_creator import ACCOUNT_CREATOR
    payload = ACCOUNT_CREATOR.get_state()
    return payload


def get_accounts_auto_create_preview_identity(qs: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.automation.account_creator import generate_random_profile
    loc = qs.get("locale", ["US"])[0]
    gen = qs.get("gender", ["random"])[0]
    payload = {"ok": True, "profile": generate_random_profile(locale=loc, gender=gen)}
    return payload


def post_listing_groups_save(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.save_listing_group(body)
    return HTTPStatus.OK, payload


def post_listing_groups_delete(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.delete_listing_group(body)
    return HTTPStatus.OK, payload


def post_accounts_save(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.save_account(body)
    return HTTPStatus.OK, payload


def post_accounts_open(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.open_account(body)
    return HTTPStatus.OK, payload


def post_accounts_apply_session(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.apply_session(body)
    return HTTPStatus.OK, payload


def post_accounts_delete(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.delete_account(body)
    return HTTPStatus.OK, payload


def post_accounts_duplicate(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.duplicate_account(body)
    return HTTPStatus.OK, payload


def post_accounts_test_proxy(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.test_account_proxy(body)
    return HTTPStatus.OK, payload


def post_accounts_import_cookie_session(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.import_cookie_session(body)
    return HTTPStatus.OK, payload


def post_utils_open_cookie_extension_folder(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.open_cookie_extension_folder()
    return HTTPStatus.OK, payload


def post_account_groups_create(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.create_account_group(body)
    return HTTPStatus.OK, payload


def post_campaigns_save(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.save_campaign(body)
    return HTTPStatus.OK, payload


def post_campaigns_location_settings(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.save_campaign_location_settings(body)
    return HTTPStatus.OK, payload


def post_campaigns_delete(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.delete_campaign(body)
    return HTTPStatus.OK, payload


def post_campaigns_run(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.run_campaign(body)
    status = HTTPStatus.ACCEPTED
    return status, payload


def post_schedules_save(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.save_schedule(body)
    return HTTPStatus.OK, payload


def post_schedules_delete(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.delete_schedule(body)
    return HTTPStatus.OK, payload


def post_schedules_run_now(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = FlutterApiService.run_schedule_now(body)
    status = HTTPStatus.ACCEPTED
    return status, payload


def post_catalog_import(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.ipc.automation_controller import CommandError
    from fbmarketsuite.services.bulk_catalog_service import BulkCatalogService

    raw_data = str(body.get("raw_data") or "")
    file_path = str(body.get("file_path") or "").strip()
    try:
        payload = BulkCatalogService.parse_catalog_data(raw_data, file_path=file_path or None)
    except ValueError as exc:
        raise CommandError(str(exc), status=400) from exc
    return HTTPStatus.OK, payload


def post_scheduler_toggle(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.campaign_scheduler_service import CampaignSchedulerService
    campaign_id = body.get("campaign_id")
    is_active = bool(body.get("is_active", True))
    ok = CampaignSchedulerService.toggle_campaign(campaign_id, is_active)
    payload = {"ok": ok}
    return HTTPStatus.OK, payload


def post_accounts_auto_create_start(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.account_creator import ACCOUNT_CREATOR
    payload = ACCOUNT_CREATOR.run_creation(
        locale=str(body.get("locale") or "US"),
        gender=str(body.get("gender") or "random"),
        proxy=str(body.get("proxy") or ""),
        headless=bool(body.get("headless", False)),
        group_name=str(body.get("group_name") or "Auto-Created"),
        custom_password=body.get("custom_password"),
    )
    return HTTPStatus.OK, payload


def post_accounts_auto_create_stop(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.account_creator import ACCOUNT_CREATOR
    ACCOUNT_CREATOR.cancel()
    payload = {"ok": True, "message": "Cancellation requested."}
    return HTTPStatus.OK, payload


def post_accounts_warmup_organic_live(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.storage.account_storage import AccountStorage
    from fbmarketsuite.automation.account_creator import OrganicWarmupEngine

    acc_id = str(body.get("account_id") or "")
    acc = next((a for a in AccountStorage.load_accounts() if str(a.id) == acc_id), None)
    if not acc:
        return HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"Account '{acc_id}' not found."}

    duration = int(body.get("duration_minutes") or 3)
    if body.get("sync") is True:
        payload = OrganicWarmupEngine.run_warmup_session(
            acc,
            duration_minutes=duration,
            require_live=True,
        )
        return (HTTPStatus.OK if payload.get("ok", True) else HTTPStatus.BAD_REQUEST), payload

    from fbmarketsuite.ipc.background_tasks import BackgroundTaskManager

    return HTTPStatus.ACCEPTED, BackgroundTaskManager.get_instance().submit(
        "organic_warmup",
        lambda: OrganicWarmupEngine.run_warmup_session(
            acc,
            duration_minutes=duration,
            require_live=True,
        ),
    )

GET_ROUTES = {
    "/v1/accounts": get_accounts,
    "/v1/account-groups": get_account_groups,
    "/v1/listing-workspace": get_listing_workspace,
    "/v1/campaigns": get_campaigns,
    "/v1/schedules": get_schedules,
    "/v1/scheduler/campaigns": get_scheduler_campaigns,
    "/v1/location/countries": get_location_countries,
    "/v1/location/states": get_location_states,
    "/v1/location/cities": get_location_cities,
    "/v1/location/search": get_location_search,
    "/v1/location/preflight": get_location_preflight,
    "/v1/campaigns/location-settings": get_campaigns_location_settings,
    "/v1/accounts/auto-create/status": get_accounts_auto_create_status,
    "/v1/accounts/auto-create/preview-identity": get_accounts_auto_create_preview_identity,
}


POST_ROUTES = {
    "/v1/listing-workspace/load-demo-pack": post_listing_workspace_load_demo_pack,
    "/v1/listing-groups/save": post_listing_groups_save,
    "/v1/listing-groups/delete": post_listing_groups_delete,
    "/v1/accounts/save": post_accounts_save,
    "/v1/accounts/open": post_accounts_open,
    "/v1/accounts/apply-session": post_accounts_apply_session,
    "/v1/accounts/delete": post_accounts_delete,
    "/v1/accounts/duplicate": post_accounts_duplicate,
    "/v1/accounts/test-proxy": post_accounts_test_proxy,
    "/v1/accounts/import_cookie_session": post_accounts_import_cookie_session,
    "/v1/utils/open-cookie-extension-folder": post_utils_open_cookie_extension_folder,
    "/v1/account-groups/create": post_account_groups_create,
    "/v1/campaigns/save": post_campaigns_save,
    "/v1/campaigns/location-settings": post_campaigns_location_settings,
    "/v1/campaigns/delete": post_campaigns_delete,
    "/v1/campaigns/run": post_campaigns_run,
    "/v1/schedules/save": post_schedules_save,
    "/v1/schedules/delete": post_schedules_delete,
    "/v1/schedules/run-now": post_schedules_run_now,
    "/v1/catalog/import": post_catalog_import,
    "/v1/scheduler/toggle": post_scheduler_toggle,
    "/v1/accounts/auto-create/start": post_accounts_auto_create_start,
    "/v1/accounts/auto-create/stop": post_accounts_auto_create_stop,
    "/v1/accounts/warmup-organic-live": post_accounts_warmup_organic_live,
}
