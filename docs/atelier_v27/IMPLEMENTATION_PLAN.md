# MarketDesk v2.7 Atelier — Master Implementation Plan

Structured into **5 shippable vertical slices** aligned with Phases 1–22 so MarketDesk stays compiling, tested, and verifiable at every checkpoint on branch `atelier/v2.7`.

---

## Slice 1 — Critical Bug Fixes, Security Hardening & Persistent SQLite v2 Core (Phases 1–2, 18)
1. **Security & Crash Fixes (`omniseller-core`, `omniseller-auth`, `omniseller-cdp`, `omniseller-services`, `omniseller-mcp`, `src-tauri`)**:
   - Replace `cmd /C start` in `computer_use.rs` and `cli_hub.rs` with `omniseller_core::security::open_url_in_os`.
   - Fix `computer_use.rs` panic slice & `(0,0)` unknown-ref misclick; fix `campaign_orchestrator.rs` UTF-8 truncate panic; fix `deskpilot.rs` & `omniseller-mcp` `synthesize_studio_music` file-path-vs-base64 bug; enforce `allow_screen_vision` on `computer_use_goal`.
   - Fix `browser.rs` duplicate `--disable-features` flag & `TRACKED_WORKER_PIDS` leak; add `.kill_on_drop(true)` on timed-out children in `voice_call.rs`, `windows_uia_map.rs`, `pinterest_discovery.rs`, `mcp_installer.rs`.
   - Fix `firebase.rs` expiry fail-closed parsing & `targetVersion: "All"` broadcast visibility; remove evergreen resetting 24h timer in `offers.rs`; add missing keys to `SENSITIVE_SETTING_KEYS` and fix `save_settings` lock scope in `db.rs`; close license bypasses in `commands.rs` and `omniseller-mcp`; redact proxies in `list_social_channels`.
   - Fix Marketplace bugs: `?state=DRAFT` & `delete_all` in `workflows.rs`, `extract_listing_items_allocated` Catalog preservation + `spin_once()` expansion in `commands.rs`, Auto-Inbox case-insensitive intent matching & `isEscalated` guard (`autopilot.rs`, `commands.rs`), honest `None`/`-1` success rate on 0 runs (`db.rs`), Win32 `GetAsyncKeyState(VK_F6)` global stop in `autoclicker.rs`, honest non-WAV reporting in `media_perception.rs`.
2. **SQLite Schema Migration Engine (`PRAGMA user_version` v1 -> v2) in `omniseller-core/src/db.rs`**:
   - Add tables: `notifications`, `ai_crew_members`, `production_jobs`, `production_tasks`, `cinema_projects`, `qa_issues`, `editor_timelines`, `asset_library`, `listing_folders`, `downloads`.
   - Add legacy migration importer (`migrate_legacy_omniseller_if_needed`) that safely imports backed-up SQLite data without destroying user files.
3. **Desktop Fundamentals (`src-tauri/src/lib.rs`, `win_notify.rs`)**:
   - Native Windows Toast notifications (`win_notify.rs`) respecting Quiet Hours and privacy masking.
   - Multi-monitor DPI-safe window bounds persistence & offscreen clamp recovery.

## Slice 2 — MarketDesk Atelier Design System, Motion, Sonic Identity, Notifications, Startup & Settings (Phases 3–6, 20)
1. **3-Layer Atelier Design System (`rust_app/ui/src/styles.css`)**:
   - Complete Graphite Dark + Warm Porcelain Light + Restrained Emerald tokens + selective `.atelier-glass` with `@media (prefers-reduced-transparency: reduce)` & `prefers-reduced-motion` + density & font scaling attributes.
   - Fix `CraftCheckbox`, add `.craft-shimmer`, `.no-scrollbar`, `.craft-backdrop-enter`, remove global `z-index: 9998` noise overlay, eliminate dark-only `#hex` Light-Mode breakage across all views.
2. **Original Sonic Identity (`rust_app/ui/src/lib/soundEngine.ts`)**:
   - Centralized Web Audio procedural acoustic family (`19` subtle cues, throttle/dedup, ducking, Quiet Mode/DND, persistent SQLite sound prefs, isolated from exports).
3. **Notification Center (`NotificationCenter.tsx`) & Shell (`Sidebar.tsx`, `TopBar.tsx`, `DashboardPage.tsx`)**:
   - Floating glass Notification Center with unread badge, categories, filters, Mark All Read, Snooze, Quiet Hours, deep-link actions.
   - Reorganized Atelier Navigation (`Home`, `Aria Assistant`, `Creator Studio`, `Video Editor`, `Audio Studio`, `AI Dev Team`, `Active Productions`, `Library`, `Commerce`, `Autopilot`, `Settings`, `Help`).
   - Adaptive Home Dashboard with truthful metrics (`—` on 0 runs), accurate `aiReady`, and workspace focus selector.
4. **Centralized Startup Modal Coordinator & Searchable Settings (`App.tsx`, `SettingsPage.tsx`, `policies.ts`)**:
   - Single-modal state machine (zero overlaps, hotkeys disabled under blockers, non-repeating legal consent, interactive Guides, updated Guide copy).
   - Searchable categorized Settings covering General, Appearance, Sound, Notifications, AI, Creator Studio, Performance, Automation, Privacy & Security, Account, Advanced.

