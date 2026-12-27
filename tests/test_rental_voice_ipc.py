"""Tests for rental voice IPC endpoints in flutter_host."""

from unittest.mock import patch
from fbmarketsuite.ipc.flutter_host import FlutterApiService


def test_test_rental_voice_endpoint():
    with patch("fbmarketsuite.services.rental_voice_service.RentalVoiceService.synthesize_rental_voice") as mock_synth:
        mock_synth.return_value = "C:/fake/path.mp3"
        with patch("os.path.isfile", return_value=True):
            res = FlutterApiService.test_rental_voice({
                "voice_id": "en-US-JennyNeural",
                "buyer_name": "Sarah",
                "intent": "AVAILABILITY",
                "price": "$1,400",
                "location": "Miami",
            })
            assert res["ok"] is True
            assert res["audio_path"] == "C:/fake/path.mp3"
            assert "Jenny" in res["message"]
            assert "Sarah" in res["script"]


def test_get_rental_voice_script_endpoint():
    res = FlutterApiService.get_rental_voice_script({
        "buyer_name": "Michael",
        "inquiry_text": "What is the deposit and monthly rent?",
        "price": "$1,800",
    })
    assert res["ok"] is True
    assert res["intent"] == "PRICE_DEPOSIT"
    assert "Michael" in res["script"]
    assert "Michael" in res["companion_text"]
