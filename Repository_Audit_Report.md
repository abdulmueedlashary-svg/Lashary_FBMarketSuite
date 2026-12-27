# OmniSeller repository acquisition audit

| Review item | Evidence |
| --- | --- |
| Review date | 26 November 2026, Asia/Karachi |
| Product | OmniSeller, repository directory `Lashary_FBMarketSuite` |
| Committed baseline | `master` at `29360e3f7b4d701b49d15bd7c2b6c4781dd2416e` |
| Delivery candidate | Local working tree with an uncommitted 2.0.0 upgrade |
| Audit method | Read-only repository and Git inspection, public and connected GitHub metadata searches, and readback of existing test and build records |

## Executive summary

OmniSeller is a Windows desktop application for managing Facebook Marketplace profiles, listings, drafts, campaigns, schedules, and automation jobs. The checkout contains a Flutter desktop client, a Python sidecar, local SQLite storage, a Firebase-backed admin portal, and Windows installer tooling. Seller-facing workflows have identifiable UI, IPC, storage, and automation implementations. Local source and existing build evidence support offering a buyer a technical demonstration and a controlled source review.

The delivery candidate contains **94,238 eligible product and packaging lines across 200 files**, plus **16,087 regression test lines across 102 files**. These counts exclude identifiable vendor files, generated runner scaffolding, docs and data, legacy Qt code, and scratch work from the product figure. The count measures project-specific implementation present in the checkout. Independent originality and transfer rights are unverified.

The local history contains **19 commits**. Its root is dated **22 August 2026** in Pakistan time. GitHub hosting, GitHub repository age, and current or past visibility could not be verified. Two ordinary Git blobs exceed GitHub's 100 MiB limit. They are a material transfer issue for a new GitHub upload of the complete history. [GitHub large-file limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)

**Recommendation.** Proceed to buyer review as a Windows desktop product with a locally built delivery candidate and a substantial implementation. Make closing conditional on a transferrable source snapshot, rights clearance, and a live acceptance run for the workflows and services included in the sale.

## 1. Scope and line counts

The committed snapshot is the content of `HEAD`. The delivery candidate combines tracked paths still present on disk with unignored untracked files, measured before this report was created. The candidate adds **37 untracked paths** and removes **429 tracked scratch paths** relative to `HEAD`. A content diff identified **39 modified tracked files**. Git status marked one additional tracked path whose content diff was empty after Git normalization.

| Metric | First local commit | Committed HEAD | Delivery candidate |
| --- | ---: | ---: | ---: |
| Total files in scope | 799 | 1,152 | 760 |
| Recognized text files | 379 | 649 | 634 |
| Raw text lines, including documentation and data | 56,413 | 163,796 | 160,830 |
| Files with a recognized source type | 258 | 494 | 507 |
| Raw source LOC | 50,510 | 145,244 | 143,364 |
| Eligible product and packaging files | 84 | 169 | 200 |
| Eligible product and packaging LOC | 25,847 | 93,886 | 94,238 |
| Eligible product and packaging nonblank lines | 24,081 | 84,256 | 86,219 |
| Regression test source files | 42 | 100 | 102 |
| Regression test LOC, counted separately | 6,924 | 15,840 | 16,087 |
| Other excluded source LOC | 17,739 | 35,518 | 33,039 |
| Total source LOC outside the product figure, including tests | 24,663 | 51,358 | 49,126 |
| Independently verified original LOC | Unverifiable | Unverifiable | Unverifiable |

**Counting rules.** LOC means physical lines. Raw source counts include blanks and comments. Nonblank counts still include comments and string literals. The inventory uses recognized source extensions and named source files such as CMake manifests. The raw text total also includes recognized documentation, lockfiles, configuration and data. Build directories, downloaded packages, local browser profiles and ignored credentials are outside the audit inventory. A source file and its committed predecessor each appear once in their respective snapshots.

**Eligibility rules.** Eligible product scope covers project-specific Flutter under `flutter_frontend/lib/`, Python sidecar, storage and automation code under `src/fbmarketsuite/`, current packaging scripts and spec, Firestore Rules, the two current web surfaces and the custom browser-extension source. Whole-file exclusions include localization and copy resources, conspicuous vendor files, generated and template Windows scaffolding, the older Qt/QML UI and bridge, alternate Blogger themes, archived sidecar specs, scratch work, and one-off tooling. Bundled datasets and other media remain outside the product LOC count. Tests are shown separately so a buyer can choose whether to count them. This is a conservative path- and content-based screen. Embedded snippets inside eligible files may still have external provenance.

