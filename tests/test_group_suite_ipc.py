"""Unit tests for Group Suite, Hunting Radar scan, and AI Video Studio IPC endpoints."""

from fbmarketsuite.automation.group_poster import GroupPosterService
from fbmarketsuite.automation.client_hunting_radar import ClientHuntingRadarService
from fbmarketsuite.services.ai_video_studio import AIVideoStudioService


def test_group_poster_joined_groups_and_member_parser():
    svc = GroupPosterService.get_instance()
    # Member parser
    assert svc.parse_member_count("15.4K members") == 15400
    assert svc.parse_member_count("1.2M members") == 1200000
    assert svc.parse_member_count("750 members") == 750

    # Record joined group
    rec = svc.record_joined_group(
        group_url="https://facebook.com/groups/testnetwork",
        group_name="Test Network Group",
        member_count=25000,
        is_public=True,
        status="joined",
    )
    assert rec["group_name"] == "Test Network Group"
    assert rec["member_count"] == 25000

    groups = svc.list_joined_groups()
    assert any(g["group_name"] == "Test Network Group" for g in groups)


def test_admin_question_solver():
    svc = GroupPosterService.get_instance()
    questions = [
        "Do you agree to follow the group rules?",
        "What city or location are you from?",
        "Are you a real human or a bot?",
        "Why do you want to join this group?",
    ]
    answers = svc.solve_admin_questions(questions)
    assert len(answers) == 4
    assert "agree to follow all group rules" in answers[0]
    assert "local resident" in answers[1]
    assert "real person" in answers[2]
    assert "connect with local buyers" in answers[3]


def test_client_hunting_radar_scan_and_admin_protection():
    radar = ClientHuntingRadarService.get_instance()
    # Register an admin
    radar.register_admin("Jane Doe")
    assert radar.is_protected_admin("Jane Doe") is True

    # High intent inquiry
    has_intent, snippet = radar.evaluate_text_intent("ISO: Looking for a reliable car in Dallas")
    assert has_intent is True
    assert snippet.lower() in ["iso", "looking for"]

    # Admin lead should be skipped
    lead_admin = radar.add_hunted_lead(
        source_type="group_post",
        author_name="Jane Doe",
        author_profile_url="https://facebook.com/janedoe",
        source_context="Dallas Marketplace",
        snippet="ISO: Need a car",
        niche_keyword="Car",
    )
    assert lead_admin is None

    # Valid buyer lead
    lead_buyer = radar.add_hunted_lead(
        source_type="group_post",
        author_name="Robert Smith",
        author_profile_url="https://facebook.com/robertsmith",
        source_context="Dallas Marketplace",
        snippet="ISO: Looking for a reliable car in Dallas",
        niche_keyword="Car",
    )
    assert lead_buyer is not None
    assert lead_buyer["author_name"] == "Robert Smith"
    assert "Robert" in lead_buyer["generated_pitch"]
