"""Thread-safe background task registry for long-running Playwright IPC handlers."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from http import HTTPStatus
from typing import Any
from uuid import uuid4


class BackgroundTaskManager:
    """Runs long-running IPC tasks asynchronously without blocking HTTP workers."""

    _instance: BackgroundTaskManager | None = None
    _instance_lock = threading.Lock()
    _thread_local = threading.local()
    _MAX_HISTORY = 100

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._tasks: dict[str, dict[str, Any]] = {}
        self._order: list[str] = []

    @classmethod
    def get_instance(cls) -> BackgroundTaskManager:
        with cls._instance_lock:
            if cls._instance is None:
                cls._instance = cls()
            return cls._instance

    def submit(self, name: str, fn: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        task_id = f"task_{uuid4().hex[:12]}"
        initial = {
            "ok": True,
            "pending": True,
            "taskId": task_id,
            "name": name,
            "status": "running",
            "progress": 0.0,
            "stage": "Starting",
            "createdAt": time.time(),
            "finishedAt": None,
            "result": None,
            "error": "",
        }
        with self._lock:
            self._tasks[task_id] = initial
            self._order.append(task_id)
            while len(self._order) > self._MAX_HISTORY:
                oldest = self._order.pop(0)
                if oldest != task_id:
                    self._tasks.pop(oldest, None)

        def _worker() -> None:
            BackgroundTaskManager._thread_local.task_id = task_id
            try:
                res = fn()
                ok_flag = bool(res.get("ok", True)) if isinstance(res, dict) else True
                err_msg = "" if ok_flag else str(
                    (res.get("error") or res.get("message") or "Task failed") if isinstance(res, dict) else "Task failed"
                )
                with self._lock:
                    entry = self._tasks.get(task_id)
                    if entry is not None:
                        entry.update({
                            "ok": ok_flag,
                            "pending": False,
                            "status": "completed" if ok_flag else "failed",
                            "progress": 1.0 if ok_flag else entry.get("progress", 0.0),
                            "stage": "Completed" if ok_flag else "Failed",
                            "finishedAt": time.time(),
                            "result": res,
                            "error": err_msg,
                        })
            except Exception as exc:
                err_text = str(exc) or "Background task raised an unhandled exception."
                with self._lock:
                    entry = self._tasks.get(task_id)
                    if entry is not None:
                        entry.update({
                            "ok": False,
                            "pending": False,
                            "status": "failed",
                            "stage": "Failed",
                            "finishedAt": time.time(),
                            "result": {"ok": False, "error": err_text, "message": err_text},
                            "error": err_text,
                        })
            finally:
                BackgroundTaskManager._thread_local.task_id = None

        threading.Thread(target=_worker, name=f"ipc-task-{name}-{task_id}", daemon=True).start()
        return {
            "ok": True,
            "pending": True,
            "taskId": task_id,
            "name": name,
            "status": "running",
        }

    def update_progress(self, task_id: str, progress: float, stage: str = "") -> None:
        clamped = max(0.0, min(1.0, float(progress)))
        with self._lock:
            entry = self._tasks.get(task_id)
            if entry is not None:
                entry["progress"] = clamped
                if stage:
                    entry["stage"] = stage

    @classmethod
    def report_progress(cls, progress: float, stage: str = "") -> None:
        """Updates the calling background task's progress/stage when running via submit()."""
        task_id = getattr(cls._thread_local, "task_id", None)
        if task_id:
            cls.get_instance().update_progress(str(task_id), progress, stage)

    @classmethod
    def dispatch_optional_async(
        cls,
        name: str,
        body: dict[str, Any],
        fn: Callable[[], dict[str, Any]],
    ) -> tuple[HTTPStatus, dict[str, Any]]:
        """Runs ``fn`` asynchronously when ``async=True``, else returns synchronously."""
        if body.get("async") is True:
            return HTTPStatus.ACCEPTED, cls.get_instance().submit(name, fn)
        return HTTPStatus.OK, fn()

    def get(self, task_id: str) -> dict[str, Any] | None:
        with self._lock:
            entry = self._tasks.get(task_id)
            return dict(entry) if entry is not None else None
