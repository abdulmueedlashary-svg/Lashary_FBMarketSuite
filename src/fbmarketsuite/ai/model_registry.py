"""
Centralized AI Model Registry & Intelligent Task Router for OmniSeller.
Supports Google Gemini (October 2026 Production Standards) and OpenAI.

Enforces active canonical model endpoints, automatic deprecation migrations,
circuit breaker failover on rate-limiting (429/503), and native structured JSON outputs.
"""

from __future__ import annotations

import logging
import random
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


class TaskType(str, Enum):
    """Categorized marketplace automation AI workloads."""
    LISTING_COPY = "listing_copy"
    AUTO_REPLY = "auto_reply"
    RENTAL_VOICE_TTS = "rental_voice_tts"
    BUYER_AUDIO_STT = "buyer_audio_stt"
    VIDEO_PROMPT_AND_SCRIPT = "video_prompt_and_script"
    IMAGE_GENERATION = "image_generation"
    POLICY_COMPLIANCE = "policy_compliance"
    GENERAL_TEXT = "general_text"


class ModelCategory(str, Enum):
    """Capability tier of the model."""
    TEXT_FLASH = "text_flash"
    TEXT_LITE = "text_lite"
    TEXT_PRO = "text_pro"
    MULTIMODAL_OMNI = "multimodal_omni"
    AUDIO_TTS = "audio_tts"
    AUDIO_STT = "audio_stt"
    IMAGE_STUDIO = "image_studio"


@dataclass(frozen=True)
class ModelSpec:
    """Metadata specification for a supported AI model."""
    name: str
    display_name: str
    provider: str  # "gemini" | "openai"
    category: ModelCategory
    description: str
    context_window: int = 1_048_576
    is_current: bool = True
    is_deprecated: bool = False
    deprecated_replacement: str = ""
    endpoint_suffix: str = ":generateContent"


# ---------------------------------------------------------------------------
# Canonical Model Catalog (Active Google Gemini Lineup & OpenAI)
# ---------------------------------------------------------------------------

