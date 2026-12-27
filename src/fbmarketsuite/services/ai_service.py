"""
Multi-Model AI Service for Lashary FBMarketSuite.
Supports Google Gemini (default with intelligent model benchmark, dynamic rotation & Imagen 3)
and OpenAI ChatGPT (secondary with DALL-E 3 image generation).
"""

from __future__ import annotations

import base64
import json
import logging
import os
import random
import re
import struct
import threading
import time
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.storage.local_storage import LocalStorage, get_user_data_dir
from fbmarketsuite.ai import get_model_registry, TaskType, ModelSpec
from fbmarketsuite.automation.us_locations import (
    detect_state_code,
    get_top_cities_for_state,
    get_popular_suburbs_for_metro,
)

logger = logging.getLogger(__name__)


def _robust_parse_json(text: str) -> dict[str, Any] | list[Any] | None:
    """Safely extracts and parses JSON even with markdown fences or control characters."""
    if not text:
        return None
    cleaned = text.strip()
    if "```" in cleaned:
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.MULTILINE)
        cleaned = re.sub(r"\s*```$", "", cleaned, flags=re.MULTILINE).strip()

    try:
        return json.loads(cleaned, strict=False)
    except Exception:
        pass

    match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", cleaned)
    if match:
        try:
            return json.loads(match.group(1), strict=False)
        except Exception:
            pass
    return None


def _regex_extract_variations(text: str) -> list[dict[str, str]]:
    """Emergency fallback regex extractor to save AI generated variations if JSON was malformed."""
    if not text:
        return []
    titles = re.findall(r'"title"\s*:\s*"((?:[^"\\]|\\.)*)"', text)
    descs = re.findall(r'"description"\s*:\s*"((?:[^"\\]|\\.)*)"', text)
    tags_list = re.findall(r'"tags"\s*:\s*"((?:[^"\\]|\\.)*)"', text)

    items: list[dict[str, str]] = []
    max_len = max(len(titles), len(descs))
    for i in range(max_len):
        t = titles[i].encode().decode("unicode_escape", "ignore") if i < len(titles) else ""
        d = descs[i].encode().decode("unicode_escape", "ignore") if i < len(descs) else ""
        tg = tags_list[i].encode().decode("unicode_escape", "ignore") if i < len(tags_list) else ""
        if t or d:
            items.append({"title": t, "description": d, "tags": tg})
    return items


class AIServiceError(RuntimeError):
    pass


MARKETPLACE_LOCATION_EXCLUSION = (
    "MARKETPLACE LOCATION EXCLUSION:\n"
    "Do not mention, infer, guess, or generate any geographic location. "
    "Do not add city names, state names, ZIP codes, addresses, neighborhoods, "
    "pickup locations, service areas, or geographic availability. "
    "Marketplace location is assigned separately by the application. "
    "Use only product information and contact information explicitly supplied by the user."
)


def strip_location_from_context(text: str) -> str:
    """Strips location references from context notes while preserving contact details (phone, WhatsApp)."""
    if not text:
        return ""
    cleaned = re.sub(r'(?im)^\s*(?:location|city|state|zip|area|metro|neighborhood|pickup\s+at|service\s+area)\s*:\s*.*$', '', text)
    cleaned = re.sub(r'(?i)\b(?:located\s+in|pickup\s+in|available\s+in|in|at|near|around)\s+[A-Za-z\s]+,\s*[A-Z]{2}\b', '', cleaned)
    cleaned = re.sub(r'\b[A-Z][a-zA-Z\s]+,\s*[A-Z]{2}\b', '', cleaned)
    cleaned = re.sub(r'\s+([.,;:!?])', r'\1', cleaned)
    cleaned = re.sub(r'\s{2,}', ' ', cleaned)
    return cleaned.strip()


def _clean_markdown_and_tags(text: str) -> str:
    """
    Strips raw markdown asterisks, stars (**bold**, *bullet*), header hashtags (###),
    and trailing tag spam (#tags or Tags: ...) from AI responses.
    Ensures clean, professional buyer copy with clean bullet points.
    """
    if not text:
        return ""
    # 1. Remove trailing Tags: or Keywords: blocks
    text = re.sub(r'(?i)\n*(?:tags?|keywords?|search\s+terms?)\s*:\s*.*$', '', text, flags=re.DOTALL)
    
    # 2. Remove hashtag words like #furniture #homedecor
    text = re.sub(r'#\w+\b', '', text)
    
    # 3. Replace bolding and italic asterisks: **text** -> text, *text* -> text
    text = re.sub(r'\*{1,3}(.*?)\*{1,3}', r'\1', text)
    text = re.sub(r'_{1,3}(.*?)_{1,3}', r'\1', text)
    
    # 4. Remove markdown headers like ### Heading or ## Heading
    text = re.sub(r'^\s*#{1,6}\s*(.*)$', r'\1', text, flags=re.MULTILINE)
    
    # 5. Clean up bullet points to standard clean •
    lines = []
    for line in text.splitlines():
        trimmed = line.strip()
        if re.match(r'^[-*+]\s+', trimmed):
            lines.append('• ' + re.sub(r'^[-*+]\s+', '', trimmed))
        else:
            lines.append(line)
    
    cleaned = "\n".join(lines).strip()
    # Normalize excessive newlines
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
    return cleaned


def _clean_single_title(title: str) -> str:
    """Cleans asterisks, quotes, brackets, dashes, bullets, and numbering from a title."""
    t = str(title or "").strip()
    t = re.sub(r'^[-•*#\s]*\d*[\.\)\-:]\s*', '', t) # Remove leading numbers or bullets like 1., 1), -
    t = re.sub(r'^[-•*#\s]+', '', t) # Remove leading dashes/bullets/hashes
    t = re.sub(r'\*{1,3}(.*?)\*{1,3}', r'\1', t) # Remove asterisks
    t = t.strip('"\'*')
    if (t.startswith('[') and t.endswith(']')) or (t.startswith('{') and t.endswith('}')):
        t = t[1:-1].strip()
    t = re.sub(r'[\s\-•*#]+$', '', t)
    return t.strip()


def _clean_single_tag(tag: str) -> str:
    """Cleans a single tag item to lowercase keyword without #, *, or quotes."""
    t = str(tag or "").strip().lower()
    t = re.sub(r'^#', '', t)
    t = re.sub(r'\*{1,3}', '', t)
    t = t.strip('"\'[]{}*.,')
    return t.strip()