### Delivery candidate by language

| Language | Raw files | Raw LOC | Eligible product files | Eligible product LOC | Test LOC | Other excluded LOC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Dart | 87 | 51,418 | 72 | 47,650 | 3,732 | 36 |
| Python | 320 | 75,470 | 110 | 38,736 | 12,355 | 24,379 |
| JavaScript | 9 | 2,894 | 8 | 2,882 | 0 | 12 |
| HTML | 4 | 1,820 | 3 | 1,559 | 0 | 261 |
| CSS | 2 | 2,799 | 2 | 2,799 | 0 | 0 |
| Firestore Rules | 1 | 248 | 1 | 248 | 0 | 0 |
| Python packaging | 4 | 286 | 1 | 123 | 0 | 163 |
| PowerShell | 3 | 201 | 2 | 159 | 0 | 42 |
| Inno Setup | 2 | 164 | 1 | 82 | 0 | 82 |
| QML | 56 | 3,827 | 0 | 0 | 0 | 3,827 |
| XML | 3 | 3,113 | 0 | 0 | 0 | 3,113 |
| C/C++ | 10 | 718 | 0 | 0 | 0 | 718 |
| CMake | 4 | 280 | 0 | 0 | 0 | 280 |
| Windows resource | 1 | 121 | 0 | 0 | 0 | 121 |
| Batch | 1 | 5 | 0 | 0 | 0 | 5 |
| Kotlin | 0 | 0 | 0 | 0 | 0 | 0 |
| Java | 0 | 0 | 0 | 0 | 0 | 0 |
| PHP | 0 | 0 | 0 | 0 | 0 | 0 |
| TypeScript | 0 | 0 | 0 | 0 | 0 | 0 |
| **Total** | **507** | **143,364** | **200** | **94,238** | **16,087** | **33,039** |

The reviewed Windows implementation has Dart, Python, JavaScript, web markup and styles, and native Windows scaffolding. The in-scope snapshots contain zero Kotlin, Java, PHP, or TypeScript source files. Combining the eligible product and separate regression test categories produces **110,325 physical lines across 302 files**.

### Other excluded source

| Exclusion | Files | LOC |
| --- | ---: | ---: |
| Legacy Python/Qt and packaging | 104 | 18,222 |
| Utility, generation and diagnostic tooling | 79 | 10,234 |
| Alternate web template and legacy portal | 4 | 3,374 |
| Flutter runner and generated scaffolding | 15 | 1,119 |
| Config, docs and data | 1 | 42 |
| Localization and text resources | 1 | 36 |
| Vendor and minified | 1 | 12 |
| **Total** | **205** | **33,039** |

The current working-tree number includes the refactor across additional files. Product LOC grew only **352 physical lines** versus `HEAD`. The added module count primarily reflects a structural change, which is a more useful maintenance signal than a claim of large code volume growth.

## 2. Product architecture and implemented features

| Layer | Implementation in the delivery candidate | Evidence |
| --- | --- | --- |
| Windows desktop | Flutter and Dart UI for account management, listings, inventory, automation controls, settings and creative tools | `flutter_frontend/pubspec.yaml`, `flutter_frontend/lib/app/page_router.dart` |
| Local backend | Python 3.12 or newer SDK floor, loopback HTTP and SSE, domain route registries, and background automation | `pyproject.toml`, `src/fbmarketsuite/ipc/flutter_host.py`, `src/fbmarketsuite/ipc/routes/` |
| Persistence | SQLite in WAL mode for core workspace data, separate JSON stores, and Windows DPAPI for sensitive credential fields | `src/fbmarketsuite/storage/database.py`, `src/fbmarketsuite/storage/local_storage.py`, `src/fbmarketsuite/firebase/token_manager.py` |
| Browser automation | Playwright and browser session integration for Marketplace workflows | `src/fbmarketsuite/automation/runner.py`, `src/fbmarketsuite/services/browser_profiles.py` |
| Hosted components | Firebase Authentication and Firestore, Node 22 Firebase callable code, static admin and product sites | `functions/package.json`, `functions/index.js`, `firestore.rules`, `web/admin_portal/`, `web/product_site/` |
| Packaging | Flutter Windows runner, PyInstaller frozen backend and Inno Setup installer | `packaging/build_release.ps1`, `Lashary_FlutterBackend.spec`, `packaging/OmniSeller_x64.iss` |

