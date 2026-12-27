"""Inspect one exact persisted Facebook draft without saving or publishing."""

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
    parser.add_argument("--log", type=Path, default=Path("scratch/edit_draft_readonly.log"))
    options = parser.parse_args()
    options.log.parent.mkdir(parents=True, exist_ok=True)
    options.log.write_text("", encoding="utf-8")

    def emit(message: str) -> None:
        with options.log.open("a", encoding="utf-8") as handle:
            handle.write(message.replace("\r", " ").replace("\n", " ") + "\n")

    account = next(
        item for item in AccountStorage.load_accounts()
        if (item.name or item.username) == options.account
    )
    records = sorted(
        (
            rec for rec in WorkspaceStorage.load_facebook_drafts()
            if rec.get("batch_id") == options.batch and rec.get("facebook_draft_id")
        ),
        key=lambda rec: int(rec.get("product_index", 0)),
    )
    if not records:
        emit("NO_RECORDS")
        return 2
    record = records[0]
    target = str(record["facebook_draft_url"])
    ok, endpoint, message = BrowserProfileService.launch_for_automation(account, target)
    emit(f"LAUNCH ok={ok} message={message}")
    if not ok or not MarketplaceAutomationRunner._wait_for_endpoint(endpoint, timeout=20):
        return 3

    runner = MarketplaceAutomationRunner()
    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(endpoint)
        context = browser.contexts[0]
        cookies = runner._cookie_payload(account.cookies_json)
        if cookies:
            context.add_cookies(cookies)
        page = context.pages[-1] if context.pages else context.new_page()
        page.set_default_timeout(8000)
        page.goto(target, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(1800)
        if runner._login_required(page):
            emit("LOGIN_REQUIRED")
            return 4
        identity = runner._verify_phase2_draft_identity(page, record)
        form_ready = runner._wait_for_listing_form(
            page, str((record.get("payload") or {}).get("_listing_kind", "item"))
        )
        emit(f"FORM identity={identity} ready={form_ready} url={str(page.url).split('?')[0]}")
        controls = page.locator('button:visible, a:visible, div[role="button"]:visible').evaluate_all(
            "els => [...new Set(els.map(e => (e.innerText || e.getAttribute('aria-label') || '').trim()).filter(Boolean))].slice(0,80)"
        )
        emit("ACTIONS " + " | ".join(" ".join(str(item).split())[:100] for item in controls))
        locations = page.locator(
            'input[aria-label*="Location" i], input[placeholder*="Location" i], input[aria-label*="City" i]'
        ).evaluate_all(
            "els => els.map(e => ({label:e.getAttribute('aria-label')||e.getAttribute('placeholder')||'', value:e.value||''}))"
        )
        emit("LOCATIONS " + repr(locations))
        alerts = page.locator('[role="alert"]:visible').evaluate_all(
            "els => els.map(e => (e.innerText || '').trim()).filter(Boolean).slice(0,20)"
        )
        emit("ALERTS " + " | ".join(" ".join(str(item).split())[:160] for item in alerts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
