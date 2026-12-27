import json
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from fbmarketsuite.services.telemetry_service import TelemetryService
from fbmarketsuite.storage.settings_storage import SettingsStorage


def test_system_specs_collection():
    specs = TelemetryService.get_system_specs()
    assert specs["app_name"] == "OmniSeller"
    from fbmarketsuite.constants import APP_VERSION
    assert specs["app_version"] == APP_VERSION
    assert "os_name" in specs
    assert "architecture" in specs
    assert specs["cpu_cores"] >= 1
    assert "short_device_id" in specs


def test_record_crash_local_logging(tmp_path):
    with patch("fbmarketsuite.services.telemetry_service.get_logs_dir", return_value=tmp_path):
        payload = TelemetryService.record_crash(
            ValueError("Test division error"),
            context={"module": "unit_test", "action": "scrape"},
        )
        assert payload["error_type"] == "ValueError"
        assert "Test division error" in payload["error_message"]
        assert payload["context"]["module"] == "unit_test"

        crash_file = tmp_path / "crashes.jsonl"
        assert crash_file.is_file()
        content = crash_file.read_text(encoding="utf-8")
        assert "Test division error" in content
        assert "ValueError" in content


def test_eula_consent_settings_persistence(tmp_path):
    with patch("fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=tmp_path):
        # Save EULA consent
        saved = SettingsStorage.save_settings({
            "eula_accepted": True,
            "eula_accepted_at": "2026-10-21T00:00:00Z",
            "telemetry_opt_in": True,
        })
        assert saved is True

        loaded = SettingsStorage.load_settings()
        assert loaded["eula_accepted"] is True
        assert loaded["eula_accepted_at"] == "2026-10-21T00:00:00Z"
        assert loaded["telemetry_opt_in"] is True
        assert TelemetryService.is_telemetry_enabled() is True
