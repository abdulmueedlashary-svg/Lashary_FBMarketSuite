"""Tests for AntiDetectService: stealth scripts, typing delays, Bezier curves, speed profiles."""

from fbmarketsuite.services.anti_detect_service import AntiDetectService


def test_speed_profiles_config():
    for mode in ("super_fast", "fast", "normal", "slow"):
        cfg = AntiDetectService.get_speed_config(mode)
        assert "action_delay_range" in cfg
        assert "key_delay_range" in cfg
        assert cfg["action_delay_range"][0] < cfg["action_delay_range"][1]


def test_calculate_typing_delays():
    text = "Brand New Item, Great Price!"
    delays = AntiDetectService.calculate_typing_delays(text, "normal")
    assert len(delays) == len(text)
    assert all(d > 0 for d in delays)

    # Fast mode should have lower average delay than slow mode
    fast_delays = AntiDetectService.calculate_typing_delays(text, "fast")
    slow_delays = AntiDetectService.calculate_typing_delays(text, "slow")
    assert sum(fast_delays) < sum(slow_delays)


def test_bezier_curve_generation():
    start = (100.0, 100.0)
    end = (400.0, 500.0)
    points = AntiDetectService.generate_bezier_curve(start, end, steps=20)
    assert len(points) == 21
    assert points[0] == (100, 100)
    assert points[-1] == (400, 500)


def test_stealth_init_script_contains_vital_protections():
    script = AntiDetectService.stealth_init_script()
    assert "webdriver" in script
    assert "chrome.app" in script
    assert "UNMASKED_VENDOR_WEBGL" in script
    assert "HTMLCanvasElement.prototype.toDataURL" in script


def test_mobile_devices_presets():
    s23 = AntiDetectService.MOBILE_DEVICES["samsung_galaxy_s23"]
    assert "SM-S918B" in s23["user_agent"]
    assert s23["viewport"]["width"] == 412
    assert s23["is_mobile"] is True
    assert s23["has_touch"] is True
