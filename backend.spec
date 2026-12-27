# PyInstaller build for Lashary.Backend executable

from PyInstaller.utils.hooks import collect_all

playwright_datas, playwright_binaries, playwright_hidden = collect_all("playwright")
playwright_datas = [item for item in playwright_datas if not item[0].lower().endswith(".py")]

a = Analysis(
    ["src/fbmarketsuite/main.py"],
    pathex=["src"],
    binaries=playwright_binaries,
    datas=[
        ("src/fbmarketsuite/assets/app_icon_final.ico", "fbmarketsuite/assets"),
        ("src/fbmarketsuite/assets/app_icon_final.png", "fbmarketsuite/assets"),
        ("src/fbmarketsuite/assets/us_locations_2025.json.gz", "fbmarketsuite/assets"),
    ] + playwright_datas,
    hiddenimports=playwright_hidden + [
        "fbmarketsuite.ipc.flutter_host",
        "fbmarketsuite.services.scheduler_service",
        "fbmarketsuite.services.system_telemetry",
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter"],
    noarchive=False,
    optimize=2,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Lashary.Backend",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon="src/fbmarketsuite/assets/app_icon_final.ico",
    version="packaging/windows_version_info.txt",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="Lashary.Backend",
)
