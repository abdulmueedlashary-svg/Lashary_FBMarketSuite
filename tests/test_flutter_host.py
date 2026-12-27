"""Read-only Flutter IPC contract tests."""

from __future__ import annotations

import json
import time
import threading
import urllib.error
import urllib.request
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fbmarketsuite.ipc.flutter_host import FlutterApiService, _parent_is_alive, create_server
from fbmarketsuite.ipc.automation_controller import FlutterAutomationController
from fbmarketsuite.automation.runner import AutomationResult, MarketplaceAutomationRunner


def test_snapshot_contains_real_metrics_without_account_secrets():
    account = SimpleNamespace(
        id="account-1", name="Test", group_name="Default Group", profile_dir="profile",
        login_method="cookies", status="Active", last_used="2026-08-15T10:00:00+00:00",
        password="do-not-expose", cookies_json="secret-cookie",
    )
    jobs = [{
        "id": "job-1", "account_id": "account-1", "status": "completed",
        "job_type": "FB Old Account Fast Listings", "message": "Completed",
        "created_at": "2026-08-15T10:00:00+00:00",
        "updated_at": "2026-08-15T10:01:00+00:00",
        "details": {"requested": 2, "published_verified": 2},
    }]
    report = SimpleNamespace(total_bytes=1024, profiles_bytes=0, evidence_bytes=0, logs_bytes=0, temporary_bytes=0, temporary_files=0)
    with patch("fbmarketsuite.ipc.flutter_host.AccountStorage.load_accounts", return_value=[account]), patch(
        "fbmarketsuite.ipc.flutter_host.BrowserProfileService.effective_login_method", return_value="cookies"
    ), patch("fbmarketsuite.ipc.flutter_host.WorkspaceStorage.load_jobs", return_value=jobs), patch(
        "fbmarketsuite.ipc.flutter_host.StorageMaintenance.report", return_value=report
    ), patch(
        "fbmarketsuite.ipc.flutter_host.WorkspaceStorage.get_active_account_restriction",
        return_value=None,
    ):
        snapshot = FlutterApiService.snapshot()
    encoded = json.dumps(snapshot)
    assert snapshot["dashboard"]["metrics"]["publishedTotal"] == 2
    assert snapshot["accounts"][0]["ready"] is True
    assert "do-not-expose" not in encoded
    assert "secret-cookie" not in encoded


def test_attention_uses_latest_terminal_job_per_account():
    jobs = [
        {"id": "new", "account_id": "a", "status": "completed", "details": {"needs_attention": 0}},
        {"id": "old", "account_id": "a", "status": "partial_failed", "details": {"needs_attention": 4}},
        {"id": "b", "account_id": "b", "status": "partial_failed", "details": {"needs_attention": 2}},
    ]
    report = SimpleNamespace(total_bytes=0, profiles_bytes=0, evidence_bytes=0, logs_bytes=0, temporary_bytes=0, temporary_files=0)
    with patch("fbmarketsuite.ipc.flutter_host.AccountStorage.load_accounts", return_value=[]), patch(
        "fbmarketsuite.ipc.flutter_host.WorkspaceStorage.load_jobs", return_value=jobs
    ), patch("fbmarketsuite.ipc.flutter_host.StorageMaintenance.report", return_value=report):
        assert FlutterApiService.dashboard()["metrics"]["needsAttention"] == 2


def test_http_bridge_requires_token_and_serves_snapshot():
    token = "t" * 32
    server = create_server(token)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urllib.request.urlopen(urllib.request.Request(base + "/health", headers={"Authorization": f"Bearer {token}"}), timeout=3) as response:
            assert json.load(response)["readOnly"] is True
        try:
            urllib.request.urlopen(base + "/health", timeout=3)
        except urllib.error.HTTPError as exc:
            assert exc.code == 401
        else:
            raise AssertionError("Unauthenticated IPC request unexpectedly succeeded")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_parent_liveness_check_accepts_current_process_and_rejects_invalid_pid():
    import os

    assert _parent_is_alive(os.getpid()) is True
    assert _parent_is_alive(2_147_483_647) is False


