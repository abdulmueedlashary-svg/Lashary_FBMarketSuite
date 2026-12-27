"""Tests for FingerprintProfile and AntiDetectService dynamic rotation."""

from fbmarketsuite.services.anti_detect_service import AntiDetectService, FingerprintProfile
from fbmarketsuite.services.browser_profiles import BrowserProfileService


def test_fingerprint_profile_model():
    fp = AntiDetectService.generate_fingerprint(seed="test_account_1")
    d = fp.to_dict()
    assert isinstance(d, dict)
    assert d["profile_id"] == fp.profile_id
    assert d["gpu_vendor"] == fp.gpu_vendor

    restored = FingerprintProfile.from_dict(d)
    assert restored.profile_id == fp.profile_id
    assert restored.gpu_renderer == fp.gpu_renderer
    assert restored.canvas_noise_seed == fp.canvas_noise_seed


def test_fingerprint_generation_randomness():
    fp1 = AntiDetectService.generate_fingerprint()
    fp2 = AntiDetectService.generate_fingerprint()

    assert fp1.profile_id != fp2.profile_id
    # At least one of canvas seed, audio seed, or hardware concurrency should differ
    assert (
        fp1.canvas_noise_seed != fp2.canvas_noise_seed
        or fp1.audio_noise_seed != fp2.audio_noise_seed
        or fp1.gpu_renderer != fp2.gpu_renderer
    )


def test_account_fingerprint_consistency():
    fp_a = AntiDetectService.get_account_fingerprint("seller_profile_42", rotate=False)
    fp_b = AntiDetectService.get_account_fingerprint("seller_profile_42", rotate=False)

    assert fp_a.profile_id == fp_b.profile_id
    assert fp_a.gpu_renderer == fp_b.gpu_renderer
    assert fp_a.canvas_noise_seed == fp_b.canvas_noise_seed
    assert fp_a.audio_noise_seed == fp_b.audio_noise_seed
    assert fp_a.hardware_concurrency == fp_b.hardware_concurrency


def test_account_fingerprint_rotation():
    fp_init = AntiDetectService.get_account_fingerprint("seller_rotate_99", rotate=False)
    fp_rotated = AntiDetectService.get_account_fingerprint("seller_rotate_99", rotate=True)

    assert fp_init.profile_id != fp_rotated.profile_id


def test_mobile_fingerprint_generation():
    fp_mobile = AntiDetectService.generate_fingerprint(seed="mobile_test", is_mobile=True)

    assert fp_mobile.is_mobile is True
    assert fp_mobile.screen_width == 412
    assert fp_mobile.screen_height == 915
    assert fp_mobile.platform == "Linux armv81"
    assert any(g in fp_mobile.gpu_renderer for g in ("Adreno", "Mali", "Apple"))


def test_stealth_script_dynamic_injection():
    fp = AntiDetectService.generate_fingerprint(seed="script_test")
    script = AntiDetectService.stealth_init_script(fp)

    assert fp.gpu_vendor in script
    assert fp.gpu_renderer in script
    assert str(fp.canvas_noise_seed) in script
    assert str(fp.audio_noise_seed) in script
    assert f"{fp.hardware_concurrency}" in script
    assert f"{fp.device_memory}" in script
    assert "RTCPeerConnection" in script
    assert "navigator.webdriver" in script


def test_webrtc_protection_in_stealth_script():
    fp = AntiDetectService.generate_fingerprint(seed="webrtc_test")
    fp.webrtc_protect = True
    script = AntiDetectService.stealth_init_script(fp)
    assert "a=candidate" in script


def test_browser_profile_quiet_args_contain_automation_and_webrtc_flags():
    args = BrowserProfileService._quiet_chromium_args()
    assert "--disable-blink-features=AutomationControlled" in args
    assert "--enforce-webrtc-ip-permission-check" in args
    assert "--force-webrtc-ip-handling-policy=default_public_interface_only" in args
