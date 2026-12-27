from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PySide6.QtCore import QUrl

from fbmarketsuite.bridge.app_bridge import AppBridge


def test_shared_vehicle_and_property_schemas_expose_all_production_fields():
    bridge = AppBridge()
    vehicle = {field["key"] for field in bridge.listingSchema("vehicle")["fields"]}
    property_fields = {field["key"] for field in bridge.listingSchema("property")["fields"]}
    assert {"vehicle_type", "year", "make", "model", "mileage", "transmission", "fuel", "title_status"}.issubset(vehicle)
    assert {"home_type", "listing_type", "bedrooms", "bathrooms", "address", "cats_allowed", "dogs_allowed"}.issubset(property_fields)


def test_advanced_live_metrics_are_unavailable_until_runner_exposes_them():
    bridge = AppBridge()
    metrics = bridge.automationMetrics
    assert metrics["requestedListings"] == 0
    assert metrics["conditionsVerified"] is None
    assert metrics["publishAttempts"] is None


def test_state_packet_exposes_only_real_emitted_advanced_counters():
    bridge = AppBridge()
    bridge._apply_state_packet({"conditions_verified": 3, "publish_attempts": 2})
    metrics = bridge.automationMetrics
    assert metrics["conditionsVerified"] == 3
    assert metrics["publishAttempts"] == 2
    assert metrics["locationsVerified"] is None


def test_specialized_draft_uses_existing_workspace_storage_contract():
    bridge = AppBridge()
    saved = {"id": "draft-1"}
    with patch("fbmarketsuite.bridge.app_bridge.WorkspaceStorage.save_draft", return_value=saved) as save:
        result = bridge.saveSpecializedDraft("vehicle", "", {"title": "Toyota", "price": "12000"})
    assert result == {"ok": True, "draftId": "draft-1", "message": "Draft saved locally."}
    save.assert_called_once_with("vehicle", {"title": "Toyota", "price": "12000"}, "")


def test_restriction_clear_is_profile_and_operation_scoped_and_does_not_start_runner():
    bridge = AppBridge()
    with patch("fbmarketsuite.bridge.app_bridge.WorkspaceStorage.clear_account_restriction", return_value=True) as clear, patch.object(bridge, "startAutomation") as start:
        assert bridge.clearRestriction("profile-a", "CREATE_LISTING", "manual check passed") is True
    clear.assert_called_once_with("profile-a", "CREATE_LISTING", "manual check passed")
    start.assert_not_called()


def test_facebook_url_validation_keeps_engagement_and_scraping_scoped():
    assert AppBridge._valid_facebook_url("https://www.facebook.com/posts/123")
    assert not AppBridge._valid_facebook_url("https://example.com/posts/123")
    assert AppBridge._valid_marketplace_url("https://www.facebook.com/marketplace/item/123")
    assert not AppBridge._valid_marketplace_url("https://www.facebook.com/posts/123")


def test_qml_pause_resume_uses_existing_runner_gate_and_stop_releases_it():
    bridge = AppBridge()
    bridge._state["running"] = True
    bridge.togglePauseAutomation()
    assert bridge.paused is True
    assert not bridge._pause_gate.is_set()
    bridge.togglePauseAutomation()
    assert bridge.paused is False
    assert bridge._pause_gate.is_set()
    bridge.togglePauseAutomation()
    bridge.stopAutomation()
    assert bridge.paused is False
    assert bridge._pause_gate.is_set()
    assert bridge._cancel_event.is_set()


def test_qml_item_data_uses_existing_group_storage_contract():
    bridge = AppBridge()
    payload = {"mode": "standard", "standard": {"tabs": 3, "images": ["a.jpg"]}, "products": []}
    with patch("fbmarketsuite.bridge.app_bridge.AutomationWorkspaceStorage.save_group", return_value=True) as save:
        assert bridge.saveItemDataGroup("Default", payload) is True
    saved = save.call_args.args
    assert saved[0] == "Default"
    assert saved[1]["standard"]["tabs"] == 3
    assert saved[1]["standard"]["images"] == ["a.jpg"]


def test_item_photo_folder_import_is_non_recursive_supported_and_naturally_sorted():
    bridge = AppBridge()
    with TemporaryDirectory() as temp_dir:
        folder = Path(temp_dir)
        for name in ("10.jpg", "2.png", "1.JPEG", "notes.txt", "3.gif"):
            (folder / name).write_bytes(b"test")
        nested = folder / "nested"
        nested.mkdir()
        (nested / "0.webp").write_bytes(b"test")

        result = bridge.itemPhotoFiles(str(folder))

    assert result["ok"] is True
    assert [Path(path).name for path in result["files"]] == ["1.JPEG", "2.png", "10.jpg"]


def test_item_photo_folder_import_reports_empty_folder_cleanly():
    bridge = AppBridge()
    with TemporaryDirectory() as temp_dir:
        (Path(temp_dir) / "notes.txt").write_text("not an image", encoding="utf-8")
        result = bridge.itemPhotoFiles(temp_dir)

    assert result == {
        "ok": True,
        "files": [],
        "message": "No supported photos were found in this folder.",
    }


def test_photo_path_key_normalizes_file_urls_for_duplicate_detection():
    bridge = AppBridge()
    with TemporaryDirectory() as temp_dir:
        photo = Path(temp_dir) / "photo 1.jpg"
        photo.write_bytes(b"test")
        file_url = QUrl.fromLocalFile(str(photo)).toString()
        assert bridge.photoPathKey(file_url) == bridge.photoPathKey(str(photo))


def test_item_data_qml_keeps_manual_picker_and_adds_qml_folder_picker_and_visible_options():
    source = Path("src/fbmarketsuite/qml/dialogs/ItemDataWorkspace.qml").read_text(encoding="utf-8")
    assert 'text: "Choose Photos"' in source
    assert 'text: "Open Folder"' in source
    assert "FolderDialog" in source
    assert "WorkspaceOption" in source
    assert "border.width: 1" in source
    assert "photoPathKey" in source
    assert 'text:"Shuffle"' in source or 'text: "Shuffle"' in source
    assert "removeImage" in source
    assert "makeCover" in source


def test_qml_proxy_settings_use_existing_settings_storage():
    bridge = AppBridge()
    with patch("fbmarketsuite.bridge.app_bridge.SettingsStorage.save_settings", return_value=True) as save, patch(
        "fbmarketsuite.bridge.app_bridge.SettingsStorage.load_settings",
        return_value={"proxy_type": "HTTP", "proxy_lines": "host:8080", "proxy_pool_mode": "auto_failover"},
    ):
        assert bridge.saveProxySettings({"proxy_type": "HTTP", "proxy_lines": "host:8080", "proxy_pool_mode": "auto_failover"}) is True
    save.assert_called_once_with({"proxy_type": "HTTP", "proxy_lines": "host:8080", "proxy_pool_mode": "auto_failover"})


def test_production_qml_sources_have_no_widget_dialog_handoffs():
    from pathlib import Path

    bridge_source = Path("src/fbmarketsuite/bridge/app_bridge.py").read_text(encoding="utf-8")
    qml_source = "\n".join(path.read_text(encoding="utf-8") for path in Path("src/fbmarketsuite/qml").rglob("*.qml"))
    for forbidden in ("QFileDialog", "ItemDataDialog", "ProxySettingsDialog(self.parent()).exec", "openListingEditor", "openProxySettings"):
        assert forbidden not in bridge_source
    for forbidden in ("openListingEditor(", "openProxySettings(", "chooseCookieFile(", "chooseListingImages(", "chooseCsvOutput(", "launchAccountManually("):
        assert forbidden not in qml_source