def test_flutter_controller_delegates_to_production_runner_without_manual_waits():
    account = SimpleNamespace(id="a", name="Test", profile_dir="profile", status="Ready")
    group = {
        "mode": "standard",
        "standard": {"tabs": 1, "titles": ["Test listing"], "locations": []},
    }
    controller = FlutterAutomationController()
    with patch("fbmarketsuite.ipc.automation_controller.AccountStorage.load_accounts", return_value=[account]), patch(
        "fbmarketsuite.ipc.automation_controller.AccountStorage.update_account", return_value=True
    ), patch(
        "fbmarketsuite.ipc.automation_controller.BrowserProfileService.effective_login_method", return_value="browser"
    ), patch(
        "fbmarketsuite.ipc.automation_controller.AutomationWorkspaceStorage.list_groups", return_value=["Default"]
    ), patch(
        "fbmarketsuite.ipc.automation_controller.AutomationWorkspaceStorage.get_group", return_value=group
    ), patch(
        "fbmarketsuite.ipc.automation_controller.AutomationWorkspaceStorage.get_assignment", return_value="Default"
    ), patch(
        "fbmarketsuite.ipc.automation_controller.SettingsStorage.load_settings", return_value={}
    ), patch(
        "fbmarketsuite.ipc.automation_controller.WorkspaceStorage.add_job", return_value={"id": "job"}
    ), patch(
        "fbmarketsuite.ipc.automation_controller.WorkspaceStorage.get_active_account_restriction",
        return_value=None,
    ), patch(
        "fbmarketsuite.ipc.automation_controller.WorkspaceStorage.update_job"
    ), patch.object(
        MarketplaceAutomationRunner,
        "run",
        return_value=AutomationResult(
            True,
            "completed",
            "Published successfully.",
            details={"drafts_saved": 1, "published_verified": 1},
        ),
    ) as run:
        state = controller.start({
            "requestId": "flutter-test",
            "accountIds": ["a"],
            "listingGroup": "Default",
            "automationKey": "old_listings",
            "executionMode": "DRAFT_PUBLISH",
            "publishStrategy": "batch",
            "confirmPublish": True,
        })
        assert state["runId"] == "flutter-test"
        deadline = time.monotonic() + 2
        while controller.snapshot()["running"] and time.monotonic() < deadline:
            time.sleep(0.02)
        final = controller.snapshot()
    assert run.call_count == 1
    request = run.call_args.args[0]
    assert request.draft_confirmation_callback({}) == "continue"
    assert request.draft_batch_confirmation_callback({}) == "continue"
    assert final["published"] == 1
    assert final["status"] == "completed"


def test_flutter_controller_rejects_publish_without_explicit_confirmation():
    controller = FlutterAutomationController()
    group = {"mode": "standard", "standard": {"tabs": 1, "titles": ["Test"]}}
    with patch(
        "fbmarketsuite.ipc.automation_controller.AutomationWorkspaceStorage.list_groups", return_value=["Default"]
    ), patch(
        "fbmarketsuite.ipc.automation_controller.AutomationWorkspaceStorage.get_group", return_value=group
    ):
        try:
            controller.start({
                "accountIds": ["a"],
                "listingGroup": "Default",
                "automationKey": "old_listings",
                "executionMode": "DRAFT_PUBLISH",
                "publishStrategy": "batch",
                "confirmPublish": False,
            })
        except ValueError as exc:
            assert "explicit confirmation" in str(exc)
        else:
            raise AssertionError("Publishing started without explicit confirmation")


def test_http_bridge_accepts_authenticated_listing_group_save_command():
    token = "s" * 32
    server = create_server(token)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    body = json.dumps({"name": "Default", "data": {"mode": "standard"}}).encode()
    try:
        with patch("fbmarketsuite.ipc.flutter_host.FlutterApiService.is_authenticated", return_value=True), patch(
            "fbmarketsuite.ipc.flutter_host.FlutterApiService.save_listing_group",
            return_value={"ok": True, "name": "Default", "listingCount": 1},
        ) as save:
            request = urllib.request.Request(
                base + "/v1/listing-groups/save",
                data=body,
                method="POST",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
            )
            with urllib.request.urlopen(request, timeout=3) as response:
                assert response.status == 200
                assert json.load(response)["listingCount"] == 1
            save.assert_called_once()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_flutter_controller_refuses_persisted_create_listing_restriction():
    account = SimpleNamespace(id="a", name="Blocked profile", profile_dir="profile", status="Rate Limited")
    group = {"mode": "standard", "standard": {"tabs": 1, "titles": ["Test"]}}
    controller = FlutterAutomationController()
    with patch("fbmarketsuite.ipc.automation_controller.AccountStorage.load_accounts", return_value=[account]), patch(
        "fbmarketsuite.ipc.automation_controller.AutomationWorkspaceStorage.list_groups", return_value=["Default"]
    ), patch(
        "fbmarketsuite.ipc.automation_controller.AutomationWorkspaceStorage.get_group", return_value=group
    ), patch(
        "fbmarketsuite.ipc.automation_controller.WorkspaceStorage.get_active_account_restriction",
        return_value={"restriction_type": "CREATE_LISTING", "reset_at": "UNKNOWN"},
    ):
        try:
            controller.start({
                "accountIds": ["a"],
                "listingGroup": "Default",
                "automationKey": "old_listings",
                "executionMode": "DRAFT_PUBLISH",
                "publishStrategy": "batch",
                "confirmPublish": True,
            })
        except ValueError as exc:
            assert "saved Facebook listing restriction" in str(exc)
        else:
            raise AssertionError("Restricted account was allowed to start")


