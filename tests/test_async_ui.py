import os
import sys
import time
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from PySide6.QtCore import QEventLoop, QThreadPool, QTimer
from PySide6.QtWidgets import QApplication, QWidget

from fbmarketsuite.ui.shell.app_router import AppRouter


class AsyncHarness(QWidget):
    _run_network_task = AppRouter._run_network_task

    def __init__(self):
        super().__init__()
        self._job_counter = 0
        self._active_jobs = {}
        self._workers = {}
        self._job_timers = {}


class TestAsyncUi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    @classmethod
    def tearDownClass(cls):
        QThreadPool.globalInstance().waitForDone(2000)

    def test_slow_network_operation_does_not_block_ui_event_loop(self):
        harness = AsyncHarness()
        events = []
        loop = QEventLoop()

        harness._run_network_task(
            "slow",
            lambda: (time.sleep(0.15), "complete")[1],
            lambda result: (events.append(result), loop.quit()),
            lambda error: (events.append(error), loop.quit()),
            lambda: (events.append("timeout"), loop.quit()),
            timeout_ms=1000,
        )
        QTimer.singleShot(20, lambda: events.append("ui-tick"))
        QTimer.singleShot(1500, loop.quit)
        loop.exec()

        self.assertEqual(events, ["ui-tick", "complete"])

    def test_ui_timeout_callback_runs_before_late_worker_result(self):
        harness = AsyncHarness()
        events = []
        loop = QEventLoop()

        harness._run_network_task(
            "timeout",
            lambda: (time.sleep(0.15), "late-result")[1],
            events.append,
            events.append,
            lambda: (events.append("timeout"), loop.quit()),
            timeout_ms=25,
        )
        QTimer.singleShot(500, loop.quit)
        loop.exec()

        self.assertEqual(events, ["timeout"])
        QThreadPool.globalInstance().waitForDone(1000)
        self.app.processEvents()  # Delivers and safely discards the late result.
        self.assertEqual(events, ["timeout"])


if __name__ == "__main__":
    unittest.main()
