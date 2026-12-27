import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from PySide6.QtWidgets import QApplication

from fbmarketsuite.services.ai_reply_service import AIReplyService
from fbmarketsuite.storage.auto_reply_storage import AutoReplyStorage
from fbmarketsuite.storage.database import Database
from fbmarketsuite.automation.auto_reply_runner import AutoReplyRunner
from fbmarketsuite.ui.core.auto_reply_page import AutoReplyPage


def test_auto_reply_storage_defaults_and_roundtrip():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        settings = AutoReplyStorage.load_settings()
        assert settings["enabled"] is False
        assert settings["max_replies_per_hour"] == 20
        assert settings["buyer_cooldown_seconds"] == 30
        assert "custom_instructions" in settings

        # Save custom settings
        settings["max_replies_per_hour"] = 45
        settings["custom_instructions"] = "Always ask for customer phone number."
        assert AutoReplyStorage.save_settings(settings)

        reloaded = AutoReplyStorage.load_settings()
        assert reloaded["max_replies_per_hour"] == 45
        assert reloaded["custom_instructions"] == "Always ask for customer phone number."


def test_auto_reply_storage_rate_limiting_and_deduplication():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        acc_id = "acc_101"
        thread_id = "thread_999"

        # Initially can reply
        assert AutoReplyStorage.can_reply_account(acc_id, max_per_hour=2) is True
        assert AutoReplyStorage.can_reply_buyer(thread_id, cooldown_seconds=60) is True
        assert AutoReplyStorage.has_replied_to_message(thread_id, "Is this available?") is False

        # Record first interaction
        AutoReplyStorage.record_interaction(
            account_id=acc_id,
            account_name="Profile 1",
            customer_name="John Doe",
            thread_id=thread_id,
            listing_title="iPhone 13",
            customer_message="Is this available?",
            reply_text="Yes, it is available!",
            status="SENT",
        )

        # Now deduplication prevents duplicate replies to exact same message
        assert AutoReplyStorage.has_replied_to_message(thread_id, "Is this available?") is True
        assert AutoReplyStorage.has_replied_to_message(thread_id, "Different message") is False

        # Cooldown prevents immediate follow-up to same thread
        assert AutoReplyStorage.can_reply_buyer(thread_id, cooldown_seconds=60) is False

        # Record second interaction for same account with different buyer/thread
        AutoReplyStorage.record_interaction(
            account_id=acc_id,
            account_name="Profile 1",
            customer_name="Jane Smith",
            thread_id="thread_888",
            listing_title="iPhone 13",
            customer_message="Where are you located?",
            reply_text="We are located downtown.",
            status="SENT",
        )

        # Now hourly limit of 2 is reached for this account
        assert AutoReplyStorage.can_reply_account(acc_id, max_per_hour=2) is False
        # Today count should be 2
        assert AutoReplyStorage.get_today_reply_count() == 2

        # Clear history works
        AutoReplyStorage.clear_history()
        assert AutoReplyStorage.get_today_reply_count() == 0
        assert len(AutoReplyStorage.load_history()) == 0


def test_ai_reply_service_rule_fallback_intents():
    # 1. Availability intent
    reply = AIReplyService._fallback_rule_response(
        customer_message="Hi, is this still available?",
        item_context={"title": "Gaming Laptop", "price": "650"},
    )
    assert "available" in reply.lower()

    # 2. Location / Pickup intent
    reply = AIReplyService._fallback_rule_response(
        customer_message="Where can I pick this up?",
        item_context={"title": "Dining Table", "price": "150", "location": "Austin, TX"},
    )
    assert any(w in reply.lower() for w in ("location", "pickup", "address", "meet", "austin"))

    # 3. Price negotiation intent
    reply = AIReplyService._fallback_rule_response(
        customer_message="What is your lowest price? Will you take 400?",
        item_context={"title": "Gaming Laptop", "price": "650"},
    )
    assert any(w in reply.lower() for w in ("price", "offer", "discount", "listed", "firm", "650"))

    # 4. Condition intent
    reply = AIReplyService._fallback_rule_response(
        customer_message="What condition is the item in? Any flaws?",
        item_context={"title": "Camera", "price": "200"},
    )
    assert any(w in reply.lower() for w in ("condition", "working", "described", "photo"))

    # 5. Shipping intent
    reply = AIReplyService._fallback_rule_response(
        customer_message="Can you deliver or ship this to me?",
        item_context={"title": "Book", "price": "20"},
    )
    assert any(w in reply.lower() for w in ("ship", "deliver", "pickup", "meet"))


