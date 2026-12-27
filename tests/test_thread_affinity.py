"""
Thread-affinity regression tests for the automation worker/GUI boundary.
"""

import os
import sys
import threading
import time
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from PySide6.QtCore import QEventLoop, QObject, QThreadPool, QTimer, Qt, Signal
from PySide6.QtWidgets import QApplication

from fbmarketsuite.ui.async_worker import FunctionWorker, WorkerReceiver


class _StatusBridge(QObject):
    update = Signal(str, str)


class TestFunctionWorkerThreadAffinity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    @classmethod
    def tearDownClass(cls):
        QThreadPool.globalInstance().waitForDone(3000)

    def test_worker_callable_runs_on_non_gui_thread(self):
        main_thread_id = threading.get_ident()
        worker_thread_ids = []
        loop = QEventLoop()

        def slow_task():
            worker_thread_ids.append(threading.get_ident())
            time.sleep(0.05)
            return "done"

        worker = FunctionWorker(slow_task)
        receiver = WorkerReceiver(lambda _: loop.quit(), lambda _: loop.quit())
        worker.signals.result.connect(receiver.handle_result, Qt.QueuedConnection)
        worker.signals.error.connect(receiver.handle_error, Qt.QueuedConnection)
        QTimer.singleShot(2000, loop.quit)
        QThreadPool.globalInstance().start(worker)
        loop.exec()

        self.assertEqual(len(worker_thread_ids), 1)
        self.assertNotEqual(worker_thread_ids[0], main_thread_id,
                            "Worker must NOT run on the GUI thread")

    def test_status_signal_delivered_on_gui_thread(self):
        main_thread_id = threading.get_ident()
        slot_thread_ids = []
        emission_thread_ids = []
        loop = QEventLoop()
        bridge = _StatusBridge()

        def on_update(account_id, message):
            slot_thread_ids.append(threading.get_ident())
            loop.quit()

        bridge.update.connect(on_update, Qt.AutoConnection)

        def worker_task():
            emission_thread_ids.append(threading.get_ident())
            time.sleep(0.05)
            bridge.update.emit("acc-1", "Phase 1: creating draft")
            return "done"

        worker = FunctionWorker(worker_task)
        QTimer.singleShot(3000, loop.quit)
        QThreadPool.globalInstance().start(worker)
        loop.exec()

        self.assertNotEqual(emission_thread_ids[0], main_thread_id,
                            "Signal emitted from non-GUI thread")
        self.assertEqual(slot_thread_ids[0], main_thread_id,
                         "Slot must run on GUI thread")

    def test_gui_event_loop_stays_responsive_during_slow_automation(self):
        main_thread_id = threading.get_ident()
        events = []
        loop = QEventLoop()

        def slow_automation():
            time.sleep(0.5)
            return "automation_complete"

        worker = FunctionWorker(slow_automation)
        receiver = WorkerReceiver(
            lambda result: (events.append(("result", result)), loop.quit()),
            lambda error: (events.append(("error", str(error))), loop.quit()),
        )
        worker.signals.result.connect(receiver.handle_result, Qt.QueuedConnection)
        worker.signals.error.connect(receiver.handle_error, Qt.QueuedConnection)
        QTimer.singleShot(100, lambda: events.append(("ui-tick", threading.get_ident())))
        QTimer.singleShot(5000, loop.quit)
        QThreadPool.globalInstance().start(worker)
        loop.exec()

        ui_ticks = [e for e in events if e[0] == "ui-tick"]
        results = [e for e in events if e[0] == "result"]
        self.assertTrue(ui_ticks, "UI timer must fire while automation runs")
        self.assertTrue(results, "Automation must complete")
        self.assertLess(events.index(ui_ticks[0]), events.index(results[0]),
                        "UI must tick before automation finishes")
        self.assertEqual(ui_ticks[0][1], main_thread_id,
                         "QTimer slot must run on GUI thread")

    def test_no_widget_method_called_on_worker_thread(self):
        main_thread_id = threading.get_ident()
        setText_threads = []
        loop = QEventLoop()
        bridge = _StatusBridge()

        class _TrackedLabel:
            def setText(self, text):
                setText_threads.append(threading.get_ident())

        label = _TrackedLabel()

        def on_update(account_id, message):
            label.setText(message)
            loop.quit()

        bridge.update.connect(on_update, Qt.AutoConnection)

        def worker_task():
            time.sleep(0.05)
            bridge.update.emit("acc-1", "worker status")
            return "done"

        worker = FunctionWorker(worker_task)
        QTimer.singleShot(3000, loop.quit)
        QThreadPool.globalInstance().start(worker)
        loop.exec()

        self.assertEqual(len(setText_threads), 1)
        self.assertEqual(setText_threads[0], main_thread_id,
                         "setText must only run on GUI thread")


if __name__ == "__main__":
    unittest.main()
