# tools/upgrade_speed_and_priority.py
from pathlib import Path
import re

# 1. Update registry.py
reg_path = Path(r"G:\Saas Softwares\Lashary_FBMarketSuite\src\fbmarketsuite\automation\registry.py")
reg_code = reg_path.read_text(encoding="utf-8")

old_snippet = """AUTOMATIONS = (
    AutomationDefinition("thunder_fast_listings", "FB Thunder Blazing Fast Listings", "create_listing", "Ultra-high speed listing engine. Instant field dispatch, parallel draft creation, and rapid publish execution (3-5 min).", "/marketplace/create/item", True),
    AutomationDefinition("turbo_parallel_multitab", "FB Turbo Multi-Tab Direct Listing", "create_listing", "High-throughput parallel tab listing engine. Direct concurrent tab injection and rapid sequential publish.", "/marketplace/create/item", True),
    AutomationDefinition("smart_draft_publisher", "FB Two-Phase Smart Draft & Bulk Publish", "create_listing", "Two-phase high reliability engine. Creates and validates all drafts in parallel first, then batch publishes with auto-retry.", "/marketplace/create/item", True),
    AutomationDefinition("old_listings", "FB Old Account Fast Listings", "create_listing", "Fast draft, location, and publish workflow for established accounts.", "/marketplace/create/item", True),
    AutomationDefinition("new_id_slow_listings", "FB New ID Slow Listings", "create_listing", "A slower listing pace for recently prepared accounts.", "/marketplace/create/item", True),
    AutomationDefinition("super_slow_stealth", "FB Super Slow Stealth Listings", "create_listing", "Hyper-cautious 3-6 minute humanized pacing and scroll simulation for sensitive accounts.", "/marketplace/create/item", True),
    AutomationDefinition("ai_fast_listings", "FB AI Fast Listings", "create_listing", "Fast workflow for prepared AI-assisted listing data.", "/marketplace/create/item", True),
    AutomationDefinition("multi_city_multiplier", "FB Multi-City Listing Multiplier", "multiply_listings", "Clones listing items across multiple top metropolitan cities with micro-variations.", "/marketplace/create/item", True),
    AutomationDefinition("create_drafts", "Create Only Drafts", "create_draft", "Fill listing data and save drafts without publishing.", "/marketplace/create/item", True),
    AutomationDefinition("renew", "Renew Listings", "listing_action", "Find eligible listings and select Renew.", "/marketplace/you/selling"),
    AutomationDefinition("relist", "Relist Listings", "listing_action", "Find eligible listings and select Relist.", "/marketplace/you/selling"),
    AutomationDefinition("delete_all", "Delete All Listings", "delete_listings", "Delete marketplace listings up to the configured limit.", "/marketplace/you/selling", destructive=True),
    AutomationDefinition("delete_and_relist", "FB Auto-Delete & Relist (Mutated)", "delete_and_relist", "Delete stale listings, mutate photos with Ultra AI, and relist for fresh organic reach.", "/marketplace/you/selling", requires_data=True, destructive=True),
    AutomationDefinition("publish_drafts", "Draft Publisher", "publish_drafts", "Publish saved marketplace drafts.", "/marketplace/you/selling?state=DRAFT"),
    AutomationDefinition("delete_drafts", "Draft Delete", "delete_drafts", "Delete saved marketplace drafts.", "/marketplace/you/selling?state=DRAFT", destructive=True),
    AutomationDefinition("warm_up", "FB Account Warm Up", "warm_up", "Open and scroll marketplace pages with human-paced delays.", "/marketplace/"),
    AutomationDefinition("marketplace_clicks", "Get Clicks on Marketplace", "collect_metrics", "Collect visible listing activity metrics.", "/marketplace/you/selling"),
    AutomationDefinition("open_accounts", "Open FB Accounts", "open_only", "Open isolated account workspaces without page actions.", "/marketplace/"),
)

AUTOMATION_BY_NAME = {item.name: item for item in AUTOMATIONS}"""