def test_flutter_controller_routes_a_vehicle_listing_to_the_production_runner():
    account = SimpleNamespace(id="a", name="Vehicle profile", profile_dir="profile", status="Ready")
    controller = FlutterAutomationController()
    with patch("fbmarketsuite.ipc.automation_controller.AccountStorage.load_accounts", return_value=[account]), patch(
        "fbmarketsuite.ipc.automation_controller.BrowserProfileService.effective_login_method", return_value="browser"
    ), patch("fbmarketsuite.ipc.automation_controller.SettingsStorage.load_settings", return_value={"automation_execution_mode": "DRAFTS"}), patch(
        "fbmarketsuite.ipc.automation_controller.WorkspaceStorage.add_job", return_value={"id": "job"}
    ), patch("fbmarketsuite.ipc.automation_controller.WorkspaceStorage.update_job"), patch.object(
        MarketplaceAutomationRunner, "run", return_value=AutomationResult(True, "completed", "Draft saved.")
    ) as run:
        state = controller.start_tool({
            "action": "vehicle", "accountId": "a", "confirmPublish": False,
            "listing": {"title": "Test vehicle", "price": "100", "year": "2022"},
        })
        assert state["runId"]
        deadline = time.monotonic() + 2
        while controller.snapshot()["running"] and time.monotonic() < deadline:
            time.sleep(0.02)
    request = run.call_args.args[0]
    assert request.definition.target_path == "/marketplace/create/vehicle"
    assert request.data_group["products"][0]["_listing_kind"] == "vehicle"


def test_flutter_account_delete_removes_only_the_selected_profile():
    account = SimpleNamespace(id="remove-me", name="Test Account")
    with patch("fbmarketsuite.ipc.flutter_host.AccountStorage.load_accounts", return_value=[account]), patch(
        "fbmarketsuite.ipc.flutter_host.AccountStorage.delete_account", return_value=True
    ) as remove:
        payload = FlutterApiService.delete_account({"id": "remove-me"})
    assert payload == {"ok": True, "id": "remove-me"}
    remove.assert_called_once_with("remove-me")


def test_flutter_account_delete_rejects_missing_account():
    with patch("fbmarketsuite.ipc.flutter_host.AccountStorage.load_accounts", return_value=[]):
        try:
            FlutterApiService.delete_account({"id": "missing"})
        except Exception as exc:
            assert "no longer exists" in str(exc)
        else:
            raise AssertionError("Deleting non-existent account should fail")


def test_flutter_account_delete_rejects_deleting_running_account():
    account = SimpleNamespace(id="busy-acc", name="Busy Account")
    with patch("fbmarketsuite.ipc.flutter_host.AccountStorage.load_accounts", return_value=[account]), patch(
        "fbmarketsuite.ipc.flutter_host.AUTOMATION_CONTROLLER.snapshot",
        return_value={"running": True, "currentAccount": "Busy Account"},
    ):
        try:
            FlutterApiService.delete_account({"id": "busy-acc"})
        except Exception as exc:
            assert "actively running" in str(exc)
        else:
            raise AssertionError("Deleting running account should fail")


