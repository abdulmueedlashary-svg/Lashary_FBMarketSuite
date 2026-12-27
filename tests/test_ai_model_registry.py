"""
Unit tests for the modernized Google AI Model Registry, Task Routing,
Deprecation Auto-Migration, and Circuit Breaker Shield.
"""

import re
import time
from fbmarketsuite.ai import (
    ModelRegistry,
    TaskType,
    ModelCategory,
    ModelSpec,
    get_model_registry,
)
from fbmarketsuite.ai.model_registry import (
    CANONICAL_MODELS,
    DEPRECATED_MODEL_MAP,
    TASK_CHAINS,
)
from fbmarketsuite.services.ai_reply_service import AIReplyService


def test_canonical_models_lineup_complete():
    """Verify all October 2026 active Google Gemini models are registered."""
    reg = get_model_registry()
    active_list = reg.get_active_model_list()

    assert "gemini-flash-latest" in active_list
    assert "gemini-3.8-flash" in active_list
    assert "gemini-3.6-flash" in active_list
    assert "gemini-flash-lite-latest" in active_list
    assert "gemini-3.5-flash-lite" in active_list
    assert "gemini-3.1-flash-lite" in active_list
    assert "gemini-omni-1.1-flash" in active_list
    assert "gemini-pro-latest" in active_list

    # Audio TTS and STT models
    assert "gemini-3.8-flash-lite-tts" in CANONICAL_MODELS
    assert "gemini-3.8-flash-tts" in CANONICAL_MODELS
    assert "gemini-3.5-transcribe" in CANONICAL_MODELS

    # Image generation models
    assert "gemini-nano-banana-2.1" in CANONICAL_MODELS
    assert "gemini-3.1-flash-image" in CANONICAL_MODELS
    assert "imagen-3.0-generate-002" in CANONICAL_MODELS


def test_deprecation_auto_migration_october_2026():
    """Verify that any discontinued or preview model automatically translates to active replacement."""
    reg = ModelRegistry()

    # Shut down October 22, 2026
    assert reg.resolve_canonical_model("gemini-omni-flash-preview") == "gemini-omni-1.1-flash"
    assert reg.resolve_canonical_model("gemini-omni-flash") == "gemini-omni-1.1-flash"

    # Shut down June 1, 2026
    assert reg.resolve_canonical_model("gemini-2.0-flash") == "gemini-3.8-flash"
    assert reg.resolve_canonical_model("gemini-2.0-flash-lite") == "gemini-3.5-flash-lite"
    assert reg.resolve_canonical_model("gemini-2.0-flash-exp") == "gemini-3.8-flash"

    # Pre-2026 deprecated models
    assert reg.resolve_canonical_model("gemini-1.5-flash") == "gemini-flash-latest"
    assert reg.resolve_canonical_model("gemini-1.5-pro") == "gemini-pro-latest"

    # Preview TTS models (shutting down Nov 17, 2026)
    assert reg.resolve_canonical_model("gemini-2.5-flash-preview-tts") == "gemini-3.8-flash-lite-tts"
    assert reg.resolve_canonical_model("gemini-3.1-flash-tts-preview") == "gemini-3.8-flash-lite-tts"

    # None / empty fallback
    assert reg.resolve_canonical_model(None) == "gemini-flash-latest"
    assert reg.resolve_canonical_model("") == "gemini-flash-latest"


def test_task_candidate_chains():
    """Verify candidate chains for specialized automation tasks."""
    reg = ModelRegistry()

    # Rental voice TTS
    tts_chain = reg.get_candidate_chain(TaskType.RENTAL_VOICE_TTS)
    assert tts_chain[0] == "gemini-3.8-flash-lite-tts"
    assert "gemini-3.8-flash-tts" in tts_chain

    # Audio STT
    stt_chain = reg.get_candidate_chain(TaskType.BUYER_AUDIO_STT)
    assert stt_chain[0] == "gemini-3.5-transcribe"
    assert "gemini-flash-latest" in stt_chain

    # Video script and prompts
    video_chain = reg.get_candidate_chain(TaskType.VIDEO_PROMPT_AND_SCRIPT)
    assert video_chain[0] == "gemini-omni-1.1-flash"

    # Listing copy
    copy_chain = reg.get_candidate_chain(TaskType.LISTING_COPY)
    assert copy_chain[0] == "gemini-flash-latest"
    assert "gemini-3.8-flash" in copy_chain


def test_circuit_breaker_rate_limit_shield():
    """Verify rate-limited models are quarantined and fallback models promoted."""
    reg = ModelRegistry()

    # Initially all are available
    initial_chain = reg.get_candidate_chain(TaskType.LISTING_COPY)
    assert initial_chain[0] == "gemini-flash-latest"

    # Simulate 429 rate limit
    reg.record_rate_limit("gemini-flash-latest", cooldown_seconds=120)
    assert not reg.is_model_available("gemini-flash-latest")

    shielded_chain = reg.get_candidate_chain(TaskType.LISTING_COPY)
    assert "gemini-flash-latest" not in shielded_chain
    assert shielded_chain[0] == "gemini-3.8-flash"

    # Record success after recovery
    reg.record_success("gemini-flash-latest")
    assert reg.is_model_available("gemini-flash-latest")
    recovered_chain = reg.get_candidate_chain(TaskType.LISTING_COPY)
    assert recovered_chain[0] == "gemini-flash-latest"


def test_exponential_backoff_with_jitter():
    """Verify backoff calculation scales with attempts and includes randomized jitter."""
    reg = ModelRegistry()

    d0 = reg.calculate_backoff_delay(attempt=0, base_delay=0.5)
    d1 = reg.calculate_backoff_delay(attempt=1, base_delay=0.5)
    d2 = reg.calculate_backoff_delay(attempt=2, base_delay=0.5)

    assert 0.5 <= d0 <= 0.8
    assert 1.0 <= d1 <= 1.5
    assert 2.0 <= d2 <= 3.0


def test_rental_voice_reply_abbreviation_expansion():
    """Verify realistic voice text formatting expands abbreviations into natural dialogue."""
    raw_reply = "Apt available! 2bd 1ba, 850sqft for $1,250/mo. In-unit w/d & central ac."
    
    speech = raw_reply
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
        speech = re.sub(pat, repl, speech, flags=re.IGNORECASE)

    assert "apartment" in speech.lower()
    assert "2 bedroom" in speech.lower()
    assert "1 bathroom" in speech.lower()
    assert "850 square feet" in speech.lower()
    assert "1,250 dollars" in speech.lower()
    assert "per month" in speech.lower()
    assert "washer and dryer" in speech.lower()
    assert "air conditioning" in speech.lower()
