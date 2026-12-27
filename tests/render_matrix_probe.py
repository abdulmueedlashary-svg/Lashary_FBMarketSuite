"""Standalone multi-resolution Qt rendering probe used before release builds."""

import argparse
import json
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from fbmarketsuite.ui.shell.main_shell import MainShell
from fbmarketsuite.ui.themes.theme_manager import ThemeManager, ThemeMode


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--height", type=int, required=True)
    parser.add_argument("--theme", choices=("LIGHT", "DARK", "AURORA"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    app = QApplication([])
    ThemeManager.get_instance().apply_theme(app, ThemeMode(args.theme))
    shell = MainShell()
    shell.resize(args.width, args.height)
    shell.show()
    app.processEvents()

    failures: list[str] = []
    page_colors: dict[str, int] = {}
    for key in shell.PAGE_KEYS:
        shell.show_page(key)
        app.processEvents()
        page = shell.pages[key]
        if shell.stack.currentWidget() is not page or not page.isVisible():
            failures.append(f"{key}: page was not visible")
            continue
        if page.graphicsEffect() is not None:
            failures.append(f"{key}: persistent graphics effect detected")
        image = page.grab().toImage()
        if image.isNull():
            failures.append(f"{key}: blank capture")
            continue
        colors = set()
        step_x = max(1, image.width() // 18)
        step_y = max(1, image.height() // 12)
        for x in range(0, image.width(), step_x):
            for y in range(0, image.height(), step_y):
                colors.add(image.pixelColor(x, y).rgba())
        page_colors[key] = len(colors)
        if len(colors) < 2:
            failures.append(f"{key}: capture contains only one sampled color")

    brand_width = shell.brand_label.fontMetrics().horizontalAdvance("FBMARKETSUITE")
    if shell.sidebar.isVisible() and brand_width > shell.brand_label.width():
        failures.append(
            f"brand text clipped: required {brand_width}px, available {shell.brand_label.width()}px"
        )

    shell.show_page("dashboard")
    app.processEvents()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if not shell.grab().save(str(args.output), "PNG"):
        failures.append("could not save shell capture")
    result = {
        "size": f"{args.width}x{args.height}",
        "theme": args.theme,
        "scale": app.devicePixelRatio(),
        "brand_available": shell.brand_label.width(),
        "brand_required": brand_width,
        "page_colors": page_colors,
        "failures": failures,
    }
    print(json.dumps(result, sort_keys=True))
    shell.close()
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
