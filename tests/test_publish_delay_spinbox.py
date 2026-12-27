import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

from PySide6.QtCore import QObject, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlComponent
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QTest


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from fbmarketsuite.automation.runner import MarketplaceAutomationRunner
from fbmarketsuite.storage.settings_storage import SettingsStorage


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture()
def delay_spinbox(qapp):
    components_url = QUrl.fromLocalFile(
        str(SRC_ROOT / "fbmarketsuite" / "qml" / "components")
    ).toString()
    qml = f'''
import QtQuick 2.15
import QtQuick.Controls 2.15
import "{components_url}" as Components

Components.AppSpinBox {{
    width: 280
    height: 42
    from: 5
    to: 20
    stepSize: 1
    value: 15
    validator: DoubleValidator {{
        bottom: 0.5
        top: 2.0
        decimals: 1
        notation: DoubleValidator.StandardNotation
    }}
    textFromValue: function(value) {{
        return (value / 10).toFixed(1) + " seconds"
    }}
    valueFromText: function(text) {{
        var cleaned = String(text).replace(/[^0-9.,-]/g, "").replace(",", ".")
        if (cleaned === "" || cleaned === "-" || cleaned === ".")
            return NaN
        var parsed = Number(cleaned)
        return isNaN(parsed) ? NaN : Math.round(parsed * 10)
    }}
}}
'''
    view = QQuickView()
    component = QQmlComponent(view.engine())
    component.setData(qml.encode("utf-8"), QUrl())
    if component.isError():
        pytest.fail("\n".join(error.toString() for error in component.errors()))
    root = component.create()
    if root is None:
        pytest.fail("\n".join(error.toString() for error in component.errors()))
    view.setContent(QUrl(), component, root)
    view.resize(280, 42)
    view.show()
    qapp.processEvents()
    yield view, root
    view.close()
    root.deleteLater()
    qapp.processEvents()


def _click(view, x):
    QTest.mouseClick(view, Qt.LeftButton, Qt.NoModifier, QPoint(x, 21))
    QGuiApplication.processEvents()


def _click_item(view, item):
    center = item.mapToScene(QPointF(item.property("width") / 2, item.property("height") / 2))
    QTest.mouseClick(
        view,
        Qt.LeftButton,
        Qt.NoModifier,
        QPoint(round(center.x()), round(center.y())),
    )
    QGuiApplication.processEvents()


def _editor(root):
    editor = root.findChild(QObject, "appSpinBoxEditor")
    assert editor is not None
    return editor


def test_minus_and_plus_clicks_use_existing_tenth_step(delay_spinbox):
    view, root = delay_spinbox
    down = root.findChild(QObject, "appSpinBoxDownIndicator")
    up = root.findChild(QObject, "appSpinBoxUpIndicator")
    assert root.property("value") == 15
    _click_item(view, down)
    assert root.property("value") == 14
    _click_item(view, down)
    assert root.property("value") == 13
    _click_item(view, up)
    assert root.property("value") == 14
    _click_item(view, up)
    assert root.property("value") == 15


def test_minimum_and_maximum_are_clamped_and_indicators_disable(delay_spinbox):
    view, root = delay_spinbox
    down = root.findChild(QObject, "appSpinBoxDownIndicator")
    up = root.findChild(QObject, "appSpinBoxUpIndicator")
    root.setProperty("value", 5)
    QGuiApplication.processEvents()
    assert down.property("enabled") is False
    _click_item(view, down)
    assert root.property("value") == 5

    root.setProperty("value", 20)
    QGuiApplication.processEvents()
    assert up.property("enabled") is False
    _click_item(view, up)
    assert root.property("value") == 20


def test_mouse_editor_supports_ctrl_a_text_entry_enter_and_arrows(delay_spinbox):
    view, root = delay_spinbox
    editor = _editor(root)
    _click(view, 90)
    assert editor.property("activeFocus") is True
    assert editor.property("selectByMouse") is True
    QTest.keyClick(view, Qt.Key_A, Qt.ControlModifier)
    QTest.keyClick(view, Qt.Key_1)
    QTest.keyClick(view, Qt.Key_Period)
    QTest.keyClick(view, Qt.Key_9)
    QTest.keyClick(view, Qt.Key_Backspace)
    QTest.keyClick(view, Qt.Key_8)
    QTest.keyClick(view, Qt.Key_Return)
    QGuiApplication.processEvents()
    assert root.property("value") == 18
    assert editor.property("text") == "1.8 seconds"

    QTest.keyClick(view, Qt.Key_Down)
    assert root.property("value") == 17
    QTest.keyClick(view, Qt.Key_Up)
    assert root.property("value") == 18

    _click(view, 90)
    QTest.keyClick(view, Qt.Key_A, Qt.ControlModifier)
    QTest.keyClick(view, Qt.Key_Delete)
    QTest.keyClick(view, Qt.Key_1)
    QTest.keyClick(view, Qt.Key_Period)
    QTest.keyClick(view, Qt.Key_9)
    QTest.keyClick(view, Qt.Key_Escape)
    assert root.property("value") == 18
    assert editor.property("text") == "1.8 seconds"


def test_direct_entry_clamps_out_of_range_and_rejects_invalid(delay_spinbox):
    _, root = delay_spinbox
    editor = _editor(root)
    editor.setProperty("text", "9.9")
    editor.setProperty("editingText", True)
    assert root.commitEditor() is True
    assert root.property("value") == 20

    editor.setProperty("text", "not a number")
    editor.setProperty("editingText", True)
    assert root.commitEditor() is False
    assert root.property("value") == 20
    assert editor.property("text") == "2.0 seconds"


def test_publish_delay_persists_and_runner_receives_exact_value():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir",
        return_value=Path(temp_dir),
    ):
        assert SettingsStorage.save_settings({"batch_delay_seconds": 1.4}) is True
        reloaded = SettingsStorage.load_settings()
        assert reloaded["batch_delay_seconds"] == 1.4
        assert MarketplaceAutomationRunner._publish_delay_seconds(reloaded) == 1.4


def test_settings_uses_liquid_glass_scaled_spinbox():
    settings_qml = (
        SRC_ROOT / "fbmarketsuite" / "qml" / "pages" / "Settings.qml"
    ).read_text(encoding="utf-8")
    assert "AppSpinBox {" in settings_qml
    assert "id: delayTenths" in settings_qml
    assert "from: 5" in settings_qml
    assert "to: 20" in settings_qml
    assert "stepSize: 1" in settings_qml
    assert "delayTenths.value / 10" in settings_qml
