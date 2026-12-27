"""Capture the production QML routes and native QML dialogs."""

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")

from PySide6.QtCore import QObject, QPoint, QPointF, QMetaObject
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fbmarketsuite.ui.shell.qml_shell import QmlMainShell

NAMES = ("dashboard", "accounts", "item-listings", "vehicle", "property", "engagement", "scrape", "job-history", "restrictions", "logs", "settings", "support", "how-to-use", "about")


def save_quick(shell, path: Path, failures: list[str]):
    image = shell.quick.grab().toImage()
    if image.isNull() or not image.save(str(path), "PNG"):
        failures.append(f"Could not capture {path.name}")


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    failures, captures = [], []
    app = QApplication.instance() or QApplication([])
    with tempfile.TemporaryDirectory() as temporary, patch("fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temporary)):
        shell = QmlMainShell(); shell.resize(1440, 900); shell.show(); QTest.qWait(100); app.processEvents()
        root = shell.quick.rootObject()
        for theme in ("DARK", "LIGHT"):
            folder = args.output / theme.lower(); folder.mkdir(parents=True, exist_ok=True)
            shell.bridge._settings["theme"] = theme; shell.bridge.settingsChanged.emit(); QTest.qWait(80); app.processEvents()
            for page, name in enumerate(NAMES):
                root.setProperty("pageIndex", page); QTest.qWait(35); app.processEvents()
                path = folder / f"{page:02d}_{name}.png"; save_quick(shell, path, failures); captures.append(str(path))

            root.setProperty("pageIndex", 2); QTest.qWait(50); app.processEvents()
            combo = root.findChild(QObject, "runModeCombo")
            if combo is None:
                failures.append(f"{theme}: Run Mode combo not found")
            else:
                scene = combo.mapToScene(QPointF(combo.property("width") / 2, combo.property("height") / 2))
                QTest.mouseClick(shell.quick, Qt.LeftButton, Qt.NoModifier, QPoint(round(scene.x()), round(scene.y())))
                QTest.qWait(80); app.processEvents()
                path = folder / "combo-run-mode-open.png"; save_quick(shell, path, failures); captures.append(str(path))
                QTest.keyClick(shell.quick, Qt.Key_Escape); app.processEvents()

            root.setProperty("pageIndex", 1); QTest.qWait(40); app.processEvents()
            dialog = root.findChild(QObject, "accountDialog")
            if dialog is None:
                failures.append(f"{theme}: Add Account dialog not found")
            else:
                dialog.setProperty("visible", True); QTest.qWait(80); app.processEvents()
                path = folder / "dialog-add-account.png"; save_quick(shell, path, failures); captures.append(str(path))
                dialog.setProperty("visible", False); app.processEvents()

            root.setProperty("pageIndex", 2); QTest.qWait(40); app.processEvents()
            item_data = root.findChild(QObject, "itemDataDialog")
            if item_data is None: failures.append(f"{theme}: Item Data dialog not found")
            else:
                QMetaObject.invokeMethod(item_data, "open"); QTest.qWait(80); app.processEvents()
                path = folder / "dialog-item-data.png"; save_quick(shell, path, failures); captures.append(str(path))
                QMetaObject.invokeMethod(item_data, "close"); app.processEvents()

            root.setProperty("pageIndex", 10); QTest.qWait(40); app.processEvents()
            proxy = root.findChild(QObject, "proxySettingsDialog")
            if proxy is None: failures.append(f"{theme}: Proxy Settings dialog not found")
            else:
                QMetaObject.invokeMethod(proxy, "open"); QTest.qWait(80); app.processEvents()
                path = folder / "dialog-proxy-settings.png"; save_quick(shell, path, failures); captures.append(str(path))
                QMetaObject.invokeMethod(proxy, "close"); app.processEvents()
        shell.close(); app.processEvents()
    report = {"captures": captures, "count": len(captures), "failures": failures, "legacyWidget": None, "dialogs": ["ItemDataWorkspace", "ProxySettingsDialog", "AddAccount"]}
    (args.output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"captures": len(captures), "failures": failures}))
    return 1 if failures else 0


if __name__ == "__main__": raise SystemExit(main())
