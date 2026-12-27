import re
from pathlib import Path
from unittest.mock import MagicMock, patch

from fbmarketsuite.automation.registry import AutomationDefinition
from fbmarketsuite.automation.runner import AutomationRequest, MarketplaceAutomationRunner
from fbmarketsuite.models.marketplace_account import MarketplaceAccount


def test_scrape_workflow_serializes_csv_to_disk(tmp_path):
    runner = MarketplaceAutomationRunner()
    mock_page = MagicMock()
    mock_page.url = "https://www.facebook.com/marketplace/item/12345"
    mock_page.title.return_value = "Solid Wood Dining Table"
    mock_page.locator.return_value.inner_text.return_value = "Solid Wood Dining Table in Good condition for $120. Cash only."

    def mock_meta(page, prop):
        if prop == "og:title":
            return "Solid Wood Dining Table"
        if prop == "og:description":
            return "Solid Wood Dining Table in Good condition for $120."
        if prop == "og:image":
            return "https://example.com/photo.jpg"
        return ""

    csv_file = tmp_path / "exports" / "market_data.csv"
    definition = AutomationDefinition("scrape_data", "Scrape Data", "scrape_listing", "Collect user-selected Marketplace data.", "/marketplace/")

    req = AutomationRequest(
        definition=definition,
        account=MarketplaceAccount(id="test-acc", name="Tester"),
        data_group_name="Scrape Group",
        data_group={
            "urls": ["https://www.facebook.com/marketplace/item/12345"],
            "fields": ["title", "price", "condition", "description", "image"],
            "outputCsv": str(csv_file),
        },
        settings={"automation_max_actions": 5},
    )

    with patch.object(runner, "_meta_content", side_effect=mock_meta):
        result = runner._scrape_workflow(mock_page, req)

    assert result.success is True
    assert result.status == "completed"
    assert result.details.get("csv_path") == str(csv_file)
    assert csv_file.is_file()

    content = csv_file.read_text(encoding="utf-8-sig")
    assert "Solid Wood Dining Table" in content
    assert "120" in content
    assert "Good" in content
    assert "https://example.com/photo.jpg" in content
