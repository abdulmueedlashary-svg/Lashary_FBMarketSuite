"""Marketplace account profile management UI."""

from uuid import uuid4

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage


class AccountDialog(QDialog):
    def __init__(self, account: MarketplaceAccount | None = None, parent=None):
        super().__init__(parent)
        self.account = account
        self.setWindowTitle("Edit marketplace account" if account else "Add marketplace account")
        self.setMinimumSize(540, 580)
        self.resize(560, 640)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(14)

        intro = QLabel("Create an isolated local browser profile. Passwords and cookies are encrypted on this Windows account.")
        intro.setObjectName("MutedLabel")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)

        scroll_content = QWidget()
        form = QFormLayout(scroll_content)
        form.setContentsMargins(4, 4, 8, 4)
        form.setSpacing(14)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)

        self.name = QLineEdit(account.name if account else "")
        self.name.setPlaceholderText("e.g. Main Marketplace Account")
        self.name.setMinimumHeight(34)
        self.sub_name = QLineEdit(account.sub_name if account else "Default")
        self.sub_name.setMinimumHeight(34)
        self.group = QComboBox()
        self.group.setEditable(True)
        self.group.addItems(AutomationWorkspaceStorage.list_account_groups())
        group_name = account.group_name if account else "Default Group"
        group_index = self.group.findText(group_name)
        self.group.setCurrentIndex(group_index if group_index >= 0 else 0)
        if group_index < 0:
            self.group.setCurrentText(group_name)
        self.group.setMinimumHeight(34)
        self.login_method = QComboBox()
        self.login_method.addItem("Choose automatically (recommended)", "auto")
        self.login_method.addItem("Use saved browser sign-in", "browser")
        self.login_method.addItem("Use imported cookies", "cookies")
        self.login_method.addItem("Use email or phone and password", "credentials")
        self.login_method.setMinimumHeight(34)
        if account:
            index = self.login_method.findData(account.login_method)
            self.login_method.setCurrentIndex(max(0, index))
        self.browser = QComboBox()
        self.browser.addItem("Automatic (Chrome → Edge)", "auto")
        self.browser.addItem("Google Chrome", "chrome")
        self.browser.addItem("Microsoft Edge", "edge")
        self.browser.addItem("iXBrowser profile", "ixbrowser")
        self.browser.addItem("Manual executable", "manual")
        self.browser.setMinimumHeight(34)
        if account:
            browser_index = self.browser.findData(account.preferred_browser)
            self.browser.setCurrentIndex(max(0, browser_index))
        self.username = QLineEdit(account.username or "" if account else "")
        self.username.setPlaceholderText("Email or phone (optional)")
        self.username.setMinimumHeight(34)
        self.password = QLineEdit(account.password or "" if account else "")
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("Optional — encrypted locally")
        self.password.setMinimumHeight(34)
        self.cookies = QTextEdit(account.cookies_json or "" if account else "")
        self.cookies.setPlaceholderText("Optional cookie JSON or Netscape string")
        self.cookies.setMinimumHeight(80)
        self.login_help = QLabel("")
        self.login_help.setObjectName("InfoPill")
        self.login_help.setWordWrap(True)
        self.cookie_status = QLabel("Paste cookies or import a file. The app will check them before saving.")
        self.cookie_status.setObjectName("MutedLabel")
        self.cookie_status.setWordWrap(True)
        self.cookies.textChanged.connect(self._update_login_help)
        self.login_method.currentIndexChanged.connect(self._update_login_help)

        cookie_row = QHBoxLayout()
        cookie_label = QLabel("Cookies")
        import_cookie_btn = QPushButton("Import cookie file")
        import_cookie_btn.setObjectName("SecondaryButton")
        import_cookie_btn.clicked.connect(self._import_cookie_file)
        cookie_row.addWidget(cookie_label)
        cookie_row.addStretch()
        cookie_row.addWidget(import_cookie_btn)

        form.addRow("Profile name", self.name)
        form.addRow("Short label", self.sub_name)
        form.addRow("Account group", self.group)
        form.addRow("How to sign in", self.login_method)
        form.addRow(self.login_help)
        form.addRow("Browser", self.browser)
        form.addRow("Email or phone", self.username)
        form.addRow("Password", self.password)
        form.addRow(cookie_row)
        form.addRow(self.cookies)
        form.addRow(self.cookie_status)

        scroll.setWidget(scroll_content)
        layout.addWidget(scroll, 1)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        save_btn = buttons.button(QDialogButtonBox.Save)
        cancel_btn = buttons.button(QDialogButtonBox.Cancel)
        if save_btn:
            save_btn.setObjectName("PrimaryButton")
            save_btn.setMinimumHeight(36)
        if cancel_btn:
            cancel_btn.setObjectName("SecondaryButton")
            cancel_btn.setMinimumHeight(36)

        buttons.accepted.connect(self._validate)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._update_login_help()

    def _import_cookie_file(self):
        from pathlib import Path
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Import Cookies File", "", "Cookie Files (*.json *.txt *.cookie);;All Files (*)"
        )
        if file_path:
            try:
                content = Path(file_path).read_text(encoding="utf-8").strip()
                self.cookies.setPlainText(content)
            except Exception as exc:
                QMessageBox.warning(self, "Import Error", f"Could not read cookie file: {exc}")

    def _update_login_help(self):
        method = self.login_method.currentData()
        if method == "auto":
            self.login_help.setText("The app will use cookies first, then login details, then your saved browser sign-in.")
        elif method == "cookies":
            self.login_help.setText("Cookies can sign in without typing a password. Import only cookies from your own account.")
        elif method == "credentials":
            self.login_help.setText("The app fills the normal Facebook login form. You must complete any code, CAPTCHA, or security check.")
        else:
            self.login_help.setText("Open the private browser profile and sign in yourself once. The profile keeps that session.")
        raw = self.cookies.toPlainText().strip()
        if raw:
            ok, message, _count, _c_user = BrowserProfileService.inspect_cookies_payload(raw)
            self.cookie_status.setObjectName("SuccessMessageLabel" if ok else "ErrorLabel")
            self.cookie_status.setText(message)
        else:
            self.cookie_status.setObjectName("MutedLabel")
            self.cookie_status.setText("No cookies added. This is fine when you use login details or a saved browser sign-in.")
        self.cookie_status.style().unpolish(self.cookie_status)
        self.cookie_status.style().polish(self.cookie_status)

    def _validate(self):
        if not self.name.text().strip():
            QMessageBox.warning(self, "Profile name required", "Enter a name for this account profile.")
            return
        method = self.login_method.currentData()
        if method == "credentials" and (not self.username.text().strip() or not self.password.text()):
            QMessageBox.warning(self, "Login details needed", "Enter both the email or phone and the password.")
            return
        if method == "cookies":
            ok, message, _count, _c_user = BrowserProfileService.inspect_cookies_payload(self.cookies.toPlainText())
            if not ok:
                QMessageBox.warning(self, "Cookies need attention", message)
                return
        self.accept()

    def result_account(self) -> MarketplaceAccount:
        account = self.account or MarketplaceAccount(id=uuid4().hex, name=self.name.text().strip())
        account.name = self.name.text().strip()
        account.sub_name = self.sub_name.text().strip() or "Default"
        account.group_name = self.group.currentText().strip() or "Default Group"
        AutomationWorkspaceStorage.create_account_group(account.group_name)
        account.login_method = self.login_method.currentData()
        account.preferred_browser = self.browser.currentData()
        # iX profile matching is intentionally left unchanged in this release.
        account.username = self.username.text().strip() or None
        account.password = self.password.text() or None
        account.cookies_json = self.cookies.toPlainText().strip() or None
        _ok, _message, _count, c_user = BrowserProfileService.inspect_cookies_payload(account.cookies_json)
        account.c_user = c_user
        account.status = "Ready"
        return account


