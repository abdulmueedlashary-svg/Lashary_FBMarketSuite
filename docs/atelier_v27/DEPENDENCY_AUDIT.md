# MarketDesk v2.7 Atelier — Dependency & License Audit

Audited directly from `rust_app/Cargo.toml`, `rust_app/Cargo.lock`, `rust_app/ui/package.json`, and local toolchain inspection (`2026-12-16`).

## 1. Core Runtime Toolchain (Verified Installed)

| Tool / Engine | Verified Version | Official Source | License | Disposition |
|---|---|---|---|---|
| **Rust (`rustc` / `cargo`)** | `1.100.1` (`edition = "2024"`) | rust-lang.org | MIT / Apache-2.0 | **Keep** — primary backend/desktop core |
| **Tauri v2** | `2.x` (`tauri`, `tauri-plugin-single-instance`) | tauri.app | MIT / Apache-2.0 | **Keep** — native WebView2 shell |
| **Node.js / Vite / React / TS** | Node `v24.18.0`, React `19.3.1`, Vite `6.4.6`, TS `5.7.3`, Tailwind `4.0.0` | react.dev / vite.dev | MIT / Apache-2.0 | **Keep** — move `@types/three` to `devDependencies` |
| **Blender LTS** | `Blender 5.2.1 LTS` (Python `3.13.13`, `BLENDER_EEVEE` & `CYCLES`) | blender.org | GPL-3.0 (external out-of-process executable) | **Integrate out-of-process** via authenticated localhost JSON-RPC IPC bridge; never link/embed GPL code into MarketDesk binary |
| **FFmpeg** | `ffmpeg-win-x86_64-v7.1.exe` (via `imageio_ffmpeg`) | ffmpeg.org | LGPL / GPL (external out-of-process CLI) | **Integrate out-of-process** via auto-discovery + opt-in verified Download Manager; never statically link GPL builds |
| **OpenCode CLI** | `opencode v2.4.6` | opencode.ai | MIT | **Keep** as default AI provider (out-of-process CLI/server) |
| **Antigravity CLI (`agy`)** | `1.5.31` | Google Antigravity | Proprietary (user-installed CLI) | **Keep** as optional detected provider |
| **Poly Haven Public API** | `https://api.polyhaven.com` | polyhaven.com | Assets: **CC0 1.0 Universal**; Live API requires visible `"Powered by Poly Haven"` UI attribution & custom `User-Agent` | **Adopt** for commercial-safe HDRIs, PBR textures & 3D assets with full provenance logging |
| **Inno Setup** | `7.0.2` | jrsoftware.org | Inno Setup License | **Keep** with safe backup-first migration + `AppUserModelID` shortcut support |

## 2. Direct Rust Workspace Dependencies (`rust_app/Cargo.toml`)

| Crate | Version | License | Footprint / Risk | Decision |
|---|---|---|---|---|
| `serde` / `serde_json` | `1.x` | MIT OR Apache-2.0 | Low / Actively maintained | **Keep** |
| `tokio` / `tokio-util` | `1.x` / `0.7` | MIT | Core async runtime | **Keep** |
| `reqwest` | `0.12` (`rustls-tls`) | MIT OR Apache-2.0 | Pure-Rust TLS, zero OpenSSL DLLs | **Keep** |
| `rusqlite` (`bundled`) | `0.34` | MIT (SQLite: Public Domain) | Embedded SQLite WAL | **Keep** — expand schema with versioned migrations |
| `sha2`, `ed25519-dalek`, `zeroize` | `0.10`, `2`, `1` | MIT / Apache-2.0 / BSD-3-Clause | Cryptography & memory hygiene | **Keep** |
| `tokio-tungstenite`, `futures-util` | `0.26`, `0.3` | MIT / Apache-2.0 | Direct CDP & Edge TTS WebSockets | **Keep** |
| `image` | `0.25` | MIT OR Apache-2.0 | Image processing & frame QA inspection | **Keep** |
| `sysinfo` | `0.33` | MIT | Live CPU/RAM/disk resource governor | **Keep** |
| `windows-sys` / `winreg` | `0.59` / `0.55` | MIT OR Apache-2.0 | Native Win32 DPAPI, Job Objects, SendInput, GDI, DPI/Monitor bounds, Toast | **Keep** |
| `rfd` | `0.18` | MIT | Native OS file/folder pickers | **Keep** |

## 3. Direct Frontend Dependencies (`rust_app/ui/package.json`)

| Package | Version | License | Compliance & Technical Notes | Decision |
|---|---|---|---|---|
| `react`, `react-dom` | `19.3.1` | MIT | Core UI framework | **Keep** |
| `@tauri-apps/api` | `^2.3.0` | MIT OR Apache-2.0 | Tauri v2 IPC & events | **Keep** |
| `lucide-react` | `^0.475.0` | ISC | Crisp vector icons (`strokeWidth={1.65}`) | **Keep** |
| `sonner` | `^2.0.8` | MIT | Lightweight transient toasts (complementing new persistent Notification Center) | **Keep** |
| `three` | `^0.187.0` | MIT | Interactive 3D fallback preview (`@types/three` moved to `devDependencies`) | **Keep** |
| `mediabunny` | `^1.66.8` | **MPL-2.0** (Weak Copyleft) | Requires shipping MPL-2.0 notice + source availability link in `THIRD_PARTY_NOTICES.txt` & installer | **Keep + Comply** |
| `@fontsource-variable/plus-jakarta-sans`, `instrument-sans`, `jetbrains-mono` | `^5.3.1` | **OFL-1.1** | Open-source commercial-safe typography; requires OFL-1.1 notice in `THIRD_PARTY_NOTICES.txt` | **Keep + Comply** |

## 4. Transitive Licenses Requiring Notice (Included in `THIRD_PARTY_NOTICES.txt`)
- **MPL-2.0**: `cssparser@0.38.0`, `cssparser-macros@0.7.1`, `dtoa-short@0.3.5`, `option-ext@0.2.0`, `selectors@0.41.0` (unmodified crates; full MPL-2.0 notice bundled).
- **Unicode-3.0**: `icu_*`, `zerovec`, `tinystr`, `litemap`, `unicode-ident`.
- **CDLA-Permissive-2.0**: `webpki-roots`.

## 5. Evaluated & Explicitly Rejected Heavy Additions
- **Bundled `ffmpeg-next` C bindings / static GPL FFmpeg**: Rejected to avoid GPL license contamination and 100+ MB installer bloat; use out-of-process FFmpeg CLI (`-filter_complex`) with clean path discovery + opt-in Download Manager.
- **Bundled local LLM / ONNX weights (`ort` + Kokoro-82M) as mandatory deps**: Rejected to keep installer lean (~13 MB) and honor Section 27 ("Do not add large local AI models as mandatory dependencies"). Removed unimplemented Kokoro stub claims so voice status is 100% truthful.
- **Native WinRT/WebView2 Audio via `rodio`/`cpal` for UI chimes**: Evaluated vs centralized Web Audio API (`AtelierSoundEngine`) + Rust WAV synthesis. For sub-15ms UI interaction sounds inside WebView2 with zero extra native audio-device lock conflicts against Blender/FFmpeg/Edge TTS playback, a centralized Web Audio procedural synthesizer (`AudioContext` + filtered resonators + priority/throttle/ducking bus) is cleaner, zero-bloat, never bleeds into rendered FFmpeg/Blender exports, and integrates seamlessly with Windows audio output routing. Native Rust PCM16 WAV synthesis (`openfield_music.rs`) remains strictly dedicated to exportable film audio stems.
