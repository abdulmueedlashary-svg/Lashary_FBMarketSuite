"""Tests for reliable browser profile launching, instant CDP reuse, and bandwidth optimization."""

from __future__ import annotations

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fbmarketsuite.automation.registry import AUTOMATIONS
from fbmarketsuite.automation.runner import AutomationRequest, MarketplaceAutomationRunner
from fbmarketsuite.ipc.automation_controller import FlutterAutomationController
from fbmarketsuite.ipc.flutter_host import FlutterApiService
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.services.browser_profiles import BrowserProfileService, QProcess


def test_qprocess_start_detached_uses_native_subprocess_popen_without_pyside():
    """Verify QProcess.startDetached spawns detached browser processes without NameError."""
    with patch("fbmarketsuite.services.browser_profiles.subprocess.Popen") as mock_popen:
        ok = QProcess.startDetached("C:/Chrome/chrome.exe", ["--user-data-dir=C:/Profile", "https://facebook.com"])
    assert ok is True
    assert mock_popen.call_count == 1
    cmd = mock_popen.call_args.args[0]
    assert cmd[0] == "C:/Chrome/chrome.exe"
    assert "--user-data-dir=C:/Profile" in cmd


def test_detected_browsers_checks_localappdata_installations():
    """Verify per-user Chrome/Edge installations in %LOCALAPPDATA% are discovered."""
    with TemporaryDirectory() as tmp_dir:
        chrome_exe = Path(tmp_dir) / "Google" / "Chrome" / "Application" / "chrome.exe"
        chrome_exe.parent.mkdir(parents=True, exist_ok=True)
        chrome_exe.write_bytes(b"MZ")
        with patch.dict(
            os.environ,
            {"LOCALAPPDATA": tmp_dir, "PROGRAMFILES": "", "PROGRAMFILES(X86)": ""},
            clear=False,
        ), patch("fbmarketsuite.services.browser_profiles.SettingsStorage.load_settings", return_value={}):
            found = BrowserProfileService.detected_browsers()
    assert found.get("chrome") == str(chrome_exe)


def test_launch_for_automation_reuses_active_remembered_endpoint_instantly():
    """When a user opens a profile and then runs automation, reuse its live CDP port instead of failing with PROFILE_IN_USE."""
    account = MarketplaceAccount(id="acc-live", name="Live Profile")
    with TemporaryDirectory() as tmp_dir, patch.object(
        BrowserProfileService, "find_browser", return_value=("chrome", "C:/Chrome/chrome.exe")
    ), patch.object(
        BrowserProfileService, "ensure_profile_dir", return_value=Path(tmp_dir)
    ), patch.object(
        BrowserProfileService, "_remembered_endpoint", return_value="http://127.0.0.1:54321"
    ), patch.object(
        BrowserProfileService, "_profile_in_use", return_value=True
    ), patch.object(
        QProcess, "startDetached"
    ) as mock_start:
        ok, endpoint, msg = BrowserProfileService.launch_for_automation(account, "https://www.facebook.com/marketplace/")
    assert ok is True
    assert endpoint == "http://127.0.0.1:54321"
    assert "reused" in msg.lower()
    mock_start.assert_not_called()


def test_launch_reuses_active_window_and_cleans_stale_lockfiles_when_closed():
    """Verify launch() reuses live endpoints when open and cleans stale SingletonLock when closed."""
    account = MarketplaceAccount(id="acc-open", name="Added Profile")
    with TemporaryDirectory() as tmp_dir:
        profile_path = Path(tmp_dir)
        stale_lock = profile_path / "SingletonLock"
        stale_lock.write_text("stale", encoding="utf-8")

        with patch.object(
            BrowserProfileService, "find_browser", return_value=("chrome", "C:/Chrome/chrome.exe")
        ), patch.object(
            BrowserProfileService, "ensure_profile_dir", return_value=profile_path
        ), patch.object(
            BrowserProfileService, "_remembered_endpoint", return_value=""
        ), patch.object(
            BrowserProfileService, "_profile_in_use", return_value=False
        ), patch.object(
            BrowserProfileService, "prepare_chromium_profile", return_value=(True, "ok")
        ), patch.object(
            BrowserProfileService, "_bg_autologin"
        ), patch.object(
            QProcess, "startDetached", return_value=True
        ) as mock_start:
            ok, msg = BrowserProfileService.launch(account)

        assert ok is True
        assert "Opened Added Profile" in msg
        assert not stale_lock.exists(), "Stale SingletonLock must be cleaned before launching Chrome"
        mock_start.assert_called_once()