def test_ai_reply_service_gemini_api_mock():
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {"text": "Hello Alice! Yes, the iPhone is available. When would you like to pick it up?"}
                    ]
                }
            }
        ]
    }

    with patch("requests.post", return_value=mock_resp):
        reply = AIReplyService.generate_reply(
            messages=[{"role": "user", "text": "Is this available?"}],
            item_context={"title": "iPhone 13", "price": "450"},
            custom_instructions="Be friendly and ask for pickup time.",
            api_key="mock-api-key",
            model="gemini-1.5-flash",
        )
        assert "Hello Alice!" in reply
        assert "pick it up" in reply


def test_ai_reply_service_api_failure_falls_back_cleanly():
    with patch("requests.post", side_effect=Exception("Network timeout")):
        # Should gracefully fall back to rule-based engine instead of raising
        reply = AIReplyService.generate_reply(
            messages=[{"role": "user", "text": "Is this still available?"}],
            item_context={"title": "Mountain Bike", "price": "120"},
            api_key="mock-api-key",
        )
        assert reply is not None
        assert len(reply) > 0
        assert "available" in reply.lower()


def test_ai_reply_service_test_connection():
    # Success response
    mock_ok = MagicMock()
    mock_ok.status_code = 200
    with patch("requests.post", return_value=mock_ok):
        ok, msg = AIReplyService.test_api_connection("test-key")
        assert ok is True
        assert "successful" in msg.lower()

    # Empty key
    ok, msg = AIReplyService.test_api_connection("")
    assert ok is False
    assert "empty" in msg.lower()


def test_auto_reply_page_widget_and_presets():
    app = QApplication.instance() or QApplication([])
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        page = AutoReplyPage()
        assert page.start_button.isEnabled() is True
        assert page.stop_button.isEnabled() is False

        # Test changing preset
        page.prompt_preset_combo.setCurrentText("Firm Price & Quick Pickup")
        assert "firm" in page.custom_instructions.toPlainText().lower() or "pickup" in page.custom_instructions.toPlainText().lower()

        # Test refresh does not crash
        page.refresh()
        assert page.history_table.rowCount() == 0

        page.close()
        Database.reset()


def test_auto_reply_runner_lifecycle():
    runner = AutoReplyRunner()
    assert runner.is_active() is False
    runner.set_target_accounts(["acc_1", "acc_2"])
    assert runner._target_account_ids == ["acc_1", "acc_2"]

    # Pause and resume
    runner.pause()
    assert not runner._pause_event.is_set()
    runner.resume()
    assert runner._pause_event.is_set()

    # Stop flag
    runner.stop()
    assert runner._stop_event.is_set()


def test_ai_reply_service_multiturn_alternating_roles():
    captured_payload = {}

    def mock_post(url, json=None, timeout=None):
        nonlocal captured_payload
        captured_payload = json
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": "Yes, come by today!"}]}}]
        }
        return mock_resp

    with patch("requests.post", side_effect=mock_post):
        # Pass 3 consecutive user messages
        messages = [
            {"role": "user", "text": "Hi"},
            {"role": "user", "text": "Is this available?"},
            {"role": "user", "text": "Can I pick it up now?"},
        ]
        reply = AIReplyService.generate_reply(
            messages=messages,
            item_context={"title": "Chair", "price": "30"},
            api_key="mock-key",
        )
        assert reply == "Yes, come by today!"
        assert "contents" in captured_payload
        # Consecutive user messages must be merged into a SINGLE turn with 3 parts
        assert len(captured_payload["contents"]) == 1
        assert captured_payload["contents"][0]["role"] == "user"
        assert len(captured_payload["contents"][0]["parts"]) == 3


def test_ai_reply_service_system_instruction_fallback():
    calls = 0

    def mock_post_retry(url, json=None, timeout=None):
        nonlocal calls
        calls += 1
        mock_resp = MagicMock()
        if calls == 1:
            # First call with system_instruction fails with HTTP 400
            mock_resp.status_code = 400
            mock_resp.text = "system_instruction is not supported"
        else:
            # Second call retried without system_instruction succeeds
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                "candidates": [{"content": {"parts": [{"text": "Retried reply succeeded!"}]}}]
            }
        return mock_resp

    with patch("requests.post", side_effect=mock_post_retry):
        reply = AIReplyService.generate_reply(
            messages=[{"role": "user", "text": "Where are you located?"}],
            item_context={"title": "Sofa", "price": "100"},
            custom_instructions="Pickup in Dallas.",
            api_key="mock-key",
        )
        assert reply == "Retried reply succeeded!"
        assert calls == 2


