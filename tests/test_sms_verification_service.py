"""
Unit tests for SMSVerificationService, SMSOTPsClient, and SettingsStorage integration.
"""

from unittest.mock import MagicMock, patch
import pytest

from fbmarketsuite.services.sms_verification_service import (
    SMSOTPsClient,
    SMSActivateGenericClient,
    SMSVerificationService,
)
from fbmarketsuite.storage.settings_storage import SettingsStorage


def test_extract_otp_from_text():
    """Verify regex extraction of Facebook OTPs across various standard SMS messages."""
    assert SMSVerificationService.extract_otp_from_text("FB-123456 is your Facebook code") == "123456"
    assert SMSVerificationService.extract_otp_from_text("Your Facebook code is 654321. Do not share.") == "654321"
    assert SMSVerificationService.extract_otp_from_text("142536 to confirm your phone number on Facebook") == "142536"
    assert SMSVerificationService.extract_otp_from_text("FB 789012 is your login code") == "789012"
    assert SMSVerificationService.extract_otp_from_text("Security code: 998877") == "998877"
    assert SMSVerificationService.extract_otp_from_text("") is None
    assert SMSVerificationService.extract_otp_from_text("Welcome to Facebook! No code here.") is None


def test_settings_storage_sms_key():
    """Verify encrypted persistence of SMS API key."""
    test_key = "test_sms_api_key_xyz_12345"
    SettingsStorage.save_sms_api_key(test_key)
    assert SettingsStorage.has_sms_api_key() is True
    assert SettingsStorage.get_sms_api_key() == test_key

    # Test clearing
    SettingsStorage.save_sms_api_key("")
    assert SettingsStorage.has_sms_api_key() is False
    assert SettingsStorage.get_sms_api_key() is None


def test_smsotps_client_balance():
    """Verify SMSOTPs balance query parsing."""
    client = SMSOTPsClient(api_key="mock_key")
    with patch.object(client, "_request", return_value={"status": "success", "data": {"balance": 15.50}}):
        ok, balance, msg = client.get_balance()
        assert ok is True
        assert balance == 15.50
        assert msg == "OK"


def test_smsotps_client_order_number():
    """Verify number order parsing."""
    client = SMSOTPsClient(api_key="mock_key")
    with patch.object(client, "_request", return_value={"status": "success", "data": {"id": "ord_999", "number": "+12025550199"}}):
        ok, order_id, phone, msg = client.order_number(service="fb", country="US")
        assert ok is True
        assert order_id == "ord_999"
        assert phone == "+12025550199"


def test_smsotps_client_check_sms():
    """Verify SMS check parsing."""
    client = SMSOTPsClient(api_key="mock_key")
    with patch.object(client, "_request", return_value={"status": "success", "data": {"sms": "FB-776655 is your code", "code": "776655"}}):
        has_sms, code, raw = client.check_sms("ord_999")
        assert has_sms is True
        assert code == "776655"


def test_smsotps_client_cancel_order():
    """Verify order cancellation for refund."""
    client = SMSOTPsClient(api_key="mock_key")
    with patch.object(client, "_request", return_value={"status": "success", "message": "Order cancelled and refunded"}):
        ok, msg = client.cancel_order("ord_999")
        assert ok is True
        assert "refunded" in msg.lower()


def test_smsotps_client_finish_order():
    """Verify activation completion."""
    client = SMSOTPsClient(api_key="mock_key")
    with patch.object(client, "_request", return_value={"status": "success", "message": "Activation completed"}):
        ok, msg = client.finish_order("ord_999")
        assert ok is True

