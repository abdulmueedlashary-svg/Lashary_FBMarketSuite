"""Publish only exact-ID drafts from one already-confirmed persisted batch."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from fbmarketsuite.automation.runner import MarketplaceAutomationRunner
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--account", required=True)
    parser.add_argument("--batch", required=True)
    parser.add_argument("--log", type=Path, default=Path("scratch/facebook_publish_batch.log"))
    options = parser.parse_args()
    options.log.parent.mkdir(parents=True, exist_ok=True)
    options.log.write_text("", encoding="utf-8")

    def emit(message: str) -> None:
        with options.log.open("a", encoding="utf-8") as handle:
            handle.write(message.replace("\r", " ").replace("\n", " ") + "\n")
            handle.flush()

    account = next(
        item for item in AccountStorage.load_accounts()
        if (item.name or item.username) == options.account
    )
    records = sorted(
        (
            rec for rec in WorkspaceStorage.load_facebook_drafts()
            if rec.get("batch_id") == options.batch and rec.get("status") == "DRAFT_SAVED_ID_CAPTURED"
        ),
        key=lambda rec: int(rec.get("product_index", 0)),
    )
    if len(records) != 20:
        emit(f"ABORT eligible={len(records)} required=20")
        return 2
    if len({str(rec.get("facebook_draft_id") or "") for rec in records}) != 20:
        emit("ABORT reason=IDs_are_missing_or_not_unique")
        return 2
    if any(not str((rec.get("payload") or {}).get("location") or "").strip() for rec in records):
        emit("ABORT reason=location_missing")
        return 2

    target = str(records[0]["facebook_draft_url"])
    emit(f"RUN_START batch={options.batch} eligible=20 mode=PUBLISH_EXACT_IDS")
    ok, endpoint, message = BrowserProfileService.launch_for_automation(account, target)
    emit(f"LAUNCH ok={ok} message={message}")
    if not ok or not MarketplaceAutomationRunner._wait_for_endpoint(endpoint, timeout=20):
        emit("RUN_FAILED reason=browser_endpoint_unavailable")
        return 3

    runner = MarketplaceAutomationRunner()
    published = 0
    failed = 0
    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(endpoint, slow_mo=150)
        context = browser.contexts[0]
        cookies = runner._cookie_payload(account.cookies_json)
        if cookies:
            context.add_cookies(cookies)
        page = context.pages[-1] if context.pages else context.new_page()
        page.set_default_timeout(8000)
        runner._current_phase = runner.PHASE2

        for record_position, record in enumerate(records):
            item = int(record.get("product_index", 0)) + 1
            location = str((record.get("payload") or {}).get("location") or "")
            expected_id = str(record.get("facebook_draft_id") or "")
            draft_url = str(record.get("facebook_draft_url") or "")
            emit(f"STATUS publishing={item}/20 location={location}")
            WorkspaceStorage.update_facebook_draft_status(record["id"], "PHASE2_PENDING")
            try:
                page.goto(draft_url, wait_until="domcontentloaded", timeout=30000)
                runner._dismiss_safe_overlays(page)
                if runner._login_required(page):
                    raise RuntimeError("FACEBOOK_LOGIN_REQUIRED")
                if not runner._verify_phase2_draft_identity(page, record):
                    raise RuntimeError("DRAFT_MISMATCH")

                kind = str((record.get("payload") or {}).get("_listing_kind", "item")).casefold()
                if not runner._wait_for_listing_form(page, kind):
                    if not runner._is_resume_interstitial(page):
                        raise RuntimeError("EDIT_FORM_NOT_READY")
                    resume = runner._wait_for_button(
                        page, ("^Continue draft$", "^Continue editing$", "^Resume draft$"), timeout_seconds=3.0
                    )
                    if not resume:
                        raise RuntimeError("RESUME_CONTROL_NOT_FOUND")
                    resume.click()
                    page.wait_for_timeout(500)
                    if not runner._verify_phase2_draft_identity(page, record):
                        raise RuntimeError("DRAFT_MISMATCH_AFTER_RESUME")
                    if not runner._wait_for_listing_form(page, kind):
                        raise RuntimeError("EDIT_FORM_NOT_READY_AFTER_RESUME")

                if not runner._apply_saved_draft_location_phase2(page, record.get("payload") or {}):
                    raise RuntimeError("LOCATION_FAILED")
                before_publish_url = str(page.url)
                if not runner._publish_saved_draft_phase2(page):
                    raise RuntimeError("PUBLISH_CONTROL_FAILED")
                if not runner._wait_for_publish_confirmation(page, expected_id, before_publish_url):
                    raise RuntimeError("PUBLISH_CONFIRMATION_FAILED")

                WorkspaceStorage.update_facebook_draft_status(
                    record["id"], "PUBLISHED", message="Publication confirmed"
                )
                published += 1
                emit(f"STATUS published={item}/20")
            except Exception as exc:
                reason = str(exc)[:160]
                if reason.startswith("DRAFT_MISMATCH"):
                    status = "DRAFT_MISMATCH"
                elif reason.startswith("LOCATION_FAILED"):
                    status = "LOCATION_FAILED"
                else:
                    status = "PUBLISH_FAILED"
                WorkspaceStorage.update_facebook_draft_status(record["id"], status, message=reason)
                failed += 1
                emit(f"STATUS failed={item}/20 reason={reason}")
                restriction = runner._account_restriction(page)
                if restriction and restriction.status == "rate_limited":
                    WorkspaceStorage.update_facebook_draft_status(
                        record["id"], "RATE_LIMITED", message=restriction.message
                    )
                    emit(
                        "CIRCUIT_BREAKER reason=facebook_rate_limited "
                        f"not_attempted={len(records) - record_position - 1}"
                    )
                    break

        runner._current_phase = runner.PHASE_IDLE

    emit(f"RUN_COMPLETE published={published} failed={failed}")
    return 0 if published == 20 else 1


if __name__ == "__main__":
    sys.exit(main())
