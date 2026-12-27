from fbmarketsuite.services.resource_scheduler import ResourceScheduler


def test_16gb_plan_allows_two_profiles_and_ten_review_tabs():
    plan = ResourceScheduler.plan(20, memory=(16 * 1024, 12 * 1024))
    assert plan.profile_slots == 2
    assert plan.review_tab_limit == 10
    assert plan.publish_slots == 1


def test_24gb_plan_allows_three_profiles_and_fifteen_review_tabs():
    plan = ResourceScheduler.plan(20, memory=(24 * 1024, 18 * 1024))
    assert plan.profile_slots == 3
    assert plan.review_tab_limit == 15


def test_32gb_plan_allows_four_profiles_and_twenty_review_tabs():
    plan = ResourceScheduler.plan(20, memory=(32 * 1024, 24 * 1024))
    assert plan.profile_slots == 4
    assert plan.review_tab_limit == 20


def test_64gb_plan_allows_eight_profiles_but_publish_remains_serial():
    plan = ResourceScheduler.plan(20, memory=(64 * 1024, 52 * 1024))
    assert plan.profile_slots == 8
    assert plan.review_tab_limit == 20
    assert plan.publish_slots == 1


def test_low_available_memory_reduces_profile_slots():
    plan = ResourceScheduler.plan(8, memory=(64 * 1024, 6 * 1024))
    assert plan.profile_slots == 1
