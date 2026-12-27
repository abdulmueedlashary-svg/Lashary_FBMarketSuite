# OmniSeller

OmniSeller 2.0.1 is a Windows x64 desktop application for managing Facebook Marketplace accounts, listing drafts, campaigns, schedules, and automation jobs. The source and installer are proprietary. The owners are Abdul Mueed Lashary and Aswad Ammar Lashary.

## Architecture

| Path | Responsibility |
| --- | --- |
| `flutter_frontend/` | Windows frontend, navigation, account and listing tools, settings, and video studio |
| `src/fbmarketsuite/ipc/` | Loopback HTTP API, token authentication, job events, domain routes, and automation controller |
| `src/fbmarketsuite/` | Python services, Playwright browser automation, Firebase sign-in, subscription and device checks, and local storage |
| `web/admin_portal/` | Static Firebase-backed admin portal |
| `web/product_site/` | Public product and download site |
| `functions/`, `firestore.rules` | Firebase callable functions and data access rules |
| `packaging/` | PyInstaller, Flutter release assembly, and Inno Setup installer scripts |

The Flutter process launches the Python sidecar and sends a per-process bearer token on loopback requests, including the automation event stream. The sidecar binds to `127.0.0.1` on an ephemeral port. Keep this API private to the desktop session. The sidecar uses SQLite in WAL mode. Sensitive local session data uses Windows DPAPI.

## Local setup

Use Windows x64, Python 3.12 or newer, Flutter 3.47.1, and Visual Studio with the Desktop development with C++ workload. Run the following from the repository root in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
Set-Location flutter_frontend
flutter pub get
flutter run -d windows
```

Copy `.env.example` to `.env` at the repository root. Set `APP_ENV=DEVELOPMENT` for local mock sign-in. To exercise real sign-in, set `APP_ENV=PRODUCTION` and supply the public client configuration of a Firebase test project. Use the release project's public identifiers when packaging for distribution. Keep service-account credentials and other secrets outside this repository.

On customer machines, video export requires a separate FFmpeg installation on PATH. The Windows installer leaves FFmpeg distribution to its provider. Source development can use the installed `imageio-ffmpeg` Python dependency. Narration requires network access to the speech provider. The local renderer can export an MP4 with captions and no narration when the provider is unavailable.

## Tests

From the repository root, with the virtual environment active:

```powershell
python -m pytest
Push-Location flutter_frontend
flutter analyze
flutter test
Pop-Location
```

The `test` extra includes PySide6 because the full suite still exercises the legacy Qt and QML interfaces. The Flutter installer uses the Python sidecar and excludes Qt.

## Windows build

Install Inno Setup 7 and make Flutter available on PATH. With a release Firebase configuration in `.env`, run:

```powershell
python -m pip install -e .
python -m pip install -r requirements-build.txt
.\packaging\build_release.ps1
```

The script builds `dist/OmniSeller/` and invokes the installer build. Only the allowlisted public Firebase client configuration is copied into the package. Verify the installer on a clean Windows machine with a test Firebase account and an approved device before distributing it.

The [acquisition review](docs/ACQUISITION_REVIEW.md) records verification results, security review scope, open release checks, and the file inventory.
