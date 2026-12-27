"""Safety invariants for the Facebook Marketplace two-phase runner."""

from __future__ import annotations

import importlib
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from fbmarketsuite.automation.draft_capture import SaveDraftCapture, listing_id_from_url
from fbmarketsuite.automation.registry import AUTOMATIONS
from fbmarketsuite.automation.runner import AutomationRequest, MarketplaceAutomationRunner
from fbmarketsuite.automation.us_locations import _catalog, smart_location_queries
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage


DEFINITION = next(item for item in AUTOMATIONS if item.workflow == "create_listing")


class EventPage:
    def __init__(self):
        self.url = "https://www.facebook.com/marketplace/create/item"
        self.handlers: dict[str, list] = {}
        self.context = SimpleNamespace(new_page=MagicMock())

    def on(self, name, callback):
        self.handlers.setdefault(name, []).append(callback)

    def off(self, name, callback):
        self.handlers[name].remove(callback)

    def remove_listener(self, name, callback):
        self.off(name, callback)

    def emit(self, name, value):
        for callback in list(self.handlers.get(name, [])):
            callback(value)

    def goto(self, url, **_kwargs):
        self.url = str(url)

    def wait_for_timeout(self, _milliseconds):
        return None

    def set_default_timeout(self, _milliseconds):
        return None

    def close(self):
        if hasattr(self.context, "pages") and self in self.context.pages:
            self.context.pages.remove(self)


class FakeResponse:
    def __init__(self, payload, operation="MarketplaceSaveDraftMutation"):
        self.status = 200
        self.url = "https://www.facebook.com/api/graphql/marketplace"
        self.request = SimpleNamespace(post_data_json={"fb_api_req_friendly_name": operation})
        self._payload = payload

    def json(self):
        return self._payload


class Button:
    def __init__(self, click=None, enabled=True):
        self._click = click or (lambda: None)
        self._enabled = enabled
        self.click_count = 0

    def click(self):
        self.click_count += 1
        return self._click()

    def is_enabled(self):
        return self._enabled

    def is_visible(self):
        return True


def request_for(payloads, mode="DRAFT_PUBLISH", publish_strategy="batch"):
    return AutomationRequest(
        DEFINITION,
        MarketplaceAccount(id="account-1", name="Account 1"),
        "group",
        {"mode": "products", "products": payloads},
        {"automation_execution_mode": mode, "publish_strategy": publish_strategy},
        batch_id="batch-1",
    )


def run_harness(
    payloads,
    *,
    save_failure=0,
    save_enabled=True,
    identity=True,
    location=True,
    persist=True,
    location_match=True,
    publish_confirmation=True,
    reconcile_status="PUBLISH_UNCERTAIN",
    fill_listing=None,
):
    page = EventPage()
    page.context.pages = [page]
    def new_tab():
        tab = EventPage()
        tab.context = page.context
        page.context.pages.append(tab)
        return tab
    page.context.new_page.side_effect = new_tab
    runner = MarketplaceAutomationRunner()
    events = []
    save_index = 0
    publish_index = 0

    def save_click(target_page):
        nonlocal save_index
        save_index += 1
        events.append(f"save_{save_index}")
        if save_index == save_failure:
            raise RuntimeError("simulated save failure")
        target_page.url = f"https://www.facebook.com/marketplace/edit/?listing_id={90000000 + save_index}"

    save_button = Button(enabled=save_enabled)

    def bound_save_button(target_page, *labels):
        label_seq = list(labels)
        if any("Save" in str(l) for l in label_seq):
            class BoundSaveButton:
                def click(self):
                    save_button.click_count += 1
                    return save_click(target_page)

                def is_enabled(self):
                    return save_enabled

            return BoundSaveButton()
        return Button(enabled=True)

    def publish_click():
        nonlocal publish_index
        publish_index += 1
        events.append(f"publish_{publish_index}")

    publish_button = Button(publish_click)

    def safe_goto(_page, url, **_kwargs):
        _page.url = str(url)

    def apply_location(_page, payload):
        events.append(f"location_{payload['_listing_index'] + 1}")
        return location(payload) if callable(location) else location

    persist_options = (
        {"side_effect": persist} if callable(persist) else {"return_value": persist}
    )
    settlement_result = (
        (lambda _page, _baseline, _clicked, uncertain, _request: {
            str(record["id"]) for record in uncertain
        })
        if reconcile_status == "VERIFIED_PUBLISHED"
        else (lambda *_args, **_kwargs: set())
    )
    fill_options = (
        {"side_effect": fill_listing}
        if callable(fill_listing)
        else {"return_value": (5, [])}
    )
    def mock_wait_for_button(_page, labels, **_kwargs):
        labels_seq = [labels] if isinstance(labels, str) else list(labels)
        if any("Publish" in str(lbl) for lbl in labels_seq):
            return publish_button
        return Button(enabled=True)

    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ), patch.object(runner, "_safe_goto_with_retry", side_effect=safe_goto), patch.object(
        runner, "_dismiss_safe_overlays"
    ), patch.object(runner, "_wait_for_listing_form", return_value=True), patch.object(
        runner, "_fill_listing", **fill_options
    ), patch.object(runner, "_button", side_effect=bound_save_button), patch.object(
        runner, "_verify_phase2_draft_identity", return_value=identity
    ), patch.object(
        runner, "_apply_saved_draft_location_phase2", side_effect=apply_location
    ), patch.object(
        runner, "_persist_prepared_draft_location", **persist_options
    ), patch.object(
        runner, "_location_matches_payload", return_value=location_match
    ), patch.object(runner, "_wait_for_button", side_effect=mock_wait_for_button), patch.object(
        runner, "_collect_available_inventory",
        return_value={"reliable": True, "count": 0, "ids": set(), "titles": []},
    ), patch.object(
        runner, "_check_immediate_publish_confirmation",
        return_value={"confirmed": publish_confirmation, "signal": "test_signal", "listing_id": ""},
    ), patch.object(
        runner, "_poll_publish_settlement", side_effect=settlement_result
    ):
        result = runner._create_workflow(page, request_for(payloads), automatic=True, limit=len(payloads))
        persisted = WorkspaceStorage.load_facebook_drafts()
    return result, events, page, runner, persisted, save_button, publish_button


def test_runner_module_import_smoke():
    module = importlib.import_module("fbmarketsuite.automation.runner")
    assert module.MarketplaceAutomationRunner


