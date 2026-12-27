# PyInstaller one-folder build for Lashary FBMarketSuite v1.0.

from PyInstaller.utils.hooks import collect_all


playwright_datas, playwright_binaries, playwright_hidden = collect_all("playwright")
# Playwright's browser driver resources are required, but its Python modules
# belong in PyInstaller's compiled PYZ archive rather than being copied as
# readable source files beside the executable.
playwright_datas = [item for item in playwright_datas if not item[0].lower().endswith(".py")]

a = Analysis(
    ["src/fbmarketsuite/main.py"],
    pathex=["src"],
    binaries=playwright_binaries,
    datas=[
        ("src/fbmarketsuite/assets/app_icon_final.ico", "fbmarketsuite/assets"),
        ("src/fbmarketsuite/assets/app_icon_final.png", "fbmarketsuite/assets"),
        ("src/fbmarketsuite/assets/abdul_avatar.jpg", "fbmarketsuite/assets"),
        ("src/fbmarketsuite/assets/aswad_avatar.png", "fbmarketsuite/assets"),
        ("src/fbmarketsuite/assets/checkmark_white.svg", "fbmarketsuite/assets"),
        ("src/fbmarketsuite/assets/chevron_down.svg", "fbmarketsuite/assets"),
        ("src/fbmarketsuite/assets/chevron_up.svg", "fbmarketsuite/assets"),
        ("src/fbmarketsuite/assets/us_locations_2025.json.gz", "fbmarketsuite/assets"),
        ("src/fbmarketsuite/assets/tabler", "fbmarketsuite/assets/tabler"),
        ("src/fbmarketsuite/assets/guide", "fbmarketsuite/assets/guide"),
        ("src/fbmarketsuite/qml", "fbmarketsuite/qml"),
    ] + playwright_datas,
    hiddenimports=playwright_hidden + [
        "PySide6.QtQml",
        "PySide6.QtQuick",
        "PySide6.QtQuickControls2",
        "PySide6.QtQuickWidgets",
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
    name="Lashary FBMarketSuite",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon="src/fbmarketsuite/assets/app_icon_final.ico",
    version="packaging/windows_version_info.txt",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    name="Lashary FBMarketSuite",
)
