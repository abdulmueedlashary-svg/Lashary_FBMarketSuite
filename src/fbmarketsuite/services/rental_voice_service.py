"""Service for detecting home rental inquiries and generating realistic human voice replies.

Supports ultra-realistic Microsoft Edge Neural speech synthesis (Jenny, Guy, Aria, Christopher,
Uzma, Asad) and Gemini TTS, with natural real estate leasing agent scripts, sub-intent detection,
and companion text generation.
"""

from __future__ import annotations

import asyncio
import logging
import os
import re
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

try:
    import edge_tts
except ImportError:
    edge_tts = None

from fbmarketsuite.constants import get_user_data_dir

_log = logging.getLogger("fbmarketsuite.services.rental_voice_service")


class RentalVoiceService:
    """Intelligent voice response engine specialized for Facebook Marketplace property and home rental inquiries."""

    # Realistic Neural Voices
    VOICE_JENNY_EN = "en-US-JennyNeural"
    VOICE_GUY_EN = "en-US-GuyNeural"
    VOICE_ARIA_EN = "en-US-AriaNeural"
    VOICE_CHRISTOPHER_EN = "en-US-ChristopherNeural"
    VOICE_UZMA_UR = "ur-PK-UzmaNeural"
    VOICE_ASAD_UR = "ur-PK-AsadNeural"

    DEFAULT_VOICE = VOICE_JENNY_EN

    AVAILABLE_VOICES: dict[str, dict[str, str]] = {
        "en-US-JennyNeural": {
            "name": "Jenny",
            "gender": "Female",
            "language": "English (US)",
            "description": "Friendly & Warm Property Manager",
        },
        "en-US-GuyNeural": {
            "name": "Guy",
            "gender": "Male",
            "language": "English (US)",
            "description": "Warm & Professional Leasing Agent",
        },
        "en-US-AriaNeural": {
            "name": "Aria",
            "gender": "Female",
            "language": "English (US)",
            "description": "Polished Real Estate Specialist",
        },
        "en-US-ChristopherNeural": {
            "name": "Christopher",
            "gender": "Male",
            "language": "English (US)",
            "description": "Confident & Authoritative Broker",
        },
        "ur-PK-UzmaNeural": {
            "name": "Uzma",
            "gender": "Female",
            "language": "Urdu (Pakistan)",
            "description": "Native Urdu Property Manager",
        },
        "ur-PK-AsadNeural": {
            "name": "Asad",
            "gender": "Male",
            "language": "Urdu (Pakistan)",
            "description": "Native Urdu Real Estate Consultant",
        },
    }

    RENTAL_KEYWORDS: tuple[str, ...] = (
        "rent",
        "rental",
        "lease",
        "leasing",
        "deposit",
        "security deposit",
        "bedroom",
        "bedrooms",
        "bath",
        "baths",
        "bathroom",
        "bathrooms",
        "apartment",
        "apt",
        "house",
        "tour",
        "viewing",
        "flat",
        "tenant",
        "landlord",
        "move in",
        "move-in",
        "utilities",
        "sqft",
        "square feet",
        "furnished",
        "unfurnished",
        "pets allowed",
        "pet friendly",
        "dog friendly",
        "cat friendly",
        "room for rent",
        "sublet",
        "bhk",
        "eviction",
        "application fee",
        "background check",
        "credit check",
    )

    RENTAL_CATEGORIES: tuple[str, ...] = (
        "property_rentals",
        "housing",
        "real_estate",
        "rentals",
        "rental_properties",
        "apartments",
        "room_rental",
        "property",
        "commercial_property",
    )

    RENTAL_VERTICALS: tuple[str, ...] = (
        "room rental",
        "property",
        "real estate",
        "rentals",
    )

    @classmethod
    def is_rental_inquiry(
        cls,
        message: str,
        category: str = "",
        title: str = "",
        vertical: str = "",
    ) -> bool:
        """Determines if a customer inquiry pertains to a home rental or property listing."""
        msg = message.casefold().strip()
        cat = category.casefold().strip()
        tit = title.casefold().strip()
        vert = vertical.casefold().strip()

        # Check vertical
        if any(v in vert for v in cls.RENTAL_VERTICALS):
            return True

        # Check category
        if any(c in cat for c in cls.RENTAL_CATEGORIES):
            return True

        # Check title
        if any(
            t in tit
            for t in (
                "for rent",
                "rental",
                "apartment",
                " apt",
                "house for rent",
                "room for rent",
                "bedroom",
                "bhk",
                "studio for rent",
                "flat for rent",
                "villa for rent",
                "townhouse for rent",
                "condo for rent",
                "lease",
            )
        ):
            return True

        # Check message content
        if any(kw in msg for kw in cls.RENTAL_KEYWORDS):
            return True

        return False

    @classmethod
    def classify_rental_intent(cls, message: str) -> str:
        """Classifies the specific rental sub-intent of the prospective tenant."""
        msg = message.casefold().strip()

        # 1. Price, Rent & Deposit
        if any(
            p in msg
            for p in (
                "how much",
                "what's the rent",
                "whats the rent",
                "rent per month",
                "monthly rent",
                "deposit",
                "security deposit",
                "utilities",
                "electric",
                "water included",
                "gas included",
                "total cost",
                "hidden fees",
            )
        ):
            return "PRICE_DEPOSIT"

        # 2. Tour & Viewing
        if any(
            p in msg
            for p in (
                "tour",
                "viewing",
                "can i see",
                "see it",
                "come by",
                "look at it",
                "open house",
                "visit",
                "schedule a time",
                "when can i view",
                "available to show",
                "walkthrough",
            )
        ):
            return "TOUR_VIEWING"

        # 3. Application & Requirements
        if any(
            p in msg
            for p in (
                "apply",
                "application",
                "credit score",
                "background check",
                "income requirement",
                "proof of income",
                "pay stubs",
                "eviction",
                "qualifications",
                "requirements",
            )
        ):
            return "APPLICATION"

        # 4. Pets & Policies
        if any(
            p in msg
            for p in (
                "pet",
                "pets",
                "dog",
                "dogs",
                "cat",
                "cats",
                "breed",
                "smoking",
                "parking",
                "garage",
            )
        ):
            return "PETS_POLICIES"

        # 5. Bedrooms, Bathrooms & Layout Specs
        if any(
            p in msg
            for p in (
                "how many beds",
                "how many bedrooms",
                "how many baths",
                "how many bathrooms",
                "square feet",
                "sq ft",
                "sqft",
                "laundry",
                "washer",
                "dryer",
                "furnished",
            )
        ):
            return "SPECS"

        # 6. Availability Check
        if any(
            p in msg
            for p in (
                "available",
                "still for rent",
                "still have",
                "is it open",
                "move in date",
                "when can i move",
            )
        ):
            return "AVAILABILITY"

        return "GENERAL_RENTAL"

    @classmethod
    def generate_rental_voice_script(
        cls,
        buyer_name: str,
        inquiry_text: str = "",
        listing_title: str = "",
        price: str = "",
        location: str = "",
        sub_intent: str | None = None,
        is_urdu: bool = False,
        is_voice_inquiry: bool = False,
    ) -> str:
        """Generates a warm, authentic, conversational real estate agent voice script."""
        name = buyer_name.strip() if buyer_name and buyer_name.lower() != "buyer" else "there"
        intent = sub_intent or cls.classify_rental_intent(inquiry_text)

        # Normalize price for natural speech
        clean_price = price.strip()
        spoken_price = clean_price
        if clean_price:
            match = re.search(r"\$?(\d[\d,]*)", clean_price)
            if match:
                raw_num = match.group(1).replace(",", "")
                try:
                    num_val = int(raw_num)
                    if 500 <= num_val <= 9999:
                        # e.g. 1500 -> 1,500
                        spoken_price = f"${num_val:,} per month"
                    else:
                        spoken_price = f"${num_val:,}"
                except ValueError:
                    spoken_price = clean_price

        # Location clause
        loc_str = f" in {location}" if location else ""

        # Urdu Script Generation
        if is_urdu or cls._is_urdu(inquiry_text):
            if intent == "AVAILABILITY":
                return (
                    f"السلام علیکم {name}! رینٹل پراپرٹی کے بارے میں پوچھنے کا بہت شکریہ۔ "
                    f"جی ہاں، یہ مکان ابھی بالکل دستیاب ہے{loc_str}۔ "
                    f"کیا آپ اس ہفتے اس کا وزٹ کرنا چاہیں گے؟ میں آپ کے لئے وزٹ شیڈول کر سکتی ہوں۔"
                )
            if intent == "PRICE_DEPOSIT":
                p_text = f" اس کا کرایہ {clean_price} ہے،" if clean_price else ""
                return (
                    f"السلام علیکم {name}!{p_text} اور سیکیورٹی ڈپازٹ ایک ماہ کا کرایہ ہے۔ "
                    f"پراپرٹی بالکل صاف ستھری اور ریڈی ٹو موو ہے۔ کیا آپ وزٹ کا ٹائم فکس کرنا چاہتے ہیں؟"
                )
            if intent == "TOUR_VIEWING":
                return (
                    f"السلام علیکم {name}! آپ کا وزٹ شیڈول کرنے میں مجھے خوشی ہوگی۔ "
                    f"ہمارے پاس آج دوپہر اور کل کے ٹائم سلاٹس خالی ہیں۔ آپ کو کون سا وقت مناسب رہے گا؟"
                )
            return (
                f"السلام علیکم {name}! رینٹل پراپرٹی میں دلچسپی لینے کا شکریہ۔ "
                f"یہ بہت پرسکون علاقے میں واقع ہے۔ اگر آپ کا کوئی سوال ہے یا وزٹ کرنا چاہتے ہیں تو مجھے ضرور بتائیں۔"
            )

        # English Scripts with conversational realism
        # Seed for variation
        # Check if buyer sent a voice note
        is_voice = is_voice_inquiry or "[Voice" in inquiry_text or "voice note" in inquiry_text.lower()
        voice_opener_en = "Thanks so much for sending over your voice message! " if is_voice else "Thanks so much for reaching out about the rental home. "
        voice_opener_ur = "آپ کے وائس میسج کا بہت شکریہ۔ " if is_voice else "رینٹل پراپرٹی کے بارے میں پوچھنے کا شکریہ۔ "

        seed = abs(hash(name + inquiry_text + listing_title)) % 3

        if intent == "AVAILABILITY":
            scripts = [
                (
                    f"Hey {name}! Thanks so much for reaching out about the rental home. "
                    f"Yes, it is currently available and ready for move-in! "
                    f"It's a wonderful, clean property{loc_str} with great natural lighting. "
                    f"When are you looking to move, and would you like to come by for a quick in-person tour this week?"
                ),
                (
                    f"Hi {name}! Yes, the rental is still open and available{loc_str}. "
                    f"We've had some strong interest, but we are actively scheduling private walkthroughs. "
                    f"Are you free this week to come take a look in person?"
                ),
                (
                    f"Hello {name}! Thanks for checking in. Yes, it's still available! "
                    f"It's in a fantastic quiet neighborhood, and move-in can be arranged quickly. "
                    f"Would you like me to reserve a viewing slot for you today or tomorrow?"
                ),
            ]
            return scripts[seed]

        if intent == "PRICE_DEPOSIT":
            p_clause = f"The rent is {spoken_price}," if spoken_price else "The rent is set at the listed rate,"
            scripts = [
                (
                    f"Hey {name}! Thanks for asking. {p_clause} and the security deposit is typically one month's rent. "
                    f"Water, sewer, and trash services are included, so it's very manageable. "
                    f"Are you looking to move in this month or next month? Let me know and I can send over the application link!"
                ),
                (
                    f"Hi {name}! {p_clause} with a standard deposit on approval. "
                    f"Lease terms are flexible with 12-month options. "
                    f"Would you like me to send you the full breakdown and schedule a time for you to tour it?"
                ),
                (
                    f"Hello {name}! {p_clause} and deposit is fully refundable at the end of the lease. "
                    f"Everything is clean, inspected, and ready to go. "
                    f"Do you have any questions on the utilities, or would you like to see the home in person?"
                ),
            ]
            return scripts[seed]

        if intent == "TOUR_VIEWING":
            scripts = [
                (
                    f"Hey {name}! We would love to show you around the property! "
                    f"I have tour openings available both this afternoon and tomorrow morning. "
                    f"What day and time works best for your schedule to come take a look?"
                ),
                (
                    f"Hi there {name}! Touring is the best way to see the space and layout in person. "
                    f"I can accommodate you today between two and six PM, or over the weekend. "
                    f"Let me know what time suits you and I'll confirm the showing right away!"
                ),
                (
                    f"Hello {name}! Yes, private viewings are open this week. "
                    f"Let me know if mornings or afternoons suit you better, and I'll send over the address and time slot."
                ),
            ]
            return scripts[seed]

        if intent == "APPLICATION":
            scripts = [
                (
                    f"Hey {name}! Applying is super quick and straightforward. "
                    f"All we ask for is standard proof of income and a quick background check. "
                    f"Would you like me to drop the online application link right here in chat for you?"
                ),
                (
                    f"Hi {name}! Our application process takes just about five minutes online. "
                    f"We look for verifiable income and positive rental history. "
                    f"I can send the application link over now, or we can do a tour first if you prefer!"
                ),
                (
                    f"Hello {name}! Yes, we are accepting applications now. "
                    f"There's no hassle, and approvals usually come back within 24 hours. "
                    f"Would you like me to share the link with you?"
                ),
            ]
            return scripts[seed]

        if intent == "PETS_POLICIES":
            scripts = [
                (
                    f"Hey {name}! Yes, pets are welcome with a small refundable deposit! "
                    f"The property has great areas nearby for walks as well. "
                    f"What kind of pet do you have, and would you like to schedule a showing?"
                ),
                (
                    f"Hi {name}! We are pet-friendly for well-behaved dogs and cats with standard pet approval. "
                    f"Feel free to tell me about your furry friends, and let me know when you'd like to tour the home!"
                ),
                (
                    f"Hello {name}! Yes, pets are allowed here. "
                    f"There is a simple pet addendum and small monthly pet fee. "
                    f"When would you like to come see the property in person?"
                ),
            ]
            return scripts[seed]

        if intent == "SPECS":
            scripts = [
                (
                    f"Hey {name}! The property offers a spacious, bright layout with generous closets and parking. "
                    f"Everything is clean, freshly painted, and move-in ready. "
                    f"Would you like to come tour it this week so you can see the layout firsthand?"
                ),
                (
                    f"Hi {name}! Yes, it features spacious bedrooms, modern appliances, and plenty of storage. "
                    f"Let me know if you would like me to send extra photos or set up an in-person viewing!"
                ),
                (
                    f"Hello {name}! It has a fantastic layout with great square footage and natural ventilation. "
                    f"What day this week would you like to come take a walk through it?"
                ),
            ]
            return scripts[seed]

        # GENERAL_RENTAL
        if is_voice:
            return (
                f"Hey {name}! Thanks so much for sending over your voice message about our rental home{loc_str}. "
                f"It's a wonderful, clean property with plenty of space. "
                f"Would you like to schedule a quick tour this week to check it out in person?"
            )
        scripts = [
            (
                f"Hey {name}! Thanks so much for reaching out about our rental home{loc_str}. "
                f"It's a wonderful, quiet property with plenty of space and easy parking. "
                f"Are you looking to move in the near future, or would you like to schedule a quick tour to check it out in person?"
            ),
            (
                f"Hi {name}! Thanks for your interest in the rental property. "
                f"It is available, clean, and ready for a great tenant. "
                f"Let me know what questions you have or when you'd like to come see it!"
            ),
            (
                f"Hello {name}! Happy to help you with details on the rental. "
                f"Feel free to ask whatever you need, or let me know if you would like to book a tour slot this week!"
            ),
        ]
        return scripts[seed]

    @classmethod
    def generate_companion_text(
        cls,
        buyer_name: str,
        listing_title: str = "",
        sub_intent: str = "",
    ) -> str:
        """Generates a concise companion text message to accompany the voice note in Facebook Messenger."""
        name = buyer_name.strip() if buyer_name and buyer_name.lower() != "buyer" else ""
        greeting = f"Hi {name}! " if name else "Hi! "

        if sub_intent == "AVAILABILITY":
            return f"🎙️ {greeting}Sent you a quick voice note above with availability details! Let me know if you'd like to schedule an in-person tour this week."
        if sub_intent == "PRICE_DEPOSIT":
            return f"🎙️ {greeting}Sent you a voice note above with the rent & deposit info. Let me know if you'd like me to send the application link or book a tour!"
        if sub_intent == "TOUR_VIEWING":
            return f"🎙️ {greeting}Sent you a voice note above with our open viewing times. What day and time works best for you to come by?"
        if sub_intent == "APPLICATION":
            return f"🎙️ {greeting}Sent you a voice note above explaining the application process. Let me know if you'd like the direct link!"
        if sub_intent == "PETS_POLICIES":
            return f"🎙️ {greeting}Sent you a voice note above regarding our pet policies! When would you like to take a look in person?"

        return f"🎙️ {greeting}Sent you a quick voice note with the rental details! Let me know if you have questions or want to see the home in person."

    @classmethod
    def synthesize_rental_voice(
        cls,
        text: str,
        voice_id: str = VOICE_JENNY_EN,
        output_path: str | None = None,
        api_key: str = "",
        engine: str = "edge_neural",
    ) -> str | None:
        """
        Synthesizes human speech into an audio file (.mp3).
        Uses Edge Neural speech by default (zero-cost, no rate limit) or Gemini TTS if requested.
        Returns the absolute local path to the generated audio file.
        """
        clean_text = str(text or "").strip()
        if not clean_text:
            return None

        # Clean text for natural speech (remove emojis, markdown symbols, URLs)
        speech_text = re.sub(r"[🎙️🏠✨🔑•·]", "", clean_text)
        speech_text = re.sub(r"[*_#~`]", "", speech_text)
        speech_text = re.sub(r"https?://\S+", "", speech_text).strip()
        if not speech_text:
            return None

        target_voice = voice_id.strip() if voice_id and voice_id.strip() in cls.AVAILABLE_VOICES else cls.DEFAULT_VOICE

        # Determine output file path
        if output_path:
            out_file = Path(output_path)
            out_file.parent.mkdir(parents=True, exist_ok=True)
        else:
            voice_dir = get_user_data_dir() / "rental_voice_notes"
            voice_dir.mkdir(parents=True, exist_ok=True)
            filename = f"rental_reply_{int(time.time())}_{uuid.uuid4().hex[:6]}.mp3"
            out_file = voice_dir / filename

        # Primary: Microsoft Edge Neural TTS
        if engine != "gemini_tts" and edge_tts is not None:
            try:
                communicate = edge_tts.Communicate(speech_text, target_voice)

                loop = asyncio.new_event_loop()
                try:
                    loop.run_until_complete(asyncio.wait_for(communicate.save(str(out_file)), timeout=9.0))
                finally:
                    loop.close()

                if out_file.exists() and out_file.stat().st_size > 200:
                    _log.info(
                        "Generated Edge Neural rental voice note (%s): %s (%d bytes)",
                        target_voice,
                        out_file.name,
                        out_file.stat().st_size,
                    )
                    return str(out_file)
            except Exception as exc:
                _log.warning("Edge TTS synthesis note: %s (trying Gemini TTS fallback if key present)", exc)

        # Fallback / Alternative: Gemini TTS if key provided
        if api_key:
            try:
                from fbmarketsuite.services.ai_reply_service import AIReplyService

                gemini_voice = "Aoede" if "Female" in cls.AVAILABLE_VOICES.get(target_voice, {}).get("gender", "") else "Puck"
                wav_path = AIReplyService.generate_voice_message(speech_text, voice=gemini_voice, api_key=api_key)
                if wav_path and os.path.isfile(wav_path):
                    return wav_path
            except Exception as g_exc:
                _log.warning("Gemini TTS fallback note: %s", g_exc)

        return None

    @staticmethod
    def _is_urdu(text: str) -> bool:
        """Detect Urdu characters in text."""
        return bool(re.search(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]", text))