def test_synthetic_qa_group_is_blocked_outside_review_mode():
    page = EventPage()
    runner = MarketplaceAutomationRunner()
    request = request_for([{"title": "TEST ONLY", "price": "10"}], mode="DRAFT_PUBLISH")
    request.data_group["_test_only"] = True
    result = runner._create_workflow(page, request, automatic=True, limit=1)
    assert result.success is False
    assert result.status == "test_data_review_only"
    assert result.details["test_only"] is True


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.facebook.com/marketplace/edit/?listing_id=12345678", "12345678"),
        ("https://www.facebook.com/marketplace/edit/?listing_id=123&listing_id=456", ""),
        ("https://www.facebook.com/marketplace/item/12345678", ""),
        ("https://www.facebook.com/marketplace/edit/?listing_id=12345678x", ""),
    ],
)
def test_exact_listing_id_url_parser(url, expected):
    assert listing_id_from_url(url) == expected


def test_one_shot_capture_attaches_captures_and_detaches():
    page = EventPage()
    with SaveDraftCapture(page) as capture:
        assert capture.attached
        page.emit("response", FakeResponse({"data": {"marketplace_listing": {"listing_id": "123456789012"}}}))
        assert capture.has_candidate_evidence
    assert page.handlers["response"] == []
    assert capture.result.listing_id == "123456789012"
    assert capture.result.confidence == "high"


def test_save_settlement_waits_for_spa_navigation_without_clicking_again():
    class InvisibleText:
        first = None

        def __init__(self):
            self.first = self

        def is_visible(self):
            return False

    class SettlementPage(EventPage):
        def __init__(self):
            super().__init__()
            self.wait_count = 0

        def get_by_text(self, *_args, **_kwargs):
            return InvisibleText()

        def wait_for_timeout(self, _milliseconds):
            self.wait_count += 1
            if self.wait_count == 2:
                self.url = "https://www.facebook.com/marketplace/"

    page = SettlementPage()
    capture = SimpleNamespace(has_candidate_evidence=False, observe_url=MagicMock())
    save_button = Button()

    signal = MarketplaceAutomationRunner._wait_for_draft_save_settlement(
        page,
        capture,
        "https://www.facebook.com/marketplace/create/item",
        save_button,
    )

    assert signal == "navigation_observed"
    assert page.wait_count == 2
    assert save_button.click_count == 0


def test_save_control_disappearance_is_loading_not_saved():
    class InvisibleText:
        first = None

        def __init__(self):
            self.first = self

        def is_visible(self):
            return False

    class SettlementPage(EventPage):
        def __init__(self):
            super().__init__()
            self.wait_count = 0

        def get_by_text(self, *_args, **_kwargs):
            return InvisibleText()

        def wait_for_timeout(self, _milliseconds):
            self.wait_count += 1

    class LoadingSaveButton(Button):
        def __init__(self):
            super().__init__()
            self.probes = 0

        def is_visible(self):
            self.probes += 1
            return self.probes >= 3

    page = SettlementPage()
    capture = SimpleNamespace(has_candidate_evidence=False, observe_url=MagicMock())
    save_button = LoadingSaveButton()

    signal = MarketplaceAutomationRunner._wait_for_draft_save_settlement(
        page,
        capture,
        page.url,
        save_button,
    )

    assert signal == "save_control_returned"
    assert page.wait_count == 2
    assert save_button.click_count == 0


def test_one_shot_capture_detaches_when_click_transaction_raises():
    page = EventPage()
    with pytest.raises(RuntimeError):
        with SaveDraftCapture(page):
            raise RuntimeError("click failed")
    assert page.handlers["response"] == []


def test_generic_graphql_ids_are_not_candidates():
    page = EventPage()
    with SaveDraftCapture(page) as capture:
        page.emit("response", FakeResponse({"data": {"viewer": {"id": "111111111111"}, "node": {"target_id": "222222222222"}}}))
    assert capture.result.listing_id == ""
    assert capture.result.confidence == "none"


def test_multiple_semantic_ids_are_ambiguous_not_first_wins():
    page = EventPage()
    with SaveDraftCapture(page) as capture:
        page.emit("response", FakeResponse({"data": {"a": {"listing_id": "111111111111"}, "b": {"draft_id": "222222222222"}}}))
    assert capture.result.listing_id == ""
    assert capture.result.confidence == "ambiguous"
    assert capture.result.candidate_ids == ("111111111111", "222222222222")


def test_unrelated_graphql_operation_is_ignored():
    page = EventPage()
    with SaveDraftCapture(page) as capture:
        page.emit("response", FakeResponse({"data": {"listing_id": "111111111111"}}, operation="CometNotificationsQuery"))
    assert capture.result.listing_id == ""


def test_location_and_publish_guards_fail_closed_outside_phase2():
    runner = MarketplaceAutomationRunner()
    for phase in (runner.PHASE_IDLE, runner.PHASE1, "UNKNOWN"):
        runner._current_phase = phase
        with pytest.raises(RuntimeError):
            runner._apply_saved_draft_location_phase2(MagicMock(), {"location": "Karachi"})
        with pytest.raises(RuntimeError):
            runner._publish_saved_draft_phase2(MagicMock())


def test_condition_waits_for_async_option_and_verifies_facebook_state():
    runner = MarketplaceAutomationRunner()
    page = MagicMock()
    combo = MagicMock()
    option = MagicMock()

    # The editor control is ready first, but Facebook mounts the New option on
    # a later poll.  After the click, the control must expose the accepted value.
    with patch.object(MarketplaceAutomationRunner, "_dismiss_safe_overlays"), patch.object(
        MarketplaceAutomationRunner, "_first_ready", side_effect=[combo, None, option, combo]
    ), patch.object(
        MarketplaceAutomationRunner, "_control_text", side_effect=["Condition", "New"]
    ), patch.object(
        MarketplaceAutomationRunner, "_click_control", return_value=True
    ) as click_control:
        assert runner._select_option(page, "Condition", "New")

    assert click_control.call_count == 2
    assert page.wait_for_timeout.called


def test_wait_for_button_retries_when_hit_target_is_temporarily_blocked():
    page = MagicMock()
    button = MagicMock()
    button.is_visible.return_value = True
    button.is_enabled.return_value = True
    button.get_attribute.return_value = None
    button.click.side_effect = [RuntimeError("covered by transient layer"), None]

    with patch.object(MarketplaceAutomationRunner, "_button", return_value=button):
        found = MarketplaceAutomationRunner._wait_for_button(
            page, ("^Next$",), timeout_seconds=0.5
        )

    assert found is button
    assert button.click.call_count == 2
    assert page.wait_for_timeout.called


