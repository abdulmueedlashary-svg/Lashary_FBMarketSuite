"""
Entry Point for Lashary FBMarketSuite
"""

import sys
import json
from pathlib import Path

# Ensure src is in sys.path
src_dir = Path(__file__).resolve().parent.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from fbmarketsuite.app import create_application


def build_self_test_report() -> dict:
    """Read-only packaged-build check; never prints credentials or Firebase tokens."""
    from fbmarketsuite.automation.registry import AUTOMATIONS, validate_registry
    from fbmarketsuite.constants import APP_ICON_ICO
    from fbmarketsuite.automation.runner import MarketplaceAutomationRunner
    from fbmarketsuite.firebase.firebase_config import FirebaseConfig
    from fbmarketsuite.services.browser_profiles import BrowserProfileService
    import fbmarketsuite

    config = FirebaseConfig.load_from_env()
    assets = Path(fbmarketsuite.__file__).resolve().parent / "assets"
    qml = Path(fbmarketsuite.__file__).resolve().parent / "qml"
    browsers = BrowserProfileService.detected_browsers()
    registry_errors = validate_registry()
    report = {
        "firebase_configured": bool(config.api_key and config.project_id),
        "automation_routes": len(AUTOMATIONS),
        "registry_valid": not registry_errors,
        "playwright_available": MarketplaceAutomationRunner.playwright_available(),
        "browser_detected": bool({"chrome", "edge"} & browsers.keys()),
        "icon_available": (assets / APP_ICON_ICO).is_file(),
        "qml_workspace_available": (qml / "Main.qml").is_file(),
    }
    report["ready"] = all(value for key, value in report.items() if key != "automation_routes")
    return report


def main():
    if "--self-test" in sys.argv:
        report = build_self_test_report()
        print(json.dumps(report, sort_keys=True))
        raise SystemExit(0 if report["ready"] else 1)
    if any(arg in sys.argv for arg in ("--backend", "--port", "--ready-file")):
        from fbmarketsuite.ipc.flutter_host import main as flutter_backend_main
        flutter_backend_main()
        return
    app, router = create_application()
    router.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