A static count found **171 `/v1/` method-and-path pairs** in the delivery candidate, including the SSE route. The recorded upgrade comparison preserves **169** pre-existing pairs and adds video status and listing-draft attachment.

| Capability | What the audited source supports | Verification boundary |
| --- | --- | --- |
| Accounts, listings and inventory | Saved profiles and groups, listing workspace, CSV/catalog import, draft storage, and item, vehicle and property views | Source paths extend from `flutter_frontend/lib/pages/accounts_page.dart`, `flutter_frontend/lib/pages/item_listings_page.dart` and `flutter_frontend/lib/pages/specialized_listings_page.dart` to `src/fbmarketsuite/ipc/routes/workspace.py` and database tables. Live Marketplace operations require a permitted test account. |
| Campaigns and automation | Campaign setup, schedules, dry run, validation, job controls and event updates | `src/fbmarketsuite/ipc/api/campaigns.py`, `src/fbmarketsuite/ipc/automation_controller.py`, `src/fbmarketsuite/services/scheduler_service.py`. Long-run reliability and current Marketplace compatibility remain live acceptance checks. |
| Authentication, licensing and admin | Email and Google flows, device and seat checks, customer status, broadcasts and telemetry administration | `src/fbmarketsuite/auth/`, `src/fbmarketsuite/licensing/`, `functions/index.js`, `firestore.rules` and `web/admin_portal/js/`. Live activation, revocation, admin access and tenant ownership were outside this audit. |
| Image and video tools | Image provider integration plus local graphics fallback. Video editor with style presets, local FFmpeg rendering, optional narration, titles, captions, transitions, badges, mixed effects and local listing-draft attachment | `src/fbmarketsuite/services/ai_service.py`, `src/fbmarketsuite/services/creative_styles.py`, `src/fbmarketsuite/services/ai_video_studio.py`, `src/fbmarketsuite/services/video_compositor.py` and `flutter_frontend/lib/pages/ai_video_studio_page.dart`. Prior evidence shows an offline-narration render. It gives no assurance about live speech or direct publishing. |
| Messaging and commercial tools | Auto-reply, lead records, group-related workflows, call records, and notification and SMS provider adapters | `src/fbmarketsuite/ipc/routes/automation.py` and `src/fbmarketsuite/ipc/routes/commercial.py`, `src/fbmarketsuite/ipc/api/messaging.py`. Several controls depend on outside providers or use simulation and fallback paths. |

### Claims to qualify in the buyer demonstration

- **Group publishing.** The Group Suite's publish-labeled Flutter flow calls the IPC handler that records a post in local storage. A separate browser posting method exists. The reviewed UI-to-handler path confirms that the application records the post. Successful publication through that control is unverified. Empty group data can also be populated with seeded records. Evidence in `flutter_frontend/lib/pages/group_suite_page.dart` and `src/fbmarketsuite/automation/group_poster.py`, with the route in `src/fbmarketsuite/ipc/routes/commercial.py`.
- **Pay-per-call revenue.** The interface explicitly provides a payout simulation. Recording a call and applying a local payout calculation is verifiable in source. A live telephony carrier feed, billing settlement, or revenue requires independent evidence. Evidence in `flutter_frontend/lib/pages/pay_per_call_page.dart` and `src/fbmarketsuite/automation/pay_per_call_runner.py`.
- **Video production.** Local MP4 rendering and draft attachment have code and test evidence. Speech depends on the external provider, and fallback captions can render without audio narration. Treat third-party image provider availability, posting to Marketplace, and publishing to Groups as separate acceptance checks. Evidence in `src/fbmarketsuite/services/ai_video_studio.py`, `src/fbmarketsuite/services/video_compositor.py` and `tests/test_video_compositor.py`.
- **Platform-dependent results.** Browser selectors, automation behavior and restrictions depend on Meta's current website and account policy. A locally visible control does not substantiate a promise of platform acceptance, delivery volume, or resistance to account restrictions.

## 3. Git history and GitHub verification

### Local history

| Role | Recorded Git author | Author and committer date | Full object ID | Verified GitHub identity |
| --- | --- | --- | --- | --- |
| First reachable commit | LasharyDev | 22 Aug 2026, 00:38:36 PKT (21 Aug 2026, 19:38:36 UTC) | `1ee7d8e2fbd345ca2e58912bd05218d4de8f94bf` | Username, numeric ID, profile URL and hosted commit URL unverified |
| Latest reachable commit and current HEAD | Abdul Mueed Lashary | 31 Oct 2026, 22:13:12 PKT (31 Oct 2026, 17:13:12 UTC) | `29360e3f7b4d701b49d15bd7c2b6c4781dd2416e` | Username, numeric ID, profile URL and hosted commit URL unverified |

