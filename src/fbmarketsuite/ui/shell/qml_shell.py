"""QML-based authenticated workspace with a legacy-safe load boundary."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")

from PySide6.QtCore import QUrl, Signal
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import QVBoxLayout, QWidget

from fbmarketsuite.bridge.app_bridge import AppBridge


class QmlMainShell(QWidget):
    sign_out_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("QmlMainShell")
        # This is the smallest readable production workspace. Internal pages
        # reflow and scroll at this boundary instead of shrinking controls.
        self.setMinimumSize(960, 640)
        self.bridge = AppBridge(self)
        self.bridge.signOutRequested.connect(self.sign_out_requested.emit)
        self.bridge.exitRequested.connect(self._force_close)
        self._exit_confirmed = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.quick = QQuickWidget(self)
        self.quick.setResizeMode(QQuickWidget.SizeRootObjectToView)
        self.quick.rootContext().setContextProperty("appBridge", self.bridge)
        qml_path = Path(__file__).resolve().parents[2] / "qml" / "Main.qml"
        self.quick.setSource(QUrl.fromLocalFile(str(qml_path)))
        if self.quick.status() == QQuickWidget.Error:
            messages = "; ".join(error.description() for error in self.quick.errors())
            raise RuntimeError(f"QML workspace failed to load: {messages}")
        layout.addWidget(self.quick)

    def set_user_profile(self, profile):
        self.bridge.set_user_profile(profile)

    def refresh_workspace(self):
        self.bridge.refresh_all()

    def closeEvent(self, event):
        if self._exit_confirmed or not self.bridge.running:
            event.accept(); return
        root = self.quick.rootObject()
        if root is not None: root.setProperty("exitConfirmationVisible", True)
        event.ignore()

    def _force_close(self):
        self._exit_confirmed = True
        self.close()
