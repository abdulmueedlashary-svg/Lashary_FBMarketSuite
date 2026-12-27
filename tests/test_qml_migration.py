import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
from unittest.mock import patch

from fbmarketsuite.bridge.app_bridge import AppBridge
from fbmarketsuite.main import build_self_test_report
from fbmarketsuite.ui.shell.app_router import AppRouter
from fbmarketsuite.ui.shell.main_shell import MainShell
from fbmarketsuite.ui.shell.qml_shell import QmlMainShell


def _app():
    return QApplication.instance() or QApplication([])


def test_qml_workspace_loads_and_all_pages_navigate():
    app = _app()
    shell = QmlMainShell()
    shell.resize(960, 640)
    shell.show()
    app.processEvents()
    root = shell.quick.rootObject()
    assert root is not None
    assert root.objectName() == "qmlWorkspace"
    assert root.property("pageCount") == 14
    for page in range(root.property("pageCount")):
        root.setProperty("pageIndex", page)
        app.processEvents()
        assert root.property("pageIndex") == page
    assert root.property("compact") is True
    shell.resize(1280, 800)
    app.processEvents()
    assert root.property("compact") is False
    shell.close()


def test_qml_account_model_never_exposes_secrets():
    _app()
    bridge = AppBridge()
    role_names = {bytes(value).decode("utf-8") for value in bridge.accountModel.roleNames().values()}
    assert "password" not in role_names
    assert "cookies" not in role_names
    assert "cookies_json" not in role_names


def test_qml_files_are_in_release_self_test():
    report = build_self_test_report()
    assert report["qml_workspace_available"] is True
    assert Path("src/fbmarketsuite/qml/Main.qml").is_file()


def test_feature_complete_workspace_is_production_default():
    _app()
    with patch.dict(os.environ, {}, clear=False), patch(
        "fbmarketsuite.ui.shell.app_router.TokenManager.get_session", return_value={}
    ):
        os.environ.pop("FBMARKETSUITE_QML_PREVIEW", None)
        os.environ.pop("FBMARKETSUITE_LEGACY_UI", None)
        router = AppRouter()
    assert isinstance(router.main_shell, QmlMainShell)
    assert router.main_shell.quick.rootObject().property("pageCount") == 14
    router.main_shell.close()
    router.close()


def test_legacy_workspace_requires_explicit_rollback_flag():
    _app()
    with patch.dict(os.environ, {"FBMARKETSUITE_LEGACY_UI": "1"}), patch(
        "fbmarketsuite.ui.shell.app_router.TokenManager.get_session", return_value={}
    ):
        router = AppRouter()
    assert isinstance(router.main_shell, MainShell)
    router.main_shell.close()
    router.close()