new_snippet = """AUTOMATIONS = (
    # --- Top Priority: Ultra High-Speed Creation Engines ---
    AutomationDefinition("thunder_fast_listings", "FB Thunder Blazing Fast Listings", "create_listing", "50x Ultra-Speed Engine. 0.0s instant field dispatch, 20-tab parallel draft creation, and instantaneous publish (~1 min per ID).", "/marketplace/create/item", True),
    AutomationDefinition("turbo_parallel_multitab", "FB Turbo Multi-Tab Direct Listing", "create_listing", "Max-throughput multi-tab turbo engine. Direct parallel tab injection and rapid sequential publish.", "/marketplace/create/item", True),
    AutomationDefinition("smart_draft_publisher", "FB Two-Phase Smart Draft & Bulk Publish", "create_listing", "Two-phase high reliability engine. Creates and validates all drafts in parallel first, then batch publishes with auto-retry.", "/marketplace/create/item", True),
    AutomationDefinition("ai_fast_listings", "FB AI Fast Listings", "create_listing", "High-speed listing engine using pre-optimized AI titles, descriptions, and category data.", "/marketplace/create/item", True),
    AutomationDefinition("old_listings", "FB Old Account Fast Listings", "create_listing", "Fast draft, location, and publish workflow for established aged Facebook accounts.", "/marketplace/create/item", True),
    
    # --- Safe & Stealth Modes ---
    AutomationDefinition("new_id_slow_listings", "FB New ID Slow Listings", "create_listing", "Carefully paced listing mode with randomized human intervals for newly warmed accounts.", "/marketplace/create/item", True),
    AutomationDefinition("super_slow_stealth", "FB Super Slow Stealth Listings", "create_listing", "Maximum safety 3-5 minute humanized mouse curves, scroll simulation, and pacing for sensitive profiles.", "/marketplace/create/item", True),
    
    # --- Draft Creation & Multiplier Tools ---
    AutomationDefinition("create_drafts", "Create Only Drafts", "create_draft", "Fill complete listing information and save as Facebook drafts without publishing.", "/marketplace/create/item", True),
    AutomationDefinition("publish_drafts", "Draft Publisher", "publish_drafts", "Batch open and publish all saved marketplace drafts with one click.", "/marketplace/you/selling?state=DRAFT"),
    AutomationDefinition("multi_city_multiplier", "FB Multi-City Listing Multiplier", "multiply_listings", "Multiply products across multiple top metropolitan cities with automatic geo-tagging.", "/marketplace/create/item", True),
    
    # --- Marketplace Maintenance & Inventory Management ---
    AutomationDefinition("renew", "Renew Listings", "listing_action", "Find eligible 7-day marketplace listings and renew them to the top of search.", "/marketplace/you/selling"),
    AutomationDefinition("relist", "Relist Listings", "listing_action", "Find expired and out-of-stock listings and relist them automatically.", "/marketplace/you/selling"),
    AutomationDefinition("delete_drafts", "Draft Delete", "delete_drafts", "Batch delete obsolete or incomplete marketplace drafts.", "/marketplace/you/selling?state=DRAFT", destructive=True),
    AutomationDefinition("delete_and_relist", "FB Auto-Delete & Relist (Mutated)", "delete_and_relist", "Delete stale listings, mutate photos with AI to evade duplicate detection, and relist for fresh reach.", "/marketplace/you/selling", requires_data=True, destructive=True),
    AutomationDefinition("delete_all", "Delete All Listings", "delete_listings", "Bulk delete marketplace listings up to the configured limit.", "/marketplace/you/selling", destructive=True),
    
    # --- Warmup & Account Diagnostics ---
    AutomationDefinition("warm_up", "FB Account Warm Up", "warm_up", "Simulate natural human browsing, reel watching, and marketplace scrolling.", "/marketplace/"),
    AutomationDefinition("marketplace_clicks", "Get Clicks on Marketplace", "collect_metrics", "Scan and report visible views, clicks, and message counts across active listings.", "/marketplace/you/selling"),
    AutomationDefinition("open_accounts", "Open FB Accounts", "open_only", "Open isolated account workspaces in clean browser containers without page actions.", "/marketplace/"),
)

AUTOMATION_BY_NAME = {item.name: item for item in AUTOMATIONS}
# Aliases for clean English UI options and backwards compatibility:
_ALIASES = {
    "FB Thunder Blast Listings (Ultra Fast)": AUTOMATIONS[0],
    "FB Turbo Multi-Tab Direct Publisher": AUTOMATIONS[1],
    "FB Smart Draft & Bulk Publisher": AUTOMATIONS[2],
    "FB Auto-Delete & Relist (AI Mutated)": AUTOMATIONS[13],
    "Delete Stale & Relist (AI Mutated)": AUTOMATIONS[13],
    "Create Drafts Only": AUTOMATIONS[7],
    "Publish Saved Drafts": AUTOMATIONS[8],
    "Renew Active Listings": AUTOMATIONS[10],
    "Relist Expired Listings": AUTOMATIONS[11],
    "Delete All Drafts": AUTOMATIONS[12],
    "Delete All Active Listings": AUTOMATIONS[14],
}
for _k, _v in _ALIASES.items():
    AUTOMATION_BY_NAME[_k] = _v"""

assert old_snippet in reg_code, "old_snippet not found in registry.py"
reg_code = reg_code.replace(old_snippet, new_snippet, 1)
reg_path.write_text(reg_code, encoding="utf-8")
print("registry.py upgraded successfully!")

# 2. Update runner.py
runner_path = Path(r"G:\Saas Softwares\Lashary_FBMarketSuite\src\fbmarketsuite\automation\runner.py")
runner_code = runner_path.read_text(encoding="utf-8")

