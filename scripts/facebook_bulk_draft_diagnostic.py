"""Create a bounded batch of drafts only; this script has no publish path."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import sync_playwright

from fbmarketsuite.automation.registry import AUTOMATIONS
from fbmarketsuite.automation.runner import AutomationRequest, MarketplaceAutomationRunner
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage


def args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create exact-ID Facebook drafts without publishing.")
    parser.add_argument("--account", required=True)
    parser.add_argument("--locations-file", type=Path, required=True)
    parser.add_argument("--group", default="Default")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--log", type=Path, default=Path("scratch/facebook_bulk_draft.log"))
    return parser.parse_args()


def main() -> int:
    options = args()
    options.log.parent.mkdir(parents=True, exist_ok=True)

    def emit(message: str) -> None:
        with options.log.open("a", encoding="utf-8") as handle:
            handle.write(message.replace("\r", " ").replace("\n", " ") + "\n")
            handle.flush()

    options.log.write_text("", encoding="utf-8")
    try:
        locations = [line.strip() for line in options.locations_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        locations = locations[: max(1, options.limit)]
        accounts = AccountStorage.load_accounts()
        account = next(item for item in accounts if (item.name or item.username) == options.account)
        base = dict(AutomationWorkspaceStorage.get_group(options.group)["products"][0])
        images = [str(Path(path).resolve()) for path in base.get("images", []) if Path(path).is_file()]
        if not images or len(images) != len(base.get("images", [])):
            raise RuntimeError("Configured product images are unavailable")

        payloads = []
        for index, location in enumerate(locations):
            payload = dict(base)
            payload.update({
                "_listing_kind": "item",
                "_listing_index": index,
                "location": location,
                "locations": [location],
                "images": images,
            })
            payloads.append(payload)

        definition = next(item for item in AUTOMATIONS if item.workflow == "create_listing")
        batch_id = "live20-" + uuid4().hex
        request = AutomationRequest(
            definition=definition,
            account=account,
            data_group_name=options.group,
            data_group={"mode": "products", "products": payloads},
            settings={"automation_execution_mode": "DRAFTS", "capture_automation_evidence": True},
            target_url_override="https://www.facebook.com/marketplace/create/item",
            batch_id=batch_id,
            status_callback=lambda status: emit("STATUS " + status),
        )
        emit(f"RUN_START batch={batch_id} products={len(payloads)} mode=DRAFTS_ONLY")
        ok, endpoint, message = BrowserProfileService.launch_for_automation(account, request.target_url_override)
        emit(f"LAUNCH ok={ok} message={message}")
        if not ok or not MarketplaceAutomationRunner._wait_for_endpoint(endpoint, timeout=20):
            raise RuntimeError("Browser automation endpoint unavailable")

        runner = MarketplaceAutomationRunner()
        with sync_playwright() as playwright:
            browser = playwright.chromium.connect_over_cdp(endpoint, slow_mo=150)
            context = browser.contexts[0]
            cookies = runner._cookie_payload(account.cookies_json)
            if cookies:
                context.add_cookies(cookies)
            page = context.pages[-1] if context.pages else context.new_page()
            page.set_default_timeout(8000)
            page.goto(request.target_url_override, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2200)
            if runner._login_required(page):
                raise RuntimeError("Facebook login required")
            if not runner._wait_for_listing_form(page, "item"):
                raise RuntimeError("Marketplace item form unavailable at " + str(page.url).split("?")[0])
            emit("PREFLIGHT form_ready=True")
            result = runner._run_two_phase_drafts(
                page, request, payloads, request.target_url_override, batch_id, "DRAFTS"
            )
            records = result.details.get("draft_records", [])
            states = Counter(record.get("status", "") for record in records)
            emit(
                "RUN_COMPLETE "
                f"success={result.success} captured={states['DRAFT_SAVED_ID_CAPTURED']} "
                f"unresolved={states['DRAFT_SAVED_ID_UNRESOLVED']} failed={states['DRAFT_SAVE_FAILED']} "
                f"active_captures={runner._active_capture_count}"
            )
            for record in sorted(records, key=lambda item: item.get("product_index", 0)):
                emit(
                    f"DRAFT index={record.get('product_index', 0) + 1} "
                    f"state={record.get('status', '')} id={record.get('facebook_draft_id', '')}"
                )
            return 0 if result.success else 1
    except Exception as exc:
        emit(f"RUN_FAILED type={type(exc).__name__} reason={str(exc)[:300]}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
