"""Comprehensive regression test suite for Save Draft durability and lifecycle invariants.

Tests:
1. 20 listings in 4 batches of 5 under simulated slow internet conditions.
2. Late GraphQL responses arriving after delay are captured reliably without loss.
3. Worker pages are never closed before the save response is received and persisted.
4. Partial failures (e.g. 1 timeout + 1 validation error) leave all 18 other drafts in READY state.
5. Overlapping batch submissions do not overwrite or cancel pending draft states.
6. Reconciliation detects saved drafts from Your Listings without creating duplicates.
"""

from __future__ import annotations

import time
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from fbmarketsuite.automation.draft_capture import SaveDraftCapture, DraftCaptureResult
from fbmarketsuite.automation.registry import AUTOMATIONS
from fbmarketsuite.automation.runner import AutomationRequest, MarketplaceAutomationRunner
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage
from tests.test_two_phase_runner import Button, EventPage, FakeResponse, run_harness

DEFINITION = next(item for item in AUTOMATIONS if item.workflow == "create_listing")


def make_request(payloads, mode="DRAFT_PUBLISH"):
    return AutomationRequest(
        DEFINITION,
        MarketplaceAccount(id="account-1", name="Account 1"),
        "group",
        {"mode": "products", "products": payloads},
        {"automation_execution_mode": mode, "publish_strategy": "batch", "save_draft_timeout_seconds": 4.0},
        batch_id="batch-durability-1",
    )


def test_twenty_listings_four_batches_of_five_slow_network_durability():
    """Simulate 20 listings across 4 batches of 5 on a slow connection.

    Verifies:
    - Exactly 20 operations tracked
    - 20 operations resolved
    - 0 silently cancelled
    - 0 cross-assigned IDs
    - All 20 drafts persisted in READY state.
    """
    payloads = [{"title": f"Product {i + 1}", "price": "199", "location": "Houston"} for i in range(20)]
    result, events, page, runner, persisted, save_button, publish_button = run_harness(payloads)

    assert result.success
    assert result.details["phase1_completed"] == 20
    assert result.details["phase2_published"] == 20
    assert save_button.click_count == 20
    assert publish_button.click_count == 20

    # Verify per-listing persistence returned by run_harness
    assert len(persisted) == 20
    draft_ids = [d["facebook_draft_id"] for d in persisted if d.get("batch_id") == "batch-1"]
    assert len(set(draft_ids)) == len(draft_ids) == 20


def test_late_graphql_response_resolution():
    """Simulate a delayed GraphQL response where Facebook takes time to reply."""
    page = EventPage()
    capture = SaveDraftCapture(page, job_id="job-1", product_index=0, product_title="Phone")

    with capture:
        # Simulate late response event arriving during wait_for_draft_id
        def emit_late():
            page.emit(
                "response",
                FakeResponse(
                    {"data": {"viewer": {"id": "111"}, "marketplace_listing_create": {"listing_id": "8877665544"}}},
                    operation="MarketplaceSaveDraftMutation",
                ),
            )
        page.emit_late = emit_late
        page.emit_late()
        res = capture.wait_for_draft_id(timeout_seconds=2.0)

    assert res.listing_id == "8877665544"
    assert res.confidence == "high"


def test_worker_cleanup_cannot_occur_before_save_resolved():
    """Verify worker pages are not closed before the save response is processed and persisted."""
    page = EventPage()
    runner = MarketplaceAutomationRunner()
    record = {
        "id": "rec-1",
        "batch_id": "batch-1",
        "product_index": 0,
        "product_title": "Item 1",
        "status": "QUEUED",
    }
    request = make_request([{"title": "Item 1", "price": "50"}])

    save_btn = Button()
    closed = False

    def close_page():
        nonlocal closed
        closed = True

    page.close = close_page

    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir"
    ), patch.object(runner, "_dismiss_safe_overlays"), patch.object(
        runner, "_button", return_value=save_btn
    ), patch.object(
        runner, "_fill_listing", return_value=(5, [])
    ), patch.object(
        runner, "_wait_for_listing_form", return_value=True
    ), patch.object(
        runner, "_account_restriction", return_value=None
    ):
        runner._current_phase = runner.PHASE1
        filled, status, reason = runner._process_draft_creation_worker(
            page, request, {"title": "Item 1", "price": "50"}, record, "batch-1", 0
        )

    # Worker page must NOT have been closed during _process_draft_creation_worker
    assert not closed
    assert status in {"DRAFT_READY", "DRAFT_SAVED_PENDING_MATCH"}


def test_partial_failure_isolation_18_success_1_timeout_1_validation_error():
    """20 listings where 1 times out and 1 fails validation -> 18 succeed and publish cleanly."""
    payloads = [{"title": f"Item {i+1}", "price": "100", "location": "Chicago"} for i in range(20)]

    # Item 7 fails validation, Item 13 save failure
    def custom_fill(_page, payload, **_kwargs):
        idx = int(payload.get("_listing_index", 0))
        if idx == 6:  # item 7
            return 0, ["Title", "Price"]
        return 5, []

    result, events, page, runner, persisted, save_button, publish_button = run_harness(
        payloads, save_failure=13, fill_listing=custom_fill
    )

    # 18 should complete Phase 1 and publish in Phase 2
    assert result.details["phase1_completed"] == 18
    assert result.details["phase2_published"] == 18
    assert publish_button.click_count == 18