def test_ai_reply_service_fallback_includes_custom_instructions():
    reply = AIReplyService._fallback_rule_response(
        customer_message="Is this available?",
        item_context={"title": "Table", "location": "Austin, TX"},
        custom_instructions="Payment is cash on pickup.",
    )
    assert "available" in reply.lower()
    assert "austin" in reply.lower()
    assert "cash" in reply.lower()


def test_auto_reply_runner_wait_for_endpoint():
    runner = AutoReplyRunner()
    # Non-existent endpoint should timeout and return False
    assert runner._wait_for_endpoint("http://127.0.0.1:59999", timeout=0.5) is False


def test_lead_intelligence_intent_classification():
    from fbmarketsuite.services.lead_intelligence_service import LeadIntelligenceService
    from fbmarketsuite.models.lead_model import BuyerIntent

    assert LeadIntelligenceService.classify_intent("Is this still available?") == BuyerIntent.AVAILABILITY.value
    assert LeadIntelligenceService.classify_intent("Can you deliver to Lahore?") == BuyerIntent.DELIVERY_SHIPPING.value
    assert LeadIntelligenceService.classify_intent("What is the lowest price you can do?") == BuyerIntent.PRICE_NEGOTIATION.value
    assert LeadIntelligenceService.classify_intent("Where are you located for pickup?") == BuyerIntent.LOCATION_PICKUP.value
    assert LeadIntelligenceService.classify_intent("Call me on 0300-1234567") == BuyerIntent.PHONE_CALL.value
    assert LeadIntelligenceService.classify_intent("Can I see more pictures?") == BuyerIntent.CONDITION_PHOTOS.value
    assert LeadIntelligenceService.classify_intent("I need a room near downtown with deposit details") == BuyerIntent.VERTICAL_SPECIFIC.value
    assert LeadIntelligenceService.classify_intent("You scammed me I will call the police") == BuyerIntent.ESCALATION.value


def test_lead_intelligence_contact_extraction():
    from fbmarketsuite.services.lead_intelligence_service import LeadIntelligenceService

    # Pakistan phone
    info = LeadIntelligenceService.extract_contact_info("Hey, can you call or WhatsApp me on 0300-7654321?")
    assert "0300-7654321" in info["phone"]
    assert info["preferred_contact"] == "WhatsApp"

    # US phone & email
    info2 = LeadIntelligenceService.extract_contact_info("Reach me at (555) 234-5678 or john@example.com")
    assert "(555) 234-5678" in info2["phone"]
    assert info2["email"] == "john@example.com"


def test_lead_intelligence_scoring_and_escalation():
    from fbmarketsuite.services.lead_intelligence_service import LeadIntelligenceService
    from fbmarketsuite.models.lead_model import LeadStage

    # Phone call / provided contact -> HIGH INTENT
    stage1 = LeadIntelligenceService.detect_lead_stage(
        intent="PHONE_CALL",
        contact_info={"phone": "03001234567"},
        escalation_found=False,
        message_text="Call me",
    )
    assert stage1 == LeadStage.HIGH_INTENT.value

    # Negotiation / delivery / pickup -> QUALIFIED
    stage2 = LeadIntelligenceService.detect_lead_stage(
        intent="PRICE_NEGOTIATION",
        contact_info={},
        escalation_found=False,
        message_text="What is your lowest price?",
    )
    assert stage2 == LeadStage.QUALIFIED.value

    # Escalation -> HUMAN REVIEW
    stage3 = LeadIntelligenceService.detect_lead_stage(
        intent="ESCALATION",
        contact_info={},
        escalation_found=True,
        message_text="This is a scam refund my money!",
    )
    assert stage3 == LeadStage.HUMAN_REVIEW.value


def test_account_profile_isolation_and_policies():
    from fbmarketsuite.models.lead_model import AccountProfile
    from fbmarketsuite.services.ai_reply_service import AIReplyService

    # Account A: Electronics with phone
    prof_a = AccountProfile(
        account_id="acc_A",
        vertical="Electronics",
        phone="0300-1111111",
        price_policy="FIRM",
        delivery_policy="PICKUP_ONLY",
        location="Gulberg, Lahore",
    )

    # Account B: Room Rental with different phone
    prof_b = AccountProfile(
        account_id="acc_B",
        vertical="Room Rental",
        phone="0322-2222222",
        price_policy="NEGOTIABLE",
        max_discount="$20",
        delivery_policy="DELIVERY_AVAILABLE",
        location="DHA, Lahore",
    )

    # Buyer asks for phone
    reply_a = AIReplyService._fallback_rule_response(
        customer_message="What is your phone number?",
        item_context={"title": "iPhone 13", "location": "Gulberg, Lahore"},
        account_profile=prof_a,
    )
    assert "0300-1111111" in reply_a
    assert "0322-2222222" not in reply_a  # No data leakage!

    reply_b = AIReplyService._fallback_rule_response(
        customer_message="Can you send your contact number?",
        item_context={"title": "Single Room", "location": "DHA, Lahore"},
        account_profile=prof_b,
    )
    assert "0322-2222222" in reply_b
    assert "0300-1111111" not in reply_b  # No data leakage!


