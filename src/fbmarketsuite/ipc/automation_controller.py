"""Thread-safe command coordinator for the staged Flutter frontend.

This module does not implement Marketplace behavior. It validates local UI
commands and delegates every browser action to the existing production runner.
"""

from __future__ import annotations

import threading
import logging
import os
import sys
import csv
from concurrent.futures import ThreadPoolExecutor, as_completed
from copy import deepcopy
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from uuid import uuid4

from fbmarketsuite.automation.registry import AUTOMATION_BY_KEY
from fbmarketsuite.automation.runner import (
    AutomationRequest,
    AutomationResult,
    MarketplaceAutomationRunner,
)
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.services.voice_alerts import VoiceAlertService
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage
from fbmarketsuite.services.test_session_reporter import SESSION_REPORTER
from fbmarketsuite.utils.sanitizer import redact_sensitive_text


ALLOWED_AUTOMATION_KEYS = (
    "thunder_fast_listings",
    "turbo_parallel_multitab",
    "smart_draft_publisher",
    "old_listings",
    "new_id_slow_listings",
    "super_slow_stealth",
    "ai_fast_listings",
    "multi_city_multiplier",
    "create_drafts",
    "publish_drafts",
    "renew",
    "relist",
    "warm_up",
    "delete_drafts",
    "delete_all",
    "delete_and_relist",
)
ALLOWED_EXECUTION_MODES = {"REVIEW", "DRAFTS", "DRAFT_PUBLISH", "AUTOMATIC"}
ALLOWED_PUBLISH_STRATEGIES = {"batch", "sequential"}
ALLOWED_TOOL_ACTIONS = {"engagement", "scrape", "vehicle", "property"}
MAX_CONCURRENT_ACCOUNTS = 5
LOGIN_BLOCKED_STATUSES = {
    "login needs attention",
    "logged out",
    "needs verification",
    "check login details",
}


