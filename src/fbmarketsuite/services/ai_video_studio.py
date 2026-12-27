"""Manage listing video exports, narration, and saved video records."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import secrets
import shutil
import sys
import tempfile
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from fbmarketsuite.constants import get_user_data_dir
from fbmarketsuite.services.video_compositor import VideoDesign, Word, render_video

logger = logging.getLogger(__name__)


@dataclass
class AIVideoRecord:
    id: str
    title: str
    niche_or_category: str
    prompt: str
    script: str
    voice_id: str
    duration_seconds: int
    video_path: str
    thumbnail_path: str = ""
    status: str = "ready"  # ready, generating, posted, failed
    created_at: float = field(default_factory=time.time)
    marketplace_ready: bool = True
    post_count: int = 0
    design: dict[str, Any] = field(default_factory=dict)
    has_narration: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AIVideoRecord":
        return cls(
            id=str(data.get("id") or f"vid_{int(time.time()*1000)}"),
            title=str(data.get("title") or "Commercial Showcase Video"),
            niche_or_category=str(data.get("niche_or_category") or "General"),
            prompt=str(data.get("prompt") or ""),
            script=str(data.get("script") or ""),
            voice_id=str(data.get("voice_id") or "en-US-JennyNeural"),
            duration_seconds=int(data.get("duration_seconds") or 15),
            video_path=str(data.get("video_path") or ""),
            thumbnail_path=str(data.get("thumbnail_path") or ""),
            status=str(data.get("status") or "ready"),
            created_at=float(data.get("created_at") or time.time()),
            marketplace_ready=bool(data.get("marketplace_ready", True)),
            post_count=int(data.get("post_count") or 0),
            design=data.get("design") or {},
            has_narration=data.get("has_narration") is True,
        )


class AIVideoStudioService:
    """Singleton service managing AI video generation, neural speech narration,
    video composition, and automated Facebook publishing."""

    _instance: AIVideoStudioService | None = None
    _lock = threading.Lock()

    AVAILABLE_VOICES = [
        {"id": "en-US-JennyNeural", "name": "Jenny (English - Energetic / Commercial)", "lang": "en"},
        {"id": "en-US-GuyNeural", "name": "Guy (English - Conversational / Deep)", "lang": "en"},
        {"id": "ur-PK-UzmaNeural", "name": "Uzma (Urdu - Commercial / Professional)", "lang": "ur"},
        {"id": "ur-PK-AsadNeural", "name": "Asad (Urdu - Authority / Clear)", "lang": "ur"},
    ]

    def __init__(self) -> None:
        self._data_dir = get_user_data_dir() / "ai_videos"
        self._data_dir.mkdir(parents=True, exist_ok=True)
        self._index_file = self._data_dir / "index.json"
        self._videos: dict[str, AIVideoRecord] = {}
        self._active_job: dict[str, Any] | None = None
        self._render_lock = threading.Lock()
        self._library_lock = threading.RLock()
        self._load()

    @classmethod
    def get_instance(cls) -> "AIVideoStudioService":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def _load(self) -> None:
        if self._index_file.exists():
            try:
                data = json.loads(self._index_file.read_text(encoding="utf-8"))
                for item in data.get("videos", []):
                    rec = AIVideoRecord.from_dict(item)
                    self._videos[rec.id] = rec
            except Exception as exc:
                logger.warning("Could not read ai_videos index: %s", exc)

    def _save(self) -> None:
        payload = {"videos": [v.to_dict() for v in self._videos.values()]}
        pending = self._index_file.with_suffix(".tmp")
        pending.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        pending.replace(self._index_file)

    def get_active_job(self) -> dict[str, Any] | None:
        return self._active_job.copy() if self._active_job else None

    def list_videos(self) -> list[dict[str, Any]]:
        with self._library_lock:
            sorted_vids = sorted(self._videos.values(), key=lambda v: v.created_at, reverse=True)
            return [v.to_dict() for v in sorted_vids]

    def get_ffmpeg_binary(self) -> str | None:
        """Finds FFmpeg binary either in PATH or in imageio_ffmpeg."""
        found = shutil.which("ffmpeg")
        if found:
            return found
        try:
            import imageio_ffmpeg
            exe = imageio_ffmpeg.get_ffmpeg_exe()
            if exe and os.path.exists(exe):
                return exe
        except Exception:
            pass
        return None

    def generate_ai_script(
        self,
        product_title: str,
        niche: str,
        price: str = "",
        city: str = "",
        language: str = "en",
    ) -> str:
        """Generates a high-converting, punchy 15-30 second promotional script."""
        is_urdu = language.lower() in ("ur", "urdu") or any(
            c in product_title for c in ("\u0600", "\u0627", "\u0644")
        )
        if is_urdu:
            templates = [
                f"شاندار پیشکش! {product_title} اب دستیاب ہے انتہائی مناسب قیمت پر۔ "
                f"{f'صرف {price} میں۔ ' if price else ''}"
                f"{f'{city} میں ' if city else ''}فوری ترسیل اور معیاری گارنٹی کے ساتھ۔ "
                f"ابھی ان باکس کریں یا فوری معلومات کے لیے میسج کریں۔ شکریہ!",
                f"اگر آپ تلاش کر رہے ہیں معیاری {product_title}، تو یہ خاص ڈیل آپ کے لیے ہے! "
                f"محدود اسٹاک دستیاب ہے۔ آج ہی رابطہ کریں اور بہترین رعایت حاصل کریں۔",
            ]
        else:
            templates = [
                f"Looking for the best deal on {product_title}? We have verified, top-quality options available right now! "
                f"{f'Priced at just {price}. ' if price else ''}"
                f"{f'Available locally in {city}. ' if city else ''}"
                f"Fast turnaround and satisfaction guaranteed. Send a message or tap to inquire today!",
                f"Exclusive alert! High demand for {product_title} is here. "
                f"Clean condition, immediate pickup or delivery. "
                f"Drop a DM now before it's gone!",
            ]
        return secrets.choice(templates)

    async def _synthesize_neural_audio(self, text: str, voice_id: str, output_path: str) -> bool:
        """Synthesizes neural speech using edge_tts into an audio file."""
        try:
            import edge_tts
            communicate = edge_tts.Communicate(text, voice_id)
            await communicate.save(output_path)
            return os.path.exists(output_path) and os.path.getsize(output_path) > 100
        except Exception as exc:
            logger.warning("edge_tts synthesis failed (%s), trying fallback", exc)
            return False

    def synthesize_speech_file(self, text: str, voice_id: str, output_path: str) -> bool:
        """Thread-safe synchronous speech generator."""
        clean_text = text.strip()
        if not clean_text:
            return False
        try:
            return asyncio.run(self._synthesize_neural_audio(clean_text, voice_id, output_path))
        except Exception as e:
            logger.error("Speech synthesis failed: %s", e)
            return False

    async def _narration(self, script: str, voice_id: str, output: Path) -> list[Word]:
        import edge_tts

        words = []
        async with asyncio.timeout(18):
            speech = edge_tts.Communicate(script, voice_id, boundary="WordBoundary")
            with output.open("wb") as audio:
                async for chunk in speech.stream():
                    if chunk["type"] == "audio":
                        audio.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        start = chunk["offset"] / 10_000_000
                        words.append((start, start + chunk["duration"] / 10_000_000, chunk["text"]))
        return words

    def create_video_clip(
        self,
        title: str,
        prompt: str,
        script: str,
        voice_id: str = "en-US-JennyNeural",
        duration: int = 15,
        image_paths: list[str] | None = None,
        price: str = "",
        city: str = "",
        niche: str = "Commercial",
        design: VideoDesign | None = None,
    ) -> dict[str, Any]:
        """Export a 1080×1920 MP4 and add it to the local library."""
        if type(duration) is not int or not 1 <= duration <= 60:
            raise ValueError("Video duration must be between 1 and 60 seconds.")
        if voice_id not in {voice["id"] for voice in self.AVAILABLE_VOICES}:
            raise ValueError("Select a supported narration voice.")
        for value, limit in ((title, 160), (prompt, 1000), (script, 1500), (price, 80), (city, 120), (niche, 120)):
            if not isinstance(value, str) or len(value) > limit:
                raise ValueError(f"Video text fields must contain at most {limit} characters.")
        if image_paths is None:
            image_paths = []
        if not isinstance(image_paths, list) or len(image_paths) > 12 or any(
            not isinstance(path, str) or len(path) > 1024 or not Path(path).is_file() for path in image_paths
        ):
            raise ValueError("Choose up to 12 existing local image files.")
        if not script.strip():
            lang = "ur" if voice_id.startswith("ur-") else "en"
            script = self.generate_ai_script(title, niche, price=price, city=city, language=lang)
        design = design or VideoDesign()
        ffmpeg = self.get_ffmpeg_binary()
        if not ffmpeg:
            raise RuntimeError("FFmpeg is required to export video.")

        if not self._render_lock.acquire(blocking=False):
            raise BlockingIOError("A video is already rendering.")
        vid_id = f"vid_{secrets.token_hex(12)}"
        output = self._data_dir / f"{vid_id}.mp4"
        thumbnail = self._data_dir / f"{vid_id}_thumb.jpg"
        from fbmarketsuite.ipc.background_tasks import BackgroundTaskManager

        self._active_job = {"id": vid_id, "stage": "narration"}
        BackgroundTaskManager.report_progress(0.15, "Synthesizing narration")
        try:
            with tempfile.TemporaryDirectory(prefix="omniseller-voice-") as temp:
                voice = Path(temp) / "narration.mp3"
                try:
                    words = asyncio.run(self._narration(script, voice_id, voice))
                except Exception as exc:
                    logger.info("Video narration unavailable: %s", type(exc).__name__)
                    words = []
                    voice.unlink(missing_ok=True)
                narration = voice if voice.is_file() and voice.stat().st_size > 100 else None
                speech_rate = 1.0
                if words and narration:
                    speech_rate = max(1.0, (words[-1][1] + 0.18) / duration)
                    words = [(start / speech_rate, end / speech_rate, word) for start, end, word in words]
                if not words:
                    tokens = script.split()
                    step = duration / max(1, len(tokens))
                    words = [(i * step, (i + 1) * step, token) for i, token in enumerate(tokens)]
                self._active_job = {"id": vid_id, "stage": "rendering"}
                BackgroundTaskManager.report_progress(0.45, "Encoding MP4")
                render_video(ffmpeg, output, thumbnail, title, price, city,
                             image_paths, duration, design, words, narration, speech_rate)
            record = AIVideoRecord(
                id=vid_id, title=title, niche_or_category=niche, prompt=prompt, script=script,
                voice_id=voice_id, duration_seconds=duration, video_path=str(output),
                thumbnail_path=str(thumbnail), design=asdict(design), has_narration=narration is not None,
            )
            with self._library_lock:
                self._videos[vid_id] = record
                try:
                    self._save()
                except OSError:
                    self._videos.pop(vid_id)
                    raise
            return record.to_dict()
        except Exception:
            output.unlink(missing_ok=True)
            thumbnail.unlink(missing_ok=True)
            raise
        finally:
            self._active_job = None
            self._render_lock.release()

    def delete_video(self, video_id: str) -> bool:
        with self._library_lock:
            record = self._videos.pop(video_id, None)
            if record is None:
                return False
            try:
                self._save()
            except OSError:
                self._videos[video_id] = record
                raise
        for candidate in (record.video_path, record.thumbnail_path):
            if not candidate:
                continue
            path = Path(candidate).resolve()
            if path.parent == self._data_dir.resolve():
                path.unlink(missing_ok=True)
        return True

    def attach_to_listing(self, video_id: str, listing_index: int = 0) -> dict[str, Any]:
        """Attaches this generated video path to the active listing workspace."""
        with self._library_lock:
            record = self._videos.get(video_id)
        if record is None:
            return {"ok": False, "message": f"Video '{video_id}' not found"}
        rec = record
        if not rec.video_path or not os.path.exists(rec.video_path):
            return {"ok": False, "message": "Video file does not exist on disk"}

        try:
            from fbmarketsuite.storage.workspace_storage import WorkspaceStorage
            drafts = WorkspaceStorage.load_drafts()
            if not drafts:
                payload = {
                    "title": rec.title,
                    "description": rec.script,
                    "price": "45",
                    "category": rec.niche_or_category or "Miscellaneous",
                    "photos": [rec.video_path],
                    "location": "Dallas, Texas",
                }
                new_draft = WorkspaceStorage.save_draft("item", payload)
                return {"ok": True, "message": f"Created new listing draft with video: {rec.title}", "video_path": rec.video_path, "draft_id": new_draft.get("id")}
            else:
                idx = min(len(drafts) - 1, max(0, listing_index))
                target_draft = drafts[idx]
                payload = target_draft.get("payload", {})
                photos = payload.get("photos", [])
                if isinstance(photos, str):
                    photos = [photos] if photos else []
                if rec.video_path not in photos:
                    photos.insert(0, rec.video_path)
                payload["photos"] = photos
                WorkspaceStorage.save_draft(target_draft.get("listing_type", "item"), payload, target_draft.get("id", ""))
                return {"ok": True, "message": f"Attached video to listing '{payload.get('title', rec.title)}'", "video_path": rec.video_path, "draft_id": target_draft.get("id")}
        except Exception as exc:
            return {"ok": False, "message": f"Error attaching video to workspace: {exc}"}

    def attach_to_group_post(self, video_id: str, group_url: str = "", account_id: str = "") -> dict[str, Any]:
        """Prepares and queues a Facebook Group post featuring this AI video."""
        with self._library_lock:
            record = self._videos.get(video_id)
        if record is None:
            return {"ok": False, "message": f"Video '{video_id}' not found"}
        rec = record
        try:
            from fbmarketsuite.automation.group_poster import GroupPosterService
            post = GroupPosterService.get_instance().record_new_post(
                account_id=account_id or "default_account",
                group_url=group_url or "https://www.facebook.com/groups/localbuysellmarket",
                group_name="Commercial Showcase Group",
                post_text=f"{rec.title}\n\n{rec.script}",
                composer_type="discussion",
            )
            return {"ok": True, "message": "Video queued for group posting", "post": post}
        except Exception as exc:
            return {"ok": False, "message": f"Error queuing group post: {exc}"}
