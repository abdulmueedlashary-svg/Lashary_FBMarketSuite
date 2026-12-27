"""
Application Constants & Global Configuration for Lashary FBMarketSuite v1.0
"""

import os
from pathlib import Path

# Application Metadata
APP_NAME = "OmniSeller"
APP_FULL_NAME = "OmniSeller by Lashary Softwares"
APP_VERSION = "2.0.1"
APP_BUILD_VERSION = "2.0.1"
APP_ID = "com.lashary.omniseller"
WINDOWS_APP_USER_MODEL_ID = "LasharySoftwares.OmniSeller"
APP_ICON_PNG = "app_icon_final.png"
APP_ICON_ICO = "app_icon_final.ico"

# Developers & Support Information
DEVELOPER_NAMES = "Abdul Mueed Lashary & Aswad Ammar Lashary"
SUPPORT_EMAIL = "abdulmueedlashary@gmail.com"
PRIMARY_SUPPORT_NAME = "Abdul Mueed Lashary"
SUPPORT_WHATSAPP_DISPLAY = "+92 334 788 1924"
SUPPORT_WHATSAPP_NUMBER = "923347881924"
SUPPORT_WHATSAPP_BASE_URL = "https://wa.me/923347881924"
SECONDARY_SUPPORT_NAME = "Aswad Ammar Lashary"
SECONDARY_SUPPORT_WHATSAPP_DISPLAY = "+92 371 043 4552"
SECONDARY_SUPPORT_WHATSAPP_NUMBER = "923710434552"
SECONDARY_SUPPORT_WHATSAPP_BASE_URL = "https://wa.me/923710434552"
FACEBOOK_URL = "https://www.facebook.com/share/1FKbh53VjD/"
INSTAGRAM_URL = "https://www.instagram.com/lashary_softwares"
TIKTOK_URL = "https://www.tiktok.com/@lashary_softwares"
YOUTUBE_URL = "https://youtube.com/@lasharysoftwares"
WEBSITE_URL = "https://lasharyfbmarketsuite.pages.dev"

# Independent Product Disclaimer
DISCLAIMER_TEXT = (
    "OmniSeller by Lashary Softwares is an independent marketplace productivity and automation tool "
    "and is not affiliated with, endorsed by, or sponsored by Meta Platforms, Inc. or Facebook."
)

def get_user_data_dir() -> Path:
    """Returns the platform-specific local application data directory with transparent migration."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        legacy_dir = Path(local_app_data) / "Lashary" / "FBMarketSuite"
        base_dir = Path(local_app_data) / "Lashary" / "OmniSeller"
    else:
        legacy_dir = Path.home() / ".lashary" / "fbmarketsuite"
        base_dir = Path.home() / ".lashary" / "omniseller"

    # Transparent migration from legacy directory if base_dir is fresh
    if not base_dir.exists() and legacy_dir.exists():
        try:
            import shutil
            shutil.copytree(legacy_dir, base_dir, dirs_exist_ok=True)
        except Exception:
            return legacy_dir
    
    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir

def get_profiles_dir() -> Path:
    """Returns the browser profile container directory."""
    p_dir = get_user_data_dir() / "profiles"
    p_dir.mkdir(parents=True, exist_ok=True)
    return p_dir

def get_logs_dir() -> Path:
    """Returns the application logs directory."""
    l_dir = get_user_data_dir() / "logs"
    l_dir.mkdir(parents=True, exist_ok=True)
    return l_dir

# Pricing Defaults (PKR)
BASE_SOLO_MONTHLY_PKR = 1600
ANNUAL_DISCOUNT_PERCENT = 20  # 20% discount on annual billing

# Environment Types
ENV_DEVELOPMENT = "DEVELOPMENT"
ENV_PRODUCTION = "PRODUCTION"
