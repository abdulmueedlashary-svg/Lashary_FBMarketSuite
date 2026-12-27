# MarketDesk v2.7 Atelier — Phase 0 Complete Project Audit

**Audit Date:** 2026-12-16  
**Baseline Audited:** MarketDesk `v2.6.0` (branch checkpointed non-destructively to `atelier/v2.7`)  
**Reference Hardware:** Windows 11 x64, 8 logical cores, 15.94 GB RAM, AMD Radeon RX 560 (4 GB VRAM), `C:` 71.78 GB free, `G:` 3.15 GB free (Disk Guard active).  
**Verified Local Tools:** `rustc 1.100.1`, `node v24.18.0`, `python 3.14.6`, `Blender 5.2.1 LTS` (`BLENDER_EEVEE` & `CYCLES`), `imageio_ffmpeg v7.1`, `opencode v2.4.6`, `agy 1.5.31`, Inno Setup `7.0.2`. (`claude`, `codex`, `gemini` CLIs not installed on host.)

---

## 1. Executive Audit Verdict

MarketDesk `v2.6.0` has a genuinely solid native Rust/Tauri v2 foundation (`omniseller-core`, `omniseller-auth`, `omniseller-cdp`, `omniseller-services`, `omniseller-mcp`, `omniseller-desktop`) with working DPAPI encryption, SQLite WAL storage, direct Chromium CDP automation, Firebase/Firestore licensing, and OpenCode CLI integration.

However, deep code-level and runtime inspection exposed **critical commercial, security, truthfulness, and quality defects** that must be corrected before shipping `v2.7.0 Atelier`:

1. **Simulated/Incomplete Cinematic Production & AI Swarm**:
   - `useStudioAgentSwarm.ts` loops 6–10 fake sine-wave cursors with canned `"Thinking about..."` text even when zero jobs are running; `ruflo_swarm.rs` emits 3 hardcoded cursor coordinates around a single sequential LLM call; `openfield_studio.rs` sleeps `320ms` and steps synthetic progress `8 -> 24 -> 52 -> 76 -> 90 -> 100` with zero real AI calls.
   - `studio_tools_bridge.rs` generates only 8 hardcoded primitive-shape Blender templates (single PNG still only, saved to `creator_exports/` instead of `creator_studio/exports/` so it never shows in Library) — **zero** persistent Blender IPC bridge or live interactive Stage 3D viewport.
   - Arbitrary video duration caps (`4..=30s` `u8` in `openfield_studio.rs`, `{6,10,15,24}s` in `CreatorStudioPage.tsx` & `deskpilot.rs`).
   - Zero non-destructive multi-track Video Editor, zero Audio Studio mixer, zero Continuous Visual QA Issue Register.
2. **Critical Security & Licensing Gaps**:
   - OS command injection via `cmd /C start "" <url>` in `computer_use.rs:487-498` and `cli_hub.rs:20-37`.
   - `firebase.rs:62-101` (`verify_firebase_jwt_claims`) checks `sig.len() < 16` without verifying RS256 signatures, and treats unparseable `expires_at` as non-expired (`firebase.rs:1778-1790`).
   - Tauri & MCP license bypasses (`aria_speak_voice_cmd` unauthenticated, `ensure_signed_in` instead of `ensure_licensed` on AI/CLI/music/STT/media commands, `resources/read` & `prompts/get` unauthenticated in `omniseller-mcp`).
   - Plaintext proxy credentials exposed in `omniseller-mcp` `list_social_channels`; missing sensitive keys in `SENSITIVE_SETTING_KEYS`.
   - Unprotected `cmd`/PowerShell/Chrome/whisper/MCP child processes missing `.kill_on_drop(true)` causing orphan process leaks on timeout.
