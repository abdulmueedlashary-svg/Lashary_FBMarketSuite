# Private Python backend sidecar for the Flutter Windows application.

from PyInstaller.utils.hooks import collect_all


playwright_datas, playwright_binaries, playwright_hidden = collect_all("playwright")
playwright_datas = [item for item in playwright_datas if not item[0].lower().endswith(".py")]

# The SQLite engine is part of the standard library, but the host may bundle
# a custom `_sqlite3.pyd`/`_sqlite3.so`; collecting it explicitly avoids the
# "no such table" regressions that happen when PyInstaller cannot resolve the
# extension through importlib at runtime.
sqlite_datas, sqlite_binaries, sqlite_hidden = collect_all("_sqlite3")
sqlite_datas = [item for item in sqlite_datas if not item[0].lower().endswith(".py")]

a = Analysis(
    ["src/fbmarketsuite/ipc/flutter_host.py"],
    pathex=["src"],
    binaries=playwright_binaries + sqlite_binaries,
    datas=[
        ("src/fbmarketsuite/assets/us_locations_2025.json.gz", "fbmarketsuite/assets"),
        ("src/fbmarketsuite/assets/us_census_vintage_2025.json.gz", "fbmarketsuite/assets"),
        ("src/fbmarketsuite/assets/extensions", "fbmarketsuite/assets/extensions"),
        ("src/fbmarketsuite/data/names", "fbmarketsuite/data/names"),
    ] + playwright_datas + sqlite_datas,
    hiddenimports=playwright_hidden + sqlite_hidden + [
        # New and updated modules shipped with this release.
        "fbmarketsuite.automation.auto_clicker",
        "fbmarketsuite.automation.account_creator",
        "fbmarketsuite.services.sms_verification_service",
        "fbmarketsuite.automation.us_census_service",
        "fbmarketsuite.utils.cookie_parser",
        "fbmarketsuite.utils.totp",
        "fbmarketsuite.automation.runner",
        "fbmarketsuite.automation.allocator",
        "fbmarketsuite.automation.us_locations",
        "fbmarketsuite.automation.draft_capture",
        "fbmarketsuite.automation.registry",
        "fbmarketsuite.ipc.automation_controller",
        "fbmarketsuite.ipc.event_bus",
        "fbmarketsuite.services.ai_service",
        "fbmarketsuite.services.gemini_service",
        "fbmarketsuite.services.browser_profiles",
        "fbmarketsuite.services.test_session_reporter",
        "fbmarketsuite.services.anti_detect_service",
        "fbmarketsuite.services.image_variation_service",
        "fbmarketsuite.services.content_spinner_service",
        "fbmarketsuite.services.bulk_catalog_service",
        "fbmarketsuite.services.campaign_scheduler_service",
        "fbmarketsuite.services.webhook_notification_service",
        "fbmarketsuite.services.analytics_service",
        "fbmarketsuite.services.auto_resume_service",
        "fbmarketsuite.services.proxy_tester_service",
        "fbmarketsuite.services.ai_reply_service",
        "fbmarketsuite.services.lead_intelligence_service",
        "fbmarketsuite.automation.auto_reply_runner",
        "fbmarketsuite.models.lead_model",
        "fbmarketsuite.storage.auto_reply_storage",
        "PIL",
        "PIL.Image",
        "PIL.ImageEnhance",
        "PIL.ImageFilter",
        "PIL.ImageOps",
        "fbmarketsuite.storage.account_storage",
        "fbmarketsuite.storage.automation_workspace_storage",
        "fbmarketsuite.storage.database",
        "fbmarketsuite.storage.sqlite_adapter",
        "fbmarketsuite.storage.workspace_storage",
        "fbmarketsuite.storage.campaign_storage",
        "fbmarketsuite.storage.scheduler_storage",
        "fbmarketsuite.storage.scheduler_lock",
        "fbmarketsuite.storage.settings_storage",
        "fbmarketsuite.storage.local_storage",
        "fbmarketsuite.storage.workspace_storage",
        "fbmarketsuite.models.marketplace_account",
        "fbmarketsuite.models.automation_job",
        "fbmarketsuite.models.user",
        "fbmarketsuite.models.plan",
        "fbmarketsuite.models.device",
        # OmniSeller 2.0 Commercial Engines & Audio Telemetry
        "fbmarketsuite.automation.pay_per_call_runner",
        "fbmarketsuite.automation.group_poster",
        "fbmarketsuite.automation.client_hunting_radar",
        "fbmarketsuite.automation.ghosting_radar",
        "fbmarketsuite.automation.lead_recovery",
        "fbmarketsuite.services.telegram_bot_service",
        "fbmarketsuite.services.telemetry_service",
        "fbmarketsuite.services.voice_alerts",
        "fbmarketsuite.services.ai_video_studio",
        "fbmarketsuite.services.rental_voice_service",
        "edge_tts",
        "ctypes",
        # Ensure the implicit stdlib shims PyInstaller sometimes elides.
        "sqlite3",
        "queue",
        "sqlite3.dump",
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "PySide6", "imageio_ffmpeg"],
    noarchive=False,
    optimize=2,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Lashary.Backend",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon="src/fbmarketsuite/assets/app_icon_final.ico",
    version="packaging/windows_version_info.txt",
)
