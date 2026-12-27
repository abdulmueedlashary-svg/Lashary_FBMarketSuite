# MarketDesk v2.7 Atelier — Architecture Decisions Record (ADR)

Every architectural choice below is grounded in Phase 0 runtime probes, authoritative documentation, license constraints, and observed defects on this reference PC (`Windows 11 x64`, `16 GB RAM`, `8 logical cores`, `Radeon RX 560 4 GB`, `Blender 5.2.1 LTS`, `imageio_ffmpeg v7.1`, `opencode v2.4.6`, `agy 1.5.31`).

---

## ADR-001: Keep Core Engine in Rust + Out-of-Process GPL/LGPL Media Engines
- **Decision**: Retain the 6-crate Rust/Tauri v2 architecture (`omniseller-core`, `omniseller-auth`, `omniseller-cdp`, `omniseller-services`, `omniseller-mcp`, `omniseller-desktop`). Keep **Blender 5.2.1 LTS** (GPL-3.0) and **FFmpeg** (LGPL/GPL) strictly out-of-process as supervised child processes (wrapped in Windows Job Objects with `KILL_ON_JOB_CLOSE`).
- **Rationale**: Zero GPL license contamination, ~13 MB native installer footprint, full hardware-accelerated rendering & encoding, and crash isolation (a Blender or FFmpeg crash cannot terminate MarketDesk).

## ADR-002: Genuine Blender 5.2 LTS Supervised Local IPC Bridge (Stage 3D)
- **Decision**: Replace `studio_tools_bridge.rs`'s template-only 8-primitive cold scripts with a **genuine supervised Blender bridge (`blender_bridge.rs`)**:
  - Rust launches Blender with `--factory-startup` (preventing broken user add-ons like `rokoko-studio-live` or legacy `blender_mcp_addon` from failing startup!) and our self-contained bridge script (`marketdesk_blender_bridge.py`).
  - Inside Blender, an authenticated localhost-only TCP JSON-RPC server (`127.0.0.1:<ephemeral_port>` + per-session 256-bit HMAC/bearer token) queues commands into a thread-safe queue drained exclusively on Blender's main thread via `bpy.app.timers.register(...)` (respecting Blender 5.2's strict main-thread data-block rules!).
  - Supports real interactive operations: scene hierarchy inspection, object create/select/transform/delete, camera rig & focal length/DOF/keyframed paths, lighting & world sky/volumetric mist, PBR materials & Poly Haven HDRI/texture application, rigged character animation & physics, offscreen viewport preview capture (`BLENDER_EEVEE` / `CYCLES`), frame-range PNG sequence rendering, `.blend` save/reopen, and `Open in Blender`.
- **Rationale**: Safe main-thread execution, zero native HWND focus/input hacks inside Tauri, verifiable live Blender scene as the single source of truth.

## ADR-003: Unrestricted Custom Video Duration via Segmented Frame-Sequence & Checkpointed Rendering
- **Decision**: Remove `u8` (`4..=30s`) and `{6,10,15,24}s` duration caps across Rust and React (`openfield_studio.rs`, `scene_program.rs`, `deskpilot.rs`, `CreatorStudioPage.tsx`). Introduce a structured **Cinema Project** format (`cinema_pipeline.rs`) supporting arbitrary duration (`seconds`, `minutes`, `hours`, custom `fps` and `frame_count`), decomposed into `Acts -> Scenes -> Shots -> Frame Ranges`.
- **Execution**:
  - Calculates real workload estimates (total frames, estimated disk footprint, estimated render time) BEFORE starting large jobs.
  - Renders shot-by-shot PNG frame sequences to disk with a persistent SQLite `render_checkpoints` manifest (`missing`/`corrupt` frame scanner, selective single-shot re-rendering, crash/restart recovery).
  - Separates workspace overlays (AI cursors, status pills, logs) completely from rendered film outputs.

## ADR-004: Genuine Non-Destructive Multi-Track Video Editor (`video_editor.rs`) + OpenTimelineIO Interchange
- **Decision**: Build a pure-Rust non-destructive timeline model (`VideoProject -> VideoTrack[] -> TimelineClip[]`, transitions, speed, color grade, kinetic titles, audio volume/fades/ducking, markers, undo/redo snapshots) that compiles cleanly into an **FFmpeg `-filter_complex` DAG** (`trim`, `atrim`, `setpts`, `scale`/`crop`/`eq`, `drawtext`/ASS kinetic typography, `xfade`, `amix`, `afade`, `loudnorm`) + exports/imports **OpenTimelineIO (`.otio`) JSON**.
- **Media Validation**: Every exported video/audio file is verified via `ffmpeg` decode check + stream/duration/resolution/frame/audio integrity verification BEFORE declaring export complete.

