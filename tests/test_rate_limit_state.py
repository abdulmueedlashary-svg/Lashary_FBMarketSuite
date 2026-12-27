"""Restart-safe rate-limit circuit-breaker invariants."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fbmarketsuite.automation.registry import AUTOMATIONS
from fbmarketsuite.automation.runner import (
    AutomationRequest,
    AutomationResult,
    MarketplaceAutomationRunner,
    RunOutcome,
)
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage


DEFINITION = next(item for item in AUTOMATIONS if item.workflow == "create_listing")


class EventPage:
    def __init__(self):
        self.url = "https://www.facebook.com/marketplace/create/item"
        self.handlers = {}
        self.context = SimpleNamespace(pages=[self], new_page=MagicMock())

    def on(self, name, callback):
        self.handlers.setdefault(name, []).append(callback)

    def off(self, name, callback):
        self.handlers[name].remove(callback)

    def remove_listener(self, name, callback):
        self.off(name, callback)

    def wait_for_timeout(self, _milliseconds):
        return None


class Button:
    def __init__(self, click):
        self._click = click
        self.click_count = 0

    def click(self):
        self.click_count += 1
        return self._click()

    def is_enabled(self):
        return True


def make_request(payloads):
    return AutomationRequest(
        DEFINITION,
        MarketplaceAccount(id="account-1", name="Account 1"),
        "group",
        {"mode": "products", "products": payloads},
        {"automation_execution_mode": "DRAFTS", "publish_strategy": "batch"},
        batch_id="batch-rate-limit",
    )


def rate_limit_result():
    return AutomationResult(
        False,
        "rate_limited",
        "Facebook has temporarily limited new Marketplace listings.",
        details={
            "facebook_message": (
                "You are not able to create new listings right now. "
                "We limit how often sellers can post."
            )
        },
        outcome=RunOutcome.BLOCKED_RATE_LIMIT.value,
    )


def execute_draft_phase(runner, page, request, limit_after_saved=None):
    saved = 0

    def save_click(target_page):
        nonlocal saved
        saved += 1
        target_page.url = f"https://www.facebook.com/marketplace/edit/?listing_id={9000 + saved}"

    save = Button(lambda: None)

    def bound_save_button(target_page, *_labels):
        class BoundSaveButton:
            def click(self):
                save.click_count += 1
                return save_click(target_page)

            def is_enabled(self):
                return True

        return BoundSaveButton()

    def restriction(*_args, **_kwargs):
        if limit_after_saved is not None and saved == limit_after_saved:
            return rate_limit_result()
        return None

    with patch.object(runner, "_open_marketplace_drafts_view", return_value=False), patch.object(
        runner, "_safe_goto_with_retry"
    ), patch.object(runner, "_dismiss_safe_overlays"), patch.object(
        runner, "_account_restriction", side_effect=restriction
    ), patch.object(runner, "_wait_for_listing_form", return_value=True), patch.object(
        runner, "_fill_listing", return_value=(5, [])
    ), patch.object(runner, "_button", side_effect=bound_save_button):
        result = runner._create_workflow(
            page, request, automatic=False, limit=len(request.data_group["products"])
        )
    return result, save


def payloads(count=5):
    return [
        {"title": f"Product {index + 1}", "price": "10", "location": "Harrisburg"}
        for index in range(count)
    ]


def test_rate_limit_on_first_of_five_is_blocked_not_five_failures():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        request = make_request(payloads())
        result, save = execute_draft_phase(
            MarketplaceAutomationRunner(), EventPage(), request, limit_after_saved=0
        )
        records = WorkspaceStorage.load_facebook_drafts()

    assert result.outcome == "BLOCKED_RATE_LIMIT"
    assert result.details["requested"] == 5
    assert result.details["attempted"] == 1
    assert result.details["drafts_verified_saved"] == 0
    assert result.details["blocked"] == 1
    assert result.details["pending"] == 4
    assert result.details["failed"] == 0
    assert result.details["publish_attempts"] == 0
    assert save.click_count == 0
    assert [record["status"] for record in records].count("RATE_LIMITED") == 1
    assert [record["status"] for record in records].count("PENDING_NOT_STARTED") == 4


def test_rate_limit_after_three_drafts_preserves_results_and_blocks_phase_two():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        request = make_request(payloads())
        result, save = execute_draft_phase(
            MarketplaceAutomationRunner(), EventPage(), request, limit_after_saved=3
        )
        state = WorkspaceStorage.find_resumable_run(
            account_id="account-1",
            automation_key=DEFINITION.key,
            data_group_name="group",
            payload_signature=MarketplaceAutomationRunner._payload_signature(
                MarketplaceAutomationRunner._payloads(request.data_group)
            ),
        )

    assert save.click_count == 3
    assert result.details["drafts_verified_saved"] == 3
    assert result.details["blocked"] == 1
    assert result.details["pending"] == 1
    assert result.details["publish_attempts"] == 0
    assert state is not None
    assert state["phase"] == "CREATE_DRAFTS_BLOCKED"
    assert state["completed_draft_indexes"] == [0, 1, 2]
    assert state["remaining_indexes"] == [3, 4]


def test_active_persisted_cooldown_prevents_browser_launch():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        WorkspaceStorage.save_account_restriction(
            "account-1",
            blocked_operation="CREATE_LISTING",
            reason="RATE_LIMIT",
            facebook_message="We limit how often sellers can post.",
            run_id="blocked-run",
            requested_count=5,
            completed_drafts=0,
            remaining_items=[0, 1, 2, 3, 4],
            reset_at="UNKNOWN",
        )
        runner = MarketplaceAutomationRunner()
        with patch.object(runner, "playwright_available", return_value=True), patch.object(
            runner, "_preflight", return_value=None
        ), patch(
            "fbmarketsuite.automation.runner.BrowserProfileService.launch_for_automation",
            side_effect=AssertionError("Create Listing/browser launch must not occur"),
        ):
            result = runner.run(make_request(payloads()))

    assert result.outcome == "BLOCKED_RATE_LIMIT"
    assert result.details["attempted"] == 0
    assert result.details["publish_attempts"] == 0


def test_network_timeout_keeps_transient_classification():
    status, _message = MarketplaceAutomationRunner._classify_runner_exception(
        TimeoutError("network timed out")
    )
    assert status == "timeout"
    assert status != "rate_limited"


def test_checkpoint_is_classified_separately_from_rate_limit():
    body = SimpleNamespace(inner_text=lambda **_kwargs: "Security check required")
    page = SimpleNamespace(
        url="https://www.facebook.com/checkpoint/123",
        locator=lambda _selector: body,
    )
    result = MarketplaceAutomationRunner._account_restriction(
        page, MarketplaceAutomationRunner.PHASE1
    )
    assert result is not None
    assert result.outcome == "BLOCKED_CHECKPOINT"
    assert result.outcome != "BLOCKED_RATE_LIMIT"


def test_resume_after_explicit_clear_starts_at_first_unfinished_item():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        request = make_request(payloads())
        first, first_save = execute_draft_phase(
            MarketplaceAutomationRunner(), EventPage(), request, limit_after_saved=3
        )
        assert first.outcome == "BLOCKED_RATE_LIMIT"
        assert first_save.click_count == 3
        assert WorkspaceStorage.clear_account_restriction(
            "account-1", "CREATE_LISTING", "Facebook restriction manually verified clear"
        )

        resumed_request = make_request(payloads())
        resumed_request.batch_id = "new-request-id-that-must-not-restart-product-1"
        resumed, resumed_save = execute_draft_phase(
            MarketplaceAutomationRunner(), EventPage(), resumed_request,
            limit_after_saved=None,
        )
        records = [
            item for item in WorkspaceStorage.load_facebook_drafts()
            if item.get("batch_id") == "batch-rate-limit"
        ]
        run_state = next(
            item for item in WorkspaceStorage.load_run_states()
            if item.get("run_id") == "batch-rate-limit"
        )

    assert resumed.success
    assert resumed_save.click_count == 2
    assert len(records) == 5
    assert all(
        record["status"] in {"DRAFT_READY", "DRAFT_SAVED_PENDING_MATCH"}
        for record in records
    )
    assert run_state["phase"] == "CREATE_DRAFTS_COMPLETE"
    assert run_state["remaining_indexes"] == []
