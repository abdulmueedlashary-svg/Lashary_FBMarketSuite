# MarketDesk v2.7.0 Atelier — Release Readiness Report

**Product:** MarketDesk v2.7.0 Atelier (Lashary Softwares — Abdul Mueed Lashary & Aswad Ammar Lashary)  
**Target Platform:** Windows 10/11 x64 Desktop  
**Branch:** `atelier/v2.7`  
**Build Date:** 2026-12-16  
**Overall Verdict:** **Verified Engineering Release (Subject to 3 Commercial Distribution Advisories below)**

---

## Vertical Slice Completion Checklist

- [x] **Safe Git Checkpoint**: Non-destructive branch `atelier/v2.7` created; `.gitignore` excludes `rust_app/target/`, `rust_app/ui/dist/`, `rust_app/ui/node_modules/`, `dist/`, and `*.exe`; legacy `flutter_frontend/` & `src/fbmarketsuite/` working-tree edits preserved untouched.
- [x] **Phase 0 Persistent Documentation**:
  - `docs/atelier_v27/PROJECT_AUDIT.md`
  - `docs/atelier_v27/FEATURE_PARITY_MATRIX.md`
  - `docs/atelier_v27/DEPENDENCY_AUDIT.md`
  - `docs/atelier_v27/ARCHITECTURE_DECISIONS.md`
  - `docs/atelier_v27/DESIGN_SYSTEM.md`
  - `docs/atelier_v27/IMPLEMENTATION_PLAN.md`
  - `docs/atelier_v27/ISSUE_REGISTER.md` (ISS-001 through ISS-025 resolved & tracked)
  - `docs/atelier_v27/QA_MATRIX.md` (Gates 1–7 recorded with real command evidence)
  - `docs/atelier_v27/RELEASE_READINESS.md` (this file)
  - `THIRD_PARTY_NOTICES.txt` (bundled into installer)
- [x] **Slice 1 — Security, Critical Bug Fixes & SQLite v2 Core**:
  - Removed PowerShell command-injection vector in `computer_use.rs`, hardened canonical path boundaries, redacted secrets, fixed Windows Job Object orphan process prevention, fixed `workflows.rs` `?state=DRAFT` navigation and CDP browser cleanup, added `PRAGMA user_version = 2` SQLite schema (`atelier_store.rs`) covering notifications, 10-specialist AI Crew, idempotent persistent production jobs, task DAG + leases, cinema projects, QA issues, timelines, asset library reference guards, listing folders, and downloads.
- [x] **Slice 2 — MarketDesk Atelier Design System, Sound, Notifications, Startup & Settings**:
  - Semantic Dark Graphite + Warm Porcelain Light Mode tokens (`styles.css`), fixed `CraftCheckbox`, original 19-cue Web Audio `AtelierSoundEngine`, native WinRT Windows Toast dispatcher (`win_notify.rs`, `AppUserModelID: com.lashary.marketdesk`), Notification Center drawer, centralized Single-Modal Startup Coordinator (`App.tsx`), fixed DPI clipping in `LegalConsentModal.tsx` (verified live at 125% DPI), searchable `SettingsPage.tsx` with Accessibility / Sound Mixer / Quiet Hours / Check for Updates.
- [x] **Slice 3 — Aria Intelligence, AI Dev Team, Persistent DAG Orchestrator & Real Cursors**:
  - Deleted all fabricated sine-wave cursor loops; replaced with honest event-driven cursors (`useStudioAgentSwarm.ts`).
  - Added `AiTeamPage.tsx` (18 filmmaking roles, 5 presets, up to 10 concurrent lightweight workers separated from heavy local render semaphore) and `ActiveProductionsPage.tsx` (persistent job cards, pause/resume/cancel, startup recovery).
  - Upgraded `DeskPilotDrawer.tsx`, `RichMessage.tsx`, `AriaContextInspector.tsx` (untruncated export + honest token disclosure), `CreativeDirectionCard.tsx` (unrestricted duration), and `SkydiveControlHud.tsx`.
- [x] **Slice 4 — Genuine Blender 5.2.1 IPC, Stage 3D, Unrestricted Cinema, Visual QA, Video Editor, Audio Studio & Asset Library**:
  - Supervised Blender 5.2.1 LTS `--factory-startup` authenticated localhost JSON-RPC bridge (`blender_bridge.rs`), calibrated AgX golden-hour Nishita sky + grounded terrain/pines/river/oak bridge/Marcus rig, wired into Stage 3D UI (`CreatorStudioPage.tsx`).
  - Unrestricted duration estimator & shot segmenter (`cinema_pipeline.rs`, verified up to 4 hours / 345,600 frames / 1,440 shots).
  - Deterministic frame Visual QA engine (`visual_qa.rs`) catching missing/corrupt/black/underexposed/overexposed/flat frames into SQLite `qa_issues`.
  - Non-destructive multi-track FFmpeg `-filter_complex` Video Editor (`video_editor.rs`, `VideoEditorPage.tsx`) with Windows Segoe UI kinetic `drawtext` titles, `xfade`, `amix`, OpenTimelineIO (`.otio`) export, and post-export decode verification.
  - Asset Library (`AssetLibraryPage.tsx`) with live Poly Haven CC0 search, provenance tracking, SHA-256 download manager, and project-usage delete guard.
