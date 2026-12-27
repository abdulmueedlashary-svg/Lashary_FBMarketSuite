import sys
from pathlib import Path
from unittest.mock import MagicMock

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

import pytest
from fbmarketsuite.bridge.app_bridge import AppBridge
from fbmarketsuite.storage.automation_workspace_storage import (
    DEFAULT_ITEM_GROUP,
    AutomationWorkspaceStorage,
)
from fbmarketsuite.automation.runner import MarketplaceAutomationRunner
from fbmarketsuite.automation.registry import AUTOMATIONS, AUTOMATION_BY_NAME


def test_default_item_group_contains_availability():
    assert "availability" in DEFAULT_ITEM_GROUP["standard"]
    assert DEFAULT_ITEM_GROUP["standard"]["availability"] == "List as Single Item"


def test_registry_contains_all_requested_listing_types():
    expected_automations = [
        "FB Old Account Fast Listings",
        "FB New ID Slow Listings",
        "FB AI Fast Listings",
        "Create Only Drafts",
        "Renew Listings",
        "Relist Listings",
        "Delete All Listings",
        "Draft Publisher",
        "Draft Delete",
        "FB Account Warm Up",
        "Get Clicks on Marketplace",
        "Open FB Accounts",
    ]
    for name in expected_automations:
        assert name in AUTOMATION_BY_NAME
        defn = AUTOMATION_BY_NAME[name]
        assert defn.workflow
        assert defn.target_path


def test_combine_photo_folders(tmp_path):
    bulk_dir = tmp_path / "bulk"
    bulk_dir.mkdir()
    for i in range(12):
        (bulk_dir / f"bulk_img_{i+1:02d}.jpg").write_bytes(b"dummy")

    single_dir = tmp_path / "single"
    single_dir.mkdir()
    (single_dir / "hero.png").write_bytes(b"dummy")

    bridge = AppBridge()
    result = bridge.combinePhotoFolders(str(bulk_dir), str(single_dir), 5)

    assert result["ok"] is True
    assert result["count"] == 3
    for draft_photos in result["drafts"]:
        assert any("hero.png" in p for p in draft_photos)
        assert len(draft_photos) <= 10


def test_fill_listing_availability_selection():
    mock_page = MagicMock()
    runner = MarketplaceAutomationRunner()
    
    payload = {
        "title": "Test Product",
        "price": "100",
        "category": "Miscellaneous",
        "condition": "New",
        "availability": "List as In Stock",
        "description": "Great item",
    }
    
    original_select_option = MarketplaceAutomationRunner._select_option
    selected_options = []
    
    def fake_select_option(page, label, value, alternatives=()):
        selected_options.append((label, value))
        return True

    MarketplaceAutomationRunner._select_option = fake_select_option
    try:
        filled, missing = runner._fill_listing(mock_page, payload, include_location=False)
        assert any(label == "Availability" and value == "List as In Stock" for label, value in selected_options)
    finally:
        MarketplaceAutomationRunner._select_option = original_select_option
