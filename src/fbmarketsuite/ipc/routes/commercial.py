"""Desktop IPC routes for commercial."""

from __future__ import annotations

import time
from collections.abc import Callable
from http import HTTPStatus
from typing import Any


def _dispatch_live_task(
    name: str,
    body: dict[str, Any],
    fn: Callable[[], dict[str, Any]],
) -> tuple[HTTPStatus, dict[str, Any]]:
    if body.get("sync") is True:
        payload = fn()
        status = HTTPStatus.OK if payload.get("ok", True) else HTTPStatus.BAD_REQUEST
        return status, payload
    from fbmarketsuite.ipc.background_tasks import BackgroundTaskManager

    return HTTPStatus.ACCEPTED, BackgroundTaskManager.get_instance().submit(name, fn)


def get_ppc_niches(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.automation.pay_per_call_runner import PayPerCallService
    payload = {"ok": True, "niches": PayPerCallService.get_instance().list_niches()}
    return payload


def get_ppc_campaigns(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.automation.pay_per_call_runner import PayPerCallService
    payload = {"ok": True, "campaigns": PayPerCallService.get_instance().list_campaigns()}
    return payload


def get_ppc_summary(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.automation.pay_per_call_runner import PayPerCallService
    payload = {"ok": True, "summary": PayPerCallService.get_instance().get_summary_metrics()}
    return payload


def get_groups_posts(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.automation.group_poster import GroupPosterService
    payload = {"ok": True, "posts": GroupPosterService.get_instance().list_posts()}
    return payload


def get_groups_list(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.automation.group_poster import GroupPosterService
    payload = {"ok": True, "groups": GroupPosterService.get_instance().list_joined_groups()}
    return payload


def get_hunting_leads(qs: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.automation.client_hunting_radar import ClientHuntingRadarService
    status_filter = qs.get("status", [None])[0]
    payload = {"ok": True, "leads": ClientHuntingRadarService.get_instance().list_leads(status_filter)}
    return payload


def get_ghosting_audits(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.automation.ghosting_radar import GhostingRadarService
    payload = {"ok": True, "audits": GhostingRadarService.get_instance().list_audits()}
    return payload


def get_ghosting_summary(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.automation.ghosting_radar import GhostingRadarService
    payload = {"ok": True, "summary": GhostingRadarService.get_instance().get_summary()}
    return payload


def get_recovery_threads(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.automation.lead_recovery import LeadRecoveryService
    payload = {"ok": True, "threads": LeadRecoveryService.get_instance().list_threads()}
    return payload


def get_telegram_status(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.services.telegram_bot_service import TelegramBotService
    payload = {"ok": True, "configured": TelegramBotService.get_instance().is_configured()}
    return payload


def post_ppc_campaigns(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.pay_per_call_runner import PayPerCallService
    payload = PayPerCallService.get_instance().create_campaign(
        niche_id=str(body.get("niche_id") or "auto_insurance"),
        name=str(body.get("name") or "New Campaign"),
        phone_numbers=list(body.get("phone_numbers") or []),
        target_locations=list(body.get("target_locations") or []),
        notes=str(body.get("notes") or ""),
    )
    return HTTPStatus.OK, payload


def post_ppc_campaigns_status(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.pay_per_call_runner import PayPerCallService
    ok = PayPerCallService.get_instance().update_campaign_status(
        campaign_id=str(body.get("campaign_id") or ""),
        status=str(body.get("status") or "active"),
    )
    payload = {"ok": ok}
    return HTTPStatus.OK, payload


def post_ppc_campaigns_delete(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.pay_per_call_runner import PayPerCallService
    ok = PayPerCallService.get_instance().delete_campaign(str(body.get("campaign_id") or ""))
    payload = {"ok": ok}
    return HTTPStatus.OK, payload


def post_ppc_generate_ad(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.pay_per_call_runner import PayPerCallService
    payload = PayPerCallService.get_instance().generate_listing_ad(
        niche_id=str(body.get("niche_id") or "auto_insurance"),
        campaign_id=body.get("campaign_id"),
        target_city=str(body.get("target_city") or "Dallas, TX"),
    )
    return HTTPStatus.OK, payload


def post_ppc_record_call(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.pay_per_call_runner import PayPerCallService
    payload = PayPerCallService.get_instance().record_call_event(
        campaign_id=str(body.get("campaign_id") or ""),
        caller_phone=str(body.get("caller_phone") or "18005550199"),
        duration_secs=int(body.get("duration_secs") or 60),
        payout_usd=float(body["payout_usd"]) if body.get("payout_usd") is not None else None,
    )
    return HTTPStatus.OK, payload


def post_groups_posts(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.group_poster import GroupPosterService
    payload = GroupPosterService.get_instance().record_new_post(
        account_id=str(body.get("account_id") or ""),
        group_url=str(body.get("group_url") or ""),
        group_name=str(body.get("group_name") or ""),
        post_text=str(body.get("post_text") or ""),
        composer_type=str(body.get("composer_type") or "discussion"),
        post_url=str(body.get("post_url") or ""),
    )
    return HTTPStatus.OK, payload


def post_groups_posts_publish(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.group_poster import GroupAutomationRunner

    media = [str(p) for p in (body.get("media_paths") or []) if str(p).strip()]
    return _dispatch_live_task(
        "groups_publish",
        body,
        lambda: GroupAutomationRunner.post_to_group_live(
            account_id=str(body.get("account_id") or ""),
            group_url=str(body.get("group_url") or ""),
            group_name=str(body.get("group_name") or "Community Group"),
            post_text=str(body.get("post_text") or ""),
            media_paths=media or None,
            require_live=True,
        ),
    )


def post_groups_posts_bump(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.group_poster import GroupAutomationRunner

    return _dispatch_live_task(
        "groups_bump",
        body,
        lambda: GroupAutomationRunner.bump_post_live(
            account_id=str(body.get("account_id") or ""),
            post_id=str(body.get("post_id") or ""),
            bump_message=body.get("bump_message"),
            require_live=True,
        ),
    )


def post_groups_solve_questions(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.group_poster import GroupPosterService
    answers = GroupPosterService.solve_admin_questions(list(body.get("questions") or []))
    payload = {"ok": True, "answers": answers}
    return HTTPStatus.OK, payload


def post_groups_join(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.group_poster import GroupAutomationRunner

    return _dispatch_live_task(
        "groups_join",
        body,
        lambda: GroupAutomationRunner.join_groups_live(
            account_id=str(body.get("account_id") or ""),
            keyword=str(body.get("keyword") or body.get("group_name") or "Buy and Sell"),
            max_groups=int(body.get("max_groups") or 5),
            require_live=True,
        ),
    )


def post_hunting_scan(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.client_hunting_radar import ClientHuntingRadarService

    return _dispatch_live_task(
        "hunting_scan",
        body,
        lambda: ClientHuntingRadarService.scan_groups_live(
            account_id=str(body.get("account_id") or ""),
            group_url=str(body.get("group_url") or ""),
            keyword=str(body.get("keyword") or body.get("group_name") or "Commercial Deals"),
            max_leads=int(body.get("max_leads") or 5),
            require_live=True,
        ),
    )


def post_hunting_leads(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.client_hunting_radar import ClientHuntingRadarService
    lead = ClientHuntingRadarService.get_instance().add_hunted_lead(
        source_type=str(body.get("source_type") or "group_post"),
        author_name=str(body.get("author_name") or "Prospective Buyer"),
        author_profile_url=str(body.get("author_profile_url") or ""),
        source_context=str(body.get("source_context") or ""),
        snippet=str(body.get("snippet") or ""),
        niche_keyword=str(body.get("niche_keyword") or ""),
    )
    payload = {"ok": True, "lead": lead}
    return HTTPStatus.OK, payload


def post_hunting_leads_status(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.client_hunting_radar import ClientHuntingRadarService
    ok = ClientHuntingRadarService.get_instance().update_lead_status(
        lead_id=str(body.get("lead_id") or ""),
        status=str(body.get("status") or "contacted"),
    )
    payload = {"ok": ok}
    return HTTPStatus.OK, payload


def post_hunting_register_admin(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.client_hunting_radar import ClientHuntingRadarService
    ClientHuntingRadarService.get_instance().register_admin(str(body.get("admin_name") or ""))
    payload = {"ok": True}
    return HTTPStatus.OK, payload


def post_ghosting_audit(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.ghosting_radar import GhostingRadarService
    audit = GhostingRadarService.get_instance().record_audit(
        listing_id=str(body.get("listing_id") or ""),
        title=str(body.get("title") or ""),
        account_id=str(body.get("account_id") or ""),
        location=str(body.get("location") or ""),
        is_indexed=bool(body.get("is_indexed", True)),
        organic_impressions=int(body.get("organic_impressions") or 0),
        search_query=str(body.get("search_query") or ""),
    )
    payload = {"ok": True, "audit": audit}
    return HTTPStatus.OK, payload


def post_ghosting_audit_live(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.ghosting_radar import GhostingRadarRunner

    return _dispatch_live_task(
        "ghosting_audit_live",
        body,
        lambda: GhostingRadarRunner.audit_listings_live(
            account_id=str(body.get("account_id") or ""),
            max_check=int(body.get("max_check") or 5),
            search_query=str(body.get("search_query") or ""),
            require_live=True,
        ),
    )


def post_ghosting_remediate(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.ghosting_radar import GhostingRadarService
    payload = GhostingRadarService.get_instance().remediate_ghosted_listing(str(body.get("listing_id") or ""))
    return HTTPStatus.OK, payload


def post_recovery_register(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.lead_recovery import LeadRecoveryService
    thread = LeadRecoveryService.get_instance().register_or_update_lead(
        thread_id=str(body.get("thread_id") or ""),
        account_id=str(body.get("account_id") or ""),
        buyer_name=str(body.get("buyer_name") or ""),
        product_title=str(body.get("product_title") or ""),
    )
    payload = {"ok": True, "thread": thread}
    return HTTPStatus.OK, payload


def post_recovery_dispatch_live(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.lead_recovery import LeadRecoveryRunner

    return _dispatch_live_task(
        "recovery_dispatch_live",
        body,
        lambda: LeadRecoveryRunner.dispatch_pending_touches_live(
            account_id=str(body.get("account_id") or ""),
            max_dispatches=int(body.get("max_dispatches") or 5),
            require_live=True,
        ),
    )


def post_recovery_touch_dispatched(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.automation.lead_recovery import LeadRecoveryService
    ok = LeadRecoveryService.get_instance().mark_touch_dispatched(
        thread_id=str(body.get("thread_id") or ""),
        touch_number=int(body.get("touch_number") or 1),
    )
    payload = {"ok": ok}
    return HTTPStatus.OK, payload


def post_telegram_test(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.telegram_bot_service import TelegramBotService
    payload = TelegramBotService.get_instance().test_connection()
    return HTTPStatus.OK, payload


def post_telegram_send_alert(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.telegram_bot_service import TelegramBotService
    ok = TelegramBotService.get_instance().send_lead_alert(
        buyer_name=str(body.get("buyer_name") or "Buyer"),
        listing_title=str(body.get("listing_title") or "Item"),
        buyer_message=str(body.get("buyer_message") or ""),
        thread_id=str(body.get("thread_id") or ""),
    )
    payload = {"ok": ok}
    return HTTPStatus.OK, payload

GET_ROUTES = {
    "/v1/ppc/niches": get_ppc_niches,
    "/v1/ppc/campaigns": get_ppc_campaigns,
    "/v1/ppc/summary": get_ppc_summary,
    "/v1/groups/posts": get_groups_posts,
    "/v1/groups/list": get_groups_list,
    "/v1/hunting/leads": get_hunting_leads,
    "/v1/ghosting/audits": get_ghosting_audits,
    "/v1/ghosting/summary": get_ghosting_summary,
    "/v1/recovery/threads": get_recovery_threads,
    "/v1/telegram/status": get_telegram_status,
}


POST_ROUTES = {
    "/v1/ppc/campaigns": post_ppc_campaigns,
    "/v1/ppc/campaigns/status": post_ppc_campaigns_status,
    "/v1/ppc/campaigns/delete": post_ppc_campaigns_delete,
    "/v1/ppc/generate-ad": post_ppc_generate_ad,
    "/v1/ppc/record-call": post_ppc_record_call,
    "/v1/groups/posts": post_groups_posts,
    "/v1/groups/posts/publish": post_groups_posts_publish,
    "/v1/groups/posts/bump": post_groups_posts_bump,
    "/v1/groups/solve-questions": post_groups_solve_questions,
    "/v1/groups/join": post_groups_join,
    "/v1/hunting/scan": post_hunting_scan,
    "/v1/hunting/leads": post_hunting_leads,
    "/v1/hunting/leads/status": post_hunting_leads_status,
    "/v1/hunting/register-admin": post_hunting_register_admin,
    "/v1/ghosting/audit": post_ghosting_audit,
    "/v1/ghosting/audit-live": post_ghosting_audit_live,
    "/v1/ghosting/remediate": post_ghosting_remediate,
    "/v1/recovery/register": post_recovery_register,
    "/v1/recovery/dispatch-live": post_recovery_dispatch_live,
    "/v1/recovery/touch-dispatched": post_recovery_touch_dispatched,
    "/v1/telegram/test": post_telegram_test,
    "/v1/telegram/send-alert": post_telegram_send_alert,
}
