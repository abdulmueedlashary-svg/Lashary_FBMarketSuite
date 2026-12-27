"""Tests for ResourceScheduler turbo mass concurrency scaling."""

from fbmarketsuite.services.resource_scheduler import ResourceScheduler


def test_standard_plan_preserves_conservative_defaults():
    plan = ResourceScheduler.plan(20, memory=(16 * 1024, 12 * 1024), turbo_concurrency=False)
    assert plan.profile_slots == 2
    assert plan.turbo_mode is False


def test_turbo_concurrency_allows_10_plus_profiles():
    # 16GB total RAM, 10GB available
    plan = ResourceScheduler.plan(12, memory=(16 * 1024, 10 * 1024), turbo_concurrency=True)
    assert plan.profile_slots >= 10
    assert plan.turbo_mode is True
    assert plan.review_tab_limit == 25


def test_turbo_concurrency_caps_at_safe_maximum():
    # 64GB machine requesting 30 profiles
    plan = ResourceScheduler.plan(30, memory=(64 * 1024, 50 * 1024), turbo_concurrency=True)
    assert plan.profile_slots == 16
    assert plan.turbo_mode is True
