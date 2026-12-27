"""Read-only QML route/theme/resize/shortcut probe for final release QA."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QObject, Qt, qInstallMessageHandler
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from fbmarketsuite.ui.shell.qml_shell import QmlMainShell


SIZES = ((1040, 680), (1280, 720), (1280, 820), (1366, 768), (1440, 900), (1920, 1080))
SETTLE_MS = 280


def sampled_colors(image) -> int:
    colors = set()
    for x in range(0, image.width(), max(1, image.width() // 22)):
        for y in range(0, image.height(), max(1, image.height() // 16)):
            colors.add(image.pixelColor(x, y).rgba())
    return len(colors)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "scratch" / "phase3_qml")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    warnings: list[str] = []
    old_handler = qInstallMessageHandler(
        lambda kind, context, message: warnings.append(str(message)) if kind in (Qt.WarningMsg, Qt.CriticalMsg, Qt.FatalMsg) else None
    )
    failures: list[str] = []
    captures: list[dict] = []
    try:
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as temporary, patch(
            "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temporary)
        ):
            shell = QmlMainShell()
            shell.show()
            app.processEvents()
            root = shell.quick.rootObject()
            if root is None:
                return 1
            for theme in ("DARK", "LIGHT"):
                shell.bridge._settings["theme"] = theme
                shell.bridge.settingsChanged.emit()
                QTest.qWait(SETTLE_MS); app.processEvents()
                for width, height in SIZES:
                    shell.resize(width, height)
                    QTest.qWait(SETTLE_MS); app.processEvents()
                    for page in range(9):
                        root.setProperty("pageIndex", page)
                        app.processEvents()
                        image = shell.quick.grab().toImage()
                        colors = sampled_colors(image) if not image.isNull() else 0
                        if image.isNull() or colors < 3:
                            failures.append(f"{theme} {width}x{height} page {page}: blank render")
                        captures.append({"theme": theme, "size": f"{width}x{height}", "page": page, "colors": colors})
                    root.setProperty("pageIndex", 0)
                    app.processEvents()
                    shell.quick.grab().save(str(args.output / f"dashboard_{theme.lower()}_{width}x{height}.png"))

            palette = root.findChild(QObject, "commandPalette")
            QTest.keyClick(shell.quick, Qt.Key_K, Qt.ControlModifier)
            app.processEvents()
            if palette is None or not palette.property("opened"):
                failures.append("Ctrl+K did not open the command palette")
            if palette is not None:
                QTest.keyClick(shell.quick, Qt.Key_Escape)
                app.processEvents()
                if palette.property("opened"):
                    failures.append("Escape did not close the command palette")

            root.setProperty("pageIndex", 0)
            QTest.keyClick(shell.quick, Qt.Key_3, Qt.ControlModifier)
            app.processEvents()
            if int(root.property("pageIndex")) != 2:
                failures.append("Ctrl+3 did not open Listing Automation")
            QTest.keyClick(shell.quick, Qt.Key_Comma, Qt.ControlModifier)
            app.processEvents()
            if int(root.property("pageIndex")) != 4:
                failures.append("Ctrl+, did not open Settings")

            root.recordNotice("warning", "Probe warning")
            root.recordNotice("warning", "Probe warning")
            app.processEvents()
            history = root.property("notificationHistory")
            if hasattr(history, "toVariant"):
                history = history.toVariant()
            if len(history) != 1:
                failures.append("notification deduplication failed")

            shell.bridge._state.update({
                "running": True, "jobState": "Running", "stage": "Creating Drafts",
                "currentListing": 5, "totalListings": 20, "draftsSaved": 5,
                "waiting": 15, "failed": 0, "currentAction": "Safe probe",
            })
            shell.bridge.automationStateChanged.emit(); app.processEvents()
            shell.bridge.togglePauseAutomation(); app.processEvents()
            if not shell.bridge.paused or shell.bridge.jobState != "Paused":
                failures.append("pause state did not match backend state")
            shell.bridge.togglePauseAutomation(); app.processEvents()
            if shell.bridge.paused or shell.bridge.jobState != "Running":
                failures.append("resume state did not match backend state")
            shell.bridge._state.update(shell.bridge._empty_state())
            shell.bridge.automationStateChanged.emit()
            shell.close(); app.processEvents()
    finally:
        qInstallMessageHandler(old_handler)

    meaningful = [
        message for message in warnings
        if not any(ignored in message for ignored in ("propagateSizeHints", "This plugin does not support"))
    ]
    if meaningful:
        failures.extend(f"QML/Qt warning: {message}" for message in meaningful)
    report = {"captures": len(captures), "warnings": warnings, "failures": failures}
    (args.output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"captures": len(captures), "warnings": len(warnings), "meaningful_warnings": len(meaningful), "failures": failures}, sort_keys=True))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
