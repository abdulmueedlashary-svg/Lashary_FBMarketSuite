"""Unit tests for DashboardPage 30-day analytics integration."""

from unittest.mock import patch
from PySide6.QtWidgets import QApplication

from fbmarketsuite.ui.core.dashboard_page import DashboardPage
from fbmarketsuite.services.analytics_service import AnalyticsService


def get_qapp():
    return QApplication.instance() or QApplication([])


def test_dashboard_analytics_widgets():
    app = get_qapp()

    with patch("fbmarketsuite.storage.account_storage.AccountStorage.load_accounts", return_value=[]), \
         patch("fbmarketsuite.storage.workspace_storage.WorkspaceStorage.load_drafts", return_value=[]), \
         patch("fbmarketsuite.storage.workspace_storage.WorkspaceStorage.load_jobs", return_value=[]), \
         patch("fbmarketsuite.services.analytics_service.AnalyticsService.get_summary") as mock_summary:

        mock_summary.return_value = {
            "total_views": 1250,
            "total_inquiries": 140,
            "total_phones_captured": 56,
            "phone_capture_rate_pct": 40.0,
            "view_to_lead_rate_pct": 11.2,
            "growth": {"views": 18.5},
        }

        page = DashboardPage()
        page.refresh(animate=False)

        assert page.perf_views.text() == "1,250"
        assert page.perf_inquiries.text() == "140"
        assert page.perf_phones.text() == "56"
        assert page.perf_conversion.text() == "40.0%"
        assert "+18.5% Views" in page.perf_growth_badge.text()
        page.close()
