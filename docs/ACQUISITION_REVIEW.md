# OmniSeller acquisition review

## Verification

| Check | Before | After |
| --- | --- | --- |
| Python regression suite | 562 passed | 567 passed |
| Flutter static analysis | Clean | Clean |
| Flutter widget tests | 72 passed | 72 passed |
| Loopback API inventory | 169 existing `/v1/` method and path pairs | All 169 retained. Video status and listing-draft attachment added. |
| Windows release build | | Flutter executable and frozen Python sidecar built. The frozen sidecar passed startup, authenticated health, signed-out session, bundled FFmpeg discovery, and shutdown. |
| Windows installer | | Inno Setup 7 compiled an unsigned installer from an isolated build staging directory. Clean-machine installation remains unverified. |
| Python wheel | | Built `lashary_fbmarketsuite-2.0.0-py3-none-any.whl`. |
| Native video | | Encoded a 1080 × 1920 MP4 with two source images, orbital transition, camera motion, captions, title, lower third, badge, and AAC sound effects. |
| Firebase | | Firestore rules loaded in the demo emulator. Both callable exports loaded locally. The Functions dependency audit reported zero known advisories at the time of the check. |
| GitHub CI | | The workflow and locked Flutter dependency setup were checked locally. A GitHub-hosted run is pending. |

The test suite isolates desktop data in a temporary directory so its Firebase sessions, profiles, and SQLite files cannot use an installed copy's data.

## Security review

| # | Area | Evidence and scope |
| --- | --- | --- |
| 1 | HTTP/2 Rapid Reset | Desktop listeners accept HTTP/1.0 and HTTP/1.1 on loopback and bound concurrent connections. Managed hosting edge protections require deployment-side verification. |
| 2 | Forwarded IP spoofing | Desktop limits are per sidecar and ignore forwarded IP headers. Regression checks cover the limit with a forwarded header present. |
| 3 | Username and input lengths | Sign-in and sign-up bound account credentials and display names. Firebase callable input checks reject invalid or oversized values before and after normalization. |
| 4 | SAML, JWT, and OAuth signatures | Firebase validates the browser's ID token with account lookup before the desktop stores it. Source review found no SAML endpoint. |
| 5 | Email and OAuth spoofing | Google sign-in requires an authoritative verified email and matching Firebase UID. Admin email authorization requires verification. Tests cover rejected account lookups, mismatched users, and a non-boolean verification value. |
| 6 | GraphQL alias batching | Source and route review found no first-party GraphQL endpoint in the sidecar, product site, admin portal, or callable exports. |
| 7 | 2FA and OTP replay | The Google browser callback uses a single-use, expiring nonce. Tests verify expiration and replay rejection. Firebase owns the email verification code flow. Marketplace and SMS provider OTPs are external integrations. |
| 8 | ReDoS | The listener bounds request targets, query fields, and bodies. Callable input is bounded before format validation. An exhaustive regex fuzzing campaign is pending. |
| 9 | JWT algorithm confusion | The desktop delegates token verification to Firebase. The local expiry read only schedules token refresh. No first-party server grants access based on a decoded JWT payload. |
| 10 | HTTP request smuggling | Loopback rejects duplicate length fields, transfer encodings, folded headers, unsupported protocol versions, and non-loopback hosts. Requests use one connection per response. Negative framing tests passed. |
| 11 | Cache poisoning | Loopback replies and admin portal routes set `Cache-Control: no-store`. The desktop ignores forwarded headers. Deployed edge cache policy remains unverified. |
| 12 | Weak random generation | Desktop tokens and callback state use cryptographic random generators. The product site's particle random values use Web Crypto. |
| 13 | Timing side channels | Bearer and callback state comparisons use `secrets.compare_digest`. |
| 14 | Padding oracles and credential storage | Windows DPAPI protects both Firebase tokens on new writes. A failed DPAPI ciphertext unwrap returns an empty value. Legacy session files remain readable. |
| 15 | Prototype pollution | Callable inputs use explicit own-property checks and a null-prototype result. The portal keeps explicit field mappings from Firestore. |
| 16 | Template injection | The OAuth page encodes Firebase configuration as JavaScript data and escapes HTML tag delimiters. The admin portal escapes the avatar initial, restricts broadcast links to HTTPS, and adds a Content Security Policy. |
| 17 | XXE | No first-party XML upload or XML parser endpoint was found in the reviewed request handlers. |
| 18 | WebSocket and SSE hijacking | SSE requires the per-sidecar bearer and rejects foreign browser origins. Four concurrent streams are allowed. Source review found no first-party WebSocket server. |
| 19 | Unicode spoofing | Google account matching uses NFKC and case-fold normalization. Callable identity fields are normalized and bounded. Normalization covers equivalent forms. Confusable characters across alphabets remain a separate question. |
| 20 | Rate limiting and replay | Desktop auth attempts, connections, and streams are bounded. OAuth callback state expires and is consumed once. Device registration remains transactional and coalesces repeated timestamp updates. Production edge limits require separate verification. |