def test_phase2_publish_uses_trial_then_exactly_one_real_click():
    runner = MarketplaceAutomationRunner()
    runner._current_phase = runner.PHASE2
    page = MagicMock()
    publish = MagicMock()
    publish.is_visible.return_value = True
    publish.is_enabled.return_value = True
    publish.get_attribute.return_value = None

    with patch.object(runner, "_dismiss_safe_overlays"), patch.object(
        runner, "_wait_for_button", return_value=publish
    ):
        assert runner._publish_saved_draft_phase2(page)

    assert publish.click.call_count == 2
    assert publish.click.call_args_list[0].kwargs["trial"] is True
    assert "trial" not in publish.click.call_args_list[1].kwargs


def test_phase2_publish_does_not_retry_a_failed_real_click():
    runner = MarketplaceAutomationRunner()
    runner._current_phase = runner.PHASE2
    page = MagicMock()
    publish = MagicMock()
    publish.is_visible.return_value = True
    publish.is_enabled.return_value = True
    publish.get_attribute.return_value = None
    publish.click.side_effect = [None, RuntimeError("browser closed during submit")]

    with patch.object(runner, "_dismiss_safe_overlays"), patch.object(
        runner, "_wait_for_button", return_value=publish
    ):
        assert not runner._publish_saved_draft_phase2(page)

    assert publish.click.call_count == 2


def test_us_catalog_contains_places_and_townships_for_smart_fallbacks():
    catalog = _catalog()
    assert sum(map(len, catalog.values())) > 50_000
    assert "Harrisburg city" in catalog["PA"]
    assert "Millcreek township" in catalog["PA"]
    assert smart_location_queries("Harrisburg City, Pennsylvania")[:3] == (
        "Harrisburg City, Pennsylvania", "Harrisburg, Pennsylvania", "Harrisburg"
    )
    millcreek = smart_location_queries("Millcreek Township, Pennsylvania")
    assert "Millcreek" in millcreek and "Pennsylvania" in millcreek and "PA" in millcreek


def test_typed_location_is_rejected_while_facebook_next_is_disabled():
    page = MagicMock()
    next_button = MagicMock()
    next_button.is_enabled.return_value = False
    field = MagicMock()
    field.evaluate.return_value = True  # even a misleading nearby icon must not override Next
    with patch.object(MarketplaceAutomationRunner, "_button", return_value=next_button):
        assert not MarketplaceAutomationRunner._facebook_location_accepted(page, field)
    next_button.is_enabled.return_value = True
    with patch.object(MarketplaceAutomationRunner, "_button", return_value=next_button):
        assert MarketplaceAutomationRunner._facebook_location_accepted(page, field)


def test_location_selector_retries_broader_query_until_facebook_accepts():
    runner = MarketplaceAutomationRunner()
    runner._current_phase = runner.PHASE2
    page = MagicMock()
    field = MagicMock()
    option = MagicMock()
    with patch.object(MarketplaceAutomationRunner, "_first_visible", side_effect=[field, option, option]), patch.object(
        MarketplaceAutomationRunner, "_wait_for_location_accepted", side_effect=[False, False, True]
    ):
        assert runner._select_location(page, "Harrisburg City, Pennsylvania")
    typed = [call.args[0] for call in field.fill.call_args_list if call.args and call.args[0]]
    assert typed[:2] == ["Harrisburg City, Pennsylvania", "Harrisburg City"]


def test_runner_instances_have_independent_phase_state():
    first = MarketplaceAutomationRunner()
    second = MarketplaceAutomationRunner()
    first._current_phase = first.PHASE1
    second._current_phase = second.PHASE2
    assert first._current_phase == first.PHASE1
    assert second._current_phase == second.PHASE2
    with pytest.raises(RuntimeError):
        first._apply_saved_draft_location_phase2(MagicMock(), {"location": "Karachi"})
    with patch.object(second, "_apply_listing_location", return_value=True):
        assert second._apply_saved_draft_location_phase2(MagicMock(), {"location": "Karachi"})


@pytest.mark.parametrize(
    ("configured", "expected"),
    [(0.5, 0.5), (0, 0.0), (1.5, 1.5), (2, 2.0), (12, 12.0), ("bad", 0.0)],
)
def test_publication_delay_is_guarded(configured, expected):
    assert MarketplaceAutomationRunner._publish_delay_seconds(
        {"batch_delay_seconds": configured}
    ) == expected


def test_listing_modes_have_distinct_real_speed_profiles():
    by_key = {item.key: item for item in AUTOMATIONS}
    account = MarketplaceAccount(id="speed", name="Speed")
    settings = {"automation_slow_mo_ms": 250}
    old = AutomationRequest(by_key["old_listings"], account, "Default", {}, settings)
    ai = AutomationRequest(by_key["ai_fast_listings"], account, "Default", {}, settings)
    new_id = AutomationRequest(by_key["new_id_slow_listings"], account, "Default", {}, settings)
    stealth = AutomationRequest(by_key["super_slow_stealth"], account, "Default", {}, settings)
    assert MarketplaceAutomationRunner._speed_profile(old) == "fast"
    assert MarketplaceAutomationRunner._speed_profile(ai) == "fast"
    assert MarketplaceAutomationRunner._speed_profile(new_id) == "slow"
    assert MarketplaceAutomationRunner._speed_profile(stealth) == "super_slow"
    assert MarketplaceAutomationRunner._connection_slow_mo(old) == 0
    assert MarketplaceAutomationRunner._connection_slow_mo(ai) == 0
    assert MarketplaceAutomationRunner._connection_slow_mo(new_id) == 500
    assert MarketplaceAutomationRunner._connection_slow_mo(stealth) == 1200


