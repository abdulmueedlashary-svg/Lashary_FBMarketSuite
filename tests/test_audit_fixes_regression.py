from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from http import HTTPStatus
from types import SimpleNamespace
from unittest.mock import patch

from fbmarketsuite.automation.account_creator import AccountCreatorSession, OrganicWarmupEngine
from fbmarketsuite.automation.client_hunting_radar import ClientHuntingRadarService
from fbmarketsuite.automation.ghosting_radar import GhostingRadarRunner
from fbmarketsuite.automation.group_poster import GroupAutomationRunner
from fbmarketsuite.ipc.automation_controller import FlutterAutomationController
from fbmarketsuite.ipc.routes.automation import (
    post_tools_duplicate_scan,
    post_tools_image_variations,
    post_tools_proxy_test,
)
from fbmarketsuite.ipc.routes.commercial import (
    post_groups_join,
    post_groups_posts_publish,
    post_hunting_scan,
)
from fbmarketsuite.ipc.routes.creative import (
    post_ai_bulk_improve,
    post_ai_fulfill_all_from_first,
    post_ai_generate_20_variations,
    post_ai_generate_from_scratch,
    post_ai_generate_full_preview,
    post_ai_generate_images,
    post_video_generate,
)
from fbmarketsuite.ipc.routes.system import get_tasks_status, post_telemetry_crash
from fbmarketsuite.ipc.routes.workspace import post_accounts_warmup_organic_live
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.services.telemetry_service import TelemetryService


def test_post_telemetry_crash_forwards_client_stack_trace(tmp_path):
    with patch("fbmarketsuite.services.telemetry_service.get_logs_dir", return_value=tmp_path), patch(
        "fbmarketsuite.services.telemetry_service.SettingsStorage.load_settings",
        return_value={"telemetry_opt_in": False},
    ):
        status, payload = post_telemetry_crash({
            "errorMessage": "Widget overflow error",
            "stackTrace": "#0 MainPage.build (main_page.dart:42)",
            "context": {"platform": "flutter"},
        })
        assert status == HTTPStatus.OK
        assert payload["ok"] is True
        crashes = TelemetryService.get_local_crashes()
        assert len(crashes) == 1
        assert crashes[0]["error_message"] == "Widget overflow error"
        assert "#0 MainPage.build (main_page.dart:42)" in crashes[0]["stack_trace"]


def test_property_validation_accepts_home_type_from_ui():
    controller = FlutterAutomationController()
    account = SimpleNamespace(id="a1", name="Main", profile_dir="p1", status="Active")
    with patch("fbmarketsuite.ipc.automation_controller.AccountStorage.load_accounts", return_value=[account]):
        report = controller.validate({
            "action": "property",
            "accountId": "a1",
            "confirmPublish": False,
            "listing": {
                "title": "Modern 2BR Condo",
                "price": "2200",
                "home_type": "Condo",
                "locations": ["Austin, TX"],
                "images": ["photo.jpg"],
            },
        })
    assert report["valid"] is True
    messages = [item["message"] for item in report["items"]]
    assert "Property type is not specified." not in messages


def test_start_tool_accepts_drafts_execution_mode_override():
    from fbmarketsuite.automation.runner import AutomationResult, MarketplaceAutomationRunner

    controller = FlutterAutomationController()
    account = SimpleNamespace(id="acc-1", name="Main", profile_dir="prof-1", status="Active")
    captured_settings = {}

    def _fake_run(req):
        captured_settings.update(req.settings)
        return AutomationResult(True, "completed", "Draft saved.")

    with patch("fbmarketsuite.ipc.automation_controller.AccountStorage.load_accounts", return_value=[account]), patch(
        "fbmarketsuite.ipc.automation_controller.BrowserProfileService.effective_login_method", return_value="browser"
    ), patch(
        "fbmarketsuite.ipc.automation_controller.SettingsStorage.load_settings",
        return_value={"automation_execution_mode": "DRAFT_PUBLISH"},
    ), patch(
        "fbmarketsuite.ipc.automation_controller.WorkspaceStorage.add_job", return_value={"id": "job-1"}
    ), patch("fbmarketsuite.ipc.automation_controller.WorkspaceStorage.update_job"), patch.object(
        MarketplaceAutomationRunner, "run", side_effect=_fake_run
    ):
        controller.start_tool({
            "action": "vehicle",
            "accountId": "acc-1",
            "executionMode": "DRAFTS",
            "confirmPublish": False,
            "listing": {
                "title": "2022 Honda Civic",
                "price": "22500",
                "locations": ["Dallas, TX"],
            },
        })
        deadline = time.monotonic() + 2
        while controller.snapshot()["running"] and time.monotonic() < deadline:
            time.sleep(0.02)

    assert captured_settings["automation_execution_mode"] == "DRAFTS"


