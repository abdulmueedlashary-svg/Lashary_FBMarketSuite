"""Render listing clips locally with Pillow and FFmpeg."""

from __future__ import annotations

import array
import bisect
import math
import os
import subprocess
import tempfile
import wave
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from fbmarketsuite.services.creative_styles import creative_style
from fbmarketsuite.utils.silent_process import silent_run

FPS = 24
WIDTH, HEIGHT = 1080, 1920
MOTIONS = {"still", "push-in", "pull-back", "pan-left", "pan-right", "float"}
TRANSITIONS = {"cut", "dissolve", "orbit"}
Word = tuple[float, float, str]


@dataclass(frozen=True)
class VideoDesign:
    style: str = "default"
    motion: str = "push-in"
    transition: str = "orbit"
    captions: bool = True
    kinetic_title: bool = True
    lower_third: bool = True
    sound_effects: bool = False
    badge: str = ""

    def __post_init__(self):
        creative_style(self.style)
        if self.motion not in MOTIONS or self.transition not in TRANSITIONS:
            raise ValueError("Unknown camera motion or transition.")
        if len(self.badge) > 24:
            raise ValueError("A motion badge can contain up to 24 characters.")
        if not all(type(flag) is bool for flag in (
            self.captions, self.kinetic_title, self.lower_third, self.sound_effects,
        )):
            raise ValueError("Video effect switches must be booleans.")


