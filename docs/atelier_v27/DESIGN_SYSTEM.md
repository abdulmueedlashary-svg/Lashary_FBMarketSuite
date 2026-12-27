# MarketDesk Atelier — Design System Specification (v2.7)

## 1. Visual Philosophy
MarketDesk Atelier delivers the quiet craftsmanship, spatial clarity, restrained materiality, and responsive physics associated with flagship professional desktop software while preserving MarketDesk's unmistakable **emerald** brand identity.

- **Dark Surface Palette (Atelier Graphite)**: Deep neutral graphite (`#0B0D10` canvas, `#12151B` surface, `#181C24` elevated, `#1E242E` subtle fill) — zero cool-navy AI slop, zero neon blooms.
- **Light Surface Palette (Warm Porcelain)**: Refined warm porcelain (`#F6F5F2` canvas, `#FFFFFF` surface, `#EFECE6` sidebar, `#F9F8F6` elevated) with full WCAG AA (`>= 4.5:1`) contrast across every page, including Creator Studio, Video Editor, Audio Studio, AI Development Team, Context Inspector, and Auth Gate.
- **Restrained Emerald Accent**: Dark `#10B981` (hover `#34D399`, soft tint `rgba(16, 185, 129, 0.12)`), Light `#047857` (hover `#065F46`, soft tint `rgba(4, 120, 87, 0.10)`). Semantic status tokens (`--status-success`, `--status-warning`, `--status-danger`, `--status-info`) adapt cleanly per theme.

## 2. Three-Layer Token Architecture (`rust_app/ui/src/styles.css`)
1. **Primitive Tokens**: Neutral graphite/porcelain ramps, emerald/amber/crimson/sky ramps, font families (`Plus Jakarta Sans`, `Instrument Sans`, `JetBrains Mono`), spacing scale (`4px` base), radii (`6px`, `10px`, `14px`, `18px`), motion durations (`120ms` fast, `200ms` standard, `320ms` spatial), and custom easing curves (`--ease-out: cubic-bezier(0.23, 1, 0.32, 1)`, `--ease-in-out: cubic-bezier(0.77, 0, 0.175, 1)`, `--ease-drawer: cubic-bezier(0.32, 0.72, 0, 1)`).
2. **Semantic Tokens**: `--bg`, `--surface`, `--surface-elevated`, `--surface-inset`, `--sidebar`, `--border`, `--border-strong`, `--text`, `--text-secondary`, `--text-muted`, `--accent`, `--accent-hover`, `--accent-soft`, `--danger`, `--danger-soft`, `--warning`, `--warning-soft`, `--info`, `--info-soft`, `--glass-bg`, `--glass-border`, `--glass-blur`, `--focus-ring`.
3. **Component Tokens**: `.atelier-glass` (floating chrome ONLY), `.atelier-surface` (opaque crisp reading/editing layer), `.atelier-btn`, `.atelier-input`, `.atelier-badge`, `.craft-checkbox`, `.craft-shimmer`.

## 3. Selective Apple-Inspired Materials (No Glass-on-Glass)
- **Translucent Chrome (`atelier-glass`)** is restricted strictly to floating functional layers: floating Notification Center, Command Palette, contextual toolbars, floating inspector sheets, and media transport overlays.
- **Opaque Content Layers** remain clean and high-legibility for code, chat streams, timelines, forms, tables, and 3D/video viewports.
- **Accessibility & Performance Fallbacks**:
  - `@media (prefers-reduced-transparency: reduce)` and `html[data-reduced-transparency="true"]` immediately disable `backdrop-filter` and switch `.atelier-glass` to opaque high-contrast `--surface-elevated`.
  - `@media (prefers-reduced-motion: reduce)` and `html[data-reduced-motion="true"]` disable transform/position animations while keeping gentle opacity/color state cues.
  - `html[data-density="compact" | "comfortable" | "spacious"]` and `html[data-font-scale="90" | "100" | "110" | "120"]` scale spacing and typography proportionally.

## 4. Typography Scale
| Role | Token / Utility | Family | Size / Line Height | Notes |
|---|---|---|---|---|
| Display | `.type-display` | Plus Jakarta Sans | `28px / 1.15` | Weight `650`, tracking `-0.025em` |
| Page Title | `.type-page-title` | Plus Jakarta Sans | `20px / 1.25` | Weight `600`, tracking `-0.015em` |
| Section Heading | `.type-section` | Plus Jakarta Sans | `15px / 1.35` | Weight `600` |
| Body | `.type-body` | Instrument Sans | `13.5px / 1.55` | Weight `400` |
| Secondary | `.type-secondary` | Instrument Sans | `12.5px / 1.45` | `--text-secondary` |
| Caption | `.type-caption` | Instrument Sans | `11px / 1.35` | `--text-muted` |
| Numeric Data | `.font-mono-num` | JetBrains Mono | `tabular-nums` | Aligned KPIs, frames, timestamps |

## 5. Motion Rules (Emil Kowalski Craftsmanship Principles)
- Keyboard-initiated quick toggles (Command Palette `Ctrl+K`, Escape dismiss) animate at `0ms` for instant Raycast-like feel.
- Interactive press feedback uses `:active { transform: scale(0.97); }` (`140ms var(--ease-out)`).
- Modals & popovers enter from `scale(0.96) + opacity: 0` (never `scale(0)`), using GPU-only `transform` and `opacity` transitions.
- Zero global noise overlay covering canvases (`body::before` `z-index: 9998` removed so video/3D viewports stay color-accurate).

## 6. MarketDesk Sonic Identity (`AtelierSoundEngine`)
Original Web Audio synthesized acoustic palette (zero proprietary Apple sound files, completely isolated from exported production media):
- Subtle tactile cues (`startup`, `welcome`, `click`, `toggle_on`, `toggle_off`, `accepted`, `notification`, `message`, `listen_start`, `listen_stop`, `aria_complete`, `production_start`, `production_complete`, `render_complete`, `export_done`, `import_done`, `warning`, `error`, `success`).
- Priority queue + `75ms` per-cue duplicate suppression + Quiet Mode / Do Not Disturb + independent Master, UI, Notification, Voice, and Preview volume sliders persisted to SQLite.