## ADR-005: Persistent SQLite Task DAG, Leases, Heartbeats, Notifications & Schema Migrations (`db.rs`)
- **Decision**: Upgrade `omniseller-core/src/db.rs` with a proper `PRAGMA user_version` schema migration engine (`v1 -> v2`) adding ACID tables:
  - `notifications` (persistent inbox, categories, read/snooze/dismiss, deep-link actions, deduplication hash)
  - `production_jobs` & `production_tasks` (persistent state machine: `Draft/Queued/Preparing/InProduction/Rendering/Inspecting/Correcting/Paused/Completed/Failed/Cancelled`, dependency DAG edges, worker lease + heartbeat timestamp, retry count, checkpoint JSON, idempotency key)
  - `ai_crew_members` (user-customizable AI Development Team roster: name, avatar, color, role, provider, model, effort, skills, permissions, active flag)
  - `cinema_projects` & `qa_issues` (structured projects + Visual QA Issue Register: severity, frame range, evidence path, assigned crew, state, verification result)
  - `editor_timelines` & `asset_library` (projects, characters, props, environments, materials, audio, provenance & license metadata, usage reference protection)
  - `downloads` (centralized Download Manager history, checksums, status)
- **Concurrency Separation**: Separate lightweight cloud-AI concurrency (5–10+ workers on 16 GB RAM) from heavy local process concurrency (Blender renderers / FFmpeg encoders limited cleanly by live RAM & CPU/VRAM budget with strict 2 GB OS reserve!).

## ADR-006: Honest Event-Driven AI Activity Cursors (Zero Fabricated Thoughts)
- **Decision**: Delete synthetic `setInterval` Lissajous fake cursor loops and canned `"Thinking about..."` text from `useStudioAgentSwarm.ts` and `ruflo_swarm.rs`.
- **Replacement**: Cursors render ONLY from real backend `swarm://cursor` and `production://event` telemetry emitted by actual running tasks/crew members, featuring smooth spring/curved interpolation, a compact 4-dot processing indicator when active, text insertion caret during real code/script edits, and honest idle/backend-activity indicators when no visual coordinate applies.

## ADR-007: MarketDesk Atelier Design System + Original Sonic Identity + Native Windows Toasts
- **Decision**:
  - Consolidate `styles.css` into a 3-layer token system (Deep Graphite Dark + Warm Porcelain Light + Restrained Emerald + selective `.atelier-glass` floating chrome with mandatory `prefers-reduced-transparency` and `prefers-reduced-motion` fallbacks).
  - Fix broken `CraftCheckbox`, `.craft-shimmer`, `.no-scrollbar`, `.craft-backdrop-enter`, and eliminate dark-only `#hex` overrides across Light Mode.
  - Build `AtelierSoundEngine` (`ui/src/lib/soundEngine.ts`) generating original, subtle, commercially safe acoustic cues completely isolated from exported production media, controlled by SQLite-persisted Sound Settings + Quiet Mode / DND.
  - Deliver native Windows Toast notifications from Rust (`win_notify.rs` using WinRT Toast XML tied to Start Menu shortcut `AppUserModelID: "com.lashary.marketdesk"`) respecting privacy masking and quiet hours.

## ADR-008: Safe Backup-First Installer Migration & Honest Update Strategy
- **Decision**:
  - Upgrade `OmniSeller_Rust_x64.iss` so legacy cleanup NEVER destroys customer data: automatically copies any existing `%LOCALAPPDATA%\Lashary\OmniSeller` / `FBMarketSuite` SQLite DB, settings, profiles, and media into `%LOCALAPPDATA%\Lashary\MarketDesk\migration_backup_<timestamp>\` AND imports legacy SQLite data on first launch before removing obsolete binaries/caches/shortcuts.
  - Register `AppUserModelID: "com.lashary.marketdesk"` on Start Menu shortcut for reliable Windows Action Center toasts.
  - Ship `THIRD_PARTY_NOTICES.txt` (MPL-2.0 + OFL-1.1 + MIT/Apache notices) in installer & About screen.
  - Publish truthful `web/product_site/downloads/latest.json` (version, SHA-256 checksum, release notes, download URL) verified by MarketDesk's in-app Check for Updates (explicitly marked unsigned unless an Authenticode certificate is supplied).
