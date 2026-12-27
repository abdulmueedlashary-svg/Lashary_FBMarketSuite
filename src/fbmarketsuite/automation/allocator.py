"""v3.5 High-performance deterministic allocators for images, descriptions, and tags.

Provides:
- Unique-first image allocation across listings
- Multi-description strategy allocation
- Multi-tag set allocation
- Image folder scanner & pool expansion recomputation
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
import json
import logging
import os
import random
from pathlib import Path
from typing import Any, Sequence

logger = logging.getLogger(__name__)

VALID_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".mp4", ".mov", ".m4v", ".webm"}


def scan_image_folder(folder_path: str | Path) -> list[str]:
    """Scan a directory recursively and return all valid image file paths in natural sorted order."""
    if not folder_path:
        return []
    p = Path(folder_path)
    if not p.exists() or not p.is_dir():
        return []
    images: list[str] = []
    for root, _, files in os.walk(p):
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in VALID_IMAGE_EXTENSIONS:
                images.append(str(Path(root) / f).replace("\\", "/"))
    return sorted(images)


def allocate_images(
    image_pool: Sequence[str] | str,
    listing_count: int,
    images_per_listing: int = 1,
    strategy: str = "unique_first",
    seed: int | None = None,
) -> list[list[str]]:
    """Allocate images to listings using a strict unique-first invariant or all-in-each mode."""
    if listing_count <= 0:
        return []

    if isinstance(image_pool, str):
        clean_pool = [image_pool.strip()] if image_pool.strip() else []
    else:
        clean_pool = [str(img).strip() for img in image_pool if str(img).strip()]
    if not clean_pool:
        return [[] for _ in range(listing_count)]

    strat = str(strategy or "unique_first").strip().casefold()
    if strat in {
        "all_in_each",
        "all",
        "all_photos",
        "all_pictures",
        "all in each",
        "all photos in every ad",
        "all_photos_in_every_ad",
        "all_in_every_ad",
    } or ("all" in strat and ("each" in strat or "every" in strat)):
        return [list(clean_pool) for _ in range(listing_count)]

    if images_per_listing <= 0:
        return [[] for _ in range(listing_count)]

    pool_len = len(clean_pool)
    allocations: list[list[str]] = [[] for _ in range(listing_count)]

    # Strategy: random vs unique_first / sequential
    if strat == "random":
        rng = random.Random(seed)
        shuffled = list(clean_pool)
        rng.shuffle(shuffled)
        stream = shuffled
    else:
        stream = list(clean_pool)

    for listing_idx in range(listing_count):
        listing_images: list[str] = []
        for slot in range(images_per_listing):
            global_slot = listing_idx * images_per_listing + slot
            img = stream[global_slot % pool_len]
            listing_images.append(img)
        allocations[listing_idx] = listing_images

    return allocations


def allocate_descriptions(
    descriptions: Sequence[str] | str,
    fallback_description: str = "",
    listing_count: int = 1,
    strategy: str = "Rotate",
    seed: int | None = None,
) -> list[str]:
    """Allocate descriptions across listings according to strategy."""
    if listing_count <= 0:
        return []
    
    if isinstance(descriptions, str):
        clean = [descriptions.strip()] if descriptions.strip() else []
    else:
        clean = [str(d).strip() for d in descriptions if str(d).strip()]
    if not clean:
        return [fallback_description] * listing_count
    
    clean_len = len(clean)
    strat = strategy.casefold()
    
    if strat == "random":
        rng = random.Random(seed)
        return [rng.choice(clean) for _ in range(listing_count)]
    elif strat == "per-listing" or strat == "per_listing":
        return [
            clean[i] if i < clean_len else fallback_description
            for i in range(listing_count)
        ]
    else:
        # Default: Rotate / Sequential
        return [clean[i % clean_len] for i in range(listing_count)]


def allocate_tags(
    tags: Sequence[str | list[str]] | str,
    listing_count: int = 1,
    strategy: str = "Rotate",
    seed: int | None = None,
) -> list[list[str]]:
    """Allocate tag sets across listings according to strategy.

    Accepts:
    - Comma-separated string (e.g. "rental, apartment, 1 bedroom")
    - List of tag strings (e.g. ["shoes,nike,running", "boots,winter,leather"])
    - List of tag arrays (e.g. [["shoes", "nike"], ["boots", "winter"]])
    """
    if listing_count <= 0:
        return []
    
    if isinstance(tags, str):
        raw_str = tags.strip()
        if raw_str.startswith("[") and raw_str.endswith("]"):
            try:
                import json
                parsed_json = json.loads(raw_str)
                if isinstance(parsed_json, list):
                    tags = parsed_json
                else:
                    tags = [raw_str]
            except Exception:
                tags = [raw_str]
        else:
            tags = [raw_str]

    normalized: list[list[str]] = []
    for item in tags:
        if isinstance(item, (list, tuple)):
            parsed = [str(t).strip().lstrip("#") for t in item if str(t).strip()]
        elif isinstance(item, str):
            parsed = [str(t).strip().lstrip("#") for t in item.split(",") if str(t).strip()]
        else:
            parsed = [str(item).strip().lstrip("#")] if str(item).strip() else []
        if parsed:
            # Deduplicate while preserving order and limit to 20
            clean_parsed = []
            for p in parsed:
                if p and p not in clean_parsed:
                    clean_parsed.append(p)
            if clean_parsed:
                normalized.append(clean_parsed[:20])
            
    if not normalized:
        return [[] for _ in range(listing_count)]
    
    norm_len = len(normalized)
    strat = strategy.casefold()
    
    if strat == "all":
        combined: list[str] = []
        for subset in normalized:
            for t in subset:
                if t not in combined:
                    combined.append(t)
        return [list(combined[:20]) for _ in range(listing_count)]
    elif strat == "random":
        rng = random.Random(seed)
        return [list(rng.choice(normalized)) for _ in range(listing_count)]
    else:
        # Default: Rotate / Sequential
        return [list(normalized[i % norm_len]) for i in range(listing_count)]


US_STATES = {
    "al", "alabama", "ak", "alaska", "az", "arizona", "ar", "arkansas",
    "ca", "california", "co", "colorado", "ct", "connecticut", "de", "delaware",
    "fl", "florida", "ga", "georgia", "hi", "hawaii", "id", "idaho",
    "il", "illinois", "in", "indiana", "ia", "iowa", "ks", "kansas",
    "ky", "kentucky", "la", "louisiana", "me", "maine", "md", "maryland",
    "ma", "massachusetts", "mi", "michigan", "mn", "minnesota", "ms", "mississippi",
    "mo", "missouri", "mt", "montana", "ne", "nebraska", "nv", "nevada",
    "nh", "new hampshire", "nj", "new jersey", "nm", "new mexico", "ny", "new york",
    "nc", "north carolina", "nd", "north dakota", "oh", "ohio", "ok", "oklahoma",
    "or", "oregon", "pa", "pennsylvania", "ri", "rhode island", "sc", "south carolina",
    "sd", "south dakota", "tn", "tennessee", "tx", "texas", "ut", "utah",
    "vt", "vermont", "va", "virginia", "wa", "washington", "wv", "west virginia",
    "wi", "wisconsin", "wy", "wyoming", "dc", "district of columbia", "usa", "us",
}


def parse_location_entries(raw: Sequence[str] | str) -> list[str]:
    """Parses newline- or comma-separated location strings with City, State awareness and full state normalization."""
    if not raw:
        return []
    from fbmarketsuite.automation.us_locations import normalize_us_location

    lines: list[str] = []
    if isinstance(raw, str):
        lines = [line.strip() for line in raw.replace("\r\n", "\n").replace("\r", "\n").split("\n") if line.strip()]
    elif isinstance(raw, (list, tuple)):
        for item in raw:
            if isinstance(item, str):
                lines.extend([line.strip() for line in item.replace("\r\n", "\n").replace("\r", "\n").split("\n") if line.strip()])
            else:
                lines.append(str(item).strip())

    result: list[str] = []
    for line in lines:
        if not line:
            continue
        if "," not in line:
            result.append(normalize_us_location(line))
            continue
        parts = [p.strip() for p in line.split(",") if p.strip()]
        if len(parts) <= 1:
            if parts:
                result.append(normalize_us_location(parts[0]))
            continue
        if len(parts) == 2:
            result.append(normalize_us_location(f"{parts[0]}, {parts[1]}"))
            continue

        i = 0
        while i < len(parts):
            if i + 1 < len(parts) and parts[i + 1].lower() in US_STATES:
                result.append(normalize_us_location(f"{parts[i]}, {parts[i + 1]}"))
                i += 2
            else:
                result.append(normalize_us_location(parts[i]))
                i += 1

    seen = set()
    unique = []
    for loc in result:
        clean = loc.strip()
        if clean and clean.casefold() not in seen:
            seen.add(clean.casefold())
            unique.append(clean)
    return unique


def allocate_locations(
    locations_pool: Sequence[str] | str,
    listing_count: int,
    strategy: str = "unique_first",
    seed: int | None = None,
) -> list[str]:
    """Allocates a single location to each listing ensuring unique-first distribution.

    If locations_pool has >= listing_count, each listing gets a strictly unique location
    with zero repeats in the session.
    """
    if listing_count <= 0:
        return []
    clean_pool = parse_location_entries(locations_pool)
    if not clean_pool:
        return [""] * listing_count

    # Auto-expand state names (e.g. 'California', 'Texas', 'CA') into distinct top cities within that state
    try:
        from fbmarketsuite.automation.us_locations import detect_state_code, get_top_cities_for_state, STATE_NAMES
        expanded_pool: list[str] = []
        for entry in clean_pool:
            st_code = detect_state_code(entry)
            entry_clean = entry.strip()
            is_sole_state = bool(
                st_code and (
                    entry_clean.upper() == st_code
                    or entry_clean.casefold() == STATE_NAMES.get(st_code, "").casefold()
                    or ("," not in entry_clean and len(entry_clean.split()) <= 2)
                )
            )
            if is_sole_state:
                state_cities = get_top_cities_for_state(st_code, count=max(listing_count, 30))
                if state_cities:
                    expanded_pool.extend(state_cities)
                else:
                    expanded_pool.append(entry)
            else:
                expanded_pool.append(entry)
        if expanded_pool:
            clean_pool = expanded_pool
    except Exception:
        pass

    pool_len = len(clean_pool)
    strat = strategy.casefold()

    if strat == "random":
        rng = random.Random(seed)
        shuffled = list(clean_pool)
        rng.shuffle(shuffled)
        stream = shuffled
    else:
        stream = list(clean_pool)

    # Unique-first distribution: each listing gets a single location
    return [stream[i % pool_len] for i in range(listing_count)]


@dataclass
class PerListingLocationSnapshot:
    """Immutable per-listing location snapshot for Facebook Marketplace execution."""
    listing_id: str
    campaign_id: str = ""
    account_id: str = ""
    location_mode: str = "STRUCTURED"  # 'STRUCTURED' | 'CUSTOM'
    country_code: str = "US"
    country_name: str = "United States"
    state_code: str = ""
    state_name: str = ""
    city_id: str | None = None
    city_name: str = ""
    population_rank: int | None = None
    population: int | None = None
    custom_location_text: str | None = None
    facebook_search_query: str = ""
    facebook_location_id: str | None = None
    facebook_city_page_id: str | None = None
    facebook_canonical_slug: str | None = None
    location_resolution_status: str = "PENDING"
    assigned_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def allocate_structured_locations(
    listing_count: int,
    campaign_id: str = "",
    account_id: str = "",
    location_settings: dict[str, Any] | None = None,
    listing_ids: Sequence[str] | None = None,
    persist: bool = True,
) -> list[PerListingLocationSnapshot]:
    """Allocates population-ranked structured locations or custom locations to listings.

    - Structured mode: strictly allocates cities in population-rank order (#1, #2, #3...).
      Never alphabetically or randomly.
    - Custom mode: unique-first allocation across user-provided location strings.
    - Each listing gets an immutable snapshot that is never shared or cross-pollinated.
    """
    if listing_count <= 0:
        return []

    from fbmarketsuite.storage.database import Database
    from fbmarketsuite.automation.us_census_service import USCensusLocationService

    settings = dict(location_settings or {})
    db = Database.get()
    if not settings and campaign_id:
        stored = db.get_campaign_location_settings(campaign_id)
        if stored:
            settings = stored

    mode = str(settings.get("location_mode") or "STRUCTURED").upper()
    snapshots: list[PerListingLocationSnapshot] = []

    if mode == "CUSTOM":
        custom_raw = settings.get("custom_location_text") or settings.get("custom_locations") or ""
        clean_entries = parse_location_entries(custom_raw)
        if not clean_entries:
            clean_entries = [str(custom_raw).strip()] if str(custom_raw).strip() else ["United States"]

        allocated = allocate_locations(clean_entries, listing_count, strategy="unique_first")
        for i in range(listing_count):
            lid = str(listing_ids[i]) if listing_ids and i < len(listing_ids) else f"{campaign_id}_{i}"
            target_text = allocated[i]
            snap = PerListingLocationSnapshot(
                listing_id=lid,
                campaign_id=str(campaign_id),
                account_id=str(account_id),
                location_mode="CUSTOM",
                country_code="US",
                country_name="United States",
                custom_location_text=target_text,
                facebook_search_query=target_text,
                city_name=target_text,
                location_resolution_status="PENDING",
            )
            snapshots.append(snap)
    else:
        # STRUCTURED mode: strictly population-ranked
        state_id = str(settings.get("state_id") or settings.get("state_code") or "TX").upper().replace("US-", "")
        targeting_mode = str(settings.get("city_targeting_mode") or "AUTOMATIC").upper()
        selected_city_ids = settings.get("selected_city_ids") or []
        if isinstance(selected_city_ids, str):
            try:
                selected_city_ids = json.loads(selected_city_ids)
            except Exception:
                selected_city_ids = []

        all_cities = USCensusLocationService.get_cities_for_state(state_id)
        if not all_cities:
            all_cities = USCensusLocationService.get_cities_for_state("TX")

        if (targeting_mode in {"MANUAL", "MANUAL_SELECTION"}) and selected_city_ids:
            sel_set = set(selected_city_ids)
            ranked_pool = [c for c in all_cities if c["city_id"] in sel_set]
            if not ranked_pool:
                ranked_pool = all_cities
        else:
            ranked_pool = all_cities

        states = USCensusLocationService.get_states()
        target_st_code = ranked_pool[0]["state_code"] if ranked_pool else state_id
        st_name = next((s["state_name"] for s in states if s["state_code"] == target_st_code), target_st_code)

        pool_len = len(ranked_pool)
        for i in range(listing_count):
            city = ranked_pool[i % pool_len]
            lid = str(listing_ids[i]) if listing_ids and i < len(listing_ids) else f"{campaign_id}_{i}"
            snap = PerListingLocationSnapshot(
                listing_id=lid,
                campaign_id=str(campaign_id),
                account_id=str(account_id),
                location_mode="STRUCTURED",
                country_code="US",
                country_name="United States",
                state_code=city["state_code"],
                state_name=st_name,
                city_id=city["city_id"],
                city_name=city["city_name"],
                population_rank=int(city["population_rank"]),
                population=int(city["population"]),
                facebook_search_query=f"{city['city_name']}, {st_name}",
                location_resolution_status="PENDING",
            )
            snapshots.append(snap)

    if persist and snapshots:
        try:
            db.save_listing_location_assignments_batch([snap.to_dict() for snap in snapshots])
        except Exception as exc:
            logger.warning("Could not persist listing location snapshots batch: %s", exc)

    return snapshots



