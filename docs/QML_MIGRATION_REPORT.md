# FBMarketSuite QML Migration Report

## Backup

- Rollback copy: `C:\Users\error\Desktop\FBMarketSuite_BACKUP_BEFORE_QML_2026-08-12_001025`
- Created: 2026-08-12 00:10 Asia/Karachi
- Verification: source and backup both contain 1,057 files and 538,147,512 bytes. SHA-256 pairs matched for the runner, application entry point, legacy shell, requirements, project metadata, PyInstaller spec, release script, and local `.env`.
- Git: unavailable in this checkout, so no migration branch or tag could be created. The verified external copy is the rollback point.

## Architecture

- Old workspace: PySide6 QWidget pages inside `MainShell`.
- QML preview workspace: `QmlMainShell` hosts Qt Quick/QML through `QQuickWidget`.
- Authentication and entitlement routing remain in the proven QWidget `AppRouter` during the incremental migration.
- `AppBridge` exposes secret-safe `QAbstractListModel` account/job data, real metrics, settings, support actions, decisions, and structured automation state.
- Playwright, browser profiles, credentials, cookies, storage, job checkpoints, and Marketplace logic remain in Python.
- `FunctionWorker` and `QThreadPool` keep browser work off the GUI thread. QML decisions release a bounded worker event; safe stop also releases a pending decision.
- The complete `MainShell` is the production default because the QML preview has not reached feature parity. Developers can opt into QML with `FBMARKETSUITE_QML_PREVIEW=1`; a QML load failure still falls back safely. No legacy UI was deleted.

## Files

Created:

- `src/fbmarketsuite/bridge/__init__.py`, `app_bridge.py`, and `models.py`
- `src/fbmarketsuite/ui/shell/qml_shell.py`
- `src/fbmarketsuite/qml/Main.qml`
- 12 reusable QML components, 8 pages, 5 dialogs, and 6 theme files
- `docs/QML_MIGRATION_MAP.md` and this report
- `tests/test_qml_migration.py` and `tests/qml_render_matrix_probe.py`

Modified:

- `src/fbmarketsuite/ui/shell/app_router.py`
- `src/fbmarketsuite/automation/runner.py`
- `src/fbmarketsuite/main.py`
- `Lashary_FBMarketSuite.spec`
- `pyproject.toml`

Removed: none.

Intentionally unchanged: account/workspace/job/settings schemas, browser-profile storage, authentication services, Firebase services, Playwright selectors and action engine except for structured progress callbacks, and the legacy QWidget shell.

## Backend Preservation

- The runner still creates the whole draft batch before Phase 2.
- Phase 2 still opens the newest session batch, continues each draft, sets its location, and publishes sequentially.
- Existing restriction, login, draft mismatch, location failure, uncertain publish, recovery, and checkpoint behavior remains Python-owned.
- The runner change only adds structured state packets such as stage, current listing, drafts saved, published, waiting, and current action.
- Account and job models never expose password or cookie roles to QML.

## UI

- Migrated pages: Dashboard, Accounts, Listing Automation, Job History, Settings, How to Use, Support, and About.
- Added responsive compact/expanded sidebar, plain-language top status, real metric cards, one-account-at-a-time automation progress, beginner workflow copy, grouped settings, storage controls, secret-safe support, and completion/decision dialogs.
- Central QML tokens now control color, spacing, typography sizes, radius, and motion.
- Controls reflow from multi-column to single-column layouts. The sidebar compacts below 1120 px.
- Listing data retains full feature parity through the proven Python `ItemDataDialog` during this staged migration; it is launched from QML and refreshes the QML listing-group model on return.

## Compatibility and Security

- No saved-data or database migration was required.
- Existing JSON, browser profiles, encrypted secrets, settings, listing groups, and job records remain compatible.
- Release inspection found zero plain proprietary `.py` files in the distribution.
- `.env` is absent from the distribution. The existing release script exports only approved public client identifiers.
- Temporary cleanup removes only disposable atomic-write files; cache cleanup preserves cookies, sessions, and saved profiles.

## Verification Results

| Area | Actual result |
|---|---|
| Python compile | Passed |
| Qt QML parse | 0 errors across all QML files |
| App startup / QML shell | Passed off-screen and native Windows load |
| Navigation | All 8 QML pages loaded at 960x640, 1280x800, and 1600x900 |
| DPI | 150% render probe passed at 960x640 |
| Accounts | CRUD/storage regression tests passed; QML model secret-role test passed |
| 1 listing | Deterministic runner harness passed |
| 3 listings | Deterministic runner harness passed |
| 20 listings | Deterministic runner harness passed |
| Multiple accounts | Serialized one-complete-account-at-a-time tests passed |
| Job History | Storage round-trip and QML navigation passed |
| Settings | Persistence/regression and QML navigation passed |
| Support | Safe support URL and QML action tests passed |
| Window resize | 960x640 compact and 1280/1600 expanded probes passed |
| Full regression suite | 169 passed in 14.11 seconds |
| Packaged executable | Built; `--self-test` exited 0; QML included; no `.env`; no plain `.py` |
| Installer compile | Passed; Inno Setup reported successful compile |
| Installer execution | Not completed because the production installer requires Windows elevation while an existing app instance is running. The isolated attempts were stopped without closing the user's running app. |

The 1/3/20 listing results use the repository's deterministic Playwright harness; they prove ordering, guards, and counters without changing Facebook data. No live Facebook publish was performed as part of this UI migration, so selectors and account-specific Facebook behavior still require an authorized manual acceptance run.

## Release Outputs

- Application: `dist\Lashary FBMarketSuite\Lashary FBMarketSuite.exe`
- Installer: `dist\installer\Lashary_FBMarketSuite_v1.0_x64_Setup.exe`
- Installer size: 141.6 MB; SHA-256 `F15327B3630DA033ECEE2986DD79478AE1239D129527C15B7B96F3EBF149084B`
- Installed one-folder payload: 532.3 MB
- Native Windows reference render: `scratch\qml_render\qml_1280x800_windows.png`

## Rollback

Keep the legacy shell and the verified backup until a real-account acceptance pass confirms authentication, manual security challenges, listing-data preparation, 1/3/20 authorized listings, multiple saved accounts, and installer launch on a clean Windows machine.
