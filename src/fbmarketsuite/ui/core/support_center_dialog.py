"""Professional customer contact center and Spark-mode in-app support chat."""

from __future__ import annotations

import urllib.parse
from datetime import datetime

from pathlib import Path

from PySide6.QtCore import QThreadPool, QTimer, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.constants import (
    APP_NAME,
    APP_VERSION,
    FACEBOOK_URL,
    INSTAGRAM_URL,
    PRIMARY_SUPPORT_NAME,
    SECONDARY_SUPPORT_NAME,
    SECONDARY_SUPPORT_WHATSAPP_BASE_URL,
    SECONDARY_SUPPORT_WHATSAPP_DISPLAY,
    SUPPORT_EMAIL,
    SUPPORT_WHATSAPP_BASE_URL,
    SUPPORT_WHATSAPP_DISPLAY,
    TIKTOK_URL,
    YOUTUBE_URL,
)
from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.services.support_chat import SupportChatService
from fbmarketsuite.ui.async_worker import FunctionWorker, WorkerReceiver
from fbmarketsuite.ui.components.cards import CardFrame
from fbmarketsuite.ui.components.icons import tabler_icon
from fbmarketsuite.ui.core.legal_dialogs import ABOUT_TEXT, PRIVACY_TEXT, LegalDialog


import webbrowser

def _open_url_safely(url_str: str):
    try:
        webbrowser.open(url_str)
    except Exception:
        try:
            QDesktopServices.openUrl(QUrl(url_str))
        except Exception:
            pass

def _whatsapp_url(base_url: str, profile: UserProfile, contact_name: str) -> str:
    disp_name = getattr(profile, "display_name", "User") if profile else "User"
    email = getattr(profile, "email", "user@example.com") if profile else "user@example.com"
    acc_id = getattr(profile, "friendly_account_id", "ACC-00000000") if profile else "ACC-00000000"
    message = (
        f"Hello {contact_name}, I need help with {APP_NAME} v{APP_VERSION}.\n\n"
        f"Name: {disp_name}\nEmail: {email}\n"
        f"Account ID: {acc_id}\n\nPlease help me with: "
    )
    return f"{base_url}?text={urllib.parse.quote(message)}"


