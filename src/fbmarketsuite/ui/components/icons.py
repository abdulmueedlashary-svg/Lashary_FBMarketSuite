"""Small theme-safe icon loader for the bundled Tabler SVG set."""

from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer


@lru_cache(maxsize=128)
def tabler_icon(name: str, color: str = "#94A3B8", size: int = 24) -> QIcon:
    """Renders bundled SVG icons with multi-scale High-DPI crisp resolutions (1x to 4x)."""
    path = Path(__file__).resolve().parents[2] / "assets" / "tabler" / f"{name}.svg"
    if not path.is_file():
        return QIcon()
    svg_data = path.read_text(encoding="utf-8").replace("currentColor", QColor(color).name())
    renderer = QSvgRenderer(QByteArray(svg_data.encode("utf-8")))
    if not renderer.isValid():
        return QIcon()

    icon = QIcon()
    for scale in (1, 2, 3, 4):
        px_size = size * scale
        pixmap = QPixmap(px_size, px_size)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        renderer.render(painter)
        painter.end()
        icon.addPixmap(pixmap)
    return icon
