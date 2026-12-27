
import json
import time
from unittest.mock import patch

from fbmarketsuite.firebase.token_manager import TokenManager
from fbmarketsuite.ipc.api.workspace import WorkspaceService
from fbmarketsuite.storage.local_storage import LocalStorage
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage


def test_backup_keeps_new_credentials_and_ignores_unapproved_fields(tmp_path, monkeypatch):
    monkeypatch.setattr("fbmarketsuite.storage.local_storage.get_user_data_dir", lambda: tmp_path)
    LocalStorage.save_json("settings.json", {"voice_alerts": False, "proxy_lines": "test-private-setting"})
    backup = LocalStorage.create_backup("Before update")
    assert backup["ok"]
    payload = LocalStorage.load_json(f"backups/{backup['backup_id']}.json")
    assert payload["settings"] == {"voice_alerts": False}
    LocalStorage.save_json("settings.json", {"voice_alerts": True, "proxy_lines": "current setting"})
    assert LocalStorage.restore_backup(backup["backup_id"])["ok"]
    assert LocalStorage.load_json("settings.json")["proxy_lines"] == "current setting"
    assert LocalStorage.load_json("settings.json")["voice_alerts"] is False
    assert LocalStorage.create_backup("invalid.label")["ok"] is False
    assert LocalStorage.restore_backup("report.json")["ok"] is False


def test_license_cache_rejects_plaintext_and_stale_entitlements():
    with patch.object(LocalStorage, "load_json", return_value={"uid": "test-account", "status": "active"}):
        assert TokenManager.get_cached_profile() == {}
    with patch.object(LocalStorage, "load_json", return_value={"protected": "dpapi:test-record"}), patch.object(
        LocalStorage, "decrypt_data", side_effect=[
            json.dumps({"verified_at": time.time() - TokenManager.PROFILE_MAX_AGE_SECONDS - 60, "profile": {"uid": "test-account"}}),
            json.dumps({"verified_at": time.time() - 60, "profile": {"uid": "test-account"}}),
        ],
    ):
        assert TokenManager.get_cached_profile() == {}
        assert TokenManager.get_cached_profile()["uid"] == "test-account"


def test_bulk_restrictions_and_log_tail_keep_current_status(tmp_path, monkeypatch):
    monkeypatch.setattr("fbmarketsuite.storage.local_storage.get_user_data_dir", lambda: tmp_path)
    LocalStorage.save_json("marketplace_account_restrictions.json", {"account_restrictions": [
        {"account_id": "blocked", "blocked_operation": "CREATE_LISTING", "reset_at": "UNKNOWN"},
        {"account_id": "expired", "blocked_operation": "CREATE_LISTING", "reset_at": "2020-01-01T00:00:00Z"},
        {"account_id": "inactive", "blocked_operation": "CREATE_LISTING", "active": False},
    ]})
    assert WorkspaceStorage.active_account_restriction_ids("CREATE_LISTING") == {"blocked"}
    monkeypatch.setattr("fbmarketsuite.ipc.api.workspace.get_logs_dir", lambda: tmp_path)
    (tmp_path / "application.log").write_text("older line\n" * 20_000 + "most recent\nlast message\n", encoding="utf-8")
    assert WorkspaceService.logs(2) == ["most recent", "last message"]
