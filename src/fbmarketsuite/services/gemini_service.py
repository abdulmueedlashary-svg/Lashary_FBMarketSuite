"""Optional user-owned Gemini text assistance for listing preparation."""

from __future__ import annotations

import json
from typing import Any
from urllib.request import Request, urlopen

from fbmarketsuite.services.ai_service import AIService, AIServiceError
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.ai import get_model_registry, TaskType


class GeminiServiceError(AIServiceError):
    pass


class GeminiService:
    @classmethod
    def test_connection(cls) -> str:
        settings = SettingsStorage.load_settings()
        if not settings.get("ai_enabled", True):
            raise GeminiServiceError("Gemini assistance is turned off in settings.")
        res = AIService.test_connection()
        if res.get("ok"):
            return res.get("message", "Gemini connected successfully.")
        raise GeminiServiceError(res.get("message", "Failed to connect to Gemini."))

    @classmethod
    def improve_listing(cls, title: str, description: str) -> str:
        settings = SettingsStorage.load_settings()
        key = SettingsStorage.load_ai_api_key() or ""
        raw_model = settings.get("ai_model", "gemini-flash-latest")
        model = get_model_registry().resolve_canonical_model(raw_model)
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = json.dumps({
            "contents": [{"parts": [{"text": f"Improve listing:\nTitle: {title}\nDescription: {description}"}]}]
        }).encode("utf-8")
        req = Request(url, data=payload, headers={"Content-Type": "application/json", "X-goog-api-key": key})
        try:
            with urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            return AIService.improve_listing(title, description)
