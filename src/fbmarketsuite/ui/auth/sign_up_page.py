"""
Sign Up Page Component for Lashary FBMarketSuite
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton
)
from fbmarketsuite.constants import APP_NAME, APP_VERSION
from fbmarketsuite.ui.components.cards import CardFrame
from fbmarketsuite.ui.components.brand_mark import create_brand_mark
from fbmarketsuite.ui.auth.access_guide_dialog import AccessGuideDialog
from fbmarketsuite.utils.sanitizer import sanitize_error_message


class SignUpPage(QWidget):
    """Fluent Sign Up Page for registering new customer accounts."""

    sign_up_requested = Signal(str, str, str)  # (name, email, password)
    google_sign_in_requested = Signal()
    navigate_to_sign_in = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.access_guide_dialog = AccessGuideDialog(self)
        self.setup_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignCenter)
        main_layout.setContentsMargins(32, 28, 32, 28)

        card = CardFrame(self)
        card.setMinimumWidth(420)
        card.setMaximumWidth(480)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(36, 34, 36, 32)
        card_layout.setSpacing(11)

        card_layout.addWidget(create_brand_mark(72), alignment=Qt.AlignCenter)

        header_title = QLabel("Create Account")
        header_title.setObjectName("HeaderLabel")
        header_title.setAlignment(Qt.AlignCenter)

        sub_title = QLabel(f"Join {APP_NAME} v{APP_VERSION}")
        sub_title.setObjectName("SubHeaderLabel")
        sub_title.setAlignment(Qt.AlignCenter)

        card_layout.addWidget(header_title)
        card_layout.addWidget(sub_title)
        card_layout.addSpacing(6)

        self.error_label = QLabel("")
        self.error_label.setObjectName("ErrorLabel")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        card_layout.addWidget(self.error_label)

        # Full Name
        name_label = QLabel("Full Name")
        name_label.setObjectName("FieldLabel")
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("John Doe")
        card_layout.addWidget(name_label)
        card_layout.addWidget(self.name_input)

        # Email Input
        email_label = QLabel("Email Address")
        email_label.setObjectName("FieldLabel")
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("name@example.com")
        card_layout.addWidget(email_label)
        card_layout.addWidget(self.email_input)

        # Password Input
        password_label = QLabel("Password (min 6 characters)")
        password_label.setObjectName("FieldLabel")
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("••••••••")
        card_layout.addWidget(password_label)
        card_layout.addWidget(self.password_input)

        # Confirm Password Input
        confirm_label = QLabel("Confirm Password")
        confirm_label.setObjectName("FieldLabel")
        self.confirm_input = QLineEdit()
        self.confirm_input.setEchoMode(QLineEdit.Password)
        self.confirm_input.setPlaceholderText("••••••••")
        self.confirm_input.returnPressed.connect(self.handle_submit)
        card_layout.addWidget(confirm_label)
        card_layout.addWidget(self.confirm_input)

        card_layout.addSpacing(12)

        # Create Account Button
        self.sign_up_btn = QPushButton("Create Account")
        self.sign_up_btn.setObjectName("PrimaryButton")
        self.sign_up_btn.setMinimumHeight(42)
        self.sign_up_btn.clicked.connect(self.handle_submit)
        card_layout.addWidget(self.sign_up_btn)

        card_layout.addSpacing(10)

        # Google Sign In Button
        self.google_btn = QPushButton("Continue with Google")
        self.google_btn.setObjectName("SecondaryButton")
        self.google_btn.setMinimumHeight(42)
        self.google_btn.clicked.connect(self.google_sign_in_requested.emit)
        card_layout.addWidget(self.google_btn)

        card_layout.addSpacing(8)

        # Switch to Sign In
        signin_row = QHBoxLayout()
        signin_label = QLabel("Already have an account?")
        signin_btn = QPushButton("Sign In")
        signin_btn.setObjectName("LinkButton")
        signin_btn.setFlat(True)
        signin_btn.setCursor(Qt.PointingHandCursor)
        signin_btn.clicked.connect(self.navigate_to_sign_in.emit)

        signin_row.addStretch()
        signin_row.addWidget(signin_label)
        signin_row.addWidget(signin_btn)
        signin_row.addStretch()
        card_layout.addLayout(signin_row)

        guide_btn = QPushButton("How login and activation work")
        guide_btn.setObjectName("LinkButton")
        guide_btn.setFlat(True)
        guide_btn.setCursor(Qt.PointingHandCursor)
        guide_btn.clicked.connect(self.access_guide_dialog.open)
        card_layout.addWidget(guide_btn, alignment=Qt.AlignCenter)

        main_layout.addWidget(card)

    def handle_submit(self):
        name = self.name_input.text().strip()
        email = self.email_input.text().strip()
        password = self.password_input.text()
        confirm = self.confirm_input.text()

        if not name:
            self.show_error("Please enter your full name.")
            return
        if not email or "@" not in email:
            self.show_error("Please enter a valid email address.")
            return
        if len(password) < 6:
            self.show_error("Password must be at least 6 characters long.")
            return
        if password != confirm:
            self.show_error("Passwords do not match.")
            return

        self.hide_error()
        self.set_loading(True)
        self.sign_up_requested.emit(name, email, password)

    def show_error(self, message: str):
        cleaned = sanitize_error_message(message)
        self.error_label.setText(cleaned)
        self.error_label.show()

    def hide_error(self):
        self.error_label.hide()

    def set_loading(self, loading: bool):
        self.sign_up_btn.setEnabled(not loading)
        self.google_btn.setEnabled(not loading)
        self.sign_up_btn.setText("Creating Account..." if loading else "Create Account")
