import json
from unittest.mock import patch

import pytest

from fbmarketsuite.services.gemini_service import GeminiService, GeminiServiceError
from fbmarketsuite.storage.settings_storage import SettingsStorage


class _Response:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps({
            "candidates": [{"content": {"parts": [{"text": "Improved text"}]}}]
        }).encode("utf-8")


def test_public_settings_never_exposes_ai_key():
    with patch.object(SettingsStorage, "load_settings", return_value={"ai_enabled": True}), patch.object(
        SettingsStorage, "has_ai_api_key", return_value=True
    ):
        public = SettingsStorage.public_settings()
    assert public["ai_key_configured"] is True
    assert not any("api_key" in key or "encrypted" in key for key in public)


def test_gemini_request_uses_header_and_returns_text():
    captured = {}

    def open_request(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return _Response()

    with patch.object(
        SettingsStorage,
        "load_settings",
        return_value={"ai_enabled": True, "ai_model": "gemini-test"},
    ), patch.object(SettingsStorage, "load_ai_api_key", return_value="test-key"), patch(
        "fbmarketsuite.services.gemini_service.urlopen", side_effect=open_request
    ):
        result = GeminiService.improve_listing("Chair", "Good chair")
    assert result == "Improved text"
    assert captured["request"].headers["X-goog-api-key"] == "test-key"
    assert "test-key" not in captured["request"].full_url


def test_gemini_requires_explicit_enablement():
    with patch.object(SettingsStorage, "load_settings", return_value={"ai_enabled": False}):
        with pytest.raises(GeminiServiceError, match="turned off"):
            GeminiService.test_connection()