CANONICAL_MODELS: dict[str, ModelSpec] = {
    # Gemini Flash & Workhorse Models
    "gemini-flash-latest": ModelSpec(
        name="gemini-flash-latest",
        display_name="Gemini Flash (Latest Canonical)",
        provider="gemini",
        category=ModelCategory.TEXT_FLASH,
        description="Default production workhorse. Optimal balance of speed, high CTR copywriting, and reasoning.",
        context_window=1_048_576,
    ),
    "gemini-3.8-flash": ModelSpec(
        name="gemini-3.8-flash",
        display_name="Gemini 3.8 Flash (Flagship Reasoning)",
        provider="gemini",
        category=ModelCategory.TEXT_FLASH,
        description="High-intelligence multimodal workhorse for complex vehicle/real estate descriptions and objections.",
        context_window=1_048_576,
    ),
    "gemini-3.6-flash": ModelSpec(
        name="gemini-3.6-flash",
        display_name="Gemini 3.6 Flash (High-Throughput Stable)",
        provider="gemini",
        category=ModelCategory.TEXT_FLASH,
        description="Battle-tested production Flash for fast batch listing generation and inventory audits.",
        context_window=1_048_576,
    ),

    # Gemini Flash-Lite & Low-Latency Models
    "gemini-flash-lite-latest": ModelSpec(
        name="gemini-flash-lite-latest",
        display_name="Gemini Flash-Lite (Latest Canonical)",
        provider="gemini",
        category=ModelCategory.TEXT_LITE,
        description="Ultra-low latency sub-second model. Best for high-volume instant auto-replies.",
        context_window=1_048_576,
    ),
    "gemini-3.5-flash-lite": ModelSpec(
        name="gemini-3.5-flash-lite",
        display_name="Gemini 3.5 Flash-Lite (Low Latency)",
        provider="gemini",
        category=ModelCategory.TEXT_LITE,
        description="Optimized for rapid buyer objection parsing and sub-second chat interactions.",
        context_window=1_048_576,
    ),
    "gemini-3.1-flash-lite": ModelSpec(
        name="gemini-3.1-flash-lite",
        display_name="Gemini 3.1 Flash-Lite (Lightweight)",
        provider="gemini",
        category=ModelCategory.TEXT_LITE,
        description="Efficient lightweight model for keyword extraction, price checks, and simple FAQs.",
        context_window=1_048_576,
    ),

    # Gemini Omni Multimodal Copilot
    "gemini-omni-1.1-flash": ModelSpec(
        name="gemini-omni-1.1-flash",
        display_name="Gemini Omni 1.1 Flash (Audio/Video/Vision Copilot)",
        provider="gemini",
        category=ModelCategory.MULTIMODAL_OMNI,
        description="Native audio/video/vision understanding. Powers Veo 3 scriptwriting and product video analysis.",
        context_window=1_048_576,
    ),

    # Gemini Pro Deep Reasoning
    "gemini-pro-latest": ModelSpec(
        name="gemini-pro-latest",
        display_name="Gemini Pro (Deep Reasoning & Policy)",
        provider="gemini",
        category=ModelCategory.TEXT_PRO,
        description="Comprehensive deep reasoning engine. Used for Facebook Commerce policy audits and strict compliance checks.",
        context_window=2_097_152,
    ),

    # Gemini Voice Synthesis (TTS)
    "gemini-3.8-flash-lite-tts": ModelSpec(
        name="gemini-3.8-flash-lite-tts",
        display_name="Gemini 3.8 Flash-Lite TTS (Ultra-Realistic Speech)",
        provider="gemini",
        category=ModelCategory.AUDIO_TTS,
        description="Production neural text-to-speech engine. Synthesizes human-like voice messages for rental and sales leads.",
        context_window=128_000,
    ),
    "gemini-3.8-flash-tts": ModelSpec(
        name="gemini-3.8-flash-tts",
        display_name="Gemini 3.8 Flash TTS (High-Definition Audio)",
        provider="gemini",
        category=ModelCategory.AUDIO_TTS,
        description="High-fidelity voice synthesis fallback with nuanced inflection and natural pacing.",
        context_window=128_000,
    ),

    # Gemini Audio Transcription (STT)
    "gemini-3.5-transcribe": ModelSpec(
        name="gemini-3.5-transcribe",
        display_name="Gemini 3.5 Transcribe (Multimodal Audio STT)",
        provider="gemini",
        category=ModelCategory.AUDIO_STT,
        description="High accuracy voice note transcription for incoming buyer WhatsApp/Messenger voice notes.",
        context_window=524_288,
    ),

    # Gemini Image Generation
    "gemini-nano-banana-2.1": ModelSpec(
        name="gemini-nano-banana-2.1",
        display_name="Gemini Nano Banana 2.1 (Studio Product Generator)",
        provider="gemini",
        category=ModelCategory.IMAGE_STUDIO,
        description="Fast localized studio product photo enhancement and clean background staging.",
        context_window=64_000,
    ),
    "gemini-3.1-flash-image": ModelSpec(
        name="gemini-3.1-flash-image",
        display_name="Gemini 3.1 Flash Image (Commercial Staging)",
        provider="gemini",
        category=ModelCategory.IMAGE_STUDIO,
        description="Commercial-grade photorealistic image generation for marketplace item mockups.",
        context_window=64_000,
    ),
    "imagen-3.0-generate-002": ModelSpec(
        name="imagen-3.0-generate-002",
        display_name="Imagen 3 Production (Studio Photorealism)",
        provider="gemini",
        category=ModelCategory.IMAGE_STUDIO,
        description="Google's highest fidelity photorealistic studio image generator.",
        context_window=32_000,
        endpoint_suffix=":predict",
    ),

    # OpenAI Fallbacks
    "gpt-4o-mini": ModelSpec(
        name="gpt-4o-mini",
        display_name="GPT-4o Mini (Fast & Affordable)",
        provider="openai",
        category=ModelCategory.TEXT_LITE,
        description="Secondary fallback provider for fast text completion.",
        context_window=128_000,
    ),
    "gpt-4o": ModelSpec(
        name="gpt-4o",
        display_name="GPT-4o (Omni Reasoning)",
        provider="openai",
        category=ModelCategory.TEXT_PRO,
        description="High-capability secondary provider model.",
        context_window=128_000,
    ),
}

