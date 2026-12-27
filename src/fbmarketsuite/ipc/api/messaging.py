"""Desktop API operations for messaging."""

from __future__ import annotations

import logging
import ctypes
import os
import time
from typing import Any
from fbmarketsuite.ipc.automation_controller import CommandError

logger = logging.getLogger(__name__)


class MessagingService:
    _auto_reply_runner: Any = None

    @classmethod
    def auto_reply_snapshot(cls, account_id: str | None = None) -> dict[str, Any]:
        from fbmarketsuite.storage.auto_reply_storage import AutoReplyStorage, PROMPT_PRESETS
        settings = AutoReplyStorage.load_settings()
        metrics = AutoReplyStorage.get_dashboard_metrics(account_id)
        history = AutoReplyStorage.load_history()[:50]
        conversations = AutoReplyStorage.load_conversations(account_id=account_id)[:100]
        leads = AutoReplyStorage.load_leads(account_id=account_id)[:100]
        is_running = cls._auto_reply_runner is not None and cls._auto_reply_runner.is_active()
        return {
            "ok": True,
            "running": is_running,
            "settings": settings,
            "presets": list(PROMPT_PRESETS.keys()),
            "metrics": metrics,
            "today_replies": AutoReplyStorage.get_today_reply_count(),
            "history": history,
            "conversations": conversations,
            "leads": leads,
        }

    @classmethod
    def start_auto_reply(cls, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        from fbmarketsuite.automation.auto_reply_runner import AutoReplyRunner
        from fbmarketsuite.storage.auto_reply_storage import AutoReplyStorage
        if cls._auto_reply_runner and cls._auto_reply_runner.is_active():
            return {"ok": True, "message": "Auto reply runner is already active."}

        target_accounts = (payload or {}).get("target_accounts")
        runner = AutoReplyRunner()
        if target_accounts:
            runner.set_target_accounts(target_accounts)

        runner.start()
        cls._auto_reply_runner = runner
        return {"ok": True, "message": "AI Auto Reply service started successfully."}

    @classmethod
    def stop_auto_reply(cls) -> dict[str, Any]:
        if cls._auto_reply_runner:
            cls._auto_reply_runner.stop()
            cls._auto_reply_runner = None
        return {"ok": True, "message": "AI Auto Reply service stopped."}

    @classmethod
    def save_auto_reply_settings(cls, payload: dict[str, Any]) -> dict[str, Any]:
        from fbmarketsuite.storage.auto_reply_storage import AutoReplyStorage
        ok = AutoReplyStorage.save_settings(payload)
        return {"ok": ok, "settings": AutoReplyStorage.load_settings()}

    @classmethod
    def save_account_business_profile(cls, payload: dict[str, Any]) -> dict[str, Any]:
        from fbmarketsuite.storage.auto_reply_storage import AutoReplyStorage
        account_id = str(payload.get("account_id") or "").strip()
        if not account_id:
            raise CommandError("account_id is required.")
        ok = AutoReplyStorage.save_account_profile(account_id, payload)
        return {"ok": ok}

    @classmethod
    def update_lead(cls, payload: dict[str, Any]) -> dict[str, Any]:
        from fbmarketsuite.storage.auto_reply_storage import AutoReplyStorage
        lead_id = str(payload.get("lead_id") or "").strip()
        stage = payload.get("stage")
        notes = payload.get("notes")
        ok = AutoReplyStorage.update_lead_stage(lead_id, stage, notes)
        return {"ok": ok}

    @classmethod
    def update_conversation(cls, payload: dict[str, Any]) -> dict[str, Any]:
        from fbmarketsuite.storage.auto_reply_storage import AutoReplyStorage
        from fbmarketsuite.models.lead_model import ConversationRecord
        conv_id = str(payload.get("thread_id") or payload.get("conv_id") or "").strip()
        if not conv_id:
            raise CommandError("thread_id is required.")
        draft = payload.get("draft")
        state = payload.get("state")

        # Load and update
        convs = AutoReplyStorage.load_conversations()
        for c in convs:
            if c.get("thread_id") == conv_id:
                if draft is not None:
                    c["draft_response"] = draft
                if state is not None:
                    c["state"] = state
                rec = ConversationRecord.from_dict(c)
                AutoReplyStorage.save_conversation(rec)
                return {"ok": True, "conversation": rec.to_dict()}
        return {"ok": False, "message": "Conversation not found."}

    @classmethod
    def clear_auto_reply_history(cls) -> dict[str, Any]:
        from fbmarketsuite.storage.auto_reply_storage import AutoReplyStorage
        ok = AutoReplyStorage.clear_history()
        return {"ok": ok}

    @classmethod
    def test_auto_reply_voice(cls, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        from fbmarketsuite.services.ai_reply_service import AIReplyService
        from fbmarketsuite.storage.auto_reply_storage import AutoReplyStorage
        body = payload or {}
        voice = str(body.get("voice") or "Puck")
        text = str(body.get("text") or "Hello! Yes, the item is still available. When would you like to pick it up?")
        api_key = str(body.get("apiKey") or body.get("api_key") or AutoReplyStorage.get_effective_api_key())
        model = str(body.get("model") or "gemini-2.5-flash-preview-tts")
        try:
            audio_path = AIReplyService.generate_voice_message(text, voice=voice, api_key=api_key, model=model)
            if audio_path and os.path.isfile(audio_path):
                # Play asynchronously on Windows native audio device
                try:
                    import winsound
                    winsound.PlaySound(audio_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                except Exception as snd_exc:
                    logger.debug("winsound audio playback: %s", snd_exc)
                return {
                    "ok": True,
                    "audio_path": audio_path,
                    "voice": voice,
                    "message": f"Generated and playing voice note sample ({voice})!",
                }
            return {
                "ok": False,
                "message": "Failed to synthesize voice. Please check your Gemini API key and quota in Settings.",
            }
        except Exception as exc:
            return {"ok": False, "message": f"Voice synthesis error: {str(exc)}"}

    @classmethod
    def test_rental_voice(cls, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        from fbmarketsuite.services.rental_voice_service import RentalVoiceService
        from fbmarketsuite.storage.auto_reply_storage import AutoReplyStorage
        body = payload or {}
        voice_id = str(body.get("voice_id") or body.get("voice") or RentalVoiceService.DEFAULT_VOICE)
        buyer_name = str(body.get("buyer_name") or "Sarah")
        inquiry_intent = str(body.get("intent") or "AVAILABILITY")
        custom_text = str(body.get("text") or "").strip()
        price = str(body.get("price") or "$1,500/mo")
        location = str(body.get("location") or "Downtown")

        if custom_text:
            spoken_script = custom_text
        else:
            spoken_script = RentalVoiceService.generate_rental_voice_script(
                buyer_name=buyer_name,
                inquiry_text="",
                price=price,
                location=location,
                sub_intent=inquiry_intent,
                is_urdu="ur-PK" in voice_id,
            )

        api_key = str(body.get("apiKey") or body.get("api_key") or AutoReplyStorage.get_effective_api_key())
        engine = str(body.get("engine") or "edge_neural")

        try:
            audio_path = RentalVoiceService.synthesize_rental_voice(
                spoken_script,
                voice_id=voice_id,
                api_key=api_key,
                engine=engine,
            )
            if audio_path and os.path.isfile(audio_path):
                try:
                    if audio_path.lower().endswith(".wav"):
                        import winsound
                        winsound.PlaySound(audio_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                    else:
                        import ctypes
                        alias = f"rental_prev_{int(time.time() * 1000) % 100000}"
                        winmm = ctypes.windll.winmm
                        winmm.mciSendStringW(f'open "{audio_path}" type mpegvideo alias {alias}', None, 0, None)
                        winmm.mciSendStringW(f"play {alias}", None, 0, None)
                except Exception as snd_exc:
                    logger.debug("Playback note: %s", snd_exc)

                voice_meta = RentalVoiceService.AVAILABLE_VOICES.get(voice_id, {})
                display_name = voice_meta.get("name", voice_id)
                return {
                    "ok": True,
                    "audio_path": audio_path,
                    "script": spoken_script,
                    "voice_id": voice_id,
                    "voice_name": display_name,
                    "message": f"Generated and playing realistic rental voice sample ({display_name})!",
                }
            return {
                "ok": False,
                "message": "Failed to synthesize rental voice sample.",
            }
        except Exception as exc:
            return {"ok": False, "message": f"Rental voice error: {str(exc)}"}

    @classmethod
    def get_rental_voice_script(cls, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        from fbmarketsuite.services.rental_voice_service import RentalVoiceService
        body = payload or {}
        buyer_name = str(body.get("buyer_name") or "Sarah")
        inquiry_text = str(body.get("inquiry_text") or "Is this house available for rent?")
        price = str(body.get("price") or "$1,500")
        location = str(body.get("location") or "")
        intent = str(body.get("intent") or "")
        is_urdu = bool(body.get("is_urdu", False))

        sub_intent = intent or RentalVoiceService.classify_rental_intent(inquiry_text)
        script = RentalVoiceService.generate_rental_voice_script(
            buyer_name=buyer_name,
            inquiry_text=inquiry_text,
            price=price,
            location=location,
            sub_intent=sub_intent,
            is_urdu=is_urdu,
        )
        companion = RentalVoiceService.generate_companion_text(
            buyer_name=buyer_name,
            sub_intent=sub_intent,
        )
        return {
            "ok": True,
            "intent": sub_intent,
            "script": script,
            "companion_text": companion,
        }

    @classmethod
    def test_auto_reply_model(cls, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        from fbmarketsuite.services.ai_reply_service import AIReplyService
        from fbmarketsuite.storage.auto_reply_storage import AutoReplyStorage
        body = payload or {}
        model = str(body.get("model") or "gemini-flash-latest")
        api_key = str(body.get("apiKey") or body.get("api_key") or AutoReplyStorage.get_effective_api_key())
        ok, msg = AIReplyService.test_api_connection(api_key, model=model)
        return {"ok": ok, "message": msg, "model": model}
