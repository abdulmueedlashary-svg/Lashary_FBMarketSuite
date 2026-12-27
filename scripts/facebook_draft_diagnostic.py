"""Manual, credential-free diagnostic for a developer-owned Facebook profile.

By default this only inspects the create form. Passing --save-draft explicitly
allows one draft save; this script never enters Phase 2 and never publishes.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from fbmarketsuite.automation.registry import AUTOMATIONS
from fbmarketsuite.automation.runner import AutomationRequest, MarketplaceAutomationRunner
from fbmarketsuite.models.marketplace_account import MarketplaceAccount


def emit(event: str, **metadata) -> None:
    print(json.dumps({"event": event, **metadata}, ensure_ascii=False, sort_keys=True))


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inspect or save one Marketplace draft using an already-authorized CDP browser.")
    parser.add_argument("--endpoint", default="http://127.0.0.1:9222", help="Local Chromium CDP endpoint; no credentials are accepted.")
    parser.add_argument("--create-url", default="https://www.facebook.com/marketplace/create/item")
    parser.add_argument("--title", default="Lashary diagnostic draft")
    parser.add_argument("--price", default="1")
    parser.add_argument("--category", default="Miscellaneous")
    parser.add_argument("--condition", default="New")
    parser.add_argument("--image", type=Path)
    parser.add_argument("--save-draft", action="store_true", help="Explicitly save one real draft. Publishing is never enabled.")
    parser.add_argument("--failure-screenshot", type=Path, default=Path("scratch/facebook_draft_diagnostic_failure.png"))
    return parser.parse_args()


def visible_control_names(page) -> list[str]:
    return page.locator('input:visible, textarea:visible, select:visible, [contenteditable="true"]:visible').evaluate_all(
        """elements => elements.slice(0, 30).map(el =>
        el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.name || el.tagName.toLowerCase())"""
    )


def main() -> int:
    args = arguments()
    if args.save_draft and (not args.image or not args.image.is_file()):
        emit("INPUT_ERROR", reason="--save-draft requires one existing --image path")
        return 2

    from playwright.sync_api import sync_playwright

    runner = MarketplaceAutomationRunner()
    page = None
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.connect_over_cdp(args.endpoint)
            if not browser.contexts:
                raise RuntimeError("No browser context is available at the CDP endpoint")
            context = browser.contexts[0]
            page = context.pages[-1] if context.pages else context.new_page()
            page.set_default_timeout(8000)
            page.goto(args.create_url, wait_until="domcontentloaded", timeout=30000)
            emit("FORM_INSPECTION", current_url=page.url, phase=runner._current_phase, controls=visible_control_names(page))
            if not args.save_draft:
                emit("INSPECTION_COMPLETE", reason="No Facebook data changed; pass --save-draft to opt into one draft save")
                return 0

            definition = next(item for item in AUTOMATIONS if item.workflow == "create_listing")
            payload = {
                "title": args.title,
                "price": args.price,
                "category": args.category,
                "condition": args.condition,
                "images": [str(args.image.resolve())],
                "_listing_kind": "item",
                "_listing_index": 0,
            }
            request = AutomationRequest(
                definition=definition,
                account=MarketplaceAccount(id="live-diagnostic", name="Live diagnostic"),
                data_group_name="live-diagnostic",
                data_group={"mode": "products", "products": [payload]},
                settings={"automation_execution_mode": "DRAFTS", "capture_automation_evidence": False},
                target_url_override=args.create_url,
                batch_id="live-diagnostic",
            )
            result = runner._run_two_phase_drafts(page, request, [payload], args.create_url, request.batch_id, "DRAFTS")
            emit("DRAFT_DIAGNOSTIC_COMPLETE", success=result.success, status=result.status, current_url=page.url, phase=runner._current_phase, details=result.details)
            return 0 if result.success else 1
    except Exception as exc:
        args.failure_screenshot.parent.mkdir(parents=True, exist_ok=True)
        screenshot = ""
        try:
            if page is not None:
                page.screenshot(path=str(args.failure_screenshot), full_page=False)
            else:
                raise RuntimeError("No page was connected")
            screenshot = str(args.failure_screenshot.resolve())
        except Exception:
            pass
        emit("DIAGNOSTIC_FAILED", error_type=type(exc).__name__, reason=str(exc)[:300], screenshot=screenshot)
        return 1


if __name__ == "__main__":
    sys.exit(main())