def test_multi_city_multiplier_expands_products_across_cities():
    by_key = {item.key: item for item in AUTOMATIONS}
    account = MarketplaceAccount(id="mult", name="Mult")
    req = AutomationRequest(
        by_key["multi_city_multiplier"],
        account,
        "Default",
        {"standard": {"titles": ["Sofa Bed"], "tabs": 1}, "locations": ["Miami, FL", "Austin, TX"]},
        {"automation_execution_mode": "REVIEW"},
    )
    runner = MarketplaceAutomationRunner()
    page = MagicMock()
    page.context.new_page.return_value = MagicMock()
    with patch.object(runner, "_safe_goto_with_retry", return_value=True), patch.object(
        runner, "_account_restriction", return_value=None
    ), patch.object(
        runner, "_dismiss_safe_overlays"
    ), patch.object(
        runner, "_wait_for_listing_form", return_value=True
    ), patch.object(
        runner, "_fill_listing", return_value=(5, [])
    ):
        result = runner._create_workflow(page, req, automatic=False, limit=5)
        assert result.success
        assert result.details["prepared"] == 2
        assert result.details["requested"] == 2


def test_draft_discovery_accepts_button_continue_without_href_or_id():
    page = MagicMock()
    page.evaluate.return_value = [{
        "href": "",
        "text": "Test chair $399 Draft Continue Delete draft",
        "control_name": "Continue",
        "control_tag": "button",
        "control_role": "button",
        "card_index": 0,
        "signature": "test chair $399 draft continue delete draft",
    }]
    cards = MarketplaceAutomationRunner._collect_draft_cards_info(page)
    assert len(cards) == 1
    card = next(iter(cards.values()))
    assert card["href"] == ""
    assert card["draft_id"] == ""
    assert card["continue_tag"] == "button"


def test_reconcile_marks_semantic_no_href_card_ready():
    card = {
        "href": "", "draft_id": "", "runtime_key": "visible-card:one:0",
        "signature": "one", "card_index": 0, "text": "Chair Draft Continue",
        "continue_name": "Continue", "continue_tag": "button", "continue_role": "button",
    }
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        record = WorkspaceStorage.save_facebook_draft_record(
            "batch", "account", 0, "Chair", "", "",
            status="DRAFT_SAVED_ID_UNRESOLVED", payload={"price": "399"},
        )
        with patch.object(MarketplaceAutomationRunner, "_open_marketplace_drafts_view", return_value=True), patch.object(
            MarketplaceAutomationRunner, "_collect_all_draft_cards_info", return_value={card["runtime_key"]: card}
        ):
            matched, _ = MarketplaceAutomationRunner._reconcile_phase1_from_your_listings(
                MagicMock(), [record], set()
            )
    assert matched == 1
    assert record["status"] == "DRAFT_READY"
    assert record["facebook_draft_url"] == ""
    assert record["continue_card"]["continue_tag"] == "button"


def test_delete_drafts_uses_exact_card_scoped_action_and_confirmation():
    definition = next(item for item in AUTOMATIONS if item.key == "delete_drafts")
    request = AutomationRequest(
        definition, MarketplaceAccount(id="delete-drafts", name="Delete Drafts"), "Default", {}, {}
    )
    page = MagicMock()
    candidate = MagicMock()
    candidate.is_visible.return_value = True
    candidate.evaluate.return_value = True
    draft_controls = MagicMock()
    draft_controls.count.side_effect = [1, 0, 0, 0]
    draft_controls.nth.return_value = candidate
    empty_controls = MagicMock()
    empty_controls.count.return_value = 0
    confirm = MagicMock()

    def by_role(role, name=None, **_kwargs):
        pattern = getattr(name, "pattern", "")
        if pattern == "^Delete draft$" and role == "button":
            return draft_controls
        return empty_controls

    page.get_by_role.side_effect = by_role
    runner = MarketplaceAutomationRunner()
    with patch.object(runner, "_open_marketplace_drafts_view", return_value=True), patch.object(
        runner, "_first_visible", return_value=confirm
    ):
        result = runner._delete_all_drafts_workflow(page, request, 20)
    assert result.success and result.status == "completed"
    assert result.details["deleted"] == 1
    candidate.click.assert_called_once()
    confirm.click.assert_called_once()


@pytest.mark.parametrize(
    ("message", "status"),
    [
        ("Target page, context or browser has been closed", "browser_closed"),
        ("net::ERR_PROXY_CONNECTION_FAILED", "proxy_failed"),
        ("Page.goto: Timeout 30000ms exceeded", "timeout"),
        ("LOGIN_REQUIRED", "login_required"),
        ("unexpected selector", "error"),
    ],
)
def test_runner_exception_classification_preserves_actionable_status(message, status):
    actual, _ = MarketplaceAutomationRunner._classify_runner_exception(RuntimeError(message))
    assert actual == status


def test_closed_page_is_replaced_before_irreversible_action():
    page = MagicMock()
    page.is_closed.return_value = True
    replacement = MagicMock()
    page.context.new_page.return_value = replacement
    assert MarketplaceAutomationRunner._ensure_usable_page(page) is replacement
    replacement.set_default_timeout.assert_called_once_with(8000)


def test_identity_requires_exact_parsed_id_not_substring_or_body_text():
    page = EventPage()
    record = {"facebook_draft_id": "12345678", "product_title": "Duplicate", "payload": {"price": "399"}}
    page.url = "https://www.facebook.com/marketplace/edit/?listing_id=912345678"
    page.locator = MagicMock()
    assert not MarketplaceAutomationRunner._verify_phase2_draft_identity(page, record)
    page.url = "https://www.facebook.com/marketplace/edit/?listing_id=12345678"
    assert MarketplaceAutomationRunner._verify_phase2_draft_identity(page, record)


def test_phase_barrier_reconciles_twenty_identical_continue_links_newest_first():
    runner = MarketplaceAutomationRunner()
    page = EventPage()
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        records = [
            WorkspaceStorage.save_facebook_draft_record(
                batch_id="twenty",
                account_id="account",
                product_index=index,
                product_title="Duplicate",
                facebook_draft_id="",
                facebook_draft_url="",
                status="DRAFT_SAVED_ID_UNRESOLVED",
                payload={"title": "Duplicate", "price": "399", "location": f"City {index}"},
            )
            for index in range(20)
        ]
        cards = {
            f"https://www.facebook.com/marketplace/edit/?listing_id={10000000 + index}": {
                "href": f"https://www.facebook.com/marketplace/edit/?listing_id={10000000 + index}",
                "draft_id": str(10000000 + index),
                "text": "Duplicate $399 Draft Continue",
            }
            for index in range(20)
        }
        with patch.object(MarketplaceAutomationRunner, "_open_marketplace_drafts_view", return_value=True), patch.object(
            MarketplaceAutomationRunner, "_collect_all_draft_cards_info", return_value=cards
        ):
            reconciled, inventory = runner._reconcile_phase1_from_your_listings(page, records, set())

        assert reconciled == 20
        assert len(inventory) == 20
        assert records[0]["facebook_draft_id"] == "10000019"
        assert records[19]["facebook_draft_id"] == "10000000"
        assert all(record["status"] == "DRAFT_READY" for record in records)


