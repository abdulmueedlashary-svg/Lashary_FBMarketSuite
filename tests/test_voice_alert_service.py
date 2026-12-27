from fbmarketsuite.services.voice_alerts import VoiceAlertService


def test_clean_speech_text_truncation():
    # Long marketplace title after "from X on "
    raw = "New message from Ahmad on 2021 Toyota Corolla LE Automatic Transmission Low Mileage Clean Title"
    cleaned = VoiceAlertService._clean_speech_text(raw)
    assert "2021 Toyota Corolla LE Automatic Transmission" in cleaned
    assert "Low Mileage" not in cleaned


def test_clean_speech_text_listing_truncation():
    raw = "Listing Brand New iPhone 15 Pro Max 256GB Natural Titanium Unlocked published"
    cleaned = VoiceAlertService._clean_speech_text(raw)
    assert "Brand New iPhone 15 Pro Max" in cleaned
    assert "Titanium" not in cleaned


def test_urdu_script_detection():
    assert VoiceAlertService._is_urdu_script("آپ کا اشتہار کامیابی سے لگ گیا ہے۔") is True
    assert VoiceAlertService._is_urdu_script("OmniSeller automated alert") is False


def test_voice_resolution():
    svc = VoiceAlertService.get_instance()
    urdu_voice = svc._resolve_voice("آپ کا اشتہار لگ گیا", None)
    assert "ur-PK" in urdu_voice

    en_voice = svc._resolve_voice("Listing published successfully", None)
    assert "en-US" in en_voice


def test_test_voice_enqueue():
    svc = VoiceAlertService.get_instance()
    success_en = svc.test_voice(80, "en")
    assert success_en is True
    success_ur = svc.test_voice(80, "ur")
    assert success_ur is True
