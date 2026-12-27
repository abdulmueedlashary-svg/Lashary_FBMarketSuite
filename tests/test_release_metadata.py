from pathlib import Path

from fbmarketsuite import __version__
from fbmarketsuite.constants import APP_BUILD_VERSION, APP_NAME, APP_VERSION


def test_windows_version_resource_matches_product_source_of_truth():
    source = Path("packaging/windows_version_info.txt").read_text(encoding="utf-8")
    assert f"StringStruct('ProductName', '{APP_NAME}')" in source
    assert f"StringStruct('ProductVersion', '{APP_BUILD_VERSION}')" in source
    assert f"StringStruct('FileDescription', '{APP_NAME}')" in source


def test_pyinstaller_spec_embeds_windows_version_resource():
    source = Path("Lashary_FlutterBackend.spec").read_text(encoding="utf-8")
    assert 'version="packaging/windows_version_info.txt"' in source


def test_release_versions_are_consistent_and_authoritative():
    authoritative_version = "2.0.1"
    assert APP_VERSION == authoritative_version
    assert APP_BUILD_VERSION == authoritative_version
    assert __version__ == authoritative_version

    source = Path("packaging/windows_version_info.txt").read_text(encoding="utf-8")
    assert f"StringStruct('ProductVersion', '{authoritative_version}')" in source
    assert "filevers=(2, 0, 1, 0)" in source