def test_http_bridge_handles_parameterless_empty_post_and_ai_test():
    token = "a" * 32
    server = create_server(token)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with patch("fbmarketsuite.ipc.flutter_host.FlutterApiService.is_authenticated", return_value=True):
            # Parameterless AI test request with Content-Length: 0 / empty data
            with patch("fbmarketsuite.ipc.flutter_host.GeminiService.test_connection", return_value="Gemini connected"):
                request = urllib.request.Request(
                    base + "/v1/ai/test",
                    data=b"",
                    method="POST",
                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                )
                with urllib.request.urlopen(request, timeout=3) as response:
                    assert response.status == 200
                    assert json.load(response)["message"] == "Gemini connected"

            # Parameterless AI test request with empty JSON object {}
            with patch("fbmarketsuite.ipc.flutter_host.GeminiService.test_connection", return_value="Gemini connected"):
                request = urllib.request.Request(
                    base + "/v1/ai/test",
                    data=b"{}",
                    method="POST",
                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                )
                with urllib.request.urlopen(request, timeout=3) as response:
                    assert response.status == 200
                    assert json.load(response)["message"] == "Gemini connected"

            # Parameterless automation pause request with no body
            with patch("fbmarketsuite.ipc.flutter_host.AUTOMATION_CONTROLLER.pause", return_value={"paused": True}):
                request = urllib.request.Request(
                    base + "/v1/automation/pause",
                    data=b"",
                    method="POST",
                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                )
                with urllib.request.urlopen(request, timeout=3) as response:
                    assert response.status == 200
                    assert json.load(response)["paused"] is True
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_http_bridge_rejects_malformed_and_oversized_json():
    token = "b" * 32
    server = create_server(token)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with patch("fbmarketsuite.ipc.flutter_host.FlutterApiService.is_authenticated", return_value=True):
            # Malformed JSON
            request = urllib.request.Request(
                base + "/v1/listing-groups/save",
                data=b"{not-valid-json",
                method="POST",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            )
            try:
                urllib.request.urlopen(request, timeout=3)
            except urllib.error.HTTPError as exc:
                assert exc.code == 400
                assert "not valid JSON" in json.load(exc)["message"]
            else:
                raise AssertionError("Malformed JSON should return HTTP 400")

            # Oversized payload (> 2MB)
            oversized = b"x" * 2_000_001
            request = urllib.request.Request(
                base + "/v1/listing-groups/save",
                data=oversized,
                method="POST",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "Content-Length": str(len(oversized))},
            )
            try:
                urllib.request.urlopen(request, timeout=3)
            except urllib.error.HTTPError as exc:
                assert exc.code == 400
                assert "too large" in json.load(exc)["message"]
            else:
                raise AssertionError("Oversized payload should return HTTP 400")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_unauthenticated_request_to_protected_endpoint_rejected_with_401():
    token = "c" * 32
    server = create_server(token)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with patch("fbmarketsuite.ipc.flutter_host.FlutterApiService.is_authenticated", return_value=False):
            # Attempt to start automation without auth
            request = urllib.request.Request(
                base + "/v1/automation/start",
                data=json.dumps({"group": "Default"}).encode("utf-8"),
                method="POST",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            )
            try:
                urllib.request.urlopen(request, timeout=3)
            except urllib.error.HTTPError as exc:
                assert exc.code == 401
                body = json.load(exc)
                assert "Authentication required" in body["error"]
            else:
                raise AssertionError("Unauthenticated automation start must return HTTP 401")

            # Attempt to activate demo trial without auth
            demo_request = urllib.request.Request(
                base + "/v1/auth/demo-activate",
                data=json.dumps({"hours": 24}).encode("utf-8"),
                method="POST",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            )
            try:
                urllib.request.urlopen(demo_request, timeout=3)
            except urllib.error.HTTPError as exc:
                assert exc.code == 401
                body = json.load(exc)
                assert "Authentication required" in body["error"]
            else:
                raise AssertionError("Unauthenticated demo activation must return HTTP 401")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_flutter_host_auth_sign_in_and_google_routes():
    token = "d" * 32
    server = create_server(token)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        # 1. Test /v1/auth/sign-in with mock user
        mock_user = MagicMock()
        mock_user.uid = "user-123"
        mock_user.email = "test@example.com"
        mock_user.display_name = "Tester"
        mock_user.status = "active"
        mock_user.plan = None
        with patch("fbmarketsuite.auth.auth_service.AuthService.sign_in", return_value=(True, mock_user, "Signed in")):
            request = urllib.request.Request(
                base + "/v1/auth/sign-in",
                data=json.dumps({"email": "test@example.com", "password": "secretpassword"}).encode("utf-8"),
                method="POST",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=3) as response:
                assert response.status == 200
                res = json.load(response)
                assert res["ok"] is True
                assert res["user"]["email"] == "test@example.com"

        # 2. Test /v1/auth/sign-in-google
        with patch("fbmarketsuite.auth.auth_service.AuthService.sign_in_with_google", return_value=(True, mock_user, "Google OK")):
            request = urllib.request.Request(
                base + "/v1/auth/sign-in-google",
                data=b"{}",
                method="POST",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=3) as response:
                assert response.status == 200
                res = json.load(response)
                assert res["ok"] is True
                assert res["user"]["uid"] == "user-123"

        # 3. Test /v1/auth/sign-out
        with patch("fbmarketsuite.auth.auth_service.AuthService.sign_out"):
            request = urllib.request.Request(
                base + "/v1/auth/sign-out",
                data=b"{}",
                method="POST",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=3) as response:
                assert response.status == 200
                assert json.load(response)["ok"] is True
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_automation_controller_idle_active_paused_snapshots():
    controller = FlutterAutomationController()
    idle = controller.snapshot()
    assert idle["running"] is False
    assert idle["paused"] is False
    assert idle["stage"] == "Ready"

    # Simulate active run
    with controller._lock:
        controller._state.update({"running": True, "paused": False, "stage": "Creating drafts"})
    active = controller.snapshot()
    assert active["running"] is True
    assert active["paused"] is False
    assert active["stage"] == "Creating drafts"

    # Simulate paused run
    with controller._lock:
        controller._state.update({"running": True, "paused": True, "stage": "Paused"})
    paused = controller.snapshot()
    assert paused["running"] is True
    assert paused["paused"] is True
    assert paused["stage"] == "Paused"


