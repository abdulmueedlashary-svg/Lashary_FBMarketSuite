"""Telegram 1-Tap Mobile Closing Service for OmniSeller.

Enables sellers to receive instant buyer inquiry push notifications on Telegram
and trigger 1-tap automated closing responses directly from their phone.
"""

from __future__ import annotations

import json
import logging
import threading
import urllib.parse
import urllib.request
from typing import Any

from fbmarketsuite.storage.settings_storage import SettingsStorage


logger = logging.getLogger(__name__)


class TelegramBotService:
    """Service to deliver rich lead alerts to Telegram and handle 1-tap closing buttons."""

    _instance: TelegramBotService | None = None
    _lock = threading.Lock()

    def __init__(self) -> None:
        pass

    @classmethod
    def get_instance(cls) -> "TelegramBotService":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    @staticmethod
    def _get_credentials() -> tuple[str, str]:
        settings = SettingsStorage.load_settings()
        token = str(settings.get("telegram_bot_token") or "").strip()
        chat_id = str(settings.get("telegram_chat_id") or "").strip()
        return token, chat_id

    def is_configured(self) -> bool:
        token, chat_id = self._get_credentials()
        return bool(token and chat_id)

    def test_connection(self) -> dict[str, Any]:
        """Validates Telegram bot token by calling getMe API."""
        token, chat_id = self._get_credentials()
        if not token:
            return {"ok": False, "error": "Telegram Bot Token is not configured in Settings."}

        url = f"https://api.telegram.org/bot{token}/getMe"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "OmniSeller-App"})
            with urllib.request.urlopen(req, timeout=8.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if data.get("ok"):
                    bot_user = data.get("result", {}).get("username", "Bot")
                    # Send hello test message if chat_id is present
                    if chat_id:
                        self.send_lead_alert(
                            buyer_name="Test Lead",
                            listing_title="OmniSeller 2.0 Test Listing",
                            buyer_message="This is a test notification confirming your Telegram 1-Tap Closing Bot is connected!",
                            thread_id="test_thread",
                        )
                    return {"ok": True, "bot_username": bot_user, "message": f"Connected to @{bot_user}"}
                return {"ok": False, "error": data.get("description", "Unknown error")}
        except Exception as exc:
            return {"ok": False, "error": f"Connection failed: {exc}"}

    def send_lead_alert(
        self,
        buyer_name: str,
        listing_title: str,
        buyer_message: str,
        thread_id: str,
    ) -> bool:
        """Sends rich formatted lead notification with 1-tap inline closing buttons."""
        token, chat_id = self._get_credentials()
        if not token or not chat_id:
            return False

        first_name = buyer_name.split()[0] if buyer_name else "Buyer"
        text = (
            f"⚡ *OmniSeller Lead Alert*\n\n"
            f"👤 *Buyer:* {buyer_name}\n"
            f"🏷️ *Item:* {listing_title}\n"
            f"💬 *Inquiry:* \"{buyer_message}\"\n\n"
            f"Choose 1-tap instant reply:"
        )

        inline_keyboard = {
            "inline_keyboard": [
                [
                    {"text": "✅ Yes, Available", "callback_data": f"reply:{thread_id}:avail"},
                    {"text": "📞 Call Us Now", "callback_data": f"reply:{thread_id}:call"},
                ],
                [
                    {"text": "🔒 Hold for Today", "callback_data": f"reply:{thread_id}:hold"},
                    {"text": "🎯 Mark Converted", "callback_data": f"reply:{thread_id}:done"},
                ],
            ]
        }

        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "Markdown",
            "reply_markup": inline_keyboard,
        }

        try:
            data_bytes = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=data_bytes,
                headers={"Content-Type": "application/json", "User-Agent": "OmniSeller-App"},
            )
            with urllib.request.urlopen(req, timeout=8.0) as resp:
                res_data = json.loads(resp.read().decode("utf-8"))
                return bool(res_data.get("ok"))
        except Exception as exc:
            logger.warning("Telegram send_lead_alert failed: %s", exc)
            return False
