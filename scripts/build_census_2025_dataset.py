"""Build bundled U.S. Census Bureau Vintage 2025 population dataset.

Downloads or parses the official U.S. Census Bureau Vintage 2025 incorporated
places dataset (sub-est2025.csv) and produces a compressed JSON asset:
src/fbmarketsuite/assets/us_census_vintage_2025.json.gz
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen

CENSUS_URL = "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025.csv"
OUTPUT_PATH = Path(__file__).resolve().parents[1] / "src" / "fbmarketsuite" / "assets" / "us_census_vintage_2025.json.gz"

STATE_FIPS_TO_CODE = {
    "01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA",
    "08": "CO", "09": "CT", "10": "DE", "11": "DC", "12": "FL",
    "13": "GA", "15": "HI", "16": "ID", "17": "IL", "18": "IN",
    "19": "IA", "20": "KS", "21": "KY", "22": "LA", "23": "ME",
    "24": "MD", "25": "MA", "26": "MI", "27": "MN", "28": "MS",
    "29": "MO", "30": "MT", "31": "NE", "32": "NV", "33": "NH",
    "34": "NJ", "35": "NM", "36": "NY", "37": "NC", "38": "ND",
    "39": "OH", "40": "OK", "41": "OR", "42": "PA", "44": "RI",
    "45": "SC", "46": "SD", "47": "TN", "48": "TX", "49": "UT",
    "50": "VT", "51": "VA", "53": "WA", "54": "WV", "55": "WI",
    "56": "WY",
}

STATE_CODE_TO_NAME = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas",
    "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware",
    "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia", "HI": "Hawaii",
    "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
    "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
    "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
    "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island",
    "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas",
    "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}

LEGAL_SUFFIX = re.compile(
    r"\s+(?:city|town|village|borough|township|municipality|census designated place|cdp)$",
    re.I,
)


def clean_city_name(raw_name: str) -> str:
    cleaned = LEGAL_SUFFIX.sub("", str(raw_name or "").strip())
    # Balance parentheses if any
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned if cleaned else raw_name.strip()


def normalize_name(name: str) -> str:
    cleaned = clean_city_name(name)
    return re.sub(r"[^a-z0-9]+", "", cleaned.casefold())


def build_dataset(csv_text: str | None = None) -> dict:
    if csv_text is None:
        print(f"Downloading U.S. Census Bureau dataset from {CENSUS_URL}...")
        req = Request(CENSUS_URL, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        with urlopen(req, timeout=45) as resp:
            raw_bytes = resp.read()
            csv_text = raw_bytes.decode("latin-1")
        print(f"Downloaded {len(csv_text):,} characters.")

    reader = csv.DictReader(io.StringIO(csv_text))
    by_state: dict[str, list[dict]] = {}

    # Track seen place FIPS per state to eliminate duplicates
    seen_places: set[tuple[str, str]] = set()

    for row in reader:
        sumlev = str(row.get("SUMLEV") or "").strip()
        state_fips = str(row.get("STATE") or "").strip().zfill(2)
        place_fips = str(row.get("PLACE") or "").strip()
        raw_name = str(row.get("NAME") or "").strip()

        # In Census SUB-EST, SUMLEV 162 is Incorporated Place (city, town, village, borough)
        # SUMLEV 157 or 061 are minor civil divisions (in New England / Midwest towns)
        # We target incorporated places (SUMLEV 162 or PLACE != 00000)
        if sumlev != "162" and place_fips == "00000":
            continue
        if not place_fips or place_fips == "00000":
            continue

        state_code = STATE_FIPS_TO_CODE.get(state_fips)
        if not state_code:
            continue

        key = (state_code, place_fips)
        if key in seen_places:
            continue
        seen_places.add(key)

        try:
            pop = int(row.get("POPESTIMATE2025") or 0)
        except (ValueError, TypeError):
            pop = 0

        clean_name = clean_city_name(raw_name)
        norm_name = normalize_name(clean_name)
        city_id = f"US-{state_code}-{state_fips}{place_fips}"

        item = {
            "city_id": city_id,
            "state_id": f"US-{state_code}",
            "country_id": "US",
            "city_name": clean_name,
            "raw_name": raw_name,
            "normalized_name": norm_name,
            "state_code": state_code,
            "state_fips": state_fips,
            "place_fips": place_fips,
            "population": pop,
            "population_year": 2025,
            "population_source": "US Census Bureau",
            "population_vintage": "2025",
            "population_date": "2025-07-01",
        }
        by_state.setdefault(state_code, []).append(item)

    # Sort each state by: population DESC, normalized_name ASC
    total_cities = 0
    states_data = {}
    for st_code, places in sorted(by_state.items()):
        places.sort(key=lambda x: (-x["population"], x["normalized_name"]))
        # Assign population rank
        for rank, p in enumerate(places, 1):
            p["population_rank"] = rank
        states_data[st_code] = places
        total_cities += len(places)

    payload = {
        "metadata": {
            "country_id": "US",
            "country_name": "United States",
            "population_source": "US Census Bureau",
            "population_vintage": "2025",
            "population_date": "2025-07-01",
            "total_states": len(states_data),
            "total_cities": total_cities,
        },
        "states": [
            {
                "state_id": f"US-{code}",
                "country_id": "US",
                "state_name": STATE_CODE_TO_NAME[code],
                "state_code": code,
                "state_fips": next((p["state_fips"] for p in places if p.get("state_fips")), ""),
                "city_count": len(places),
                "top_cities": [p["city_name"] for p in places[:10]],
            }
            for code, places in sorted(states_data.items())
        ],
        "cities_by_state": states_data,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUTPUT_PATH, "wt", encoding="utf-8", compresslevel=9) as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    print(f"Successfully generated {OUTPUT_PATH} with {total_cities:,} cities across {len(states_data)} states!")
    return payload


if __name__ == "__main__":
    build_dataset()
