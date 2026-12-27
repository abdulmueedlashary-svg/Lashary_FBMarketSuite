"""
Email Verification Page Component for Lashary FBMarketSuite
"""

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from fbmarketsuite.ui.components.cards import CardFrame
from fbmarketsuite.ui.components.brand_mark import create_brand_mark
from fbmarketsuite.utils.sanitizer import sanitize_error_message


class VerificationPage(QWidget):
    """Email Verification Page requiring reloaded identity check before routing."""

    check_verification_requested = Signal()
    resend_email_requested = Signal()
    sign_out_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.email_address = ""
        self.cooldown_seconds = 0
        self.cooldown_timer = QTimer(self)
        self.cooldown_timer.timeout.connect(self.update_cooldown)
        self.setup_ui()

    def set_user_email(self, email: str):
        self.email_address = email
        self.email_display_label.setText(f"We sent a verification link to:\n{email}")
        self.clear_status()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignCenter)
        main_layout.setContentsMargins(32, 32, 32, 32)

        card = CardFrame(self)
        card.setMinimumWidth(420)
        card.setMaximumWidth(480)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(36, 38, 36, 34)
        card_layout.setSpacing(14)

        card_layout.addWidget(create_brand_mark(), alignment=Qt.AlignCenter)

        header_title = QLabel("Verify Your Email")
        header_title.setObjectName("HeaderLabel")
        header_title.setAlignment(Qt.AlignCenter)
        header_title.setStyleSheet("background: transparent;")

        self.email_display_label = QLabel("We sent a verification link to your email.")
        self.email_display_label.setObjectName("SubHeaderLabel")
        self.email_display_label.setAlignment(Qt.AlignCenter)
        self.email_display_label.setWordWrap(True)
        self.email_display_label.setStyleSheet("background: transparent; font-size: 14px; font-weight: 500;")

        card_layout.addWidget(header_title)
        card_layout.addWidget(self.email_display_label)
        card_layout.addSpacing(10)

        # Status / Feedback Label
        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("background: transparent; font-size: 13px; font-weight: 600;")
        self.status_label.hide()
        card_layout.addWidget(self.status_label)

        # Check Verification Button
        self.check_btn = QPushButton("I've Verified My Email")
        self.check_btn.setObjectName("PrimaryButton")
        self.check_btn.clicked.connect(self.check_verification_requested.emit)
        card_layout.addWidget(self.check_btn)

        # Resend Email Button
        self.resend_btn = QPushButton("Resend Verification Email")
        self.resend_btn.setObjectName("SecondaryButton")
        self.resend_btn.clicked.connect(self.handle_resend)
        card_layout.addWidget(self.resend_btn)

        card_layout.addSpacing(10)

        # Sign Out / Change Account Link
        signout_btn = QPushButton("Change Account / Sign Out")
        signout_btn.setObjectName("LinkButton")
        signout_btn.setFlat(True)
        signout_btn.setCursor(Qt.PointingHandCursor)
        signout_btn.clicked.connect(self.sign_out_requested.emit)
        card_layout.addWidget(signout_btn, alignment=Qt.AlignCenter)

        main_layout.addWidget(card)

    def handle_resend(self):
        if self.cooldown_seconds > 0:
            return
        self.set_resending(True)
        self.resend_email_requested.emit()

    def set_resending(self, loading: bool):
        if self.cooldown_seconds > 0 and not loading:
            return
        self.resend_btn.setEnabled(not loading)
        self.resend_btn.setText("Sending..." if loading else "Resend Verification Email")

    def start_cooldown(self, seconds: int):
        self.cooldown_seconds = seconds
        self.resend_btn.setEnabled(False)
        self.resend_btn.setText(f"Resend in {self.cooldown_seconds}s")
        self.cooldown_timer.start(1000)

    def update_cooldown(self):
        self.cooldown_seconds -= 1
        if self.cooldown_seconds <= 0:
            self.cooldown_timer.stop()
            self.resend_btn.setEnabled(True)
            self.resend_btn.setText("Resend Verification Email")
        else:
            self.resend_btn.setText(f"Resend in {self.cooldown_seconds}s")

    def show_checking(self):
        self.check_btn.setEnabled(False)
        self.check_btn.setText("Checking Status...")
        self.status_label.setStyleSheet("background: transparent; font-size: 13px; font-weight: 600; color: #3B82F6;")
        self.status_label.setText("Checking email verification status...")
        self.status_label.show()

    def clear_checking(self):
        self.check_btn.setEnabled(True)
        self.check_btn.setText("I've Verified My Email")

    def show_message(self, message: str, is_error: bool = False):
        color = "#EF4444" if is_error else "#22C55E"
        self.status_label.setStyleSheet(f"background: transparent; font-size: 13px; font-weight: 600; color: {color};")
        self.status_label.setText(sanitize_error_message(message))
        self.status_label.show()

    def clear_status(self):
        self.clear_checking()
        self.set_resending(False)
        self.status_label.hide()
        self.status_label.setText("")