# ---------------------------------------------------------------------------
# Deprecation and Alias Mapping (Legacy -> Active Replacement)
# ---------------------------------------------------------------------------

DEPRECATED_MODEL_MAP: dict[str, str] = {
    # Oct 22, 2026 shutdown
    "gemini-omni-flash-preview": "gemini-omni-1.1-flash",
    "gemini-omni-flash": "gemini-omni-1.1-flash",

    # June 1, 2026 shutdown
    "gemini-2.0-flash": "gemini-3.8-flash",
    "gemini-2.0-flash-exp": "gemini-3.8-flash",
    "gemini-2.0-flash-001": "gemini-3.8-flash",
    "gemini-2.0-flash-lite": "gemini-3.5-flash-lite",
    "gemini-2.0-flash-lite-preview-02-05": "gemini-3.5-flash-lite",

    # Pre-2026 deprecated models
    "gemini-1.5-flash": "gemini-flash-latest",
    "gemini-1.5-flash-latest": "gemini-flash-latest",
    "gemini-1.5-pro": "gemini-pro-latest",
    "gemini-1.5-pro-latest": "gemini-pro-latest",

    # Old preview TTS
    "gemini-2.5-flash-preview-tts": "gemini-3.8-flash-lite-tts",
    "gemini-3.1-flash-tts-preview": "gemini-3.8-flash-lite-tts",

    # Internal / preview aliases
    "gemini-3-flash-preview": "gemini-3.8-flash",
}

# ---------------------------------------------------------------------------
# Default Priority Fallback Chains by Task
# ---------------------------------------------------------------------------

TASK_CHAINS: dict[TaskType, list[str]] = {
    TaskType.LISTING_COPY: [
        "gemini-flash-latest",
        "gemini-3.8-flash",
        "gemini-3.6-flash",
        "gemini-3.5-flash-lite",
        "gemini-pro-latest",
    ],
    TaskType.AUTO_REPLY: [
        "gemini-flash-lite-latest",
        "gemini-flash-latest",
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-3.8-flash",
    ],
    TaskType.RENTAL_VOICE_TTS: [
        "gemini-3.8-flash-lite-tts",
        "gemini-3.8-flash-tts",
    ],
    TaskType.BUYER_AUDIO_STT: [
        "gemini-3.5-transcribe",
        "gemini-flash-latest",
        "gemini-3.8-flash",
    ],
    TaskType.VIDEO_PROMPT_AND_SCRIPT: [
        "gemini-omni-1.1-flash",
        "gemini-3.8-flash",
        "gemini-flash-latest",
    ],
    TaskType.IMAGE_GENERATION: [
        "gemini-nano-banana-2.1",
        "gemini-3.1-flash-image",
        "imagen-3.0-generate-002",
    ],
    TaskType.POLICY_COMPLIANCE: [
        "gemini-pro-latest",
        "gemini-3.8-flash",
        "gemini-flash-latest",
    ],
    TaskType.GENERAL_TEXT: [
        "gemini-flash-latest",
        "gemini-3.8-flash",
        "gemini-3.5-flash-lite",
        "gemini-pro-latest",
    ],
}

# Supported human-realistic prebuilt voices for Gemini TTS
AVAILABLE_VOICES: list[str] = ["Puck", "Aoede", "Charon", "Kore", "Fenrir"]
DEFAULT_VOICE: str = "Aoede"  # Warm, professional, inviting for rental & sales calls


# ---------------------------------------------------------------------------
# Model Registry & Circuit Breaker Manager
# ---------------------------------------------------------------------------

