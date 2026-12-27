"""Unit tests for SchedulerDialog UI and campaign interaction."""

from unittest.mock import patch, MagicMock
from PySide6.QtWidgets import QApplication

from fbmarketsuite.ui.core.scheduler_dialog import SchedulerDialog
from fbmarketsuite.services.campaign_scheduler_service import CampaignSchedulerService


def get_qapp():
    return QApplication.instance() or QApplication([])


def test_scheduler_dialog_init(tmp_path):
    app = get_qapp()

    fake_campaigns = [
        {
            "id": "camp_test_1",
            "name": "Morning Listings",
            "workflow": "FB Old Account Fast Listings",
            "workflow_key": "old_listings",
            "interval_type": "daily",
            "daily_time": "09:30",
            "next_run": "2026-09-10T09:30:00Z",
            "enabled": True,
        }
    ]

    with patch("fbmarketsuite.services.campaign_scheduler_service.CampaignSchedulerService.load_campaigns") as mock_load, \
         patch("fbmarketsuite.services.campaign_scheduler_service.CampaignSchedulerService.start_background_scheduler") as mock_start:
        mock_load.return_value = fake_campaigns

        dialog = SchedulerDialog(current_data_group="BulkGroup1")
        assert dialog.table.rowCount() == 1
        assert dialog.table.item(0, 0).text() == "Morning Listings"
        assert dialog.table.item(0, 1).text() == "FB Old Account Fast Listings"
        assert "Daily at 09:30" in dialog.table.item(0, 2).text()
        mock_start.assert_called_once()
        dialog.close()


def test_scheduler_dialog_save_campaign(tmp_path):
    app = get_qapp()

    with patch("fbmarketsuite.services.campaign_scheduler_service.CampaignSchedulerService.load_campaigns") as mock_load, \
         patch("fbmarketsuite.services.campaign_scheduler_service.CampaignSchedulerService.save_campaign") as mock_save, \
         patch("fbmarketsuite.services.campaign_scheduler_service.CampaignSchedulerService.start_background_scheduler"), \
         patch("PySide6.QtWidgets.QMessageBox.information") as mock_info:
        mock_load.return_value = []

        dialog = SchedulerDialog(current_data_group="Default")
        dialog.camp_name.setText("Afternoon Relist Loop")
        dialog._save_campaign()

        mock_save.assert_called_once()
        saved_args = mock_save.call_args[0][0]
        assert saved_args["name"] == "Afternoon Relist Loop"
        assert saved_args["interval_type"] == "daily"
        dialog.close()