class SupportCenterDialog(QDialog):
    chat_requested = Signal()

    def __init__(self, profile: UserProfile, parent=None):
        super().__init__(parent)
        self.profile = profile
        self.setWindowTitle("Contact & Support")
        self.setMinimumSize(560, 500)
        self.resize(760, 680)
        self._setup_ui()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(16)
        scroll.setWidget(content)
        root.addWidget(scroll)
        title = QLabel("Contact & Support")
        title.setObjectName("HeaderLabel")
        title.setAlignment(Qt.AlignCenter)
        subtitle = QLabel("Choose the fastest way to reach Lashary Softwares. Your account details stay private until you deliberately send a message.")
        subtitle.setObjectName("SubHeaderLabel")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        social_card = CardFrame()
        social_layout = QVBoxLayout(social_card)
        social_layout.setContentsMargins(18, 16, 18, 16)
        social_layout.setSpacing(12)
        social_title = QLabel("Follow Lashary Softwares")
        social_title.setObjectName("SectionLabel")
        social_title.setAlignment(Qt.AlignCenter)
        social_layout.addWidget(social_title)
        social_row = QGridLayout()
        social_row.setSpacing(10)
        for text, url, icon, color in (
            ("Facebook", FACEBOOK_URL, "brand-facebook", "#1877F2"),
            ("Instagram", INSTAGRAM_URL, "brand-instagram", "#E1306C"),
            ("TikTok", TIKTOK_URL, "brand-tiktok", "#22D3EE"),
            ("YouTube", YOUTUBE_URL, "brand-youtube", "#FF1744"),
        ):
            button = QPushButton(text)
            button.setObjectName("SocialActionButton")
            button.setIcon(tabler_icon(icon, color, 20))
            button.clicked.connect(lambda _checked=False, target=url: _open_url_safely(target))
            index = social_row.count()
            social_row.addWidget(button, index // 2, index % 2)
        social_row.setColumnStretch(0, 1)
        social_row.setColumnStretch(1, 1)
        social_layout.addLayout(social_row)
        layout.addWidget(social_card)

        self.contacts_layout = QGridLayout()
        self.contacts_layout.setHorizontalSpacing(14)
        self.contact_cards = [
            self._contact_card(PRIMARY_SUPPORT_NAME, SUPPORT_WHATSAPP_DISPLAY, SUPPORT_WHATSAPP_BASE_URL),
            self._contact_card(
                SECONDARY_SUPPORT_NAME,
                SECONDARY_SUPPORT_WHATSAPP_DISPLAY,
                SECONDARY_SUPPORT_WHATSAPP_BASE_URL,
            ),
        ]
        self.contacts_layout.addWidget(self.contact_cards[0], 0, 0)
        self.contacts_layout.addWidget(self.contact_cards[1], 0, 1)
        self.contacts_layout.setColumnStretch(0, 1)
        self.contacts_layout.setColumnStretch(1, 1)
        layout.addLayout(self.contacts_layout)

        actions = CardFrame()
        action_layout = QGridLayout(actions)
        action_layout.setContentsMargins(18, 16, 18, 16)
        action_layout.setHorizontalSpacing(12)
        email = QPushButton("Email support")
        email.setObjectName("SecondaryButton")
        email.setIcon(tabler_icon("mail", "#60A5FA", 20))
        email.clicked.connect(lambda: _open_url_safely(f"mailto:{SUPPORT_EMAIL}"))
        chat = QPushButton("Talk to Support in App")
        chat.setObjectName("PrimaryButton")
        chat.setIcon(tabler_icon("messages", "#FFFFFF", 20))
        chat.clicked.connect(self._request_chat)
        action_layout.addWidget(email, 0, 0)
        action_layout.addWidget(chat, 0, 1)
        email_note = QLabel(SUPPORT_EMAIL)
        email_note.setObjectName("MutedLabel")
        email_note.setTextInteractionFlags(Qt.TextSelectableByMouse)
        action_layout.addWidget(email_note, 1, 0, 1, 2, alignment=Qt.AlignCenter)
        layout.addWidget(actions)

        legal = CardFrame()
        legal_layout = QGridLayout(legal)
        legal_layout.setContentsMargins(18, 14, 18, 14)
        legal_layout.setHorizontalSpacing(12)
        legal_note = QLabel("Product details and your privacy choices")
        legal_note.setObjectName("MutedLabel")
        legal_note.setWordWrap(True)
        about = QPushButton("About this app")
        about.setObjectName("SecondaryButton")
        about.setIcon(tabler_icon("info-circle", "#60A5FA", 19))
        about.clicked.connect(lambda: self._open_legal("About", ABOUT_TEXT))
        privacy = QPushButton("Privacy policy")
        privacy.setObjectName("SecondaryButton")
        privacy.setIcon(tabler_icon("shield-lock", "#60A5FA", 19))
        privacy.clicked.connect(lambda: self._open_legal("Privacy Policy", PRIVACY_TEXT))
        legal_layout.addWidget(legal_note, 0, 0, 1, 2)
        legal_layout.addWidget(about, 1, 0)
        legal_layout.addWidget(privacy, 1, 1)
        layout.addWidget(legal)
        layout.addStretch()

        close = QPushButton("Close")
        close.setObjectName("SecondaryButton")
        close.clicked.connect(self.accept)
        layout.addWidget(close, alignment=Qt.AlignCenter)

    def resizeEvent(self, event):
        """Stack contact cards in narrow windows instead of squeezing text."""
        if hasattr(self, "contact_cards"):
            narrow = event.size().width() < 680
            self.contacts_layout.addWidget(self.contact_cards[0], 0, 0)
            self.contacts_layout.addWidget(self.contact_cards[1], 1 if narrow else 0, 0 if narrow else 1)
        super().resizeEvent(event)

    def _open_legal(self, title: str, text: str):
        LegalDialog(title, text, self).exec()

    def _contact_card(self, name: str, number: str, base_url: str) -> QFrame:
        card = CardFrame()
        card.setObjectName("SupportContactCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(9)
        avatar = QLabel()
        avatar.setObjectName("SupportAvatar")
        avatar.setFixedSize(56, 56)
        avatar.setAlignment(Qt.AlignCenter)

        assets = Path(__file__).resolve().parents[2] / "assets"
        img_name = "abdul_avatar.jpg" if "Abdul" in name else "aswad_avatar.png"
        img_path = assets / img_name
        if img_path.is_file():
            pixmap = QPixmap(str(img_path))
            if not pixmap.isNull():
                scaled = pixmap.scaled(56, 56, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                circular = QPixmap(56, 56)
                circular.fill(Qt.transparent)
                painter = QPainter(circular)
                painter.setRenderHint(QPainter.Antialiasing)
                path = QPainterPath()
                path.addEllipse(0, 0, 56, 56)
                painter.setClipPath(path)
                painter.drawPixmap(0, 0, scaled)
                painter.end()
                avatar.setPixmap(circular)
            else:
                avatar.setText(name[:1].upper())
        else:
            avatar.setText(name[:1].upper())
        title = QLabel(name)
        title.setObjectName("SectionLabel")
        title.setAlignment(Qt.AlignCenter)
        phone = QLabel(number)
        phone.setObjectName("MutedLabel")
        phone.setAlignment(Qt.AlignCenter)
        contact = QPushButton(f"Contact {name}")
        contact.setObjectName("WhatsAppButton")
        contact.clicked.connect(
            lambda _checked=False, target=base_url, person=name: _open_url_safely(
                _whatsapp_url(target, self.profile, person)
            )
        )
        layout.addWidget(avatar, alignment=Qt.AlignCenter)
        layout.addWidget(title)
        layout.addWidget(phone)
        layout.addWidget(contact)
        return card

    def _request_chat(self):
        self.accept()
        self.chat_requested.emit()


class SupportChatDialog(QDialog):
    """Right-side modeless support drawer with non-blocking Firestore calls."""

    def __init__(self, profile: UserProfile, parent=None, service: SupportChatService | None = None):
        super().__init__(parent)
        self.profile = profile
        self.service = service or SupportChatService()
        self._job_id = 0
        self._workers: dict[int, tuple[FunctionWorker, WorkerReceiver, QTimer]] = {}
        self.setWindowTitle("Talk to Support")
        self.setMinimumSize(380, 480)
        self.resize(460, 680)
        self.setModal(False)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(11)
        title = QLabel("Talk to Support")
        title.setObjectName("HeaderLabel")
        title.setAlignment(Qt.AlignCenter)
        note = QLabel("Messages are saved securely to your account. Never send passwords, cookies, payment PINs, or verification codes.")
        note.setObjectName("SubHeaderLabel")
        note.setWordWrap(True)
        note.setAlignment(Qt.AlignCenter)
        self.refresh_button = QPushButton("Refresh messages")
        self.refresh_button.setObjectName("SecondaryButton")
        self.refresh_button.clicked.connect(self.refresh_messages)
        layout.addWidget(title)
        layout.addWidget(note)
        layout.addWidget(self.refresh_button, alignment=Qt.AlignCenter)

        self.message_scroll = QScrollArea()
        self.message_scroll.setWidgetResizable(True)
        self.message_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.message_scroll.setObjectName("SupportMessageArea")
        self.message_host = QWidget()
        self.message_layout = QVBoxLayout(self.message_host)
        self.message_layout.setContentsMargins(8, 8, 8, 8)
        self.message_layout.setSpacing(10)
        self.message_layout.addStretch()
        self.message_scroll.setWidget(self.message_host)
        layout.addWidget(self.message_scroll, 1)

        self.status = QLabel("Loading your conversation…")
        self.status.setObjectName("MutedLabel")
        self.status.setWordWrap(True)
        self.input = QTextEdit()
        self.input.setPlaceholderText("Write your message…")
        self.input.setMaximumHeight(105)
        self.input.textChanged.connect(self._update_count)
        self.count = QLabel("0 / 2000")
        self.count.setObjectName("MutedLabel")
        send_row = QHBoxLayout()
        self.send = QPushButton("Send message")
        self.send.setObjectName("PrimaryButton")
        self.send.setIcon(tabler_icon("messages", "#FFFFFF", 19))
        self.send.clicked.connect(self.send_message)
        send_row.addWidget(self.count)
        send_row.addStretch()
        send_row.addWidget(self.send)
        layout.addWidget(self.status)
        layout.addWidget(self.input)
        layout.addLayout(send_row)

    def showEvent(self, event):
        self._dock_to_parent()
        self.refresh_messages()
        super().showEvent(event)

    def _dock_to_parent(self):
        parent = self.parentWidget()
        if not parent:
            return
        window = parent.window()
        top_right = window.frameGeometry().topRight()
        self.move(top_right.x() - self.width() - 22, top_right.y() + 74)

    def _update_count(self):
        length = len(self.input.toPlainText())
        self.count.setText(f"{length} / 2000")
        self.send.setEnabled(0 < length <= 2000)

    def _run_task(self, operation, completed, timeout_text: str):
        self._job_id += 1
        job_id = self._job_id
        worker = FunctionWorker(operation)
        timer = QTimer(self)
        timer.setSingleShot(True)

        def cleanup():
            entry = self._workers.pop(job_id, None)
            if entry:
                entry[2].stop()

        def success(result):
            cleanup()
            if job_id == self._job_id:
                completed(result)

        def failed(error):
            cleanup()
            if job_id == self._job_id:
                self._set_loading(False)
                self.status.setObjectName("ErrorLabel")
                self.status.setText(f"Support is temporarily unavailable: {error}")
                self._repolish(self.status)

        receiver = WorkerReceiver(success, failed, self)
        worker.signals.result.connect(receiver.handle_result, Qt.QueuedConnection)
        worker.signals.error.connect(receiver.handle_error, Qt.QueuedConnection)
        timer.timeout.connect(lambda: self._timeout(job_id, timeout_text))
        self._workers[job_id] = (worker, receiver, timer)
        timer.start(18000)
        QThreadPool.globalInstance().start(worker)

    def _timeout(self, job_id: int, message: str):
        if job_id != self._job_id:
            return
        self._workers.pop(job_id, None)
        self._set_loading(False)
        self.status.setObjectName("ErrorLabel")
        self.status.setText(message)
        self._repolish(self.status)

    def _set_loading(self, loading: bool):
        self.refresh_button.setEnabled(not loading)
        self.send.setEnabled(not loading and 0 < len(self.input.toPlainText()) <= 2000)

    @staticmethod
    def _repolish(widget: QWidget):
        widget.style().unpolish(widget)
        widget.style().polish(widget)

    def refresh_messages(self):
        self._set_loading(True)
        self.status.setObjectName("MutedLabel")
        self.status.setText("Refreshing your conversation…")
        self._repolish(self.status)
        self._run_task(
            lambda: self.service.list_messages(self.profile),
            self._messages_loaded,
            "Message refresh timed out. Check your connection and try again.",
        )

    def _messages_loaded(self, result):
        self._set_loading(False)
        ok, messages, error = result
        if not ok:
            self.status.setObjectName("ErrorLabel")
            self.status.setText(error or "Could not load support messages.")
            self._repolish(self.status)
            return
        self._render_messages(messages)
        self.status.setObjectName("MutedLabel")
        self.status.setText("Conversation updated." if messages else "No messages yet. Send your first support request below.")
        self._repolish(self.status)

    def _render_messages(self, messages: list[dict]):
        while self.message_layout.count():
            item = self.message_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        for message in messages:
            customer = message.get("sender") == "customer"
            row = QHBoxLayout()
            bubble = QFrame()
            bubble.setObjectName("SupportBubbleCustomer" if customer else "SupportBubbleTeam")
            bubble.setMaximumWidth(340)
            bubble.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
            body_layout = QVBoxLayout(bubble)
            body_layout.setContentsMargins(13, 10, 13, 10)
            body_layout.setSpacing(4)
            sender = QLabel("You" if customer else "Lashary Support")
            sender.setObjectName("StrongLabel")
            text = QLabel(str(message.get("text", "")))
            text.setWordWrap(True)
            text.setTextInteractionFlags(Qt.TextSelectableByMouse)
            timestamp = QLabel(self._format_time(str(message.get("createdAt", ""))))
            timestamp.setObjectName("MutedLabel")
            body_layout.addWidget(sender)
            body_layout.addWidget(text)
            body_layout.addWidget(timestamp)
            if customer:
                row.addStretch()
                row.addWidget(bubble)
            else:
                row.addWidget(bubble)
                row.addStretch()
            self.message_layout.addLayout(row)
        self.message_layout.addStretch()
        QTimer.singleShot(0, lambda: self.message_scroll.verticalScrollBar().setValue(
            self.message_scroll.verticalScrollBar().maximum()
        ))

    @staticmethod
    def _format_time(value: str) -> str:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone().strftime("%d %b, %I:%M %p")
        except (TypeError, ValueError):
            return value[:16].replace("T", " ")

    def send_message(self):
        text = self.input.toPlainText().strip()
        if not text or len(text) > 2000:
            return
        self._set_loading(True)
        self.status.setObjectName("MutedLabel")
        self.status.setText("Sending securely…")
        self._repolish(self.status)
        self._run_task(
            lambda: self.service.send_message(self.profile, text),
            self._message_sent,
            "Sending timed out. Your message was not confirmed; please refresh before retrying.",
        )

    def _message_sent(self, result):
        ok, _message, error = result
        if not ok:
            self._set_loading(False)
            self.status.setObjectName("ErrorLabel")
            self.status.setText(error or "Message could not be sent.")
            self._repolish(self.status)
            return
        self.input.clear()
        self.refresh_messages()
