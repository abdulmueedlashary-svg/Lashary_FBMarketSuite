"""Facebook Marketplace location picker matching and entry helpers."""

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


class LocationSelectorMixin:
    def _apply_saved_draft_location_phase2(self, page, payload: dict) -> bool:
        """Applies location to a saved draft in Phase 2 ONLY.

        Guarded: Must ONLY execute when self._current_phase == 'PHASE2_PUBLISH'.
        Raises RuntimeError for any other phase (including empty, None, or Phase 1).
        """
        if getattr(self, "_current_phase", None) != "PHASE2_PUBLISH":
            raise RuntimeError(
                f"DRAFT_PUBLISH location is allowed only in Phase 2; current_phase={getattr(self, '_current_phase', None)}"
            )
        return self._apply_listing_location(page, payload)

    def _apply_listing_location(self, page, payload: dict) -> bool:
        """Sets the Marketplace location for a listing page during Phase 2.

        Extracts the intended location from the product payload (same logic as
        _fill_listing) and calls _select_location.  Returns True when the
        location field is confirmed filled, False otherwise.

        Called in Phase-2 of the DRAFT_PUBLISH workflow after the draft page
        is opened and identity-verified, before clicking Publish.
        """
        if self._current_phase != self.PHASE2:
            raise RuntimeError(
                f"DRAFT_PUBLISH location is allowed only in {self.PHASE2}; current_phase={self._current_phase}"
            )

        locations = [str(loc).strip() for loc in (payload.get("locations") or []) if str(loc).strip()]
        location = str(payload.get("location") or (locations[0] if locations else "")).strip()
        if not location and not locations:
            _dp_log("PHASE2", "location missing", reason="no configured product location")
            return False
        return self._select_location(page, location, candidate_locations=locations, payload=payload)

    @classmethod
    def _facebook_location_accepted(
        cls,
        page,
        field,
        expected_city: str = "",
        expected_state: str = "",
    ) -> bool:
        """Checks whether Facebook has fully accepted a valid location without errors."""
        try:
            next_btn = cls._button(page, "^Next$", "Next")
            if next_btn and hasattr(next_btn, "is_enabled") and not next_btn.is_enabled():
                return False

            # 1. Check if an explicit red invalid location error is visible
            if hasattr(page, "locator"):
                try:
                    body_text = page.locator("body").inner_text(timeout=500).casefold()
                    if "please enter a valid location" in body_text:
                        return False
                except Exception:
                    pass

            # 2. Check input value has at least 3 characters
            val = ""
            if hasattr(field, "input_value"):
                try:
                    val = str(field.input_value(timeout=500) or "").strip()
                except Exception:
                    val = ""
            if not val and hasattr(field, "get_attribute"):
                try:
                    val = str(field.get_attribute("value") or "").strip()
                except Exception:
                    val = ""
            if not val and hasattr(field, "inner_text"):
                try:
                    val = str(field.inner_text(timeout=500) or "").strip()
                except Exception:
                    val = ""

            if len(val) <= 2:
                return False

            val_lower = val.casefold()

            # 3. Check city match if expected_city specified
            if expected_city:
                clean_city = LEGAL_SUFFIX.sub("", expected_city).strip().casefold()
                if expected_city.casefold() not in val_lower and clean_city not in val_lower:
                    return False

            # 4. Check state match if expected_state specified
            if expected_state:
                code, name = _state(expected_state)
                matched_state = False
                if name and name.casefold() in val_lower:
                    matched_state = True
                elif code and re.search(rf"\b{re.escape(code.casefold())}\b", val_lower):
                    matched_state = True
                elif expected_state.casefold() in val_lower:
                    matched_state = True
                if not matched_state:
                    return False

            return True
        except Exception:
            try:
                next_btn = cls._button(page, "^Next$", "Next")
                if next_btn and hasattr(next_btn, "is_enabled"):
                    return next_btn.is_enabled()
                val = str(field.input_value(timeout=500) or "").strip()
                return len(val) > 2
            except Exception:
                return False

    @classmethod
    def _wait_for_location_accepted(
        cls,
        page,
        field,
        timeout_seconds: float = 3.0,
        expected_city: str = "",
        expected_state: str = "",
    ) -> bool:
        deadline = time.monotonic() + timeout_seconds
        while time.monotonic() < deadline:
            if cls._facebook_location_accepted(page, field, expected_city=expected_city, expected_state=expected_state):
                return True
            try:
                page.wait_for_timeout(100)
            except Exception:
                pass
        return cls._facebook_location_accepted(page, field, expected_city=expected_city, expected_state=expected_state)

    @classmethod
    def _location_matches_payload(cls, page, payload: dict) -> bool:
        locations = payload.get("locations") or []
        expected = str(payload.get("location") or (locations[0] if locations else "")).strip()
        expected_parts = [part.strip() for part in expected.split(",") if part.strip()]
        expected_city = expected_parts[0].casefold() if expected_parts else ""
        if not expected_city:
            return False
        expected_raw_st = expected_parts[-1] if len(expected_parts) > 1 else ""
        st_code, st_name = _state(expected_raw_st) if expected_raw_st else ("", "")

        field = cls._first_visible((
            page.locator('input[aria-label*="Location" i]:not(textarea)'),
            page.locator('input[placeholder*="Location" i]:not(textarea)'),
            page.locator('label:has-text("Location") input:not(textarea)'),
            page.locator('div[aria-label*="Location" i] input:not(textarea)'),
            page.get_by_role("combobox", name=re.compile(r"Location", re.I)),
            page.locator('input[aria-autocomplete="list"]:not(textarea)'),
            page.locator('input[aria-label*="City" i]:not(textarea)'),
        ))
        if not field:
            return False
        try:
            actual = str(field.input_value() or "").strip().casefold()
        except Exception:
            actual = ""
        if not actual:
            try:
                actual = str(field.get_attribute("value") or "").strip().casefold()
            except Exception:
                actual = ""
        if not actual:
            try:
                actual = str(field.inner_text() or "").strip().casefold()
            except Exception:
                actual = ""
        if not actual or not cls._facebook_location_accepted(
            page, field, expected_city=expected_city, expected_state=st_name or st_code
        ):
            # Also check if the container or badge text contains the city and state
            try:
                container_text = page.locator('div[aria-label*="Location" i], div:has(> input[aria-label*="Location" i])').inner_text(timeout=500).casefold()
                if expected_city in container_text:
                    if st_name or st_code:
                        state_match = (st_name and st_name.casefold() in container_text) or (st_code and bool(re.search(rf"\b{re.escape(st_code.casefold())}\b", container_text)))
                        if state_match:
                            return True
                    else:
                        return True
            except Exception:
                pass
            return False

        if st_name or st_code:
            state_match = (st_name and st_name.casefold() in actual) or (st_code and bool(re.search(rf"\b{re.escape(st_code.casefold())}\b", actual)))
            return expected_city in actual and state_match
        return expected_city in actual

    def _select_location(
        self,
        page,
        value: str,
        fallbacks: tuple[str, ...] = (),
        candidate_locations: Sequence[str] | None = None,
        payload: dict | None = None,
    ) -> bool:
        """Select a Facebook Marketplace location from the autocomplete dropdown.

        Tries exact location first; if that fails, tries valid fallbacks.
        If all combinations fail, SKIPS this location, wipes the field clean,
        and advances to the next location on the board.
        Never forces or applies an invalid location.
        """
        cls = type(self)
        if self._current_phase == self.PHASE1:
            raise RuntimeError("Location selection is prohibited during Phase 1")
        if self._current_phase not in {self.PHASE2, self.PHASE_AUTOMATIC, self.PHASE_REVIEW}:
            raise RuntimeError(f"Location selection rejected for unknown phase {self._current_phase!r}")

        # Blur any active description textarea to prevent keystroke leakage
        try:
            page.evaluate("""() => {
                const el = document.activeElement;
                if (el && (el.tagName === 'TEXTAREA' || el.getAttribute('role') === 'textbox'
                    || el.getAttribute('contenteditable') === 'true')) {
                    el.blur();
                }
            }""")
        except Exception:
            pass

        deadline = time.monotonic() + 8.0
        field = None
        while time.monotonic() < deadline and not field:
            field = cls._first_visible((
                page.locator('input[aria-label*="Location" i]:not(textarea)'),
                page.locator('input[placeholder*="Location" i]:not(textarea)'),
                page.locator('label:has-text("Location") input:not(textarea)'),
                page.locator('div[aria-label*="Location" i] input:not(textarea)'),
                page.get_by_role("combobox", name=re.compile(r"Location", re.I)),
                page.locator('input[aria-autocomplete="list"]:not(textarea)'),
                page.locator('input[aria-label*="City" i]:not(textarea)'),
            ))
            if not field:
                page.wait_for_timeout(50)
        if not field:
            return False

        from fbmarketsuite.storage.database import Database
        db = Database.get()
        snapshot = payload.get("location_snapshot") if isinstance(payload, dict) else None
        listing_id = str(payload.get("listing_id") or payload.get("id") or "") if isinstance(payload, dict) else ""
        if not snapshot and listing_id:
            try:
                snapshot = db.get_listing_location_assignment(listing_id)
            except Exception:
                snapshot = None

        is_structured = False
        city_id = None
        if isinstance(snapshot, dict):
            is_structured = (str(snapshot.get("location_mode") or "").upper() == "STRUCTURED")
            city_id = snapshot.get("city_id")
        elif isinstance(payload, dict) and str(payload.get("location_mode") or "").upper() == "STRUCTURED":
            is_structured = True
            city_id = payload.get("city_id")

        # Gather ordered candidate locations:
        # In STRUCTURED mode, strictly resolve the assigned target city; do NOT switch to unrelated cities!
        loc_candidates: list[str] = []
        if value and str(value).strip():
            loc_candidates.append(str(value).strip())
        if candidate_locations:
            for cl in candidate_locations:
                cl_clean = str(cl).strip()
                if cl_clean and cl_clean.casefold() not in {c.casefold() for c in loc_candidates}:
                    loc_candidates.append(cl_clean)

        # Dynamic In-State Failover Expansion:
        # If candidate list has only 1 location or runs out, append sibling top cities from the same state
        # so the bot seamlessly skips any city FB cannot find and moves to the next city without stalling!
        try:
            from fbmarketsuite.automation.us_locations import detect_state_code, get_top_cities_for_state
            primary_loc = loc_candidates[0] if loc_candidates else (value or "")
            detected_st = detect_state_code(primary_loc)
            if not detected_st and isinstance(payload, dict):
                detected_st = detect_state_code(str(payload.get("location") or payload.get("state_code") or ""))
            if detected_st:
                for sc in get_top_cities_for_state(detected_st, count=25):
                    if sc.casefold() not in {c.casefold() for c in loc_candidates}:
                        loc_candidates.append(sc)
        except Exception:
            pass

        if not loc_candidates:
            return False

        # Geo-Proxy Alignment: prioritize candidate locations matching account proxy's state (only in fallback mode)
        if not is_structured:
            proxy_st_code, _ = self._extract_proxy_state_hint()
            if proxy_st_code:
                matching_proxy_locs = []
                other_locs = []
                for c in loc_candidates:
                    c_parts = [p.strip() for p in c.split(",") if p.strip()]
                    c_st = c_parts[-1] if len(c_parts) > 1 else ""
                    c_code, _ = _state(c_st) if c_st else ("", "")
                    if c_code == proxy_st_code:
                        matching_proxy_locs.append(c)
                    else:
                        other_locs.append(c)
                if matching_proxy_locs:
                    loc_candidates = matching_proxy_locs + other_locs

        def _clear_field():
            try:
                field.fill("")
            except Exception:
                pass
            try:
                field.click(force=True)
                page.keyboard.press("Control+A")
                page.keyboard.press("Backspace")
            except Exception:
                pass
            try:
                field.evaluate("el => { el.value = ''; el.dispatchEvent(new Event('input', { bubbles: true })); }")
            except Exception:
                pass

        for loc_idx, target_raw in enumerate(loc_candidates):
            target_norm = normalize_us_location(target_raw)
            parts = [part.strip() for part in target_norm.split(",") if part.strip()]
            target_city = parts[0] if parts else target_norm
            clean_target_city = LEGAL_SUFFIX.sub("", target_city).strip()
            target_raw_st = parts[-1] if len(parts) > 1 else ""
            target_st_code, target_st_name = _state(target_raw_st) if target_raw_st else ("", "")

            city_variants = [target_city]
            if clean_target_city and clean_target_city.casefold() != target_city.casefold():
                city_variants.append(clean_target_city)

            state_options_patterns = []
            if target_st_name or target_st_code:
                for cv in city_variants:
                    c_esc = re.escape(cv)
                    if target_st_name:
                        state_options_patterns.append(re.compile(rf"{c_esc}.*{re.escape(target_st_name)}", re.I))
                    if target_st_code:
                        state_options_patterns.append(re.compile(rf"{c_esc}.*(?:,\s*|\b){re.escape(target_st_code)}\b", re.I))

            queries: list[str] = []
            # Check verified resolution cache first (skip legacy 2-letter abbreviations)
            try:
                cached_res = db.get_cached_facebook_resolution(city_id=city_id, search_query=target_raw)
                if cached_res and cached_res.get("search_query"):
                    cq = str(cached_res["search_query"]).strip()
                    cq_parts = [p.strip() for p in cq.split(",") if p.strip()]
                    if cq and not (len(cq_parts) == 2 and len(cq_parts[-1]) == 2 and cq_parts[-1].upper() in STATE_NAMES):
                        queries.append(cq)
            except Exception:
                pass

            # 1. Normalized target with full state name first (e.g. "Dallas, Texas" or "Harrisburg City, Pennsylvania")
            if target_norm.casefold() not in {item.casefold() for item in queries}:
                q_parts = [p.strip() for p in target_norm.split(",") if p.strip()]
                if not (len(q_parts) == 2 and len(q_parts[-1]) == 2 and q_parts[-1].upper() in STATE_NAMES):
                    queries.append(target_norm)

            # 2. City name alone (e.g. "Harrisburg City" or "Dallas")
            # Facebook autocomplete reliably populates matching dropdown items for city-only searches!
            if target_city and target_city.casefold() not in {item.casefold() for item in queries}:
                queries.append(target_city)

            # Suffix-stripped city with full state name (e.g. "Harrisburg, Pennsylvania")
            if clean_target_city and clean_target_city.casefold() != target_city.casefold() and target_st_name:
                clean_full = f"{clean_target_city}, {target_st_name}"
                if clean_full.casefold() not in {item.casefold() for item in queries}:
                    queries.append(clean_full)

            if clean_target_city and clean_target_city.casefold() not in {item.casefold() for item in queries}:
                queries.append(clean_target_city)

            # 3. Smart catalog queries (excluding short 2-letter state codes)
            for q in smart_location_queries(target_norm):
                q = str(q).strip()
                q_parts = [p.strip() for p in q.split(",") if p.strip()]
                if len(q_parts) == 2 and len(q_parts[-1]) == 2 and q_parts[-1].upper() in STATE_NAMES:
                    continue
                if q and q.casefold() not in {item.casefold() for item in queries}:
                    queries.append(q)

            # 4. Space-separated variant with full state name (e.g. "Dallas Texas")
            if target_st_name and target_city:
                space_full = f"{target_city} {target_st_name}"
                if space_full.casefold() not in {item.casefold() for item in queries}:
                    queries.append(space_full)

            # 5. Caller fallbacks (normalized to full state name)
            for query in fallbacks:
                query = normalize_us_location(str(query).strip())
                q_parts = [p.strip() for p in query.split(",") if p.strip()]
                if len(q_parts) == 2 and len(q_parts[-1]) == 2 and q_parts[-1].upper() in STATE_NAMES:
                    continue
                if query and query.casefold() not in {item.casefold() for item in queries}:
                    queries.append(query)
                    city_part = query.split(",")[0].strip()
                    if city_part and city_part.casefold() not in {item.casefold() for item in queries}:
                        queries.append(city_part)
                    if "," in query:
                        space_v = " ".join(" ".join(query.split(",")).split())
                        if space_v and space_v.casefold() not in {item.casefold() for item in queries}:
                            queries.append(space_v)

            for query in queries:
                try:
                    # Ensure location field has focus and is completely cleared before typing
                    field.scroll_into_view_if_needed()
                    _clear_field()
                    field.click(force=True)
                    click_wait_ms = self._timing_ms(10, 80, 150)
                    if click_wait_ms > 0:
                        page.wait_for_timeout(click_wait_ms)

                    # Type query into field (instantaneous in thunder/fast mode)
                    is_thunder = getattr(self, "_active_speed_profile", "") in {"thunder", "fast"}
                    try:
                        field.fill(query)
                    except Exception:
                        try:
                            if hasattr(field, "press_sequentially"):
                                field.press_sequentially(query, delay=0 if is_thunder else 35)
                        except Exception:
                            pass
                    type_wait_ms = self._timing_ms(40, 350, 650)
                    if type_wait_ms > 0:
                        page.wait_for_timeout(type_wait_ms)

                    city_name = query.split(",")[0].strip()
                    city_pattern = re.compile(re.escape(city_name), re.I)

                    # Wait for dropdown options
                    option = None
                    option_deadline = time.monotonic() + 3.0
                    while time.monotonic() < option_deadline and not option:
                        # 1. If target state is known, prioritize matching option with that state!
                        if state_options_patterns:
                            for pat in state_options_patterns:
                                option = cls._first_visible((
                                    page.locator('[role="listbox"] [role="option"]').filter(has_text=pat),
                                    page.locator('ul[role="listbox"] li').filter(has_text=pat),
                                    page.locator('div[role="option"]').filter(has_text=pat),
                                    page.get_by_role("option", name=pat),
                                ))
                                if option:
                                    break

                        # 2. If no state was specified by user or state wasn't found, check city option
                        if not option and not target_st_name and not target_st_code:
                            option = cls._first_visible((
                                page.locator('[role="listbox"] [role="option"]').filter(has_text=city_pattern),
                                page.locator('ul[role="listbox"] li').filter(has_text=city_pattern),
                                page.locator('div[role="option"]').filter(has_text=city_pattern),
                                page.get_by_role("option", name=city_pattern),
                            ))

                        if not option:
                            page.wait_for_timeout(max(15, self._timing_ms(20, 60, 120)))

                    # Secondary check across all visible options if state option was not matched yet
                    if not option and (target_st_name or target_st_code):
                        try:
                            all_opts = page.locator('[role="listbox"] [role="option"], ul[role="listbox"] li, div[role="option"]')
                            count = all_opts.count() if hasattr(all_opts, "count") else 0
                            for idx in range(min(count, 15)):
                                opt = all_opts.nth(idx)
                                if hasattr(opt, "is_visible") and opt.is_visible():
                                    txt = opt.inner_text().casefold()
                                    for cv in city_variants:
                                        if cv.casefold() in txt:
                                            if (target_st_name and target_st_name.casefold() in txt) or \
                                               (target_st_code and re.search(rf"\b{re.escape(target_st_code.casefold())}\b", txt)):
                                                option = opt
                                                break
                                if option:
                                    break
                        except Exception:
                            pass

                    if option:
                        try:
                            option.scroll_into_view_if_needed()
                        except Exception:
                            pass
                        try:
                            option.click(trial=True, timeout=800)
                        except Exception:
                            pass
                        option.click(timeout=1800)
                        page.wait_for_timeout(self._timing_ms(20, 180, 400))
                        if cls._wait_for_location_accepted(
                            page, field, expected_city=target_city, expected_state=target_st_name or target_st_code
                        ):
                            _dp_log("LOCATION_ACCEPTED", "Facebook accepted suggestion", query=query, target=target_raw)
                            accepted_text = ""
                            try:
                                accepted_text = str(field.input_value() or "").strip()
                            except Exception:
                                pass
                            if not accepted_text:
                                accepted_text = target_raw

                            try:
                                db.save_cached_facebook_resolution(
                                    city_id=city_id,
                                    search_query=target_raw,
                                    facebook_display_name=accepted_text,
                                )
                            except Exception:
                                pass

                            if listing_id:
                                try:
                                    db.update_listing_location_resolution(listing_id, "VERIFIED")
                                except Exception:
                                    pass

                            target_to_record = target_norm or target_raw
                            if loc_idx > 0 and getattr(self, "_current_request", None):
                                self._report_status(
                                    self._current_request,
                                    f"✅ Switched to board location '{target_to_record}'.",
                                )
                            if isinstance(payload, dict):
                                payload["location"] = target_to_record
                                payload["location_resolution_status"] = "VERIFIED"
                            return True

                    # Fallback: Keyboard ArrowDown + Enter
                    try:
                        field.focus()
                    except Exception:
                        try:
                            field.click(force=True)
                        except Exception:
                            pass
                    page.keyboard.press("ArrowDown")
                    page.wait_for_timeout(self._timing_ms(50, 250, 400))
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(self._timing_ms(120, 550, 900))
                    if cls._wait_for_location_accepted(
                        page, field, expected_city=target_city, expected_state=target_st_name or target_st_code
                    ):
                        _dp_log("LOCATION_ACCEPTED", "Facebook accepted first keyboard suggestion", query=query, target=target_raw)
                        target_to_record = target_norm or target_raw
                        accepted_text = ""
                        try:
                            accepted_text = str(field.input_value() or "").strip()
                        except Exception:
                            pass
                        if not accepted_text:
                            accepted_text = target_to_record

                        try:
                            db.save_cached_facebook_resolution(
                                city_id=city_id,
                                search_query=target_raw,
                                facebook_display_name=accepted_text,
                            )
                        except Exception:
                            pass

                        if listing_id:
                            try:
                                db.update_listing_location_resolution(listing_id, "VERIFIED")
                            except Exception:
                                pass

                        if loc_idx > 0 and getattr(self, "_current_request", None):
                            self._report_status(
                                self._current_request,
                                f"✅ Switched to board location '{target_to_record}'.",
                            )
                        if isinstance(payload, dict):
                            payload["location"] = target_to_record
                            payload["location_resolution_status"] = "VERIFIED"
                        return True
                    _clear_field()
                except Exception:
                    _clear_field()
                    continue

            # If this was a structured location and the specific city could not be found,
            # fail over to the next candidate/sibling city in the state rather than locking/aborting!
            if is_structured and (loc_idx < len(loc_candidates) - 1):
                _clear_field()
                _dp_log("LOCATION_RESOLUTION_SKIPPED", f"Strict location '{target_raw}' unavailable on FB; auto-skipping to next candidate", city_id=city_id)
                next_loc = loc_candidates[loc_idx + 1]
                if getattr(self, "_current_request", None):
                    self._report_status(
                        self._current_request,
                        f"⚠️ Location '{target_raw}' unavailable on FB; auto-skipping and trying next city: '{next_loc}'...",
                    )
                continue
            elif is_structured:
                _clear_field()
                _dp_log("LOCATION_RESOLUTION_FAILED", f"Strict location resolution failed for '{target_raw}'", city_id=city_id)
                if listing_id:
                    try:
                        db.update_listing_location_resolution(listing_id, "LOCATION_RESOLUTION_FAILED")
                    except Exception:
                        pass
                if isinstance(payload, dict):
                    payload["location_resolution_status"] = "LOCATION_RESOLUTION_FAILED"
                if getattr(self, "_current_request", None):
                    self._report_status(
                        self._current_request,
                        f"❌ Location resolution failed for '{target_raw}'. No further in-state fallback cities available.",
                    )
                return False

            # Custom mode: all combinations for target_raw failed! Skip this location and try next in board.
            _clear_field()
            _dp_log(
                "LOCATION_CANDIDATE_SKIPPED",
                f"All combinations for location '{target_raw}' failed; skipping and trying next location on board",
                skipped=target_raw,
                remaining=len(loc_candidates) - loc_idx - 1,
            )
            if getattr(self, "_current_request", None) and (loc_idx < len(loc_candidates) - 1):
                next_loc = loc_candidates[loc_idx + 1]
                self._report_status(
                    self._current_request,
                    f"⚠️ Location '{target_raw}' unavailable on FB; switching to next board location: '{next_loc}'...",
                )

        # All candidates failed — ensure field is left clean! Never force an invalid location.
        _clear_field()
        _dp_log("LOCATION_EXHAUSTED", "All board candidate locations failed; never forcing an invalid location")
        return False

