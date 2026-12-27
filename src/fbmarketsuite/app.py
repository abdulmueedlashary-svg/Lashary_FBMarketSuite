"""
PySide6 Application Launcher & Theme Setup for Lashary FBMarketSuite
"""

import ctypes
import sys
from pathlib import Path
from typing import Tuple
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication
from fbmarketsuite.constants import (
    APP_ICON_ICO,
    APP_ICON_PNG,
    APP_NAME,
    APP_VERSION,
    WINDOWS_APP_USER_MODEL_ID,
)
from fbmarketsuite.ui.shell.app_router import AppRouter
from fbmarketsuite.ui.themes.theme_manager import ThemeManager
from fbmarketsuite.ui.components.animations import FluidMotionController
from fbmarketsuite.utils.error_handler import install_error_handler
from fbmarketsuite.services.storage_maintenance import StorageMaintenance
from fbmarketsuite.services.voice_alerts import VoiceAlertService


def _set_windows_app_identity() -> None:
    """Assign Lashary's stable Windows identity before any window is created."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            WINDOWS_APP_USER_MODEL_ID
        )
    except (AttributeError, OSError):
        pass


def create_application() -> Tuple[QApplication, AppRouter]:
    """Creates and configures PySide6 QApplication and AppRouter instance."""
    # Enable High DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    
    _set_windows_app_identity()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    install_error_handler()
    # Failed atomic writes are disposable. Clean only old zero-risk leftovers;
    # account data, browser sessions, and evidence remain untouched.
    StorageMaintenance.cleanup_stale_temporary_files()

    icon_name = APP_ICON_ICO if sys.platform == "win32" else APP_ICON_PNG
    icon_path = Path(__file__).resolve().parent / "assets" / icon_name
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    # Initialize Theme Manager
    theme_mgr = ThemeManager.get_instance()
    theme_mgr.init_theme(app)
    app._fluid_motion_controller = FluidMotionController(app)
    app._voice_alert_service = VoiceAlertService.get_instance(app)

    router = AppRouter()
    router.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")
    if not app.windowIcon().isNull():
        router.setWindowIcon(app.windowIcon())
    # Below this size the workflow becomes hard to read. Inside this limit all
    # pages scroll or collapse instead of drawing controls on top of each other.
    router.setMinimumSize(960, 640)
    router.resize(1280, 820)

    return app, router