def test_real_account_persistence_create_delete_cycle():
    from fbmarketsuite.models.marketplace_account import MarketplaceAccount
    from fbmarketsuite.storage.account_storage import AccountStorage

    test_acc_id = "test-real-cycle-99"
    acc = MarketplaceAccount(
        id=test_acc_id,
        name="Test Cycle Account",
        group_name="Default Group",
        profile_dir="temp_dir",
    )

    # 1. Add account to real persistence
    added = AccountStorage.add_account(acc)
    assert added is True

    # 2. Confirm it exists in accounts
    accounts = AccountStorage.load_accounts()
    assert any(str(a.id) == test_acc_id for a in accounts)

    # 3. Delete through FlutterApiService
    result = FlutterApiService.delete_account({"id": test_acc_id})
    assert result == {"ok": True, "id": test_acc_id}

    # 4. Confirm it is gone
    accounts_after = AccountStorage.load_accounts()
    assert not any(str(a.id) == test_acc_id for a in accounts_after)

    # 5. Confirm reloaded state from disk still does not contain it
    accounts_reloaded = AccountStorage.load_accounts()
    assert not any(str(a.id) == test_acc_id for a in accounts_reloaded)


def test_campaign_and_scheduler_persistence_lifecycle():
    from fbmarketsuite.storage.campaign_storage import CampaignStorage
    from fbmarketsuite.storage.scheduler_storage import SchedulerStorage

    # Campaign lifecycle
    cid = "test-camp-1"
    camp = FlutterApiService.save_campaign({
        "id": cid,
        "name": "Summer Sale Campaign",
        "mode": "old_listings",
        "account_ids": ["acc-1", "acc-2"],
        "group_name": "Default",
        "locations": ["New York, NY", "Los Angeles, CA"],
        "enabled": True,
    })["campaign"]
    assert camp["name"] == "Summer Sale Campaign"
    assert len(camp["account_ids"]) == 2

    loaded_camps = CampaignStorage.load_campaigns()
    assert any(str(c.get("id")) == cid for c in loaded_camps)

    # Scheduler lifecycle
    sid = "test-sched-1"
    sched = FlutterApiService.save_schedule({
        "id": sid,
        "name": "Daily Morning Run",
        "campaign_id": cid,
        "schedule_type": "daily",
        "target_time": "08:30",
        "enabled": True,
    })["schedule"]
    assert sched["name"] == "Daily Morning Run"
    assert "T08:30:00" in sched["next_run"]

    loaded_scheds = SchedulerStorage.load_schedules()
    assert any(str(s.get("id")) == sid for s in loaded_scheds)

    # Delete schedule and campaign
    assert FlutterApiService.delete_schedule({"id": sid}) == {"ok": True, "id": sid}
    assert not any(str(s.get("id")) == sid for s in SchedulerStorage.load_schedules())

    assert FlutterApiService.delete_campaign({"id": cid}) == {"ok": True, "id": cid}
    assert not any(str(c.get("id")) == cid for c in CampaignStorage.load_campaigns())


