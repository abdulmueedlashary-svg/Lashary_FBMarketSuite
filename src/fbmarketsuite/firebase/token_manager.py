"""
Session Token Manager & Refresh Token Handling
"""

import json
import time
from typing import Dict, Any, Optional
from fbmarketsuite.storage.local_storage import LocalStorage


class TokenManager:
    """Stores and retrieves encrypted Firebase auth session tokens."""

    SESSION_FILE = "session.json"
    PROFILE_CACHE_FILE = "profile_cache.json"
    PROFILE_MAX_AGE_SECONDS = 24 * 60 * 60

    @classmethod
    def save_session(cls, uid: str, email: str, id_token: str, refresh_token: str) -> bool:
        """Protects both Firebase tokens before writing the session to disk."""
        encrypted_refresh = LocalStorage.encrypt_data(refresh_token)
        data = {
            "uid": uid,
            "email": email,
            "id_token": LocalStorage.encrypt_data(id_token),
            "refresh_token": encrypted_refresh,
        }
        return LocalStorage.save_json(cls.SESSION_FILE, data)

    @classmethod
    def save_cached_profile(cls, profile_dict: Dict[str, Any]) -> bool:
        """Saves cached user profile dictionary locally for instant zero-latency startup."""
        if not profile_dict or not isinstance(profile_dict, dict):
            return False
        try:
            payload = json.dumps({"verified_at": time.time(), "profile": profile_dict})
            protected = LocalStorage.encrypt_data(payload)
            return LocalStorage.save_json(cls.PROFILE_CACHE_FILE, {"protected": protected})
        except (TypeError, ValueError, RuntimeError):
            return False

    @classmethod
    def get_cached_profile(cls) -> Dict[str, Any]:
        """Read a protected entitlement cache within its original verification window."""
        raw = LocalStorage.load_json(cls.PROFILE_CACHE_FILE)
        protected = raw.get("protected") if isinstance(raw, dict) else None
        if not isinstance(protected, str) or not protected.startswith("dpapi:"):
            return {}
        try:
            decoded = json.loads(LocalStorage.decrypt_data(protected))
            stamp = float(decoded["verified_at"])
            if not 0 <= time.time() - stamp <= cls.PROFILE_MAX_AGE_SECONDS:
                return {}
            profile = decoded.get("profile")
            return {**profile, "_verified_at": stamp} if isinstance(profile, dict) else {}
        except (ValueError, TypeError, KeyError, AttributeError):
            return {}

    @classmethod
    def get_session(cls) -> Dict[str, Any]:
        """Loads the session, including legacy records with a plain ID token."""
        raw = LocalStorage.load_json(cls.SESSION_FILE)
        if not raw:
            return {}

        for key in ("id_token", "refresh_token"):
            raw[key] = LocalStorage.decrypt_data(raw.get(key, ""))
        return raw

    @classmethod
    def clear_session(cls) -> bool:
        """Clears local session and cached profile files on sign out."""
        LocalStorage.save_json(cls.PROFILE_CACHE_FILE, {})
        return LocalStorage.save_json(cls.SESSION_FILE, {})
