import os
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QApplication

from fbmarketsuite.bridge.app_bridge import AppBridge
from fbmarketsuite.constants import (
    PRIMARY_SUPPORT_NAME,
    SECONDARY_SUPPORT_NAME,
    SECONDARY_SUPPORT_WHATSAPP_BASE_URL,
    SECONDARY_SUPPORT_WHATSAPP_DISPLAY,
    SUPPORT_WHATSAPP_BASE_URL,
    SUPPORT_WHATSAPP_DISPLAY,
)
from fbmarketsuite.ui.shell.qml_shell import QmlMainShell


def _app():
    return QApplication.instance() or QApplication([])


def test_qml_support_uses_two_legacy_contacts_and_independent_destinations():
    _app()
    bridge = AppBridge()
    contacts = bridge.supportContacts
    assert [(row["name"], row["number"]) for row in contacts] == [
        (PRIMARY_SUPPORT_NAME, SUPPORT_WHATSAPP_DISPLAY),
        (SECONDARY_SUPPORT_NAME, SECONDARY_SUPPORT_WHATSAPP_DISPLAY),
    ]

    with patch("fbmarketsuite.bridge.app_bridge.QDesktopServices.openUrl") as opener:
        bridge.contactSupportPerson("primary")
        primary_url = opener.call_args.args[0].toString()
        bridge.contactSupportPerson("secondary")
        secondary_url = opener.call_args.args[0].toString()
    assert primary_url.startswith(SUPPORT_WHATSAPP_BASE_URL)
    assert secondary_url.startswith(SECONDARY_SUPPORT_WHATSAPP_BASE_URL)
    assert primary_url != secondary_url


def test_copy_actions_copy_the_selected_number_and_use_qml_toast_signal():
    app = _app()
    bridge = AppBridge()
    notices = []
    bridge.toastRequested.connect(lambda kind, message: notices.append((kind, message)))

    bridge.copySupportNumber("primary")
    assert app.clipboard().text() == SUPPORT_WHATSAPP_DISPLAY
    bridge.copySupportNumber("secondary")
    assert app.clipboard().text() == SECONDARY_SUPPORT_WHATSAPP_DISPLAY
    assert notices == [
        ("success", "Phone number copied"),
        ("success", "Phone number copied"),
    ]


def test_support_cards_reorder_responsively():
    app = _app()
    shell = QmlMainShell()
    root = shell.quick.rootObject()
    pages_val = root.property("pages")
    pages = pages_val.toVariant() if hasattr(pages_val, "toVariant") else (pages_val or [])
    support_index = next((i for i, p in enumerate(pages) if "Support" in (p.get("title") if isinstance(p, dict) else "")), 11)
    root.setProperty("pageIndex", support_index)

    shell.resize(1280, 720)
    shell.show()
    app.processEvents()
    page = root.findChild(QObject, "supportPage")
    secondary = root.findChild(QObject, "supportCard_secondary")
    primary = root.findChild(QObject, "supportCard_primary")
    assert page is not None and secondary is not None and primary is not None
    assert page.property("compactContacts") is False
    assert secondary.property("x") < primary.property("x")

    shell.setMinimumSize(0, 0)
    shell.resize(700, 640)
    app.processEvents()
    assert page.property("compactContacts") is True
    assert primary.property("y") < secondary.property("y")
    shell.close()


def test_shared_inputs_use_semantic_contrast_and_selection_tokens():
    qml = Path("src/fbmarketsuite/qml")
    theme = (qml / "theme" / "Theme.qml").read_text(encoding="utf-8")
    field = (qml / "components" / "AppTextField.qml").read_text(encoding="utf-8")
    combo = (qml / "components" / "AppComboBox.qml").read_text(encoding="utf-8")
    spin = (qml / "components" / "AppSpinBox.qml").read_text(encoding="utf-8")
    search = (qml / "components" / "CommandPalette.qml").read_text(encoding="utf-8")

    for token in (
        "inputBackground",
        "inputBackgroundHover",
        "inputBackgroundFocus",
        "inputBorder",
        "inputBorderHover",
        "inputBorderFocus",
        "inputText",
        "inputPlaceholder",
        "inputSelection",
    ):
        assert token in theme
    assert "selectByMouse: true" in field
    assert "Theme.inputSelection" in field
    assert "Theme.inputBackgroundFocus" in field
    assert "selectByMouse: root.editable" in combo
    assert "Theme.inputBackground" in combo
    assert "Theme.inputBackground" in spin
    assert "selectByMouse: true" in search
    assert "Theme.inputBackground" in search
