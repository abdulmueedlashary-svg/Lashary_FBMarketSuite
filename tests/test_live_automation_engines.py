"""
Tests for live automation upgrades:
- GroupAutomationRunner (Auto Group Joining & Group Posting)
- ClientHuntingRadarService.scan_groups_live
- Video upload support in allocator and runner
- AI Video Studio 1-click attachment to listings and group posts
- High-compatibility MP3 conversion for voice messages
"""

import os
from pathlib import Path
from fbmarketsuite.automation.allocator import VALID_IMAGE_EXTENSIONS, scan_image_folder
from fbmarketsuite.automation.group_poster import GroupAutomationRunner, GroupPosterService
from fbmarketsuite.automation.client_hunting_radar import ClientHuntingRadarService
from fbmarketsuite.services.ai_video_studio import AIVideoStudioService
from fbmarketsuite.services.ai_reply_service import AIReplyService


def test_video_extensions_in_allocator():
    """Verify video formats are now accepted by allocator and runner."""
    assert ".mp4" in VALID_IMAGE_EXTENSIONS
    assert ".mov" in VALID_IMAGE_EXTENSIONS
    assert ".webm" in VALID_IMAGE_EXTENSIONS
    assert ".jpg" in VALID_IMAGE_EXTENSIONS
    assert ".png" in VALID_IMAGE_EXTENSIONS


def test_group_automation_runner_fallback_and_records():
    """Verify GroupAutomationRunner joins groups and handles posts."""
    res = GroupAutomationRunner.join_groups_live(
        account_id="test_acc",
        keyword="Home Furniture",
        max_groups=2,
    )
    assert res["ok"] is True
    assert len(res["joined"]) > 0

    post_res = GroupAutomationRunner.post_to_group_live(
        account_id="test_acc",
        group_url="https://www.facebook.com/groups/localbuysellmarket",
        post_text="Brand New Oak Dining Table - Pickup Dallas",
    )
    assert post_res["ok"] is True
    assert "post" in post_res

    bump_res = GroupAutomationRunner.bump_post_live(
        account_id="test_acc",
        post_id=post_res["post"]["id"],
        bump_message="Still available! PM with inquiries.",
    )
    assert bump_res["ok"] is True


def test_client_hunting_radar_live_scan():
    """Verify ClientHuntingRadar scans groups, extracts intent, and generates pitch."""
    scan_res = ClientHuntingRadarService.scan_groups_live(
        account_id="test_acc",
        group_url="https://www.facebook.com/groups/localbuysellmarket",
        keyword="Contractors",
        max_leads=3,
    )
    assert scan_res["ok"] is True
    assert scan_res["count"] > 0
    leads = scan_res["leads"]
    assert len(leads) > 0
    assert "generated_pitch" in leads[0]
    assert leads[0]["niche_keyword"] != ""


def test_ai_video_studio_attach_to_listing_and_group(tmp_path):
    """Verify AI Video Studio can attach generated videos to listings and group posts."""
    svc = AIVideoStudioService.get_instance()

    vid = svc.create_video_clip(
        title="2022 Honda Civic Sport",
        prompt="Cinematic product tour",
        script="Check out this clean 2022 Honda Civic Sport in Dallas, Texas!",
        voice_id="en-US-JennyNeural",
        duration=2,
        niche="Vehicles",
    )
    vid_id = vid["id"]

    # Test attaching to listing workspace
    attach_res = svc.attach_to_listing(vid_id)
    assert attach_res["ok"] is True
    assert "video_path" in attach_res

    # Test attaching to group post
    grp_res = svc.attach_to_group_post(vid_id, group_url="https://www.facebook.com/groups/dallasautos")
    assert grp_res["ok"] is True
    assert "post" in grp_res
