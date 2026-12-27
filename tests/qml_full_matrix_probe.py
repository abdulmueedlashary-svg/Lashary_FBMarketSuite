"""Off-screen QML route/theme/resolution probe; scale is supplied by QT_SCALE_FACTOR."""

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QObject, Qt, QMetaObject, qInstallMessageHandler
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fbmarketsuite.ui.shell.qml_shell import QmlMainShell

SIZES = ((960, 640), (1280, 720), (1366, 768), (1440, 900), (1600, 900), (1920, 1080), (1920, 1200), (2560, 1440), (2560, 1600), (3840, 2160))


def color_count(image) -> int:
    colors = set()
    for x in range(0, image.width(), max(1, image.width() // 18)):
        for y in range(0, image.height(), max(1, image.height() // 14)):
            colors.add(image.pixelColor(x, y).rgba())
    return len(colors)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scale-label", required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    warnings, failures, captures = [], [], []
    old_handler = qInstallMessageHandler(lambda kind, _context, message: warnings.append(str(message)) if kind in (Qt.WarningMsg, Qt.CriticalMsg, Qt.FatalMsg) else None)
    try:
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as temporary, patch("fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temporary)):
            shell = QmlMainShell(); shell.show(); app.processEvents()
            root = shell.quick.rootObject()
            if root is None: return 1
            page_count = int(root.property("pageCount"))
            if page_count != 14: failures.append(f"expected 14 routes, found {page_count}")
            for theme in ("DARK", "LIGHT"):
                shell.bridge._settings["theme"] = theme; shell.bridge.settingsChanged.emit(); app.processEvents()
                for width, height in SIZES:
                    shell.resize(width, height); QTest.qWait(30); app.processEvents()
                    if shell.width() < 960 or shell.height() < 640: failures.append(f"minimum window failed at {width}x{height}")
                    for page in range(page_count):
                        root.setProperty("pageIndex", page); app.processEvents()
                        image = shell.quick.grab().toImage(); colors = 0 if image.isNull() else color_count(image)
                        if image.isNull() or colors < 4: failures.append(f"{theme} {width}x{height} page {page}: blank/flat render")
                        captures.append({"theme": theme, "size": f"{width}x{height}", "page": page, "colors": colors})
                    # Real shortcut and modal-fit checks at every resolution.
                    palette = root.findChild(QObject, "commandPalette")
                    if palette is None: failures.append(f"{theme} {width}x{height}: command palette missing")
                    else:
                        palette.setProperty("visible", True); app.processEvents()
                        if not palette.property("visible"): failures.append(f"{theme} {width}x{height}: command palette did not open")
                        elif palette.property("width") > root.property("width") or palette.property("height") > root.property("height"): failures.append(f"{theme} {width}x{height}: command palette exceeded workspace")
                        palette.setProperty("visible", False); app.processEvents()
                    root.setProperty("pageIndex", 2); app.processEvents()
                    run_mode = root.findChild(QObject, "runModeCombo")
                    if run_mode is None: failures.append(f"{theme} {width}x{height}: Run Mode combo missing")
                    else:
                        if run_mode.property("popupWidth") > root.property("width") or run_mode.property("popupHeight") > root.property("height"): failures.append(f"{theme} {width}x{height}: Run Mode popup exceeded workspace")
                        opened = QMetaObject.invokeMethod(run_mode, "openPopup"); QTest.qWait(10); app.processEvents()
                        if not opened: failures.append(f"{theme} {width}x{height}: Run Mode popup open method failed")
                        QTest.keyClick(shell.quick, Qt.Key_Escape); app.processEvents()
                    confirmation = root.findChild(QObject, "startConfirmationDialog")
                    if confirmation is None: failures.append(f"{theme} {width}x{height}: confirmation dialog missing")
                    else:
                        QMetaObject.invokeMethod(confirmation, "open"); QTest.qWait(10); app.processEvents()
                        if confirmation.property("width") > root.property("width") or confirmation.property("height") > root.property("height"): failures.append(f"{theme} {width}x{height}: confirmation dialog exceeded workspace")
                        QMetaObject.invokeMethod(confirmation, "close"); app.processEvents()
                    root.setProperty("pageIndex", 1); app.processEvents()
                    dialog = root.findChild(QObject, "accountDialog")
                    if dialog is None: failures.append(f"{theme} {width}x{height}: Add Account dialog missing")
                    else:
                        QMetaObject.invokeMethod(dialog, "open"); app.processEvents()
                        if dialog.property("width") > root.property("width") or dialog.property("height") > root.property("height"): failures.append(f"{theme} {width}x{height}: Add Account dialog exceeded workspace")
                        QMetaObject.invokeMethod(dialog, "close"); app.processEvents()
                    for page, object_name, label in ((2, "itemDataDialog", "Item Data"), (10, "proxySettingsDialog", "Proxy Settings")):
                        root.setProperty("pageIndex", page); app.processEvents()
                        dialog = root.findChild(QObject, object_name)
                        if dialog is None: failures.append(f"{theme} {width}x{height}: {label} dialog missing")
                        else:
                            dialog_width = dialog.property("width"); dialog_height = dialog.property("height")
                            invoked = QMetaObject.invokeMethod(dialog, "open"); QTest.qWait(10); app.processEvents()
                            if not invoked: failures.append(f"{theme} {width}x{height}: {label} dialog open method failed")
                            elif dialog_width > root.property("width") or dialog_height > root.property("height"): failures.append(f"{theme} {width}x{height}: {label} dialog exceeded workspace")
                            QTest.keyClick(shell.quick, Qt.Key_Escape); app.processEvents()
            shell.close(); app.processEvents()
    finally:
        qInstallMessageHandler(old_handler)
    meaningful = [message for message in warnings if not any(skip in message for skip in ("propagateSizeHints", "This plugin does not support"))]
    failures.extend(f"QML warning: {message}" for message in meaningful)
    report = {"scale": args.scale_label, "captures": len(captures), "routes": 14, "warnings": warnings, "meaningfulWarnings": meaningful, "failures": failures}
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"scale": args.scale_label, "captures": len(captures), "failures": len(failures), "meaningfulWarnings": len(meaningful)}))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
