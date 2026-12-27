"""
Sign In Page Component for Lashary FBMarketSuite
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QCheckBox, QFrame
)
from fbmarketsuite.constants import APP_NAME, APP_VERSION, DISCLAIMER_TEXT
from fbmarketsuite.ui.components.cards import CardFrame
from fbmarketsuite.ui.components.brand_mark import create_brand_mark
from fbmarketsuite.ui.auth.access_guide_dialog import AccessGuideDialog
from fbmarketsuite.utils.sanitizer import sanitize_error_message


class SignInPage(QWidget):
    """Fluent Sign In Page with Email/Password and Google Auth trigger."""

    sign_in_requested = Signal(str, str)  # (email, password)
    google_sign_in_requested = Signal()
    forgot_password_requested = Signal(str)  # email
    navigate_to_sign_up = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.access_guide_dialog = AccessGuideDialog(self)
        self.setup_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignCenter)
        main_layout.setContentsMargins(32, 28, 32, 28)
        main_layout.setSpacing(18)

        # Centered Form Container Card
        card = CardFrame(self)
        card.setMinimumWidth(400)
        card.setMaximumWidth(460)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(36, 38, 36, 34)
        card_layout.setSpacing(13)

        # Brand Header
        card_layout.addWidget(create_brand_mark(), alignment=Qt.AlignCenter)

        header_title = QLabel(APP_NAME)
        header_title.setObjectName("HeaderLabel")
        header_title.setAlignment(Qt.AlignCenter)

        sub_title = QLabel(f"Version {APP_VERSION} • Marketplace Productivity Suite")
        sub_title.setObjectName("SubHeaderLabel")
        sub_title.setAlignment(Qt.AlignCenter)

        card_layout.addWidget(header_title)
        card_layout.addWidget(sub_title)
        card_layout.addSpacing(10)

        # Inline Error Message Label
        self.error_label = QLabel("")
        self.error_label.setObjectName("ErrorLabel")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        card_layout.addWidget(self.error_label)

        # Email Input
        email_label = QLabel("Email Address")
        email_label.setObjectName("FieldLabel")
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("name@example.com")
        self.email_input.returnPressed.connect(self.handle_submit)
        card_layout.addWidget(email_label)
        card_layout.addWidget(self.email_input)

        # Password Input
        password_label = QLabel("Password")
        password_label.setObjectName("FieldLabel")
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("••••••••")
        self.password_input.returnPressed.connect(self.handle_submit)
        card_layout.addWidget(password_label)
        card_layout.addWidget(self.password_input)

        # Show Password & Forgot Password Row
        options_layout = QHBoxLayout()
        self.show_pass_cb = QCheckBox("Show Password")
        self.show_pass_cb.toggled.connect(self.toggle_password_visibility)

        self.forgot_btn = QPushButton("Forgot Password?")
        self.forgot_btn.setObjectName("LinkButton")
        self.forgot_btn.setFlat(True)
        self.forgot_btn.setCursor(Qt.PointingHandCursor)
        self.forgot_btn.clicked.connect(self.handle_forgot_password)

        options_layout.addWidget(self.show_pass_cb)
        options_layout.addStretch()
        options_layout.addWidget(self.forgot_btn)
        card_layout.addLayout(options_layout)

        card_layout.addSpacing(12)

        # Primary Sign In Button
        self.sign_in_btn = QPushButton("Sign In")
        self.sign_in_btn.setObjectName("PrimaryButton")
        self.sign_in_btn.setMinimumHeight(42)
        self.sign_in_btn.clicked.connect(self.handle_submit)
        card_layout.addWidget(self.sign_in_btn)

        card_layout.addSpacing(10)

        # Google Sign In Button
        self.google_btn = QPushButton("Continue with Google")
        self.google_btn.setObjectName("SecondaryButton")
        self.google_btn.setMinimumHeight(42)
        self.google_btn.clicked.connect(self.google_sign_in_requested.emit)
        card_layout.addWidget(self.google_btn)

        card_layout.addSpacing(10)

        # Switch to Sign Up
        signup_row = QHBoxLayout()
        signup_label = QLabel("Don't have an account?")
        signup_btn = QPushButton("Create Account")
        signup_btn.setObjectName("LinkButton")
        signup_btn.setFlat(True)
        signup_btn.setCursor(Qt.PointingHandCursor)
        signup_btn.clicked.connect(self.navigate_to_sign_up.emit)

        signup_row.addStretch()
        signup_row.addWidget(signup_label)
        signup_row.addWidget(signup_btn)
        signup_row.addStretch()
        card_layout.addLayout(signup_row)

        guide_btn = QPushButton("How login and activation work")
        guide_btn.setObjectName("LinkButton")
        guide_btn.setFlat(True)
        guide_btn.setCursor(Qt.PointingHandCursor)
        guide_btn.clicked.connect(self.access_guide_dialog.open)
        card_layout.addWidget(guide_btn, alignment=Qt.AlignCenter)

        main_layout.addWidget(card)

        # Disclaimer
        disclaimer_label = QLabel(DISCLAIMER_TEXT)
        disclaimer_label.setObjectName("MutedLabel")
        disclaimer_label.setWordWrap(True)
        disclaimer_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(disclaimer_label)

    def toggle_password_visibility(self, checked: bool):
        self.password_input.setEchoMode(QLineEdit.Normal if checked else QLineEdit.Password)

    def handle_submit(self):
        email = self.email_input.text().strip()
        password = self.password_input.text()

        if not email or "@" not in email:
            self.show_error("Please enter a valid email address.")
            return
        if not password:
            self.show_error("Please enter your password.")
            return

        self.hide_error()
        self.set_loading(True)
        self.sign_in_requested.emit(email, password)

    def handle_forgot_password(self):
        email = self.email_input.text().strip()
        if not email or "@" not in email:
            self.show_error("Enter your email address first, then choose Forgot Password.")
            return
        self.hide_error()
        self.set_password_reset_loading(True)
        self.forgot_password_requested.emit(email)

    def show_error(self, message: str):
        cleaned = sanitize_error_message(message)
        self.error_label.setObjectName("ErrorLabel")
        self.error_label.style().unpolish(self.error_label)
        self.error_label.style().polish(self.error_label)
        self.error_label.setText(cleaned)
        self.error_label.show()

    def show_success(self, message: str):
        self.error_label.setObjectName("SuccessMessageLabel")
        self.error_label.style().unpolish(self.error_label)
        self.error_label.style().polish(self.error_label)
        self.error_label.setText(message)
        self.error_label.show()

    def hide_error(self):
        self.error_label.hide()

    def set_loading(self, loading: bool):
        self.sign_in_btn.setEnabled(not loading)
        self.google_btn.setEnabled(not loading)
        self.sign_in_btn.setText("Signing In..." if loading else "Sign In")

    def set_password_reset_loading(self, loading: bool):
        self.forgot_btn.setEnabled(not loading)
        self.forgot_btn.setText("Sending reset link..." if loading else "Forgot Password?")
