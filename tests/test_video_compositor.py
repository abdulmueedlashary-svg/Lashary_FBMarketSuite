"""Exercise real video composition and encoding without the speech network."""

from pathlib import Path

from PIL import Image

from fbmarketsuite.services.ai_video_studio import AIVideoStudioService
from fbmarketsuite.services.creative_styles import CREATIVE_STYLES
from fbmarketsuite.services.video_compositor import VideoDesign
from fbmarketsuite.utils.silent_process import silent_run


def test_native_video_passes_real_ffmpeg_render(tmp_path, monkeypatch):
    monkeypatch.setattr("fbmarketsuite.services.ai_video_studio.get_user_data_dir", lambda: tmp_path)
    studio = AIVideoStudioService()

    async def offline(*_):
        return []

    monkeypatch.setattr(studio, "_narration", offline)
    images = []
    for index, color in enumerate(("#865132", "#24698A")):
        path = tmp_path / f"image-{index}.png"
        Image.new("RGB", (420, 270), color).save(path)
        images.append(str(path))

    assert len(CREATIVE_STYLES) == 8
    design = VideoDesign(
        style="cyberpunk", motion="pan-right", transition="orbit",
        captions=True, kinetic_title=True, lower_third=True, sound_effects=True, badge="In stock",
    )
    video = studio.create_video_clip(
        title="Desk lamp", prompt="", script="Desk lamp in stock today",
        price="$50", city="Lahore", duration=2, image_paths=images, design=design,
    )
    assert Path(video["thumbnail_path"]).is_file()
    assert video["design"]["style"] == "cyberpunk"
    assert video["has_narration"] is False
    inspected = silent_run(
        [studio.get_ffmpeg_binary(), "-hide_banner", "-i", video["video_path"], "-f", "null", "-"],
        check=True, capture_output=True, text=True, timeout=30,
    )
    assert "1080x1920" in inspected.stderr
    assert "Duration: 00:00:02.00" in inspected.stderr
    assert "Audio: aac" in inspected.stderr
