"""Standalone off-screen smoke probe for the authenticated QML workspace."""

import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from fbmarketsuite.ui.shell.qml_shell import QmlMainShell


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--height", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    app = QApplication([])
    shell = QmlMainShell()
    shell.resize(args.width, args.height)
    shell.show()
    app.processEvents()
    root = shell.quick.rootObject()
    failures = []
    page_count = int(root.property("pageCount"))
    for page in range(page_count):
        root.setProperty("pageIndex", page)
        app.processEvents()
        image = shell.quick.grabFramebuffer()
        if image.isNull():
            failures.append(f"page {page}: blank capture")
    root.setProperty("pageIndex", 0)
    app.processEvents()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if not shell.quick.grabFramebuffer().save(str(args.output), "PNG"):
        failures.append("could not save capture")
    result = {"size": f"{args.width}x{args.height}", "compact": bool(root.property("compact")), "pages": page_count, "failures": failures}
    print(json.dumps(result, sort_keys=True))
    shell.close()
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