3. **Critical Commerce, Installer & Web Defects**:
   - `packaging/OmniSeller_Rust_x64.iss` wipes legacy `%LOCALAPPDATA%\Lashary\OmniSeller` and `FBMarketSuite` customer databases/profiles **without backing them up or migrating them first**.
   - `workflows.rs` routes `delete_all` to `/marketplace/create/item`, and runs `delete_drafts`/`publish_drafts` without `?state=DRAFT` (live listing deletion hazard!).
   - `commands.rs:3942-4030` (`extract_listing_items_allocated`) overwrites Catalog per-item images/locations/tags with the `standard` pool; `{spintax|variants}` is never expanded before publishing.
   - `autopilot.rs:215` compares lowercase intents against uppercase `ppc.rs:366` intents and `execute_auto_inbox_sweep` skips `isEscalated` safety checks.
   - `web/product_site/_headers:7-9` renames every `.exe` download to legacy `OmniSeller_v2.0_x64_Setup.exe`, and `downloads/` contains a 148.4 MiB legacy installer violating Cloudflare Pages' 25 MiB limit.
   - `web/admin_portal/` Support Chat is broken two-way (`createdAt` vs `timestamp` mismatch), `removeDevice` fails to delete `users/{uid}/devices/{hwid}` subcollection, `index.html:888-890` has 3 stray `</div>` tags, and broadcast `targetVersion: "All"` is silently suppressed on v2.6.0.
4. **UI/UX, Accessibility & Missing Desktop Fundamentals**:
   - Broken `CraftCheckbox` (invisible checkmark + undefined `var(--inset)`), undefined `.craft-shimmer`, `.no-scrollbar`, `.craft-backdrop-enter`, and 387 hardcoded `#hex` / 300 dark-only Tailwind lines breaking Light Mode across Creator Studio, Context Inspector, Creative Direction Card, Aria, and AuthGate.
   - 4 overlapping startup modals + double-triggered voice greetings + fabricated `100%` Dashboard success rate on 0 runs + evergreen resetting 24h fake countdown.
   - Missing Notification Center & native Windows Toasts, missing original Sonic Identity engine, missing persistent multi-monitor DPI-safe window bounds recovery, missing Download Manager, missing `THIRD_PARTY_NOTICES.txt` (required for MPL-2.0 `mediabunny` & OFL-1.1 fonts).

---

## 2. Subsystem Health Summary

| Subsystem | v2.6.0 Truthful Status | Primary Root Cause |
|---|---|---|
| Core SQLite / Crypto / Proxy (`omniseller-core`) | **Working but needs improvement** | No `PRAGMA user_version` migrations; TOCTOU race in `save_settings`; missing tables for Atelier subsystems |
| Auth & Licensing (`omniseller-auth`) | **Working but needs improvement** | Unverified JWT sig; evergreen resetting promo timer; broadcast `"All"` version filter bug |
| Direct CDP & Marketplace (`omniseller-cdp`) | **Broken** | `delete_drafts` missing `?state=DRAFT`, `delete_all` wrong URL, duplicate `--disable-features`, PID leak, `social_publishers.rs` never publishes & kills draft |
| Aria, Voice & Providers (`omniseller-services`) | **Working but needs improvement** | `cmd /C start` injection, `synthesize_studio_music` base64 bug, synthetic token estimates, truncated export, incomplete Markdown, orphan child timeouts |
| Multi-Agent Swarm & Cursors (`ruflo_swarm.rs`, `useStudioAgentSwarm.ts`) | **Broken (Simulated)** | Fake sine-wave loops & hardcoded cursor coords with zero persistent DAG/leases |
| Cinema Studio & Blender (`openfield_studio.rs`, `studio_tools_bridge.rs`) | **Broken (Simulated / Template)** | Hard 4–30s duration cap, 8 primitive-shape Blender templates, zero Blender IPC, wrong export dir, fake progress |
| Video Editor / Audio Studio / Visual QA | **Missing** | No NLE timeline compiler, no Audio Studio mixer, no Visual QA issue register |
| Notifications & Sound System | **Missing / Partial** | No SQLite notifications table, no native Windows toasts, no centralized sound engine |
| Installer & Web Properties | **Broken** | Unbacked-up legacy wipe, `_headers` filename override, 148 MB stale binary, Support Chat & HWID revocation bugs, missing `THIRD_PARTY_NOTICES.txt` |