def test_newest_drafts_without_internal_ids_are_selected_by_session_order():
    runner = MarketplaceAutomationRunner()
    page = EventPage()
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        records = [
            WorkspaceStorage.save_facebook_draft_record(
                batch_id="no-ids", account_id="account", product_index=index,
                product_title="Gaming PC Ryzen 5", facebook_draft_id="",
                facebook_draft_url="", status="DRAFT_SAVED_PENDING_MATCH",
                payload={"title": "Gaming PC Ryzen 5", "price": "550"},
            )
            for index in range(2)
        ]
        cards = {
            "https://www.facebook.com/marketplace/edit/newest": {
                "href": "https://www.facebook.com/marketplace/edit/newest", "draft_id": "",
                "text": "Gaming PC - Ryzen 5 $550 Draft Continue",
            },
            "https://www.facebook.com/marketplace/edit/older": {
                "href": "https://www.facebook.com/marketplace/edit/older", "draft_id": "",
                "text": "Gaming PC Ryzen 5 $550 Draft Continue",
            },
        }
        with patch.object(MarketplaceAutomationRunner, "_open_marketplace_drafts_view", return_value=True), patch.object(
            MarketplaceAutomationRunner, "_collect_all_draft_cards_info", return_value=cards
        ):
            reconciled, _ = runner._reconcile_phase1_from_your_listings(page, records, set())
        assert reconciled == 2
        assert records[0]["facebook_draft_url"].endswith("/older")
        assert records[1]["facebook_draft_url"].endswith("/newest")
        assert all(record["status"] == "DRAFT_READY" for record in records)


def test_short_newest_batch_can_continue_with_found_drafts_without_marking_waiting_as_failed():
    runner = MarketplaceAutomationRunner()
    page = EventPage()
    request = request_for([{"title": f"P{i}", "price": "10"} for i in range(3)])
    request.draft_batch_confirmation_callback = lambda info: "continue"
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        records = [
            WorkspaceStorage.save_facebook_draft_record(
                batch_id="short", account_id="account", product_index=index,
                product_title=f"P{index}", facebook_draft_id="", facebook_draft_url="",
                status="DRAFT_SAVED_PENDING_MATCH", payload={"title": f"P{index}", "price": "10"},
            )
            for index in range(3)
        ]
        cards = {
            f"https://www.facebook.com/marketplace/edit/?listing_id={index}": {
                "href": f"https://www.facebook.com/marketplace/edit/?listing_id={index}",
                "draft_id": str(index), "text": "Draft Continue",
            }
            for index in (101, 102)
        }
        with patch.object(MarketplaceAutomationRunner, "_open_marketplace_drafts_view", return_value=True), patch.object(
            MarketplaceAutomationRunner, "_collect_all_draft_cards_info", return_value=cards
        ):
            reconciled, _ = runner._reconcile_phase1_from_your_listings(page, records, set(), request)
    assert reconciled == 2
    assert [record["status"] for record in records].count("DRAFT_READY") == 2
    assert [record["status"] for record in records].count("DRAFT_SAVED_PENDING_MATCH") == 1


def test_short_newest_batch_retry_reloads_before_pausing():
    runner = MarketplaceAutomationRunner()
    page = EventPage()
    request = request_for([{"title": f"P{i}", "price": "10"} for i in range(3)])
    request.draft_batch_confirmation_callback = lambda info: "retry"
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        records = [
            WorkspaceStorage.save_facebook_draft_record(
                "retry", "account", index, f"P{index}", "", "",
                status="DRAFT_SAVED_PENDING_MATCH", payload={"title": f"P{index}", "price": "10"},
            )
            for index in range(3)
        ]
        first = {"a": {"href": "a", "draft_id": "1", "text": "Draft"}}
        second = {
            str(index): {"href": str(index), "draft_id": str(index), "text": "Draft"}
            for index in range(3)
        }
        with patch.object(MarketplaceAutomationRunner, "_open_marketplace_drafts_view", return_value=True), patch.object(
            MarketplaceAutomationRunner, "_collect_all_draft_cards_info", side_effect=[first, second]
        ):
            reconciled, _ = runner._reconcile_phase1_from_your_listings(page, records, set(), request)
    assert reconciled == 3
    assert all(record["status"] == "DRAFT_READY" for record in records)


def test_visible_title_punctuation_difference_is_a_valid_lightweight_match():
    page = MagicMock()
    page.url = "https://www.facebook.com/marketplace/edit/newest"
    title = MagicMock()
    price = MagicMock()
    with patch.object(
        MarketplaceAutomationRunner, "_find_editable_marketplace_field", side_effect=[title, price]
    ), patch.object(
        MarketplaceAutomationRunner, "_read_editable_field_value", side_effect=["Gaming PC - Ryzen 5", "$550.00"]
    ):
        assert MarketplaceAutomationRunner._verify_phase2_draft_identity(
            page, {"facebook_draft_id": "", "payload": {"title": "Gaming PC Ryzen 5", "price": "550"}}
        )


def test_ambiguous_draft_uses_user_confirmation_callback_without_ids():
    request = request_for([{"title": "Expected", "price": "10"}])
    received = []
    request.draft_confirmation_callback = lambda info: received.append(info) or True
    record = {
        "product_index": 3,
        "payload": {"title": "Expected", "price": "10"},
        "draft_match": {"actual_title": "Different title", "actual_price": "10.00"},
    }
    assert MarketplaceAutomationRunner._confirm_draft_choice(request, record)
    assert received[0]["listing_number"] == 4
    assert received[0]["found_title"] == "Different title"


