import base64
import shutil
import subprocess
from fbmarketsuite.utils.silent_process import silent_run
import json
import logging
import os
import re
import time
import uuid
import wave
from pathlib import Path
from typing import Any

import requests

from fbmarketsuite.constants import get_user_data_dir
from fbmarketsuite.models.lead_model import AccountProfile, BuyerIntent
from fbmarketsuite.services.lead_intelligence_service import LeadIntelligenceService
from fbmarketsuite.ai import get_model_registry, TaskType

_log = logging.getLogger("fbmarketsuite.services.ai_reply_service")


class AIReplyService:
    GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    DEFAULT_TEXT_MODEL = "gemini-flash-latest"
    DEFAULT_TTS_MODEL = "gemini-3.8-flash-lite-tts"
    FALLBACK_TTS_MODELS = ["gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts"]
    DEFAULT_STT_MODEL = "gemini-3.5-transcribe"
    AVAILABLE_VOICES = ["Puck", "Aoede", "Charon", "Kore", "Fenrir"]

    @classmethod
    def generate_reply(
        cls,
        messages: list[dict[str, str]],
        item_context: dict[str, Any] | None = None,
        custom_instructions: str = "",
        api_key: str = "",
        model: str = "gemini-flash-latest",
        account_profile: AccountProfile | None = None,
    ) -> str:
        """Generate a natural, context-aware reply using Gemini AI or fallback intent engine."""
        item_ctx = item_context or {}
        instructions = custom_instructions.strip()
        last_msg = ""
        for m in reversed(messages):
            if m.get("role") == "user" and m.get("text"):
                last_msg = m["text"].strip()
                break

        # Attempt Gemini AI generation if API key is provided
        clean_key = str(api_key or "").strip()
        if clean_key:
            try:
                ai_reply = cls._call_gemini(
                    messages=messages,
                    item_context=item_ctx,
                    custom_instructions=instructions,
                    api_key=clean_key,
                    model=model or cls.DEFAULT_TEXT_MODEL,
                    account_profile=account_profile,
                )
                if ai_reply:
                    is_valid, validated = LeadIntelligenceService.validate_response(
                        ai_reply, account_profile=account_profile, listing_context=item_ctx
                    )
                    if is_valid and validated:
                        return validated
                    _log.warning("Gemini response failed policy validation: %s", validated)
            except Exception as exc:
                _log.warning("Gemini AI generation failed, falling back to rule engine: %s", exc)

        # Robust Creative Fallback Intent Engine
        fallback_reply = cls._fallback_rule_response(
            last_msg, item_ctx, instructions, account_profile=account_profile
        )
        _, validated_fallback = LeadIntelligenceService.validate_response(
            fallback_reply, account_profile=account_profile, listing_context=item_ctx
        )
        return validated_fallback or fallback_reply

    @classmethod
    def _call_gemini(
        cls,
        messages: list[dict[str, str]],
        item_context: dict[str, Any],
        custom_instructions: str,
        api_key: str,
        model: str,
        account_profile: AccountProfile | None = None,
    ) -> str | None:
        """Call Google Gemini REST API with strictly alternating user/model turns and account rules."""
        resolved_model = get_model_registry().resolve_canonical_model(model or cls.DEFAULT_TEXT_MODEL)
        endpoint = cls.GEMINI_API_URL.format(model=resolved_model)
        url = f"{endpoint}?key={api_key}"

        title = str(item_context.get("title", "")).strip() or "Marketplace Item"
        price = str(item_context.get("price", "")).strip()
        location = str(item_context.get("location", "")).strip()
        desc = str(item_context.get("description", "")).strip()
        prof = account_profile or AccountProfile(account_id="")

        system_parts = [
            f"You are an AI sales assistant helping a seller on Facebook Marketplace for business vertical: '{prof.vertical}'.",
            f"Tone of voice: {prof.tone}.",
            f"Seller Custom Rules & Instructions:\n{custom_instructions or prof.custom_rules}" if (custom_instructions or prof.custom_rules) else "",
            f"Listing Title: {title}",
            f"Listing Price: {price}" if price else "",
            f"Seller Location: {location}" if location else "",
            f"Listing Description: {desc}" if desc else "",
            f"Configured Phone / WhatsApp: {prof.phone}" if prof.phone else "",
            f"Delivery Policy: {prof.delivery_policy} ({prof.delivery_details})" if prof.delivery_details else f"Delivery Policy: {prof.delivery_policy}",
            f"Price Policy: {prof.price_policy} (Max discount allowed: {prof.max_discount})" if prof.max_discount else f"Price Policy: {prof.price_policy}",
            f"Preferred Call to Action: {prof.preferred_cta}",
            (
                "CRITICAL OPERATIONAL GUIDELINES:\n"
                "- Reply directly to the buyer as the seller.\n"
                "- Generate a creative, natural, and context-specific response. Never send repetitive generic replies.\n"
                "- Answer the buyer's exact question using the listing and account data.\n"
                "- Keep response strictly between 1 and 3 short sentences.\n"
                "- If buyer asks for phone or says 'call me', ONLY provide the configured phone above. Never invent numbers.\n"
                "- If buyer asks about delivery, strictly follow the Delivery Policy.\n"
                "- If buyer negotiates price, strictly follow the Price Policy.\n"
                "- Never invent prices, warranties, or specs not present in listing data.\n"
                "- If information is unknown, ask for clarification or propose a pickup time."
            ),
        ]
        system_instruction_text = "\n".join(part for part in system_parts if part)

        # Build message history turns ensuring strict role alternation (required by Gemini API)
        raw_turns: list[dict[str, Any]] = []
        for msg in messages:
            role = "user" if msg.get("role") == "user" else "model"
            text = str(msg.get("text", "")).strip()
            if text:
                raw_turns.append({"role": role, "text": text})

        if not raw_turns:
            return None

        # Consolidate consecutive turns of the same role into multiple parts
        consolidated: list[dict[str, Any]] = []
        for turn in raw_turns:
            role = turn["role"]
            text = turn["text"]
            if consolidated and consolidated[-1]["role"] == role:
                consolidated[-1]["parts"].append({"text": text})
            else:
                consolidated.append({"role": role, "parts": [{"text": text}]})

        # Gemini requires the first turn to have role 'user'
        if consolidated and consolidated[0]["role"] != "user":
            consolidated.pop(0)

        # Gemini requires the last turn to have role 'user'
        while consolidated and consolidated[-1]["role"] != "user":
            consolidated.pop()

        if not consolidated:
            return None

        payload = {
            "contents": consolidated,
            "system_instruction": {"parts": [{"text": system_instruction_text}]},
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 200,
            },
        }

        try:
            resp = requests.post(url, json=payload, timeout=9.0)
            if resp.status_code == 200:
                return cls._extract_candidate_text(resp.json())

            # If 400 Bad Request (e.g. system_instruction unsupported on certain tier/endpoint),
            # retry by embedding system instruction directly into first user message
            if resp.status_code == 400:
                _log.debug("Gemini returned 400 with system_instruction, retrying with embedded prompt...")
                fallback_contents = list(consolidated)
                first_text = fallback_contents[0]["parts"][0]["text"]
                fallback_contents[0]["parts"][0]["text"] = (
                    f"[System Instructions & Seller Context]\n{system_instruction_text}\n\n"
                    f"[Buyer Message]\n{first_text}"
                )
                retry_payload = {
                    "contents": fallback_contents,
                    "generationConfig": {"temperature": 0.7, "maxOutputTokens": 200},
                }
                retry_resp = requests.post(url, json=retry_payload, timeout=9.0)
                if retry_resp.status_code == 200:
                    return cls._extract_candidate_text(retry_resp.json())
                _log.warning("Gemini retry failed HTTP %s: %s", retry_resp.status_code, retry_resp.text[:200])
            else:
                _log.warning("Gemini API error HTTP %s: %s", resp.status_code, resp.text[:200])
        except Exception as exc:
            _log.warning("Gemini request exception: %s", exc)

        return None

    @staticmethod
    def _extract_candidate_text(data: dict) -> str | None:
        candidates = data.get("candidates", [])
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            if parts and "text" in parts[0]:
                cleaned = parts[0]["text"].strip()
                if (cleaned.startswith('"') and cleaned.endswith('"')) or (
                    cleaned.startswith("'") and cleaned.endswith("'")
                ):
                    cleaned = cleaned[1:-1].strip()
                return cleaned
        return None

    @classmethod
    def _fallback_rule_response(
        cls,
        customer_message: str,
        item_context: dict[str, Any],
        custom_instructions: str = "",
        account_profile: AccountProfile | None = None,
    ) -> str:
        """Intelligent, rule-based non-repetitive fallback engine with vertical and account integration."""
        msg = customer_message.casefold().strip()
        title = str(item_context.get("title", "")).strip() or "the item"
        price = str(item_context.get("price", "")).strip()
        location = str(item_context.get("location", "")).strip()
        prof = account_profile or AccountProfile(account_id="")

        phone = prof.phone.strip()
        vertical = prof.vertical
        delivery_policy = prof.delivery_policy
        delivery_details = prof.delivery_details.strip()
        price_policy = prof.price_policy
        max_discount = prof.max_discount.strip()

        # Extract extra guidance from custom instructions if present
        extra_note = ""
        if custom_instructions:
            inst_lower = custom_instructions.casefold()
            if "cash" in inst_lower and "zelle" in inst_lower:
                extra_note = " Payment is cash or Zelle on pickup."
            elif "cash" in inst_lower:
                extra_note = " Payment is cash upon pickup."
            elif "zelle" in inst_lower:
                extra_note = " Payment is cash or Zelle on pickup."

        # Deterministic seed for creative variation across inquiries
        var_idx = abs(hash(msg + title)) % 6

        # 1. Human Escalation Intent
        is_esc, _ = LeadIntelligenceService.check_human_escalation(msg, prof.escalation_keywords)
        if is_esc:
            if prof.fallback_action == "HUMAN_REVIEW":
                return "Hi! I have noted your message and am forwarding this directly to our manager for personal review. We will get back to you shortly."
            return "Hi! Thanks for bringing this to our attention. We are looking into this right away to make sure it is resolved."

        # 2. Phone / Call Inquiry ("call me", "what's your number", etc.)
        if any(term in msg for term in ("phone", "call", "number", "contact", "text me", "reach you", "whatsapp")):
            if phone:
                phone_variations = [
                    f"Hi! You can call or WhatsApp me directly at {phone}. Looking forward to speaking with you!",
                    f"Hello! Feel free to reach me at {phone} on call or WhatsApp for quick coordination.",
                    f"Hi! My contact number is {phone}. Give me a call or text when you're ready to arrange details.",
                    f"Sure! You can reach me directly at {phone}. Let me know if you have any questions!",
                    f"Hi there! Please call or message me at {phone} and we can coordinate pickup smoothly.",
                    f"Hello! You can reach our phone or WhatsApp at {phone}. When would you like to speak?",
                ]
                return phone_variations[var_idx % len(phone_variations)]
            return "Hi! I prefer to communicate directly here on Marketplace for safety and fast coordination. Let me know when you'd like to pick it up!"

        # 3. Delivery / Shipping Inquiry
        if any(term in msg for term in ("deliver", "delivery", "ship", "shipping", "drop off")):
            if delivery_policy == "DELIVERY_AVAILABLE":
                det = f" ({delivery_details})" if delivery_details else ""
                delivery_variations = [
                    f"Hi! Yes, delivery is available{det}. What area or zip code are you located in?",
                    f"Hello! We can arrange delivery for you{det}. Where would you like it delivered?",
                    f"Hi! Delivery is an option{det}. Please share your general location to confirm details!",
                ]
                return delivery_variations[var_idx % len(delivery_variations)]
            loc_clause = f" in {location}" if location else ""
            pickup_variations = [
                f"Hi! Local pickup is preferred{loc_clause}. When are you available to meet?",
                f"Hello! We are currently only offering local pickup{loc_clause}. What time works for you?",
                f"Hi! This item is for pickup only{loc_clause}. Let me know what day suits you best!",
            ]
            return pickup_variations[var_idx % len(pickup_variations)]

        # 4. Price / Negotiation / Offers
        if any(term in msg for term in ("lowest", "bottom dollar", "discount", "offer", "less", "firm", "best price", "will you take")):
            clean_p = price if price.startswith("$") else (f"${price}" if price else "")
            if price_policy == "FIRM" or not max_discount:
                price_variations = [
                    f"Hi! The price is firm{f' at {clean_p}' if clean_p else ''} right now. Let me know if you would like to arrange pickup!",
                    f"Hello! {f'{clean_p} is' if clean_p else 'The listed price is'} the firm price given the condition. Happy to arrange a pickup time if you're interested!",
                    f"Hi! Thanks for the offer, but the price is firm{f' at {clean_p}' if clean_p else ''}. Let me know if you'd still like to take it!",
                    f"Hello! The price is set and non-negotiable{f' at {clean_p}' if clean_p else ''}. What day works best for you to see it?",
                    f"Hi there! The listed price is firm, but feel free to let me know if you would like to inspect it!",
                    f"Hi! We are keeping the price firm{f' at {clean_p}' if clean_p else ''}. Let me know if you would like to inspect it in person!",
                ]
                return price_variations[var_idx % len(price_variations)]
            return f"Hi! The listed price is {clean_p}, but I can consider a small discount of up to {max_discount} for prompt pickup. When can you come by?"

        # 5. Location / Pickup Inquiry
        if any(term in msg for term in ("where", "location", "address", "pick up", "pickup", "city", "area", "meet")):
            if location:
                loc_variations = [
                    f"Hi! Pickup is located in {location}. What day or time works best for you?{extra_note}",
                    f"Hello! We are located in {location} for local pickup. When would you like to drop by?{extra_note}",
                    f"Hi there! You can pick it up in {location}. Does today or tomorrow suit your schedule better?{extra_note}",
                    f"Hi! Meeting location is in {location}. Let me know your preferred time and I'll share exact meet details!{extra_note}",
                    f"Hello! Pickup is right in {location}. What time frame works best for you?{extra_note}",
                    f"Hi! We are available for pickup in {location}. When are you free to meet up?{extra_note}",
                ]
                return loc_variations[var_idx % len(loc_variations)]
            return f"Hi! We are available for local pickup. What day or time works best for you?{extra_note}"

        # 6. Vertical-specific queries (Room Rental, Property, Vehicles)
        if vertical in ("Room Rental", "Property") or any(w in msg for w in ("room", "rent", "deposit", "utilities")):
            room_variations = [
                "Hi! Yes, the room is currently available for rent. When would you like to schedule an in-person viewing?",
                "Hello! Thanks for your interest in the rental. What date and time works for you to visit and see the room?",
                "Hi there! The space is available. Are you looking to move in soon? Let me know when you'd like to view it!",
            ]
            return room_variations[var_idx % len(room_variations)]

        if vertical == "Vehicles" or any(w in msg for w in ("mileage", "test drive", "clean title")):
            return "Hi! The vehicle is available and in solid mechanical condition. When would you like to come by for a test drive?"

        # 7. Condition / Functionality / Photos
        if any(term in msg for term in ("condition", "work", "working", "scratch", "damage", "flaw", "pictures", "photos", "pics")):
            cond_variations = [
                "Hi! It's in great working condition, exactly as shown in the listing photos. Let me know if you would like to come see it!",
                "Hello! The item is in great working order with everything functioning as described. You are welcome to inspect it before purchasing!",
                "Hi! Everything works perfectly and condition matches the photos. What day works for you to inspect it?",
            ]
            return cond_variations[var_idx % len(cond_variations)]

        # 8. Availability check ("is this available", "still have", etc.)
        if any(term in msg for term in ("available", "still have", "is this", "have it", "interested")):
            loc_clause = f" for pickup in {location}" if location else " for local pickup"
            avail_variations = [
                f"Hi! Yes, it's still available{loc_clause}. When would you like to pick it up?{extra_note}",
                f"Hello! Yes, it is still available{loc_clause}. What day or time works best for you to come see it?{extra_note}",
                f"Hi there! Yes, it is available{loc_clause}. Are you free to drop by today or tomorrow?{extra_note}",
                f"Hey! Yes, I still have it available{loc_clause}. Let me know when you'd like to inspect it in person!{extra_note}",
                f"Hi, thanks for reaching out! It is available{loc_clause}. When would you like to schedule pickup?{extra_note}",
                f"Hello! Yes, the item is currently available{loc_clause}. When are you available to meet?{extra_note}",
            ]
            return avail_variations[var_idx % len(avail_variations)]

        # 9. General / Greeting / Fallback
        general_variations = [
            f"Hi! Thanks for reaching out. Let me know if you have any questions or when you would like to pick it up!{extra_note}",
            f"Hello! Thank you for your interest. Feel free to ask any questions or let me know when you'd like to see it!{extra_note}",
            f"Hi there! Happy to help. What questions can I answer for you, or would you like to arrange a time to meet?{extra_note}",
        ]
        return general_variations[var_idx % len(general_variations)]

    @classmethod
    def test_api_connection(cls, api_key: str, model: str = "gemini-flash-latest") -> tuple[bool, str]:
        """Verify API key validity and measure response latency."""
        if not api_key:
            return False, "API key cannot be empty."
        target_model = model or cls.DEFAULT_TEXT_MODEL
        try:
            endpoint = cls.GEMINI_API_URL.format(model=target_model)
            url = f"{endpoint}?key={api_key.strip()}"
            payload = {
                "contents": [{"role": "user", "parts": [{"text": "Hello, respond with OK"}]}],
                "generationConfig": {"maxOutputTokens": 10},
            }
            t0 = time.time()
            resp = requests.post(url, json=payload, timeout=8.0)
            latency_ms = int((time.time() - t0) * 1000)
            if resp.status_code == 200:
                return True, f"Connection successful! Gemini model '{target_model}' responded in {latency_ms}ms."
            # If 404 on requested model, try fallback to gemini-flash-lite-latest
            if resp.status_code == 404 and target_model != "gemini-flash-lite-latest":
                fallback_model = "gemini-flash-lite-latest"
                fb_endpoint = cls.GEMINI_API_URL.format(model=fallback_model)
                fb_url = f"{fb_endpoint}?key={api_key.strip()}"
                fb_resp = requests.post(fb_url, json=payload, timeout=8.0)
                if fb_resp.status_code == 200:
                    return True, f"API connected! Fallback model '{fallback_model}' responded successfully."
            return False, f"API error (HTTP {resp.status_code}): {resp.text[:120]}"
        except Exception as exc:
            return False, f"Connection failed: {str(exc)}"

    @classmethod
    def _convert_wav_to_mp3(cls, wav_path: Path) -> Path:
        """Converts raw WAV into a high-compatibility MP3 file for Facebook Messenger."""
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            try:
                import imageio_ffmpeg
                ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
            except Exception:
                pass
        if not ffmpeg_bin or not Path(ffmpeg_bin).exists():
            return wav_path

        mp3_path = wav_path.with_suffix(".mp3")
        try:
            cmd = [ffmpeg_bin, "-y", "-i", str(wav_path), "-codec:a", "libmp3lame", "-b:a", "128k", str(mp3_path)]
            silent_run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=10)
            if mp3_path.exists() and mp3_path.stat().st_size > 100:
                wav_path.unlink(missing_ok=True)
                return mp3_path
        except Exception as exc:
            _log.debug("MP3 conversion failed (%s), using WAV directly", exc)
        return wav_path

    @classmethod
    def generate_voice_message(
        cls,
        reply_text: str,
        voice: str = "Puck",
        api_key: str = "",
        model: str | None = None,
    ) -> str | None:
        """
        Generate natural human voice audio (.wav) for Facebook Marketplace chat using Gemini TTS.
        Returns the absolute local file path of the generated .wav file, or None if generation failed.
        """
        clean_text = str(reply_text or "").strip()
        if not clean_text:
            return None
        key = str(api_key or "").strip()
        if not key:
            _log.warning("Cannot generate Gemini voice message: API key is empty.")
            return None

        # Clean text for natural speech (remove markdown symbols, URLs, excess formatting)
        speech_text = re.sub(r'[*_#~`]', '', clean_text)
        speech_text = re.sub(r'https?://\S+', '', speech_text).strip()
        if not speech_text:
            return None

        # Select prebuilt voice (defaults to Puck)
        voice_name = voice.strip() if voice and voice.strip() in cls.AVAILABLE_VOICES else "Puck"

        # Natural spoken phrasing expansion (especially for rental & sales inquiries)
        normalized_speech = speech_text
        abbrev_map = {
            r"\bapt\.?\b": "apartment",
            r"\b(\d+)\s*(?:bd|bed|bedroom)s?\b": r"\1 bedroom",
            r"\b(\d+)\s*(?:ba|bath|bathroom)s?\b": r"\1 bathroom",
            r"\b(\d+)\s*sqft\b": r"\1 square feet",
            r"\$([0-9][0-9,]*)": r"\1 dollars",
            r"\b/mo\.?\b": " per month",
            r"\bw/d\b": "washer and dryer",
            r"\bac\b": "air conditioning",
        }
        for pat, repl in abbrev_map.items():
            normalized_speech = re.sub(pat, repl, normalized_speech, flags=re.IGNORECASE)

        # Candidate TTS models to try from model registry
        reg = get_model_registry()
        tts_candidates = reg.get_candidate_chain(TaskType.RENTAL_VOICE_TTS, preferred_model=model)

        for tts_model in tts_candidates:
            if not tts_model:
                continue
            endpoint = cls.GEMINI_API_URL.format(model=tts_model)
            url = f"{endpoint}?key={key}"

            payload = {
                "contents": [{"parts": [{"text": normalized_speech}]}],
                "generationConfig": {
                    "responseModalities": ["AUDIO"],
                    "speechConfig": {
                        "voiceConfig": {
                            "prebuiltVoiceConfig": {
                                "voiceName": voice_name
                            }
                        }
                    },
                },
            }

            try:
                t0 = time.time()
                resp = requests.post(url, json=payload, timeout=18.0)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        for part in parts:
                            inline_data = part.get("inlineData", {})
                            b64_audio = inline_data.get("data")
                            if b64_audio:
                                pcm_bytes = base64.b64decode(b64_audio)
                                voice_dir = get_user_data_dir() / "voice_notes"
                                voice_dir.mkdir(parents=True, exist_ok=True)
                                filename = f"voice_{int(time.time())}_{uuid.uuid4().hex[:6]}.wav"
                                wav_path = voice_dir / filename

                                with wave.open(str(wav_path), "wb") as wav_file:
                                    wav_file.setnchannels(1)
                                    wav_file.setsampwidth(2)
                                    wav_file.setframerate(24000)
                                    wav_file.writeframes(pcm_bytes)

                                # Convert to standard MP3 for 100% Facebook Messenger web compatibility
                                final_path = cls._convert_wav_to_mp3(wav_path)
                                elapsed = time.time() - t0
                                reg.record_success(tts_model)
                                _log.info(
                                    "Generated voice message with %s (%s) in %.2fs: %s (%d bytes)",
                                    tts_model, voice_name, elapsed, final_path.name, len(pcm_bytes)
                                )
                                return str(final_path)
                elif resp.status_code == 429:
                    reg.record_rate_limit(tts_model, cooldown_seconds=60)
                    _log.warning("Gemini TTS %s rate limited (HTTP 429), failing over", tts_model)
                else:
                    _log.warning("Gemini TTS %s returned HTTP %d: %s", tts_model, resp.status_code, resp.text[:160])
            except Exception as exc:
                _log.warning("Gemini TTS %s exception: %s", tts_model, exc)

        # Fallback to local high-definition neural TTS if available
        try:
            import edge_tts
            import asyncio
            voice_dir = get_user_data_dir() / "voice_notes"
            voice_dir.mkdir(parents=True, exist_ok=True)
            filename = f"voice_edge_{int(time.time())}_{uuid.uuid4().hex[:6]}.mp3"
            audio_out = voice_dir / filename
            edge_voice = "en-US-JennyNeural" if voice_name in ("Aoede", "Kore") else "en-US-GuyNeural"
            asyncio.run(edge_tts.Communicate(normalized_speech, edge_voice).save(str(audio_out)))
            if audio_out.exists() and audio_out.stat().st_size > 100:
                _log.info("Synthesized fallback neural voice note with edge_tts: %s", audio_out.name)
                return str(audio_out)
        except Exception as exc:
            _log.debug("Local neural voice note fallback unavailable: %s", exc)

        return None

    @classmethod
    def transcribe_audio(
        cls,
        audio_bytes: bytes,
        mime_type: str = "audio/mp3",
        api_key: str = "",
        model: str = "gemini-3.5-transcribe",
    ) -> str | None:
        """Transcribe an incoming buyer voice note into plain text using Gemini multimodal audio."""
        if not audio_bytes:
            return None
        key = str(api_key or "").strip()
        if not key:
            return None
        endpoint = cls.GEMINI_API_URL.format(model=model or cls.DEFAULT_TEXT_MODEL)
        url = f"{endpoint}?key={key}"
        b64_data = base64.b64encode(audio_bytes).decode("utf-8")
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": (
                                "Transcribe this incoming audio voice note from a Facebook Marketplace buyer verbatim into plain text. "
                                "Only return the exact spoken words transcribed. Do not add commentary or punctuation notes."
                            )
                        },
                        {
                            "inlineData": {
                                "mimeType": mime_type,
                                "data": b64_data,
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 200},
        }
        try:
            resp = requests.post(url, json=payload, timeout=14.0)
            if resp.status_code == 200:
                candidate = cls._extract_candidate_text(resp.json())
                if candidate:
                    _log.info("Buyer voice note transcribed (%d bytes): '%s'", len(audio_bytes), candidate[:80])
                    return candidate.strip()
            _log.warning("Audio transcription HTTP %d: %s", resp.status_code, resp.text[:120])
        except Exception as exc:
            _log.warning("Audio transcription request failed: %s", exc)
        return None
