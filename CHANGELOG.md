# Changelog

All notable changes to **Lashary FBMarketSuite (OmniSeller / MarketDesk)** are documented in this file.

## [2.7.0] - 2026-12-27

### Added
- **Open-Source Release (MIT)**: Published publicly under the MIT License by **LASHARY SOFTWARES (Abdul Mueed Lashary)**.
- **MarketDesk Rust + Tauri Workspace (`rust_app/`)**: Added native Rust crates (`omniseller-core`, `omniseller-auth`, `omniseller-cdp`, `omniseller-mcp`, `omniseller-services`), `src-tauri/` desktop shell, and React/Vite UI.
- **Atelier v2.7 Desktop Suite**: Added AI Video Studio, Group Suite, Telemetry Dashboard, Client Hunting & Ghosting Radars, and Lead Recovery workflows.
- **Community & Automation**: Added CI workflows (Python, Flutter, Rust), automated GitHub Releases (`v*`), GHCR container publishing, Dependabot, Code of Conduct, Contributing guide, and Security Policy.

### Security
- Replaced hardcoded Firebase Web API key references with environment-variable and template placeholders.
- Added automated path-safety validation and background task isolation in the IPC layer.

## [2.0.1] - 2026-10-22

### Changed
- Completed Qt/QML to Flutter 3.47 desktop frontend migration communicating over a token-authenticated `127.0.0.1` Python sidecar.
- Improved SQLite WAL mode persistence, Windows DPAPI session encryption, and Inno Setup packaging.
