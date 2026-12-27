"""Authentication checks, 2FA/SMS checkpoints, restrictions, and safe navigation."""

from __future__ import annotations

from ._shared import (
    LEGAL_SUFFIX,
    STATE_CODES,
    STATE_NAMES,
    Any,
    AutomationDefinition,
    AutomationRequest,
    AutomationResult,
    BrowserProfileService,
    MarketplaceAccount,
    Path,
    ResourceScheduler,
    RunOutcome,
    SaveDraftCapture,
    Sequence,
    SequenceMatcher,
    URLError,
    VoiceAlertService,
    WorkspaceStorage,
    _dp_log,
    _execute_with_self_healing,
    _log,
    _state,
    allocate_descriptions,
    allocate_images,
    allocate_locations,
    allocate_tags,
    datetime,
    extract_proxy_geo_hint,
    get_user_data_dir,
    hashlib,
    json,
    listing_id_from_url,
    logging,
    normalize_us_location,
    os,
    parse_location_entries,
    parse_qs,
    random,
    re,
    redact_sensitive_text,
    scan_image_folder,
    smart_location_queries,
    state_token,
    time,
    timezone,
    typing,
    unquote,
    urlencode,
    urljoin,
    urlopen,
    urlparse,
    urlunparse,
    uuid4,
)


