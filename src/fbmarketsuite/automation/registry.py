"""Single source of truth for every automation shown in the UI."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AutomationDefinition:
    key: str
    name: str
    workflow: str
    description: str
    target_path: str
    requires_data: bool = False
    destructive: bool = False
    runner_installed: bool = True


AUTOMATIONS = (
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
    AutomationDefinition("delete_all", "Delete All Listings", "delete_listings", "Bulk delete marketplace listings up to the configured limit.", "/marketplace/you/selling", destructive=True),
    AutomationDefinition("delete_drafts", "Draft Delete", "delete_drafts", "Batch delete obsolete or incomplete marketplace drafts.", "/marketplace/you/selling?state=DRAFT", destructive=True),
    AutomationDefinition("delete_and_relist", "FB Auto-Delete & Relist (Mutated)", "delete_and_relist", "Delete stale listings, mutate photos with AI to evade duplicate detection, and relist for fresh reach.", "/marketplace/you/selling", requires_data=True, destructive=True),
    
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
    AUTOMATION_BY_NAME[_k] = _v
AUTOMATION_BY_KEY = {item.key: item for item in AUTOMATIONS}
SUPPORTED_WORKFLOWS = {
    "open_only",
    "warm_up",
    "collect_metrics",
    "profile_review",
    "create_listing",
    "create_draft",
    "multiply_listings",
    "listing_action",
    "publish_drafts",
    "delete_listings",
    "delete_drafts",
    "delete_and_relist",
    "engagement",
    "scrape_listing",
}


def validate_registry() -> list[str]:
    errors: list[str] = []
    names = [item.name for item in AUTOMATIONS]
    keys = [item.key for item in AUTOMATIONS]
    if len(names) != len(set(names)):
        errors.append("Automation names must be unique.")
    if len(keys) != len(set(keys)):
        errors.append("Automation keys must be unique.")
    for item in AUTOMATIONS:
        if not item.workflow or not item.target_path:
            errors.append(f"{item.name} has an incomplete runner definition.")
        elif item.workflow not in SUPPORTED_WORKFLOWS:
            errors.append(f"{item.name} uses unsupported workflow {item.workflow!r}.")
    return errors
