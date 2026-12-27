"""Shared listing form schema used by both QWidget and QML workspaces."""

LISTING_CONFIG = {
    "item": {
        "title": "Item Listings",
        "subtitle": "Prepare reusable Marketplace item drafts and open them with the selected browser profile.",
        "fields": [
            ("category", "Category", "combo", ["General", "Electronics", "Home & Garden", "Clothing", "Hobbies", "Other"]),
            ("condition", "Condition", "combo", ["New", "Used - Like New", "Used - Good", "Used - Fair"]),
            ("quantity", "Number of listings", "spin", [1, 100]),
        ],
    },
    "vehicle": {
        "title": "Vehicle Listings",
        "subtitle": "Prepare vehicle listing data, photos, and target locations in one saved draft.",
        "fields": [
            ("vehicle_type", "Vehicle type", "combo", ["Car/Truck", "Motorcycle", "Powersport", "RV/Camper", "Boat", "Commercial"]),
            ("year", "Year", "line", "e.g. 2022"),
            ("make", "Make", "line", "e.g. Toyota"),
            ("model", "Model", "line", "e.g. Corolla"),
            ("mileage", "Mileage", "line", "e.g. 45000"),
            ("body_style", "Body style", "combo", ["Sedan", "Coupe", "SUV", "Hatchback", "Truck", "Convertible", "Wagon"]),
            ("exterior_color", "Exterior color", "combo", ["Black", "White", "Silver", "Grey", "Blue", "Red", "Other"]),
            ("interior_color", "Interior color", "combo", ["Black", "Grey", "Beige", "Brown", "Other"]),
            ("transmission", "Transmission", "combo", ["Automatic", "Manual"]),
            ("fuel", "Fuel type", "combo", ["Gasoline", "Diesel", "Electric", "Hybrid"]),
            ("title_status", "Title status", "combo", ["Clean", "Rebuilt", "Salvage"]),
        ],
    },
    "property": {
        "title": "Property Listings",
        "subtitle": "Prepare rental or sale property drafts with amenities and multiple photos.",
        "fields": [
            ("home_type", "Home type", "combo", ["Apartment/Condo", "House", "Townhouse"]),
            ("listing_type", "Listing type", "combo", ["For Rent", "For Sale"]),
            ("bedrooms", "Bedrooms", "combo", ["Studio", "1", "2", "3", "4", "5+"]),
            ("bathrooms", "Bathrooms", "combo", ["1", "1.5", "2", "2.5", "3+"]),
            ("square_feet", "Square feet", "line", "e.g. 1200"),
            ("address", "Property address", "line", "Street, city, area"),
            ("laundry", "Laundry", "combo", ["In-unit", "In building", "On site", "None"]),
            ("parking", "Parking", "combo", ["Garage", "Street", "Off-street", "None"]),
            ("air_conditioning", "Air conditioning", "combo", ["Central AC", "AC Available", "None"]),
            ("heating", "Heating", "combo", ["Central Heating", "Electric", "Gas", "None"]),
            ("cats_allowed", "Cats allowed", "check", []),
            ("dogs_allowed", "Dogs allowed", "check", []),
        ],
    },
}


def qml_schema(listing_type: str) -> dict:
    config = LISTING_CONFIG.get(listing_type, {})
    return {
        "title": config.get("title", "Listings"),
        "subtitle": config.get("subtitle", ""),
        "fields": [
            {"key": key, "label": label, "kind": kind, "options": options}
            for key, label, kind, options in config.get("fields", [])
        ],
    }