def test_specialized_vehicle_and_property_field_payloads_reach_runner():
    account = SimpleNamespace(id="acc-spec", name="Specialized Account", profile_dir="profile_dir", status="Ready")
    controller = FlutterAutomationController()

    with patch("fbmarketsuite.ipc.automation_controller.AccountStorage.load_accounts", return_value=[account]), patch(
        "fbmarketsuite.ipc.automation_controller.BrowserProfileService.effective_login_method", return_value="browser"
    ), patch("fbmarketsuite.ipc.automation_controller.SettingsStorage.load_settings", return_value={"automation_execution_mode": "DRAFTS"}), patch(
        "fbmarketsuite.ipc.automation_controller.WorkspaceStorage.add_job", return_value={"id": "job"}
    ), patch("fbmarketsuite.ipc.automation_controller.WorkspaceStorage.update_job"), patch.object(
        MarketplaceAutomationRunner, "run", return_value=AutomationResult(True, "completed", "Vehicle draft saved.")
    ) as run_mock:
        # Vehicle listing with all specialized fields
        vehicle_data = {
            "title": "2022 Honda Civic EX",
            "price": "22500",
            "description": "Clean title, 1 owner",
            "locations": ["Dallas, TX"],
            "year": "2022",
            "make": "Honda",
            "model": "Civic",
            "mileage": "32000",
            "body_style": "Sedan",
            "exterior_color": "Blue",
            "transmission": "Automatic",
            "fuel": "Gasoline",
            "title_status": "Clean",
            "vehicle_type": "Car/Truck",
        }
        controller.start_tool({
            "action": "vehicle",
            "accountId": "acc-spec",
            "confirmPublish": False,
            "listing": vehicle_data,
        })
        deadline = time.monotonic() + 2
        while controller.snapshot()["running"] and time.monotonic() < deadline:
            time.sleep(0.02)

        assert run_mock.call_count == 1
        req = run_mock.call_args.args[0]
        payload = req.data_group["products"][0]
        assert payload["title"] == "2022 Honda Civic EX"
        assert payload["year"] == "2022"
        assert payload["make"] == "Honda"
        assert payload["model"] == "Civic"
        assert payload["mileage"] == "32000"
        assert payload["body_style"] == "Sedan"
        assert payload["transmission"] == "Automatic"
        assert payload["fuel"] == "Gasoline"
        assert payload["title_status"] == "Clean"
        assert payload["_listing_kind"] == "vehicle"

    with patch("fbmarketsuite.ipc.automation_controller.AccountStorage.load_accounts", return_value=[account]), patch(
        "fbmarketsuite.ipc.automation_controller.BrowserProfileService.effective_login_method", return_value="browser"
    ), patch("fbmarketsuite.ipc.automation_controller.SettingsStorage.load_settings", return_value={"automation_execution_mode": "DRAFTS"}), patch(
        "fbmarketsuite.ipc.automation_controller.WorkspaceStorage.add_job", return_value={"id": "job"}
    ), patch("fbmarketsuite.ipc.automation_controller.WorkspaceStorage.update_job"), patch.object(
        MarketplaceAutomationRunner, "run", return_value=AutomationResult(True, "completed", "Property draft saved.")
    ) as run_mock_prop:
        # Property listing with all specialized fields
        property_data = {
            "title": "Luxury 2-Bedroom Condo",
            "price": "2400",
            "description": "Modern apartment near downtown",
            "locations": ["Austin, TX"],
            "home_type": "Condo",
            "listing_type": "For Rent",
            "bedrooms": "2",
            "bathrooms": "2",
            "square_feet": "1150",
            "address": "123 Congress Ave",
            "laundry": "In unit",
            "parking": "Garage",
            "air_conditioning": "Central AC",
            "heating": "Forced air",
        }
        controller.start_tool({
            "action": "property",
            "accountId": "acc-spec",
            "confirmPublish": False,
            "listing": property_data,
        })
        deadline = time.monotonic() + 2
        while controller.snapshot()["running"] and time.monotonic() < deadline:
            time.sleep(0.02)

        assert run_mock_prop.call_count == 1
        req_p = run_mock_prop.call_args.args[0]
        p_payload = req_p.data_group["products"][0]
        assert p_payload["title"] == "Luxury 2-Bedroom Condo"
        assert p_payload["listing_type"] == "For Rent"
        assert p_payload["bedrooms"] == "2"
        assert p_payload["bathrooms"] == "2"
        assert p_payload["square_feet"] == "1150"
        assert p_payload["address"] == "123 Congress Ave"
        assert p_payload["_listing_kind"] == "property"


