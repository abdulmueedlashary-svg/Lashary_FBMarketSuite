# Lashary AiMarketSuite QML Migration

## Production architecture

The authenticated application now starts in `QmlMainShell`. `AppBridge` is the
single QML boundary for accounts, jobs, settings, storage maintenance, support,
safe listing creation, live progress, pause/resume, and notifications. Account
and job lists are exposed through `QAbstractListModel` implementations rather
than copied into view-owned state.

Existing browser automation, persistence, encryption, authentication,
entitlement, and retry behavior remain Python-owned. Advanced marketplace
screens are hosted from the QML shell using their proven Qt Widgets pages until
each reaches full QML parity. `FBMARKETSUITE_WIDGETS_FALLBACK=1` keeps a
recovery path for machines with a QML runtime problem.

## Safety decisions

- The display-name rebrand does not change the existing local data directory,
  application ID, or executable filename. Existing accounts and settings stay
  discoverable, and installed upgrades remain compatible.
- Destructive automations are not offered by the streamlined listing page.
  They remain in the full workspace with their existing typed confirmations.
- The in-app log viewer is read-only, capped at 800 lines, and redacts common
  passwords, tokens, cookies, Facebook session values, and proxy credentials.
- The native Windows border is retained for dependable resizing, snapping,
  DPI changes, accessibility, and multi-monitor behavior. The QML application
  bar supplies product navigation and global controls.
- `.env`, browser cookies, login databases, build output, and browser profiles
  are excluded from the migration backup and are never bundled as source data.

## UI structure

- `qml/Main.qml`: cached page router, animated sidebar, application bar,
  notification center, command palette, global status strip, shortcuts.
- `qml/theme/Theme.qml`: semantic dark/light tokens, spacing, radii, motion.
- `qml/components/`: buttons, cards, fields, empty states, skeletons, toasts,
  status badges, progress, timeline, command palette, page headings.
- `qml/pages/`: dashboard, accounts, listing automation, jobs, settings, guide,
  support, about, and the diagnostic log viewer.

## Developer commands

```powershell
$env:PYTHONPATH="$PWD\src"
python -m fbmarketsuite.main
```

Run all tests:

```powershell
$env:PYTHONPATH="$PWD\src"
$env:QT_QPA_PLATFORM="offscreen"
python -m pytest -q
```

Create the protected application and installer:

```powershell
powershell -ExecutionPolicy Bypass -File .\packaging\build_release.ps1
```

## Migration status

The core shell, dashboard, accounts, item-listing control surface, jobs,
settings, guide, support, about, diagnostics, command system, and reusable
components are QML. Vehicle/property listing, engagement, scrape, proxy,
advanced account imports, full automation controls, and support chat are hosted
from their existing production Widgets implementations to preserve complete
functionality while avoiding duplicate backend logic.
