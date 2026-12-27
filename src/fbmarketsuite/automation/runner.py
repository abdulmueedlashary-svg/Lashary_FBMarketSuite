"""Playwright-backed, review-first marketplace automation runner."""

from __future__ import annotations

from fbmarketsuite.automation.workflows._shared import (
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
from fbmarketsuite.automation.workflows._shared import _execute_with_self_healing
from fbmarketsuite.automation.workflows import (
    AuthCheckpointsMixin,
    DomFormsMixin,
    DraftInspectorMixin,
    DraftPublisherMixin,
    ListingActionsMixin,
    LocationSelectorMixin,
)

# Emitted once when the module is first imported. If this line appears in
# application.log, the source runner.py is the active code path.
_log.info(
    "[DIAGNOSTIC] Marketplace runner module loaded | path=%s",
    __file__,
)


class MarketplaceAutomationRunner(
    ListingActionsMixin,
    DraftPublisherMixin,
    DraftInspectorMixin,
    AuthCheckpointsMixin,
    LocationSelectorMixin,
    DomFormsMixin,
):
    BASE_URL = "https://www.facebook.com"

    AUTHENTICATED = "AUTHENTICATED"

    LOGIN_REQUIRED = "LOGIN_REQUIRED"

    CHECKPOINT_REQUIRED = "CHECKPOINT_REQUIRED"

    UNKNOWN_AUTH_STATE = "UNKNOWN_AUTH_STATE"

    MAX_WORKER_LIFETIME_SECONDS = 2400  # 40-minute ephemeral sandboxing limit

    _worker_spawn_times: dict[str, float] = {}

    @classmethod
    def _perform_v8_garbage_collection(cls, context_or_page: Any) -> None:
        """Invokes Chromium V8 Garbage Collection via Chrome DevTools Protocol (CDP)
        to purge accumulated JS heap memory in long-running headless/automation loops."""
        try:
            cdp = None
            if hasattr(context_or_page, "new_cdp_session"):
                p = context_or_page.pages[0] if getattr(context_or_page, "pages", None) else None
                if p:
                    cdp = context_or_page.new_cdp_session(p)
            elif hasattr(context_or_page, "context") and hasattr(context_or_page.context, "new_cdp_session"):
                cdp = context_or_page.context.new_cdp_session(context_or_page)
            if cdp:
                cdp.send("HeapProfiler.collectGarbage")
        except Exception:
            pass

    RESTRICTION_PATTERNS = (
        "your account has been disabled",
        "we disabled your account",
        "account disabled",
        "account is disabled",
        "account has been disabled",
        "we suspended your account",
        "your account was suspended",
        "your account is suspended",
        "your account has been suspended",
        "account suspended",
        "account is suspended",
        "account has been suspended",
        "your account has been locked",
        "we locked your account",
        "account locked",
        "account is locked",
        "account restricted",
        "account is restricted",
        "your account is restricted",
        "marketplace access has been removed",
        "marketplace access is restricted",
        "access to marketplace has been removed",
        "access to marketplace is restricted",
        "access to marketplace is revoked",
        "you can't use facebook",
        "you cannot use facebook",
        "you can't buy or sell on facebook",
        "you cannot buy or sell on facebook",
        "you can't buy or sell on marketplace",
        "you cannot buy or sell on marketplace",
        "you can't buy or sell items",
        "you cannot buy or sell items",
        "marketplace isn't available to you",
        "marketplace is not available to you",
        "you're temporarily blocked",
        "you are temporarily blocked",
        "action blocked",
        "you can't use this feature right now",
        "you cannot use this feature right now",
        "we restrict certain activity to protect our community",
        "confirm that you own this account",
        "help us confirm that you own this account",
        "disagree with decision",
        "appeal this decision",
        "request a review",
    )

    RATE_LIMIT_PATTERNS = (
        "you are not able to create new listings right now",
        "you've reached the limit for new listings",
        "you have reached the limit for new listings",
        "you're posting too fast",
        "slow down",
        "try again later",
    )

    CHECKPOINT_URL_PATTERNS = (
        "/checkpoint/",
        "/login/identify/",
        "/two_step_verification/",
        "/accountquality/",
        "/support/appeals/",
        "/recover/code",
    )

    CREATE_LISTING_OPERATION = "CREATE_LISTING"

    PHASE_IDLE = "IDLE"

    PHASE_REVIEW = "REVIEW"

    PHASE_AUTOMATIC = "AUTOMATIC"

    PHASE1 = "PHASE1_CREATE_DRAFTS"

    PHASE2 = "PHASE2_PUBLISH"

    THUNDER_LISTING_KEYS = {"thunder_fast_listings", "blazing_fast_listings", "turbo_parallel_multitab"}

    FAST_LISTING_KEYS = {"old_listings", "ai_fast_listings", "create_drafts", "publish_drafts", "smart_draft_publisher"}

    SLOW_LISTING_KEYS = {"new_id_slow_listings"}

    SUPER_SLOW_KEYS = {"super_slow_stealth"}

    # Temporary, read-only diagnostic requested for current Marketplace DOM
    # validation. Set LASHARY_CONDITION_DOM_CAPTURE=1 to enable explicitly.
    CONDITION_DOM_DIAGNOSTIC_ENABLED = False

    def __init__(self) -> None:
        self._current_phase = self.PHASE_IDLE
        self._active_capture_count = 0
        self._active_speed_profile = "normal"
        self._condition_dom_capture_done = False

    @staticmethod
    def _payload_signature(payloads: list[dict]) -> str:
        """Stable identity for a resumable batch without persisting credentials."""
        encoded = json.dumps(payloads, sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

    @classmethod
    def _blocked_rate_limit_result(
        cls,
        *,
        requested: int,
        attempted: int,
        saved: int,
        blocked: int,
        pending: int,
        message: str,
        unconfirmed: int = 0,
        run_id: str = "",
        records: list[dict] | None = None,
    ) -> AutomationResult:
        safe_message = redact_sensitive_text(str(message or ""))[:500]
        details = {
            "requested": max(0, int(requested or 0)),
            "attempted": max(0, int(attempted or 0)),
            "drafts_verified_saved": max(0, int(saved or 0)),
            "published_verified": 0,
            "failed": 0,
            "blocked": max(0, int(blocked or 0)),
            "pending": max(0, int(pending or 0)),
            "unconfirmed": max(0, int(unconfirmed or 0)),
            # Backwards-compatible detail keys used by existing status views.
            "drafts_saved": max(0, int(saved or 0)),
            "draft_save_failed": 0,
            "publish_completed": 0,
            "publish_attempts": 0,
            "publish_failed": 0,
            "publish_unconfirmed": 0,
            "needs_attention": max(0, int(blocked or 0)),
            "rate_limited_during": "draft_creation",
            "run_id": str(run_id or ""),
            "draft_records": list(records or []),
            "failures": [],
            "event": {
                "name": "RATE_LIMIT_DETECTED",
                "operation": cls.CREATE_LISTING_OPERATION,
                "completed": max(0, int(saved or 0)),
                "remaining": max(0, int(pending or 0)),
                "message": safe_message,
            },
        }
        return AutomationResult(
            False,
            "rate_limited",
            safe_message,
            details=details,
            outcome=RunOutcome.BLOCKED_RATE_LIMIT.value,
        )

    @classmethod
    def _condition_dom_capture_enabled(cls, request: AutomationRequest) -> bool:
        """Allow a settings override or one environment switch for removal."""
        configured = (request.settings or {}).get("condition_dom_diagnostic_capture")
        if configured is not None:
            return bool(configured)
        env_value = os.environ.get("LASHARY_CONDITION_DOM_CAPTURE")
        if env_value is not None:
            return env_value.strip().casefold() not in {"0", "false", "no", "off"}
        return cls.CONDITION_DOM_DIAGNOSTIC_ENABLED

    @staticmethod
    def _redact_condition_dom_html(raw_html: str) -> str:
        """Preserve rendered structure while removing common secret carriers."""
        redacted = str(raw_html or "")
        # Hydration/bootstrap scripts commonly contain session and GraphQL
        # tokens but are irrelevant to validating the rendered Condition DOM.
        redacted = re.sub(
            r"(<script\b[^>]*>).*?(</script\s*>)",
            r"\1[REDACTED SCRIPT]\2",
            redacted,
            flags=re.I | re.S,
        )
        # Never persist user-entered values from inputs in a diagnostic dump.
        redacted = re.sub(
            r"(\bvalue\s*=\s*)([\"']).*?\2",
            r"\1\2[REDACTED]\2",
            redacted,
            flags=re.I | re.S,
        )
        redacted = re.sub(
            r"(<textarea\b[^>]*>).*?(</textarea\s*>)",
            r"\1[REDACTED]\2",
            redacted,
            flags=re.I | re.S,
        )
        # Redact recognizable credential/token assignments and direct contact
        # data that may appear in rendered attributes or text.
        redacted = re.sub(
            r"(?i)\b(access[_-]?token|fb_dtsg|jazoest|lsd|cookie|password|passwd|session|authorization)"
            r"(\s*[:=]\s*)([^\s<>&\"']+|[\"'][^\"']*[\"'])",
            r"\1\2[REDACTED]",
            redacted,
        )
        redacted = re.sub(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", "[REDACTED EMAIL]", redacted)
        return redacted

    @staticmethod
    def _redact_debug_url(raw_url: str) -> str:
        """Keep the useful route but discard query parameters and fragments."""
        try:
            parsed = urlparse(str(raw_url or ""))
            return urlunparse(parsed._replace(query="", fragment=""))
        except Exception:
            return "[REDACTED URL]"

    def _capture_condition_dom_diagnostic(
        self,
        page,
        request: AutomationRequest,
        record: dict,
    ) -> dict:
        """Capture the ready item editor without interacting with the page.

        This hook intentionally performs locator inspection only. It does not
        focus, click, fill, scroll, continue, set location, or publish.
        """
        if self._condition_dom_capture_done or not self._condition_dom_capture_enabled(request):
            return {}
        listing_type = str((record.get("payload") or {}).get("_listing_kind", "item")).casefold()
        if listing_type in {"vehicle", "property"}:
            return {}

        self._condition_dom_capture_done = True
        timestamp = datetime.now(timezone.utc)
        stamp = timestamp.strftime("%Y%m%dT%H%M%S_%fZ")
        output_dir = get_user_data_dir() / "debug" / "condition_dom"
        output_dir.mkdir(parents=True, exist_ok=True)
        html_path = output_dir / f"condition_{stamp}.html"
        screenshot_path = output_dir / f"condition_{stamp}.png"
        json_path = output_dir / f"condition_{stamp}.json"

        condition_pattern = re.compile("Condition", re.I)
        selector_specs = (
            ("role_combobox_named_condition", lambda: page.get_by_role("combobox", name=condition_pattern) if hasattr(page, "get_by_role") else None),
            ("role_button_named_condition", lambda: page.get_by_role("button", name=condition_pattern) if hasattr(page, "get_by_role") else None),
            ("exact_aria_label_condition", lambda: page.locator('[aria-label="Condition"]')),
            ("partial_aria_label_condition", lambda: page.locator('[aria-label*="Condition" i]')),
            (
                "condition_value_role_button",
                lambda: page.locator('[role="button"]').filter(
                    has_text=re.compile(r"^(New|Used|Condition)", re.I)
                ),
            ),
            (
                "condition_label_adjacent_control",
                lambda: page.locator("label").filter(has_text=condition_pattern)
                .locator("xpath=..").locator('[role="button"], [role="combobox"]'),
            ),
            ("exact_condition_text", lambda: page.get_by_text(condition_pattern, exact=True) if hasattr(page, "get_by_text") else None),
        )
        observations: list[dict] = []
        for selector_name, factory in selector_specs:
            observation = {
                "name": selector_name,
                "count": 0,
                "first_visible": False,
                "first_enabled": False,
                "error": "",
            }
            try:
                locator = factory()
                if locator is not None and hasattr(locator, "count"):
                    count = int(locator.count())
                    observation["count"] = count
                    if count:
                        first = locator.first if hasattr(locator, "first") else locator
                        observation["first_visible"] = bool(first.is_visible())
                        try:
                            observation["first_enabled"] = bool(first.is_enabled())
                        except Exception:
                            observation["first_enabled"] = False
            except Exception as exc:
                observation["error"] = f"{type(exc).__name__}: {str(exc)[:180]}"
            observations.append(observation)

        title = ""
        title_error = ""
        try:
            title = str(page.title() or "")[:300]
        except Exception as exc:
            title_error = f"{type(exc).__name__}: {str(exc)[:180]}"
        condition_text_detected = any(item["count"] > 0 for item in observations)
        try:
            if not condition_text_detected:
                condition_text_detected = bool(page.get_by_text(condition_pattern, exact=False).count())
        except Exception:
            pass

        errors: list[str] = []
        try:
            html_path.write_text(
                self._redact_condition_dom_html(page.content()),
                encoding="utf-8",
            )
        except Exception as exc:
            errors.append(f"html: {type(exc).__name__}: {str(exc)[:180]}")

        # Mask text-entry controls and common identity surfaces. Do not mask
        # role=button/combobox elements because those contain Condition.
        try:
            screenshot_masks = [
                page.locator('input:not([aria-label*="Condition" i]), textarea, [contenteditable="true"]'),
                page.locator('[aria-label*="account" i], [aria-label*="profile" i]'),
            ]
            page.screenshot(
                path=str(screenshot_path),
                full_page=True,
                mask=screenshot_masks,
                mask_color="#202020",
            )
        except Exception as exc:
            errors.append(f"screenshot: {type(exc).__name__}: {str(exc)[:180]}")

        metadata = {
            "timestamp_utc": timestamp.isoformat(),
            "listing_type": listing_type,
            "automation_phase": str(self._current_phase),
            "condition_text_detected": condition_text_detected,
            "selectors_attempted": observations,
            "page_url": self._redact_debug_url(str(getattr(page, "url", "") or "")),
            "page_title": title,
            "page_title_error": title_error,
            "html_file": str(html_path) if html_path.exists() else "",
            "screenshot_file": str(screenshot_path) if screenshot_path.exists() else "",
            "capture_errors": errors,
            "read_only_capture": True,
        }
        json_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=True), encoding="utf-8")
        _dp_log(
            "CONDITION-DOM",
            "read-only diagnostic captured",
            output_dir=str(output_dir),
            condition_detected=condition_text_detected,
            listing_type=listing_type,
            phase=self._current_phase,
        )
        return {"html": str(html_path), "screenshot": str(screenshot_path), "json": str(json_path)}

    @staticmethod
    def _wait_if_paused(request: AutomationRequest) -> bool:
        """Wait at a safe workflow boundary while the UI is paused."""
        gate = getattr(request, "pause_gate", None)
        if gate is None or not hasattr(gate, "wait"):
            return True
        while not gate.wait(0.2):
            if request.is_cancelled and callable(request.is_cancelled) and request.is_cancelled():
                return False
        return True

    @classmethod
    def _speed_profile(cls, request: AutomationRequest) -> str:
        key = str(getattr(getattr(request, "definition", None), "key", ""))
        if key in getattr(cls, "THUNDER_LISTING_KEYS", {"thunder_fast_listings", "blazing_fast_listings"}):
            return "thunder"
        if key in cls.FAST_LISTING_KEYS:
            return "fast"
        if key in cls.SLOW_LISTING_KEYS:
            return "slow"
        if key in getattr(cls, "SUPER_SLOW_KEYS", set()):
            return "super_slow"
        return "normal"

    def _timing_ms(self, fast: int, normal: int, slow: int) -> int:
        return {
            "thunder": 0,
            "fast": max(1, int(fast * 0.1)),
            "slow": slow,
            "super_slow": max(slow * 2, 4000),
        }.get(self._active_speed_profile, normal)

    def _focus_draft_tab(self, page, *, bring_browser: bool = False) -> None:
        """Bring tab forward cleanly without spamming Windows OS foreground focus."""
        if hasattr(page, "bring_to_front"):
            try:
                page.bring_to_front()
            except Exception:
                pass
        if bring_browser and getattr(self, "_active_speed_profile", "") != "thunder":
            try:
                BrowserProfileService.bring_browser_to_foreground()
            except Exception:
                pass

    _bandwidth_saved_bytes: int = 0

    _photos_optimized_count: int = 0

    _requests_blocked_count: int = 0

    @classmethod
    def _format_bytes(cls, total_bytes: int) -> str:
        val = float(max(0, int(total_bytes)))
        for unit in ("B", "KB", "MB", "GB"):
            if val < 1024.0 or unit == "GB":
                return f"{int(val)} B" if unit == "B" else f"{val:.1f} {unit}"
            val /= 1024.0
        return "0 B"

    @classmethod
    def get_bandwidth_stats(cls) -> dict[str, int | str]:
        saved = max(0, int(cls._bandwidth_saved_bytes))
        return {
            "savedBytes": saved,
            "savedFormatted": cls._format_bytes(saved),
            "photosOptimized": int(cls._photos_optimized_count),
            "requestsBlocked": int(cls._requests_blocked_count),
        }

    CDP_BLOCKED_TRACKERS: tuple[str, ...] = (
        "*facebook.com/ajax/bz*",
        "*facebook.com/ajax/ods_web_batch*",
        "*facebook.com/falco*",
        "*facebook.com/tr/*",
        "*pixel.facebook.com*",
        "*an.facebook.com*",
        "*graph.facebook.com/logging_client_events*",
        "*google-analytics.com*",
        "*doubleclick.net*",
        "*sentry.io*",
        "*connect.facebook.net/*/fbevents.js*",
    )

    CDP_BLOCKED_MEDIA_AND_FONTS: tuple[str, ...] = (
        "*.mp4*",
        "*.webm*",
        "*.m4s*",
        "*.m3u8*",
        "*.mp3*",
        "*.aac*",
        "*.ogg*",
        "*.avi*",
        "*.mov*",
        "*.flv*",
        "*video*.fbcdn.net*",
        "*.woff2*",
        "*.woff*",
        "*.ttf*",
        "*.otf*",
    )

    @classmethod
    def _attach_cdp_bandwidth_shield(cls, context, page, *, is_warmup: bool = False) -> None:
        """Register native C++ URL blocklists directly inside Chromium via CDP."""
        if os.environ.get("PYTEST_CURRENT_TEST"):
            return
        try:
            if not hasattr(context, "new_cdp_session"):
                return
            cdp = context.new_cdp_session(page)
            cdp.send("Network.enable")
            patterns = list(cls.CDP_BLOCKED_TRACKERS)
            if not is_warmup:
                patterns.extend(cls.CDP_BLOCKED_MEDIA_AND_FONTS)
            cdp.send("Network.setBlockedURLs", {"urls": patterns})
        except Exception:
            pass

    @classmethod
    def _apply_asset_optimization(cls, context, request: AutomationRequest) -> None:
        """Selectively intercept and abort heavy media, video streams, web fonts,
        background feed photos, and tracking beacons to save 70-90% bandwidth and CPU."""
        automation_key = str(getattr(request.definition, "key", "") or "").lower()
        is_warmup = automation_key in {"warm_up", "warmup", "engagement"}
        if (
            automation_key in cls.THUNDER_LISTING_KEYS
            or automation_key in cls.FAST_LISTING_KEYS
            or request.settings.get("optimize_media_memory", True)
        ):
            try:
                for existing_page in list(getattr(context, "pages", []) or []):
                    cls._attach_cdp_bandwidth_shield(context, existing_page, is_warmup=is_warmup)
                if hasattr(context, "on"):
                    context.on(
                        "page",
                        lambda new_pg: cls._attach_cdp_bandwidth_shield(context, new_pg, is_warmup=is_warmup),
                    )
            except Exception:
                pass

            def _filter_route(route, req):
                try:
                    res_type = req.resource_type
                    req_url = req.url.lower()
                    if any(
                        tracker in req_url
                        for tracker in (
                            "google-analytics.com",
                            "doubleclick.net",
                            "facebook.com/ajax/bz",
                            "ods_web_batch",
                            "facebook.com/falco",
                            "facebook.com/tr/",
                            "logging_client_events",
                            "fbevents.js",
                            "sentry.io",
                        )
                    ):
                        cls._requests_blocked_count += 1
                        cls._bandwidth_saved_bytes += 4096
                        return route.abort()
                    if not is_warmup:
                        if res_type in ("media", "font") or any(
                            req_url.endswith(ext)
                            for ext in (
                                ".mp4", ".webm", ".m4s", ".ogg", ".avi", ".mov", ".flv",
                                ".woff2", ".woff", ".ttf", ".otf",
                            )
                        ):
                            cls._requests_blocked_count += 1
                            cls._bandwidth_saved_bytes += 128 * 1024 if res_type == "media" else 48 * 1024
                            return route.abort()
                        if res_type == "image" and "fbcdn.net" in req_url and (
                            "scontent" in req_url or "external" in req_url
                        ):
                            frame_url = ""
                            try:
                                frame_url = str(getattr(req.frame, "url", "") or "").lower()
                            except Exception:
                                pass
                            if "/marketplace/create" in frame_url:
                                cls._requests_blocked_count += 1
                                cls._bandwidth_saved_bytes += 64 * 1024
                                return route.abort()
                    return route.continue_()
                except Exception:
                    try:
                        return route.continue_()
                    except Exception:
                        pass
            try:
                context.route("**/*", _filter_route)
            except Exception:
                pass

    @classmethod
    def _connection_slow_mo(cls, request: AutomationRequest) -> int:
        configured = max(0, int(request.settings.get("automation_slow_mo_ms", 250) or 0))
        profile = cls._speed_profile(request)
        if profile in {"thunder", "fast"}:
            return 0
        if profile == "slow":
            return max(500, configured)
        if profile == "super_slow":
            return max(1200, configured)
        return configured

    @staticmethod
    def playwright_available() -> bool:
        try:
            import playwright.sync_api  # noqa: F401
            return True
        except ImportError:
            return False

    @classmethod
    def _report_status(cls, request: AutomationRequest, message: str) -> None:
        if request and getattr(request, "status_callback", None):
            try:
                request.status_callback(message)
            except Exception:
                pass

    @classmethod
    def _report_state(cls, request: AutomationRequest, **state) -> None:
        """Emit structured, presentation-safe progress without parsing log text."""
        callback = getattr(request, "state_callback", None) if request else None
        if callable(callback):
            try:
                callback(dict(state))
            except Exception:
                pass

    def _extract_proxy_state_hint(self, request: AutomationRequest | None = None) -> tuple[str, str]:
        """Extract (state_code, state_name) from the current request's account proxy."""
        req = request or getattr(self, "_current_request", None)
        if not req or not getattr(req, "account", None):
            return ("", "")
        account_proxy = getattr(req.account, "proxy", None)
        return extract_proxy_geo_hint(account_proxy)

    @staticmethod
    def _wait_for_endpoint(endpoint: str, timeout: float = 18.0) -> bool:
        import http.client
        from urllib.parse import urlparse
        parsed = urlparse(endpoint)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = (parsed.path.rstrip("/") + "/json/version") if parsed.path else "/json/version"
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            conn = None
            try:
                conn = http.client.HTTPConnection(host, port, timeout=0.2)
                conn.request("GET", path)
                resp = conn.getresponse()
                if resp.status == 200:
                    return True
            except (OSError, TimeoutError, http.client.HTTPException):
                time.sleep(0.035)
            finally:
                if conn:
                    try:
                        conn.close()
                    except Exception:
                        pass
        return False

    @staticmethod
    def _cookie_payload(raw: str | None) -> list[dict]:
        if not raw:
            return []
        try:
            cookies = BrowserProfileService.parse_cookies_payload(raw)
        except Exception:
            cookies = []
        if not cookies:
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    cookies = parsed
                elif isinstance(parsed, dict) and isinstance(parsed.get("cookies"), list):
                    cookies = parsed["cookies"]
            except Exception:
                cookies = []
        normalized = []
        for item in cookies:
            if not isinstance(item, dict) or not item.get("name"):
                continue
            cookie = {
                "name": str(item["name"]),
                "value": str(item.get("value", "")),
                "domain": item.get("domain", ".facebook.com"),
                "path": item.get("path", "/"),
            }
            exp_val = item.get("expires") if item.get("expires") not in (None, -1, "") else item.get("expirationDate")
            if exp_val not in (None, -1, ""):
                try:
                    cookie["expires"] = float(exp_val)
                except (TypeError, ValueError):
                    pass
            normalized.append(cookie)
        return normalized

    @staticmethod
    def _ensure_usable_page(page):
        """Recover a page closed before any irreversible action."""
        try:
            if page.is_closed():
                replacement = page.context.new_page()
                replacement.set_default_timeout(8000)
                return replacement
        except AttributeError:
            pass
        return page

    @staticmethod
    def _classify_runner_exception(exc: Exception) -> tuple[str, str]:
        reason = str(exc)
        lowered = reason.casefold()
        if "target page, context or browser has been closed" in lowered:
            return "browser_closed", "The isolated browser closed unexpectedly. Saved checkpoints were preserved."
        if "err_proxy_connection_failed" in lowered or "proxy" in lowered and "failed" in lowered:
            return "proxy_failed", "The proxy connection failed after bounded retries. Saved checkpoints were preserved."
        if "timeout" in lowered or "timed out" in lowered:
            return "timeout", "Facebook did not respond before the bounded timeout. Saved checkpoints were preserved."
        if "login_required" in lowered:
            return "login_required", "Facebook login is required in this isolated profile."
        return "error", f"Runner stopped safely: {type(exc).__name__}: {reason}"

    @classmethod
    def _wait_for_next_ready(cls, page, timeout_seconds: float = 40.0) -> bool:
        deadline = time.monotonic() + timeout_seconds
        while time.monotonic() < deadline:
            next_button = cls._button(page, "^Next$")
            try:
                if next_button and next_button.is_enabled():
                    return True
            except Exception:
                pass
            page.wait_for_timeout(50)
        return False

    @classmethod
    def _wait_for_button(cls, page, names: tuple[str, ...], timeout_seconds: float = 25.0):
        deadline = time.monotonic() + timeout_seconds
        while time.monotonic() < deadline:
            button = cls._button(page, *names)
            try:
                if not cls._control_is_ready(button):
                    page.wait_for_timeout(50)
                    continue
                try:
                    scroll = getattr(button, "scroll_into_view_if_needed", None)
                    if callable(scroll):
                        scroll(timeout=1200)
                except TypeError:
                    scroll()
                except Exception:
                    pass
                try:
                    button.click(timeout=1200, trial=True)
                except TypeError:
                    pass
                if cls._control_is_ready(button):
                    return button
            except Exception:
                pass
            page.wait_for_timeout(50)
        return None

    @staticmethod
    def _publish_delay_seconds(settings: dict | None) -> float:
        """Return the user-selected delay between publications (0.0s instant by default)."""
        try:
            val = (settings or {}).get("batch_delay_seconds")
            if val is None or val == "":
                return 0.0
            configured = float(val)
        except (TypeError, ValueError):
            return 0.0
        if configured <= 0:
            return 0.0
        return max(0.0, min(120.0, configured))

    @classmethod
    def _wait_for_draft_save_confirmation(cls, page, previous_url: str) -> bool:
        """Wait for draft-specific UI or an exact Marketplace edit URL."""
        pattern = re.compile(r"Draft saved|Saved to drafts|Your draft was saved", re.I)
        deadline = time.monotonic() + 12.0
        while time.monotonic() < deadline:
            current_url = str(getattr(page, "url", "") or "")
            if current_url != previous_url and listing_id_from_url(current_url):
                return True
            if cls._first_visible((page.get_by_text(pattern, exact=False),)):
                return True
            page.wait_for_timeout(50)
        return False

    @classmethod
    def _wait_for_listing_form(cls, page, kind: str = "item") -> bool:
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline:
            # Detect Facebook "Oops, something went wrong" error dialog and dismiss it
            try:
                oops_dialog = page.locator(
                    'div[role="dialog"]:has-text("something went wrong"), '
                    'div[role="dialog"]:has-text("Oops"), '
                    'div:has-text("something went wrong"):has(button:has-text("Close")), '
                    'div:has-text("Oops"):has(button:has-text("Close"))'
                ).first
                if oops_dialog and oops_dialog.is_visible(timeout=300):
                    close_btn = oops_dialog.locator(
                        'button:has-text("Close"), [role="button"]:has-text("Close"), [aria-label="Close" i]'
                    ).first
                    if close_btn and close_btn.is_visible(timeout=300):
                        try:
                            close_btn.click(timeout=1500)
                        except Exception:
                            try:
                                page.keyboard.press("Escape")
                            except Exception:
                                pass
                    try:
                        page.wait_for_timeout(1500)
                        page.reload(wait_until="domcontentloaded", timeout=20000)
                        page.wait_for_timeout(1500)
                    except Exception:
                        pass
                    continue
            except Exception:
                pass

            names = (
                ("Title",)
                if kind == "item"
                else (("Vehicle type", "Year", "Price") if kind == "vehicle" else ("Home type", "Bedrooms", "Price"))
            )
            if any(cls._field(page, name) for name in names):
                return True
            page.wait_for_timeout(50)
        return False

    @classmethod
    def _dismiss_safe_overlays(cls, page) -> None:
        """Dismisses non-essential onboarding overlays, location prompts, and marketing dialogs without accepting permissions."""
        if not page:
            return

        for name in ("Not now", "Maybe later", "Skip", "Close", "Dismiss", "Don't allow", "Block", "Cancel", "Remind me later"):
            button = cls._button(page, f"^{re.escape(name)}$")
            if button:
                try:
                    button.click(timeout=1200)
                    if hasattr(page, "wait_for_timeout"):
                        page.wait_for_timeout(150)
                except Exception:
                    pass

        try:
            if hasattr(page, "locator"):
                close_buttons = page.locator('div[role="dialog"] [aria-label*="Close" i], div[role="dialog"] button:has-text("Close")')
                if hasattr(close_buttons, "count") and close_buttons.count() > 0:
                    first_close = close_buttons.first
                    if hasattr(first_close, "is_visible") and first_close.is_visible():
                        first_close.click(timeout=1000)
                        if hasattr(page, "wait_for_timeout"):
                            page.wait_for_timeout(150)
        except Exception:
            pass

    def run(self, request: AutomationRequest) -> AutomationResult:
        self._current_request = request
        if not self.playwright_available():
            return AutomationResult(False, "dependency_missing", "Playwright is not installed. Run System Check.")
        definition = request.definition
        self._active_speed_profile = self._speed_profile(request)
        preflight = self._preflight(request)
        if preflight:
            return preflight
        if definition.workflow in {"create_listing", "create_draft", "multiply_listings"}:
            persisted_restriction = WorkspaceStorage.get_active_account_restriction(
                str(request.account.id or ""), self.CREATE_LISTING_OPERATION
            )
            if persisted_restriction:
                requested = int(persisted_restriction.get("requested_count", 0) or 0)
                saved = int(persisted_restriction.get("completed_drafts", 0) or 0)
                remaining = list(persisted_restriction.get("remaining_items") or [])
                message = (
                    "Facebook has temporarily limited new Marketplace listings for this account. "
                    "Lashary FBMarketSuite will not create additional listings until the restriction "
                    "is explicitly cleared or Facebook's stated reset time expires."
                )
                return self._blocked_rate_limit_result(
                    requested=requested,
                    attempted=0,
                    saved=saved,
                    blocked=1,
                    pending=len(remaining),
                    message=message,
                    run_id=str(persisted_restriction.get("run_id") or ""),
                )
        target_url = request.target_url_override or (self.BASE_URL + definition.target_path)
        # 1. Warm up and validate proxy connection if present (account proxy, settings, or Windows system proxy)
        resolved_proxy = BrowserProfileService.resolve_account_proxy(request.account, request.settings)
        if resolved_proxy:
            self._report_status(request, "Validating & warming up proxy connection...")
            self._report_state(request, stage="Connecting Proxy", action="Initializing proxy tunnel...", current=0, total=1)
            try:
                from fbmarketsuite.utils.proxy_bridge import ProxyBridgeManager
                bridge_manager = ProxyBridgeManager.get_instance()
                bridge_port = bridge_manager.ensure_bridge(resolved_proxy)
                if bridge_port is None:
                    bridge = getattr(bridge_manager, "_active_bridge", None)
                    last_error = getattr(bridge, "last_error", "") if bridge else ""
                    if not last_error:
                        last_error = (
                            "The proxy did not respond. The session may have expired; "
                            "renew the proxy session or update the credentials."
                        )
                    return AutomationResult(
                        False,
                        "proxy_dead",
                        f"Proxy handshake to {resolved_proxy.get('host')}:{resolved_proxy.get('port')} failed. {last_error}",
                    )
                self._report_status(request, "Proxy connection established successfully.")
            except Exception as exc:
                _dp_log("AUTH_PROXY", "proxy setup failed", error=str(exc)[:200])

        # 2. Start/reuse the exact persistent profile without sending it through a
        # Facebook login route first. Authentication is resolved on the attached
        # context below, and cookie recovery happens before Facebook navigation.
        acc_id = str(getattr(request.account, "id", "") or getattr(request.account, "account_name", "") or "").strip()
        now = time.monotonic()
        if acc_id and acc_id in self._worker_spawn_times:
            if (now - self._worker_spawn_times[acc_id]) > self.MAX_WORKER_LIFETIME_SECONDS:
                BrowserProfileService.close_account_browser(request.account)
                self._worker_spawn_times[acc_id] = now
        elif acc_id:
            self._worker_spawn_times[acc_id] = now

        ok, endpoint, launch_message = BrowserProfileService.launch_for_automation(request.account, "about:blank")
        if not ok:
            normalized_launch = str(launch_message or "").upper()
            if "PROFILE_IN_USE" in normalized_launch:
                return AutomationResult(False, "profile_in_use", "The selected saved browser profile is already in use.")
            if "PROFILE_MAPPING_ERROR" in normalized_launch:
                return AutomationResult(False, "profile_load_failed", "The saved account points to a browser profile owned by another account.")
            return AutomationResult(False, "profile_load_failed", launch_message)
        if not self._wait_for_endpoint(endpoint):
            return AutomationResult(False, "connection_failed", "The browser opened, but its local automation endpoint did not respond.")

        from playwright.sync_api import sync_playwright

        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.connect_over_cdp(
                    endpoint, slow_mo=self._connection_slow_mo(request)
                )
                if not browser.contexts:
                    return AutomationResult(False, "connection_failed", "No browser context was available.")
                context = browser.contexts[0]
                self._apply_asset_optimization(context, request)
                init_page = context.pages[-1] if context.pages else context.new_page()
                from fbmarketsuite.services.anti_detect_service import AntiDetectService
                emulation_mode_str = str(
                    request.settings.get("emulation_mode")
                    or getattr(request.account, "emulation_mode", "")
                    or ""
                ).lower()
                is_mobile = emulation_mode_str in ("mobile", "mobile_turbo")
                rotate_fp = bool(request.settings.get("rotate_fingerprint_per_run", False))
                account_key = getattr(request.account, "id", "") or getattr(request.account, "account_name", "")
                fp = AntiDetectService.get_account_fingerprint(
                    account_key,
                    rotate=rotate_fp,
                    is_mobile=is_mobile,
                )
                page, auth_failure = self._authenticated_page(context, request, target_url)
                if page:
                    AntiDetectService.apply_stealth_to_page(page, fingerprint=fp)
                    try:
                        page.set_viewport_size({"width": fp.screen_width, "height": fp.screen_height})
                        if is_mobile:
                            cdp_sess = context.new_cdp_session(page)
                            cdp_sess.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5})
                            cdp_sess.send("Emulation.setEmitTouchEventsForMouse", {"enabled": True, "configuration": "mobile"})
                            cdp_sess.send("Emulation.setDeviceMetricsOverride", {
                                "width": fp.screen_width,
                                "height": fp.screen_height,
                                "deviceScaleFactor": 3.0,
                                "mobile": True,
                            })
                    except Exception:
                        pass
                if auth_failure:
                    auth_failure.evidence_path = self._evidence(page, request, auth_failure.status)
                    return auth_failure
                restriction = self._account_restriction(page, self._current_phase)
                if restriction:
                    restriction.evidence_path = self._evidence(page, request, restriction.status)
                    return restriction
                self._dismiss_safe_overlays(page)
                result = self._execute(page, request)
                self._perform_v8_garbage_collection(page)
                if not result.evidence_path:
                    result.evidence_path = self._evidence(page, request, result.status)
                if result.success and result.status == "completed":
                    try:
                        from fbmarketsuite.services.webhook_notification_service import WebhookNotificationService
                        from fbmarketsuite.services.analytics_service import AnalyticsService
                        acc_name = getattr(request.account, "name", "") or getattr(request.account, "id", "")
                        WebhookNotificationService.notify(
                            "BATCH_COMPLETED",
                            "Automation Workflow Completed",
                            f"{request.definition.name}: {result.message} (Actions: {result.actions})",
                            account_name=acc_name,
                        )
                        AnalyticsService.record_event(
                            AnalyticsService.EVENT_LISTING_PUBLISHED,
                            count=max(1, result.actions),
                            account_id=getattr(request.account, "id", ""),
                        )
                    except Exception:
                        pass
                try:
                    final_cookies = context.cookies(["https://www.facebook.com", "https://facebook.com"])
                    if final_cookies:
                        BrowserProfileService.sync_account_cookies(request.account, final_cookies)
                except Exception:
                    pass
                return result
        except Exception as exc:
            status, message = self._classify_runner_exception(exc)
            return AutomationResult(False, status, message)
        finally:
            if definition.workflow != "open_only":
                BrowserProfileService.close_account_browser(request.account)
                acc_id = str(getattr(request.account, "id", "") or getattr(request.account, "account_name", "") or "").strip()
                if acc_id:
                    self._worker_spawn_times.pop(acc_id, None)

    def _execute(self, page, request: AutomationRequest) -> AutomationResult:
        workflow = request.definition.workflow
        execution_mode = request.settings.get("automation_execution_mode", "DRAFTS")
        automatic = execution_mode == "AUTOMATIC" or request.definition.destructive
        raw_max = request.settings.get("automation_max_actions")
        payloads = self._payloads(request.data_group)
        if raw_max is not None and str(raw_max).isdigit():
            limit = int(raw_max)
        else:
            limit = max(len(payloads), 10) if payloads else 10
        if workflow == "open_only":
            return AutomationResult(True, "opened", "Isolated account workspace opened for review.")
        if workflow == "warm_up":
            return self._warm_up_workflow(page, request, automatic, limit)
        if workflow == "collect_metrics":
            text = page.locator("body").inner_text(timeout=8000)
            metrics = re.findall(r"(\d[\d,.]*)\s+(?:clicks?|views?|saves?)", text, flags=re.I)
            return AutomationResult(True, "completed", f"Collected {len(metrics)} visible activity metric(s).", details={"metrics": metrics[:limit]})
        if workflow == "profile_review":
            return AutomationResult(True, "review_required", "Profile editing is open. Review personal details before saving.")
        if workflow in {"create_listing", "create_draft", "multiply_listings"}:
            return self._create_workflow(page, request, automatic, limit)
        if workflow == "delete_drafts":
            return self._delete_all_drafts_workflow(page, request, limit)
        if workflow == "publish_drafts":
            return self._publish_existing_drafts_workflow(page, request, limit)
        if workflow in {"listing_action", "delete_listings", "renew", "relist"}:
            return self._action_workflow(page, request, automatic, limit)
        if workflow == "engagement":
            return self._engagement_workflow(page, request, automatic)
        if workflow == "scrape_listing":
            return self._scrape_workflow(page, request)
        if workflow == "delete_and_relist":
            return self._delete_and_relist_workflow(page, request, automatic, limit)
        return AutomationResult(False, "unsupported", "No runner is registered for this workflow.")

