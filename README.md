# Lashary FBMarketSuite (OmniSeller v2.7)

<p align="center">
  <img src="web/product_site/assets/og_banner.jpg" alt="Lashary FBMarketSuite Banner" width="100%" />
</p>

**Developed & Maintained by [LASHARY SOFTWARES](https://github.com/abdulmueedlashary-svg/Lashary_FBMarketSuite) — Abdul Mueed Lashary**

[![CI](https://img.shields.io/github/actions/workflow/status/abdulmueedlashary-svg/Lashary_FBMarketSuite/ci.yml?branch=main&style=for-the-badge&logo=githubactions&label=CI)](https://github.com/abdulmueedlashary-svg/Lashary_FBMarketSuite/actions/workflows/ci.yml)
[![GitHub Release](https://img.shields.io/github/v/release/abdulmueedlashary-svg/Lashary_FBMarketSuite?style=for-the-badge&logo=github&color=blueviolet)](https://github.com/abdulmueedlashary-svg/Lashary_FBMarketSuite/releases)
[![GitHub Stars](https://img.shields.io/github/stars/abdulmueedlashary-svg/Lashary_FBMarketSuite?style=for-the-badge&logo=github&color=gold)](https://github.com/abdulmueedlashary-svg/Lashary_FBMarketSuite/stargazers)
[![GitHub Forks](https://img.shields.io/github/forks/abdulmueedlashary-svg/Lashary_FBMarketSuite?style=for-the-badge&logo=github&color=blue)](https://github.com/abdulmueedlashary-svg/Lashary_FBMarketSuite/network/members)
[![GitHub Last Commit](https://img.shields.io/github/last-commit/abdulmueedlashary-svg/Lashary_FBMarketSuite?style=for-the-badge&logo=git&color=green)](https://github.com/abdulmueedlashary-svg/Lashary_FBMarketSuite/commits/main)
[![GitHub Commit Activity](https://img.shields.io/github/commit-activity/m/abdulmueedlashary-svg/Lashary_FBMarketSuite?style=for-the-badge&color=purple)](https://github.com/abdulmueedlashary-svg/Lashary_FBMarketSuite/pulse)
[![GitHub Contributors](https://img.shields.io/github/contributors/abdulmueedlashary-svg/Lashary_FBMarketSuite?style=for-the-badge&color=orange)](https://github.com/abdulmueedlashary-svg/Lashary_FBMarketSuite/graphs/contributors)
[![GitHub Repo Size](https://img.shields.io/github/repo-size/abdulmueedlashary-svg/Lashary_FBMarketSuite?style=for-the-badge&color=teal)](https://github.com/abdulmueedlashary-svg/Lashary_FBMarketSuite)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge)](LICENSE)
[![Stack: Rust + Flutter + Python](https://img.shields.io/badge/Stack-Rust%20%2B%20Flutter%20%2B%20Python-orange.svg?style=for-the-badge)](#architecture)
[![Platform: Windows x64](https://img.shields.io/badge/Platform-Windows%20x64-0078D6.svg?style=for-the-badge)](#local-setup)

Lashary FBMarketSuite (OmniSeller) is an open-source Windows x64 desktop application built with **Flutter** and **Python** for managing Facebook Marketplace accounts, listing drafts, campaigns, schedules, AI video/listing tools, and browser automation jobs.

> Licensed under the [MIT License](LICENSE). You are free to use, modify, and distribute this software with attribution to **LASHARY SOFTWARES (Abdul Mueed Lashary)**.

<p align="center">
  <a href="#key-features">Features</a> •
  <a href="#visual-showcase">Showcase</a> •
  <a href="#the-journey">The Journey</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#local-setup">Quick Start</a> •
  <a href="#contributing">Contributing</a>
</p>

---

## Key Features

- **MarketDesk Rust + Tauri Engine (`rust_app/`)**: Native Rust workspace (`omniseller-core`, `omniseller-auth`, `omniseller-cdp`, `omniseller-mcp`, `omniseller-services`) with Tauri desktop shell and React/Vite UI.
- **Multi-Account & Profile Isolation**: Manage Facebook Marketplace profiles with Playwright/CDP browser contexts and DPAPI-encrypted local session storage.
- **Smart Listing & Bulk Catalog**: Create, schedule, relist, and manage item, vehicle, property, and rental listings with US Census location lookup.
- **AI Video Studio & Creative Tools**: Built-in video compositor, captioning, and AI listing preview/generation helpers.
- **Group Suite & Engagement Radars**: Automated group posting, auto-reply runner, client hunting radar, ghosting radar, and lead recovery.
- **Telemetry & Job Queue**: Real-time loopback SSE/HTTP event stream, SQLite WAL persistence, and live job monitoring.
- **Production Packaging**: PyInstaller sidecar bundling + Inno Setup Windows x64 installer pipeline.

---

## Visual Showcase (Latest v2.7 Atelier)

| AI Video Studio | Group Suite |
| --- | --- |
| ![AI Video Studio](docs/screenshots/ai_video_studio_dark.png) | ![Group Suite](docs/screenshots/group_suite_dark.png) |

| Telemetry Dashboard | Rental Voice & Automation |
| --- | --- |
| ![Telemetry Dashboard](docs/screenshots/telemetry_dashboard_dark.png) | ![Rental Voice](docs/screenshots/rental_voice_dark.png) |

---

## Live Star Growth & Activity

<p align="center">
  <a href="https://star-history.com/#abdulmueedlashary-svg/Lashary_FBMarketSuite&Date">
    <img src="https://api.star-history.com/svg?repos=abdulmueedlashary-svg/Lashary_FBMarketSuite&type=Date" alt="Star History Chart" width="100%" />
  </a>
</p>

---

## The Journey

1. **OmniSeller 2.0.1 — Foundation**: Started as a Windows desktop automation suite built around Python, Playwright browser profiles, SQLite WAL storage, and DPAPI-secured local sessions.
2. **Qt/QML to Flutter Migration**: Rebuilt the entire desktop experience into a modern **Flutter 3.47** Windows frontend communicating over a token-authenticated `127.0.0.1` loopback IPC sidecar.
3. **Atelier v2.7 — Full Suite**: Expanded with the **AI Video Studio**, **Group Suite**, **Client Hunting & Ghosting Radars**, **Lead Recovery**, **Telemetry Dashboard**, and **Inno Setup** Windows packaging.
4. **Open Source Release (MIT)**: Released publicly by **LASHARY SOFTWARES (Abdul Mueed Lashary)** so developers and sellers can inspect, run, customize, and contribute freely.

## Architecture

```mermaid
flowchart LR
  UI["Flutter Desktop UI / MarketDesk (Rust + Tauri)"] -->|Loopback HTTP + SSE + Bearer Token| IPC["Python Sidecar (IPC / Automation Controller)"]
  IPC --> Auto["Playwright / CDP Workflows"]
  IPC --> DB["SQLite (WAL) + Windows DPAPI"]
  IPC --> Video["AI Video Studio & FFmpeg"]
  UI -.->|Optional Cloud Sync| FB["Firebase Auth / Firestore"]
```

| Path | Responsibility |
| --- | --- |
| `rust_app/` | **MarketDesk** Rust + Tauri desktop shell (`src-tauri/`, `ui/`, and crates `omniseller-core`, `omniseller-auth`, `omniseller-cdp`, `omniseller-mcp`, `omniseller-services`) |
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

### MarketDesk (Rust + Tauri)

```powershell
Set-Location rust_app
cargo test --workspace
Set-Location ui
npm install
npm run build
```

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

## Releases & Packages

- **GitHub Releases**: Download prebuilt Python wheels (`.whl`), source tarballs, and Windows desktop/MarketDesk bundles from the [Releases](https://github.com/abdulmueedlashary-svg/Lashary_FBMarketSuite/releases) page.
- **GitHub Container Package (`ghcr.io`)**:
  ```powershell
  docker pull ghcr.io/abdulmueedlashary-svg/lashary-fbmarketsuite:latest
  ```

## Contributing

Contributions, issues, and feature requests are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [CHANGELOG.md](CHANGELOG.md), and [SECURITY.md](SECURITY.md).

1. Fork the repository
2. Create your feature branch (`git checkout -b feat/my-feature`)
3. Commit your changes (`git commit -m "feat: add my feature"`)
4. Push to the branch (`git push origin feat/my-feature`)
5. Open a Pull Request

## License & Attribution

This project is open source under the **MIT License** — see [LICENSE](LICENSE) for full terms.

**LASHARY SOFTWARES — Abdul Mueed Lashary**  
GitHub: https://github.com/abdulmueedlashary-svg/Lashary_FBMarketSuite
