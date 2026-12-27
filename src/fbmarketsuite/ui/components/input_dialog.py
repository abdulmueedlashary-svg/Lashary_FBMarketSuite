"""
Custom fixed-size input dialog to replace default QInputDialog and prevent button layout shifts.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QLineEdit, QVBoxLayout, QWidget


class CustomInputDialog(QDialog):
    """Clean, fixed-geometry text input dialog."""

    def __init__(self, title: str, prompt: str, default_text: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(460, 200)
        self.resize(480, 210)
        self.setModal(True)
        self._setup_ui(prompt, default_text)

    def _setup_ui(self, prompt: str, default_text: str):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        label = QLabel(prompt)
        label.setObjectName("FieldLabel")
        layout.addWidget(label)

        self.input_field = QLineEdit(default_text)
        self.input_field.setMinimumHeight(36)
        self.input_field.setFocus()
        layout.addWidget(self.input_field)

        layout.addStretch()

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        ok_btn = buttons.button(QDialogButtonBox.Ok)
        cancel_btn = buttons.button(QDialogButtonBox.Cancel)
        if ok_btn:
            ok_btn.setObjectName("PrimaryButton")
            ok_btn.setMinimumHeight(34)
        if cancel_btn:
            cancel_btn.setObjectName("SecondaryButton")
            cancel_btn.setMinimumHeight(34)

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def text_value(self) -> str:
        return self.input_field.text().strip()

    @classmethod
    def get_text(cls, parent: QWidget | None, title: str, prompt: str, default_text: str = "") -> tuple[str, bool]:
        dialog = cls(title, prompt, default_text, parent)
        result = dialog.exec()
        return dialog.text_value(), result == QDialog.Accepted
