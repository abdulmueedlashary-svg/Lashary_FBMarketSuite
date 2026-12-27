# CLAUDE.md — OmniSeller (Lashary_FBMarketSuite)

## Project Overview
OmniSeller is a Windows desktop automation suite for Facebook Marketplace workflows, built with a **Flutter Desktop frontend** (`flutter_frontend/`) communicating over authenticated localhost HTTP/SSE (`/v1/*`) with a **Python 3.12+ backend** (`src/fbmarketsuite/`) using SQLite WAL storage, Windows DPAPI encryption, and Playwright/CDP browser automation.

## Repository Layout
- `flutter_frontend/` — Flutter 3.x Windows UI (`lib/app/`, `lib/pages/`, `lib/services/`, `lib/theme/`, `lib/widgets/`, `lib/constants/`, `test/`)
- `src/fbmarketsuite/` — Core Python backend (`ai/`, `automation/`, `ipc/`, `licensing/`, `models/`, `services/`, `storage/`, `utils/`)
- `web/` — Product site and admin portal (`web/admin_portal/`, `web/product_site/`)
- `packaging/` — Windows release & Inno Setup installer scripts
- `tests/` — Python `pytest` test suite

## Verification Commands
Run these before and after any changes:
- **Flutter analysis & tests** (from `flutter_frontend/`):
  - `flutter analyze`
  - `flutter test`
- **Python backend tests** (from repo root):
  - `python -m pytest`

## Engineering & Commercial Handoff Rules
1. **Preserve Core Functionality**: Never break `/v1/*` IPC contracts, `web/admin_portal`, licensing/HWID checks, DPAPI storage, or existing tests.
2. **No Hardcoded User Paths or Mock Leakage**: Never leave developer paths like `C:\Users\error\...` in production code.
3. **Clean Modular Code**: Avoid multi-thousand-line monoliths; split large files into focused modules without duplicating logic.
4. **Humanized Documentation**: Keep `README.md` and code comments direct, technical, and free of marketing hype or AI clichés.
5. **Security Baseline**: Use `secrets` (never `Math.random()` / `random`) for tokens, `hmac.compare_digest()` for secret comparisons, `NFKC` normalization for identifiers, strict `Origin`/bearer checks on loopback streams, and authenticated encryption (DPAPI / AES-GCM).
