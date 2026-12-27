# FBMarketSuite QML Migration Map

Pre-migration backup: `C:\Users\error\Desktop\FBMarketSuite_BACKUP_BEFORE_QML_2026-08-12_001025`

The backup contains 1,057 files and 538,147,512 bytes. Essential source,
configuration, build, and local-configuration hashes were verified. Git is not
available in this checkout, so the external backup is the rollback point.

| Existing component | QML migration target | Strategy |
|---|---|---|
| `AppRouter` authentication and entitlement pages | Existing QWidget router | Preserve until a later authenticated-flow migration; it already uses background workers. |
| `MainShell` | `QmlMainShell` + `qml/Main.qml` | Keep the feature-complete shell as the production default. QML is opt-in with `FBMARKETSUITE_QML_PREVIEW=1` until feature parity is verified. |
| Dashboard widget | `qml/pages/Dashboard.qml` | Render real account and job metrics from `AppBridge`. |
| Account manager | `qml/pages/Accounts.qml` | Use a `QAbstractListModel`; never return passwords or cookies to QML models. |
| Automation workspace | `qml/pages/ListingAutomation.qml` | Use structured bridge properties and a serialized worker queue. |
| Job History widget | `qml/pages/JobHistory.qml` | Use a list model with plain-language result fields and details. |
| Settings widget | `qml/pages/Settings.qml` | Keep `SettingsStorage`; expose only supported settings through slots/properties. |
| Support and guide dialogs | `Support.qml`, `HowToUse.qml`, `About.qml` | Centralize support actions and beginner guidance. |
| QWidget styling/theme manager | `qml/theme` singletons | Central colors, spacing, typography, radius, and motion tokens. |
| Repeated QWidget controls | `qml/components` | Reusable buttons, cards, fields, badges, tabs, progress, toast, and empty states. |
| QMessageBox decisions | QML decision dialogs | Worker callbacks wait on events while QML remains responsive. |
| Text-based progress parsing | `AutomationRequest.state_callback` | Runner emits structured draft/publish state; QML never infers counters from log text. |
| `FunctionWorker` / `QThreadPool` | Preserved | Browser automation remains outside the GUI thread. |
| Marketplace runner and draft queue | Preserved | Required create-all-drafts then newest-N publish workflow remains Python-only. |
| Accounts, workspace, jobs, settings JSON | Preserved | No schema reset; existing user data remains compatible. |
| Browser profiles, cookie injection, credentials | Preserved | Secrets stay in Python/storage and are never included in account model roles. |
| Voice alerts and storage cleanup | Preserved services | Bridge invokes existing local services. |

The old UI must not be removed until packaged QML feature parity and regression
verification are complete.