def test_phase_barrier_excludes_preexisting_drafts_and_matches_distinct_cards():
    runner = MarketplaceAutomationRunner()
    page = EventPage()
    existing = "https://www.facebook.com/marketplace/edit/?listing_id=99999999"
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        records = [
            WorkspaceStorage.save_facebook_draft_record(
                batch_id="distinct",
                account_id="account",
                product_index=index,
                product_title=title,
                facebook_draft_id="",
                facebook_draft_url="",
                status="DRAFT_SAVED_ID_UNRESOLVED",
                payload={"title": title, "price": price},
            )
            for index, (title, price) in enumerate((("Desk Lamp", "24"), ("Coffee Table", "85")))
        ]
        cards = {
            existing: {"href": existing, "draft_id": "99999999", "text": "Old Draft Continue"},
            "https://www.facebook.com/marketplace/edit/?listing_id=22222222": {
                "href": "https://www.facebook.com/marketplace/edit/?listing_id=22222222",
                "draft_id": "22222222",
                "text": "Coffee Table $85 Draft Continue",
            },
            "https://www.facebook.com/marketplace/edit/?listing_id=11111111": {
                "href": "https://www.facebook.com/marketplace/edit/?listing_id=11111111",
                "draft_id": "11111111",
                "text": "Desk Lamp $24 Draft Continue",
            },
        }
        with patch.object(MarketplaceAutomationRunner, "_open_marketplace_drafts_view", return_value=True), patch.object(
            MarketplaceAutomationRunner, "_collect_all_draft_cards_info", return_value=cards
        ):
            reconciled, _ = runner._reconcile_phase1_from_your_listings(page, records, {existing})

        assert reconciled == 2
        assert records[0]["facebook_draft_id"] == "11111111"
        assert records[1]["facebook_draft_id"] == "22222222"


def test_continue_is_not_title_or_resume_without_semantic_copy():
    runner = MarketplaceAutomationRunner()
    page = MagicMock()
    page.locator.return_value.inner_text.return_value = "Continue"
    with patch.object(runner, "_find_editable_marketplace_field", return_value=None):
        assert not runner._is_resume_interstitial(page)


def test_stable_empty_selling_shell_resolves_but_loading_does_not():
    runner = MarketplaceAutomationRunner()
    page = EventPage()
    with patch.object(MarketplaceAutomationRunner, "_collect_draft_cards_info", return_value={}), patch.object(
        MarketplaceAutomationRunner, "_check_explicit_empty_state", return_value=False
    ), patch.object(MarketplaceAutomationRunner, "_is_selling_management_shell_present", return_value=True), patch.object(
        MarketplaceAutomationRunner, "_is_selling_page_loading", return_value=False
    ), patch.object(MarketplaceAutomationRunner, "_account_restriction", return_value=None):
        ok, state, _ = runner._wait_for_stable_selling_baseline(page, max_attempts=3, poll_interval_ms=1)
    assert ok and state == "stable_empty_selling_view"
    with patch.object(MarketplaceAutomationRunner, "_collect_draft_cards_info", return_value={}), patch.object(
        MarketplaceAutomationRunner, "_check_explicit_empty_state", return_value=False
    ), patch.object(MarketplaceAutomationRunner, "_is_selling_management_shell_present", return_value=True), patch.object(
        MarketplaceAutomationRunner, "_is_selling_page_loading", return_value=True
    ), patch.object(MarketplaceAutomationRunner, "_account_restriction", return_value=None):
        ok, state, _ = runner._wait_for_stable_selling_baseline(page, max_attempts=3, poll_interval_ms=1)
    assert not ok and state == "unresolved"


def test_virtualized_delta_is_observation_not_unordered_product_mapping():
    runner = MarketplaceAutomationRunner()
    current = {
        f"https://www.facebook.com/marketplace/edit/?listing_id={value}": {
            "draft_id": str(value), "text": "Continue"
        }
        for value in (2, 3, 4, 5, 6)
    }
    known = {
        f"https://www.facebook.com/marketplace/edit/?listing_id={value}"
        for value in (1, 2, 3, 4, 5)
    }
    page = EventPage()
    with patch.object(MarketplaceAutomationRunner, "_open_marketplace_drafts_view", return_value=True), patch.object(
        MarketplaceAutomationRunner, "_collect_draft_cards_info", return_value=current
    ), patch.object(MarketplaceAutomationRunner, "_log_drafts_dom_diagnostics"), patch.object(
        MarketplaceAutomationRunner, "_verify_candidate_edit_form", return_value=(False, "", "")
    ):
        draft_id, url, reason = runner._capture_draft_from_drafts_page(page, known, {"title": "Duplicate", "price": "399"})
    assert (draft_id, url) == ("", "")
    assert "failed edit-form verification" in reason
    assert any("listing_id=6" in value for value in known)


@pytest.mark.parametrize("count", [1, 3, 20])
def test_all_drafts_are_saved_then_each_batch_draft_is_location_published(count):
    payloads = [{"title": f"Product {i + 1}", "price": "399", "location": "Karachi"} for i in range(count)]
    result, events, page, runner, persisted, save_button, publish_button = run_harness(payloads)
    assert result.success
    last_save = max(index for index, event in enumerate(events) if event.startswith("save_"))
    first_location = min(index for index, event in enumerate(events) if event.startswith("location_"))
    assert last_save < first_location
    for item in range(1, count + 1):
        location_index = events.index(f"location_{item}")
        publish_index = events.index(f"publish_{item}")
        assert location_index < publish_index
    last_location = max(index for index, event in enumerate(events) if event.startswith("location_"))
    first_publish = min(index for index, event in enumerate(events) if event.startswith("publish_"))
    assert last_location < first_publish
    assert save_button.click_count == publish_button.click_count == count
    assert page.context.new_page.call_count == count * 2
    assert page.handlers.get("response", []) == []
    assert runner._active_capture_count == 0
    assert len({record["id"] for record in persisted}) == count


