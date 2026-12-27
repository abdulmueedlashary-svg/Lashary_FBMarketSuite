"""Local and neural voice alerts for OmniSeller automation events."""

from __future__ import annotations

import asyncio
import base64
import ctypes
import os
import queue
import re
import subprocess
from fbmarketsuite.utils.silent_process import silent_run
import tempfile
import threading
import time
from typing import Any

from fbmarketsuite.storage.settings_storage import SettingsStorage


class VoiceAlertService:
    """Thread-safe Speech Synthesizer supporting Microsoft Edge Neural voices (Urdu & English)
    with seamless offline SAPI/System.Speech fallback, rate-limiting, natural text normalization,
    and 6-word listing title truncation."""

    _instance: VoiceAlertService | None = None
    _lock = threading.Lock()

    URDU_VOICE_MALE = "ur-PK-AsadNeural"
    URDU_VOICE_FEMALE = "ur-PK-UzmaNeural"
    ENGLISH_VOICE_FEMALE = "en-US-JennyNeural"
    ENGLISH_VOICE_MALE = "en-US-GuyNeural"

    def __init__(self) -> None:
        self._recent: dict[str, float] = {}
        self._queue: queue.Queue[tuple[str, int, str | None]] = queue.Queue(maxsize=50)
        self._worker_thread = threading.Thread(
            target=self._speech_worker, daemon=True, name="OmniSellerVoiceWorker"
        )
        self._worker_thread.start()

    @classmethod
    def get_instance(cls) -> "VoiceAlertService":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    @property
    def available(self) -> bool:
        """Edge-TTS and Windows native System.Speech / SAPI are available."""
        return True

    @staticmethod
    def _is_urdu_script(text: str) -> bool:
        """Detect if text contains Urdu / Arabic Unicode characters."""
        return bool(re.search(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]", text))

    @staticmethod
    def _truncate_title_to_words(title: str, max_words: int = 6) -> str:
        """Truncate long marketplace listing titles to a clean, spoken 6-word snippet."""
        words = title.strip().split()
        if len(words) <= max_words:
            return title.strip()
        return " ".join(words[:max_words])

    @classmethod
    def _clean_speech_text(cls, text: str) -> str:
        """Cleans and normalizes technical automation text into natural spoken phrasing
        with strict 6-word title truncation for marketplace notifications."""
        if not text:
            return ""
        t = str(text)

        # Truncate marketplace message patterns: "from X on [Long Title]" -> truncate title to 6 words
        match = re.search(r"(from\s+[A-Za-z0-9\s_-]+?\s+on\s+)(.+)$", t, flags=re.IGNORECASE)
        if match:
            prefix = match.group(1)
            raw_title = match.group(2)
            clean_title = cls._truncate_title_to_words(raw_title, 6)
            t = t[:match.start()] + prefix + clean_title

        # Truncate "Listing [Long Title] published"
        match_listing = re.search(r"(Listing\s+)(.+?)(\s+(?:published|created|updated|failed|error))", t, flags=re.IGNORECASE)
        if match_listing:
            t = (
                t[:match_listing.start()]
                + match_listing.group(1)
                + cls._truncate_title_to_words(match_listing.group(2), 6)
                + match_listing.group(3)
                + t[match_listing.end():]
            )

        # Strip URLs, file paths, raw JSON symbols, and markdown
        t = re.sub(r"https?://\S+", "", t)
        t = re.sub(r"[A-Za-z]:\\[^\s,]+", "", t)
        t = re.sub(r"[_{}\[\]\"`*#]", " ", t)
        t = re.sub(r"[•·]", " ", t)

        # Common contractions & expansions
        t = re.sub(r"\bFB\b", "Facebook", t)
        t = re.sub(r"\bTTS\b", "Text to speech", t)
        t = re.sub(r"\bhrs?\b", "hours", t, flags=re.IGNORECASE)
        t = re.sub(r"\bmins?\b", "minutes", t, flags=re.IGNORECASE)
        t = re.sub(r"\bsecs?\b", "seconds", t, flags=re.IGNORECASE)
        t = re.sub(r"\s+", " ", t).strip()

        # Limit to 180 chars for crisp speech
        if len(t) > 180:
            truncated = t[:180].rsplit(" ", 1)[0]
            t = truncated + "." if not truncated.endswith((".", "!", "?")) else truncated
        return t

    def notify(
        self,
        category: str,
        message: str,
        volume: int | None = None,
        voice_override: str | None = None,
    ) -> None:
        """Speaks an alert according to user settings and event category."""
        settings = SettingsStorage.load_settings()
        if not settings.get("voice_alerts", True):
            return

        key = str(category or "info").casefold().strip()
        # Support aliases
        if key in {"passed", "pass", "complete", "finished", "success"}:
            key = "completion"
        elif key in {"failed", "fail", "err"}:
            key = "error"
        elif key in {"warn", "attention", "paused"}:
            key = "warning"

        enabled_key = {
            "error": "voice_errors",
            "warning": "voice_warnings",
            "completion": "voice_completion",
            "info": "voice_alerts",
        }.get(key, "voice_alerts")

        if not settings.get(enabled_key, True):
            return

        clean_text = self._clean_speech_text(message)
        if not clean_text:
            return

        # Deduplicate identical messages within 10 seconds to avoid repeating
        now = time.monotonic()
        dedupe_key = f"{key}:{clean_text.lower()}"
        if now - self._recent.get(dedupe_key, 0.0) < 10.0:
            return
        self._recent[dedupe_key] = now

        vol = volume if volume is not None else int(settings.get("voice_volume", 80) or 80)
        vol = max(10, min(100, vol))

        try:
            self._queue.put_nowait((clean_text, vol, voice_override))
        except queue.Full:
            pass

    def test_voice(self, volume: int | None = None, language: str = "en") -> bool:
        """Tests the speech engine with an immediate test message in English or Urdu."""
        settings = SettingsStorage.load_settings()
        vol = volume if volume is not None else int(settings.get("voice_volume", 80) or 80)
        vol = max(10, min(100, vol))

        if language.lower() in ("ur", "urdu", "pk"):
            msg = f"اومنی سیلر لائیو وائس الرٹس باقاعدگی سے کام کر رہے ہیں، والیوم {vol} فیصد ہے۔"
            voice = self.URDU_VOICE_ASAD if hasattr(self, "URDU_VOICE_ASAD") else self.URDU_VOICE_MALE
        else:
            msg = f"OmniSeller voice alerts are working perfectly at {vol} percent volume."
            voice = self.ENGLISH_VOICE_FEMALE

        try:
            self._queue.put_nowait((msg, vol, voice))
            return True
        except queue.Full:
            return False

    def _resolve_voice(self, text: str, voice_override: str | None) -> str:
        """Determine optimal neural voice based on text language and user settings."""
        if voice_override:
            return voice_override

        settings = SettingsStorage.load_settings()
        lang_pref = str(settings.get("voice_language", "auto")).lower()

        if self._is_urdu_script(text) or lang_pref in ("ur", "urdu", "pk"):
            gender = str(settings.get("voice_gender", "male")).lower()
            return self.URDU_VOICE_FEMALE if gender == "female" else self.URDU_VOICE_MALE

        gender = str(settings.get("voice_gender", "female")).lower()
        return self.ENGLISH_VOICE_MALE if gender == "male" else self.ENGLISH_VOICE_FEMALE

    def _speech_worker(self) -> None:
        """Background worker loop that processes speech alerts sequentially."""
        while True:
            try:
                text, volume, voice_override = self._queue.get()
                if not text:
                    self._queue.task_done()
                    continue

                voice = self._resolve_voice(text, voice_override)
                spoken = self._speak_with_edge_neural(text, volume, voice)
                if not spoken:
                    spoken = self._speak_with_powershell(text, volume)
                if not spoken:
                    self._speak_with_vbs(text, volume)

                self._queue.task_done()
                time.sleep(0.3)
            except Exception:
                time.sleep(0.5)

    def _speak_with_edge_neural(self, text: str, volume: int, voice: str) -> bool:
        """Synthesize and play Microsoft Edge Neural Speech with native Windows MCI playback."""
        temp_mp3 = None
        try:
            import edge_tts

            volume_pct = f"{max(-50, min(50, volume - 100)):+d}%"
            communicate = edge_tts.Communicate(text, voice, volume=volume_pct)

            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                temp_mp3 = f.name

            # Run async edge-tts in a dedicated event loop with timeout
            loop = asyncio.new_event_loop()
            try:
                loop.run_until_complete(asyncio.wait_for(communicate.save(temp_mp3), timeout=6.0))
            finally:
                loop.close()

            if not os.path.exists(temp_mp3) or os.path.getsize(temp_mp3) == 0:
                return False

            # Play MP3 via native Windows MCI (winmm.dll)
            alias = f"omniseller_voice_{int(time.time() * 1000) % 100000}"
            winmm = ctypes.windll.winmm
            winmm.mciSendStringW(f'open "{temp_mp3}" type mpegvideo alias {alias}', None, 0, None)
            winmm.mciSendStringW(f"play {alias} wait", None, 0, None)
            winmm.mciSendStringW(f"close {alias}", None, 0, None)
            return True
        except Exception:
            return False
        finally:
            if temp_mp3 and os.path.exists(temp_mp3):
                try:
                    os.remove(temp_mp3)
                except Exception:
                    pass

    def _speak_with_powershell(self, text: str, volume: int) -> bool:
        """Primary offline speech engine via Windows System.Speech."""
        try:
            clean_text = text.replace("'", " ").replace('"', ' ').replace("`", " ").strip()
            ps_script = f"""
            $ProgressPreference = 'SilentlyContinue'
            try {{
                Add-Type -AssemblyName System.Speech -ErrorAction Stop
                $s = New-Object System.Speech.Synthesis.SpeechSynthesizer
                $s.Volume = {volume}
                $s.Rate = 1
                $s.Speak('{clean_text}')
                $s.Dispose()
            }} catch {{}}
            """
            encoded = base64.b64encode(ps_script.encode("utf-16le")).decode("ascii")
            res = silent_run(
                ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=12,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            return res.returncode == 0
        except Exception:
            return False

    def _speak_with_vbs(self, text: str, volume: int) -> bool:
        """Secondary offline fallback speech engine via Windows SAPI.SpVoice."""
        temp_vbs = None
        try:
            clean_text = text.replace('"', '""').replace("\r", " ").replace("\n", " ").strip()
            vbs_content = f'Set s = CreateObject("SAPI.SpVoice")\ns.Volume = {volume}\ns.Speak "{clean_text}"\n'
            with tempfile.NamedTemporaryFile(suffix=".vbs", delete=False, mode="w", encoding="utf-8") as f:
                f.write(vbs_content)
                temp_vbs = f.name

            res = silent_run(
                ["cscript", "//nologo", temp_vbs],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            return res.returncode == 0
        except Exception:
            return False
        finally:
            if temp_vbs and os.path.exists(temp_vbs):
                try:
                    os.remove(temp_vbs)
                except Exception:
                    pass