def test_response_validation_guard():
    from fbmarketsuite.models.lead_model import AccountProfile
    from fbmarketsuite.services.lead_intelligence_service import LeadIntelligenceService

    prof = AccountProfile(
        account_id="acc_1",
        phone="0300-9999999",
        delivery_policy="PICKUP_ONLY",
        price_policy="FIRM",
    )

    # 1. Hallucinated phone number rejection
    hallucinated_text = "Call me directly at 0312-3334444 to discuss."
    ok, err = LeadIntelligenceService.validate_response(hallucinated_text, account_profile=prof)
    assert ok is False
    assert "hallucinated phone" in err.lower() or "does not match" in err.lower()

    # 2. Configured phone passes validation
    legit_text = "Call me directly at 0300-9999999 to discuss pickup."
    ok, text = LeadIntelligenceService.validate_response(legit_text, account_profile=prof)
    assert ok is True

    # 3. Delivery promise on pickup-only account rejection
    false_delivery_text = "Yes I can deliver to your house today!"
    ok, err = LeadIntelligenceService.validate_response(false_delivery_text, account_profile=prof)
    assert ok is False
    assert "pickup only" in err.lower() or "delivery" in err.lower()


def test_lead_pipeline_and_conversation_storage():
    from fbmarketsuite.models.lead_model import (
        ConversationRecord,
        ConversationState,
        LeadRecord,
        LeadStage,
    )

    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        # 1. Save and update conversation
        conv = ConversationRecord(
            conversation_id="acc1_thread100",
            thread_id="thread100",
            account_id="acc1",
            account_name="Store 1",
            customer_name="Alice",
            listing_title="Gaming Chair",
            latest_message="Can I pick it up?",
            state=ConversationState.READY_TO_SEND.value,
            ai_draft="Yes, pickup is in Dallas.",
        )
        AutoReplyStorage.save_conversation(conv)
        loaded_convs = AutoReplyStorage.load_conversations(account_id="acc1")
        assert len(loaded_convs) == 1
        assert loaded_convs[0]["customer_name"] == "Alice"

        # Update state to SENT
        AutoReplyStorage.update_conversation_state("thread100", ConversationState.SENT.value, last_reply_sent="Sent reply")
        updated = AutoReplyStorage.load_conversations(account_id="acc1")
        assert updated[0]["state"] == ConversationState.SENT.value

        # 2. Save and update Lead
        lead = LeadRecord(
            lead_id="lead_100",
            conversation_id="acc1_thread100",
            account_id="acc1",
            account_name="Store 1",
            customer_name="Alice",
            phone="0300-1234567",
            stage=LeadStage.HIGH_INTENT.value,
            notes="Ready to pickup",
        )
        AutoReplyStorage.save_lead(lead)
        leads = AutoReplyStorage.load_leads(account_id="acc1")
        assert len(leads) == 1
        assert leads[0]["phone"] == "0300-1234567"

        # Update lead stage to CLOSED
        AutoReplyStorage.update_lead_stage("lead_100", LeadStage.CLOSED.value, notes="Picked up and paid")
        leads_closed = AutoReplyStorage.load_leads(stage=LeadStage.CLOSED.value)
        assert len(leads_closed) == 1
        assert "paid" in leads_closed[0]["notes"]

        # 3. Check dashboard metrics aggregation
        metrics = AutoReplyStorage.get_dashboard_metrics(account_id="acc1")
        assert metrics["contacts_captured"] == 1


def test_auto_reply_page_5_tabs_and_controls():
    app = QApplication.instance() or QApplication([])
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        page = AutoReplyPage()
        assert page.tab_widget.count() == 5
        assert "Dashboard" in page.tab_widget.tabText(0)
        assert "Conversations" in page.tab_widget.tabText(1)
        assert "CRM" in page.tab_widget.tabText(2)
        assert "Profiles" in page.tab_widget.tabText(3)
        assert "Safety" in page.tab_widget.tabText(4)

        # Verify buttons and controls
        assert page.start_button.isEnabled() is True
        assert page.stop_button.isEnabled() is False
        assert page.btn_approve_send is not None
        assert page.btn_update_lead is not None
        assert page.btn_save_profile is not None

        # Verify refresh does not crash
        page.refresh()
        page.close()
        Database.reset()