def test_require_live_rejects_missing_browser_or_accounts():
    with patch("fbmarketsuite.storage.account_storage.AccountStorage.load_accounts", return_value=[]):
        assert ClientHuntingRadarService.scan_groups_live(require_live=True)["ok"] is False
        assert GroupAutomationRunner.join_groups_live(require_live=True)["ok"] is False
        assert GroupAutomationRunner.post_to_group_live(
            account_id="a1",
            group_url="https://www.facebook.com/groups/test",
            post_text="Test",
            require_live=True,
        )["ok"] is False
        assert GhostingRadarRunner.audit_listings_live(require_live=True)["ok"] is False

    acc = MarketplaceAccount(id="w1", name="Warmup Acc", group_name="Default", login_method="browser")
    with patch(
        "fbmarketsuite.services.browser_profiles.BrowserProfileService.launch_for_automation",
        return_value=(False, None, "Profile locked"),
    ):
        warm = OrganicWarmupEngine.run_warmup_session(acc, require_live=True)
    assert warm["ok"] is False
    assert "Profile locked" in warm["error"]


def test_hunted_lead_ids_unique_in_tight_loop(tmp_path):
    svc = ClientHuntingRadarService()
    svc._storage_path = tmp_path / "radar.json"
    leads = [
        svc.add_hunted_lead(
            source_type="group_post",
            author_name=f"Buyer {i}",
            author_profile_url="https://facebook.com",
            source_context="Local Group",
            snippet="ISO sofa cash ready",
            niche_keyword="sofa",
        )
        for i in range(5)
    ]
    ids = {lead["id"] for lead in leads}
    assert len(ids) == 5


def test_background_task_routes_return_202_and_track_completion():
    with patch(
        "fbmarketsuite.automation.group_poster.GroupAutomationRunner.join_groups_live",
        return_value={"ok": True, "count": 2, "joined": []},
    ):
        status, payload = post_groups_join({"keyword": "Cars", "max_groups": 2})
    assert status == HTTPStatus.ACCEPTED
    assert payload["pending"] is True
    task_id = payload["taskId"]

    deadline = time.monotonic() + 2.0
    final_task = None
    while time.monotonic() < deadline:
        res = get_tasks_status({"id": [task_id]})
        if res.get("status") != "running":
            final_task = res
            break
        time.sleep(0.02)

    assert final_task is not None
    assert final_task["status"] == "completed"
    assert final_task["result"]["count"] == 2

    with patch(
        "fbmarketsuite.automation.group_poster.GroupAutomationRunner.post_to_group_live",
        return_value={"ok": False, "error": "Not logged in"},
    ):
        pub_status, pub_payload = post_groups_posts_publish({"group_url": "https://facebook.com/groups/g1", "post_text": "Hi"})
    assert pub_status == HTTPStatus.ACCEPTED
    pub_id = pub_payload["taskId"]
    deadline = time.monotonic() + 2.0
    while time.monotonic() < deadline:
        res = get_tasks_status({"id": [pub_id]})
        if res.get("status") != "running":
            assert res["status"] == "failed"
            assert res["result"]["ok"] is False
            break
        time.sleep(0.02)

    with patch(
        "fbmarketsuite.automation.client_hunting_radar.ClientHuntingRadarService.scan_groups_live",
        return_value={"ok": True, "count": 1, "leads": []},
    ):
        hunt_status, hunt_payload = post_hunting_scan({"keyword": "Roofing"})
    assert hunt_status == HTTPStatus.ACCEPTED
    assert "taskId" in hunt_payload

    acc = MarketplaceAccount(id="acc-w1", name="W1", group_name="Default", login_method="browser")
    with patch("fbmarketsuite.storage.account_storage.AccountStorage.load_accounts", return_value=[acc]), patch(
        "fbmarketsuite.automation.account_creator.OrganicWarmupEngine.run_warmup_session",
        return_value={"ok": True, "actions_completed": 3},
    ):
        warm_status, warm_payload = post_accounts_warmup_organic_live({"account_id": "acc-w1", "sync": True})
    assert warm_status == HTTPStatus.OK
    assert warm_payload["ok"] is True


