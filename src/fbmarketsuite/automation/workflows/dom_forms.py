"""DOM control helpers, form filling, image upload, and settlement polling."""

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


class DomFormsMixin:
    @staticmethod
    def _first_visible(locators):
        for locator in locators:
            try:
                if locator.count() and locator.first.is_visible():
                    return locator.first
            except Exception:
                continue
        return None

    @staticmethod
    def _control_is_ready(control) -> bool:
        """Return True only when Playwright can currently interact with a control."""
        if not control:
            return False
        try:
            visible = getattr(control, "is_visible", None)
            enabled = getattr(control, "is_enabled", None)
            if callable(visible) and not visible():
                return False
            if callable(enabled) and not enabled():
                return False
        except Exception:
            return False
        try:
            aria_disabled = control.get_attribute("aria-disabled")
        except (AttributeError, TypeError):
            aria_disabled = None
        except Exception:
            return False
        return str(aria_disabled or "").casefold() != "true"

    @classmethod
    def _first_ready(cls, locators):
        """Find the first visible, enabled, non-ARIA-disabled control."""
        for locator in locators:
            try:
                if not locator.count():
                    continue
                candidate = locator.first
                if cls._control_is_ready(candidate):
                    return candidate
            except Exception:
                continue
        return None

    @staticmethod
    def _control_text(control) -> str:
        """Read select state across Facebook's button, combobox and input variants."""
        values: list[str] = []
        for method_name in ("inner_text", "input_value", "text_content"):
            try:
                value = getattr(control, method_name)(timeout=1200)
            except TypeError:
                try:
                    value = getattr(control, method_name)()
                except Exception:
                    continue
            except Exception:
                continue
            if value not in (None, ""):
                values.append(str(value))
        for attribute in ("aria-valuetext", "aria-label", "value", "title"):
            try:
                value = control.get_attribute(attribute)
            except Exception:
                continue
            if value not in (None, ""):
                values.append(str(value))
        return " ".join(" ".join(value.split()) for value in values).casefold()

    @classmethod
    def _click_control(cls, control, timeout_ms: int = 4000) -> bool:
        """Actionability-check a control, then send exactly one real click with humanized approach."""
        if not cls._control_is_ready(control):
            return False
        try:
            scroll = getattr(control, "scroll_into_view_if_needed", None)
            if callable(scroll):
                scroll(timeout=timeout_ms)
        except TypeError:
            try:
                scroll()
            except Exception:
                pass
        except Exception:
            return False
        try:
            page = getattr(control, "page", None)
            is_fast = getattr(page, "_speed_profile", "") in {"thunder", "fast"}
            if not is_fast:
                # Humanized cursor approach to random interior coordinate
                if page and hasattr(page, "mouse") and hasattr(control, "bounding_box"):
                    try:
                        box = control.bounding_box()
                        if box:
                            dest_x = box["x"] + box["width"] * random.uniform(0.3, 0.7)
                            dest_y = box["y"] + box["height"] * random.uniform(0.3, 0.7)
                            page.mouse.move(dest_x, dest_y, steps=random.randint(6, 14))
                            time.sleep(random.uniform(0.02, 0.06))
                    except Exception:
                        pass
                control.click(timeout=timeout_ms, trial=True)
        except TypeError:
            pass
        except Exception:
            return False
        try:
            control.click(timeout=timeout_ms)
        except TypeError:
            try:
                control.click()
            except Exception:
                return False
        except Exception:
            return False
        return True

    @classmethod
    def _button(cls, page, *names: str):
        candidates = []
        for name in names:
            pattern = re.compile(name, re.I)
            if hasattr(page, "get_by_role"):
                try:
                    candidates.append(page.get_by_role("button", name=pattern))
                except Exception:
                    pass
            if hasattr(page, "get_by_text"):
                try:
                    candidates.append(page.get_by_text(pattern, exact=False))
                except Exception:
                    pass
            if hasattr(page, "locator"):
                try:
                    candidates.append(page.locator(f'button:has-text("{name}"), div[role="button"]:has-text("{name}")'))
                except Exception:
                    pass
                clean_name = name.strip("^$").strip()
                if clean_name:
                    try:
                        candidates.append(page.locator(f'[role="button"][aria-label*="{clean_name}" i], button[aria-label*="{clean_name}" i]'))
                    except Exception:
                        pass
        return cls._first_visible(candidates)

    @classmethod
    def _field(cls, page, *names: str):
        candidates = []
        for name in names:
            pattern = re.compile(name, re.I)
            if hasattr(page, "get_by_label"):
                try:
                    candidates.append(page.get_by_label(pattern))
                except Exception:
                    pass
            if hasattr(page, "get_by_placeholder"):
                try:
                    candidates.append(page.get_by_placeholder(pattern))
                except Exception:
                    pass
            if hasattr(page, "locator"):
                try:
                    candidates.append(
                        page.locator(
                            f'input[aria-label*="{name}" i], textarea[aria-label*="{name}" i], '
                            f'input[placeholder*="{name}" i], textarea[placeholder*="{name}" i]'
                        )
                    )
                except Exception:
                    pass
        return cls._first_visible(candidates)

    @classmethod
    def _fill(cls, page, value: str, *names: str, speed_profile: str = "normal") -> bool:
        if value in (None, ""):
            return False
        field = cls._field(page, *names)
        if not field:
            return False
        try:
            field.scroll_into_view_if_needed()
            is_fast = (
                speed_profile in {"thunder", "fast"}
                or getattr(page, "_speed_profile", "") in {"thunder", "fast"}
            )
            # Humanized cursor approach (skip in thunder/fast modes for maximum speed)
            if not is_fast:
                try:
                    if hasattr(page, "mouse") and hasattr(field, "bounding_box"):
                        box = field.bounding_box()
                        if box:
                            dest_x = box["x"] + box["width"] * random.uniform(0.25, 0.75)
                            dest_y = box["y"] + box["height"] * random.uniform(0.25, 0.75)
                            page.mouse.move(dest_x, dest_y, steps=random.randint(6, 12))
                except Exception:
                    pass
                field.click()
            else:
                try:
                    field.click(timeout=800)
                except Exception:
                    pass
            text_str = str(value)
            typed = False
            if is_fast:
                try:
                    # 50x Fast & Thunder: Instant Direct DOM fill (zero typing delay)
                    field.fill(text_str)
                    typed = True
                except Exception:
                    pass
            if not typed:
                try:
                    # Humanized keystroke cadence for slow/stealth modes
                    if len(text_str) > 2 and not is_fast:
                        try:
                            field.fill("")
                        except Exception:
                            pass
                        field.press_sequentially(text_str, delay=random.randint(15, 38))
                        typed = True
                    else:
                        field.fill(text_str)
                        typed = True
                except Exception:
                    pass
            if not typed:
                try:
                    field.fill(text_str)
                except Exception:
                    field.press_sequentially(text_str, delay=1 if is_fast else random.randint(10, 20))
            if is_fast and typed:
                return True
            try:
                actual = field.input_value().strip()
            except Exception:
                try:
                    actual = (field.inner_text() or "").strip()
                except Exception:
                    actual = ""
            expected = text_str.strip()
            if actual == expected or expected in actual:
                return True
            # Fallback if initial fill needs explicit clear
            try:
                field.fill("")
            except Exception:
                pass
            field.press_sequentially(text_str, delay=random.randint(8, 20))
            try:
                actual = field.input_value().strip()
            except Exception:
                try:
                    actual = (field.inner_text() or "").strip()
                except Exception:
                    actual = ""
            if actual == expected or expected in actual:
                return True
            # Facebook formats numeric prices with a currency prefix (for
            # example, input 500 becomes Rs500). Validate the numeric content.
            expected_digits = re.sub(r"\D", "", expected)
            actual_digits = re.sub(r"\D", "", actual)
            return bool(expected_digits and expected_digits == actual_digits)
        except Exception:
            return False

    @classmethod
    def _set_value(cls, page, label: str, value, alternatives: tuple[str, ...] = ()) -> bool:
        """Sets a select-style control or falls back to a text/number field."""
        if value in (None, ""):
            return False
        return cls._select_option(page, label, str(value), alternatives) or cls._fill(
            page, str(value), label, *alternatives
        )

    @classmethod
    def _set_toggle(cls, page, enabled: bool, *names: str) -> bool:
        """Sets a Facebook checkbox/switch only when its state differs."""
        if not enabled:
            return True
        controls = []
        for name in names:
            pattern = re.compile(rf"\b{re.escape(name)}\b", re.I) if len(name.split()) > 1 else re.compile(re.escape(name), re.I)
            if hasattr(page, "get_by_role"):
                try:
                    controls.extend((
                        page.get_by_role("checkbox", name=pattern),
                        page.get_by_role("switch", name=pattern),
                    ))
                except Exception:
                    pass
            if hasattr(page, "locator"):
                try:
                    controls.extend((
                        page.locator('[role="checkbox"], [role="switch"]').filter(has_text=pattern),
                        page.locator("label").filter(has_text=pattern).locator(
                            '[role="checkbox"], [role="switch"], input[type="checkbox"]'
                        ),
                        page.locator(
                            f'[role="checkbox"][aria-label*="{name}" i], '
                            f'[role="switch"][aria-label*="{name}" i]'
                        ),
                        page.locator(f'div:has-text("{name}")').locator('[role="checkbox"], [role="switch"], input[type="checkbox"]').last,
                        page.locator(f'label:has-text("{name}") input[type="checkbox"]'),
                        page.locator(f'div[role="checkbox"]:has-text("{name}"), div[role="switch"]:has-text("{name}")'),
                        page.locator(f'label:has-text("{name}")'),
                    ))
                except Exception:
                    pass
        control = cls._first_visible(controls)
        if not control:
            return False
        try:
            state = control.get_attribute("aria-checked")
            if state is None:
                try:
                    state = "true" if control.is_checked() else "false"
                except Exception:
                    state = "false"
            if state != "true":
                try:
                    control.scroll_into_view_if_needed()
                except Exception:
                    pass
                try:
                    control.click(timeout=1500)
                except Exception:
                    try:
                        control.click(force=True, timeout=1500)
                    except Exception:
                        control.click()
                is_fast_toggle = getattr(page, "_speed_profile", "") in {"thunder", "fast"}
                page.wait_for_timeout(45 if is_fast_toggle else 300)
            verified = control.get_attribute("aria-checked")
            if verified is not None:
                return verified == "true"
            try:
                return control.is_checked()
            except Exception:
                return True
        except Exception:
            return False

    @classmethod
    def _expand_more_details(cls, page) -> bool:
        """Opens Facebook's collapsible optional-fields section."""
        try:
            cands = []
            if hasattr(page, "get_by_role"):
                try:
                    cands.append(page.get_by_role("button", name=re.compile("More details", re.I)))
                except Exception:
                    pass
            if hasattr(page, "locator"):
                try:
                    cands.append(page.locator('[role="button"][aria-expanded]').filter(
                        has_text=re.compile("More details", re.I)
                    ))
                except Exception:
                    pass
            button = cls._first_visible(cands)
            if not button:
                # The section may already be expanded and its button virtualized.
                return bool(cls._field(page, "Description") or (hasattr(page, "locator") and page.locator('[role="checkbox"]').count()))
            if button.get_attribute("aria-expanded") == "true":
                return True
            button.scroll_into_view_if_needed()
            button.click()
            deadline = time.monotonic() + 6.0
            while time.monotonic() < deadline:
                if button.get_attribute("aria-expanded") == "true":
                    return True
                page.wait_for_timeout(50)
        except Exception:
            return False
        return False

    @classmethod
    def _payloads(cls, group: dict) -> list[dict]:
        if group.get("mode") == "products" and group.get("products"):
            products = list(group["products"])
            # 1. Collect group-level or product-level locations pool
            raw_group_locs = group.get("locations") or group.get("product_locations") or []
            group_loc_pool = parse_location_entries(raw_group_locs)
            if not group_loc_pool:
                for prod in products:
                    p_locs = prod.get("locations") or prod.get("location")
                    if p_locs:
                        group_loc_pool.extend(parse_location_entries(p_locs))
                seen_locs = set()
                unique_pool = []
                for l in group_loc_pool:
                    if l and l.casefold() not in seen_locs:
                        seen_locs.add(l.casefold())
                        unique_pool.append(l)
                group_loc_pool = unique_pool

            # Allocate single non-repeating location to each listing
            allocated_locations = allocate_locations(group_loc_pool, len(products), strategy="unique_first")

            payloads = []
            for index, product in enumerate(products):
                item = dict(product)
                loc = allocated_locations[index] if index < len(allocated_locations) else ""
                if not loc:
                    prod_locs = parse_location_entries(item.get("locations") or item.get("location"))
                    loc = prod_locs[0] if prod_locs else ""

                item["_listing_index"] = index
                candidate_locs: list[str] = []
                if loc:
                    candidate_locs.append(loc)
                prod_locs = parse_location_entries(item.get("locations") or item.get("location"))
                for pl in prod_locs:
                    if pl and pl.casefold() not in {c.casefold() for c in candidate_locs}:
                        candidate_locs.append(pl)
                for gl in group_loc_pool:
                    if gl and gl.casefold() not in {c.casefold() for c in candidate_locs}:
                        candidate_locs.append(gl)

                if candidate_locs:
                    item["location"] = candidate_locs[0]
                    item["locations"] = candidate_locs
                elif item.get("location"):
                    clean_l = str(item["location"]).strip()
                    item["location"] = clean_l
                    item["locations"] = [clean_l]
                else:
                    item["locations"] = []
                if isinstance(item.get("options"), dict):
                    for opt_k, opt_v in item["options"].items():
                        item.setdefault(opt_k, opt_v)
                raw_imgs = item.get("images") or item.get("image_folder") or item.get("folder") or []
                item["images"] = cls._collect_image_files(raw_imgs)
                payloads.append(item)
            return payloads
        standard = dict(group.get("standard", {}))
        titles = [str(item).strip() for item in standard.get("titles", []) if str(item).strip()]
        if not titles:
            return []
        try:
            requested = max(1, int(standard.get("tabs", len(titles))))
        except (TypeError, ValueError):
            requested = len(titles)

        # v3.5 Allocators: Multi-descriptions, multi-tags, and unique-first images
        descriptions_pool = standard.get("descriptions", [])
        if isinstance(descriptions_pool, str):
            descriptions_pool = [descriptions_pool] if descriptions_pool.strip() else []
        if not descriptions_pool and standard.get("description"):
            descriptions_pool = [standard.get("description", "")]
        allocated_descriptions = allocate_descriptions(
            descriptions_pool,
            fallback_description=str(standard.get("description", "") or ""),
            listing_count=requested,
            strategy=str(standard.get("description_mode", "Rotate") or "Rotate"),
        )

        tags_pool = standard.get("tag_sets", []) or standard.get("tags", [])
        if isinstance(tags_pool, str):
            tags_pool = [tags_pool] if tags_pool.strip() else []
        allocated_tags = allocate_tags(
            tags_pool,
            listing_count=requested,
            strategy=str(standard.get("tag_mode", "Rotate") or "Rotate"),
        )

        images_pool = standard.get("images", [])
        if isinstance(images_pool, str):
            images_pool = [images_pool] if images_pool.strip() else []
        image_strat = str(
            standard.get("image_allocation_strategy")
            or standard.get("image_strategy")
            or standard.get("image_mode")
            or "unique_first"
        ).strip()
        if image_strat.casefold() in {"all_in_each", "all", "all_photos", "all_pictures", "all in each"}:
            allocated_images = [list(images_pool) for _ in range(requested)]
        else:
            images_per_listing = max(1, int(standard.get("images_per_listing", 1) or 1))
            allocated_images = allocate_images(
                images_pool,
                listing_count=requested,
                images_per_listing=images_per_listing,
                strategy=image_strat,
            )

        payloads = []
        for index in range(requested):
            item = dict(standard)
            item["title"] = titles[index % len(titles)]
            item["price"] = standard.get("min_price") or standard.get("max_price") or ""
            item["_listing_index"] = index
            if isinstance(item.get("options"), dict):
                for opt_k, opt_v in item["options"].items():
                    item.setdefault(opt_k, opt_v)
            if allocated_descriptions and index < len(allocated_descriptions):
                item["description"] = allocated_descriptions[index]
            if allocated_tags and index < len(allocated_tags) and allocated_tags[index]:
                item["tags"] = allocated_tags[index]
            if allocated_images and index < len(allocated_images) and allocated_images[index]:
                item["images"] = allocated_images[index]
            locations = [str(value).strip() for value in standard.get("locations", []) if str(value).strip()]
            if locations:
                assigned_loc = locations[index % len(locations)]
                item["location"] = assigned_loc
                rem = [l for l in locations if l.casefold() != assigned_loc.casefold()]
                item["locations"] = [assigned_loc, *rem]
            else:
                item["locations"] = []
            payloads.append(item)
        return payloads

    @classmethod
    def _select_option(cls, page, label: str, value: str, alternatives: tuple[str, ...] = ()) -> bool:
        if not value:
            return False
        pattern = re.compile(re.escape(label), re.I)

        def find_combo():
            combo_candidates = [
                page.get_by_role("combobox", name=pattern),
                page.get_by_role("button", name=pattern),
                page.locator(f'[aria-label="{label}"]'),
                page.locator(f'[aria-label*="{label}" i]'),
            ]
            if label.casefold() == "condition":
                combo_candidates.extend((
                    page.locator('[role="button"]').filter(has_text=re.compile(r"^(New|Used|Condition)", re.I)),
                    page.locator('label').filter(has_text=pattern).locator('xpath=..').locator('[role="button"], [role="combobox"]').first,
                ))
            if label.casefold() in {"availability", "stock"}:
                combo_candidates.extend((
                    page.locator('[role="button"], [role="combobox"]').filter(
                        has_text=re.compile(r"^(List as single item|Single item|List as in stock|In stock|Availability)", re.I)
                    ),
                    page.locator('label').filter(has_text=pattern).locator('xpath=..').locator('[role="button"], [role="combobox"]').first,
                    page.locator('[aria-label*="single item" i]'),
                    page.locator('[aria-label*="in stock" i]'),
                    page.locator('[aria-label*="Availability" i]'),
                ))
            combo_candidates.append(page.get_by_text(pattern, exact=True))
            return cls._first_ready(combo_candidates)

        cls._dismiss_safe_overlays(page)
        combo = None
        combo_deadline = time.monotonic() + 6.0
        while time.monotonic() < combo_deadline and not combo:
            combo = find_combo()
            if not combo:
                try:
                    page.wait_for_timeout(50)
                except Exception:
                    pass
        if not combo:
            _dp_log("OPTION_CONTROL_NOT_READY", "select control did not become actionable", field=label)
            return False
        candidates = (value, *alternatives)
        requested = {candidate.casefold() for candidate in candidates if candidate}
        try:
            current = cls._control_text(combo)
            if any(candidate in current for candidate in requested):
                return True
            if combo.get_attribute("aria-expanded") != "true":
                if not cls._click_control(combo, timeout_ms=4000):
                    _dp_log("OPTION_OPEN_FAILED", "select control was found but did not open", field=label)
                    return False
        except Exception:
            return False

        selected_candidate = ""
        option_deadline = time.monotonic() + 6.0
        while time.monotonic() < option_deadline and not selected_candidate:
            for candidate in candidates:
                option_pattern = re.compile(rf"^\s*{re.escape(candidate)}\s*$", re.I)
                partial_pattern = re.compile(rf"{re.escape(candidate)}", re.I)
                option = cls._first_ready((
                    page.get_by_role("option", name=option_pattern),
                    page.get_by_role("radio", name=option_pattern),
                    page.get_by_role("menuitemradio", name=option_pattern),
                    page.get_by_role("menuitem", name=option_pattern),
                    page.get_by_role("button", name=option_pattern),
                    page.locator('[role="option"], [role="radio"], [role="menuitemradio"]').filter(has_text=partial_pattern),
                    page.get_by_text(candidate, exact=True),
                    page.get_by_text(option_pattern),
                    page.locator('span, div').filter(has_text=option_pattern),
                ))
                if option and cls._click_control(option, timeout_ms=4000):
                    selected_candidate = candidate.casefold()
                    break
            if not selected_candidate:
                try:
                    page.wait_for_timeout(50)
                except Exception:
                    pass

        if selected_candidate:
            verify_deadline = time.monotonic() + 5.0
            while time.monotonic() < verify_deadline:
                current_combo = find_combo()
                if current_combo and selected_candidate in cls._control_text(current_combo):
                    _dp_log("OPTION_ACCEPTED", "Facebook accepted select value", field=label)
                    return True
                checked_pattern = re.compile(rf"^\s*{re.escape(selected_candidate)}\s*$", re.I)
                checked = cls._first_visible((
                    page.locator('[role="option"][aria-selected="true"]').filter(has_text=checked_pattern),
                    page.locator('[role="radio"][aria-checked="true"]').filter(has_text=checked_pattern),
                    page.locator('[role="menuitemradio"][aria-checked="true"]').filter(has_text=checked_pattern),
                ))
                if checked:
                    _dp_log("OPTION_ACCEPTED", "Facebook marked select value as chosen", field=label)
                    return True
                try:
                    page.wait_for_timeout(50)
                except Exception:
                    pass

        _dp_log("OPTION_SELECTION_FAILED", "select option was not accepted before timeout", field=label)
        try:
            page.keyboard.press("Escape")
        except Exception:
            pass
        return False

    @classmethod
    def _collect_image_files(cls, raw_images) -> list[str]:
        """Gather all valid image file paths from strings, lists, or folder directories."""
        if not raw_images:
            return []
        items = raw_images if isinstance(raw_images, (list, tuple, set)) else [raw_images]
        collected = []
        for item in items:
            if not item:
                continue
            cleaned = cls._clean_image_path(str(item).strip().strip('"').strip("'"))
            if not cleaned:
                continue
            p = Path(cleaned)
            if p.is_dir():
                for ext in ("*.jpg", "*.jpeg", "*.png", "*.webp", "*.bmp", "*.JPG", "*.JPEG", "*.PNG", "*.WEBP", "*.mp4", "*.mov", "*.m4v", "*.webm", "*.MP4", "*.MOV"):
                    collected.extend(str(f.resolve(strict=False)) for f in p.glob(ext))
            elif p.is_file():
                collected.append(str(p.resolve(strict=False)))
        # Deduplicate preserving order
        seen = set()
        result = []
        for img in collected:
            if img not in seen:
                seen.add(img)
                result.append(img)
        return result

    @staticmethod
    def _clean_image_path(raw_path: str) -> str:
        s = str(raw_path or "").strip()
        if s.startswith("file:///"):
            s = s[8:]
        elif s.startswith("file://"):
            s = s[7:]
        # URL decode if needed (e.g. %20 -> space)
        if "%" in s:
            try:
                s = unquote(s)
            except Exception:
                pass
        return os.path.normpath(s)

    IMAGE_OPTIMIZE_THRESHOLD_BYTES = 350 * 1024

    IMAGE_OPTIMIZE_MAX_DIM = 1600

    IMAGE_OPTIMIZE_JPEG_QUALITY = 82

    @classmethod
    def _optimize_image_for_upload(cls, image_path: str, account_id: str = "") -> str:
        """Compress oversized local photos (>350 KB) into <=1600px JPEG in a persistent hash cache,
        with optional per-account deterministic corner-pixel jitter so multi-account uploads
        never share identical binary MD5/SHA1 hashes.

        Facebook Marketplace downscales uploaded photos to <=1600px on its servers anyway.
        Pre-optimizing locally cuts upload payload by 85-97% (saving massive proxy bandwidth)
        and accelerates photo upload settlement by 5x-20x.
        """
        if not image_path:
            return image_path
        if os.environ.get("PYTEST_CURRENT_TEST") and not os.environ.get("LASHARY_TEST_IMAGE_OPTIMIZER"):
            return image_path
        try:
            src = Path(image_path)
            if not src.is_file():
                return image_path
            stat = src.stat()
            acct_tag = str(account_id or "").strip()
            if stat.st_size <= cls.IMAGE_OPTIMIZE_THRESHOLD_BYTES and not acct_tag:
                return image_path

            import tempfile
            from PIL import Image, ImageOps

            key_raw = f"{src.resolve()}:{stat.st_size}:{int(stat.st_mtime_ns)}:{cls.IMAGE_OPTIMIZE_MAX_DIM}:{cls.IMAGE_OPTIMIZE_JPEG_QUALITY}:{acct_tag}"
            digest = hashlib.sha1(key_raw.encode("utf-8", errors="ignore")).hexdigest()[:16]
            base_cache = Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / "Lashary" / "img_upload_cache"
            base_cache.mkdir(parents=True, exist_ok=True)
            safe_stem = re.sub(r"[^A-Za-z0-9_-]", "_", src.stem)[:32] or "img"
            cached_path = base_cache / f"{safe_stem}_{digest}.jpg"
            if cached_path.is_file() and cached_path.stat().st_size > 0:
                return str(cached_path)

            with Image.open(src) as img:
                img = ImageOps.exif_transpose(img)
                if img.mode not in ("RGB", "L"):
                    bg = Image.new("RGB", img.size, (255, 255, 255))
                    if "A" in img.getbands():
                        bg.paste(img, mask=img.getchannel("A"))
                    else:
                        bg.paste(img)
                    img = bg
                elif img.mode == "L":
                    img = img.convert("RGB")
                img.thumbnail((cls.IMAGE_OPTIMIZE_MAX_DIM, cls.IMAGE_OPTIMIZE_MAX_DIM), Image.Resampling.LANCZOS)
                if acct_tag and img.width >= 8 and img.height >= 8:
                    seed_bytes = hashlib.sha256(f"{acct_tag}:{digest}".encode("utf-8")).digest()
                    # Jitter 2x2 macroblocks across distinct 8x8 DCT cells with strong deltas
                    # so high-frequency chroma/luma quantization never collapses distinct accounts.
                    blocks = [
                        (0, 0),
                        (img.width - 2, 0),
                        (0, img.height - 2),
                        (img.width - 2, img.height - 2),
                    ]
                    for idx, (bx, by) in enumerate(blocks):
                        mag_r = 12 + (seed_bytes[(idx * 3) % len(seed_bytes)] % 16)
                        mag_g = 12 + (seed_bytes[(idx * 3 + 1) % len(seed_bytes)] % 16)
                        mag_b = 12 + (seed_bytes[(idx * 3 + 2) % len(seed_bytes)] % 16)
                        for dx in (0, 1):
                            for dy in (0, 1):
                                px = img.getpixel((bx + dx, by + dy))
                                if isinstance(px, tuple) and len(px) >= 3:
                                    nr = px[0] + mag_r if px[0] + mag_r <= 255 else max(0, px[0] - mag_r)
                                    ng = px[1] + mag_g if px[1] + mag_g <= 255 else max(0, px[1] - mag_g)
                                    nb = px[2] + mag_b if px[2] + mag_b <= 255 else max(0, px[2] - mag_b)
                                    img.putpixel((bx + dx, by + dy), (nr, ng, nb))
                img.save(cached_path, format="JPEG", quality=cls.IMAGE_OPTIMIZE_JPEG_QUALITY, optimize=True)

            if cached_path.is_file():
                cached_size = cached_path.stat().st_size
                if cached_size > 0 and (cached_size < stat.st_size or acct_tag):
                    saved = max(0, stat.st_size - cached_size)
                    cls._bandwidth_saved_bytes += saved
                    cls._photos_optimized_count += 1
                    return str(cached_path)
        except Exception:
            pass
        return image_path

    def _prewarm_batch_images(self, payloads: list[dict], account_id: str = "") -> None:
        """Pre-compress all batch listing images in parallel before browser form interactions begin."""
        if os.environ.get("PYTEST_CURRENT_TEST") and not os.environ.get("LASHARY_TEST_IMAGE_OPTIMIZER"):
            return
        try:
            all_paths: list[str] = []
            seen: set[str] = set()
            for item in payloads:
                raw_imgs = item.get("images") or item.get("image_path") or item.get("photo_folder") or item.get("photos")
                for p in self._collect_image_files(raw_imgs)[:10]:
                    if p not in seen:
                        seen.add(p)
                        all_paths.append(p)
            if len(all_paths) <= 1:
                for p in all_paths:
                    self._optimize_image_for_upload(p, account_id=account_id)
                return
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=min(4, len(all_paths))) as pool:
                list(pool.map(lambda p: self._optimize_image_for_upload(p, account_id=account_id), all_paths))
        except Exception:
            pass

    def _upload_listing_images(self, page, raw_images) -> bool:
        """Upload one or many listing photos through the same reliable path.

        The first path is the Marketplace cover image because the listing editor
        stores the user-selected cover at index zero. A single image is valid and
        must not fall through a multi-image-only path. Supports folder paths and file lists.
        """
        cleaned = self._collect_image_files(raw_images)
        req = getattr(self, "_current_request", None)
        acct_id = str(getattr(getattr(req, "account", None), "id", "") or "")
        images = [self._optimize_image_for_upload(p, account_id=acct_id) for p in cleaned[:10]]
        if not images:
            return False
        upload_value = images[0] if len(images) == 1 else images
        selectors = (
            'input[type="file"][accept*="image"]',
            'input[type="file"][accept*="video"]',
            'input[type="file"][accept*="media"]',
            'input[type="file"]',
        )
        for selector in selectors:
            try:
                candidates = page.locator(selector)
                raw_count = candidates.count()
                count = int(raw_count) if isinstance(raw_count, (int, float)) else 1
            except Exception:
                continue
            for index in range(min(6, count)):
                try:
                    field = candidates.nth(index)
                    field.set_input_files(upload_value)
                    return True
                except Exception:
                    continue
        return False

    def _fill_listing(self, page, payload: dict, include_location: bool = True) -> tuple[int, list[str]]:
        cls = type(self)
        try:
            page._speed_profile = getattr(self, "_active_speed_profile", "normal")
        except Exception:
            pass
        kind = str(payload.get("_listing_kind", "item")).casefold()
        if kind in {"vehicle", "property"}:
            return self._fill_special_listing(page, payload, kind, include_location=include_location)
        actions = 0
        missing: list[str] = []

        if self._upload_listing_images(page, payload.get("images", [])):
            actions += 1
        else:
            missing.append("Photos")

        for key, label in (("title", "Title"), ("price", "Price")):
            if cls._fill(page, payload.get(key, ""), label, speed_profile=getattr(self, "_active_speed_profile", "normal")):
                actions += 1
            else:
                missing.append(label)
        category = str(payload.get("category", ""))
        category_aliases = {
            "home & garden": ("Garden", "Household"),
            "general": ("Miscellaneous",),
            "electronics": ("Electronics & computers",),
            "phones": ("Mobile phones",),
        }
        option_fields = [
            ("Category", category, category_aliases.get(category.casefold(), ())),
            ("Condition", payload.get("condition", ""), ()),
        ]
        for label, value, alternatives in option_fields:
            if cls._select_option(page, label, value, alternatives):
                actions += 1
            else:
                missing.append(label)

        description = payload.get("description", "")
        availability = str(payload.get("availability") or "").strip()
        avail_aliases = {
            "single": "List as Single Item",
            "in_stock": "List as In Stock",
            "stock": "List as In Stock",
            "list as single item": "List as Single Item",
            "list as in stock": "List as In Stock",
            "single item": "List as Single Item",
            "in stock": "List as In Stock",
        }
        target_avail = avail_aliases.get(availability.casefold(), availability or "List as Single Item")

        def _is_toggle_enabled(key: str) -> bool:
            val = payload.get(key)
            if val is True or str(val).lower() in ("true", "1", "yes"):
                return True
            opts = payload.get("options")
            if isinstance(opts, dict):
                opt_val = opts.get(key)
                if opt_val is True or str(opt_val).lower() in ("true", "1", "yes"):
                    return True
            return False

        toggle_options = (
            ("hide_from_friends", ("Hide from friends", "Hide from friend"), False),
            ("door_dropoff", ("Door drop-off", "Door drop off", "Door dropoff", "Drop-off", "Drop off"), False),
            ("door_pickup", ("Door pickup", "Door pick-up", "Door pick up", "Pick-up", "Pick up"), False),
            ("public_meetup", ("Public meetup", "Public meet up", "Public meeting"), False),
        )
        # Only include locations in the "needs more details" check if we are
        # going to fill location during this call (include_location=True).
        # In DRAFT_PUBLISH Phase 1, location is deferred, so expanding the
        # More Details accordion for it is unnecessary and should be skipped.
        needs_more_details = bool(description or payload.get("tags") or target_avail) or any(
            _is_toggle_enabled(key) for key, _, _ in toggle_options
        ) or (include_location and bool(payload.get("locations")))
        if needs_more_details:
            cls._expand_more_details(page)

        if target_avail:
            if "stock" in target_avail.casefold():
                avail_target = "List as In Stock"
                avail_alts = ("In Stock", "In stock", "List as in stock", "More than 1 available")
            else:
                avail_target = "List as Single Item"
                avail_alts = ("Single Item", "Single item", "List as single item", "Only 1 available")
            if cls._select_option(page, "Availability", avail_target, avail_alts):
                actions += 1

        if cls._fill(page, description, "Description", speed_profile=getattr(self, "_active_speed_profile", "normal")):
            actions += 1

        raw_tags = payload.get("tags")
        if raw_tags:
            if isinstance(raw_tags, str):
                tags_list = [t.strip() for t in raw_tags.split(",") if t.strip()]
            elif isinstance(raw_tags, (list, tuple)):
                tags_list = []
                for item in raw_tags:
                    if isinstance(item, str):
                        tags_list.extend(t.strip() for t in item.split(",") if t.strip())
                    elif isinstance(item, (list, tuple)):
                        tags_list.extend(str(t).strip() for t in item if str(t).strip())
                    else:
                        tags_list.append(str(item).strip())
            else:
                tags_list = [str(raw_tags).strip()]

            clean_tags = []
            for t in tags_list:
                cleaned_tag = t.lstrip("#").strip()
                if cleaned_tag and cleaned_tag not in clean_tags and len(cleaned_tag) >= 2:
                    clean_tags.append(cleaned_tag)
            clean_tags = clean_tags[:18]

            if clean_tags:
                tags_entered = 0
                if hasattr(page, "keyboard"):
                    is_fast_tags = getattr(self, "_active_speed_profile", "normal") in {"thunder", "fast", "normal"}
                    cur_field = cls._field(page, "Product tags", "Product Tags", "Tags", "Tag")
                    if cur_field and hasattr(cur_field, "is_visible") and cur_field.is_visible():
                        try:
                            cur_field.click(timeout=600)
                        except Exception:
                            pass
                        for tag in clean_tags:
                            try:
                                if is_fast_tags and hasattr(cur_field, "fill"):
                                    cur_field.fill(tag)
                                elif hasattr(cur_field, "press_sequentially"):
                                    cur_field.press_sequentially(tag, delay=10 if is_fast_tags else 35)
                                else:
                                    cur_field.fill(tag)
                                page.keyboard.press("Enter")
                                page.wait_for_timeout(15 if is_fast_tags else 100)
                                tags_entered += 1
                            except Exception:
                                break
                    if tags_entered > 0:
                        actions += 1

        for key, names, required in toggle_options:
            if not _is_toggle_enabled(key):
                continue
            if cls._set_toggle(page, True, *names):
                actions += 1

        locations = [str(loc).strip() for loc in (payload.get("locations") or []) if str(loc).strip()]
        location = str(payload.get("location") or (locations[0] if locations else "")).strip()
        fallbacks: tuple[str, ...] = ()

        if include_location:
            if not location and not locations:
                missing.append("Location")
                return int(actions), missing

            # Try Location on Page 1 first
            location_filled = self._select_location(
                page, location, fallbacks, candidate_locations=locations, payload=payload
            )

            # If Location is on Page 2 ("Delivery method" wizard step), click Next button to reach Page 2!
            if not location_filled:
                self._dismiss_open_dialogs(page)
                next_btn = cls._first_visible((
                    page.get_by_role("button", name=re.compile("^Next$", re.I)),
                    page.get_by_role("button", name=re.compile("Next", re.I)),
                    page.locator('[role="button"]:has-text("Next")'),
                ))
                if next_btn and next_btn.is_enabled():
                    try:
                        next_btn.click()
                        page.wait_for_timeout(self._timing_ms(150, 800, 1500))
                        self._dismiss_open_dialogs(page)
                        location_filled = self._select_location(
                            page, location, fallbacks, candidate_locations=locations, payload=payload
                        )
                        if location_filled:
                            actions += 1
                            for key, names, _ in toggle_options:
                                if _is_toggle_enabled(key):
                                    cls._set_toggle(page, True, *names)
                        else:
                            missing.append("Location")
                    except Exception:
                        missing.append("Location")
                else:
                    missing.append("Location")
            else:
                actions += 1
        # When include_location=False (Phase-1 DRAFT_PUBLISH), skip location entirely.
        # Facebook may still allow Save Draft without a location set.

        return int(actions), missing

    def _fill_special_listing(self, page, payload: dict, kind: str, include_location: bool = True) -> tuple[int, list[str]]:
        cls = type(self)
        actions = 0
        missing: list[str] = []

        # Facebook generates titles from the structured fields in some
        # regions, but still shows a Title box in others.
        if payload.get("title") and cls._fill(page, payload["title"], "Title"):
            actions += 1
        if cls._fill(page, payload.get("price", ""), "Price"):
            actions += 1
        else:
            missing.append("Price")

        if kind == "vehicle":
            fields = (
                ("Vehicle type", "vehicle_type", ("Type",), True),
                ("Year", "year", (), True),
                ("Make", "make", (), True),
                ("Model", "model", (), True),
                ("Mileage", "mileage", ("Odometer",), False),
                ("Body style", "body_style", ("Body type",), False),
                ("Exterior color", "exterior_color", ("Exterior colour",), False),
                ("Interior color", "interior_color", ("Interior colour",), False),
                ("Transmission", "transmission", (), False),
                ("Fuel type", "fuel", ("Fuel",), False),
                ("Title status", "title_status", (), False),
            )
        else:
            fields = (
                ("Home type", "home_type", ("Property type",), True),
                ("Listing type", "listing_type", ("For rent or sale",), False),
                ("Bedrooms", "bedrooms", ("Number of bedrooms",), True),
                ("Bathrooms", "bathrooms", ("Number of bathrooms",), True),
                ("Square feet", "square_feet", ("Property size",), False),
                ("Property address", "address", ("Address",), True),
                ("Laundry", "laundry", (), False),
                ("Parking", "parking", (), False),
                ("Air conditioning", "air_conditioning", ("AC",), False),
                ("Heating", "heating", (), False),
            )
        for label, key, alternatives, required in fields:
            value = payload.get(key, "")
            if not value:
                if required:
                    missing.append(label)
                continue
            if cls._set_value(page, label, value, alternatives):
                actions += 1
            elif required:
                missing.append(label)

        cls._expand_more_details(page)
        if payload.get("description") and cls._fill(page, payload["description"], "Description"):
            actions += 1
        if kind == "property":
            for key, labels in (
                ("cats_allowed", ("Cats allowed", "Cats are allowed")),
                ("dogs_allowed", ("Dogs allowed", "Dogs are allowed")),
            ):
                if payload.get(key):
                    if cls._set_toggle(page, True, *labels):
                        actions += 1
                    else:
                        missing.append(labels[0])

        locations = [str(loc).strip() for loc in (payload.get("locations") or []) if str(loc).strip()]
        location = str(payload.get("location") or (locations[0] if locations else "")).strip()
        if include_location:
            if location or locations:
                fallbacks: tuple[str, ...] = ()
                if self._select_location(page, location, fallbacks, candidate_locations=locations, payload=payload):
                    actions += 1
                else:
                    missing.append("Location")
            else:
                missing.append("Location")
        # When include_location=False (Phase-1 DRAFT_PUBLISH), skip location entirely.

        if self._upload_listing_images(page, payload.get("images", [])):
            actions += 1
        else:
            missing.append("Photos")
        return actions, missing

    def _publish_saved_draft_phase2(self, page) -> bool:
        """Executes Publish click in Phase 2 ONLY.

        Guarded: Must ONLY execute when self._current_phase == 'PHASE2_PUBLISH'.
        Raises RuntimeError for any other phase (including empty, None, or Phase 1).
        """
        if getattr(self, "_current_phase", None) != "PHASE2_PUBLISH":
            raise RuntimeError(
                f"PUBLISH IS ALLOWED ONLY IN PHASE2_PUBLISH; current_phase={getattr(self, '_current_phase', None)}"
            )

        self._dismiss_safe_overlays(page)
        final = self._wait_for_button(page, ("^Publish$", "^Publish listing$", "Publish"), timeout_seconds=15.0)
        if not final:
            next_button = self._wait_for_button(page, ("^Next$", "Next"), timeout_seconds=6.0)
            if next_button:
                try:
                    if not self._click_control(next_button, timeout_ms=5000):
                        return False
                    final = self._wait_for_button(page, ("^Publish$", "^Publish listing$", "Publish"), timeout_seconds=15.0)
                except Exception:
                    pass

        if final:
            return self._click_control(final, timeout_ms=5000)
        return False

    @staticmethod
    def _published_item_id(raw_url: str) -> str:
        match = re.search(r"/marketplace/item/(\d+)", str(raw_url or ""), re.I)
        return match.group(1) if match else ""

    @classmethod
    def _check_immediate_publish_confirmation(
        cls,
        page,
        timeout_seconds: float = 4.0,
    ) -> dict:
        """Check strong Facebook-owned signals immediately after one click."""
        deadline = time.monotonic() + max(0.1, min(8.0, float(timeout_seconds)))
        confirmation = re.compile(
            r"listing (?:is|was) (?:now )?(?:live|published)|published successfully|successfully published|"
            r"your listing has been published|your item is now listed|successfully listed on marketplace|"
            r"published|listing live",
            re.I,
        )
        while time.monotonic() < deadline:
            try:
                # 1. Check URL redirect
                listing_id = cls._published_item_id(str(getattr(page, "url", "") or ""))
                if listing_id:
                    return {"confirmed": True, "signal": "published_item_url", "listing_id": listing_id}
                
                # 2. Check toast alert notifications
                toasts = page.locator('[role="alert"], [aria-live="polite"], div[role="status"]').all()
                for toast in toasts:
                    try:
                        if toast.is_visible():
                            txt = toast.inner_text(timeout=200).casefold()
                            if any(k in txt for k in ("published", "listing is live", "now listed", "success")):
                                return {"confirmed": True, "signal": "facebook_toast_notification", "listing_id": ""}
                    except Exception:
                        pass

                # 3. Check visible confirmation text
                text = page.get_by_text(confirmation, exact=False)
                if text.count() and text.first.is_visible():
                    return {"confirmed": True, "signal": "facebook_confirmation_text", "listing_id": ""}
                
                # 4. Check published item links
                links = page.locator('a[href*="/marketplace/item/"]').evaluate_all(
                    "els => els.map(el => el.href)"
                )
                for href in links:
                    listing_id = cls._published_item_id(str(href))
                    if listing_id:
                        return {"confirmed": True, "signal": "published_item_link", "listing_id": listing_id}
            except Exception:
                pass
            try:
                page.wait_for_timeout(100)
            except Exception:
                break
        return {"confirmed": False, "signal": "no_immediate_confirmation", "listing_id": ""}

    def _handle_publish_error_and_retry(self, page, max_retries: int = 3) -> dict:
        """Detect and dismiss Facebook transient error dialogs after Publish.

        Facebook Marketplace sometimes shows:
        - "Oops, something went wrong" with an OK button
        - "Listing couldn't be published" with OK / Got it
        - A generic error notification with a Close / Dismiss button

        This method detects these dialogs, clicks the dismissal button,
        waits briefly, and re-clicks Publish. Returns a dict with:
          retried: bool — whether any retry was performed
          retry_count: int — number of retries executed
          final_status: str — "success" | "gave_up" | "no_error"
        """
        error_patterns = re.compile(
            r"oops|something went wrong|couldn'?t be published|try again|"
            r"listing couldn'?t|error occurred|unable to publish|"
            r"we'?re sorry|temporarily unavailable|problem publishing",
            re.I,
        )
        dismiss_patterns = re.compile(
            r"^(OK|Got it|Close|Dismiss|Try Again|Retry)$", re.I
        )

        retried = False
        retry_count = 0

        for attempt in range(max_retries):
            try:
                # Anti-Suspension Shield: Never retry if Facebook signaled an account restriction or checkpoint
                restriction = self._account_restriction(page)
                if restriction:
                    _dp_log("PUBLISH_RETRY_ABORT", "account restriction or checkpoint detected; aborting retry to prevent suspension",
                            status=restriction.status, message=restriction.message)
                    return {
                        "retried": False,
                        "retry_count": retry_count,
                        "final_status": "account_restricted",
                        "restriction": restriction,
                    }

                # Check for visible error dialogs
                error_dialog = None
                dialog_text = ""
                for selector in (
                    'div[role="dialog"]',
                    'div[role="alertdialog"]',
                    'div[aria-modal="true"]',
                    'div[data-testid="dialog_root"]',
                ):
                    dialogs = page.locator(selector).all()
                    for dialog in dialogs:
                        try:
                            if dialog.is_visible(timeout=500):
                                text = dialog.inner_text(timeout=1000).strip()
                                if error_patterns.search(text):
                                    error_dialog = dialog
                                    dialog_text = text
                                    break
                        except Exception:
                            continue
                    if error_dialog:
                        break

                # Also check for toast/notification-style errors
                if not error_dialog:
                    for toast_sel in (
                        '[role="alert"]',
                        '[aria-live="assertive"]',
                        'div[role="status"]',
                    ):
                        toasts = page.locator(toast_sel).all()
                        for toast in toasts:
                            try:
                                if toast.is_visible(timeout=300):
                                    txt = toast.inner_text(timeout=500).strip()
                                    if error_patterns.search(txt):
                                        error_dialog = toast
                                        dialog_text = txt
                                        break
                            except Exception:
                                continue
                        if error_dialog:
                            break

                if not error_dialog:
                    # No error dialog found — publish is proceeding normally
                    return {
                        "retried": retried,
                        "retry_count": retry_count,
                        "final_status": "success" if retried else "no_error",
                    }

                # If error dialog contains explicit account suspension or disable text, DO NOT RETRY!
                dl_lower = dialog_text.lower()
                if any(kw in dl_lower for kw in ("we suspended", "account suspended", "was suspended", "has been suspended", "is suspended", "we disabled", "account disabled", "has been disabled", "is disabled", "checkpoint", "account locked")):
                    _dp_log("PUBLISH_RETRY_SAFETY_HALT", "error dialog indicates account suspension; aborting retry", text=dialog_text[:200])
                    return {
                        "retried": False,
                        "retry_count": retry_count,
                        "final_status": "safety_halt",
                    }

                # Found an error dialog — try to dismiss it
                _dp_log("PUBLISH_ERROR_DIALOG", "transient error detected; dismissing",
                        attempt=attempt + 1, max_retries=max_retries)

                dismissed = False
                # Try clicking buttons matching dismiss patterns
                buttons = error_dialog.locator('div[role="button"], button, a[role="button"]').all()
                for btn in buttons:
                    try:
                        if btn.is_visible(timeout=300):
                            btn_text = btn.inner_text(timeout=300).strip()
                            if dismiss_patterns.match(btn_text):
                                btn.click(timeout=2000)
                                dismissed = True
                                break
                    except Exception:
                        continue

                # Fallback: try clicking any visible button in the dialog
                if not dismissed:
                    for btn in buttons:
                        try:
                            if btn.is_visible(timeout=300):
                                btn.click(timeout=2000)
                                dismissed = True
                                break
                        except Exception:
                            continue

                # Last resort: press Escape or Enter
                if not dismissed:
                    try:
                        page.keyboard.press("Escape")
                        page.wait_for_timeout(500)
                    except Exception:
                        try:
                            page.keyboard.press("Enter")
                        except Exception:
                            pass

                retried = True
                retry_count += 1

                # Re-click Publish as soon as the button becomes ready after error dismissal
                publish_btn = self._wait_for_button(
                    page, ("^Publish$", "^Publish listing$", "Publish"),
                    timeout_seconds=5.0,
                )
                if publish_btn and publish_btn.is_enabled():
                    publish_btn.click()
                    page.wait_for_timeout(400)
                    _dp_log("PUBLISH_RETRY", "re-clicked Publish after error dismissal",
                            attempt=attempt + 1)
                else:
                    _dp_log("PUBLISH_RETRY_NO_BTN", "Publish button not found after error dismissal",
                            attempt=attempt + 1)

            except Exception as exc:
                _dp_log("PUBLISH_ERROR_HANDLER_EXCEPTION", str(exc)[:200], attempt=attempt + 1)
                continue

        return {
            "retried": retried,
            "retry_count": retry_count,
            "final_status": "gave_up" if retried else "no_error",
        }

    @classmethod
    def _collect_available_inventory(cls, page) -> dict:
        """Read the settled Available & in stock inventory without publishing."""
        try:
            page.goto(
                f"{cls.BASE_URL}/marketplace/you/selling",
                wait_until="domcontentloaded",
                timeout=30000,
            )
            status = cls._first_visible((
                page.get_by_role("button", name=re.compile("status options", re.I)),
                page.locator('[role="button"][aria-label*="status" i]'),
            ))
            if not status:
                return {"reliable": False, "count": 0, "ids": set(), "titles": []}
            status.click()
            option = cls._first_visible((
                page.get_by_role("radio", name="Available & in stock", exact=True),
                page.get_by_text("Available & in stock", exact=True),
            ))
            if not option:
                return {"reliable": False, "count": 0, "ids": set(), "titles": []}
            option.click()

            ids: set[str] = set()
            titles: list[str] = []
            stable_rounds = 0
            last_observation = (-1, -1)
            for _ in range(12):
                hrefs = page.locator('a[href*="/marketplace/item/"]').evaluate_all(
                    "els => els.map(el => el.href)"
                )
                for href in hrefs:
                    listing_id = cls._published_item_id(str(href))
                    if listing_id:
                        ids.add(listing_id)
                names = page.locator('[aria-label^="More options for"]:visible').evaluate_all(
                    "els => els.map(el => (el.getAttribute('aria-label') || '').replace(/^More options for\\s*/i, '').trim())"
                )
                titles = [str(name).strip() for name in names if str(name).strip()]
                observation = (len(ids), len(titles))
                stable_rounds = stable_rounds + 1 if observation == last_observation else 0
                last_observation = observation
                if stable_rounds >= 3:
                    break
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(350)

            body = " ".join(str(page.locator("body").inner_text(timeout=3000) or "").split()).casefold()
            progressbars = int(page.locator('[role="progressbar"]:visible').count())
            shell_present = "your listings" in body and "manage listings" in body
            explicit_empty = any(text in body for text in (
                "you don't have any active listings",
                "no active listings",
                "you don't have any listings",
                "no listings yet",
            ))
            return {
                "reliable": bool(ids) or bool(titles) or explicit_empty or (shell_present and progressbars == 0),
                "count": max(len(ids), len(titles)),
                "ids": ids,
                "titles": titles,
            }
        except Exception as exc:
            _dp_log("PUBLISH-SETTLEMENT", "available inventory unavailable", error=str(exc))
            return {"reliable": False, "count": 0, "ids": set(), "titles": []}

    @classmethod
    def _collect_current_draft_ids(cls, page) -> tuple[bool, set[str]]:
        try:
            if not cls._open_marketplace_drafts_view(page):
                return False, set()
            cards = cls._collect_all_draft_cards_info(
                page, max_scrolls=24, stable_rounds_required=4
            )
            return True, {
                str(card.get("draft_id") or "")
                for card in cards.values()
                if str(card.get("draft_id") or "")
            }
        except Exception:
            return False, set()

    def _poll_publish_settlement(
        self,
        selling_page,
        baseline: dict,
        clicked_records: list[dict],
        uncertain_records: list[dict],
        request: AutomationRequest,
    ) -> set[str]:
        """Boundedly reconcile uncertain clicks without ever clicking again."""
        if not uncertain_records:
            return set()
        try:
            timeout = float(request.settings.get("publish_settlement_timeout_seconds", 120.0))
        except (TypeError, ValueError):
            timeout = 120.0
        try:
            interval = float(request.settings.get("publish_settlement_poll_seconds", 2.0))
        except (TypeError, ValueError):
            interval = 2.0
        timeout = max(15.0, min(180.0, timeout))
        interval = max(0.5, min(5.0, interval))
        deadline = time.monotonic() + timeout
        baseline_reliable = bool((baseline or {}).get("reliable"))
        baseline_count = int((baseline or {}).get("count", 0) or 0)
        baseline_ids = set((baseline or {}).get("ids") or set())
        clicked_count = len(clicked_records)
        expected_titles = [
            str((record.get("payload") or {}).get("title") or record.get("product_title") or "").strip().casefold()
            for record in uncertain_records
        ]

        while time.monotonic() < deadline:
            snapshot = self._collect_available_inventory(selling_page)
            if baseline_reliable and snapshot.get("reliable"):
                current_count = int(snapshot.get("count", 0) or 0)
                new_ids = set(snapshot.get("ids") or set()) - baseline_ids
                active_delta = current_count - baseline_count
                titles = [str(value).casefold() for value in snapshot.get("titles") or []]
                titles_support = all(
                    not title or any(title == candidate or title in candidate for candidate in titles)
                    for title in expected_titles
                )
                strong_active_delta = active_delta >= clicked_count and (
                    len(new_ids) >= clicked_count or titles_support
                )
                if strong_active_delta:
                    known_draft_ids = {
                        str(record.get("facebook_draft_id") or "")
                        for record in clicked_records
                        if str(record.get("facebook_draft_id") or "")
                    }
                    drafts_reliable, current_draft_ids = self._collect_current_draft_ids(selling_page)
                    drafts_left = known_draft_ids & current_draft_ids
                    if new_ids or (known_draft_ids and drafts_reliable and not drafts_left):
                        return {str(record["id"]) for record in uncertain_records}
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            try:
                selling_page.wait_for_timeout(int(min(interval, remaining) * 1000))
            except Exception:
                break
        return set()

