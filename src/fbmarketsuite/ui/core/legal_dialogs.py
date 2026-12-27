"""Built-in product information and privacy notices."""

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QTextBrowser, QVBoxLayout

from fbmarketsuite.constants import (
    APP_NAME,
    APP_VERSION,
    DEVELOPER_NAMES,
    DISCLAIMER_TEXT,
    SUPPORT_EMAIL,
)


ABOUT_TEXT = f"""# {APP_NAME} v{APP_VERSION}

Marketplace productivity workspace with isolated browser profiles, reusable listing data,
review-first automation, job history, and system-readiness checks.

**Developers:** {DEVELOPER_NAMES}  
**Support:** {SUPPORT_EMAIL}

{DISCLAIMER_TEXT}

The v1.0 account system uses Firebase Authentication and Firestore on the Spark architecture.
Account activation and device approvals are performed manually by support; v1.0 does not call
Cloud Functions.
"""


PRIVACY_TEXT = f"""# Privacy Policy — {APP_NAME}

**Effective:** 9 August 2026

## Information used

- Firebase stores your sign-in identity, verification state, selected plan, account status,
  seat limit, and approved one-way device IDs.
- Messages you deliberately send through Talk to Support are stored under your private Firebase
  support thread so you can see the conversation again on your next sign-in.
- Your marketplace profile labels, browser choices, listing drafts, images paths, settings,
  job history, and evidence screenshots stay in the app data folder on your Windows PC.
- Optional passwords and imported cookies are protected with Windows DPAPI for the current
  Windows user. Avoid importing credentials when an isolated browser profile is already signed in.

## Automation and third parties

The app opens Facebook pages you select. Facebook receives normal browser traffic and remains
subject to its own terms and privacy policy. Review mode does not submit the final external action.
Automatic mode can submit actions only after you explicitly select it and confirm where required.

## Device identification

The app derives an `LFM-...` identifier by applying a one-way SHA-256 hash to a Windows machine
identifier and an app-specific namespace. The raw machine identifier is not uploaded by this app.

## Control and retention

You can remove saved marketplace accounts, drafts, job history, evidence files, and isolated
browser profiles from this computer. Contact **{SUPPORT_EMAIL}** to request deletion of support
messages, help with the Firebase account record, or an approved-device reset.

## Security and limitations

The app does not disable Windows Defender or bypass SmartScreen. A production installer should be
signed by a trusted publisher. No software can guarantee uninterrupted operation when a third-party
website changes its interface.

{DISCLAIMER_TEXT}
"""


class LegalDialog(QDialog):
    def __init__(self, title: str, text: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(620, 480)
        self.resize(760, 600)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        heading = QLabel(title)
        heading.setObjectName("HeaderLabel")
        viewer = QTextBrowser()
        viewer.setOpenExternalLinks(True)
        viewer.setMarkdown(text)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        close_btn = buttons.button(QDialogButtonBox.Close)
        if close_btn:
            close_btn.setObjectName("SecondaryButton")
            close_btn.setMinimumHeight(36)
        buttons.rejected.connect(self.reject)
        layout.addWidget(heading)
        layout.addWidget(viewer, 1)
        layout.addWidget(buttons)