@lru_cache(maxsize=64)
def _font(size: int):
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for name in (str(fonts / "segoeuib.ttf"), "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def _label(draw, text: str, xy: tuple[int, int], size: int, color: str, limit: int, anchor: str = "ls"):
    font = _font(size)
    if font.getlength(text) > limit:
        size = max(22, int(size * limit / font.getlength(text)))
        font = _font(size)
        if font.getlength(text) > limit:
            text = text[:max(1, int(len(text) * limit / font.getlength(text)) - 1)] + "…"
    draw.text(xy, text, fill=color, font=font, anchor=anchor)


def _slide(path: str, look) -> Image.Image:
    with Image.open(path) as source:
        if source.width * source.height > 36_000_000:
            raise ValueError("Each source image must contain at most 36 megapixels.")
        image = ImageOps.exif_transpose(source).convert("RGB")
        image.thumbnail((1600, 2300))
    if look.sketch:
        edges = ImageOps.invert(ImageOps.grayscale(image).filter(ImageFilter.FIND_EDGES))
        image = ImageOps.colorize(edges, "#2B221B", look.background)
    else:
        image = ImageEnhance.Color(image).enhance(look.saturation)
        image = ImageEnhance.Contrast(image).enhance(look.contrast)
    return ImageOps.pad(image, (WIDTH, HEIGHT), color=look.background)


def _camera(image: Image.Image, preset: str, progress: float) -> Image.Image:
    eased = (1 - math.cos(math.pi * progress)) / 2
    zoom, x, y = 1.0, 0.5, 0.5
    if preset == "still":
        return image.copy()
    if preset == "push-in":
        zoom += 0.13 * eased
    elif preset == "pull-back":
        zoom += 0.13 * (1 - eased)
    elif preset in {"pan-left", "pan-right"}:
        zoom = 1.16
        x = eased if preset == "pan-right" else 1 - eased
    else:
        zoom = 1.12
        x = 0.5 + 0.5 * math.sin(math.tau * progress)
        y = 0.5 + 0.5 * math.cos(math.tau * progress)
    w, h = WIDTH / zoom, HEIGHT / zoom
    left, top = (WIDTH - w) * x, (HEIGHT - h) * y
    return image.resize((WIDTH, HEIGHT), Image.Resampling.BILINEAR, (left, top, left + w, top + h))


def _orbit(outgoing, incoming, phase: float, background: str):
    """Turn two slides around a shared vertical axis across the edit."""
    result = Image.new("RGB", (WIDTH, HEIGHT), background)
    for image, angle in ((outgoing, phase * math.pi / 2), (incoming, (phase - 1) * math.pi / 2)):
        width = max(2, int(WIDTH * math.cos(angle)))
        height = int(HEIGHT * (0.9 + 0.1 * math.cos(angle)))
        left = (WIDTH - width) // 2 - int(0.54 * WIDTH * math.sin(angle))
        result.paste(image.resize((width, height), Image.Resampling.BILINEAR), (left, (HEIGHT - height) // 2))
    return result


def _write_sound_effects(path: Path, duration: int, cuts: list[float]) -> None:
    rate = 44100
    samples = array.array("h", [0]) * (duration * rate)
    for cut in cuts:
        start = int(cut * rate)
        length = min(len(samples) - start, int(rate * 0.19))
        for tick in range(length):
            t = tick / rate
            envelope = math.sin(math.pi * t / 0.19) ** 2 * math.exp(-12 * t)
            tone = math.sin(math.tau * (620 * t - 1120 * t * t))
            sample_val = samples[start + tick] + int(tone * envelope * 5300)
            samples[start + tick] = max(-32768, min(32767, sample_val))
    with wave.open(str(path), "wb") as file:
        file.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        file.writeframes(samples.tobytes())


def render_video(ffmpeg: str, output: Path, thumbnail: Path, title: str, price: str, city: str,
                 images: list[str], duration: int, design: VideoDesign, words: list[Word],
                 narration: Path | None, speech_rate: float = 1.0) -> None:
    look = creative_style(design.style)
    slides = [_slide(path, look) for path in images] or [Image.new("RGB", (WIDTH, HEIGHT), look.background)]
    clip_length = duration / len(slides)
    cuts = [i * clip_length for i in range(len(slides))]
    word_starts = [word[0] for word in words]
    with tempfile.TemporaryDirectory(prefix="omniseller-render-") as temp:
        temp_dir = Path(temp)
        for index in range(duration * FPS):
            now = index / FPS
            slide = min(int(now / clip_length), len(slides) - 1)
            elapsed = now - cuts[slide]
            image = _camera(slides[slide], design.motion, elapsed / clip_length)
            transition_length = min(0.55, clip_length / 3)
            if slide and elapsed < transition_length and design.transition != "cut":
                phase = elapsed / transition_length
                previous = _camera(slides[slide - 1], design.motion, 1)
                if design.transition == "orbit":
                    image = _orbit(previous, image, phase, look.background)
                else:
                    image = Image.blend(previous, image, phase)
            draw = ImageDraw.Draw(image)
            if design.kinetic_title and now < 2.2:
                x = 70 - int(350 * (1 - min(now / 0.5, 1)) ** 3)
                draw.rounded_rectangle((x - 20, 220, WIDTH - 45, 350), radius=24, fill=look.background)
                _label(draw, title, (x, 306), 72, look.ink, WIDTH - 150)
            if design.lower_third:
                y = HEIGHT - 275 + int(170 * (1 - min(now / 0.6, 1)) ** 3)
                draw.rounded_rectangle((48, y, WIDTH - 48, y + 220), radius=26, fill=look.background)
                draw.rounded_rectangle((64, y + 25, 78, y + 195), radius=6, fill=look.accent)
                _label(draw, title, (108, y + 98), 58, look.ink, WIDTH - 216)
                _label(draw, "  •  ".join(part for part in (price, city) if part), (108, y + 166), 39, look.accent, WIDTH - 216)
            if design.badge:
                badge_y = 85 + int(10 * math.sin(now * math.tau / 2))
                draw.rounded_rectangle((608, badge_y, WIDTH - 48, badge_y + 72), radius=36, fill=look.background)
                _label(draw, design.badge, (820, badge_y + 48), 36, look.accent, 379, "ms")
            word_index = bisect.bisect_right(word_starts, now) - 1
            if design.captions and word_index >= 0:
                start, end, word = words[word_index]
                if now <= end:
                    size = int(65 + 13 * math.sin(math.pi * min(1, (now - start) / 0.18)))
                    draw.rounded_rectangle((70, 1440, WIDTH - 70, 1575), radius=28, fill=look.background)
                    _label(draw, word, (WIDTH // 2, 1527), size, look.ink, WIDTH - 195, "ms")
            if index == min(FPS, duration * FPS - 1):
                image.save(thumbnail, quality=91)
            image.save(temp_dir / f"{index:05d}.jpg", quality=86)

        command = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                   "-framerate", str(FPS), "-i", str(temp_dir / "%05d.jpg")]
        if narration:
            command += ["-i", str(narration)]
        else:
            command += ["-f", "lavfi", "-i", "anullsrc=channel_layout=mono:sample_rate=44100"]
        audio_filters = []
        while speech_rate > 2:
            audio_filters.append("atempo=2")
            speech_rate /= 2
        if speech_rate > 1.001:
            audio_filters.append(f"atempo={speech_rate:.6f}")
        audio_filters.append("apad")
        voice_filter = ",".join(audio_filters)
        if design.sound_effects:
            effects = temp_dir / "effects.wav"
            _write_sound_effects(effects, duration, cuts)
            command += ["-i", str(effects), "-filter_complex",
                        f"[1:a]{voice_filter}[voice];[voice][2:a]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]",
                        "-map", "0:v", "-map", "[a]"]
        else:
            command += ["-map", "0:v", "-map", "1:a", "-af", voice_filter]
        command += ["-t", str(duration), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-preset", "veryfast", "-crf", "22", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", str(output)]
        silent_run(command, check=True, capture_output=True, timeout=240)
