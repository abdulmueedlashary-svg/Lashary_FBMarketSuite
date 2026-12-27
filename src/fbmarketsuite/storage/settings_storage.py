"""
User Settings & Appearance Storage Manager
"""

from typing import Dict, Any, Optional
from fbmarketsuite.storage.local_storage import LocalStorage


class SettingsStorage:
    """Manages application settings, UI themes, custom browser paths, and proxy options."""

    SETTINGS_FILE = "settings.json"

    DEFAULT_SETTINGS = {
        "theme": "SYSTEM",  # "SYSTEM", "LIGHT", "DARK"
        "theme_mode": "system",  # "system", "light", "dark", "azuro"
        "color_grade": "NORMAL",  # "NORMAL", "HIGH", "NEON"
        "visual_quality": "AUTO",  # "AUTO", "BALANCED", "PERFORMANCE", "HIGHEST"
        "reduce_motion": False,
        "custom_chrome_path": "",
        "custom_edge_path": "",
        "custom_ixbrowser_path": "",
        "browser_launch_mode": "auto",
        "proxy_type": "HTTP",  # "HTTP", "SOCKS5", "NONE"
        "proxy_lines": "",
        "batch_size": 3,
        "batch_delay_seconds": 0.0,
        "auto_save": True,
        "automation_execution_mode": "DRAFT_PUBLISH",
        # Prepare every ready tab, click Publish across the batch, then verify
        # outcomes. The legacy per-listing verified path remains selectable.
        "publish_strategy": "batch",
        "automation_max_actions": 200,
        "automation_slow_mo_ms": 0,
        "resource_aware_parallelism": True,
        # Phase 1 uses a bounded adaptive pool. Five is the normal conservative
        # start; the runner may ramp to ten-twenty or throttle if RAM is low.
        "draft_creation_batch_size": 5,
        "max_draft_creation_concurrency": 10,
        "max_publish_concurrency": 100,
        "publish_settlement_timeout_seconds": 120.0,
        "publish_settlement_poll_seconds": 2.0,
        # Delete runners are available, but the UI always requires a separate
        # destructive-action confirmation immediately before every run.
        "allow_destructive_automation": True,
        "capture_automation_evidence": True,
        "voice_alerts": True,
        "voice_errors": True,
        "voice_warnings": True,
        "voice_completion": True,
        "voice_volume": 80,
        "ai_model": "gemini-flash-latest",
        "ai_provider": "gemini",
        "sms_provider": "smsotps",  # "smsotps", "sms_activate", "5sim", "daisysms"
        "sms_country": "US",
        "sms_timeout_seconds": 120,
        "sms_max_retries": 3,
        "auto_verify_checkpoint": True,
        "workflow_route": "ad_and_verify",  # "ad_only", "ad_and_verify", "verify_only"
        "eula_accepted": False,
        "eula_accepted_at": "",
        "telemetry_opt_in": False,
    }

    AI_KEY_FILE = "gemini_key.bin"
    SMS_KEY_FILE = "sms_key.bin"

    @classmethod
    def load_settings(cls) -> Dict[str, Any]:
        """Loads user settings merged with default values."""
        saved = LocalStorage.load_json(cls.SETTINGS_FILE)
        merged = cls.DEFAULT_SETTINGS.copy()
        merged.update(saved)
        if merged.get("ai_provider") == "gemini" and merged.get("ai_model"):
            try:
                from fbmarketsuite.ai import get_model_registry
                merged["ai_model"] = get_model_registry().resolve_canonical_model(merged["ai_model"])
            except Exception:
                pass
        return merged

    @classmethod
    def save_settings(cls, settings: Dict[str, Any]) -> bool:
        """Saves user settings dictionary to disk."""
        current = cls.load_settings()
        if "theme_mode" in settings and settings["theme_mode"]:
            settings["theme"] = str(settings["theme_mode"]).upper()
        elif "theme" in settings and settings["theme"]:
            settings["theme_mode"] = str(settings["theme"]).lower()
        current.update(settings)
        return LocalStorage.save_json(cls.SETTINGS_FILE, current)

    @classmethod
    def get_ai_api_key(cls) -> Optional[str]:
        """Loads and decrypts the saved Gemini AI API key if present."""
        raw = LocalStorage.load_json(cls.AI_KEY_FILE)
        if isinstance(raw, dict) and "key" in raw:
            decrypted = LocalStorage.decrypt_data(str(raw.get("key", "")))
            if decrypted:
                return decrypted
        return None

    @classmethod
    def load_ai_api_key(cls) -> Optional[str]:
        """Alias for get_ai_api_key."""
        return cls.get_ai_api_key()

    @classmethod
    def has_ai_api_key(cls) -> bool:
        """Checks if a valid AI API key is configured."""
        return bool(cls.get_ai_api_key())

    @classmethod
    def save_ai_api_key(cls, key: str) -> bool:
        """Encrypts and saves the Gemini AI API key to disk."""
        if not key:
            return LocalStorage.save_json(cls.AI_KEY_FILE, {"key": ""})
        try:
            encrypted = LocalStorage.encrypt_data(key.strip())
            return LocalStorage.save_json(cls.AI_KEY_FILE, {"key": encrypted})
        except Exception:
            return False

    @classmethod
    def get_sms_api_key(cls) -> Optional[str]:
        """Loads and decrypts the saved SMS OTP API key if present."""
        raw = LocalStorage.load_json(cls.SMS_KEY_FILE)
        if isinstance(raw, dict) and "key" in raw:
            decrypted = LocalStorage.decrypt_data(str(raw.get("key", "")))
            if decrypted:
                return decrypted
        return None

    @classmethod
    def has_sms_api_key(cls) -> bool:
        """Checks if an SMS API key is configured."""
        return bool(cls.get_sms_api_key())

    @classmethod
    def save_sms_api_key(cls, key: str) -> bool:
        """Encrypts and saves the SMS OTP API key to disk."""
        if not key:
            return LocalStorage.save_json(cls.SMS_KEY_FILE, {"key": ""})
        try:
            encrypted = LocalStorage.encrypt_data(key.strip())
            return LocalStorage.save_json(cls.SMS_KEY_FILE, {"key": encrypted})
        except Exception:
            return False

    @classmethod
    def backup_keys(cls) -> frozenset[str]:
        # The release's typed settings define the backup schema. Credential,
        # proxy and webhook fields remain in the current installation.
        restricted = ("secret", "token", "password", "webhook", "proxy", "api_key", "chat_id")
        return frozenset(
            key for key in cls.DEFAULT_SETTINGS if not any(part in key for part in restricted)
        )

    @classmethod
    def public_settings(cls) -> Dict[str, Any]:
        """Returns safe settings for presentation in UI/IPC, plus status flags."""
        settings = cls.load_settings()
        settings["ai_key_configured"] = bool(cls.has_ai_api_key())
        settings["sms_key_configured"] = bool(cls.has_sms_api_key())
        settings["proxy_configured"] = bool(str(settings.get("proxy_lines", "")).strip())
        return settings
