"""Tests for AutoResumeService: session start, item recording, crash detection, and recovery planning."""

from fbmarketsuite.services.auto_resume_service import AutoResumeService
from fbmarketsuite.storage.local_storage import LocalStorage


def test_session_lifecycle(tmp_path, monkeypatch):
    # Route LocalStorage to in-memory store
    store = {}
    monkeypatch.setattr(LocalStorage, "load_json", lambda f: dict(store.get(f, {})))
    monkeypatch.setattr(LocalStorage, "save_json", lambda f, data: store.__setitem__(f, dict(data)) or True)

    # Clean active session first
    AutoResumeService.discard_active_session()
    assert AutoResumeService.detect_interrupted_session() is None

    # Start session
    session = AutoResumeService.start_session(
        automation_type="Create Listings",
        execution_mode="DRAFT_PUBLISH",
        data_group_name="TestGroup",
        accounts=[{"id": "acc_1", "name": "Account 1"}, {"id": "acc_2", "name": "Account 2"}],
        total_items=5,
    )
    sid = session["session_id"]
    assert sid is not None

    # Verify detected as interrupted
    interrupted = AutoResumeService.detect_interrupted_session()
    assert interrupted is not None
    assert interrupted["session_id"] == sid

    # Record progress
    AutoResumeService.record_item_success(sid, "acc_1", 0, "Item 1", status="READY_TO_PUBLISH", draft_id="d1")
    AutoResumeService.record_item_success(sid, "acc_1", 1, "Item 2", status="READY_TO_PUBLISH", draft_id="d2")

    work = AutoResumeService.get_remaining_work(AutoResumeService.detect_interrupted_session())
    assert work["completed_total"] == 2
    assert work["remaining_total"] == 8  # (5 * 2 accounts) - 2 completed

    # Complete session
    AutoResumeService.complete_session(sid)
    assert AutoResumeService.detect_interrupted_session() is None