class AccountManagerPage(QWidget):
    accounts_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.accounts: list[MarketplaceAccount] = []
        self._setup_ui()
        self.refresh()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(14)

        title = QLabel("Marketplace Accounts")
        title.setObjectName("HeaderLabel")
        subtitle = QLabel("Manage isolated browser profiles and optional saved login data.")
        subtitle.setObjectName("SubHeaderLabel")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        search_row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search name, group, or username")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._render)
        self.add_btn = QPushButton("+ Add account")
        self.add_btn.setObjectName("PrimaryButton")
        self.add_btn.clicked.connect(self.add_account)
        edit_button = QPushButton("Edit")
        edit_button.setObjectName("SecondaryButton")
        edit_button.clicked.connect(self.edit_account)
        delete_button = QPushButton("Remove")
        delete_button.setObjectName("DangerButton")
        delete_button.clicked.connect(self.remove_account)
        launch_button = QPushButton("Open automatically")
        launch_button.setObjectName("PrimaryButton")
        launch_button.clicked.connect(self.launch_selected)
        manual_button = QPushButton("Choose manually")
        manual_button.setObjectName("SecondaryButton")
        manual_button.clicked.connect(self.launch_selected_manually)
        batch_button = QPushButton("Open selected batch")
        batch_button.setObjectName("SecondaryButton")
        batch_button.clicked.connect(self.launch_selected_batch)
        self.batch_delay = QSpinBox()
        self.batch_delay.setRange(1, 30)
        self.batch_delay.setValue(2)
        self.batch_delay.setSuffix(" sec")
        self.batch_delay.setToolTip("Delay between opening isolated profiles")
        search_row.addWidget(self.search, 1)
        search_row.addWidget(self.add_btn)
        layout.addLayout(search_row)

        actions = QGridLayout()
        actions.setHorizontalSpacing(8)
        actions.setVerticalSpacing(8)
        actions.addWidget(edit_button, 0, 0)
        actions.addWidget(delete_button, 0, 1)
        actions.addWidget(launch_button, 0, 2)
        actions.addWidget(manual_button, 0, 3)
        actions.addWidget(QLabel("Wait between accounts"), 1, 0)
        actions.addWidget(self.batch_delay, 1, 1)
        actions.addWidget(batch_button, 1, 2, 1, 2)
        actions.setColumnStretch(4, 1)
        layout.addLayout(actions)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Account", "Label", "Group", "Sign in", "Browser", "Status"])
        self.table.horizontalHeader().setMinimumSectionSize(70)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.doubleClicked.connect(self.edit_account)
        layout.addWidget(self.table, 1)

        self.message = QLabel("")
        self.message.setObjectName("MutedLabel")
        layout.addWidget(self.message)

    def refresh(self):
        self.accounts = AccountStorage.load_accounts()
        self._render()

    def _render(self):
        query = self.search.text().strip().lower() if hasattr(self, "search") else ""
        visible = [
            account for account in self.accounts
            if not query or query in " ".join((account.name, account.sub_name, account.group_name, account.username or "")).lower()
        ]
        self.table.setRowCount(len(visible))
        for row, account in enumerate(visible):
            browser_label = "iXBrowser" if account.preferred_browser == "ixbrowser" else account.preferred_browser.title()
            values = (
                account.name,
                account.sub_name,
                account.group_name,
                account.login_method.title(),
                browser_label,
                account.status,
            )
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setData(Qt.UserRole, account.id)
                item.setToolTip(value)
                self.table.setItem(row, col, item)
        self.message.setText(f"{len(visible)} account profile(s)")

    def _selected_account(self) -> MarketplaceAccount | None:
        row = self.table.currentRow()
        if row < 0 or not self.table.item(row, 0):
            self.message.setText("Select an account first.")
            return None
        account_id = self.table.item(row, 0).data(Qt.UserRole)
        return next((account for account in self.accounts if account.id == account_id), None)

    def _selected_accounts(self) -> list[MarketplaceAccount]:
        selected_ids = {
            self.table.item(index.row(), 0).data(Qt.UserRole)
            for index in self.table.selectionModel().selectedRows()
            if self.table.item(index.row(), 0)
        }
        return [account for account in self.accounts if account.id in selected_ids]

    def add_account(self):
        dialog = AccountDialog(parent=self)
        if dialog.exec() == QDialog.Accepted:
            account = dialog.result_account()
            BrowserProfileService.ensure_profile_dir(account)
            AccountStorage.add_account(account)
            self.refresh()
            self.accounts_changed.emit()
            self.message.setText(f"Added {account.name}.")

    def edit_account(self, *_args):
        account = self._selected_account()
        if not account:
            return
        dialog = AccountDialog(account, self)
        if dialog.exec() == QDialog.Accepted:
            AccountStorage.update_account(dialog.result_account())
            self.refresh()
            self.accounts_changed.emit()
            self.message.setText("Account updated.")

    def remove_account(self):
        account = self._selected_account()
        if not account:
            return
        answer = QMessageBox.question(
            self,
            "Remove account",
            f"Remove {account.name} from the app?\n\nIts browser profile folder will be kept for safety.",
        )
        if answer == QMessageBox.Yes:
            AccountStorage.delete_account(account.id)
            self.refresh()
            self.accounts_changed.emit()
            self.message.setText("Account removed. Browser data was not deleted.")

    def launch_selected(self):
        account = self._selected_account()
        if not account:
            return
        ok, message = BrowserProfileService.launch(account)
        if ok:
            AccountStorage.update_account(account)
        elif account.preferred_browser != "ixbrowser":
            answer = QMessageBox.question(
                self,
                "Automatic launch unavailable",
                f"{message}\n\nWould you like to choose the browser executable manually?",
            )
            if answer == QMessageBox.Yes:
                self.launch_selected_manually(account)
                return
        self.message.setObjectName("SuccessMessageLabel" if ok else "ErrorLabel")
        self.message.style().unpolish(self.message)
        self.message.style().polish(self.message)
        self.message.setText(message)

    def launch_selected_batch(self):
        accounts = self._selected_accounts()
        if not accounts:
            self.message.setText("Select one or more account rows first.")
            return
        delay_ms = self.batch_delay.value() * 1000
        self.message.setObjectName("SuccessMessageLabel")
        self.message.style().unpolish(self.message)
        self.message.style().polish(self.message)
        self.message.setText(f"Opening {len(accounts)} isolated profile(s) with a {self.batch_delay.value()} second delay.")
        for index, account in enumerate(accounts):
            QTimer.singleShot(index * delay_ms, lambda item=account: self._launch_batch_account(item))

    def _launch_batch_account(self, account: MarketplaceAccount):
        ok, message = BrowserProfileService.launch(account)
        account.status = "Opened" if ok else "Launch failed"
        AccountStorage.update_account(account)
        self.refresh()
        self.message.setObjectName("SuccessMessageLabel" if ok else "ErrorLabel")
        self.message.style().unpolish(self.message)
        self.message.style().polish(self.message)
        self.message.setText(message)

    def launch_selected_manually(self, account: MarketplaceAccount | None = None):
        if not isinstance(account, MarketplaceAccount):
            account = self._selected_account()
        if not account:
            return
        initial = account.browser_path or ""
        executable, _ = QFileDialog.getOpenFileName(
            self,
            "Choose Chrome, Edge, iXBrowser, or another Chromium browser",
            initial,
            "Applications (*.exe)",
        )
        if not executable:
            return
        ok, message = BrowserProfileService.launch_manual(account, executable)
        if ok:
            AccountStorage.update_account(account)
            self.refresh()
        self.message.setObjectName("SuccessMessageLabel" if ok else "ErrorLabel")
        self.message.style().unpolish(self.message)
        self.message.style().polish(self.message)
        self.message.setText(message)