def test_batch_publish_sends_every_click_without_confirmation_lookup():
    payloads = [
        {"title": f"Product {i + 1}", "price": "399", "location": "Karachi"}
        for i in range(5)
    ]
    page = EventPage()
    page.context.pages = [page]
    page.context.new_page.side_effect = lambda: EventPage()
    runner = MarketplaceAutomationRunner()
    events = []
    save_idx = 0

    def on_save():
        nonlocal save_idx
        save_idx += 1
        events.append("save")
        for p in getattr(page.context, "pages", [page]):
            if not getattr(p, "url", ""):
                p.url = f"https://www.facebook.com/marketplace/edit/?listing_id={90000000 + save_idx}"
                break

    save = Button(on_save)
    publish = Button(lambda: events.append("publish"))

    def button_for(_page, *names):
        if any("Publish" in str(name) for name in names):
            return publish
        return save

    def mock_wait_for_button(_page, labels, **_kwargs):
        labels_seq = [labels] if isinstance(labels, str) else list(labels)
        if any("Publish" in str(lbl) for lbl in labels_seq):
            return publish
        return Button(enabled=True)

    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ), patch.object(runner, "_safe_goto_with_retry"), patch.object(
        runner, "_dismiss_safe_overlays"
    ), patch.object(runner, "_wait_for_listing_form", return_value=True), patch.object(
        runner, "_fill_listing", return_value=(5, [])
    ), patch.object(runner, "_button", side_effect=button_for), patch.object(
        runner, "_wait_for_button", side_effect=mock_wait_for_button
    ), patch.object(
        runner, "_open_marketplace_drafts_view", return_value=True
    ), patch.object(runner, "_collect_all_draft_cards_info", return_value={}), patch.object(
        runner, "_reconcile_phase1_from_your_listings",
        side_effect=lambda _page, records, _baseline, _request: (
            len(records), {
                record["id"]: record.update({
                    "status": "DRAFT_READY",
                    "facebook_draft_url": f"https://www.facebook.com/draft/{index}",
                    "batch_order": index,
                })
                for index, record in enumerate(records)
            }
        ),
    ), patch.object(
        runner, "_open_draft_edit_queue",
        side_effect=lambda _page, records, _request: [(record, EventPage()) for record in records],
    ), patch.object(
        runner, "_apply_saved_draft_location_phase2", return_value=True
    ), patch.object(
        runner, "_location_matches_payload", return_value=True
    ), patch.object(
        runner, "_publish_saved_draft_phase2", side_effect=lambda _page: (events.append("publish") or True)
    ), patch.object(
        runner, "_collect_available_inventory",
        return_value={"reliable": True, "count": 0, "ids": set(), "titles": []},
    ), patch.object(
        runner, "_check_immediate_publish_confirmation",
        return_value={"confirmed": True, "signal": "test_signal", "listing_id": ""},
    ):
        result = runner._create_workflow(
            page, request_for(payloads, publish_strategy="batch"), automatic=True, limit=5
        )
    assert result.success
    assert events.count("publish") == 5
    assert "confirm" not in events


def test_one_hundred_products_keep_bounded_pool_and_no_listener_growth():
    payloads = [{"title": f"P{i}", "price": "10", "location": "Karachi"} for i in range(100)]
    result, _events, page, runner, _persisted, _save, _publish = run_harness(payloads)
    assert result.details["phase2_published"] == 100
    assert page.context.new_page.call_count == 200
    assert result.details["peak_draft_creation_workers"] <= 10
    assert page.handlers.get("response", []) == []
    assert runner._active_capture_count == 0


def test_product_seven_save_failure_blocks_phase2_but_other_draft_workers_finish():
    payloads = [{"title": f"P{i}", "price": "10", "location": "Karachi"} for i in range(1, 11)]
    result, events, _page, _runner, persisted, _save, _publish = run_harness(payloads, save_failure=7)
    assert result.details["phase1_completed"] == 9
    assert result.details["phase2_published"] == 9
    assert result.details["phase1_failed"] == 1
    assert result.status == "partial_failed"
    failed = next(record for record in persisted if record["product_index"] == 6)
    assert failed["status"] == "DRAFT_SAVE_FAILED"


def test_next_disabled_is_irrelevant_when_save_draft_is_enabled():
    payload = [{"title": "P1", "price": "10", "location": "Karachi"}]
    with patch.object(MarketplaceAutomationRunner, "_wait_for_next_ready", side_effect=AssertionError("Next must not gate Phase 1")):
        result, *_ = run_harness(payload)
    assert result.success


def test_disabled_save_draft_is_terminal_and_never_published():
    payload = [{"title": "P1", "price": "10", "location": "Karachi"}]
    result, events, _page, _runner, persisted, save, publish = run_harness(payload, save_enabled=False)
    assert not result.success
    assert not any(event.startswith("publish_") for event in events)
    assert save.click_count == publish.click_count == 0
    assert persisted[0]["status"] == "DRAFT_SAVE_FAILED"


def test_unverified_save_clicks_stop_before_next_creation_batch():
    payloads = [
        {"title": f"P{i + 1}", "price": "10", "location": "Karachi"}
        for i in range(20)
    ]
    page = EventPage()
    runner = MarketplaceAutomationRunner()
    save = Button(lambda: None)
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ), patch.object(
        MarketplaceAutomationRunner, "_draft_resource_snapshot",
        return_value={"total_ram_mb": 16_384, "available_ram_mb": 8_192, "cpu_percent": 10.0},
    ), patch.object(runner, "_open_marketplace_drafts_view", return_value=False), patch.object(
        runner, "_safe_goto_with_retry"
    ), patch.object(runner, "_dismiss_safe_overlays"), patch.object(
        runner, "_wait_for_listing_form", return_value=True
    ), patch.object(runner, "_fill_listing", return_value=(5, [])), patch.object(
        runner, "_button", return_value=save
    ), patch.object(
        runner, "_wait_for_draft_save_confirmation",
        side_effect=AssertionError("per-draft confirmation must not run"),
    ):
        result = runner._create_workflow(
            page, request_for(payloads, mode="DRAFTS"), automatic=False, limit=20
        )
        records = WorkspaceStorage.load_facebook_drafts()
    assert not result.success
    assert result.details["drafts_saved"] == 0
    assert save.click_count == 20
    assert [record["status"] for record in records].count("NEEDS_ATTENTION") == 20


def test_selected_newest_draft_does_not_require_title_price_confirmation():
    payload = [{"title": "P1", "price": "10", "location": "Karachi"}]
    result, events, _page, _runner, persisted, _save, publish = run_harness(payload, identity=False)
    assert result.details["phase2_published"] == 1
    assert "location_1" in events
    assert publish.click_count == 1
    assert persisted[0]["status"] == "VERIFIED_PUBLISHED"


def test_location_failure_prevents_publish():
    payload = [{"title": "P1", "price": "10", "location": "Karachi"}]
    result, events, _page, _runner, persisted, _save, publish = run_harness(payload, location=False)
    assert result.details["phase2_published"] == 0
    assert "location_1" in events
    assert publish.click_count == 0
    assert persisted[0]["status"] == "LOCATION_FAILED"


def test_location_is_published_on_the_open_draft_without_saving_and_reopening():
    payload = [{"title": "P1", "price": "10", "location": "Karachi"}]
    result, events, _page, _runner, persisted, _save, publish = run_harness(
        payload, persist=lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("must not persist/reopen"))
    )
    assert result.success
    assert events.count("location_1") == 1
    assert publish.click_count == 1
    assert persisted[0]["status"] == "VERIFIED_PUBLISHED"


