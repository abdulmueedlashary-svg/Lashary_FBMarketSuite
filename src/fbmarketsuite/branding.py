"""Single source of truth for the OmniSeller by Lashary Softwares identity."""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path

APP_NAME = "OmniSeller"
APP_FULL_NAME = "OmniSeller by Lashary Softwares"
WINDOWS_APP_USER_MODEL_ID = "LasharySoftwares.OmniSeller"
APP_ICON_ICO_FILENAME = "app_icon.ico"
APP_ICON_PNG_FILENAME = "app_icon.png"


def assets_directory() -> Path:
    return Path(__file__).resolve().parent / "assets"


def application_icon_path() -> Path:
    filename = APP_ICON_ICO_FILENAME if sys.platform == "win32" else APP_ICON_PNG_FILENAME
    return assets_directory() / filename


def application_brand_image_path() -> Path:
    return assets_directory() / APP_ICON_PNG_FILENAME


def set_windows_app_user_model_id() -> bool:
    """Set the stable Windows taskbar identity before any window is created."""
    if sys.platform != "win32":
        return False
    try:
        result = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            WINDOWS_APP_USER_MODEL_ID
        )
        return int(result) == 0
    except (AttributeError, OSError, TypeError, ValueError):
        return False