## Release checks still open

- Run a clean Windows install and test live Firebase Google sign-in, admin sign-in, subscription expiry, device approval, and hosted browser security headers using a test tenant.
- Validate HTTP/2 and edge rate limits on the target hosting account.
- Review distribution obligations for the FFmpeg binary in the Windows bundle. The installed `imageio-ffmpeg` binary reports `--enable-gpl`. The [FFmpeg licensing checklist](https://ffmpeg.org/legal.html) documents the upstream requirements.
- Review the separate tracked third-party reference executable and historical scratch assets before transferring the repository. The workspace policy blocked removal of the reference executable. The scratch cleanup applies to the working tree, while earlier commits retain their contents.
- Validate live speech delivery, external image providers, and rendering across representative production workloads. The verified 1080 × 1920 export used an offline narration fixture.

## File inventory

The upgrade removes 241 generated local cache and emulator log files and 429 tracked files from `scratch/`, including extracted binaries, render probes, screenshots, generated assets, and development scripts. Git can list individual paths with `git diff --name-status --diff-filter=D -- scratch/`. Existing Qt and QML sources remain in the checkout because the regression suite imports and renders them. PySide6 is an optional test dependency and the frozen sidecar excludes Qt.

The following files were added or changed. Entries are relative to the repository root.

```text
.env.example
.github/workflows/ci.yml
.gitignore
docs/ACQUISITION_REVIEW.md
firestore.rules
flutter_frontend/lib/app/app_controller.dart
flutter_frontend/lib/app/app_shell.dart
flutter_frontend/lib/app/lashary_app.dart
flutter_frontend/lib/app/page_router.dart
flutter_frontend/lib/app/sidebar_nav.dart
flutter_frontend/lib/app/top_bar.dart
flutter_frontend/lib/constants/creative_styles.dart
flutter_frontend/lib/pages/account_card.dart
flutter_frontend/lib/pages/account_editor.dart
flutter_frontend/lib/pages/accounts_page.dart
flutter_frontend/lib/pages/ai_video_studio_page.dart
flutter_frontend/lib/pages/dashboard_activity.dart
flutter_frontend/lib/pages/dashboard_copilot.dart
flutter_frontend/lib/pages/dashboard_metrics.dart
flutter_frontend/lib/pages/dashboard_page.dart
flutter_frontend/lib/pages/group_suite_page.dart
flutter_frontend/lib/pages/pay_per_call_page.dart
flutter_frontend/lib/pages/settings_page.dart
flutter_frontend/lib/pages/settings_sections.dart
flutter_frontend/lib/services/backend_service.dart
flutter_frontend/lib/theme/theme_tokens.dart
flutter_frontend/lib/widgets/item_data_dialog.dart
flutter_frontend/pubspec.yaml
flutter_frontend/test/ai_video_studio_page_test.dart
flutter_frontend/test/widget_test.dart
functions/index.js
functions/package-lock.json
functions/package.json
Lashary_FlutterBackend.spec
packaging/build_release.ps1
pyproject.toml
README.md
requirements.txt
src/fbmarketsuite/auth/auth_service.py
src/fbmarketsuite/auth/google_auth.py
src/fbmarketsuite/firebase/firebase_auth_rest.py
src/fbmarketsuite/firebase/firebase_config.py
src/fbmarketsuite/firebase/token_manager.py
src/fbmarketsuite/ipc/api/__init__.py
src/fbmarketsuite/ipc/api/accounts.py
src/fbmarketsuite/ipc/api/campaigns.py
src/fbmarketsuite/ipc/api/common.py
src/fbmarketsuite/ipc/api/messaging.py
src/fbmarketsuite/ipc/api/overview.py
src/fbmarketsuite/ipc/api/session.py
src/fbmarketsuite/ipc/api/system.py
src/fbmarketsuite/ipc/api/workspace.py
src/fbmarketsuite/ipc/automation_controller.py
src/fbmarketsuite/ipc/flutter_api.py
src/fbmarketsuite/ipc/flutter_host.py
src/fbmarketsuite/ipc/loopback_http.py
src/fbmarketsuite/ipc/routes/__init__.py
src/fbmarketsuite/ipc/routes/automation.py
src/fbmarketsuite/ipc/routes/commercial.py
src/fbmarketsuite/ipc/routes/creative.py
src/fbmarketsuite/ipc/routes/system.py
src/fbmarketsuite/ipc/routes/workspace.py
src/fbmarketsuite/services/ai_service.py
src/fbmarketsuite/services/ai_video_studio.py
src/fbmarketsuite/services/creative_styles.py
src/fbmarketsuite/services/video_compositor.py
src/fbmarketsuite/storage/local_storage.py
tests/conftest.py
tests/test_loopback_security.py
tests/test_video_compositor.py
web/admin_portal/_headers
web/admin_portal/js/app.js
web/admin_portal/js/broadcasts.js
web/admin_portal/js/firebase-config.js
web/product_site/js/main.js
```
