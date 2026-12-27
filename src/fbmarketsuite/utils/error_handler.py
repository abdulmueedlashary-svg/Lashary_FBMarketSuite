"""Central crash logging with a short, user-friendly recovery message."""

import logging
import sys
import hashlib
from logging.handlers import RotatingFileHandler

try:
    from PySide6.QtWidgets import QApplication, QMessageBox
except ImportError:
    class QApplication:  # type: ignore[no-redef]
        @staticmethod
        def instance():
            return None

    class QMessageBox:  # type: ignore[no-redef]
        @staticmethod
        def critical(*args, **kwargs):
            pass

from fbmarketsuite.constants import APP_NAME, get_logs_dir
from fbmarketsuite.utils.sanitizer import redact_sensitive_text


class RedactingFormatter(logging.Formatter):
    """Compatibility formatter that removes secrets from rendered log text."""

    def format(self, record: logging.LogRecord) -> str:
        return redact_sensitive_text(super().format(record))


def install_error_handler() -> None:
    log_path = get_logs_dir() / "application.log"
    handler = RotatingFileHandler(log_path, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(RedactingFormatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    if not any(isinstance(item, RotatingFileHandler) for item in root.handlers):
        root.addHandler(handler)

    def handle(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        logging.getLogger("fbmarketsuite").critical(
            "Unhandled application error", exc_info=(exc_type, exc_value, exc_traceback)
        )
        if QApplication.instance() is not None:
            error_id = hashlib.sha256(
                f"{exc_type.__name__}:{exc_value}".encode("utf-8", errors="replace")
            ).hexdigest()[:8].upper()
            QMessageBox.critical(
                None,
                f"{APP_NAME} — Screen error",
                "This screen stopped working, but your saved work is safe.\n\n"
                "Close this message and try the screen again. If it happens again, open "
                f"Contact & Support and share error ID {error_id}.",
            )

    sys.excepthook = handle