def test_all_10_automation_keys_dispatch_to_runner():
    from fbmarketsuite.ipc.automation_controller import ALLOWED_AUTOMATION_KEYS
    assert len(ALLOWED_AUTOMATION_KEYS) == 16

    from fbmarketsuite.models.marketplace_account import MarketplaceAccount
    account = MarketplaceAccount(id="a1", name="Acc 1", profile_dir="profile_dir", status="Ready")
    group = {"mode": "standard", "standard": {"tabs": 1, "titles": ["Item 1"], "locations": []}}

    for key in ALLOWED_AUTOMATION_KEYS:
        controller = FlutterAutomationController()
        with patch("fbmarketsuite.ipc.automation_controller.AccountStorage.load_accounts", return_value=[account]), patch(
            "fbmarketsuite.ipc.automation_controller.BrowserProfileService.effective_login_method", return_value="browser"
        ), patch(
            "fbmarketsuite.ipc.automation_controller.AutomationWorkspaceStorage.list_groups", return_value=["Default"]
        ), patch(
            "fbmarketsuite.ipc.automation_controller.AutomationWorkspaceStorage.get_group", return_value=group
        ), patch(
            "fbmarketsuite.ipc.automation_controller.AutomationWorkspaceStorage.get_assignment", return_value="Default"
        ), patch(
            "fbmarketsuite.ipc.automation_controller.SettingsStorage.load_settings", return_value={"automation_execution_mode": "DRAFT_PUBLISH"}
        ), patch(
            "fbmarketsuite.ipc.automation_controller.WorkspaceStorage.add_job", return_value={"id": "job"}
        ), patch(
            "fbmarketsuite.ipc.automation_controller.WorkspaceStorage.get_active_account_restriction", return_value=None
        ), patch(
            "fbmarketsuite.ipc.automation_controller.WorkspaceStorage.update_job"
        ), patch.object(
            MarketplaceAutomationRunner,
            "run",
            return_value=AutomationResult(True, "completed", f"{key} completed"),
        ) as mock_runner:
            state = controller.start({
                "accountIds": ["a1"],
                "listingGroup": "Default",
                "automationKey": key,
                "executionMode": "DRAFT_PUBLISH",
                "publishStrategy": "batch",
                "confirmPublish": True,
            })
            deadline = time.monotonic() + 2
            while controller.snapshot()["running"] and time.monotonic() < deadline:
                time.sleep(0.02)
            assert mock_runner.call_count == 1
            assert mock_runner.call_args.args[0].definition.key == key


def test_flutter_diagnostics_and_dry_run_endpoints():
    token = "token-diag-1234567890abcdef123456"
    server = create_server(token, 0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with patch("fbmarketsuite.ipc.flutter_host.FlutterApiService.is_authenticated", return_value=True):
            # Test /v1/diagnostics
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/v1/diagnostics",
                headers={"Authorization": f"Bearer {token}"},
            )
            with urllib.request.urlopen(req, timeout=3) as resp:
                assert resp.status == 200
                diag = json.load(resp)
                assert "checks" in diag
                assert len(diag["checks"]) >= 4
                assert any(c["name"] == "Local Storage & Persistence" for c in diag["checks"])

            # Test /v1/automation/validate
            validate_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/v1/automation/validate",
                data=json.dumps({"accountIds": []}).encode("utf-8"),
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(validate_req, timeout=3) as resp:
                assert resp.status == 200
                val_res = json.load(resp)
                assert val_res["valid"] is False
                assert val_res["errorChecks"] >= 1
    finally:
        from fbmarketsuite.services.scheduler_service import SCHEDULER_SERVICE
        SCHEDULER_SERVICE.stop()
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_scheduler_process_lock_prevents_multi_process_conflicts(tmp_path):
    from fbmarketsuite.storage.scheduler_lock import SchedulerProcessLock
    lock1 = SchedulerProcessLock(lock_dir=tmp_path)
    lock2 = SchedulerProcessLock(lock_dir=tmp_path)

    assert lock1.acquire() is True
    assert lock1.is_locked is True

    # Second instance must fail to acquire while first holds it
    assert lock2.acquire() is False
    assert lock2.is_locked is False

    # First instance releases
    lock1.release()
    assert lock1.is_locked is False

    # Second instance can now acquire
    assert lock2.acquire() is True
    assert lock2.is_locked is True
    lock2.release()