class AIService:
    GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
    GEMINI_IMAGEN_URL = "https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict"
    OPENAI_BASE_URL = "https://api.openai.com/v1/chat/completions"
    OPENAI_IMAGE_URL = "https://api.openai.com/v1/images/generations"

    GEMINI_MODELS = [
        "gemini-flash-latest",
        "gemini-3.8-flash",
        "gemini-3.6-flash",
        "gemini-flash-lite-latest",
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-omni-1.1-flash",
        "gemini-pro-latest",
    ]

    OPENAI_MODELS = [
        "gpt-4o-mini",
        "gpt-4o",
        "gpt-3.5-turbo",
    ]

    USA_TOP_LOCATIONS = [
        "Houston, Texas",
        "Phoenix, Arizona",
        "Chicago, Illinois",
        "Dallas, Texas",
        "Atlanta, Georgia",
        "Miami, Florida",
        "Orlando, Florida",
        "Tampa, Florida",
        "Charlotte, North Carolina",
        "Nashville, Tennessee",
        "Las Vegas, Nevada",
        "Denver, Colorado",
        "San Antonio, Texas",
        "Austin, Texas",
        "Philadelphia, Pennsylvania",
        "Columbus, Ohio",
        "Indianapolis, Indiana",
        "Jacksonville, Florida",
        "San Diego, California",
        "Los Angeles, California",
        "San Jose, California",
        "Seattle, Washington",
        "Boston, Massachusetts",
        "Detroit, Michigan",
        "Portland, Oregon",
    ]

    _active_gemini_models: list[str] = [
        "gemini-flash-latest",
        "gemini-3.8-flash",
        "gemini-3.6-flash",
        "gemini-flash-lite-latest",
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-omni-1.1-flash",
        "gemini-pro-latest",
    ]
    _rotation_lock = threading.Lock()
    _rotation_counter: int = 0

    @classmethod
    def _create_studio_product_image(cls, title: str, category: str, location: str, out_path: Path, index: int = 1) -> None:
        """
        Creates a clean, commercial studio-quality product showcase image (PNG)
        when external AI image generation quota is exhausted.
        """
        try:
            from PIL import Image, ImageDraw
            img = Image.new("RGB", (1024, 1024), color=(18, 24, 38))
            draw = ImageDraw.Draw(img)
            
            for y in range(1024):
                ratio = y / 1024.0
                r = int(18 + ratio * 15)
                g = int(24 + ratio * 20)
                b = int(38 + ratio * 35)
                draw.line([(0, y), (1024, y)], fill=(r, g, b))
                
            draw.ellipse([700, -100, 1200, 400], fill=(30, 45, 75))
            draw.ellipse([-200, 600, 400, 1200], fill=(25, 35, 60))
            
            draw.rounded_rectangle([80, 120, 944, 904], radius=32, fill=(13, 17, 28), outline=(0, 229, 255), width=3)
            draw.rounded_rectangle([120, 160, 420, 220], radius=16, fill=(0, 229, 255))
            
            display_title = title[:45] + ("..." if len(title) > 45 else "")
            draw.text((140, 175), f"VERIFIED LISTING #{index}", fill=(0, 0, 0))
            draw.text((120, 280), display_title, fill=(255, 255, 255))
            draw.text((120, 360), f"Category: {category} • Location: {location}", fill=(148, 163, 184))
            draw.text((120, 420), "• Authentic Quality Assured", fill=(52, 211, 153))
            draw.text((120, 460), "• High Resolution Commercial Photo Available", fill=(52, 211, 153))
            draw.text((120, 500), "• Ready for Fast Pickup / Shipping", fill=(52, 211, 153))
            
            draw.rounded_rectangle([120, 780, 904, 860], radius=16, fill=(22, 28, 45), outline=(40, 50, 75))
            draw.text((150, 805), "LASHARY FB MARKET SUITE — HIGH CONVERTING MARKETPLACE ASSET", fill=(0, 229, 255))
            
            img.save(out_path, "PNG")
        except Exception:
            def make_png(w, h, rgb):
                raw = b"".join(bytes([0]) + bytes(rgb) * w for _ in range(h))
                compressed = zlib.compress(raw)
                png = bytes([137, 80, 78, 71, 13, 10, 26, 10])
                ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
                png += struct.pack(">I", len(ihdr)) + b"IHDR" + ihdr + struct.pack(">I", zlib.crc32(b"IHDR" + ihdr))
                png += struct.pack(">I", len(compressed)) + b"IDAT" + compressed + struct.pack(">I", zlib.crc32(b"IDAT" + compressed))
                png += struct.pack(">I", 0) + b"IEND" + struct.pack(">I", zlib.crc32(b"IEND"))
                return png
            out_path.write_bytes(make_png(512, 512, (18, 24, 38)))

    @classmethod
    def generate_seo_titles(
        cls,
        seed_title: str = "",
        category: str = "Miscellaneous",
        count: int = 10,
    ) -> dict[str, Any]:
        """Generates a batch of distinct, high-CTR Facebook Marketplace titles using real AI."""
        subject = seed_title.strip() if seed_title.strip() else category
        needed = max(3, min(30, int(count)))
        if cls.is_configured():
            try:
                prompt = (
                    f"You are an expert Facebook Marketplace copywriter and power-seller.\n"
                    f"Generate exactly {needed} DISTINCT, highly catchy, high-CTR listing titles for: '{subject}' (Category: {category}).\n"
                    "Rules for each title:\n"
                    "1. Under 75 characters long.\n"
                    "2. Include natural buyer-attracting terms like Brand New, Like New, Delivery Available, Must Go, Great Deal where appropriate.\n"
                    "3. Absolutely NO quotation marks, NO asterisks (*), NO markdown numbers (1., 2.), NO hashtags (#).\n"
                    "4. Return strictly ONE title per line."
                )
                text, model, latency_ms = cls.generate(prompt, max_tokens=600)
                lines = [
                    _clean_single_title(line)
                    for line in text.splitlines()
                    if _clean_single_title(line)
                ]
                seen = set()
                unique_titles = []
                for t in lines:
                    if t.lower() not in seen:
                        seen.add(t.lower())
                        unique_titles.append(t)
                if len(unique_titles) >= 3:
                    return {
                        "ok": True,
                        "titles": unique_titles[:needed],
                        "model": model,
                        "latency_ms": latency_ms,
                    }
            except Exception as exc:
                logger.warning(f"Gemini title batch failed: {exc}")

        # Fallback variations
        clean_seed = subject.title()
        fallback_templates = [
            f"Brand New {clean_seed} - Premium Quality",
            f"High Quality {clean_seed} (Fast Pickup / Delivery)",
            f"{clean_seed} in Excellent Condition - Great Value",
            f"Authentic {clean_seed} - Ready for Immediate Pickup",
            f"Top Rated {clean_seed} - Limited Availability",
            f"Like New {clean_seed} - Clean & Complete",
            f"{clean_seed} - Moving Sale Must Go Today",
            f"Custom {clean_seed} - High Quality Construction",
            f"Affordable {clean_seed} - Perfect Condition",
            f"Original {clean_seed} - Clean & Ready to Go",
        ]
        return {
            "ok": True,
            "titles": fallback_templates[:needed],
            "model": "local_fallback",
            "latency_ms": 0,
        }

    @classmethod
    def generate_ai_locations(
        cls,
        seed_title: str = "",
        category: str = "Miscellaneous",
        count: int = 10,
        target_city: str = "",
    ) -> dict[str, Any]:
        """Recommends top buying U.S. metro markets or popular suburbs for a specified target city."""
        needed = max(3, min(25, int(count)))
        effective_city = str(target_city or "").strip()
        if not effective_city and seed_title:
            st_clean = seed_title.strip()
            if "," in st_clean and detect_state_code(st_clean):
                effective_city = st_clean

        if effective_city:
            suburbs = cls.get_popular_suburbs_for_city(effective_city, count=needed)
            return {
                "ok": True,
                "locations": suburbs[:needed],
                "model": "metro_suburbs_engine",
                "latency_ms": 1,
            }

        subject = seed_title.strip() if seed_title.strip() else category
        if cls.is_configured():
            try:
                prompt = (
                    f"Analyze target demographic demand on Facebook Marketplace for: '{subject}' (Category: {category}).\n"
                    f"Recommend the top {needed} highest-demand U.S. metropolitan cities/markets for this item.\n"
                    "Rules:\n"
                    "1. Return ONLY valid 'City, Full State Name' entries with the full state name (e.g. 'Dallas, Texas', 'Miami, Florida', 'Atlanta, Georgia', 'Austin, Texas'). Never use two-letter state abbreviations.\n"
                    "2. Return strictly ONE location per line.\n"
                    "3. NO explanations, NO introductory text, NO numbers, NO bullet points."
                )
                text, model, latency_ms = cls.generate(prompt, max_tokens=300)
                from fbmarketsuite.automation.us_locations import normalize_us_location
                locs = []
                seen = set()
                for line in text.splitlines():
                    clean = line.strip().strip("-•*0123456789. ")
                    if "," in clean:
                        parts = [p.strip() for p in clean.split(",") if p.strip()]
                        if len(parts) >= 2 and len(parts[-1]) <= 25:
                            norm = normalize_us_location(f"{parts[0]}, {parts[1]}")
                            if norm.lower() not in seen:
                                seen.add(norm.lower())
                                locs.append(norm)
                if len(locs) >= 3:
                    return {
                        "ok": True,
                        "locations": locs[:needed],
                        "model": model,
                        "latency_ms": latency_ms,
                    }
            except Exception as exc:
                logger.warning(f"Gemini location generation failed: {exc}")

        # Top USA hubs fallback
        pool = list(cls.USA_TOP_LOCATIONS)
        random.shuffle(pool)
        return {
            "ok": True,
            "locations": pool[:needed],
            "model": "local_fallback",
            "latency_ms": 0,
        }

    @classmethod
    def generate_full_listing_preview(
        cls,
        subject: str = "",
        category: str = "Miscellaneous",
        condition: str = "New",
        existing_desc: str = "",
        count: int = 10,
        target_city: str = "",
        price: str = "",
    ) -> dict[str, Any]:
        """Generates a complete, authentic AI listing package for preview before applying with target suburbs."""
        item = subject.strip() if subject.strip() else category
        needed_titles = max(5, min(20, int(count)))
        if not cls.is_configured():
            raise AIServiceError("AI API key is not configured. Please add your Google Gemini API Key in Settings.")

        target_suburbs: list[str] = []
        target_market_clause = ""
        effective_city = str(target_city or "").strip()
        if effective_city:
            target_suburbs = cls.get_popular_suburbs_for_city(effective_city, count=10)
            target_market_clause = (
                f"\nTarget Metropolitan Area: '{effective_city}'.\n"
                f"Distribute target locations across this metro and its top popular buying suburbs: {', '.join(target_suburbs[:8])}."
            )

        price_context = f"\nUser Baseline Price: ${price.strip()}" if price and price.strip() else ""

        clean_notes = strip_location_from_context(existing_desc)
        sample_loc = target_suburbs[0] if target_suburbs else "Dallas, Texas"
        prompt = (
            f"You are an elite Facebook Marketplace copywriter and top-ranked seller.\n"
            f"Create a complete, high-converting Facebook Marketplace listing package for: '{item}'\n"
            f"Category: {category}\n"
            f"Condition: {condition}\n"
            f"Notes / context: {clean_notes}{price_context}{target_market_clause}\n\n"
            f"{MARKETPLACE_LOCATION_EXCLUSION}\n\n"
            "Return valid JSON ONLY with the exact following schema:\n"
            "{\n"
            f'  "titles": ["{needed_titles} distinct catchy high-CTR titles under 75 characters without quotes or asterisks"],\n'
            '  "description": "Engaging buyer-ready description with bullet points using • for features, condition details, and prompt terms. Absolutely NO markdown asterisks (**) or hashtag spam. Strictly follow the MARKETPLACE LOCATION EXCLUSION rule.",\n'
            '  "tags": ["20 distinct high-volume SEO search keywords all lowercase without #"],\n'
            f'  "locations": ["10 top demographic U.S. metro cities in City, State format e.g. {sample_loc}"],\n'
            '  "suggested_price": "Realistic fair market price digits only e.g. 50"\n'
            "}"
        )

        text, model, latency_ms = cls.generate(prompt, max_tokens=1800, task_type=TaskType.LISTING_COPY, structured_output=True)
        parsed = _robust_parse_json(text)
        if isinstance(parsed, dict):
            raw_titles = parsed.get("titles", [])
            titles = [_clean_single_title(t) for t in raw_titles if str(t).strip()]
            desc = _clean_markdown_and_tags(str(parsed.get("description") or ""))
            raw_tags = parsed.get("tags", [])
            tags_list = [_clean_single_tag(t) for t in raw_tags if str(t).strip()]
            
            if target_suburbs:
                locs = target_suburbs[:10]
            else:
                raw_locs = parsed.get("locations", [])
                locs = [str(l).strip() for l in raw_locs if str(l).strip() and "," in str(l)]

            suggested_price = str(parsed.get("suggested_price") or price or "45").strip()

            return {
                "ok": True,
                "model": model,
                "latency_ms": latency_ms,
                "titles": titles[:needed_titles],
                "description": desc,
                "tags": ", ".join(tags_list[:20]),
                "tags_list": tags_list[:20],
                "locations": "\n".join(locs[:10]),
                "locations_list": locs[:10],
                "price": suggested_price,
            }

        raise AIServiceError("Failed to parse AI response. Please try regenerating.")

    @classmethod
    def generate_seo_title(cls, seed_title: str = "", category: str = "Miscellaneous") -> str:
        """Generates a high-CTR Facebook Marketplace title using real Gemini AI."""
        subject = seed_title.strip() if seed_title.strip() else category
        if cls.is_configured():
            try:
                prompt = (
                    f"Generate ONE single high-CTR, high-converting Facebook Marketplace listing title for: '{subject}' (Category: {category}). "
                    f"Rules: Under 75 characters, catchy, no quotes, no asterisks (*), no hashtags (#), ready to paste."
                )
                text, _, _ = cls.generate(prompt, max_tokens=100)
                cleaned = _clean_single_title(text.splitlines()[0] if text.splitlines() else text)
                if cleaned:
                    return cleaned
            except Exception as exc:
                logging.getLogger(__name__).warning("generate_20_variations AI pass failed, using fallback: %s", exc)
        # High quality fallback
        clean_seed = subject.title()
        return f"High Quality {clean_seed} - Excellent Condition, Fast Pickup"

    @classmethod
    def generate_seo_tags_list(cls, seed_title: str = "", category: str = "Miscellaneous") -> list[str]:
        """Generates exactly 20 clean SEO marketplace keywords using real Gemini AI."""
        subject = seed_title.strip() if seed_title.strip() else category
        if cls.is_configured():
            try:
                prompt = (
                    f"Generate exactly 20 highly relevant Facebook Marketplace search tags / keywords for: '{subject}' (Category: {category}). "
                    f"Return ONLY a comma-separated list of 20 keywords (no numbers, no asterisks, no hashtags)."
                )
                text, _, _ = cls.generate(prompt, max_tokens=200)
                parts = [p.strip().lower() for p in text.replace("\n", ",").split(",") if p.strip()]
                cleaned_tags = [_clean_single_tag(p) for p in parts if len(_clean_single_tag(p)) > 1]
                if len(cleaned_tags) >= 10:
                    return cleaned_tags[:20]
            except Exception as exc:
                logging.getLogger(__name__).warning("generate_20_variations AI pass failed, using fallback: %s", exc)
        return cls._generate_fallback_tags(subject, category)[:20]

    @classmethod
    def generate_seo_description(
        cls,
        seed_title: str = "",
        category: str = "Miscellaneous",
        condition: str = "New",
        existing_desc: str = "",
        existing_description: str = "",
        **kwargs: Any,
    ) -> str:
        """Generates clean bulleted copy without asterisks using real Gemini AI."""
        subject = seed_title.strip() if seed_title.strip() else category
        raw_notes = (existing_desc or existing_description or "").strip()
        context_notes = strip_location_from_context(raw_notes)
        if cls.is_configured():
            try:
                user_notes = f"User notes: {context_notes}" if context_notes else ""
                prompt = (
                    f"Write a clean, compelling Facebook Marketplace listing description for: '{subject}' (Category: {category}, Condition: {condition}). "
                    f"{user_notes}\n\n"
                    f"{MARKETPLACE_LOCATION_EXCLUSION}\n\n"
                    "Rules:\n"
                    "1. Absolutely NO markdown asterisks (*, **, ***) or bold symbols.\n"
                    "2. Absolutely NO markdown hashtags (#, ##, ###).\n"
                    "3. Use standard bullet points (•) for key features.\n"
                    "4. Include condition, cleanliness, smoke-free/pet-free storage, and prompt availability.\n"
                    "5. Professional, polite, and buyer-friendly."
                )
                text, _, _ = cls.generate(prompt, max_tokens=600)
                cleaned = _clean_markdown_and_tags(text)
                if cleaned:
                    return cleaned
            except Exception as exc:
                logging.getLogger(__name__).warning("generate_20_variations AI pass failed, using fallback: %s", exc)
        return (
            f"High quality {subject} in pristine condition.\n\n"
            f"• Category: {category}\n"
            f"• Condition: {condition}\n"
            "• Thoroughly inspected, cleaned, and stored in a smoke-free environment\n"
            "• Ready for immediate pickup or prompt dispatch\n"
            "• Flexible payment options accepted\n\n"
            "Feel free to send a message with any questions! Serious inquiries only please."
        )

    @classmethod
    def is_configured(cls) -> bool:
        """Returns True only if an AI API key is set in storage."""
        _, api_key, _ = cls._get_active_config()
        return bool(api_key and api_key.strip())

    @classmethod
    def _get_active_config(cls) -> tuple[str, str, str]:
        """Returns (provider, api_key, model)."""
        settings = SettingsStorage.load_settings()
        provider = str(settings.get("ai_provider", "gemini")).strip().lower()
        if provider not in {"gemini", "openai"}:
            provider = "gemini"
        api_key = SettingsStorage.load_ai_api_key() or ""
        model = str(settings.get("ai_model", "")).strip()
        if not model:
            model = cls.GEMINI_MODELS[0] if provider == "gemini" else cls.OPENAI_MODELS[0]
        elif provider == "gemini":
            model = get_model_registry().resolve_canonical_model(model)
        return provider, api_key, model

    @classmethod
    def _get_next_rotated_model(cls) -> str:
        with cls._rotation_lock:
            pool = cls._active_gemini_models if cls._active_gemini_models else cls.GEMINI_MODELS
            cls._rotation_counter += 1
            return pool[cls._rotation_counter % len(pool)]

    @classmethod
    def generate(
        cls,
        prompt: str,
        system_instruction: str = "",
        max_tokens: int = 2048,
        temperature: float = 0.7,
        override_model: str | None = None,
        task_type: TaskType = TaskType.GENERAL_TEXT,
        structured_output: bool = False,
    ) -> tuple[str, str, int]:
        provider, api_key, configured_model = cls._get_active_config()
        if not api_key:
            raise AIServiceError("AI API key is not configured. Please add your Google Gemini or OpenAI API Key in Settings.")

        start_time = time.time()
        if provider == "openai":
            text, model = cls._call_openai(
                api_key=api_key,
                model=override_model or configured_model,
                prompt=prompt,
                system_instruction=system_instruction,
                max_tokens=max_tokens,
                temperature=temperature,
            )
        else:
            text, model = cls._call_gemini_with_fallback(
                api_key=api_key,
                primary_model=override_model or configured_model,
                prompt=prompt,
                system_instruction=system_instruction,
                max_tokens=max_tokens,
                temperature=temperature,
                task_type=task_type,
                structured_output=structured_output,
            )
        elapsed_ms = int((time.time() - start_time) * 1000)
        return text, model, elapsed_ms

    @classmethod
    def _call_gemini_with_fallback(
        cls,
        api_key: str,
        primary_model: str,
        prompt: str,
        system_instruction: str,
        max_tokens: int,
        temperature: float,
        task_type: str = "general",
        structured_output: bool = False,
    ) -> tuple[str, str]:
        candidates = [primary_model]
        with cls._rotation_lock:
            pool = list(cls._active_gemini_models)
        for m in pool + cls.GEMINI_MODELS:
            if m not in candidates:
                candidates.append(m)

        last_error = ""
        for candidate in candidates:
            url = f"{cls.GEMINI_BASE_URL}/{candidate}:generateContent"
            generation_config: dict[str, Any] = {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            }
            if structured_output:
                generation_config["responseMimeType"] = "application/json"
            payload_dict: dict[str, Any] = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": generation_config,
            }
            if system_instruction:
                payload_dict["systemInstruction"] = {
                    "parts": [{"text": system_instruction}]
                }

            req = Request(
                url,
                data=json.dumps(payload_dict).encode("utf-8"),
                headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
                method="POST",
            )

            try:
                with urlopen(req, timeout=22) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                
                cands = payload.get("candidates", []) if isinstance(payload, dict) else []
                if not cands:
                    continue
                parts = cands[0].get("content", {}).get("parts", [])
                text = "\n".join(str(p.get("text", "")) for p in parts if isinstance(p, dict)).strip()
                if text:
                    return text[:12000], candidate
            except HTTPError as exc:
                try:
                    err_payload = json.loads(exc.read().decode("utf-8"))
                    msg = err_payload.get("error", {}).get("message", "")
                except Exception:
                    msg = f"HTTP {exc.code}"
                last_error = f"Gemini ({candidate}): {msg}"
                if exc.code in (404, 429) or "not found" in msg.lower() or "unsupported" in msg.lower() or "quota" in msg.lower():
                    continue
                if exc.code in (400, 403) and ("key" in msg.lower() or "permission" in msg.lower() or "credential" in msg.lower()):
                    raise AIServiceError(f"Google Gemini API key is invalid or lacks permissions. Please check your key in Settings.") from exc
            except Exception as exc:
                last_error = str(exc)
                continue

        raise AIServiceError(f"All Gemini models failed to generate response. Last error: {last_error}")

    @classmethod
    def _call_openai(
        cls,
        api_key: str,
        model: str,
        prompt: str,
        system_instruction: str,
        max_tokens: int,
        temperature: float,
    ) -> tuple[str, str]:
        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        req = Request(
            cls.OPENAI_BASE_URL,
            data=json.dumps({
                "model": model,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )

        try:
            with urlopen(req, timeout=25) as response:
                payload = json.loads(response.read().decode("utf-8"))
            choices = payload.get("choices", [])
            if choices:
                return str(choices[0].get("message", {}).get("content", "")).strip(), model
            raise AIServiceError("OpenAI returned no choices.")
        except HTTPError as exc:
            try:
                err_payload = json.loads(exc.read().decode("utf-8"))
                msg = err_payload.get("error", {}).get("message", "")
            except Exception:
                msg = f"HTTP {exc.code}"
            if exc.code in (401, 403):
                raise AIServiceError("OpenAI API key is invalid. Please check your key in Settings.") from exc
            raise AIServiceError(f"OpenAI error: {msg}") from exc
        except Exception as exc:
            if isinstance(exc, AIServiceError):
                raise
            raise AIServiceError(f"Network error communicating with OpenAI: {str(exc)[:150]}") from exc

    @classmethod
    def test_connection(
        cls,
        provider: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
    ) -> dict[str, Any]:
        cfg_provider, cfg_key, cfg_model = cls._get_active_config()
        test_prov = (provider or cfg_provider).strip().lower()
        test_key = (api_key if api_key is not None else cfg_key).strip()
        test_mod = (model or cfg_model).strip()
        if test_prov == "gemini" and test_mod:
            test_mod = get_model_registry().resolve_canonical_model(test_mod)

        if not test_key:
            return {
                "ok": False,
                "provider": test_prov,
                "model": test_mod,
                "message": "AI API Key is required. Please enter your Google Gemini or OpenAI API Key.",
                "tested_models": [],
            }

        if test_prov == "openai":
            req = Request(
                cls.OPENAI_BASE_URL,
                data=json.dumps({
                    "model": test_mod or "gpt-4o-mini",
                    "messages": [{"role": "user", "content": "ping"}],
                    "max_tokens": 5,
                }).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {test_key}",
                },
                method="POST",
            )
            start_t = time.time()
            try:
                with urlopen(req, timeout=12) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                latency = int((time.time() - start_t) * 1000)
                SettingsStorage.save_settings({"ai_model": test_mod, "ai_provider": "openai"})
                return {
                    "ok": True,
                    "provider": "openai",
                    "working_model": test_mod,
                    "best_model": test_mod,
                    "latency_ms": latency,
                    "message": f"OpenAI Connected successfully! Model '{test_mod}' responded in {latency}ms.",
                    "tested_models": [{"model": test_mod, "status": "active", "latency_ms": latency}],
                }
            except Exception as exc:
                return {
                    "ok": False,
                    "provider": "openai",
                    "model": test_mod,
                    "message": f"OpenAI Connection failed: {str(exc)[:180]}",
                    "tested_models": [],
                }

        # Gemini Intelligent Benchmark
        tested: list[dict[str, Any]] = []
        working: list[dict[str, Any]] = []
        auth_error = ""

        candidates = [test_mod] if test_mod else []
        for m in cls.GEMINI_MODELS:
            if m not in candidates:
                candidates.append(m)

        for candidate in candidates:
            url = f"{cls.GEMINI_BASE_URL}/{candidate}:generateContent"
            payload_dict = {
                "contents": [{"parts": [{"text": "Hello, respond with OK"}]}],
                "generationConfig": {"maxOutputTokens": 10},
            }
            req = Request(
                url,
                data=json.dumps(payload_dict).encode("utf-8"),
                headers={"Content-Type": "application/json", "x-goog-api-key": test_key},
                method="POST",
            )
            t0 = time.time()
            try:
                with urlopen(req, timeout=8) as response:
                    res_data = json.loads(response.read().decode("utf-8"))
                lat = int((time.time() - t0) * 1000)
                cands = res_data.get("candidates", []) if isinstance(res_data, dict) else []
                if cands:
                    item_info = {"model": candidate, "status": "active", "latency_ms": lat}
                    tested.append(item_info)
                    working.append(item_info)
            except HTTPError as exc:
                try:
                    err_payload = json.loads(exc.read().decode("utf-8"))
                    msg = err_payload.get("error", {}).get("message", "")
                except Exception:
                    msg = f"HTTP {exc.code}"
                if exc.code in (400, 403) and ("key" in msg.lower() or "permission" in msg.lower() or "credential" in msg.lower()):
                    auth_error = f"Google Gemini API key error: {msg[:180]}"
                    tested.append({"model": candidate, "status": "auth_error", "error": msg[:100]})
                    break
                elif exc.code == 404 or "not found" in msg.lower() or "unsupported" in msg.lower():
                    tested.append({"model": candidate, "status": "unavailable (404)", "error": "Not supported on this endpoint"})
                elif exc.code == 429:
                    tested.append({"model": candidate, "status": "rate_limited", "error": "Quota limit reached"})
                else:
                    tested.append({"model": candidate, "status": f"http_{exc.code}", "error": msg[:100]})
            except Exception as exc:
                tested.append({"model": candidate, "status": "network_error", "error": str(exc)[:100]})

        if auth_error:
            return {
                "ok": False,
                "provider": "gemini",
                "model": test_mod,
                "message": auth_error,
                "tested_models": tested,
            }

        if not working:
            return {
                "ok": False,
                "provider": "gemini",
                "model": test_mod,
                "message": "None of the Gemini models responded. Please check your API key at Google AI Studio.",
                "tested_models": tested,
            }

        working.sort(key=lambda item: item["latency_ms"])
        best_model = working[0]["model"]
        with cls._rotation_lock:
            cls._active_gemini_models = [item["model"] for item in working]

        SettingsStorage.save_settings({"ai_model": best_model, "ai_provider": "gemini"})

        pool_summary = ", ".join(f"{w['model']} ({w['latency_ms']}ms)" for w in working)
        return {
            "ok": True,
            "provider": "gemini",
            "working_model": best_model,
            "best_model": best_model,
            "latency_ms": working[0]["latency_ms"],
            "tested_models": tested,
            "active_models_count": len(working),
            "rotation_pool": [w["model"] for w in working],
            "message": f"Gemini Connected! Best model for your API key: '{best_model}' ({working[0]['latency_ms']}ms). Rotation pool active: {pool_summary}",
        }

    @classmethod
    def _generate_fallback_tags(cls, subject: str, category: str) -> list[str]:
        words = [w.lower() for w in re.findall(r'\b[a-zA-Z]{3,}\b', f"{subject} {category}")]
        is_rental = any(k in subject.lower() or k in category.lower() for k in ("rent", "bath", "bed", "apartment", "house", "studio", "condo", "room", "lease", "property"))
        if is_rental:
            base = [
                "apartment for rent", "house for rent", "studio for rent", "1 bed 1 bath",
                "2 bedroom apartment", "room for rent", "move in ready", "cheap rent",
                "luxury apartment", "furnished rental", "pet friendly", "private room",
                "sublet", "condo for rent", "rental listing", "housing", "lease takeover",
                "downtown rental", "clean apartment", "utilities included"
            ]
        else:
            base = [
                "marketplace", "for sale", "deal", "buy now", "discount",
                "shop local", "fast pickup", "great price", "authentic",
                "trending", "best deal", "top quality", "must have", "clean",
                "household", "home goods", "bargain", "sale", "special offer", "verified"
            ]
        combined = []
        for w in words + base:
            clean_w = _clean_single_tag(w)
            if clean_w and clean_w not in combined and len(combined) < 20:
                combined.append(clean_w)
        for b in base:
            if len(combined) >= 20:
                break
            if b not in combined:
                combined.append(b)
        return combined[:20]

    @classmethod
    def get_popular_suburbs_for_city(cls, target_city: str, count: int = 20) -> list[str]:
        """
        Discovers and returns top popular suburban cities / commercial districts for a given metro hub.
        e.g., 'Dallas, TX' -> ['Plano, TX', 'Frisco, TX', 'Fort Worth, TX', 'Arlington, TX', ...]
        Uses pre-curated high-volume metro data and Gemini fallback for custom cities.
        """
        raw = str(target_city or "").strip()
        count = max(1, count)
        suburbs = get_popular_suburbs_for_metro(raw, count=count)

        clean_key = raw.split(",")[0].strip().lower()
        from fbmarketsuite.automation.us_locations import METRO_SUBURBS
        if any(k == clean_key or k in raw.lower() for k in METRO_SUBURBS):
            return suburbs

        # If custom city and Gemini configured, attempt dynamic AI discovery of popular suburbs
        if raw and cls.is_configured():
            try:
                prompt = (
                    f"List exactly {count} top popular, high-traffic surrounding suburbs, commercial districts, or neighboring cities for the metro area: '{raw}'.\n"
                    f"Return ONLY valid raw JSON in this format: [\"City1, State\", \"City2, State\", ...]. No markdown."
                )
                text, _, _ = cls.generate(prompt, max_tokens=600)
                parsed = _robust_parse_json(text)
                if isinstance(parsed, list) and len(parsed) >= 3:
                    clean_res = [str(x).strip() for x in parsed if str(x).strip()]
                    if len(clean_res) < count:
                        clean_res = (clean_res * ((count // len(clean_res)) + 1))[:count]
                    return clean_res[:count]
            except Exception as exc:
                logging.getLogger(__name__).warning("generate_20_variations AI pass failed, using fallback: %s", exc)

        return suburbs

    @classmethod
    def fulfill_all_from_first(
        cls,
        products: list[dict[str, Any]],
        target_city: str = "",
    ) -> list[dict[str, Any]]:
        """
        Takes a list of products where Product #1 (index 0) has full user-filled data,
        and all remaining products (index 1..N) are auto-fulfilled by AI:
        - Preserves each product's own images (from its imported folder)!
        - Copies/adapts Category, Condition, Price, and Availability from Product #1.
        - Generates 100% UNIQUE high-CTR title variations (NO 'Style #X', NO weird prefixes).
        - Generates unique clean bulleted descriptions based on Product #1.
        - Generates 20 unique high-converting SEO tags for each listing.
        - Assigns ONE single distinct popular suburb per listing for the chosen target metro city!
        """
        if not products:
            return []
        
        master = dict(products[0])
        master_title = str(master.get("title") or "Item").strip()
        master_desc = str(master.get("description") or "").strip()
        master_cat = str(master.get("category") or "Miscellaneous").strip()
        master_cond = str(master.get("condition") or "New").strip()
        master_price = str(master.get("price") or "45").strip()
        master_avail = str(master.get("availability") or "List as Single Item").strip()
        master_tags = str(master.get("tags") or "").strip()

        count = len(products)

        # Determine effective target city / metro
        effective_target = str(target_city or "").strip()
        if not effective_target:
            master_raw_loc = str(master.get("locations") or master.get("location") or "").strip()
            if master_raw_loc and master_raw_loc not in {"USA", "United States", "US"}:
                effective_target = master_raw_loc

        # Check if caller provided explicit custom locations across products or in master
        custom_locs = []
        if isinstance(master.get("locations"), (list, tuple)) and len(master.get("locations")) > 1:
            custom_locs = [str(x).strip() for x in master["locations"] if str(x).strip()]
        if not custom_locs:
            for p in products:
                pl = str(p.get("location") or (p.get("locations")[0] if isinstance(p.get("locations"), list) and p.get("locations") else "")).strip()
                if pl and pl not in custom_locs and pl not in {"USA", "United States", "US"}:
                    custom_locs.append(pl)

        if effective_target:
            suburbs = cls.get_popular_suburbs_for_city(effective_target, count=count)
            shuffled_locs = list(suburbs)
            if len(shuffled_locs) < count:
                shuffled_locs = (shuffled_locs * ((count // len(shuffled_locs)) + 1))[:count]
            master_loc_str = shuffled_locs[0]
        elif len(custom_locs) >= 2:
            shuffled_locs = list(custom_locs)
            if len(shuffled_locs) < count:
                shuffled_locs = (shuffled_locs * ((count // len(shuffled_locs)) + 1))[:count]
            master_loc_str = shuffled_locs[0]
        else:
            master_raw_loc = str(master.get("locations") or master.get("location") or "").strip()
            state_code = detect_state_code(master_raw_loc) or "TX"
            state_cities = get_top_cities_for_state(state_code, count=max(count + 5, 30))
            master_loc_str = state_cities[0] if (not master_raw_loc or master_raw_loc in {"USA", "United States", "US"}) else master_raw_loc
            shuffled_locs = [master_loc_str] + [c for c in state_cities if c.casefold() != master_loc_str.casefold()]
            if len(shuffled_locs) < count:
                shuffled_locs = (shuffled_locs * ((count // len(shuffled_locs)) + 1))[:count]

        master["locations"] = [master_loc_str]
        master["location"] = master_loc_str
        if not master.get("availability"):
            master["availability"] = master_avail

        if count <= 1:
            return [master]

        results = [master]

        ai_titles: list[str] = []
        ai_descs: list[str] = []
        ai_tags_list: list[str] = []

        if cls.is_configured() and count > 1:
            try:
                clean_master_desc = strip_location_from_context(master_desc)
                desc_context = f"\nBase Description Notes: {clean_master_desc[:400]}" if clean_master_desc else ""
                prompt = (
                    f"You are an expert Facebook Marketplace listing copywriter.\n"
                    f"A seller has {count - 1} additional unique items/units of: '{master_title}' (Category: {master_cat}, Condition: {master_cond}).{desc_context}\n"
                    f"Generate {count - 1} HIGH-CONVERTING, 100% UNIQUE listing variations.\n\n"
                    f"{MARKETPLACE_LOCATION_EXCLUSION}\n\n"
                    f"CRITICAL TITLE RULES:\n"
                    f"1. Keep titles natural, authentic, and under 75 characters (e.g., 'Spacious 1 Bed 1 Bath for rent', 'Modern 1 Bed 1 Bath with Balcony', 'Cozy 1 Bed 1 Bath Apartment - Ready for Move-in').\n"
                    f"2. NEVER use 'Style #X', 'Option X', or artificial numbers.\n"
                    f"3. NEVER append city or location names to the title.\n"
                    f"4. NEVER use irrelevant prefixes like 'Heavy Duty' for rentals/housing.\n\n"
                    f"CRITICAL DESCRIPTION & TAGS RULES:\n"
                    f"1. Generate a unique, persuasive description formatted with clean '•' bullets (NO markdown asterisks ** or hashtags). Strictly follow the MARKETPLACE LOCATION EXCLUSION rule.\n"
                    f"2. Generate exactly 20 lowercase, comma-separated SEO keyword tags relevant to '{master_title}'.\n\n"
                    f"Output strictly valid raw JSON:\n"
                    f'{{\n  "variations": [\n    {{\n      "title": "...",\n      "description": "...",\n      "tags": "tag1, tag2, ... tag20"\n    }}\n  ]\n}}'
                )
                text, _, _ = cls.generate(prompt, max_tokens=3500)
                parsed = _robust_parse_json(text)
                vars_list = []
                if isinstance(parsed, dict):
                    for k in ("variations", "titles", "items", "listings", "data"):
                        if isinstance(parsed.get(k), list):
                            vars_list = parsed[k]
                            break
                    if not vars_list and "title" in parsed:
                        vars_list = [parsed]
                elif isinstance(parsed, list):
                    vars_list = parsed

                if not vars_list:
                    vars_list = _regex_extract_variations(text)

                for item in vars_list:
                    if isinstance(item, dict):
                        t = _clean_single_title(item.get("title", ""))
                        d = _clean_markdown_and_tags(item.get("description", ""))
                        tg = str(item.get("tags", "")).strip()
                        if t: ai_titles.append(t)
                        if d: ai_descs.append(d)
                        if tg: ai_tags_list.append(tg)
                    elif isinstance(item, str):
                        t = _clean_single_title(item)
                        if t: ai_titles.append(t)
            except Exception as exc:
                logger.warning("AI fulfill generation error: %s", exc)

        # Natural fallback variations if AI response was shorter than count
        is_rental = any(k in master_title.lower() or k in master_cat.lower() for k in ("rent", "bath", "bed", "apartment", "house", "studio", "condo", "room", "lease"))
        if is_rental:
            rental_adjectives = [
                "Spacious", "Modern", "Cozy & Quiet", "Charming", "Bright & Sunny",
                "Updated", "Beautiful", "Luxury", "Comfortable", "Prime Location",
                "Newly Renovated", "Private", "Affordable", "Chic", "Quiet",
                "Stunning", "Peaceful", "Move-in Ready", "Convenient", "Great Value"
            ]
            fallback_titles = [f"{rental_adjectives[i % len(rental_adjectives)]} {master_title}" for i in range(count)]
        else:
            item_adjectives = [
                "High Quality", "Authentic", "Excellent Condition", "Clean & Tested",
                "Top Rated", "Great Value", "Special Offer", "Like New", "Must See",
                "Super Clean", "Best Deal", "Quick Sale", "Premium", "Spotless"
            ]
            fallback_titles = [f"{item_adjectives[i % len(item_adjectives)]} {master_title}" for i in range(count)]

        for i in range(1, count):
            current_item = dict(products[i])
            item_images = list(current_item.get("images") or [])
            loc = shuffled_locs[i]

            if i - 1 < len(ai_titles) and ai_titles[i - 1]:
                t = ai_titles[i - 1]
            else:
                t = fallback_titles[i % len(fallback_titles)]

            if i - 1 < len(ai_descs) and ai_descs[i - 1]:
                d = ai_descs[i - 1]
            elif master_desc:
                d = (
                    f"{master_desc}\n\n"
                    f"• Clean and ready for immediate pickup or delivery\n"
                    f"• Message me for fast response and details!"
                )
                d = _clean_markdown_and_tags(d)
            else:
                d = (
                    f"{t}.\n\n"
                    f"• Category: {master_cat}\n"
                    f"• Condition: {master_cond}\n"
                    f"• Clean, verified, and ready today\n\n"
                    f"Message me for more details or to schedule a viewing/pickup!"
                )

            if i - 1 < len(ai_tags_list) and ai_tags_list[i - 1]:
                tg = ai_tags_list[i - 1]
            elif master_tags:
                tg = master_tags
            else:
                tg = ", ".join(cls._generate_fallback_tags(master_title, master_cat))

            results.append({
                "title": t,
                "description": d,
                "category": master_cat,
                "condition": master_cond,
                "price": master_price,
                "availability": master_avail,
                "tags": tg,
                "locations": [loc],
                "location": loc,
                "images": item_images,
                "options": dict(master.get("options") or {}),
            })

        return results

    @classmethod
    def generate_listing_from_scratch(
        cls,
        category: str = "Household",
        keyword: str = "",
        condition: str = "New",
        price: str = "",
        seed_title: str = "",
        seed_description: str = "",
        title_count: int = 15,
        location_count: int = 10,
        listing_count: int = 20,
        image_folder: str = "",
        target_city: str = "",
    ) -> dict[str, Any]:
        """
        Generates a complete listing draft package from scratch:
        - 10-20 Catchy High-CTR Titles
        - Clean buyer-centric description (clean bullet points •, NO asterisks, NO tags inside)
        - Exactly 20 high-volume comma-separated SEO tags
        - Rotated target metro suburbs & USA locations
        - Suggested price if none provided
        """
        if not cls.is_configured():
            raise AIServiceError("AI API Key is not configured. Please add your Google Gemini or OpenAI API Key in Settings.")

        count = max(5, min(25, int(title_count)))
        loc_count = max(5, min(25, int(location_count)))
        subject = seed_title.strip() if seed_title.strip() else (f"{keyword} ({category})" if keyword.strip() else category)
        clean_seed_desc = strip_location_from_context(seed_description)
        seed_context = f"\nSeller Notes / Seed Description: {clean_seed_desc.strip()}" if clean_seed_desc.strip() else ""
        
        target_suburbs: list[str] = []
        target_market_clause = ""
        if target_city and target_city.strip():
            target_suburbs = cls.get_popular_suburbs_for_city(target_city.strip(), count=loc_count)
            target_market_clause = (
                f"\nTarget Metropolitan Area: '{target_city.strip()}'.\n"
                f"Use this metro and its top popular buying suburbs for locations: {', '.join(target_suburbs[:10])}."
            )

        sample_loc = target_suburbs[0] if target_suburbs else "Dallas, Texas"
        prompt = (
            f"You are a top-ranked Facebook Marketplace power-seller and copywriter.\n"
            f"Create a high-converting, professional listing package from scratch for the item/category: '{subject}'.\n"
            f"Condition: {condition}{seed_context}{target_market_clause}\n\n"
            f"{MARKETPLACE_LOCATION_EXCLUSION}\n\n"
            f"Provide the response in raw JSON format with these exact keys:\n"
            "{\n"
            f'  "titles": ["{count} distinct catchy, high-CTR Facebook Marketplace titles under 80 characters without asterisks or quotes"],\n'
            '  "description": "Engaging, professional buyer-focused description with item overview, bullet points formatted with • for key features/specs, condition notes, and CTA. DO NOT put asterisks (**) or hashtag tags inside the description. Strictly adhere to MARKETPLACE LOCATION EXCLUSION.",\n'
            '  "tags": ["20 distinct high-search-volume marketplace tags, all lowercase, single or 2-word search terms without #"],\n'
            f'  "locations": ["{loc_count} distinct city/state locations like {sample_loc}, etc."],\n'
            '  "suggested_price": "Realistic fair market price in USD digits only, e.g. 45"\n'
            "}\n"
            "Important: Return ONLY valid JSON."
        )

        try:
            text, _, _ = cls.generate(prompt, max_tokens=1800)
            parsed = _robust_parse_json(text)
            if isinstance(parsed, dict):
                raw_titles = parsed.get("titles", [])
                if isinstance(raw_titles, list) and raw_titles:
                    titles_list = [_clean_single_title(t) for t in raw_titles if str(t).strip()]
                else:
                    titles_list = [f"{subject} - Excellent Quality", f"Brand New {subject} for Sale", f"High Quality {subject} - Great Deal"]

                desc = _clean_markdown_and_tags(str(parsed.get("description") or ""))
                
                raw_tags = parsed.get("tags", [])
                if isinstance(raw_tags, list) and raw_tags:
                    tags_str = ", ".join(_clean_single_tag(t) for t in raw_tags if str(t).strip())
                else:
                    tags_str = ", ".join(cls._generate_fallback_tags(subject, category))

                if target_suburbs:
                    locs_str = "\n".join(target_suburbs[:loc_count])
                else:
                    raw_locs = parsed.get("locations", [])
                    if isinstance(raw_locs, list) and raw_locs:
                        locs_str = "\n".join(str(l).strip() for l in raw_locs if str(l).strip())
                    else:
                        locs_str = "\n".join(random.sample(cls.USA_TOP_LOCATIONS, min(loc_count, len(cls.USA_TOP_LOCATIONS))))

                suggested_price = str(parsed.get("suggested_price") or price or "40").strip()

                return {
                    "ok": True,
                    "category": category,
                    "condition": condition,
                    "titles": titles_list,
                    "title": titles_list[0] if titles_list else subject,
                    "description": desc,
                    "tags": tags_str,
                    "locations": locs_str,
                    "price": suggested_price,
                }
        except Exception:
            pass

        if target_suburbs:
            shuffled_locs = list(target_suburbs[:loc_count])
        else:
            shuffled_locs = random.sample(cls.USA_TOP_LOCATIONS, min(loc_count, len(cls.USA_TOP_LOCATIONS)))

        fallback_titles = [
            f"Brand New {subject} - Premium Quality",
            f"High Quality {subject} (Fast Pickup / Delivery)",
            f"{subject} in Excellent Condition - Great Value",
            f"Authentic {subject} - Ready for Immediate Pickup",
            f"Top Rated {subject} - Limited Availability",
        ]
        return {
            "ok": True,
            "category": category,
            "condition": condition,
            "titles": fallback_titles,
            "title": fallback_titles[0],
            "description": f"Brand new {subject} in pristine condition.\n\n• High durability & premium craftsmanship\n• Perfect for everyday use\n• Clean, smoke-free & pet-free home\n• Fast pickup available today or local delivery\n\nMessage me if interested! Serious buyers only please.",
            "tags": ", ".join(cls._generate_fallback_tags(subject, category)),
            "locations": "\n".join(shuffled_locs),
            "price": price or "35",
        }

    @classmethod
    def generate_20_variations(
        cls,
        base_item: dict[str, Any],
        total_count: int = 20,
        target_city: str = "",
    ) -> dict[str, Any]:
        """
        Generates 20 unique listing variations based on a single seed listing.
        If user has 1 listing, this creates 19 more variations so there are 20 complete,
        unique listings (unique titles, unique descriptions, unique tags, rotated USA/metro locations,
        and shuffled image combinations).
        """
        count = max(5, min(30, int(total_count)))
        raw_title = str(base_item.get("title") or "").strip()
        raw_desc = str(base_item.get("description") or "").strip()
        category = str(base_item.get("category") or "Household").strip()
        condition = str(base_item.get("condition") or "New").strip()
        price = str(base_item.get("price") or base_item.get("min_price") or "45").strip()
        base_images = list(base_item.get("images") or [])

        subject = raw_title if raw_title else category

        # Determine effective target city / metro
        effective_target = str(target_city or base_item.get("target_city") or "").strip()
        if not effective_target:
            seed_loc = str(base_item.get("locations") or base_item.get("location") or "").strip()
            if seed_loc and seed_loc not in {"USA", "United States", "US"}:
                effective_target = seed_loc

        if effective_target:
            shuffled_locs = cls.get_popular_suburbs_for_city(effective_target, count=count)
        else:
            seed_loc = str(base_item.get("locations") or base_item.get("location") or "").strip()
            st_code = detect_state_code(seed_loc) or "FL"
            st_cities = get_top_cities_for_state(st_code, count=max(count + 5, 30))
            shuffled_locs = st_cities[:count]

        if len(shuffled_locs) < count:
            shuffled_locs = (shuffled_locs * ((count // len(shuffled_locs)) + 1))[:count]

        clean_desc = strip_location_from_context(raw_desc)
        if cls.is_configured():
            try:
                prompt = (
                    f"You are a Facebook Marketplace top power-seller. A seller has 1 product/listing and wants to create {count} UNIQUE listing variations.\n"
                    f"Base Details:\n- Title: {subject}\n- Category: {category}\n- Condition: {condition}\n- Description: {clean_desc[:500]}\n\n"
                    f"{MARKETPLACE_LOCATION_EXCLUSION}\n\n"
                    f"Generate {count} DISTINCT listings. For EACH of the {count} variations, provide:\n"
                    "1. A unique, high-CTR Facebook Marketplace title under 75 characters (no asterisks, no quotes, NO location/city appended, NO 'Heavy Duty' for rentals/housing).\n"
                    "2. A unique buyer-focused description (with clean • bullet points, NO asterisks (**) or hashtag tags). Follow the MARKETPLACE LOCATION EXCLUSION rule strictly.\n"
                    "3. A comma-separated string of 20 relevant lowercase search tags.\n\n"
                    "Format the response strictly as valid JSON with this schema:\n"
                    "{\n"
                    '  "variations": [\n'
                    '    {\n'
                    '      "title": "Title variation",\n'
                    '      "description": "Clean description variation with • bullets",\n'
                    '      "tags": "tag1, tag2, tag3, tag4, tag5, tag6, tag7, tag8, tag9, tag10, tag11, tag12, tag13, tag14, tag15, tag16, tag17, tag18, tag19, tag20"\n'
                    '    }\n'
                    '  ]\n'
                    "}\n"
                    "Important: Return ONLY valid raw JSON."
                )

                text, _, _ = cls.generate(prompt, max_tokens=3800)
                parsed = _robust_parse_json(text)
                raw_vars = []
                if isinstance(parsed, dict):
                    raw_vars = parsed.get("variations", [])
                elif isinstance(parsed, list):
                    raw_vars = parsed
                if not raw_vars:
                    raw_vars = _regex_extract_variations(text)

                if isinstance(raw_vars, list) and len(raw_vars) >= 2:
                    products = []
                    titles = []
                    descriptions = []
                    tags_list = []

                    var_prefixes = [
                        "Brand New", "High Quality", "Authentic", "Best Deal",
                        "Premium", "Like New", "Must Have", "Special Offer",
                        "Great Value", "Top Rated", "Clean & Tested", "Fast Pickup",
                        "Quick Sale", "Limited Edition", "Ready to Go", "Excellent Deal"
                    ]

                    for i in range(count):
                        item_data = raw_vars[i] if i < len(raw_vars) else raw_vars[i % len(raw_vars)]
                        t = _clean_single_title(item_data.get("title") or f"{subject} - Variation {i + 1}")
                        if t in titles:
                            pfx = var_prefixes[i % len(var_prefixes)]
                            t = _clean_single_title(f"{pfx} {t}")
                        if t in titles:
                            t = f"{t} ({i + 1})"
                        d = _clean_markdown_and_tags(str(item_data.get("description") or raw_desc))
                        raw_t = item_data.get("tags") or ""
                        if isinstance(raw_t, list):
                            tg = ", ".join(_clean_single_tag(x) for x in raw_t)
                        else:
                            tg = ", ".join(_clean_single_tag(x) for x in str(raw_t).split(","))

                        loc = shuffled_locs[i]
                        if base_images:
                            rot = base_images[i % len(base_images):] + base_images[:i % len(base_images)]
                        else:
                            rot = []

                        titles.append(t)
                        descriptions.append(d)
                        tags_list.append(tg)
                        products.append({
                            "title": t,
                            "description": d,
                            "price": price,
                            "category": category,
                            "condition": condition,
                            "tags": tg,
                            "locations": loc,
                            "images": rot,
                        })

                    return {
                        "ok": True,
                        "count": len(products),
                        "titles": titles,
                        "descriptions": descriptions,
                        "tags_list": tags_list,
                        "locations": shuffled_locs,
                        "products": products,
                        "standard": {
                            "tabs_to_open": count,
                            "quantity": count,
                            "min_price": price,
                            "max_price": price,
                            "price": price,
                            "category": category,
                            "condition": condition,
                            "title_mode": "Random",
                            "tracking": True,
                            "titles": titles,
                            "description": descriptions[0] if descriptions else raw_desc,
                            "locations": shuffled_locs,
                            "tags": tags_list[0].split(", ") if tags_list else [],
                            "images": base_images,
                        }
                    }
            except Exception as exc:
                logging.getLogger(__name__).warning("generate_20_variations AI pass failed, using fallback: %s", exc)

        angles = [
            ("Brand New", "in pristine, unused condition with all original packaging"),
            ("High Quality", "crafted from premium materials with outstanding durability"),
            ("Authentic", "100% genuine and verified in top working order"),
            ("Best Deal", "priced to sell quickly for local buyers"),
            ("Excellent Condition", "spotless and well-cared for from a smoke-free home"),
            ("Limited Edition", "rare find in outstanding condition"),
            ("Heavy Duty", "built for long-lasting reliability and performance"),
            ("Top Rated", "highly reviewed model with excellent buyer feedback"),
            ("Fast Pickup", "ready for immediate pickup today or prompt delivery"),
            ("Must Have", "essential item in like-new shape"),
            ("Discounted", "special discount for fast cash or digital payment"),
            ("Clean & Tested", "fully inspected, cleaned, and guaranteed ready to use"),
            ("Special Offer", "great value for anyone looking for reliable quality"),
            ("Ready to Ship/Pickup", "packaged securely and ready to go right away"),
            ("Premium Edition", "top of the line edition with all accessories"),
            ("Like New", "barely used and looks completely fresh"),
            ("Super Clean", "sanitized and stored in a temperature-controlled space"),
            ("Great Value", "save big compared to retail price"),
            ("Quick Sale", "moving/clearing out space so priced for immediate pickup"),
            ("High Performance", "smooth operation and ready for daily use"),
        ]

        if not effective_target and len(shuffled_locs) < count:
            shuffled_locs = random.sample(cls.USA_TOP_LOCATIONS, min(count, len(cls.USA_TOP_LOCATIONS)))
            if len(shuffled_locs) < count:
                shuffled_locs = (shuffled_locs * ((count // len(shuffled_locs)) + 1))[:count]

        products = []
        titles = []
        descriptions = []
        tags_list = []

        for i in range(count):
            prefix, angle_desc = angles[i % len(angles)]
            t = f"{prefix} {subject} ({condition}) - {shuffled_locs[i].split(',')[0]}"
            d = (
                f"{prefix} {subject} {angle_desc}.\n\n"
                f"• Category: {category}\n"
                f"• Condition: {condition}\n"
                f"• Clean, tested, and stored in a smoke-free, pet-free environment\n"
                f"• Local pickup available in {shuffled_locs[i]} or fast delivery\n"
                f"• Flexible payment options accepted\n\n"
                f"Feel free to message with any questions! Serious buyers only please."
            )
            raw_tags = cls._generate_fallback_tags(f"{prefix} {subject}", category)
            var_tags = [prefix.lower()] + raw_tags[:19]
            tg = ", ".join(var_tags[:20])

            if base_images:
                rot = base_images[i % len(base_images):] + base_images[:i % len(base_images)]
            else:
                rot = []

            titles.append(t)
            descriptions.append(d)
            tags_list.append(tg)
            products.append({
                "title": t,
                "description": d,
                "price": price,
                "category": category,
                "condition": condition,
                "tags": tg,
                "locations": shuffled_locs[i],
                "images": rot,
            })

        return {
            "ok": True,
            "count": len(products),
            "titles": titles,
            "descriptions": descriptions,
            "tags_list": tags_list,
            "locations": shuffled_locs,
            "products": products,
            "standard": {
                "tabs_to_open": count,
                "quantity": count,
                "min_price": price,
                "max_price": price,
                "price": price,
                "category": category,
                "condition": condition,
                "title_mode": "Random",
                "tracking": True,
                "titles": titles,
                "description": descriptions[0],
                "locations": shuffled_locs,
                "tags": tags_list[0].split(", "),
                "images": base_images,
            }
        }

    @classmethod
    def improve_listing(cls, title: str, description: str) -> str:
        """Standard listing description enhancer."""
        if not cls.is_configured():
            raise AIServiceError("AI API Key is not configured. Please add your Google Gemini or OpenAI API Key in Settings.")

        clean_desc = strip_location_from_context(description)
        prompt = (
            "Improve this Facebook Marketplace listing description. Use clear, persuasive English, "
            "keep all factual details and contact information, do not invent specifications, avoid spam words, format with bullet points "
            "using • where helpful, and return ONLY the improved description without asterisks or tags.\n\n"
            f"{MARKETPLACE_LOCATION_EXCLUSION}\n\n"
            f"Title: {title[:300]}\n"
            f"Current Description: {clean_desc[:6000]}"
        )
        text, _, _ = cls.generate(prompt, max_tokens=800)
        return _clean_markdown_and_tags(text)

    @classmethod
    def generate_seo_listing(
        cls,
        title: str,
        description: str = "",
        category: str = "Miscellaneous",
        current_tags: str = "",
        override_model: str | None = None,
    ) -> dict[str, Any]:
        """
        Generates full SEO-optimized Marketplace metadata:
        - High CTR Title
        - Compelling, clean Description
        - 20 high-converting search tags
        - Suggested USA location rotation
        """
        if not cls.is_configured():
            raise AIServiceError("AI API Key is not configured. Please add your Google Gemini or OpenAI API Key in Settings.")

        clean_desc = strip_location_from_context(description)
        prompt = (
            "You are an elite Facebook Marketplace SEO & sales copywriting assistant.\n"
            f"Input Item:\n- Title: {title[:300]}\n- Category: {category}\n- Details/Description: {clean_desc[:2000]}\n\n"
            f"{MARKETPLACE_LOCATION_EXCLUSION}\n\n"
            "Generate optimized marketplace metadata in valid JSON format with the following keys:\n"
            "{\n"
            '  "title": "Clear, high-CTR Facebook Marketplace title under 80 characters with relevant keywords",\n'
            '  "description": "Engaging, professional listing description highlighting condition, features, and buyer call-to-action. Strictly follow MARKETPLACE LOCATION EXCLUSION.",\n'
            '  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5", "tag6", "tag7", "tag8", "tag9", "tag10", "tag11", "tag12", "tag13", "tag14", "tag15", "tag16", "tag17", "tag18", "tag19", "tag20"],\n'
            '  "locations": ["City, State", "City, State", "City, State", "City, State", "City, State"]\n'
            "}\n"
            "Important: Provide exactly 20 distinct high-search-volume marketplace tags. Provide 5 top US cities/states for locations. "
            "Return ONLY the raw JSON object without markdown formatting."
        )

        text, _, _ = cls.generate(prompt, max_tokens=1400, override_model=override_model)
        try:
            parsed = _robust_parse_json(text)
            if isinstance(parsed, dict):
                tags_list = parsed.get("tags", [])
                if isinstance(tags_list, list):
                    tags_str = ", ".join(str(t).strip() for t in tags_list if str(t).strip())
                else:
                    tags_str = str(tags_list)

                locs_list = parsed.get("locations", [])
                if isinstance(locs_list, list) and locs_list:
                    locs_str = "\n".join(str(l).strip() for l in locs_list if str(l).strip())
                else:
                    locs_str = "\n".join(random.sample(cls.USA_TOP_LOCATIONS, 5))

                return {
                    "ok": True,
                    "title": str(parsed.get("title") or title).strip(),
                    "description": str(parsed.get("description") or description).strip(),
                    "tags": tags_str,
                    "locations": locs_str,
                }
        except Exception:
            pass

        return {
            "ok": True,
            "title": title.strip(),
            "description": text.strip(),
            "tags": "marketplace, item, for sale, deal, buy now",
            "locations": "\n".join(random.sample(cls.USA_TOP_LOCATIONS, 5)),
        }

    @classmethod
    def bulk_batch_improve(cls, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        Processes up to 25 listing drafts in high-speed parallel batches.
        Distributes requests across active models with dynamic rotation & instant failover.
        Ensures each listing receives a unique, non-duplicated USA city!
        """
        if not items:
            return []

        if not cls.is_configured():
            raise AIServiceError("AI API Key is not configured. Please add your Google Gemini or OpenAI API Key in Settings.")

        batch = items[:25]
        results = [dict(item) for item in batch]
        working_pool = list(cls._active_gemini_models) if cls._active_gemini_models else cls.GEMINI_MODELS
        
        shuffled_locations = list(cls.USA_TOP_LOCATIONS)
        random.shuffle(shuffled_locations)

        def _process_single(index: int, item: dict[str, Any]) -> tuple[int, dict[str, Any]]:
            title = str(item.get("title") or f"Item #{index + 1}").strip()
            desc = str(item.get("description") or "").strip()
            cat = str(item.get("category") or "Miscellaneous").strip()
            tags = str(item.get("tags") or "").strip()
            assigned_model = working_pool[index % len(working_pool)]
            assigned_loc = shuffled_locations[index % len(shuffled_locations)]

            try:
                seo_data = cls.generate_seo_listing(title, desc, category=cat, current_tags=tags, override_model=assigned_model)
                return index, {
                    **item,
                    "title": seo_data.get("title", title),
                    "description": seo_data.get("description", desc),
                    "tags": seo_data.get("tags", tags),
                    "locations": assigned_loc,
                }
            except Exception:
                return index, {
                    **item,
                    "locations": assigned_loc,
                }

        workers = min(6, len(batch))
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = [executor.submit(_process_single, i, item) for i, item in enumerate(batch)]
            for fut in as_completed(futures):
                try:
                    idx, enriched = fut.result()
                    results[idx] = enriched
                except Exception:
                    pass

        return results

    @classmethod
    def shuffle_images(cls, images: list[str]) -> list[str]:
        """Shuffles image filepaths for variation while keeping at least one valid image first."""
        if not images or len(images) <= 1:
            return list(images)
        shuffled = list(images)
        random.shuffle(shuffled)
        return shuffled

    @classmethod
    def generate_seo_tags(cls, title: str, category: str = "Miscellaneous") -> str:
        """Generates 20 high-ranking marketplace tags for a listing title and category."""
        if not cls.is_configured():
            raise AIServiceError("AI API Key is not configured. Please add your Google Gemini or OpenAI API Key in Settings.")

        prompt = (
            f"Generate exactly 20 high-converting, popular search keywords and tags for this Facebook Marketplace item:\n"
            f"Title: {title}\nCategory: {category}\n\n"
            "Return ONLY a comma-separated list of 20 tags without numbering. Example: tag1, tag2, tag3, ..."
        )
        try:
            text, _, _ = cls.generate(prompt, max_tokens=350)
            clean = text.strip().replace("\n", ", ")
            return clean
        except Exception as exc:
            if "not configured" in str(exc).lower():
                raise
            return "marketplace, item, for sale, deal, best price, top condition, discount, fast shipping, local pickup, verified, authentic, buy now, offer, special, quality, trending, popular, brand new, urgent, must have"

    @classmethod
    def generate_engagement_comments(cls, topic: str = "", count: int = 8, tone: str = "friendly") -> list[str]:
        """Generates realistic, positive, humanized comments for engagement tasks."""
        if not cls.is_configured():
            raise AIServiceError("AI API Key is not configured. Please add your Google Gemini or OpenAI API Key in Settings.")

        safe_topic = topic if topic else "marketplace listing"
        prompt = (
            f"Generate exactly {count} distinct, natural, human-like Facebook comments for a post about '{safe_topic}'.\n"
            f"Tone: {tone} (friendly, inquisitive, realistic buyer/viewer questions or compliments).\n"
            "Keep comments short (under 20 words each), conversational, and varied.\n"
            'Return valid JSON as an array of strings: ["comment1", "comment2", ...]. No markdown.'
        )
        try:
            text, _, _ = cls.generate(prompt, max_tokens=600)
            parsed = _robust_parse_json(text)
            if isinstance(parsed, list):
                res = [str(c).strip() for c in parsed if str(c).strip()]
                if res:
                    return res[:count]
        except Exception:
            pass
        fallback = [
            "Is this still available?",
            "Looks great! What's the condition?",
            "Sent you a DM!",
            "Great price, interested!",
            "Where is pickup located?",
            "Still available for pickup today?",
            "Can you deliver or pickup only?",
            "Interested! Please check inbox.",
        ]
        return fallback[:count]

    @classmethod
    def generate_listing_images(
        cls,
        title: str,
        category: str = "Miscellaneous",
        description: str = "",
        location: str = "USA",
        custom_prompt: str = "",
        count: int = 1,
        model: str = "nanobanana",
        condition: str = "New",
        availability: str = "In Stock",
        price: str = "",
        visual_style: str = "default",
    ) -> list[str]:
        """
        Generates realistic, high-converting Facebook Marketplace product photos
        using NanoBanana Free (Flux / Realistic 4K), Google Imagen 3, or OpenAI DALL-E 3.
        In Automatic mode, engineers an authoritative commercial e-commerce product marketplace thumbnail.
        """
        from fbmarketsuite.services.creative_styles import creative_style

        look = creative_style(visual_style)
        provider, api_key, _ = cls._get_active_config()
        out_dir = get_user_data_dir() / "ai_generated_photos"
        out_dir.mkdir(parents=True, exist_ok=True)

        count = max(1, min(4, int(count)))
        selected_model = str(model or "nanobanana").strip().lower()

        if custom_prompt and custom_prompt.strip():
            prompt = (
                f"{custom_prompt.strip()}. High resolution commercial photograph for Facebook Marketplace product listing, "
                f"crisp sharp focus, authentic natural lighting, realistic textures and materials, clean background, 4k."
            )
        else:
            cond_clean = f"Condition: {condition}" if condition else "Condition: New"
            price_val = f"Valued at ${price}" if price and str(price).strip() else ""
            prompt = (
                f"Photorealistic commercial e-commerce product marketplace thumbnail photo of {title}. "
                f"Category: {category}. {cond_clean}. {price_val}. "
                f"Professional commercial product photography, eye-level centered product shot, "
                f"clean modern staging, realistic tactile materials and textures, soft natural studio lighting, "
                f"subtle depth of field with clean neutral background, razor-sharp 4K detail, "
                f"hyper-realistic Facebook Marketplace hero image, authentic high-conversion product photo, "
                f"no watermarks, no distorted text, no artificial blur or artifacts."
            )

        if look.prompt:
            content = custom_prompt.strip() or (
                f"Show {title}, in the {category} category. Condition: {condition}."
            )
            prompt = f"{look.prompt} {content} Keep the item recognizable. No watermarks."

        generated_paths: list[str] = []
        import urllib.parse

        pollinations_attempted = False

        def _fetch_pollinations(idx: int, prefix: str) -> tuple[int, str | None]:
            try:
                encoded_prompt = urllib.parse.quote(prompt[:400])
                seed_val = random.randint(10000, 999999)
                p_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&nologo=true&seed={seed_val}&model=flux"
                p_req = Request(p_url, headers={"User-Agent": "LasharyFBMarketSuite/1.0"})
                with urlopen(p_req, timeout=25) as p_res:
                    img_bytes = p_res.read()
                if len(img_bytes) > 2000:
                    ts = int(time.time() * 1000)
                    file_path = out_dir / f"{prefix}_{ts}_{idx}.png"
                    file_path.write_bytes(img_bytes)
                    return idx, str(file_path.resolve())
            except Exception:
                pass
            return idx, None

        # 1. NANO-BANANA FREE (Ultra 4K Realistic Flux) Engine
        if "nano" in selected_model or "banana" in selected_model or "flux" in selected_model or "free" in selected_model:
            pollinations_attempted = True
            if count == 1:
                _, path_one = _fetch_pollinations(0, "nanobanana")
                if path_one:
                    generated_paths.append(path_one)
            else:
                with ThreadPoolExecutor(max_workers=min(4, count)) as executor:
                    results = list(executor.map(lambda i: _fetch_pollinations(i, "nanobanana"), range(count)))
                for _, p in sorted(results, key=lambda x: x[0]):
                    if p:
                        generated_paths.append(p)

            if generated_paths:
                return generated_paths

        # 2. OPENAI DALL-E 3
        if "dall" in selected_model or provider == "openai":
            if api_key:
                def _fetch_dalle(idx: int) -> tuple[int, str | None]:
                    try:
                        body = json.dumps({
                            "model": "dall-e-3",
                            "prompt": prompt[:3900],
                            "n": 1,
                            "size": "1024x1024",
                            "quality": "standard",
                            "response_format": "b64_json",
                        }).encode("utf-8")

                        req = Request(
                            cls.OPENAI_IMAGE_URL,
                            data=body,
                            headers={
                                "Content-Type": "application/json",
                                "Authorization": f"Bearer {api_key}",
                            },
                            method="POST",
                        )
                        with urlopen(req, timeout=45) as response:
                            payload = json.loads(response.read().decode("utf-8"))
                        data_list = payload.get("data", [])
                        if data_list and "b64_json" in data_list[0]:
                            img_bytes = base64.b64decode(data_list[0]["b64_json"])
                            ts = int(time.time() * 1000)
                            file_path = out_dir / f"dalle_{ts}_{idx}.png"
                            file_path.write_bytes(img_bytes)
                            return idx, str(file_path.resolve())
                    except Exception:
                        pass
                    return idx, None

                if count == 1:
                    _, path_one = _fetch_dalle(0)
                    if path_one:
                        generated_paths.append(path_one)
                else:
                    with ThreadPoolExecutor(max_workers=min(4, count)) as executor:
                        results = list(executor.map(_fetch_dalle, range(count)))
                    for _, p in sorted(results, key=lambda x: x[0]):
                        if p:
                            generated_paths.append(p)

                if generated_paths:
                    return generated_paths

        # 3. GOOGLE IMAGEN 3 (Google AI Studio Key)
        if api_key and ("imagen" in selected_model or provider == "gemini"):
            if "fast" in selected_model:
                endpoints = ["https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-fast-generate-001:predict"]
            else:
                endpoints = [
                    "https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict",
                    "https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-fast-generate-001:predict",
                ]

            for ep_url in endpoints:
                try:
                    body = json.dumps({
                        "instances": [{"prompt": prompt[:1000]}],
                        "parameters": {
                            "sampleCount": count,
                            "aspectRatio": "1:1",
                            "outputOptions": {"mimeType": "image/png"},
                        },
                    }).encode("utf-8")

                    req = Request(
                        ep_url,
                        data=body,
                        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
                        method="POST",
                    )
                    with urlopen(req, timeout=35) as response:
                        payload = json.loads(response.read().decode("utf-8"))
                    predictions = payload.get("predictions", [])
                    for i, pred in enumerate(predictions):
                        b64_str = pred.get("bytesBase64Encoded")
                        if b64_str:
                            img_bytes = base64.b64decode(b64_str)
                            ts = int(time.time() * 1000)
                            file_path = out_dir / f"gemini_imagen_{ts}_{i}.png"
                            file_path.write_bytes(img_bytes)
                            generated_paths.append(str(file_path.resolve()))
                    if generated_paths:
                        return generated_paths
                except Exception:
                    continue

        # Skip the remote fallback when explicitly local or Pollinations already failed
        if not generated_paths and selected_model != "studio" and not pollinations_attempted:
            if count == 1:
                _, path_one = _fetch_pollinations(0, "nanobanana_fallback")
                if path_one:
                    generated_paths.append(path_one)
            else:
                with ThreadPoolExecutor(max_workers=min(4, count)) as executor:
                    results = list(executor.map(lambda i: _fetch_pollinations(i, "nanobanana_fallback"), range(count)))
                for _, p in sorted(results, key=lambda x: x[0]):
                    if p:
                        generated_paths.append(p)

        if generated_paths:
            return generated_paths

        # 5. Local Studio Graphics Synthesizer (Zero network required)
        for i in range(count):
            ts = int(time.time() * 1000)
            studio_path = out_dir / f"product_photo_{ts}_{i}.png"
            cls._create_studio_product_image(title, category, location, studio_path, index=i+1)
            if look.prompt:
                from PIL import Image, ImageEnhance, ImageFilter, ImageOps

                with Image.open(studio_path) as source:
                    if look.sketch:
                        edges = ImageOps.invert(source.convert("L").filter(ImageFilter.FIND_EDGES))
                        styled = ImageOps.colorize(edges, look.ink, look.background)
                    else:
                        graded = ImageEnhance.Color(source.convert("RGB")).enhance(look.saturation)
                        styled = ImageEnhance.Contrast(graded).enhance(look.contrast)
                        styled = Image.blend(styled, Image.new("RGB", styled.size, look.accent), 0.14)
                styled.save(studio_path)
            generated_paths.append(str(studio_path.resolve()))

        return generated_paths
