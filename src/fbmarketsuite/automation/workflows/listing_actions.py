"""Warmup, engagement, scrape, create, publish-drafts, delete, and relist workflows."""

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


class ListingActionsMixin:
    def _dismiss_open_dialogs(self, page) -> None:
        """Closes any open post detail, reaction list, error notices, or unneeded popup dialogs.
        Also detects and dismisses the Facebook 'Oops, something went wrong' transient error dialog."""
        try:
            if not hasattr(page, "locator"):
                return
            try:
                oops = page.locator(
                    'div[role="dialog"]:has-text("something went wrong"), '
                    'div[role="dialog"]:has-text("Oops")'
                )
                if hasattr(oops, "first"):
                    oops = oops.first
                if oops and hasattr(oops, "is_visible") and oops.is_visible(timeout=300):
                    close_btn = oops.locator(
                        'button:has-text("Close"), [role="button"]:has-text("Close"), [aria-label="Close" i]'
                    )
                    if hasattr(close_btn, "first"):
                        close_btn = close_btn.first
                    if close_btn and hasattr(close_btn, "is_visible") and close_btn.is_visible(timeout=300):
                        try:
                            close_btn.click(timeout=1500)
                        except Exception:
                            if hasattr(page, "keyboard"):
                                page.keyboard.press("Escape")
                    else:
                        if hasattr(page, "keyboard"):
                            page.keyboard.press("Escape")
            except Exception:
                pass

            try:
                loc = page.locator('div[role="dialog"]')
                if hasattr(loc, "all"):
                    dialogs = loc.all()
                    for d in dialogs:
                        if hasattr(d, "is_visible") and d.is_visible():
                            close_btn = d.locator('button:has-text("Close"), [role="button"]:has-text("Close"), [aria-label="Close" i], [aria-label="Close dialog" i]')
                            if hasattr(close_btn, "first"):
                                close_btn = close_btn.first
                            if close_btn and hasattr(close_btn, "is_visible") and close_btn.is_visible(timeout=300):
                                close_btn.click(timeout=1200)
                            elif hasattr(page, "keyboard"):
                                page.keyboard.press("Escape")
            except Exception:
                pass
        except Exception:
            pass

    def _human_scroll(self, page, target_pixels: int, direction: int = 1) -> None:
        """Smooth, natural progressive downward mouse scrolling without unhinged jumping."""
        self._dismiss_open_dialogs(page)
        steps = random.randint(12, 20)
        accum = 0
        for step in range(steps):
            t = (step + 1) / steps
            # Smooth quadratic easing
            eased = t * t * (3 - 2 * t)
            target_accum = int(target_pixels * eased)
            step_delta = max(1, target_accum - accum)
            accum += step_delta
            try:
                page.mouse.wheel(0, step_delta * direction)
                page.wait_for_timeout(random.randint(40, 80))
            except Exception:
                break
        # Gentle natural pause after scrolling down
        try:
            page.wait_for_timeout(random.randint(400, 900))
        except Exception:
            pass

    def _warm_up_workflow(self, page, request: AutomationRequest, automatic: bool = True, limit: int = 30) -> AutomationResult:
        """Hyper-realistic human simulation: smooth inertial scrolling, video watching, marketplace inquiries, and authentic social engagement."""
        try:
            page.bring_to_front()
        except Exception:
            pass

        options = request.data_group or {}
        duration_mins = int(request.settings.get("warmup_duration_minutes") or options.get("durationMinutes") or 15)
        max_actions = int(request.settings.get("automation_max_actions") or options.get("maxActions") or limit)
        scroll_feed = bool(options.get("scrollFeed", True))
        # Warmup focuses directly on Facebook Feed & Reels unless Marketplace browsing is explicitly enabled
        browse_market = bool(options.get("browseMarketplace", False))
        view_stories = bool(options.get("viewStories", True))
        human_delays = bool(options.get("humanDelays", True))

        actions = 0
        likes_done = 0
        end_time = time.time() + min(duration_mins * 60, 3600)

        self._report_status(request, f"Starting realistic human warmup session ({duration_mins} min, up to {max_actions} actions)...")
        self._report_state(request, stage="Warming up", action="Starting authentic warmup session...", current=0, total=max_actions)

        try:
            # 1. Main Newsfeed Browsing with Smooth Progressive Scrolling, Direct Liking, and Clean Commenting
            if scroll_feed and time.time() < end_time and actions < max_actions:
                self._report_status(request, "Navigating to Facebook Newsfeed...")
                self._report_state(request, stage="Warming up", action="Browsing Newsfeed...", current=actions, total=max_actions)
                page.goto("https://www.facebook.com/", wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(random.randint(2500, 4500))
                self._dismiss_open_dialogs(page)

                feed_scrolls = min(max_actions - actions, random.randint(6, 12))
                for s_idx in range(feed_scrolls):
                    if time.time() >= end_time or actions >= max_actions:
                        break
                    if not self._wait_if_paused(request) or (request.is_cancelled and request.is_cancelled()):
                        break

                    scroll_px = random.randint(350, 650)
                    self._human_scroll(page, scroll_px)
                    delay = random.randint(2000, 4000) if human_delays else 1000
                    page.wait_for_timeout(delay)
                    actions += 1

                    self._report_status(request, f"Newsfeed: Reading posts naturally ({actions}/{max_actions} actions)")
                    self._report_state(request, stage="Warming up", action=f"Browsing Newsfeed ({actions}/{max_actions})", current=actions, total=max_actions)

                    # Organic Post Like: Strict button selector (avoids reaction list / who reacted popups)
                    if s_idx % 2 == 0 and actions < max_actions:
                        try:
                            # Target exact like button only, never reaction counter summary
                            like_buttons = page.locator('div[role="button"][aria-label="Like" i], div[role="button"][aria-label="Like this post" i]').all()
                            visible_likes = [btn for btn in like_buttons if btn.is_visible()]
                            if visible_likes:
                                target_like = visible_likes[0]
                                target_like.click(timeout=1500)
                                actions += 1
                                likes_done += 1
                                self._report_status(request, f"Newsfeed: Liked post organically ({actions}/{max_actions})")
                                page.wait_for_timeout(random.randint(1000, 2000))
                                # Immediately close any reaction list modal if opened accidentally
                                self._dismiss_open_dialogs(page)
                        except Exception:
                            self._dismiss_open_dialogs(page)

                    # Organic Friendly Comment: Enters text, submits, and cleanly closes comment modal
                    if s_idx == 2 and actions < max_actions:
                        try:
                            comment_boxes = page.locator('[aria-label*="Write a comment" i], [aria-label*="Leave a comment" i], div[role="textbox"]').all()
                            visible_boxes = [box for box in comment_boxes if box.is_visible()]
                            if visible_boxes:
                                target_box = visible_boxes[0]
                                target_box.click(timeout=2000)
                                page.wait_for_timeout(random.randint(600, 1000))
                                custom_raw = str(options.get("comments") or "").strip()
                                if custom_raw:
                                    warm_comments = [c.strip() for c in custom_raw.split(",") if c.strip()]
                                else:
                                    warm_comments = ["Awesome share!", "Looks great!", "Very nice 👍", "Great post!", "Nice!", "Haha love this 😂", "So true!"]
                                chosen_comment = random.choice(warm_comments if warm_comments else ["Great post!", "Nice 👍"])
                                target_box.press_sequentially(chosen_comment, delay=random.randint(50, 90))
                                page.wait_for_timeout(random.randint(600, 1200))
                                page.keyboard.press("Enter")
                                actions += 1
                                self._report_status(request, f"Newsfeed: Left authentic comment: '{chosen_comment}' ({actions}/{max_actions})")
                                page.wait_for_timeout(random.randint(1500, 2500))
                                # Cleanly close the comment popup modal so feed scrolling resumes naturally
                                self._dismiss_open_dialogs(page)
                        except Exception:
                            self._dismiss_open_dialogs(page)

            # 2. Watch Facebook Reels with Intelligent Human Playback Duration (NO mouse scroll on reels)
            if view_stories and time.time() < end_time and actions < max_actions:
                self._report_status(request, "Navigating to Facebook Reels...")
                self._report_state(request, stage="Warming up", action="Watching Reels...", current=actions, total=max_actions)
                try:
                    page.goto("https://www.facebook.com/reel/", wait_until="domcontentloaded", timeout=30000)
                    page.wait_for_timeout(random.randint(2500, 4000))
                    self._dismiss_open_dialogs(page)
                    
                    reel_count = min(5, max(2, (max_actions - actions) // 2))
                    for r_idx in range(reel_count):
                        if time.time() >= end_time or actions >= max_actions:
                            break
                        if not self._wait_if_paused(request) or (request.is_cancelled and request.is_cancelled()):
                            break

                        # Query HTML5 video element for real duration if present
                        detected_duration = None
                        try:
                            video_dur = page.evaluate("() => { const v = document.querySelector('video'); return v && v.duration && !isNaN(v.duration) ? v.duration : null; }")
                            if video_dur and float(video_dur) > 3.0:
                                detected_duration = float(video_dur)
                        except Exception:
                            pass

                        # Intelligent Randomized Human Watch Behavior:
                        # 50%: Watch full reel (duration - 1..2s)
                        # 20%: Watch partial / half reel (quick swipe)
                        # 20%: Watch full reel + partial replay loop (1.3x - 1.5x)
                        # 10%: Quick glance (3-4s)
                        roll = random.random()
                        if detected_duration:
                            base_dur = min(35.0, max(5.0, detected_duration))
                            if roll < 0.50:
                                watch_duration = int(max(4.0, base_dur - random.uniform(1.0, 2.5)))
                            elif roll < 0.70:
                                watch_duration = int(max(3.0, base_dur * random.uniform(0.4, 0.6)))
                            elif roll < 0.90:
                                watch_duration = int(min(45.0, base_dur + random.uniform(2.0, 5.0)))
                            else:
                                watch_duration = random.randint(3, 5)
                        else:
                            # Standard realistic duration buckets when duration is not exposed in DOM
                            if roll < 0.50:
                                watch_duration = random.randint(8, 14)
                            elif roll < 0.70:
                                watch_duration = random.randint(4, 7)
                            elif roll < 0.90:
                                watch_duration = random.randint(15, 22)
                            else:
                                watch_duration = random.randint(3, 5)

                        self._report_status(request, f"Reels: Watching reel {r_idx+1}/{reel_count} for {watch_duration}s...")
                        self._report_state(request, stage="Warming up", action=f"Watching reel ({watch_duration}s)...", current=actions, total=max_actions)
                        
                        # Micro natural mouse movements during video playback
                        elapsed = 0
                        while elapsed < watch_duration and (time.time() < end_time):
                            step_wait = min(3, watch_duration - elapsed)
                            if step_wait <= 0:
                                break
                            page.wait_for_timeout(step_wait * 1000)
                            elapsed += step_wait
                            try:
                                page.mouse.move(random.randint(300, 800), random.randint(300, 700))
                            except Exception:
                                pass

                        actions += 1
                        # Organic Like on 40% of reels directly without hover
                        if random.random() < 0.40:
                            try:
                                r_likes = page.locator('[aria-label="Like" i]').all()
                                if r_likes and r_likes[0].is_visible():
                                    r_likes[0].click(timeout=1500)
                                    actions += 1
                                    likes_done += 1
                                    self._report_status(request, f"Reels: Liked reel ({actions}/{max_actions})")
                                    page.wait_for_timeout(800)
                                    self._dismiss_open_dialogs(page)
                            except Exception:
                                self._dismiss_open_dialogs(page)

                        # Navigate to Next Reel using the Right-Side Down/Next button or ArrowDown (NO mouse scroll wheel)
                        try:
                            next_reel_btn = self._first_visible((
                                page.locator('[aria-label="Next card" i]'),
                                page.locator('[aria-label="Next video" i]'),
                                page.locator('[aria-label="Next reel" i]'),
                                page.locator('[aria-label="Next" i]'),
                                page.locator('div[role="button"][aria-label*="Next" i]'),
                                page.locator('div[role="button"][aria-label*="down" i]'),
                            ))
                            if next_reel_btn:
                                next_reel_btn.click(timeout=2000)
                            else:
                                page.keyboard.press("ArrowDown")
                        except Exception:
                            page.keyboard.press("ArrowDown")

                        page.wait_for_timeout(random.randint(1500, 3000))
                except Exception:
                    pass

            # 3. Deep Marketplace Exploration: Click listings, browse photo galleries, save items & message seller
            if browse_market and time.time() < end_time and actions < max_actions:
                self._report_status(request, "Navigating to Facebook Marketplace...")
                self._report_state(request, stage="Warming up", action="Exploring Marketplace listings...", current=actions, total=max_actions)
                page.goto("https://www.facebook.com/marketplace/", wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(random.randint(2500, 4500))

                market_rounds = min(5, max(2, (max_actions - actions) // 2))
                for m_idx in range(market_rounds):
                    if time.time() >= end_time or actions >= max_actions:
                        break
                    if not self._wait_if_paused(request) or (request.is_cancelled and request.is_cancelled()):
                        break

                    # Smooth scroll feed
                    self._human_scroll(page, random.randint(400, 800))
                    page.wait_for_timeout(random.randint(1500, 3000))
                    actions += 1
                    self._report_status(request, f"Marketplace: Browsing listings feed ({actions}/{max_actions})")

                    # Actually click open a listing to view photos and description
                    try:
                        listing_cards = page.locator('div[role="main"] a[href*="/marketplace/item/"]').all()
                        visible_cards = [c for c in listing_cards if c.is_visible()]
                        if visible_cards:
                            chosen_card = random.choice(visible_cards[:4])
                            chosen_card.click(timeout=2500)
                            actions += 1
                            self._report_status(request, f"Marketplace: Viewing listing details naturally ({actions}/{max_actions})")
                            page.wait_for_timeout(random.randint(2000, 4000))

                            # Optionally click next photo
                            try:
                                next_photo = page.locator('[aria-label="Next photo" i], [aria-label="Next image" i]').first
                                if next_photo.is_visible():
                                    next_photo.click(timeout=1500)
                                    page.wait_for_timeout(1000)
                            except Exception:
                                pass

                            # Close listing modal or navigate back
                            try:
                                close_btn = page.locator('[aria-label="Close" i], [aria-label*="Back" i], div[role="button"][aria-label="Close"]').first
                                if close_btn.is_visible():
                                    close_btn.click(timeout=2000)
                                else:
                                    page.keyboard.press("Escape")
                            except Exception:
                                page.keyboard.press("Escape")
                            page.wait_for_timeout(random.randint(1500, 2500))
                    except Exception:
                        pass

            self._report_status(request, f"Warmup completed successfully with {actions} authentic actions.")
            return AutomationResult(
                True,
                "completed",
                f"Completed realistic human warmup with {actions} human-simulated actions.",
                actions=actions,
                details={"actions": actions, "duration_minutes": duration_mins, "likes": likes_done, "total_actions": actions},
            )

        except Exception as exc:
            return AutomationResult(
                actions > 0,
                "completed" if actions > 0 else "failed",
                f"Warmup finished with {actions} actions: {str(exc)[:150]}",
                actions=actions,
                details={"actions": actions, "likes": likes_done, "total_actions": actions},
            )

    def _engagement_workflow(self, page, request: AutomationRequest, automatic: bool) -> AutomationResult:
        options = request.data_group or {}
        like_enabled = bool(options.get("like_enabled"))
        comment_enabled = bool(options.get("comment_enabled"))
        comments = [str(item).strip() for item in options.get("comments", []) if str(item).strip()]
        if not like_enabled and not comment_enabled:
            return AutomationResult(False, "data_required", "Enable Like, Comment, or both.")
        if comment_enabled and not comments:
            return AutomationResult(False, "data_required", "Add at least one comment.")

        like_button = self._button(page, "^Like$", "Like this") if like_enabled else None
        comment_box = self._first_visible((
            page.get_by_role("textbox", name=re.compile("comment", re.I)),
            page.get_by_placeholder(re.compile("comment", re.I)),
            page.locator('[contenteditable="true"][role="textbox"]'),
        )) if comment_enabled else None
        if like_enabled and not like_button:
            return AutomationResult(False, "selector_missing", "The Like control was not visible on this page.")
        if comment_enabled and not comment_box:
            return AutomationResult(False, "selector_missing", "The comment box was not visible on this page.")

        actions = 0
        if comment_box:
            comment_box.fill(comments[0])
            actions += 1
        if not automatic:
            return AutomationResult(
                True,
                "review_required",
                "The post is open and the comment is prepared. Review before the final Like or Comment action.",
                actions=actions,
            )
        if like_button:
            pressed = like_button.get_attribute("aria-pressed")
            if pressed != "true":
                like_button.click()
                actions += 1
        if comment_box:
            comment_box.press("Enter")
            actions += 1
        return AutomationResult(True, "completed", "Requested engagement action completed.", actions=actions)

    @staticmethod
    def _meta_content(page, property_name: str) -> str:
        try:
            return page.locator(f'meta[property="{property_name}"]').first.get_attribute("content") or ""
        except Exception:
            return ""

    def _scrape_workflow(self, page, request: AutomationRequest) -> AutomationResult:
        fields = set(request.data_group.get("fields") or [])
        urls = request.data_group.get("urls") or [page.url]
        rows = []
        for index, url in enumerate(urls[: int(request.settings.get("automation_max_actions", 10))]):
            if index or page.url != url:
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
            body = page.locator("body").inner_text(timeout=10000)
            details = {"url": page.url}
            if not fields or "title" in fields:
                details["title"] = self._meta_content(page, "og:title") or page.title()
            if not fields or "description" in fields:
                details["description"] = self._meta_content(page, "og:description")
            if not fields or "image" in fields:
                details["image"] = self._meta_content(page, "og:image")
            if not fields or "price" in fields:
                price = re.search(r"(?:PKR|Rs\.?|US\$|\$|£|€)\s?[\d,.]+", body, re.I)
                details["price"] = price.group(0) if price else ""
            if not fields or "condition" in fields:
                condition = re.search(r"\b(New|Used\s*[-–]?\s*(?:Like New|Good|Fair)|Good|Fair)\b", body, re.I)
                details["condition"] = condition.group(0) if condition else ""
            if "page_text" in fields:
                details["page_text"] = body[:12000]
            rows.append(details)

        output_path_str = (
            request.data_group.get("outputCsv")
            or request.data_group.get("output")
            or request.settings.get("output_csv")
            or request.settings.get("output")
        )
        saved_to = None
        if output_path_str and rows:
            try:
                import csv
                out_path = Path(str(output_path_str)).expanduser()
                out_path.parent.mkdir(parents=True, exist_ok=True)
                columns = list(dict.fromkeys(key for row in rows if isinstance(row, dict) for key in row))
                if columns:
                    with out_path.open("w", newline="", encoding="utf-8-sig") as handle:
                        writer = csv.DictWriter(handle, fieldnames=columns)
                        writer.writeheader()
                        writer.writerows(rows)
                    saved_to = str(out_path)
            except Exception:
                pass

        found = sum(1 for row in rows for key, value in row.items() if key != "url" and value)
        msg = f"Saved {len(rows)} row(s) to {saved_to}." if saved_to else f"Collected {found} requested value(s) from {len(rows)} page(s)."
        return AutomationResult(
            True,
            "completed",
            msg,
            actions=len(rows),
            details={"rows": rows, "csv_path": saved_to},
        )

    def _create_workflow(self, page, request: AutomationRequest, automatic: bool, limit: int) -> AutomationResult:
        payloads = self._payloads(request.data_group)[:limit]
        if not payloads or not any(item.get("title") for item in payloads):
            return AutomationResult(False, "data_required", "Add at least one title or product to the selected data group.")

        if request.definition.workflow == "multiply_listings":
            locations = list((request.data_group or {}).get("locations") or [])
            if not locations:
                locations = [
                    "New York, New York", "Los Angeles, California", "Chicago, Illinois", "Houston, Texas", "Phoenix, Arizona",
                    "Philadelphia, Pennsylvania", "San Antonio, Texas", "San Diego, California", "Dallas, Texas", "Jacksonville, Florida",
                    "Austin, Texas", "Fort Worth, Texas", "San Jose, California", "Columbus, Ohio", "Charlotte, North Carolina",
                    "Indianapolis, Indiana", "San Francisco, California", "Seattle, Washington", "Denver, Colorado", "Miami, Florida",
                ]
            multiplied = []
            for base_item in payloads:
                for loc in locations:
                    item = dict(base_item)
                    item["location"] = loc
                    item["candidate_locations"] = [loc]
                    multiplied.append(item)
            payloads = multiplied[:limit]

        mode = request.settings.get("automation_execution_mode", "DRAFTS")
        if bool((request.data_group or {}).get("_test_only")) and mode != "REVIEW":
            return AutomationResult(
                False,
                "test_data_review_only",
                "This synthetic QA group is locked to Review mode and cannot be saved or published to Facebook.",
                details={"test_only": True, "requested": len(payloads)},
            )
        batch_id = request.batch_id or uuid4().hex
        self._prewarm_batch_images(payloads, account_id=str(getattr(request.account, "id", "") or ""))
        create_url = request.target_url_override or (self.BASE_URL + request.definition.target_path)
        payload_signature = self._payload_signature(payloads)
        resume_state = WorkspaceStorage.find_resumable_run(
            account_id=str(request.account.id or ""),
            automation_key=request.definition.key,
            data_group_name=request.data_group_name,
            payload_signature=payload_signature,
        )
        if resume_state:
            batch_id = str(resume_state.get("run_id") or batch_id)

        _dp_log("DIAGNOSTIC", "_create_workflow entered",
                mode=mode,
                products=len(payloads),
                runner_file=__file__)

        # REVIEW mode logic: prepare tabs without saving or publishing
        if mode == "REVIEW":
            self._current_phase = self.PHASE_REVIEW
            completed = 0
            failures = []
            for index, payload in enumerate(payloads):
                if not self._wait_if_paused(request):
                    return AutomationResult(False, "paused", "Automation paused safely.")
                if request.is_cancelled and callable(request.is_cancelled) and request.is_cancelled():
                    return AutomationResult(False, "cancelled", "Automation cancelled by user.")
                title = str(payload.get("title", "Listing")).strip()
                self._report_status(request, f"Preparing listing {index+1}/{len(payloads)}: '{title}' for review...")
                listing_page = page if index == 0 else page.context.new_page()
                listing_page.set_default_timeout(8000)
                if index:
                    listing_page.goto(create_url, wait_until="domcontentloaded", timeout=30000)
                self._dismiss_safe_overlays(listing_page)
                kind = str(payload.get("_listing_kind", "item")).casefold()
                if not self._wait_for_listing_form(listing_page, kind):
                    failures.append({"tab": index + 1, "reason": "form not ready"})
                    continue
                filled, missing = self._fill_listing(listing_page, payload)
                if missing:
                    failures.append({"tab": index + 1, "reason": "missing " + ", ".join(missing)})
                    continue
                completed += 1

            return AutomationResult(
                True,
                "review_required",
                f"Prepared {completed}/{len(payloads)} listing tabs. Review them; nothing was saved or published.",
                actions=completed,
                details={"prepared": completed, "requested": len(payloads), "mode": mode},
            )

        # FAST AUTOMATIC mode: fill and publish each directly
        if mode == "AUTOMATIC":
            self._current_phase = self.PHASE_AUTOMATIC
            completed = 0
            actions = 0
            failures = []
            for index, payload in enumerate(payloads):
                if not self._wait_if_paused(request):
                    break
                if request.is_cancelled and callable(request.is_cancelled) and request.is_cancelled():
                    break
                title = str(payload.get("title", "Listing")).strip()
                kind = str(payload.get("_listing_kind", "item")).casefold()
                self._report_status(request, f"Publishing listing {index+1}/{len(payloads)}: '{title}'...")
                if index > 0:
                    delay_ms = random.randint(2500, 5500)
                    page.wait_for_timeout(delay_ms)
                    self._safe_goto_with_retry(page, create_url, retries=3, delay=2.0, settings=request.settings)
                self._dismiss_safe_overlays(page)

                if not self._wait_for_listing_form(page, kind):
                    restriction = self._account_restriction(page)
                    if restriction:
                        return restriction
                    failures.append({"item": index + 1, "reason": "form not ready"})
                    continue

                filled, missing = self._fill_listing(page, payload)
                actions += filled
                if missing:
                    failures.append({"item": index + 1, "reason": "missing " + ", ".join(missing)})
                    continue
                if not self._wait_for_next_ready(page):
                    failures.append({"item": index + 1, "reason": "Next stayed disabled"})
                    continue

                final = self._wait_for_button(page, ("^Publish$", "^Publish listing$", "Publish"))
                if not final:
                    failures.append({"item": index + 1, "reason": "Publish button not found"})
                    continue
                final.click()
                completed += 1
                actions += 1
                page.wait_for_timeout(random.randint(400, 900))
                # Customer requirement 1: Re-check if Publish button needs to be clicked again!
                try:
                    re_publish = self._wait_for_button(page, ("^Publish$", "^Publish listing$", "Publish"), timeout_seconds=1.5)
                    if re_publish and re_publish.is_visible():
                        re_publish.click()
                        actions += 1
                        page.wait_for_timeout(500)
                except Exception:
                    pass

                # Anti-Suspension Check: if Facebook displayed a restriction/checkpoint after publish click, halt immediately
                restriction = self._account_restriction(page)
                if restriction:
                    WorkspaceStorage.save_active_account_restriction(
                        str(request.account.id or ""),
                        self.CREATE_LISTING_OPERATION,
                        details={
                            "status": restriction.status,
                            "message": restriction.message,
                            "detected_at": datetime.now(timezone.utc).isoformat(),
                        }
                    )
                    VoiceAlertService.get_instance().notify("warning", f"Account {request.account.label} paused safely: Facebook limit detected.")
                    return restriction

            if completed > 0 and (completed == len(payloads) or not failures):
                self._report_status(request, f"All {completed} listing(s) published! Turning off Chrome completely...")
                try:
                    BrowserProfileService.close_account_browser(request.account)
                except Exception:
                    pass

            return AutomationResult(
                completed > 0,
                "completed" if not failures else "partial_failed",
                f"Published {completed}/{len(payloads)} listings.",
                actions=actions,
                details={"completed": completed, "requested": len(payloads), "failures": failures},
            )

        return self._run_two_phase_drafts(
            page, request, payloads, create_url, batch_id, mode,
            resume_state=resume_state,
        )

    def _publish_existing_drafts_workflow(self, page, request: AutomationRequest, limit: int = 30) -> AutomationResult:
        """Opens Your Listings (Drafts view) and publishes existing pending drafts directly."""
        try:
            page.bring_to_front()
        except Exception:
            pass

        self._report_status(request, "Navigating to Your Listings to publish existing drafts...")
        self._report_state(request, stage="Opening Drafts", action="Navigating to Facebook Marketplace Drafts...", current=0, total=limit)

        # 1. Navigate to selling/drafts
        self._open_marketplace_drafts_view(page)
        self._dismiss_open_dialogs(page)
        page.wait_for_timeout(self._timing_ms(200, 1000, 2000))

        completed = 0
        failures = 0
        max_to_publish = max(1, limit)

        for attempt in range(max_to_publish):
            if not self._wait_if_paused(request) or (request.is_cancelled and request.is_cancelled()):
                break

            # Locate continue/edit draft buttons or links
            continue_btn = self._first_visible((
                page.locator('a, button, [role="link"], [role="button"]').filter(
                    has_text=re.compile(r"^(Continue\s*draft|Continue\s*editing|Resume\s*draft|Edit\s*draft|Finish\s*draft)$", re.I)
                ),
                page.locator('a[href*="draft_id="]'),
                page.locator('a[href*="/marketplace/edit"]'),
                page.locator('[aria-label="Continue draft" i]'),
                page.locator('[aria-label="Edit draft" i]'),
            ))

            if not continue_btn:
                # Scroll down to load more drafts
                try:
                    page.evaluate("window.scrollBy(0, 500)")
                    page.wait_for_timeout(self._timing_ms(150, 800, 1500))
                except Exception:
                    pass

                continue_btn = self._first_visible((
                    page.locator('a, button, [role="link"], [role="button"]').filter(
                        has_text=re.compile(r"^(Continue\s*draft|Continue\s*editing|Resume\s*draft|Edit\s*draft|Finish\s*draft)$", re.I)
                    ),
                    page.locator('a[href*="draft_id="]'),
                    page.locator('a[href*="/marketplace/edit"]'),
                    page.locator('[aria-label="Continue draft" i]'),
                    page.locator('[aria-label="Edit draft" i]'),
                ))

            if not continue_btn:
                # Check 3-dot menus for Edit draft across visible listing cards
                menu_locator = page.locator(
                    '[aria-label*="More" i][role="button"], '
                    '[aria-label*="Action" i][role="button"], '
                    '[aria-haspopup="menu"][role="button"]'
                )
                try:
                    menu_count = min(int(menu_locator.count()), 15)
                except Exception:
                    menu_count = 0
                for menu_idx in range(menu_count):
                    menu_btn = menu_locator.nth(menu_idx)
                    try:
                        if not menu_btn.is_visible():
                            continue
                        menu_btn.click(timeout=2000)
                        page.wait_for_timeout(self._timing_ms(100, 350, 600))
                        edit_item = self._first_visible((
                            page.locator('[role="menuitem"]').filter(has_text=re.compile(r"(Edit\s*draft|Continue\s*draft|Publish)", re.I)),
                        ))
                        if edit_item:
                            continue_btn = edit_item
                            break
                        page.keyboard.press("Escape")
                        page.wait_for_timeout(self._timing_ms(40, 150, 300))
                    except Exception:
                        try:
                            page.keyboard.press("Escape")
                        except Exception:
                            pass

            if not continue_btn:
                if completed == 0:
                    return AutomationResult(True, "nothing_to_do", "No pending drafts found to publish in Your Listings.")
                break

            try:
                self._report_status(request, f"Opening draft {completed + 1} of {max_to_publish}...")
                self._report_state(request, stage="Publishing Drafts", action=f"Opening draft {completed + 1}...", current=completed, total=max_to_publish, waiting=max_to_publish - completed)
                
                continue_btn.scroll_into_view_if_needed()
                continue_btn.click(timeout=3000)
                page.wait_for_timeout(self._timing_ms(300, 1200, 2500))
                self._dismiss_open_dialogs(page)

                # Wait for Publish button in listing editor
                publish_btn = self._wait_for_publish_button_ready(page, timeout_seconds=8.0)
                if not publish_btn:
                    # Check Next button
                    next_btn = self._button(page, "^Next$")
                    if next_btn:
                        next_btn.click(timeout=2000)
                        page.wait_for_timeout(self._timing_ms(150, 700, 1200))
                        publish_btn = self._wait_for_publish_button_ready(page, timeout_seconds=6.0)

                if publish_btn:
                    self._report_status(request, f"Publishing draft {completed + 1}...")
                    publish_btn.scroll_into_view_if_needed()
                    publish_btn.click(timeout=3000)
                    completed += 1
                    page.wait_for_timeout(self._timing_ms(250, 1000, 2000))
                    self._report_status(request, f"Draft {completed} published successfully!")
                    self._report_state(request, stage="Publishing Drafts", action=f"Published draft {completed} of {max_to_publish}", current=completed, total=max_to_publish, published=completed)
                    
                    # Navigate back to drafts view
                    self._open_marketplace_drafts_view(page)
                    settle_ms = self._timing_ms(120, 400, 600)
                    if settle_ms > 0:
                        page.wait_for_timeout(settle_ms)
                else:
                    failures += 1
                    self._open_marketplace_drafts_view(page)
                    settle_ms = self._timing_ms(100, 350, 500)
                    if settle_ms > 0:
                        page.wait_for_timeout(settle_ms)
            except Exception as e:
                failures += 1
                try:
                    self._open_marketplace_drafts_view(page)
                    settle_ms = self._timing_ms(100, 350, 500)
                    if settle_ms > 0:
                        page.wait_for_timeout(settle_ms)
                except Exception:
                    pass

        if completed > 0:
            return AutomationResult(
                True, "completed", f"Published {completed} draft(s) successfully.",
                actions=completed,
                details={"published": completed, "failed": failures, "requested": limit},
            )
        return AutomationResult(
            False, "error", f"Could not publish drafts ({failures} failed).",
            details={"published": 0, "failed": failures, "requested": limit},
        )

    def _action_workflow(self, page, request: AutomationRequest, automatic: bool, limit: int) -> AutomationResult:
        """Performs listing actions like Renew, Relist, and Delete across direct buttons and 3-dot menus."""
        try:
            page.bring_to_front()
        except Exception:
            pass

        action_name = request.definition.name
        engine_key = request.definition.key

        label_patterns = {
            "renew": [re.compile(r"^Renew$", re.I), re.compile(r"^Renew\s*listing$", re.I)],
            "relist": [re.compile(r"^Relist$", re.I), re.compile(r"^Relist\s*item$", re.I)],
            "delete_all": [re.compile(r"^Delete$", re.I), re.compile(r"^Delete\s*listing$", re.I)],
        }
        patterns = label_patterns.get(engine_key, [re.compile(rf"^{action_name}$", re.I)])

        self._report_status(request, f"Navigating to Your Listings for {action_name}...")
        self._safe_goto_with_retry(page, f"{self.BASE_URL}/marketplace/you/selling", retries=2, delay=1.0, settings=request.settings)
        self._dismiss_open_dialogs(page)
        page.wait_for_timeout(self._timing_ms(200, 1000, 2000))

        completed = 0
        failures = 0
        max_actions = max(1, limit)
        skipped_menu_indices = 0

        for attempt in range(max_actions):
            if not self._wait_if_paused(request) or (request.is_cancelled and request.is_cancelled()):
                break

            action_done = False

            # Strategy 1: Direct action button
            for pattern in patterns:
                btn = self._first_visible((
                    page.locator('button, [role="button"]').filter(has_text=pattern),
                ))
                if btn:
                    try:
                        btn.scroll_into_view_if_needed()
                        btn.click(timeout=2500)
                        page.wait_for_timeout(self._timing_ms(80, 350, 600))
                        # Check confirmation if delete
                        if engine_key in {"delete_all", "delete_listings"}:
                            confirm = self._first_visible((
                                page.locator('div[role="dialog"] button').filter(has_text=re.compile(r"^(Delete|Confirm)$", re.I)),
                            ))
                            if confirm:
                                confirm.click(timeout=2500)
                        completed += 1
                        action_done = True
                        page.wait_for_timeout(self._timing_ms(120, 450, 800))
                        self._report_status(request, f"{action_name} completed on item {completed}...")
                        self._report_state(request, stage=f"{action_name}ing", action=f"Completed {completed} of {max_actions}", current=completed, total=max_actions)
                        break
                    except Exception:
                        pass

            if action_done:
                continue

            # Strategy 2: Iterate through 3-dot menus on listing cards (do not stall on card #0)
            menu_selector = (
                '[aria-label*="More" i][role="button"], '
                '[aria-label*="Action" i][role="button"], '
                '[aria-label*="Option" i][role="button"], '
                '[aria-haspopup="menu"][role="button"]'
            )
            menu_locator = page.locator(menu_selector)
            try:
                menu_count = int(menu_locator.count())
            except Exception:
                menu_count = 0

            if skipped_menu_indices >= menu_count:
                try:
                    page.evaluate("window.scrollBy(0, 500)")
                    page.wait_for_timeout(self._timing_ms(150, 600, 1000))
                    menu_count = int(menu_locator.count())
                except Exception:
                    pass

            for idx in range(skipped_menu_indices, min(menu_count, skipped_menu_indices + 20)):
                menu_btn = menu_locator.nth(idx)
                try:
                    if hasattr(menu_btn, "is_visible") and not menu_btn.is_visible():
                        skipped_menu_indices = idx + 1
                        continue
                    menu_btn.scroll_into_view_if_needed()
                    menu_btn.click(timeout=2500)
                    page.wait_for_timeout(self._timing_ms(80, 300, 500))

                    # Find matching menu item
                    for pattern in patterns:
                        item = self._first_visible((
                            page.locator('[role="menuitem"]').filter(has_text=pattern),
                            page.locator('[role="button"]').filter(has_text=pattern),
                            page.locator('span').filter(has_text=pattern),
                        ))
                        if item:
                            item.click(timeout=2500)
                            page.wait_for_timeout(self._timing_ms(80, 350, 600))
                            if engine_key in {"delete_all", "delete_listings"}:
                                confirm = self._first_visible((
                                    page.locator('div[role="dialog"] button').filter(has_text=re.compile(r"^(Delete|Confirm)$", re.I)),
                                ))
                                if confirm:
                                    confirm.click(timeout=2500)
                            completed += 1
                            action_done = True
                            page.wait_for_timeout(self._timing_ms(120, 450, 800))
                            self._report_status(request, f"{action_name} completed on item {completed}...")
                            self._report_state(request, stage=f"{action_name}ing", action=f"Completed {completed} of {max_actions}", current=completed, total=max_actions)
                            break
                    if action_done:
                        # For non-destructive actions like Renew, advance past this card so we don't re-click it
                        if engine_key not in {"delete_all", "delete_listings"}:
                            skipped_menu_indices = idx + 1
                        break
                    skipped_menu_indices = idx + 1
                    page.keyboard.press("Escape")
                    page.wait_for_timeout(self._timing_ms(40, 150, 300))
                except Exception:
                    failures += 1
                    skipped_menu_indices = idx + 1
                    try:
                        page.keyboard.press("Escape")
                    except Exception:
                        pass

            if not action_done:
                break

        if completed > 0:
            return AutomationResult(
                True, "completed", f"{action_name} completed on {completed} listing(s).",
                actions=completed,
                details={"completed": completed, "failed": failures, "requested": limit},
            )
        return AutomationResult(
            True, "nothing_to_do",
            f"No listings found eligible for {action_name}. Everything is up to date.",
            details={"completed": 0, "failed": failures, "requested": limit},
        )

    def _delete_from_listing_menus(self, page, request: AutomationRequest, limit: int = 500) -> AutomationResult:
        """Opens listing 3-dot menus and confirms delete actions."""
        completed = 0
        menu_locators = []
        if hasattr(page, "get_by_role"):
            try:
                menu_locators.append(page.get_by_role("button", name=re.compile(r"^(?:More|Action|Option|Manage)", re.I)))
            except Exception:
                pass
        if hasattr(page, "locator"):
            try:
                menu_locators.extend([
                    page.locator('[aria-label*="More" i][role="button"]'),
                    page.locator('[aria-label*="Action" i][role="button"]'),
                    page.locator('[aria-label*="Option" i][role="button"]'),
                    page.locator('[aria-haspopup="menu"][role="button"]'),
                    page.locator('button[aria-label*="More" i]'),
                ])
            except Exception:
                pass

        menu_btn = None
        for loc in menu_locators:
            try:
                if loc and loc.count():
                    first = loc.nth(0) if hasattr(loc, "nth") else loc.first
                    if first and first.is_visible():
                        menu_btn = first
                        break
            except Exception:
                continue

        if menu_btn:
            try:
                menu_btn.click()
                del_btn = self._first_visible((
                    page.locator('[role="menuitem"]').filter(has_text=re.compile(r"Delete", re.I)),
                    page.locator('[role="button"]').filter(has_text=re.compile(r"Delete", re.I)),
                ))
                if del_btn:
                    del_btn.click()
                    conf_btn = self._first_visible((
                        page.locator('button').filter(has_text=re.compile(r"^(Delete|Confirm)", re.I)),
                        page.locator('div[role="dialog"] button').filter(has_text=re.compile(r"^(Delete|Confirm)", re.I)),
                    ))
                    if conf_btn:
                        conf_btn.click()
                    completed += 1
            except Exception:
                pass

        if completed > 0:
            return AutomationResult(True, "completed", f"Deleted {completed} listing(s).", actions=completed)
        return self._action_workflow(page, request, automatic=True, limit=limit)

    def _delete_all_drafts_workflow(self, page, request: AutomationRequest, limit: int = 500) -> AutomationResult:
        """Delete only controls explicitly scoped to visible Draft cards."""
        if not self._open_marketplace_drafts_view(page):
            return AutomationResult(False, "drafts_unavailable", "I could not open Your Listings. No drafts were deleted.")
        completed = failures = stable_rounds = 0
        while completed < max(1, limit) and stable_rounds < 3:
            candidate = None
            for role in ("button", "link"):
                try:
                    controls = page.get_by_role(role, name=re.compile(r"^Delete draft$", re.I))
                    for index in range(controls.count()):
                        control = controls.nth(index)
                        if not control.is_visible():
                            continue
                        in_draft_card = control.evaluate(r"""el => {
                            let node = el;
                            for (let depth = 0; depth < 10 && node; depth++, node = node.parentElement) {
                                const text = (node.innerText || node.textContent || '').replace(/\s+/g, ' ').trim();
                                if (/\bDraft\b/i.test(text) && /Delete draft/i.test(text)) return true;
                            }
                            return false;
                        }""")
                        if in_draft_card:
                            candidate = control
                            break
                except Exception:
                    continue
                if candidate:
                    break
            if not candidate:
                stable_rounds += 1
                try:
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    page.wait_for_timeout(900)
                except Exception:
                    break
                continue
            stable_rounds = 0
            try:
                candidate.scroll_into_view_if_needed()
                candidate.click()
                confirm = self._first_visible((
                    page.get_by_role("button", name=re.compile(r"^Delete$", re.I)),
                    page.get_by_role("button", name=re.compile(r"^Confirm$", re.I)),
                ))
                if not confirm:
                    raise RuntimeError("DELETE_CONFIRMATION_NOT_FOUND")
                confirm.click()
                completed += 1
                page.wait_for_timeout(650)
            except Exception:
                failures += 1
                if failures >= 3:
                    break
        if completed:
            return AutomationResult(
                True, "completed", f"Deleted {completed} draft(s).",
                actions=completed,
                details={"deleted": completed, "failed": failures, "requested": limit},
            )
        return AutomationResult(
            True, "nothing_to_do",
            "No visible Draft card had a Delete draft action. Nothing was deleted.",
            details={"deleted": 0, "failed": failures, "requested": limit},
        )

    def _delete_and_relist_workflow(self, page, request: AutomationRequest, automatic: bool, limit: int) -> AutomationResult:
        """Deletes stale listings, mutates images with Ultra AI and spins listing copy, then relists fresh."""
        self._report_status(request, "Step 1/3: Removing stale listings to reclaim marketplace slots...")
        try:
            self._safe_goto_with_retry(page, "https://www.facebook.com/marketplace/you/selling", settings=request.settings)
            page.wait_for_timeout(1500)
            self._action_workflow(page, request, automatic=True, limit=limit)
        except Exception as exc:
            _log.warning("Stale listings deletion pass had non-fatal issue: %s", exc)

        self._report_status(request, "Step 2/3: Mutating images & spinning listing copy with Ultra AI...")
        from fbmarketsuite.services.image_variation_service import ImageVariationService
        from fbmarketsuite.services.content_spinner_service import ContentSpinnerService
        from fbmarketsuite.constants import get_user_data_dir
        import copy

        acc_key = getattr(request.account, "id", "default")[:8]
        mutated_folder = get_user_data_dir() / "mutated_relist_images" / acc_key
        mutated_folder.mkdir(parents=True, exist_ok=True)

        raw_payloads = self._payloads(request.data_group)[:limit]
        relist_payloads = []

        for idx, item in enumerate(raw_payloads):
            item_copy = dict(item)
            orig_title = str(item_copy.get("title", ""))
            if orig_title:
                item_copy["title"] = ContentSpinnerService.spin(orig_title)

            orig_desc = str(item_copy.get("description", ""))
            if orig_desc:
                item_copy["description"] = ContentSpinnerService.spin(orig_desc)

            orig_images = list(item_copy.get("images") or [])
            mutated_images = []
            for img_idx, img_path in enumerate(orig_images):
                p = Path(img_path)
                if p.is_file():
                    target_img = mutated_folder / f"rel_{idx}_{img_idx}_{uuid4().hex[:6]}{p.suffix}"
                    try:
                        ImageVariationService.generate_unique_variation(
                            p,
                            target_img,
                            flip_horizontal=(img_idx % 2 == 1),
                            crop_percent=0.02,
                            brightness_jitter=0.03,
                        )
                        mutated_images.append(str(target_img))
                    except Exception:
                        mutated_images.append(str(p))
                else:
                    mutated_images.append(str(img_path))
            if mutated_images:
                item_copy["images"] = mutated_images
            relist_payloads.append(item_copy)

        self._report_status(request, f"Step 3/3: Relisting {len(relist_payloads)} fresh mutated listings...")
        mutated_data_group = dict(request.data_group or {})
        mutated_data_group["products"] = relist_payloads
        mutated_data_group["mode"] = "products"

        try:
            from dataclasses import replace
            relist_req = replace(request, data_group=mutated_data_group)
        except Exception:
            relist_req = copy.copy(request)
            relist_req.data_group = mutated_data_group

        return self._create_workflow(page, relist_req, automatic, limit)

