"""
Dedicated Proxy & Multi-Proxy Pool Configuration Dialog for Lashary FBMarketSuite.
Supports single proxy inputs, multi-proxy list pasting, auto-failover, round-robin pool modes,
and live socket latency testing.
"""

import socket
import time
from typing import Any, Dict, List, Optional
from PySide6.QtCore import QSize, Qt, QThreadPool
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.ui.async_worker import FunctionWorker, WorkerReceiver
from fbmarketsuite.ui.components.cards import CardFrame
from fbmarketsuite.ui.components.icons import tabler_icon
from fbmarketsuite.utils.proxy_parser import parse_proxy, parse_proxy_lines


class ProxySettingsDialog(QDialog):
    """Modal dialog managing single proxy and multi-proxy pool options."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Proxy & Multi-Proxy Pool Settings")
        self.resize(620, 580)
        self.setMinimumSize(540, 480)
        self._test_worker = None
        self._test_receiver = None
        self._setup_ui()
        self.load_settings()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        # Header
        header_layout = QHBoxLayout()
        header_icon = QLabel()
        header_icon.setPixmap(tabler_icon("network", "#38BDF8", 28).pixmap(28, 28))
        header_text_layout = QVBoxLayout()
        title = QLabel("Proxy & Multi-Proxy Pool Settings")
        title.setObjectName("HeaderLabel")
        title.setStyleSheet("font-size: 18px; font-weight: 700; color: #F8FAFC;")
        subtitle = QLabel("Configure single proxies or multi-proxy pools with auto-failover on ERR_TIMED_OUT errors.")
        subtitle.setObjectName("MutedLabel")
        subtitle.setWordWrap(True)
        header_text_layout.addWidget(title)
        header_text_layout.addWidget(subtitle)
        header_layout.addWidget(header_icon, alignment=Qt.AlignTop)
        header_layout.addLayout(header_text_layout, 1)
        root.addLayout(header_layout)

        # Tabs Container
        self.tabs = QTabWidget()
        
        # --- TAB 1: Single Proxy Settings ---
        tab_single = QWidget()
        single_layout = QVBoxLayout(tab_single)
        single_layout.setContentsMargins(14, 14, 14, 14)
        single_layout.setSpacing(12)

        single_form = QFormLayout()
        single_form.setSpacing(10)

        self.proxy_type = QComboBox()
        self.proxy_type.addItems(["SOCKS5", "HTTP", "NONE"])

        self.single_paste = QLineEdit()
        self.single_paste.setPlaceholderText("Paste raw string: host:port:user:pass or socks5://user:pass@host:port")
        self.single_paste.textChanged.connect(self._on_single_paste_changed)

        btn_auto_paste = QPushButton("Paste from Clipboard")
        btn_auto_paste.setObjectName("SecondaryButton")
        btn_auto_paste.clicked.connect(self._paste_from_clipboard)

        paste_row = QHBoxLayout()
        paste_row.addWidget(self.single_paste, 1)
        paste_row.addWidget(btn_auto_paste)

        self.single_host = QLineEdit()
        self.single_host.setPlaceholderText("e.g. global.rotip.7vip.us.cc or 192.168.1.1")
        self.single_host.textChanged.connect(self._sync_single_fields)

        self.single_port = QLineEdit()
        self.single_port.setPlaceholderText("e.g. 20000 or 1080")
        self.single_port.textChanged.connect(self._sync_single_fields)

        self.single_user = QLineEdit()
        self.single_user.setPlaceholderText("Proxy username (optional)")
        self.single_user.textChanged.connect(self._sync_single_fields)

        self.single_pass = QLineEdit()
        self.single_pass.setEchoMode(QLineEdit.PasswordEchoOnEdit)
        self.single_pass.setPlaceholderText("Proxy password (optional)")
        self.single_pass.textChanged.connect(self._sync_single_fields)

        single_form.addRow("Proxy Type", self.proxy_type)
        single_form.addRow("Smart Proxy Paste", paste_row)
        single_form.addRow("Proxy Host", self.single_host)
        single_form.addRow("Proxy Port", self.single_port)
        single_form.addRow("Username", self.single_user)
        single_form.addRow("Password", self.single_pass)
        single_layout.addLayout(single_form)
        single_layout.addStretch()
        self.tabs.addTab(tab_single, "Single Proxy")

        # --- TAB 2: Multi-Proxy Pool Settings ---
        tab_multi = QWidget()
        multi_layout = QVBoxLayout(tab_multi)
        multi_layout.setContentsMargins(14, 14, 14, 14)
        multi_layout.setSpacing(12)

        multi_note = QLabel(
            "Paste multiple proxies (one per line). When an active proxy expires or times out (ERR_TIMED_OUT), "
            "the runner automatically switches to the next proxy in the pool."
        )
        multi_note.setWordWrap(True)
        multi_note.setObjectName("MutedLabel")
        multi_layout.addWidget(multi_note)

        self.multi_text = QTextEdit()
        self.multi_text.setPlaceholderText(
            "Paste multiple proxies here (one per line):\n"
            "host1:port1:user1:pass1\n"
            "host2:port2:user2:pass2\n"
            "socks5://user3:pass3@host3:port3"
        )
        self.multi_text.textChanged.connect(self._on_multi_text_changed)
        multi_layout.addWidget(self.multi_text, 1)

        multi_options_form = QFormLayout()
        self.pool_mode = QComboBox()
        self.pool_mode.addItem("Auto-Failover Backup Pool (Recommended)", "auto_failover")
        self.pool_mode.addItem("Round-Robin Account Assignment", "round_robin")
        
        self.multi_status_label = QLabel("0 valid proxies detected in pool.")
        self.multi_status_label.setStyleSheet("color: #60A5FA; font-weight: 600;")
        
        multi_options_form.addRow("Rotation Mode", self.pool_mode)
        multi_options_form.addRow("Pool Status", self.multi_status_label)
        multi_layout.addLayout(multi_options_form)
        self.tabs.addTab(tab_multi, "Multi-Proxy Pool")

        root.addWidget(self.tabs, 1)

        # Testing & Status Card
        test_card = CardFrame()
        test_layout = QHBoxLayout(test_card)
        test_layout.setContentsMargins(12, 10, 12, 10)
        self.test_status = QLabel("Ready to test proxy connectivity.")
        self.test_status.setObjectName("MutedLabel")
        self.test_status.setWordWrap(True)
        
        btn_test = QPushButton("Test Proxies Connectivity")
        btn_test.setObjectName("SecondaryButton")
        btn_test.setIcon(tabler_icon("wifi", "#38BDF8", 16))
        btn_test.clicked.connect(self.test_proxies)

        test_layout.addWidget(self.test_status, 1)
        test_layout.addWidget(btn_test)
        root.addWidget(test_card)

        # Footer Actions
        footer = QHBoxLayout()
        self.dialog_status = QLabel("")
        self.dialog_status.setObjectName("MutedLabel")

        btn_cancel = QPushButton("Cancel")
        btn_cancel.setObjectName("SecondaryButton")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton("Save & Apply Proxies")
        btn_save.setObjectName("PrimaryButton")
        btn_save.clicked.connect(self.save_and_accept)

        footer.addWidget(self.dialog_status, 1)
        footer.addWidget(btn_cancel)
        footer.addWidget(btn_save)
        root.addLayout(footer)

    def load_settings(self):
        settings = SettingsStorage.load_settings()
        proxy_type = settings.get("proxy_type", "SOCKS5")
        idx = self.proxy_type.findText(proxy_type)
        if idx >= 0:
            self.proxy_type.setCurrentIndex(idx)

        proxy_lines = settings.get("proxy_lines", "")
        self.multi_text.setPlainText(proxy_lines)

        pool_mode = settings.get("proxy_pool_mode", "auto_failover")
        pm_idx = self.pool_mode.findData(pool_mode)
        if pm_idx >= 0:
            self.pool_mode.setCurrentIndex(pm_idx)

        parsed_list = parse_proxy_lines(proxy_lines, default_type=proxy_type)
        if parsed_list:
            first = parsed_list[0]
            self.single_host.setText(first.get("host", ""))
            self.single_port.setText(str(first.get("port", "")))
            self.single_user.setText(first.get("user", ""))
            self.single_pass.setText(first.get("pass", ""))
            self.single_paste.setText(first.get("formatted", ""))

    def _on_single_paste_changed(self, text: str):
        text = text.strip()
        if not text:
            return
        parsed = parse_proxy(text, default_type=self.proxy_type.currentText())
        if parsed and parsed.get("host"):
            self.single_host.blockSignals(True)
            self.single_port.blockSignals(True)
            self.single_user.blockSignals(True)
            self.single_pass.blockSignals(True)

            self.single_host.setText(parsed["host"])
            self.single_port.setText(str(parsed["port"]))
            self.single_user.setText(parsed.get("user", ""))
            self.single_pass.setText(parsed.get("pass", ""))

            self.single_host.blockSignals(False)
            self.single_port.blockSignals(False)
            self.single_user.blockSignals(False)
            self.single_pass.blockSignals(False)

            self._update_multi_from_single()

    def _paste_from_clipboard(self):
        clipboard = QApplication.clipboard()
        text = clipboard.text().strip()
        if text:
            self.single_paste.setText(text)
            self._on_single_paste_changed(text)

    def _sync_single_fields(self):
        host = self.single_host.text().strip()
        port = self.single_port.text().strip()
        user = self.single_user.text().strip()
        pwd = self.single_pass.text().strip()

        if not host:
            return

        line = f"{host}:{port}" if port else host
        if user:
            line += f":{user}"
            if pwd:
                line += f":{pwd}"

        self.single_paste.blockSignals(True)
        self.single_paste.setText(line)
        self.single_paste.blockSignals(False)
        self._update_multi_from_single()

    def _update_multi_from_single(self):
        current_multi = self.multi_text.toPlainText().strip()
        lines = [line.strip() for line in current_multi.splitlines() if line.strip()]
        single_val = self.single_paste.text().strip()
        if not lines or len(lines) <= 1:
            if single_val:
                self.multi_text.blockSignals(True)
                self.multi_text.setPlainText(single_val)
                self.multi_text.blockSignals(False)
                self._on_multi_text_changed()

    def _on_multi_text_changed(self):
        raw = self.multi_text.toPlainText().strip()
        parsed_list = parse_proxy_lines(raw, default_type=self.proxy_type.currentText())
        count = len(parsed_list)
        if count == 0:
            self.multi_status_label.setText("No valid proxies detected in pool.")
            self.multi_status_label.setStyleSheet("color: #EF4444; font-weight: 600;")
        else:
            self.multi_status_label.setText(f"✓ {count} valid proxy(ies) detected in pool.")
            self.multi_status_label.setStyleSheet("color: #10B981; font-weight: 600;")

    def test_proxies(self):
        raw = self.multi_text.toPlainText().strip()
        parsed_list = parse_proxy_lines(raw, default_type=self.proxy_type.currentText())
        if not parsed_list:
            self.test_status.setText("⚠️ Please add at least one valid proxy to test.")
            return

        self.test_status.setText(f"Testing {len(parsed_list)} proxy connection(s)...")

        def perform_test():
            results = []
            for idx, p in enumerate(parsed_list):
                host = p["host"]
                port = p["port"]
                start = time.monotonic()
                try:
                    sock = socket.create_connection((host, port), timeout=4.0)
                    sock.close()
                    latency = int((time.monotonic() - start) * 1000)
                    results.append(f"✓ Proxy #{idx+1} ({host}:{port}) - Online ({latency}ms)")
                except Exception as ex:
                    results.append(f"✕ Proxy #{idx+1} ({host}:{port}) - Failed: {ex}")
            return results

        def on_finished(results):
            self.test_status.setText("\n".join(results[:4]))

        def on_error(err):
            self.test_status.setText(f"Testing failed: {err}")

        self._test_worker = FunctionWorker(perform_test)
        self._test_receiver = WorkerReceiver(on_finished, on_error, self)
        self._test_worker.signals.result.connect(self._test_receiver.handle_result, Qt.QueuedConnection)
        self._test_worker.signals.error.connect(self._test_receiver.handle_error, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(self._test_worker)

    def save_and_accept(self):
        raw_multi = self.multi_text.toPlainText().strip()
        if not raw_multi and self.single_paste.text().strip():
            raw_multi = self.single_paste.text().strip()

        settings = {
            "proxy_type": self.proxy_type.currentText(),
            "proxy_lines": raw_multi,
            "proxy_pool_mode": self.pool_mode.currentData(),
        }

        SettingsStorage.save_settings(settings)
        self.accept()