class AuthCheckpointsMixin:
    @classmethod
    def _preflight(cls, request: AutomationRequest) -> AutomationResult | None:
        if request.definition.workflow not in {"create_listing", "create_draft", "multiply_listings"}:
            return None
        payloads = cls._payloads(request.data_group)
        if not payloads:
            return AutomationResult(
                False,
                "data_required",
                f"Data group '{request.data_group_name}' has no titles. Open Data workspace, save the group, then retry.",
            )
        first = payloads[0]
        kind = str(first.get("_listing_kind", "item")).casefold()
        missing = []
        required = {
            "vehicle": (
                ("price", "price"), ("vehicle_type", "vehicle type"), ("year", "year"),
                ("make", "make"), ("model", "model"),
            ),
            "property": (
                ("price", "price"), ("home_type", "home type"), ("bedrooms", "bedrooms"),
                ("bathrooms", "bathrooms"), ("address", "property address"),
            ),
        }.get(
            kind,
            (("title", "title"), ("price", "minimum or maximum price"), ("category", "category"), ("condition", "condition")),
        )
        for key, label in required:
            if not first.get(key):
                missing.append(label)
        if not any(Path(cls._clean_image_path(str(path))).is_file() for path in first.get("images", [])):
            missing.append("at least one existing image")
        if missing:
            return AutomationResult(False, "data_required", "Before starting, add: " + ", ".join(missing) + ".")
        return None

    @classmethod
    def _visible_selector(cls, page, selector: str) -> bool:
        try:
            locator = page.locator(selector)
            count = int(locator.count())
            for index in range(min(count, 4)):
                try:
                    if locator.nth(index).is_visible(timeout=250):
                        return True
                except Exception:
                    continue
        except Exception:
            pass
        return False

    @classmethod
    def _has_visible_login_modal(cls, page) -> bool:
        """Checks if a blocking Facebook login modal or Continue dialog is in the foreground."""
        return bool(
            cls._visible_selector(
                page,
                'div[role="dialog"]:has-text("Log In"), div[role="dialog"]:has-text("Continue as"), div[role="button"]:has-text("Continue as"), button:has-text("Continue as")',
            )
        )

    TWO_FACTOR_FIELD_SELECTORS = (
        'input[name="approvals_code"]',
        'input[id="approvals_code"]',
        'input[name="twofa_code"]',
        'input[aria-label*="two-factor" i][type="text"]',
        'input[aria-label*="login code" i][type="text"]',
        'input[aria-label*="security code" i][type="text"]',
    )

    TWO_FACTOR_SCREEN_TEXT_PATTERN = re.compile(
        r"two[- ]factor|authentication app|code generator|approvals code|security code|login code",
        re.I,
    )

    @classmethod
    def _two_factor_code_field(cls, page):
        """Locate the visible Facebook 2FA code input, if one is showing."""
        for selector in cls.TWO_FACTOR_FIELD_SELECTORS:
            try:
                locator = page.locator(selector)
                count = int(locator.count())
                for index in range(min(count, 3)):
                    candidate = locator.nth(index)
                    if candidate.is_visible(timeout=150):
                        return candidate
            except Exception:
                continue
        # Generic fallback: a text input inside a dialog that reads like 2FA.
        try:
            dialogs = page.locator('div[role="dialog"], form')
            for d_index in range(min(int(dialogs.count()), 4)):
                dialog = dialogs.nth(d_index)
                if not cls.TWO_FACTOR_SCREEN_TEXT_PATTERN.search(str(dialog.inner_text(timeout=300) or "")):
                    continue
                inputs = dialog.locator('input[type="text"]:visible, input:not([type]):visible')
                for i_index in range(min(int(inputs.count()), 3)):
                    candidate = inputs.nth(i_index)
                    if candidate.is_visible(timeout=150):
                        return candidate
        except Exception:
            pass
        return None

    @classmethod
    def _resolve_two_factor_challenge(cls, page, account: MarketplaceAccount | None) -> bool:
        """Generate and submit a live RFC 6238 TOTP code for a 2FA prompt.

        Returns True when the challenge input disappeared after submission,
        which lets the caller keep polling for the authenticated state.
        """
        if account is None:
            return False
        secret = str(getattr(account, "two_factor_secret", "") or "").strip()
        if not secret:
            return False
        try:
            from fbmarketsuite.utils.totp import generate_fresh_code, is_valid_secret
        except Exception:
            return False
        if not is_valid_secret(secret):
            _dp_log("AUTH_2FA", "saved two-factor secret is not valid base32; skipping auto-resolve")
            return False
        field = cls._two_factor_code_field(page)
        if field is None:
            return False
        try:
            code, window_remaining = generate_fresh_code(secret)
            _dp_log("AUTH_2FA", "submitting generated TOTP code", window_seconds=window_remaining)
            field.scroll_into_view_if_needed(timeout=2000)
            field.click(timeout=2000)
            field.fill("")
            field.fill(code)
            submit = cls._button(page, "Continue", "Verify", "Submit")
            if submit and submit.is_enabled():
                submit.click()
            else:
                field.press("Enter")
            try:
                page.wait_for_timeout(3000)
            except Exception:
                time.sleep(3.0)
            resolved = cls._two_factor_code_field(page) is None
            _dp_log("AUTH_2FA", "TOTP submission finished", resolved=resolved)
            return resolved
        except Exception as exc:
            _dp_log("AUTH_2FA", "TOTP submission failed", error=str(exc)[:120])
            return False

    @classmethod
    def _find_phone_input_field(cls, page):
        """Finds any visible phone input field on checkpoint / verification pages."""
        selectors = [
            'input[name="contact_point"]',
            'input[name="phone"]',
            'input[type="tel"]',
            'input[id*="phone" i]',
            'input[placeholder*="phone" i]',
            'input[placeholder*="mobile" i]',
            'input[aria-label*="phone" i]',
        ]
        for sel in selectors:
            try:
                el = page.locator(sel).first
                if el.is_visible(timeout=1000):
                    return el
            except Exception:
                continue
        return None

    @classmethod
    def _find_sms_code_field(cls, page):
        """Finds any visible SMS/OTP code input field on checkpoint pages."""
        selectors = [
            'input[name="code"]',
            'input[name="confirmation_code"]',
            'input[autocomplete="one-time-code"]',
            'input[id*="code" i]',
            'input[placeholder*="code" i]',
            'input[aria-label*="code" i]',
            'input[maxlength="6"]',
            'input[maxlength="8"]',
        ]
        for sel in selectors:
            try:
                el = page.locator(sel).first
                if el.is_visible(timeout=1000):
                    return el
            except Exception:
                continue
        return None

    @classmethod
    def _resolve_phone_verification_checkpoint(cls, page, account: MarketplaceAccount | None) -> bool:
        """Automates phone number ordering via SMSOTPs, injection, OTP polling, and submission."""
        try:
            from fbmarketsuite.services.sms_verification_service import SMSVerificationService
            from fbmarketsuite.storage.settings_storage import SettingsStorage

            if not SettingsStorage.has_sms_api_key():
                return False

            settings = SettingsStorage.load_settings()
            if not settings.get("auto_verify_checkpoint", True):
                return False

            _dp_log("AUTO_VERIFY", "Phone checkpoint detected; triggering SMS auto-resolve", account=account.name if account else "Unknown")
            service = SMSVerificationService.get_instance()
            client = service.get_client()
            country = settings.get("sms_country", "US")
            timeout = int(settings.get("sms_timeout_seconds", 120))

            phone_field = cls._find_phone_input_field(page)
            code_field = cls._find_sms_code_field(page)

            if not phone_field and not code_field:
                try:
                    sms_option = page.locator('text="Text message", text="SMS", text="Send code by text"').first
                    if sms_option.is_visible(timeout=1500):
                        sms_option.click()
                        next_btn = cls._button(page, "Continue", "Next", "Send Code")
                        if next_btn and next_btn.is_enabled():
                            next_btn.click()
                            page.wait_for_timeout(2000)
                            phone_field = cls._find_phone_input_field(page)
                            code_field = cls._find_sms_code_field(page)
                except Exception:
                    pass

            if not phone_field and not code_field:
                return False

            if phone_field:
                ok, order_id, phone, msg = client.order_number(service="fb", country=country)
                if not ok or not order_id or not phone:
                    _dp_log("AUTO_VERIFY", "Failed to order number from SMS provider", error=msg)
                    return False

                _dp_log("AUTO_VERIFY", f"Leased {phone} (Order #{order_id}); filling form")
                try:
                    phone_field.scroll_into_view_if_needed(timeout=2000)
                    phone_field.click(timeout=2000)
                    phone_field.fill("")
                    for char in phone:
                        phone_field.type(char, delay=40)
                    page.wait_for_timeout(500)

                    send_btn = cls._button(page, "Send Code", "Send login code", "Continue", "Next", "Submit")
                    if send_btn and send_btn.is_enabled():
                        send_btn.click()
                    else:
                        phone_field.press("Enter")
                    page.wait_for_timeout(3000)
                except Exception as e:
                    _dp_log("AUTO_VERIFY", f"Error submitting phone: {e}; cancelling for refund")
                    client.cancel_order(order_id)
                    return False

                # Wait for code input field
                start_wait = time.monotonic()
                while time.monotonic() - start_wait < 15:
                    code_field = cls._find_sms_code_field(page)
                    if code_field:
                        break
                    time.sleep(1)

                if not code_field:
                    _dp_log("AUTO_VERIFY", "Code field not found after phone submit; cancelling for refund")
                    client.cancel_order(order_id)
                    return False

                _dp_log("AUTO_VERIFY", f"Polling SMSOTPs for OTP (up to {timeout}s)...")
                start_poll = time.monotonic()
                otp_code = None
                while time.monotonic() - start_poll < timeout:
                    time.sleep(3)
                    has_sms, code, raw = client.check_sms(order_id)
                    if has_sms and code:
                        otp_code = code
                        break

                if not otp_code:
                    _dp_log("AUTO_VERIFY", "Timed out waiting for SMS; cancelling order for refund")
                    client.cancel_order(order_id)
                    return False

                _dp_log("AUTO_VERIFY", f"Received OTP: {otp_code}; submitting")
                try:
                    code_field.scroll_into_view_if_needed(timeout=2000)
                    code_field.click(timeout=2000)
                    code_field.fill("")
                    for digit in otp_code:
                        code_field.type(digit, delay=50)
                    page.wait_for_timeout(500)

                    confirm_btn = cls._button(page, "Continue", "Confirm", "Submit", "Next")
                    if confirm_btn and confirm_btn.is_enabled():
                        confirm_btn.click()
                    else:
                        code_field.press("Enter")
                    page.wait_for_timeout(4000)
                    client.finish_order(order_id)
                    _dp_log("AUTO_VERIFY", "Phone verification submitted successfully!")
                    return True
                except Exception as e:
                    _dp_log("AUTO_VERIFY", f"Error submitting OTP code: {e}")
                    return False

            return False
        except Exception as exc:
            _dp_log("AUTO_VERIFY", f"Auto-verification failed with exception: {exc}")
            return False

    @classmethod
    def _authentication_state(cls, page, timeout_seconds: float = 25.0, account: MarketplaceAccount | None = None) -> str:
        """Wait for a stable Facebook auth state with patient 15-35s resolution and auto-login."""
        deadline = time.monotonic() + max(5.0, float(timeout_seconds))
        consecutive_auth = 0
        tried_continue = False
        tried_credentials = False
        two_factor_attempts = 0
        max_two_factor_attempts = 3
        phone_verify_attempts = 0
        max_phone_verify_attempts = 2
        default_pwd = (account.password if account and account.password else "")

        while time.monotonic() < deadline:
            try:
                url = str(getattr(page, "url", "") or "").casefold()
            except Exception:
                url = ""

            if any(marker in url for marker in ("/checkpoint", "two_step_verification", "/login/identify", "checkpoint/")):
                # A two-step verification screen is machine-resolvable when the
                # account carries a valid TOTP secret; other checkpoints are not.
                if "two_step_verification" in url and two_factor_attempts < max_two_factor_attempts:
                    two_factor_attempts += 1
                    if cls._resolve_two_factor_challenge(page, account):
                        continue

                # Auto-resolve phone / SMS verification checkpoint if SMS API key is configured
                if phone_verify_attempts < max_phone_verify_attempts:
                    phone_verify_attempts += 1
                    if cls._resolve_phone_verification_checkpoint(page, account):
                        continue

                return cls.CHECKPOINT_REQUIRED

            # Some 2FA prompts render as a dialog over an ordinary login URL.
            if two_factor_attempts < max_two_factor_attempts and account is not None and getattr(account, "two_factor_secret", None):
                if cls._two_factor_code_field(page) is not None:
                    two_factor_attempts += 1
                    if cls._resolve_two_factor_challenge(page, account):
                        continue

            try:
                ready = str(page.evaluate("document.readyState")).casefold() in {"interactive", "complete"}
            except Exception:
                ready = False

            # 1. Detect "Continue as [Name]" modal — do NOT click it. It triggers
            # a session re-validation that can log out the persistent profile.
            # Authentication is handled purely through cookies/credentials below.
            if not tried_continue:
                try:
                    continue_btn_present = cls._visible_selector(
                        page,
                        'div[role="button"]:has-text("Continue as"), button:has-text("Continue as"), [aria-label*="Continue as" i]',
                    )
                    if continue_btn_present:
                        # Do NOT click. Wait for a moment and let cookie-based auth take effect.
                        tried_continue = True
                        try:
                            page.wait_for_timeout(1500)
                        except Exception:
                            time.sleep(1.5)
                except Exception:
                    pass

            # 2. Check if already authenticated on shell or marketplace
            authenticated_shell = cls._visible_selector(
                page,
                'a[href*="/me/"], [aria-label="Account" i], [aria-label*="Account controls" i], '
                '[aria-label*="Your profile" i], [aria-label*="Marketplace" i], a[href*="/marketplace/"]',
            )
            on_marketplace = ("/marketplace" in url or "facebook.com/home" in url) and not cls._has_visible_login_modal(page)

            if authenticated_shell or (ready and on_marketplace and not cls._login_required(page)):
                consecutive_auth += 1
                if consecutive_auth >= 2:
                    return cls.AUTHENTICATED

            # 3. If login inputs visible, auto-fill password/username and submit
            pass_field = cls._field(page, "pass", "password")
            if pass_field and default_pwd and not tried_credentials and time.monotonic() > (deadline - timeout_seconds + 2.0):
                email_field = cls._field(page, "email", "phone")
                try:
                    if email_field and account and account.username:
                        cls._fill(page, account.username, "email", "phone")
                    cls._fill(page, default_pwd, "pass", "password")
                    login_btn = cls._button(page, "Log In", "Log in", "Sign In", "Continue")
                    if login_btn and login_btn.is_enabled():
                        login_btn.click()
                    else:
                        pass_field.press("Enter")
                    tried_credentials = True
                    try:
                        page.wait_for_timeout(3500)
                    except Exception:
                        time.sleep(3.5)
                    continue
                except Exception:
                    pass

            wait_ms = 120 if consecutive_auth >= 1 else 500
            try:
                page.wait_for_timeout(wait_ms)
            except Exception:
                time.sleep(wait_ms / 1000.0)

        try:
            url = str(getattr(page, "url", "") or "").casefold()
            if any(marker in url for marker in ("/checkpoint", "two_step_verification", "/login/identify")):
                return cls.CHECKPOINT_REQUIRED
            if cls._visible_selector(page, 'a[href*="/me/"], [aria-label="Account" i], [aria-label*="Your profile" i]') or ("/marketplace" in url and not cls._has_visible_login_modal(page)):
                return cls.AUTHENTICATED
            if cls._login_required(page):
                return cls.LOGIN_REQUIRED
        except Exception:
            pass

        return cls.UNKNOWN_AUTH_STATE

    @classmethod
    def _login_required(cls, page) -> bool:
        """Fast mid-workflow guard; initial authentication uses the stable detector."""
        if cls._has_visible_login_modal(page):
            return True
        return cls._visible_selector(
            page,
            'form[data-testid="royal_login_form"], #login_form, input[name="email"]:visible, input[id="email"]:visible',
        )

    @staticmethod
    def _context_has_facebook_auth(context) -> bool:
        try:
            cookies = context.cookies(["https://www.facebook.com"])
        except TypeError:
            cookies = context.cookies()
        except Exception:
            return False
        now = time.time()
        names = set()
        for cookie in cookies or []:
            domain = str(cookie.get("domain", "")).casefold()
            if "facebook.com" not in domain:
                continue
            expires = cookie.get("expires")
            try:
                if expires not in (None, -1, "") and float(expires) <= now:
                    continue
            except (TypeError, ValueError):
                pass
            names.add(str(cookie.get("name", "")))
        return {"c_user", "xs"}.issubset(names)

    def _authenticated_page(self, context, request: AutomationRequest, target_url: str):
        """Resolve persistent authentication with direct cookie injection and patient retry."""
        page = context.pages[-1] if context.pages else context.new_page()
        page.set_default_timeout(12000)
        account_label = redact_sensitive_text(str(request.account.name or request.account.id or "Saved profile"))
        profile_id = BrowserProfileService.safe_profile_id(request.account)
        saved_cookies, cookie_meta = BrowserProfileService.restorable_cookies(request.account.cookies_json)

        self._report_status(request, "Restoring Facebook session cookies...")
        self._report_state(request, stage="Checking session", accountState="Checking session")

        # 1. Only inject saved cookies into browser context if context lacks active authentication
        has_auth = self._context_has_facebook_auth(context)
        if not has_auth and saved_cookies:
            try:
                context.add_cookies(saved_cookies)
                _dp_log("AUTH_SESSION", "Injected saved cookies into browser context", count=len(saved_cookies))
            except Exception as exc:
                _dp_log("AUTH_SESSION", "Cookie injection warning", error=str(exc))
        elif has_auth:
            _dp_log("AUTH_SESSION", "Browser profile already has active Facebook auth session - preserving live cookies")

        # 2. Navigate to target URL
        try:
            self._safe_goto_with_retry(page, target_url, retries=3, delay=2.0, settings=request.settings)
        except Exception as exc:
            err_str = str(exc)
            _dp_log("AUTH_NAVIGATION", "Navigation to Facebook failed", error=err_str[:200])
            if any(term in err_str for term in ("ERR_PROXY_CONNECTION_FAILED", "ERR_TUNNEL_CONNECTION_FAILED", "ERR_NAME_NOT_RESOLVED", "ERR_CONNECTION_REFUSED", "ERR_TIMED_OUT", "net::ERR_")):
                return page, AutomationResult(
                    False,
                    "proxy_failed",
                    f"Facebook connection failed via proxy: {err_str[:150]}. Please check your proxy settings or Windows proxy connection.",
                )
            return page, AutomationResult(
                False,
                "network_error",
                f"Could not load Facebook ({err_str[:120]}). Please check your internet connection.",
            )

        # 3. Patient auth state check (up to 25 seconds)
        self._report_status(request, "Verifying Facebook session...")
        auth_state = self._authentication_state(page, timeout_seconds=25.0, account=request.account)

        # 4. If Facebook needs a refresh or re-injection
        if auth_state not in {self.AUTHENTICATED, self.CHECKPOINT_REQUIRED} and saved_cookies:
            try:
                self._report_status(request, "Re-applying session cookies & refreshing...")
                context.add_cookies(saved_cookies)
                page.reload(wait_until="domcontentloaded", timeout=25000)
                auth_state = self._authentication_state(page, timeout_seconds=20.0, account=request.account)
            except Exception:
                pass

        if auth_state == self.AUTHENTICATED:
            try:
                fresh_cookies = context.cookies(["https://www.facebook.com", "https://facebook.com"])
                if fresh_cookies:
                    BrowserProfileService.sync_account_cookies(request.account, fresh_cookies)
            except Exception:
                pass
            self._report_status(request, "Facebook session verified. Starting automation.")
            self._report_state(request, stage="Ready", accountState="Ready")
            return page, None

        if auth_state == self.CHECKPOINT_REQUIRED:
            return page, AutomationResult(False, "checkpoint_required", "Facebook requires a security checkpoint for this saved profile.")

        if auth_state == self.LOGIN_REQUIRED:
            if cookie_meta.get("expired_count", 0) > 0 and not cookie_meta.get("usable_count", 0):
                return page, AutomationResult(
                    False,
                    "session_expired",
                    "Saved Facebook session has expired. Please re-import cookies or sign in again.",
                )
            return page, AutomationResult(
                False,
                "login_required",
                "Facebook login required. Please open the profile to sign in or update cookies.",
            )

        return page, AutomationResult(
            False,
            "session_expired",
            "Facebook session could not be established. Please re-sync cookies or open the profile.",
        )

    @classmethod
    def _account_restriction(cls, page, phase: str | None = None) -> AutomationResult | None:
        """Returns an explicit account-ban result instead of a selector failure.

        Facebook can replace the requested Marketplace page with an account
        restriction screen. Detecting that screen before looking for form
        controls prevents misleading FIELD FAILED results.
        """
        try:
            url = str(getattr(page, "url", "")).casefold()
            raw_body = " ".join(
                str(page.locator("body").inner_text(timeout=5000) or "").split()
            )
            body = raw_body.casefold()
        except Exception:
            return None
        rate_limited = next((pattern for pattern in cls.RATE_LIMIT_PATTERNS if pattern in body), "")
        matched = next((pattern for pattern in cls.RESTRICTION_PATTERNS if pattern in body), "")
        checkpoint_url = any(marker in url for marker in cls.CHECKPOINT_URL_PATTERNS)
        # A disabled/suspended account may itself be routed through /checkpoint.
        # The explicit restriction text is stronger evidence than the route.
        if checkpoint_url and not matched:
            try:
                from fbmarketsuite.services.webhook_notification_service import WebhookNotificationService
                acc_name = getattr(page, "_account_name", "") or ""
                WebhookNotificationService.notify(
                    "CHECKPOINT_2FA",
                    "Security Checkpoint / 2FA Triggered",
                    "Facebook requires identity verification or 2FA approval before automation can continue.",
                    account_name=acc_name,
                )
            except Exception:
                pass
            return AutomationResult(
                False,
                "id_banned",
                "Facebook requires a security checkpoint before Marketplace automation can continue.",
                details={
                    "facebook_restriction_detected": True,
                    "checkpoint_required": True,
                },
                outcome=RunOutcome.BLOCKED_CHECKPOINT.value,
            )
        # Rate limit applies during Phase 1 (new draft creation)
        if phase == cls.PHASE1 and rate_limited:
            try:
                from fbmarketsuite.services.webhook_notification_service import WebhookNotificationService
                acc_name = getattr(page, "_account_name", "") or ""
                WebhookNotificationService.notify(
                    "RATE_LIMIT",
                    "New Listing Rate Limit Reached",
                    f"Facebook temporarily halted new listings: {rate_limited}",
                    account_name=acc_name,
                )
            except Exception:
                pass
            return AutomationResult(
                False,
                "rate_limited",
                "Facebook listing limit reached. Facebook limits how often sellers can post new items.",
                details={
                    "facebook_restriction_detected": True,
                    "rate_limited": True,
                },
                outcome=RunOutcome.BLOCKED_RATE_LIMIT.value,
            )
        restricted_url = any(
            marker in url
            for marker in ("/accountquality/", "/support/appeals/")
        )
        if not (matched or restricted_url):
            return None
        try:
            from fbmarketsuite.services.webhook_notification_service import WebhookNotificationService
            acc_name = getattr(page, "_account_name", "") or ""
            WebhookNotificationService.notify(
                "RESTRICTION",
                "Account Access Restricted",
                "Facebook Marketplace access restricted on this account. Manual review required.",
                account_name=acc_name,
            )
        except Exception:
            pass
        return AutomationResult(
            False,
            "id_banned",
            "ID banned or restricted by Facebook. This account cannot run Marketplace automation; use Facebook's account review process before retrying.",
            details={"facebook_restriction_detected": True},
            outcome=RunOutcome.BLOCKED_SESSION.value,
        )

    @classmethod
    def _evidence(cls, page, request: AutomationRequest, suffix: str) -> str:
        if not request.settings.get("capture_automation_evidence", True):
            return ""
        folder = get_user_data_dir() / "automation_evidence"
        folder.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        path = folder / f"{request.definition.key}-{request.account.id[:8]}-{timestamp}-{suffix}.png"
        try:
            page.screenshot(path=str(path), full_page=False)
            return str(path)
        except Exception:
            return ""

    @classmethod
    def _safe_goto_with_retry(cls, page, target_url: str, retries: int = 3, delay: float = 2.0, settings: dict | None = None) -> None:
        last_exception = None
        for attempt in range(1, retries + 1):
            try:
                page.goto(target_url, wait_until="domcontentloaded", timeout=30000)
                return
            except Exception as exc:
                last_exception = exc
                err_msg = str(exc)
                if (
                    "ERR_TIMED_OUT" in err_msg
                    or "ERR_PROXY_CONNECTION_FAILED" in err_msg
                    or "ERR_SOCKS_CONNECTION_FAILED" in err_msg
                    or "ERR_NETWORK_CHANGED" in err_msg
                    or "ERR_CONNECTION" in err_msg
                    or "timeout" in err_msg.lower()
                ):
                    try:
                        from fbmarketsuite.utils.proxy_logger import ProxyAuditLogger
                        ProxyAuditLogger.get_instance().log_event(
                            action="RETRY_ATTEMPT",
                            host="active_proxy",
                            port=0,
                            status="RETRYING",
                            error=f"Attempt {attempt}/{retries} network error: {err_msg[:120]} (credentials remain immutable, zero IP purchases)",
                        )
                    except Exception:
                        pass
                    if settings and settings.get("proxy_lines"):
                        try:
                            from fbmarketsuite.utils.proxy_parser import parse_proxy_lines
                            from fbmarketsuite.utils.proxy_bridge import ProxyBridgeManager
                            parsed = parse_proxy_lines(settings["proxy_lines"])
                            if len(parsed) >= 2:
                                backup_proxy = parsed[attempt % len(parsed)]
                                ProxyBridgeManager.get_instance().ensure_bridge(backup_proxy)
                        except Exception:
                            pass
                if attempt < retries:
                    time.sleep(delay)
        if last_exception:
            raise last_exception

