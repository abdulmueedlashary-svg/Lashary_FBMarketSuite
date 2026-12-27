from pathlib import Path

path = Path(r"G:\Saas Softwares\Lashary_FBMarketSuite\src\fbmarketsuite\automation\registry.py")
text = path.read_text(encoding="utf-8")

old_sec = '''    # --- Marketplace Maintenance & Inventory Management ---
    AutomationDefinition("renew", "Renew Listings", "listing_action", "Find eligible 7-day marketplace listings and renew them to the top of search.", "/marketplace/you/selling"),
    AutomationDefinition("relist", "Relist Listings", "listing_action", "Find expired and out-of-stock listings and relist them automatically.", "/marketplace/you/selling"),
    AutomationDefinition("delete_drafts", "Draft Delete", "delete_drafts", "Batch delete obsolete or incomplete marketplace drafts.", "/marketplace/you/selling?state=DRAFT", destructive=True),
    AutomationDefinition("delete_and_relist", "FB Auto-Delete & Relist (Mutated)", "delete_and_relist", "Delete stale listings, mutate photos with AI to evade duplicate detection, and relist for fresh reach.", "/marketplace/you/selling", requires_data=True, destructive=True),
    AutomationDefinition("delete_all", "Delete All Listings", "delete_listings", "Bulk delete marketplace listings up to the configured limit.", "/marketplace/you/selling", destructive=True),'''

new_sec = '''    # --- Marketplace Maintenance & Inventory Management ---
    AutomationDefinition("renew", "Renew Listings", "listing_action", "Find eligible 7-day marketplace listings and renew them to the top of search.", "/marketplace/you/selling"),
    AutomationDefinition("relist", "Relist Listings", "listing_action", "Find expired and out-of-stock listings and relist them automatically.", "/marketplace/you/selling"),
    AutomationDefinition("delete_all", "Delete All Listings", "delete_listings", "Bulk delete marketplace listings up to the configured limit.", "/marketplace/you/selling", destructive=True),
    AutomationDefinition("delete_drafts", "Draft Delete", "delete_drafts", "Batch delete obsolete or incomplete marketplace drafts.", "/marketplace/you/selling?state=DRAFT", destructive=True),
    AutomationDefinition("delete_and_relist", "FB Auto-Delete & Relist (Mutated)", "delete_and_relist", "Delete stale listings, mutate photos with AI to evade duplicate detection, and relist for fresh reach.", "/marketplace/you/selling", requires_data=True, destructive=True),'''

assert old_sec in text, "old_sec not found in registry.py"
text = text.replace(old_sec, new_sec, 1)

path.write_text(text, encoding="utf-8")
print("Updated registry.py destructive order successfully!")
