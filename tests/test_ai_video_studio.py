"""Unit tests for AIVideoStudioService (Veo 3 prompt scripts, Neural TTS, and MP4 rendering)."""

import os
from pathlib import Path
from fbmarketsuite.services.ai_video_studio import AIVideoStudioService, AIVideoRecord


def test_ai_video_studio_singleton_and_voices():
    svc = AIVideoStudioService.get_instance()
    assert svc is not None
    voices = svc.AVAILABLE_VOICES
    assert len(voices) >= 4
    voice_ids = [v["id"] for v in voices]
    assert "en-US-JennyNeural" in voice_ids
    assert "ur-PK-AsadNeural" in voice_ids


def test_generate_ai_script_english_and_urdu():
    svc = AIVideoStudioService.get_instance()
    en_script = svc.generate_ai_script(
        product_title="2022 Honda Civic",
        niche="Vehicles",
        price="$21,500",
        city="Dallas, TX",
        language="en",
    )
    assert "2022 Honda Civic" in en_script
    assert len(en_script) > 30

    ur_script = svc.generate_ai_script(
        product_title="ہونڈا سوک",
        niche="گاڑیاں",
        price="25 لاکھ",
        city="لاہور",
        language="ur",
    )
    assert len(ur_script) > 20


def test_create_video_clip_and_management(tmp_path):
    svc = AIVideoStudioService.get_instance()
    ffmpeg = svc.get_ffmpeg_binary()
    assert ffmpeg is not None, "FFmpeg binary must be available via imageio_ffmpeg"

    # Create a fast 1-second video clip
    vid = svc.create_video_clip(
        title="Test Fast Clip",
        prompt="Test prompt",
        script="Test audio narration",
        voice_id="en-US-JennyNeural",
        duration=1,
        price="$100",
        city="Dallas, TX",
    )
    assert vid["id"].startswith("vid_")
    assert vid["status"] == "ready"
    assert os.path.exists(vid["video_path"])
    assert os.path.getsize(vid["video_path"]) > 1000

    # Verify listed in service
    videos = svc.list_videos()
    assert any(v["id"] == vid["id"] for v in videos)

    # Verify deletion
    ok = svc.delete_video(vid["id"])
    assert ok is True
    assert not os.path.exists(vid["video_path"])