- [x] **Slice 5 — Commerce Parity, Honest Autopilot, Web Portals & Safe Installer**:
  - Listing Folders CRUD & atomic group rename (`ListingsPage.tsx`), cleared proxy & CSV download (`AccountsPage.tsx`), multi-cadence/timezone scheduling (`CampaignsPage.tsx`), honest Dashboard metrics (`—` on 0 runs + adaptive `All / Cinema / Commerce` focus).
  - Updated `web/product_site/_headers`, `web/product_site/index.html`, `web/product_site/downloads/latest.json`, `web/admin_portal/index.html`, `web/admin_portal/js/admin-v24-modules.js`, `web/admin_portal/js/users.js`, `web/admin_portal/js/broadcasts.js`.
  - Backup-first `BackupLegacyUserData()` migration inside `packaging/OmniSeller_Rust_x64.iss` (`AppUserModelID: com.lashary.marketdesk`, bundles `THIRD_PARTY_NOTICES.txt`).

---

## Verified Build, Test & Release Artifacts

| Artifact / Check | Result | Measured Evidence |
|---|---|---|
| Frontend Build (`tsc -b && vite build`) | **PASS** | `0` TypeScript errors, `0` shipped `.map` source maps |
| Admin Portal JS Syntax (`node --check`) | **PASS** | `JS_CHECK_EXIT=0` across all portal scripts |
| Rust Workspace Unit Tests (`cargo test --workspace`) | **PASS** | **76 / 76 tests passed** (`WORKSPACE_UNIT_TESTS_EXIT=0`) |
| Mandatory Section 47 Live Blender 5.2.1 Demo (`atelier_cinema_demo`) | **PASS** | `FINAL_SECTION47_PASS=OK` (64.12s): Pass 1 underexposed → 2 real QA issues caught → Iris corrected AgX lighting → Pass 2 24/24 frames clean → `960x540 @ 12 fps` H.264/AAC MP4 (`153.0 KB`, 0 decode errors) → FFmpeg split + kinetic title master (`139.1 KB`, 0 decode errors) + `.otio` export → startup recovery `rendering → paused` (`recovered=1`) → `0` leftover Blender processes |
| Release Desktop Binary (`omniseller-desktop.exe`) | **PASS** | `26.27 MB` (`27,546,624` bytes), version `2.7.0`, **`0 / 14` Secret Leaks** |
| Release MCP Binary (`marketdesk-mcp.exe`) | **PASS** | `8.03 MB`, live stdio JSON-RPC verified (`version: "2.7.0"`, **38 tools**), **`0 / 14` Secret Leaks** |
| Windows x64 Installer (`MarketDesk_2.7.0_x64_Setup.exe`) | **PASS** | **`13.11 MB`**, SHA-256: `52d47330aa150072890675bf151be751a2f3202171905723f04450f8ca9e0a49` (copied to `dist/installer/` & `web/product_site/downloads/`, recorded in `latest.json`) |
| Silent Windows Install (`C:\Program Files\MarketDesk\`) | **PASS** | `REINSTALL_EXIT=0`; `MarketDesk.exe` v2.7.0, `marketdesk-mcp.exe` v2.7.0, `THIRD_PARTY_NOTICES.txt` verified on disk |
| Live Installed Desktop Verification (`v27_02_installed_live_dpi_fixed.png`) | **PASS** | Launched bundled installed executable without dev server (`1786x1194` DPI-aware), visually verified single-modal `LegalConsentModal` unclipped at 125% DPI, clean close with **`0` leftover processes** |

---

## Commercial Distribution Advisories (Disclosed Truthfully)

1. **Authenticode Code Signing (`signed: false`)**: `MarketDesk_2.7.0_x64_Setup.exe` and `MarketDesk.exe` are currently **unsigned** because no commercial Authenticode `.pfx` or hardware HSM signing certificate exists on this build workstation. `web/product_site/downloads/latest.json` accurately sets `"signed": false`. Sign both executables and the installer before broad public distribution to prevent Windows SmartScreen warnings.
2. **Inno Setup Compiler License**: The installed host compiler is **Inno Setup 7.0.2 (Non-commercial use only)**. Before commercial resale of the compiled installer, rebuild `packaging/OmniSeller_Rust_x64.iss` with a commercially licensed Inno Setup 7 compiler, or migrate back to Inno Setup 6.x / WiX / NSIS under an appropriate commercial license.
3. **Cloudflare Pages 25 MiB Asset Limit**: The legacy installer `web/product_site/downloads/OmniSeller_v2.0_x64_Setup.exe` (148.4 MB) was intentionally left untouched on disk pending explicit owner approval. Our new `MarketDesk_2.7.0_x64_Setup.exe` is `13.11 MB` (well under Cloudflare Pages' 25 MiB per-file limit), but the legacy 148.4 MB file must be moved to Cloudflare R2 / GitHub Releases or removed before deploying `web/product_site/` to Cloudflare Pages.

## Known Scope & Runtime Boundaries (Disclosed Truthfully)

- **3D Character Rigging**: The Section 47 demonstration uses an articulated procedural Blender 5.2 humanoid rig for Marcus until a user attaches/imports a rigged `.glb`/`.fbx` humanoid asset via Cast or Poly Haven.
- **External Production Services**: Live Facebook Marketplace posting, live Cloudflare Pages deployment, live Firestore staging/production mutations, and third-party external CLI OAuth logins were intentionally not run against live customer accounts to prevent unintended public posts or production changes. All workflow guards, URLs, IPC handlers, and schema logic were verified via automated tests.
- **Offline Kokoro TTS**: Remains optional/unbundled; Windows SAPI and Edge Neural TTS voices are wired and active.
