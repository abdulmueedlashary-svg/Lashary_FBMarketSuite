# Lashary FBMarketSuite Flutter frontend

This directory contains the staged Windows Flutter frontend. The existing
Python application remains the source of truth for accounts, persisted jobs,
browser profiles, and Marketplace automation.

## Current migration boundary

- Dashboard, Accounts, Job History, navigation, and connection status are
  rendered by Flutter.
- Flutter starts an authenticated localhost Python bridge and reads real local
  application data.
- Cookies, passwords, proxy credentials, and browser-session data never cross
  the bridge.
- Item Listing data can be edited and saved through the existing Python
  workspace storage. Photos can be selected individually or imported from a
  folder with deterministic natural ordering and duplicate protection.
- Start, Pause, Resume, and Stop commands are authenticated and validated by
  Python before they reach the existing runner.
- Facebook selectors, browser actions, rate-limit handling, and publication
  settlement remain in the proven Python/Playwright automation.

## Run in development

From this directory:

```powershell
flutter run -d windows
```

If the executable is moved away from the repository, set
`LASHARY_PROJECT_ROOT` to the absolute Lashary FBMarketSuite project directory.

## Verify and build

```powershell
flutter analyze
flutter test
flutter build windows --release
```

The release executable is generated under
`build/windows/x64/runner/Release/`.
