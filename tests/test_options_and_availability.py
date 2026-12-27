"""Targeted tests for Marketplace listing options, stock availability, and all-photos mode."""

import pytest
from unittest.mock import MagicMock, patch
from fbmarketsuite.automation.runner import MarketplaceAutomationRunner


def test_payloads_image_mode_all_in_each():
    group = {
        "mode": "standard",
        "standard": {
            "titles": ["Item Title 1", "Item Title 2", "Item Title 3"],
            "tabs": 3,
            "images": ["/path/img1.jpg", "/path/img2.jpg", "/path/img3.jpg"],
            "image_mode": "All in Each",
            "options": {
                "public_meetup": True,
                "door_pickup": True,
                "door_dropoff": False,
                "hide_from_friends": False,
            },
        },
    }
    payloads = MarketplaceAutomationRunner._payloads(group)
    assert len(payloads) == 3
    # Every payload receives all 3 images
    for p in payloads:
        assert p["images"] == ["/path/img1.jpg", "/path/img2.jpg", "/path/img3.jpg"]
        assert p["public_meetup"] is True
        assert p["door_pickup"] is True
        assert p["door_dropoff"] is False
        assert p["hide_from_friends"] is False


def test_payloads_image_mode_one_by_one():
    group = {
        "mode": "standard",
        "standard": {
            "titles": ["Item 1", "Item 2", "Item 3"],
            "tabs": 3,
            "images": ["/path/img1.jpg", "/path/img2.jpg", "/path/img3.jpg"],
            "image_mode": "One by One",
            "images_per_listing": 1,
        },
    }
    payloads = MarketplaceAutomationRunner._payloads(group)
    assert len(payloads) == 3
    assert payloads[0]["images"] == ["/path/img1.jpg"]
    assert payloads[1]["images"] == ["/path/img2.jpg"]
    assert payloads[2]["images"] == ["/path/img3.jpg"]


def test_fill_listing_availability_in_stock_does_not_include_single_item():
    runner = MarketplaceAutomationRunner()
    page = MagicMock()
    page.get_by_role.return_value = MagicMock(is_visible=MagicMock(return_value=False))
    page.locator.return_value = MagicMock(is_visible=MagicMock(return_value=False), count=MagicMock(return_value=0))

    calls = []

    def mock_select(pg, label, target, alts):
        calls.append((label, target, alts))
        return True

    with patch.object(MarketplaceAutomationRunner, "_upload_listing_images", return_value=True), \
         patch.object(MarketplaceAutomationRunner, "_fill", return_value=True), \
         patch.object(MarketplaceAutomationRunner, "_expand_more_details", return_value=True), \
         patch.object(MarketplaceAutomationRunner, "_select_option", side_effect=mock_select), \
         patch.object(MarketplaceAutomationRunner, "_set_toggle", return_value=True):

        payload = {
            "title": "Chair",
            "price": "50",
            "category": "Furniture",
            "condition": "New",
            "availability": "List as In Stock",
            "options": {
                "public_meetup": True,
                "door_pickup": True,
            },
        }
        actions, missing = runner._fill_listing(page, payload, include_location=False)

    avail_calls = [c for c in calls if c[0] == "Availability"]
    assert len(avail_calls) == 1
    _, target, alts = avail_calls[0]
    assert target == "List as In Stock"
    assert "Single Item" not in alts
    assert "Single item" not in alts
    assert "List as single item" not in alts
    assert "In Stock" in alts or "List as in stock" in alts


def test_fill_listing_toggles_executed_for_both_nested_and_flat_options():
    runner = MarketplaceAutomationRunner()
    page = MagicMock()
    page.get_by_role.return_value = MagicMock(is_visible=MagicMock(return_value=False))
    page.locator.return_value = MagicMock(is_visible=MagicMock(return_value=False), count=MagicMock(return_value=0))

    toggled_names = []

    def mock_toggle(pg, enabled, *names):
        if enabled:
            toggled_names.append(names[0])
        return True

    with patch.object(MarketplaceAutomationRunner, "_upload_listing_images", return_value=True), \
         patch.object(MarketplaceAutomationRunner, "_fill", return_value=True), \
         patch.object(MarketplaceAutomationRunner, "_expand_more_details", return_value=True), \
         patch.object(MarketplaceAutomationRunner, "_select_option", return_value=True), \
         patch.object(MarketplaceAutomationRunner, "_set_toggle", side_effect=mock_toggle):

        payload = {
            "title": "Sofa",
            "price": "100",
            "category": "Furniture",
            "condition": "New",
            "public_meetup": True,
            "options": {
                "door_pickup": True,
                "door_dropoff": True,
                "hide_from_friends": False,
            },
        }
        actions, missing = runner._fill_listing(page, payload, include_location=False)

    assert "Public meetup" in toggled_names
    assert "Door pickup" in toggled_names
    assert "Door drop-off" in toggled_names
    assert "Hide from friends" not in toggled_names
