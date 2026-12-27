"""Clear, responsive settings grouped by task."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractSpinBox, QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea,
    QSpinBox, QTabWidget, QVBoxLayout, QWidget,
)

from fbmarketsuite.services.storage_maintenance import StorageMaintenance, StorageReport
from fbmarketsuite.services.system_diagnostics import SystemDiagnostics
from fbmarketsuite.services.voice_alerts import VoiceAlertService
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.ui.components.cards import CardFrame
from fbmarketsuite.ui.core.legal_dialogs import ABOUT_TEXT, PRIVACY_TEXT, LegalDialog
from fbmarketsuite.ui.themes.theme_manager import ThemeManager, ThemeMode


def _scroll_page() -> tuple[QScrollArea, QWidget, QVBoxLayout]:
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    content = QWidget()
    layout = QVBoxLayout(content)
    layout.setContentsMargins(18, 18, 18, 18)
    layout.setSpacing(14)
    scroll.setWidget(content)
    return scroll, content, layout


def _card(title: str, note: str = "") -> tuple[CardFrame, QVBoxLayout]:
    card = CardFrame()
    layout = QVBoxLayout(card)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(10)
    heading = QLabel(title)
    heading.setObjectName("SectionLabel")
    layout.addWidget(heading)
    if note:
        label = QLabel(note)
        label.setObjectName("CardDescriptionLabel")
        label.setWordWrap(True)
        layout.addWidget(label)
    return card, layout


class SettingsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self.load()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(12)
        title = QLabel("Settings")
        title.setObjectName("HeaderLabel")
        subtitle = QLabel("Change one part of the app at a time. Your saved accounts are not changed here.")
        subtitle.setObjectName("SubHeaderLabel")
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(subtitle)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        root.addWidget(self.tabs, 1)
        self._build_appearance_tab()
        self._build_automation_tab()
        self._build_notifications_tab()
        self._build_storage_tab()
        self._build_help_tab()

        footer = QHBoxLayout()
        self.status = QLabel("")
        self.status.setObjectName("MutedLabel")
        self.status.setWordWrap(True)
        save = QPushButton("Save changes")
        save.setObjectName("PrimaryButton")
        save.clicked.connect(self.save)
        footer.addWidget(self.status, 1)
        footer.addWidget(save)
        root.addLayout(footer)

    def _build_appearance_tab(self):
        scroll, _content, layout = _scroll_page()
        card, box = _card("Look and feel", "Choose a comfortable theme. Changes apply after you save.")
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.theme = QComboBox()
        self.theme.addItem("Use Windows setting", "SYSTEM")
        self.theme.addItem("Light", "LIGHT")
        self.theme.addItem("Dark", "DARK")
        self.theme.addItem("Aurora", "AURORA")
        self.color_grade = QComboBox()
        self.color_grade.addItem("Balanced", "NORMAL")
        self.color_grade.addItem("More color", "HIGH")
        self.color_grade.addItem("Bright neon", "NEON")
        form.addRow("Theme", self.theme)
        form.addRow("Colors", self.color_grade)
        box.addLayout(form)
        layout.addWidget(card)

        browser, browser_box = _card(
            "Browser paths",
            "Leave these empty to let the app find Chrome or Edge. Add a path only when automatic detection fails.",
        )
        browser_form = QFormLayout()
        browser_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.chrome = QLineEdit(); self.chrome.setPlaceholderText("Automatic")
        self.edge = QLineEdit(); self.edge.setPlaceholderText("Automatic")
        self.ixbrowser = QLineEdit(); self.ixbrowser.setPlaceholderText("Optional; iX profile work is paused")
        browser_form.addRow("Chrome", self.chrome)
        browser_form.addRow("Edge", self.edge)
        browser_form.addRow("iXBrowser", self.ixbrowser)
        browser_box.addLayout(browser_form)
        layout.addWidget(browser)
        layout.addStretch()
        self.tabs.addTab(scroll, "Appearance & browser")

    def _build_automation_tab(self):
        scroll, _content, layout = _scroll_page()
        card, box = _card("Safe automation defaults", "These values are used when a workflow starts. You can still review each run first.")
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.batch_size = QSpinBox(); self.batch_size.setRange(1, 20)
        self.batch_size.setToolTip("How many account browsers may work at once")
        self.batch_delay = QDoubleSpinBox(); self.batch_delay.setRange(0.5, 2.0)
        self.batch_delay.setDecimals(1); self.batch_delay.setSingleStep(0.5); self.batch_delay.setSuffix(" sec")
        self.batch_delay.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self.batch_delay.setToolTip("Delay between confirmed publish attempts. Enter 0.5 to 2.0 seconds.")
        self.execution_mode = QComboBox()
        self.execution_mode.addItem("Save drafts, set locations, then publish", "DRAFT_PUBLISH")
        self.execution_mode.addItem("Save drafts only", "DRAFTS")
        self.execution_mode.addItem("Prepare for my review", "REVIEW")
        self.execution_mode.addItem("Publish automatically", "AUTOMATIC")
        self.publish_strategy = QComboBox()
        self.publish_strategy.addItem("Publish all together (recommended)", "batch")
        self.publish_strategy.addItem("Publish one by one", "one_by_one")

        self.speed_mode = QComboBox()
        self.speed_mode.addItem("Normal (Recommended)", "normal")
        self.speed_mode.addItem("Super Fast", "super_fast")
        self.speed_mode.addItem("Fast", "fast")
        self.speed_mode.addItem("Slow (Stealth Safe)", "slow")

        self.emulation_mode = QComboBox()
        self.emulation_mode.addItem("Desktop Web (Standard)", "desktop")
        self.emulation_mode.addItem("Mobile Web (Anti-Ban Bypass)", "mobile")

        self.max_actions = QSpinBox(); self.max_actions.setRange(1, 200)
        self.slow_mo = QSpinBox(); self.slow_mo.setRange(0, 2000); self.slow_mo.setSuffix(" ms")
        self.auto_unique_images = QCheckBox("Generate unique image hashes (Auto EXIF strip & micro-jitter)")
        self.turbo_concurrency = QCheckBox("Mass Concurrency Turbo Mode (10+ Browsers / RAM-optimized)")
        self.rotate_fingerprint = QCheckBox("Rotate hardware fingerprint on every run (dynamic GPU & audio/canvas seeds)")
        self.capture_evidence = QCheckBox("Save screenshots when a run fails")
        self.allow_destructive = QCheckBox("Ask me before deleting listings or drafts")
        self.allow_destructive.setChecked(True); self.allow_destructive.setEnabled(False)
        form.addRow("Accounts at once", self.batch_size)
        form.addRow("Publish wait", self.batch_delay)
        form.addRow("Default run", self.execution_mode)
        form.addRow("Publish style", self.publish_strategy)
        form.addRow("Speed profile", self.speed_mode)
        form.addRow("Interface mode", self.emulation_mode)
        form.addRow("Maximum steps", self.max_actions)
        form.addRow("Extra wait per step", self.slow_mo)
        form.addRow("AI Image variation", self.auto_unique_images)
        form.addRow("Mass Concurrency", self.turbo_concurrency)
        form.addRow("Fingerprint rotation", self.rotate_fingerprint)
        form.addRow("Failure proof", self.capture_evidence)
        form.addRow("Delete safety", self.allow_destructive)
        box.addLayout(form)
        layout.addWidget(card)

        proxy, proxy_box = _card("Proxy", "Optional. Open the simple proxy window to add, test, or remove a proxy.")
        proxy_button = QPushButton("Open proxy settings")
        proxy_button.setObjectName("SecondaryButton")
        proxy_button.clicked.connect(self._open_proxy_settings_dialog)
        proxy_box.addWidget(proxy_button, alignment=Qt.AlignLeft)
        layout.addWidget(proxy)
        layout.addStretch()
        self.tabs.addTab(scroll, "Automation")

    def _build_storage_tab(self):
        scroll, _content, layout = _scroll_page()
        card, box = _card(
            "Storage use",
            "Browser profiles keep sign-ins and may grow over time. Clearing cache keeps cookies, saved accounts, drafts, and login sessions.",
        )
        self.storage_text = QLabel("")
        self.storage_text.setWordWrap(True)
        self.storage_text.setObjectName("MutedLabel")
        buttons = QHBoxLayout()
        refresh = QPushButton("Check storage")
        refresh.setObjectName("SecondaryButton")
        refresh.clicked.connect(self.refresh_storage)
        clear = QPushButton("Clear browser cache")
        clear.setObjectName("DangerButton")
        clear.clicked.connect(self.clear_browser_cache)
        buttons.addWidget(refresh); buttons.addWidget(clear); buttons.addStretch()
        box.addWidget(self.storage_text)
        box.addLayout(buttons)
        layout.addWidget(card)

        diagnostics, diagnostics_box = _card("Setup check", "Checks only this app, its browser, storage access, and login-data protection.")
        self.diagnostics_output = QLabel("Click the button to check this computer.")
        self.diagnostics_output.setObjectName("MutedLabel")
        self.diagnostics_output.setWordWrap(True)
        check = QPushButton("Check my setup")
        check.setObjectName("SecondaryButton")
        check.clicked.connect(self.run_system_check)
        diagnostics_box.addWidget(self.diagnostics_output)
        diagnostics_box.addWidget(check, alignment=Qt.AlignLeft)
        layout.addWidget(diagnostics)
        layout.addStretch()
        self.tabs.addTab(scroll, "Storage & checks")

    def _build_notifications_tab(self):
        scroll, _content, layout = _scroll_page()
        card, box = _card(
            "Voice alerts",
            "The app uses a voice already installed in Windows. It never sends alert text to a cloud voice service.",
        )
        self.voice_alerts = QCheckBox("Use voice alerts")
        self.voice_errors = QCheckBox("Speak when an error needs attention")
        self.voice_warnings = QCheckBox("Speak important warnings")
        self.voice_completion = QCheckBox("Speak when all selected work is finished")
        self.voice_volume = QSpinBox()
        self.voice_volume.setRange(0, 100)
        self.voice_volume.setSuffix("%")
        for widget in (self.voice_alerts, self.voice_errors, self.voice_warnings, self.voice_completion):
            box.addWidget(widget)
        volume_row = QFormLayout()
        volume_row.addRow("Volume", self.voice_volume)
        box.addLayout(volume_row)
        test_voice = QPushButton("Test voice")
        test_voice.setObjectName("SecondaryButton")
        test_voice.clicked.connect(self._test_voice)
        box.addWidget(test_voice, alignment=Qt.AlignLeft)
        layout.addWidget(card)

        wh_card, wh_box = _card(
            "📱 Real-Time Mobile Push Alerts (Telegram & Discord)",
            "Receive instant notifications on your phone when accounts encounter 2FA/checkpoints, rate limits, high-intent buyer leads, or complete batch runs.",
        )
        self.enable_webhook_alerts = QCheckBox("Enable Mobile Push Alerts")
        self.telegram_bot_token = QLineEdit()
        self.telegram_bot_token.setPlaceholderText("e.g. 123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ")
        self.telegram_chat_id = QLineEdit()
        self.telegram_chat_id.setPlaceholderText("e.g. 987654321 or @your_channel")
        self.discord_webhook_url = QLineEdit()
        self.discord_webhook_url.setPlaceholderText("https://discord.com/api/webhooks/...")

        wh_form = QFormLayout()
        wh_form.addRow(self.enable_webhook_alerts)
        wh_form.addRow("Telegram Bot Token", self.telegram_bot_token)
        wh_form.addRow("Telegram Chat ID", self.telegram_chat_id)
        wh_form.addRow("Discord Webhook URL", self.discord_webhook_url)
        wh_box.addLayout(wh_form)

        test_wh_btn = QPushButton("Send Test Alert to Phone")
        test_wh_btn.setObjectName("SecondaryButton")
        test_wh_btn.clicked.connect(self._test_webhooks)
        wh_box.addWidget(test_wh_btn, alignment=Qt.AlignLeft)
        layout.addWidget(wh_card)

        layout.addStretch()
        self.tabs.addTab(scroll, "Notifications")

    def _build_help_tab(self):
        scroll, _content, layout = _scroll_page()
        card, box = _card("Help and policies", "Read the simple guides or contact a real person when you are stuck.")
        row = QHBoxLayout()
        about = QPushButton("About")
        privacy = QPushButton("Privacy and policies")
        support = QPushButton("Contact support")
        for button in (about, privacy, support):
            button.setObjectName("SecondaryButton")
            row.addWidget(button)
        row.addStretch()
        about.clicked.connect(lambda: LegalDialog("About", ABOUT_TEXT, self).exec())
        privacy.clicked.connect(lambda: LegalDialog("Privacy and policies", PRIVACY_TEXT, self).exec())
        support.clicked.connect(self._open_support)
        box.addLayout(row)
        layout.addWidget(card)
        layout.addStretch()
        self.tabs.addTab(scroll, "Help & privacy")

    def _open_proxy_settings_dialog(self):
        from PySide6.QtWidgets import QDialog
        from fbmarketsuite.ui.core.proxy_settings_dialog import ProxySettingsDialog
        dialog = ProxySettingsDialog(self)
        if dialog.exec() == QDialog.Accepted:
            self.status.setText("Proxy settings saved.")

    def _test_voice(self):
        # Save the current notification controls first so the spoken test uses
        # the volume the user can see on this screen.
        SettingsStorage.save_settings({
            "voice_alerts": self.voice_alerts.isChecked(),
            "voice_errors": self.voice_errors.isChecked(),
            "voice_warnings": self.voice_warnings.isChecked(),
            "voice_completion": self.voice_completion.isChecked(),
            "voice_volume": self.voice_volume.value(),
        })
        service = VoiceAlertService.get_instance()
        if service.test_voice():
            self.status.setObjectName("SuccessMessageLabel")
            self.status.setText("Voice test started. Check your Windows sound volume if you cannot hear it.")
        else:
            self.status.setObjectName("ErrorLabel")
            self.status.setText("Windows did not provide a voice. Install a Windows speech voice, then restart the app.")
        self.status.style().unpolish(self.status); self.status.style().polish(self.status)

    def _test_webhooks(self):
        SettingsStorage.save_settings({
            "enable_webhook_alerts": self.enable_webhook_alerts.isChecked(),
            "telegram_bot_token": self.telegram_bot_token.text().strip(),
            "telegram_chat_id": self.telegram_chat_id.text().strip(),
            "discord_webhook_url": self.discord_webhook_url.text().strip(),
        })
        from fbmarketsuite.services.webhook_notification_service import WebhookNotificationService
        WebhookNotificationService.notify(
            "TEST",
            "Lashary Sentinel Connected",
            "Real-time mobile push sentinel is active! You will receive instant alerts for checkpoints, leads, and batch completions.",
            async_dispatch=False,
        )
        QMessageBox.information(self, "Alert Dispatched", "Test alert dispatched! Check your Telegram or Discord.")

    def _open_support(self):
        parent = self.parent()
        while parent is not None and not hasattr(parent, "_open_support_center"):
            parent = parent.parent()
        if parent is not None:
            parent._open_support_center()
        else:
            self.status.setObjectName("ErrorLabel")
            self.status.setText("Support could not open here. Use Contact & Support in the left menu.")

    def load(self):
        settings = SettingsStorage.load_settings()
        self.theme.setCurrentIndex(max(0, self.theme.findData(settings.get("theme", "SYSTEM"))))
        self.color_grade.setCurrentIndex(max(0, self.color_grade.findData(settings.get("color_grade", "NORMAL"))))
        self.chrome.setText(settings.get("custom_chrome_path", ""))
        self.edge.setText(settings.get("custom_edge_path", ""))
        self.ixbrowser.setText(settings.get("custom_ixbrowser_path", ""))
        self.batch_size.setValue(int(settings.get("batch_size", 3)))
        delay = float(settings.get("batch_delay_seconds", 0.0) or 0.0)
        self.batch_delay.setValue(max(0.5, min(2.0, delay)))
        self.execution_mode.setCurrentIndex(max(0, self.execution_mode.findData(settings.get("automation_execution_mode", "DRAFT_PUBLISH"))))
        self.publish_strategy.setCurrentIndex(max(0, self.publish_strategy.findData(settings.get("publish_strategy", "batch"))))
        self.speed_mode.setCurrentIndex(max(0, self.speed_mode.findData(settings.get("speed_mode", "normal"))))
        self.emulation_mode.setCurrentIndex(max(0, self.emulation_mode.findData(settings.get("emulation_mode", "desktop"))))
        self.auto_unique_images.setChecked(bool(settings.get("auto_unique_images", True)))
        self.turbo_concurrency.setChecked(bool(settings.get("turbo_concurrency", False)))
        self.rotate_fingerprint.setChecked(bool(settings.get("rotate_fingerprint_per_run", False)))
        self.max_actions.setValue(int(settings.get("automation_max_actions", 10)))
        self.slow_mo.setValue(int(settings.get("automation_slow_mo_ms", 250)))
        self.capture_evidence.setChecked(bool(settings.get("capture_automation_evidence", True)))
        self.voice_alerts.setChecked(bool(settings.get("voice_alerts", True)))
        self.voice_errors.setChecked(bool(settings.get("voice_errors", True)))
        self.voice_warnings.setChecked(bool(settings.get("voice_warnings", True)))
        self.voice_completion.setChecked(bool(settings.get("voice_completion", True)))
        self.voice_volume.setValue(int(settings.get("voice_volume", 80)))
        self.enable_webhook_alerts.setChecked(bool(settings.get("enable_webhook_alerts", False)))
        self.telegram_bot_token.setText(str(settings.get("telegram_bot_token", "")))
        self.telegram_chat_id.setText(str(settings.get("telegram_chat_id", "")))
        self.discord_webhook_url.setText(str(settings.get("discord_webhook_url", "")))
        self.refresh_storage()

    def save(self):
        settings = {
            "theme": self.theme.currentData(), "color_grade": self.color_grade.currentData(),
            "custom_chrome_path": self.chrome.text().strip(), "custom_edge_path": self.edge.text().strip(),
            "custom_ixbrowser_path": self.ixbrowser.text().strip(), "batch_size": self.batch_size.value(),
            "batch_delay_seconds": self.batch_delay.value(), "automation_execution_mode": self.execution_mode.currentData(),
            "publish_strategy": self.publish_strategy.currentData(),
            "speed_mode": self.speed_mode.currentData(), "emulation_mode": self.emulation_mode.currentData(),
            "auto_unique_images": self.auto_unique_images.isChecked(), "turbo_concurrency": self.turbo_concurrency.isChecked(),
            "rotate_fingerprint_per_run": self.rotate_fingerprint.isChecked(),
            "automation_max_actions": self.max_actions.value(), "automation_slow_mo_ms": self.slow_mo.value(),
            "allow_destructive_automation": True, "capture_automation_evidence": self.capture_evidence.isChecked(),
            "voice_alerts": self.voice_alerts.isChecked(), "voice_errors": self.voice_errors.isChecked(),
            "voice_warnings": self.voice_warnings.isChecked(), "voice_completion": self.voice_completion.isChecked(),
            "voice_volume": self.voice_volume.value(),
            "enable_webhook_alerts": self.enable_webhook_alerts.isChecked(),
            "telegram_bot_token": self.telegram_bot_token.text().strip(),
            "telegram_chat_id": self.telegram_chat_id.text().strip(),
            "discord_webhook_url": self.discord_webhook_url.text().strip(),
        }
        ok = SettingsStorage.save_settings(settings)
        self.status.setObjectName("SuccessMessageLabel" if ok else "ErrorLabel")
        self.status.setText("Changes saved." if ok else "Changes were not saved. Check the app log or storage permission.")
        self.status.style().unpolish(self.status); self.status.style().polish(self.status)
        if ok:
            ThemeManager.get_instance().set_mode(QApplication.instance(), ThemeMode(settings["theme"]))
            ThemeManager.get_instance().set_color_grade(QApplication.instance(), settings["color_grade"])

    def refresh_storage(self):
        report = StorageMaintenance.report()
        self.storage_text.setText(
            f"Total: {StorageReport.display_size(report.total_bytes)}   •   "
            f"Browser profiles: {StorageReport.display_size(report.profiles_bytes)}   •   "
            f"Failure screenshots: {StorageReport.display_size(report.evidence_bytes)}   •   "
            f"Logs: {StorageReport.display_size(report.logs_bytes)}\n"
            f"Old temporary files: {report.temporary_files}"
        )

    def clear_browser_cache(self):
        answer = QMessageBox.question(
            self, "Clear browser cache?",
            "Close account browser windows first. This removes only files the browser can rebuild.\n\nSaved accounts, cookies, login sessions, drafts, and listing data will stay.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        files, freed = StorageMaintenance.clear_browser_caches()
        self.status.setObjectName("SuccessMessageLabel")
        self.status.setText(f"Cache cleaned: {files} files removed, {StorageReport.display_size(freed)} freed.")
        self.refresh_storage()

    def run_system_check(self):
        lines = []
        for result in SystemDiagnostics.run():
            state = "Ready" if result.passed else ("Optional" if not result.required else "Fix needed")
            lines.append(f"{state}: {result.name} — {result.message}")
        self.diagnostics_output.setText("\n".join(lines))
