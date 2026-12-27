"""Build the bundled U.S. location-name catalog from official Census files."""

from __future__ import annotations

import csv
import gzip
import io
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile


BASE = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2025_Gazetteer"
SOURCES = (
    f"{BASE}/2025_Gaz_place_national.zip",
    f"{BASE}/2025_Gaz_cousubs_national.zip",
)
OUTPUT = Path(__file__).resolve().parents[1] / "src" / "fbmarketsuite" / "assets" / "us_locations_2025.json.gz"


def main() -> None:
    by_state: dict[str, set[str]] = {}
    for url in SOURCES:
        with urlopen(url, timeout=60) as response:  # nosec: official fixed HTTPS source
            archive = ZipFile(io.BytesIO(response.read()))
        member = next(name for name in archive.namelist() if name.casefold().endswith(".txt"))
        text = archive.read(member).decode("utf-8-sig")
        rows = csv.DictReader(io.StringIO(text), delimiter="|")
        for row in rows:
            state = str(row.get("USPS") or "").strip().upper()
            name = str(row.get("NAME") or "").strip()
            if len(state) == 2 and name:
                by_state.setdefault(state, set()).add(name)
    payload = {
        "source": "U.S. Census Bureau 2025 Gazetteer Places and County Subdivisions",
        "states": {state: sorted(names) for state, names in sorted(by_state.items())},
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUTPUT, "wt", encoding="utf-8", compresslevel=9) as handle:
        json.dump(payload, handle, ensure_ascii=False, separators=(",", ":"))
    print(f"Wrote {sum(map(len, by_state.values()))} names to {OUTPUT}")


if __name__ == "__main__":
    main()
