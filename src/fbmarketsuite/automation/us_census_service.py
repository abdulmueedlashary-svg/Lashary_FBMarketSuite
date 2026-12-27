"""Structured U.S. Census Bureau Vintage 2025 location query service.

Provides:
- US-only hierarchy: Country -> State -> City
- Population-ranked city queries (July 1, 2025 Census estimates)
- Structured vs Custom location targeting modes
- In-memory caching and SQLite-backed queries
"""

from __future__ import annotations

import json
import logging
from typing import Any, Sequence

from fbmarketsuite.storage.database import Database
from fbmarketsuite.automation.us_locations import STATE_NAMES

logger = logging.getLogger(__name__)


class USCensusLocationService:
    """Query engine for the structured U.S. Census Bureau location system."""

    _cached_states: list[dict[str, Any]] | None = None
    _cached_state_cities: dict[str, list[dict[str, Any]]] = {}

    @classmethod
    def get_countries(cls) -> list[dict[str, Any]]:
        """Return supported countries. Strictly United States for current release."""
        db = Database.get()
        with db._writer_lock:
            cur = db._conn.cursor()
            cur.execute(
                "SELECT country_id, country_name, iso2, iso3, status "
                "FROM location_countries WHERE status = 'active'"
            )
            rows = cur.fetchall()
            if rows:
                return [
                    {
                        "country_id": str(r[0]),
                        "country_name": str(r[1]),
                        "iso2": str(r[2]),
                        "iso3": str(r[3]),
                        "status": str(r[4]),
                    }
                    for r in rows
                ]
            # Fallback if unseeded
            return [
                {
                    "country_id": "US",
                    "country_name": "United States",
                    "iso2": "US",
                    "iso3": "USA",
                    "status": "active",
                }
            ]

    @classmethod
    def get_states(cls, country_id: str = "US") -> list[dict[str, Any]]:
        """Return all 50 U.S. states + Washington, D.C. sorted alphabetically by name."""
        if cls._cached_states is not None:
            return cls._cached_states

        db = Database.get()
        with db._writer_lock:
            cur = db._conn.cursor()
            cur.execute(
                "SELECT s.state_id, s.country_id, s.state_name, s.state_code, s.state_fips, "
                "COUNT(c.city_id) AS city_count "
                "FROM location_states s "
                "LEFT JOIN location_cities c ON s.state_id = c.state_id "
                "WHERE s.country_id = ? "
                "GROUP BY s.state_id, s.country_id, s.state_name, s.state_code, s.state_fips "
                "ORDER BY s.state_name ASC",
                (country_id,),
            )
            rows = cur.fetchall()
            results = [
                {
                    "state_id": str(r[0]),
                    "country_id": str(r[1]),
                    "state_name": str(r[2]),
                    "state_code": str(r[3]),
                    "state_fips": str(r[4]),
                    "city_count": int(r[5] or 0),
                }
                for r in rows
            ]
            if results:
                cls._cached_states = results
            return results

    @classmethod
    def get_cities_for_state(
        cls,
        state_identifier: str,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Return all incorporated cities for a state, ranked by population DESC, normalized_name ASC."""
        clean_st = str(state_identifier or "").strip().upper()
        if clean_st.startswith("US-"):
            clean_st = clean_st[3:]

        # Check in-memory cache for full state list
        cached = cls._cached_state_cities.get(clean_st)
        if cached is not None:
            slice_end = (offset + limit) if limit is not None else None
            return cached[offset:slice_end]

        db = Database.get()
        select_cols = (
            "SELECT city_id, state_id, country_id, city_name, normalized_name, "
            "state_code, state_fips, place_fips, population, population_year, "
            "population_rank, population_source, population_vintage, population_date "
            "FROM location_cities "
        )
        with db._writer_lock:
            cur = db._conn.cursor()
            cur.execute(
                select_cols + "WHERE state_id = ? ORDER BY population DESC, normalized_name ASC",
                (f"US-{clean_st}",),
            )
            rows = cur.fetchall()
            if not rows:
                cur.execute(
                    select_cols + "WHERE state_code = ? ORDER BY population DESC, normalized_name ASC",
                    (clean_st,),
                )
                rows = cur.fetchall()
            all_cities = [
                {
                    "city_id": str(r[0]),
                    "state_id": str(r[1]),
                    "country_id": str(r[2]),
                    "city_name": str(r[3]),
                    "normalized_name": str(r[4]),
                    "state_code": str(r[5]),
                    "state_fips": str(r[6]),
                    "place_fips": str(r[7]),
                    "population": int(r[8] or 0),
                    "population_year": int(r[9] or 2025),
                    "population_rank": int(r[10] or 0),
                    "population_source": str(r[11] or "US Census Bureau"),
                    "population_vintage": str(r[12] or "2025"),
                    "population_date": str(r[13] or "2025-07-01"),
                    "state_name": STATE_NAMES.get(str(r[5]).upper(), str(r[5])),
                    "display_name": f"{r[3]}, {STATE_NAMES.get(str(r[5]).upper(), str(r[5]))}",
                }
                for r in rows
            ]
            if all_cities:
                cls._cached_state_cities[clean_st] = all_cities

            slice_end = (offset + limit) if limit is not None else None
            return all_cities[offset:slice_end]

    @classmethod
    def search_cities(
        cls,
        state_identifier: str,
        query: str,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Search cities within a state matching query text, sorted by population DESC."""
        clean_q = str(query or "").strip().lower()
        all_cities = cls.get_cities_for_state(state_identifier)
        if not clean_q:
            return all_cities[:limit]

        matches = []
        for c in all_cities:
            if clean_q in c["city_name"].lower() or clean_q in c["normalized_name"]:
                matches.append(c)
                if len(matches) >= limit:
                    break
        return matches

    @classmethod
    def get_city_by_id(cls, city_id: str) -> dict[str, Any] | None:
        """Find a city record by stable ID (e.g. 'US-TX-4835000')."""
        db = Database.get()
        with db._writer_lock:
            cur = db._conn.cursor()
            cur.execute(
                "SELECT city_id, state_id, country_id, city_name, normalized_name, "
                "state_code, state_fips, place_fips, population, population_year, "
                "population_rank, population_source, population_vintage, population_date "
                "FROM location_cities WHERE city_id = ?",
                (str(city_id).strip(),),
            )
            r = cur.fetchone()
            if not r:
                return None
            return {
                "city_id": str(r[0]),
                "state_id": str(r[1]),
                "country_id": str(r[2]),
                "city_name": str(r[3]),
                "normalized_name": str(r[4]),
                "state_code": str(r[5]),
                "state_fips": str(r[6]),
                "place_fips": str(r[7]),
                "population": int(r[8] or 0),
                "population_year": int(r[9] or 2025),
                "population_rank": int(r[10] or 0),
                "population_source": str(r[11] or "US Census Bureau"),
                "population_vintage": str(r[12] or "2025"),
                "population_date": str(r[13] or "2025-07-01"),
                "state_name": STATE_NAMES.get(str(r[5]).upper(), str(r[5])),
                "display_name": f"{r[3]}, {STATE_NAMES.get(str(r[5]).upper(), str(r[5]))}",
            }

    @classmethod
    def get_preflight_summary(
        cls,
        country_id: str = "US",
        state_identifier: str = "TX",
        location_mode: str = "STRUCTURED",
        city_targeting_mode: str = "AUTOMATIC",
        selected_city_ids: Sequence[str] | None = None,
        custom_location_text: str = "",
    ) -> dict[str, Any]:
        """Generate the exact Pre-Flight summary before a campaign begins."""
        mode_upper = str(location_mode or "STRUCTURED").upper()
        if mode_upper == "CUSTOM":
            return {
                "country": "United States",
                "state": "",
                "location_mode": "Custom",
                "custom_location": custom_location_text.strip(),
                "cities_available": 1,
                "cities_selected": 1,
                "first_target": custom_location_text.strip(),
                "second_target": "",
                "third_target": "",
                "allocation": "Single Location",
                "targets": [custom_location_text.strip()] if custom_location_text.strip() else [],
            }

        all_cities = cls.get_cities_for_state(state_identifier)
        total_available = len(all_cities)

        selected_set = set(selected_city_ids or [])
        target_mode_upper = str(city_targeting_mode or "AUTOMATIC").upper()

        if target_mode_upper == "AUTOMATIC" or not selected_set:
            selected_cities = list(all_cities)
        else:
            # Preserve population-rank order for manual selection!
            selected_cities = [c for c in all_cities if c["city_id"] in selected_set]

        first_target = selected_cities[0]["display_name"] if len(selected_cities) > 0 else ""
        second_target = selected_cities[1]["display_name"] if len(selected_cities) > 1 else ""
        third_target = selected_cities[2]["display_name"] if len(selected_cities) > 2 else ""

        # Find state name
        st_code = all_cities[0]["state_code"] if all_cities else str(state_identifier).upper().replace("US-", "")
        states = cls.get_states(country_id)
        state_name = next((s["state_name"] for s in states if s["state_code"] == st_code), st_code)

        return {
            "country": "United States",
            "state": state_name,
            "state_code": st_code,
            "location_mode": "Automatic Population Ranking" if target_mode_upper == "AUTOMATIC" else "Manual Selection",
            "cities_available": total_available,
            "cities_selected": len(selected_cities),
            "first_target": first_target,
            "second_target": second_target,
            "third_target": third_target,
            "allocation": "Population Rank",
            "targets": [c["display_name"] for c in selected_cities],
        }
