"""Read-only inventory of the configured Facebook account's Marketplace drafts."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from fbmarketsuite.automation.runner import MarketplaceAutomationRunner
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.storage.account_storage import AccountStorage


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--account", required=True)
    parser.add_argument("--log", type=Path, default=Path("scratch/facebook_drafts_inventory.log"))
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
    target = "https://www.facebook.com/marketplace/you/selling"
    ok, endpoint, message = BrowserProfileService.launch_for_automation(account, target)
    emit(f"LAUNCH ok={ok} message={message}")
    if not ok or not MarketplaceAutomationRunner._wait_for_endpoint(endpoint, timeout=20):
        return 2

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
        page.wait_for_timeout(2500)
        if runner._login_required(page):
            emit("LOGIN_REQUIRED")
            return 3
        opened = runner._open_marketplace_drafts_view(page)
        cards = runner._collect_draft_cards_info(page) if opened else {}
        stable_rounds = 0
        while opened and stable_rounds < 3:
            before = len(cards)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(1800)
            cards.update(runner._collect_draft_cards_info(page))
            stable_rounds = stable_rounds + 1 if len(cards) == before else 0
        emit(f"DRAFT_VIEW opened={opened} count={len(cards)}")
        emit(f"PAGE url={str(page.url).split('?')[0]}")
        body = " ".join(page.locator("body").inner_text(timeout=3000).split())[:1200]
        emit(f"BODY text={body}")
        links = page.locator('a[href*="/marketplace/"]').evaluate_all(
            "els => [...new Set(els.map(e => e.href))].slice(0, 80)"
        )
        for href in links:
            clean = str(href).split("?")[0]
            if any(marker in clean for marker in ("/edit", "/item/", "/you/selling")):
                emit(f"LINK url={clean}")
        for index, card in enumerate(cards.values(), start=1):
            text = " ".join(str(card.get("text", "")).split())[:180]
            emit(f"CARD index={index} id={card.get('draft_id', '')} text={text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
