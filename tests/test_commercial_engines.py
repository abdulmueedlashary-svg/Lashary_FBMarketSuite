import time
from fbmarketsuite.automation.pay_per_call_runner import PayPerCallService, PPC_NICHES
from fbmarketsuite.automation.group_poster import GroupPosterService
from fbmarketsuite.automation.client_hunting_radar import ClientHuntingRadarService
from fbmarketsuite.automation.ghosting_radar import GhostingRadarService
from fbmarketsuite.automation.lead_recovery import LeadRecoveryService
from fbmarketsuite.services.telegram_bot_service import TelegramBotService


def test_ppc_niches_and_campaigns():
    svc = PayPerCallService.get_instance()
    niches = svc.list_niches()
    assert len(niches) >= 5
    assert any(n["niche_id"] == "auto_insurance" for n in niches)
    assert any(n["niche_id"] == "aca_healthcare" for n in niches)
    assert any(n["niche_id"] == "solar" for n in niches)

    camp = svc.create_campaign(
        niche_id="auto_insurance",
        name="Texas Auto Relief Test",
        phone_numbers=["8005550199", "8885550299"],
        target_locations=["Dallas, TX", "Houston, TX"],
    )
    assert camp["id"].startswith("ppc_")
    assert camp["name"] == "Texas Auto Relief Test"

    # Test ad generation
    ad = svc.generate_listing_ad("auto_insurance", camp["id"], "Dallas, TX")
    assert "Dallas" in ad["title"]
    assert "Free Consultation" in ad["description"]
    assert ad["price"] == "0"

    # Test call recording
    record = svc.record_call_event(camp["id"], "2145550111", duration_secs=95)
    assert record["qualified"] is True
    assert record["payout_usd"] >= 40.0

    summary = svc.get_summary_metrics()
    assert summary["total_calls"] >= 1
    assert summary["total_revenue_usd"] >= 40.0


def test_group_poster_and_admin_questions():
    svc = GroupPosterService.get_instance()
    questions = [
        "Do you agree to abide by all community guidelines and no spam?",
        "Where are you located?",
        "Why do you want to join this group?",
    ]
    answers = svc.solve_admin_questions(questions)
    assert len(answers) == 3
    assert "agree to follow all group rules" in answers[0].lower()
    assert "local resident" in answers[1].lower()

    post = svc.record_new_post(
        account_id="acc_1",
        group_url="https://facebook.com/groups/test",
        group_name="Dallas Buy & Sell",
        post_text="Auto insurance quotes available",
        composer_type="discussion",
    )
    assert post["id"].startswith("gp_")
    bumped = svc.mark_post_bumped(post["id"])
    assert bumped is True


def test_client_hunting_radar():
    svc = ClientHuntingRadarService.get_instance()
    has_intent, snippet = svc.evaluate_text_intent("ISO a reliable roofer in north dallas for storm repair")
    assert has_intent is True
    assert snippet == "iso"

    has_poach, p_snippet = svc.evaluate_poach_intent("Is this still available? Can pick up today")
    assert has_poach is True

    # Register admin
    svc.register_admin("Jane GroupAdmin")
    assert svc.is_protected_admin("Jane GroupAdmin") is True
    assert svc.is_protected_admin("John Buyer") is False

    lead = svc.add_hunted_lead(
        source_type="group_post",
        author_name="John Buyer",
        author_profile_url="https://facebook.com/buyer1",
        source_context="Dallas Classifieds",
        snippet="looking for cheap car insurance",
        niche_keyword="car insurance",
    )
    assert lead is not None
    assert lead["author_name"] == "John Buyer"

    # Admin check stops lead creation
    admin_lead = svc.add_hunted_lead(
        source_type="group_post",
        author_name="Jane GroupAdmin",
        author_profile_url="https://facebook.com/admin1",
        source_context="Dallas Classifieds",
        snippet="looking for recommendations",
        niche_keyword="services",
    )
    assert admin_lead is None


def test_ghosting_radar():
    svc = GhostingRadarService.get_instance()
    audit = svc.record_audit(
        listing_id="list_123",
        title="2020 Honda Civic EX",
        account_id="acc_test",
        location="Austin, TX",
        is_indexed=False,
    )
    assert audit["status"] == "GHOSTED_SHADOWBANNED"

    rem = svc.remediate_ghosted_listing("list_123")
    assert rem["ok"] is True
    assert "Mint Condition" in rem["new_title"] or "(New)" in rem["new_title"]


def test_lead_recovery():
    svc = LeadRecoveryService.get_instance()
    thread = svc.register_or_update_lead(
        thread_id="th_999",
        account_id="acc_1",
        buyer_name="Michael Scott",
        product_title="Office Paper Bundles Ultra High Quality",
    )
    assert thread["thread_id"] == "th_999"
    assert thread["buyer_name"] == "Michael Scott"

    # Verify copy generator
    msg1 = svc._generate_touch_copy(1, "Michael", "Office Paper")
    assert "Michael" in msg1
    assert "still looking" in msg1


def test_telegram_bot_service():
    svc = TelegramBotService.get_instance()
    # Should safely return not configured if no token in env/settings
    res = svc.test_connection()
    assert "ok" in res
