# Lashary FBMarketSuite v1.0 — Functional Readiness

Updated after the Windows packaged-build validation.

## Verified in code and local tests

- [x] Firebase email verification uses `accounts:lookup` and reads `users[0].emailVerified`.
- [x] One refresh-token retry is allowed; authentication calls run off the PySide6 UI thread.
- [x] Success, error, and timeout paths release loading controls.
- [x] Verified users get a Spark-mode Firestore profile and route by status, plan, billing, and device authorization.
- [x] No Cloud Functions deployment or runtime call is used in v1.0.
- [x] Sign in, sign up, verification, plans, light mode, and dark mode are styled.
- [x] Ten workspace screens render and switch without the previous hover/repaint bug.
- [x] Isolated Chrome and Edge profiles; optional iXBrowser path support; delayed batch open.
- [x] Item, vehicle, property, Like & Comment, Scrape Data, jobs, settings, and dashboard screens.
- [x] Eight-slide illustrated How to Use guide with English, Hinglish, Urdu, Hindi, and Bangla text.
- [x] Fifteen legacy-compatible automation definitions have installed runner routes.
- [x] Review-first execution, pacing, action limits, evidence screenshots, and destructive-action lock.
- [x] Playwright connected to a real isolated Chrome CDP session in the safe browser smoke test.
- [x] 61 automated tests pass.
- [x] Packaged Windows self-test exits successfully and the GUI stays responsive.

## Requires the operator's real Facebook test data

- [ ] Add at least one Marketplace browser profile and sign in manually once.
- [ ] Add a listing data group (title/product, price, location, and images as needed).
- [ ] Run each workflow in Review First mode and confirm the final Facebook form/result.
- [ ] Current recorded live Facebook validation: 0/15. Runner installation is not the same as live Facebook validation.
- [ ] Set the iXBrowser executable path if iXBrowser is installed.
- [ ] Code-sign the distributed EXE/installer to build Windows SmartScreen publisher reputation.

Automatic final actions should only be enabled after the corresponding Review First workflow passes on the operator's own account.
