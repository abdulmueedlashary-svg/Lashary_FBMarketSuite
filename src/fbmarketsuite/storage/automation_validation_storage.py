"""Stores the latest real result for each automation runner."""

from datetime import datetime, timezone

from fbmarketsuite.automation.registry import AUTOMATION_BY_KEY
from fbmarketsuite.storage.local_storage import LocalStorage


class AutomationValidationStorage:
    FILE_NAME = "automation_validation.json"

    @classmethod
    def load(cls) -> dict:
        data = LocalStorage.load_json(cls.FILE_NAME).get("automations", {})
        if not isinstance(data, dict):
            return {}
        return {key: value for key, value in data.items() if key in AUTOMATION_BY_KEY}

    @classmethod
    def record(cls, key: str, status: str, success: bool, message: str) -> bool:
        data = cls.load()
        data[key] = {
            "status": status,
            "success": bool(success),
            "message": message,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }
        return LocalStorage.save_json(cls.FILE_NAME, {"automations": data})
