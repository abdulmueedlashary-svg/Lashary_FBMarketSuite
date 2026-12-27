"""Unit tests for WebhookNotificationService."""

from unittest.mock import patch, MagicMock
from fbmarketsuite.services.webhook_notification_service import WebhookNotificationService


def test_telegram_send_success():
    with patch("fbmarketsuite.services.webhook_notification_service.urlopen") as mock_url:
        mock_resp = MagicMock()
        mock_resp.getcode.return_value = 200
        mock_resp.__enter__.return_value = mock_resp
        mock_url.return_value = mock_resp

        success, msg = WebhookNotificationService.send_telegram("123456:ABC-DEF", "987654321", "Test Message")
        assert success is True
        assert "successfully" in msg


def test_telegram_missing_params():
    success, msg = WebhookNotificationService.send_telegram("", "", "Hello")
    assert success is False
    assert "required" in msg


def test_discord_send_success():
    with patch("fbmarketsuite.services.webhook_notification_service.urlopen") as mock_url:
        mock_resp = MagicMock()
        mock_resp.getcode.return_value = 204
        mock_resp.__enter__.return_value = mock_resp
        mock_url.return_value = mock_resp

        success, msg = WebhookNotificationService.send_discord(
            "https://discord.com/api/webhooks/123/abc",
            "Listing Complete",
            "10 items posted",
            0x22C55E,
        )
        assert success is True


def test_discord_invalid_url():
    success, msg = WebhookNotificationService.send_discord("invalid-url", "Title", "Desc")
    assert success is False
    assert "Invalid Discord webhook URL" in msg


def test_generic_webhook_send():
    with patch("fbmarketsuite.services.webhook_notification_service.urlopen") as mock_url:
        mock_resp = MagicMock()
        mock_resp.getcode.return_value = 200
        mock_resp.__enter__.return_value = mock_resp
        mock_url.return_value = mock_resp

        success, msg = WebhookNotificationService.send_generic_webhook("https://hooks.example.com/endpoint", {"test": 1})
        assert success is True


def test_notify_dispatcher_disabled():
    with patch("fbmarketsuite.storage.settings_storage.SettingsStorage.load_settings") as mock_load, \
         patch.object(WebhookNotificationService, "send_telegram") as mock_tg:
        mock_load.return_value = {"enable_webhook_alerts": False}
        WebhookNotificationService.notify("CHECKPOINT_2FA", "Alert", "Details", async_dispatch=False)
        mock_tg.assert_not_called()


def test_notify_dispatcher_enabled():
    with patch("fbmarketsuite.storage.settings_storage.SettingsStorage.load_settings") as mock_load, \
         patch.object(WebhookNotificationService, "send_telegram") as mock_tg, \
         patch.object(WebhookNotificationService, "send_discord") as mock_dc:
        mock_load.return_value = {
            "enable_webhook_alerts": True,
            "telegram_bot_token": "token123",
            "telegram_chat_id": "chat123",
            "discord_webhook_url": "https://discord.com/api/webhooks/test",
        }
        WebhookNotificationService.notify("CHECKPOINT_2FA", "Checkpoint Alert", "Code required", account_name="Main Seller", async_dispatch=False)
        mock_tg.assert_called_once()
        assert "Main Seller" in mock_tg.call_args[0][2]
        mock_dc.assert_called_once()
        assert "Main Seller" in mock_dc.call_args[0][2]