def test_account_creator_bridge_and_missing_c_user_status():
    session = AccountCreatorSession()

    class _FakeInput:
        def fill(self, *_a, **_k):
            pass

        def type(self, *_a, **_k):
            pass

        def select_option(self, *_a, **_k):
            pass

        def click(self, *_a, **_k):
            pass

        def check(self, *_a, **_k):
            pass

        def all(self):
            return []

        def is_visible(self):
            return False

        @property
        def first(self):
            return self

        def count(self):
            return 0

    class _FakePage:
        url = "https://www.facebook.com/"

        def goto(self, *_args, **_kwargs):
            pass

        def wait_for_selector(self, *_args, **_kwargs):
            return _FakeInput()

        def locator(self, *_args, **_kwargs):
            return _FakeInput()

    class _FakeContext:
        def new_page(self):
            return _FakePage()

        def cookies(self):
            return [{"name": "datr", "value": "xyz"}]

        def close(self):
            pass

    class _FakeBrowser:
        def new_context(self, **_kwargs):
            return _FakeContext()

        def close(self):
            pass

    launch_calls = []

    class _FakeChromium:
        def launch(self, **kwargs):
            launch_calls.append(kwargs)
            return _FakeBrowser()

    class _FakePwMgr:
        def start(self):
            return SimpleNamespace(chromium=_FakeChromium())

        def stop(self):
            pass

    fake_sms_client = SimpleNamespace(
        order_number=lambda **_k: (True, "ord-1", "+15550109999", "ok"),
        check_sms=lambda _oid: (True, "123456", "code"),
        finish_order=lambda _oid: None,
    )
    fake_sms_svc = SimpleNamespace(
        get_client=lambda: fake_sms_client,
        test_connection=lambda: {"success": True, "balance": 10.0},
    )

    from fbmarketsuite.storage.account_storage import AccountStorage

    with patch("playwright.sync_api.sync_playwright", return_value=_FakePwMgr()), patch(
        "fbmarketsuite.services.sms_verification_service.SMSVerificationService.get_instance",
        return_value=fake_sms_svc,
    ), patch(
        "fbmarketsuite.utils.proxy_bridge.ProxyBridgeManager.ensure_bridge", return_value=18999
    ) as mock_bridge, patch("time.sleep"):
        session._execute_workflow(
            locale="US",
            gender="female",
            proxy="socks5://user:pass@1.2.3.4:1080",
            headless=True,
            group_name="Auto-Created",
            custom_password=None,
        )

    assert mock_bridge.called
    assert launch_calls and launch_calls[0]["proxy"]["server"] == "http://127.0.0.1:18999"
    assert session._last_result and session._last_result.get("ok"), f"Creation failed: {session._last_result}"
    saved_accounts = [
        a for a in AccountStorage.load_accounts()
        if str(a.id) == str(session._last_result.get("account_id"))
    ]
    assert len(saved_accounts) == 1
    assert saved_accounts[0].status == "Login Required"
    assert session._last_result["ok"] is True
    assert session._last_result["account"]["status"] == "Login Required"
    assert session._last_result["has_cookies"] is False


