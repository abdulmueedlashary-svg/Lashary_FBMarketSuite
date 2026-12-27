"""Unit tests for SettingsPage webhook settings loading and saving."""

from unittest.mock import patch
from PySide6.QtWidgets import QApplication

from fbmarketsuite.ui.core.settings_page import SettingsPage


def get_qapp():
    return QApplication.instance() or QApplication([])


def test_settings_page_webhooks_load_save():
    app = get_qapp()

    settings_data = {
        "enable_webhook_alerts": True,
        "telegram_bot_token": "999999:TEST_TOKEN",
        "telegram_chat_id": "12345678",
        "discord_webhook_url": "https://discord.com/api/webhooks/test",
    }

    from fbmarketsuite.services.storage_maintenance import StorageReport
    fake_report = StorageReport(0, 0, 0, 0, 0, 0)

    with patch("fbmarketsuite.storage.settings_storage.SettingsStorage.load_settings", return_value=settings_data), \
         patch("fbmarketsuite.storage.settings_storage.SettingsStorage.save_settings") as mock_save, \
         patch("fbmarketsuite.services.storage_maintenance.StorageMaintenance.report", return_value=fake_report):

        page = SettingsPage()
        assert page.enable_webhook_alerts.isChecked() is True
        assert page.telegram_bot_token.text() == "999999:TEST_TOKEN"
        assert page.telegram_chat_id.text() == "12345678"
        assert page.discord_webhook_url.text() == "https://discord.com/api/webhooks/test"

        page.telegram_chat_id.setText("87654321")
        page.save()

        assert mock_save.call_count >= 1
        saved = mock_save.call_args_list[0][0][0]
        assert saved["telegram_chat_id"] == "87654321"
        assert saved["enable_webhook_alerts"] is True
        page.close()
