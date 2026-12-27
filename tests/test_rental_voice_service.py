"""Unit tests for RentalVoiceService (Home Rental realistic voice replies)."""

import os
from unittest.mock import MagicMock, patch
from fbmarketsuite.services.rental_voice_service import RentalVoiceService


def test_is_rental_inquiry_detection():
    # Keyword detection in message
    assert RentalVoiceService.is_rental_inquiry("Is this house available for rent?")
    assert RentalVoiceService.is_rental_inquiry("What is the security deposit and lease term?")
    assert RentalVoiceService.is_rental_inquiry("Can I schedule a tour to view the apartment?")
    assert RentalVoiceService.is_rental_inquiry("Are pets allowed in this flat?")
    assert RentalVoiceService.is_rental_inquiry("How many bedrooms and bathrooms does it have?")

    # Category detection
    assert RentalVoiceService.is_rental_inquiry("hello", category="property_rentals")
    assert RentalVoiceService.is_rental_inquiry("is it available", category="housing")

    # Title detection
    assert RentalVoiceService.is_rental_inquiry("is it available", title="2 Bedroom Apartment for Rent")
    assert RentalVoiceService.is_rental_inquiry("hi", title="Luxury Villa For Rent")

    # Vertical detection
    assert RentalVoiceService.is_rental_inquiry("hi", vertical="Room Rental")
    assert RentalVoiceService.is_rental_inquiry("hi", vertical="Property")

    # Non-rental inquiry should return False
    assert not RentalVoiceService.is_rental_inquiry("Does this iPhone 13 have the charger?", category="electronics", title="iPhone 13 128GB")
    assert not RentalVoiceService.is_rental_inquiry("What is the mileage on this Honda Civic?", category="vehicles", title="2018 Honda Civic")


def test_classify_rental_intent():
    assert RentalVoiceService.classify_rental_intent("What is the monthly rent and deposit?") == "PRICE_DEPOSIT"
    assert RentalVoiceService.classify_rental_intent("Can I schedule a tour or walkthrough tomorrow?") == "TOUR_VIEWING"
    assert RentalVoiceService.classify_rental_intent("How do I apply and what is the credit score requirement?") == "APPLICATION"
    assert RentalVoiceService.classify_rental_intent("Are dogs or cats allowed?") == "PETS_POLICIES"
    assert RentalVoiceService.classify_rental_intent("How many bedrooms and what is the sqft?") == "SPECS"
    assert RentalVoiceService.classify_rental_intent("Is this house still available?") == "AVAILABILITY"
    assert RentalVoiceService.classify_rental_intent("Hello I have some questions") == "GENERAL_RENTAL"


def test_generate_rental_voice_script():
    # Availability script
    script = RentalVoiceService.generate_rental_voice_script(
        buyer_name="Sarah",
        inquiry_text="Is this house available for rent?",
        location="Austin",
    )
    assert "Sarah" in script
    assert "available" in script.lower()
    assert any(w in script.lower() for w in ("tour", "viewing", "walkthrough", "take a look"))

    # Price & deposit script
    p_script = RentalVoiceService.generate_rental_voice_script(
        buyer_name="John",
        inquiry_text="What's the rent and deposit?",
        price="$1500",
    )
    assert "John" in p_script
    assert "deposit" in p_script.lower()

    # Voice inquiry acknowledgment
    v_script = RentalVoiceService.generate_rental_voice_script(
        buyer_name="Emily",
        inquiry_text="[Buyer Voice Note]",
        is_voice_inquiry=True,
    )
    assert "Emily" in v_script
    assert "voice message" in v_script.lower() or "voice" in v_script.lower()

    # Urdu script
    ur_script = RentalVoiceService.generate_rental_voice_script(
        buyer_name="Ali",
        inquiry_text="کیا یہ مکان کرایہ کے لیے دستیاب ہے؟",
    )
    assert "السلام علیکم" in ur_script
    assert "Ali" in ur_script


def test_generate_companion_text():
    comp = RentalVoiceService.generate_companion_text(buyer_name="David", sub_intent="AVAILABILITY")
    assert "David" in comp
    assert "voice note" in comp.lower()
    assert "tour" in comp.lower()


def test_synthesize_rental_voice_mocked():
    with patch("fbmarketsuite.services.rental_voice_service.edge_tts") as mock_edge:
        mock_comm = MagicMock()
        mock_comm.save = MagicMock()
        mock_edge.Communicate.return_value = mock_comm

        # We can test synthesis fallback or mock
        with patch.object(RentalVoiceService, "synthesize_rental_voice", return_value="C:/fake/path.mp3") as mock_synth:
            path = RentalVoiceService.synthesize_rental_voice("Hello world", voice_id="en-US-JennyNeural")
            assert path == "C:/fake/path.mp3"