def test_newly_gated_licensed_feature_routes_enforce_403():
    from fbmarketsuite.ipc.flutter_host import create_server

    token = "s" * 32
    server = create_server(token)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    try:
        with patch(
            "fbmarketsuite.ipc.flutter_host.FlutterApiService.is_authenticated",
            return_value=True,
        ), patch(
            "fbmarketsuite.ipc.flutter_host.FlutterApiService.check_feature_access",
            return_value=(False, "Subscription expired."),
        ):
            for route in (
                "/v1/automation/instant-renew",
                "/v1/sms/check",
                "/v1/video/attach-to-listing",
                "/v1/video/delete",
                "/v1/ai/improve-listing",
                "/v1/ai/generate-comments",
                "/v1/ai/shuffle-images",
                "/v1/groups/posts",
                "/v1/groups/posts/publish",
                "/v1/groups/solve-questions",
                "/v1/ppc/campaigns",
                "/v1/ppc/campaigns/status",
                "/v1/ppc/campaigns/delete",
                "/v1/hunting/leads",
                "/v1/ghosting/audit",
                "/v1/ghosting/remediate",
                "/v1/recovery/register",
                "/v1/recovery/touch-dispatched",
                "/v1/tools/image-variations",
                "/v1/tools/duplicate-scan",
                "/v1/tools/spintax-spin",
                "/v1/tools/fancy-fonts",
                "/v1/tools/score-listing",
                "/v1/tools/autoclicker/start",
                "/v1/tools/autoclicker/toggle",
            ):
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}{route}",
                    data=b"{}",
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/json",
                    },
                    method="POST",
                )
                try:
                    urllib.request.urlopen(req, timeout=3)
                    raise AssertionError(f"Expected 403 for {route}")
                except urllib.error.HTTPError as err:
                    assert err.code == 403
                    body = json.loads(err.read().decode("utf-8"))
                    assert body["code"] == "SUBSCRIPTION_EXPIRED"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def _wait_task_completion(task_id: str, timeout: float = 3.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        res = get_tasks_status({"id": [task_id]})
        if not res.get("pending"):
            return res
        time.sleep(0.02)
    raise AssertionError(f"Task {task_id} did not finish in time")


def test_storage_maintenance_single_pass_report_exact_totals(tmp_path):
    from fbmarketsuite.services.storage_maintenance import StorageMaintenance

    (tmp_path / "profiles" / "acc1").mkdir(parents=True)
    (tmp_path / "automation_evidence").mkdir(parents=True)
    (tmp_path / "logs").mkdir(parents=True)
    (tmp_path / "tmp_dir.tmp").mkdir(parents=True)

    (tmp_path / "profiles" / "acc1" / "cookies.dat").write_bytes(b"a" * 100)
    (tmp_path / "automation_evidence" / "shot.png").write_bytes(b"b" * 250)
    (tmp_path / "logs" / "app.log").write_bytes(b"c" * 75)
    (tmp_path / "tmp123.tmp").write_bytes(b"d" * 40)
    (tmp_path / "tmp_dir.tmp" / "part.bin").write_bytes(b"e" * 60)
    (tmp_path / "lashary.db").write_bytes(b"f" * 500)

    seen_roots: list[str] = []
    orig_size = StorageMaintenance._size

    def _spy_size(path):
        seen_roots.append(path.name)
        return orig_size(path)

    with patch("fbmarketsuite.services.storage_maintenance.get_user_data_dir", return_value=tmp_path), patch.object(
        StorageMaintenance, "_size", side_effect=_spy_size
    ):
        report = StorageMaintenance.report()

    assert report.profiles_bytes == 100
    assert report.evidence_bytes == 250
    assert report.logs_bytes == 75
    assert report.temporary_bytes == 100
    assert report.temporary_files == 2
    assert report.total_bytes == 100 + 250 + 75 + 40 + 60 + 500
    # Verify single-pass walk: root itself is not passed to _size, and each dir is walked once
    assert "" not in seen_roots
    assert seen_roots.count("profiles") == 1
    assert seen_roots.count("automation_evidence") == 1
    assert seen_roots.count("logs") == 1


def test_database_configures_performance_pragmas(tmp_path):
    from fbmarketsuite.storage.database import Database

    db = Database(tmp_path / "perf.db")
    try:
        temp_store = db._conn.execute("PRAGMA temp_store").fetchone()[0]
        cache_size = db._conn.execute("PRAGMA cache_size").fetchone()[0]
        assert temp_store == 2
        assert cache_size == -16000
    finally:
        db._conn.close()


def test_heavy_creative_and_tool_routes_support_optional_async_tasks(tmp_path):
    dummy_img = tmp_path / "src.jpg"
    dummy_img.write_bytes(b"img")

    with patch(
        "fbmarketsuite.services.ai_service.AIService.bulk_batch_improve",
        return_value=[{"title": "Pro"}],
    ), patch(
        "fbmarketsuite.services.ai_service.AIService.generate_listing_images",
        return_value=["img1.png"],
    ), patch(
        "fbmarketsuite.services.ai_service.AIService.generate_20_variations",
        return_value={"ok": True, "variations": [{"title": "V1"}]},
    ), patch(
        "fbmarketsuite.services.ai_service.AIService.generate_listing_from_scratch",
        return_value={"ok": True, "items": [{"title": "S1"}]},
    ), patch(
        "fbmarketsuite.services.ai_service.AIService.generate_full_listing_preview",
        return_value={"ok": True, "title": "Preview"},
    ), patch(
        "fbmarketsuite.services.ai_service.AIService.fulfill_all_from_first",
        return_value=[{"title": "Fulfilled"}],
    ), patch(
        "fbmarketsuite.services.ai_video_studio.AIVideoStudioService.create_video_clip",
        return_value={"id": "vid_1", "title": "Demo"},
    ), patch(
        "fbmarketsuite.services.image_variation_service.ImageVariationService.generate_batch_variations",
        return_value=[tmp_path / "v1.jpg"],
    ), patch(
        "fbmarketsuite.services.image_variation_service.ImageVariationService.scan_for_duplicates",
        return_value={"0": [dummy_img]},
    ), patch(
        "fbmarketsuite.services.proxy_tester_service.ProxyTesterService.test_batch_proxies",
        return_value=[
            SimpleNamespace(
                is_working=True,
                protocol="http",
                host="127.0.0.1",
                port=8080,
                latency_ms=10.0,
                egress_ip="127.0.0.1",
                error="",
            )
        ],
    ):
        # Synchronous mode keeps HTTP 200 contract
        st_sync, res_sync = post_ai_bulk_improve({"items": [{"title": "Raw"}]})
        assert st_sync == HTTPStatus.OK
        assert res_sync["items"] == [{"title": "Pro"}]

        # Opt-in async mode dispatches non-blocking 202 task and completes cleanly
        cases = [
            (post_ai_bulk_improve, {"items": [{"title": "Raw"}], "async": True}, lambda r: r["items"][0]["title"] == "Pro"),
            (post_ai_generate_images, {"title": "Sofa", "async": True}, lambda r: r["images"] == ["img1.png"]),
            (post_ai_generate_20_variations, {"base_item": {"title": "Desk"}, "async": True}, lambda r: r["variations"][0]["title"] == "V1"),
            (post_ai_generate_from_scratch, {"category": "Home", "async": True}, lambda r: r["items"][0]["title"] == "S1"),
            (post_ai_generate_full_preview, {"title": "Desk", "async": True}, lambda r: r["title"] == "Preview"),
            (post_ai_fulfill_all_from_first, {"products": [{"title": "A"}], "async": True}, lambda r: r["products"][0]["title"] == "Fulfilled"),
            (post_video_generate, {"title": "Clip", "async": True}, lambda r: r["video"]["id"] == "vid_1"),
            (post_tools_image_variations, {"source_image": str(dummy_img), "async": True}, lambda r: len(r["variants"]) == 1),
            (post_tools_duplicate_scan, {"folder": str(tmp_path), "async": True}, lambda r: "0" in r["clusters"]),
            (post_tools_proxy_test, {"proxies": ["127.0.0.1:8080"], "async": True}, lambda r: r["results"][0]["is_working"] is True),
        ]
        for handler, body, check in cases:
            st, accepted = handler(body)
            assert st == HTTPStatus.ACCEPTED
            assert accepted["pending"] is True
            done = _wait_task_completion(accepted["taskId"])
            assert done["status"] == "completed"
            assert check(done["result"])


def test_sqlite_adapter_rebinds_loaded_modules():
    import sys
    from types import ModuleType

    from fbmarketsuite.storage import account_storage
    from fbmarketsuite.storage.sqlite_adapter import _AccountStorageProxy, install_adapters

    orig_cls = account_storage.AccountStorage
    sentinel = type("_SentinelLegacyAccountStorage", (), {})
    fake_consumer = ModuleType("fbmarketsuite._test_splitbrain_consumer")
    fake_consumer.AccountStorage = sentinel
    sys.modules[fake_consumer.__name__] = fake_consumer
    account_storage.AccountStorage = sentinel
    try:
        install_adapters()
        assert account_storage.AccountStorage is _AccountStorageProxy
        assert fake_consumer.AccountStorage is _AccountStorageProxy
    finally:
        sys.modules.pop(fake_consumer.__name__, None)
        account_storage.AccountStorage = orig_cls
        install_adapters()


def test_gemini_generate_accepts_task_type_and_structured_output():
    from fbmarketsuite.services.ai_service import AIService

    captured: dict = {}

    class _FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps({
                "candidates": [{"content": {"parts": [{"text": '{"title": "Desk"}'}]}}]
            }).encode("utf-8")

    def _fake_urlopen(req, timeout=0):
        captured["body"] = json.loads(req.data.decode("utf-8"))
        return _FakeResp()

    with patch.object(AIService, "_get_active_config", return_value=("gemini", "AIzaDummyKey12345678901234", "gemini-2.5-flash")), patch(
        "fbmarketsuite.services.ai_service.urlopen", side_effect=_fake_urlopen
    ):
        text, _model, _ms = AIService.generate("Return JSON", task_type="seo", structured_output=True)

    assert '"Desk"' in text
    assert captured["body"]["generationConfig"]["responseMimeType"] == "application/json"


def test_frozen_ffmpeg_fallback_and_pcm_clamping(tmp_path):
    import shutil
    import sys as _sys
    import types

    from fbmarketsuite.services.ai_video_studio import AIVideoStudioService
    from fbmarketsuite.services.video_compositor import _write_sound_effects

    fake_exe = tmp_path / "ffmpeg.exe"
    fake_exe.write_bytes(b"exe")
    fake_imageio = types.ModuleType("imageio_ffmpeg")
    fake_imageio.get_ffmpeg_exe = lambda: str(fake_exe)

    with patch("fbmarketsuite.services.ai_video_studio.get_user_data_dir", return_value=tmp_path):
        studio = AIVideoStudioService()
    with patch.object(shutil, "which", return_value=None), patch.object(_sys, "frozen", True, create=True), patch.dict(
        _sys.modules, {"imageio_ffmpeg": fake_imageio}
    ):
        assert studio.get_ffmpeg_binary() == str(fake_exe)

    # 8 simultaneous cuts would exceed int16 max (8 * 5300 > 32767) without clamping
    wav_path = tmp_path / "clamped.wav"
    _write_sound_effects(wav_path, 1, [0.05] * 8)
    assert wav_path.is_file() and wav_path.stat().st_size > 100


def test_location_cache_and_composite_listing_group_migration(tmp_path):
    import os

    from fbmarketsuite.storage.database import Database

    (tmp_path / "automation_workspace.json").write_text(
        json.dumps({
            "data_groups": {
                "item": {"Default": {"titles": ["Item A"]}},
                "vehicle": {"Default": {"titles": ["Car B"]}},
            },
            "account_groups": ["Default Group"],
            "assignments": {},
        }),
        encoding="utf-8",
    )

    with patch("fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=tmp_path):
        db = Database(tmp_path / "cache_test.db")
        try:
            db.save_cached_facebook_resolution("c_austin", "Austin, Texas", "Austin, TX")
            cached = db.get_cached_facebook_resolution(search_query="austin, texas")
            assert cached is not None
            assert cached["facebook_display_name"] == "Austin, TX"

            db._ensure_migrated(marker_filename="mig_test.flag")
            rows = db.query("SELECT listing_type, name FROM listing_groups ORDER BY listing_type")
            assert [(r["listing_type"], r["name"]) for r in rows] == [("item", "Default"), ("vehicle", "Default")]
        finally:
            db._conn.close()


def test_phase_c_security_guards_and_redaction(tmp_path):
    import pytest

    from fbmarketsuite.ipc.flutter_api import FlutterApiService
    from fbmarketsuite.ipc.routes import GET_ROUTES, POST_ROUTES
    from fbmarketsuite.models.marketplace_account import MarketplaceAccount
    from fbmarketsuite.utils.path_safety import validate_local_path
    from fbmarketsuite.utils.sanitizer import mask_proxy_display, redact_sensitive_text

    # Path traversal & UNC guards
    for bad in ("..\\outside.csv", "\\\\10.0.0.1\\share\\file.csv", r"C:\Windows\System32\drivers\etc\hosts"):
        with pytest.raises(ValueError):
            validate_local_path(bad, label="TestPath")
    ok_csv = validate_local_path(str(tmp_path / "export.csv"), label="CSV", allowed_extensions=(".csv",))
    assert ok_csv is not None and ok_csv.name == "export.csv"

    # Masking & redaction (while preserving colon timestamps)
    assert "[redacted]" in mask_proxy_display("http://u:secretpass@1.2.3.4:8080")
    assert "[redacted]" in mask_proxy_display("1.2.3.4:8080:u:secretpass")
    redacted = redact_sensitive_text("key=AIzaSyDummyToken12345678901234 time=12:34:56:78 host=proxy.example.com:8080:u:secretpass")
    assert "AIzaSyDummyToken12345678901234" not in redacted
    assert "secretpass" not in redacted
    assert "12:34:56:78" in redacted

    # GET_ROUTES must not expose mutating load-demo-pack
    assert "/v1/listing-workspace/load-demo-pack" not in GET_ROUTES
    assert "/v1/listing-workspace/load-demo-pack" in POST_ROUTES

    # Partial edit preserves saved proxy and refuses saving [redacted] back
    saved_acc = MarketplaceAccount(
        id="acc_proxy_keep",
        name="Proxy Owner",
        group_name="Default Group",
        profile_dir="p_keep",
        proxy="socks5://u:realpass@1.2.3.4:1080",
        proxy_enabled=True,
    )
    captured_saved: list[MarketplaceAccount] = []
    with patch("fbmarketsuite.ipc.api.accounts.AccountStorage.load_accounts", return_value=[saved_acc]), patch(
        "fbmarketsuite.ipc.api.accounts.AccountStorage.update_account",
        side_effect=lambda acc: captured_saved.append(acc) or True,
    ), patch("fbmarketsuite.ipc.api.accounts.AutomationWorkspaceStorage.create_account_group"):
        FlutterApiService.save_account({"id": "acc_proxy_keep", "name": "Renamed", "proxy": "socks5://u:[redacted]@1.2.3.4:1080"})
        assert captured_saved[-1].proxy == "socks5://u:realpass@1.2.3.4:1080"
        FlutterApiService.save_account({"id": "acc_proxy_keep", "name": "Renamed Only"})
        assert captured_saved[-1].proxy == "socks5://u:realpass@1.2.3.4:1080"


def test_background_task_progress_tracking():
    from fbmarketsuite.ipc.background_tasks import BackgroundTaskManager

    def _work():
        BackgroundTaskManager.report_progress(0.55, "Encoding MP4")
        return {"ok": True, "done": 1}

    accepted = BackgroundTaskManager.get_instance().submit("progress_test", _work)
    done = _wait_task_completion(accepted["taskId"])
    assert done["status"] == "completed"
    assert done["progress"] == 1.0
    assert done["stage"] == "Completed"