## Slice 3 — Aria Intelligence, AI Development Team, Persistent Orchestrator & Real Cursors (Phases 7–9)
1. **Aria Assistant Upgrade (`DeskPilotDrawer.tsx`, `RichMessage.tsx`, `AriaContextInspector.tsx`, `CreativeDirectionCard.tsx`, `SkydiveControlHud.tsx`, `aria_tools.rs`)**:
   - Full Markdown + syntax highlighting + `openExternalUrl`, full thread CRUD (Rename/Pin/Archive/Branch/Edit/Real Regenerate/Full Export/Confirmed Delete), honest estimated-vs-reported token telemetry, interactive `SkydiveControlHud`, custom duration + fixed lock in `CreativeDirectionCard`, Voice Controls, typed Tool Capability Registry.
2. **AI Development Team (`ai_team.rs`, `AiTeamPage.tsx`)**:
   - 18 filmmaking roles, 6 Team Presets, customizable roster persisted in SQLite, standby supervisor handoff, separated Cloud-AI vs Local-Render concurrency governor (`ram_governor.rs`).
3. **Persistent Production Orchestrator & Real Cursors (`production_orchestrator.rs`, `AgentCursorStage.tsx`, `useStudioAgentSwarm.ts`, `ActiveProductionsPage.tsx`)**:
   - Delete ALL fake sine-wave cursors & canned thoughts; drive cursors strictly from live `swarm://cursor` / `production://event` task events with smooth curved motion, compact 4-dot processing indicator, text caret for real edits, and cursor preferences.
   - Build **Active Productions** workspace with large project cards, duplicate-submit idempotency guard, real progress / indeterminate phase, pause/resume/cancel, and hidden-by-default History.

## Slice 4 — Genuine Blender 5.2 LTS IPC, Stage 3D, Unrestricted Cinema Pipeline, Visual QA, Video Editor, Audio Studio & Asset Library (Phases 10–15)
1. **Genuine Blender 5.2.1 LTS Supervised IPC Bridge (`blender_bridge.rs`)**:
   - Launches Blender (`--factory-startup`) with `marketdesk_blender_bridge.py` exposing an authenticated `127.0.0.1` TCP JSON-RPC bridge drained on Blender's main thread via `bpy.app.timers`.
   - Real Stage 3D workspace operations (hierarchy, select/create/transform, camera focal length/DOF/paths, lights, world sky/mist, materials, Poly Haven CC0 HDRI/textures, animated character/environment scene builder, real viewport preview, frame-range render, `.blend` save/reopen, Open in Blender).
2. **Unrestricted Cinema Production Pipeline (`cinema_pipeline.rs`) & Continuous Visual QA (`visual_qa.rs`)**:
   - Custom duration (`seconds`/`minutes`/`hours`/`frames`/`fps`), real workload/disk estimation, shot/scene segmentation, frame-sequence disk caching, checkpoint recovery, missing/corrupt frame scan, selective shot re-rendering, strict workspace-overlay isolation from exported film.
   - Real deterministic + multimodal Visual QA engine logging structured issues to SQLite `qa_issues` and executing `Create -> Inspect -> Document -> Correct -> Re-render -> Verify`.
3. **Non-Destructive Video Editor (`video_editor.rs`, `VideoEditorPage.tsx`), Audio Studio (`AudioStudioPage.tsx`) & Asset Library (`asset_library.rs`, `AssetLibraryPage.tsx`)**:
   - Rust Multi-Track Timeline IR + FFmpeg `-filter_complex` compiler + OpenTimelineIO `.otio` export + post-export FFmpeg decode validation + kinetic typography presets + undo/redo.
   - Audio Studio (waveform, multi-track mix, volume/pan/fades/ducking/normalize/export, uncapped stereo procedural music & cinematic ambience).
   - Universal Asset Library (Grid/List, Poly Haven CC0 live browser with attribution & provenance, duplicate/missing-file scan, project-usage deletion guard, centralized Download Manager).

## Slice 5 — Marketplace Parity, Honest Autopilot, Web Portals, Mandatory Cinema Demo, QA Gates & Safe Installer Release (Phases 16–17, 19, 21–22)
1. Complete Listing Folders CRUD, fixed Dry Run modal, Catalog index-shift fix, Account proxy clear + file CSV export + launch lock, Campaign schedule type/timezone UI, honest Social Autopilot draft/calendar approval runner.
2. Fix `web/product_site/` (`_headers`, purge 148 MB stale `.exe`, Atelier v2.7.0 copy/screens, `downloads/latest.json` with SHA-256) and `web/admin_portal/` (Support Chat dual schema, HWID subcollection deletion, 3 stray `</div>` fix, remove exposed login emails, broadcast `"All"` fix, honest telemetry).
3. Upgrade `packaging/OmniSeller_Rust_x64.iss` with **mandatory backup-first legacy migration**, `THIRD_PARTY_NOTICES.txt`, `AppUserModelID`, and bump version to `2.7.0`.
4. Execute **Section 47 Mandatory Cinema Studio Demonstration** live via Blender 5.2.1 LTS + FFmpeg 7.1 (Marcus on sunlit wooden bridge over misty river valley -> real viewport capture -> real Visual QA issue detection, fix, re-render, verify -> playable validated MP4 + >60s checkpointed plan + timeline edit + concurrent job & restart persistence tests).
5. Run all 7 Quality Gates, install `MarketDesk_2.7.0_x64_Setup.exe`, visually inspect installed desktop & web builds, and publish truthful **Section 51 Final Development Report**.
