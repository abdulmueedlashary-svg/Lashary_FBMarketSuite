"""Real-Time Mobile Push Notification Webhook Service (Telegram, Discord, Custom Webhooks)."""

from __future__ import annotations

import json
import logging
import threading
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from typing import Any, Dict, Optional, Tuple

from fbmarketsuite.storage.settings_storage import SettingsStorage

_log = logging.getLogger(__name__)


class WebhookNotificationService:
    """Dispatches instant push notifications to seller smartphones via Telegram, Discord, or Webhooks."""

    EVENT_ICONS = {
        "CHECKPOINT_2FA": "🚨",
        "RATE_LIMIT": "⚠️",
        "BATCH_COMPLETED": "✅",
        "HIGH_INTENT_LEAD": "💎",
        "RESTRICTION": "🛑",
        "TEST": "🔔",
    }

    @classmethod
    def send_telegram(cls, bot_token: str, chat_id: str, message: str) -> Tuple[bool, str]:
        """Send message via official Telegram Bot API."""
        if not bot_token or not chat_id:
            return False, "Telegram bot token and chat ID are required."

        url = f"https://api.telegram.org/bot{bot_token.strip()}/sendMessage"
        payload = {
            "chat_id": str(chat_id).strip(),
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        return cls._post_json(url, payload)

    @classmethod
    def send_discord(cls, webhook_url: str, title: str, description: str, color: int = 0x38BDF8) -> Tuple[bool, str]:
        """Send embed notification via Discord Webhook."""
        if not webhook_url or not webhook_url.startswith("http"):
            return False, "Invalid Discord webhook URL."

        payload = {
            "embeds": [
                {
                    "title": title,
                    "description": description,
                    "color": color,
                    "footer": {"text": "Lashary FB Market Suite • Real-time Sentinel"},
                }
            ]
        }
        return cls._post_json(webhook_url.strip(), payload)

    @classmethod
    def send_generic_webhook(cls, url: str, payload: Dict[str, Any]) -> Tuple[bool, str]:
        """Send JSON payload to custom webhook or WhatsApp gateway."""
        if not url or not url.startswith("http"):
            return False, "Invalid webhook URL."
        return cls._post_json(url.strip(), payload)

    @classmethod
    def _post_json(cls, url: str, payload: Dict[str, Any], timeout: float = 6.0) -> Tuple[bool, str]:
        body = json.dumps(payload).encode("utf-8")
        req = Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "LasharyFBMarketSuite/3.0 Sentinel",
            },
            method="POST",
        )
        try:
            with urlopen(req, timeout=timeout) as resp:
                status = resp.getcode()
                if 200 <= status < 300:
                    return True, "Notification sent successfully."
                return False, f"Server responded with HTTP {status}"
        except HTTPError as exc:
            return False, f"HTTP Error {exc.code}: {exc.reason}"
        except (URLError, TimeoutError, OSError) as exc:
            return False, f"Connection error: {exc}"

    @classmethod
    def notify(
        cls,
        event_type: str,
        title: str,
        details: str,
        account_name: str = "",
        async_dispatch: bool = True,
    ) -> None:
        """Unified notification dispatcher. Checks user settings and sends to enabled platforms."""
        settings = SettingsStorage.load_settings()
        if not settings.get("enable_webhook_alerts", False):
            return

        icon = cls.EVENT_ICONS.get(event_type, "🔔")
        acc_str = f"Account: <b>{account_name}</b>\n" if account_name else ""
        tg_text = f"{icon} <b>{title}</b>\n{acc_str}{details}"
        dc_desc = f"{acc_str}{details}"

        # Color mapping for Discord embeds
        color_map = {
            "CHECKPOINT_2FA": 0xEF4444,  # Red
            "RESTRICTION": 0xEF4444,     # Red
            "RATE_LIMIT": 0xEAB308,      # Yellow
            "BATCH_COMPLETED": 0x22C55E, # Green
            "HIGH_INTENT_LEAD": 0x38BDF8,# Blue
            "TEST": 0xA855F7,            # Purple
        }
        color = color_map.get(event_type, 0x38BDF8)

        def _dispatch():
            tg_token = settings.get("telegram_bot_token", "").strip()
            tg_chat = settings.get("telegram_chat_id", "").strip()
            if tg_token and tg_chat:
                cls.send_telegram(tg_token, tg_chat, tg_text)

            dc_url = settings.get("discord_webhook_url", "").strip()
            if dc_url:
                cls.send_discord(dc_url, f"{icon} {title}", dc_desc, color=color)

        if async_dispatch:
            threading.Thread(target=_dispatch, daemon=True, name="WebhookSentinel").start()
        else:
            _dispatch()