- **19 reachable commits**, one root and one local branch. Local commit records attribute 18 commits to Abdul Mueed Lashary and one to LasharyDev. These are two author labels. Neither identity was mapped to a verified GitHub account.
- The first-to-latest commit dates span **70 days, 21 hours, 34 minutes**. The root is an existing baseline with 799 files and substantial source. The root date establishes the earliest date recorded in this Git graph. The source development start date is unknown.
- Git reported a complete, non-shallow checkout. `git fsck --strict --no-reflogs --no-dangling` returned successfully. No reachable commit carries a Git-verifiable signature. The local annotated `v2.0.0` tag points at `0fe6ec57fb3c6706443279a51f8a8a9dc0110d23`, was recorded on 28 October 2026, and contains no signature marker. It predates HEAD and the uncommitted delivery candidate.
- Git object integrity verifies how the local history is linked. Author names and dates are metadata supplied when commits are created. They cannot establish authorship, sole ownership, upload date, or legal transfer rights on their own. [GitHub commit metadata and signature verification](https://docs.github.com/en/rest/commits/commits)

### GitHub status as of 26 November 2026

| Question | Result | Supporting evidence |
| --- | --- | --- |
| Is an upload verified? | **Unverified** | No configured Git remote or remote-tracking ref in the checkout. The connected GitHub installation found no matching repository under the two product names. Public GitHub repository searches for the project name and variants returned no matching listing. Public commit searches for both full object IDs returned zero results. |
| What is the GitHub repository creation date? | **Unknown** | No matched hosted repository record. An authorized repository lookup could establish the provider's creation date and repository ID. [GitHub repository metadata](https://docs.github.com/en/rest/repos/repos#get-a-repository) |
| Is it currently public or private? | **Unknown** | No identified hosted repository. Public search silence is compatible with a private, unindexed, renamed, deleted, or unpublished repository. |
| Was it previously public, or when did it become private? | **Unknown** | No hosted repository ID, authenticated visibility-change record, or public archive tied to this Git graph was located. If available, an owner-supplied `repo.access` event naming the repository and showing previous visibility, new visibility, and timestamp can establish the date. [GitHub security log events](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/security-log-events) |

A seller can substantiate a hosted-history claim with the exact owner and repository URL, an authorized metadata read, and hosted matches for both commit hashes. Commit objects on a future upload can retain their recorded dates. GitHub creation age remains a separate fact.

## 4. Originality, ownership and license review

| Finding | Supporting evidence | Buyer implication |
| --- | --- | --- |
| Project-specific implementation is substantial | Product logic is distributed across Dart workspace flows, Python browser orchestration, SQLite storage, IPC and licensing. A normalized full-file duplication check found no exact duplicate groups among eligible product files. | Strong evidence of a functioning codebase and meaningful integration work. Full-file uniqueness alone cannot establish original authorship or clean-room development. |
| Flutter scaffold is identifiable | `flutter_frontend/windows/runner/utils.cpp`, `utils.h` and `flutter_window.cpp` matched the installed Flutter template exactly. `win32_window.cpp` was 98% similar by physical-line sequence. Generated plugin registration files identify themselves as generated. | The entire Windows scaffold is excluded from eligible product LOC. Preserve its upstream licensing notices if distributed. |
| Vendor and theme content are identifiable | `web/admin_portal/js/lucide.min.js`, Tabler icon sets, Fluent Emoji assets, Blogger theme XML and the alternate `admin_panel.html` are outside the eligible product count. Tabler and Fluent Emoji license text is present under `src/fbmarketsuite/assets/`. | Inventory and pass through required notices. Verify provenance for fonts, images, marketing assets and datasets separately before transfer. |
| Generation and AI-assistance evidence varies | `tools/` includes page-generation and patch scripts. A static check found no exact complete current Flutter source file duplicated by a large tooling string literal. The uncommitted working tree includes an AI-assisted maintenance pass. Syntax, style and service references alone cannot attribute individual lines or older commits to a model or to a person. | Distinguish maintained project code from identifiable generated artifacts and third-party material. Obtain dated development and assignment records for stronger attribution. |
| Seller rights require evidence | `pyproject.toml` describes the product as proprietary and lists Abdul Mueed Lashary and Aswad Ammar Lashary. The reachability audit provides author labels, without a signed assignment, contributor agreement or asset transfer schedule. | The seller should identify the entity or individuals conveying rights, secure any necessary assignments, and itemize source, branding, assets, contracts and cloud services included in the sale. |
| Third-party binary and historic installer | `Reference compititor softwares/FBVerse Bot v3.7.exe` is a 122,295,636-byte ordinary Git blob and remains tracked. `scratch/phase3_upgrade/previous_phase_test_installer.exe` is a 148,748,367-byte ordinary blob in reachable history even though the candidate removes the path locally. | Both exceed GitHub's regular Git limit for a new upload. Third-party rights and contents are unverified. Obtain approval for a clean source-transfer approach and keep the source-only history evidence separate if full-history remediation changes hashes. [GitHub large-file limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) |
| FFmpeg release obligations | `Lashary_FlutterBackend.spec` bundles `imageio-ffmpeg` assets. The existing acquisition record reports that the selected FFmpeg binary includes GPL components. | Before distributing the installer, identify the exact FFmpeg build and document the corresponding license, notices, source availability, and packaging obligations. The impact on the surrounding proprietary distribution depends on how it is packaged and integrated. [FFmpeg license and compliance guidance](https://ffmpeg.org/legal.html) |

## 5. Security, quality and build readiness

### Security and operational risk

| Priority | Finding | Evidence and reasonable acceptance condition |
| --- | --- | --- |
| High | Local backup path inputs lack explicit directory confinement | The create and restore route handlers pass caller-provided labels or identifiers into code that constructs filesystem paths without an explicit containment check. Scope is the authenticated local interface. Reachability and impact were assessed statically. Require bounded identifiers, directory containment and negative tests before treating the endpoint as hardened. `src/fbmarketsuite/ipc/routes/system.py` and `src/fbmarketsuite/storage/local_storage.py`. |
| High | Offline licensing depends on cached profile data | Firebase tokens are protected on new Windows writes. Cached profile and entitlement fields use a separate local JSON file, and asynchronous refresh can leave a cached profile in use. Verify bounded offline grace, server-side revocation, device reassignment and local cache integrity in acceptance. `src/fbmarketsuite/firebase/token_manager.py` and `src/fbmarketsuite/ipc/api/session.py`. |
| High | External account, data and platform-policy exposure | Account/session handling, an optional browser extension, customer messages, telemetry, and live browser workflows create privacy and third-party account risks. Verify operator authorization, consent, retention, account handover, and provider terms for the workflows actually being sold. `src/fbmarketsuite/assets/extensions/lashary_cookie_grabber/`, `src/fbmarketsuite/services/browser_profiles.py` and `src/fbmarketsuite/automation/runner.py`. |
| Medium | Auth and entitlement checks differ by operation | The sidecar enforces a per-process bearer. For feature licensing it uses an explicit route allowlist and some automation checks in the controller. Verify a complete entitlement matrix for all paid workflows, particularly newer commercial and creative routes. `src/fbmarketsuite/ipc/flutter_host.py` and `src/fbmarketsuite/ipc/automation_controller.py`. |
| Medium | Crash-report writes can reach Firestore without a signed-in desktop session | The checked-out rule validates a crash report's shape. The create rule lacks an authentication requirement, which creates a possible telemetry pollution or cost exposure if the rule is deployed. Confirm cloud quotas, abuse controls and alerting. `firestore.rules`. |
| Medium | Deployment identity and secret handling require operational evidence | `.env` is ignored and its contents were not inspected. Provider project identifiers and deployment cache metadata are present in the tree. Confirm least-privilege ownership transfer, key rotation where applicable, and a repository-history secret scan before inviting a buyer. `.gitignore`, `.firebaserc`, `web/product_site/.wrangler/cache/` and `web/admin_portal/js/firebase-config.js`. |

The working tree contains several positive controls visible in source. The sidecar binds to loopback, requires a bearer, bounds request framing and connections, rejects foreign browser origins on local requests, and marks responses non-cacheable. The OAuth bridge uses an expiring single-use state. Firebase account lookup checks verified identity before storing a Google session. Release packaging excludes Qt from the sidecar and copies an allowlist of Firebase public client fields. These are static observations. Production Firestore rules, CDN cache and HTTP/2 controls, provider settings, and end-to-end behavior remain unverified in this read-only audit. Evidence in `src/fbmarketsuite/ipc/loopback_http.py`, `src/fbmarketsuite/auth/google_auth.py`, `src/fbmarketsuite/auth/auth_service.py`, `web/admin_portal/_headers` and `packaging/build_release.ps1`.

### Maintainability

- The candidate separates Flutter controller, shell, sidebar, top bar and page routing. Python IPC now separates transport, domain services and route handlers. This makes the product easier to inspect and maintain. `flutter_frontend/lib/app/` and `src/fbmarketsuite/ipc/`.
- Large modules remain. `src/fbmarketsuite/automation/runner.py` is **8,494 lines** and `flutter_frontend/lib/widgets/item_data_dialog.dart` is **4,959 lines**. Browser selectors and integrations still create a substantial ongoing regression burden.
- The project retains a second, older Qt/QML surface for regression coverage. A buyer should decide whether to maintain that surface and which legacy publishing and packaging workflows are part of the acquisition.
- The Python dependencies use minimum versions. Flutter has a committed lockfile in the baseline and the current Functions candidate has a lockfile. A reproducible buyer build should document the precise Python dependency set along with Flutter, Node and installer versions.

### Build and test evidence

| Item | Existing evidence checked | Remaining verification |
| --- | --- | --- |
| Python | Existing full-suite output ends in **567 passed**. Existing wheel `lashary_fbmarketsuite-2.0.0-py3-none-any.whl` is present. | Re-run from the final identified delivery commit and a clean build environment. |
| Flutter | Existing test output ends in **72 passed**. Previous acquisition review records clean Flutter static analysis and a Windows release build. | Reproduce from the delivery commit. Widget and fixture-backed IPC tests cover narrower paths than a real account playthrough. |
| Frozen sidecar | Local compiled artifact `build/verify-release/dist/Lashary.Backend.exe` is present. Previous review records loopback startup, authenticated health, FFmpeg discovery, and shutdown smoke checks. | Run from the final installed application on a clean test machine with test Firebase configuration. |
| Windows installer | Inno Setup build log and file are present. Installer is **unsigned**, 198,977,885 bytes. SHA-256 `4138e583f2681698b61f419eb07d76f9663d09b0db4bbd27a7615c75326e8b33`. | Rebuild, review redistributable contents, sign where appropriate, and verify install, update and uninstall. |
| Firebase and dependencies | Previous review records a Firestore demo emulator boot and local callable exports. The recorded Functions dependency audit reported zero known advisories at that time. | Verify real deployment ownership, rule behavior, account lifecycle, and a fresh advisory scan. |
| GitHub Actions | The candidate has `.github/workflows/ci.yml` for pytest, Flutter analysis and Flutter tests. The workflow is absent from the committed baseline. | A GitHub-hosted successful CI run on the exact delivery commit is unverified. |

Existing verification is documented in [the prior acquisition review](docs/ACQUISITION_REVIEW.md). The audit read those records and inspected artifacts as data. It did not start an application, run its tests, execute application source, perform a penetration test, commit changes, or push a repository.

The committed HEAD has Python metadata `1.0.0` and Flutter metadata `1.5.0+3`. The working tree aligns these to the `2.0.0` release family. The installer, new module layout, updated dependencies, and workflow evidence should therefore be tied to the final **delivery commit** rather than represented as properties of the old tag.

## 6. Recommendation and deal evidence

1. **Use the core workflows to demonstrate value.** Show saved profiles, listing inventory, a campaign dry run, job state, and an FFmpeg export. Demonstrate live publishing, device approval and commercial features only within the agreed test scope and using sanctioned accounts.
2. **Define what transfers.** Identify the source snapshot, installer/build instructions, trademarks and assets, product and admin sites, Firebase project, cloud functions, service-provider accounts, and any user data. Separate seller-owned assets from licensed material and credentials.
3. **Clear the source-transfer blockers.** Agree how to handle the oversize historical binaries and the reference executable. Supply a source-only buyer snapshot and its commit or archive digest. Any authorized history cleanup should preserve the original local timeline as separate provenance evidence and disclose which commit IDs changed.
4. **Close the operational gates before final payment.** Demonstrate a clean Windows install, CI on the delivery commit, live admin and device workflows, and evidence for release-binary licensing and platform permissions. A signed rights schedule and clear cloud-account handoff materially improve the strength of the sale.

**Bottom line.** The strongest acquisition evidence is the shipped-workflow implementation, closely scoped line counts, documented local Git history, test records and build artifacts. Distinguish those from GitHub hosting age, independently verified originality and live service readiness, which remain unverified.
