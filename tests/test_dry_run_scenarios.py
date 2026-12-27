import pytest
from fbmarketsuite.ipc.automation_controller import FlutterAutomationController
from fbmarketsuite.storage.account_storage import AccountStorage, MarketplaceAccount

def test_dry_run_missing_account_error():
    ctrl = FlutterAutomationController()
    res = ctrl.validate({"accountIds": []})
    assert res["valid"] is False
    assert res["errorChecks"] >= 1
    assert any(item["name"] == "Account Selection" and item["status"] == "error" for item in res["items"])

def test_dry_run_invalid_group_error(tmp_path):
    ctrl = FlutterAutomationController()
    res = ctrl.validate({"accountIds": ["non_existent_acc"], "listingGroup": "non_existent_group"})
    assert res["valid"] is False
    assert any(item["name"] == "Listing Group" and item["status"] == "error" for item in res["items"])

def test_dry_run_vehicle_single_listing_validation():
    ctrl = FlutterAutomationController()
    # Missing title
    res1 = ctrl.validate({
        "action": "vehicle",
        "accountId": "acc_1",
        "listing": {
            "title": "",
            "price": "5000",
            "year": "2020",
        }
    })
    assert res1["valid"] is False
    assert any(item["name"] == "Listing Title" and item["status"] == "error" for item in res1["items"])

    # Valid vehicle listing
    res2 = ctrl.validate({
        "action": "vehicle",
        "accountId": "acc_1",
        "listing": {
            "title": "2020 Honda Civic",
            "price": "18000",
            "year": "2020",
        }
    })
    assert any(item["name"] == "Vehicle Year" and item["status"] == "passed" for item in res2["items"])

def test_dry_run_property_single_listing_validation():
    ctrl = FlutterAutomationController()
    # Property listing with type
    res = ctrl.validate({
        "action": "property",
        "accountId": "acc_1",
        "listing": {
            "title": "Luxury 2-Bedroom Apartment",
            "price": "1800",
            "property_type": "Apartment",
        }
    })
    assert any(item["name"] == "Property Type" and item["status"] == "passed" for item in res["items"])

def test_dry_run_gemini_missing_key_warning():
    ctrl = FlutterAutomationController()
    res = ctrl.validate({
        "accountIds": ["acc_1"],
        "listingGroup": "Default",
        "automationKey": "ai_fast_listings",
    })
    # Should flag warning if key is missing or not configured
    assert any(item["category"] == "AI" for item in res["items"])