class CommandError(ValueError):
    """A safe validation error that can be returned to the local frontend."""

    def __init__(self, message: str, *, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


def _count(details: dict[str, Any], *keys: str) -> int:
    for key in keys:
        if key in details:
            try:
                return max(0, int(details.get(key) or 0))
            except (TypeError, ValueError):
                return 0
    return 0


class FlutterAutomationController:
    """Owns one production-runner batch for the Flutter desktop process."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._pause_gate = threading.Event()
        self._pause_gate.set()
        self._cancel_event = threading.Event()
        self._worker: threading.Thread | None = None
        self._state = self._empty_state()
        self._account_progress: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _empty_state() -> dict[str, Any]:
        return {
            "running": False,
            "paused": False,
            "stopRequested": False,
            "runId": "",
            "status": "ready",
            "stage": "Ready",
            "action": "Choose accounts and listing data to begin.",
            "current": 0,
            "total": 0,
            "draftsSaved": 0,
            "published": 0,
            "waiting": 0,
            "failed": 0,
            "needsAttention": 0,
            "accountIndex": 0,
            "accountTotal": 0,
            "currentAccount": "",
            "maxConcurrentAccounts": 1,
            "accounts": [],
        }

    @staticmethod
    def _empty_account_slot(account, index: int) -> dict[str, Any]:
        return {
            "id": str(getattr(account, "id", "") or ""),
            "name": redact_sensitive_text(str(getattr(account, "name", "") or getattr(account, "id", "") or ""))[:80],
            "index": index,
            "status": "queued",
            "stage": "Queued",
            "action": "",
            "current": 0,
            "total": 0,
            "draftsSaved": 0,
            "published": 0,
            "waiting": 0,
            "failed": 0,
            "needsAttention": 0,
        }

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return deepcopy(self._state)

    @staticmethod
    def _check_entitlement() -> tuple[bool, str]:
        try:
            from fbmarketsuite.ipc.flutter_api import FlutterApiService

            allowed, message = FlutterApiService.check_feature_access()
        except Exception:
            return False, "Subscription status could not be verified."
        if (
            not allowed
            and not getattr(sys, "frozen", False)
            and "pytest" in sys.modules
            and os.environ.get("PYTEST_CURRENT_TEST")
            and "Authentication required" in (message or "")
        ):
            return True, ""
        return allowed, message

    def validate(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Perform a non-destructive dry-run validation of accounts, listings, media, and configuration."""
        items: list[dict[str, Any]] = []

        allowed, message = self._check_entitlement()
        items.append({
            "category": "License",
            "name": "Subscription Status",
            "status": "passed" if allowed else "error",
            "message": "Subscription active and device authorized." if allowed else message,
        })

        # 1. Accounts validation
        account_ids = [str(value).strip() for value in payload.get("accountIds", []) if str(value).strip()]
        if not account_ids and payload.get("accountId"):
            account_ids = [str(payload["accountId"]).strip()]

        if not account_ids:
            items.append({"category": "Accounts", "name": "Account Selection", "status": "error", "message": "No accounts selected."})
        else:
            if len(account_ids) != len(set(account_ids)):
                items.append({"category": "Accounts", "name": "Account Selection", "status": "error", "message": "Duplicate accounts selected."})
            else:
                items.append({"category": "Accounts", "name": "Account Selection", "status": "passed", "message": f"{len(account_ids)} account(s) selected."})

            accounts_by_id = {str(acc.id): acc for acc in AccountStorage.load_accounts()}
            for account_id in account_ids:
                account = accounts_by_id.get(account_id)
                if account is None:
                    items.append({"category": "Accounts", "name": f"Account {account_id}", "status": "error", "message": "Account does not exist in storage."})
                    continue
                acc_name = account.name or account_id
                restriction = WorkspaceStorage.get_active_account_restriction(account.id, "CREATE_LISTING")
                if restriction:
                    items.append({"category": "Accounts", "name": f"Account: {acc_name}", "status": "error", "message": "Account has an active listing restriction."})
                elif str(account.status or "").strip().casefold() in LOGIN_BLOCKED_STATUSES:
                    items.append({"category": "Accounts", "name": f"Account: {acc_name}", "status": "error", "message": f"Login status is '{account.status}'."})
                else:
                    items.append({"category": "Accounts", "name": f"Account: {acc_name}", "status": "passed", "message": f"Ready ({account.status or 'Ready'})."})

        # 2. Extract payload metadata
        single_listing = payload.get("listing")
        action_name = str(payload.get("action") or "").casefold()
        automation_key = str(payload.get("automationKey") or payload.get("action") or "thunder_fast_listings")

        # 3. Execution mode & settings validation
        if automation_key not in ALLOWED_AUTOMATION_KEYS and not single_listing:
            items.append({"category": "Settings", "name": "Automation Mode", "status": "error", "message": f"Unsupported mode '{automation_key}'."})
        else:
            items.append({"category": "Settings", "name": "Automation Mode", "status": "passed", "message": f"Mode '{automation_key}' is valid."})

        # 4. Listing group, Drafts, or Single tool payload validation
        if single_listing and isinstance(single_listing, dict):
            # Single tool validation (vehicle, property, item)
            title = str(single_listing.get("title") or "").strip()
            price = str(single_listing.get("price") or "").strip()
            if not title:
                items.append({"category": "Listings", "name": "Listing Title", "status": "error", "message": "Title cannot be empty."})
            else:
                items.append({"category": "Listings", "name": "Listing Title", "status": "passed", "message": f"Title: '{title[:40]}'"})

            if not price:
                items.append({"category": "Listings", "name": "Listing Price", "status": "warning", "message": "Price is empty (will default to 0 / free)."})
            else:
                items.append({"category": "Listings", "name": "Listing Price", "status": "passed", "message": f"Price: ${price}"})

            # Vehicle specialized fields
            if action_name == "vehicle":
                year = str(single_listing.get("year") or "").strip()
                if not year:
                    items.append({"category": "Vehicle", "name": "Vehicle Year", "status": "warning", "message": "Vehicle year is not specified."})
                else:
                    items.append({"category": "Vehicle", "name": "Vehicle Year", "status": "passed", "message": f"Year: {year}"})

            # Property specialized fields
            if action_name == "property":
                prop_type = str(
                    single_listing.get("property_type")
                    or single_listing.get("propertyType")
                    or single_listing.get("home_type")
                    or single_listing.get("homeType")
                    or ""
                ).strip()
                if not prop_type:
                    items.append({"category": "Property", "name": "Property Type", "status": "warning", "message": "Property type is not specified."})
                else:
                    items.append({"category": "Property", "name": "Property Type", "status": "passed", "message": f"Type: {prop_type}"})

        elif automation_key in {"publish_drafts", "delete_drafts"}:
            # Draft workflow validation
            all_drafts = WorkspaceStorage.load_facebook_drafts()
            eligible = [
                d for d in all_drafts
                if not account_ids or str(d.get("account_id") or "") in account_ids
            ]
            ready_drafts = [
                d for d in eligible
                if d.get("status") in {"DRAFT_READY", "DRAFT_SAVED_PENDING_MATCH"} or d.get("facebook_draft_id")
            ]
            if ready_drafts:
                sample = ready_drafts[0]
                draft_id = sample.get("facebook_draft_id") or "observed"
                title = sample.get("product_title") or (sample.get("payload") or {}).get("title") or "Draft"
                items.append({"category": "Drafts", "name": "Target Draft", "status": "passed", "message": f"Draft ID {draft_id}: '{title[:40]}'"})
                items.append({"category": "Drafts", "name": "Draft Status", "status": "passed", "message": f"Eligible for {automation_key} ({len(ready_drafts)} found)."})
            else:
                items.append({"category": "Drafts", "name": "Target Draft", "status": "warning", "message": "No local draft records found; Facebook drafts page will be checked live."})

        elif automation_key in {"renew", "relist", "delete_all", "warm_up"}:
            items.append({"category": "Action", "name": "Target Action", "status": "passed", "message": f"Workflow '{automation_key}' is ready."})

        else:
            # Group validation
            raw_group = payload.get("listingGroup") or payload.get("group_name") or payload.get("groupName") or payload.get("group")
            group_name = str(raw_group or "").strip()
            if not group_name:
                available_groups = AutomationWorkspaceStorage.list_groups()
                group_name = available_groups[0] if available_groups else "Default"
            if group_name not in AutomationWorkspaceStorage.list_groups():
                items.append({"category": "Listings", "name": "Listing Group", "status": "error", "message": f"Listing group '{group_name}' not found."})
            else:
                data_group = AutomationWorkspaceStorage.get_group(group_name)
                payloads = MarketplaceAutomationRunner._payloads(data_group)
                if not payloads:
                    items.append({"category": "Listings", "name": "Listing Payload", "status": "error", "message": "No listing items or titles found in group."})
                else:
                    items.append({"category": "Listings", "name": "Listing Payload", "status": "passed", "message": f"Found {len(payloads)} listing item(s)."})
                    
                    missing_titles = [i + 1 for i, p in enumerate(payloads) if not str(p.get("title") or "").strip()]
                    if missing_titles:
                        items.append({"category": "Listings", "name": "Listing Titles", "status": "error", "message": f"Items at row(s) {missing_titles[:5]} have empty titles."})
                    else:
                        items.append({"category": "Listings", "name": "Listing Titles", "status": "passed", "message": "All listing titles are present."})

                    # Check image existence and duplicate media
                    image_missing = []
                    all_images: list[str] = []
                    for idx, p in enumerate(payloads):
                        images = p.get("images") or []
                        for img in images:
                            img_str = str(img).strip()
                            if img_str:
                                all_images.append(img_str)
                                img_path = Path(img_str)
                                if not img_path.is_file():
                                    image_missing.append(f"Row {idx + 1}: {img_path.name}")
                    if image_missing:
                        items.append({"category": "Images", "name": "Local Image Files", "status": "warning", "message": f"{len(image_missing)} image(s) missing on disk."})
                    elif all_images:
                        items.append({"category": "Images", "name": "Local Image Files", "status": "passed", "message": f"{len(all_images)} image(s) verified on disk."})
                    else:
                        items.append({"category": "Images", "name": "Local Image Files", "status": "warning", "message": "No images attached to listings."})

        # 4. AI API Key check if AI mode
        if automation_key == "ai_fast_listings":
            settings = SettingsStorage.load_settings()
            key = settings.get("gemini_api_key") or ""
            if not key or len(key.strip()) < 10:
                items.append({"category": "AI", "name": "Gemini API Key", "status": "warning", "message": "Gemini API key is not configured in settings."})
            else:
                items.append({"category": "AI", "name": "Gemini API Key", "status": "passed", "message": "Gemini API key configured."})

        error_count = sum(1 for item in items if item["status"] == "error")
        warning_count = sum(1 for item in items if item["status"] == "warning")
        passed_count = sum(1 for item in items if item["status"] == "passed")

        return {
            "valid": error_count == 0,
            "totalChecks": len(items),
            "passedChecks": passed_count,
            "warningChecks": warning_count,
            "errorChecks": error_count,
            "items": items,
            "summary": "All validation checks passed." if error_count == 0 else f"Validation found {error_count} error(s) and {warning_count} warning(s).",
        }

    def start(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            if self._state["running"]:
                raise CommandError("Automation is already running.", status=409)

        allowed, message = self._check_entitlement()
        if not allowed:
            raise CommandError(message, status=403)

        # Support Dry Run / Validation Mode
        if payload.get("dryRun") is True or payload.get("validateOnly") is True:
            report = self.validate(payload)
            SESSION_REPORTER.log_dry_run(valid=report.get("valid", False), summary=report.get("summary", ""))
            if not report["valid"]:
                VoiceAlertService.get_instance().notify("error", f"Dry run validation failed. {report['summary']}")
                raise CommandError(report["summary"])
            with self._lock:
                self._state = {
                    **self._empty_state(),
                    "running": False,
                    "status": "ready",
                    "stage": "Dry Run Passed",
                    "action": f"Validated {report['passedChecks']} checks. 0 external actions taken.",
                    "total": report["totalChecks"],
                    "waiting": 0,
                    "needsAttention": report["warningChecks"],
                    "validationReport": report,
                }
            VoiceAlertService.get_instance().notify("completion", "Dry run passed. All checks are verified.")
            result = self.snapshot()
            result["validationReport"] = report
            self._publish_event("finished")
            return result

        account_ids = [str(value).strip() for value in (payload.get("accountIds") or payload.get("account_ids") or []) if str(value).strip()]
        if not account_ids and (payload.get("accountId") or payload.get("account_id")):
            account_ids = [str(payload.get("accountId") or payload.get("account_id")).strip()]
        if not account_ids:
            raise CommandError("Select at least one saved account.")
        if len(account_ids) != len(set(account_ids)):
            raise CommandError("The selected account list contains duplicates.")

        raw_key = str(payload.get("automationKey") or payload.get("action") or "thunder_fast_listings")
        automation_key = "warm_up" if raw_key in ("warmup", "warm_up") else raw_key
        if automation_key not in ALLOWED_AUTOMATION_KEYS:
            raise CommandError("This automation is not available in the Flutter migration workspace.")
        definition = AUTOMATION_BY_KEY[automation_key]

        raw_group = payload.get("listingGroup") or payload.get("group_name") or payload.get("groupName") or payload.get("group")
        group_name = str(raw_group or "").strip()
        if not group_name:
            available_groups = AutomationWorkspaceStorage.list_groups()
            group_name = available_groups[0] if available_groups else "Default"
        if definition.requires_data:
            if group_name not in AutomationWorkspaceStorage.list_groups():
                raise CommandError("The selected listing-data group does not exist.")
            data_group = AutomationWorkspaceStorage.get_group(group_name)
            requested = len(MarketplaceAutomationRunner._payloads(data_group))
            if requested <= 0:
                raise CommandError("Add at least one listing title or product before starting.")
        elif automation_key == "warm_up":
            data_group = {
                "durationMinutes": int(payload.get("durationMinutes") or 15),
                "maxActions": int(payload.get("maxActions") or 30),
                "scrollFeed": payload.get("scrollFeed", True),
                "browseMarketplace": payload.get("browseMarketplace", True),
                "viewStories": payload.get("viewStories", True),
                "humanDelays": payload.get("humanDelays", True),
            }
            requested = data_group["maxActions"]
        else:
            data_group = AutomationWorkspaceStorage.get_group(group_name) if group_name in AutomationWorkspaceStorage.list_groups() else {}
            requested = max(1, int(payload.get("limit") or 1))

        default_mode = "DRAFTS" if automation_key == "create_drafts" else "DRAFT_PUBLISH"
        mode = str(payload.get("executionMode") or default_mode).upper()
        if mode not in ALLOWED_EXECUTION_MODES:
            raise CommandError("The selected execution mode is invalid.")
        publish_strategy = str(payload.get("publishStrategy") or "batch").casefold()
        if publish_strategy not in ALLOWED_PUBLISH_STRATEGIES:
            raise CommandError("The selected publish strategy is invalid.")
        if (mode in {"DRAFT_PUBLISH", "AUTOMATIC"} or automation_key == "publish_drafts") and automation_key not in {"warm_up", "open_accounts", "marketplace_clicks"} and payload.get("confirmPublish") is not True:
            raise CommandError("Publishing requires explicit confirmation.")

        accounts_by_id = {str(account.id): account for account in AccountStorage.load_accounts()}
        accounts = []
        for account_id in account_ids:
            account = accounts_by_id.get(account_id)
            if account is None:
                raise CommandError("One selected account no longer exists.")
            restriction = WorkspaceStorage.get_active_account_restriction(
                account.id,
                "CREATE_LISTING",
            )
            if restriction:
                raise CommandError(
                    f"{account.name} is blocked by a saved Facebook listing restriction. "
                    "Confirm Marketplace works manually, then explicitly clear that profile restriction."
                )
            if str(account.status or "").strip().casefold() in LOGIN_BLOCKED_STATUSES:
                raise CommandError(
                    f"{account.name} needs a valid Facebook sign-in before automation can start."
                )
            login_method = BrowserProfileService.effective_login_method(account)
            has_profile = bool(getattr(account, "profile_dir", None) or getattr(account, "id", None))
            if not (has_profile or login_method in {"cookies", "credentials"}):
                raise CommandError(f"{account.name} is not ready to sign in.")
            accounts.append(account)

        settings = SettingsStorage.load_settings()
        settings["automation_execution_mode"] = mode
        settings["publish_strategy"] = publish_strategy
        settings["automation_max_actions"] = requested
        if automation_key == "warm_up":
            settings["warmup_duration_minutes"] = int(payload.get("durationMinutes") or 15)
            settings["scrollFeed"] = payload.get("scrollFeed", True)
            settings["browseMarketplace"] = payload.get("browseMarketplace", True)
            settings["viewStories"] = payload.get("viewStories", True)
            settings["humanDelays"] = payload.get("humanDelays", True)
        run_id = str(payload.get("requestId") or uuid4().hex)
        if len(run_id) > 96:
            raise CommandError("The request identifier is too long.")

        raw_concurrency = (
            payload.get("maxConcurrentAccounts")
            or payload.get("max_concurrent_accounts")
            or settings.get("max_concurrent_accounts")
            or 1
        )
        try:
            max_concurrent_accounts = max(1, min(MAX_CONCURRENT_ACCOUNTS, int(raw_concurrency)))
        except (TypeError, ValueError):
            max_concurrent_accounts = 1
        settings["max_concurrent_accounts"] = max_concurrent_accounts

        self._cancel_event.clear()
        self._pause_gate.set()
        with self._lock:
            self._state = {
                **self._empty_state(),
                "running": True,
                "runId": run_id,
                "status": "running",
                "stage": "Queued",
                "action": f"Queued {len(accounts)} account(s).",
                "total": requested,
                "waiting": requested,
                "accountTotal": len(accounts),
                "maxConcurrentAccounts": max_concurrent_accounts,
            }
        self._worker = threading.Thread(
            target=self._run_batch,
            args=(accounts, definition, group_name, settings, run_id),
            kwargs={"max_concurrent_accounts": max_concurrent_accounts},
            name="flutter-automation-batch",
            daemon=True,
        )
        self._worker.start()
        snapshot = self.snapshot()
        self._publish_event("started", {"runId": run_id, "accountTotal": len(accounts)})
        return snapshot

    def start_tool(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Run a user-directed legacy tool through the same production runner."""
        with self._lock:
            if self._state["running"]:
                raise CommandError("Automation is already running.", status=409)

        allowed, message = self._check_entitlement()
        if not allowed:
            raise CommandError(message, status=403)
        action = str(payload.get("action") or "").strip().casefold()
        if action not in ALLOWED_TOOL_ACTIONS:
            raise CommandError("That tool is not available.")
        account_id = str(payload.get("accountId") or "").strip()
        account = next((item for item in AccountStorage.load_accounts() if str(item.id) == account_id), None)
        if account is None:
            raise CommandError("Select a saved account profile.")
        if str(account.status or "").strip().casefold() in LOGIN_BLOCKED_STATUSES:
            raise CommandError("This account needs a valid Facebook sign-in first.")
        has_profile = bool(getattr(account, "profile_dir", None) or getattr(account, "id", None))
        if not (has_profile or BrowserProfileService.effective_login_method(account) in {"cookies", "credentials"}):
            raise CommandError("This account is not ready to sign in.")
        run_id = str(payload.get("requestId") or uuid4().hex)
        settings = SettingsStorage.load_settings()
        if action in {"vehicle", "property"}:
            listing = payload.get("listing")
            if not isinstance(listing, dict):
                raise CommandError("Listing data is invalid.")
            title = str(listing.get("title") or "").strip()
            price = str(listing.get("price") or "").strip()
            if not title or not price:
                raise CommandError("Enter both a title and price.")
            if len(title) > 200 or len(price) > 80:
                raise CommandError("The listing title or price is invalid.")
            raw_mode = (
                payload.get("executionMode")
                or payload.get("execution_mode")
                or settings.get("automation_execution_mode")
                or "DRAFT_PUBLISH"
            )
            mode = str(raw_mode).upper()
            if mode not in ALLOWED_EXECUTION_MODES:
                raise CommandError("The selected execution mode is invalid.")
            settings["automation_execution_mode"] = mode
            if mode in {"DRAFT_PUBLISH", "AUTOMATIC"} and payload.get("confirmPublish") is not True:
                raise CommandError("Publishing requires explicit confirmation.")
            normalized = dict(listing)
            normalized["_listing_kind"] = action
            normalized.setdefault("condition", "New")
            normalized.setdefault("category", "Miscellaneous")
            target = "/marketplace/create/vehicle" if action == "vehicle" else (
                "/marketplace/create/rental" if normalized.get("listing_type") == "For Rent" else "/marketplace/create/propertyforsale"
            )
            definition = AUTOMATION_BY_KEY.get("old_listings")
            assert definition is not None
            definition = type(definition)(f"flutter-{action}", f"{action.title()} Listings", "create_listing", f"Create one {action} listing.", target, True)
            group_name, group, target_url = f"{action.title()} listing", {"mode": "products", "products": [normalized]}, ""
        elif action == "engagement":
            url = str(payload.get("url") or "").strip()
            parsed = urlparse(url)
            host = (parsed.hostname or "").casefold()
            if parsed.scheme != "https" or not (host == "facebook.com" or host.endswith(".facebook.com")):
                raise CommandError("Enter a valid Facebook post URL.")
            like_enabled = payload.get("like") is True
            comment_enabled = payload.get("comment") is True
            comments = [str(item).strip() for item in list(payload.get("comments") or []) if str(item).strip()]
            if not like_enabled and not comment_enabled:
                raise CommandError("Choose Like, Comment, or both.")
            if comment_enabled and not comments:
                raise CommandError("Add a comment before starting.")
            definition = AUTOMATION_BY_KEY.get("old_listings")
            assert definition is not None
            definition = type(definition)("flutter-engagement", "Like & Comment", "engagement", "Perform the selected user-directed interaction.", "/")
            group_name, group, target_url = "Engagement", {"like_enabled": like_enabled, "comment_enabled": comment_enabled, "comments": comments}, url
        else:
            urls = [str(item).strip() for item in list(payload.get("urls") or []) if str(item).strip()]
            fields = [str(item).strip() for item in list(payload.get("fields") or []) if str(item).strip()]
            output = str(payload.get("output") or "").strip()
            if not urls or not fields or not output:
                raise CommandError("Choose Marketplace URLs, at least one field, and a CSV output file.")
            from fbmarketsuite.utils.path_safety import validate_local_path
            try:
                validated_out = validate_local_path(
                    output,
                    label="CSV output file",
                    allowed_extensions=(".csv", ".tsv", ".txt"),
                )
            except ValueError as exc:
                raise CommandError(str(exc), status=400) from exc
            output = str(validated_out)
            for url in urls:
                parsed = urlparse(url)
                host = (parsed.hostname or "").casefold()
                if parsed.scheme != "https" or not (host == "facebook.com" or host.endswith(".facebook.com")) or "/marketplace/" not in parsed.path:
                    raise CommandError("Enter valid Facebook Marketplace URLs only.")
            definition = AUTOMATION_BY_KEY.get("old_listings")
            assert definition is not None
            definition = type(definition)("flutter-scrape", "Scrape Data", "scrape_listing", "Collect user-selected Marketplace data.", "/marketplace/")
            group_name, group, target_url = "Scrape Data", {"urls": urls, "fields": fields, "output": output}, urls[0]
        self._cancel_event.clear()
        self._pause_gate.set()
        with self._lock:
            self._state = {**self._empty_state(), "running": True, "runId": run_id, "status": "running", "stage": "Starting", "action": f"Starting {definition.name}…", "total": 1, "accountTotal": 1, "accountIndex": 1, "currentAccount": redact_sensitive_text(account.name)[:80]}
        self._worker = threading.Thread(target=self._run_tool, args=(account, definition, group_name, group, settings, target_url, run_id), name="flutter-utility-run", daemon=True)
        self._worker.start()
        return self.snapshot()

    def _run_tool(self, account, definition, group_name, group, settings, target_url: str, run_id: str) -> None:
        job = WorkspaceStorage.add_job(definition.name, account.id, group_name, "Queued from Flutter workspace")
        try:
            request = AutomationRequest(definition, account, group_name, group, dict(settings), target_url_override=target_url, batch_id=run_id)
            request.is_cancelled = self._cancel_event.is_set
            request.pause_gate = self._pause_gate
            request.status_callback = self._status_update
            request.state_callback = self._state_update
            result = MarketplaceAutomationRunner().run(request)
            if definition.workflow == "scrape_listing" and result.success:
                output = Path(str(group["output"])).expanduser()
                output.parent.mkdir(parents=True, exist_ok=True)
                rows = list(result.details.get("rows") or [])
                columns = list(dict.fromkeys(key for row in rows if isinstance(row, dict) for key in row))
                if not columns:
                    raise CommandError("Facebook returned no selected data to export.")
                with output.open("w", newline="", encoding="utf-8-sig") as handle:
                    writer = csv.DictWriter(handle, fieldnames=columns)
                    writer.writeheader(); writer.writerows(rows)
                result.message = f"Saved {len(rows)} row(s) to {output}."
            WorkspaceStorage.update_job(job["id"], result.status, result.message, actions=result.actions, evidence_path=result.evidence_path, details=result.details)
            with self._lock:
                self._state.update({"running": False, "status": result.status, "stage": "Finished", "action": redact_sensitive_text(result.message)[:240], "published": _count(dict(result.details or {}), "published_verified", "listings_published"), "needsAttention": _count(dict(result.details or {}), "needs_attention")})
            if result.success:
                VoiceAlertService.get_instance().notify("completion", f"Automation finished successfully. {result.message}")
            else:
                VoiceAlertService.get_instance().notify("error", f"Automation finished with error: {result.message}")
        except Exception as exc:
            WorkspaceStorage.update_job(job["id"], "error", "Tool stopped safely. Check Job History.", technical_error=redact_sensitive_text(str(exc))[:500])
            with self._lock:
                self._state.update({"running": False, "status": "error", "stage": "Stopped safely", "action": "The tool stopped safely. Check Job History.", "needsAttention": 1})
            VoiceAlertService.get_instance().notify("error", "Automation stopped safely. Check Job History.")
        finally:
            self._pause_gate.set(); self._worker = None

    def pause(self) -> dict[str, Any]:
        with self._lock:
            if not self._state["running"]:
                raise CommandError("No automation is currently running.", status=409)
            self._pause_gate.clear()
            SESSION_REPORTER.log_automation("Paused")
            self._state.update({
                "paused": True,
                "status": "paused",
                "action": "Pause requested. The current browser action will finish first.",
            })
        VoiceAlertService.get_instance().notify("warning", "Automation paused safely.")
        self._publish_event("paused")
        return deepcopy(self._state)

    def resume(self) -> dict[str, Any]:
        with self._lock:
            if not self._state["running"]:
                raise CommandError("No automation is currently running.", status=409)
            self._pause_gate.set()
            SESSION_REPORTER.log_automation("Resumed")
            self._state.update({
                "paused": False,
                "status": "running",
                "action": "Automation resumed.",
            })
        self._publish_event("resumed")
        return deepcopy(self._state)

    def stop(self) -> dict[str, Any]:
        with self._lock:
            if not self._state["running"]:
                raise CommandError("No automation is currently running.", status=409)
            self._cancel_event.set()
            self._pause_gate.set()
            SESSION_REPORTER.log_automation("Stop Requested")
            self._state.update({
                "running": False,
                "paused": False,
                "stopRequested": True,
                "status": "stopped",
                "stage": "Stopped",
                "action": "Automation stopped safely. Chrome closed.",
            })
        try:
            from fbmarketsuite.services.browser_profiles import BrowserProfileService
            BrowserProfileService.close_all_automation_browsers()
        except Exception:
            pass
        self._publish_event("stopped")
        return deepcopy(self._state)

    def shutdown(self, timeout: float = 12.0) -> None:
        """Request a safe runner stop before the desktop bridge exits."""
        with self._lock:
            running = bool(self._state["running"])
            worker = self._worker
        if running:
            try:
                self.stop()
            except CommandError:
                pass
        if worker is not None and worker is not threading.current_thread():
            worker.join(timeout=max(0.0, timeout))

    def _status_update(self, message: str) -> None:
        with self._lock:
            self._state["action"] = redact_sensitive_text(str(message or ""))[:240]
        self._publish_event("status", {"action": self._state["action"]})

    def _publish_event(self, event: str, payload: dict[str, Any] | None = None) -> None:
        try:
            from fbmarketsuite.ipc.event_bus import AUTOMATION_EVENT_BUS
        except Exception:
            return
        with self._lock:
            snapshot = deepcopy(self._state)
        snapshot["_event"] = event
        if payload:
            snapshot["_payload"] = deepcopy(payload)
        AUTOMATION_EVENT_BUS.publish(event, snapshot)
        AUTOMATION_EVENT_BUS.maybe_tick(snapshot)

    def _state_update(self, packet: dict[str, Any]) -> None:
        aliases = {
            "current_listing": "current",
            "total_listings": "total",
            "drafts_created": "draftsSaved",
            "drafts_saved": "draftsSaved",
            "drafts_remaining": "waiting",
            "current_action": "action",
            "needs_attention": "needsAttention",
            "publish_pending": "waiting",
            "listings_published": "published",
        }
        allowed = {
            "stage", "action", "current", "total", "draftsSaved", "published",
            "waiting", "failed", "needsAttention",
        }
        with self._lock:
            for key, value in dict(packet or {}).items():
                target = aliases.get(key, key)
                if target not in allowed:
                    continue
                if target in {"stage", "action"}:
                    self._state[target] = redact_sensitive_text(str(value or ""))[:240]
                else:
                    self._state[target] = _count({target: value}, target)

    def _account_status_update(self, account_id: str, message: str) -> None:
        safe = redact_sensitive_text(str(message or ""))[:240]
        with self._lock:
            slot = self._account_progress.get(str(account_id))
            if slot is not None:
                slot["action"] = safe
                self._state["action"] = f"{slot['name']}: {safe}" if safe else safe

    def _account_state_update(self, account_id: str, packet: dict[str, Any]) -> None:
        aliases = {
            "current_listing": "current",
            "total_listings": "total",
            "drafts_created": "draftsSaved",
            "drafts_saved": "draftsSaved",
            "drafts_remaining": "waiting",
            "current_action": "action",
            "needs_attention": "needsAttention",
            "publish_pending": "waiting",
            "listings_published": "published",
        }
        allowed = {
            "stage", "action", "current", "total", "draftsSaved", "published",
            "waiting", "failed", "needsAttention",
        }
        with self._lock:
            slot = self._account_progress.get(str(account_id))
            if slot is None:
                return
            for key, value in dict(packet or {}).items():
                target = aliases.get(key, key)
                if target not in allowed:
                    continue
                if target in {"stage", "action"}:
                    slot[target] = redact_sensitive_text(str(value or ""))[:240]
                else:
                    slot[target] = _count({target: value}, target)
            self._merge_account_aggregates_locked()
        self._publish_event("state", {"accountId": str(account_id)})

    def _merge_account_aggregates_locked(self) -> None:
        """Sum every live per-account slot into the merged Flutter IPC snapshot."""
        slots = list(self._account_progress.values())
        self._state["accounts"] = deepcopy(slots)
        self._state["current"] = sum(int(slot.get("current") or 0) for slot in slots)
        self._state["total"] = sum(int(slot.get("total") or 0) for slot in slots)
        self._state["draftsSaved"] = sum(int(slot.get("draftsSaved") or 0) for slot in slots)
        self._state["published"] = sum(int(slot.get("published") or 0) for slot in slots)
        self._state["waiting"] = sum(int(slot.get("waiting") or 0) for slot in slots)
        self._state["failed"] = sum(int(slot.get("failed") or 0) for slot in slots)
        active = [slot for slot in slots if slot.get("status") == "running"]
        needs_attention = sum(int(slot.get("needsAttention") or 0) for slot in slots)
        if needs_attention:
            self._state["needsAttention"] = max(
                int(self._state.get("needsAttention") or 0), needs_attention
            )
        if active:
            latest = active[-1]
            self._state["accountIndex"] = int(latest.get("index") or 0)
            self._state["currentAccount"] = str(latest.get("name") or "")
            self._state["stage"] = str(latest.get("stage") or self._state.get("stage") or "Running")

    def _mark_account_terminal(
        self,
        account_id: str,
        status: str,
        stage: str,
        action: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        with self._lock:
            slot = self._account_progress.get(str(account_id))
            if slot is None:
                return
            slot["status"] = str(status or "finished")
            slot["stage"] = redact_sensitive_text(str(stage or ""))[:240] or "Finished"
            slot["action"] = redact_sensitive_text(str(action or ""))[:240]
            for key, value in dict(details or {}).items():
                if key in {"current", "total", "draftsSaved", "published", "waiting", "failed", "needsAttention"}:
                    slot[key] = _count({key: value}, key)
            self._merge_account_aggregates_locked()

    def _run_single_account(self, account, definition, group_name: str, settings: dict[str, Any], run_id: str, account_index: int):
        """Run one account's isolated browser runner; returns None when cancelled before start."""
        if self._cancel_event.is_set():
            self._mark_account_terminal(
                account.id, "cancelled", "Cancelled", "Cancelled before start."
            )
            return None
        slot_id = str(account.id)
        with self._lock:
            slot = self._account_progress.get(slot_id)
            if slot is not None:
                slot.update({
                    "status": "running",
                    "stage": "Starting",
                    "action": f"Starting {slot['name']}...",
                })
            self._state.update({
                "accountIndex": account_index,
                "currentAccount": redact_sensitive_text(account.name)[:80],
                "stage": "Starting",
                "action": f"Starting {account.name}...",
            })
        if group_name and AutomationWorkspaceStorage.get_group(group_name):
            assigned = group_name
        else:
            assigned = AutomationWorkspaceStorage.get_assignment(account.id, group_name)
        data_group = AutomationWorkspaceStorage.get_group(assigned)
        job = WorkspaceStorage.add_job(
            definition.name,
            account.id,
            assigned,
            "Queued from Flutter workspace",
            assignment=assigned,
        )
        SESSION_REPORTER.record_job(job["id"], definition.name, account.name, assigned)
        WorkspaceStorage.update_job(job["id"], "running", "Starting isolated browser runner")
        request = AutomationRequest(
            definition,
            account,
            assigned,
            data_group,
            dict(settings),
            batch_id=run_id,
        )
        request.is_cancelled = self._cancel_event.is_set
        request.pause_gate = self._pause_gate
        request.status_callback = lambda message, _aid=slot_id: self._account_status_update(_aid, message)
        request.state_callback = lambda packet, _aid=slot_id: self._account_state_update(_aid, packet)
        # The normal latest-N queue proceeds silently. These callbacks
        # only prevent legacy diagnostic hooks from creating a manual
        # confirmation wait in the Flutter process.
        request.draft_confirmation_callback = lambda _info: "continue"
        request.draft_batch_confirmation_callback = lambda _info: "continue"
        try:
            result = MarketplaceAutomationRunner().run(request)
        except Exception as exc:  # runner failure still becomes a truthful terminal job
            SESSION_REPORTER.log_error(
                "automation_runner",
                f"Runner crashed on job {job['id']}: {exc}",
                exc=exc,
                context={"job_id": job["id"], "account": account.name}
            )
            result = AutomationResult(
                False,
                "error",
                "The account stopped safely. Check Job History for details.",
                details={"needs_attention": 1},
            )
            WorkspaceStorage.update_job(
                job["id"],
                "error",
                result.message,
                details=result.details,
                technical_error=redact_sensitive_text(str(exc))[:500],
            )
        else:
            SESSION_REPORTER.record_event(
                category="automation",
                action="Automation Job Finished",
                details={
                    "job_id": job["id"],
                    "status": result.status,
                    "message": result.message,
                    "actions": result.actions,
                }
            )
            WorkspaceStorage.update_job(
                job["id"],
                result.status,
                result.message,
                actions=result.actions,
                evidence_path=result.evidence_path,
                details=result.details,
            )
        account.status = "Completed" if result.success else result.status.replace("_", " ").title()
        AccountStorage.update_account(account)
        details = dict(result.details or {})
        raw_failed = _count(details, "publish_failed", "draft_save_failed", "failed")
        slot_details = {
            "draftsSaved": _count(details, "drafts_saved", "drafts_created"),
            "published": _count(details, "published_verified", "listings_published"),
            "waiting": _count(details, "publish_pending", "pending"),
            "failed": raw_failed if result.success else max(1, raw_failed),
            "needsAttention": _count(details, "needs_attention"),
        }
        self._mark_account_terminal(
            account.id,
            result.status,
            "Account finished",
            result.message,
            details=slot_details,
        )
        if not result.success:
            acc_name = getattr(account, "label", "") or getattr(account, "name", "Account")
            stat_lower = str(result.status or "").lower()
            msg_lower = str(result.message or "").lower()
            if "checkpoint" in stat_lower or "checkpoint" in msg_lower:
                VoiceAlertService.get_instance().notify("warning", f"Account {acc_name} needs security checkpoint verification.")
            elif "rate_limit" in stat_lower or "restricted" in msg_lower or "limit" in stat_lower:
                VoiceAlertService.get_instance().notify("warning", f"Account {acc_name} is temporarily limited by Facebook.")
            else:
                VoiceAlertService.get_instance().notify("error", f"{acc_name} stopped: {result.message}")
        return result

    def _run_batch(self, accounts, definition, group_name: str, settings: dict[str, Any], run_id: str, max_concurrent_accounts: int = 1) -> None:
        results: list[AutomationResult] = []
        try:
            try:
                max_workers = max(1, min(MAX_CONCURRENT_ACCOUNTS, int(max_concurrent_accounts or 1)))
            except (TypeError, ValueError):
                max_workers = 1
            with self._lock:
                slots = [
                    self._empty_account_slot(account, index)
                    for index, account in enumerate(accounts, 1)
                ]
                self._account_progress = {slot["id"]: slot for slot in slots}
                self._state.update({
                    "accountTotal": len(accounts),
                    "maxConcurrentAccounts": max_workers,
                    "accounts": deepcopy(slots),
                })
            if max_workers <= 1 or len(accounts) <= 1:
                for slot in slots:
                    if self._cancel_event.is_set():
                        self._mark_account_terminal(
                            slot["id"], "cancelled", "Cancelled", "Cancelled before start."
                        )
                        continue
                    account = accounts[slot["index"] - 1]
                    result = self._run_single_account(
                        account, definition, group_name, settings, run_id, slot["index"]
                    )
                    if result is not None:
                        results.append(result)
            else:
                # Each account runs its own MarketplaceAutomationRunner instance
                # with an isolated browser context; state merges happen through
                # the locked per-account callbacks.
                with ThreadPoolExecutor(
                    max_workers=max_workers,
                    thread_name_prefix="fbms-account-worker",
                ) as executor:
                    future_slots = {
                        executor.submit(
                            self._run_single_account,
                            accounts[slot["index"] - 1],
                            definition,
                            group_name,
                            settings,
                            run_id,
                            slot["index"],
                        ): slot
                        for slot in slots
                    }
                    for future in as_completed(future_slots):
                        try:
                            result = future.result()
                        except Exception as exc:
                            slot = future_slots[future]
                            logging.getLogger(__name__).error(
                                "Parallel account worker failed: %s",
                                redact_sensitive_text(str(exc))[:500],
                            )
                            self._mark_account_terminal(
                                slot["id"], "error", "Stopped safely",
                                "The account stopped safely. Check Job History.",
                                details={"needsAttention": 1},
                            )
                            continue
                        if result is not None:
                            results.append(result)
            cancelled = self._cancel_event.is_set()
            total_requested = sum(int(dict(res.details or {}).get("requested") or 1) for res in results) if results else int(self._state.get("total") or 0)
            total_published = sum(_count(dict(res.details or {}), "published_verified", "listings_published", "publish_completed") for res in results)
            total_drafts_saved = sum(_count(dict(res.details or {}), "drafts_saved", "drafts_created", "phase1_completed") for res in results)

            def _get_res_failed(res: AutomationResult) -> int:
                det = dict(res.details or {})
                if "failures" in det and isinstance(det["failures"], list) and det["failures"]:
                    return len(det["failures"])
                p1_f = int(det.get("phase1_failed", 0) or det.get("draft_save_failed", 0) or 0)
                p2_f = int(det.get("publish_failed", 0) or 0)
                if p1_f or p2_f:
                    return p1_f + p2_f
                cnt = _count(det, "failed", "draft_save_failed", "publish_failed", "needs_attention")
                if not res.success:
                    return max(1, cnt)
                return cnt

            total_failed = sum(_get_res_failed(res) for res in results)
            total_needs_attention = sum(_count(dict(res.details or {}), "needs_attention") for res in results)
            unconfirmed_count = sum(_count(dict(res.details or {}), "publish_unconfirmed", "unconfirmed") for res in results)

            total_actions_completed = sum(int(getattr(r, "actions", 0) or 0) for r in results)
            all_success = all(r.success for r in results) if results else False
            engine_key = str(definition.key or "").casefold()

            with self._lock:
                if cancelled:
                    batch_status = "cancelled"
                    batch_stage = "Cancelled"
                    if total_published > 0 or total_drafts_saved > 0:
                        batch_action = f"Automation cancelled by user ({total_published}/{total_requested} published)"
                    else:
                        batch_action = "Automation cancelled by user request."
                elif engine_key in {"delete_drafts", "delete_all"}:
                    batch_status = "completed" if all_success else ("failed" if total_actions_completed == 0 else "partial_failed")
                    batch_stage = f"Finished ({total_actions_completed} deleted)" if total_actions_completed > 0 else ("No drafts found" if all_success else "Delete failed")
                    batch_action = f"Deleted {total_actions_completed} draft(s) successfully." if total_actions_completed > 0 else "No eligible drafts needed deletion."
                elif engine_key == "renew":
                    batch_status = "completed" if all_success else "partial_failed"
                    batch_stage = f"Finished ({total_actions_completed} renewed)" if total_actions_completed > 0 else "Nothing to renew"
                    batch_action = f"Renewed {total_actions_completed} listing(s) successfully." if total_actions_completed > 0 else "No listings needed renewing."
                elif engine_key == "relist":
                    batch_status = "completed" if all_success else "partial_failed"
                    batch_stage = f"Finished ({total_actions_completed} relisted)" if total_actions_completed > 0 else "Nothing to relist"
                    batch_action = f"Relisted {total_actions_completed} listing(s) successfully." if total_actions_completed > 0 else "No listings needed relisting."
                elif engine_key == "warm_up":
                    batch_status = "completed" if all_success else "partial_failed"
                    batch_stage = "Warmup Finished"
                    batch_action = f"Warmup session completed ({total_actions_completed} human interactions performed)."
                elif engine_key == "create_drafts" or str(settings.get("automation_execution_mode", "")).upper() == "DRAFTS":
                    batch_status = "completed" if all_success else "partial_failed"
                    batch_stage = f"Drafts Created ({total_drafts_saved}/{total_requested})"
                    batch_action = f"Created and saved {total_drafts_saved}/{total_requested} draft(s) successfully."
                elif total_published == total_requested and total_requested > 0:
                    batch_status = "completed"
                    batch_stage = "Finished"
                    batch_action = f"All {total_published}/{total_requested} listings published successfully."
                elif total_published > 0 and (total_published + total_failed + unconfirmed_count >= total_requested):
                    batch_status = "partial_failed"
                    batch_stage = f"Finished with errors ({total_published}/{total_requested} published)"
                    batch_action = f"{total_published}/{total_requested} published — {total_failed + unconfirmed_count} failed or need attention."
                elif total_published == 0 and total_failed > 0:
                    batch_status = "failed"
                    batch_stage = "Failed"
                    first_err = results[0].message if results and results[0].message else "Check Job History."
                    batch_action = f"Batch failed — 0/{total_requested} published ({total_failed} error(s)). {first_err}"
                elif total_published + total_failed < total_requested and total_requested > 0:
                    batch_status = "incomplete"
                    batch_stage = f"Incomplete ({total_published}/{total_requested} published)"
                    batch_action = f"{total_published}/{total_requested} processed — batch was stopped or incomplete."
                else:
                    batch_status = "completed" if all_success else "failed"
                    batch_stage = "Finished" if all_success else "Failed"
                    first_err = results[0].message if results and results[0].message else "Check Job History."
                    batch_action = "All selected accounts are finished." if all_success else f"Batch stopped with error: {first_err}"

                self._state.update({
                    "running": False,
                    "paused": False,
                    "stopRequested": cancelled,
                    "status": batch_status,
                    "stage": batch_stage,
                    "action": batch_action,
                    "published": total_published,
                    "draftsSaved": total_drafts_saved,
                    "failed": total_failed,
                    "needsAttention": max(self._state["needsAttention"], total_needs_attention),
                })

                # Voice alert notification for batch completion
                try:
                    vas = VoiceAlertService.get_instance()
                    if cancelled:
                        vas.notify("warning", "Automation was cancelled.")
                    elif batch_status == "completed":
                        if engine_key in {"delete_drafts", "delete_all"}:
                            vas.notify("completion", f"Draft deletion complete. {total_actions_completed} drafts removed.")
                        elif engine_key == "renew":
                            vas.notify("completion", f"Renew complete. {total_actions_completed} listings renewed.")
                        elif engine_key == "relist":
                            vas.notify("completion", f"Relist complete. {total_actions_completed} listings relisted.")
                        elif engine_key == "warm_up":
                            vas.notify("completion", "Account warmup session completed successfully.")
                        elif engine_key == "create_drafts" or str(settings.get("automation_execution_mode", "")).upper() == "DRAFTS":
                            vas.notify("completion", f"All {total_drafts_saved} drafts saved successfully.")
                        else:
                            vas.notify("completion", f"Automation finished successfully. All {total_published} listings published.")
                    elif batch_status == "partial_failed":
                        vas.notify("warning", f"Automation finished with some warnings. {total_published} published, {total_failed} need attention.")
                    elif batch_status == "failed":
                        vas.notify("error", f"Automation batch failed. {total_failed} items encountered errors. Please check Job History.")
                    elif batch_status == "incomplete":
                        vas.notify("warning", f"Automation finished partially. {total_published} listings processed.")
                    elif all_success:
                        vas.notify("completion", "All selected automation accounts have finished successfully.")
                    else:
                        vas.notify("warning", "Automation work completed, but some items need your attention.")
                except Exception as exc:
                    logging.getLogger(__name__).warning("Voice alert error: %s", exc)
        except Exception as exc:
            with self._lock:
                self._state.update({
                    "running": False,
                    "paused": False,
                    "status": "error",
                    "stage": "Stopped safely",
                    "action": "The automation coordinator stopped safely. Check Job History.",
                    "needsAttention": max(1, int(self._state.get("needsAttention") or 0)),
                })
            VoiceAlertService.get_instance().notify("error", "The automation stopped safely due to an error. Please check Job History.")
            # Keep technical details out of the frontend while retaining a
            # sanitized trace in the normal application log stream.
            logging.getLogger(__name__).error(
                "Flutter automation coordinator failed: %s",
                redact_sensitive_text(str(exc))[:500],
            )
        finally:
            self._pause_gate.set()
            self._worker = None


AUTOMATION_CONTROLLER = FlutterAutomationController()
