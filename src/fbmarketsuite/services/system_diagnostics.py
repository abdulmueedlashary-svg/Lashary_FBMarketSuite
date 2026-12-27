"""Safe readiness checks for permissions, browsers, and Windows security expectations."""

import os
import platform
import sys
import tempfile
from dataclasses import dataclass

from fbmarketsuite.constants import get_user_data_dir
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.automation.registry import AUTOMATIONS, SUPPORTED_WORKFLOWS, validate_registry
from fbmarketsuite.automation.runner import MarketplaceAutomationRunner
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage
from fbmarketsuite.storage.automation_validation_storage import AutomationValidationStorage


@dataclass(frozen=True)
class DiagnosticResult:
    name: str
    passed: bool
    message: str
    required: bool = True


class SystemDiagnostics:
    """Read-only checks plus a temporary write test inside the app's own data folder."""

    @staticmethod
    def run() -> list[DiagnosticResult]:
        results: list[DiagnosticResult] = []
        is_windows = platform.system() == "Windows"
        results.append(DiagnosticResult("Windows", is_windows, platform.platform()))

        data_dir = get_user_data_dir()
        try:
            with tempfile.NamedTemporaryFile(prefix="readiness-", dir=data_dir, delete=True):
                pass
            writable = True
            storage_message = f"Storage is writable: {data_dir}"
        except OSError as exc:
            writable = False
            storage_message = f"Storage permission failed: {exc}"
        results.append(DiagnosticResult("Storage permission", writable, storage_message))

        browsers = BrowserProfileService.detected_browsers()
        standard = [name.title() for name in ("chrome", "edge") if name in browsers]
        results.append(DiagnosticResult(
            "Browser",
            bool(standard),
            f"Detected: {', '.join(standard)}" if standard else "Set a valid Chrome or Edge path below.",
        ))
        results.append(DiagnosticResult(
            "iXBrowser",
            "ixbrowser" in browsers,
            "Detected and available." if "ixbrowser" in browsers else "Optional: choose its path if you use it.",
            required=False,
        ))

        dpapi_available = is_windows and hasattr(__import__("ctypes"), "windll")
        results.append(DiagnosticResult(
            "Credential protection",
            dpapi_available,
            "Windows DPAPI is available for local secrets." if dpapi_available else "Windows DPAPI is unavailable.",
        ))

        packaged = bool(getattr(sys, "frozen", False))
        results.append(DiagnosticResult(
            "SmartScreen readiness",
            packaged,
            (
                "Packaged build detected. A trusted code-signing certificate is still required for reputation."
                if packaged else
                "Development mode. The final installer must be code-signed; the app will not bypass SmartScreen."
            ),
            required=False,
        ))
        results.append(DiagnosticResult(
            "Windows Defender",
            True,
            "No exclusion or bypass is requested. If Windows blocks a file, verify the signed publisher before allowing it.",
            required=False,
        ))
        results.append(DiagnosticResult(
            "User permissions",
            os.access(data_dir, os.R_OK | os.W_OK),
            "Administrator access is not required for normal use.",
        ))

        registry_errors = validate_registry()
        results.append(DiagnosticResult(
            "Automation registry",
            not registry_errors and all(item.runner_installed for item in AUTOMATIONS),
            (
                f"All {len(AUTOMATIONS)} automation definitions have installed runner routes."
                if not registry_errors else " ".join(registry_errors)
            ),
        ))
        results.append(DiagnosticResult(
            "Automation engine",
            MarketplaceAutomationRunner.playwright_available(),
            "Playwright browser engine is installed." if MarketplaceAutomationRunner.playwright_available() else "Install the Playwright Python dependency.",
        ))
        results.append(DiagnosticResult(
            "Like & Comment runner",
            "engagement" in SUPPORTED_WORKFLOWS,
            "Review-first post interaction runner is installed. Automatic final actions require explicit Automatic mode confirmation.",
            required=False,
        ))
        results.append(DiagnosticResult(
            "Scrape Data runner",
            "scrape_listing" in SUPPORTED_WORKFLOWS,
            "User-supplied Marketplace URL collection and CSV export are installed.",
            required=False,
        ))
        results.append(DiagnosticResult(
            "Vehicle and Property runners",
            "create_listing" in SUPPORTED_WORKFLOWS,
            "Structured vehicle/property Review, Draft, and Automatic routes are installed. Run Review first because Facebook forms vary by account and region.",
            required=False,
        ))
        account_count = len(AccountStorage.load_accounts())
        results.append(DiagnosticResult(
            "Marketplace IDs",
            account_count > 0,
            f"{account_count} saved account profile(s)." if account_count else "Add at least one account profile.",
        ))
        ready_groups = 0
        for name in AutomationWorkspaceStorage.list_groups():
            group = AutomationWorkspaceStorage.get_group(name)
            payloads = MarketplaceAutomationRunner._payloads(group)
            if any(item.get("title") for item in payloads):
                ready_groups += 1
        results.append(DiagnosticResult(
            "Automation data",
            ready_groups > 0,
            f"{ready_groups} data group(s) contain runnable listing data." if ready_groups else "Add titles or products to a data group.",
        ))
        validations = AutomationValidationStorage.load()
        # Only registered automation keys count. Diagnostic/ad-hoc smoke entries
        # must never make the readiness total exceed the real runner registry.
        passed = sum(
            1
            for definition in AUTOMATIONS
            if validations.get(definition.key, {}).get("success")
        )
        results.append(DiagnosticResult(
            "Live runner validation",
            passed == len(AUTOMATIONS),
            f"{passed}/{len(AUTOMATIONS)} automation runners have a recorded successful live result.",
            required=False,
        ))
        return results
