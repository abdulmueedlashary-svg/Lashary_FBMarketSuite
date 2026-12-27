"""Small PySide6 worker used to keep network operations off the UI thread."""

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, QRunnable, Signal, Slot


class WorkerSignals(QObject):
    """Signals emitted by a :class:`FunctionWorker`."""

    result = Signal(object)
    error = Signal(object)


class FunctionWorker(QRunnable):
    """Runs one callable on Qt's global thread pool."""

    def __init__(self, operation: Callable[[], Any]):
        super().__init__()
        self.operation = operation
        self.signals = WorkerSignals()

    @Slot()
    def run(self) -> None:
        try:
            result = self.operation()
        except Exception as exc:  # The UI receives a safe, user-facing error later.
            try:
                self.signals.error.emit(exc)
            except RuntimeError:
                # The window may have closed while the bounded request finished.
                pass
        else:
            try:
                self.signals.result.emit(result)
            except RuntimeError:
                # Receiver/source teardown during application shutdown is benign.
                pass


class WorkerReceiver(QObject):
    """Keeps completion callbacks on the receiver's (UI) thread."""

    def __init__(self, on_result: Callable[[Any], None], on_error: Callable[[object], None], parent=None):
        super().__init__(parent)
        self._on_result = on_result
        self._on_error = on_error

    @Slot(object)
    def handle_result(self, result: Any) -> None:
        self._on_result(result)

    @Slot(object)
    def handle_error(self, error: object) -> None:
        self._on_error(error)
