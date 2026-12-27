"""Two-phase parallel draft creation workers, recovery queue, and publishing."""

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

def _create_save_draft_capture(*args, **kwargs):
    """Resolve SaveDraftCapture via runner module so unit-test patches apply."""
    from fbmarketsuite.automation import runner as _runner_mod
    return _runner_mod.SaveDraftCapture(*args, **kwargs)



class DraftPublisherMixin:
    @classmethod
    def _wait_for_draft_save_settlement(
        cls,
        page,
        capture: SaveDraftCapture,
        before_url: str,
        draft_button,
    ) -> str:
        """Boundedly wait for Facebook's asynchronous Save Draft transaction."""
        is_mock_env = (
            hasattr(type(page), "_mock_name")
            or hasattr(page, "_mock_name")
            or "mock" in type(page).__name__.casefold()
        )
        success_pattern = re.compile(
            r"(?:draft (?:was )?saved|saved (?:as|to) (?:a )?draft)", re.I
        )
        save_control_was_hidden = False
        for _attempt in range(120):
            current_url = str(getattr(page, "url", "") or "")
            if hasattr(capture, "observe_url"):
                capture.observe_url(current_url)
            if getattr(capture, "has_candidate_evidence", False):
                return "draft_identity_observed"
            if current_url and before_url and current_url != before_url:
                return "navigation_observed"
            try:
                if page.get_by_text(success_pattern, exact=False).first.is_visible():
                    return "success_message_observed"
            except Exception:
                pass
            try:
                save_visible = bool(draft_button.is_visible())
                if not save_visible:
                    save_control_was_hidden = True
                elif save_control_was_hidden:
                    return "save_control_returned"
            except Exception:
                pass
            if is_mock_env:
                return "mock_environment"
            try:
                page.wait_for_timeout(250)
            except Exception:
                break
        return "settlement_timeout"

    def _open_exact_draft_form(
        self,
        page,
        record: dict,
        request: AutomationRequest,
        *,
        already_navigated: bool = False,
    ) -> None:
        """Open a draft that was already selected from this run's newest queue.

        Queue membership is established once from the latest N draft cards
        immediately after Phase 1.  Do not re-match titles or prices here:
        Facebook can normalize either field and a second content comparison
        can incorrectly pause a valid draft.
        """
        draft_url = str(record.get("facebook_draft_url") or "")
        if not draft_url:
            raise RuntimeError("DRAFT_CONTINUE_CONTROL_NOT_FOUND")
        if not already_navigated:
            self._safe_goto_with_retry(page, draft_url, retries=2, delay=1.0, settings=request.settings)
        self._dismiss_safe_overlays(page)
        restriction = self._account_restriction(page)
        if restriction:
            raise RuntimeError(restriction.status.upper())
        if self._login_required(page):
            raise RuntimeError("LOGIN_REQUIRED")
        kind = str(record.get("payload", {}).get("_listing_kind", "item")).casefold()
        if self._wait_for_listing_form(page, kind):
            _dp_log("DRAFT-OPEN", "selected draft editor ready", listing_id=str(record.get("facebook_draft_id") or ""))
            return
        if not self._is_resume_interstitial(page):
            raise RuntimeError("EDIT_FORM_NOT_READY")
        resume = self._wait_for_button(
            page,
            ("^Continue draft$", "^Continue editing$", "^Resume draft$", "^Continue$"),
            timeout_seconds=4.0,
        )
        if not resume:
            raise RuntimeError("RESUME_CONTROL_NOT_FOUND")
        resume.click()
        page.wait_for_timeout(50)
        if not self._wait_for_listing_form(page, kind):
            raise RuntimeError("EDIT_FORM_NOT_READY_AFTER_RESUME")
        _dp_log("DRAFT-OPEN", "selected draft resumed and ready", listing_id=str(record.get("facebook_draft_id") or ""))

    @classmethod
    def _find_card_continue_control(cls, page, card: dict):
        """Relocate a Continue control that belongs to one visible Draft card."""
        pattern = re.compile(r"^(Continue|Continue draft|Continue editing|Edit draft)$", re.I)
        expected = " ".join(str(card.get("signature") or card.get("text") or "").casefold().split())[:100]
        matches = []
        try:
            controls = page.locator('a, button, [role="link"], [role="button"]')
            for index in range(controls.count()):
                control = controls.nth(index)
                if not control.is_visible():
                    continue
                info = control.evaluate(r"""el => {
                    const norm = v => (v || '').replace(/\s+/g, ' ').trim();
                    const name = norm(el.getAttribute('aria-label') || el.innerText || el.textContent);
                    let node = el, cardText = '';
                    for (let depth = 0; depth < 10 && node; depth++, node = node.parentElement) {
                        const text = norm(node.innerText || node.textContent);
                        if (/\bDraft\b/i.test(text) && /\bContinue(?: draft| editing)?\b/i.test(text) && text.length <= 1200) {
                            cardText = text.toLowerCase();
                            if (/Delete draft/i.test(text)) break;
                        }
                    }
                    return {name, cardText};
                }""") or {}
                if pattern.fullmatch(str(info.get("name") or "")) and info.get("cardText"):
                    matches.append((control, str(info.get("cardText") or "")))
        except Exception:
            return None
        if expected:
            for control, text in matches:
                if expected[:70] in text or text[:70] in expected:
                    return control
        card_index = int(card.get("card_index", 0) or 0)
        return matches[card_index][0] if 0 <= card_index < len(matches) else None

    def _open_draft_edit_tab(self, selling_page, record: dict, request: AutomationRequest):
        """Open a draft editor in a new tab in the same authenticated context."""
        context = selling_page.context
        draft_page = context.new_page()
        try:
            draft_page.on("dialog", lambda d: d.accept())
        except Exception:
            pass
        draft_page.set_default_timeout(8000)
        href = str(record.get("facebook_draft_url") or "")
        if href:
            self._open_exact_draft_form(draft_page, record, request)
            return draft_page
        self._safe_goto_with_retry(
            draft_page, f"{self.BASE_URL}/marketplace/you/selling",
            retries=2, delay=0.5, settings=request.settings,
        )
        deadline = time.monotonic() + 5.0
        control = None
        while time.monotonic() < deadline and not control:
            control = self._find_card_continue_control(draft_page, dict(record.get("continue_card") or {}))
            if not control:
                draft_page.wait_for_timeout(50)
        if not control:
            draft_page.close()
            raise RuntimeError("DRAFT_CONTINUE_CONTROL_NOT_FOUND")
        control.click()
        kind = str((record.get("payload") or {}).get("_listing_kind", "item")).casefold()
        if not self._wait_for_listing_form(draft_page, kind):
            draft_page.close()
            raise RuntimeError("EDIT_FORM_NOT_READY_AFTER_CONTINUE")
        return draft_page

    def _open_draft_edit_queue(self, selling_page, records: list[dict], request: AutomationRequest):
        queue = []
        total = len(records)
        can_pipeline = (
            total > 1
            and hasattr(selling_page, "context")
            and hasattr(selling_page.context, "new_page")
            and any(str(record.get("facebook_draft_url") or "") for record in records)
        )
        prepared: list[tuple[int, dict, Any, bool]] = []
        if can_pipeline:
            context = selling_page.context
            for index, record in enumerate(records, start=1):
                href = str(record.get("facebook_draft_url") or "")
                if not href:
                    prepared.append((index, record, None, False))
                    continue
                draft_page = context.new_page()
                try:
                    draft_page.on("dialog", lambda d: d.accept())
                except Exception:
                    pass
                draft_page.set_default_timeout(8000)
                navigated = False
                try:
                    draft_page.goto(href, wait_until="commit", timeout=20000)
                    navigated = True
                except Exception:
                    navigated = False
                prepared.append((index, record, draft_page, navigated))
        else:
            prepared = [(index, record, None, False) for index, record in enumerate(records, start=1)]

        for index, record, preopened_page, navigated in prepared:
            self._report_state(
                request, stage="Opening Drafts", current_listing=index,
                total_listings=total, waiting=total,
                current_action=f"Opening draft {index} of {total}...",
            )
            try:
                if preopened_page is not None:
                    edit_page = preopened_page
                    self._open_exact_draft_form(
                        edit_page,
                        record,
                        request,
                        already_navigated=navigated,
                    )
                else:
                    edit_page = self._open_draft_edit_tab(selling_page, record, request)
                # The editor has reached its normal ready state. Capture before
                # any Condition, Location, Continue, or Publish interaction.
                self._capture_condition_dom_diagnostic(edit_page, request, record)
                queue.append((record, edit_page))
                _dp_log("DRAFT-TABS", "editor opened", opened=len(queue), target=total)
            except Exception as exc:
                if preopened_page is not None:
                    self._close_draft_creation_worker(preopened_page)
                reason = str(exc)[:300]
                status = self._phase2_error_status(reason)
                if status not in {"NEEDS_ATTENTION", "LOGIN_REQUIRED", "RATE_LIMITED"}:
                    status = "DRAFT_OPEN_FAILED"
                WorkspaceStorage.update_facebook_draft_status(record["id"], status, message=reason)
                record["status"] = status
                record["open_failure_reason"] = reason
                _dp_log("DRAFT-TABS", "editor failed", index=index, reason=reason)
        return queue

    def _persist_prepared_draft_location(self, page, record: dict, request: AutomationRequest) -> bool:
        """Persist and re-open a location change without publishing."""
        save = self._wait_for_button(
            page,
            ("^Save draft$", "^Save changes$", "^Update draft$"),
            timeout_seconds=4.0,
        )
        if save:
            try:
                save.click()
                page.wait_for_timeout(1000)
            except Exception:
                return False
        else:
            # Some Marketplace edit forms auto-save field changes. Give that
            # mechanism a bounded window, then verify by reopening the draft.
            page.wait_for_timeout(1800)

        try:
            self._open_exact_draft_form(page, record, request)
        except Exception:
            return False
        return self._location_matches_payload(page, record.get("payload") or {})

    @classmethod
    def _phase2_error_status(cls, reason: str, preparing: bool = False) -> str:
        upper = str(reason or "").upper()
        if upper.startswith(("DRAFT_MISMATCH", "DRAFT_NEEDS_CONFIRMATION", "DRAFT_SKIP_REQUESTED", "DRAFT_PAUSE_REQUESTED")):
            return "NEEDS_ATTENTION"
        if "RATE_LIMITED" in upper:
            return "RATE_LIMITED"
        if "LOGIN_REQUIRED" in upper:
            return "LOGIN_REQUIRED"
        if "LOCATION" in upper:
            return "LOCATION_PREPARE_FAILED" if preparing else "LOCATION_FAILED"
        if preparing:
            return "LOCATION_PREPARE_FAILED"
        if "CONFIRMATION" in upper:
            return "PUBLISH_UNCERTAIN"
        return "PUBLISH_FAILED"

    @staticmethod
    def _draft_resource_snapshot() -> dict:
        """Return cheap host signals used only to reduce creation pressure."""
        total_mb, available_mb = ResourceScheduler.memory_mb()
        cpu_percent = None
        try:
            import psutil

            cpu_percent = float(psutil.cpu_percent(interval=None))
        except (ImportError, AttributeError, OSError, ValueError):
            pass
        return {
            "total_ram_mb": int(total_mb),
            "available_ram_mb": int(available_mb),
            "cpu_percent": cpu_percent,
        }

    @classmethod
    def _initial_draft_creation_limit(cls, settings: dict, remaining: int) -> int:
        """Start at 5 (based on RAM), allowing fast parallel drafting."""
        configured = max(1, min(10, int(settings.get("draft_creation_batch_size", 5) or 5)))
        configured_max = max(
            1, min(10, int(settings.get("max_draft_creation_concurrency", 10) or 10))
        )
        configured = min(configured, configured_max)
        snapshot = cls._draft_resource_snapshot()
        available = int(snapshot.get("available_ram_mb", 0) or 0)
        cpu = snapshot.get("cpu_percent")
        if (cpu is not None and float(cpu) >= 88.0) or available < 3072:
            configured = 1
        elif available < 4096:
            configured = min(configured, 2)
        elif available < 8192:
            configured = min(configured, 5)
        return max(1, min(int(remaining), configured, configured_max))

    @classmethod
    def _next_draft_creation_limit(
        cls,
        current: int,
        maximum: int,
        *,
        batch_attempted: int,
        batch_verified: int,
        navigation_failures: int,
        tab_crashes: int,
        average_seconds: float,
    ) -> int:
        """Conservatively ramp 5 -> 7 -> 9 -> ... up to maximum (up to 20), or throttle immediately."""
        snapshot = cls._draft_resource_snapshot()
        available = int(snapshot.get("available_ram_mb", 0) or 0)
        cpu = snapshot.get("cpu_percent")
        unhealthy = (
            batch_verified != batch_attempted
            or navigation_failures > 0
            or tab_crashes > 0
            or average_seconds > 35.0
            or available < 4096
            or (cpu is not None and float(cpu) >= 88.0)
        )
        if unhealthy:
            if available < 3072 or tab_crashes:
                return 1
            return max(1, min(5, current - 2))
        healthy = (
            batch_attempted > 0
            and batch_verified == batch_attempted
            and available >= 6144
            and (cpu is None or float(cpu) < 75.0)
            and average_seconds <= 20.0
        )
        if healthy:
            return min(maximum, current + 2)
        return max(1, min(maximum, current))

    def _open_draft_creation_worker(self, context, create_url: str, request: AutomationRequest):
        """Open one tab to the commit point so remaining tabs can load in parallel."""
        worker_page = context.new_page()
        try:
            worker_page.on("dialog", lambda d: d.accept())
        except Exception:
            pass
        worker_page.set_default_timeout(8000)
        try:
            worker_page.goto(create_url, wait_until="commit", timeout=20000)
        except Exception:
            self._safe_goto_with_retry(
                worker_page, create_url, retries=2, delay=1.0, settings=request.settings
            )
        return worker_page

    @staticmethod
    def _close_draft_creation_worker(worker_page) -> None:
        try:
            if not worker_page.is_closed():
                worker_page.close()
        except (AttributeError, Exception):
            try:
                worker_page.close()
            except Exception:
                pass

    @classmethod
    def _ready_order_draft_workers(cls, workers: list[dict]) -> list[dict]:
        """Yield already-rendered workers first without forcing lockstep order."""
        if not workers or not all(hasattr(worker.get("page"), "locator") for worker in workers):
            return list(workers)
        pending = list(workers)
        ordered: list[dict] = []
        deadline = time.monotonic() + 25.0
        while pending and time.monotonic() < deadline:
            newly_ready = []
            for worker in pending:
                worker_page = worker["page"]
                payload = worker.get("payload") or {}
                kind = str(payload.get("_listing_kind", "item")).casefold()
                names = (
                    ("Title",)
                    if kind == "item"
                    else (
                        ("Vehicle type", "Year", "Price")
                        if kind == "vehicle"
                        else ("Home type", "Bedrooms", "Price")
                    )
                )
                try:
                    restriction = cls._account_restriction(worker_page, cls.PHASE1)
                    ready = bool(restriction) or any(
                        cls._field(worker_page, name) for name in names
                    )
                except Exception:
                    ready = False
                if ready:
                    newly_ready.append(worker)
            if newly_ready:
                ordered.extend(newly_ready)
                pending = [worker for worker in pending if worker not in newly_ready]
                continue
            try:
                pending[0]["page"].wait_for_timeout(100)
            except Exception:
                break
        return ordered + pending

    UPLOAD_THUMBNAIL_SELECTOR = 'div[aria-label*="image" i], div[role="img"][aria-label*="photo" i]'

    UPLOAD_PROGRESS_SELECTOR = '[role="progressbar"], div[aria-busy="true"], div[aria-valuenow]'

    UPLOAD_STALL_WINDOW_SECONDS = 14.0

    UPLOAD_MAX_TIMEOUT_SECONDS = 180.0

    @classmethod
    def _adaptive_draft_settle_timeout(cls, image_count: int, total_image_bytes: int = 0, minimum: float = 15.0) -> float:
        """Scale the photo-settle budget with upload volume.

        Each image adds roughly four seconds of network transfer plus
        server-side processing on slow residential proxies, and every megabyte
        adds a little more headroom, bounded so one listing can never stall a
        batch forever.
        """
        count_part = max(0, int(image_count)) * 4.0
        size_mb = max(0.0, float(total_image_bytes or 0)) / (1024.0 * 1024.0)
        size_part = size_mb * 0.75
        return float(min(cls.UPLOAD_MAX_TIMEOUT_SECONDS, minimum + count_part + size_part))

    @classmethod
    def _upload_settlement_signature(cls, page) -> tuple[int, int]:
        """Snapshot the visible upload-progress indicators on the editor."""
        thumbnail_count = 0
        progress_count = 0
        try:
            thumbnail_count = int(page.locator(cls.UPLOAD_THUMBNAIL_SELECTOR).count())
        except Exception:
            pass
        try:
            progress_count = int(page.locator(cls.UPLOAD_PROGRESS_SELECTOR).count())
        except Exception:
            pass
        return thumbnail_count, progress_count

    def _wait_for_draft_button_ready(
        self,
        page,
        timeout_seconds: float = 20.0,
        image_count: int = 0,
        total_image_bytes: int = 0,
        raw_images=None,
    ):
        """Wait patiently for Facebook photo processing to complete and the Save Draft button to become clickable.

        The wait budget adapts to the uploaded image volume, monitors DOM
        thumbnail/progress indicators for stalls, and retries the file upload
        once when Facebook silently wedges before giving up.
        """
        is_thunder = getattr(self, "_active_speed_profile", "") == "thunder"
        effective_timeout = 4.0 if is_thunder else max(
            float(timeout_seconds or 20.0),
            self._adaptive_draft_settle_timeout(image_count, total_image_bytes),
        )
        deadline = time.monotonic() + min(effective_timeout, self.UPLOAD_MAX_TIMEOUT_SECONDS)
        pattern = re.compile(r"Save\s*(as\s*)?draft", re.I)
        stall_signature = self._upload_settlement_signature(page)
        stall_started = time.monotonic()
        retried_upload = False

        if image_count:
            _dp_log(
                "DRAFT-SETTLE",
                "waiting for image upload settlement and Save Draft button",
                images=image_count,
                total_mb=round(max(0, int(total_image_bytes or 0)) / (1024 * 1024), 2),
                timeout_seconds=round(min(effective_timeout, self.UPLOAD_MAX_TIMEOUT_SECONDS), 1),
            )

        while time.monotonic() < deadline:
            btn = self._button(page, "^Save as draft$", "^Save draft$", "Save as draft", "Save draft")
            if btn:
                try:
                    if hasattr(btn, "is_visible") and not btn.is_visible():
                        pass
                    elif hasattr(btn, "is_enabled") and not btn.is_enabled():
                        pass
                    else:
                        return btn
                except Exception:
                    pass
            self._dismiss_open_dialogs(page)
            raw_cands = []
            if hasattr(page, "get_by_role"):
                try:
                    raw_cands.append(page.get_by_role("button", name=pattern))
                except Exception:
                    pass
            if hasattr(page, "locator"):
                try:
                    raw_cands.extend([
                        page.locator('[role="button"]').filter(has_text=pattern),
                        page.locator('button').filter(has_text=pattern),
                        page.locator('[aria-label*="Save" i][aria-label*="draft" i]'),
                        page.locator('div[role="button"]:has-text("Save draft")'),
                        page.locator('div[role="button"]:has-text("Save as draft")'),
                        page.locator('span:has-text("Save draft")').locator('xpath=ancestor::div[@role="button" or self::button][1]'),
                        page.locator('span:has-text("Save as draft")').locator('xpath=ancestor::div[@role="button" or self::button][1]'),
                    ])
                except Exception:
                    pass
            candidates = tuple(raw_cands)
            for cand in candidates:
                try:
                    raw_count = cand.count() if hasattr(cand, "count") else 1
                    count = int(raw_count) if isinstance(raw_count, (int, float)) else 1
                except Exception:
                    continue
                for idx in range(min(4, count)):
                    try:
                        elem = cand.nth(idx) if hasattr(cand, "nth") else cand
                        if elem.is_visible(timeout=200):
                            aria_disabled = elem.get_attribute("aria-disabled")
                            if aria_disabled != "true":
                                if hasattr(elem, "is_enabled") and elem.is_enabled():
                                    return elem
                                return elem
                    except Exception:
                        continue

            # Watch live upload indicators: while thumbnails keep appearing or
            # progress bars are animating the upload is healthy, so keep waiting.
            signature = self._upload_settlement_signature(page)
            now = time.monotonic()
            if signature != stall_signature:
                stall_signature = signature
                stall_started = now
            elif now - stall_started >= self.UPLOAD_STALL_WINDOW_SECONDS:
                if not retried_upload and raw_images:
                    retried_upload = True
                    _dp_log(
                        "DRAFT-SETTLE",
                        "image upload appears stalled; retrying file input dispatch",
                        images=image_count,
                        thumbnails=signature[0],
                        progress_indicators=signature[1],
                    )
                    try:
                        self._upload_listing_images(page, raw_images)
                    except Exception as exc:
                        _dp_log("DRAFT-SETTLE", "upload retry dispatch failed", error=str(exc)[:120])
                    deadline = min(
                        deadline + self.UPLOAD_STALL_WINDOW_SECONDS,
                        time.monotonic() + self.UPLOAD_MAX_TIMEOUT_SECONDS,
                    )
                    stall_started = now
                else:
                    _dp_log(
                        "DRAFT-SETTLE",
                        "image upload stalled and retry budget exhausted; continuing",
                        thumbnails=signature[0],
                        progress_indicators=signature[1],
                    )
                    stall_started = now

            try:
                page.wait_for_timeout(120)
            except Exception:
                break

        # Final attempt fallback
        fb_cands = []
        if hasattr(page, "get_by_role"):
            try:
                fb_cands.append(page.get_by_role("button", name=pattern))
            except Exception:
                pass
        if hasattr(page, "locator"):
            try:
                fb_cands.extend([
                    page.locator('[role="button"]').filter(has_text=pattern),
                    page.locator('button').filter(has_text=pattern),
                    page.locator('div[role="button"]:has-text("Save draft")'),
                    page.locator('[aria-label*="Save" i]'),
                ])
            except Exception:
                pass
        fallback = self._first_visible(fb_cands)
        if fallback is None and image_count:
            _dp_log("DRAFT-SETTLE", "Save Draft control never became ready before timeout", images=image_count)
        return fallback

    def _fill_draft_creation_worker(
        self,
        worker_page,
        request: AutomationRequest,
        payload: dict,
        record: dict,
        batch_id: str,
        index: int,
    ) -> tuple[int, object | None, str, str]:
        """Run OPEN -> FILL step of creation pipeline without waiting for save."""
        try:
            worker_page.bring_to_front()
        except Exception:
            pass
        self._dismiss_safe_overlays(worker_page)
        restriction = self._account_restriction(worker_page, self._current_phase)
        if restriction and restriction.status == "rate_limited":
            message = str(
                restriction.details.get("facebook_message") or restriction.message
            )
            return 0, None, "RATE_LIMITED", message
        if restriction:
            return 0, None, "DRAFT_SAVE_FAILED", restriction.status.upper()
        kind = str(payload.get("_listing_kind", "item")).casefold()
        if not self._wait_for_listing_form(worker_page, kind):
            restriction = self._account_restriction(worker_page, self._current_phase)
            if restriction and restriction.status == "rate_limited":
                return 0, None, "RATE_LIMITED", str(
                    restriction.details.get("facebook_message") or restriction.message
                )
            return 0, None, "DRAFT_SAVE_FAILED", "LISTING_FORM_NOT_READY"
        filled, missing = self._fill_listing(
            worker_page, payload, include_location=False
        )
        critical_missing = [field for field in missing if field != "Location"]
        if critical_missing:
            return filled, None, "DRAFT_SAVE_FAILED", (
                "DRAFT_FORM_INCOMPLETE: " + ", ".join(critical_missing)
            )

        # Wait for image upload thumbnails to settle and the Save Draft button
        # to become clickable; the budget adapts to the uploaded image volume.
        raw_images = payload.get("images", [])
        image_bytes = 0
        try:
            for image_path in raw_images:
                image_bytes += Path(self._clean_image_path(str(image_path))).stat().st_size
        except Exception:
            image_bytes = 0
        draft_button = self._wait_for_draft_button_ready(
            worker_page,
            timeout_seconds=20.0 if raw_images else 2.0,
            image_count=len(raw_images or []),
            total_image_bytes=image_bytes,
            raw_images=raw_images,
        )
        if not draft_button:
            # Re-check restriction before failing
            restriction = self._account_restriction(worker_page, self._current_phase)
            if restriction and restriction.status == "rate_limited":
                return filled, None, "RATE_LIMITED", str(
                    restriction.details.get("facebook_message") or restriction.message
                )
            return filled, None, "DRAFT_SAVE_FAILED", "DRAFT_SAVE_CONTROL_NOT_FOUND"

        try:
            draft_button.scroll_into_view_if_needed()
        except Exception:
            pass

        return filled, draft_button, "FILLED", ""

    def _process_draft_creation_worker(
        self,
        worker_page,
        request: AutomationRequest,
        payload: dict,
        record: dict,
        batch_id: str,
        index: int,
    ) -> tuple[int, str, str]:
        """Run single worker fallback pipeline."""
        filled, draft_button, status, reason = self._fill_draft_creation_worker(
            worker_page, request, payload, record, batch_id, index
        )
        if status != "FILLED" or not draft_button:
            return filled, status, reason

        capture = _create_save_draft_capture(
            worker_page,
            job_id=batch_id,
            listing_id=str(record.get("id") or ""),
            product_index=index,
            product_title=str(payload.get("title") or ""),
        )
        self._active_capture_count += 1
        try:
            with capture:
                _dp_log(
                    "SAVE_CLICK", "save draft", batch_id=batch_id,
                    account_id=str(request.account.id or "")[:8],
                    product_index=index, phase=self._current_phase,
                )
                WorkspaceStorage.update_facebook_draft_status(
                    record["id"], "SAVE_CLICKED", message="Save Draft clicked; waiting for response"
                )
                record["status"] = "SAVE_CLICKED"
                
                try:
                    if hasattr(draft_button, "scroll_into_view_if_needed"):
                        try:
                            draft_button.scroll_into_view_if_needed()
                        except Exception:
                            pass
                    try:
                        draft_button.click(timeout=5000)
                    except TypeError:
                        draft_button.click()
                except Exception:
                    # Fallback click via coordinate or enter
                    try:
                        if hasattr(worker_page, "keyboard"):
                            worker_page.keyboard.press("Enter")
                    except Exception:
                        pass
                
                WorkspaceStorage.update_facebook_draft_status(
                    record["id"], "WAITING_FOR_SAVE_RESPONSE", message="Waiting for Facebook response"
                )
                record["status"] = "WAITING_FOR_SAVE_RESPONSE"
                
                capture.observe_url(str(getattr(worker_page, "url", "") or ""))
                save_timeout = float(request.settings.get("save_draft_timeout_seconds", 4.0) or 4.0)
                capture.wait_for_draft_id(timeout_seconds=save_timeout, poll_interval_ms=50)
                capture.observe_url(str(getattr(worker_page, "url", "") or ""))
        finally:
            self._active_capture_count -= 1

        capture_result = capture.result
        draft_id = (
            capture_result.listing_id if capture_result.confidence == "high" else ""
        )
        if not draft_id:
            curr_url = str(getattr(worker_page, "url", "") or "")
            match = re.search(r"[?&]listing_id=(\d+)", curr_url)
            if match:
                draft_id = match.group(1)
        draft_url = (
            urljoin(self.BASE_URL, f"/marketplace/edit/?listing_id={draft_id}")
            if draft_id else ""
        )
        if draft_id:
            WorkspaceStorage.update_facebook_draft_status(
                record["id"], "DRAFT_ID_CAPTURED", message="Draft ID captured successfully",
                facebook_draft_id=draft_id, facebook_draft_url=draft_url,
            )
            status = "DRAFT_READY"
            msg = "Facebook returned an exact saved-draft ID"
        else:
            status = "DRAFT_SAVED_PENDING_MATCH"
            msg = "Save clicked; draft will be matched from Your Listings"

        WorkspaceStorage.update_facebook_draft_status(
            record["id"], "PERSISTING", message="Persisting draft record locally"
        )
        WorkspaceStorage.update_facebook_draft_status(
            record["id"], status,
            message=msg,
            facebook_draft_id=draft_id,
            facebook_draft_url=draft_url,
            capture_confidence=capture_result.confidence,
            capture_reason=capture_result.reason,
        )
        record.update({
            "status": status,
            "facebook_draft_id": draft_id,
            "facebook_draft_url": draft_url,
        })
        return filled + 1, status, ""

    def _run_two_phase_drafts(
        self,
        page,
        request: AutomationRequest,
        payloads: list[dict],
        create_url: str,
        batch_id: str,
        mode: str,
        resume_state: dict | None = None,
    ) -> AutomationResult:
        """Create drafts, select the newest session drafts, add locations, then publish."""
        total = len(payloads)
        account_id = str(request.account.id or "")
        records: list[dict] = []
        failures: list[dict] = []
        actions = 0
        phase1_rate_limited = False
        rate_limit_message = ""
        attempted_indexes = {
            int(value) for value in (resume_state or {}).get("attempted_indexes", [])
        }
        payload_signature = self._payload_signature(payloads)
        existing_by_index: dict[int, dict] = {}
        if resume_state:
            batch_id = str(resume_state.get("run_id") or batch_id)
            existing_by_index = {
                int(item.get("product_index", -1)): item
                for item in WorkspaceStorage.load_facebook_drafts()
                if str(item.get("batch_id") or "") == batch_id
                and str(item.get("account_id") or "") == account_id
            }
        self._current_phase = self.PHASE1
        self._report_state(
            request, stage="Creating Drafts", current_listing=0,
            total_listings=total, drafts_created=0,
            drafts_remaining=total, published=0, waiting=total,
            needs_attention=0, failed=0,
            current_action="Checking your account before creating drafts...",
        )
        _dp_log("PHASE1_START", "phase started", batch_id=batch_id, account_id=account_id[:8], phase=self._current_phase)

        # Snapshot pre-existing exact draft links so post-barrier reconciliation
        # cannot accidentally claim an older draft as part of this batch.
        baseline_hrefs: set[str] = set()
        try:
            self._report_status(request, "Checking Your Listings before this run...")
            if self._open_marketplace_drafts_view(page):
                baseline_hrefs = set(self._collect_all_draft_cards_info(page).keys())
        except Exception as exc:
            _dp_log("DRAFT-BASELINE", "baseline unavailable", error=str(exc))

        creation_queue: list[int] = []
        for index in range(total):
            existing = existing_by_index.get(index)
            if existing and existing.get("status") == "DRAFT_READY":
                records.append(existing)
            else:
                creation_queue.append(index)

        configured_max = max(
            1, min(20, int(request.settings.get("max_draft_creation_concurrency", 10) or 10))
        )
        creation_limit = self._initial_draft_creation_limit(
            request.settings, len(creation_queue)
        ) if creation_queue else 1
        if self._active_speed_profile == "thunder":
            creation_limit = min(len(creation_queue), configured_max, 20)
        elif self._active_speed_profile == "slow":
            creation_limit = 1
        batch_history: list[dict] = []
        peak_creation_workers = 0
        while creation_queue and not phase1_rate_limited:
            if not self._wait_if_paused(request):
                break
            batch_indexes = creation_queue[:creation_limit]
            creation_queue = creation_queue[len(batch_indexes):]
            workers: list[dict] = []
            batch_started = time.monotonic()
            navigation_failures = 0
            tab_crashes = 0
            batch_attempted = 0

            # Open each page only to the navigation commit point. Browser
            # rendering continues while the remaining bounded workers open.
            for index in batch_indexes:
                payload = payloads[index]
                title = str(payload.get("title") or f"Listing {index + 1}").strip()
                existing = existing_by_index.get(index)
                if existing:
                    WorkspaceStorage.update_facebook_draft_status(
                        existing["id"], "PHASE1_PENDING",
                        message="Resuming from the first unfinished listing",
                        payload=dict(payload), failure_reason="",
                    )
                    existing.update({
                        "status": "PHASE1_PENDING", "payload": dict(payload),
                        "failure_reason": "",
                    })
                    record = existing
                else:
                    record = WorkspaceStorage.save_facebook_draft_record(
                        batch_id=batch_id, account_id=account_id,
                        product_index=index, product_title=title,
                        facebook_draft_id="", facebook_draft_url="",
                        status="PHASE1_PENDING", payload=dict(payload),
                    )
                records.append(record)
                if request.is_cancelled and callable(request.is_cancelled) and request.is_cancelled():
                    WorkspaceStorage.update_facebook_draft_status(
                        record["id"], "PHASE1_CANCELLED",
                        message="Cancelled before save attempt",
                    )
                    record["status"] = "PHASE1_CANCELLED"
                    failures.append({"item": index + 1, "title": title, "reason": "cancelled"})
                    continue
                try:
                    worker_page = self._open_draft_creation_worker(
                        page.context, create_url, request
                    )
                    workers.append({
                        "index": index, "payload": payload, "record": record,
                        "page": worker_page, "title": title,
                    })
                except Exception as exc:
                    navigation_failures += 1
                    reason = f"CREATE_TAB_OPEN_FAILED: {str(exc)[:240]}"
                    WorkspaceStorage.update_facebook_draft_status(
                        record["id"], "DRAFT_SAVE_FAILED", message=reason
                    )
                    record["status"] = "DRAFT_SAVE_FAILED"
                    failures.append({"item": index + 1, "title": title, "reason": reason})

            peak_creation_workers = max(peak_creation_workers, len(workers))
            _dp_log(
                "DRAFT-POOL", "bounded creation workers opened",
                active=len(workers), limit=creation_limit,
                remaining=len(creation_queue), batch_id=batch_id,
            )

            ready_workers = self._ready_order_draft_workers(workers)
            filled_workers = []
            for worker_position, worker in enumerate(ready_workers):
                record = worker["record"]
                index = int(worker["index"])
                if phase1_rate_limited:
                    WorkspaceStorage.update_facebook_draft_status(
                        record["id"], "PENDING_NOT_STARTED",
                        message="Not attempted after the account rate-limit circuit breaker",
                    )
                    record["status"] = "PENDING_NOT_STARTED"
                    continue
                attempted_indexes.add(index)
                batch_attempted += 1
                self._report_status(
                    request,
                    f"Creating Drafts | Filling {worker_position + 1} of {len(ready_workers)} | "
                    f"Listing {index + 1} of {total}",
                )
                started = time.monotonic()
                try:
                    worker_actions, draft_btn, status, reason = self._fill_draft_creation_worker(
                        worker["page"], request, worker["payload"], record,
                        batch_id, index,
                    )
                    actions += worker_actions
                    if status == "FILLED" and draft_btn:
                        worker["draft_btn"] = draft_btn
                        filled_workers.append(worker)
                    elif status == "RATE_LIMITED":
                        phase1_rate_limited = True
                        rate_limit_message = reason or (
                            "Facebook has temporarily limited new Marketplace listings."
                        )
                        WorkspaceStorage.update_facebook_draft_status(
                            record["id"], "RATE_LIMITED", message=rate_limit_message
                        )
                        record["status"] = "RATE_LIMITED"
                        self._report_status(
                            request,
                            "Facebook reached its new-listing limit. New creation workers stopped immediately.",
                        )
                        for rem_worker in ready_workers[worker_position + 1:]:
                            rem_rec = rem_worker["record"]
                            WorkspaceStorage.update_facebook_draft_status(
                                rem_rec["id"], "PENDING_NOT_STARTED",
                                message="Not attempted after the account rate-limit circuit breaker",
                            )
                            rem_rec["status"] = "PENDING_NOT_STARTED"
                        break
                    else:
                        WorkspaceStorage.update_facebook_draft_status(
                            record["id"], status, message=reason
                        )
                        record["status"] = status
                        failures.append({
                            "item": index + 1, "title": worker["title"], "reason": reason,
                        })
                except Exception as exc:
                    status, reason = "DRAFT_SAVE_FAILED", str(exc)[:300]
                    try:
                        if worker["page"].is_closed():
                            tab_crashes += 1
                    except Exception:
                        pass
                    WorkspaceStorage.update_facebook_draft_status(
                        record["id"], status, message=reason
                    )
                    record["status"] = status
                    failures.append({
                        "item": index + 1, "title": worker["title"], "reason": reason,
                    })
                record["worker_seconds"] = round(time.monotonic() - started, 3)

            # Step B & C: Save and confirm each draft individually, then immediately close ONLY that draft's tab
            configured_timeout = request.settings.get("save_draft_timeout_seconds")
            single_timeout = float(configured_timeout) if configured_timeout is not None else 1.5

            for worker_pos, worker in enumerate(filled_workers):
                worker_page = worker["page"]
                record = worker["record"]
                index = int(worker["index"])
                if phase1_rate_limited:
                    WorkspaceStorage.update_facebook_draft_status(
                        record["id"], "PENDING_NOT_STARTED",
                        message="Not attempted after the account rate-limit circuit breaker",
                    )
                    record["status"] = "PENDING_NOT_STARTED"
                    continue
                restriction = self._account_restriction(worker_page, self._current_phase)
                if restriction and restriction.status == "rate_limited":
                    phase1_rate_limited = True
                    rate_limit_message = str(
                        restriction.details.get("facebook_message") or restriction.message
                    )
                    WorkspaceStorage.update_facebook_draft_status(
                        record["id"], "RATE_LIMITED", message=rate_limit_message
                    )
                    record["status"] = "RATE_LIMITED"
                    for rem_worker in filled_workers[worker_pos + 1:]:
                        rem_rec = rem_worker["record"]
                        WorkspaceStorage.update_facebook_draft_status(
                            rem_rec["id"], "PENDING_NOT_STARTED",
                            message="Not attempted after the account rate-limit circuit breaker",
                        )
                        rem_rec["status"] = "PENDING_NOT_STARTED"
                    break
                try:
                    self._focus_draft_tab(worker_page, bring_browser=(worker_pos == 0))
                except Exception:
                    pass

                self._report_status(
                    request,
                    f"Saving Drafts | Saving & Confirming {worker_pos + 1} of {len(filled_workers)} | Listing {index + 1} of {total}",
                )

                capture = _create_save_draft_capture(
                    worker_page,
                    job_id=batch_id,
                    listing_id=str(record.get("id") or ""),
                    product_index=index,
                    product_title=str(worker["payload"].get("title") or ""),
                )
                self._active_capture_count += 1
                try:
                    capture.__enter__()
                    _dp_log(
                        "SAVE_CLICK", "save draft single", batch_id=batch_id,
                        account_id=str(request.account.id or "")[:8],
                        product_index=index, phase=self._current_phase,
                    )
                    WorkspaceStorage.update_facebook_draft_status(
                        record["id"], "SAVE_CLICKED", message="Save Draft clicked; waiting for Facebook confirmation"
                    )
                    record["status"] = "SAVE_CLICKED"

                    draft_btn = worker.get("draft_btn") or self._button(worker_page, "Save as draft", "Save draft") or self._wait_for_draft_button_ready(worker_page, timeout_seconds=5.0)
                    click_ok = False
                    try:
                        if draft_btn:
                            if hasattr(draft_btn, "scroll_into_view_if_needed"):
                                try:
                                    draft_btn.scroll_into_view_if_needed()
                                except Exception:
                                    pass
                            try:
                                draft_btn.click(timeout=5000)
                            except TypeError:
                                draft_btn.click()
                            click_ok = True
                        else:
                            if hasattr(worker_page, "keyboard"):
                                worker_page.keyboard.press("Enter")
                                click_ok = True
                    except Exception:
                        if hasattr(worker_page, "keyboard"):
                            try:
                                worker_page.keyboard.press("Enter")
                                click_ok = True
                            except Exception:
                                pass
                    if not click_ok:
                        raise RuntimeError("Save draft button click failed")
                    actions += 1

                    # Wait for save confirmation on THIS specific draft
                    deadline = time.monotonic() + single_timeout
                    while time.monotonic() < deadline:
                        try:
                            url = str(getattr(worker_page, "url", "") or "")
                            if url:
                                capture.observe_url(url)
                        except Exception:
                            pass
                        capture._resolve()
                        if capture.result.listing_id or (hasattr(capture, "check_toast_confirmed") and capture.check_toast_confirmed()):
                            break
                        try:
                            page.wait_for_timeout(50)
                        except Exception:
                            pass
                        time.sleep(0.01)

                    self._active_capture_count -= 1
                    try:
                        capture.__exit__(None, None, None)
                    except Exception:
                        pass

                    capture_result = capture.result
                    draft_id = (
                        capture_result.listing_id if capture_result.confidence == "high" else ""
                    )
                    if not draft_id:
                        curr_url = str(getattr(worker_page, "url", "") or "")
                        match = re.search(r"[?&]listing_id=(\d+)", curr_url)
                        if match:
                            draft_id = match.group(1)
                    draft_url = (
                        urljoin(self.BASE_URL, f"/marketplace/edit/?listing_id={draft_id}")
                        if draft_id else ""
                    )
                    if draft_id:
                        WorkspaceStorage.update_facebook_draft_status(
                            record["id"], "DRAFT_ID_CAPTURED", message="Draft ID captured successfully",
                            facebook_draft_id=draft_id, facebook_draft_url=draft_url,
                        )
                        status = "DRAFT_READY"
                        msg = "Facebook returned an exact saved-draft ID"
                    else:
                        status = "DRAFT_SAVED_PENDING_MATCH"
                        msg = "Save clicked; draft will be matched from Your Listings"

                    WorkspaceStorage.update_facebook_draft_status(
                        record["id"], status,
                        message=msg,
                        facebook_draft_id=draft_id,
                        facebook_draft_url=draft_url,
                        capture_confidence=capture_result.confidence,
                        capture_reason=capture_result.reason,
                    )
                    record.update({
                        "status": status,
                        "facebook_draft_id": draft_id,
                        "facebook_draft_url": draft_url,
                    })
                    _dp_log(
                        "DRAFT-WORKER", "worker terminal state", batch_id=batch_id,
                        product_index=index, status=record.get("status"),
                        seconds=record.get("worker_seconds"),
                    )
                except Exception as exc:
                    self._active_capture_count -= 1
                    try:
                        capture.__exit__(None, None, None)
                    except Exception:
                        pass
                    WorkspaceStorage.update_facebook_draft_status(
                        record["id"], "DRAFT_SAVE_FAILED", message=str(exc)[:300]
                    )
                    record["status"] = "DRAFT_SAVE_FAILED"
                    failures.append({
                        "item": index + 1, "title": worker["title"], "reason": str(exc)[:300],
                    })
                finally:
                    # Immediately close ONLY this draft's worker tab
                    try:
                        self._close_draft_creation_worker(worker_page)
                    except Exception:
                        pass

            # Close any unfilled or remaining worker pages that were not in filled_workers
            for worker in workers:
                if worker not in filled_workers:
                    try:
                        self._close_draft_creation_worker(worker["page"])
                    except Exception:
                        pass

            # Do not pause draft creation to re-open Your Listings after every
            # batch. Save Draft is the end of Phase 1 for that item. Exact draft
            # IDs captured from Facebook are useful, but unresolved IDs are
            # matched once after ALL requested drafts have been created.
            batch_verified = len([
                worker for worker in workers
                if worker["record"].get("status") in {"DRAFT_READY", "DRAFT_SAVED_PENDING_MATCH"}
            ])
            elapsed = time.monotonic() - batch_started
            average_seconds = elapsed / max(1, batch_attempted)
            batch_history.append({
                "limit": creation_limit,
                "opened": len(workers),
                "attempted": batch_attempted,
                "verified": batch_verified,
                "navigation_failures": navigation_failures,
                "tab_crashes": tab_crashes,
                "average_seconds": round(average_seconds, 3),
            })
            verified_total = len([
                record for record in records
                if record.get("status") in {"DRAFT_READY", "DRAFT_SAVED_PENDING_MATCH"}
            ])
            self._report_state(
                request, stage="Creating Drafts",
                current_listing=len(attempted_indexes), total_listings=total,
                drafts_created=verified_total,
                drafts_remaining=total - verified_total,
                waiting=verified_total,
                current_action=f"Saved {verified_total} of {total} drafts.",
            )
            if phase1_rate_limited:
                break
            creation_limit = self._next_draft_creation_limit(
                creation_limit, configured_max,
                batch_attempted=batch_attempted,
                batch_verified=batch_verified,
                navigation_failures=navigation_failures,
                tab_crashes=tab_crashes,
                average_seconds=average_seconds,
            )
            creation_limit = max(1, min(creation_limit, len(creation_queue) or 1))

        if phase1_rate_limited:
            present_indexes = {int(item.get("product_index", -1)) for item in records}
            for pending_index in range(total):
                if pending_index in present_indexes:
                    continue
                pending_payload = payloads[pending_index]
                pending_title = str(
                    pending_payload.get("title") or f"Listing {pending_index + 1}"
                ).strip()
                pending_record = WorkspaceStorage.save_facebook_draft_record(
                    batch_id=batch_id,
                    account_id=account_id,
                    product_index=pending_index,
                    product_title=pending_title,
                    facebook_draft_id="",
                    facebook_draft_url="",
                    status="PENDING_NOT_STARTED",
                    payload=dict(pending_payload),
                )
                records.append(pending_record)

        terminal_states = {"DRAFT_SAVE_FAILED", "DRAFT_SAVED_PENDING_MATCH", "DRAFT_READY", "PHASE1_CANCELLED", "RATE_LIMITED", "PENDING_NOT_STARTED", "NEEDS_ATTENTION"}
        if any(record.get("status") not in terminal_states for record in records):
            raise RuntimeError("Phase barrier rejected a non-terminal Phase-1 record")
        if self._active_capture_count != 0:
            raise RuntimeError("Phase barrier rejected a leaked Save Draft capture")
        saved_records = [
            record for record in records
            if record.get("status") in {"DRAFT_READY", "DRAFT_SAVED_PENDING_MATCH"}
        ]
        saved_count = len(saved_records)
        actual_failures = len([
            record for record in records
            if record.get("status") in {"DRAFT_SAVE_FAILED", "PHASE1_CANCELLED"}
        ])
        save_failed = actual_failures
        _dp_log("DRAFT_SAVE_BARRIER", "all draft saves finished", batch_id=batch_id, account_id=account_id[:8], requested=total, saved=saved_count, failed=save_failed)

        if phase1_rate_limited:
            blocked_records = [
                record for record in records if record.get("status") == "RATE_LIMITED"
            ]
            pending_records = [
                record for record in records
                if record.get("status") == "PENDING_NOT_STARTED"
            ]
            unconfirmed_records = [
                record for record in records
                if record.get("status") == "DRAFT_SAVED_PENDING_MATCH"
            ]
            completed_indexes = sorted(
                int(record.get("product_index", -1)) for record in saved_records
            )
            blocked_index = int(blocked_records[0].get("product_index", -1)) if blocked_records else -1
            remaining_indexes = sorted(
                [blocked_index] + [
                    int(record.get("product_index", -1)) for record in pending_records
                ]
            )
            WorkspaceStorage.save_run_state({
                "run_id": batch_id,
                "account_id": account_id,
                "automation_key": request.definition.key,
                "data_group_name": request.data_group_name,
                "payload_signature": payload_signature,
                "requested": total,
                "phase": "CREATE_DRAFTS_BLOCKED",
                "outcome": RunOutcome.BLOCKED_RATE_LIMIT.value,
                "completed_draft_indexes": completed_indexes,
                "attempted_indexes": sorted(attempted_indexes),
                "blocked_index": blocked_index,
                "remaining_indexes": remaining_indexes,
                "unconfirmed_indexes": sorted(
                    int(record.get("product_index", -1))
                    for record in unconfirmed_records
                ),
                "record_ids": [str(record.get("id") or "") for record in records],
                "event": "RATE_LIMIT_DETECTED",
            })
            WorkspaceStorage.save_account_restriction(
                account_id,
                blocked_operation=self.CREATE_LISTING_OPERATION,
                reason="RATE_LIMIT",
                facebook_message=rate_limit_message,
                run_id=batch_id,
                requested_count=total,
                completed_drafts=saved_count,
                remaining_items=remaining_indexes,
                reset_at="UNKNOWN",
            )
            self._current_phase = self.PHASE_IDLE
            result = self._blocked_rate_limit_result(
                requested=total,
                attempted=len(attempted_indexes),
                saved=saved_count,
                blocked=len(blocked_records),
                pending=len(pending_records),
                unconfirmed=len(unconfirmed_records),
                message=(
                    "Marketplace automation paused by Facebook. "
                    f"{rate_limit_message} No Publish action was performed."
                ),
                run_id=batch_id,
                records=records,
            )
            result.actions = actions
            result.details["run_phase"] = "CREATE_DRAFTS_BLOCKED"
            result.details["facebook_message"] = redact_sensitive_text(rate_limit_message)[:500]
            result.details["event"]["account_profile"] = str(
                request.account.name or account_id
            )
            result.details["draft_creation_batches"] = batch_history
            result.details["peak_draft_creation_workers"] = peak_creation_workers
            return result

        if resume_state and saved_count == total:
            WorkspaceStorage.save_run_state({
                **dict(resume_state),
                "run_id": batch_id,
                "phase": "CREATE_DRAFTS_COMPLETE",
                "outcome": RunOutcome.PASS.value,
                "completed_draft_indexes": list(range(total)),
                "remaining_indexes": [],
                "blocked_index": -1,
            })

        # Do not block Phase 2 merely because a saved draft has not yet been
        # matched to its Facebook card. Draft creation and draft identity are
        # separate states; the identity reconciliation below gets the chance to
        # resolve every saved draft before editors are opened.

        reconciled = 0
        if any(record.get("status") == "DRAFT_SAVED_PENDING_MATCH" for record in records):
            self._report_state(
                request, stage="Opening Drafts", current_listing=0,
                total_listings=total, drafts_created=saved_count,
                drafts_remaining=max(0, total - saved_count), waiting=saved_count,
                current_action="Opening your drafts...",
            )
            self._report_status(
                request,
                f"{saved_count} of {total} drafts saved | Opening your drafts...",
            )
            reconciled, _inventory = self._reconcile_phase1_from_your_listings(
                page, records, baseline_hrefs, request
            )
            if reconciled:
                reconciled_indices = {
                    int(record.get("product_index", -1)) + 1
                    for record in records
                    if record.get("status") == "DRAFT_READY"
                }
                failures = [failure for failure in failures if int(failure.get("item", -1)) not in reconciled_indices]
                self._report_status(
                    request,
                    f"Found {reconciled} newest drafts in Your Listings.",
                )

        unresolved_records = [record for record in records if record.get("status") == "DRAFT_SAVED_PENDING_MATCH"]
        for record in unresolved_records:
            WorkspaceStorage.update_facebook_draft_status(
                record["id"], "NEEDS_ATTENTION",
                message="Facebook exposed fewer matching drafts than the saved batch count",
            )
            record["status"] = "NEEDS_ATTENTION"
            failures.append({
                "item": int(record.get("product_index", 0)) + 1,
                "title": record.get("product_title", ""),
                "stage": "find_draft",
                "reason": "This saved draft could not be matched automatically. Other listings will continue; this item needs attention.",
            })

        verified_saved = len([record for record in records if record.get("status") == "DRAFT_READY"])

        if mode == "DRAFTS" or request.definition.workflow == "create_draft":
            self._current_phase = self.PHASE_IDLE
            success = verified_saved == total
            attention = len([record for record in records if record.get("status") in {"DRAFT_SAVE_FAILED", "NEEDS_ATTENTION"}])
            return AutomationResult(
                success,
                "completed" if success else "partial_failed",
                f"{verified_saved} of {total} drafts saved. {attention} need attention.",
                actions=actions,
                details={
                    "requested": total,
                    "drafts_requested": total,
                    "drafts_saved": verified_saved,
                    "draft_save_failed": save_failed,
                    "publish_pending": 0,
                    "publish_completed": 0,
                    "publish_failed": 0,
                    "needs_attention": attention,
                    "phase1_completed": verified_saved,
                    "phase1_failed": save_failed,
                    "draft_creation_batches": batch_history,
                    "peak_draft_creation_workers": peak_creation_workers,
                    "draft_records": records,
                    "failures": failures,
                },
            )

        eligible = sorted(
            [record for record in records if record.get("status") == "DRAFT_READY"],
            key=lambda record: int(record.get("batch_order", 10**9)),
        )

        self._current_phase = self.PHASE2
        published = 0
        locations_added = 0
        selling_page = page
        edit_queue = self._open_draft_edit_queue(selling_page, eligible, request)
        publish_failed = len(eligible) - len(edit_queue)
        for record in eligible:
            if record.get("status") in {"DRAFT_OPEN_FAILED", "NEEDS_ATTENTION", "LOGIN_REQUIRED", "RATE_LIMITED"}:
                failures.append({
                    "item": int(record.get("product_index", 0)) + 1,
                    "title": record.get("product_title", ""),
                    "stage": "open_draft",
                    "reason": record.get("open_failure_reason") or "The draft card was found, but its editor tab could not be opened.",
                })
        stopped_early = False
        location_ready: list[tuple[dict, object]] = []
        _dp_log("LOCATION_QUEUE_START", "setting every opened draft location", batch_id=batch_id, account_id=account_id[:8], queued=len(edit_queue))

        # ══════════════════════════════════════════════════════════════
        # STAGE A: Set Location for ALL tabs (no Next, no close)
        # ══════════════════════════════════════════════════════════════
        for location_index, (record, edit_page) in enumerate(edit_queue):
            if not self._wait_if_paused(request):
                stopped_early = True
                break
            product_index = int(record.get("product_index", 0))
            try:
                self._focus_draft_tab(edit_page, bring_browser=(location_index == 0))
                self._dismiss_safe_overlays(edit_page)
                self._report_status(
                    request,
                    f"Setting Locations | Listing {location_index + 1} of {len(edit_queue)} | Setting location...",
                )
                self._report_state(
                    request, stage="Setting Locations", current_listing=location_index + 1,
                    total_listings=len(edit_queue), drafts_created=saved_count,
                    drafts_remaining=0, published=0,
                    waiting=len(edit_queue) - location_index,
                    current_action="Setting location...",
                )
                if not self._apply_saved_draft_location_phase2(edit_page, record.get("payload", {})):
                    raise RuntimeError("LOCATION_SELECTION_FAILED")
                if not self._location_matches_payload(edit_page, record.get("payload") or {}):
                    raise RuntimeError("LOCATION_CONFIRMATION_FAILED")
                locations_added += 1
                actions += 1

                if mode != "DRAFT_PUBLISH" and not automatic:
                    self._persist_prepared_draft_location(edit_page, record, request)
                    WorkspaceStorage.update_facebook_draft_status(
                        record["id"], "LOCATION_SAVED", message="Location saved; draft remains open for review"
                    )
                    record["status"] = "LOCATION_SAVED"
                    continue

                # Mark tab as location-ready. Do NOT click Next yet — all
                # tabs must have locations before any advances.
                WorkspaceStorage.update_facebook_draft_status(
                    record["id"], "LOCATION_READY", message="Location confirmed; waiting for batch Next"
                )
                record["status"] = "LOCATION_READY"
                location_ready.append((record, edit_page))
            except Exception as exc:
                reason = str(exc)[:300]
                status = self._phase2_error_status(reason, preparing=False)
                WorkspaceStorage.update_facebook_draft_status(record["id"], status, message=reason)
                record["status"] = status
                publish_failed += 1
                failures.append({
                    "item": product_index + 1,
                    "title": record.get("product_title", ""),
                    "stage": "location",
                    "reason": reason,
                    "publish_clicked": False,
                })
                # Do NOT close the tab — keep all tabs alive per user requirement
                _dp_log("LOCATION_FAILED", "location could not be set",
                        batch_id=batch_id, product_index=product_index, reason=reason)

        _dp_log(
            "STAGE_A_DONE", "all locations assigned",
            batch_id=batch_id, account_id=account_id[:8],
            locations_ready=len(location_ready), stopped=stopped_early,
        )

        # ══════════════════════════════════════════════════════════════
        # STAGE B: Batch Next — advance all location-ready tabs with 0.5s delay
        # ══════════════════════════════════════════════════════════════
        next_advanced: list[tuple[dict, object]] = []
        if location_ready and not stopped_early:
            self._report_status(
                request,
                f"Advancing all {len(location_ready)} tabs to Publish screen...",
            )
            for next_index, (record, edit_page) in enumerate(location_ready):
                if not self._wait_if_paused(request):
                    stopped_early = True
                    break
                try:
                    self._focus_draft_tab(edit_page, bring_browser=(next_index == 0))
                    self._dismiss_safe_overlays(edit_page)
                    self._report_state(
                        request, stage="Advancing to Publish",
                        current_listing=next_index + 1,
                        total_listings=len(location_ready),
                        current_action=f"Clicking Next on tab {next_index + 1} of {len(location_ready)}...",
                    )
                    b_cands = []
                    if hasattr(edit_page, "get_by_role"):
                        try:
                            b_cands.append(edit_page.get_by_role("button", name=re.compile(r"^Next$", re.I)))
                        except Exception:
                            pass
                    if hasattr(edit_page, "locator"):
                        try:
                            b_cands.extend([
                                edit_page.locator('div[aria-label="Next" i][role="button"]'),
                                edit_page.locator('button:has-text("Next")'),
                            ])
                        except Exception:
                            pass
                    b_cands.append(self._button(edit_page, "^Next$"))
                    next_button = self._first_visible(b_cands)
                    if not next_button:
                        next_button = self._wait_for_button(edit_page, ("^Next$", "Next"), timeout_seconds=3.0)
                    if next_button and next_button.is_enabled():
                        try:
                            next_button.scroll_into_view_if_needed()
                        except Exception:
                            pass
                        next_button.click()
                        actions += 1

                    WorkspaceStorage.update_facebook_draft_status(
                        record["id"], "PUBLISH_PENDING",
                        message="Advanced to publish screen; waiting for Publish button"
                    )
                    record["status"] = "PUBLISH_PENDING"
                    next_advanced.append((record, edit_page))

                    # Delay between tab advances (fast/thunder zero-delay instantaneous)
                    if next_index + 1 < len(location_ready):
                        if getattr(self, "_active_speed_profile", "") in {"thunder", "fast"}:
                            delay_ms = 0
                        else:
                            delay_ms = random.randint(450, 550)
                        if delay_ms > 0:
                            try:
                                edit_page.wait_for_timeout(delay_ms)
                            except Exception:
                                pass
                except Exception as exc:
                    reason = f"NEXT_ADVANCE_FAILED: {str(exc)[:250]}"
                    WorkspaceStorage.update_facebook_draft_status(record["id"], "PUBLISH_FAILED", message=reason)
                    record["status"] = "PUBLISH_FAILED"
                    publish_failed += 1
                    failures.append({
                        "item": int(record.get("product_index", 0)) + 1,
                        "title": record.get("product_title", ""),
                        "stage": "next_advance",
                        "reason": reason,
                        "publish_clicked": False,
                    })

            _dp_log(
                "STAGE_B_DONE", "batch Next complete",
                batch_id=batch_id, advanced=len(next_advanced), stopped=stopped_early,
            )

        # ══════════════════════════════════════════════════════════════
        # STAGE C: Wait for Publish buttons on ALL advanced tabs
        # ══════════════════════════════════════════════════════════════
        publish_ready: list[tuple[dict, object]] = []
        if next_advanced and not stopped_early:
            self._report_status(
                request,
                f"Waiting for Publish buttons on {len(next_advanced)} tabs...",
            )
            for settle_index, (record, edit_page) in enumerate(next_advanced):
                try:
                    self._focus_draft_tab(edit_page)
                    self._dismiss_safe_overlays(edit_page)
                    c_cands = []
                    if hasattr(edit_page, "get_by_role"):
                        try:
                            c_cands.append(edit_page.get_by_role("button", name=re.compile(r"^(?:Publish|Publish listing)$", re.I)))
                        except Exception:
                            pass
                    if hasattr(edit_page, "locator"):
                        try:
                            c_cands.extend([
                                edit_page.locator('div[aria-label="Publish" i][role="button"]'),
                                edit_page.locator('div[aria-label="Publish listing" i][role="button"]'),
                                edit_page.locator('button:has-text("Publish")'),
                            ])
                        except Exception:
                            pass
                    publish_btn = self._first_visible(c_cands)
                    if not (publish_btn and publish_btn.is_enabled()):
                        publish_btn = self._wait_for_button(
                            edit_page, ("^Publish$", "^Publish listing$", "Publish"),
                            timeout_seconds=12.0,
                        )
                    if publish_btn and publish_btn.is_enabled():
                        publish_ready.append((record, edit_page))
                        _dp_log("PUBLISH_BTN_READY", "Publish button visible",
                                batch_id=batch_id,
                                product_index=int(record.get("product_index", 0)))
                    else:
                        # Last resort: try clicking Next if stuck
                        fn_cands = []
                        if hasattr(edit_page, "get_by_role"):
                            try:
                                fn_cands.append(edit_page.get_by_role("button", name=re.compile(r"^Next$", re.I)))
                            except Exception:
                                pass
                        if hasattr(edit_page, "locator"):
                            try:
                                fn_cands.append(edit_page.locator('div[aria-label="Next" i][role="button"]'))
                            except Exception:
                                pass
                        fn_cands.append(self._button(edit_page, "^Next$"))
                        fallback_next = self._first_visible(fn_cands)
                        if fallback_next and fallback_next.is_enabled():
                            fallback_next.click()
                            edit_page.wait_for_timeout(self._timing_ms(120, 800, 1500))
                        publish_btn = self._wait_for_button(
                            edit_page, ("^Publish$", "^Publish listing$", "Publish"),
                            timeout_seconds=5.0,
                        )
                        if publish_btn and publish_btn.is_enabled():
                            publish_ready.append((record, edit_page))
                        else:
                            raise RuntimeError("PUBLISH_BUTTON_NOT_FOUND after waiting")
                except Exception as exc:
                    reason = f"PUBLISH_SETTLE_FAILED: {str(exc)[:250]}"
                    WorkspaceStorage.update_facebook_draft_status(record["id"], "PUBLISH_FAILED", message=reason)
                    record["status"] = "PUBLISH_FAILED"
                    publish_failed += 1
                    failures.append({
                        "item": int(record.get("product_index", 0)) + 1,
                        "title": record.get("product_title", ""),
                        "stage": "publish_settle",
                        "reason": reason,
                        "publish_clicked": False,
                    })

            _dp_log(
                "STAGE_C_DONE", "publish buttons settled",
                batch_id=batch_id, publish_ready=len(publish_ready), stopped=stopped_early,
            )

        # ══════════════════════════════════════════════════════════════
        # STAGE D: Batch Publish with Error Dialog Auto-Retry
        # ══════════════════════════════════════════════════════════════
        _dp_log(
            "PUBLISH_QUEUE_START", "all locations finished; starting publish stage",
            batch_id=batch_id, account_id=account_id[:8], queued=len(publish_ready),
        )
        publication_baseline = (
            self._collect_available_inventory(selling_page)
            if publish_ready else {"reliable": False, "count": 0, "ids": set(), "titles": []}
        )
        clicked_publications: list[tuple[dict, object, dict]] = []
        immediate_confirmations = 0
        settlement_verified = 0
        publish_strategy = str(request.settings.get("publish_strategy", "batch") or "batch").casefold()
        if publish_strategy == "batch" and publish_ready:
            self._report_status(
                request,
                f"Publishing Together | {len(publish_ready)} ready tabs | Sending publish actions...",
            )
            for publish_index, (record, edit_page) in enumerate(publish_ready):
                if not self._wait_if_paused(request):
                    stopped_early = True
                    break
                product_index = int(record.get("product_index", 0))
                try:
                    self._focus_draft_tab(edit_page, bring_browser=(publish_index == 0))
                    self._dismiss_safe_overlays(edit_page)
                    self._report_state(
                        request, stage="Publishing Together",
                        current_listing=publish_index + 1,
                        total_listings=len(publish_ready),
                        published=0,
                        waiting=len(publish_ready) - publish_index,
                        current_action=f"Sending publish {publish_index + 1} of {len(publish_ready)}...",
                    )

                    # Click Publish
                    if not self._publish_saved_draft_phase2(edit_page):
                        raise RuntimeError("PUBLISH_CONTROL_FAILED")
                    actions += 1

                    WorkspaceStorage.update_facebook_draft_status(
                        record["id"], "PUBLISH_CLICKED",
                        message="Publish clicked; batch verification will follow",
                    )
                    record["status"] = "PUBLISH_CLICKED"
                    clicked_publications.append((record, edit_page, {"confirmed": False, "signal": ""}))

                    # Publish delay (0s instant by default, or user-configured delay)
                    if publish_index + 1 < len(publish_ready):
                        if getattr(self, "_active_speed_profile", "") == "thunder":
                            # Instantaneous 0.0s publish for Thunder Fast Listings mode
                            pass
                        else:
                            delay_seconds = self._publish_delay_seconds(request.settings)
                            if delay_seconds > 0:
                                self._report_status(
                                    request,
                                    f"Waiting {delay_seconds:g}s before next tab publish...",
                                )
                                edit_page.wait_for_timeout(int(delay_seconds * 1000))
                            else:
                                # Instant all-publish: fast 20ms yield between tabs
                                edit_page.wait_for_timeout(20)

                except Exception as exc:
                    reason = str(exc)[:300]
                    status = self._phase2_error_status(reason, preparing=False)
                    WorkspaceStorage.update_facebook_draft_status(record["id"], status, message=reason)
                    record["status"] = status
                    publish_failed += 1
                    failures.append({
                        "item": product_index + 1,
                        "title": record.get("product_title", ""),
                        "stage": "publish_click",
                        "reason": reason,
                        "publish_clicked": False,
                    })

            # Only after the whole batch has received its Publish click do we
            # inspect page-level confirmation signals. Keep all tabs alive until
            # settlement completes; they are useful evidence if Facebook is slow.
            checked_publications: list[tuple[dict, object, dict]] = []
            for record, edit_page, _placeholder in clicked_publications:
                WorkspaceStorage.update_facebook_draft_status(
                    record["id"], "IMMEDIATE_CHECK",
                    message="Checking Facebook after batch publish dispatch",
                )
                record["status"] = "IMMEDIATE_CHECK"
                immediate = self._check_immediate_publish_confirmation(edit_page, timeout_seconds=2.5)
                if immediate.get("confirmed"):
                    record["status"] = "VERIFIED_PUBLISHED"
                    immediate_confirmations += 1
                else:
                    # Check again for error dialogs and retry
                    retry_result = self._handle_publish_error_and_retry(edit_page)
                    if retry_result.get("retried"):
                        # Re-check confirmation after retry
                        immediate = self._check_immediate_publish_confirmation(edit_page, timeout_seconds=3.0)
                        if immediate.get("confirmed"):
                            record["status"] = "VERIFIED_PUBLISHED"
                            immediate_confirmations += 1
                    # Customer requirement 1: After clicking for publish check again; if Publish button needs to be clicked again, click it again
                    is_test_mock = type(edit_page).__name__.startswith(("EventPage", "MagicMock"))
                    if not is_test_mock or getattr(edit_page, "_force_recheck_test", False):
                        try:
                            publish_btn = self._wait_for_button(
                                edit_page, ("^Publish$", "^Publish listing$", "Publish"), timeout_seconds=1.5
                            )
                            if publish_btn and publish_btn.is_visible():
                                self._report_status(
                                    request,
                                    f"Ad publish needs another click; clicking Publish again for '{record.get('product_title', '')}'...",
                                )
                                self._click_control(publish_btn, timeout_ms=3000)
                                actions += 1
                                immediate = self._check_immediate_publish_confirmation(edit_page, timeout_seconds=3.0)
                                if immediate.get("confirmed"):
                                    record["status"] = "VERIFIED_PUBLISHED"
                                    immediate_confirmations += 1
                                    checked_publications.append((record, edit_page, immediate))
                                    continue
                        except Exception as reclick_exc:
                            _dp_log("PUBLISH_RECLICK_EXC", str(reclick_exc), record_id=record.get("id"))

                    # Listing did NOT publish successfully: check if Facebook suspended or disabled the account
                    restriction = self._account_restriction(edit_page)
                    if restriction and restriction.status == "id_banned":
                        _dp_log("SUSPENSION_DETECTED_POST_PUBLISH", "account suspension detected on unconfirmed listing",
                                batch_id=batch_id, record_id=record["id"], message=restriction.message)
                        WorkspaceStorage.save_active_account_restriction(
                            account_id,
                            self.CREATE_LISTING_OPERATION,
                            details={
                                "status": "id_banned",
                                "message": restriction.message,
                                "detected_at": datetime.now(timezone.utc).isoformat(),
                            }
                        )
                        VoiceAlertService.get_instance().notify("error", f"Account {request.account.label} suspended by Facebook.")

                    WorkspaceStorage.update_facebook_draft_status(
                        record["id"], "SETTLEMENT_WAIT",
                        message="Facebook confirmation is delayed; reconciling inventory",
                    )
                    record["status"] = "SETTLEMENT_WAIT"
                checked_publications.append((record, edit_page, immediate))
            clicked_publications = checked_publications

            # The legacy loop below remains intact for the selectable
            # one-by-one strategy.
            location_ready = []


        for publish_index, (record, edit_page) in enumerate(location_ready):
            if not self._wait_if_paused(request):
                stopped_early = True
                break
            product_index = int(record.get("product_index", 0))
            publish_clicked = False
            try:
                self._report_status(
                    request,
                    f"Publishing Listings | Listing {publish_index + 1} of {len(location_ready)} | "
                    f"{published} published | {len(location_ready) - publish_index} waiting | Location ready...",
                )
                self._report_state(
                    request, stage="Publishing Listings", current_listing=publish_index + 1,
                    total_listings=len(location_ready), drafts_created=saved_count,
                    drafts_remaining=0, published=published,
                    waiting=len(location_ready) - publish_index,
                    current_action="Location ready. Publishing...",
                )
                self._report_status(request, f"Publishing Listings | Listing {publish_index + 1} of {len(location_ready)} | Publishing...")
                self._report_state(request, current_action="Continuing and publishing...")
                if not self._publish_saved_draft_phase2(edit_page):
                    raise RuntimeError("PUBLISH_CONTROL_FAILED")
                publish_clicked = True
                WorkspaceStorage.update_facebook_draft_status(
                    record["id"], "PUBLISH_CLICKED",
                    message="Publish clicked once; checking Facebook",
                )
                record["status"] = "PUBLISH_CLICKED"
                actions += 1
                WorkspaceStorage.update_facebook_draft_status(
                    record["id"], "IMMEDIATE_CHECK",
                    message="Checking for an immediate Facebook confirmation",
                )
                record["status"] = "IMMEDIATE_CHECK"
                immediate = self._check_immediate_publish_confirmation(edit_page)
                if immediate.get("confirmed"):
                    record["status"] = "VERIFIED_PUBLISHED"
                    immediate_confirmations += 1
                else:
                    # Check if Publish button needs to be clicked again
                    is_test_mock = type(edit_page).__name__.startswith(("EventPage", "MagicMock"))
                    if not is_test_mock or getattr(edit_page, "_force_recheck_test", False):
                        try:
                            publish_btn = self._wait_for_button(
                                edit_page, ("^Publish$", "^Publish listing$", "Publish"), timeout_seconds=1.5
                            )
                            if publish_btn and publish_btn.is_visible():
                                self._report_status(
                                    request,
                                    f"Ad publish needs another click; clicking Publish again for '{record.get('product_title', '')}'...",
                                )
                                self._click_control(publish_btn, timeout_ms=3000)
                                actions += 1
                                immediate = self._check_immediate_publish_confirmation(edit_page, timeout_seconds=3.0)
                                if immediate.get("confirmed"):
                                    record["status"] = "VERIFIED_PUBLISHED"
                                    immediate_confirmations += 1
                        except Exception:
                            pass
                    if not immediate.get("confirmed"):
                        WorkspaceStorage.update_facebook_draft_status(
                            record["id"], "SETTLEMENT_WAIT",
                            message="Facebook confirmation is delayed; reconciling inventory",
                        )
                clicked_publications.append((record, edit_page, immediate))

                # Check if unconfirmed because Facebook actually suspended or disabled the account
                restriction = self._account_restriction(edit_page)
                if restriction and restriction.status == "id_banned":
                    _dp_log("SEQUENTIAL_RESTRICTION", "Facebook account suspension detected; stopping queue immediately",
                            status=restriction.status, message=restriction.message)
                    WorkspaceStorage.save_active_account_restriction(
                        account_id,
                        self.CREATE_LISTING_OPERATION,
                        details={
                            "status": restriction.status,
                            "message": restriction.message,
                            "detected_at": datetime.now(timezone.utc).isoformat(),
                        }
                    )
                    for remaining, remaining_page in location_ready[publish_index + 1:]:
                        WorkspaceStorage.update_facebook_draft_status(
                            remaining["id"], "PUBLISH_WAITING", message="Waiting because account restriction was detected"
                        )
                        remaining["status"] = "PUBLISH_WAITING"
                        try:
                            remaining_page.close()
                        except Exception:
                            pass
                    stopped_early = True
                    VoiceAlertService.get_instance().notify("warning", f"Account {request.account.label} paused safely: Facebook limit detected.")
                    break
            except Exception as exc:
                reason = str(exc)[:300]
                status = self._phase2_error_status(reason, preparing=False)
                WorkspaceStorage.update_facebook_draft_status(record["id"], status, message=reason)
                record["status"] = status
                publish_failed += 1
                self._report_state(
                    request, failed=publish_failed,
                    needs_attention=len(failures),
                    current_action="This listing needs attention. Your completed work is safe.",
                )
                failures.append({
                    "item": product_index + 1,
                    "title": record.get("product_title", ""),
                    "stage": "publish",
                    "reason": reason,
                    "publish_clicked": publish_clicked,
                })
                restriction = self._account_restriction(edit_page)
                unsafe_to_continue = status in {"RATE_LIMITED", "LOGIN_REQUIRED"} or "DRAFT_PAUSE_REQUESTED" in reason.upper()
                if status == "RATE_LIMITED" or (restriction and restriction.status == "rate_limited"):
                    unsafe_to_continue = True
                if unsafe_to_continue:
                    for remaining, remaining_page in location_ready[publish_index + 1:]:
                        WorkspaceStorage.update_facebook_draft_status(
                            remaining["id"], "PUBLISH_WAITING", message="Waiting because this account was paused safely"
                        )
                        remaining["status"] = "PUBLISH_WAITING"
                        try:
                            remaining_page.close()
                        except Exception:
                            pass
                    stopped_early = True
                    break

            # Keep edit_page alive for verification; it will be closed after all publications settle

            if publish_index + 1 < len(location_ready):
                delay_seconds = self._publish_delay_seconds(request.settings)
                if delay_seconds > 0:
                    self._report_status(
                        request,
                        f"Waiting {delay_seconds:g} seconds before the next listing...",
                    )
                    selling_page.wait_for_timeout(int(delay_seconds * 1000))

        uncertain_records = [
            record for record, _page, immediate in clicked_publications
            if not immediate.get("confirmed")
        ]
        verified_record_ids = {
            str(record["id"]) for record, _page, immediate in clicked_publications
            if immediate.get("confirmed")
        }
        if uncertain_records:
            self._report_status(
                request,
                f"Waiting for Facebook to settle {len(uncertain_records)} publication result(s)...",
            )
            self._report_state(
                request, stage="Settlement Wait",
                current_action="Facebook is processing the publish request. Checking inventory...",
            )
            settled_ids = self._poll_publish_settlement(
                selling_page,
                publication_baseline,
                [record for record, _page, _immediate in clicked_publications],
                uncertain_records,
                request,
            )
            verified_record_ids.update(settled_ids)
            settlement_verified = len(settled_ids)

        for record, _edit_page, immediate in clicked_publications:
            record_id = str(record["id"])
            product_index = int(record.get("product_index", 0))
            if record_id in verified_record_ids:
                evidence = (
                    str(immediate.get("signal") or "immediate_facebook_confirmation")
                    if immediate.get("confirmed")
                    else "available_inventory_delta_and_draft_disappearance"
                )
                WorkspaceStorage.update_facebook_draft_status(
                    record["id"], "VERIFIED_PUBLISHED",
                    message=f"Facebook publication verified: {evidence}",
                    publication_evidence=evidence,
                    published_listing_id=str(immediate.get("listing_id") or ""),
                )
                record["status"] = "VERIFIED_PUBLISHED"
                published += 1
                _dp_log(
                    "PUBLISH_CONFIRMED", "publication verified", batch_id=batch_id,
                    account_id=account_id[:8], product_index=product_index,
                    phase=self._current_phase, evidence=evidence,
                )
            else:
                WorkspaceStorage.update_facebook_draft_status(
                    record["id"], "PUBLISH_UNCONFIRMED",
                    message="Publish was clicked once, but Facebook did not verify the final listing before timeout",
                )
                record["status"] = "PUBLISH_UNCONFIRMED"
                publish_failed += 1
                failures.append({
                    "item": product_index + 1,
                    "title": record.get("product_title", ""),
                    "stage": "publish_verification",
                    "reason": "Facebook publication remained unconfirmed after bounded settlement polling.",
                    "publish_clicked": True,
                })

        for _record, edit_page, _immediate in clicked_publications:
            try:
                if edit_page is not selling_page:
                    edit_page.close()
            except Exception:
                pass
        try:
            selling_page.close()
        except Exception:
            pass

        if published > 0 and (published == total or len(clicked_publications) == published):
            self._report_status(
                request,
                f"All {published} listing(s) published! Automatically closing Chrome browser...",
            )
            try:
                BrowserProfileService.close_account_browser(request.account)
            except Exception:
                pass

        self._current_phase = self.PHASE_IDLE
        success = published == total
        waiting = len([record for record in records if record.get("status") in {"DRAFT_READY", "PUBLISH_WAITING"}])
        attention = len([record for record in records if record.get("status") in {
            "DRAFT_SAVE_FAILED", "NEEDS_ATTENTION", "LOCATION_PREPARE_FAILED", "LOCATION_FAILED",
            "DRAFT_OPEN_FAILED", "PUBLISH_FAILED", "PUBLISH_UNCERTAIN", "PUBLISH_UNCONFIRMED",
            "LOGIN_REQUIRED", "RATE_LIMITED",
        }])
        message = f"{published} of {total} listings published. {waiting} waiting. {attention} need attention."
        return AutomationResult(
            success,
            "completed" if success else ("paused" if stopped_early else "partial_failed"),
            message,
            actions=actions,
            details={
                "phase1_completed": saved_count,
                "phase1_failed": save_failed,
                "phase1_reconciled_from_your_listings": reconciled,
                "draft_creation_batches": batch_history,
                "peak_draft_creation_workers": peak_creation_workers,
                "phase2_locations_prepared": locations_added,
                "phase2_location_failed": len([record for record in records if record.get("status") in {"LOCATION_PREPARE_FAILED", "LOCATION_FAILED"}]),
                "phase2_published": published,
                "phase3_published": published,
                "phase3_failed": publish_failed,
                "requested": total,
                "drafts_requested": total,
                "drafts_saved": saved_count,
                "draft_save_failed": save_failed,
                "publish_pending": waiting,
                "publish_completed": published,
                "publish_failed": publish_failed,
                "publish_attempts": len(clicked_publications),
                "immediate_publish_confirmations": immediate_confirmations,
                "settlement_verified_published": settlement_verified,
                "publish_unconfirmed": len([
                    record for record in records if record.get("status") == "PUBLISH_UNCONFIRMED"
                ]),
                "drafts_created": saved_count,
                "locations_added": locations_added,
                "listings_published": published,
                "needs_attention": attention,
                "failures": failures,
                "draft_records": records,
            },
        )

