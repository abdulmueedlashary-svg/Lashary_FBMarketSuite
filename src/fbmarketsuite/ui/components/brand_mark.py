"""Reusable Lashary brand mark for authentication and onboarding screens."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel

from fbmarketsuite.constants import APP_ICON_PNG


def create_brand_mark(size: int = 82) -> QLabel:
    """Return the transparent application mark, with a text fallback."""
    label = QLabel()
    label.setObjectName("BrandLogo")
    label.setAlignment(Qt.AlignCenter)
    label.setFixedSize(size, size)

    asset = Path(__file__).resolve().parents[2] / "assets" / APP_ICON_PNG
    pixmap = QPixmap(str(asset))
    if pixmap.isNull():
        label.setText("L")
    else:
        label.setPixmap(
            pixmap.scaled(
                size,
                size,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )
    return label
