"""Unit tests for AnalyticsService."""

import pytest
from unittest.mock import patch
from fbmarketsuite.services.analytics_service import AnalyticsService


@pytest.fixture(autouse=True)
def clean_analytics_storage(tmp_path):
    temp_file = tmp_path / "test_analytics.json"
    with patch("fbmarketsuite.services.analytics_service.LocalStorage.load_json") as mock_load, \
         patch("fbmarketsuite.services.analytics_service.LocalStorage.save_json") as mock_save:
        store = {}

        def _fake_load(filename):
            return dict(store.get(filename, {}))

        def _fake_save(filename, data):
            store[filename] = dict(data)

        mock_load.side_effect = _fake_load
        mock_save.side_effect = _fake_save
        yield


def test_record_event_and_daily_metrics():
    AnalyticsService.record_event(AnalyticsService.EVENT_LISTING_PUBLISHED, 3, account_id="acc_1")
    AnalyticsService.record_event(AnalyticsService.EVENT_VIEW, 50, account_id="acc_1")
    AnalyticsService.record_event(AnalyticsService.EVENT_INQUIRY, 5, account_id="acc_1")
    AnalyticsService.record_event(AnalyticsService.EVENT_PHONE_CAPTURED, 2, account_id="acc_1")

    metrics = AnalyticsService.get_daily_metrics(days=7)
    assert len(metrics) == 7
    today_metric = metrics[-1]
    assert today_metric["listings_published"] == 3
    assert today_metric["views"] == 50
    assert today_metric["inquiries"] == 5
    assert today_metric["phones_captured"] == 2
    assert today_metric["conversion_rate_pct"] == 10.0  # 5 / 50 * 100


def test_summary_and_growth_calc():
    AnalyticsService.record_event(AnalyticsService.EVENT_VIEW, 100)
    AnalyticsService.record_event(AnalyticsService.EVENT_INQUIRY, 20)
    AnalyticsService.record_event(AnalyticsService.EVENT_PHONE_CAPTURED, 8)

    summary = AnalyticsService.get_summary(days=30)
    assert summary["total_views"] == 100
    assert summary["total_inquiries"] == 20
    assert summary["total_phones_captured"] == 8
    assert summary["phone_capture_rate_pct"] == 40.0  # 8 / 20 * 100
    assert summary["view_to_lead_rate_pct"] == 20.0   # 20 / 100 * 100


def test_account_performance_lookup():
    AnalyticsService.record_event(AnalyticsService.EVENT_LISTING_PUBLISHED, 4, account_id="seller_vip")
    perf = AnalyticsService.get_account_performance("seller_vip")
    assert perf["listing_published"] == 4

    missing_perf = AnalyticsService.get_account_performance("non_existent")
    assert missing_perf["listing_published"] == 0


def test_seed_initial_demo():
    seeded = AnalyticsService.seed_initial_demo_if_empty()
    assert seeded is True
    summary = AnalyticsService.get_summary(days=30)
    assert summary["total_views"] > 0
    assert summary["total_inquiries"] > 0