class ModelRegistry:
    """Thread-safe registry managing model resolution, rate-limit shielding,
    and automatic failover routing across Google Gemini endpoints."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # model_name -> cooldown expiration timestamp (time.time())
        self._cooldowns: dict[str, float] = {}
        # model_name -> consecutive failures count
        self._failure_counts: dict[str, int] = {}

    def resolve_canonical_model(self, model_name: str | None) -> str:
        """Translates any legacy, preview, or discontinued model string into its
        official October 2026 active production replacement."""
        if not model_name:
            return "gemini-flash-latest"

        clean = str(model_name).strip()
        # Direct deprecation map lookup
        if clean in DEPRECATED_MODEL_MAP:
            mapped = DEPRECATED_MODEL_MAP[clean]
            logger.info("Auto-migrating legacy model '%s' to active canonical '%s'", clean, mapped)
            return mapped

        # If already known canonical
        if clean in CANONICAL_MODELS:
            return clean

        # Case-insensitive or prefix matching
        clean_lower = clean.lower()
        for old, new in DEPRECATED_MODEL_MAP.items():
            if old.lower() == clean_lower:
                return new

        # Fallback to recommended latest
        return clean

    def is_model_available(self, model_name: str) -> bool:
        """Returns True if the model is not currently cooling down due to rate-limiting."""
        with self._lock:
            expiry = self._cooldowns.get(model_name, 0.0)
            return time.time() >= expiry

    def record_rate_limit(self, model_name: str, cooldown_seconds: float = 60.0) -> None:
        """Quarantines a model temporarily upon receiving HTTP 429 / 503."""
        with self._lock:
            self._cooldowns[model_name] = time.time() + cooldown_seconds
            self._failure_counts[model_name] = self._failure_counts.get(model_name, 0) + 1
            logger.warning(
                "Model '%s' hit rate limit/error (cooldown %.0fs, fail count %d)",
                model_name,
                cooldown_seconds,
                self._failure_counts[model_name],
            )

    def record_success(self, model_name: str) -> None:
        """Clears failure counters upon a successful generation."""
        with self._lock:
            self._cooldowns.pop(model_name, None)
            self._failure_counts[model_name] = 0

    def get_candidate_chain(
        self,
        task_type: TaskType = TaskType.GENERAL_TEXT,
        preferred_model: str | None = None,
        respect_circuit_breaker: bool = True,
    ) -> list[str]:
        """Returns a prioritized list of model candidates to attempt, with
        rate-limited models temporarily de-prioritized."""
        resolved_pref = self.resolve_canonical_model(preferred_model) if preferred_model else None
        base_chain = list(TASK_CHAINS.get(task_type, TASK_CHAINS[TaskType.GENERAL_TEXT]))

        candidates: list[str] = []
        if resolved_pref:
            candidates.append(resolved_pref)
        for m in base_chain:
            if m not in candidates:
                candidates.append(m)

        if not respect_circuit_breaker:
            return candidates

        # Partition into available vs cooling-down
        available: list[str] = []
        cooling: list[str] = []
        with self._lock:
            now = time.time()
            for m in candidates:
                if self._cooldowns.get(m, 0.0) < now:
                    available.append(m)
                else:
                    cooling.append(m)

        # If all candidates are cooling down, return all candidates (best-effort)
        return available if available else candidates

    def get_active_model_list(self) -> list[str]:
        """Returns the list of active canonical Gemini models for UI dropdowns."""
        return [
            "gemini-flash-latest",
            "gemini-3.8-flash",
            "gemini-3.6-flash",
            "gemini-flash-lite-latest",
            "gemini-3.5-flash-lite",
            "gemini-3.1-flash-lite",
            "gemini-omni-1.1-flash",
            "gemini-pro-latest",
        ]

    def get_model_spec(self, model_name: str) -> ModelSpec | None:
        """Retrieves metadata specification for a given model name."""
        canonical = self.resolve_canonical_model(model_name)
        return CANONICAL_MODELS.get(canonical)

    def calculate_backoff_delay(self, attempt: int, base_delay: float = 0.5, max_delay: float = 4.0) -> float:
        """Computes exponential backoff with randomized jitter to prevent thundering herd."""
        delay = min(max_delay, base_delay * (2 ** attempt))
        jitter = random.uniform(0.1, 0.3) * delay
        return delay + jitter


# Global singleton instance
_registry_instance: ModelRegistry | None = None
_registry_lock = threading.Lock()


def get_model_registry() -> ModelRegistry:
    """Access the global singleton ModelRegistry."""
    global _registry_instance
    if _registry_instance is None:
        with _registry_lock:
            if _registry_instance is None:
                _registry_instance = ModelRegistry()
    return _registry_instance