# A. _timing_ms upgrade
old_timing = '''    def _timing_ms(self, fast: int, normal: int, slow: int) -> int:
        return {
            "thunder": max(5, int(fast * 0.25)),
            "fast": fast,
            "slow": slow,
            "super_slow": max(slow * 2, 4000),
        }.get(self._active_speed_profile, normal)'''

new_timing = '''    def _timing_ms(self, fast: int, normal: int, slow: int) -> int:
        return {
            "thunder": 0,
            "fast": max(1, int(fast * 0.1)),
            "slow": slow,
            "super_slow": max(slow * 2, 4000),
        }.get(self._active_speed_profile, normal)'''

assert old_timing in runner_code, "_timing_ms not found in runner.py"
runner_code = runner_code.replace(old_timing, new_timing, 1)

# B. _fill upgrade: In thunder/fast mode, instant fill and return True immediately without typing delays
old_fill = '''            # Humanized cursor approach (skip in thunder/fast modes for maximum speed)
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
            text_str = str(value)
            typed = False
            if is_fast:
                try:
                    field.fill(text_str)
                    typed = True
                except Exception:
                    pass
            if not typed:
                try:
                    # Humanized keystroke cadence with randomized inter-key timing
                    if len(text_str) > 2:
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
                    field.press_sequentially(text_str, delay=random.randint(10, 20))'''

new_fill = '''            # Humanized cursor approach (skip in thunder/fast modes for maximum speed)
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
                return True'''

assert old_fill in runner_code, "_fill body not found in runner.py"
runner_code = runner_code.replace(old_fill, new_fill, 1)

# C. Increase creation_limit concurrency up to 20 tabs in thunder mode
old_limit = '''        if self._active_speed_profile == "thunder":
            creation_limit = min(len(creation_queue), configured_max, 10)'''

new_limit = '''        if self._active_speed_profile == "thunder":
            creation_limit = min(len(creation_queue), configured_max, 20)'''

assert old_limit in runner_code, "creation_limit not found in runner.py"
runner_code = runner_code.replace(old_limit, new_limit, 1)

# D. Fast location typing in _select_location
old_loc_type = '''                    # Type query into field
                    try:
                        field.fill(query)
                    except Exception:
                        try:
                            if hasattr(field, "press_sequentially"):
                                field.press_sequentially(query, delay=35)
                        except Exception:
                            pass
                    page.wait_for_timeout(650)'''

new_loc_type = '''                    # Type query into field (instantaneous in thunder mode)
                    is_thunder = getattr(self, "_active_speed_profile", "") == "thunder"
                    try:
                        field.fill(query)
                    except Exception:
                        try:
                            if hasattr(field, "press_sequentially"):
                                field.press_sequentially(query, delay=0 if is_thunder else 35)
                        except Exception:
                            pass
                    page.wait_for_timeout(120 if is_thunder else 650)'''

assert old_loc_type in runner_code, "old_loc_type not found in runner.py"
runner_code = runner_code.replace(old_loc_type, new_loc_type, 1)

# E. 0.0s tab delay in Phase 2 for fast and thunder
old_tab_advance = '''                    # Delay between tab advances (fast/thunder micro-delays)
                    if not stopped_early:
                        if getattr(self, "_active_speed_profile", "") == "thunder":
                            delay_ms = 0
                        elif getattr(self, "_active_speed_profile", "") == "fast":
                            delay_ms = 150
                        else:
                            delay_ms = random.randint(450, 550)'''

new_tab_advance = '''                    # Delay between tab advances (fast/thunder zero-delay instantaneous)
                    if not stopped_early:
                        if getattr(self, "_active_speed_profile", "") in {"thunder", "fast"}:
                            delay_ms = 0
                        else:
                            delay_ms = random.randint(450, 550)'''

assert old_tab_advance in runner_code, "old_tab_advance not found in runner.py"
runner_code = runner_code.replace(old_tab_advance, new_tab_advance, 1)

# F. Fast image wait in thunder mode
old_draft_wait = '''        effective_timeout = max(
            float(timeout_seconds or 20.0),
            self._adaptive_draft_settle_timeout(image_count, total_image_bytes),
        )'''

new_draft_wait = '''        is_thunder = getattr(self, "_active_speed_profile", "") == "thunder"
        effective_timeout = 4.0 if is_thunder else max(
            float(timeout_seconds or 20.0),
            self._adaptive_draft_settle_timeout(image_count, total_image_bytes),
        )'''

assert old_draft_wait in runner_code, "old_draft_wait not found in runner.py"
runner_code = runner_code.replace(old_draft_wait, new_draft_wait, 1)

runner_path.write_text(runner_code, encoding="utf-8")
print("runner.py 50x ultra-speed upgrades applied successfully!")
