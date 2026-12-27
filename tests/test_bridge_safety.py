from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from datetime import datetime, timedelta, timezone

from fbmarketsuite.bridge.app_bridge import AppBridge
from fbmarketsuite.licensing.account_status import AccountStatus
from fbmarketsuite.models.plan import SubscriptionPlan
from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.utils.sanitizer import redact_sensitive_text
from fbmarketsuite.utils.error_handler import RedactingFormatter
import logging


def test_streamlined_listing_page_excludes_destructive_automations():
    bridge = AppBridge()
    names = bridge.automationTypes
    assert "Delete All Listings" not in names
    assert "Delete All Drafts" not in names
    assert "FB Old Account Fast Listings" in names


def test_ui_error_classifier_maps_known_blocking_events():
    cases = {
        "Facebook reached its new-listing limit while saving drafts.": "FACEBOOK_LISTING_LIMIT",
        "Login required before continuing.": "LOGIN_REQUIRED",
        "ERR_PROXY_CONNECTION_FAILED": "PROXY_FAILURE",
        "Location could not be selected": "LOCATION_FAILURE",
        "Publishing failed": "PUBLISH_FAILURE",
    }
    for message, expected in cases.items():
        code, friendly = AppBridge._classify_problem(message)
        assert code == expected
        assert friendly


def test_activation_countdown_uses_real_profile_expiry_only():
    bridge = AppBridge()
    bridge.set_user_profile(UserProfile("uid", "user@example.com", "User", status=AccountStatus.ACTIVE))
    assert bridge.activationCountdown == ""
    expiry = (datetime.now(timezone.utc) + timedelta(days=2, hours=3)).isoformat()
    bridge.set_user_profile(UserProfile(
        "uid", "user@example.com", "User", status=AccountStatus.ACTIVE,
        plan=SubscriptionPlan("pro", "Pro", "monthly", expires_at=expiry),
        expires_at=expiry,
    ))
    assert bridge.activationCountdown.startswith("2d 02h") or bridge.activationCountdown.startswith("2d 03h")
    assert bridge.planName == "Pro"
    assert bridge.userEmail == "user@example.com"


def test_attention_uses_latest_terminal_job_per_account():
    bridge = AppBridge()
    old_error = {"id": "old", "account_id": "a", "status": "error", "message": "Publishing failed", "details": {"needs_attention": 4}}
    newer_success = {"id": "new", "account_id": "a", "status": "completed", "message": "Completed", "details": {"needs_attention": 0}}
    current_error = {"id": "other", "account_id": "b", "status": "partial_failed", "message": "Location could not be selected", "details": {"needs_attention": 2}}
    with patch("fbmarketsuite.bridge.app_bridge.WorkspaceStorage.load_jobs", return_value=[newer_success, old_error, current_error]):
        assert bridge.attentionTotal == 2
        assert bridge.currentIssue == "Listing location could not be set"


def test_recent_activity_is_real_and_bounded():
    bridge = AppBridge()
    jobs = [{"id": str(index), "job_type": f"Job {index}", "status": "completed", "message": "Completed", "created_at": "2026-08-12T09:00:00+00:00", "details": {}} for index in range(7)]
    with patch("fbmarketsuite.bridge.app_bridge.WorkspaceStorage.load_jobs", return_value=jobs):
        rows = bridge.recentActivity
    assert len(rows) == 4
    assert rows[0]["title"] == "Job 0"


def test_sensitive_diagnostic_text_is_redacted():
    text = redact_sensitive_text(
        "password=hunter2; c_user=12345; xs=session-value Authorization: abc123 "
        "proxy=https://user:proxy-pass@example.com:20000 cookies=fr=value; xs=value "
        "session=abcdef proxyuser:proxypass@host"
    )
    assert "hunter2" not in text
    assert "12345" not in text
    assert "session-value" not in text
    assert "abc123" not in text
    assert "proxy-pass" not in text
    assert "fr=value" not in text
    assert "abcdef" not in text
    assert "proxypass" not in text
    assert text.count("[redacted]") >= 6


def test_qml_workspace_contains_log_viewer():
    path = Path("src/fbmarketsuite/qml/pages/Logs.qml")
    assert path.is_file()
    assert "appBridge.logEntries" in path.read_text(encoding="utf-8")


def test_log_view_is_bounded_and_redacts_release_facing_entries():
    with TemporaryDirectory() as temporary:
        logs = Path(temporary)
        lines = [f"2026-08-12 10:00:00 INFO test: row {index}" for index in range(900)]
        lines.append(
            "2026-08-12 10:00:01 ERROR test: password=abc123 token=secret123 "
            "Authorization: Bearer abc Cookie: sessionid=abc session=abcdef "
            "proxyuser:proxypass@host"
        )
        (logs / "application.log").write_text("\n".join(lines), encoding="utf-8")
        with patch("fbmarketsuite.bridge.app_bridge.get_logs_dir", return_value=logs):
            entries = AppBridge().logEntries
    assert len(entries) == 800
    rendered = "\n".join(entry["message"] for entry in entries)
    for secret in ("abc123", "secret123", "Bearer abc", "sessionid=abc", "abcdef", "proxypass"):
        assert secret not in rendered
    assert "[redacted]" in rendered


def test_logging_formatter_redacts_before_text_reaches_disk():
    record = logging.LogRecord(
        "test", logging.ERROR, __file__, 1,
        "password=abc token=xyz session=abcdef proxyuser:proxypass@host", (), None,
    )
    rendered = RedactingFormatter("%(levelname)s %(message)s").format(record)
    for secret in ("abc", "xyz", "abcdef", "proxypass"):
        assert secret not in rendered
    assert rendered.count("[redacted]") >= 4
