"""Offline U.S. location normalization for Facebook suggestion queries."""

from __future__ import annotations

import gzip
import json
import re
from functools import lru_cache
from pathlib import Path


STATE_NAMES = {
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
STATE_CODES = {name.casefold(): code for code, name in STATE_NAMES.items()}
LEGAL_SUFFIX = re.compile(
    r"\s+(?:city|town|village|borough|township|municipality|census designated place|cdp)$",
    re.I,
)


@lru_cache(maxsize=1)
def _catalog() -> dict[str, tuple[str, ...]]:
    path = Path(__file__).resolve().parent.parent / "assets" / "us_locations_2025.json.gz"
    try:
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            raw = json.load(handle).get("states", {})
        return {str(code): tuple(map(str, names)) for code, names in raw.items()}
    except Exception:
        return {}


def _state(value: str) -> tuple[str, str]:
    token = str(value or "").strip()
    code = token.upper() if token.upper() in STATE_NAMES else STATE_CODES.get(token.casefold(), "")
    return code, STATE_NAMES.get(code, token)


def _key(value: str) -> str:
    clean = LEGAL_SUFFIX.sub("", str(value or "").strip())
    return re.sub(r"[^a-z0-9]+", "", clean.casefold())


def normalize_us_location(value: str) -> str:
    """Normalize a US location string to use full state names instead of abbreviations.
    
    Examples:
        'Dallas, TX' -> 'Dallas, Texas'
        'Houston, tx' -> 'Houston, Texas'
        'Philadelphia, PA' -> 'Philadelphia, Pennsylvania'
        'TX' -> 'Texas'
        'Austin, Texas' -> 'Austin, Texas'
        'Dallas' -> 'Dallas'
    """
    raw = " ".join(str(value or "").split()).strip(" ,")
    if not raw:
        return ""
    parts = [part.strip() for part in raw.split(",") if part.strip()]
    if len(parts) == 1:
        st_code, st_name = _state(parts[0])
        if st_code and st_name and parts[0].upper() == st_code:
            return st_name
        return raw
    if len(parts) == 2:
        st_code, st_name = _state(parts[1])
        if st_name:
            return f"{parts[0]}, {st_name}"
    return raw


def smart_location_queries(value: str) -> tuple[str, ...]:
    """Return exact-to-broad Facebook queries using the bundled U.S. catalog."""
    raw = " ".join(str(value or "").split()).strip(" ,")
    if not raw:
        return ()
    parts = [part.strip() for part in raw.split(",") if part.strip()]

    # Check if user passed solely a state name or state code (e.g. "Pennsylvania", "PA", "California", "CA")
    if len(parts) == 1:
        st_code, st_name = _state(parts[0])
        if st_code:
            top_cities = STATE_TOP_CITIES.get(st_code, ())
            state_label = st_name if st_name else st_code
            city_queries = top_cities[:12] if top_cities else tuple(f"{place}, {state_label}" for place in _catalog().get(st_code, ())[:12])
            if st_name:
                return (st_name, *city_queries)
            return city_queries

    city = parts[0]
    state_code, state_name = _state(parts[-1] if len(parts) > 1 else "")
    canonical = ""
    if state_code:
        wanted = _key(city)
        state_places = _catalog().get(state_code, ())
        exact = next((item for item in state_places if item.casefold() == city.casefold()), "")
        for candidate in ((exact,) if exact else state_places):
            if _key(candidate) == wanted:
                canonical = LEGAL_SUFFIX.sub("", candidate).strip()
                break
    stripped_city = LEGAL_SUFFIX.sub("", city).strip()

    norm_raw = normalize_us_location(raw)
    candidates = []

    # 1. Normalized raw with full state name first (e.g. "Dallas, Texas" or "Harrisburg City, Pennsylvania")
    candidates.append(norm_raw)

    # 2. Canonical city with full state name and canonical city alone
    if canonical and state_name:
        candidates.extend((f"{canonical}, {state_name}", canonical))

    # 3. City alone (e.g. "Harrisburg City" or "Dallas")
    candidates.append(city)

    # 4. Suffix-stripped city (e.g. "Harrisburg" or "Millcreek")
    if stripped_city and stripped_city.casefold() != city.casefold():
        candidates.append(stripped_city)
        if state_name:
            candidates.append(f"{stripped_city}, {state_name}")

    # 5. City with state name
    if state_name and city.casefold() != state_name.casefold():
        candidates.append(f"{city}, {state_name}")

    # 6. State name alone (e.g. "Pennsylvania" or "Texas")
    if state_name:
        candidates.append(state_name)

    # 7. Include state_code and raw at the end for backward compatibility
    if state_code:
        candidates.append(state_code)
    if raw.casefold() != norm_raw.casefold():
        candidates.append(raw)

    result = []
    seen = set()
    for candidate in candidates:
        key = candidate.casefold()
        if candidate and key not in seen:
            seen.add(key)
            result.append(candidate)
    return tuple(result)


def state_token(value: str) -> str:
    parts = [part.strip() for part in str(value or "").split(",") if part.strip()]
    _code, name = _state(parts[-1] if len(parts) > 1 else "")
    return name.casefold() if _code else ""


_RAW_STATE_TOP_CITIES: dict[str, tuple[str, ...]] = {
    "FL": (
        "Miami, FL", "Orlando, FL", "Tampa, FL", "Jacksonville, FL", "St. Petersburg, FL",
        "Hialeah, FL", "Fort Lauderdale, FL", "Tallahassee, FL", "Cape Coral, FL", "Pembroke Pines, FL",
        "Hollywood, FL", "Gainesville, FL", "Clearwater, FL", "West Palm Beach, FL", "Lakeland, FL",
        "Pompano Beach, FL", "Coral Springs, FL", "Boca Raton, FL", "Sarasota, FL", "Bradenton, FL",
        "Kissimmee, FL", "Fort Myers, FL", "Daytona Beach, FL", "Melbourne, FL", "Deltona, FL",
        "Largo, FL", "Palm Bay, FL", "Homestead, FL", "Boynton Beach, FL", "Port St. Lucie, FL"
    ),
    "TX": (
        "Houston, TX", "San Antonio, TX", "Dallas, TX", "Austin, TX", "Fort Worth, TX",
        "El Paso, TX", "Arlington, TX", "Corpus Christi, TX", "Plano, TX", "Lubbock, TX",
        "Laredo, TX", "Irving, TX", "Garland, TX", "Frisco, TX", "McKinney, TX",
        "Grand Prairie, TX", "Brownsville, TX", "Killeen, TX", "Pasadena, TX", "Mesquite, TX",
        "McAllen, TX", "Waco, TX", "Denton, TX", "Midland, TX", "Abilene, TX",
        "Round Rock, TX", "Beaumont, TX", "Odessa, TX", "Tyler, TX", "College Station, TX"
    ),
    "CA": (
        "Los Angeles, CA", "San Diego, CA", "San Jose, CA", "San Francisco, CA", "Fresno, CA",
        "Sacramento, CA", "Long Beach, CA", "Oakland, CA", "Bakersfield, CA", "Anaheim, CA",
        "Stockton, CA", "Riverside, CA", "Irvine, CA", "Santa Ana, CA", "Chula Vista, CA",
        "Fremont, CA", "San Bernardino, CA", "Modesto, CA", "Fontana, CA", "Oxnard, CA",
        "Moreno Valley, CA", "Huntington Beach, CA", "Glendale, CA", "Santa Clarita, CA", "Garden Grove, CA",
        "Oceanside, CA", "Rancho Cucamonga, CA", "Santa Rosa, CA", "Ontario, CA", "Corona, CA"
    ),
    "NY": (
        "New York, NY", "Buffalo, NY", "Rochester, NY", "Yonkers, NY", "Syracuse, NY",
        "Albany, NY", "New Rochelle, NY", "Mount Vernon, NY", "Schenectady, NY", "Utica, NY",
        "White Plains, NY", "Hempstead, NY", "Brookhaven, NY", "Islip, NY", "Oyster Bay, NY",
        "North Hempstead, NY", "Babylon, NY", "Huntington, NY", "Ramapo, NY", "Amherst, NY"
    ),
    "GA": (
        "Atlanta, GA", "Augusta, GA", "Columbus, GA", "Macon, GA", "Savannah, GA",
        "Athens, GA", "Sandy Springs, GA", "Roswell, GA", "Johns Creek, GA", "Albany, GA",
        "Warner Robins, GA", "Alpharetta, GA", "Marietta, GA", "Valdosta, GA", "Smyrna, GA",
        "Dunwoody, GA", "Rome, GA", "Gainesville, GA", "Newnan, GA", "Peachtree Corners, GA",
        "Milton, GA", "East Point, GA", "Douglasville, GA", "Kennesaw, GA", "Lawrenceville, GA"
    ),
    "NC": (
        "Charlotte, NC", "Raleigh, NC", "Greensboro, NC", "Durham, NC", "Winston-Salem, NC",
        "Fayetteville, NC", "Cary, NC", "Wilmington, NC", "High Point, NC", "Concord, NC",
        "Asheville, NC", "Greenville, NC", "Gastonia, NC", "Jacksonville, NC", "Apex, NC",
        "Huntersville, NC", "Chapel Hill, NC", "Burlington, NC", "Kannapolis, NC", "Rocky Mount, NC"
    ),
    "OH": (
        "Columbus, OH", "Cleveland, OH", "Cincinnati, OH", "Toledo, OH", "Akron, OH",
        "Dayton, OH", "Parma, OH", "Canton, OH", "Lorain, OH", "Hamilton, OH",
        "Youngstown, OH", "Springfield, OH", "Kettering, OH", "Elyria, OH", "Lakewood, OH",
        "Cuyahoga Falls, OH", "Euclid, OH", "Middletown, OH", "Newark, OH", "Mansfield, OH"
    ),
    "PA": (
        "Philadelphia, PA", "Pittsburgh, PA", "Allentown, PA", "Reading, PA", "Erie, PA",
        "Upper Darby, PA", "Scranton, PA", "Bethlehem, PA", "Lower Merion, PA", "Bensalem, PA",
        "Lancaster, PA", "Millcreek, PA", "Lower Paxton, PA", "Haverford, PA", "Harrisburg, PA"
    ),
    "IL": (
        "Chicago, IL", "Aurora, IL", "Naperville, IL", "Joliet, IL", "Rockford, IL",
        "Springfield, IL", "Elgin, IL", "Peoria, IL", "Waukegan, IL", "Champaign, IL",
        "Cicero, IL", "Bloomington, IL", "Arlington Heights, IL", "Evanston, IL", "Schaumburg, IL"
    ),
    "MI": (
        "Detroit, MI", "Grand Rapids, MI", "Warren, MI", "Sterling Heights, MI", "Ann Arbor, MI",
        "Lansing, MI", "Dearborn, MI", "Livonia, MI", "Troy, MI", "Westland, MI",
        "Flint, MI", "Farmington Hills, MI", "Kalamazoo, MI", "Wyoming, MI", "Southfield, MI"
    ),
    "VA": (
        "Virginia Beach, VA", "Chesapeake, VA", "Norfolk, VA", "Richmond, VA", "Newport News, VA",
        "Alexandria, VA", "Hampton, VA", "Roanoke, VA", "Portsmouth, VA", "Suffolk, VA",
        "Lynchburg, VA", "Centreville, VA", "Dale City, VA", "Reston, VA", "Harrisonburg, VA"
    ),
    "WA": (
        "Seattle, WA", "Spokane, WA", "Tacoma, WA", "Vancouver, WA", "Bellevue, WA",
        "Kent, WA", "Everett, WA", "Renton, WA", "Spokane Valley, WA", "Federal Way, WA",
        "Yakima, WA", "Kirkland, WA", "Bellingham, WA", "Kennewick, WA", "Auburn, WA"
    ),
    "AZ": (
        "Phoenix, AZ", "Tucson, AZ", "Mesa, AZ", "Chandler, AZ", "Scottsdale, AZ",
        "Glendale, AZ", "Gilbert, AZ", "Tempe, AZ", "Peoria, AZ", "Surprise, AZ",
        "Yuma, AZ", "Avondale, AZ", "Flagstaff, AZ", "Goodyear, AZ", "Lake Havasu City, AZ"
    ),
    "TN": (
        "Nashville, TN", "Memphis, TN", "Knoxville, TN", "Chattanooga, TN", "Clarksville, TN",
        "Murfreesboro, TN", "Franklin, TN", "Johnson City, TN", "Jackson, TN", "Hendersonville, TN",
        "Bartlett, TN", "Kingsport, TN", "Smyrna, TN", "Collierville, TN", "Cleveland, TN"
    ),
    "IN": (
        "Indianapolis, IN", "Fort Wayne, IN", "Evansville, IN", "South Bend, IN", "Carmel, IN",
        "Fishers, IN", "Bloomington, IN", "Hammond, IN", "Gary, IN", "Lafayette, IN",
        "Muncie, IN", "Noblesville, IN", "Terre Haute, IN", "Greenwood, IN", "Kokomo, IN"
    ),
    "MO": (
        "Kansas City, MO", "St. Louis, MO", "Springfield, MO", "Columbia, MO", "Independence, MO",
        "Lee's Summit, MO", "O'Fallon, MO", "St. Joseph, MO", "St. Charles, MO", "St. Peters, MO"
    ),
    "MD": (
        "Baltimore, MD", "Frederick, MD", "Rockville, MD", "Gaithersburg, MD", "Bowie, MD",
        "Hagerstown, MD", "Annapolis, MD", "Salisbury, MD", "College Park, MD", "Laurel, MD"
    ),
    "WI": (
        "Milwaukee, WI", "Madison, WI", "Green Bay, WI", "Kenosha, WI", "Racine, WI",
        "Appleton, WI", "Waukesha, WI", "Oshkosh, WI", "Eau Claire, WI", "Janesville, WI"
    ),
    "CO": (
        "Denver, CO", "Colorado Springs, CO", "Aurora, CO", "Fort Collins, CO", "Lakewood, CO",
        "Thornton, CO", "Arvada, CO", "Westminster, CO", "Pueblo, CO", "Centennial, CO"
    ),
    "SC": (
        "Charleston, SC", "Columbia, SC", "North Charleston, SC", "Mount Pleasant, SC", "Rock Hill, SC",
        "Greenville, SC", "Summerville, SC", "Goose Creek, SC", "Sumter, SC", "Florence, SC"
    ),
    "AL": (
        "Birmingham, AL", "Huntsville, AL", "Montgomery, AL", "Mobile, AL", "Tuscaloosa, AL",
        "Hoover, AL", "Auburn, AL", "Dothan, AL", "Decatur, AL", "Madison, AL"
    ),
    "LA": (
        "New Orleans, LA", "Baton Rouge, LA", "Shreveport, LA", "Lafayette, LA", "Lake Charles, LA",
        "Kenner, LA", "Bossier City, LA", "Monroe, LA", "Alexandria, LA", "Houma, LA"
    ),
    "KY": (
        "Louisville, KY", "Lexington, KY", "Bowling Green, KY", "Owensboro, KY", "Covington, KY",
        "Richmond, KY", "Georgetown, KY", "Florence, KY", "Hopkinsville, KY", "Nicholasville, KY"
    ),
    "OR": (
        "Portland, OR", "Eugene, OR", "Salem, OR", "Gresham, OR", "Hillsboro, OR",
        "Beaverton, OR", "Bend, OR", "Medford, OR", "Springfield, OR", "Corvallis, OR"
    ),
    "OK": (
        "Oklahoma City, OK", "Tuloma, OK", "Norman, OK", "Broken Arrow, OK", "Edmond, OK",
        "Lawton, OK", "Moore, OK", "Midwest City, OK", "Enid, OK", "Stillwater, OK"
    ),
    "NV": (
        "Las Vegas, NV", "Henderson, NV", "Reno, NV", "North Las Vegas, NV", "Sparks, NV",
        "Carson City, NV", "Fernley, NV", "Elko, NV", "Mesquite, NV", "Boulder City, NV"
    ),
    "UT": (
        "Salt Lake City, UT", "West Valley City, UT", "Provo, UT", "West Jordan, UT", "Orem, UT",
        "Sandy, UT", "Ogden, UT", "St. George, UT", "Layton, UT", "South Jordan, UT"
    ),
}

# Normalized to full state names for Facebook Marketplace autocomplete compatibility
STATE_TOP_CITIES: dict[str, tuple[str, ...]] = {
    code: tuple(f"{item.split(',')[0].strip()}, {STATE_NAMES.get(code, code)}" for item in cities)
    for code, cities in _RAW_STATE_TOP_CITIES.items()
}


def detect_state_code(value: str) -> str:
    """Detects 2-letter US state code from any string, city, state name, or abbreviation."""
    val = str(value or "").strip()
    if not val:
        return ""
    # Check direct code
    val_upper = val.upper()
    if val_upper in STATE_NAMES:
        return val_upper
    # Check full state name
    val_clean = re.sub(r"[^a-zA-Z\s]", " ", val).strip()
    for word in val_clean.split():
        w_up = word.upper()
        if w_up in STATE_NAMES and len(w_up) == 2:
            return w_up
    for code, name in STATE_NAMES.items():
        if re.search(rf"\b{name}\b", val, re.IGNORECASE):
            return code
    # Check comma separated city, State
    if "," in val:
        parts = val.split(",")
        suffix = parts[-1].strip().upper()
        if suffix in STATE_NAMES:
            return suffix
        for code, name in STATE_NAMES.items():
            if name.casefold() in parts[-1].casefold():
                return code
    return ""


def get_top_cities_for_state(state_identifier: str, count: int = 30) -> list[str]:
    """Returns top ranked, highly populated Marketplace cities strictly within the detected US State."""
    code = detect_state_code(state_identifier)
    if not code:
        # Default hot clusters if state is unknown
        code = "FL"
    
    st_name = STATE_NAMES.get(code, code)
    if code in STATE_TOP_CITIES:
        cities = list(STATE_TOP_CITIES[code])
    else:
        # Fallback to catalog places for that state code
        catalog_places = _catalog().get(code, ())
        clean_places = [LEGAL_SUFFIX.sub("", p).strip() for p in catalog_places if p]
        cities = [f"{p}, {st_name}" for p in clean_places]
    
    if not cities:
        cities = list(STATE_TOP_CITIES.get("FL", ()))

    # Return up to count distinct cities
    if len(cities) < count:
        cities = (cities * ((count // len(cities)) + 1))[:count]
    return cities[:count]


_RAW_METRO_SUBURBS: dict[str, tuple[str, ...]] = {
    "dallas": (
        "Dallas, TX", "Plano, TX", "Frisco, TX", "Fort Worth, TX", "Arlington, TX",
        "Irving, TX", "Garland, TX", "McKinney, TX", "Carrollton, TX", "Richardson, TX",
        "Denton, TX", "Grand Prairie, TX", "Allen, TX", "Lewisville, TX", "Flower Mound, TX",
        "Mansfield, TX", "Euless, TX", "Bedford, TX", "Grapevine, TX", "Rockwall, TX",
    ),
    "miami": (
        "Miami, FL", "Fort Lauderdale, FL", "Hialeah, FL", "Pembroke Pines, FL", "Hollywood, FL",
        "Coral Gables, FL", "Miramar, FL", "Pompano Beach, FL", "Davie, FL", "Sunrise, FL",
        "Plantation, FL", "Boca Raton, FL", "Deerfield Beach, FL", "Homestead, FL", "Miami Beach, FL",
        "Doral, FL", "Kendall, FL", "Aventura, FL", "Boynton Beach, FL", "West Palm Beach, FL",
    ),
    "houston": (
        "Houston, TX", "Katy, TX", "Sugar Land, TX", "The Woodlands, TX", "Pearland, TX",
        "Cypress, TX", "Spring, TX", "Pasadena, TX", "League City, TX", "Conroe, TX",
        "Baytown, TX", "Missouri City, TX", "Friendswood, TX", "Rosenberg, TX", "Tomball, TX",
        "Humble, TX", "Richmond, TX", "Kingwood, TX", "Galveston, TX", "Clear Lake, TX",
    ),
    "los angeles": (
        "Los Angeles, CA", "Pasadena, CA", "Glendale, CA", "Long Beach, CA", "Santa Monica, CA",
        "Burbank, CA", "Torrance, CA", "Anaheim, CA", "Irvine, CA", "Santa Ana, CA",
        "Huntington Beach, CA", "Beverly Hills, CA", "Culver City, CA", "Downey, CA", "Norwalk, CA",
        "Whittier, CA", "Pomona, CA", "West Covina, CA", "El Monte, CA", "Fullerton, CA",
    ),
    "chicago": (
        "Chicago, IL", "Naperville, IL", "Aurora, IL", "Joliet, IL", "Schaumburg, IL",
        "Elgin, IL", "Evanston, IL", "Arlington Heights, IL", "Bolingbrook, IL", "Orland Park, IL",
        "Des Plaines, IL", "Oak Lawn, IL", "Cicero, IL", "Waukegan, IL", "Palatine, IL",
        "Skokie, IL", "Tinley Park, IL", "Berwyn, IL", "Mount Prospect, IL", "Wheaton, IL",
    ),
    "atlanta": (
        "Atlanta, GA", "Marietta, GA", "Alpharetta, GA", "Roswell, GA", "Sandy Springs, GA",
        "Duluth, GA", "Lawrenceville, GA", "Johns Creek, GA", "Smyrna, GA", "Dunwoody, GA",
        "Kennesaw, GA", "Cumming, GA", "Norcross, GA", "Suwanee, GA", "Decatur, GA",
        "Peachtree Corners, GA", "Canton, GA", "Woodstock, GA", "Brookhaven, GA", "Tucker, GA",
    ),
    "phoenix": (
        "Phoenix, AZ", "Scottsdale, AZ", "Mesa, AZ", "Chandler, AZ", "Gilbert, AZ",
        "Glendale, AZ", "Tempe, AZ", "Peoria, AZ", "Surprise, AZ", "Avondale, AZ",
        "Goodyear, AZ", "Buckeye, AZ", "Apache Junction, AZ", "Queen Creek, AZ", "El Mirage, AZ",
        "Fountain Hills, AZ", "Paradise Valley, AZ", "Sun City, AZ", "Casa Grande, AZ", "San Tan Valley, AZ",
    ),
    "orlando": (
        "Orlando, FL", "Kissimmee, FL", "Sanford, FL", "Altamonte Springs, FL", "Winter Park, FL",
        "Oviedo, FL", "Winter Garden, FL", "Clermont, FL", "Apopka, FL", "Lake Mary, FL",
        "Deltona, FL", "St. Cloud, FL", "Ocoee, FL", "Maitland, FL", "Casselberry, FL",
        "Windermere, FL", "Longwood, FL", "Leesburg, FL", "Tavares, FL", "DeLand, FL",
    ),
    "tampa": (
        "Tampa, FL", "St. Petersburg, FL", "Clearwater, FL", "Brandon, FL", "Riverview, FL",
        "Largo, FL", "Lakeland, FL", "Spring Hill, FL", "Wesley Chapel, FL", "Palm Harbor, FL",
        "Town 'n' Country, FL", "Pinellas Park, FL", "Land O' Lakes, FL", "Plant City, FL", "Valrico, FL",
        "Carrollwood, FL", "Lutz, FL", "Temple Terrace, FL", "Sun City Center, FL", "Dunedin, FL",
    ),
    "charlotte": (
        "Charlotte, NC", "Concord, NC", "Gastonia, NC", "Huntersville, NC", "Rock Hill, SC",
        "Kannapolis, NC", "Mooresville, NC", "Matthews, NC", "Monroe, NC", "Indian Trail, NC",
        "Mint Hill, NC", "Cornelius, NC", "Waxhaw, NC", "Fort Mill, SC", "Pineville, NC",
        "Belmont, NC", "Stallings, NC", "Harrisburg, NC", "Mount Holly, NC", "Davidson, NC",
    ),
    "las vegas": (
        "Las Vegas, NV", "Henderson, NV", "North Las Vegas, NV", "Paradise, NV", "Spring Valley, NV",
        "Sunrise Manor, NV", "Enterprise, NV", "Winchester, NV", "Whitney, NV", "Summerlin South, NV",
        "Boulder City, NV", "Pahrump, NV", "Mesquite, NV", "Centennial Hills, NV", "Rhodes Ranch, NV",
        "Aliante, NV", "Green Valley, NV", "Southern Highlands, NV", "Anthem, NV", "Lake Las Vegas, NV",
    ),
    "austin": (
        "Austin, TX", "Round Rock, TX", "Cedar Park, TX", "Georgetown, TX", "Pflugerville, TX",
        "Kyle, TX", "San Marcos, TX", "Buda, TX", "Leander, TX", "Hutto, TX",
        "Lakeway, TX", "Manor, TX", "Bastrop, TX", "Dripping Springs, TX", "Bee Cave, TX",
        "Elgin, TX", "Taylor, TX", "Lockhart, TX", "Liberty Hill, TX", "West Lake Hills, TX",
    ),
    "new york": (
        "New York, NY", "Brooklyn, NY", "Queens, NY", "Bronx, NY", "Staten Island, NY",
        "Jersey City, NJ", "Yonkers, NY", "Paterson, NJ", "Elizabeth, NJ", "White Plains, NY",
        "New Rochelle, NY", "Stamford, CT", "Hempstead, NY", "Long Island City, NY", "Flushing, NY",
        "Hoboken, NJ", "Newark, NJ", "Newburgh, NY", "Mount Vernon, NY", "Clifton, NJ",
    ),
    "seattle": (
        "Seattle, WA", "Bellevue, WA", "Tacoma, WA", "Everett, WA", "Kent, WA",
        "Renton, WA", "Federal Way, WA", "Kirkland, WA", "Redmond, WA", "Auburn, WA",
        "Lakewood, WA", "Shoreline, WA", "Burien, WA", "Bothell, WA", "Lacey, WA",
        "Edmonds, WA", "Puyallup, WA", "Lynnwood, WA", "Marysville, WA", "Olympia, WA",
    ),
    "denver": (
        "Denver, CO", "Aurora, CO", "Lakewood, CO", "Thornton, CO", "Arvada, CO",
        "Westminster, CO", "Centennial, CO", "Boulder, CO", "Highlands Ranch, CO", "Longmont, CO",
        "Loveland, CO", "Broomfield, CO", "Castle Rock, CO", "Commerce City, CO", "Parker, CO",
        "Littleton, CO", "Brighton, CO", "Northglenn, CO", "Englewood, CO", "Wheat Ridge, CO",
    ),
    "san antonio": (
        "San Antonio, TX", "New Braunfels, TX", "Schertz, TX", "Cibolo, TX", "Converse, TX",
        "Universal City, TX", "Live Oak, TX", "Boerne, TX", "Seguin, TX", "Helotes, TX",
        "Leon Valley, TX", "Fair Oaks Ranch, TX", "San Marcos, TX", "Timberwood Park, TX", "Alamo Heights, TX",
    ),
    "san diego": (
        "San Diego, CA", "Chula Vista, CA", "Oceanside, CA", "Escondido, CA", "Carlsbad, CA",
        "El Cajon, CA", "Vista, CA", "San Marcos, CA", "Encinitas, CA", "National City, CA",
        "La Mesa, CA", "Santee, CA", "Poway, CA", "Imperial Beach, CA", "Coronado, CA",
    ),
    "nashville": (
        "Nashville, TN", "Murfreesboro, TN", "Franklin, TN", "Hendersonville, TN", "Brentwood, TN",
        "Columbia, TN", "Gallatin, TN", "Lebanon, TN", "Mount Juliet, TN", "Smyrna, TN",
        "Spring Hill, TN", "Dickson, TN", "Goodlettsville, TN", "Portland, TN", "La Vergne, TN",
    ),
}

# Normalized to full state names for Facebook Marketplace autocomplete compatibility
METRO_SUBURBS: dict[str, tuple[str, ...]] = {
    metro: tuple(normalize_us_location(item) for item in suburbs)
    for metro, suburbs in _RAW_METRO_SUBURBS.items()
}


def get_popular_suburbs_for_metro(target: str, count: int = 20) -> list[str]:
    """
    Returns the top popular suburban cities and surrounding districts for a specified metropolitan hub.
    If target is 'Dallas, TX', returns Plano, Frisco, Fort Worth, Arlington, etc.
    Falls back gracefully to top state cities if the specific metro hub is not recognized.
    """
    raw = str(target or "").strip().lower()
    if not raw:
        return list(METRO_SUBURBS["dallas"][:count])

    # Extract primary city token (e.g., 'Dallas, TX' -> 'dallas')
    clean_token = raw.split(",")[0].strip()

    # 1. Direct match in METRO_SUBURBS
    for key, suburbs in METRO_SUBURBS.items():
        if key == clean_token or key in raw or clean_token in key:
            suburb_list = list(suburbs)
            if len(suburb_list) < count:
                suburb_list = (suburb_list * ((count // len(suburb_list)) + 1))[:count]
            return suburb_list[:count]

    # 2. State-level fallback
    state_code = detect_state_code(target)
    if state_code:
        return get_top_cities_for_state(state_code, count=count)

    # 3. Default top US metro (Dallas)
    default_suburbs = list(METRO_SUBURBS["dallas"])
    if len(default_suburbs) < count:
        default_suburbs = (default_suburbs * ((count // len(default_suburbs)) + 1))[:count]
    return default_suburbs[:count]