def test_flutter_host_listing_group_delete_and_maintenance_routes(tmp_path):
    token = "test-token-12345678901234567890"
    server = create_server(token, 0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with patch("fbmarketsuite.ipc.flutter_host.FlutterApiService.is_authenticated", return_value=True):
            base = f"http://127.0.0.1:{port}"
            headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

            # 1. Test /v1/listing-groups/delete
            with patch("fbmarketsuite.ipc.flutter_host.AutomationWorkspaceStorage.delete_group", return_value=True):
                req = urllib.request.Request(
                    f"{base}/v1/listing-groups/delete",
                    data=json.dumps({"name": "CustomGroup"}).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=3) as resp:
                    assert resp.status == 200
                    res = json.load(resp)
                    assert res["ok"] is True
                    assert res["name"] == "CustomGroup"

            # 2. Test /v1/maintenance/cleanup
            req = urllib.request.Request(
                f"{base}/v1/maintenance/cleanup",
                data=json.dumps({}).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3) as resp:
                assert resp.status == 200
                res = json.load(resp)
                assert res["ok"] is True
                assert "cleaned" in res

            # 3. Test /v1/maintenance/validate-storage
            req = urllib.request.Request(
                f"{base}/v1/maintenance/validate-storage",
                data=json.dumps({}).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3) as resp:
                assert resp.status == 200
                res = json.load(resp)
                assert res["ok"] is True
                assert "path" in res

            # 4. Test /v1/maintenance/self-heal
            req = urllib.request.Request(
                f"{base}/v1/maintenance/self-heal",
                data=json.dumps({}).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                assert resp.status == 200
                res = json.load(resp)
                assert res["ok"] is True
                assert "checks" in res
                assert len(res["checks"]) >= 4
                assert any(c["name"] == "Orphan Process Purge" for c in res["checks"])
                assert any(c["name"] == "Profile Lock Cleanup" for c in res["checks"])
    finally:
        from fbmarketsuite.services.scheduler_service import SCHEDULER_SERVICE
        SCHEDULER_SERVICE.stop()
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_flutter_host_auto_creates_account_group_if_missing_when_saving_account():
    with patch("fbmarketsuite.ipc.flutter_host.AccountStorage.load_accounts", return_value=[]), patch(
        "fbmarketsuite.ipc.flutter_host.AccountStorage.update_account", return_value=True
    ) as update, patch("fbmarketsuite.ipc.flutter_host.AutomationWorkspaceStorage.create_account_group") as create_group:
        res = FlutterApiService.save_account({
            "name": "New Account",
            "group": "Brand New Group",
            "loginMethod": "auto",
        })
        assert res["ok"] is True
        assert res["id"]
        create_group.assert_called_once_with("Brand New Group")
        saved_account = update.call_args.args[0]
        assert saved_account.name == "New Account"
        assert saved_account.group_name == "Brand New Group"


def test_flutter_host_idempotent_account_group_creation():
    with patch("fbmarketsuite.ipc.flutter_host.AutomationWorkspaceStorage.create_account_group", return_value=True), patch(
        "fbmarketsuite.ipc.flutter_host.AutomationWorkspaceStorage.list_account_groups", return_value=["Default Group", "Group A"]
    ):
        res = FlutterApiService.create_account_group({"name": "Group A"})
        assert res["ok"] is True
        assert "Group A" in res["groups"]


def test_flutter_host_flexible_listing_group_saving():
    with patch("fbmarketsuite.ipc.flutter_host.AutomationWorkspaceStorage.save_group", return_value=True), patch(
        "fbmarketsuite.ipc.flutter_host.AutomationWorkspaceStorage.get_group", return_value={"mode": "standard", "standard": {"titles": ["Item 1"]}}
    ):
        res = FlutterApiService.save_listing_group({"group_name": "FlexGroup"})
        assert res["ok"] is True
        assert res["name"] == "FlexGroup"
        assert res["listingCount"] == 1


def test_warm_up_workflow_execution():
    from unittest.mock import MagicMock
    from fbmarketsuite.automation.registry import AUTOMATION_BY_KEY
    from fbmarketsuite.automation.runner import AutomationRequest, MarketplaceAutomationRunner
    from fbmarketsuite.models.marketplace_account import MarketplaceAccount
    definition = AUTOMATION_BY_KEY["warm_up"]
    account = MarketplaceAccount(id="warmup-acc", name="Warmup Account")
    req = AutomationRequest(definition, account, "Default", {}, {})

    runner = MarketplaceAutomationRunner()
    mock_page = MagicMock()
    mock_btn = MagicMock()
    mock_btn.get_attribute.return_value = "false"
    mock_btn.is_visible.return_value = True
    mock_page.locator.return_value.all.return_value = [mock_btn]

    result = runner._warm_up_workflow(mock_page, req, automatic=True, limit=5)
    assert result.success is True
    assert result.status == "completed"
    assert result.details.get("likes") >= 0
    assert result.actions >= 1


def test_flutter_host_test_tts():
    with patch("fbmarketsuite.ipc.flutter_host.SettingsStorage.load_settings", return_value={"voice_volume": 75}), \
         patch("subprocess.Popen") as mock_popen:
        res = FlutterApiService.test_tts({"voice_volume": 80})
        assert res["ok"] is True
        assert "Spoke test alert" in res["message"]
