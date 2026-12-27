"""Controlled adaptive Phase-1 draft creation pool invariants."""

from unittest.mock import patch

from fbmarketsuite.automation.runner import MarketplaceAutomationRunner
from fbmarketsuite.storage.settings_storage import SettingsStorage
from tests.test_two_phase_runner import run_harness


HEALTHY = {
    "total_ram_mb": 32 * 1024,
    "available_ram_mb": 16 * 1024,
    "cpu_percent": 20.0,
}


def products(count: int) -> list[dict]:
    return [
        {"title": f"P{index + 1}", "price": "10", "location": "Harrisburg"}
        for index in range(count)
    ]


def test_default_creation_pool_starts_at_five_and_caps_at_ten():
    assert SettingsStorage.DEFAULT_SETTINGS["draft_creation_batch_size"] == 5
    assert SettingsStorage.DEFAULT_SETTINGS["max_draft_creation_concurrency"] == 10
    with patch.object(
        MarketplaceAutomationRunner, "_draft_resource_snapshot", return_value=HEALTHY
    ):
        assert MarketplaceAutomationRunner._initial_draft_creation_limit({}, 20) == 5
        assert MarketplaceAutomationRunner._initial_draft_creation_limit(
            {"draft_creation_batch_size": 99, "max_draft_creation_concurrency": 99}, 40
        ) == 10


def test_healthy_twenty_item_run_ramps_conservatively_5_7_8():
    with patch.object(
        MarketplaceAutomationRunner, "_draft_resource_snapshot", return_value=HEALTHY
    ):
        result, _events, page, _runner, _persisted, save, publish = run_harness(
            products(20)
        )
    assert result.success
    assert [batch["opened"] for batch in result.details["draft_creation_batches"]] == [5, 7, 8]
    assert result.details["peak_draft_creation_workers"] == 8
    assert result.details["peak_draft_creation_workers"] <= 10
    assert save.click_count == publish.click_count == 20
    assert len(page.context.pages) <= 1


def test_resource_pressure_can_reduce_creation_below_five():
    constrained = {
        "total_ram_mb": 16 * 1024,
        "available_ram_mb": 2500,
        "cpu_percent": 92.0,
    }
    with patch.object(
        MarketplaceAutomationRunner, "_draft_resource_snapshot", return_value=constrained
    ):
        assert MarketplaceAutomationRunner._initial_draft_creation_limit({}, 20) == 1
        assert MarketplaceAutomationRunner._next_draft_creation_limit(
            10, 10, batch_attempted=10, batch_verified=10,
            navigation_failures=0, tab_crashes=0, average_seconds=10.0,
        ) == 1


def test_unreliable_batch_throttles_and_never_ramps():
    with patch.object(
        MarketplaceAutomationRunner, "_draft_resource_snapshot", return_value=HEALTHY
    ):
        assert MarketplaceAutomationRunner._next_draft_creation_limit(
            10, 10, batch_attempted=10, batch_verified=9,
            navigation_failures=0, tab_crashes=0, average_seconds=10.0,
        ) == 5
        assert MarketplaceAutomationRunner._next_draft_creation_limit(
            7, 10, batch_attempted=7, batch_verified=7,
            navigation_failures=1, tab_crashes=0, average_seconds=10.0,
        ) == 5


def test_phase_one_never_passes_location_to_listing_filler():
    seen = []

    def fill_without_location(_page, _payload, include_location=True):
        seen.append(include_location)
        return 5, []

    with patch.object(
        MarketplaceAutomationRunner, "_draft_resource_snapshot", return_value=HEALTHY
    ):
        result, *_ = run_harness(products(5), fill_listing=fill_without_location)
    assert result.success
    assert seen == [False] * 5


def test_ready_workers_are_processed_before_slower_tabs():
    class ReadyPage:
        def __init__(self, ready):
            self.ready = ready

        def locator(self, _selector):
            return None

        def wait_for_timeout(self, _milliseconds):
            self.ready = True

    slow = ReadyPage(False)
    fast = ReadyPage(True)
    workers = [
        {"page": slow, "payload": {"_listing_kind": "item"}, "index": 0},
        {"page": fast, "payload": {"_listing_kind": "item"}, "index": 1},
    ]
    with patch.object(
        MarketplaceAutomationRunner, "_account_restriction", return_value=None
    ), patch.object(
        MarketplaceAutomationRunner, "_field",
        side_effect=lambda page, _name: object() if page.ready else None,
    ):
        ordered = MarketplaceAutomationRunner._ready_order_draft_workers(workers)
    assert [worker["index"] for worker in ordered] == [1, 0]