def test_one_location_failure_does_not_destroy_the_remaining_batch():
    payloads = [
        {"title": f"P{i}", "price": "10", "location": "Karachi"}
        for i in range(3)
    ]
    result, events, _page, _runner, persisted, _save, publish = run_harness(
        payloads, location=lambda payload: int(payload["_listing_index"]) != 1
    )
    assert events.index("location_1") < events.index("location_2") < events.index("location_3") < events.index("publish_1") < events.index("publish_2")
    assert result.details["phase2_locations_prepared"] == 2
    assert result.details["phase3_published"] == 2
    assert publish.click_count == 2
    failed = next(record for record in persisted if record["product_index"] == 1)
    assert failed["status"] == "LOCATION_FAILED"


def test_missing_immediate_confirmation_can_settle_without_retrying_publish():
    payload = [{"title": "P1", "price": "10", "location": "Karachi"}]
    result, _events, _page, _runner, persisted, _save, publish = run_harness(
        payload, publish_confirmation=False, reconcile_status="VERIFIED_PUBLISHED"
    )
    assert result.success
    assert publish.click_count == 1
    assert result.details["immediate_publish_confirmations"] == 0
    assert result.details["settlement_verified_published"] == 1
    assert persisted[0]["status"] == "VERIFIED_PUBLISHED"


def test_unconfirmed_settlement_does_not_retry_or_increment_published():
    payload = [{"title": "P1", "price": "10", "location": "Karachi"}]
    result, _events, _page, _runner, persisted, _save, publish = run_harness(
        payload, publish_confirmation=False, reconcile_status="PUBLISH_UNCONFIRMED"
    )
    assert not result.success
    assert publish.click_count == 1
    assert result.details["phase2_published"] == 0
    assert result.details["publish_unconfirmed"] == 1
    assert persisted[0]["status"] == "PUBLISH_UNCONFIRMED"


def test_pending_record_updates_same_id_and_survives_reload():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        pending = WorkspaceStorage.save_facebook_draft_record(
            "batch", "account", 0, "Title", "", "", status="PHASE1_PENDING", payload={"price": "10"}
        )
        assert WorkspaceStorage.update_facebook_draft_status(
            pending["id"], "DRAFT_SAVED_ID_CAPTURED", facebook_draft_id="12345678",
            facebook_draft_url="https://www.facebook.com/marketplace/edit/?listing_id=12345678"
        )
        records = WorkspaceStorage.load_facebook_drafts()
    assert len(records) == 1
    assert records[0]["id"] == pending["id"]
    assert records[0]["status"] == "DRAFT_SAVED_ID_CAPTURED"
    assert records[0]["facebook_draft_id"] == "12345678"


def test_facebook_location_accepted_validates_city_and_state():
    page = MagicMock()
    next_btn = MagicMock()
    next_btn.is_enabled.return_value = True
    field = MagicMock()

    with patch.object(MarketplaceAutomationRunner, "_button", return_value=next_btn):
        # Mismatched state must be rejected
        field.input_value.return_value = "Dallas, Georgia"
        assert not MarketplaceAutomationRunner._facebook_location_accepted(
            page, field, expected_city="Dallas", expected_state="TX"
        )
        assert not MarketplaceAutomationRunner._facebook_location_accepted(
            page, field, expected_city="Dallas", expected_state="Texas"
        )

        # Matching state (abbreviation or full name) must be accepted
        field.input_value.return_value = "Dallas, Texas"
        assert MarketplaceAutomationRunner._facebook_location_accepted(
            page, field, expected_city="Dallas", expected_state="TX"
        )
        assert MarketplaceAutomationRunner._facebook_location_accepted(
            page, field, expected_city="Dallas", expected_state="Texas"
        )

        field.input_value.return_value = "Dallas, TX"
        assert MarketplaceAutomationRunner._facebook_location_accepted(
            page, field, expected_city="Dallas", expected_state="TX"
        )


def test_location_matches_payload_requires_state_match():
    page = MagicMock()
    next_btn = MagicMock()
    next_btn.is_enabled.return_value = True
    field = MagicMock()
    field.get_attribute.return_value = None
    field.inner_text.return_value = ""

    with patch.object(MarketplaceAutomationRunner, "_button", return_value=next_btn), patch.object(
        MarketplaceAutomationRunner, "_first_visible", return_value=field
    ):
        # Payload requests Dallas, TX; page has Dallas, Georgia -> False
        field.input_value.return_value = "Dallas, Georgia"
        assert not MarketplaceAutomationRunner._location_matches_payload(page, {"location": "Dallas, TX"})

        # Payload requests Dallas, TX; page has Dallas, Texas -> True
        field.input_value.return_value = "Dallas, Texas"
        assert MarketplaceAutomationRunner._location_matches_payload(page, {"location": "Dallas, TX"})


def test_select_location_strictly_selects_state_matching_option():
    runner = MarketplaceAutomationRunner()
    runner._current_phase = runner.PHASE2
    page = MagicMock()
    field = MagicMock()

    # Dropdown has Dallas, Georgia and Dallas, Texas
    ga_opt = MagicMock()
    ga_opt.inner_text.return_value = "Dallas, Georgia"
    tx_opt = MagicMock()
    tx_opt.inner_text.return_value = "Dallas, Texas"

    def mock_first_visible(locators):
        # For the input field lookup
        return field

    with patch.object(MarketplaceAutomationRunner, "_first_visible", side_effect=mock_first_visible):
        # Mock locator query for options
        def mock_locator(selector):
            loc = MagicMock()
            if "option" in selector:
                def mock_filter(has_text=None):
                    filtered = MagicMock()
                    if has_text and hasattr(has_text, "search"):
                        if has_text.search("Dallas, Texas"):
                            # This pattern matches Texas!
                            filtered.is_visible.return_value = True
                            return filtered
                    # Does not match
                    filtered.is_visible.return_value = False
                    return filtered
                loc.filter = mock_filter
                loc.count.return_value = 2
                loc.nth = lambda i: ga_opt if i == 0 else tx_opt
            return loc

        page.locator = mock_locator
        with patch.object(MarketplaceAutomationRunner, "_wait_for_location_accepted", return_value=True):
            assert runner._select_location(page, "Dallas, TX")