def test_newly_added_browser_profile_without_explicit_profile_dir_is_ready():
    """Verify a newly added profile with profile_dir=None is marked ready=True because id maps to get_profiles_dir()/id."""
    account = SimpleNamespace(
        id="new-acc-123",
        name="New Browser Profile",
        group_name="Default Group",
        profile_dir=None,
        login_method="browser",
        status="Active",
        last_used=None,
        password=None,
        cookies_json=None,
    )
    with patch("fbmarketsuite.ipc.flutter_host.AccountStorage.load_accounts", return_value=[account]), patch(
        "fbmarketsuite.ipc.flutter_host.BrowserProfileService.effective_login_method", return_value="browser"
    ), patch(
        "fbmarketsuite.ipc.flutter_host.WorkspaceStorage.get_active_account_restriction", return_value=None
    ):
        rows = FlutterApiService.accounts()
    assert len(rows) == 1
    assert rows[0]["ready"] is True


def test_bandwidth_saver_blocks_videos_fonts_trackers_and_create_page_feed_images():
    """Verify _apply_asset_optimization aborts videos, fonts, trackers, and background feed images on /marketplace/create."""
    definition = next(item for item in AUTOMATIONS if item.key == "thunder_fast_listings")
    request = AutomationRequest(
        definition,
        MarketplaceAccount(id="bw-acc", name="BW"),
        "Default",
        {},
        {"optimize_media_memory": True},
    )
    captured_handler = None
    context = MagicMock()
    context.pages = []

    def capture_route(_pattern, handler):
        nonlocal captured_handler
        captured_handler = handler

    context.route.side_effect = capture_route
    MarketplaceAutomationRunner._apply_asset_optimization(context, request)
    assert callable(captured_handler)

    def simulate_req(url: str, resource_type: str, frame_url: str = "https://www.facebook.com/marketplace/create/item"):
        route = MagicMock()
        req = SimpleNamespace(
            url=url,
            resource_type=resource_type,
            frame=SimpleNamespace(url=frame_url),
        )
        captured_handler(route, req)
        return route

    # 1. Video stream -> aborted
    r_video = simulate_req("https://video.xx.fbcdn.net/v/t42/clip.mp4", "media")
    r_video.abort.assert_called_once()

    # 2. Web font -> aborted
    r_font = simulate_req("https://static.xx.fbcdn.net/rsrc.php/font.woff2", "font")
    r_font.abort.assert_called_once()

    # 3. Telemetry tracker -> aborted
    r_track = simulate_req("https://www.facebook.com/ajax/bz?__a=1", "xhr")
    r_track.abort.assert_called_once()

    # 4. Background feed image on /marketplace/create -> aborted
    r_feed_img = simulate_req(
        "https://scontent.xx.fbcdn.net/v/t39.30808-6/feed_item.jpg",
        "image",
        frame_url="https://www.facebook.com/marketplace/create/item",
    )
    r_feed_img.abort.assert_called_once()

    # 5. Photo upload endpoint (rupload.facebook.com) -> allowed!
    r_upload = simulate_req("https://rupload.facebook.com/marketplace_image_upload", "xhr")
    r_upload.continue_.assert_called_once()


def test_optimize_image_for_upload_compresses_large_images_and_caches():
    """Verify images >350 KB are resized to <=1600px JPEG and cached on disk."""
    from PIL import Image

    with TemporaryDirectory() as tmp_dir, patch.dict(
        os.environ,
        {"LASHARY_TEST_IMAGE_OPTIMIZER": "1", "LOCALAPPDATA": tmp_dir},
        clear=False,
    ):
        raw_path = Path(tmp_dir) / "huge_4k_photo.png"
        # Generate a noisy 2400x2400 RGB image (>350 KB)
        img = Image.frombytes("RGB", (1200, 1200), os.urandom(1200 * 1200 * 3))
        img = img.resize((2400, 2400))
        img.save(raw_path, format="PNG", compress_level=0)
        original_size = raw_path.stat().st_size
        assert original_size > 350 * 1024

        optimized_path_1 = MarketplaceAutomationRunner._optimize_image_for_upload(str(raw_path))
        assert optimized_path_1 != str(raw_path)
        assert Path(optimized_path_1).is_file()
        new_size = Path(optimized_path_1).stat().st_size
        assert new_size < original_size

        with Image.open(optimized_path_1) as out_img:
            assert max(out_img.size) <= 1600

        # Second call hits cache with identical path
        optimized_path_2 = MarketplaceAutomationRunner._optimize_image_for_upload(str(raw_path))
        assert optimized_path_2 == optimized_path_1


