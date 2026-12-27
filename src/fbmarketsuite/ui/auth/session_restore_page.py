"""Startup page shown while a saved Firebase session is restored."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QProgressBar,
    QSizePolicy,
)

from fbmarketsuite.constants import APP_NAME
from fbmarketsuite.ui.components.cards import CardFrame


class SessionRestorePage(QWidget):
    """Prevents the Sign In page flashing before automatic session routing."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setContentsMargins(32, 32, 32, 32)

        card = CardFrame(self)
        card.setMinimumWidth(520)
        card.setMaximumWidth(660)
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(42, 36, 42, 34)
        card_layout.setSpacing(12)

        title = QLabel(f"Welcome back to {APP_NAME}")
        title.setObjectName("HeaderLabel")
        title.setAlignment(Qt.AlignCenter)
        title.setWordWrap(True)
        title.setMinimumHeight(34)
        title.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        message = QLabel("Restoring your secure session and checking your latest account status...")
        message.setObjectName("SubHeaderLabel")
        message.setAlignment(Qt.AlignCenter)
        message.setWordWrap(True)
        message.setMinimumHeight(42)
        message.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        progress = QProgressBar()
        progress.setRange(0, 0)
        progress.setTextVisible(False)
        progress.setFixedHeight(6)

        note = QLabel("You do not need to sign in again unless you signed out or your session expired.")
        note.setObjectName("MutedLabel")
        note.setAlignment(Qt.AlignCenter)
        note.setWordWrap(True)
        note.setMinimumHeight(38)
        note.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        card_layout.addWidget(title)
        card_layout.addWidget(message)
        card_layout.addSpacing(4)
        card_layout.addWidget(progress)
        card_layout.addWidget(note)
        layout.addWidget(card)