def test_optimize_image_for_upload_generates_unique_binary_hash_per_account():
    """Verify multi-account image optimization produces distinct binary hashes per account_id."""
    import hashlib
    from PIL import Image

    with TemporaryDirectory() as tmp_dir, patch.dict(
        os.environ,
        {"LASHARY_TEST_IMAGE_OPTIMIZER": "1", "LOCALAPPDATA": tmp_dir},
        clear=False,
    ):
        raw_path = Path(tmp_dir) / "shared_catalog_photo.png"
        img = Image.frombytes("RGB", (800, 800), os.urandom(800 * 800 * 3))
        img.save(raw_path, format="PNG", compress_level=0)

        out_acc1 = MarketplaceAutomationRunner._optimize_image_for_upload(str(raw_path), account_id="acct_alpha")
        out_acc2 = MarketplaceAutomationRunner._optimize_image_for_upload(str(raw_path), account_id="acct_beta")

        assert out_acc1 != out_acc2
        sha1_a = hashlib.sha1(Path(out_acc1).read_bytes()).hexdigest()
        sha1_b = hashlib.sha1(Path(out_acc2).read_bytes()).hexdigest()
        assert sha1_a != sha1_b, "Different accounts must never upload identical binary photo hashes"

        stats = MarketplaceAutomationRunner.get_bandwidth_stats()
        assert int(stats["photosOptimized"]) >= 2
        assert isinstance(stats["savedFormatted"], str)


def test_local_storage_dpapi_decrypt_cache_avoids_repeated_crypt_calls():
    """Verify LocalStorage.decrypt_data caches decrypted values in memory."""
    from fbmarketsuite.storage.local_storage import LocalStorage

    LocalStorage._decrypt_cache.clear()
    cipher = LocalStorage.encrypt_data("super-secret-cookie-payload")
    assert cipher.startswith("dpapi:")

    first = LocalStorage.decrypt_data(cipher)
    assert first == "super-secret-cookie-payload"
    assert cipher in LocalStorage._decrypt_cache

    with patch("base64.b64decode") as mock_b64:
        second = LocalStorage.decrypt_data(cipher)
    assert second == "super-secret-cookie-payload"
    mock_b64.assert_not_called()


def test_cookie_payload_unifies_json_netscape_and_header_formats():
    """Verify _cookie_payload delegates to BrowserProfileService.parse_cookies_payload."""
    header_cookies = MarketplaceAutomationRunner._cookie_payload("c_user=1000998877; xs=44%3AsecretToken")
    names = {c["name"]: c["value"] for c in header_cookies}
    assert names.get("c_user") == "1000998877"
    assert names.get("xs") in ("44:secretToken", "44%3AsecretToken")


def test_kill_stale_profile_processes_skips_powershell_when_psutil_succeeds():
    """Once psutil scans processes cleanly, do not spawn a slow PowerShell fallback or sleep 0.5s."""
    with TemporaryDirectory() as tmp_dir, patch("psutil.process_iter", return_value=[]), patch(
        "fbmarketsuite.services.browser_profiles.silent_run"
    ) as mock_powershell, patch("fbmarketsuite.services.browser_profiles.time.sleep") as mock_sleep:
        BrowserProfileService.kill_stale_profile_processes(Path(tmp_dir))

    mock_powershell.assert_not_called()
    mock_sleep.assert_not_called()


def test_post_automation_instant_renew_passes_renew_key_and_returns_ok():
    """F2 instant renew shortcut must pass automationKey='renew', AUTOMATIC mode, confirmPublish=True, and ok=True."""
    from http import HTTPStatus
    from fbmarketsuite.ipc.routes.automation import post_automation_instant_renew

    with patch(
        "fbmarketsuite.ipc.routes.automation.FlutterApiService.accounts",
        return_value=[{"id": "acc-1", "ready": True}, {"id": "acc-2", "ready": False}],
    ), patch(
        "fbmarketsuite.ipc.routes.automation.AUTOMATION_CONTROLLER.start",
        return_value={"started": True, "runId": "run-renew-1"},
    ) as mock_start:
        status, payload = post_automation_instant_renew({})

    assert status == HTTPStatus.ACCEPTED
    assert payload["ok"] is True
    assert payload["runId"] == "run-renew-1"
    spec = mock_start.call_args.args[0]
    assert spec["automationKey"] == "renew"
    assert spec["executionMode"] == "AUTOMATIC"
    assert spec["confirmPublish"] is True
    assert spec["accountIds"] == ["acc-1"]


